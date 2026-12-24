#include "World/StratumLoadArea.h"

#include "Components/SceneComponent.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumZone.h"
#include "WorldPartition/WorldPartition.h"
#include "WorldPartition/WorldPartitionRuntimeCell.h"
#include "WorldPartition/WorldPartitionRuntimeHash.h"
#include "WorldPartition/WorldPartitionSubsystem.h"

namespace
{
	/** Null if this map is loaded as a whole. */
	UWorldPartitionSubsystem* FindStreaming(const UWorld* World)
	{
		UWorldPartitionSubsystem* Subsystem = UWorld::GetSubsystem<UWorldPartitionSubsystem>(World);
		return Subsystem && Subsystem->IsStreamingEnabled() ? Subsystem : nullptr;
	}

	/** Spread over some frames, so that no single one gets long. */
	constexpr int32 FarPerFrame = 8;
}

AStratumLoadArea::AStratumLoadArea()
{
	PrimaryActorTick.bCanEverTick = true;
	// A pause would otherwise count as one very long frame.
	PrimaryActorTick.bTickEvenWhenPaused = true;

	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));

#if WITH_EDITORONLY_DATA
	// Has to be there before its place is.
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumLoadArea::BeginPlay()
{
	Super::BeginPlay();
	if (Zone)
	{
		GetWorldTimerManager().SetTimer(ZoneTimer, this, &AStratumLoadArea::WatchZone, 0.1f, true, 0.f);
	}
	if (FarTag.IsNone())
	{
		return;
	}
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(FarTag))
		{
			It->ForEachComponent<USceneComponent>(false, [this](USceneComponent* Component)
			{
				// Not GetVisibleFlag of the parents: only what has something to show itself
				if (Component->GetVisibleFlag())
				{
					Far.Add(Component);
				}
			});
		}
	}
	NumFarShown = Far.Num();
	if (!bRequested)
	{
		StepFar(Far.Num());
	}
}

void AStratumLoadArea::WatchZone()
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (Pawn && Zone)
	{
		Request(Zone, Zone->Contains(Pawn->GetActorLocation()));
	}
}

bool AStratumLoadArea::StepFar(int32 MaxComponents)
{
	const int32 Goal = bRequested ? Far.Num() : 0;
	for (int32 Left = MaxComponents; Left > 0 && NumFarShown != Goal; --Left)
	{
		const int32 Index = bRequested ? NumFarShown++ : --NumFarShown;
		if (USceneComponent* Component = Far[Index].Get())
		{
			Component->SetVisibility(bRequested);
		}
	}
	return NumFarShown == Goal;
}

void AStratumLoadArea::Request(const UObject* By, bool bOn)
{
	if (bOn)
	{
		RequestedBy.Add(By);
	}
	else
	{
		RequestedBy.Remove(By);
	}
	bOn = !RequestedBy.IsEmpty();
	if (bRequested == bOn)
	{
		return;
	}
	bRequested = bOn;

	UWorldPartitionSubsystem* Streaming = FindStreaming(GetWorld());
	bReady = bOn && !Streaming && NumFarShown == Far.Num();
	if (Streaming && bOn)
	{
		Streaming->RegisterStreamingSourceProvider(this);
	}
	else if (Streaming)
	{
		Streaming->UnregisterStreamingSourceProvider(this);
	}
	UE_LOG(LogStratum, Log, TEXT("Loading %s: %s"), *Stratum::GetLabel(this), bOn ? TEXT("requested") : TEXT("released"));

	Phase = bOn ? EPhase::Loading : EPhase::Unloading;
	Timing.Start();
	GameTimeAtRequest = GetWorld()->GetTimeSeconds();
	SetActorTickEnabled(true);
}

