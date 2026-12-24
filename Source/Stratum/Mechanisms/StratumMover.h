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

	/** Without power the mover ignores its controls. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover")
	bool bPowered = true;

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

	/** Sends the mover to the opposite end. While moving, it reverses. */
	UFUNCTION(BlueprintCallable, Category = "Mover")
	bool Toggle() { return MoveTo(!bTargetEnd); }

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

	/** One step with Acceleration. Returns true when it arrived. */
	bool TickSoft(double DeltaSeconds);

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

	/** Seconds of the cycle with power. */
	double CycleClock = 0.0;
	bool bUnderWay = false;
};
