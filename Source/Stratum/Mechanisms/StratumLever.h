#pragma once

#include "CoreMinimal.h"
#include "Mechanisms/StratumControl.h"
#include "StratumLever.generated.h"

/**
 * A control with a handle that has to be pulled down. The effects run when it arrives.
 * A hand at the handle pulls it itself, from further away it moves on its own.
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

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual bool CanInteract(const FStratumInteraction& Interaction) const override;
	virtual void BeginInteract(const FStratumInteraction& Interaction) override;
	virtual void EndInteract(const FStratumInteraction& Interaction) override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;
	virtual void SetHighlight(float Value) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lever")
	TObjectPtr<UStaticMeshComponent> Handle;

private:
	enum class EState : uint8 { Resting, Held, GoingDown, GoingUp, Down };

	/** True if the source is a hand at the handle, judged only by where it is. */
	bool IsWithinGrasp(const FStratumInteraction& Interaction) const;

	/** Angle of a world position on the plane the handle swings in. False too close to the axis. */
	bool GetSwingAngle(const FVector& Location, float& OutAngle) const;

	void SetState(EState NewState);
	void FollowHand();
	void Arrive();
	void ApplyPull();

	TWeakObjectPtr<USceneComponent> Hand;
	FVector HandStart = FVector::ZeroVector;
	float HandStartAngle = 0.f;
	float HandTravel = 0.f;
	/** 0 up, 1 down. */
	float Pull = 0.f;
	float PullAtGrab = 0.f;
	EState State = EState::Resting;
};
