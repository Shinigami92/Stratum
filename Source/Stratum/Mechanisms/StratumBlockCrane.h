#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumBlockCrane.generated.h"

class UAudioComponent;
class UInstancedStaticMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

/** A place below the rail of a crane where blocks can stand on top of each other. */
USTRUCT(BlueprintType)
struct FStratumCraneStop
{
	GENERATED_BODY()

	/** Along the rail, from the actor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane", meta = (Units = "cm"))
	float Along = 0.f;

	/** What the lowest block stands on, above the actor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane", meta = (Units = "cm"))
	float Floor = 0.f;

	/** How many are here at the beginning. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane", meta = (ClampMin = "0", ClampMax = "3"))
	int32 Blocks = 0;

	/** How many fit here. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane", meta = (ClampMin = "1", ClampMax = "3"))
	int32 Room = 1;
};

/**
 * A crane with which the player builds. It runs along the actor's X axis from stop to stop, sets the block on its hook down and takes one that stands there.
 * MOVE_TO_START and MOVE_TO_END: one stop back or on, as often as one likes, also while it moves. TOGGLE: the hook goes down where the crane stands or where it is going to.
 * POWER_OFF: the work is accepted. The whole crane goes aside and what was built stays.
 *
 * Every use counts at once and the crane follows. So a saved game never has a block half way, and no block can get lost.
 * The hook waits while the player is below it or on its block. A hanging block has to pass above everybody, see HangHeight.
 */
UCLASS()
class STRATUM_API AStratumBlockCrane : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumBlockCrane();

	/** In the order of the rail, at most 15. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane")
	TArray<FStratumCraneStop> Stops;

	/** Where it stands at the beginning. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane", meta = (ClampMin = "0"))
	int32 StartStop = 0;

	/** One more block, on the hook at the beginning. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane")
	bool bStartsLoaded = true;

	/** After setting down a block it fetches the next one from the first stop by itself. Nothing can be set down there. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane")
	bool bFetches = true;

	/** Its origin is the middle of its upper side. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane")
	TObjectPtr<UStaticMesh> BlockMesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane", meta = (ClampMin = "1", Units = "cm"))
	float BlockHeight = 100.f;

	/** The lower side of the rail, above the actor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane", meta = (Units = "cm"))
	float RailHeight = 760.f;

	/** The upper side of a block that hangs, above the actor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane", meta = (Units = "cm"))
	float HangHeight = 580.f;

	/** The hook waits while the middle of the player's body is closer than this to the sides of its block. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane", meta = (ClampMin = "0", Units = "cm"))
	float KeepAway = 85.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane", meta = (ClampMin = "1", Units = "CentimetersPerSecond"))
	float TrolleySpeed = 260.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane", meta = (ClampMin = "1", Units = "CentimetersPerSecond"))
	float HookSpeed = 280.f;

	/** Of everything that moves here, in cm/s per second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane", meta = (ClampMin = "1"))
	float Acceleration = 260.f;

	/** The hook rests this long after it took or set down a block. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane", meta = (ClampMin = "0", Units = "s"))
	float GripTime = 0.5f;

	/** Where the whole crane goes without power, relative to the actor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane")
	FVector AwayOffset = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane", meta = (ClampMin = "1", Units = "CentimetersPerSecond"))
	float AwaySpeed = 150.f;

	/** Without power it follows no control. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crane")
	bool bPowered = true;

	/** Heard at the trolley while it rolls or the whole crane goes aside, the louder the faster. Names as in Stratum::PlaySound, none is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName LoopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float LoopVolume = 1.f;

	/** Heard at the hook while it goes up or down. Silent while it waits for the player to go away. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName HookLoopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float HookLoopVolume = 1.f;

	/** When it begins to move. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName StartSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName TakeSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName SetSound;

	/** When the whole crane goes aside. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName AwaySound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (Units = "cm"))
	float SoundRadius = 5000.f;

	/** True while anything of it moves. */
	UFUNCTION(BlueprintPure, Category = "Crane")
	bool IsMoving() const { return IsActorTickEnabled(); }

	/** The stop where it stands or where it is going to. */
	UFUNCTION(BlueprintPure, Category = "Crane")
	int32 GetStop() const { return Stop; }

	/** Blocks at a stop, counting what the crane has accepted but not done yet. */
	UFUNCTION(BlueprintPure, Category = "Crane")
	int32 GetNumBlocks(int32 Index) const { return Counts.IsValidIndex(Index) ? Counts[Index] : 0; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Crane")
	TObjectPtr<USceneComponent> Root;

	/** What the trolley runs on. Its origin is the lower side of the rail above the actor. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Crane")
	TObjectPtr<UStaticMeshComponent> Bridge;

	/** Its origin is the lower side of the rail. Other actors can hang on it. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Crane")
	TObjectPtr<UStaticMeshComponent> Trolley;

	/** 100 cm long, down from its origin at the trolley. It is stretched to the hook. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Crane")
	TObjectPtr<UStaticMeshComponent> Rope;

	/** Its origin rests on the upper side of the block. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Crane")
	TObjectPtr<UStaticMeshComponent> Hook;

	/** Shows the blocks in the editor. Empty in the game. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Crane")
	TObjectPtr<UInstancedStaticMeshComponent> Preview;

private:
	enum class EPhase : uint8 { Rolling, Lowering, Gripping, Raising };

	/** Go to a stop, then take a block there or set one down. */
	struct FTask
	{
		int32 Stop = 0;
		bool bTake = false;
	};

	/** Something that moves along a line and starts and stops softly. */
	struct FDrive
	{
		double At = 0.0;
		double Velocity = 0.0;

		void Put(double Place);
		/** Returns true when it is there. */
		bool Step(double Seconds, double Goal, double MaxSpeed, double SpeedUp);
	};

	/** As it is at the beginning, without moving there. */
	void PutAtStart();
	/** Everything stands where Counts, Stop, bLoaded and bPowered want it. */
	void PutAll();
	void MakeBlocks();
	int32 GetNumAtStart() const;

	bool CanUseHook() const;
	void UseHook();
	void SetPower(bool bOn);
	void Grip();
	/** Height of the hook at which this task is done. */
	double GetWorkHeight(const FTask& Task) const;
	/** Seconds for the hook in this frame, none while the player is in its way. */
	double GetHookTime(double DeltaSeconds);
	bool IsSomebodyInTheWay() const;

	FVector GetAway() const { return AwayOffset.GetSafeNormal() * AwayDrive.At; }
	FVector GetBlockPlace(int32 Index, int32 Level) const;
	void ShowAll();
	void StartMoving();
	void PlayOnce(FName Sound) const;
	/** Share: how fast that part is, 0 to 1 of its full speed. */
	void DriveLoop(TObjectPtr<UAudioComponent>& InLoop, FName Sound, USceneComponent* Part, float Volume, double Share, float DeltaSeconds);

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Blocks;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> TrolleyLoop;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> HookLoop;

	// What counts, and what is saved
	int32 Stop = 0;
	bool bLoaded = false;
	TArray<int32> Counts;

	// What one sees: it follows, task after task
	TArray<FTask> Tasks;
	EPhase Phase = EPhase::Rolling;
	/** For every stop the numbers of its blocks, the lowest one first. */
	TArray<TArray<int32>> Standing;
	int32 Hanging = INDEX_NONE;
	FDrive TrolleyDrive;
	/** Height of the hook above the actor. */
	FDrive HookDrive;
	FDrive AwayDrive;
	double GripLeft = 0.0;
	/** 0 while the hook waits for the player to go away, 1 while it works, with a soft change in between. */
	double Pace = 1.0;
};