void AStratumLoadArea::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	const bool bFarDone = StepFar(FarPerFrame);
	const UWorldPartitionSubsystem* Streaming = FindStreaming(GetWorld());
	if (!Streaming && bFarDone)
	{
		bReady = bRequested;
		Phase = EPhase::Idle;
	}
	Timing.Step();
	const auto Took = [this]
	{
		return FString::Printf(TEXT("after %s, %.1f s of game time"), *Timing.ToString(), GetWorld()->GetTimeSeconds() - GameTimeAtRequest);
	};

	switch (Phase)
	{
	case EPhase::Start:
		// Nobody asked for this place yet, so nothing of it should be here.
		Report(TEXT("at the start"));
		Phase = EPhase::Idle;
		break;

	case EPhase::Loading:
		// Once it is there it stays, because the request holds it. So the query, which is not free, ends here.
		bReady = Streaming && bFarDone && Streaming->IsStreamingCompleted(EWorldPartitionRuntimeCellState::Activated, { GetQuery() }, false);
		if (bReady)
		{
			Report(TEXT("ready ") + Took());
			Phase = EPhase::Idle;
		}
		break;

	case EPhase::Unloading:
	{
		// Waits as long as the player is close, because the player loads the surroundings too.
		int32 Loaded = 0, Total = 0;
		CountCells(Loaded, Total);
		if (Loaded == 0 && bFarDone)
		{
			Report(TEXT("unloaded ") + Took());
			Phase = EPhase::Idle;
		}
		break;
	}

	case EPhase::Idle:
		break;
	}

	if (Phase == EPhase::Idle)
	{
		SetActorTickEnabled(false);
	}
}

void AStratumLoadArea::EndPlay(const EEndPlayReason::Type Reason)
{
	// Not through FindStreaming: at the end of the map streaming is already off, but the subsystem would keep the pointer.
	if (UWorldPartitionSubsystem* Subsystem = UWorld::GetSubsystem<UWorldPartitionSubsystem>(GetWorld()))
	{
		Subsystem->UnregisterStreamingSourceProvider(this);
	}
	RequestedBy.Empty();
	bRequested = false;
	Super::EndPlay(Reason);
}

bool AStratumLoadArea::GetStreamingSource(FWorldPartitionStreamingSource& OutSource) const
{
	OutSource.Name = GetFName();
	OutSource.Location = GetActorLocation();
	OutSource.Rotation = GetActorRotation();
	OutSource.TargetState = EStreamingSourceTargetState::Activated;
	// Never stop the game to catch up. Whoever hides the way waits instead.
	OutSource.bBlockOnSlowLoading = false;
	OutSource.Priority = EStreamingSourcePriority::High;

	FStreamingSourceShape& Shape = OutSource.Shapes.AddDefaulted_GetRef();
	Shape.bUseGridLoadingRange = false;
	Shape.Radius = Radius;
	return true;
}

FWorldPartitionStreamingQuerySource AStratumLoadArea::GetQuery() const
{
	FWorldPartitionStreamingQuerySource Query(GetActorLocation());
	Query.bUseGridLoadingRange = false;
	Query.Radius = Radius;
	return Query;
}

void AStratumLoadArea::CountCells(int32& OutLoaded, int32& OutTotal) const
{
	OutLoaded = OutTotal = 0;
	const UWorldPartition* Partition = GetWorld()->GetWorldPartition();
	if (!Partition || !Partition->RuntimeHash)
	{
		return;
	}
	Partition->RuntimeHash->ForEachStreamingCellsQuery(GetQuery(), [&OutLoaded, &OutTotal](const UWorldPartitionRuntimeCell* Cell)
	{
		// The query also returns what is always loaded.
		if (Cell->IsSpatiallyLoaded())
		{
			++OutTotal;
			OutLoaded += Cell->GetCurrentState() != EWorldPartitionRuntimeCellState::Unloaded ? 1 : 0;
		}
		return true;
	});
}

FString AStratumLoadArea::CountActors() const
{
	TMap<FName, int32> Counts;
	for (TActorIterator<AStratumLoadArea> It(GetWorld()); It; ++It)
	{
		if (!It->PlaceTag.IsNone())
		{
			Counts.Add(It->PlaceTag, 0);
		}
	}
	Counts.KeySort(FNameLexicalLess());
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		for (const FName& Tag : It->Tags)
		{
			if (int32* Count = Counts.Find(Tag))
			{
				++*Count;
			}
		}
	}

	TArray<FString> Parts;
	for (const TPair<FName, int32>& Pair : Counts)
	{
		Parts.Add(FString::Printf(TEXT("%s %d"), *Pair.Key.ToString(), Pair.Value));
	}
	return FString::Join(Parts, TEXT(", "));
}

void AStratumLoadArea::Report(const FString& What) const
{
	int32 Loaded = 0, Total = 0;
	CountCells(Loaded, Total);
	UE_LOG(LogStratum, Log, TEXT("Loading %s: %s. %d of %d cells loaded, actors: %s"), *Stratum::GetLabel(this), *What, Loaded, Total, *CountActors());
}
