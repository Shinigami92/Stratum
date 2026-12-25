#include "World/StratumFallZone.h"

#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"

AStratumFallZone::AStratumFallZone()
{
	PrimaryActorTick.bCanEverTick = false;

	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	SetRootComponent(Box);
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetGenerateOverlapEvents(false);
	Box->InitBoxExtent(Extent);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumFallZone::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Box->SetBoxExtent(Extent, false);
}

const AStratumFallZone* AStratumFallZone::Find(const UWorld* World, const FVector& Location)
{
	for (TActorIterator<AStratumFallZone> It(World); It; ++It)
	{
		if (It->Contains(Location))
		{
			return *It;
		}
	}
	return nullptr;
}

bool AStratumFallZone::Contains(const FVector& Location) const
{
	const FVector Local = GetActorTransform().InverseTransformPosition(Location).GetAbs();
	return Local.X <= Extent.X && Local.Y <= Extent.Y && Local.Z <= Extent.Z;
}

FTransform AStratumFallZone::GetRespawn(const APawn& Body) const
{
	const FStratumLaterView* Later = FStratumLaterView::Find(LaterViews);
	const FVector Feet = Later && Later->bUseOffset ? Later->Offset : ReturnLocation;
	// The small gap keeps the body from starting inside the floor.
	return FTransform(FRotator(0.0, Later ? Later->Yaw : ReturnYaw, 0.0), Feet + FVector(0.0, 0.0, Body.GetDefaultHalfHeight() + 2.0));
}
