#pragma once

#include "Brushes/SlateColorBrush.h"
#include "CoreMinimal.h"
#include "UI/StratumMenuColors.h"
#include "UI/StratumMenuModel.h"
#include "Widgets/SCompoundWidget.h"

class SBox;

/** Draws the menu. The same widget is shown on the screen and in the world. */
class SStratumMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SStratumMenu) {}
	SLATE_END_ARGS()

	/** Shape of the layout on a panel. */
	static constexpr float Width = 1200.f;
	static constexpr float Height = 920.f;

	/** Size of the layout right now. Whoever shows the menu scales it. With large text there are fewer units on the same area. */
	FVector2f GetSize() const;
	/** The card at the end, which is not a menu with pages. */
	bool IsCard() const;
	/** On this page the player looks at the game to choose something, so nothing may lie over it. */
	bool NeedsPicture() const;

	void Construct(const FArguments& InArgs, const TSharedRef<FStratumMenuModel>& InModel);

	/** Has to be called every frame, and once before the menu is seen for the first time. Fits the colors to the window and scrolls the open list to what the keys selected. */
	void Refresh();
	const FStratumMenuColors& GetColors() const { return Colors; }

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

	/** Whether the line can be seen, or was scrolled away. */
	bool IsLineSeen(int32 Entry) const;
	/** Where something is, in the same coordinates. Part goes from the left to the right end of what can be changed. Not set if it is not on the page. */
	TOptional<FVector2D> FindLine(int32 Entry, double Part) const;
	TOptional<FVector2D> FindTab(EStratumMenuPage Page) const;
	TOptional<FVector2D> FindAnswer(int32 Index) const;
	/** A value of the open list. Not set while it has to be scrolled to. */
	TOptional<FVector2D> FindValue(int32 Index) const;
	/** What scrolls the open list. Not set if all of it can be seen. */
	TOptional<FVector2D> FindListArrow(bool bUp) const;

	/** For the menu test: only its own pointer counts. The engine also makes up moves from where the real mouse is, past everything that could stop them. */
	bool bIgnorePointer = false;
	int32 IgnoredMoves = 0;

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
		/** Right side of a choice or a toggle, line of a slider. */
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
	void RebuildList();
	TSharedRef<SWidget> MakeLines();
	/** The lines, of which only a part can be seen if there are too many. */
	TSharedRef<SWidget> MakeLinesView();
	TSharedRef<SWidget> MakeHints();
	TSharedRef<SWidget> MakeTabs();
	TSharedRef<SWidget> MakeRow(int32 Index);
	TSharedRef<SWidget> MakeFact(const FStratumMenuEntry& Entry) const;
	TSharedRef<SWidget> MakeToggle(int32 Index) const;
	TSharedRef<SWidget> MakeChoice(int32 Index) const;
	/** A choice that opens a list. */
	TSharedRef<SWidget> MakeSelect(int32 Index) const;
	TSharedRef<SWidget> MakeSlider(int32 Index, FRow& Row) const;
	TSharedRef<SWidget> MakeKeys(int32 Index, FRow& Row) const;
	/** Stands above the first line with keys. */
	TSharedRef<SWidget> MakeKeysHead() const;
	TSharedRef<SWidget> MakeRule() const;
	/** An arrow that points down, or up. */
	TSharedRef<SWidget> MakeArrow(bool bUp, TAttribute<FSlateColor> Color) const;
	/** Always the color that the window needs right now. */
	TAttribute<FSlateColor> Tint(FLinearColor FStratumMenuColors::* Which) const;
	/** One unit, but never less than one pixel. On a small window thinner lines would be there or not, depending on where they are. */
	float GetLineWidth() const;

	void Hover(const FVector2f& Absolute);
	void Press(const FVector2f& Absolute);
	const FRow* FindRow(const FVector2f& Absolute) const;
	int32 FindAnswerAt(const FVector2f& Absolute) const;
	/** Place in the visible part of the open list. */
	int32 FindSlotAt(const FVector2f& Absolute) const;
	void ScrollList(int32 By);
	/** Scrolls when the keys have selected a value that can't be seen. */
	void KeepValueInView();
	/** The same for the lines of the page. */
	void KeepLineInView();
	void ScrollLines(float By);
	/** How far the lines can be scrolled. 0 if all of them can be seen. */
	float GetScrollEnd() const;
	/** Room for what stands on the right side of a line. */
	float GetValueWidth() const;
	FVector2f ToAbsolute(const FVector2D& Position) const;
	FVector2D ToPosition(const FVector2f& Absolute) const;

	TSharedPtr<FStratumMenuModel> Model;
	FStratumMenuColors Colors;
	TSharedPtr<SBox> PageBox;
	TSharedPtr<SBox> ListBox;
	TSharedPtr<SBox> QuestionBox;
	TArray<FRow> Rows;
	TArray<FTab> Tabs;
	/** What can be seen of the lines, and all of them. */
	TSharedPtr<SWidget> LinesView;
	TSharedPtr<SWidget> Lines;
	float Scroll = 0.f;
	/** The last selected line that was scrolled to. */
	int32 LineSeen = INDEX_NONE;
	/** Asked for once per frame. */
	TArray<FStratumMenuHint> Hints;
	TArray<TSharedPtr<SWidget>> Answers;
	/** The visible values of the open list, all of it, and the arrows to scroll with. */
	TArray<TSharedPtr<SWidget>> ListSlots;
	TSharedPtr<SWidget> ListFrame;
	TSharedPtr<SWidget> ListArrows[2];
	/** The value in the first place, and the last selected one that was scrolled to. */
	int32 ListFirst = 0;
	int32 ListSeen = INDEX_NONE;
	FSlateColorBrush White = FSlateColorBrush(FLinearColor::White);

	/** Line under the pointer, and which half of it. */
	FIntPoint Hovered = FIntPoint(INDEX_NONE, 0);
	int32 HoveredAnswer = INDEX_NONE;
	/** The place and not the value: when the keys scroll the list below a pointer that stays where it is, that is not pointing. */
	int32 HoveredSlot = INDEX_NONE;
	/** Slider that is being pulled. */
	int32 Dragged = INDEX_NONE;
	/** Drawn as a dot. Not used for the mouse, which has its own cursor. */
	TOptional<FVector2f> Pointer;
};
