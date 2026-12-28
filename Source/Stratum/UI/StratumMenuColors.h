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
	/** Darker than most halls of the game, or it looks like a grey plate in front of them. */
	FLinearColor Panel = FLinearColor(0.0037f, 0.0048f, 0.0060f, 0.96f);
	/** The same without anything shining through. */
	FLinearColor SolidPanel = FLinearColor(0.0037f, 0.0048f, 0.0060f, 1.f);
	FLinearColor Rule = FLinearColor(0.045f, 0.045f, 0.043f, 1.f);
	FLinearColor Text = FLinearColor(0.43f, 0.41f, 0.35f, 1.f);
	/** Only the selected line, and what is open or set right now. */
	FLinearColor BrightText = FLinearColor(0.87f, 0.83f, 0.75f, 1.f);
	/** What explains the selected line. */
	FLinearColor HelpText = FLinearColor(0.56f, 0.54f, 0.49f, 1.f);
	/** Can be read, but does not push itself forward. */
	FLinearColor QuietText = FLinearColor(0.27f, 0.26f, 0.23f, 1.f);
	FLinearColor DimText = FLinearColor(0.145f, 0.14f, 0.13f, 1.f);
	/** The same warm light as on buttons and lamps. Only means: here you are. */
	FLinearColor Accent = FLinearColor(1.f, 0.42f, 0.11f, 1.f);
	/** Between the game and the card at the end on the screen. */
	FLinearColor GameShade = FLinearColor(0.f, 0.f, 0.f, 0.4f);

	/** Has to be called every frame, because HDR and its white level can be changed in the menu itself. */
	void Update(const SWindow* Window);
	/** For the panel in the world, with nothing shining through. It mixes layers as light and only knows 255 steps of it, so faint light would get stripes. */
	void SetSolid(bool bNew) { bSolid = bNew; }

	/** The light on the selected line, as strong as this alpha would be without HDR. On a solid panel it is the finished color. */
	FLinearColor GetGlow(float Alpha) const;
	/** Only this part of the panel, for its soft edge. */
	FLinearColor GetPanel(float Part) const;

	/** Nits is the white level of HDR. */
	static FLinearColor Convert(const FLinearColor& Color, EStratumMenuTarget For, float Nits);
	/** The way back, for the test. The alpha stays as it is. */
	static FLinearColor ConvertBack(const FLinearColor& Color, EStratumMenuTarget For, float Nits);

private:
	EStratumMenuTarget Target = EStratumMenuTarget::Normal;
	float White = 0.f;
	bool bSolid = false;
};
