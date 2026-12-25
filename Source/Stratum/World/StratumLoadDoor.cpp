#include "World/StratumLoadDoor.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"
#include "Mechanisms/StratumControl.h"
#include "Mechanisms/StratumMover.h"
#include "Mechanisms/StratumSwitchable.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumLoadArea.h"
#include "World/StratumZone.h"

namespace
{
	constexpr float DoorCheckInterval = 0.1f;

	/** Game time that is measured after the door began to open. */
	constexpr float SecondsAfterOpening = 5.f;

	/** Room the closing door leaves around the player. */
	constexpr double DoorClearance = 40.0;
}

AStratumLoadDoor::AStratumLoadDoor()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumLoadDoor::BeginPlay()
{
	Super::BeginPlay();
	if (!Door || Approach.IsEmpty())
	{
		UE_LOG(LogStratum, Warning, TEXT("%s needs a door and a zone in front of it"), *Stratum::GetLabel(this));
		return;
	}
	// Not all doors in the same frame
	GetWorldTimerManager().SetTimer(CheckTimer, this, &AStratumLoadDoor::Check, DoorCheckInterval, true, 0.01f * (1 + GetUniqueID() % 10));
}

bool AStratumLoadDoor::HasWhatItNeeds() const
{
	if (!Needs)
	{
		return true;
	}
	if (const AStratumControl* Control = Cast<AStratumControl>(Needs.Get()))
	{
		return Control->IsUsed();
	}
	if (const AStratumMover* Mover = Cast<AStratumMover>(Needs.Get()))
	{
		return Mover->bPowered;
	}
	// Whatever is on already can't be switched on
	const IStratumSwitchable* Switchable = Cast<IStratumSwitchable>(Needs.Get());
	return !Switchable || !Switchable->CanApply(EStratumControlAction::PowerOn);
}

bool AStratumLoadDoor::AreAreasReady() const
{
	return !Areas.ContainsByPredicate([](const AStratumLoadArea* Area) { return Area && !Area->IsReady(); });
}

bool AStratumLoadDoor::IsInTheWay(const APawn& Pawn) const
{
	const UStaticMeshComponent* Leaf = Door->GetMovingMesh();
	const FBox Now = Leaf->Bounds.GetBox();
	// From here to the closed position
	const FVector Way = Door->GetActorTransform().TransformVector(-Door->EndOffset * Door->GetProgress());
	const FBox Path = (Now + Now.ShiftBy(Way)).ExpandBy(DoorClearance);
	return Path.Intersect(Pawn.GetComponentsBoundingBox());
}

void AStratumLoadDoor::Request(bool bOn)
{
	if (bRequesting == bOn)
	{
		return;
	}
	bRequesting = bOn;
	for (AStratumLoadArea* Area : Areas)
	{
		if (Area)
		{
			Area->Request(this, bOn);
		}
	}
}

void AStratumLoadDoor::Check()
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn || !Door)
	{
		return;
	}

	const FVector Player = Pawn->GetActorLocation();
	const bool bHere = Approach.ContainsByPredicate([&Player](const AStratumZone* Zone) { return Zone && Zone->Contains(Player); });
	const bool bClosed = !Door->IsMoving() && Door->GetProgress() <= 0.f;

	// As long as one can see through the door, what is behind it stays. A door that stays open leaves that to the areas themselves.
	Request(bHere || (!bClosed && !bStaysOpen));

	const bool bMayOpen = bHere && HasWhatItNeeds();
	const bool bReady = AreAreasReady();
	bool bOpen = bMayOpen && bReady;
	if (!bOpen && !bClosed)
	{
		bOpen = (bStaysOpen && bReady) || IsInTheWay(*Pawn);
	}

	if (!bMayOpen)
	{
		// The player left. The next visit counts again.
		WaitingSince = -1.0;
		bOpened = false;
	}
	else if (!bOpened)
	{
		if (WaitingSince < 0.0)
		{
			WaitingSince = FPlatformTime::Seconds();
			GameTimeAtWait = GetWorld()->GetTimeSeconds();
		}
		if (bOpen)
		{
			bOpened = true;
			if (bClosed)
			{
				NoteOpening();
			}
		}
	}

	if (Door->CanApply(bOpen ? EStratumControlAction::MoveToEnd : EStratumControlAction::MoveToStart))
	{
		Door->MoveTo(bOpen);
	}
}

void AStratumLoadDoor::NoteOpening()
{
	UE_LOG(LogStratum, Log, TEXT("Loading %s: %s opens, the player waited %.2f s for it, %.1f s of game time"), *Stratum::GetLabel(this), *Stratum::GetLabel(Door),
		FPlatformTime::Seconds() - WaitingSince, GetWorld()->GetTimeSeconds() - GameTimeAtWait);
	Timing.Start();
	TimingLeft = SecondsAfterOpening;
	SetActorTickEnabled(true);
}

void AStratumLoadDoor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Timing.Step();
	TimingLeft -= DeltaSeconds;
	if (TimingLeft <= 0.f)
	{
		UE_LOG(LogStratum, Log, TEXT("Loading %s: since the door began to open: %s"), *Stratum::GetLabel(this), *Timing.ToString());
		SetActorTickEnabled(false);
	}
}
