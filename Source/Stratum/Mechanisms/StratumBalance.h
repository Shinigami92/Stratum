#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumControl.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumBalance.generated.h"

class UAudioComponent;
class UStaticMeshComponent;

/** Something that hangs from a hoist above one side of a balance until its control lets it down on it. */
USTRUCT(BlueprintType)
struct FStratumBalanceLoad
{
	GENERATED_BODY()

	/** Whoever asks for this load. MOVE_TO_END lets it down, MOVE_TO_START lifts it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance")
	TObjectPtr<AActor> Control;

	/** Stands in the level where it hangs while it is lifted. Its origin is its lower side. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance")
	TObjectPtr<AActor> Load;

	/** What it hangs from: origin above, 10 m long along X, scaled to its length. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance")
	TArray<TObjectPtr<AActor>> Ropes;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance")
	bool bLeft = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance", meta = (ClampMin = "1"))
	int32 Units = 1;

	/** Where its lower side is once it lies there, above the origin of that side. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance", meta = (Units = "cm"))
	float Rest = 0.f;
};

/**
 * Two huge weights on one rope over a wheel. The heavier side sinks: one step for every unit, and at every load one sees how many units it has.
 * What belongs to the sides hangs on the components Left and Right, and turns with Wheel. In the level both stand as they do without any load, see StartLevel.
 *
 * Every use counts at once and what one sees follows, so it can be used while it moves and a saved game never has a load half way. Everything can be taken back as often
 * as one likes. Once both sides stand equally high and at rest, it is locked for good and the effects run.
 */
UCLASS()
class STRATUM_API AStratumBalance : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumBalance();

	/** At most 31. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance")
	TArray<FStratumBalanceLoad> Loads;

	/** By how many units the left side is heavier without any load. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance")
	int32 StartLevel = 0;

	/** How far both sides move for one unit. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance", meta = (ClampMin = "1", Units = "cm"))
	float StepHeight = 100.f;

	/** From the axis of the wheel to the rope. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance", meta = (ClampMin = "1", Units = "cm"))
	float WheelRadius = 500.f;

	/** Ropes of the two sides, like those of a load. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance")
	TArray<TObjectPtr<AActor>> LeftRopes;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance")
	TArray<TObjectPtr<AActor>> RightRopes;

	/** Seconds for the way of a load. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance", meta = (ClampMin = "0.1", Units = "s"))
	float LoadTime = 2.4f;

	/** Seconds for one swing to and fro, if nothing slowed it down. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance", meta = (ClampMin = "0.5", Units = "s"))
	float SwingTime = 4.2f;

	/** Below 1 it swings a bit too far before it stops. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance", meta = (ClampMin = "0.2", ClampMax = "1.5"))
	float Damping = 0.62f;

	/** Run once, when it is in balance. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Balance")
	TArray<FStratumControlEffect> Effects;

	/** Names as in Stratum::PlaySound, none is silent. Heard at the wheel while the sides move, the louder the faster. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName LoopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float LoopVolume = 1.f;

	/** At a load that begins to move, that has been set down, and that leaves the side it lay on. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName HoistSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName SetSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName LiftSound;

	/** Where a side turns around or stops. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName TurnSound;

	/** When it locks. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName LockSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (Units = "cm"))
	float SoundRadius = 9000.f;

	/** By how many units the left side is heavier, counting every load that was asked for. 0 is in balance. */
	UFUNCTION(BlueprintPure, Category = "Balance")
	int32 GetTilt() const { return GetTiltOf(Mask); }

	/** True once it is locked. */
	UFUNCTION(BlueprintPure, Category = "Balance")
	bool IsSolved() const { return bSolved; }

	virtual void Tick(float DeltaSeconds) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Balance")
	TObjectPtr<USceneComponent> Root;

	/** What goes up and down. Left is where +Y of the actor points. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Balance")
	TObjectPtr<USceneComponent> Left;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Balance")
	TObjectPtr<USceneComponent> Right;

	/** Turns around the X axis of the actor. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Balance")
	TObjectPtr<UStaticMeshComponent> Wheel;

private:
	/** What one sees of a load. */
	struct FHoist
	{
		/** 0 lifted, 1 set down. */
		double At = 0.0;
		/** Share of the full speed, negative while it goes up. */
		double Pace = 0.0;
		/** Where it hangs, in the world. */
		FVector Lifted = FVector::ZeroVector;
	};

	/** A rope that gets longer and shorter. */
	struct FRope
	{
		TWeakObjectPtr<AActor> Actor;
		FVector Scale = FVector::OneVector;
		/** Height of what hangs on it at the beginning. */
		double Start = 0.0;
		/** Number of a load, or one of the two sides. */
		int32 Of = 0;
	};

	bool IsDown(int32 Index) const { return (Mask & (1 << Index)) != 0; }
	int32 GetTiltOf(int32 Which) const;
	/** The load the sender stands for, or none. */
	int32 FindLoad() const;
	double GetHeightOf(int32 Rope) const;
	void AddRopes(const TArray<TObjectPtr<AActor>>& Actors, int32 Of);
	/** Returns true if every load is where it was asked to be. */
	bool TickLoads(double Seconds);
	/** Everything stands where Mask wants it. */
	void PutAll();
	void Show();
	void Lock();
	void RunEffects();
	void Play(FName Sound, const FVector& Location, float Volume = 1.f, float Pitch = 1.f) const;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Loop;

	TArray<FHoist> Hoists;
	TArray<FRope> Ropes;
	/** Height of both sides in balance, relative to the actor. */
	double LeftHome = 0.0;
	double RightHome = 0.0;

	/** One bit for every load that is down. */
	int32 Mask = 0;
	bool bSolved = false;

	/** What one sees: units by which the left side is too low, and units per second. */
	double Lean = 0.0;
	double Velocity = 0.0;
	/** The units that lie on it at the moment, with soft changes. */
	double Pull = 0.0;
};
