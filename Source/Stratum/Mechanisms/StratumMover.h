#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumMover.generated.h"

class UAudioComponent;
class UStaticMeshComponent;

/** A part of the way with its own speed, such as an opening in the wall that a lift passes. */
USTRUCT(BlueprintType)
struct FStratumSlowPart
{
	GENERATED_BODY()

	/** Along the way, from the start position. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover", meta = (Units = "cm"))
	float From = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover", meta = (Units = "cm"))
	float To = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover", meta = (ClampMin = "1", Units = "CentimetersPerSecond"))
	float Speed = 100.f;
};

/**
 * Moves one mesh between two positions at constant speed. Doors and lifts are both movers.
 * With Acceleration it starts and stops softly and can be slower on parts of the way.
 * With CyclePause it goes there and back by itself, like a counterweight the player can ride on.
 * DriveTo lets something else decide where it is, such as AStratumCrank.
 */
UCLASS()
class STRATUM_API AStratumMover : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumMover();

	/** End position, relative to the start. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover", meta = (MakeEditWidget))
	FVector EndOffset = FVector(0.f, 0.f, 300.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover", meta = (ClampMin = "1", Units = "CentimetersPerSecond"))
	float Speed = 100.f;

	/** Above 0 it speeds up and slows down by this much per second, in cm/s. For long lifts. Not in a cycle, that has CycleRamp. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover", meta = (ClampMin = "0"))
	float Acceleration = 0.f;

	/** Only with Acceleration. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover")
	TArray<FStratumSlowPart> SlowParts;

	/** Where it stands at the beginning: 0 is the start, 1 the end. In between it has a third stop there, see MoveToRest. In the editor it is always drawn at the start. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover", meta = (ClampMin = "0", ClampMax = "1"))
	float RestPart = 0.f;

	/** Without power the mover ignores its controls. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover")
	bool bPowered = true;

	/** Toggle does nothing while it moves. Whoever presses or pulls again because nothing seems to happen would only turn it around, and never learn where it goes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover")
	bool bFinishFirst = true;

	/** Hidden and without collision once it arrived at the end, together with everything attached to it. For what leaves for good. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover")
	bool bHideAtEnd = false;

	/** Above 0 it goes there and back as long as it has power and waits this long at both ends. Then it follows no control except power. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cycle", meta = (ClampMin = "0", Units = "s"))
	float CyclePause = 0.f;

	/** Where in its cycle it begins, 0 to 1. Two movers with 0 and 0.5 always go against each other. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cycle", meta = (ClampMin = "0", ClampMax = "1"))
	float CycleShift = 0.f;

	/** Seconds to reach full speed and to stop again, only in a cycle. Soft, because the player may stand on it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cycle", meta = (ClampMin = "0", Units = "s"))
	float CycleRamp = 1.5f;

	/** Heard at the moving mesh while it moves. Names as in Stratum::PlaySound, none is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName LoopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float LoopVolume = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName StartSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName StopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (Units = "cm"))
	float SoundRadius = 4000.f;

	/** Returns false without power. */
	UFUNCTION(BlueprintCallable, Category = "Mover")
	bool MoveTo(bool bEnd);

	/** Sends the mover to the opposite end. While moving, it reverses. Controls only get that far without bFinishFirst. */
	UFUNCTION(BlueprintCallable, Category = "Mover")
	bool Toggle() { return MoveTo(!bTargetEnd); }

	/** Goes to RestPart. Returns false without power. */
	UFUNCTION(BlueprintCallable, Category = "Mover")
	bool MoveToRest();

	/**
	 * Goes to this part of the way, 0 to 1, and stays there. At most as fast as Speed, it never jumps. Needs no power, because somebody pushes it.
	 * Can be called every frame. Ends with the next MoveTo. Not in a cycle.
	 */
	UFUNCTION(BlueprintCallable, Category = "Mover")
	void DriveTo(float Part);

	/** A save made on the way there counts as if nobody had driven it. For something that carries its own crank: half way, nobody could reach that any more. */
	void ForgetDriveOnWay() { bForgetsDrive = true; }

	/** True while DriveTo decides where it is. */
	UFUNCTION(BlueprintPure, Category = "Mover")
	bool IsDriven() const { return bDriven; }

	/** True once bHideAtEnd took it away. */
	UFUNCTION(BlueprintPure, Category = "Mover")
	bool IsGone() const { return bGone; }

	UFUNCTION(BlueprintPure, Category = "Mover")
	bool IsMoving() const { return IsCycling() ? bUnderWay : IsActorTickEnabled(); }

	UFUNCTION(BlueprintPure, Category = "Mover")
	bool IsCycling() const { return CyclePause > 0.f; }

	/** Seconds for the way there, the way back and both pauses. */
	float GetCycleTime() const;

	/** 0 at the start, 1 at the end. */
	UFUNCTION(BlueprintPure, Category = "Mover")
	float GetProgress() const { return Progress; }

	UFUNCTION(BlueprintPure, Category = "Mover")
	UStaticMeshComponent* GetMovingMesh() const { return MovingMesh; }

	virtual void Tick(float DeltaSeconds) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	/** 0 to 1 of LoopVolume, for a mover that can wait on its way. */
	void SetLoopShare(float Share);

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mover")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mover")
	TObjectPtr<UStaticMeshComponent> MovingMesh;

private:
	/** Seconds from one end to the other in a cycle. */
	float GetWayTime() const;
	void TickCycle(float DeltaSeconds);
	/** Puts the mesh where it belongs at the current time of the cycle. */
	void PlaceInCycle();

	/** One step with Acceleration towards a place on the way, in cm. Returns true when it is there. */
	bool TickSoft(double DeltaSeconds, double Goal);

	void SetGone(bool bNewGone);
	/** Stands at this part of the way, without moving there. */
	void PutAt(float Part);

	void PlayOnce(FName Sound) const;
	void StartLoop();
	void StopLoop();

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Loop;

	float Progress = 0.f;
	/** Only with Acceleration: where it is in cm and how fast, towards the end or, below 0, towards the start. */
	double Along = 0.0;
	double Velocity = 0.0;
	bool bTargetEnd = false;

	bool bDriven = false;
	bool bForgetsDrive = false;
	/** Only while driven, 0 to 1. */
	float DriveGoal = 0.f;
	/** Seconds at the goal. Whoever drives it goes on in small steps, so a short rest is no stop. */
	float RestTime = 0.f;
	bool bGone = false;

	/** Seconds of the cycle with power. */
	double CycleClock = 0.0;
	bool bUnderWay = false;
};
