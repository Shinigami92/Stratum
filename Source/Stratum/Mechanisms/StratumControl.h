#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Interaction/StratumInteractable.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumControl.generated.h"

class AStratumMover;
class UPrimitiveComponent;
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

	/** What still has to happen if the game was saved while the last `Waiting` of these had not run yet. In the order in which they would have, right after each other. */
	static TArray<FStratumControlEffect> GetWaiting(const TArray<FStratumControlEffect>& All, int32 Waiting);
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

	/** Optional. Dead until all of these were used. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Control")
	TArray<TObjectPtr<AStratumControl>> After;

	/** Played when a press does nothing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Control")
	FName DeniedSound = TEXT("Button_Denied");

	UFUNCTION(BlueprintPure, Category = "Control")
	bool IsUsed() const { return bUsed; }

	/** True if one of its effects acts on this actor. */
	virtual bool ActsOn(const AActor* Receiver) const;

	virtual bool CanInteract(const FStratumInteraction& Interaction) const override;
	virtual FStratumUse GetUse() const override;
	virtual void AddFocus() override;
	virtual void RemoveFocus() override;
	virtual void BeginInteract(const FStratumInteraction& Interaction) override;
	virtual void EndInteract(const FStratumInteraction& Interaction) override;

	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	/** Materials read the highlight (0 to 1) from custom primitive data at this index. */
	static constexpr int32 HighlightDataIndex = 0;
	/** And here whether the pilot lamp is on (0 or 1). */
	static constexpr int32 LampDataIndex = 1;

	/** Runs all effects. Returns false if none of them did anything, which is then shown and heard. */
	bool Trigger();

	/** Runs only these effects, without an answer. Returns false if none of them did anything. */
	bool RunEffects(const TArray<FStratumControlEffect>& What);

	/** Shows and sounds whether it worked, and remembers it. */
	void Answer(bool bWorked);

	/** True if at least one effect could do something now. */
	virtual bool HasPower() const;
	bool CanRun(const TArray<FStratumControlEffect>& What) const;

	/** False while one of After was not used. */
	bool IsAwake() const;

	/** True once it was used and can never be used again. */
	virtual bool IsSpent() const { return bOnce && bUsed; }

	/** True while it can't be used because the last use is still going on. */
	virtual bool IsBusy() const { return false; }

	/** The effects of the last use. */
	virtual const TArray<FStratumControlEffect>& GetLastEffects() const { return Effects; }

	/** True if a use changes what is saved here, and not only at the targets. */
	virtual bool KeepsState() const { return bOnce; }

	/** True if the source is a hand this close to a part, judged only by where it is. Whatever sits at the eyes can't grab anything. */
	static bool IsHandAt(const FStratumInteraction& Interaction, const UPrimitiveComponent& Part, float Grasp);

	/** Vibration in the hand that uses it. */
	static void Feel(const APawn* Pawn, const USceneComponent* Source, float Strength, float Seconds);

	static bool Includes(const TArray<FStratumControlEffect>& What, const AActor* Receiver);

	virtual void SetHighlight(float Value);
	void UpdateHighlight();
	virtual void SetLamp(float Value);

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Control")
	TObjectPtr<UStaticMeshComponent> Mesh;

	/** Played when the press worked. None is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Control")
	FName WorkedSound = TEXT("Button");

	int32 FocusCount = 0;
	int32 PressCount = 0;
	bool bUsed = false;
	/** Effects that are still waiting for their delay. */
	int32 PendingEffects = 0;

private:
	bool RunEffect(AActor* Receiver, EStratumControlAction What);
	/** Drops the effects that still wait if one of the others was called off, so that it can be used again at once. */
	void DropCalledOff();
	void Flicker();
	/** On while a press would do something, and blinking while what it sent is still on its way. */
	void UpdateLamp();
	/** True while something moves because of it. Not for a control that rides along: whoever stands there sees and feels it. */
	bool IsUnderWay() const;
	/** Without power the pilot lamp flares up and dies away again: the control works, only nothing feeds it. */
	void StepDyingLamp();

	FTimerHandle FlickerTimer;
	FTimerHandle LampTimer;
	FTimerHandle DyingLampTimer;
	int32 DyingLampStep = 0;
	bool bLampOn = false;
	/** Counts how often waiting effects were dropped. Those from before don't run any more. */
	int32 Dropped = 0;
	/** Above 0 while the lamp blinks, counts the calls of UpdateLamp. */
	int32 BlinkStep = 0;
};
