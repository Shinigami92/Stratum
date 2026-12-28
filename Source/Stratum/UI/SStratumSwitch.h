#pragma once

#include "Brushes/SlateColorBrush.h"
#include "CoreMinimal.h"
#include "Widgets/SLeafWidget.h"

/** Draws a switch: filled with the knob on the right while it is on, an empty frame with the knob on the left while it is off. */
class SStratumSwitch : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SStratumSwitch) {}
		SLATE_ATTRIBUTE(bool, IsOn)
		/** Fills the switch while it is on, and is frame and knob while it is off. */
		SLATE_ATTRIBUTE(FLinearColor, Color)
		/** The knob while it is on, and the inside while it is off. */
		SLATE_ATTRIBUTE(FLinearColor, BackColor)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(64.0, 28.0); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
		int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	TAttribute<bool> IsOn;
	TAttribute<FLinearColor> Color;
	TAttribute<FLinearColor> BackColor;
	FSlateColorBrush White = FSlateColorBrush(FLinearColor::White);
};
