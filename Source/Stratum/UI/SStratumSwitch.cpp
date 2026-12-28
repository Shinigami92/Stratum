#include "UI/SStratumSwitch.h"

#include "Rendering/DrawElements.h"

void SStratumSwitch::Construct(const FArguments& InArgs)
{
	IsOn = InArgs._IsOn;
	Color = InArgs._Color;
	BackColor = InArgs._BackColor;
	// The value can change from anywhere, for example when a page goes back to its defaults.
	SetCanTick(false);
	ForceVolatile(true);
}

int32 SStratumSwitch::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
	int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	const FVector2f Size = FVector2f(AllottedGeometry.GetLocalSize());
	const auto Box = [&](float X, float Y, float Width, float Height, const FLinearColor& Tint, int32 Layer)
	{
		FSlateDrawElement::MakeBox(OutDrawElements, Layer, AllottedGeometry.ToPaintGeometry(FVector2f(Width, Height), FSlateLayoutTransform(FVector2f(X, Y))),
			&White, ESlateDrawEffect::None, Tint.CopyWithNewOpacity(Tint.A * InWidgetStyle.GetColorAndOpacityTint().A));
	};
	const bool bOn = IsOn.Get(false);
	const FLinearColor Front = Color.Get(FLinearColor::White);
	const FLinearColor Back = BackColor.Get(FLinearColor::Black);
	// At least one pixel, or the frame is missing on a small window.
	const float Frame = FMath::Max(2.f, 1.f / FMath::Max(AllottedGeometry.GetAccumulatedLayoutTransform().GetScale(), 0.1f));
	Box(0.f, 0.f, Size.X, Size.Y, Front, LayerId);
	if (!bOn)
	{
		Box(Frame, Frame, Size.X - 2.f * Frame, Size.Y - 2.f * Frame, Back, LayerId + 1);
	}
	constexpr float Gap = 5.f;
	const float Knob = Size.Y - 2.f * Gap;
	Box(bOn ? Size.X - Gap - Knob : Gap, Gap, Knob, Knob, bOn ? Back : Front, LayerId + 2);
	return LayerId + 2;
}
