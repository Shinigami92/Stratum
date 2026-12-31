#pragma once

#include "Brushes/SlateColorBrush.h"
#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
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
	static constexpr float Height = 1000.f;
	/** On a screen the left side is dark up to the first place, and from the second one on nothing lies over the game. In the same units. */
	static constexpr float SolidUntil = 863.f;
	static constexpr float ClearFrom = 1130.f;
	/** Seconds until the menu is there, and until it is gone. */
	static constexpr float FadeTime = 0.15f;

	/** Size of the layout right now. Whoever shows the menu scales it. With large text there are fewer units on the same area. */
	FVector2f GetSize() const;
	/** The card at the end, which is not a menu with pages. */
	bool IsCard() const;

	void Construct(const FArguments& InArgs, const TSharedRef<FStratumMenuModel>& InModel);

	/** Has to be called every frame, and once before the menu is seen for the first time. Fits the colors to the window, fades, and scrolls to what the keys selected. */
	void Refresh();
	const FStratumMenuColors& GetColors() const { return Colors; }

	/**
	 * For pointers that are not a mouse, such as a hand. Coordinates are 0 to 1 from the top left.
	 * Pointing selects a line only when the pointer gets to a new one, so it does not work against a stick.
	 * A slider follows from PressAt until Release, also if the pointer leaves it, and so does an arrow beside it. StopPointing does not let go of them.
	 */
	void PointAt(const FVector2D& Position);
	void PressAt(const FVector2D& Position);
	void Release();
	void StopPointing();
	bool IsDragging() const { return Dragged != INDEX_NONE; }
	/** Scrolls the page or the open list for one frame, like a stick that is pushed so far up (1) or down (-1). What is selected stays selected. */
	void Roll(float Push);

	/** Whether the line can be seen, or was scrolled away. */
	bool IsLineSeen(int32 Entry) const;
	/** Where something is, in the same coordinates. Part goes from the left to the right end of what can be changed. Not set if it is not on the page. */
	TOptional<FVector2D> FindLine(int32 Entry, double Part) const;
	/** The arrow to the left (-1) or right (1) of a slider. */
	TOptional<FVector2D> FindSliderArrow(int32 Entry, int32 Direction) const;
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
		/** To the left and right of a slider. */
		TSharedPtr<SWidget> Arrows[2];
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
	/** On the first page they stand small at the bottom. */
	TSharedRef<SWidget> MakeStartFacts() const;
	TSharedRef<SWidget> MakeValueText(int32 Index) const;
	TSharedRef<SWidget> MakeToggle(int32 Index) const;
	TSharedRef<SWidget> MakeChoice(int32 Index, bool bList) const;
	TSharedRef<SWidget> MakeSlider(int32 Index, FRow& Row) const;
	TSharedRef<SWidget> MakeKeys(int32 Index, FRow& Row) const;
	/** Stands above the first line with keys. */
	TSharedRef<SWidget> MakeKeysHead() const;
	TSharedRef<SWidget> MakeRule() const;
	/** The light on a selected line, with its orange end. Strength is 0 to 1. */
	TSharedRef<SWidget> MakeGlow(TFunction<float()> Strength) const;
	/** The name of a button, drawn as a small key. Gone while there is no name. */
	TSharedRef<SWidget> MakeKey(TFunction<FText()> Text) const;
	FSlateFontInfo Font(float Size, int32 Spacing = 0) const;
	/** Text of this line: selected, normal or dimmed. */
	FLinearColor GetLineColor(int32 Index) const;
	FLinearColor GetArrowColor(int32 Index) const;
	/** Of an arrow beside a slider: bright under the pointer, dimmed where the slider ends. */
	FLinearColor GetSliderArrowColor(int32 Index, int32 Direction) const;
	/** Always the color that the window needs right now. */
	TAttribute<FSlateColor> Tint(FLinearColor FStratumMenuColors::* Which) const;
	/** The first page, with large lines. */
	bool IsStart() const { return Model->GetPage() == EStratumMenuPage::General; }
	/** One unit, two on a panel, but never less than one pixel. On a small window thinner lines would be there or not, depending on where they are. */
	float GetLineWidth() const;

	void Hover(const FVector2f& Absolute);
	void Press(const FVector2f& Absolute);
	const FRow* FindRow(const FVector2f& Absolute) const;
	/** The line and direction of an arrow beside a slider. A direction of 0 if there is none. */
	static FIntPoint FindSliderArrowAt(const FRow* Row, const FVector2f& Absolute);
	int32 FindAnswerAt(const FVector2f& Absolute) const;
	/** Place in the visible part of the open list. */
	int32 FindSlotAt(const FVector2f& Absolute) const;
	void ScrollList(int32 By);
	/** Scrolls when the keys have selected a value that can't be seen. */
	void KeepValueInView();
	/** The same for the lines of the page. */
	void KeepLineInView();
	void ScrollLines(float By);
	/** The page or the list has moved under a pointer that did not. */
	void ForgetHovered();
	/** How far the lines can be scrolled. 0 if all of them can be seen. */
	float GetScrollEnd() const;
	/** Room for what stands on the right side of a line. */
	float GetValueWidth() const;
	FVector2f ToAbsolute(const FVector2D& Position) const;
	FVector2D ToPosition(const FVector2f& Absolute) const;

	TSharedPtr<FStratumMenuModel> Model;
	FStratumMenuColors Colors;
	bool bHands = false;
	/** When the fades began. */
	double OpenedAt = 0.0;
	double PageAt = 0.0;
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
	TArray<FText> PageKeys;
	TArray<TSharedPtr<SWidget>> Answers;
	/** The visible values of the open list, all of it, and the arrows to scroll with. */
	TArray<TSharedPtr<SWidget>> ListSlots;
	TSharedPtr<SWidget> ListFrame;
	TSharedPtr<SWidget> ListArrows[2];
	/** The value in the first place, and the last selected one that was scrolled to. */
	int32 ListFirst = 0;
	int32 ListSeen = INDEX_NONE;
	/** Part of a value that a stick has scrolled the list so far. */
	float ListRolled = 0.f;
	FSlateColorBrush White = FSlateColorBrush(FLinearColor::White);

	/** Line under the pointer, and which half of it. */
	FIntPoint Hovered = FIntPoint(INDEX_NONE, 0);
	int32 HoveredAnswer = INDEX_NONE;
	/** The place and not the value: when the keys scroll the list below a pointer that stays where it is, that is not pointing. */
	int32 HoveredSlot = INDEX_NONE;
	/** Line and direction of the arrow under the pointer. */
	FIntPoint HoveredArrow = FIntPoint(INDEX_NONE, 0);
	/** Slider that is being pulled, or that has an arrow which is held. */
	int32 Dragged = INDEX_NONE;
	/** Direction of the arrow that is held, 0 while the slider itself is pulled, and when it makes the next step. */
	int32 Nudging = 0;
	double NudgeAt = 0.0;
	/** Drawn as a dot. Not used for the mouse, which has its own cursor. */
	TOptional<FVector2f> Pointer;
};
