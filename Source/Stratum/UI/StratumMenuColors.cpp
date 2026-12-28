#include "UI/StratumMenuColors.h"

#include "ColorManagement/ColorSpace.h"
#include "ColorManagement/TransferFunctions.h"
#include "Core/StratumUserSettings.h"
#include "RHIGlobals.h"
#include "Widgets/SWindow.h"

namespace StratumMenuColors
{
	/** Without HDR, layers are mixed on the sRGB curve. */
	static float Encode(float Linear) { return Linear <= 0.0031308f ? Linear * 12.92f : 1.055f * FMath::Pow(Linear, 1.f / 2.4f) - 0.055f; }
	static float Decode(float Encoded) { return Encoded <= 0.04045f ? Encoded / 12.92f : FMath::Pow((Encoded + 0.055f) / 1.055f, 2.4f); }

	/** An HDR window mixes layers on another curve, so a dark layer needs another alpha to leave as much of what is below it. */
	static float ConvertAlpha(float Alpha, EStratumMenuTarget Target, float White)
	{
		// How bright the thing below is makes hardly any difference.
		constexpr float Below = 0.2f;
		const float Left = Decode(Encode(Below) * (1.f - Alpha));
		return Target == EStratumMenuTarget::HDR ? 1.f - UE::Color::EncodeST2084(Left * White) / UE::Color::EncodeST2084(Below * White) : 1.f - Left / Below;
	}
}

void FStratumMenuColors::Update(const SWindow* Window)
{
	EStratumMenuTarget NewTarget = EStratumMenuTarget::Normal;
	if (Window && Window->GetIsHDR())
	{
		NewTarget = GRHIHDRDisplayOutputFormat == PF_FloatRGBA ? EStratumMenuTarget::LinearHDR : EStratumMenuTarget::HDR;
	}
	const float NewWhite = UStratumUserSettings::Get()->GetHDRPaperWhiteNits();
	if (NewTarget == Target && NewWhite == White)
	{
		return;
	}
	const bool bSame = bSolid;
	*this = FStratumMenuColors();
	bSolid = bSame;
	Target = NewTarget;
	White = NewWhite;
	for (FLinearColor* Color : { &Panel, &SolidPanel, &Rule, &Text, &BrightText, &HelpText, &QuietText, &DimText, &Accent, &GameShade })
	{
		*Color = Convert(*Color, Target, White);
	}
}

FLinearColor FStratumMenuColors::GetGlow(float Alpha) const
{
	using namespace StratumMenuColors;
	const FStratumMenuColors Plain;
	const auto Mix = [Alpha](float Below, float Above) { return Decode(FMath::Lerp(Encode(Below), Encode(Above), Alpha)); };
	if (bSolid)
	{
		return FLinearColor(Mix(Plain.SolidPanel.R, Plain.Accent.R), Mix(Plain.SolidPanel.G, Plain.Accent.G), Mix(Plain.SolidPanel.B, Plain.Accent.B));
	}
	if (Target == EStratumMenuTarget::Normal || Alpha <= 0.f)
	{
		return Accent.CopyWithNewOpacity(Alpha);
	}
	// Mixed on another curve, so another alpha leads to the same light. Red is by far the most of it.
	const auto ToWindow = [this](float Linear) { return Target == EStratumMenuTarget::HDR ? UE::Color::EncodeST2084(Linear * White) : Linear; };
	const float Below = ToWindow(Plain.SolidPanel.R);
	const float Meant = ToWindow(Mix(Plain.SolidPanel.R, Plain.Accent.R));
	return Accent.CopyWithNewOpacity((Meant - Below) / (ToWindow(Plain.Accent.R) - Below));
}

FLinearColor FStratumMenuColors::GetPanel(float Part) const
{
	FLinearColor Color = FStratumMenuColors().Panel;
	Color.A *= Part;
	return Convert(Color, Target, White);
}

FLinearColor FStratumMenuColors::Convert(const FLinearColor& Color, EStratumMenuTarget For, float Nits)
{
	if (For == EStratumMenuTarget::Normal)
	{
		return Color;
	}
	FLinearColor Result = Color;
	if (For == EStratumMenuTarget::HDR)
	{
		static const UE::Color::FColorSpaceTransform ToWide(UE::Color::FColorSpace::GetSRGB(), UE::Color::FColorSpace(UE::Color::EColorSpace::Rec2020));
		Result = ToWide.Apply(Color);
		Result.R = UE::Color::EncodeST2084(FMath::Max(Result.R, 0.f) * Nits);
		Result.G = UE::Color::EncodeST2084(FMath::Max(Result.G, 0.f) * Nits);
		Result.B = UE::Color::EncodeST2084(FMath::Max(Result.B, 0.f) * Nits);
	}
	Result.A = Color.A > 0.f && Color.A < 1.f ? StratumMenuColors::ConvertAlpha(Color.A, For, Nits) : Color.A;
	return Result;
}

FLinearColor FStratumMenuColors::ConvertBack(const FLinearColor& Color, EStratumMenuTarget For, float Nits)
{
	if (For != EStratumMenuTarget::HDR)
	{
		return Color;
	}
	static const UE::Color::FColorSpaceTransform FromWide(UE::Color::FColorSpace(UE::Color::EColorSpace::Rec2020), UE::Color::FColorSpace::GetSRGB());
	FLinearColor Result = FromWide.Apply(FLinearColor(UE::Color::DecodeST2084(Color.R) / Nits, UE::Color::DecodeST2084(Color.G) / Nits, UE::Color::DecodeST2084(Color.B) / Nits));
	Result.A = Color.A;
	return Result;
}
