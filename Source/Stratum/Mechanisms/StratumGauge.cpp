#include "Mechanisms/StratumGauge.h"

#include "Components/StaticMeshComponent.h"
#include "Mechanisms/StratumMover.h"
#include "Stratum.h"

AStratumGauge::AStratumGauge()
{
	PrimaryActorTick.bCanEverTick = true;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Root);

	Pointer = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Pointer"));
	Pointer->SetupAttachment(Root);
	Pointer->SetMobility(EComponentMobility::Movable);
	Pointer->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Pointer->SetCastShadow(false);
	// The light of the pointer, 0 to 1, as for controls
	Pointer->SetDefaultCustomPrimitiveDataFloat(0, 1.f);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumGauge::BeginPlay()
{
	Super::BeginPlay();
	if (!Mover)
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has no mover to show"), *GetName());
		SetActorTickEnabled(false);
	}
}

void AStratumGauge::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Mover && Mover->GetProgress() != Shown)
	{
		Shown = Mover->GetProgress();
		Pointer->SetRelativeLocation(Travel * Shown);
	}
}
