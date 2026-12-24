#include "UI/StratumMenuModel.h"

#include "Core/StratumUserSettings.h"
#include "World/StratumSound.h"

#define LOCTEXT_NAMESPACE "StratumMenu"

namespace StratumMenuSettings
{
	template <typename T>
	TFunction<double()> Read(T UStratumUserSettings::* Field)
	{
		return [Field] { return static_cast<double>(UStratumUserSettings::Get()->*Field); };
	}

	/** Shows that 0 is the middle. */
	static FText Signed(double Value)
	{
		FNumberFormattingOptions Options;
		Options.AlwaysSign = Value != 0.0;
		return FText::AsNumber(FMath::RoundToInt32(Value), &Options);
	}

	template <typename T>
	TFunction<void(double)> Write(T UStratumUserSettings::* Field)
	{
		return [Field](double Value) { UStratumUserSettings::Get()->*Field = static_cast<T>(Value); };
	}
}

FStratumMenuEntry& FStratumMenuModel::AddOption(const FText& Label, TFunction<double()> Get, TFunction<void(double)> Set, TArray<double> Values, TFunction<FText(double)> Format)
{
	FStratumMenuEntry& Entry = Entries.AddDefaulted_GetRef();
	Entry.Label = Label;
	Entry.Get = MoveTemp(Get);
	Entry.Set = MoveTemp(Set);
	Entry.Values = MoveTemp(Values);
	Entry.Format = MoveTemp(Format);
	return Entry;
}

void FStratumMenuModel::AddHeading(const FText& Label)
{
	Entries.AddDefaulted_GetRef().Label = Label;
}

FStratumMenuEntry& FStratumMenuModel::AddAction(const FText& Label, TFunction<void()> Run)
{
	FStratumMenuEntry& Entry = Entries.AddDefaulted_GetRef();
	Entry.Label = Label;
	Entry.Run = MoveTemp(Run);
	return Entry;
}

void FStratumMenuModel::AddFact(const FText& Label, const FText& Fact)
{
	FStratumMenuEntry& Entry = Entries.AddDefaulted_GetRef();
	Entry.Label = Label;
	Entry.Fact = Fact;
}

void FStratumMenuModel::AddNote(const FText& Text)
{
	FStratumMenuEntry& Entry = Entries.AddDefaulted_GetRef();
	Entry.Label = Text;
	Entry.bNote = true;
}

FStratumMenuModel::FStratumMenuModel(FStratumMenuActions InActions, EStratumMenuPage InPage, const FStratumMenuFacts& InFacts)
	: Actions(MoveTemp(InActions))
	, Facts(InFacts)
{
	ShowPage(InPage);
}

void FStratumMenuModel::ShowPage(EStratumMenuPage NewPage)
{
	Page = NewPage;
	Entries.Reset();
	Confirming = INDEX_NONE;
	switch (Page)
	{
	case EStratumMenuPage::Controls:	AddControls(); break;
	case EStratumMenuPage::Ending:		AddEnding(); break;
	default:							AddSettings(); break;
	}
	Selected = FMath::Max(Entries.IndexOfByPredicate([](const FStratumMenuEntry& Entry) { return !Entry.IsHeading(); }), 0);
	if (OnPage)
	{
		OnPage();
	}
}

FText FStratumMenuModel::GetTitle() const
{
	switch (Page)
	{
	case EStratumMenuPage::Controls:	return LOCTEXT("ControlsTitle", "Controls");
	case EStratumMenuPage::Ending:		return LOCTEXT("EndingTitle", "End of the demo");
	default:							return LOCTEXT("Title", "Settings");
	}
}

