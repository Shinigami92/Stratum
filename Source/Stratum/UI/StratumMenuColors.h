#pragma once

#include "CoreMinimal.h"

class SWindow;

/** How the window that the menu is drawn into stores colors. */
enum class EStratumMenuTarget : uint8
{
	/** Everything without HDR, and the panel in the world. */
	Normal,
	/** HDR in the game itself: nits on the PQ curve, with the primaries of Rec. 2020. */
	HDR,
	/** HDR in a build with the editor: linear, 1 is 80 nits. Slate can't draw anything brighter than 1, so there the menu does not follow the white level. */
	LinearHDR
};

/**
 * The colors of the menu, in the form that its window needs.
 * With r.HDR.UI.CompositeMode=0 (see DefaultEngine.ini) the engine writes them into an HDR window as they are. There 1 means 10000 nits, so orange turned into a glaring red.
 * What the engine leaves out is done here: other primaries, the white level, and the PQ curve.
 */
struct STRATUM_API FStratumMenuColors
{
	FLinearColor Panel = FLinearColor(0.010f, 0.012f, 0.015f, 0.97f);
	/** The same without anything shining through. */
	FLinearColor SolidPanel = FLinearColor(0.010f, 0.012f, 0.015f, 1.f);
	FLinearColor SelectedLine = FLinearColor(0.055f, 0.050f, 0.045f, 1.f);
	FLinearColor Rule = FLinearColor(0.10f, 0.095f, 0.085f, 1.f);
	FLinearColor Text = FLinearColor(0.74f, 0.71f, 0.64f, 1.f);
	/** What explains the selected line. */
	FLinearColor HelpText = FLinearColor(0.56f, 0.54f, 0.49f, 1.f);
	/** Can be read, but does not push itself forward. */
	FLinearColor QuietText = FLinearColor(0.40f, 0.39f, 0.36f, 1.f);
	FLinearColor DimText = FLinearColor(0.24f, 0.24f, 0.23f, 1.f);
	/** The same warm light as on buttons and lamps. */
	FLinearColor Accent = FLinearColor(1.f, 0.42f, 0.11f, 1.f);
	/** Between the page and a question. */
	FLinearColor Shade = FLinearColor(0.f, 0.f, 0.f, 0.8f);
	/** Between the game and the menu on the screen. */
	FLinearColor GameShade = FLinearColor(0.f, 0.f, 0.f, 0.4f);

	/** Has to be called every frame, because HDR and its white level can be changed in the menu itself. */
	void Update(const SWindow* Window);

	/** Nits is the white level of HDR. */
	static FLinearColor Convert(const FLinearColor& Color, EStratumMenuTarget For, float Nits);
	/** The way back, for the test. The alpha stays as it is. */
	static FLinearColor ConvertBack(const FLinearColor& Color, EStratumMenuTarget For, float Nits);

private:
	EStratumMenuTarget Target = EStratumMenuTarget::Normal;
	float White = 0.f;
};
