#include "Mechanisms/StratumSwitchable.h"

#include "GameFramework/Actor.h"
#include "Templates/UnrealTemplate.h"

namespace
{
	/** Only set while a call from Send or CanSend runs. Everything here is on the game thread. */
	const AActor* CurrentSender = nullptr;
}

bool IStratumSwitchable::Send(const AActor* Sender, AActor* Receiver, EStratumControlAction Action)
{
	IStratumSwitchable* Switchable = Cast<IStratumSwitchable>(Receiver);
	// One effect can start the next one, so the sender before comes back afterwards.
	TGuardValue<const AActor*> Guard(CurrentSender, Sender);
	return Switchable && Switchable->ApplyAction(Action);
}

bool IStratumSwitchable::CanSend(const AActor* Sender, const AActor* Receiver, EStratumControlAction Action)
{
	const IStratumSwitchable* Switchable = Cast<IStratumSwitchable>(Receiver);
	TGuardValue<const AActor*> Guard(CurrentSender, Sender);
	return Switchable && Switchable->CanApply(Action);
}

const AActor* IStratumSwitchable::GetSender()
{
	return CurrentSender;
}
