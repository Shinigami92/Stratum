#include "Mechanisms/StratumMover.h"

#include "Components/StaticMeshComponent.h"
#include "Stratum.h"

AStratumMover::AStratumMover()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	PrimaryActorTick.TickGroup = TG_PrePhysics;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	MovingMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("MovingMesh"));
	MovingMesh->SetupAttachment(Root);
	MovingMesh->SetMobility(EComponentMobility::Movable);
	MovingMesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));

#if WITH_EDITORONLY_DATA
	// Position is game state, so it must not reset when the player walks away.
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumMover::MoveTo(bool bEnd)
{
	if (!bPowered)
	{
		UE_LOG(LogStratum, Log, TEXT("%s has no power"), *GetName());
		return;
	}
	bTargetEnd = bEnd;
	SetActorTickEnabled(true);
}

void AStratumMover::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	const float Target = bTargetEnd ? 1.f : 0.f;
	const float Distance = FMath::Max(EndOffset.Size(), 1.f);
	Progress = FMath::FInterpConstantTo(Progress, Target, DeltaSeconds, Speed / Distance);
	MovingMesh->SetRelativeLocation(EndOffset * Progress);

	if (Progress == Target)
	{
		SetActorTickEnabled(false);
	}
}
