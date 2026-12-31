#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"

class FStratumKeyBindings;
class FStratumVideoMode;

/** All but the last three are tabs. */
enum class EStratumMenuPage : uint8
{
	General,
	/** Window, brightness and HDR. Only without hands. */
	Display,
	Graphics,
	Gameplay,
	Controls,
	Sound,
	/** Only with hands. */
	Comfort,
	/** Version, address of the game and credits. */
	About,
	/** Two dark pictures of the game to set the brightness with. Opened from Display, and goes back there. */
	Brightness,
	/** How fast this PC is. Opened from Graphics, and goes back there. */
	Benchmark,
	/** The card at the end of the demo. */
	Ending
};

enum class EStratumMenuKind : uint8
{
	/** These three are only to read. */
	Heading,
	Note,
	Fact,
	/** Something to run. */
	Action,
	/** An option that is on or off. */
	Toggle,
	/** An option with a few fixed values. More than two can be opened as a list. */
	Choice,
	/** An option that is a number. */
	Slider,
	/** Something with a key on the keyboard or the mouse, and a button on the gamepad. */
	Keys
};

/** What the player holds. Texts only name the buttons of this one. */
enum class EStratumMenuDevice : uint8
{
	/** With the mouse. */
	Keyboard,
	Gamepad,
	Hands
};

/** A button that does something right now, for the line at the bottom. */
struct FStratumMenuHint
{
	FText Button;
	FText What;
};

/** One line of a page. */
struct FStratumMenuEntry
{
	EStratumMenuKind Kind = EStratumMenuKind::Heading;
	/** For the log and the test, never shown. */
	FName Name;
	FText Label;
	/** Explains the line while it is selected. */
	TAttribute<FText> Help;

	/** Options. All of them are numbers, so every one works the same way. */
	TFunction<double()> Get;
	TFunction<void(double)> Set;
	TFunction<FText(double)> Format;
	/** What the page goes back to. Empty if this option is left alone then. */
	TOptional<double> Default;
	/** The line has no effect at the moment and is shown dimmed. Can be empty. */
	TFunction<bool()> IsIdle;
	/** Says why while it is dimmed, instead of the help. */
	TAttribute<FText> WhyIdle;
	/** Can't be changed while it is dimmed. For what this PC or this monitor can't do: the line stays, so everybody knows that it exists. */
	bool bLockedWhileIdle = false;

	/** Choices and toggles: the values in this order. */
	TArray<double> Values;
	/** After the last value comes the first one again. For choices without a scale. */
	bool bWraps = false;

	/** Sliders: one press of a key moves by KeyStep, a mouse or a hand by DragStep, also with the arrows beside the slider. What is held moves faster and faster. */
	double Min = 0.0;
	double Max = 1.0;
	double KeyStep = 0.05;
	double DragStep = 0.01;

	/** Facts and headings: stands to the right of the label. Can change while it is shown. */
	TAttribute<FText> Fact;

	/** Keys: names of the mappings, see FStratumKeyBindings. None if there is nothing to choose. */
	FName Keyboard;
	FName Gamepad;

	/** Actions. */
	TFunction<void()> Run;
	/** If set, the first press shows this and only the second one runs the action. */
	FText Confirm;

	bool IsOption() const { return Kind == EStratumMenuKind::Toggle || Kind == EStratumMenuKind::Choice || Kind == EStratumMenuKind::Slider; }
	/** All values can be shown below each other, to take one of them. */
	bool HasList() const { return Kind == EStratumMenuKind::Choice && Values.Num() > 2; }
	bool IsAction() const { return Kind == EStratumMenuKind::Action; }
	bool IsSelectable() const { return IsOption() || IsAction() || Kind == EStratumMenuKind::Keys; }
	bool IsDimmed() const { return IsIdle && IsIdle(); }
	bool IsStuck() const { return bLockedWhileIdle && IsDimmed(); }
	FText GetHelp() const
	{
		const FText Why = IsDimmed() ? WhyIdle.Get() : FText::GetEmpty();
		return Why.IsEmpty() ? Help.Get() : Why;
	}
	FText GetValueText() const { return IsOption() ? Format(Get()) : FText::GetEmpty(); }
	/** Choices and toggles: which of the values is set. The closest one, if the config file holds something else. */
	int32 GetValueIndex() const;
	/** False if something else is set, which none of the values stands for. */
	bool HasValue(int32 Index) const { return Values.IsValidIndex(Index) && FMath::IsNearlyEqual(Values[Index], Get(), 0.0001); }
	/** An option that is not how it was at the first start, and could be. */
	bool IsChanged() const { return IsOption() && Default.IsSet() && !IsStuck() && !FMath::IsNearlyEqual(Get(), Default.GetValue(), 0.0001); }
	/** Sliders: 0 at the left end, 1 at the right one. */
	double GetPart() const { return FMath::Clamp((Get() - Min) / (Max - Min), 0.0, 1.0); }
	/** Sliders: nothing is left to the right (1) or to the left (-1). */
	bool IsAtEnd(int32 Direction) const { return Direction > 0 ? Get() >= Max - 0.0001 : Get() <= Min + 0.0001; }
};

