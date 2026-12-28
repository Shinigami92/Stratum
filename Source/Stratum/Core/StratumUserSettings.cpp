#include "Core/StratumUserSettings.h"

#include "Engine/Engine.h"
#include "Misc/ConfigCacheIni.h"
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
