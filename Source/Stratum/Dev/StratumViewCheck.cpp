#include "Dev/StratumViewCheck.h"

#include "Async/ParallelFor.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumSaveable.h"
#include "Core/StratumSaveGame.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "ImageUtils.h"
#include "Mechanisms/StratumSwitchable.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "ShaderCompiler.h"
#include "Stratum.h"
#include "UnrealClient.h"
#include "WorldPartition/WorldPartitionSubsystem.h"

namespace StratumViewCheck
{
	/** Turned by this many pixels. The second picture stays in place, but with another near plane. */
	const FVector2D Turns[] = { { 0.0, 0.0 }, { 0.0, 0.0 }, { 0.38, 0.12 }, { -0.14, 0.41 }, { 0.27, -0.33 } };
	constexpr int32 NumPictures = UE_ARRAY_COUNT(Turns);
	constexpr float EyeHeight = 72.f;
	constexpr int32 Cell = 16;

	int32 Brightness(const FColor& C)
	{
		return (C.R * 54 + C.G * 183 + C.B * 19) >> 8;
	}
}

bool UStratumViewCheck::ShouldCreateSubsystem(UObject* Outer) const
{
	FString Value;
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && FParse::Value(FCommandLine::Get(), TEXT("StratumViews="), Value) && Super::ShouldCreateSubsystem(Outer);
}

void UStratumViewCheck::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	FParse::Value(FCommandLine::Get(), TEXT("StratumViews="), Label);
	FString File;
	FParse::Value(FCommandLine::Get(), TEXT("StratumViewsFile="), File);
	ReadViews(FPaths::ProjectDir() / File);
	NearPlane = GNearClippingPlane;
	Output = TEXT("time,x,y,z,yaw,pitch,fighting_cells,shimmer_mean,shimmer_p99,shimmer_share,noise_mean,noise_p99\n");

	for (const TCHAR* Name : { TEXT("r.VSync"), TEXT("t.MaxFPS") })
	{
		IConsoleManager::Get().FindConsoleVariable(Name)->Set(0, ECVF_SetByCode);
	}
	ACameraActor* NewCamera = InWorld.SpawnActor<ACameraActor>();
	NewCamera->GetCameraComponent()->SetFieldOfView(90.f);
	NewCamera->GetCameraComponent()->SetConstraintAspectRatio(false);
	Camera = NewCamera;
	bHoles = FParse::Param(FCommandLine::Get(), TEXT("StratumViewsHoles"));
	if (bHoles)
	{
		DepthPicture = NewObject<UTextureRenderTarget2D>(this);
		DepthPicture->RenderTargetFormat = RTF_R32f;
		DepthPicture->ClearColor = FLinearColor::Black;
		DepthPicture->InitAutoFormat(1280, 720);
		DepthPicture->UpdateResourceImmediate(true);
		DepthCamera = NewObject<USceneCaptureComponent2D>(NewCamera);
		DepthCamera->SetupAttachment(NewCamera->GetCameraComponent());
		DepthCamera->CaptureSource = ESceneCaptureSource::SCS_SceneDepth;
		DepthCamera->TextureTarget = DepthPicture;
		DepthCamera->FOVAngle = 90.f;
		DepthCamera->bCaptureEveryFrame = false;
		DepthCamera->bCaptureOnMovement = false;
		DepthCamera->RegisterComponent();
	}
	PictureHandle = UGameViewportClient::OnScreenshotCaptured().AddUObject(this, &UStratumViewCheck::OnPicture);
	if (Views.IsEmpty())
	{
		UE_LOG(LogStratum, Error, TEXT("View check: no views in %s"), *File);
	}
}

void UStratumViewCheck::Deinitialize()
{
	UGameViewportClient::OnScreenshotCaptured().Remove(PictureHandle);
	Super::Deinitialize();
}

