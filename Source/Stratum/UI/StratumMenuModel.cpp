#include "UI/StratumMenuModel.h"

#include "UI/StratumKeyBindings.h"
#include "UI/StratumMenuPages.h"
#include "UI/StratumVideoMode.h"

#define LOCTEXT_NAMESPACE "StratumMenu"

namespace StratumMenuModel
{
	/** After this time a new resolution goes back by itself. */
	constexpr double VideoTime = 15.0;
	/** Nobody has to know which button cancels, waiting is enough. */
	constexpr double KeyTime = 8.0;
	/** The press that opened the question, or the second half of a double click, is not an answer. */
	constexpr double KeyDelay = 0.2;
	constexpr double Same = 0.0001;

	/** A held key moves a slider one step at a time for this long. */
	constexpr double SlowTime = 0.6;
	/** Then it gets faster for this long. */
	constexpr double FasterTime = 2.0;
	/** At full speed the whole slider takes this long. */
	constexpr double CrossTime = 2.0;
	/** No key repeats this slowly, so it is a new one. */
	constexpr double HoldGap = 1.2;
}

int32 FStratumMenuEntry::GetValueIndex() const
{
	const double Now = Get();
	int32 Index = 0;
	for (int32 i = 1; i < Values.Num(); ++i)
	{
		if (FMath::Abs(Values[i] - Now) < FMath::Abs(Values[Index] - Now))
		{
			Index = i;
		}
	}
	return Index;
}

FStratumMenuModel::FStratumMenuModel(FStratumMenuActions InActions, EStratumMenuPage InPage, const FStratumMenuFacts& InFacts)
	: Actions(MoveTemp(InActions))
	, Facts(InFacts)
{
	if (InPage != EStratumMenuPage::Ending)
	{
		Tabs = { EStratumMenuPage::General };
		if (!Facts.bHands)
		{
			Tabs.Add(EStratumMenuPage::Display);
		}
		Tabs.Append({ EStratumMenuPage::Graphics, EStratumMenuPage::Gameplay, EStratumMenuPage::Controls, EStratumMenuPage::Sound });
		if (Facts.bHands)
		{
			Tabs.Add(EStratumMenuPage::Comfort);
		}
		Tabs.Add(EStratumMenuPage::About);
	}
	ShowPage(InPage);
}

void FStratumMenuModel::Tick(double NewTime)
{
	Time = NewTime;
	bKeyTaken = false;
	if (Question.IsSet() && Question->Until > 0.0 && Time >= Question->Until)
	{
		Answer(Question->Fallback);
	}
}

// --- Pages -------------------------------------------------------------------

void FStratumMenuModel::ShowPage(EStratumMenuPage NewPage)
{
	EndDrag();
	CloseList();
	Page = NewPage;
	Confirming = INDEX_NONE;
	bOnTabs = false;
	bOnGamepad = false;
	Entries = StratumMenuPages::Make(Page, *this);
	Selected = FMath::Max(Entries.IndexOfByPredicate([](const FStratumMenuEntry& Entry) { return Entry.IsSelectable(); }), 0);
	if (OnPage)
	{
		OnPage();
	}
}

FText FStratumMenuModel::GetPageName(EStratumMenuPage Which)
{
	switch (Which)
	{
	case EStratumMenuPage::Display:		return LOCTEXT("Display", "Display");
	case EStratumMenuPage::Graphics:	return LOCTEXT("Graphics", "Graphics");
	case EStratumMenuPage::Gameplay:	return LOCTEXT("Gameplay", "Gameplay");
	case EStratumMenuPage::Controls:	return LOCTEXT("Controls", "Controls");
	case EStratumMenuPage::Sound:		return LOCTEXT("Sound", "Sound");
	case EStratumMenuPage::Comfort:		return LOCTEXT("Comfort", "Comfort");
	case EStratumMenuPage::About:		return LOCTEXT("About", "About");
	case EStratumMenuPage::Ending:		return LOCTEXT("EndingTitle", "Home again");
	default:							return LOCTEXT("General", "General");
	}
}

void FStratumMenuModel::MoveTab(int32 Direction)
{
	if (bLocked || IsWaiting() || Tabs.IsEmpty())
	{
		return;
	}
	const bool bStay = bOnTabs;
	ShowPage(Tabs[(Tabs.IndexOfByKey(Page) + Direction + Tabs.Num()) % Tabs.Num()]);
	bOnTabs = bStay;
}

