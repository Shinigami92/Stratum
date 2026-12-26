#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumSteamJet.generated.h"

class UStaticMeshComponent;

/**
 * Steam that shoots out of a pipe or a valve along +X for a moment, with its hiss. POWER_ON lets off one burst, when something large is let go for example.
 * With Pause it also does so on its own, now and then, while the player is near. Nothing to save: it is over before anybody could miss it.
 */
UCLASS()
class STRATUM_API AStratumSteamJet : public AActor, public IStratumSwitchable
{
	GENERATED_BODY()

public:
	AStratumSteamJet();

	/** How far it reaches before it hangs in the air. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Steam", meta = (ClampMin = "50", Units = "cm"))
	float Reach = 320.f;

	/** For how long it comes out. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Steam", meta = (ClampMin = "0.2", Units = "s"))
	float Burst = 1.6f;

	/** Shortest and longest time between two bursts on its own, 0 for none. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Steam", meta = (Units = "s"))
	FVector2f Pause = FVector2f::ZeroVector;

	/** Added to its brightness of 1. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Steam")
	float Gain = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float Volume = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (Units = "cm"))
	float SoundRadius = 4000.f;

	virtual void Tick(float DeltaSeconds) override;
	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override { return Action == EStratumControlAction::PowerOn; }

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Steam")
	TObjectPtr<UStaticMeshComponent> Jet;

private:
	void LetOff();
	void WaitForNext();
	/** On its own, but only for somebody who can see or hear it. */
	void MaybeLetOff();

	FTimerHandle PauseTimer;
	/** Seconds since it began. */
	float Age = 0.f;
};
