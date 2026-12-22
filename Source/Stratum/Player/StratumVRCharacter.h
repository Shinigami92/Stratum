#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "Player/StratumCharacterBase.h"
#include "StratumVRCharacter.generated.h"

class UCameraComponent;
class UInstancedStaticMeshComponent;
class UMotionControllerComponent;
class UStaticMeshComponent;
class UStratumInteractorComponent;
struct FInputActionValue;

/** VR: headset and motion controllers. The camera only moves when the player moves. */
UCLASS()
class STRATUM_API AStratumVRCharacter : public AStratumCharacterBase
{
	GENERATED_BODY()

public:
	AStratumVRCharacter();

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void BindInput(UEnhancedInputComponent& Input, const UStratumInputSet& Set) override;
	virtual void OnRecovered() override;

	/** Tracking space. Its floor is the bottom of the capsule. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<USceneComponent> TrackingOrigin;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UMotionControllerComponent> LeftHand;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UMotionControllerComponent> RightHand;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UStaticMeshComponent> LeftHandMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UStaticMeshComponent> RightHandMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Interaction")
	TObjectPtr<UStratumInteractorComponent> LeftInteractor;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Interaction")
	TObjectPtr<UStratumInteractorComponent> RightInteractor;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Teleport")
	TObjectPtr<UInstancedStaticMeshComponent> TeleportArc;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Teleport")
	TObjectPtr<UStaticMeshComponent> TeleportMarker;

	/** How far the head may lean over an edge before the body follows and falls. */
	UPROPERTY(EditAnywhere, Category = "VR", meta = (Units = "cm"))
	float LeanAllowance = 60.f;

	UPROPERTY(EditAnywhere, Category = "Teleport", meta = (Units = "CentimetersPerSecond"))
	float TeleportThrowSpeed = 900.f;

	UPROPERTY(EditAnywhere, Category = "VR")
	float VignetteStrength = 1.5f;

private:
	void Move(const FInputActionValue& Value);
	void StopMove();
	void Turn(const FInputActionValue& Value);
	void StopTurn();
	void BeginInteractLeft();
	void EndInteractLeft();
	void BeginInteractRight();
	void EndInteractRight();
	void ToggleTeleport();
	void ToggleSnapTurn();

	/** Moves the body under the head, so walking in the room works. */
	void FollowHead();
	/** Rotates around the head, not around the body. */
	void TurnBy(float Degrees);
	void UpdateTeleportAim();
	void HideTeleportAim();
	void UpdateVignette(float DeltaSeconds);
	void Pulse(EControllerHand Hand, float Amplitude);

	bool bAimingTeleport = false;
	bool bTeleportValid = false;
	bool bSnapTurnReady = true;
	bool bSmoothTurning = false;
	FVector TeleportTarget = FVector::ZeroVector;
	float Vignette = 0.f;
};
