#pragma once

#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"

/** The typeface of the menu: Barlow Semi Condensed, drawn after road signs and number plates. Its license lies beside it in Content/Stratum/Fonts. */
namespace StratumMenuFont
{
	/** The only three sizes. */
	constexpr float Small = 16.f;
	constexpr float Normal = 20.f;
	constexpr float Title = 28.f;

	/** Spacing in thousandths of the size. */
	STRATUM_API FSlateFontInfo Get(float Size, int32 Spacing = 0);
}
