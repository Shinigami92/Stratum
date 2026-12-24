#pragma once

#include "Brushes/SlateColorBrush.h"
#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class FStratumMenuModel;

/** Draws the menu. The same widget is shown on the screen and in the world. */
class SStratumMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SStratumMenu) {}
	SLATE_END_ARGS()

	/** Size of the layout. Whoever shows the menu scales it. */
	static constexpr float Width = 900.f;
	static constexpr float Height = 1260.f;

	void Construct(const FArguments& InArgs, const TSharedRef<FStratumMenuModel>& InModel);

	/**
	 * For pointers that are not a mouse, such as a hand. Coordinates are 0 to 1 from the top left.
	 * Pointing selects an entry only when the pointer gets to a new one, so it does not work against a stick.
	 */
	void PointAt(const FVector2D& Position);
	void PressAt(const FVector2D& Position);
	void StopPointing();

	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FCursorReply OnCursorQuery(const FGeometry& MyGeometry, const FPointerEvent& CursorEvent) const override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
		int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	struct FRow
	{
		int32 Entry = 0;
		TSharedPtr<SWidget> Line;
		TSharedPtr<SWidget> Value;
	};

	/** Fills in the current page of the model. */
	void Rebuild();
	TSharedRef<SWidget> MakeRow(int32 Index);
	TSharedRef<SWidget> MakeValue(int32 Index);
	void Hover(const FVector2f& Absolute);
	void Press(const FVector2f& Absolute);
	const FRow* FindRow(const FVector2f& Absolute) const;

	TSharedPtr<FStratumMenuModel> Model;
	TArray<FRow> Rows;
	FSlateColorBrush White = FSlateColorBrush(FLinearColor::White);
	/** Entry under the pointer. */
	int32 Hovered = INDEX_NONE;
	/** Drawn as a dot. Not used for the mouse, which has its own cursor. */
	TOptional<FVector2f> Pointer;
};
