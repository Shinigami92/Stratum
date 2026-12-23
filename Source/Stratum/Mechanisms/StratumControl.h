#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Interaction/StratumInteractable.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumControl.generated.h"

class AStratumMover;
class UStaticMeshComponent;

/** One thing a control does when it is used. */
USTRUCT(BlueprintType)
struct FStratumControlEffect
{
	GENERATED_BODY()

	/** Has to implement IStratumSwitchable: a mover or a row of lights. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Control")
	TObjectPtr<AActor> Target;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Control")
	EStratumControlAction Action = EStratumControlAction::Toggle;

	/** Seconds between the press and the effect. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Control", meta = (ClampMin = "0", Units = "s"))
	float Delay = 0.f;
};

/** A button. One press runs the action on its target and all effects. */
UCLASS()
class STRATUM_API AStratumControl : public AActor, public IStratumInteractable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumControl();

	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Control")
	TObjectPtr<AStratumMover> Target;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Control")
	EStratumControlAction Action = EStratumControlAction::Toggle;

	/** Run in addition to Target and Action, in this order. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Control")
	TArray<FStratumControlEffect> Effects;

	/** Works a single time, then stays pressed. A press without any effect does not count. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Control")
	bool bOnce = false;

	UFUNCTION(BlueprintPure, Category = "Control")
	bool IsUsed() const { return bUsed; }

	virtual bool CanInteract(const FStratumInteraction& Interaction) const override;
	virtual void AddFocus() override;
	virtual void RemoveFocus() override;
	virtual void BeginInteract(const FStratumInteraction& Interaction) override;
	virtual void EndInteract(const FStratumInteraction& Interaction) override;

	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	/** Materials read the highlight (0 to 1) from custom primitive data at this index. */
	static constexpr int32 HighlightDataIndex = 0;

	/** Runs all effects. Returns false if none of them did anything, which is then shown and heard. */
	bool Trigger();

	/** True if at least one effect could do something now. */
	bool HasPower() const;

	virtual void SetHighlight(float Value);
	void UpdateHighlight();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Control")
	TObjectPtr<UStaticMeshComponent> Mesh;

	/** Played when the press worked. None is silent. */
	FName WorkedSound = TEXT("Button");

	int32 FocusCount = 0;
	int32 PressCount = 0;
	bool bUsed = false;

private:
	bool RunEffect(AActor* Receiver, EStratumControlAction What);
	void Flicker();

	FTimerHandle FlickerTimer;
	/** Effects that are still waiting for their delay. */
	int32 PendingEffects = 0;
};
