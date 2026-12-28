#pragma once

#include "CoreMinimal.h"
#include "Core/StratumUserSettings.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumGraphics.generated.h"

class APostProcessVolume;
class ULevel;
class ULocalLightComponent;
class UMaterialInstanceDynamic;

/**
 * Applies the picture settings of the player: brightness, exposure, HDR, shadows, mist and particles, detail in the distance.
 * There is one set for the screen and one for the headset, and the pawn says which one counts.
 * With the default values nothing is touched, so the picture is exactly the one the maps were measured with.
 * Everything goes back when the world ends. Benchmarks (StratumBench=) run without this, unless they want to measure other settings (StratumPicture=).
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

	/** Whether the monitor that the window is on can show HDR right now. Windows has to have it on for this one, others don't count. The editor never shows it. */
	static bool CanUseHDR();

	/** Whether the window shows HDR right now. Not the same as HDR being on in the engine, which is one switch for all monitors. */
	static bool IsShowingHDR();

	/**
	 * Two dark pictures of the game in this part of the screen, to set the brightness with, and black everywhere else. Area goes from 0 to 1, one that is not valid takes them away.
	 * They are drawn before the camera of the engine does its work, so exposure, gamma and HDR change them exactly like the game itself.
	 */
	static void ShowPictures(const UObject* World, const FBox2f& Area);
	/** For the test. */
	bool IsShowingPictures() const { return Pictures.IsValid(); }

	/** With ray tracing every lamp throws shadows. For lamps that something makes while the game runs, all others get it by themselves. Without ray tracing nothing happens. */
	static void SetUpLamp(ULocalLightComponent& Light);

	/** Whether the player wants to see dust in the air. AStratumAtmosphere draws it. */
	bool HasDust() const { return Applied.bDust && Applied.Particles > EStratumDetail::Low; }

	/** What the player has added to the exposure. AStratumAtmosphere uses it. */
	float GetExposure() const { return Applied.Exposure; }

	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	virtual void OnWorldEndPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual bool IsTickable() const override { return Field != nullptr; }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UStratumGraphics, STATGROUP_Tickables); }

private:
	void Apply(const FStratumPicture& Wanted);
	static void ApplyHDR(const FStratumPicture& Wanted);
	/** The settings file of the engine turns HDR on by itself at the start, also for a headset. */
	static bool IsHDRWrong(const FStratumPicture& Wanted);
	/** Shows or hides the particles of a level and turns the wisps in its mist on or off. */
	void ApplyParticles(const ULevel& Level) const;
	void OnLevelAdded(ULevel* Level, UWorld* World);
	/** The curve for HDR swallows dark rooms. This lifts them, until HDR shows as much of them as the normal picture does. */
	void TickHDRTones();
	/** What only counts in the build with ray tracing. */
	void TickRayTracing(float DeltaTime);
	/** Without ray tracing only a few large lights throw shadows, more would cost too much. With it every lamp of a place does. */
	static void SetLampShadows(const ULevel& Level);

	FPictureField Field = nullptr;
	/** -StratumPicture="(Shadows=Low,Distance=Medium)": counts instead of the settings of the player, for measuring. */
	TOptional<FStratumPicture> Fixed;
	/** What is set right now. */
	FStratumPicture Applied;
	/** The engine's own value, from before the first change. */
	TOptional<float> NormalGamma;
	/** Lies over every other one. Only there while HDR is on. */
	TWeakObjectPtr<APostProcessVolume> HDRTones;
	/** Holds PictureMaterial. Only there while the pictures are shown. */
	TWeakObjectPtr<APostProcessVolume> Pictures;
	TWeakObjectPtr<UMaterialInstanceDynamic> PictureMaterial;
	/** The levels of HDR don't change again before this time. */
	double HDRLevelsAt = 0.0;
	float RenderScale = StratumDefaults::RenderScale;
	EStratumDetail RayDetail = StratumDefaults::RayDetail;
	/** Radius of the lamps in cm, for the edges of their shadows. */
	float LampSize = 0.f;
	bool bTracedShadows = true;
	bool bLampShadows = false;
	/** How long this world has been shown. */
	float Shown = 0.f;
	FDelegateHandle LevelHandle;
};
