#include "Dev/StratumBounceTrial.h"

#include "Components/LocalLightComponent.h"
#include "Components/MeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneCaptureComponentCube.h"
#include "Components/SkyLightComponent.h"
#include "Components/SphereReflectionCaptureComponent.h"
#include "Engine/Engine.h"
#include "Engine/SceneCaptureCube.h"
#include "Engine/TextureRenderTargetCube.h"
#include "Engine/VolumeTexture.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"
#include "Stratum.h"
#include "TextureResource.h"
#include "UObject/Package.h"
#include "World/StratumAtmosphere.h"

namespace
{
	TAutoConsoleVariable<int32> CVarBounce(TEXT("stratum.Bounce"), 0,
		TEXT("Trial, not part of the game. Light that bounces: 0 none, 1 weak lights where lamps shine at, 2 light from everywhere out of a picture of the place, 3 baked into a volume."));
	TAutoConsoleVariable<float> CVarBounceScale(TEXT("stratum.BounceScale"), 1.f, TEXT("Makes the light of stratum.Bounce stronger or weaker."));

	TAutoConsoleVariable<float> CVarBounceAmbient(TEXT("stratum.BounceAmbient"), 0.35f,
		TEXT("Share of the light from everywhere that is left with stratum.Bounce 1 and 3. It makes shadows flat, so without less of it nothing bounces visibly."));

	/** Surfaces are so dark here that the true amount cannot be seen. Weak lights, picture of the place, volume. */
	constexpr float Stronger[] = { 1.f, 4.f, 1.3f, 5.f };
	float GetScale(int32 Mode)
	{
		return CVarBounceScale.GetValueOnGameThread() * Stronger[FMath::Clamp(Mode, 0, 3)];
	}

	/** Share of the light that surfaces give back. Concrete, rust and paint of this world are dark. */
	constexpr float Albedo = 0.3f;

	FString GetFolder()
	{
		return FPaths::ProjectSavedDir() / TEXT("Bounce");
	}

#if !UE_BUILD_SHIPPING
	FAutoConsoleCommandWithWorldAndArgs BakeCommand(TEXT("stratum.BounceBake"), TEXT("Name MinX MinY MinZ MaxX MaxY MaxZ Step, in cm of the map"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UStratumBounceTrial* Trial = World ? World->GetSubsystem<UStratumBounceTrial>() : nullptr;
		if (Trial && Args.Num() == 8)
		{
			auto At = [&Args](int32 i) { return FVector(FCString::Atod(*Args[i]), FCString::Atod(*Args[i + 1]), FCString::Atod(*Args[i + 2])); };
			Trial->Bake(Args[0], FBox(At(1), At(4)), FCString::Atod(*Args[7]));
		}
	}));

	FAutoConsoleCommandWithWorld ListCommand(TEXT("stratum.BounceList"), TEXT("Adds the materials around the eyes to Saved/Bounce/materials.txt"),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
	{
		if (const UStratumBounceTrial* Trial = World ? World->GetSubsystem<UStratumBounceTrial>() : nullptr)
		{
			Trial->ListMaterials();
		}
	}));
#endif
}

bool UStratumBounceTrial::ShouldCreateSubsystem(UObject* Outer) const
{
#if UE_BUILD_SHIPPING
	return false;
#else
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && Super::ShouldCreateSubsystem(Outer);
#endif
}

bool UStratumBounceTrial::GetEyes(FVector& Out) const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC)
	{
		return false;
	}
	FRotator Rotation;
	PC->GetPlayerViewPoint(Out, Rotation);
	return true;
}

void UStratumBounceTrial::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (NextProbe != INDEX_NONE)
	{
		BakeSome();
		return;
	}

	const int32 Wanted = CVarBounce.GetValueOnGameThread();
	if (Wanted != Mode)
	{
		Clear();
		Mode = Wanted;
		NextLook = 0.f;
		UE_LOG(LogStratum, Log, TEXT("Bounce: way %d"), Mode);
	}
	NextLook -= DeltaTime;
	FVector Eyes;
	if (Mode <= 0 || NextLook > 0.f || !GetEyes(Eyes))
	{
		return;
	}
	NextLook = 0.5f;
	if (TakeSky() && Mode != 2)
	{
		Sky->SetIntensity(SkyIntensity * CVarBounceAmbient.GetValueOnGameThread());
	}
	switch (Mode)
	{
	case 1: UpdateFills(Eyes); break;
	case 2: UpdateSky(Eyes); break;
	default: UpdateVolume(Eyes); break;
	}
}