/** A question on top of the page. Everything else waits until it is answered. */
struct FStratumMenuQuestion
{
	struct FAnswer
	{
		FText Label;
		TFunction<void()> Run;
	};

	FText Title;
	FText Text;
	TArray<FAnswer> Answers;
	/** The answer that Escape and the menu button give, and that counts when the time is up. */
	int32 Fallback = 0;
	/** When the time is up. 0 for never. */
	double Until = 0.0;
	/** Set while the next key that is pressed is the answer. */
	FName KeyFor;

	int32 Selected = 0;
	double OpenedAt = 0.0;
};

/** What the menu does when one of its actions is run. */
struct FStratumMenuActions
{
	TFunction<void()> Continue;
	TFunction<void()> BackToLight;
	TFunction<void()> StartOver;
	/** The game from before StartOver, and this one takes its place. */
	TFunction<void()> BringBack;
	TFunction<void()> Quit;
	/** A setting got a new value, or a whole page went back to its defaults. */
	TFunction<void(const FStratumMenuEntry&)> Changed;
	/** A key was changed. */
	TFunction<void()> KeysChanged;
	/** A new resolution or window mode is kept. */
	TFunction<void()> VideoKept;
	/** Leave this game and go on in the one with or without ray tracing. */
	TFunction<void()> SwitchRayTracing;
	/** To the map of the benchmark, or once more if this is it. */
	TFunction<void()> Benchmark;
};

/** What the menu shows but does not know itself. */
struct FStratumMenuFacts
{
	/** The player has hands. Decides which settings and controls there are. */
	bool bHands = false;
	/** On the map of the benchmark. There is no game, so only the pages that change the speed are there, and leaving the menu leads back to the game. */
	bool bBenchmark = false;
	double PlayTime = 0.0;
	int32 Falls = 0;
	/** The player has reached a light sphere, so there is somewhere to go back to. */
	bool bHasLight = false;
	/** There is a game from before the last time the player started over. */
	bool bHasEarlierGame = false;
	double EarlierPlayTime = 0.0;
	/** The progress is only in memory, because the last save could not be written. */
	bool bSaveFailed = false;
	/** Only for the ending: what this place is. */
	FText Note;
	/** Milliseconds of work in the last frame. Not the time between two pictures, which a headset fixes. */
	TFunction<double()> WorkTime;
	/** Only without hands. */
	TSharedPtr<FStratumKeyBindings> Keys;
	TSharedPtr<FStratumVideoMode> Video;
};

/** The page that is open, what is selected on it, and the list or the question on top of it. Knows nothing about screens, headsets or where input comes from. */
class FStratumMenuModel
{
public:
	explicit FStratumMenuModel(FStratumMenuActions InActions, EStratumMenuPage InPage = EStratumMenuPage::General, const FStratumMenuFacts& InFacts = {});

	/** Called after another page was opened. */
	TFunction<void()> OnPage;
	/** Called after a list was opened or closed. */
	TFunction<void()> OnList;
	/** Called after a question was opened, changed or answered. */
	TFunction<void()> OnQuestion;

	/** Has to be called every frame with a clock in seconds. */
	void Tick(double NewTime);
	double GetTime() const { return Time; }
	/** How fast the game runs behind the menu. Pictures per second, or with hands how much of the time for one picture is used. */
	FText GetSpeedText() const { return SpeedText; }

