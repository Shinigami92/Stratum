#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumControl.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumRelay.generated.h"

class AStratumLightRow;

/**
 * Waits for POWER_ON from several controls, in any order. A control that sends it again does not count twice.
 * One lamp after the other shows how many came, and with the last one the effects run, a single time.
 */
UCLASS()
class STRATUM_API AStratumRelay : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumRelay();

	/** How many different controls have to send POWER_ON. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Relay", meta = (ClampMin = "1", ClampMax = "31"))
	int32 Needed = 2;

	/** Run with the last signal. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Relay")
	TArray<FStratumControlEffect> Effects;

	/** Optional. The n-th one gets power with the n-th signal, whoever sent it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Relay")
	TArray<TObjectPtr<AStratumLightRow>> Lamps;

	/** True once all signals came. */
	UFUNCTION(BlueprintPure, Category = "Relay")
	bool IsComplete() const { return GetCount() >= Needed; }

	/** Signals so far. */
	UFUNCTION(BlueprintPure, Category = "Relay")
	int32 GetCount() const { return FMath::CountBits(static_cast<uint32>(Signals)) + Unnamed; }

	/** True if one of its effects acts on this actor. A relay can be a signal for another one. */
	bool ActsOn(const AActor* Receiver) const;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

private:
	/** The bit of whoever is asking, 0 if it is not a control that has this relay as a target. */
	int32 GetSenderBit() const;
	void RunEffects();

	/** Everything that can send a signal, by name, so that every one keeps its bit in a saved game. Found when the first one asks. */
	mutable TArray<TWeakObjectPtr<const AActor>> Senders;
	mutable bool bSendersKnown = false;

	/** One bit for every sender. */
	int32 Signals = 0;
	/** From everything else, like a trigger. These can't be told apart. */
	int32 Unnamed = 0;
	bool bDone = false;
	/** Effects that are still waiting for their delay. */
	int32 PendingEffects = 0;
};
