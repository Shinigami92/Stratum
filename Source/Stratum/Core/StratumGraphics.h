#pragma once

#include "CoreMinimal.h"
#include "Core/StratumUserSettings.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumGraphics.generated.h"

class ULevel;

/**
 * Applies the picture settings of the player: brightness, shadows, mist and particles, detail in the distance.
 * There is one set for the screen and one for the headset, and the pawn says which one counts.
 * With the default values nothing is touched, so the picture is exactly the one the maps were measured with.
 * Everything goes back when the world ends. Benchmarks (StratumBench=) run without this.
 */
UCLASS()
class STRATUM_API UStratumGraphics : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	using FPictureField = FStratumPicture UStratumUserSettings::*;

	/** Follows this set of picture settings from now on. Does nothing in a world without this subsystem. */
	static void Follow(const UObject* World, FPictureField InField);

	/** DisplayGamma of the engine for a brightness in percent, if it is Normal at 100. */
	static float GetGamma(float Brightness, float Normal);

	/** Whether the player wants to see dust in the air. AStratumAtmosphere draws it. */
	bool HasDust() const { return Applied.bDust && Applied.Particles > EStratumDetail::Low; }

	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	virtual void OnWorldEndPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual bool IsTickable() const override { return Field != nullptr; }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UStratumGraphics, STATGROUP_Tickables); }

private:
	void Apply(const FStratumPicture& Wanted);
	/** Shows or hides the particles of a level and turns the wisps in its mist on or off. */
	void ApplyParticles(const ULevel& Level) const;
	void OnLevelAdded(ULevel* Level, UWorld* World);

	FPictureField Field = nullptr;
	/** What is set right now. */
	FStratumPicture Applied;
	/** The engine's own value, from before the first change. */
	TOptional<float> NormalGamma;
	FDelegateHandle LevelHandle;
};
