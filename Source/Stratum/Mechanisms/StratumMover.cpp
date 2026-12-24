#include "Mechanisms/StratumMover.h"

#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Stratum.h"
#include "World/StratumSound.h"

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

void AStratumMover::BeginPlay()
{
	Super::BeginPlay();
	if (IsCycling())
	{
		PlaceInCycle();
		SetActorTickEnabled(bPowered);
	}
}

float AStratumMover::GetWayTime() const
{
	// With a ramp at both ends the way takes one ramp longer than at full speed.
	return FMath::Max(EndOffset.Size(), 1.f) / Speed + CycleRamp;
}

float AStratumMover::GetCycleTime() const
{
	return 2.f * (CyclePause + GetWayTime());
}

void AStratumMover::PlaceInCycle()
{
	const double Half = 0.5 * GetCycleTime();
	const double Now = FMath::Fmod(CycleClock + CycleShift * GetCycleTime(), 2.0 * Half);
	const bool bBack = Now >= Half;
	const double WayTime = GetWayTime();
	const double Time = FMath::Clamp((bBack ? Now - Half : Now) - CyclePause, 0.0, WayTime);

	// Distance after Time: speeds up evenly, constant, slows down evenly.
	const double Ramp = FMath::Clamp(double(CycleRamp), 0.001, 0.5 * WayTime);
	const auto SpeedingUp = [Ramp](double T) { return 0.5 * T * T / Ramp; };
	const double Total = WayTime - Ramp;
	const double Done = Time < Ramp ? SpeedingUp(Time) : Time > WayTime - Ramp ? Total - SpeedingUp(WayTime - Time) : Time - 0.5 * Ramp;

	const double Part = FMath::Clamp(Done / Total, 0.0, 1.0);
	Progress = bBack ? 1.0 - Part : Part;
	bUnderWay = Time > 0.0 && Time < WayTime;
	bTargetEnd = !bBack;
	MovingMesh->SetRelativeLocation(EndOffset * Progress);
}

void AStratumMover::TickCycle(float DeltaSeconds)
{
	CycleClock += DeltaSeconds;
	const bool bWasUnderWay = bUnderWay;
	PlaceInCycle();
	if (bUnderWay != bWasUnderWay)
	{
		PlayOnce(bUnderWay ? StartSound : StopSound);
		bUnderWay ? StartLoop() : StopLoop();
	}
}

bool AStratumMover::MoveTo(bool bEnd)
{
	if (IsCycling())
	{
		return false;
	}
	if (!bPowered)
	{
		UE_LOG(LogStratum, Log, TEXT("%s has no power"), *GetName());
		return false;
	}
	if (bTargetEnd == bEnd)
	{
		// Already there or on the way. Pressing the call button of a waiting lift is not an error.
		return true;
	}

	bTargetEnd = bEnd;
	if (!IsMoving())
	{
		PlayOnce(StartSound);
		StartLoop();
	}
	SetActorTickEnabled(true);
	Stratum::Track(this, TEXT("Mover"), FString::Printf(TEXT("%s %s"), *Stratum::GetLabel(this), bEnd ? TEXT("to end") : TEXT("to start")));
	UStratumProgress::RequestSave(this);
	return true;
}

bool AStratumMover::ApplyAction(EStratumControlAction Action)
{
	switch (Action)
	{
	case EStratumControlAction::Toggle:			return Toggle();
	case EStratumControlAction::MoveToStart:	return MoveTo(false);
	case EStratumControlAction::MoveToEnd:		return MoveTo(true);
	case EStratumControlAction::PowerOn:
	case EStratumControlAction::PowerOff:
	{
		const bool bOn = Action == EStratumControlAction::PowerOn;
		if (bPowered == bOn)
		{
			return false;
		}
		// Losing power does not stop a running lift, so nobody gets stuck between two floors.
		bPowered = bOn;
		if (IsCycling())
		{
			SetActorTickEnabled(bOn);
			bOn && bUnderWay ? StartLoop() : StopLoop();
		}
		Stratum::Track(this, TEXT("Power"), FString::Printf(TEXT("%s %s"), *Stratum::GetLabel(this), bOn ? TEXT("on") : TEXT("off")));
		UStratumProgress::RequestSave(this);
		return true;
	}
	}
	return false;
}

