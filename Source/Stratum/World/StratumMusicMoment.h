#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumMusicMoment.generated.h"

class UAudioComponent;

/** Plays one piece of music, once in the whole game, when it gets POWER_ON. It is heard everywhere, and the surroundings are quieter meanwhile. */
UCLASS()
class STRATUM_API AStratumMusicMoment : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumMusicMoment();

	/** Name as in Stratum::PlayMusic, for example Music_Planet. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Music")
	FName Music;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Music", meta = (ClampMin = "0"))
	float Volume = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Music", meta = (ClampMin = "0", Units = "s"))
	float Delay = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Music", meta = (ClampMin = "0", Units = "s"))
	float FadeIn = 0.f;

	/** How much quieter the surroundings get, 0 to 1. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Music", meta = (ClampMin = "0", ClampMax = "1"))
	float Duck = 0.6f;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

private:
	/** Plays it, after the delay if there is one. */
	void Begin();
	void Play();
	/** Keeps the surroundings quiet as long as the music plays. */
	void KeepQuiet();

	TWeakObjectPtr<UAudioComponent> Playing;
	FTimerHandle Timer;
	bool bPlayed = false;
	/** Started, but nothing is heard before the delay is over. */
	bool bWaiting = false;
};