void UStratumBounceTrial::Clear()
{
	for (UPointLightComponent* Fill : Fills)
	{
		if (Fill)
		{
			Fill->DestroyComponent();
		}
	}
	Fills.Reset();
	LampsHash = 0;

	if (Sky)
	{
		Sky->SetIntensity(SkyIntensity);
		Sky->SetLightColor(SkyColor);
		Sky->SourceType = SLS_SpecifiedCubemap;
		Sky->SetCaptureIsDirty();
		Sky = nullptr;
	}

	for (const FSwapped& Each : Swapped)
	{
		if (Each.Mesh.IsValid())
		{
			Each.Mesh->SetMaterial(Each.Slot, Each.Before.Get());
		}
	}
	Swapped.Reset();
	Seen.Reset();
	Copies.Reset();
	Textures.Reset();
	Volumes.Reset();
	Shown = INDEX_NONE;
}

bool UStratumBounceTrial::TakeSky()
{
	for (TActorIterator<AStratumAtmosphere> It(GetWorld()); It && !Sky; ++It)
	{
		Sky = It->FindComponentByClass<USkyLightComponent>();
		if (Sky)
		{
			SkyIntensity = Sky->Intensity;
			SkyColor = FLinearColor(Sky->LightColor);
			SkyFrom = FVector(TNumericLimits<float>::Max());
		}
	}
	return Sky != nullptr;
}

void UStratumBounceTrial::UpdateFills(const FVector& Eyes)
{
	constexpr double Reach = 7000.0;
	constexpr int32 MaxFills = 24;

	struct FLamp
	{
		const ULocalLightComponent* Light;
		double Distance;
	};
	TArray<FLamp> Lamps;
	uint32 Hash = GetTypeHash(CVarBounceScale.GetValueOnGameThread());
	for (TObjectIterator<ULocalLightComponent> It; It; ++It)
	{
		const double Distance = FVector::Dist(It->GetComponentLocation(), Eyes);
		if (It->GetWorld() != GetWorld() || !It->IsRegistered() || !It->IsVisible() || !It->bAffectsWorld || It->Intensity <= 0.f || Distance > Reach + It->AttenuationRadius || Fills.Contains(*It))
		{
			continue;
		}
		Lamps.Add({ *It, Distance - It->AttenuationRadius });
	}
	Lamps.Sort([](const FLamp& A, const FLamp& B) { return A.Distance < B.Distance; });
	Lamps.SetNum(FMath::Min(Lamps.Num(), MaxFills));
	for (const FLamp& Lamp : Lamps)
	{
		Hash = HashCombine(Hash, HashCombine(PointerHash(Lamp.Light), GetTypeHash(FMath::RoundToInt32(Lamp.Light->Intensity * 4.f))));
	}
	if (Hash == LampsHash)
	{
		return;
	}
	LampsHash = Hash;
	for (UPointLightComponent* Fill : Fills)
	{
		Fill->DestroyComponent();
	}
	Fills.Reset();

	AActor* Owner = nullptr;
	for (TActorIterator<AStratumAtmosphere> It(GetWorld()); It; ++It)
	{
		Owner = *It;
	}
	if (!Owner)
	{
		return;
	}
	for (const FLamp& Lamp : Lamps)
	{
		// Where its light falls: the middle of what 32 rays hit, weighted by how much each spot gives back into the room
		const FVector From = Lamp.Light->GetComponentLocation();
		constexpr int32 Rays = 32;
		FVector Middle = FVector::ZeroVector;
		double Weight = 0.0, Far = 0.0;
		int32 Hits = 0;
		for (int32 i = 0; i < Rays; ++i)
		{
			const double Z = 1.0 - 2.0 * (i + 0.5) / Rays, Around = i * UE_DOUBLE_GOLDEN_RATIO * UE_DOUBLE_TWO_PI, Flat = FMath::Sqrt(1.0 - Z * Z);
			const FVector Way(Flat * FMath::Cos(Around), Flat * FMath::Sin(Around), Z);
			FHitResult Hit;
			// Not from the lamp itself: its housing may be solid
			if (!GetWorld()->LineTraceSingleByChannel(Hit, From + Way * 30.0, From + Way * double(Lamp.Light->AttenuationRadius), ECC_Visibility))
			{
				continue;
			}
			const double Share = 1.0 / FMath::Square(FMath::Max(Hit.Distance, 100.0) / 100.0);
			++Hits;
			Middle += (Hit.ImpactPoint + Hit.ImpactNormal * FMath::Min(Hit.Distance * 0.8, 250.0)) * Share;
			Far += Hit.Distance * Share;
			Weight += Share;
		}
		if (Hits < 3)
		{
			continue;
		}
		const double Away = FMath::Max(Far / Weight, 150.0);
		UPointLightComponent* Fill = NewObject<UPointLightComponent>(Owner);
		Fill->SetMobility(EComponentMobility::Movable);
		Fill->SetWorldLocation(Middle / Weight);
		Fill->CastShadows = false;
		Fill->bUseInverseSquaredFalloff = false;		// no bright spot where it is
		Fill->LightFalloffExponent = 3.f;
		Fill->SpecularScale = 0.f;
		Fill->AttenuationRadius = float(FMath::Clamp(Away * 4.0, 600.0, 2500.0));
		Fill->Intensity = float(double(Lamp.Light->Intensity) * Albedo * Hits / Rays / FMath::Square(Away * 2.0 / 100.0)) * GetScale(1);
		Fill->LightColor = (Lamp.Light->GetLightColor() * FLinearColor(1.f, 0.95f, 0.88f)).ToFColor(true);
		Fill->VolumetricScatteringIntensity = 0.f;
		Fill->RegisterComponent();
		Fills.Add(Fill);
	}
	UE_LOG(LogStratum, Log, TEXT("Bounce: %d weak lights for %d lamps"), Fills.Num(), Lamps.Num());
}

