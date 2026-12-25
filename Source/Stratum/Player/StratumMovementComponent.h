#pragma once

#include "CoreMinimal.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "StratumMovementComponent.generated.h"

/** Walks like the one of the engine, but gets over the same steps at any frame rate. */
UCLASS()
class STRATUM_API UStratumMovementComponent : public UCharacterMovementComponent
{
	GENERATED_BODY()

public:
	/**
	 * The engine lifts the body, moves it by the way of one frame and lets it down. At 165 frames per second that way is so short that the body
	 * comes down on the edge of a high sill and slides off again, forever. So a step that failed is tried once more with a longer way.
	 */
	virtual bool StepUp(const FVector& GravDir, const FVector& Delta, const FHitResult& Hit, FStepDownResult* OutStepDownResult = nullptr) override;
};
