#pragma once

#include "CoreMinimal.h"

enum class EStratumMenuPage : uint8
{
	Settings,
	/** Which button does what. */
	Controls,
	/** The card at the end of the demo. */
	Ending
};

/** One line of the menu: a heading, an option with fixed values, something to run, or something to read. */
struct FStratumMenuEntry
{
	FText Label;

	/** Options only: what can be chosen, in this order. All options are numbers, so every one works the same way. */
	TArray<double> Values;
	TFunction<double()> Get;
	TFunction<void(double)> Set;
	TFunction<FText(double)> Format;
	/** After the last value comes the first one again. For choices without a scale. */
	bool bWraps = false;
	/** The option has no effect at the moment and is shown dimmed. Can be empty. */
	TFunction<bool()> IsIdle;

	/** Only to read: stands to the right of the label. */
	FText Fact;
	/** Only to read: the label is a sentence and not a heading. */
	bool bNote = false;

	/** Actions only. */
	TFunction<void()> Run;
	/** If set, the first press shows this and only the second one runs the action. */
	FText Confirm;

	bool IsOption() const { return !Values.IsEmpty(); }
	bool IsAction() const { return static_cast<bool>(Run); }
	/** Headings, facts and notes can't be selected. */
	bool IsHeading() const { return !IsOption() && !IsAction(); }
	FText GetValueText() const { return IsOption() ? Format(Get()) : FText::GetEmpty(); }
};

/** What the menu does when one of its actions is run. */
struct FStratumMenuActions
{
	TFunction<void()> Continue;
	TFunction<void()> StartOver;
	TFunction<void()> Quit;
	/** An option got a new value. */
	TFunction<void(const FStratumMenuEntry&)> Changed;
};

/** What the menu shows but does not know itself. */
struct FStratumMenuFacts
{
	/** The player has hands, so the controls of the motion controllers are listed. */
	bool bHands = false;
	double PlayTime = 0.0;
	int32 Falls = 0;
	/** Only for the ending: what this place is. */
	FText Note;
};

/** All entries of the menu and which one is selected. Knows nothing about screens, headsets or keys. */
class FStratumMenuModel
{
public:
	explicit FStratumMenuModel(FStratumMenuActions InActions, EStratumMenuPage InPage = EStratumMenuPage::Settings, const FStratumMenuFacts& InFacts = {});

	/** Called after another page was opened. */
	TFunction<void()> OnPage;

	void ShowPage(EStratumMenuPage NewPage);
	EStratumMenuPage GetPage() const { return Page; }
	FText GetTitle() const;

	const TArray<FStratumMenuEntry>& GetEntries() const { return Entries; }
	int32 GetSelected() const { return Selected; }
	const FStratumMenuEntry& GetSelectedEntry() const { return Entries[Selected]; }
	/** True for the selected entry, but for none while locked. */
	bool IsMarked(int32 Index) const { return Index == Selected && !bLocked; }
	/** True after the first press on an action that wants a second one. */
	bool IsConfirming(int32 Index) const { return Index == Confirming; }

	/** While locked, nothing can be selected or run, and everything that could be is shown dimmed. */
	void SetLocked(bool bNewLocked) { bLocked = bNewLocked; }
	bool IsLocked() const { return bLocked; }

	/** True on a page that must not close by a button pressed by chance: only a clear choice counts there, made twice. */
	bool IsCareful() const { return Page == EStratumMenuPage::Ending; }

	/** Back to the game. On a careful page this only offers it, and the second time it does it. */
	void Leave();

	void Select(int32 Index);
	/** To the next (1) or previous (-1) entry. */
	void Move(int32 Direction);
	/** Next (1) or previous (-1) value of the selected option. On an action, 1 runs it, so that a stick alone is enough. */
	void Change(int32 Direction);
	/** Runs the selected action, or goes to the next value and from the last one back to the first. */
	void Accept();

private:
	FStratumMenuEntry& AddOption(const FText& Label, TFunction<double()> Get, TFunction<void(double)> Set, TArray<double> Values, TFunction<FText(double)> Format);
	void AddHeading(const FText& Label);
	void AddFact(const FText& Label, const FText& Fact);
	void AddNote(const FText& Text);
	void AddSettings();
	void AddControls();
	void AddEnding();
	FStratumMenuEntry& AddAction(const FText& Label, TFunction<void()> Run);
	void Step(int32 Direction, bool bWrap);

	TArray<FStratumMenuEntry> Entries;
	FStratumMenuActions Actions;
	FStratumMenuFacts Facts;
	EStratumMenuPage Page = EStratumMenuPage::Settings;
	int32 Selected = 0;
	int32 Confirming = INDEX_NONE;
	bool bLocked = false;
};
