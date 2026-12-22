#include "Core/StratumSettings.h"

#include "Engine/Engine.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Player/StratumFlatCharacter.h"
#include "Player/StratumInputSet.h"
#include "Player/StratumVRCharacter.h"
#include "Stratum.h"
#include "StereoRendering.h"

UStratumSettings::UStratumSettings()
{
	CategoryName = TEXT("Game");
	FlatPawnClass = AStratumFlatCharacter::StaticClass();
	VRPawnClass = AStratumVRCharacter::StaticClass();
}

const UStratumInputSet* UStratumSettings::GetInputSet()
{
	const UStratumInputSet* Set = GetDefault<UStratumSettings>()->InputSet.LoadSynchronous();
	if (!Set)
	{
		UE_LOG(LogStratum, Error, TEXT("No input set in Project Settings > Game > Stratum. The player can't be controlled."));
	}
	return Set;
}

bool Stratum::IsVRSession()
{
	FString Override;
	if (FParse::Value(FCommandLine::Get(), TEXT("StratumPawn="), Override))
	{
		return Override.Equals(TEXT("VR"), ESearchCase::IgnoreCase);
	}
	if (!GEngine || !GEngine->XRSystem.IsValid())
	{
		return false;
	}
	// At launch the headset session may still be starting, so -vr counts as well.
	return GEngine->IsStereoscopic3D() || (!GIsEditor && IStereoRendering::IsStartInVR());
}
