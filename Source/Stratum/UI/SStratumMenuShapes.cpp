#include "UI/SStratumMenuShapes.h"

namespace StratumMenuShapes
{
	/** With the opacity of everything around it, so that it fades along. */
	static FLinearColor Fade(const FLinearColor& Color, const FWidgetStyle& Style)
	{
		return Color.CopyWithNewOpacity(Color.A * Style.GetColorAndOpacityTint().A);
	}
}

// --- Glow --------------------------------------------------------------------

void SStratumGlow::Construct(const FArguments& InArgs)
{
	GetStops = InArgs._Stops;
	SetCanTick(false);
	// Whether there is light depends on the selected line.
	ForceVolatile(true);
	SetVisibility(EVisibility::HitTestInvisible);
}

int32 SStratumGlow::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
	int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	TArray<FSlateGradientStop> Stops;
	GetStops.ExecuteIfBound(AllottedGeometry, Stops);
	if (Stops.IsEmpty())
	{
		return LayerId;
	}
	for (FSlateGradientStop& Stop : Stops)
	{
		Stop.Color = StratumMenuShapes::Fade(Stop.Color, InWidgetStyle);
	}
	// Called vertical because lines of the same color are.
	FSlateDrawElement::MakeGradient(OutDrawElements, LayerId, AllottedGeometry.ToPaintGeometry(), MoveTemp(Stops), Orient_Vertical);
	return LayerId;
}

// --- Arrow -------------------------------------------------------------------

void SStratumArrow::Construct(const FArguments& InArgs)
{
	Color = InArgs._Color;
	Degrees = InArgs._Degrees;
	SetCanTick(false);
	ForceVolatile(true);
	SetVisibility(EVisibility::HitTestInvisible);
}

int32 SStratumArrow::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
	int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	const FVector2f Middle = FVector2f(AllottedGeometry.GetLocalSize()) * 0.5f;
	TArray<FVector2f> Points;
	for (const FVector2f& Corner : { FVector2f(-6.f, -3.f), FVector2f(0.f, 3.f), FVector2f(6.f, -3.f) })
	{
		Points.Add(Middle + Corner.GetRotated(Degrees));
	}
	FSlateDrawElement::MakeLines(OutDrawElements, LayerId, AllottedGeometry.ToPaintGeometry(), MoveTemp(Points), ESlateDrawEffect::None,
		StratumMenuShapes::Fade(Color.Get(FLinearColor::White), InWidgetStyle), true, 1.5f);
	return LayerId;
}

// --- Frame -------------------------------------------------------------------

void SStratumFrame::Construct(const FArguments& InArgs)
{
	Color = InArgs._Color;
	Thickness = InArgs._Thickness;
	SetCanTick(false);
	ForceVolatile(true);
	ChildSlot.Padding(InArgs._Padding).HAlign(InArgs._HAlign).VAlign(InArgs._VAlign)[InArgs._Content.Widget];
}

int32 SStratumFrame::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
	int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	const FVector2f Size = FVector2f(AllottedGeometry.GetLocalSize());
	// At least one pixel, or a side is missing on a small window.
	const float Thin = FMath::Max(Thickness, 1.f / FMath::Max(AllottedGeometry.GetAccumulatedLayoutTransform().GetScale(), 0.1f));
	const FLinearColor Tint = StratumMenuShapes::Fade(Color.Get(FLinearColor::White), InWidgetStyle);
	const auto Side = [&](float X, float Y, float Width, float Height)
	{
		FSlateDrawElement::MakeBox(OutDrawElements, LayerId, AllottedGeometry.ToPaintGeometry(FVector2f(Width, Height), FSlateLayoutTransform(FVector2f(X, Y))),
			&White, ESlateDrawEffect::None, Tint);
	};
	Side(0.f, 0.f, Size.X, Thin);
	Side(0.f, Size.Y - Thin, Size.X, Thin);
	Side(0.f, Thin, Thin, Size.Y - 2.f * Thin);
	Side(Size.X - Thin, Thin, Thin, Size.Y - 2.f * Thin);
	return SCompoundWidget::OnPaint(Args, AllottedGeometry, MyCullingRect, OutDrawElements, LayerId + 1, InWidgetStyle, bParentEnabled);
}
