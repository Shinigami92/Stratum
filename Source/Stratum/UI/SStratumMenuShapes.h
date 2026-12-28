#pragma once

#include "Brushes/SlateColorBrush.h"
#include "CoreMinimal.h"
#include "Rendering/DrawElements.h"
#include "Styling/SlateColor.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"

/** An area whose color changes from the left to the right, for soft edges and for light. */
class SStratumGlow : public SLeafWidget
{
public:
	/** Adds the colors from the left to the right, at places in units of this geometry. Without any, nothing is drawn. */
	DECLARE_DELEGATE_TwoParams(FGetStops, const FGeometry&, TArray<FSlateGradientStop>&);

	SLATE_BEGIN_ARGS(SStratumGlow) {}
		SLATE_EVENT(FGetStops, Stops)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D::ZeroVector; }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
		int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	FGetStops GetStops;
};

/** Two lines that point somewhere. */
class SStratumArrow : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SStratumArrow) : _Degrees(0.f) {}
		SLATE_ATTRIBUTE(FLinearColor, Color)
		/** 0 points down, 90 to the left, 180 up. */
		SLATE_ARGUMENT(float, Degrees)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(14.0, 14.0); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
		int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	TAttribute<FLinearColor> Color;
	float Degrees = 0.f;
};

/** A thin line around something, with nothing behind it. */
class SStratumFrame : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SStratumFrame) : _Thickness(1.f), _Padding(0.f), _HAlign(HAlign_Fill), _VAlign(VAlign_Fill) {}
		SLATE_ATTRIBUTE(FLinearColor, Color)
		SLATE_ARGUMENT(float, Thickness)
		SLATE_ARGUMENT(FMargin, Padding)
		SLATE_ARGUMENT(EHorizontalAlignment, HAlign)
		SLATE_ARGUMENT(EVerticalAlignment, VAlign)
		SLATE_DEFAULT_SLOT(FArguments, Content)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
		int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	TAttribute<FLinearColor> Color;
	float Thickness = 1.f;
	FSlateColorBrush White = FSlateColorBrush(FLinearColor::White);
};
