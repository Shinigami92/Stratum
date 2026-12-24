#include "World/StratumDrifter.h"

#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "World/StratumSound.h"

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
	Pace = bPowered ? 1.f : 0.f;
	SetActorTickEnabled(bPowered);
}

bool AStratumDrifter::CanApply(EStratumControlAction Action) const
{
	return Action == EStratumControlAction::PowerOn && !bPowered;
}

bool AStratumDrifter::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	bPowered = true;
	SetActorTickEnabled(true);
	if (!StartSound.IsNone())
	{
		Stratum::PlaySound(this, *StartSound.ToString(), GetActorTransform().TransformPosition(Speaker), 1.f, 1.f, 20000.f);
	}
	UStratumProgress::RequestSave(this);
	return true;
}

void AStratumDrifter::SaveState(FStratumActorState& Out) const
{
	Out.bPowered = bPowered;
}

void AStratumDrifter::LoadState(const FStratumActorState& In)
{
	bPowered = In.bPowered;
	Pace = bPowered ? 1.f : 0.f;
	SetActorTickEnabled(bPowered);
}

void AStratumDrifter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Pace = FMath::FInterpConstantTo(Pace, 1.f, DeltaSeconds, 1.f / FMath::Max(StartTime, 0.01f));
	DeltaSeconds *= FMath::SmoothStep(0.f, 1.f, Pace);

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
