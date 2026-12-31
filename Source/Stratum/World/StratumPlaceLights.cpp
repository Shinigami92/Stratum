#include "World/StratumPlaceLights.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Core/StratumGraphics.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/World.h"
#include "Mechanisms/StratumControl.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumLightSphere.h"

AStratumPlaceLights::AStratumPlaceLights()
{
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));

	Glass = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Glass"));
	Glass->SetupAttachment(GetRootComponent());
	Glass->SetMobility(EComponentMobility::Movable);
	Glass->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Glass->SetCastShadow(false);
	Glass->bAffectDistanceFieldLighting = false;
	Glass->NumCustomDataFloats = 1;

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(GetRootComponent());
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetLightColor(FLinearColor(FColor(255, 204, 150)));
	Light->SetCastShadows(false);
	Light->SetIntensity(0.f);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumPlaceLights::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Rebuild();
}

void AStratumPlaceLights::BeginPlay()
{
	Super::BeginPlay();
	UStratumGraphics::SetUpLamp(*Light);
	Rebuild();
	if (!Mesh || Bulbs.IsEmpty() || Bulbs.Num() != Spheres.Num() || Spheres.Contains(nullptr))
	{
		UE_LOG(LogStratum, Warning, TEXT("%s: %d bulbs for %d places, or something is missing"), *Stratum::GetLabel(this), Bulbs.Num(), Spheres.Num());
	}
	// Nobody sees it change: the places are far away from here
	constexpr float Interval = 0.5f;
	GetWorldTimerManager().SetTimer(CheckTimer, this, &AStratumPlaceLights::Check, Interval, true, 0.f);
}

void AStratumPlaceLights::Rebuild()
{
	Glass->ClearInstances();
	Glass->SetStaticMesh(Mesh);
	for (int32 i = 0; i < Bulbs.Num(); ++i)
	{
		Glass->AddInstance(Bulbs[i]);
		Glass->SetCustomDataValue(i, 0, i < Burning ? 1.f : 0.f);
	}
	Glass->MarkRenderStateDirty();
	Light->SetRelativeLocation(LightAt);
	Light->SetAttenuationRadius(Radius);
	Light->SetIntensity(Bulbs.IsEmpty() ? 0.f : Intensity * Burning / Bulbs.Num());
}

int32 AStratumPlaceLights::CountOpen() const
{
	if (Last && Last->IsUsed())
	{
		return Bulbs.Num();
	}
	const int32 Furthest = Spheres.FindLastByPredicate([](const AStratumLightSphere* Sphere) { return Sphere && Sphere->IsAwake(); });
	return FMath::Min(Furthest + 1, Bulbs.Num());
}

void AStratumPlaceLights::Check()
{
	const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	const int32 Open = Progress && Progress->IsReady() ? CountOpen() : 0;
	if (Open == Burning)
	{
		return;
	}
	UE_LOG(LogStratum, Log, TEXT("%s: %d of %d places are open"), *Stratum::GetLabel(this), Open, Bulbs.Num());
	Burning = Open;
	Rebuild();
}
