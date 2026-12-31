#pragma once

#include "CoreMinimal.h"
#include "Mechanisms/StratumControl.h"
#include "StratumLever.generated.h"

/**
 * A control with a handle that has to be pulled down. The effects run when it arrives.
 * A hand at the handle pulls it itself, from further away it moves on its own.
 * With bCanGoBack it can be pushed up again, so that one supply line feeds one thing or another. With bPullDown it is a chain that hangs from the ceiling.
 */
UCLASS()
class STRATUM_API AStratumLever : public AStratumControl
{
	GENERATED_BODY()

public:
	AStratumLever();

	/** Pitch of the handle around its own origin at rest. The handle mesh points along its X axis. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lever", meta = (Units = "deg"))
	float UpAngle = 45.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lever", meta = (Units = "deg"))
	float DownAngle = -45.f;

	/** Time for the whole way when it moves on its own. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lever", meta = (ClampMin = "0.05", Units = "s"))
	float SwingTime = 0.5f;

	/** Used again, it goes back up and runs BackEffects, as often as one likes. bOnce has no meaning then. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lever")
	bool bCanGoBack = false;

	/** Only with bCanGoBack: run when it arrives at the top again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lever")
	TArray<FStratumControlEffect> BackEffects;

	/** The handle does not turn, it goes straight down by Travel, like something that hangs on a chain. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lever")
	bool bPullDown = false;

	/** Only with bPullDown. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lever", meta = (ClampMin = "5", Units = "cm"))
	float Travel = 35.f;

	/** A thin cord with a knob instead of a chain, like at a lamp: it only clicks, and it always goes back up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lever", meta = (EditCondition = "bPullDown"))
	bool bCord = false;

	/**
	 * Only for a cord: how far it swings now and then, while the player is near, it would do something and nobody has pulled it yet. 0: never.
	 * A hand that takes it ends that at once.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lever", meta = (EditCondition = "bCord", ClampMin = "0", ClampMax = "15", Units = "deg"))
	float HintSwing = 0.f;

	/** How loud the room answers when it has worked: what it switched runs through the walls, 0 to 1. One that goes back and forth gets half of it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lever", meta = (ClampMin = "0"))
	float RoomVolume = 1.f;

	/** True between the first touch and the end of its way. */
	UFUNCTION(BlueprintPure, Category = "Lever")
	bool IsMoving() const { return State != EState::Resting && State != EState::Down; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual bool CanInteract(const FStratumInteraction& Interaction) const override;
	virtual bool IsForWholeHand() const override { return true; }
	virtual FStratumUse GetUse() const override;
	virtual void BeginInteract(const FStratumInteraction& Interaction) override;
	virtual void EndInteract(const FStratumInteraction& Interaction) override;
	virtual bool GetGrip(const FStratumInteraction& Interaction, FStratumGrip& Grip) const override;
	virtual bool ActsOn(const AActor* Receiver) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;
	virtual void SetHighlight(float Value) override;
	virtual void SetLamp(float Value) override;
	virtual bool HasPower() const override;
	virtual bool IsSpent() const override { return !bCanGoBack && Super::IsSpent(); }
	virtual bool KeepsState() const override { return bCanGoBack || Super::KeepsState(); }
	/** While effects of the last use still wait, the next use would mix them with its own. */
	virtual bool IsBusy() const override { return (bCanGoBack || !bOnce) && PendingEffects > 0; }
	virtual const TArray<FStratumControlEffect>& GetLastEffects() const override { return bCanGoBack && !bUsed ? BackEffects : Effects; }

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lever")
	TObjectPtr<UStaticMeshComponent> Handle;

	/** Only levers for something large have these four, SM_Link_* of control_shapes.py: a pin in the handle moves a rack, that turns a wheel, and the wheel lifts a weight. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lever")
	TObjectPtr<UStaticMeshComponent> LinkBase;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lever")
	TObjectPtr<UStaticMeshComponent> LinkRack;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lever")
	TObjectPtr<UStaticMeshComponent> LinkPin;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lever")
	TObjectPtr<UStaticMeshComponent> LinkWeight;

private:
	enum class EState : uint8
	{
		Resting,
		/** A hand pulls it. */
		Held,
		GoingDown,
		GoingUp,
		/** It has worked and would go back, but the hand is still there. */
		Kept,
		Down
	};

	/** True if it is down and the next use brings it back up. */
	bool GoesBackNext() const { return bCanGoBack && bUsed; }

	/** Angle of a world position on the plane the handle swings in. False too close to the axis. */
	bool GetSwingAngle(const FVector& Location, float& OutAngle) const;

	void SetState(EState NewState);
	/** Goes back, but not out of a hand that still holds it. */
	void GoBack(EState Way);
	/** False if the hand let go, went away or was lost. */
	bool IsHandStillThere() const;
	void FollowHand();
	/** At the bottom after a pull, and at the top after it was pushed back. */
	void Arrive();
	void ArriveBack();
	/** A cord without power: true if one of its lamps shows that somebody pulled. */
	bool RefuseEffects(bool bAnswer) const;
	/** The clunk at the end, in the hand that did it. */
	void FeelEnd(bool bWorked);
	/** The end of the way as one hears it: the handle at its stop, the switch behind the plate, then the room. */
	void SoundEnd(bool bWorked);
	/** One tooth after the other, as fast as the handle moves. */
	void SoundTeeth();
	void ApplyPull();

	/** Once a second for a cord with HintSwing. */
	void CheckHint();
	void StepHint(float DeltaSeconds);

	FTimerHandle HintTimer;
	/** Seconds until it swings the next time. */
	float HintIn = 0.f;
	/** Seconds since it began to swing. Below 0 it hangs still. */
	float HintTime = -1.f;
	/** Where it hangs because of that, in degrees. */
	float HintAngle = 0.f;

	TWeakObjectPtr<USceneComponent> Hand;
	/** Whoever feels it. A hand only as long as it holds on, on flat until it arrives. */
	TWeakObjectPtr<APawn> FeltBy;
	TWeakObjectPtr<USceneComponent> FeltWith;
	/** A hand took hold of the handle and has not let go yet. */
	bool bInHand = false;
	/** Only while it is kept: where it goes then. */
	EState WayBack = EState::GoingUp;
	/** The handle where the hand felt it move last. */
	float FeltPull = 0.f;
	/** The handle where its last tooth was heard, and when. */
	float HeardPull = 0.f;
	double HeardTime = 0.0;
	FVector HandStart = FVector::ZeroVector;
	float HandStartAngle = 0.f;
	float HandTravel = 0.f;
	/** Where the handle hangs, only for bPullDown. */
	FVector HandleRest = FVector::ZeroVector;
	/** 0 up, 1 down. */
	float Pull = 0.f;
	float PullAtGrab = 0.f;
	EState State = EState::Resting;
};
