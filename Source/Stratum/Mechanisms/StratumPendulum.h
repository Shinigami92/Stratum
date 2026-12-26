#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumControl.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumPendulum.generated.h"

class UStaticMeshComponent;

/**
 * A heavy weight on a long rope. Every signal pulls at it once, and like a child on a swing it only goes higher if that happens at the right moment:
 * while it comes towards the puller, which is the actor's -X. When it swings high enough towards +X it strikes, and its effects run, a single time.
 *
 * The actor stands where the rope is held. Nothing can go wrong: whoever pulls without looking gets there as well, it only takes twice as long.
 */
UCLASS()
class STRATUM_API AStratumPendulum : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumPendulum();

	/** From the actor down to the middle of the weight. The time of a swing follows from it, as in reality. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pendulum", meta = (ClampMin = "100", Units = "cm"))
	float Length = 2900.f;

	/** It strikes when it gets this far towards +X. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pendulum", meta = (ClampMin = "1", ClampMax = "80", Units = "deg"))
	float StrikeAngle = 24.f;

	/** How much further it swings after a pull at the right moment. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pendulum", meta = (ClampMin = "0.1", Units = "deg"))
	float Gain = 7.f;

	/** Share of that if somebody has also pulled at a wrong moment since the last right one. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pendulum", meta = (ClampMin = "0.1", ClampMax = "1"))
	float CarelessShare = 0.5f;

	/** Seconds until only a third of the swing is left. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pendulum", meta = (ClampMin = "1", Units = "s"))
	float FadeTime = 200.f;

	/** Relative to the actor: where the rope of the puller comes from. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pendulum", meta = (MakeEditWidget))
	FVector PullFrom = FVector::ZeroVector;

	/** Relative to the middle of the weight: where that rope is tied to it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pendulum")
	FVector PullAt = FVector::ZeroVector;

	/** Of the rope mesh, which is made for a thickness of 1. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pendulum", meta = (ClampMin = "0.01"))
	float PullThickness = 1.f;

	/** Run when it strikes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pendulum")
	TArray<FStratumControlEffect> Effects;

	/** Heard at the weight. Names as in Stratum::PlaySound, none is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName PullSound;

	/** Where it turns around, louder the further it swings. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName TurnSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName StrikeSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (Units = "cm"))
	float SoundRadius = 9000.f;

	/** Degrees, positive towards +X. */
	UFUNCTION(BlueprintPure, Category = "Pendulum")
	float GetAngle() const { return static_cast<float>(FMath::RadiansToDegrees(Angle)); }

	UFUNCTION(BlueprintPure, Category = "Pendulum")
	bool HasStruck() const { return bStruck; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pendulum")
	TObjectPtr<USceneComponent> Root;

	/** Turns around the actor. What hangs on the rope hangs on this. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pendulum")
	TObjectPtr<USceneComponent> Arm;

	/** The weight. Where its mesh sits relative to its middle is set at the component. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pendulum")
	TObjectPtr<UStaticMeshComponent> Weight;

	/** Lies along +X, 10 m long. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pendulum")
	TObjectPtr<UStaticMeshComponent> PullRope;

private:
	/** 1 per second: how fast it swings, for small angles. */
	double GetRate() const;
	/** How far it would swing from here on, in radians. */
	double GetReach() const;
	void Strike();
	void RunEffects();
	void Apply();
	void Play(FName Sound, float Volume) const;

	/** Radians, and radians per second. */
	double Angle = 0.0;
	double Velocity = 0.0;
	/** How far it is meant to swing, in radians. It gets there softly, a weight like this doesn't jump. */
	double Wanted = 0.0;
	/** Only one pull counts while it comes towards the puller. */
	bool bPulled = false;
	/** Pulled while it went away from the puller. */
	bool bCareless = false;
	bool bStruck = false;
	/** Effects that are still waiting for their delay. */
	int32 PendingEffects = 0;
};
