#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "StratumSwitchable.generated.h"

class AActor;

UENUM(BlueprintType)
enum class EStratumControlAction : uint8
{
	Toggle,
	MoveToStart,
	MoveToEnd,
	PowerOn,
	PowerOff,
	/** To where it stood at the beginning, for movers with a stop on their way. */
	MoveToRest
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

	/** Somebody tried to switch it on while there is no power. True if it answers that itself for a moment, with bAnswer = false only if it could. Nothing about it changes. */
	virtual bool Refuse(bool bAnswer) { return false; }

	/** True if what it was told to do last did not happen after all, like a train that stays because the player got out again. The control then drops what it would still do later. */
	virtual bool WasCalledOff() const { return false; }

	/** Same as ApplyAction, but the receiver can see who asks, see GetSender. False if the receiver can't be switched at all. */
	static bool Send(const AActor* Sender, AActor* Receiver, EStratumControlAction Action);

	/** Same as CanApply, with the sender. */
	static bool CanSend(const AActor* Sender, const AActor* Receiver, EStratumControlAction Action);

protected:
	/** Who is asking, only during ApplyAction and CanApply. Null if the call did not come through Send or CanSend. */
	static const AActor* GetSender();
};
