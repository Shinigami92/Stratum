#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "StratumCharacterBase.generated.h"

class UEnhancedInputComponent;
class USpotLightComponent;
class UStratumInputSet;

/** What both bodies share: walking, falling back to the last safe ledge, and the lamp. */
UCLASS(Abstract)
class STRATUM_API AStratumCharacterBase : public ACharacter
{
	GENERATED_BODY()

public:
	AStratumCharacterBase();

	virtual void Tick(float DeltaSeconds) override;
	virtual void FellOutOfWorld(const UDamageType& DamageType) override;
	virtual void OnMovementModeChanged(EMovementMode PrevMovementMode, uint8 PreviousCustomMode) override;

	UFUNCTION(BlueprintPure, Category = "Falling")
	FVector GetSafeLocation() const { return SafeLocation; }

	UFUNCTION(BlueprintPure, Category = "Falling")
	bool IsRecovering() const { return bRecovering; }

protected:
	virtual void BeginPlay() override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void BindInput(UEnhancedInputComponent& Input, const UStratumInputSet& Set);

	/** Called after the body was put back on safe ground. */
	virtual void OnRecovered() {}

	/** True if a walkable surface lies within a step below the given body position. */
	bool HasFloorBelow(const FVector& BodyLocation) const;

	/** True if a falling body would land before a fade that starts now is over. */
	bool WouldLandDuringFade() const;

	void ToggleLamp();
	void Fade(float From, float To, float Duration) const;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamp")
	TObjectPtr<USpotLightComponent> Lamp;

	/** Drops up to this height are survived. Deeper falls fade out and return to safe ground. */
	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "cm"))
	float MaxDrop = 250.f;

	/** Deeper falls last this long before they fade out, or less if the ground comes first. */
	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "cm"))
	float FallDistance = 900.f;

	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "s"))
	float FadeOutTime = 0.4f;

	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "s"))
	float FadeInTime = 0.6f;

	/** Safe ground needs floor on all sides within this distance. */
	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "cm"))
	float SafeMargin = 70.f;

private:
	void UpdateSafeLocation();
	void StartRecovery();
	void FinishRecovery();

	FVector SafeLocation = FVector::ZeroVector;
	double FallStartZ = 0.0;
	bool bRecovering = false;
	FTimerHandle SafeLocationTimer;
	FTimerHandle RecoveryTimer;
};
