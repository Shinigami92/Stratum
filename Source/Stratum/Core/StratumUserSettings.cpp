#include "Core/StratumUserSettings.h"

#include "Engine/Engine.h"
#include "World/StratumSound.h"

UStratumUserSettings* UStratumUserSettings::Get()
{
	// GameUserSettingsClassName in DefaultEngine.ini guarantees the type.
	return CastChecked<UStratumUserSettings>(GEngine->GetGameUserSettings());
}

void UStratumUserSettings::ApplyVolumes() const
{
	Stratum::SetMasterVolume(MasterVolume);
	Stratum::SetCategoryVolume(EStratumSoundCategory::Effects, EffectsVolume);
	Stratum::SetCategoryVolume(EStratumSoundCategory::Surroundings, SurroundingsVolume);
	Stratum::SetCategoryVolume(EStratumSoundCategory::Music, MusicVolume);
}
