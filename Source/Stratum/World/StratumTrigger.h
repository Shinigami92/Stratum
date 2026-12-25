#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumControl.h"
#include "StratumTrigger.generated.h"

class UBoxComponent;

/**
 * Something in the world notices the player: effects run when they come into this box, and others when they leave it.
 * For lamps and screens that wake up, and for things that happen in front of the player's eyes.
 */
UCLASS()
class STRATUM_API AStratumTrigger : public AActor, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumTrigger();

	/** Half the size of the box. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trigger", meta = (Units = "cm"))
	FVector Extent = FVector(200.f, 200.f, 150.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trigger")
	TArray<FStratumControlEffect> Effects;

	/** Run when the player leaves the box. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trigger")
	TArray<FStratumControlEffect> LeaveEffects;

	/** Works a single time, and that is saved. Otherwise every time. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trigger")
	bool bOnce = true;

	/** Optional. Asleep until all of these were used. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trigger")
	TArray<TObjectPtr<AStratumControl>> After;

	/** Optional. Only while the player looks at this point, up to LookAngle away from it. So nobody misses what happens there. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trigger")
	TObjectPtr<AActor> LookAt;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trigger", meta = (ClampMin = "1", ClampMax = "180", Units = "deg"))
	float LookAngle = 40.f;

	/** Whoever never looks there gets it after this time in the box. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trigger", meta = (ClampMin = "0", Units = "s"))
	float LookPatience = 12.f;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	/** Only drawn in the editor. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Trigger")
	TObjectPtr<UBoxComponent> Box;

private:
	void Check();
	bool IsAwake() const;
	bool SeesTarget() const;
	void Run(const TArray<FStratumControlEffect>& What);

	FTimerHandle CheckTimer;
	bool bInside = false;
	bool bDone = false;
	/** Effects that are still waiting for their delay. */
	int32 PendingEffects = 0;
	double CameAt = 0.0;
};