FText FStratumMenuModel::GetHelp() const
{
	if (bLocked)
	{
		return FText::GetEmpty();
	}
	if (bOnTabs)
	{
		return Facts.bHands ? LOCTEXT("TabsHelpHands", "Left and right open the other pages.")
			: LOCTEXT("TabsHelp", "Left and right open the other pages. Page Up and Page Down, or LB and RB, do that from anywhere.");
	}
	const FStratumMenuEntry* Entry = GetSelectedEntry();
	return Entry ? Entry->GetHelp() : FText::GetEmpty();
}

// --- Lines -------------------------------------------------------------------

void FStratumMenuModel::Leave()
{
	if (Question.IsSet())
	{
		Answer(Question->Fallback);
		return;
	}
	if (IsListOpen())
	{
		CloseList();
		return;
	}
	if (!IsCareful())
	{
		Actions.Continue();
		return;
	}
	// The first action of the card
	Select(Entries.IndexOfByPredicate([](const FStratumMenuEntry& Entry) { return Entry.IsAction(); }));
	Accept();
}

void FStratumMenuModel::Select(int32 Index)
{
	if (!bLocked && !IsWaiting() && Entries.IsValidIndex(Index) && Entries[Index].IsSelectable() && (Index != Selected || bOnTabs))
	{
		Selected = Index;
		Confirming = INDEX_NONE;
		bOnTabs = false;
	}
}

void FStratumMenuModel::SelectColumn(bool bGamepad)
{
	const FStratumMenuEntry* Entry = GetSelectedEntry();
	if (!bLocked && !IsWaiting() && Entry && Entry->Kind == EStratumMenuKind::Keys)
	{
		bOnGamepad = bGamepad;
	}
}

void FStratumMenuModel::Move(int32 Direction)
{
	if (bLocked)
	{
		return;
	}
	if (Question.IsSet())
	{
		SelectAnswer(Question->Selected + Direction);
		return;
	}
	if (IsListOpen())
	{
		SelectValue(ListSelected + Direction);
		return;
	}

	// From the tabs into the page, at the end where the selection comes from.
	int32 Index = bOnTabs ? (Direction > 0 ? -1 : Entries.Num()) : Selected;
	do
	{
		Index += Direction;
	}
	while (Entries.IsValidIndex(Index) && !Entries[Index].IsSelectable());

	if (Entries.IsValidIndex(Index))
	{
		Select(Index);
	}
	else if (!Tabs.IsEmpty())
	{
		bOnTabs = true;
		Confirming = INDEX_NONE;
	}
	else
	{
		// Without tabs, the last line is above the first one.
		const auto IsSelectable = [](const FStratumMenuEntry& Entry) { return Entry.IsSelectable(); };
		Select(Direction > 0 ? Entries.IndexOfByPredicate(IsSelectable) : Entries.FindLastByPredicate(IsSelectable));
	}
}

void FStratumMenuModel::Change(int32 Direction, bool bHeld)
{
	if (bLocked)
	{
		return;
	}
	if (Question.IsSet())
	{
		SelectAnswer(Question->Selected + Direction);
		return;
	}
	if (IsListOpen())
	{
		return;
	}
	const FStratumMenuEntry* Entry = GetSelectedEntry();
	if (!Entry)
	{
		MoveTab(Direction);
	}
	else if (Entry->IsOption())
	{
		// Without an end to stop at, a held key would go round and round.
		if (!bHeld || !Entry->bWraps)
		{
			Step(Direction, Entry->bWraps, bHeld);
		}
	}
	else if (Entry->Kind == EStratumMenuKind::Keys)
	{
		bOnGamepad = Direction > 0;
	}
	else if (Direction > 0 && !IsCareful())
	{
		Accept();
	}
	else
	{
		Confirming = INDEX_NONE;
	}
}

