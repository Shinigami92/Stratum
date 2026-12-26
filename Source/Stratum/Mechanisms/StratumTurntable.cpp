#include "Mechanisms/StratumTurntable.h"

#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Stratum.h"
#include "World/StratumSound.h"

AStratumTurntable::AStratumTurntable()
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

void AStratumTurntable::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Yaw = Goal = Stops.IsEmpty() ? 0.0 : Stops[0];
	Apply();
}

void AStratumTurntable::BeginPlay()
{
	Super::BeginPlay();
	if (Stops.IsEmpty())
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has no stops"), *GetName());
	}
	Yaw = Goal = Stops.IsEmpty() ? 0.0 : Stops[0];
	Apply();
}

bool AStratumTurntable::TurnTo(int32 Index)
{
	return bPowered && Stops.IsValidIndex(Index) && TurnBy(double(Stops[Index]) - Stops[Stop], Index);
}

bool AStratumTurntable::TurnToNext()
{
	if (!bPowered || Stops.IsEmpty())
	{
		return false;
	}
	if (bAround)
	{
		const int32 Next = (Stop + 1) % Stops.Num();
		const double Way = Stops.Last() < Stops[0] ? -1.0 : 1.0;
		double Degrees = double(Stops[Next]) - Stops[Stop];
		while (Degrees * Way <= 0.0)
		{
			Degrees += 360.0 * Way;
		}
		return TurnBy(Degrees, Next);
	}
	if (Stops.Num() < 2)
	{
		return false;
	}
	if (!Stops.IsValidIndex(Stop + Step))
	{
		Step = -Step;
	}
	return TurnTo(Stop + Step);
}

bool AStratumTurntable::TurnBy(double Degrees, int32 NewStop)
{
	Stop = NewStop;
	if (Degrees == 0.0)
	{
		// Already there or on the way. That is not an error.
		return true;
	}
	Goal += Degrees;
	if (!IsTurning())
	{
		PlayOnce(StartSound);
		if (Loop)
		{
			Loop->FadeIn(0.1f, 1.f, FMath::FRandRange(0.f, 5.f));
		}
		else if (!LoopSound.IsNone())
		{
			Loop = Stratum::SpawnLoop(*LoopSound.ToString(), MovingMesh, LoopVolume, SoundRadius);
		}
	}
	SetActorTickEnabled(true);
	Stratum::Track(this, TEXT("Turntable"), FString::Printf(TEXT("%s to %d"), *Stratum::GetLabel(this), Stop));
	UStratumProgress::RequestSave(this);
	return true;
}

bool AStratumTurntable::ApplyAction(EStratumControlAction Action)
{
	switch (Action)
	{
	case EStratumControlAction::Toggle:			return TurnToNext();
	case EStratumControlAction::MoveToStart:	return TurnTo(0);
	case EStratumControlAction::MoveToEnd:		return TurnTo(Stops.Num() - 1);
	case EStratumControlAction::PowerOn:
	case EStratumControlAction::PowerOff:
	{
		const bool bOn = Action == EStratumControlAction::PowerOn;
		if (bPowered == bOn)
		{
			return false;
		}
		bPowered = bOn;
		Stratum::Track(this, TEXT("Power"), FString::Printf(TEXT("%s %s"), *Stratum::GetLabel(this), bOn ? TEXT("on") : TEXT("off")));
		UStratumProgress::RequestSave(this);
		return true;
	}
	}
	return false;
}

bool AStratumTurntable::CanApply(EStratumControlAction Action) const
{
	switch (Action)
	{
	case EStratumControlAction::PowerOn:	return !bPowered;
	case EStratumControlAction::PowerOff:	return bPowered;
	default:								return bPowered && !Stops.IsEmpty();
	}
}

void AStratumTurntable::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	/** Slow enough to stop at once, or it would creep up to the stop forever. */
	constexpr double Crawl = 0.15;

	const double Acceleration = Speed / FMath::Max(double(RampTime), 0.01);
	const double Braking = StopTime < 0.f ? Acceleration : Speed / FMath::Max(double(StopTime), 0.01);
	const double Way = Goal >= Yaw ? 1.0 : -1.0;
	const double Left = FMath::Abs(Goal - Yaw);
	const double Allowed = FMath::Min(double(Speed), FMath::Sqrt(FMath::Square(Crawl) + 2.0 * Braking * Left));
	Velocity = FMath::FInterpConstantTo(Velocity, Way * Allowed, double(DeltaSeconds), Acceleration);
	if (Velocity * Way > Allowed)
	{
		Velocity = Way * Allowed;
	}

	const bool bArrived = Velocity * Way * DeltaSeconds >= Left;
	Yaw = bArrived ? Goal : Yaw + Velocity * DeltaSeconds;
	Apply();
	if (bArrived)
	{
		Velocity = 0.0;
		SetActorTickEnabled(false);
		if (Loop)
		{
			Loop->FadeOut(0.15f, 0.f);
		}
		PlayOnce(StopSound);
	}
}

void AStratumTurntable::Apply()
{
	MovingMesh->SetRelativeRotation(FRotator(0.0, FRotator::NormalizeAxis(Yaw), 0.0));
}

void AStratumTurntable::PlayOnce(FName Sound) const
{
	if (!Sound.IsNone())
	{
		Stratum::PlaySound(this, *Sound.ToString(), MovingMesh->Bounds.Origin, 1.f, 1.f, SoundRadius);
	}
}

void AStratumTurntable::SaveState(FStratumActorState& Out) const
{
	Out.bPowered = bPowered;
	Out.Count = Stop;
	Out.Value = static_cast<float>(Step);
}

void AStratumTurntable::LoadState(const FStratumActorState& In)
{
	bPowered = In.bPowered;
	Stop = FMath::Clamp(In.Count, 0, FMath::Max(Stops.Num() - 1, 0));
	Step = In.Value < 0.f ? -1 : 1;
	Yaw = Goal = Stops.IsEmpty() ? 0.0 : Stops[Stop];
	Velocity = 0.0;
	Apply();
	SetActorTickEnabled(false);
	if (Loop)
	{
		Loop->Stop();
	}
}
