#include "World/StratumDrifter.h"

#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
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
	// Runs again each time a place is shown again, and the sound was stopped when it went
	if (Loop)
	{
		Loop->DestroyComponent();
		Loop = nullptr;
	}
	Traveled = Phase * Travel.Size();
	Pace = bPowered ? 1.f : 0.f;
	if (!bLeaves)
	{
		// Also what still stands does so where its phase says, not at the beginning of its way.
		PlaceMesh();
	}
	SetActorTickEnabled(bPowered && !bLeaves);
}

bool AStratumDrifter::CanApply(EStratumControlAction Action) const
{
	switch (Action)
	{
	case EStratumControlAction::PowerOn:
		return bLeaves ? !bLeaving : !bPowered;
	case EStratumControlAction::PowerOff:
		// What has left can't be stopped.
		return !bLeaves && bPowered;
	default:
		return false;
	}
}

bool AStratumDrifter::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	if (Action == EStratumControlAction::PowerOff)
	{
		// It runs out, and the tick ends by itself then.
		bPowered = false;
		UStratumProgress::RequestSave(this);
		return true;
	}
	bPowered = true;
	if (bLeaves)
	{
		bLeaving = true;
		LeaveClock = 0.0;
		Stratum::Track(this, TEXT("Leaves"), Stratum::GetLabel(this));
	}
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
	Out.bOn = bLeaving;
}

void AStratumDrifter::LoadState(const FStratumActorState& In)
{
	bPowered = In.bPowered;
	Pace = bPowered ? 1.f : 0.f;
	SetActorTickEnabled(bPowered && !bLeaves);
	if (bLeaves && In.bOn)
	{
		bLeaving = true;
		SetGone();
	}
}

void AStratumDrifter::SetGone()
{
	bGone = true;
	Mesh->SetHiddenInGame(true, true);
	SetActorTickEnabled(false);
	if (Loop)
	{
		Loop->Stop();
	}
}

void AStratumDrifter::TickLeaving(float DeltaSeconds)
{
	const double Length = FMath::Max(Travel.Size(), 1.0);
	const double Begin = FMath::Min(double(Phase), 1.0) * Length;
	const double Acceleration = FMath::Max(double(LeaveAcceleration), 1.0);
	const double FullSpeed = FMath::Max(double(Speed), 1.0);
	const double RampTime = FullSpeed / Acceleration;

	LeaveClock += DeltaSeconds;
	const double Way = LeaveClock < RampTime ? 0.5 * Acceleration * FMath::Square(LeaveClock) : FullSpeed * (LeaveClock - 0.5 * RampTime);
	Traveled = FMath::Min(Begin + Way, Length);
	Mesh->SetRelativeLocation(Travel * (Traveled / Length));
	if (Traveled >= Length)
	{
		SetGone();
		return;
	}

	// Swells while it still stands close, rises with the speed, and is almost nothing before it disappears.
	constexpr double SwellTime = 4.0;
	const float Swell = FMath::SmoothStep(0.0, 1.0, LeaveClock / SwellTime);
	const float Fade = 1.0 - 0.9 * FMath::SmoothStep(0.4, 1.0, Traveled / Length);
	const float SpeedPart = FMath::Min(LeaveClock / RampTime, 1.0);
	UpdateSound(Swell * Fade, FMath::Lerp(0.8f, 1.15f, SpeedPart));
}

void AStratumDrifter::UpdateSound(float Loudness, float Pitch)
{
	if (LoopSound.IsNone())
	{
		return;
	}
	if (!Loop)
	{
		Loop = Stratum::SpawnLoop(*LoopSound.ToString(), Mesh, 0.f, LoopRadius);
	}
	if (Loop)
	{
		Loop->SetVolumeMultiplier(LoopVolume * Loudness);
		Loop->SetPitchMultiplier(Pitch);
	}
}

void AStratumDrifter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bLeaves)
	{
		TickLeaving(DeltaSeconds);
		return;
	}
	Pace = FMath::FInterpConstantTo(Pace, bPowered ? 1.f : 0.f, DeltaSeconds, 1.f / FMath::Max(StartTime, 0.01f));
	if (!bPowered && Pace <= 0.f)
	{
		if (Loop)
		{
			Loop->DestroyComponent();
			Loop = nullptr;
		}
		SetActorTickEnabled(false);
		return;
	}
	const float Part = FMath::SmoothStep(0.f, 1.f, Pace);
	DeltaSeconds *= Part;
	UpdateSound(Part, FMath::Lerp(0.8f, 1.f, Part));

	if (!TurnRate.IsZero())
	{
		Mesh->AddLocalRotation(TurnRate * DeltaSeconds);
		Turned += (FMath::Abs(TurnRate.Yaw) + FMath::Abs(TurnRate.Pitch) + FMath::Abs(TurnRate.Roll)) * DeltaSeconds;
	}

	const double Length = Travel.Size();
	if (Length > 1.0 && Speed > 0.f)
	{
		Traveled = FMath::Fmod(Traveled + Speed * DeltaSeconds, 2.0 * Length);
		PlaceMesh();
	}
}

void AStratumDrifter::PlaceMesh()
{
	const double Length = Travel.Size();
	if (Length > 1.0)
	{
		const double Along = Traveled <= Length ? Traveled : 2.0 * Length - Traveled;
		// The way is in cm of the world: a lamp that is stretched 20 times doesn't go 20 times as far.
		Mesh->SetRelativeLocation(Travel * (Along / Length) * GetActorScale3D().Reciprocal());
	}
}