void FStratumMenuModel::Accept()
{
	if (bLocked)
	{
		return;
	}
	if (Question.IsSet())
	{
		Answer(Question->Selected);
		return;
	}
	if (IsListOpen())
	{
		TakeValue(ListSelected);
		return;
	}
	const FStratumMenuEntry* Entry = GetSelectedEntry();
	if (!Entry)
	{
		Move(1);
	}
	else if (Entry->HasList())
	{
		if (!Entry->IsStuck())
		{
			EndDrag();
			ListLine = Selected;
			ListSelected = Entry->GetValueIndex();
			if (OnList)
			{
				OnList();
			}
		}
	}
	else if (Entry->Kind == EStratumMenuKind::Choice || Entry->Kind == EStratumMenuKind::Toggle)
	{
		Step(1, true);
	}
	else if (Entry->Kind == EStratumMenuKind::Keys)
	{
		const FName Mapping = IsOnGamepad() ? Entry->Gamepad : Entry->Keyboard;
		if (!Mapping.IsNone())
		{
			AskForKey(Mapping);
		}
	}
	else if (!Entry->IsAction() || Entry->IsDimmed())
	{
		return;
	}
	else if (!Entry->Confirm.IsEmpty() && Confirming != Selected)
	{
		Confirming = Selected;
	}
	else
	{
		Confirming = INDEX_NONE;
		// The action may close the menu and with it this model.
		const TFunction<void()> Run = Entry->Run;
		Run();
	}
}

bool FStratumMenuModel::SetValue(const FStratumMenuEntry& Entry, double Value) const
{
	if (FMath::IsNearlyEqual(Value, Entry.Get(), StratumMenuModel::Same))
	{
		return false;
	}
	Entry.Set(Value);
	return true;
}

int32 FStratumMenuModel::CountSteps(const FStratumMenuEntry& Entry, int32 Direction, bool bHeld)
{
	using namespace StratumMenuModel;
	const FIntPoint Now(Selected, Direction);
	if (!bHeld || Now != Holding || Time - HeldAt > HoldGap)
	{
		Holding = Now;
		HeldSince = HeldAt = Time;
		HeldRest = 0.0;
		return 1;
	}
	const double Faster = FMath::Clamp((Time - HeldSince - SlowTime) / FasterTime, 0.0, 1.0);
	const double Speed = (Entry.Max - Entry.Min) / Entry.KeyStep / CrossTime * Faster * Faster;
	HeldRest += FMath::Max(Speed * (Time - HeldAt), 1.0);
	HeldAt = Time;
	const int32 Steps = FMath::FloorToInt32(HeldRest);
	HeldRest -= Steps;
	return Steps;
}

void FStratumMenuModel::Step(int32 Direction, bool bWrap, bool bHeld)
{
	EndDrag();
	const FStratumMenuEntry& Entry = Entries[Selected];
	if (Entry.IsStuck())
	{
		return;
	}
	const double Old = Entry.Get();
	double New = Old;
	if (Entry.Kind == EStratumMenuKind::Slider)
	{
		// Dragging or the config file can leave it between two steps. Then the next step is the closest one in this direction.
		const double Steps = (Old - Entry.Min) / Entry.KeyStep;
		const double Count = CountSteps(Entry, Direction, bHeld);
		const double Next = Direction > 0 ? FMath::FloorToDouble(Steps + 0.001) + Count : FMath::CeilToDouble(Steps - 0.001) - Count;
		New = FMath::Clamp(Entry.Min + Next * Entry.KeyStep, Entry.Min, Entry.Max);
	}
	else
	{
		const int32 Index = Entry.GetValueIndex() + Direction;
		New = Entry.Values[bWrap ? (Index + Entry.Values.Num()) % Entry.Values.Num() : FMath::Clamp(Index, 0, Entry.Values.Num() - 1)];
	}
	if (SetValue(Entry, New) && Actions.Changed)
	{
		Actions.Changed(Entry);
	}
}

void FStratumMenuModel::Drag(int32 Index, double Part)
{
	if (bLocked || IsWaiting() || !Entries.IsValidIndex(Index) || Entries[Index].Kind != EStratumMenuKind::Slider || Entries[Index].IsStuck())
	{
		return;
	}
	const FStratumMenuEntry& Entry = Entries[Index];
	const double Value = Entry.Min + FMath::Clamp(Part, 0.0, 1.0) * (Entry.Max - Entry.Min);
	if (SetValue(Entry, FMath::Clamp(Entry.Min + FMath::GridSnap(Value - Entry.Min, Entry.DragStep), Entry.Min, Entry.Max)))
	{
		Dragged = Index;
	}
}