void UStratumViewCheck::ReadViews(const FString& File)
{
	double Every = 1.5;
	FParse::Value(FCommandLine::Get(), TEXT("StratumViewsEvery="), Every);
	TArray<double> At;
	FString AtText;
	if (FParse::Value(FCommandLine::Get(), TEXT("StratumViewsAt="), AtText, false))
	{
		TArray<FString> Parts;
		AtText.ParseIntoArray(Parts, TEXT(","));
		for (const FString& Part : Parts)
		{
			At.Add(FCString::Atod(*Part));
		}
		bSaveAll = true;
	}
	int32 Part = 1, Count = 1;
	FString PartText, PartLeft, PartRight;
	if (FParse::Value(FCommandLine::Get(), TEXT("StratumViewsPart="), PartText) && PartText.Split(TEXT("/"), &PartLeft, &PartRight))
	{
		Part = FCString::Atoi(*PartLeft);
		Count = FMath::Max(FCString::Atoi(*PartRight), 1);
	}

	TArray<FString> Rows;
	FFileHelper::LoadFileToStringArray(Rows, *File);
	FView Next;
	double LastTime = -100.0;
	int32 Number = 0, NextAt = 0;
	for (int32 i = 1; i < Rows.Num(); ++i)
	{
		TArray<FString> Fields;
		Rows[i].ParseIntoArray(Fields, TEXT(","), false);
		if (Fields.Num() < 11)
		{
			continue;
		}
		if (!Fields[9].IsEmpty())
		{
			Next.Events.Emplace(Fields[9], Fields[10]);
			continue;
		}
		Next.Time = FCString::Atod(*Fields[0]);
		Next.Eyes = FVector(FCString::Atod(*Fields[1]), FCString::Atod(*Fields[2]), FCString::Atod(*Fields[3]) + StratumViewCheck::EyeHeight);
		Next.Rotation = FRotator(FCString::Atod(*Fields[5]), FCString::Atod(*Fields[4]), 0.0);
		const bool bSame = !Views.IsEmpty() && FVector::Dist(Next.Eyes, Views.Last().Eyes) < 30.0 && Next.Rotation.Equals(Views.Last().Rotation, 4.0);
		if (At.IsEmpty() ? Next.Time - LastTime < Every || bSame : !At.IsValidIndex(NextAt) || Next.Time < At[NextAt])
		{
			continue;
		}
		++NextAt;
		LastTime = Next.Time;
		Next.bMeasured = Number++ % Count == Part - 1;
		Views.Add(Next);
		Next.Events.Reset();
	}
}

void UStratumViewCheck::ApplyEvents(const FView& View) const
{
	for (const TPair<FString, FString>& Event : View.Events)
	{
		FString Name = Event.Value;
		const bool bMover = Event.Key == TEXT("Mover");
		const bool bEnd = Name.RemoveFromEnd(TEXT(" to end"));
		Name.RemoveFromEnd(TEXT(" to start"));
		if (!bMover && Event.Key != TEXT("Lights"))
		{
			continue;
		}
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (Stratum::GetLabel(*It) != Name)
			{
				continue;
			}
			if (IStratumSaveable* Saveable = bMover ? Cast<IStratumSaveable>(*It) : nullptr)
			{
				FStratumActorState State;
				State.bOn = bEnd;
				Saveable->LoadState(State);
			}
			else if (IStratumSwitchable* Switchable = bMover ? nullptr : Cast<IStratumSwitchable>(*It))
			{
				Switchable->ApplyAction(EStratumControlAction::PowerOn);
			}
		}
	}
}

void UStratumViewCheck::Aim(int32 Index) const
{
	const FVector2D Turn = StratumViewCheck::Turns[FMath::Max(Index, 0)] * PixelAngle;
	const FView& View = Views[ViewIndex];
	Camera->SetActorLocationAndRotation(View.Eyes, View.Rotation + FRotator(Turn.Y, Turn.X, 0.0));
	GNearClippingPlane = Index == 1 ? NearPlane * 0.73f : NearPlane;
}

