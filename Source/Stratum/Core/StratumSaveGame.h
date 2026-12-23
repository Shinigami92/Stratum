#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/SaveGame.h"
#include "StratumSaveGame.generated.h"

/** Everything the demo remembers. Actors are found by name. */
UCLASS()
class STRATUM_API UStratumSaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	/** Raise it when old saves no longer fit. They are ignored then. */
	static constexpr int32 CurrentVersion = 2;

	/** 0 marks a file that was written without a version. */
	UPROPERTY()
	int32 Version = 0;

	UPROPERTY()
	FName LastSphere;

	/** Seconds in the game, without the time after quitting. */
	UPROPERTY()
	double PlayTime = 0.0;

	UPROPERTY()
	int32 Falls = 0;

	UPROPERTY()
	TMap<FName, FStratumActorState> Actors;
};
