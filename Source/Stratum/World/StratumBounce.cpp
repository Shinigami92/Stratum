#include "World/StratumBounce.h"

#include "Core/StratumRayTracing.h"
#include "Engine/TextureRenderTargetVolume.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "RHICommandList.h"
#include "RenderingThread.h"
#include "Serialization/MemoryReader.h"
#include "Stratum.h"
#include "TextureResource.h"
#include "World/StratumAtmosphere.h"

namespace
{
	TAutoConsoleVariable<bool> CVarBounce(TEXT("stratum.Bounce"), true, TEXT("Light that bounces off floors and walls, in the halls it was collected for."));

	/** Seconds until it is all there or gone. */
	constexpr float FadeTime = 1.5f;
	/** cm in one frame. Then the player was put somewhere else. */
	constexpr double Jump = 1500.0;
	/** Bytes of one point: four half floats. */
	constexpr int32 PointSize = sizeof(FFloat16Color);

	const TCHAR* CollectionPath = TEXT("/Game/Stratum/Greybox/MPC_Stratum");
	const TCHAR* TexturePath = TEXT("/Game/Stratum/Greybox/RT_Bounce");
}

const FIntVector UStratumBounce::MaxSize(64, 64, 32);

bool UStratumBounceVolume::ReadBake(const FString& File)
{
#if WITH_EDITOR
	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *File))
	{
		return false;
	}
	FVector NewMin;
	double NewStep = 0.0;
	FIntVector NewSize;
	TArray<FVector4f> Points;
	FMemoryReader Reader(Bytes);
	Reader << NewMin << NewStep << NewSize << Points;
	const FIntVector Max = UStratumBounce::MaxSize;
	const int32 Num = NewSize.X * NewSize.Y * NewSize.Z;
	if (Reader.IsError() || NewSize.X > Max.X || NewSize.Y > Max.Y || NewSize.Z > Max.Z || NewSize.GetMin() < 1 || NewStep <= 0.0 || Points.Num() != Num * 3)
	{
		return false;
	}
	Modify();
	Min = NewMin;
	Step = NewStep;
	Size = NewSize;
	Light.SetNumUninitialized(Num * 3 * PointSize);
	FFloat16Color* Out = reinterpret_cast<FFloat16Color*>(Light.GetData());
	for (int32 i = 0; i < Num; ++i)
	{
		for (int32 c = 0; c < 3; ++c)
		{
			const FVector4f& L = Points[i * 3 + c];
			Out[c * Num + i] = FFloat16Color(FLinearColor(L.X, L.Y, L.Z, L.W));
		}
	}
	return true;
#else
	return false;
#endif
}

bool UStratumBounce::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UStratumBounce::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	for (TActorIterator<AStratumAtmosphere> It(&InWorld); It; ++It)
	{
		if (!It->Bounces.IsEmpty())
		{
			Atmosphere = *It;
			break;
		}
	}
	if (Atmosphere.IsValid() && FPackageName::DoesPackageExist(CollectionPath) && FPackageName::DoesPackageExist(TexturePath))
	{
		Collection = LoadObject<UMaterialParameterCollection>(nullptr, CollectionPath);
		Texture = LoadObject<UTextureRenderTargetVolume>(nullptr, TexturePath);
	}
}

UStratumBounceVolume* UStratumBounce::FindVolume(const FVector& Eyes) const
{
	// With ray tracing light bounces by itself.
	if (!CVarBounce.GetValueOnGameThread() || StratumRayTracing::IsOn())
	{
		return nullptr;
	}
	// Whoever stands right at the border does not switch it on and off
	if (Shown && Shown->GetBox().ExpandBy(Shown->Step * 0.5).IsInside(Eyes))
	{
		return Shown;
	}
	for (UStratumBounceVolume* Volume : Atmosphere->Bounces)
	{
		if (Volume && Volume->GetBox().IsInside(Eyes))
		{
			return Volume;
		}
	}
	return nullptr;
}

void UStratumBounce::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!Collection || !Texture || !Atmosphere.IsValid() || !PC)
	{
		return;
	}
	FVector Eyes;
	FRotator Rotation;
	PC->GetPlayerViewPoint(Eyes, Rotation);
	const bool bAtOnce = FVector::DistSquared(Eyes, LastEyes) > FMath::Square(Jump);
	LastEyes = Eyes;

	UStratumBounceVolume* Wanted = FindVolume(Eyes);
	const float Before = Share;
	bool bNew = false;
	if (Wanted && Wanted != Shown && (Share <= 0.f || bAtOnce))
	{
		// Only one fits into the texture, so the last one has to be gone first
		Shown = Wanted;
		Fill(*Shown);
		bNew = true;
	}
	const float Goal = Wanted && Wanted == Shown ? 1.f : 0.f;
	Share = bAtOnce ? Goal : FMath::FInterpConstantTo(Share, Goal, DeltaTime, 1.f / FadeTime);
	if (bNew || Share != Before)
	{
		Apply();
	}
}

void UStratumBounce::Fill(const UStratumBounceVolume& Volume) const
{
	FTextureRenderTargetResource* Resource = Texture->GameThread_GetRenderTargetResource();
	const FIntVector Size = Volume.Size;
	if (!Resource || Size.GetMin() < 1 || Volume.GetLight().Num() != Size.X * Size.Y * Size.Z * 3 * PointSize)
	{
		UE_LOG(LogStratum, Warning, TEXT("%s cannot be shown"), *Volume.GetName());
		return;
	}
	ENQUEUE_RENDER_COMMAND(StratumBounceFill)([Resource, Size, Light = Volume.GetLight()](FRHICommandListImmediate& RHICmdList)
	{
		FRHITexture* Target = Resource->GetTextureRHI();
		if (!Target)
		{
			return;
		}
		const uint32 Row = Size.X * PointSize, Layer = Row * Size.Y;
		for (int32 c = 0; c < 3; ++c)
		{
			const FUpdateTextureRegion3D Region(FIntVector(0, 0, c * UStratumBounce::MaxSize.Z), FIntVector::ZeroValue, Size);
			RHICmdList.UpdateTexture3D(Target, 0, Region, Row, Layer, Light.GetData() + SIZE_T(c) * Layer * Size.Z);
		}
	});
	UE_LOG(LogStratum, Log, TEXT("Light that bounces: %s"), *Volume.GetName());
}

void UStratumBounce::Apply() const
{
	UMaterialParameterCollectionInstance* Values = GetWorld()->GetParameterCollectionInstance(Collection);
	if (!Values || !Shown)
	{
		return;
	}
	static const FName MinName(TEXT("BounceMin"));
	static const FName SizeName(TEXT("BounceSize"));
	const float Part = FMath::SmoothStep(0.f, 1.f, Share);
	Values->SetVectorParameterValue(MinName, FLinearColor(float(Shown->Min.X), float(Shown->Min.Y), float(Shown->Min.Z), float(Shown->Step)));
	Values->SetVectorParameterValue(SizeName, FLinearColor(float(Shown->Size.X), float(Shown->Size.Y), float(Shown->Size.Z), Shown->Strength * Part));
	Atmosphere->SetAmbientShare(FMath::Lerp(1.f, Shown->Ambient, Part));
}
