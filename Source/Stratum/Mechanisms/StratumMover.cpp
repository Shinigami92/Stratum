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

bool AStratumMover::MoveTo(bool bEnd)
{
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
	Stratum::Track(this, TEXT("Mover"), FString::Printf(TEXT("%s %s"), *GetActorNameOrLabel(), bEnd ? TEXT("to end") : TEXT("to start")));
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
		Stratum::Track(this, TEXT("Power"), FString::Printf(TEXT("%s %s"), *GetActorNameOrLabel(), bOn ? TEXT("on") : TEXT("off")));
		UStratumProgress::RequestSave(this);
		return true;
	}
	}
	return false;
}

bool AStratumMover::CanApply(EStratumControlAction Action) const
{
	return Action == EStratumControlAction::PowerOn ? !bPowered : bPowered;
}

void AStratumMover::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bTargetEnd;
	Out.bPowered = bPowered;
}

void AStratumMover::LoadState(const FStratumActorState& In)
{
	bPowered = In.bPowered;
	bTargetEnd = In.bOn;
	Progress = bTargetEnd ? 1.f : 0.f;
	MovingMesh->SetRelativeLocation(EndOffset * Progress, false, nullptr, ETeleportType::TeleportPhysics);
	SetActorTickEnabled(false);
	StopLoop();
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
		StopLoop();
		PlayOnce(StopSound);
	}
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
