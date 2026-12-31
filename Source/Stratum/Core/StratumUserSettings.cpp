#include "Core/StratumUserSettings.h"

#include "Engine/Engine.h"
#include "Internationalization/Culture.h"
#include "Internationalization/Internationalization.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Parse.h"
#include "Templates/UnrealTemplate.h"
#include "World/StratumSound.h"

UStratumUserSettings* UStratumUserSettings::Get()
{
	// GameUserSettingsClassName in DefaultEngine.ini guarantees the type.
	return CastChecked<UStratumUserSettings>(GEngine->GetGameUserSettings());
}

void UStratumUserSettings::LoadSettings(bool bForceReload)
{
	Super::LoadSettings(bForceReload);
	FStratumVolumes Old;
	if (ReadOldVolumes(GGameUserSettingsIni, Old))
	{
		FlatVolumes = VRVolumes = Old;
	}
	ReadOldMouseSpeed(GGameUserSettingsIni, MouseSpeed);
	if (ReadOldAlwaysRun(GGameUserSettingsIni))
	{
		FlatRunStyle = VRRunStyle = EStratumRunStyle::Always;
	}
}

void UStratumUserSettings::SaveSettings()
{
	// The automatic player changes some of them for its run, see UStratumRouteTest. They belong to whoever plays here.
	if (FString Route; FParse::Value(FCommandLine::Get(), TEXT("StratumRoute="), Route))
	{
		return;
	}
	if (bLanguageChosen)
	{
		// The engine reads this at the next start, long before there are any settings of the game.
		GConfig->SetString(TEXT("Internationalization"), TEXT("Culture"), *GetLanguages()[GetLanguage()], GGameUserSettingsIni);
	}
	// The engine also saves when the game ends, and nobody may have been able to read a picture that is only tried out.
	const FVideo Video = BeforeTrial.Get(FVideo{ ResolutionSizeX, ResolutionSizeY, FullscreenMode });
	const TGuardValue<uint32> Width(ResolutionSizeX, Video.Width);
	const TGuardValue<uint32> Height(ResolutionSizeY, Video.Height);
	const TGuardValue<int32> Mode(FullscreenMode, Video.Mode);
	Super::SaveSettings();
}

const TArray<FString>& UStratumUserSettings::GetLanguages()
{
	// The same as in Config/Localization/Game.ini and CulturesToStage in DefaultGame.ini
	static const TArray<FString> Languages = { TEXT("en"), TEXT("de") };
	return Languages;
}

int32 UStratumUserSettings::GetLanguage()
{
	return FMath::Max(GetLanguages().Find(FInternationalization::Get().GetCurrentLanguage()->GetTwoLetterISOLanguageName()), 0);
}

void UStratumUserSettings::SetLanguage(int32 Index)
{
	FInternationalization::Get().SetCurrentCulture(GetLanguages()[FMath::Clamp(Index, 0, GetLanguages().Num() - 1)]);
	Get()->bLanguageChosen = true;
}

bool UStratumUserSettings::ReadOldMouseSpeed(const FString& Ini, float& Out)
{
	const FString Section = StaticClass()->GetPathName();
	FString New;
	float Old = 0.f;
	if (GConfig->GetString(*Section, GET_MEMBER_NAME_STRING_CHECKED(UStratumUserSettings, MouseSpeed), New, Ini) || !GConfig->GetFloat(*Section, TEXT("LookSensitivity"), Old, Ini))
	{
		return false;
	}
	// Feels the same as before, up to the end of the slider in the menu
	Out = FMath::Clamp(Old * 4.f, 0.1f, 5.f);
	return true;
}

bool UStratumUserSettings::ReadOldAlwaysRun(const FString& Ini)
{
	const FString Section = StaticClass()->GetPathName();
	FString New;
	bool bOld = false;
	return !GConfig->GetString(*Section, GET_MEMBER_NAME_STRING_CHECKED(UStratumUserSettings, FlatRunStyle), New, Ini) && GConfig->GetBool(*Section, TEXT("bAlwaysRun"), bOld, Ini) && bOld;
}

bool UStratumUserSettings::ReadOldVolumes(const FString& Ini, FStratumVolumes& Out)
{
	const FString Section = StaticClass()->GetPathName();
	FString New;
	// The old lines stay in the file, so they only count as long as there are no new ones.
	if (GConfig->GetString(*Section, GET_MEMBER_NAME_STRING_CHECKED(UStratumUserSettings, FlatVolumes), New, Ini))
	{
		return false;
	}
	bool bFound = GConfig->GetFloat(*Section, TEXT("MasterVolume"), Out.Master, Ini);
	bFound |= GConfig->GetFloat(*Section, TEXT("EffectsVolume"), Out.Effects, Ini);
	bFound |= GConfig->GetFloat(*Section, TEXT("SurroundingsVolume"), Out.Surroundings, Ini);
	bFound |= GConfig->GetFloat(*Section, TEXT("MusicVolume"), Out.Music, Ini);
	return bFound;
}

EStratumMoveStyle UStratumUserSettings::GetMoveStyle() const
{
	if (bTeleportMovement)
	{
		return bSnapTurn && Vignette == EStratumVignette::WhileMoving ? EStratumMoveStyle::Calm : EStratumMoveStyle::Own;
	}
	return Vignette != EStratumVignette::Off ? EStratumMoveStyle::Own : bSnapTurn ? EStratumMoveStyle::Normal : EStratumMoveStyle::Free;
}

void UStratumUserSettings::SetMoveStyle(EStratumMoveStyle Style)
{
	if (Style != EStratumMoveStyle::Own)
	{
		bTeleportMovement = Style == EStratumMoveStyle::Calm;
		bSnapTurn = Style != EStratumMoveStyle::Free;
		Vignette = Style == EStratumMoveStyle::Calm ? EStratumVignette::WhileMoving : EStratumVignette::Off;
	}
}

EStratumDetail FStratumPicture::GetLevel() const
{
	const bool bTogether = Shadows == Distance && Particles == Distance && bDust == (Distance > EStratumDetail::Low);
	return bTogether ? Distance : EStratumDetail::VeryHigh;
}

void FStratumPicture::SetLevel(EStratumDetail Level)
{
	if (Level < EStratumDetail::VeryHigh)
	{
		Shadows = Particles = Distance = Level;
		bDust = Level > EStratumDetail::Low;
	}
}

void UStratumUserSettings::UseVolumes(FVolumesField Field)
{
	Volumes = Field;
	ApplyVolumes();
}

void UStratumUserSettings::ApplyVolumes() const
{
	const FStratumVolumes& Used = this->*Volumes;
	Stratum::SetMasterVolume(Used.Master);
	Stratum::SetCategoryVolume(EStratumSoundCategory::Effects, Used.Effects);
	Stratum::SetCategoryVolume(EStratumSoundCategory::Surroundings, Used.Surroundings);
	Stratum::SetCategoryVolume(EStratumSoundCategory::Music, Used.Music);
}