void UStratumViewCheck::Tick(float DeltaTime)
{
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (bDone || !PC || !Camera.IsValid() || !GEngine->GameViewport)
	{
		return;
	}
	if (ViewIndex >= Views.Num())
	{
		Finish();
		return;
	}
	if (PC->GetViewTarget() != Camera.Get())
	{
		PC->SetViewTarget(Camera.Get());
	}
	if (ViewIndex == 0 && Picture < 0 && Frames == 0)
	{
		Settle = 120;	// the first view also waits for shaders and textures
	}
	if (GShaderCompilingManager && GShaderCompilingManager->IsCompiling())
	{
		Frames = 0;
	}

	if (Picture < 0 && Frames == 30)
	{
		// Another place takes as long as the disk needs, no matter how fast the frames go by.
		constexpr double LongestWait = 40.0;
		UWorldPartitionSubsystem* Streaming = UWorld::GetSubsystem<UWorldPartitionSubsystem>(GetWorld());
		if (Streaming && !Streaming->IsAllStreamingCompleted() && FPlatformTime::Seconds() - ViewStart < LongestWait)
		{
			return;
		}
	}

	++Frames;
	if (Picture < 0)
	{
		if (Frames == 1)
		{
			ViewStart = FPlatformTime::Seconds();
			GetWorld()->GetWorldSettings()->SetTimeDilation(1.f);
			ApplyEvents(Views[ViewIndex]);
			Aim(0);
			if (const APawn* Pawn = Views[ViewIndex].bMeasured ? PC->GetPawn() : nullptr)
			{
				// Always right behind the view: a large map only shows what belongs to the place where the player is
				const FVector Behind = Views[ViewIndex].Eyes - 60.0 * FRotator(0.0, Views[ViewIndex].Rotation.Yaw, 0.0).Vector();
				const bool bFar = FVector::Dist(Pawn->GetActorLocation(), Behind) > 2000.0;
				if (Stratum::TakePlayerAlong(GetWorld(), Behind, Views[ViewIndex].Eyes, Views[ViewIndex].Rotation) && bFar)
				{
					Settle = FMath::Max(Settle, 60);	// another place may have to be shown
				}
			}
			if (!Views[ViewIndex].bMeasured)
			{
				++ViewIndex;
				Frames = 0;
			}
		}
		else if (Frames > Settle && bHoles)
		{
			Settle = 6;
			Frames = 0;
			if (FindHoles())
			{
				Picture = 0;
			}
			else
			{
				++ViewIndex;
			}
		}
		else if (Frames > Settle)
		{
			// Almost standing still: a real pause would also stop the camera.
			GetWorld()->GetWorldSettings()->SetTimeDilation(0.0001f);
			FVector2D ViewSize;
			GEngine->GameViewport->GetViewportSize(ViewSize);
			PixelAngle = FMath::RadiansToDegrees(FMath::Atan(2.0 / FMath::Max(ViewSize.X, 1.0)));
			Pictures.Reset();
			Picture = 0;
			Frames = 0;
			Settle = 12;
			Aim(0);
		}
		return;
	}

	if (!bWaiting && Frames >= 3)
	{
		bWaiting = true;
		FScreenshotRequest::RequestScreenshot(false);
	}
}

void UStratumViewCheck::OnPicture(int32 Width, int32 Height, const TArray<FColor>& Pixels)
{
	if (!bWaiting)
	{
		return;
	}
	bWaiting = false;
	Size = FIntPoint(Width, Height);
	Frames = 0;
	if (bHoles)
	{
		SaveHoles(Pixels);
		Picture = -1;
		++ViewIndex;
		return;
	}
	Pictures.Add(Pixels);
	if (++Picture < StratumViewCheck::NumPictures)
	{
		Aim(Picture);
		return;
	}
	Measure();
	Picture = -1;
	++ViewIndex;
}