void UStratumBounceTrial::UpdateSky(const FVector& Eyes)
{
	// The smallest one around the eyes, as for reflections. Without one the closest
	const USphereReflectionCaptureComponent* Best = nullptr;
	double BestScore = TNumericLimits<double>::Max();
	for (TObjectIterator<USphereReflectionCaptureComponent> It; It; ++It)
	{
		if (It->GetWorld() != GetWorld())
		{
			continue;
		}
		const double Distance = FVector::Dist(It->GetComponentLocation(), Eyes);
		const double Score = Distance < It->InfluenceRadius ? double(It->InfluenceRadius) : 1e6 + Distance;
		if (Score < BestScore)
		{
			Best = *It;
			BestScore = Score;
		}
	}
	if (!Best)
	{
		return;
	}
	if (!Sky)
	{
		return;
	}
	Sky->SetIntensity(GetScale(2));
	Sky->SetLightColor(FLinearColor::White);
	if (!SkyFrom.Equals(Best->GetComponentLocation()))
	{
		SkyFrom = Best->GetComponentLocation();
		Sky->SourceType = SLS_CapturedScene;
		Sky->SkyDistanceThreshold = 1.f;
		Sky->bLowerHemisphereIsBlack = false;
		Sky->SetWorldLocation(SkyFrom);
		Sky->MarkRenderStateDirty();
		Sky->RecaptureSky();
		UE_LOG(LogStratum, Log, TEXT("Bounce: picture from %s"), *SkyFrom.ToCompactString());
	}
}

