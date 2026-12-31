#pragma once

#include "CoreMinimal.h"
#include "Player/StratumCharacterBase.h"
#include "StratumFlatCharacter.generated.h"

class UCameraComponent;
class UStratumInteractorComponent;
class UStratumUseHintComponent;
struct FInputActionValue;

/** Flat screen: mouse/keyboard and gamepad. */
UCLASS()
class STRATUM_API AStratumFlatCharacter : public AStratumCharacterBase
{
	GENERATED_BODY()

public:
	AStratumFlatCharacter();

	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UFUNCTION(BlueprintPure, Category = "Camera")
	UCameraComponent* GetCamera() const { return Camera; }

	UFUNCTION(BlueprintPure, Category = "Interaction")
	UStratumInteractorComponent* GetInteractor() const { return Interactor; }

	const UStratumUseHintComponent* GetUseHint() const { return UseHint; }

protected:
	virtual void BeginPlay() override;
	virtual void BindInput(UEnhancedInputComponent& Input, const UStratumInputSet& Set) override;
	virtual void FaceYaw(float Yaw) override;
	virtual void EndClimb(EMovementMode NextMode) override;
	virtual void JumpFromLadder() override;
	virtual EStratumRunStyle GetRunStyle() const override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera")
	TObjectPtr<UCameraComponent> Camera;

	/** Darkness of the edges on a fast ride, only if the player wants that, see UpdateCalm. */
	UPROPERTY(EditAnywhere, Category = "Camera")
	float CalmVignette = 1.5f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Interaction")
	TObjectPtr<UStratumInteractorComponent> Interactor;

	/** On a screen no hand shows what can be used. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Interaction")
	TObjectPtr<UStratumUseHintComponent> UseHint;

	UPROPERTY(EditAnywhere, Category = "Camera", meta = (Units = "DegreesPerSecond"))
	float LookRateDegrees = 150.f;

	UPROPERTY(EditAnywhere, Category = "Climbing", meta = (Units = "CentimetersPerSecond"))
	float ClimbSpeed = 150.f;

	/** Distance of the body from the rungs. Has to be more than the body radius, or it scrapes along the ledge. */
	UPROPERTY(EditAnywhere, Category = "Climbing", meta = (Units = "cm"))
	float ClimbDistance = 42.f;

private:
	void Move(const FInputActionValue& Value);
	void LookDelta(const FInputActionValue& Value);
	void LookRate(const FInputActionValue& Value);
	/** Applies the player's sensitivity for this device and the up/down setting. */
	static FVector2D AdjustLook(const FVector2D& Axis, float Sensitivity);
	/** Passes the field of view on to the camera and the edge smoothing on to the renderer. */
	void UpdateView();
	int32 EdgeSamples = 0;

	void BeginInteract();
	void EndInteract();

	/** Gets onto a ladder the player walks or falls into, or walks off above. */
	void LookForLadder();
	/** Tells the hint about a ladder the player stands in front of. */
	void LookAtLadder();
	void UpdateClimb(float DeltaSeconds);
	void UpdateClimbOver(float DeltaSeconds);

	/** Move input of this frame while on a ladder. */
	FVector2D ClimbInput = FVector2D::ZeroVector;
	/** The way from the top rung onto the ledge runs on its own. */
	bool bClimbingOver = false;
	FVector ClimbOverTarget = FVector::ZeroVector;
	/** After walking off the edge onto a ladder, the same key leads on down instead of straight back up. */
	bool bKeepDescending = false;
	double LadderBlockedUntil = -1.0;
};