void UStratumViewCheck::Measure()
{
	using namespace StratumViewCheck;
	const int32 Num = Size.X * Size.Y;
	const FView& View = Views[ViewIndex];

	// Two surfaces in one place: the share of changed pixels per cell, so single pixels of an edge don't count.
	const FIntPoint Cells(Size.X / Cell, Size.Y / Cell);
	TArray<uint8> Fighting;
	Fighting.SetNumZeroed(Cells.X * Cells.Y);
	ParallelFor(Cells.Y, [&](int32 CellY)
	{
		for (int32 CellX = 0; CellX < Cells.X; ++CellX)
		{
			int32 Changed = 0;
			for (int32 Y = CellY * Cell; Y < (CellY + 1) * Cell; ++Y)
			{
				for (int32 X = CellX * Cell; X < (CellX + 1) * Cell; ++X)
				{
					const FColor& A = Pictures[0][Y * Size.X + X];
					const FColor& B = Pictures[1][Y * Size.X + X];
					Changed += FMath::Max3(FMath::Abs(A.R - B.R), FMath::Abs(A.G - B.G), FMath::Abs(A.B - B.B)) > 5;
				}
			}
			Fighting[CellY * Cells.X + CellX] = Changed >= 5;
		}
	});
	int32 FightingCells = 0;
	for (uint8 Value : Fighting)
	{
		FightingCells += Value;
	}

	// Shimmer: how much a pixel changes over the turned pictures, as a standard deviation in steps of 1/255.
	TArray<uint8> Shimmer;
	Shimmer.SetNumUninitialized(Num);
	ParallelFor(Size.Y, [&](int32 Y)
	{
		for (int32 i = Y * Size.X; i < (Y + 1) * Size.X; ++i)
		{
			float Sum = 0.f, Squares = 0.f;
			for (int32 k = 1; k < NumPictures; ++k)
			{
				const float Value = Brightness(Pictures[k][i]);
				Sum += Value;
				Squares += Value * Value;
			}
			const float Mean = Sum / (NumPictures - 1);
			Shimmer[i] = FMath::Min(FMath::RoundToInt32(8.f * FMath::Sqrt(FMath::Max(Squares / (NumPictures - 1) - Mean * Mean, 0.f))), 255);
		}
	});
	int64 Histogram[256] = {};
	int64 Total = 0;
	for (uint8 Value : Shimmer)
	{
		++Histogram[Value];
		Total += Value;
	}
	int32 P99 = 255;
	for (int64 Above = 0; P99 > 0 && (Above += Histogram[P99]) < Num / 100; --P99) {}

	// Noise: the same for areas of 4 x 4 pixels. A clean edge that moves by a fraction of a pixel hardly changes them, a wall whose parts
	// are smaller than a pixel does. So this can also compare pictures of different sharpness.
	constexpr int32 Area = 4;
	const FIntPoint Areas(Size.X / Area, Size.Y / Area);
	TArray<float> Noise;
	Noise.SetNumUninitialized(Areas.X * Areas.Y);
	ParallelFor(Areas.Y, [&](int32 AreaY)
	{
		for (int32 AreaX = 0; AreaX < Areas.X; ++AreaX)
		{
			float Sum = 0.f, Squares = 0.f;
			for (int32 k = 1; k < NumPictures; ++k)
			{
				int32 Value = 0;
				for (int32 i = 0; i < Area * Area; ++i)
				{
					Value += Brightness(Pictures[k][(AreaY * Area + i / Area) * Size.X + AreaX * Area + i % Area]);
				}
				const float Mean = float(Value) / (Area * Area);
				Sum += Mean;
				Squares += Mean * Mean;
			}
			const float Mean = Sum / (NumPictures - 1);
			Noise[AreaY * Areas.X + AreaX] = FMath::Sqrt(FMath::Max(Squares / (NumPictures - 1) - Mean * Mean, 0.f));
		}
	});
	double NoiseTotal = 0.0;
	for (float Value : Noise)
	{
		NoiseTotal += Value;
	}
	Noise.Sort();

	int64 Strong = 0;
	for (int32 i = 32; i < 256; ++i)
	{
		Strong += Histogram[i];
	}
	Output += FString::Printf(TEXT("%.2f,%.0f,%.0f,%.0f,%.1f,%.1f,%d,%.3f,%.2f,%.4f,%.3f,%.2f\n"), View.Time, View.Eyes.X, View.Eyes.Y, View.Eyes.Z, View.Rotation.Yaw,
		View.Rotation.Pitch, FightingCells, Total / 8.0 / Num, P99 / 8.0, double(Strong) / Num, NoiseTotal / Noise.Num(), Noise[Noise.Num() * 99 / 100]);

	if (!bSaveAll && FightingCells == 0)
	{
		return;
	}
	const FString Base = FPaths::ProjectSavedDir() / TEXT("ViewChecks") / Label / FString::Printf(TEXT("%06.2f"), View.Time);
	const auto Save = [this, &Base](const TCHAR* Suffix, const TArray<FColor>& Pixels)
	{
		FImageUtils::SaveImageByExtension(*(Base + Suffix + TEXT(".png")), FImageView(Pixels.GetData(), Size.X, Size.Y));
	};
	for (TArray<FColor>& Pixels : Pictures)
	{
		for (FColor& Pixel : Pixels)
		{
			Pixel.A = 255;
		}
	}
	if (bSaveAll)
	{
		Save(TEXT(""), Pictures[0]);
		TArray<FColor> Heat;
		Heat.SetNumUninitialized(Num);
		for (int32 i = 0; i < Num; ++i)
		{
			Heat[i] = FColor(FMath::Min(Shimmer[i] * 2, 255), FMath::Max(Shimmer[i] - 128, 0) * 2, 0);
		}
		Save(TEXT("_shimmer"), Heat);
	}
	if (FightingCells > 0)
	{
		NameFighters(Fighting, Cells);
		if (bSaveAll)
		{
			Save(TEXT("_b"), Pictures[1]);
		}
		TArray<FColor> Marked = Pictures[0];
		for (int32 CellY = 0; CellY < Cells.Y; ++CellY)
		{
			for (int32 CellX = 0; CellX < Cells.X; ++CellX)
			{
				if (!Fighting[CellY * Cells.X + CellX])
				{
					continue;
				}
				for (int32 k = 0; k < Cell; ++k)
				{
					for (const FIntPoint& P : { FIntPoint(k, 0), FIntPoint(k, Cell - 1), FIntPoint(0, k), FIntPoint(Cell - 1, k) })
					{
						Marked[(CellY * Cell + P.Y) * Size.X + CellX * Cell + P.X] = FColor(255, 0, 90);
					}
				}
			}
		}
		Save(TEXT("_fighting"), Marked);
	}
}

