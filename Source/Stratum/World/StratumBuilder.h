#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StratumBuilder.generated.h"

class UAudioComponent;
class UInstancedStaticMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

/**
 * Something in the distance that is still being built: a few machines ride on posts, bring blocks and put them on top of each other.
 *
 * It grows along the actor's own Z axis, so a turned actor builds a bridge or something that hangs from above.
 * Everything follows from the world time, nothing has to be saved. When all blocks are placed, time runs backwards for the machines:
 * they take it apart again down to `PlacedAtStart` and then start over.
 * Only to look at: no collision, no shadow.
 */
UCLASS()
class STRATUM_API AStratumBuilder : public AActor
{
	GENERATED_BODY()

public:
	AStratumBuilder();

	/** Where the blocks end up, relative to the actor, in the order in which they are placed. The origin of a block is the middle of its bottom. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Builder")
	TArray<FTransform> Blocks;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Builder", meta = (ClampMin = "0"))
	int32 PlacedAtStart = 0;

	/** One machine per post, at most MaxMachines. X and Y are the post, Z is where a machine picks up its blocks. That place should be out of sight. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Builder")
	TArray<FVector> Posts;

	/** Time a machine needs for one block and the way back. The machines take turns, so the next block comes after Cycle / number of posts. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Builder", meta = (ClampMin = "1", Units = "s"))
	float Cycle = 36.f;

	/** How far above its place a block arrives before it is lowered. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Builder", meta = (Units = "cm"))
	float Clearance = 7000.f;

	/** Distance between post and block during the ride. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Builder", meta = (ClampMin = "0", Units = "cm"))
	float RestReach = 21000.f;

	/** Direction of the arm during the ride, in degrees. 0 points at the actor's Z axis, 180 away from it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Builder", meta = (Units = "deg"))
	float RestYaw = 150.f;

	/** Size of climber and arm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Builder", meta = (ClampMin = "0.01"))
	float MachineScale = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Builder")
	TObjectPtr<UStaticMesh> BlockMesh;

	/** Rides along the post. Origin in the axis of the post, at the height of the bottom of the block it carries. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Builder")
	TObjectPtr<UStaticMesh> ClimberMesh;

	/** Holds the block. Origin at the origin of the block, X points away from the post. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Builder")
	TObjectPtr<UStaticMesh> ArmMesh;

	/** Optional glowing part on every climber. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Builder")
	TObjectPtr<UStaticMesh> LampMesh;

	/** Relative to the climber. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Builder")
	FTransform Lamp;

	/**
	 * How far away it can be heard: the drone of the machines, and every block that is set down, which comes as late as sound does. In cm, silent at 0.
	 * Below 0 it follows from the size of the blocks, so that something large is heard from as far as it is meant to be seen.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	float SoundRadius = -1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float SoundVolume = 1.f;

	static constexpr int32 MaxMachines = 4;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Builder")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Builder")
	TObjectPtr<UInstancedStaticMeshComponent> Placed;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Builder")
	TArray<TObjectPtr<UStaticMeshComponent>> Climbers;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Builder")
	TArray<TObjectPtr<UStaticMeshComponent>> Arms;

	/** The block each machine carries right now. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Builder")
	TArray<TObjectPtr<UStaticMeshComponent>> Loads;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Builder")
	TArray<TObjectPtr<UStaticMeshComponent>> Lamps;

private:
	void SetUp();

	/** Puts everything where it belongs `Time` seconds after the start. */
	void Show(double Time);
	void ShowPlaced(int32 Count);
	void ShowMachine(int32 Machine, double Time, double Step);

	int32 NumMachines() const { return FMath::Min(Posts.Num(), MaxMachines); }

	float GetSoundRadius() const;
	/** A block was set down. */
	void SoundBlock(const FVector& Location);
	void SoundMachines(bool bOn);

	/** The drone, at the first machine. */
	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Loop;
};
