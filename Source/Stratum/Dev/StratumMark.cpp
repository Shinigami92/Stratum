#include "Dev/StratumMark.h"

#include "Async/Async.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LocalLightComponent.h"
#include "Containers/Ticker.h"
#include "Core/StratumSaveable.h"
#include "Core/StratumSettings.h"
#include "Core/StratumUserSettings.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "ImageUtils.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Materials/MaterialInterface.h"
#include "Mechanisms/StratumMover.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"
#include "Player/StratumCharacterBase.h"
#include "Stratum.h"
#include "TextureResource.h"
#include "World/StratumLadder.h"
#include "World/StratumLoadArea.h"

namespace
{
	FString Show(const FVector& V)
	{
		return FString::Printf(TEXT("%.1f %.1f %.1f"), V.X, V.Y, V.Z);
	}

	/** Pitch, yaw, roll. */
	FString Show(const FRotator& R)
	{
		return FString::Printf(TEXT("%.1f %.1f %.1f"), FRotator::NormalizeAxis(R.Pitch), FRotator::NormalizeAxis(R.Yaw), FRotator::NormalizeAxis(R.Roll));
	}

	FString Show(const FHitResult& Hit)
	{
		const UStaticMeshComponent* Part = Cast<UStaticMeshComponent>(Hit.GetComponent());
		return FString::Printf(TEXT("%.1f cm at %s facing %s: %s [%s #%d]"), Hit.Distance, *Show(Hit.ImpactPoint), *Show(Hit.ImpactNormal * 100.0), *Stratum::GetLabel(Hit.GetActor()),
			Part ? *GetNameSafe(Part->GetStaticMesh()) : *GetNameSafe(Hit.GetComponent()), Hit.Item);
	}

	FString ShowLabel(const AActor* Actor)
	{
		return Actor ? Stratum::GetLabel(Actor) : FString(TEXT("-"));
	}

	struct FMarkText
	{
		AStratumCharacterBase& Player;
		const UWorld& World;
		FVector Eyes;
		FRotator View;
		FString Out;
		FHitResult Middle;

		void Line(const FString& Text) { Out += Text + TEXT("\n"); }
		void Title(const TCHAR* Text) { Out += FString::Printf(TEXT("\n== %s\n"), Text); }