void FStratumMenuModel::EndDrag()
{
	if (Entries.IsValidIndex(Dragged) && Actions.Changed)
	{
		Actions.Changed(Entries[Dragged]);
	}
	Dragged = INDEX_NONE;
}

void FStratumMenuModel::SetDefaults()
{
	for (const FStratumMenuEntry& Entry : Entries)
	{
		if (Entry.IsOption() && Entry.Default.IsSet())
		{
			SetValue(Entry, Entry.Default.GetValue());
		}
	}
	if (Page == EStratumMenuPage::Controls && Facts.Keys.IsValid())
	{
		Facts.Keys->ResetAll();
		if (Actions.KeysChanged)
		{
			Actions.KeysChanged();
		}
	}
}

void FStratumMenuModel::Finish()
{
	EndDrag();
	CloseList();
	if (Question.IsSet())
	{
		Answer(Question->Fallback);
	}
}

// --- List --------------------------------------------------------------------

void FStratumMenuModel::SelectValue(int32 Index)
{
	if (IsListOpen() && Entries[ListLine].Values.IsValidIndex(Index))
	{
		ListSelected = Index;
	}
}

void FStratumMenuModel::TakeValue(int32 Index)
{
	if (!IsListOpen() || !Entries[ListLine].Values.IsValidIndex(Index))
	{
		return;
	}
	const FStratumMenuEntry& Entry = Entries[ListLine];
	CloseList();
	if (SetValue(Entry, Entry.Values[Index]) && Actions.Changed)
	{
		Actions.Changed(Entry);
	}
}

void FStratumMenuModel::CloseList()
{
	if (!IsListOpen())
	{
		return;
	}
	ListLine = INDEX_NONE;
	if (OnList)
	{
		OnList();
	}
}

// --- Questions ---------------------------------------------------------------

int32 FStratumMenuModel::GetSecondsLeft() const
{
	return Question.IsSet() && Question->Until > 0.0 ? FMath::Max(FMath::CeilToInt32(Question->Until - Time), 0) : 0;
}

void FStratumMenuModel::Ask(FStratumMenuQuestion&& NewQuestion, double Seconds)
{
	EndDrag();
	CloseList();
	Question = MoveTemp(NewQuestion);
	Question->OpenedAt = Time;
	Question->Until = Seconds > 0.0 ? Time + Seconds : 0.0;
	Confirming = INDEX_NONE;
	if (OnQuestion)
	{
		OnQuestion();
	}
}

void FStratumMenuModel::SelectAnswer(int32 Index)
{
	if (Question.IsSet() && Question->Answers.IsValidIndex(Index))
	{
		Question->Selected = Index;
	}
}

void FStratumMenuModel::Answer(int32 Index)
{
	if (!Question.IsSet() || !Question->Answers.IsValidIndex(Index))
	{
		return;
	}
	// The answer can ask the next question.
	const TFunction<void()> Run = Question->Answers[Index].Run;
	Question.Reset();
	if (Run)
	{
		Run();
	}
	if (OnQuestion)
	{
		OnQuestion();
	}
}

void FStratumMenuModel::AskRayTracing(bool bOn)
{
	FStratumMenuQuestion Restart;
	Restart.Title = LOCTEXT("RestartTitle", "Restart now?");
	Restart.Text = bOn ? LOCTEXT("RestartOnText", "Ray tracing needs a restart. The first start takes longer. You go on from the last light you reached.")
		: LOCTEXT("RestartOffText", "This needs a restart. You go on from the last light you reached.");
	Restart.Answers.Add({ LOCTEXT("NotNow", "Not now"), [] {} });
	Restart.Answers.Add({ LOCTEXT("Restart", "Restart"), [this]
	{
		// This may close the menu and with it this model.
		const TFunction<void()> Run = Actions.SwitchRayTracing;
		Run();
	} });
	Ask(MoveTemp(Restart));
}

