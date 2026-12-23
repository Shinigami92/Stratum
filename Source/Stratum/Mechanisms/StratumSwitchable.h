#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "StratumSwitchable.generated.h"

UENUM(BlueprintType)
enum class EStratumControlAction : uint8
{
	Toggle,
	MoveToStart,
	MoveToEnd,
	PowerOn,
	PowerOff
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class UStratumSwitchable : public UInterface
{
	GENERATED_BODY()
};

/** Anything a control can act on: movers, rows of lights. */
class STRATUM_API IStratumSwitchable
{
	GENERATED_BODY()

public:
	/** Returns false if nothing happened, for example without power. The control then shows and sounds that. */
	virtual bool ApplyAction(EStratumControlAction Action) = 0;

	/** False if the action would do nothing now. Controls without anything to do stay dark. */
	virtual bool CanApply(EStratumControlAction Action) const { return true; }
};
