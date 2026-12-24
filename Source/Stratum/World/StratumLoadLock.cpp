#include "World/StratumLoadLock.h"

#include "Components/SceneComponent.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"
#include "Mechanisms/StratumMover.h"
#include "Stratum.h"
#include "World/StratumLoadArea.h"
#include "World/StratumZone.h"

namespace
{
	/** Game time that is measured after a door began to open. */
	constexpr float MeasuredSeconds = 5.f;
}

AStratumLoadLock::AStratumLoadLock()
{
	PrimaryActorTick.bCanEverTick = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

bool AStratumLoadLock::IsComplete() const
{
	const auto HasAll = [](const FStratumLoadLockEnd& End) { return End.Door && End.Area && End.Approach; };
	return Ends.Num() == 2 && HasAll(Ends[0]) && HasAll(Ends[1]) && Inside;
}

void AStratumLoadLock::BeginPlay()
{
	Super::BeginPlay();

	if (!IsComplete())
	{
		UE_LOG(LogStratum, Warning, TEXT("%s needs two ends with door, area and zone, and the zone of the corridor"), *Stratum::GetLabel(this));
		SetActorTickEnabled(false);
		return;
	}
	// Not only in the first tick: what is requested during BeginPlay is loaded before the first picture is shown.
	Update();
}

void AStratumLoadLock::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Update();

	if (TimingLeft > 0.f)
	{
		Timing.Step();
		TimingLeft -= DeltaSeconds;
		if (TimingLeft <= 0.f)
		{
			UE_LOG(LogStratum, Log, TEXT("Loading %s: since the door began to open: %s"), *Stratum::GetLabel(this), *Timing.ToString());
		}
	}
}

void AStratumLoadLock::Update()
{
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	if (!Pawn)
	{
		return;
	}
	const FVector Player = Pawn->GetActorLocation();
	const bool bInside = Inside->Contains(Player);
	const auto IsClosed = [](const AStratumMover* Door) { return !Door->IsMoving() && Door->GetProgress() <= 0.f; };

	bool bNear = true;
	if (!bInside)
	{
		const auto DistanceTo = [this, &Player](int32 End) { return FVector::DistSquared(Player, Ends[End].Door->GetActorLocation()); };
		const auto IsHome = [this, &Player](int32 End) { return Ends[End].Home && Ends[End].Home->Contains(Player); };
		if (IsHome(0) || IsHome(1))
		{
			Current = IsHome(0) ? 0 : 1;
		}
		else
		{
			Current = DistanceTo(1) < DistanceTo(0) ? 1 : 0;
			bNear = Reach <= 0.f || DistanceTo(Current) < FMath::Square(double(Reach));
		}
	}

	for (int32 i = 0; i < 2; ++i)
	{
		const FStratumLoadLockEnd& End = Ends[i];
		const bool bAtDoor = End.Approach->Contains(Player);

		// The place behind the player stays until its door hides it. The one ahead is needed from the moment he enters.
		End.Area->Request(this, bAtDoor || !IsClosed(End.Door) || (bNear && bInside != (i == Current)));

		// Never both doors open, or one could look from place to place.
		const bool bMayOpen = bAtDoor && IsClosed(Ends[1 - i].Door);
		const bool bOpen = bMayOpen && End.Area->IsReady();
		NoteOpening(i, bMayOpen, bOpen);
		if (End.Door->CanApply(bOpen ? EStratumControlAction::MoveToEnd : EStratumControlAction::MoveToStart))
		{
			End.Door->MoveTo(bOpen);
		}
	}
}

void AStratumLoadLock::NoteOpening(int32 End, bool bMayOpen, bool bOpen)
{
	FVisit& Visit = Visits[End];
	if (!bMayOpen)
	{
		// The player left. The next visit counts again.
		Visit = FVisit();
		return;
	}
	if (Visit.bOpened)
	{
		return;
	}

	const double Now = FPlatformTime::Seconds();
	const double GameTime = GetWorld()->GetTimeSeconds();
	if (!Visit.bStarted)
	{
		Visit = { true, false, Now, GameTime };
	}
	if (bOpen)
	{
		UE_LOG(LogStratum, Log, TEXT("Loading %s: %s opens, the player waited %.2f s for it, %.1f s of game time"),
			*Stratum::GetLabel(this), *Stratum::GetLabel(Ends[End].Door), Now - Visit.Start, GameTime - Visit.GameTimeAtStart);
		Visit.bOpened = true;
		Timing.Start();
		TimingLeft = MeasuredSeconds;
	}
}
