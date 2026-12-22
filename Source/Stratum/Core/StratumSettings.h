#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "StratumSettings.generated.h"

class APawn;
class UStratumInputSet;

/** Project-wide setup: which pawn belongs to which play mode, and the input assets both share. */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Stratum"))
class STRATUM_API UStratumSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	UStratumSettings();

	UPROPERTY(Config, EditAnywhere, Category = "Pawns")
	TSoftClassPtr<APawn> FlatPawnClass;

	UPROPERTY(Config, EditAnywhere, Category = "Pawns")
	TSoftClassPtr<APawn> VRPawnClass;

	UPROPERTY(Config, EditAnywhere, Category = "Input")
	TSoftObjectPtr<UStratumInputSet> InputSet;

	static const UStratumInputSet* GetInputSet();
};

namespace Stratum
{
	/**
	 * Decided once at launch. True when the engine is already rendering to a headset (-vr or VR Preview).
	 * -StratumPawn=VR or -StratumPawn=Flat overrides it, to test a pawn without a headset.
	 */
	STRATUM_API bool IsVRSession();
}
