#include "UI/StratumMenuModel.h"

#include "Core/StratumUserSettings.h"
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
	/** The speed of the game is counted over this time, or nobody could read it. */
	constexpr double SpeedTime = 0.5;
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
	, Device(InFacts.bHands ? EStratumMenuDevice::Hands : EStratumMenuDevice::Keyboard)
{
	if (Facts.bBenchmark)
	{
		if (!Facts.bHands)
		{
			Tabs.Add(EStratumMenuPage::Display);
		}
		Tabs.Add(EStratumMenuPage::Graphics);
	}
	else if (InPage != EStratumMenuPage::Ending)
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
	CountedWork += Facts.WorkTime ? Facts.WorkTime() : 0.0;
	if (++CountedFrames > 1 && Time - CountedSince >= StratumMenuModel::SpeedTime)
	{
		// The first count begins when the menu opens, which takes a moment itself.
		const double Frame = (Time - CountedSince) * 1000.0 / CountedFrames;
		if (CountedSince > 0.0)
		{
			FNumberFormattingOptions Options;
			Options.MinimumFractionalDigits = Options.MaximumFractionalDigits = 1;
			ShortestFrame = ShortestFrame > 0.0 ? FMath::Min(ShortestFrame, Frame) : Frame;
			SpeedText = Facts.bHands ? FText::Format(LOCTEXT("SpeedHands", "{0} of {1} ms"), FText::AsNumber(CountedWork / CountedFrames, &Options), FText::AsNumber(ShortestFrame, &Options))
				: FText::Format(LOCTEXT("SpeedScreen", "{0} fps, {1} ms"), FMath::RoundToInt32(1000.0 / Frame), FText::AsNumber(Frame, &Options));
		}
		CountedSince = Time;
		CountedFrames = 0;
		CountedWork = 0.0;
	}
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
	case EStratumMenuPage::Brightness:	return LOCTEXT("SetBrightness", "Set the brightness");
	case EStratumMenuPage::Benchmark:	return LOCTEXT("Benchmark", "Benchmark");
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
	ShowPage(Tabs[(Tabs.IndexOfByKey(GetTab()) + Direction + Tabs.Num()) % Tabs.Num()]);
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
		return LOCTEXT("TabsHelp", "Left and right open the other pages.");
	}
	const FStratumMenuEntry* Entry = GetSelectedEntry();
	return Entry ? Entry->GetHelp() : FText::GetEmpty();
}

void FStratumMenuModel::SetDevice(EStratumMenuDevice NewDevice)
{
	if (!Facts.bHands)
	{
		Device = NewDevice;
	}
}

TArray<FStratumMenuHint> FStratumMenuModel::GetHints() const
{
	const auto Pick = [this](const FText& Keyboard, const FText& Gamepad, const FText& Hands)
	{
		return Device == EStratumMenuDevice::Keyboard ? Keyboard : Device == EStratumMenuDevice::Gamepad ? Gamepad : Hands;
	};
	const FText Choose = Pick(LOCTEXT("ChooseKeys", "Enter"), LOCTEXT("ButtonA", "A"), LOCTEXT("ChooseHands", "Trigger"));
	const FText Reset = Pick(LOCTEXT("ResetKeys", "Backspace"), LOCTEXT("ButtonX", "X"), LOCTEXT("ButtonA", "A"));
	const FText Back = Pick(LOCTEXT("BackKeys", "Esc"), LOCTEXT("ButtonB", "B"), LOCTEXT("ButtonB", "B"));

	TArray<FStratumMenuHint> Hints;
	if (bLocked)
	{
		return Hints;
	}
	if (Question.IsSet() && !Question->KeyFor.IsNone())
	{
		// Any other button would be the new one
		Hints.Add({ LOCTEXT("BackKeys", "Esc"), LOCTEXT("HintCancel", "Cancel") });
		return Hints;
	}
	if (IsWaiting())
	{
		Hints.Add({ Choose, LOCTEXT("HintChoose", "Choose") });
		Hints.Add({ Back, LOCTEXT("HintCancel", "Cancel") });
		return Hints;
	}
	const FStratumMenuEntry* Entry = GetSelectedEntry();
	if (Entry && !Entry->IsStuck() && Entry->Kind != EStratumMenuKind::Slider && !(Entry->IsAction() && Entry->IsDimmed()))
	{
		Hints.Add({ Choose, LOCTEXT("HintChoose", "Choose") });
	}
	if (Entry && (Entry->Kind == EStratumMenuKind::Keys ? IsKeyChanged(GetSelectedMapping()) : Entry->IsChanged()))
	{
		Hints.Add({ Reset, LOCTEXT("HintDefault", "Default") });
	}
	Hints.Add({ Back, IsInside() ? LOCTEXT("HintUp", "Back") : LOCTEXT("HintBack", "Back to the game") });
	return Hints;
}

