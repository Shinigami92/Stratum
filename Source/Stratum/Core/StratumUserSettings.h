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

/** VR: which way pushing the stick forward leads. */
UENUM(BlueprintType)
enum class EStratumWalkDirection : uint8
{
	/** To where the player looks. */
	Head,
	/** To where the hand with the stick points, so one can look around on the way. */
	Hand,
	/** To where the player looked when the walk began. Turning with the other stick turns it along. */
	Kept
};

/** How much of something is drawn. High is what the maps were built and measured with, and with it nothing is changed at all. */
UENUM(BlueprintType)
enum class EStratumDetail : uint8
{
	Low,
	Medium,
	High,
	VeryHigh
};

/** What a new player starts with, and what the menu goes back to. */
namespace StratumDefaults
{
	constexpr bool bTeleportMovement = false;
	constexpr EStratumWalkDirection WalkDirection = EStratumWalkDirection::Head;
	/** The mapping of the sticks already takes this much away, see create_input.py. So there can't be less. */
	constexpr float StickDeadZone = 0.2f;
	constexpr float MaxStickDeadZone = 0.6f;
	constexpr bool bSnapTurn = true;
	constexpr float SnapTurnDegrees = 30.f;
	constexpr float SmoothTurnDegreesPerSecond = 90.f;
	constexpr EStratumVignette Vignette = EStratumVignette::Off;
	constexpr bool bBodyInVR = false;
	constexpr bool bLampInLeftHand = false;
	constexpr float LampAngle = 0.f;
	constexpr float HeightOffset = 0.f;
	constexpr float MasterVolume = 0.8f;
	constexpr float CategoryVolume = 1.f;
	constexpr float LookSensitivity = 1.f;
	constexpr float StickSensitivity = 1.f;
	constexpr bool bInvertLook = false;
	constexpr float FieldOfView = 90.f;
	constexpr float MinFieldOfView = 70.f;
	constexpr float MaxFieldOfView = 110.f;
	constexpr int32 FlatEdgeSamples = 4;
	constexpr float Brightness = 100.f;
	constexpr EStratumDetail Detail = EStratumDetail::High;
	constexpr bool bDust = true;
	constexpr bool bVSync = false;
	/** 0 is no limit. */
	constexpr float FrameRateLimit = 0.f;
}

/** Picture settings that a screen and a headset each have for themselves. Applied by UStratumGraphics. */
USTRUCT(BlueprintType)
struct FStratumPicture
{
	GENERATED_BODY()

	/** In percent. 100 is the picture as it was made. */
	UPROPERTY(BlueprintReadWrite, Category = "Picture")
	float Brightness = StratumDefaults::Brightness;

	/** Low is off. There is nothing above High. */
	UPROPERTY(BlueprintReadWrite, Category = "Picture")
	EStratumDetail Shadows = StratumDefaults::Detail;

	/** Mist, dust, steam, drops and sparks. There is nothing above High. */
	UPROPERTY(BlueprintReadWrite, Category = "Picture")
	EStratumDetail Particles = StratumDefaults::Detail;

	/** Fine dust in the air around the player, see AStratumAtmosphere. Also off when Particles is Low. */
	UPROPERTY(BlueprintReadWrite, Category = "Picture")
	bool bDust = StratumDefaults::bDust;

	/** How far away things keep their full shape. */
	UPROPERTY(BlueprintReadWrite, Category = "Picture")
	EStratumDetail Distance = StratumDefaults::Detail;

	bool operator==(const FStratumPicture& Other) const
	{
		return Brightness == Other.Brightness && Shadows == Other.Shadows && Particles == Other.Particles && bDust == Other.bDust && Distance == Other.Distance;
	}
	bool operator!=(const FStratumPicture& Other) const { return !(*this == Other); }
};

/** Player settings, saved to GameUserSettings.ini. Resolution, window mode, V-Sync and frame limit are part of the base class. */
UCLASS(Config = GameUserSettings, ConfigDoNotCheckDefaults)
class STRATUM_API UStratumUserSettings : public UGameUserSettings
{
	GENERATED_BODY()

public:
	static UStratumUserSettings* Get();

	/** VR: teleport instead of smooth movement. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	bool bTeleportMovement = StratumDefaults::bTeleportMovement;

	/** VR: only for smooth movement. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	EStratumWalkDirection WalkDirection = StratumDefaults::WalkDirection;

	/** VR: part of the way that a stick has to be pushed before it does something. For sticks that don't stand still, and thumbs that rest on them. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	float StickDeadZone = StratumDefaults::StickDeadZone;

	/** VR: turn in steps instead of smoothly. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	bool bSnapTurn = StratumDefaults::bSnapTurn;

	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	float SnapTurnDegrees = StratumDefaults::SnapTurnDegrees;

	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	float SmoothTurnDegreesPerSecond = StratumDefaults::SmoothTurnDegreesPerSecond;

	/** VR: darken the edges of the view. WhileMoving also covers smooth turning. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	EStratumVignette Vignette = StratumDefaults::Vignette;

	/** VR: show body, arms and legs. They are estimated from head and hands, which can look wrong, so this is a choice. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	bool bBodyInVR = StratumDefaults::bBodyInVR;

	/** VR: which hand holds the lamp. Whoever takes the lamp with a hand, or passes it from one to the other, changes this. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	bool bLampInLeftHand = StratumDefaults::bLampInLeftHand;

	/** VR: tilts the light of the lamp up or down, because everybody holds a controller differently. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	float LampAngle = StratumDefaults::LampAngle;

	/** VR: lifts or lowers the player. For those who sit, or whose floor is not where the headset thinks it is. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	float HeightOffset = StratumDefaults::HeightOffset;

	/** Everything that can be heard, 0 to 1. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Sound")
	float MasterVolume = StratumDefaults::MasterVolume;

	/** Steps, doors and machines. A part of MasterVolume, like the next two. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Sound")
	float EffectsVolume = StratumDefaults::CategoryVolume;

	/** Wind, hum and distant metal. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Sound")
	float SurroundingsVolume = StratumDefaults::CategoryVolume;

	UPROPERTY(Config, BlueprintReadWrite, Category = "Sound")
	float MusicVolume = StratumDefaults::CategoryVolume;

	/** Flat: multiplies the mouse speed. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	float LookSensitivity = StratumDefaults::LookSensitivity;

	/** Flat: multiplies the speed of the right stick. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	float StickSensitivity = StratumDefaults::StickSensitivity;

	/** Flat: from the left to the right edge of the screen, in degrees. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	float FieldOfView = StratumDefaults::FieldOfView;

	/** Flat: samples per pixel at the edges of things, 2, 4 or 8. More is smoother and slower. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	int32 FlatEdgeSamples = StratumDefaults::FlatEdgeSamples;

	/** Flat: looking up and down reversed. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	bool bInvertLook = StratumDefaults::bInvertLook;

	/** What the picture looks like on a screen. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	FStratumPicture FlatPicture;

	/** What it looks like in a headset. Less time per pixel, so it is chosen separately. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR")
	FStratumPicture VRPicture;

	/** Hands the volumes on to Stratum::SetMasterVolume and SetCategoryVolume. */
	void ApplyVolumes() const;
};