void FStratumMenuModel::TryVideoMode()
{
	if (!Facts.Video.IsValid() || !Facts.Video->IsChanged())
	{
		return;
	}
	Facts.Video->Use();

	FStratumMenuQuestion Keep;
	Keep.Title = LOCTEXT("KeepTitle", "Keep this picture?");
	Keep.Text = LOCTEXT("KeepText", "Without an answer it goes back by itself.");
	Keep.Answers.Add({ LOCTEXT("GoBack", "Go back"), [this] { Facts.Video->GoBack(); } });
	Keep.Answers.Add({ LOCTEXT("Keep", "Keep"), [this]
	{
		Facts.Video->Keep();
		if (Actions.VideoKept)
		{
			Actions.VideoKept();
		}
	} });
	Ask(MoveTemp(Keep), StratumMenuModel::VideoTime);
}

void FStratumMenuModel::AskForKey(FName Mapping)
{
	FStratumMenuQuestion Press;
	Press.Title = FStratumKeyBindings::GetLabel(Mapping);
	Press.Text = FStratumKeyBindings::IsGamepad(Mapping) ? LOCTEXT("PressPad", "Press the new button on the gamepad. To cancel, press Esc or wait.") : LOCTEXT("PressKey", "Press the new key or mouse button. Esc cancels.");
	Press.Answers.Add({ LOCTEXT("Cancel", "Cancel"), nullptr });
	Press.KeyFor = Mapping;
	Ask(MoveTemp(Press), StratumMenuModel::KeyTime);
}

void FStratumMenuModel::TakeKey(const FKey& Key)
{
	if (!Question.IsSet() || Question->KeyFor.IsNone())
	{
		return;
	}
	if (Key == EKeys::Escape)
	{
		bKeyTaken = true;
		Answer(Question->Fallback);
		return;
	}
	if (!Facts.Keys.IsValid() || Time - Question->OpenedAt < StratumMenuModel::KeyDelay)
	{
		return;
	}
	const FName Mapping = Question->KeyFor;
	if (Key.IsGamepadKey() != FStratumKeyBindings::IsGamepad(Mapping))
	{
		// The other device. That was not meant, or a stick is not quite in the middle.
		return;
	}
	if (!FStratumKeyBindings::CanUse(Key, Mapping))
	{
		Question->Text = FText::Format(LOCTEXT("CantUse", "{0} can't be used for this. Press another one."), FStratumKeyBindings::GetKeyText(Key));
		if (OnQuestion)
		{
			OnQuestion();
		}
		return;
	}

	bKeyTaken = true;
	const FName Other = Facts.Keys->FindOther(Key, Mapping);
	if (!Other.IsNone())
	{
		OfferSwap(Mapping, Other, Key);
		return;
	}
	Facts.Keys->SetKey(Mapping, Key);
	Answer(Question->Fallback);
	if (Actions.KeysChanged)
	{
		Actions.KeysChanged();
	}
}

void FStratumMenuModel::OfferSwap(FName Mapping, FName Other, const FKey& Key)
{
	const FKey Mine = Facts.Keys->GetKey(Mapping);
	FStratumMenuQuestion Swap;
	Swap.Title = LOCTEXT("SwapTitle", "This key is already in use");
	Swap.Answers.Add({ LOCTEXT("Cancel", "Cancel"), nullptr });
	if (FStratumKeyBindings::CanUse(Mine, Other))
	{
		Swap.Text = FText::Format(LOCTEXT("SwapText", "{0} is the key for \"{1}\". Swap them? Then \"{1}\" is on {2}."),
			FStratumKeyBindings::GetKeyText(Key), FStratumKeyBindings::GetLabel(Other), FStratumKeyBindings::GetKeyText(Mine));
		Swap.Answers.Add({ LOCTEXT("Swap", "Swap"), [this, Mapping, Other]
		{
			Facts.Keys->Swap(Mapping, Other);
			if (Actions.KeysChanged)
			{
				Actions.KeysChanged();
			}
		} });
	}
	else
	{
		// Nobody may lose the menu.
		Swap.Text = FText::Format(LOCTEXT("NoSwapText", "{0} is the key for \"{1}\", which can't use {2} instead."),
			FStratumKeyBindings::GetKeyText(Key), FStratumKeyBindings::GetLabel(Other), FStratumKeyBindings::GetKeyText(Mine));
	}
	Ask(MoveTemp(Swap));
}

#undef LOCTEXT_NAMESPACE
