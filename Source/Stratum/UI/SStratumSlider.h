#pragma once

#include "Brushes/SlateColorBrush.h"
#include "CoreMinimal.h"
#include "Styling/SlateColor.h"
#include "Widgets/SLeafWidget.h"

/** Draws a thin line, the filled part of it and a handle. SStratumMenu moves it, because the same press can come from a mouse or from a hand. */
class SStratumSlider : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SStratumSlider) {}
		/** 0 at the left end, 1 at the right one. */
		SLATE_ATTRIBUTE(double, Part)
		SLATE_ATTRIBUTE(FLinearColor, FillColor)
		SLATE_ATTRIBUTE(FLinearColor, LineColor)
	SLATE_END_ARGS()

	/** Room at both ends, so that the handle can be grabbed there as well. */
	static constexpr float Margin = 12.f;

	void Construct(const FArguments& InArgs);

	/** Turns a place on the widget into a value from 0 to 1, also beyond the ends. */
	static double GetPartAt(const FGeometry& Geometry, const FVector2f& Absolute);
	/** The other way round. */
	static FVector2f GetPlaceOf(const FGeometry& Geometry, double Where);

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(200.0, 30.0); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
		int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	TAttribute<double> Part;
	TAttribute<FLinearColor> FillColor;
	TAttribute<FLinearColor> LineColor;
	FSlateColorBrush White = FSlateColorBrush(FLinearColor::White);
};
