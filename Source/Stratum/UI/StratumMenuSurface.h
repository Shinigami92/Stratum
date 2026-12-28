#pragma once

#include "CoreMinimal.h"

class APlayerController;
class AStratumCharacterBase;
class SStratumMenu;

/** Where the menu is shown and what points at it. The rest of the menu does not know which one is in use. */
class IStratumMenuSurface
{
public:
	virtual ~IStratumMenuSurface() = default;

	/** Chosen by what the body has: with hands the menu is a panel in the world, without them it is on the screen. */
	static TSharedRef<IStratumMenuSurface> Make(const AStratumCharacterBase& Body);

	virtual const TCHAR* GetName() const = 0;

	/** True if hands point at the menu, and with them at everything else. */
	virtual bool HasHands() const { return false; }

	/** False while the player needs the hands for something else. */
	virtual bool CanOpen(const AStratumCharacterBase& Body) const { return true; }

	/** bFollow: comes along when the player looks elsewhere. For what appears by itself, or it is missed. */
	virtual void Open(APlayerController& PC, const AStratumCharacterBase& Body, const TSharedRef<SStratumMenu>& Menu, bool bFollow) = 0;
	virtual void Close(APlayerController& PC) = 0;

	/** Returns false once the menu can't be used any more where it is. */
	virtual bool Tick(const APlayerController& PC) { return true; }

	/** The part of the screen beside the menu, from 0 to 1. Not valid if there is none. */
	virtual FBox2f GetFreeArea() const { return FBox2f(ForceInit); }

	/** The button of a hand. Returns false if that hand does not point at the menu. */
	virtual bool Press(bool bLeft) { return false; }

	/** The button of a hand was let go. */
	virtual void Release(bool bLeft) {}
};
