#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "StratumInteractable.generated.h"

class APawn;
class USceneComponent;

/** Who is interacting, and with what: the camera on flat, a hand in VR. */
struct FStratumInteraction
{
	APawn* Pawn = nullptr;
	USceneComponent* Source = nullptr;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class UStratumInteractable : public UInterface
{
	GENERATED_BODY()
};

/** Anything the player can operate. Implementations must not care which kind of pawn is calling. */
class STRATUM_API IStratumInteractable
{
	GENERATED_BODY()

public:
	virtual bool CanInteract(const FStratumInteraction& Interaction) const { return true; }

	/** Something to take can also be taken by a hand that only points at it, so nobody has to bend down to the floor. */
	virtual bool CanTakeFromAfar() const { return false; }

	/** Called once per source that starts or stops pointing here. Two hands can focus the same object. */
	virtual void AddFocus() {}
	virtual void RemoveFocus() {}

	virtual void BeginInteract(const FStratumInteraction& Interaction) = 0;
	virtual void EndInteract(const FStratumInteraction& Interaction) {}
};
