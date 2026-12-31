#pragma once

#include "CoreMinimal.h"
#include "Core/StratumBenchmarkResult.h"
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

/** What makes the player run. */
UENUM(BlueprintType)
enum class EStratumRunStyle : uint8
{
	/** The sprint button, for as long as it is held. */
	Hold,
	/** One press of the button. The next one ends it, and so does standing still. */
	Toggle,
	/** Nothing. The player always runs, and walks while the button is held. */
	Always,
	/** The right stick, for as long as it is pushed forward. Only with VR controllers, because on a gamepad this stick looks around. */
	RightStick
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

/** VR: teleport, turning and dark edges, chosen together. */
enum class EStratumMoveStyle : uint8
{
	/** Teleport, turning in steps, dark edges while moving. */
	Calm,
	/** Walking, turning in steps. */
	Normal,
	/** Walking, smooth turning. */
	Free,
	/** The player has put something else together. */
	Own
};

/** What a new player starts with, and what the menu goes back to. */
namespace StratumDefaults
{
	constexpr bool bTeleportMovement = false;
	constexpr EStratumWalkDirection WalkDirection = EStratumWalkDirection::Head;
	constexpr float StraightAngle = 0.f;
	constexpr float MaxStraightAngle = 15.f;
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
	constexpr float MouseSpeed = 1.f;
	constexpr float StickSensitivity = 1.f;
	constexpr bool bInvertLook = false;
	constexpr bool bShowHints = true;
	constexpr EStratumRunStyle FlatRunStyle = EStratumRunStyle::Hold;
	/** Holding a stick down while pushing it is hard on the thumb. */
	constexpr EStratumRunStyle VRRunStyle = EStratumRunStyle::Toggle;
	constexpr bool bCalmRides = false;
	constexpr float FieldOfView = 90.f;
	constexpr float MinFieldOfView = 70.f;
	constexpr float MaxFieldOfView = 110.f;
	constexpr int32 FlatEdgeSamples = 4;
	constexpr float RenderScale = 100.f;
	constexpr EStratumDetail RayDetail = EStratumDetail::High;
	constexpr bool bSoftShadows = true;
	constexpr float Brightness = 100.f;
	constexpr float Exposure = 0.f;
	constexpr EStratumDetail Detail = EStratumDetail::High;
	constexpr bool bDust = true;
	constexpr bool bHDR = false;
	/** In nits. The monitor says itself how bright it can get. */
	constexpr float HDRPeak = 0.f;
	constexpr float HDRWhite = 200.f;
	constexpr bool bVSync = false;
	/** 0 is no limit. */
	constexpr float FrameRateLimit = 0.f;
	constexpr bool bLargeText = false;
}

/** Picture settings that a screen and a headset each have for themselves. Applied by UStratumGraphics. */
USTRUCT(BlueprintType)
struct FStratumPicture
{
	GENERATED_BODY()

	/** "Gamma" in the menu, in percent: lifts dark tones and leaves white where it is. 100 is the picture as it was made. */
	UPROPERTY(BlueprintReadWrite, Category = "Picture")
	float Brightness = StratumDefaults::Brightness;

	/** How much light gets into the eyes, in steps of the exposure on top of what the places have: -1 is half as bright, lamps included. 0 is the picture as it was made. */
	UPROPERTY(BlueprintReadWrite, Category = "Picture")
	float Exposure = StratumDefaults::Exposure;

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

	/** Only for a screen, and only used while the screen can show it, see UStratumGraphics::CanUseHDR. */
	UPROPERTY(BlueprintReadWrite, Category = "Picture")
	bool bHDR = StratumDefaults::bHDR;

	/** The brightest that HDR may get, in nits. 0 leaves it to the monitor. */
	UPROPERTY(BlueprintReadWrite, Category = "Picture")
	float HDRPeak = StratumDefaults::HDRPeak;

	/** How bright a white sheet of paper is in HDR, in nits. Everything else moves with it. */
	UPROPERTY(BlueprintReadWrite, Category = "Picture")
	float HDRWhite = StratumDefaults::HDRWhite;