void UStratumViewCheck::NameFighters(const TArray<uint8>& Fighting, const FIntPoint& Cells)
{
	struct FFound
	{
		int32 Count = 0;
		FVector Location = FVector::ZeroVector;
	};
	TMap<FString, FFound> Found;
	const FView& View = Views[ViewIndex];
	const FRotationMatrix Axes(View.Rotation);
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumViewCheck), true);
	for (int32 i = 0; i < Fighting.Num(); ++i)
	{
		if (!Fighting[i])
		{
			continue;
		}
		const double X = ((i % Cells.X + 0.5) * StratumViewCheck::Cell / Size.X - 0.5) * 2.0;
		const double Y = (0.5 - (i / Cells.X + 0.5) * StratumViewCheck::Cell / Size.Y) * 2.0 * Size.Y / Size.X;
		const FVector Direction = Axes.GetUnitAxis(EAxis::X) + Axes.GetUnitAxis(EAxis::Y) * X + Axes.GetUnitAxis(EAxis::Z) * Y;
		FHitResult Hit;
		const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, View.Eyes, View.Eyes + Direction * 200000.0, ECC_Visibility, Params);
		const UStaticMeshComponent* Mesh = Cast<UStaticMeshComponent>(Hit.GetComponent());
		FFound& Entry = Found.FindOrAdd(bHit ? FString::Printf(TEXT("%s,%s,%d"), *Stratum::GetLabel(Hit.GetActor()),
			Mesh && Mesh->GetStaticMesh() ? *Mesh->GetStaticMesh()->GetName() : TEXT("-"), Hit.Item) : TEXT("nothing,-,-1"));
		if (Entry.Count++ == 0)
		{
			Entry.Location = Hit.ImpactPoint;
		}
	}
	Found.ValueSort([](const FFound& A, const FFound& B) { return A.Count > B.Count; });
	for (const TPair<FString, FFound>& Entry : Found)
	{
		Fighters += FString::Printf(TEXT("%.2f,%d,%s,%.0f,%.0f,%.0f\n"), View.Time, Entry.Value.Count, *Entry.Key, Entry.Value.Location.X, Entry.Value.Location.Y, Entry.Value.Location.Z);
	}
}

