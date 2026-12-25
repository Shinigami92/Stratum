#pragma once

#include "CoreMinimal.h"
#include "Mechanisms/StratumMover.h"
#include "StratumCarefulMover.generated.h"

/**
 * A mover that waits while the player is where it wants to go. For something so large that nobody could get out of its way.
 * It stops softly and goes on as soon as the box is empty again.
 */
UCLASS()
class STRATUM_API AStratumCarefulMover : public AStratumMover
{
	GENERATED_BODY()

public:
	AStratumCarefulMover();

	/** Middle of the box that has to be empty, relative to the actor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Careful", meta = (MakeEditWidget))
	FVector KeepOutCenter = FVector::ZeroVector;

	/** Half the size of that box. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Careful", meta = (Units = "cm"))
	FVector KeepOutExtent = FVector(200.f, 200.f, 200.f);

	virtual void Tick(float DeltaSeconds) override;

private:
	bool IsSomebodyInTheWay() const;

	/** 0 while it waits, 1 while it moves. */
	float Pace = 1.f;
};