		bool Trace(FHitResult& Hit, const FVector& From, const FVector& Way, double Reach) const
		{
			const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumMark), true, &Player);
			return World.LineTraceSingleByChannel(Hit, From, From + Way * Reach, ECC_Visibility, Params);
		}

		void Body()
		{
			const UCharacterMovementComponent* Movement = Player.GetCharacterMovement();
			Title(TEXT("player"));
			Line(FString::Printf(TEXT("eyes %s, view %s (pitch yaw roll)"), *Show(Eyes), *Show(View)));
			Line(FString::Printf(TEXT("feet %s, body yaw %.1f, capsule %.0f x %.0f"), *Show(Player.GetActorLocation() - FVector(0.0, 0.0, Player.GetSimpleCollisionHalfHeight())),
				Player.GetActorRotation().Yaw, Player.GetSimpleCollisionRadius(), Player.GetSimpleCollisionHalfHeight()));
			Line(FString::Printf(TEXT("velocity %s, %s, stands on %s"), *Show(Player.GetVelocity()), *Movement->GetMovementName(),
				Movement->CurrentFloor.bBlockingHit ? *Show(Movement->CurrentFloor.HitResult) : TEXT("-")));
			Line(FString::Printf(TEXT("ladder %s, recovering %d, lamp found %d, on %d"), *ShowLabel(Player.GetLadder()), Player.IsRecovering(), Player.HasLamp(),
				Player.IsLampOn()));
		}

		void Hands(TArray<TPair<FString, FVector>>& Points)
		{
			Title(TEXT("hands: world, then seen from the eyes (forward right up)"));
			const FTransform Head(View, Eyes);
			TInlineComponentArray<UStratumInteractorComponent*> Interactors(&Player);
			for (const UStratumInteractorComponent* Hand : Interactors)
			{
				const FTransform At = Hand->GetComponentTransform();
				const FTransform Seen = At.GetRelativeTransform(Head);
				Line(FString::Printf(TEXT("%s at %s turned %s | %s turned %s"), *Hand->GetName(), *Show(At.GetLocation()), *Show(At.Rotator()), *Show(Seen.GetLocation()), *Show(Seen.Rotator())));
				Line(FString::Printf(TEXT("    holds %s, would use %s"), *ShowLabel(Hand->GetHeldActor()), *ShowLabel(Hand->GetFocusedActor())));
				FHitResult Hit;
				Line(FString::Printf(TEXT("    points at %s"), Trace(Hit, At.GetLocation(), At.GetRotation().GetForwardVector(), 2000.0) ? *Show(Hit) : TEXT("-")));
				Points.Emplace(Hand->GetName(), At.GetLocation());
			}
			Title(TEXT("parts of the body that are shown: world, scale"));
			TInlineComponentArray<UMeshComponent*> Parts(&Player);
			for (const UMeshComponent* Part : Parts)
			{
				if (Part->IsVisible())
				{
					const UStaticMeshComponent* Fixed = Cast<UStaticMeshComponent>(Part);
					Line(FString::Printf(TEXT("%s [%s] at %s turned %s, %s"), *Part->GetName(), Fixed ? *GetNameSafe(Fixed->GetStaticMesh()) : TEXT("-"), *Show(Part->GetComponentLocation()),
						*Show(Part->GetComponentRotation()), *Show(Part->GetComponentScale())));
				}
			}
		}

		void Surfaces()
		{
			constexpr double Reach = 200000.0;
			Title(TEXT("middle of the view: the first surface, and what lies up to 60 cm behind it. Less than 1 cm between two that face the same way flickers"));
			const FVector Way = View.Vector();
			FVector From = Eyes;
			double Gone = 0.0;
			for (int32 i = 0; i < 12; ++i)
			{
				FHitResult Hit;
				if (!Trace(Hit, From, Way, i == 0 ? Reach : 60.0))
				{
					break;
				}
				if (i == 0)
				{
					Middle = Hit;
				}
				Hit.Distance += Gone;
				Line(Show(Hit));
				if (Hit.Distance > Middle.Distance + 60.0)
				{
					break;
				}
				Gone = Hit.Distance + 0.02;
				From = Eyes + Way * Gone;
			}
			Title(TEXT("the rest of the view, 13 x 9 looks over 72 x 48 degrees: degrees right and up, surface"));
			for (int32 Up = 4; Up >= -4; --Up)
			{
				for (int32 Right = -6; Right <= 6; ++Right)
				{
					const FVector Look = View.RotateVector(FRotator(Up * 6.0, Right * 6.0, 0.0).Vector());
					FHitResult Hit;
					Line(FString::Printf(TEXT("%3d %3d  %s"), Right * 6, Up * 6, Trace(Hit, Eyes, Look, Reach) ? *Show(Hit) : TEXT("nothing, a hole or only things without collision")));
				}
			}
		}

		void Near(const TArray<TPair<FString, FVector>>& Points)
		{
			constexpr double Close = 40.0;
			constexpr int32 Most = 80;
			struct FFound
			{
				double Distance;
				FString Text;
			};
			TArray<FFound> Found;
			const FVector Way = View.Vector();
			const double Until = Middle.bBlockingHit ? Middle.Distance : 5000.0;
			const FVector End = Eyes + Way * Until;
			for (TActorIterator<AActor> It(&World); It; ++It)
			{
				if (*It == &Player || It->IsHidden())
				{
					continue;
				}
				TInlineComponentArray<UStaticMeshComponent*> Parts(*It);
				for (const UStaticMeshComponent* Part : Parts)
				{
					const UStaticMesh* Mesh = Part->GetStaticMesh();
					if (!Mesh || !Part->IsVisible())
					{
						continue;
					}
					const FBox Whole = Part->Bounds.GetBox().ExpandBy(Close);
					const bool bOnRay = FMath::LineBoxIntersection(Whole, Eyes, End, End - Eyes);
					if (!bOnRay && !Points.ContainsByPredicate([&Whole](const TPair<FString, FVector>& Point) { return Whole.IsInsideOrOn(Point.Value); }))
					{
						continue;
					}
					const FBox Box = Mesh->GetBoundingBox();
					const UInstancedStaticMeshComponent* Many = Cast<UInstancedStaticMeshComponent>(Part);
					const UMaterialInterface* Material = Part->GetMaterial(0);
					const TCHAR* Solid = Part->IsCollisionEnabled() && Part->GetCollisionResponseToChannel(ECC_Pawn) == ECR_Block ? TEXT("solid") : TEXT("NO COLLISION");
					for (int32 Index = 0; Index < (Many ? Many->GetInstanceCount() : 1); ++Index)
					{
						FTransform At = Part->GetComponentTransform();
						if (Many)
						{
							Many->GetInstanceTransform(Index, At, true);
						}
						double Least = UE_BIG_NUMBER;
						FString What;
						for (const TPair<FString, FVector>& Point : Points)
						{
							const FVector Inside = At.TransformPosition(Box.GetClosestPointTo(At.InverseTransformPosition(Point.Value)));
							const double Distance = FVector::Dist(Inside, Point.Value);
							if (Distance < Close && Distance < Least)
							{
								Least = Distance;
								What = FString::Printf(TEXT("%.0f cm from %s"), Distance, *Point.Key);
							}
						}
						if (What.IsEmpty() && bOnRay)
						{
							const FVector A = At.InverseTransformPosition(Eyes), B = At.InverseTransformPosition(End);
							if (FMath::LineBoxIntersection(Box, A, B, B - A))
							{
								Least = Close;
								What = TEXT("in the middle of the view");
							}
						}
						if (!What.IsEmpty())
						{
							Found.Add({ Least, FString::Printf(TEXT("%s: %s [%s #%d] %s%s, at %s turned %s, scale %s"), *What, *Stratum::GetLabel(*It), *Mesh->GetName(), Many ? Index : -1, Solid,
								Material && IsTranslucentBlendMode(*Material) ? TEXT(", see-through") : TEXT(""), *Show(At.GetLocation()), *Show(At.Rotator()), *Show(At.GetScale3D())) });
						}
					}
				}
			}
			Title(TEXT("boxes around everything close to eyes, body, hands and the point in the middle of the view"));
			Found.Sort([](const FFound& A, const FFound& B) { return A.Distance < B.Distance; });
			for (int32 i = 0; i < FMath::Min(Found.Num(), Most); ++i)
			{
				Line(Found[i].Text);
			}
			if (Found.Num() > Most)
			{
				Line(FString::Printf(TEXT("and %d more"), Found.Num() - Most));
			}
		}

		void Things()
		{
			constexpr double Around = 6000.0;
			TArray<TPair<double, FString>> Rows;
			for (TActorIterator<AActor> It(&World); It; ++It)
			{
				const double Distance = FVector::Dist(It->GetActorLocation(), Eyes);
				const IStratumSaveable* Thing = Cast<IStratumSaveable>(*It);
				if (Thing && Distance < Around)
				{
					FStratumActorState State;
					Thing->SaveState(State);
					const AStratumMover* Mover = Cast<AStratumMover>(*It);
					const FString Way = Mover ? FString::Printf(TEXT(", %s at %.3f of its way"), Mover->IsMoving() ? TEXT("moving") : TEXT("still"), Mover->GetProgress()) : FString();
					Rows.Emplace(Distance, FString::Printf(TEXT("%5.1f m  %s (%s): on %d, powered %d, value %.3f, count %d%s%s, starts at %s turned %s"), Distance / 100.0, *Stratum::GetLabel(*It),
						*It->GetClass()->GetName(), State.bOn, State.bPowered, State.Value, State.Count, *Way, It->IsHidden() ? TEXT(", hidden") : TEXT(""), *Show(It->GetActorLocation()), *Show(It->GetActorRotation())));
				}
			}
			Title(TEXT("mechanisms up to 60 m away"));
			Rows.Sort([](const TPair<double, FString>& A, const TPair<double, FString>& B) { return A.Key < B.Key; });
			for (const TPair<double, FString>& Row : Rows)
			{
				Line(Row.Value);
			}

			Rows.Reset();
			for (TActorIterator<AActor> It(&World); It; ++It)
			{
				TInlineComponentArray<ULocalLightComponent*> Lights(*It);
				for (const ULocalLightComponent* Light : Lights)
				{
					const double Distance = FVector::Dist(Light->GetComponentLocation(), Eyes);
					if (Distance < Light->AttenuationRadius)
					{
						Rows.Emplace(Distance, FString::Printf(TEXT("%5.1f m  %s: %s, intensity %.1f, reach %.0f, shadows %d"), Distance / 100.0, *Stratum::GetLabel(*It),
							Light->IsVisible() && !It->IsHidden() ? TEXT("lit") : TEXT("dark"), Light->Intensity, Light->AttenuationRadius, Light->CastShadows));
					}
				}
			}
			Title(TEXT("lamps that reach the eyes"));
			Rows.Sort([](const TPair<double, FString>& A, const TPair<double, FString>& B) { return A.Key < B.Key; });
			for (const TPair<double, FString>& Row : Rows)
			{
				Line(Row.Value);
			}

			Title(TEXT("loaded places"));
			for (TActorIterator<AStratumLoadArea> It(&World); It; ++It)
			{
				if (It->IsReady())
				{
					Line(Stratum::GetLabel(*It));
				}
			}
		}

		void Settings()
		{
			Title(TEXT("settings"));
			const UStratumUserSettings* User = UStratumUserSettings::Get();
			for (TFieldIterator<FProperty> It(UStratumUserSettings::StaticClass(), EFieldIteratorFlags::ExcludeSuper); It; ++It)
			{
				FString Value;
				It->ExportTextItem_InContainer(Value, User, nullptr, nullptr, PPF_None);
				Line(FString::Printf(TEXT("%s = %s"), *It->GetName(), *Value));
			}
		}
	};
}

