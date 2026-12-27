#include "World/StratumLoadArea.h"

#include "Components/SceneComponent.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/Level.h"
#include "Engine/ReflectionCapture.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "UObject/ObjectKey.h"
#include "World/StratumZone.h"
#include "WorldPartition/DataLayer/DataLayerAsset.h"
#include "WorldPartition/DataLayer/DataLayerInstance.h"
#include "WorldPartition/DataLayer/DataLayerManager.h"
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
	constexpr int32 PartsPerFrame = 8;

	constexpr float ZoneCheckInterval = 0.1f;

	/**
	 * How many areas hide a part right now. The same part can belong to several: what stands far away in one place is also taken away
	 * while a train rides past another one. It is seen only when none of them hides it, or the train would bring back what is not wanted yet.
	 */
	TMap<TObjectKey<USceneComponent>, int32> HiddenBy;

	void Hide(USceneComponent& Component)
	{
		if (++HiddenBy.FindOrAdd(&Component) == 1)
		{
			Component.SetVisibility(false);
		}
	}

	void Unhide(USceneComponent& Component)
	{
		int32* Count = HiddenBy.Find(&Component);
		if (!Count || --*Count <= 0)
		{
			HiddenBy.Remove(&Component);
			Component.SetVisibility(true);
		}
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

int32 AStratumLoadArea::FParts::Add(const AActor* Actor, FName Tag)
{
	const int32 Before = Components.Num();
	// Reflection captures stay. In Forward each object looks once for the capture around it, when it is added. One that comes back a frame before its capture finds none,
	// is never asked again and mirrors the first capture of the map (FPrimitiveSceneInfo::CacheReflectionCaptures): white streaks on black water
	if (Actor && !Tag.IsNone() && Actor->ActorHasTag(Tag) && !Actor->IsA<AReflectionCapture>())
	{
		Actor->ForEachComponent<USceneComponent>(false, [this](USceneComponent* Component)
		{
			// Not GetVisibleFlag of the parents: only what has something to show itself. What another area hides already counts too
			if ((Component->GetVisibleFlag() || HiddenBy.Contains(Component)) && !Components.Contains(Component))
			{
				Components.Add(Component);
			}
		});
	}
	return Components.Num() - Before;
}

void AStratumLoadArea::FParts::Collect(const UWorld* World, FName Tag)
{
	Components.Reset();
	for (TActorIterator<AActor> It(World); It && !Tag.IsNone(); ++It)
	{
		Add(*It, Tag);
	}
	NumShown = Components.Num();
}

void AStratumLoadArea::FParts::CollectLate(const ULevel* Level, FName Tag)
{
	if (Tag.IsNone())
	{
		return;
	}
	int32 Added = 0;
	for (const AActor* Actor : Level->Actors)
	{
		Added += Add(Actor, Tag);
	}
	if (Added > 0)
	{
		Settle(Added);
	}
}

void AStratumLoadArea::FParts::Settle(int32 Added)
{
	if (NumShown > 0 && NumShown == Components.Num() - Added)
	{
		NumShown = Components.Num();
	}
	else
	{
		for (int32 i = Components.Num() - Added; i < Components.Num(); ++i)
		{
			Hide(*Components[i]);
		}
	}
}

void AStratumLoadArea::Include(USceneComponent& Component)
{
	const AActor* Actor = Component.GetOwner();
	for (TActorIterator<AStratumLoadArea> It(Component.GetWorld()); It; ++It)
	{
		for (const TPair<FParts*, FName>& Pair : { TPair<FParts*, FName>(&It->Far, It->FarTag), TPair<FParts*, FName>(&It->StandIn, It->StandInTag) })
		{
			// Before the area has begun there is nothing in the list. Then it finds the component by itself.
			if (Actor && !Pair.Value.IsNone() && Actor->ActorHasTag(Pair.Value) && !Pair.Key->Components.IsEmpty() && !Pair.Key->Components.Contains(&Component))
			{
				Pair.Key->Components.Add(&Component);
				Pair.Key->Settle(1);
			}
		}
	}
}

bool AStratumLoadArea::FParts::Step(bool bShow, int32 MaxComponents)
{
	const int32 Goal = bShow ? Components.Num() : 0;
	for (int32 Left = MaxComponents; Left > 0 && NumShown != Goal; --Left)
	{
		const int32 Index = bShow ? NumShown++ : --NumShown;
		if (USceneComponent* Component = Components[Index].Get())
		{
			bShow ? Unhide(*Component) : Hide(*Component);
		}
	}
	return NumShown == Goal;
}

void AStratumLoadArea::BeginPlay()
{
	Super::BeginPlay();

	Far.Collect(GetWorld(), FarTag);
	StandIn.Collect(GetWorld(), StandInTag);
	if (!FarTag.IsNone())
	{
		UE_LOG(LogStratum, Log, TEXT("Loading %s: %d parts far away"), *Stratum::GetLabel(this), Far.Components.Num());
		FWorldDelegates::LevelAddedToWorld.AddUObject(this, &AStratumLoadArea::OnLevelAdded);
	}
	if (!bRequested)
	{
		Far.Step(false, Far.Components.Num());
		// In case the layer was made with another initial state
		bLayerOn = true;
		SetLayer(false);
	}

	if (Zone || !Zones.IsEmpty())
	{
		float FirstDelay = 0.f;
		if (DataLayer)
		{
			// What is requested during BeginPlay is loaded before the first picture. After that not all places look for the player in the same frame.
			WatchZones();
			FirstDelay = 0.01f * (1 + GetUniqueID() % 10);
		}
		GetWorldTimerManager().SetTimer(ZoneTimer, this, &AStratumLoadArea::WatchZones, ZoneCheckInterval, true, FirstDelay);
	}
}

void AStratumLoadArea::OnLevelAdded(ULevel* Level, UWorld* World)
{
	if (Level && World == GetWorld())
	{
		const int32 Before = Far.Components.Num();
		// With nothing collected before, "all of them are shown" says nothing: then it counts whether the place is wanted
		if (Before == 0 && bRequested)
		{
			Far.Collect(World, FarTag);
		}
		else
		{
			Far.CollectLate(Level, FarTag);
		}
		if (Far.Components.Num() != Before)
		{
			UE_LOG(LogStratum, Log, TEXT("Loading %s: %d parts far away came later, with a place"), *Stratum::GetLabel(this), Far.Components.Num() - Before);
		}
	}
}

bool AStratumLoadArea::Covers(const FVector& Location) const
{
	return (Zone && Zone->Contains(Location))
		|| Zones.ContainsByPredicate([&Location](const AStratumZone* Other) { return Other && Other->Contains(Location); });
}

TArray<AStratumLoadArea*> AStratumLoadArea::FindAt(const UWorld* World, const FVector& Location)
{
	TArray<AStratumLoadArea*> Found;
	for (TActorIterator<AStratumLoadArea> It(World); It; ++It)
	{
		if (It->Covers(Location))
		{
			Found.Add(*It);
		}
	}
	return Found;
}

void AStratumLoadArea::WatchZones()
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (const APawn* Pawn = PC ? PC->GetPawn() : nullptr)
	{
		// The area asks itself, for all of its zones together
		Request(this, Covers(Pawn->GetActorLocation()));
	}
}