	// --- Pages ---
	void ShowPage(EStratumMenuPage NewPage);
	EStratumMenuPage GetPage() const { return Page; }
	/** True on a page that belongs to a tab but is none. Leaving it leads back to the tab. */
	bool IsInside() const { return Page == EStratumMenuPage::Brightness || Page == EStratumMenuPage::Benchmark; }
	/** The tab that is open. */
	EStratumMenuPage GetTab() const { return Page == EStratumMenuPage::Brightness ? EStratumMenuPage::Display : Page == EStratumMenuPage::Benchmark ? EStratumMenuPage::Graphics : Page; }
	/** The tabs from left to right. Empty on the card at the end. */
	const TArray<EStratumMenuPage>& GetTabs() const { return Tabs; }
	static FText GetPageName(EStratumMenuPage Which);
	/** To the next (1) or previous (-1) tab. */
	void MoveTab(int32 Direction);
	/** True while the tabs themselves are selected and not a line below them. */
	bool IsOnTabs() const { return bOnTabs && !bLocked; }

	const FStratumMenuFacts& GetFacts() const { return Facts; }
	const FStratumMenuActions& GetActions() const { return Actions; }

	// --- Lines ---
	const TArray<FStratumMenuEntry>& GetEntries() const { return Entries; }
	int32 GetSelected() const { return Selected; }
	/** Null while the tabs are selected. */
	const FStratumMenuEntry* GetSelectedEntry() const { return !bOnTabs && Entries.IsValidIndex(Selected) ? &Entries[Selected] : nullptr; }
	/** True for the selected line, but for none while locked. */
	bool IsMarked(int32 Index) const { return Index == Selected && !bOnTabs && !bLocked; }
	/** True after the first press on an action that wants a second one. */
	bool IsConfirming(int32 Index) const { return Index == Confirming; }
	/** On a line with keys: true if the button of the gamepad is selected and not the key. */
	bool IsOnGamepad() const { return bOnGamepad && GetSelectedEntry() && !GetSelectedEntry()->Gamepad.IsNone(); }
	/** Explains what is selected. */
	FText GetHelp() const;
	/** The buttons that do something right now, and what. */
	TArray<FStratumMenuHint> GetHints() const;
	/** The buttons for the page before and the next one. Empty with hands, which point at the tabs, and while they do nothing. */
	TArray<FText> GetPageKeys() const;
	/** The last thing the player pressed or moved. Without effect with hands. */
	void SetDevice(EStratumMenuDevice NewDevice);
	EStratumMenuDevice GetDevice() const { return Device; }
	/** Not how it was at the first start: an option, or a key of this line. */
	bool IsChanged(int32 Index) const;

	/** While locked, nothing can be selected or run, and everything that could be is shown dimmed. */
	void SetLocked(bool bNewLocked) { bLocked = bNewLocked; }
	bool IsLocked() const { return bLocked; }

	/** True on a page that must not close by a button pressed by chance: only a clear choice counts there, made twice. */
	bool IsCareful() const { return Page == EStratumMenuPage::Ending; }

	// --- Input ---
	/** True while something on top of the page has to be answered or closed first: a list or a question. */
	bool IsWaiting() const { return Question.IsSet() || IsListOpen(); }
	/** Back to the game, or back from a list, a question or a page inside of a tab. On a careful page this only offers it, and the second time it does it. */
	void Leave();
	void Select(int32 Index);
	void SelectColumn(bool bGamepad);
	/** To the next (1) or previous (-1) line. The tabs are above the first and below the last one. With a list to the next value, with a question to the next answer. */
	void Move(int32 Direction);
	/** Next (1) or previous (-1) value, key or tab. On an action, 1 runs it, so that a stick alone is enough. bHeld: the key or the stick was not released since the last call. */
	void Change(int32 Direction, bool bHeld = false);
	/** Runs the selected action, asks for a key, opens the list of a choice, takes a value from it, or goes to the other one of two values. */
	void Accept();
	/** Sliders: selects the line and makes the smallest step there is, for a pointer that can't pull that finely. bHeld as for Change. */
	void Nudge(int32 Index, int32 Direction, bool bHeld = false);
	/** Sliders: moves the handle, 0 to 1. The change is only reported by EndDrag. */
	void Drag(int32 Index, double Part);
	void EndDrag();
	/** Every option and key of this page as it was at the first start. */
	void SetDefaults();
	/** The same only for the selected line. */
	void SetLineDefault();
	/** Before the menu closes: ends what is still going on. */
	void Finish();