	/** Everything that costs time, together: Low, Medium or High. VeryHigh stands for anything else that the player has put together. */
	EStratumDetail GetLevel() const;
	void SetLevel(EStratumDetail Level);

	bool operator==(const FStratumPicture& Other) const
	{
		return Brightness == Other.Brightness && Exposure == Other.Exposure && Shadows == Other.Shadows && Particles == Other.Particles && bDust == Other.bDust && Distance == Other.Distance
			&& bHDR == Other.bHDR && HDRPeak == Other.HDRPeak && HDRWhite == Other.HDRWhite;
	}
	bool operator!=(const FStratumPicture& Other) const { return !(*this == Other); }
};

/** Volumes from 0 to 1. A screen and a headset each have their own, because the headset has its own speakers. */
USTRUCT(BlueprintType)
struct FStratumVolumes
{
	GENERATED_BODY()

	/** Everything that can be heard. */
	UPROPERTY(BlueprintReadWrite, Category = "Sound")
	float Master = StratumDefaults::MasterVolume;

	/** Steps, doors and machines. A part of Master, like the next two. */
	UPROPERTY(BlueprintReadWrite, Category = "Sound")
	float Effects = StratumDefaults::CategoryVolume;

	/** Wind, hum and distant metal. */
	UPROPERTY(BlueprintReadWrite, Category = "Sound")
	float Surroundings = StratumDefaults::CategoryVolume;

	UPROPERTY(BlueprintReadWrite, Category = "Sound")
	float Music = StratumDefaults::CategoryVolume;

	bool operator==(const FStratumVolumes& Other) const
	{
		return Master == Other.Master && Effects == Other.Effects && Surroundings == Other.Surroundings && Music == Other.Music;
	}
};

/** Player settings, saved to GameUserSettings.ini. Resolution, window mode, V-Sync and frame limit are part of the base class. */
UCLASS(Config = GameUserSettings, ConfigDoNotCheckDefaults)
class STRATUM_API UStratumUserSettings : public UGameUserSettings
{
	GENERATED_BODY()

public:
	using FVolumesField = FStratumVolumes UStratumUserSettings::*;

	static UStratumUserSettings* Get();

	/** The languages of the game, by the names that the engine has for them. The first one is the language the texts are written in. */
	static const TArray<FString>& GetLanguages();
	/** The one that is shown. Until the player chooses, it is the one of Windows, or the first one. */
	static int32 GetLanguage();
	static void SetLanguage(int32 Index);

	/** Also carries over what older versions have saved. */
	virtual void LoadSettings(bool bForceReload = false) override;
	virtual void SaveSettings() override;

	/** From now on size and window mode are only tried out. Until EndVideoTrial the file keeps the ones of now, also if the game ends in between. */
	void BeginVideoTrial() { BeforeTrial = FVideo{ ResolutionSizeX, ResolutionSizeY, FullscreenMode }; }
	void EndVideoTrial() { BeforeTrial.Reset(); }

	/** VR: teleport instead of smooth movement. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	bool bTeleportMovement = StratumDefaults::bTeleportMovement;

	/** VR: only for smooth movement. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	EStratumWalkDirection WalkDirection = StratumDefaults::WalkDirection;

	/** VR: a stick that is pushed up to this many degrees beside straight ahead still walks straight ahead, the same backwards. How far it is pushed has a dead zone of its own, see create_input.py. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	float StraightAngle = StratumDefaults::StraightAngle;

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

	/** VR: the player was asked how they want to move. Happens once, at the first start with a headset. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	bool bAskedHowToMove = false;

	/** The player has opened the menu before. Until then every start says once which key does it. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Menu")
	bool bFoundMenu = false;

	EStratumMoveStyle GetMoveStyle() const;
	/** Own changes nothing. */
	void SetMoveStyle(EStratumMoveStyle Style);

