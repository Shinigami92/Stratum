#include "World/StratumZone.h"

#include "Components/BoxComponent.h"

AStratumZone::AStratumZone()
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

void AStratumZone::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Box->SetBoxExtent(Extent, false);
}

bool AStratumZone::Contains(const FVector& Location) const
{
	const FVector Local = GetActorTransform().InverseTransformPosition(Location).GetAbs();
	return Local.X <= Extent.X && Local.Y <= Extent.Y && Local.Z <= Extent.Z;
}

double AStratumZone::GetVolume() const
{
	const FVector Size = (Extent * GetActorScale3D()).GetAbs();
	return Size.X * Size.Y * Size.Z;
}