const UDataLayerInstance* AStratumLoadArea::FindLayer() const
{
	if (!bLayerSearched && DataLayer)
	{
		bLayerSearched = true;
		const UDataLayerManager* Manager = UDataLayerManager::GetDataLayerManager(GetWorld());
		const UDataLayerInstance* Instance = Manager ? Manager->GetDataLayerInstanceFromAsset(DataLayer) : nullptr;
		if (Instance && Instance->IsRuntime())
		{
			Layer = Instance;
		}
		else if (Manager)
		{
			UE_LOG(LogStratum, Warning, TEXT("%s: the data layer %s is %s, so the place can't be loaded with it"),
				*Stratum::GetLabel(this), *DataLayer->GetName(), Instance ? TEXT("not of the type Runtime") : TEXT("not in this map"));
		}
	}
	return Layer.Get();
}

void AStratumLoadArea::SetLayer(bool bOn)
{
	const UDataLayerInstance* Instance = FindLayer();
	UDataLayerManager* Manager = Instance ? UDataLayerManager::GetDataLayerManager(GetWorld()) : nullptr;
	if (Manager && bLayerOn != bOn)
	{
		bLayerOn = bOn;
		const EDataLayerRuntimeState Gone = bKeepInMemory && Phase != EPhase::Start ? EDataLayerRuntimeState::Loaded : EDataLayerRuntimeState::Unloaded;
		Manager->SetDataLayerInstanceRuntimeState(Instance, bOn ? EDataLayerRuntimeState::Activated : Gone);
	}
}

bool AStratumLoadArea::IsStreamed() const
{
	return DataLayer ? FindLayer() != nullptr : FindStreaming(GetWorld()) != nullptr;
}

