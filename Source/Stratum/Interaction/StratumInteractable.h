#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "StratumInteractable.generated.h"

class APawn;
class USceneComponent;
class UStaticMeshComponent;

/** Who is interacting, and with what: the camera on flat, a hand in VR. */
struct FStratumInteraction
{
	APawn* Pawn = nullptr;
	USceneComponent* Source = nullptr;
};

/** Where a hand closes around something, in the world. */
struct FStratumGrip
{
	/** The middle of the fist. */
	FVector Location = FVector::ZeroVector;

	/** What is held runs along this through the fist, in either direction. */
	FVector Axis = FVector::UpVector;

	/** Only for whoever is held: what it chose when the hand took hold, for example one side of a handle. Zero until then. */
	FVector Choice = FVector::ZeroVector;

	/** Only for what goes along with the hand: how the fist is turned. Left out, the hand turns to what it holds. */
	TOptional<FQuat> Rotation;

	/** Too thick for a fist, like a stone. The hand lies around it. */
	bool bThick = false;
};

/** What a player does with the key for using, in the words of a hint. */
enum class EStratumUse : uint8
{
	/** Nothing happens right now. */
	None,
	Press,
	Pull,
	/** A lever that is down and can go up again. */
	PushBack,
	/** Only as long as the key is held. */
	Turn,
	Take,
	/** Only as long as the key is held. */
	Carry
};

/** What using something would do now. */
struct FStratumUse
{
	EStratumUse Kind = EStratumUse::None;

	/** What gets a bright edge. Empty if it has one of its own. */
	TArray<UStaticMeshComponent*, TInlineAllocator<2>> Parts;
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

	/** Something to close the whole hand around, so all fingers stretch out in front of it. In front of anything else one of them points. */
	virtual bool IsForWholeHand() const { return false; }

	/** For a pawn that says on the screen what can be used and how. Nothing for something without power: a hint must not promise what does not happen. */
	virtual FStratumUse GetUse() const { return FStratumUse(); }

	/** Called once per source that starts or stops pointing here. Two hands can focus the same object. */
	virtual void AddFocus() {}
	virtual void RemoveFocus() {}

	virtual void BeginInteract(const FStratumInteraction& Interaction) = 0;
	virtual void EndInteract(const FStratumInteraction& Interaction) {}

	/**
	 * Where a hand holds on that uses this, asked every frame with the same grip. False if there is nothing to hold, like at a button.
	 * Only for the picture. What the hand does with it comes from where the hand really is.
	 */
	virtual bool GetGrip(const FStratumInteraction& Interaction, FStratumGrip& Grip) const { return false; }
};
