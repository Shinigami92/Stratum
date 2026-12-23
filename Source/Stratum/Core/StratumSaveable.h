#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "StratumSaveable.generated.h"

/** What one actor remembers. Every kind of actor uses the fields it needs. */
USTRUCT()
struct FStratumActorState
{
	GENERATED_BODY()

	UPROPERTY()
	bool bOn = false;

	UPROPERTY()
	bool bPowered = true;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class UStratumSaveable : public UInterface
{
	GENERATED_BODY()
};

/** Actors whose state is saved, by actor name. Names are stable because the map script keeps its actors. */
class STRATUM_API IStratumSaveable
{
	GENERATED_BODY()

public:
	virtual void SaveState(FStratumActorState& Out) const = 0;

	/** Puts the actor into the saved state at once, without movement or sound. */
	virtual void LoadState(const FStratumActorState& In) = 0;
};
