#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumTurntable.generated.h"

class UAudioComponent;
class UStaticMeshComponent;

/**
 * Something heavy that turns around the actor's own Z axis from one stop to the next: a bridge, the arm of a crane, the blades of a fan.
 * The actor itself may stand in any direction, so the axis can also lie flat. Other actors can hang on MovingMesh.
 */
UCLASS()
class STRATUM_API AStratumTurntable : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumTurntable();

	/** Yaw of every stop, relative to the actor. It begins at the first one. Between two stops it turns by exactly their difference, also if that is more than half a turn. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turntable")
	TArray<float> Stops = { 0.f, 90.f };

	/** After the last stop it goes on in the same direction to the first one. Otherwise it goes back through all of them. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turntable")
	bool bAround = false;

	/** The most it reaches between two stops. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turntable", meta = (ClampMin = "0.1", Units = "deg/s"))
	float Speed = 9.f;

	/** Seconds to reach full speed and to stop again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turntable", meta = (ClampMin = "0", Units = "s"))
	float RampTime = 2.f;

	/** Seconds to stop from full speed. Below 0 the same as RampTime. Close to 0 for what falls down and hits the ground. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turntable", meta = (Units = "s"))
	float StopTime = -1.f;

	/** Without power it follows no control. A turn that has begun is finished. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turntable")
	bool bPowered = true;

	/** Heard at the moving mesh while it turns. Names as in Stratum::PlaySound, none is silent. */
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

	/** Returns false if it has no power or no such stop. */
	UFUNCTION(BlueprintCallable, Category = "Turntable")
	bool TurnTo(int32 Index);

	UFUNCTION(BlueprintPure, Category = "Turntable")
	bool IsTurning() const { return IsActorTickEnabled(); }

	/** The stop where it stands, or the one it turns to. */
	UFUNCTION(BlueprintPure, Category = "Turntable")
	int32 GetStop() const { return Stop; }

	UFUNCTION(BlueprintPure, Category = "Turntable")
	bool IsAtStop(int32 Index) const { return Stop == Index && !IsTurning(); }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Turntable")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Turntable")
	TObjectPtr<UStaticMeshComponent> MovingMesh;

private:
	bool TurnToNext();
	/** Turns on by this angle and calls that place the stop with this number. */
	bool TurnBy(double Degrees, int32 NewStop);
	void Apply();
	void PlayOnce(FName Sound) const;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Loop;

	int32 Stop = 0;
	/** Direction through the stops, 1 or -1. Only without bAround. */
	int32 Step = 1;

	/** Degrees. Both go on growing with bAround, so that it never turns back. */
	double Yaw = 0.0;
	double Goal = 0.0;
	/** Degrees per second, positive in the direction of growing Yaw. */
	double Velocity = 0.0;
};
