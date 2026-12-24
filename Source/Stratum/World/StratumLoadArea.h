#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/StratumLoadTiming.h"
#include "WorldPartition/WorldPartitionStreamingSource.h"
#include "StratumLoadArea.generated.h"

/**
 * A place that can be loaded before the player gets there, without a loading screen.
 * Whoever hides the way there (a lift, a door, a train in a tunnel) calls Request(true) early and waits until IsReady().
 * Afterwards Request(false) lets World Partition unload the place again as soon as the player is far away.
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

	/** Starts or stops holding this place in memory. */
	UFUNCTION(BlueprintCallable, Category = "Loading")
	void Request(bool bOn);

	/** True while requested and once everything here is loaded and visible. Also true in a map without World Partition. */
	UFUNCTION(BlueprintPure, Category = "Loading")
	bool IsReady() const { return bRequested && bReady; }

	virtual void Tick(float DeltaSeconds) override;

	//~ IWorldPartitionStreamingSourceProvider
	virtual bool GetStreamingSource(FWorldPartitionStreamingSource& OutSource) const override;
	virtual const UObject* GetStreamingSourceOwner() const override { return this; }

protected:
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	enum class EPhase : uint8 { Start, Idle, Loading, Unloading };

	FWorldPartitionStreamingQuerySource GetQuery() const;
	void CountCells(int32& OutLoaded, int32& OutTotal) const;
	FString CountActors() const;
	void Report(const FString& What) const;

	EPhase Phase = EPhase::Start;
	bool bRequested = false;
	bool bReady = false;
	/** Since the last call of Request that changed something. */
	FStratumLoadTiming Timing;
	double GameTimeAtRequest = 0.0;
};