	// --- List ---
	/** Shows all values of the selected choice. */
	bool IsListOpen() const { return ListLine != INDEX_NONE; }
	/** The choice that the open list belongs to. Null without a list. */
	const FStratumMenuEntry* GetListEntry() const { return IsListOpen() ? &Entries[ListLine] : nullptr; }
	int32 GetListLine() const { return ListLine; }
	/** The value that Accept would take. */
	int32 GetListSelected() const { return ListSelected; }
	void SelectValue(int32 Index);
	/** Sets this value and closes the list. */
	void TakeValue(int32 Index);
	/** Closes the list and changes nothing. */
	void CloseList();

	// --- Questions ---
	const FStratumMenuQuestion* GetQuestion() const { return Question.IsSet() ? &Question.GetValue() : nullptr; }
	/** Seconds until the question answers itself. */
	int32 GetSecondsLeft() const;
	void Ask(FStratumMenuQuestion&& NewQuestion, double Seconds = 0.0);
	void SelectAnswer(int32 Index);
	void Answer(int32 Index);
	/** Shows the chosen resolution and window mode, and goes back if nobody says that it is fine. */
	void TryVideoMode();
	/** Asks before it restarts the game with or without ray tracing. */
	void AskRayTracing(bool bOn);
	/** At the first start with a headset. Any answer leads back to the game, and no answer is an answer, too. */
	void AskHowToMove();
	void AskStartOver();
	void AskBringBack();
	/** As in "1:05 h" or "12 min". */
	static FText GetTimeText(double Seconds);
	/** Waits for the new key of this mapping. */
	void AskForKey(FName Mapping);
	/** True if a key has to go to TakeKey now and must not do anything else. Also for the rest of the frame after that. */
	bool IsTakingKeys() const { return bKeyTaken || (Question.IsSet() && !Question->KeyFor.IsNone()); }
	/** Escape cancels at any time. */
	void TakeKey(const FKey& Key);

private:
	void Step(int32 Direction, bool bWrap, bool bHeld = false);
	/** Moves the selected slider to the next multiple of StepSize. */
	void Slide(int32 Direction, double StepSize, bool bHeld);
	/** Sets the value of the selected line and reports it. */
	void Take(double Value);
	/** How many steps a slider makes at once. More and more while it is held, no matter how often the key or the stick repeats. */
	int32 CountSteps(const FStratumMenuEntry& Entry, int32 Direction, double StepSize, bool bHeld);
	/** Sets the value if it is another one. */
	bool SetValue(const FStratumMenuEntry& Entry, double Value) const;
	void OfferSwap(FName Mapping, FName Other, const FKey& Key);
	/** The key of this mapping is another one than at the first start. */
	bool IsKeyChanged(FName Mapping) const;
	/** The mapping of the selected key. None on any other line. */
	FName GetSelectedMapping() const;

	TArray<FStratumMenuEntry> Entries;
	FStratumMenuActions Actions;
	FStratumMenuFacts Facts;
	TArray<EStratumMenuPage> Tabs;
	TOptional<FStratumMenuQuestion> Question;
	EStratumMenuPage Page = EStratumMenuPage::General;
	EStratumMenuDevice Device = EStratumMenuDevice::Keyboard;
	int32 Selected = 0;
	int32 Confirming = INDEX_NONE;
	/** Slider that was moved since the last EndDrag. */
	int32 Dragged = INDEX_NONE;
	/** Line of the open list, and the value that is selected in it. */
	int32 ListLine = INDEX_NONE;
	int32 ListSelected = 0;
	/** The slider that is moved with a held key or arrow: which line and direction, since when, the last step, and the part of a step that is left over. */
	FIntPoint Holding = FIntPoint(INDEX_NONE, 0);
	double HeldSince = 0.0;
	double HeldAt = 0.0;
	double HeldRest = 0.0;
	double Time = 0.0;
	/** For GetSpeedText: since when, how many frames, how much work, and the shortest time between two pictures so far. */
	double CountedSince = 0.0;
	int32 CountedFrames = 0;
	double CountedWork = 0.0;
	double ShortestFrame = 0.0;
	FText SpeedText;
	bool bOnTabs = false;
	bool bOnGamepad = false;
	bool bLocked = false;
	bool bKeyTaken = false;
};
