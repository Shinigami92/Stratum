#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/StratumLoadTiming.h"
#include "WorldPartition/WorldPartitionStreamingSource.h"
#include "StratumLoadArea.generated.h"

class AStratumZone;

/**
 * A place that can be loaded before the player gets there, without a loading screen.
 * Whoever hides the way there (a lift, a door, a train in a tunnel) calls Request(this, true) early and waits until IsReady().
 * Afterwards Request(this, false) lets World Partition unload the place again as soon as the player is far away and nobody else needs it.
 *
 * Writes to the log when the place is ready or unloaded, how long that took and the longest frame meanwhile.
 */
UCLASS()
class STRATUM_API AStratumLoadArea : public AActor, public IWorldPartitionStreamingSourceProvider
{
	GENERATED_BODY()

public:
	AStratumLoadArea();

	/** Everything closer than this is loaded. The default grid of World Partition is flat, height does not count there. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading", meta = (ClampMin = "0", Units = "cm"))
	float Radius = 5000.f;

	/** Only for the log: how many loaded actors have this tag. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	FName PlaceTag;

	/**
	 * Actors with this tag only show while the place is requested: its fog and sky, and what is too large for World Partition to unload.
	 * They have to be always loaded. Their collision stays.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	FName FarTag;

	/** Optional: while the player is in here, the place is requested by itself. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	TObjectPtr<AStratumZone> Zone;

	/** Starts or stops holding this place in memory. `By` can only take back its own request. */
	UFUNCTION(BlueprintCallable, Category = "Loading")
	void Request(const UObject* By, bool bOn);

	/** True while requested and once everything here is loaded and visible. Also true in a map without World Partition. */
	UFUNCTION(BlueprintPure, Category = "Loading")
	bool IsReady() const { return bRequested && bReady; }

	virtual void Tick(float DeltaSeconds) override;

	//~ IWorldPartitionStreamingSourceProvider
	virtual bool GetStreamingSource(FWorldPartitionStreamingSource& OutSource) const override;
	virtual const UObject* GetStreamingSourceOwner() const override { return this; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	enum class EPhase : uint8 { Start, Idle, Loading, Unloading };

	FWorldPartitionStreamingQuerySource GetQuery() const;
	void CountCells(int32& OutLoaded, int32& OutTotal) const;
	FString CountActors() const;
	void Report(const FString& What) const;

	void WatchZone();

	/** Shows or hides the next few components with the FarTag. True once all of them are done. */
	bool StepFar(int32 MaxComponents);

	EPhase Phase = EPhase::Start;
	FTimerHandle ZoneTimer;
	TSet<TWeakObjectPtr<const UObject>> RequestedBy;
	bool bRequested = false;
	bool bReady = false;

	/** Everything with the FarTag that is visible while the place shows. The first NumFarShown of them do. */
	TArray<TWeakObjectPtr<USceneComponent>> Far;
	int32 NumFarShown = 0;
	/** Since the last call of Request that changed something. */
	FStratumLoadTiming Timing;
	double GameTimeAtRequest = 0.0;
};