void AStratumLoadArea::Request(const UObject* By, bool bOn)
{
	if (bOn)
	{
		RequestedBy.Add(By);
		GetWorldTimerManager().ClearTimer(ReleaseTimer);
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
	if (!bOn && DataLayer && ReleaseDelay > 0.f)
	{
		if (!GetWorldTimerManager().IsTimerActive(ReleaseTimer))
		{
			GetWorldTimerManager().SetTimer(ReleaseTimer, this, &AStratumLoadArea::Release, ReleaseDelay, false);
		}
		return;
	}
	SetRequested(bOn);
}

void AStratumLoadArea::Release()
{
	if (bRequested && RequestedBy.IsEmpty())
	{
		SetRequested(false);
	}
}

void AStratumLoadArea::SetRequested(bool bOn)
{
	bRequested = bOn;
	bReady = bOn && !IsStreamed() && Far.NumShown == Far.Components.Num() && StandIn.NumShown == 0;
	if (DataLayer)
	{
		// Goes later, when the stand-in is back, see Tick
		if (bOn)
		{
			SetLayer(true);
		}
	}
	else if (UWorldPartitionSubsystem* Streaming = FindStreaming(GetWorld()))
	{
		if (bOn)
		{
			Streaming->RegisterStreamingSourceProvider(this);
		}
		else
		{
			Streaming->UnregisterStreamingSourceProvider(this);
		}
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

	Timing.Step();
	const bool bStreamed = IsStreamed();
	const auto Took = [this]
	{
		return FString::Printf(TEXT("after %s, %.1f s of game time"), *Timing.ToString(), GetWorld()->GetTimeSeconds() - GameTimeAtRequest);
	};
	const auto IsLoaded = [this, bStreamed]
	{
		const UWorldPartitionSubsystem* Streaming = UWorld::GetSubsystem<UWorldPartitionSubsystem>(GetWorld());
		return !bStreamed || (Streaming && Streaming->IsStreamingCompleted(EWorldPartitionRuntimeCellState::Activated, { GetQuery() }, false));
	};

	switch (Phase)
	{
	case EPhase::Start:
		// Nobody asked for this place yet, so nothing of it should be here.
		if (bStreamed)
		{
			Report(TEXT("at the start"));
		}
		Phase = EPhase::Idle;
		break;

	case EPhase::Loading:
	{
		// With a stand-in the place has to be there first, or its mechanisms would hang in the air in front of the simple version.
		const bool bWithStandIn = !StandIn.Components.IsEmpty();
		if (bWithStandIn && !IsLoaded())
		{
			break;
		}
		// Once it is there it stays, because the request holds it. So the query, which is not free, ends here.
		bReady = Far.Step(true, PartsPerFrame) && StandIn.Step(false, PartsPerFrame) && (bWithStandIn || IsLoaded());
		if (bReady)
		{
			if (bStreamed)
			{
				Report(TEXT("ready ") + Took());
			}
			Phase = EPhase::Idle;
		}
		break;
	}

	case EPhase::Unloading:
	{
		// First the stand-in comes back, then the place goes. The other way round there would be a hole.
		if (!StandIn.Step(true, PartsPerFrame) || !Far.Step(false, PartsPerFrame))
		{
			break;
		}
		SetLayer(false);

		// Without a layer this waits as long as the player is close, because the player loads the surroundings too.
		int32 Loaded = 0, Total = 0;
		CountCells(Loaded, Total);
		if (Loaded == 0 || !bStreamed)
		{
			if (bStreamed)
			{
				Report(TEXT("unloaded ") + Took() + (DataLayer && bKeepInMemory ? TEXT(", still in memory") : TEXT("")));
			}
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
	FWorldDelegates::LevelAddedToWorld.RemoveAll(this);
	RequestedBy.Empty();
	bRequested = false;
	// These areas are always loaded, so when one ends the whole map does
	HiddenBy.Reset();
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
	if (const UDataLayerInstance* Instance = FindLayer())
	{
		// Exactly the cells of this layer, wherever they are
		Query.bSpatialQuery = false;
		Query.bDataLayersOnly = true;
		Query.DataLayers.Add(Instance->GetFName());
		return Query;
	}
	Query.bUseGridLoadingRange = false;
	Query.Radius = Radius;
	return Query;
}

void AStratumLoadArea::CountCells(int32& OutLoaded, int32& OutTotal) const
{
	OutLoaded = OutTotal = 0;
	const UWorldPartition* Partition = GetWorld()->GetWorldPartition();
	// Without its layer the query would find what belongs to others
	if (!Partition || !Partition->RuntimeHash || (DataLayer && !FindLayer()))
	{
		return;
	}
	const bool bLayer = DataLayer != nullptr;
	Partition->RuntimeHash->ForEachStreamingCellsQuery(GetQuery(), [bLayer, &OutLoaded, &OutTotal](const UWorldPartitionRuntimeCell* Cell)
	{
		// The query also returns what is always loaded. The cells of a layer are not spatially loaded either, but they are all meant.
		if (bLayer || Cell->IsSpatiallyLoaded())
		{
			++OutTotal;
			const EWorldPartitionRuntimeCellState State = Cell->GetCurrentState();
			OutLoaded += (bLayer ? State == EWorldPartitionRuntimeCellState::Activated : State != EWorldPartitionRuntimeCellState::Unloaded) ? 1 : 0;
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
	if (Counts.IsEmpty())
	{
		return TEXT("not counted");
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