	/** Flat: multiplies the mouse speed. 1 is a quarter of what 1 was in LookSensitivity of older versions, which was far too fast. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	float MouseSpeed = StratumDefaults::MouseSpeed;

	/** Flat: multiplies the speed of the right stick. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	float StickSensitivity = StratumDefaults::StickSensitivity;

	/** Flat: from the left to the right edge of the screen, in degrees. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	float FieldOfView = StratumDefaults::FieldOfView;

	/** Flat: samples per pixel at the edges of things, 2, 4 or 8. More is smoother and slower. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	int32 FlatEdgeSamples = StratumDefaults::FlatEdgeSamples;

	/** Flat: the game with ray tracing was used last and has worked, see StratumRayTracing. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	bool bRayTracing = false;

	/** Flat with ray tracing: pixels that are really drawn along each side, in percent of the screen. The rest is made up from earlier pictures. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	float RenderScale = StratumDefaults::RenderScale;

	/** Flat, only with ray tracing: how finely light and reflections are followed. There is nothing above High. Applied by UStratumGraphics. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	EStratumDetail RayDetail = StratumDefaults::RayDetail;

	/** Flat, only with ray tracing: shadows of lamps get softer with the distance. A matter of taste. Applied by UStratumGraphics. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	bool bSoftShadows = StratumDefaults::bSoftShadows;

	/** Flat: looking up and down reversed. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	bool bInvertLook = StratumDefaults::bInvertLook;

	/** How to run with keys or a gamepad. The pawn says which of the two counts, see AStratumCharacterBase::GetRunStyle. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	EStratumRunStyle FlatRunStyle = StratumDefaults::FlatRunStyle;

	/** The same with VR controllers. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR Comfort")
	EStratumRunStyle VRRunStyle = StratumDefaults::VRRunStyle;

	/** Darkens the edges of the view while a train or something else carries the player fast. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Comfort")
	bool bCalmRides = StratumDefaults::bCalmRides;

	/** Flat: a bright edge around what can be used, and the key for it, see UStratumUseHintComponent. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	bool bShowHints = StratumDefaults::bShowHints;

	/** Larger text in the menu, for a TV on the other side of the room. A screen and a headset each have their own. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	bool bLargeText = StratumDefaults::bLargeText;

	UPROPERTY(Config, BlueprintReadWrite, Category = "VR")
	bool bLargeTextInVR = StratumDefaults::bLargeText;

	/** What the picture looks like on a screen. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	FStratumPicture FlatPicture;

	/** What it looks like in a headset. Less time per pixel, so it is chosen separately. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR")
	FStratumPicture VRPicture;

	/** How fast this PC is on a screen, see UStratumBenchmarkRun. */
	UPROPERTY(Config)
	FStratumBenchmarks FlatBenchmarks;

	UPROPERTY(Config)
	FStratumBenchmarks VRBenchmarks;

	/** The headset stays black during the benchmark, for whoever gets sick from a view that moves by itself. The pictures are drawn all the same. */
	UPROPERTY(Config)
	bool bDarkBenchmark = false;

	/** How loud it is on the speakers of the PC. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "Flat")
	FStratumVolumes FlatVolumes;

	/** How loud it is in the headset. */
	UPROPERTY(Config, BlueprintReadWrite, Category = "VR")
	FStratumVolumes VRVolumes;

	/** Uses these volumes from now on. The pawn says which ones count. */
	void UseVolumes(FVolumesField Field);
	/** Hands the volumes on to Stratum::SetMasterVolume and SetCategoryVolume. */
	void ApplyVolumes() const;

	/** Older versions had one set of volumes for screen and headset. Returns false if this file has none of them, or already the new ones. */
	static bool ReadOldVolumes(const FString& Ini, FStratumVolumes& Out);
	/** Older versions counted the mouse speed in other steps. Returns false if this file has none of them, or already the new one. */
	static bool ReadOldMouseSpeed(const FString& Ini, float& Out);
	/** Older versions only had "Always run", for screen and headset. True if this file has it on, and nothing newer. */
	static bool ReadOldAlwaysRun(const FString& Ini);

private:
	struct FVideo
	{
		uint32 Width = 0;
		uint32 Height = 0;
		int32 Mode = 0;
	};
	/** Only set during a trial. */
	TOptional<FVideo> BeforeTrial;
	/** Set once the player has chosen a language. Otherwise it stays the one of Windows. */
	bool bLanguageChosen = false;
	FVolumesField Volumes = &UStratumUserSettings::FlatVolumes;
};
