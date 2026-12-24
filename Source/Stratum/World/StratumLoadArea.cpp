#include "World/StratumLoadArea.h"

#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Stratum.h"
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

void AStratumLoadArea::Request(bool bOn)
{
	if (bRequested == bOn)
	{
		return;
	}
	bRequested = bOn;

	UWorldPartitionSubsystem* Streaming = FindStreaming(GetWorld());
	bReady = bOn && !Streaming;
	if (!Streaming)
	{
		return;
	}

	if (bOn)
	{
		Streaming->RegisterStreamingSourceProvider(this);
	}
	else
	{
		Streaming->UnregisterStreamingSourceProvider(this);
	}
	UE_LOG(LogStratum, Log, TEXT("Loading %s: %s"), *GetActorNameOrLabel(), bOn ? TEXT("requested") : TEXT("released"));

	Phase = bOn ? EPhase::Loading : EPhase::Unloading;
	Timing.Start();
	GameTimeAtRequest = GetWorld()->GetTimeSeconds();
	SetActorTickEnabled(true);
}

void AStratumLoadArea::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	const UWorldPartitionSubsystem* Streaming = FindStreaming(GetWorld());
	if (!Streaming)
	{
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
		bReady = Streaming->IsStreamingCompleted(EWorldPartitionRuntimeCellState::Activated, { GetQuery() }, false);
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
		if (Loaded == 0)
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
	UE_LOG(LogStratum, Log, TEXT("Loading %s: %s. %d of %d cells loaded, actors: %s"), *GetActorNameOrLabel(), *What, Loaded, Total, *CountActors());
}