void FStratumMenuModel::AddEnding()
{
	if (!Facts.Note.IsEmpty())
	{
		AddNote(Facts.Note);
	}
	AddNote(LOCTEXT("EndingMore", "The way on is not built yet. Thank you for playing."));
	const int32 Seconds = FMath::RoundToInt32(Facts.PlayTime);
	AddHeading(LOCTEXT("EndingFacts", "This time"));
	AddFact(LOCTEXT("PlayTime", "Time"), FText::FromString(FString::Printf(TEXT("%d:%02d"), Seconds / 60, Seconds % 60)));
	AddFact(LOCTEXT("Falls", "Falls"), FText::AsNumber(Facts.Falls));
	AddHeading(FText::GetEmpty());
	AddAction(LOCTEXT("KeepExploring", "Keep exploring"), Actions.Continue).Confirm = LOCTEXT("KeepExploringConfirm", "Back to the game? Press again");
	AddAction(LOCTEXT("StartOver", "Start over"), Actions.StartOver).Confirm = LOCTEXT("StartOverConfirm", "Lose all progress? Press again");
	AddAction(LOCTEXT("Quit", "Quit"), Actions.Quit).Confirm = LOCTEXT("QuitConfirm", "Leave the game? Press again");
}

void FStratumMenuModel::AddControls()
{
	// Has to match Tools/Editor/create_input.py. The names fit Quest-style controllers and the Steam Frame:
	// there B, X and Y all do the same, and the menu button is called View.
	AddAction(LOCTEXT("Back", "Back"), [this] { ShowPage(EStratumMenuPage::Settings); });
	if (Facts.bHands)
	{
		AddHeading(LOCTEXT("LeftHand", "Left controller"));
		AddFact(LOCTEXT("Walk", "Walk, or aim a teleport"), LOCTEXT("Stick", "Stick"));
		AddFact(LOCTEXT("SprintHands", "Sprint"), LOCTEXT("StickPress", "Press the stick"));
		AddFact(LOCTEXT("MenuHands", "This menu"), LOCTEXT("ButtonMenu", "Menu or View"));
		AddHeading(LOCTEXT("RightHand", "Right controller"));
		AddFact(LOCTEXT("TurnHands", "Turn"), LOCTEXT("Stick", "Stick"));
		AddFact(LOCTEXT("JumpHands", "Jump, let go of a ladder"), LOCTEXT("ButtonA", "A"));
		AddFact(LOCTEXT("LampHands", "Lamp, once found"), LOCTEXT("ButtonB", "B"));
		AddHeading(LOCTEXT("BothHands", "Both"));
		AddFact(LOCTEXT("UseHands", "Use, take, pull"), LOCTEXT("Trigger", "Trigger or grip"));
		AddFact(LOCTEXT("PassLamp", "Lamp to the other hand"), LOCTEXT("PassLampHow", "Take it over"));
		AddFact(LOCTEXT("ClimbHands", "Climb"), LOCTEXT("Rungs", "Grab the rungs"));
		return;
	}
	AddHeading(LOCTEXT("KeysAndPad", "Keyboard and mouse  |  gamepad"));
	AddFact(LOCTEXT("WalkKeys", "Walk"), LOCTEXT("WalkKeysAre", "W A S D  |  left stick"));
	AddFact(LOCTEXT("LookKeys", "Look"), LOCTEXT("LookKeysAre", "Mouse  |  right stick"));
	AddFact(LOCTEXT("SprintKeys", "Sprint, hold or tap"), LOCTEXT("SprintKeysAre", "Left Shift  |  press left stick"));
	AddFact(LOCTEXT("JumpKeys", "Jump, let go of a ladder"), LOCTEXT("JumpKeysAre", "Space  |  B"));
	AddFact(LOCTEXT("UseKeys", "Use, take"), LOCTEXT("UseKeysAre", "E or left mouse button  |  A"));
	AddFact(LOCTEXT("LampKeys", "Lamp, once found"), LOCTEXT("LampKeysAre", "F  |  Y"));
	AddFact(LOCTEXT("ClimbKeys", "Climb"), LOCTEXT("ClimbKeysAre", "Walk against a ladder"));
	AddFact(LOCTEXT("MenuKeys", "This menu"), LOCTEXT("MenuKeysAre", "Tab or Esc  |  Menu"));
}

