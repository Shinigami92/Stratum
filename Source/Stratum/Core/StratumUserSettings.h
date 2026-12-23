#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameUserSettings.h"
#include "StratumUserSettings.generated.h"

UENUM(BlueprintType)
enum class EStratumVignette : uint8
{
	Off,
	WhileMoving,
	Always
};

/** Player settings, saved to GameUserSettings.ini. */
UCLASS(Config = GameUserSettings, ConfigDoNotCheckDefaults)
class STRATUM_API UStratumUserSettings : public UGameUserSettings
{
	GENERATED_BODY()

public:
	static UStratumUserSettings* Get();

	/** VR: teleport instead of smooth movement. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	bool bTeleportMovement = false;

	/** VR: turn in steps instead of smoothly. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	bool bSnapTurn = true;

	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	float SnapTurnDegrees = 30.f;

	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	float SmoothTurnDegreesPerSecond = 90.f;

	/** VR: darken the edges of the view. WhileMoving also covers smooth turning. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	EStratumVignette Vignette = EStratumVignette::Off;

	/** VR: show body, arms and legs. They are estimated from head and hands, which can look wrong, so this is a choice. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	bool bBodyInVR = false;

	/** Everything that can be heard, 0 to 1. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Sound")
	float MasterVolume = 0.8f;

	/** Flat: multiplies the mouse and stick speed. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	float LookSensitivity = 1.f;

	/** Flat: samples per pixel at the edges of things, 2, 4 or 8. More is smoother and slower. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	int32 FlatEdgeSamples = 4;

	/** Flat: looking up and down reversed. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	bool bInvertLook = false;
};