bool UStratumViewCheck::FindHoles()
{
	/** Further than any wall one can see here, and how near something around the spot has to be. */
	constexpr float Nothing = 60000.f;
	constexpr float Near = 25000.f;
	/** Larger ones are meant to be there. */
	constexpr double LargestShare = 0.004;

	DepthCamera->CaptureScene();
	const FIntPoint Pixels(DepthPicture->SizeX, DepthPicture->SizeY);
	TArray<FLinearColor> Depth;
	if (!DepthPicture->GameThread_GetRenderTargetResource()->ReadLinearColorPixels(Depth) || Depth.Num() != Pixels.X * Pixels.Y)
	{
		UE_LOG(LogStratum, Error, TEXT("View check: no picture of the depth"));
		return false;
	}
	const auto IsNothing = [&Depth](int32 i) { return Depth[i].R <= 0.f || Depth[i].R > Nothing; };

	const FView& View = Views[ViewIndex];
	const FRotationMatrix Axes(View.Rotation);
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumViewHoles), true);
	HoleBoxes.Reset();
	TBitArray<> Done(false, Depth.Num());
	TArray<int32> Open;
	for (int32 First = 0; First < Depth.Num(); ++First)
	{
		if (Done[First] || !IsNothing(First))
		{
			continue;
		}
		Done[First] = true;
		Open.Reset();
		Open.Add(First);
		FBox2D Box(ForceInit);
		float Closest = Nothing;
		int32 ClosestAt = First, Around = 0, AroundNear = 0;
		bool bAtEdge = false;
		for (int32 k = 0; k < Open.Num(); ++k)
		{
			const FIntPoint P(Open[k] % Pixels.X, Open[k] / Pixels.X);
			Box += FVector2D(P);
			for (const FIntPoint& Step : { FIntPoint(1, 0), FIntPoint(-1, 0), FIntPoint(0, 1), FIntPoint(0, -1) })
			{
				const FIntPoint Next = P + Step;
				if (Next.X < 0 || Next.Y < 0 || Next.X >= Pixels.X || Next.Y >= Pixels.Y)
				{
					bAtEdge = true;
					continue;
				}
				const int32 i = Next.Y * Pixels.X + Next.X;
				if (IsNothing(i))
				{
					if (!Done[i])
					{
						Done[i] = true;
						Open.Add(i);
					}
					continue;
				}
				++Around;
				AroundNear += Depth[i].R < Near;
				if (Depth[i].R < Closest)
				{
					Closest = Depth[i].R;
					ClosestAt = i;
				}
			}
		}
		if (bAtEdge || Open.Num() > LargestShare * Depth.Num() || AroundNear * 10 < Around * 9)
		{
			continue;
		}
		const double X = ((ClosestAt % Pixels.X + 0.5) / Pixels.X - 0.5) * 2.0;
		const double Y = (0.5 - (ClosestAt / Pixels.X + 0.5) / Pixels.Y) * 2.0 * Pixels.Y / Pixels.X;
		const FVector Way = (Axes.GetUnitAxis(EAxis::X) + Axes.GetUnitAxis(EAxis::Y) * X + Axes.GetUnitAxis(EAxis::Z) * Y) * Closest;
		FHitResult Hit;
		GetWorld()->LineTraceSingleByChannel(Hit, View.Eyes, View.Eyes + Way * 1.02, ECC_Visibility, Params);
		const UStaticMeshComponent* Mesh = Cast<UStaticMeshComponent>(Hit.GetComponent());
		const FVector At = View.Eyes + Way;
		Holes += FString::Printf(TEXT("%.2f,%d,%.0f,%s,%s,%d,%.0f,%.0f,%.0f\n"), View.Time, Open.Num(), Closest, *Stratum::GetLabel(Hit.GetActor()),
			Mesh && Mesh->GetStaticMesh() ? *Mesh->GetStaticMesh()->GetName() : TEXT("-"), Hit.Item, At.X, At.Y, At.Z);
		HoleBoxes.Add(FBox2D(Box.Min / FVector2D(Pixels), (Box.Max + 1.0) / FVector2D(Pixels)));
	}
	return !HoleBoxes.IsEmpty();
}

