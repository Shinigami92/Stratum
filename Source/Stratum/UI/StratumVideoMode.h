#pragma once

#include "CoreMinimal.h"
#include "GenericPlatform/GenericWindow.h"

/** Resolution and window mode. A choice is only shown after Use, and only stays after Keep, because the player may not see anything any more. */
class FStratumVideoMode
{
public:
	FStratumVideoMode();

	/** False in the editor, where the window belongs to the editor. */
	static bool CanChange();

	const TArray<FIntPoint>& GetSizes() const { return Sizes; }

	/** What is chosen, but maybe not used yet. */
	int32 GetSize() const { return Size; }
	void SetSize(int32 Index) { Size = FMath::Clamp(Index, 0, Sizes.Num() - 1); }
	EWindowMode::Type GetMode() const { return Mode; }
	void SetMode(EWindowMode::Type NewMode) { Mode = NewMode; }

	/** A borderless window always has the size of the desktop. */
	bool HasSize() const { return Mode != EWindowMode::WindowedFullscreen; }
	/** True if something else is chosen than what is shown. */
	bool IsChanged() const;

	void Use();
	void Keep();
	void GoBack();

private:
	struct FShown
	{
		FIntPoint Size = FIntPoint::ZeroValue;
		EWindowMode::Type Mode = EWindowMode::Windowed;
	};
	static void Show(const FShown& Wanted);
	void Choose(const FShown& Wanted);

	/** From small to large. Always holds the size that is shown. */
	TArray<FIntPoint> Sizes;
	int32 Size = 0;
	EWindowMode::Type Mode = EWindowMode::Windowed;
	/** On the screen, or before the last Use. This can differ from the settings file, for example with -windowed. */
	FShown Kept;
	/** In the settings file before the last Use. */
	FShown Saved;
};
