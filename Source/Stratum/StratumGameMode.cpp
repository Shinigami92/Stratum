#include "StratumGameMode.h"

#include "Core/StratumSettings.h"
#include "GameFramework/Pawn.h"
#include "Stratum.h"

AStratumGameMode::AStratumGameMode()
{
	DefaultPawnClass = nullptr;
}

UClass* AStratumGameMode::GetDefaultPawnClassForController_Implementation(AController* InController)
{
	// A Blueprint child that names a pawn explicitly keeps it.
	if (DefaultPawnClass)
	{
		return Super::GetDefaultPawnClassForController_Implementation(InController);
	}

	const UStratumSettings* Settings = GetDefault<UStratumSettings>();
	const bool bVR = Stratum::IsVRSession();
	UClass* PawnClass = (bVR ? Settings->VRPawnClass : Settings->FlatPawnClass).LoadSynchronous();
	UE_LOG(LogStratum, Log, TEXT("Play mode: %s, pawn: %s"), bVR ? TEXT("VR") : TEXT("Flat"), *GetNameSafe(PawnClass));
	return PawnClass;
}
