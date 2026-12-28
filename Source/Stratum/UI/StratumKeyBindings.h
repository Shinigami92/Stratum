#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"

class APlayerController;
class UEnhancedInputUserSettings;

/** What can be done with a key of its own. Both names have to match Tools/Editor/create_input.py. */
struct FStratumKeyRow
{
	FText Label;
	/** Name of the mapping for the keyboard and the mouse. */
	FName Keyboard;
	/** Name of the mapping for the gamepad, or none if a stick does it. */
	FName Gamepad;
};

/**
 * The keys of the flat controls. They live in the user settings of Enhanced Input, which also puts them to use and saves them.
 * Every mapping of the input asset has its own name, so there is exactly one key for each name.
 */
class FStratumKeyBindings
{
public:
	explicit FStratumKeyBindings(const APlayerController& PC);

	static const TArray<FStratumKeyRow>& GetRows();
	static bool IsGamepad(FName Mapping);
	/** For the player, as in "Jump". */
	static FText GetLabel(FName Mapping);
	/** Short names, and for a gamepad the ones that are printed on it. */
	static FText GetKeyText(const FKey& Key);
	/** False for keys that belong to another device, to the menu or to the window. */
	static bool CanUse(const FKey& Key, FName Mapping);

	/** False if the input assets don't name their mappings yet. */
	bool IsAvailable() const;
	/** The key that is really in use. Invalid if there is no such mapping. */
	FKey GetKey(FName Mapping) const;
	FKey GetDefaultKey(FName Mapping) const;
	/** What opens the menu on a gamepad. On a keyboard Escape always does. */
	FKey GetMenuKeyOfPad() const;
	/** The other mapping that uses this key, or none. */
	FName FindOther(const FKey& Key, FName Mapping) const;

	void SetKey(FName Mapping, const FKey& Key);
	/** Both keep a key. */
	void Swap(FName Mapping, FName Other);
	void ResetAll();
	void Save();

private:
	TWeakObjectPtr<UEnhancedInputUserSettings> Settings;
};
