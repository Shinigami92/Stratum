#pragma once

#include "CoreMinimal.h"
#include "Player/StratumCharacterBase.h"
#include "StratumFlatCharacter.generated.h"

class UCameraComponent;
class UStratumInteractorComponent;
struct FInputActionValue;

/** Flat screen: mouse/keyboard and gamepad. */
UCLASS()
class STRATUM_API AStratumFlatCharacter : public AStratumCharacterBase
{
	GENERATED_BODY()

public:
	AStratumFlatCharacter();

protected:
	virtual void BindInput(UEnhancedInputComponent& Input, const UStratumInputSet& Set) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera")
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Interaction")
	TObjectPtr<UStratumInteractorComponent> Interactor;

	UPROPERTY(EditAnywhere, Category = "Camera", meta = (Units = "DegreesPerSecond"))
	float LookRateDegrees = 150.f;

private:
	void Move(const FInputActionValue& Value);
	void LookDelta(const FInputActionValue& Value);
	void LookRate(const FInputActionValue& Value);
	void BeginInteract();
	void EndInteract();
};
