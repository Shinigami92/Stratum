#include "UI/SStratumSlider.h"

#include "Rendering/DrawElements.h"

void SStratumSlider::Construct(const FArguments& InArgs)
{
	Part = InArgs._Part;
	FillColor = InArgs._FillColor;
	LineColor = InArgs._LineColor;
	// The value can change from anywhere, for example when a page goes back to its defaults.
	SetCanTick(false);
	ForceVolatile(true);
}

double SStratumSlider::GetPartAt(const FGeometry& Geometry, const FVector2f& Absolute)
{
	const FVector2f Local = FVector2f(Geometry.AbsoluteToLocal(Absolute));
	const double Length = FMath::Max(Geometry.GetLocalSize().X - 2.f * Margin, 1.f);
	return FMath::Clamp((Local.X - Margin) / Length, 0.0, 1.0);
}

FVector2f SStratumSlider::GetPlaceOf(const FGeometry& Geometry, double Where)
{
	const FVector2f Size = FVector2f(Geometry.GetLocalSize());
	return FVector2f(Geometry.LocalToAbsolute(FVector2f(Margin + static_cast<float>(Where) * (Size.X - 2.f * Margin), Size.Y * 0.5f)));
}

int32 SStratumSlider::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
	int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	const FVector2f Size = FVector2f(AllottedGeometry.GetLocalSize());
	const float Length = FMath::Max(Size.X - 2.f * Margin, 0.f);
	const float Filled = Length * static_cast<float>(FMath::Clamp(Part.Get(0.0), 0.0, 1.0));
	const float Middle = Size.Y * 0.5f;
	const auto Box = [&](float X, float Width, float Height, const FLinearColor& Color, int32 Layer)
	{
		FSlateDrawElement::MakeBox(OutDrawElements, Layer, AllottedGeometry.ToPaintGeometry(FVector2f(Width, Height), FSlateLayoutTransform(FVector2f(X, Middle - Height * 0.5f))),
			&White, ESlateDrawEffect::None, Color.CopyWithNewOpacity(Color.A * InWidgetStyle.GetColorAndOpacityTint().A));
	};
	// At least one pixel, or the line is missing on a small window.
	const float Thin = FMath::Max(2.f, 1.f / FMath::Max(AllottedGeometry.GetAccumulatedLayoutTransform().GetScale(), 0.1f));
	Box(Margin, Length, Thin, LineColor.Get(FLinearColor::Gray), LayerId);
	const FLinearColor Fill = FillColor.Get(FLinearColor::White);
	Box(Margin, Filled, 4.f, Fill, LayerId + 1);
	Box(Margin + Filled - 4.f, 8.f, 22.f, Fill, LayerId + 1);
	return LayerId + 1;
}