TArray<FText> FStratumMenuModel::GetPageKeys() const
{
	if (bLocked || IsWaiting() || Tabs.IsEmpty() || Device == EStratumMenuDevice::Hands)
	{
		return {};
	}
	if (Device == EStratumMenuDevice::Gamepad)
	{
		return { LOCTEXT("PadLB", "LB"), LOCTEXT("PadRB", "RB") };
	}
	return { LOCTEXT("PreviousPageKey", "PgUp"), LOCTEXT("NextPageKey", "PgDn") };
}

bool FStratumMenuModel::IsKeyChanged(FName Mapping) const
{
	return !Mapping.IsNone() && Facts.Keys.IsValid() && Facts.Keys->GetKey(Mapping) != Facts.Keys->GetDefaultKey(Mapping);
}

FName FStratumMenuModel::GetSelectedMapping() const
{
	const FStratumMenuEntry* Entry = GetSelectedEntry();
	return Entry ? (IsOnGamepad() ? Entry->Gamepad : Entry->Keyboard) : FName();
}

bool FStratumMenuModel::IsChanged(int32 Index) const
{
	if (!Entries.IsValidIndex(Index))
	{
		return false;
	}
	const FStratumMenuEntry& Entry = Entries[Index];
	return Entry.Kind == EStratumMenuKind::Keys ? IsKeyChanged(Entry.Keyboard) || IsKeyChanged(Entry.Gamepad) : Entry.IsChanged();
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
	if (IsInside())
	{
		const FText From = GetPageName(Page);
		ShowPage(GetTab());
		Select(Entries.IndexOfByPredicate([&From](const FStratumMenuEntry& Entry) { return Entry.Label.EqualTo(From); }));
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

int32 FStratumMenuModel::CountSteps(const FStratumMenuEntry& Entry, int32 Direction, double StepSize, bool bHeld)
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
	const double Speed = (Entry.Max - Entry.Min) / StepSize / CrossTime * Faster * Faster;
	HeldRest += FMath::Max(Speed * (Time - HeldAt), 1.0);
	HeldAt = Time;
	const int32 Steps = FMath::FloorToInt32(HeldRest);
	HeldRest -= Steps;
	return Steps;
}

void FStratumMenuModel::Step(int32 Direction, bool bWrap, bool bHeld)
{
	const FStratumMenuEntry& Entry = Entries[Selected];
	if (Entry.Kind == EStratumMenuKind::Slider)
	{
		Slide(Direction, Entry.KeyStep, bHeld);
		return;
	}
	const int32 Index = Entry.GetValueIndex() + Direction;
	Take(Entry.Values[bWrap ? (Index + Entry.Values.Num()) % Entry.Values.Num() : FMath::Clamp(Index, 0, Entry.Values.Num() - 1)]);
}

void FStratumMenuModel::Slide(int32 Direction, double StepSize, bool bHeld)
{
	// Dragging or the config file can leave it between two steps. Then the next step is the closest one in this direction.
	const FStratumMenuEntry& Entry = Entries[Selected];
	const double Steps = (Entry.Get() - Entry.Min) / StepSize;
	const double Count = CountSteps(Entry, Direction, StepSize, bHeld);
	const double Next = Direction > 0 ? FMath::FloorToDouble(Steps + 0.001) + Count : FMath::CeilToDouble(Steps - 0.001) - Count;
	Take(FMath::Clamp(Entry.Min + Next * StepSize, Entry.Min, Entry.Max));
}

void FStratumMenuModel::Take(double Value)
{
	EndDrag();
	const FStratumMenuEntry& Entry = Entries[Selected];
	if (!Entry.IsStuck() && SetValue(Entry, Value) && Actions.Changed)
	{
		Actions.Changed(Entry);
	}
}

void FStratumMenuModel::Nudge(int32 Index, int32 Direction, bool bHeld)
{
	if (!bLocked && !IsWaiting() && Entries.IsValidIndex(Index) && Entries[Index].Kind == EStratumMenuKind::Slider)
	{
		Select(Index);
		Slide(Direction, Entries[Index].DragStep, bHeld);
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

void FStratumMenuModel::SetLineDefault()
{
	const FStratumMenuEntry* Entry = GetSelectedEntry();
	if (bLocked || IsWaiting() || !Entry)
	{
		return;
	}
	if (Entry->Kind == EStratumMenuKind::Keys)
	{
		const FName Mapping = GetSelectedMapping();
		if (!IsKeyChanged(Mapping))
		{
			return;
		}
		const FKey Key = Facts.Keys->GetDefaultKey(Mapping);
		const FName Other = Facts.Keys->FindOther(Key, Mapping);
		if (!Other.IsNone())
		{
			OfferSwap(Mapping, Other, Key);
			return;
		}
		Facts.Keys->SetKey(Mapping, Key);
		if (Actions.KeysChanged)
		{
			Actions.KeysChanged();
		}
	}
	else if (Entry->IsChanged())
	{
		EndDrag();
		if (SetValue(*Entry, Entry->Default.GetValue()) && Actions.Changed)
		{
			Actions.Changed(*Entry);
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

FText FStratumMenuModel::GetTimeText(double Seconds)
{
	const int32 Minutes = FMath::Max(FMath::RoundToInt32(Seconds / 60.0), 1);
	return Minutes < 60 ? FText::Format(LOCTEXT("Minutes", "{0} min"), Minutes)
		: FText::Format(LOCTEXT("Hours", "{0} h {1} min"), Minutes / 60, Minutes % 60);
}

void FStratumMenuModel::AskHowToMove()
{
	FStratumMenuQuestion How;
	How.Title = LOCTEXT("HowToMoveTitle", "How do you want to move?");
	How.Text = LOCTEXT("HowToMoveText", "Calm: you teleport and turn in steps, with dark edges. Easiest on the stomach.\nNormal: you walk with the left stick and turn in steps.\nFree: you walk and turn smoothly.\n\nYou can change it at any time under Comfort in the menu. Menu or View on the left controller opens it.");
	const auto Offer = [this, &How](const FText& Label, EStratumMoveStyle Style)
	{
		How.Answers.Add({ Label, [this, Style]
		{
			UStratumUserSettings::Get()->SetMoveStyle(Style);
			// Reported like any other setting, so it is saved.
			const FStratumMenuEntry* Entry = Entries.FindByPredicate([](const FStratumMenuEntry& Line) { return Line.Name == TEXT("MoveStyle"); });
			if (Entry && Actions.Changed)
			{
				Actions.Changed(*Entry);
			}
			const TFunction<void()> Run = Actions.Continue;
			Run();
		} });
	};
	Offer(LOCTEXT("MoveCalm", "Calm"), EStratumMoveStyle::Calm);
	Offer(LOCTEXT("MoveNormal", "Normal"), EStratumMoveStyle::Normal);
	Offer(LOCTEXT("MoveFree", "Free"), EStratumMoveStyle::Free);
	How.Selected = How.Fallback = 1;
	Ask(MoveTemp(How));
}

void FStratumMenuModel::AskStartOver()
{
	FStratumMenuQuestion Over;
	Over.Title = LOCTEXT("StartOverTitle", "Start over?");
	Over.Text = !Facts.bHasLight ? LOCTEXT("StartOverTextNothing", "You begin again at the first corridor. You have not reached a light yet, so there is nothing to keep.")
		: Facts.bHasEarlierGame ? FText::Format(LOCTEXT("StartOverTextTwice", "You begin again at the first corridor, and everything is closed again. This game is kept, and the menu can bring it back.\n\nThe one from before ({0}) is lost then. Only one can be kept."), GetTimeText(Facts.EarlierPlayTime))
		: LOCTEXT("StartOverText", "You begin again at the first corridor, and everything is closed again. This game is kept, and the menu can bring it back.");
	Over.Answers.Add({ LOCTEXT("NotNow", "Not now"), [] {} });
	Over.Answers.Add({ LOCTEXT("StartOver", "Start over"), [this]
	{
		// This may close the menu and with it this model.
		const TFunction<void()> Run = Actions.StartOver;
		Run();
	} });
	Ask(MoveTemp(Over));
}

void FStratumMenuModel::AskBringBack()
{
	FStratumMenuQuestion Back;
	Back.Title = LOCTEXT("BringBackTitle", "Bring it back?");
	Back.Text = FText::Format(LOCTEXT("BringBackText", "You go on in the game from before, {0} long, from the last light you reached there. The game you play now is kept instead, and can be brought back the same way."), GetTimeText(Facts.EarlierPlayTime));
	Back.Answers.Add({ LOCTEXT("NotNow", "Not now"), [] {} });
	Back.Answers.Add({ LOCTEXT("BringBackYes", "Bring it back"), [this]
	{
		const TFunction<void()> Run = Actions.BringBack;
		Run();
	} });
	Ask(MoveTemp(Back));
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
