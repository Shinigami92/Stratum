#include "Dev/StratumBounceBake.h"

#include "Components/SceneCaptureComponentCube.h"
#include "Engine/SceneCaptureCube.h"
#include "Engine/TextureRenderTargetCube.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryWriter.h"
#include "Stratum.h"
#include "TextureResource.h"

#if !UE_BUILD_SHIPPING
namespace
{
	FAutoConsoleCommandWithWorldAndArgs BakeCommand(TEXT("stratum.BounceBake"), TEXT("Name MinX MinY MinZ MaxX MaxY MaxZ Step, in cm of the map. stratum.Bounce has to be 0"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UStratumBounceBake* Baker = World ? World->GetSubsystem<UStratumBounceBake>() : nullptr;
		if (Baker && Args.Num() == 8)
		{
			auto At = [&Args](int32 i) { return FVector(FCString::Atod(*Args[i]), FCString::Atod(*Args[i + 1]), FCString::Atod(*Args[i + 2])); };
			Baker->Bake(Args[0], FBox(At(1), At(4)), FCString::Atod(*Args[7]));
		}
	}));
}
#endif

bool UStratumBounceBake::ShouldCreateSubsystem(UObject* Outer) const
{
#if UE_BUILD_SHIPPING
	return false;
#else
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && Super::ShouldCreateSubsystem(Outer);
#endif
}

void UStratumBounceBake::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (NextProbe != INDEX_NONE)
	{
		BakeSome();
	}
}

void UStratumBounceBake::Bake(const FString& Name, const FBox& Box, double Step)
{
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

void UStratumBounceBake::BakeSome()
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

void UStratumBounceBake::FinishBake()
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
	const FString Path = FPaths::ProjectSavedDir() / TEXT("Bounce") / Baking.Name + TEXT(".bin");
	FFileHelper::SaveArrayToFile(Bytes, *Path);
	UE_LOG(LogStratum, Log, TEXT("Bounce: %s baked, %d of %d probes saw light, %d KB"), *Path, Found, Valid.Num(), Bytes.Num() / 1024);
}