void UStratumBounceTrial::Bake(const FString& Name, const FBox& Box, double Step)
{
	Clear();
	Mode = 0;
	Baking = FVolume();
	Baking.Name = Name;
	Baking.Min = Box.Min;
	Baking.Step = Step;
	const FVector Size = Box.GetSize() / Step;
	Baking.Size = FIntVector(FMath::CeilToInt32(Size.X) + 1, FMath::CeilToInt32(Size.Y) + 1, FMath::CeilToInt32(Size.Z) + 1);
	const int32 Num = Baking.Size.X * Baking.Size.Y * Baking.Size.Z;
	Baking.Light.Init(FVector4f::Zero(), Num * 3);
	Valid.Init(false, Num);
	NextProbe = 0;

	ASceneCaptureCube* Made = GetWorld()->SpawnActor<ASceneCaptureCube>(Box.Min, FRotator::ZeroRotator);
	USceneCaptureComponentCube* Capture = Made->GetCaptureComponentCube();
	UTextureRenderTargetCube* Target = NewObject<UTextureRenderTargetCube>(Capture);
	Target->Init(16, PF_FloatRGBA);
	Target->UpdateResourceImmediate(true);
	Capture->TextureTarget = Target;
	Capture->bCaptureEveryFrame = false;
	Capture->bCaptureOnMovement = false;
	Capture->CaptureSource = SCS_SceneColorHDR;
	Capture->ShowFlags.SetFog(false);
	Capture->ShowFlags.SetTranslucency(false);
	Capture->ShowFlags.SetSkeletalMeshes(false);
	Capture->ShowFlags.SetPostProcessing(false);
	Camera = Made;
	UE_LOG(LogStratum, Log, TEXT("Bounce: %s, %d probes, %d x %d x %d"), *Name, Num, Baking.Size.X, Baking.Size.Y, Baking.Size.Z);
}

void UStratumBounceTrial::BakeSome()
{
	USceneCaptureComponentCube* Capture = CastChecked<ASceneCaptureCube>(Camera)->GetCaptureComponentCube();
	const int32 Side = Capture->TextureTarget->SizeX;
	const double Until = FPlatformTime::Seconds() + 0.1;
	for (; NextProbe < Valid.Num() && FPlatformTime::Seconds() < Until; ++NextProbe)
	{
		const FIntVector At(NextProbe % Baking.Size.X, NextProbe / Baking.Size.X % Baking.Size.Y, NextProbe / (Baking.Size.X * Baking.Size.Y));
		const FVector Where = Baking.Min + FVector(At) * Baking.Step;
		if (GetWorld()->OverlapBlockingTestByChannel(Where, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(12.f)))
		{
			continue;
		}
		Capture->SetWorldLocation(Where);
		Capture->CaptureScene();
		FTextureRenderTargetResource* Resource = Capture->TextureTarget->GameThread_GetRenderTargetResource();
		FVector4d Sum[3] = { FVector4d::Zero(), FVector4d::Zero(), FVector4d::Zero() };
		double Around = 0.0;
		for (int32 Face = 0; Face < 6; ++Face)
		{
			TArray<FLinearColor> Pixels;
			Resource->ReadLinearColorPixels(Pixels, FReadSurfaceDataFlags(RCM_MinMax, ECubeFace(Face)));
			for (int32 i = 0; i < Pixels.Num(); ++i)
			{
				const double U = (i % Side + 0.5) / Side * 2.0 - 1.0, V = (i / Side + 0.5) / Side * 2.0 - 1.0;
				FVector Way;
				switch (Face)
				{
				case 0: Way = FVector(1, -V, -U); break;
				case 1: Way = FVector(-1, -V, U); break;
				case 2: Way = FVector(U, 1, V); break;
				case 3: Way = FVector(U, -1, -V); break;
				case 4: Way = FVector(U, -V, 1); break;
				default: Way = FVector(-U, -V, -1); break;
				}
				const double Long = Way.Size(), Angle = 4.0 / (Side * Side) / (Long * Long * Long);
				Way /= Long;
				Around += Angle;
				for (int32 c = 0; c < 3; ++c)
				{
					// What shines itself is there already as a light, it would count twice
					const double L = FMath::Clamp(double(Pixels[i].Component(c)), 0.0, 2.0) * Angle;
					Sum[c] += FVector4d(Way.X * L, Way.Y * L, Way.Z * L, L);
				}
			}
		}
		for (int32 c = 0; c < 3; ++c)
		{
			// What a white surface with a normal N gives back: W + dot(XYZ, N)
			const FVector4d All = Sum[c] / Around;
			Baking.Light[NextProbe * 3 + c] = FVector4f(float(All.X * 2.0), float(All.Y * 2.0), float(All.Z * 2.0), float(All.W));
		}
		Valid[NextProbe] = Sum[0].W + Sum[1].W + Sum[2].W > 0.0;
	}
	if (NextProbe >= Valid.Num())
	{
		FinishBake();
	}
}