void FStratumMenuModel::AddSettings()
{
	using namespace StratumMenuSettings;
	const auto OnOff = [](double Value) { return Value > 0.0 ? LOCTEXT("On", "On") : LOCTEXT("Off", "Off"); };
	const auto Degrees = [](double Value) { return FText::Format(LOCTEXT("Degrees", "{0}\u00B0"), FText::AsNumber(FMath::RoundToInt32(Value))); };

	AddAction(LOCTEXT("Continue", "Continue"), Actions.Continue);
	AddAction(LOCTEXT("Controls", "Controls"), [this] { ShowPage(EStratumMenuPage::Controls); });

	AddHeading(LOCTEXT("Comfort", "Comfort (VR)"));
	AddOption(LOCTEXT("Movement", "Movement"), Read(&UStratumUserSettings::bTeleportMovement), Write(&UStratumUserSettings::bTeleportMovement), { 0.0, 1.0 },
		[](double Value) { return Value > 0.0 ? LOCTEXT("Teleport", "Teleport") : LOCTEXT("Smooth", "Smooth"); }).bWraps = true;
	AddOption(LOCTEXT("Turning", "Turning"), Read(&UStratumUserSettings::bSnapTurn), Write(&UStratumUserSettings::bSnapTurn), { 1.0, 0.0 },
		[](double Value) { return Value > 0.0 ? LOCTEXT("Steps", "In steps") : LOCTEXT("Smooth", "Smooth"); }).bWraps = true;
	AddOption(LOCTEXT("SnapAngle", "Step size"), Read(&UStratumUserSettings::SnapTurnDegrees), Write(&UStratumUserSettings::SnapTurnDegrees), { 15.0, 30.0, 45.0, 60.0, 90.0 }, Degrees)
		.IsIdle = [] { return !UStratumUserSettings::Get()->bSnapTurn; };
	AddOption(LOCTEXT("TurnSpeed", "Turning speed"), Read(&UStratumUserSettings::SmoothTurnDegreesPerSecond), Write(&UStratumUserSettings::SmoothTurnDegreesPerSecond), { 45.0, 60.0, 90.0, 120.0, 150.0, 180.0 },
		[](double Value) { return FText::Format(LOCTEXT("DegreesPerSecond", "{0}\u00B0/s"), FText::AsNumber(FMath::RoundToInt32(Value))); })
		.IsIdle = [] { return UStratumUserSettings::Get()->bSnapTurn; };
	AddOption(LOCTEXT("Vignette", "Vignette (dark edges)"), Read(&UStratumUserSettings::Vignette), Write(&UStratumUserSettings::Vignette),
		{ static_cast<double>(EStratumVignette::Off), static_cast<double>(EStratumVignette::WhileMoving), static_cast<double>(EStratumVignette::Always) },
		[](double Value)
		{
			switch (static_cast<EStratumVignette>(Value))
			{
			case EStratumVignette::WhileMoving:	return LOCTEXT("WhileMoving", "While moving");
			case EStratumVignette::Always:		return LOCTEXT("Always", "Always");
			default:							return LOCTEXT("Off", "Off");
			}
		}).bWraps = true;
	AddOption(LOCTEXT("Height", "Height, for sitting"), Read(&UStratumUserSettings::HeightOffset), Write(&UStratumUserSettings::HeightOffset),
		{ -60.0, -50.0, -40.0, -30.0, -20.0, -10.0, 0.0, 10.0, 20.0, 30.0, 40.0, 50.0, 60.0 },
		[](double Value) { return FText::Format(LOCTEXT("Centimeters", "{0} cm"), Signed(Value)); });
	AddOption(LOCTEXT("LampHand", "Lamp in"), Read(&UStratumUserSettings::bLampInLeftHand), Write(&UStratumUserSettings::bLampInLeftHand), { 0.0, 1.0 },
		[](double Value) { return Value > 0.0 ? LOCTEXT("LampLeft", "Left hand") : LOCTEXT("LampRight", "Right hand"); }).bWraps = true;
	AddOption(LOCTEXT("LampAngle", "Lamp angle"), Read(&UStratumUserSettings::LampAngle), Write(&UStratumUserSettings::LampAngle),
		{ -40.0, -30.0, -20.0, -10.0, 0.0, 10.0, 20.0, 30.0, 40.0 },
		[](double Value) { return FText::Format(LOCTEXT("Degrees", "{0}\u00B0"), Signed(Value)); });
	AddOption(LOCTEXT("Body", "Visible body"), Read(&UStratumUserSettings::bBodyInVR), Write(&UStratumUserSettings::bBodyInVR), { 0.0, 1.0 }, OnOff).bWraps = true;

	AddHeading(LOCTEXT("Flat", "Flat screen"));
	AddOption(LOCTEXT("LookSensitivity", "Look sensitivity"), Read(&UStratumUserSettings::LookSensitivity), Write(&UStratumUserSettings::LookSensitivity), { 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0 },
		[](double Value) { return FText::AsPercent(Value); });
	AddOption(LOCTEXT("InvertLook", "Invert up and down"), Read(&UStratumUserSettings::bInvertLook), Write(&UStratumUserSettings::bInvertLook), { 0.0, 1.0 }, OnOff).bWraps = true;

	AddOption(LOCTEXT("Edges", "Edge smoothing"), Read(&UStratumUserSettings::FlatEdgeSamples), Write(&UStratumUserSettings::FlatEdgeSamples), { 2.0, 4.0, 8.0 },
		[](double Value) { return FText::Format(LOCTEXT("Samples", "{0}x"), FText::AsNumber(FMath::RoundToInt32(Value))); });

	AddHeading(LOCTEXT("Sound", "Sound"));
	AddOption(LOCTEXT("Volume", "Volume"), Read(&UStratumUserSettings::MasterVolume),
		[](double Value)
		{
			const float Loudness = static_cast<float>(Value);
			UStratumUserSettings::Get()->MasterVolume = Loudness;
			Stratum::SetMasterVolume(Loudness);
		},
		{ 0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0 }, [](double Value) { return FText::AsPercent(Value); });

	AddHeading(LOCTEXT("Game", "Game"));
	AddAction(LOCTEXT("StartOver", "Start over"), Actions.StartOver).Confirm = LOCTEXT("StartOverConfirm", "Lose all progress? Press again");
	AddAction(LOCTEXT("Quit", "Quit"), Actions.Quit).Confirm = LOCTEXT("QuitConfirm", "Leave the game? Press again");
}

