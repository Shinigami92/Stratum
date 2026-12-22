#include "Core/StratumUserSettings.h"

#include "Engine/Engine.h"

UStratumUserSettings* UStratumUserSettings::Get()
{
	// GameUserSettingsClassName in DefaultEngine.ini guarantees the type.
	return CastChecked<UStratumUserSettings>(GEngine->GetGameUserSettings());
}
