#include "World/StratumDrifter.h"

#include "Components/StaticMeshComponent.h"

AStratumDrifter::AStratumDrifter()
{
	PrimaryActorTick.bCanEverTick = true;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Root);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionProfileName(TEXT("NoCollision"));
	Mesh->SetGenerateOverlapEvents(false);
	Mesh->SetCastShadow(false);
	// A moving mesh would otherwise refresh the distance map of the scene every frame, see "Edge darkening" in docs/DESIGN.md
	Mesh->bAffectDistanceFieldLighting = false;
	Mesh->bAffectDynamicIndirectLighting = false;

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumDrifter::BeginPlay()
{
	Super::BeginPlay();
	Traveled = Phase * Travel.Size();
}

void AStratumDrifter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (!TurnRate.IsZero())
	{
		Mesh->AddLocalRotation(TurnRate * DeltaSeconds);
	}

	const double Length = Travel.Size();
	if (Length > 1.0 && Speed > 0.f)
	{
		Traveled = FMath::Fmod(Traveled + Speed * DeltaSeconds, 2.0 * Length);
		const double Along = Traveled <= Length ? Traveled : 2.0 * Length - Traveled;
		Mesh->SetRelativeLocation(Travel * (Along / Length));
	}
}