void UStratumBounceTrial::FinishBake()
{
	Camera->Destroy();
	Camera = nullptr;
	NextProbe = INDEX_NONE;

	// Probes inside of walls take over what is beside them
	const int32 Found = Valid.FilterByPredicate([](bool b) { return b; }).Num();
	for (int32 Round = 0; Round < 3; ++Round)
	{
		const TArray<bool> Before = Valid;
		for (int32 i = 0; i < Valid.Num(); ++i)
		{
			if (Before[i])
			{
				continue;
			}
			const FIntVector At(i % Baking.Size.X, i / Baking.Size.X % Baking.Size.Y, i / (Baking.Size.X * Baking.Size.Y));
			FVector4f Sum[3] = { FVector4f::Zero(), FVector4f::Zero(), FVector4f::Zero() };
			int32 Num = 0;
			for (const FIntVector& Side : { FIntVector(1, 0, 0), FIntVector(-1, 0, 0), FIntVector(0, 1, 0), FIntVector(0, -1, 0), FIntVector(0, 0, 1), FIntVector(0, 0, -1) })
			{
				const FIntVector Next = At + Side;
				if (Next.X < 0 || Next.Y < 0 || Next.Z < 0 || Next.X >= Baking.Size.X || Next.Y >= Baking.Size.Y || Next.Z >= Baking.Size.Z)
				{
					continue;
				}
				const int32 k = Next.X + Baking.Size.X * (Next.Y + Baking.Size.Y * Next.Z);
				if (Before[k])
				{
					for (int32 c = 0; c < 3; ++c)
					{
						Sum[c] += Baking.Light[k * 3 + c];
					}
					++Num;
				}
			}
			if (Num)
			{
				for (int32 c = 0; c < 3; ++c)
				{
					Baking.Light[i * 3 + c] = Sum[c] / float(Num);
				}
				Valid[i] = true;
			}
		}
	}

	TArray<uint8> Bytes;
	FMemoryWriter Writer(Bytes);
	Writer << Baking.Min << Baking.Step << Baking.Size << Baking.Light;
	const FString Path = GetFolder() / Baking.Name + TEXT(".bin");
	FFileHelper::SaveArrayToFile(Bytes, *Path);
	UE_LOG(LogStratum, Log, TEXT("Bounce: %s baked, %d of %d probes saw light, %d KB"), *Path, Found, Valid.Num(), Bytes.Num() / 1024);
}

void UStratumBounceTrial::LoadVolumes()
{
	TArray<FString> Files;
	IFileManager::Get().FindFiles(Files, *(GetFolder() / TEXT("*.bin")), true, false);
	for (const FString& File : Files)
	{
		TArray<uint8> Bytes;
		if (FFileHelper::LoadFileToArray(Bytes, *(GetFolder() / File)))
		{
			FVolume& Volume = Volumes.AddDefaulted_GetRef();
			Volume.Name = File;
			FMemoryReader Reader(Bytes);
			Reader << Volume.Min << Volume.Step << Volume.Size << Volume.Light;
		}
	}
}

void UStratumBounceTrial::ShowVolume(const FVolume& Volume)
{
	Textures.Reset();
	for (int32 c = 0; c < 3; ++c)
	{
		UVolumeTexture* Texture = UVolumeTexture::CreateTransient(Volume.Size.X, Volume.Size.Y, Volume.Size.Z, PF_FloatRGBA);
		Texture->SRGB = false;
		Texture->Filter = TF_Bilinear;
		Texture->NeverStream = true;
		FTexture2DMipMap& Mip = Texture->GetPlatformData()->Mips[0];
		FFloat16Color* Out = static_cast<FFloat16Color*>(Mip.BulkData.Lock(LOCK_READ_WRITE));
		for (int32 i = 0; i < Volume.Light.Num() / 3; ++i)
		{
			const FVector4f& L = Volume.Light[i * 3 + c];
			Out[i] = FFloat16Color(FLinearColor(L.X, L.Y, L.Z, L.W));
		}
		Mip.BulkData.Unlock();
		Texture->UpdateResource();
		Textures.Add(Texture);
	}
}