bool AStratumMover::CanApply(EStratumControlAction Action) const
{
	switch (Action)
	{
	case EStratumControlAction::PowerOn:	return !bPowered;
	case EStratumControlAction::PowerOff:	return bPowered;
	default:								return bPowered && !IsCycling();
	}
}

void AStratumMover::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bTargetEnd;
	Out.bPowered = bPowered;
}

void AStratumMover::LoadState(const FStratumActorState& In)
{
	bPowered = In.bPowered;
	if (IsCycling())
	{
		// Where it was doesn't matter, it goes on anyway.
		SetActorTickEnabled(bPowered);
		return;
	}
	bTargetEnd = In.bOn;
	Progress = bTargetEnd ? 1.f : 0.f;
	Along = bTargetEnd ? FMath::Max(EndOffset.Size(), 1.0) : 0.0;
	Velocity = 0.0;
	MovingMesh->SetRelativeLocation(EndOffset * Progress, false, nullptr, ETeleportType::TeleportPhysics);
	SetActorTickEnabled(false);
	StopLoop();
}

void AStratumMover::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (IsCycling())
	{
		TickCycle(DeltaSeconds);
		return;
	}

	const float Target = bTargetEnd ? 1.f : 0.f;
	bool bArrived;
	if (Acceleration > 0.f)
	{
		bArrived = TickSoft(DeltaSeconds);
	}
	else
	{
		const float Distance = FMath::Max(EndOffset.Size(), 1.f);
		Progress = FMath::FInterpConstantTo(Progress, Target, DeltaSeconds, Speed / Distance);
		MovingMesh->SetRelativeLocation(EndOffset * Progress);
		bArrived = Progress == Target;
	}

	if (bArrived)
	{
		SetActorTickEnabled(false);
		StopLoop();
		PlayOnce(StopSound);
	}
}

bool AStratumMover::TickSoft(double DeltaSeconds)
{
	/** Slow enough to stop at once, or it would creep up to the end forever. */
	constexpr double Crawl = 8.0;

	const double Length = FMath::Max(EndOffset.Size(), 1.0);
	const double Way = bTargetEnd ? 1.0 : -1.0;
	const double Left = bTargetEnd ? Length - Along : Along;

	// As fast as it may be here, so that it can still brake for what comes.
	const auto BrakeFor = [this](double Goal, double Distance) { return FMath::Sqrt(FMath::Square(Goal) + 2.0 * Acceleration * FMath::Max(Distance, 0.0)); };
	double Allowed = FMath::Min(static_cast<double>(Speed), BrakeFor(Crawl, Left));
	for (const FStratumSlowPart& Part : SlowParts)
	{
		const double Entry = bTargetEnd ? Part.From - Along : Along - Part.To;
		const double Exit = bTargetEnd ? Part.To - Along : Along - Part.From;
		if (Exit > 0.0)
		{
			Allowed = FMath::Min(Allowed, BrakeFor(Part.Speed, Entry));
		}
	}

	Velocity = FMath::FInterpConstantTo(Velocity, Way * Allowed, DeltaSeconds, static_cast<double>(Acceleration));
	if (Velocity * Way > Allowed)
	{
		Velocity = Way * Allowed;
	}
	Along = FMath::Clamp(Along + Velocity * DeltaSeconds, 0.0, Length);
	const bool bArrived = Along == (bTargetEnd ? Length : 0.0);
	if (bArrived)
	{
		Velocity = 0.0;
	}
	Progress = Along / Length;
	MovingMesh->SetRelativeLocation(EndOffset * (Along / Length));
	return bArrived;
}

void AStratumMover::PlayOnce(FName Sound) const
{
	if (!Sound.IsNone())
	{
		Stratum::PlaySound(this, *Sound.ToString(), MovingMesh->Bounds.Origin, 1.f, 1.f, SoundRadius);
	}
}

void AStratumMover::StartLoop()
{
	if (LoopSound.IsNone())
	{
		return;
	}
	if (Loop)
	{
		Loop->FadeIn(0.1f);
	}
	else
	{
		Loop = Stratum::SpawnLoop(*LoopSound.ToString(), MovingMesh, LoopVolume, SoundRadius);
	}
}

void AStratumMover::StopLoop()
{
	if (Loop)
	{
		Loop->FadeOut(0.15f, 0.f);
	}
}
