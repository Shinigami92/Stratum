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
};
