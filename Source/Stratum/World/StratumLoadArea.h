#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/StratumLoadTiming.h"
#include "WorldPartition/WorldPartitionStreamingSource.h"
#include "StratumLoadArea.generated.h"

class AStratumZone;
class UDataLayerAsset;
class UDataLayerInstance;

/**
 * A place that can be loaded before the player gets there, without a loading screen.
 * Whoever hides the way there (a lift, a door, a train in a tunnel) calls Request(this, true) early and waits until IsReady().
 * Afterwards Request(this, false) lets the place go again, once nobody else needs it.
 *
 * What belongs to the place is either everything within Radius (World Partition unloads it when the player is far away as well),
 * or, with a DataLayer, exactly what lies in that layer, no matter where the player is.
 *
 * Writes to the log when the place is ready or unloaded, how long that took and the longest frame meanwhile.
 */
UCLASS()
class STRATUM_API AStratumLoadArea : public AActor, public IWorldPartitionStreamingSourceProvider
{
	GENERATED_BODY()

public:
	AStratumLoadArea();

	/** Everything closer than this is loaded. The default grid of World Partition is flat, height does not count there. No effect with a DataLayer. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading", meta = (ClampMin = "0", Units = "cm"))
	float Radius = 5000.f;

	/** The scenery of the place. Its type has to be Runtime, its initial state Unloaded, and its actors must not be spatially loaded. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	TObjectPtr<UDataLayerAsset> DataLayer;

	/**
	 * A place that was let go is only taken out of the world and stays in memory. Unloading it for real makes the engine collect garbage at once,
	 * which costs one long frame while the player walks on, and coming back would take longer. Off for places that need a lot of memory. Only with a DataLayer.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	bool bKeepInMemory = true;

	/** The place stays this much longer when nobody needs it any more, so that walking to and fro at the border of a zone changes nothing. Only with a DataLayer. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading", meta = (ClampMin = "0", Units = "s"))
	float ReleaseDelay = 4.f;

	/** Only for the log: how many loaded actors have this tag. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	FName PlaceTag;

	/**
	 * Actors with this tag only show while the place is requested: its fog and sky, its mechanisms, and what is too large for World Partition to unload.
	 * They have to be always loaded. Their collision stays.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	FName FarTag;

	/**
	 * Actors with this tag only show while the place does not: a simple version of it for the view from far away.
	 * They have to be always loaded. They go once the place is there, and are back before it goes. Every area needs a tag of its own.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	FName StandInTag;

	/** Optional: while the player is in here, the place is requested by itself. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	TObjectPtr<AStratumZone> Zone;

	/** The same as Zone. Being in any of them is enough. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	TArray<TObjectPtr<AStratumZone>> Zones;

	/** Starts or stops holding this place in memory. `By` can only take back its own request. */
	UFUNCTION(BlueprintCallable, Category = "Loading")
	void Request(const UObject* By, bool bOn);

	/** True while requested and once everything here is loaded and visible. Also true in a map without World Partition. */
	UFUNCTION(BlueprintPure, Category = "Loading")
	bool IsReady() const { return bRequested && bReady; }

	/** True if a player at this point needs the place, because one of the zones is there. */
	bool Covers(const FVector& Location) const;

	/** For a component that was made while the game runs: it shows and hides with the rest of its actor. */
	static void Include(USceneComponent& Component);

	/** All areas a player at this point needs. */
	static TArray<AStratumLoadArea*> FindAt(const UWorld* World, const FVector& Location);

	virtual void Tick(float DeltaSeconds) override;

	//~ IWorldPartitionStreamingSourceProvider
	virtual bool GetStreamingSource(FWorldPartitionStreamingSource& OutSource) const override;
	virtual const UObject* GetStreamingSourceOwner() const override { return this; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	enum class EPhase : uint8 { Start, Idle, Loading, Unloading };

	/** Actors of which some parts show and others don't yet. */
	struct FParts
	{
		/** What was visible at the start. The first NumShown of them are now. */
		TArray<TWeakObjectPtr<USceneComponent>> Components;
		int32 NumShown = 0;

		void Collect(const UWorld* World, FName Tag);
		/** What came with a part of the map that was loaded after the start. */
		void CollectLate(const ULevel* Level, FName Tag);
		int32 Add(const AActor* Actor, FName Tag);
		/** The last `Added` components are new. They show if everything did before. */
		void Settle(int32 Added);
		/** Shows or hides the next few. True once all of them are done. */
		bool Step(bool bShow, int32 MaxComponents);
	};

	/** False if everything here is loaded together with the map. */
	bool IsStreamed() const;
	/** The data layer in this map. Null without a DataLayer, or if this map doesn't have it. */
	const UDataLayerInstance* FindLayer() const;
	void SetLayer(bool bOn);

	FWorldPartitionStreamingQuerySource GetQuery() const;
	void CountCells(int32& OutLoaded, int32& OutTotal) const;
	FString CountActors() const;
	void Report(const FString& What) const;

	void OnLevelAdded(ULevel* Level, UWorld* World);
	void WatchZones();
	void Release();
	void SetRequested(bool bOn);

	EPhase Phase = EPhase::Start;
	FTimerHandle ZoneTimer;
	FTimerHandle ReleaseTimer;
	TSet<TWeakObjectPtr<const UObject>> RequestedBy;
	bool bRequested = false;
	bool bReady = false;
	/** The DataLayer was told to load, and not to go since then. */
	bool bLayerOn = false;

	mutable TWeakObjectPtr<const UDataLayerInstance> Layer;
	mutable bool bLayerSearched = false;

	/** Everything with the FarTag, and with the StandInTag. */
	FParts Far;
	FParts StandIn;

	/** Since the last time the place was requested or released. */
	FStratumLoadTiming Timing;
	double GameTimeAtRequest = 0.0;
};
