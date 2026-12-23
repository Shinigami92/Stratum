#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "StratumEnding.generated.h"

class AStratumMover;
class UBoxComponent;

/**
 * The end of the demo: the player stands in this box while the door is open.
 * A moment later a card says so. It is shown once, and the game can go on afterwards.
 */
UCLASS()
class STRATUM_API AStratumEnding : public AActor, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumEnding();

	/** Has to be at its end position. The player passes this place early on, when the door is still closed. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ending")
	TObjectPtr<AStratumMover> Door;

	/** Half the size of the box. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ending", meta = (Units = "cm"))
	FVector Extent = FVector(500.f, 500.f, 200.f);

	/** Time to look around before the card appears. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ending", meta = (ClampMin = "0", Units = "s"))
	float Delay = 3.f;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	/** Only drawn in the editor. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ending")
	TObjectPtr<UBoxComponent> Box;

private:
	void Check();

	FTimerHandle CheckTimer;
	/** When the player got here. Negative before. */
	double ArrivedAt = -1.0;
	bool bShown = false;
};