void UStratumViewCheck::SaveHoles(const TArray<FColor>& Pixels)
{
	TArray<FColor> Marked = Pixels;
	for (FColor& Pixel : Marked)
	{
		Pixel.A = 255;
	}
	const auto Set = [this, &Marked](int32 X, int32 Y)
	{
		if (X >= 0 && Y >= 0 && X < Size.X && Y < Size.Y)
		{
			Marked[Y * Size.X + X] = FColor(255, 0, 90);
		}
	};
	for (const FBox2D& Box : HoleBoxes)
	{
		constexpr int32 Beside = 8;
		const FIntPoint A(FMath::FloorToInt32(Box.Min.X * Size.X) - Beside, FMath::FloorToInt32(Box.Min.Y * Size.Y) - Beside);
		const FIntPoint B(FMath::CeilToInt32(Box.Max.X * Size.X) + Beside, FMath::CeilToInt32(Box.Max.Y * Size.Y) + Beside);
		for (int32 X = A.X; X <= B.X; ++X)
		{
			Set(X, A.Y);
			Set(X, B.Y);
		}
		for (int32 Y = A.Y; Y <= B.Y; ++Y)
		{
			Set(A.X, Y);
			Set(B.X, Y);
		}
	}
	const FString Path = FPaths::ProjectSavedDir() / TEXT("ViewChecks") / Label / FString::Printf(TEXT("%07.2f_holes.png"), Views[ViewIndex].Time);
	FImageUtils::SaveImageByExtension(*Path, FImageView(Marked.GetData(), Size.X, Size.Y));
}

void UStratumViewCheck::Finish()
{
	if (bHoles)
	{
		FFileHelper::SaveStringToFile(TEXT("time,pixels,distance,actor,mesh,instance,x,y,z\n") + Holes, *(FPaths::ProjectSavedDir() / TEXT("ViewChecks") / Label + TEXT("_holes.csv")));
	}
	FFileHelper::SaveStringToFile(TEXT("time,cells,actor,mesh,instance,x,y,z\n") + Fighters, *(FPaths::ProjectSavedDir() / TEXT("ViewChecks") / Label + TEXT("_fighters.csv")));
	bDone = true;
	GNearClippingPlane = NearPlane;
	FFileHelper::SaveStringToFile(Output, *(FPaths::ProjectSavedDir() / TEXT("ViewChecks") / Label + TEXT(".csv")));
	UE_LOG(LogStratum, Display, TEXT("View check %s: done, %dx%d"), *Label, Size.X, Size.Y);
	FPlatformMisc::RequestExit(false);
}
