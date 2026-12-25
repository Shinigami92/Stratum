#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "StratumEnding.generated.h"

class AStratumControl;
class AStratumMover;
class UBoxComponent;

/**
 * The end of the game: the player stands in this box while the door is open, if there is one.
 * A moment later a card says so. It is shown once, and the game can go on afterwards.
 */
UCLASS()
class STRATUM_API AStratumEnding : public AActor, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumEnding();

	/** For a map with several endings, of which only one is the real one for now. The others do nothing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ending")
	bool bEnabled = true;

	/** Has to be at its end position. For a place that the player passes early on, when the door is still closed. Without a door it doesn't matter when. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ending")
	TObjectPtr<AStratumMover> Door;

	/** Half the size of the box. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ending", meta = (Units = "cm"))
	FVector Extent = FVector(500.f, 500.f, 200.f);

	/** Time to look around before the card appears. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ending", meta = (ClampMin = "0", Units = "s"))
	float Delay = 3.f;

	/** Something worth using before the end. Then Delay counts from its use, and whoever leaves it alone gets the card after LongDelay. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ending")
	TObjectPtr<AStratumControl> Control;

	/** Only with Control. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ending", meta = (ClampMin = "0", Units = "s"))
	float LongDelay = 90.f;

	/** What the card says first. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ending")
	FText Note = NSLOCTEXT("StratumMenu", "EndingBack", "This is the ledge where you first saw the gate. You were up there.");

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
	/** When Control was seen used, but not before the player got here. Negative before. */
	double UsedAt = -1.0;
	bool bShown = false;
};