void UStratumBounceTrial::UpdateVolume(const FVector& Eyes)
{
	if (Volumes.IsEmpty())
	{
		LoadVolumes();
	}
	const int32 Here = Volumes.IndexOfByPredicate([&Eyes](const FVolume& V) { return FBox(V.Min, V.Min + FVector(V.Size - FIntVector(1)) * V.Step).IsInside(Eyes); });
	if (Here == INDEX_NONE)
	{
		return;
	}
	const FVolume& Volume = Volumes[Here];
	if (Here != Shown)
	{
		ShowVolume(Volume);
		Copies.Reset();
		Seen.Reset();
		Shown = Here;
	}

	TSet<FString> Missing;
	const FBox Box = FBox(Volume.Min, Volume.Min + FVector(Volume.Size - FIntVector(1)) * Volume.Step).ExpandBy(500.0);
	for (TObjectIterator<UMeshComponent> It; It; ++It)
	{
		if (It->GetWorld() != GetWorld() || !It->IsRegistered() || Seen.Contains(*It) || !It->Bounds.GetBox().Intersect(Box))
		{
			continue;
		}
		Seen.Add(*It);
		for (int32 i = 0; i < It->GetNumMaterials(); ++i)
		{
			UMaterialInterface* Before = It->GetMaterial(i);
			if (!Before || Before->IsA<UMaterialInstance>())
			{
				continue;
			}
			TObjectPtr<UMaterialInstanceDynamic>& Copy = Copies.FindOrAdd(Before);
			if (!Copy)
			{
				const FString Name = TEXT("MB") + Before->GetName().RightChop(1);
				UMaterialInterface* Trial = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Stratum/Trial/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
				if (!Trial)
				{
					Missing.Add(Before->GetName());
					Copies.Remove(Before);
					continue;
				}
				Copy = UMaterialInstanceDynamic::Create(Trial, this);
				Copy->SetTextureParameterValue(TEXT("BounceRed"), Textures[0]);
				Copy->SetTextureParameterValue(TEXT("BounceGreen"), Textures[1]);
				Copy->SetTextureParameterValue(TEXT("BounceBlue"), Textures[2]);
				Copy->SetVectorParameterValue(TEXT("BounceMin"), FLinearColor(float(Volume.Min.X), float(Volume.Min.Y), float(Volume.Min.Z), float(Volume.Step)));
				Copy->SetVectorParameterValue(TEXT("BounceSize"), FLinearColor(float(Volume.Size.X), float(Volume.Size.Y), float(Volume.Size.Z), GetScale(3)));
			}
			Swapped.Add({ *It, i, Before });
			It->SetMaterial(i, Copy);
		}
	}
	if (!Missing.IsEmpty())
	{
		UE_LOG(LogStratum, Log, TEXT("Bounce: no copy of %s"), *FString::Join(Missing, TEXT(" ")));
	}
}

void UStratumBounceTrial::ListMaterials() const
{
	FVector Eyes;
	if (!GetEyes(Eyes))
	{
		return;
	}
	const FString Path = GetFolder() / TEXT("materials.txt");
	TArray<FString> Lines;
	FFileHelper::LoadFileToStringArray(Lines, *Path);
	TSet<FString> Names(Lines);
	for (TObjectIterator<UMeshComponent> It; It; ++It)
	{
		if (It->GetWorld() != GetWorld() || !It->IsRegistered() || It->Bounds.ComputeSquaredDistanceFromBoxToPoint(Eyes) > FMath::Square(4000.0))
		{
			continue;
		}
		for (int32 i = 0; i < It->GetNumMaterials(); ++i)
		{
			const UMaterial* Material = Cast<UMaterial>(It->GetMaterial(i));
			if (Material && Material->GetOutermost()->GetName().StartsWith(TEXT("/Game/")) && Material->GetBlendMode() == BLEND_Opaque && Material->GetShadingModels().HasShadingModel(MSM_DefaultLit))
			{
				Names.Add(Material->GetOutermost()->GetName());
			}
		}
	}
	Lines = Names.Array();
	Lines.Sort();
	FFileHelper::SaveStringArrayToFile(Lines, *Path);
	UE_LOG(LogStratum, Log, TEXT("Bounce: %d materials in %s"), Lines.Num(), *Path);
}
