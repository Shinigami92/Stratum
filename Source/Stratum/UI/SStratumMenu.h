#pragma once

#include "Brushes/SlateColorBrush.h"
#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class FStratumMenuModel;
class SBox;
enum class EStratumMenuPage : uint8;
struct FStratumMenuEntry;

/** Draws the menu. The same widget is shown on the screen and in the world. */
class SStratumMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SStratumMenu) {}
	SLATE_END_ARGS()

	/** Size of the layout. Whoever shows the menu scales it. */
	static constexpr float Width = 1200.f;
	static constexpr float Height = 920.f;

	void Construct(const FArguments& InArgs, const TSharedRef<FStratumMenuModel>& InModel);

	/**
	 * For pointers that are not a mouse, such as a hand. Coordinates are 0 to 1 from the top left.
	 * Pointing selects a line only when the pointer gets to a new one, so it does not work against a stick.
	 * A slider follows from PressAt until Release, also if the pointer leaves it. StopPointing does not let go of it.
	 */
	void PointAt(const FVector2D& Position);
	void PressAt(const FVector2D& Position);
	void Release();
	void StopPointing();
	bool IsDragging() const { return Dragged != INDEX_NONE; }

	/** Where something is, in the same coordinates. Part goes from the left to the right end of what can be changed. Not set if it is not on the page. */
	TOptional<FVector2D> FindLine(int32 Entry, double Part) const;
	TOptional<FVector2D> FindTab(EStratumMenuPage Page) const;
	TOptional<FVector2D> FindAnswer(int32 Index) const;

	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual void OnMouseCaptureLost(const FCaptureLostEvent& CaptureLostEvent) override;
	virtual FCursorReply OnCursorQuery(const FGeometry& MyGeometry, const FPointerEvent& CursorEvent) const override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
		int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	struct FRow
	{
		int32 Entry = 0;
		TSharedPtr<SWidget> Line;
		/** Right side of a choice, line of a slider. */
		TSharedPtr<SWidget> Value;
		/** Keyboard and gamepad. */
		TSharedPtr<SWidget> Cells[2];
	};

	struct FTab
	{
		EStratumMenuPage Page;
		TSharedPtr<SWidget> Box;
	};

	/** Fills in the current page of the model. */
	void Rebuild();
	void RebuildQuestion();
	TSharedRef<SWidget> MakeLines();
	TSharedRef<SWidget> MakeTabs();
	TSharedRef<SWidget> MakeRow(int32 Index);
	TSharedRef<SWidget> MakeFact(const FStratumMenuEntry& Entry) const;
	TSharedRef<SWidget> MakeChoice(int32 Index) const;
	TSharedRef<SWidget> MakeSlider(int32 Index, FRow& Row) const;
	TSharedRef<SWidget> MakeKeys(int32 Index, FRow& Row) const;
	/** Stands above the first line with keys. */
	TSharedRef<SWidget> MakeKeysHead() const;
	TSharedRef<SWidget> MakeRule() const;
	/** One unit, but never less than one pixel. On a small window thinner lines would be there or not, depending on where they are. */
	float GetLineWidth() const;

	void Hover(const FVector2f& Absolute);
	void Press(const FVector2f& Absolute);
	const FRow* FindRow(const FVector2f& Absolute) const;
	int32 FindAnswerAt(const FVector2f& Absolute) const;
	FVector2f ToAbsolute(const FVector2D& Position) const;
	FVector2D ToPosition(const FVector2f& Absolute) const;

	TSharedPtr<FStratumMenuModel> Model;
	TSharedPtr<SBox> PageBox;
	TSharedPtr<SBox> QuestionBox;
	TArray<FRow> Rows;
	TArray<FTab> Tabs;
	TArray<TSharedPtr<SWidget>> Answers;
	FSlateColorBrush White = FSlateColorBrush(FLinearColor::White);

	/** Line under the pointer, and which half of it. */
	FIntPoint Hovered = FIntPoint(INDEX_NONE, 0);
	int32 HoveredAnswer = INDEX_NONE;
	/** Slider that is being pulled. */
	int32 Dragged = INDEX_NONE;
	/** Drawn as a dot. Not used for the mouse, which has its own cursor. */
	TOptional<FVector2f> Pointer;
};