void FStratumMenuModel::Leave()
{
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
	if (!bLocked && Entries.IsValidIndex(Index) && !Entries[Index].IsHeading() && Index != Selected)
	{
		Selected = Index;
		Confirming = INDEX_NONE;
	}
}

void FStratumMenuModel::Move(int32 Direction)
{
	int32 Index = Selected;
	do
	{
		Index = (Index + Direction + Entries.Num()) % Entries.Num();
	}
	while (Entries[Index].IsHeading() && Index != Selected);
	Select(Index);
}

void FStratumMenuModel::Change(int32 Direction)
{
	if (bLocked)
	{
		return;
	}
	if (Entries[Selected].IsOption())
	{
		Step(Direction, Entries[Selected].bWraps);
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
	const FStratumMenuEntry& Entry = Entries[Selected];
	if (Entry.IsOption())
	{
		Step(1, true);
	}
	else if (!Entry.Confirm.IsEmpty() && Confirming != Selected)
	{
		Confirming = Selected;
	}
	else
	{
		Confirming = INDEX_NONE;
		// The action may close the menu and with it this model.
		const TFunction<void()> Run = Entry.Run;
		Run();
	}
}

void FStratumMenuModel::Step(int32 Direction, bool bWrap)
{
	const FStratumMenuEntry& Entry = Entries[Selected];

	// The config file can hold any number, so start at the closest one.
	const double Old = Entry.Get();
	int32 Index = 0;
	for (int32 i = 1; i < Entry.Values.Num(); ++i)
	{
		if (FMath::Abs(Entry.Values[i] - Old) < FMath::Abs(Entry.Values[Index] - Old))
		{
			Index = i;
		}
	}
	Index += Direction;
	Index = bWrap ? (Index + Entry.Values.Num()) % Entry.Values.Num() : FMath::Clamp(Index, 0, Entry.Values.Num() - 1);

	if (!FMath::IsNearlyEqual(Entry.Values[Index], Old, 0.001))
	{
		Entry.Set(Entry.Values[Index]);
		if (Actions.Changed)
		{
			Actions.Changed(Entry);
		}
	}
}

#undef LOCTEXT_NAMESPACE