void Stratum::SaveMark(AStratumCharacterBase& Player, int32 Number, const FString& Short, TFunction<void(bool)> Done)
{
	UWorld* World = Player.GetWorld();
	const APlayerController* PC = Player.GetController<APlayerController>();
	const UStratumPlaytest* Playtest = World ? World->GetSubsystem<UStratumPlaytest>() : nullptr;
	if (!PC || !Playtest || !Playtest->IsRecording())
	{
		Done(false);
		return;
	}
	const FString Base = FPaths::ChangeExtension(Playtest->GetFile(), FString()) + FString::Printf(TEXT("_mark%02d"), Number);

	FVector Eyes;
	FRotator View;
	PC->GetPlayerViewPoint(Eyes, View);

	// The picture first, everything else belongs to this moment
	const bool bVR = Stratum::IsVRSession();
	const FIntPoint Size = bVR ? FIntPoint(1600, 1600) : FIntPoint(1920, 1080);
	USceneCaptureComponent2D* Camera = NewObject<UStratumMarkCamera>(&Player);
	UTextureRenderTarget2D* Picture = NewObject<UTextureRenderTarget2D>(Camera);
	Picture->InitCustomFormat(Size.X, Size.Y, PF_B8G8R8A8, false);
	Picture->TargetGamma = 2.2f;
	Picture->UpdateResourceImmediate(true);
	Player.AddInstanceComponent(Camera);
	Camera->TextureTarget = Picture;
	Camera->CaptureSource = ESceneCaptureSource::SCS_FinalColorLDR;
	Camera->FOVAngle = bVR ? 100.f : PC->PlayerCameraManager->GetFOVAngle();
	Camera->bCaptureEveryFrame = false;
	Camera->bCaptureOnMovement = false;
	Camera->RegisterComponent();
	Camera->SetWorldLocationAndRotation(Eyes, View);
	if (const UCameraComponent* Lens = Player.FindComponentByClass<UCameraComponent>())
	{
		Camera->PostProcessSettings = Lens->PostProcessSettings;
		Camera->PostProcessBlendWeight = Lens->PostProcessBlendWeight;
	}
	Camera->CaptureScene();

	FMarkText Text{ Player, *World, Eyes, View };
	Text.Line(FString::Printf(TEXT("mark %s"), *Short));
	Text.Line(FString::Printf(TEXT("map %s, %s, %s"), *World->GetMapName(), bVR ? TEXT("VR") : TEXT("flat"), *Stratum::GetVersion()));
	Text.Line(Playtest->DescribeNow());
	Text.Body();
	TArray<TPair<FString, FVector>> Points;
	Points.Emplace(TEXT("eyes"), Eyes);
	Points.Emplace(TEXT("body"), Player.GetActorLocation());
	Text.Hands(Points);
	Text.Surfaces();
	if (Text.Middle.bBlockingHit)
	{
		Points.Emplace(TEXT("the middle of the view"), Text.Middle.ImpactPoint);
	}
	Text.Near(Points);
	Text.Things();
	Text.Settings();

	FModuleManager::Get().LoadModule(TEXT("ImageWrapper"));      // not possible later, on the other thread
	TrackNow(&Player, TEXT("Mark"), Short, [Base, Size, Rows = MoveTemp(Text.Out), WeakCamera = TWeakObjectPtr<USceneCaptureComponent2D>(Camera), Done = MoveTemp(Done)](bool bInRecording) mutable
	{
		// Some frames later the picture is there and nobody has to wait for it
		constexpr float Later = 0.06f;
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Base, Size, bInRecording, Rows = MoveTemp(Rows), WeakCamera, Done = MoveTemp(Done)](float) mutable
		{
			TArray<FColor> Pixels;
			if (USceneCaptureComponent2D* Camera = WeakCamera.Get())
			{
				if (FTextureRenderTargetResource* Resource = Camera->TextureTarget ? Camera->TextureTarget->GameThread_GetRenderTargetResource() : nullptr)
				{
					Resource->ReadPixels(Pixels);
				}
				Camera->DestroyComponent();
			}
			AsyncTask(ENamedThreads::AnyBackgroundThreadNormalTask, [Base, Size, bInRecording, Rows = MoveTemp(Rows), Pixels = MoveTemp(Pixels), Done = MoveTemp(Done)]() mutable
			{
				bool bSaved = bInRecording && FFileHelper::SaveStringToFile(Rows, *(Base + TEXT(".txt")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
				bool bPicture = Pixels.Num() == Size.X * Size.Y;
				if (bPicture)
				{
					for (FColor& Pixel : Pixels)
					{
						Pixel.A = 255;
					}
					bPicture = FImageUtils::SaveImageByExtension(*(Base + TEXT(".png")), FImageView(Pixels.GetData(), Size.X, Size.Y));
				}
				AsyncTask(ENamedThreads::GameThread, [Base, bSaved, bPicture, Done = MoveTemp(Done)]
				{
					UE_LOG(LogStratum, Log, TEXT("%s: text %d, picture %d"), *Base, bSaved, bPicture);
					Done(bSaved && bPicture);
				});
			});
			return false;
		}), Later);
	});
}
