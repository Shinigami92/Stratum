#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "StratumGameMode.generated.h"

/** Same world and rules for flat and VR. Only the spawned pawn differs. */
UCLASS()
class STRATUM_API AStratumGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AStratumGameMode();

	virtual UClass* GetDefaultPawnClassForController_Implementation(AController* InController) override;
};
