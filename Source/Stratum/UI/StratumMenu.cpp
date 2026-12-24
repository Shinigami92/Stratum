#include "UI/StratumMenu.h"

#include "Core/StratumProgress.h"
#include "Core/StratumSettings.h"
#include "Core/StratumUserSettings.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "EnhancedPlayerInput.h"
#include "GameFramework/PlayerController.h"
#include "InputActionValue.h"
#include "InputCoreTypes.h"
#include "InputKeyEventArgs.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Player/StratumCharacterBase.h"
#include "Player/StratumInputSet.h"
#include "Stratum.h"
#include "UI/SStratumMenu.h"
#include "UI/StratumMenuModel.h"
#include "UI/StratumMenuSurface.h"
#include "UnrealClient.h"
#include "World/StratumSound.h"

namespace StratumMenuInput
{
	constexpr double StickPush = 0.6;
	constexpr double StickRelease = 0.3;
	constexpr double FirstRepeat = 0.45;
	constexpr double NextRepeat = 0.15;
	/** Whoever still holds something after this time does it on purpose. */
	constexpr double ReleaseTime = 1.0;
	/** The card at the end ignores everything for this long. */
	constexpr double CardWaitTime = 3.0;
}

bool UStratumMenu::ShouldCreateSubsystem(UObject* Outer) const
{
	FString Bench;
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && !FParse::Value(FCommandLine::Get(), TEXT("StratumBench="), Bench) && Super::ShouldCreateSubsystem(Outer);
}

void UStratumMenu::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	Stratum::SetMasterVolume(UStratumUserSettings::Get()->MasterVolume);
	bTesting = FParse::Param(FCommandLine::Get(), TEXT("StratumMenuTest"));
}

void UStratumMenu::OnWorldEndPlay(UWorld& InWorld)
{
	// The mouse belongs to the window and not to the world, so it has to be given back even now.
	Close();
	GiveInputBack();
	Super::OnWorldEndPlay(InWorld);
}

void UStratumMenu::Tick(float DeltaTime)
{
	FindPlayer();
	if (!Player.IsValid() || !Controller.IsValid())
	{
		Close();
		GiveInputBack();
		return;
	}

	if (bToggle)
	{
		bToggle = false;
		if (!IsOpen())
		{
			Open(EStratumMenuPage::Settings);
		}
		else if (!IsTooEarly())
		{
			Close();
		}
	}

	if ((State == EState::Opening || bGiveBack) && (IsInputReleased() || GetWorld()->GetRealTimeSeconds() - SwitchedAt > StratumMenuInput::ReleaseTime))
	{
		bGiveBack ? GiveInputBack() : TakeInput();
	}
	if (IsOpen() && Model->IsLocked() && !IsTooEarly() && !IsRepeating())
	{
		Model->SetLocked(false);
	}
	if (IsOpen())
	{
		UpdateStick();
		if (!Surface->Tick(*Controller) || Player->IsRecovering() || After != EAfter::Nothing)
		{
			Close();
		}
	}
	Stick = FVector2D::ZeroVector;

	if (bTesting)
	{
		TickTest(DeltaTime);
	}

	if (After != EAfter::Nothing && !IsOpen())
	{
		const EAfter What = After;
		After = EAfter::Nothing;
		if (What == EAfter::StartOver)
		{
			if (UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>())
			{
				Progress->StartOver();
			}
		}
		else
		{
			UKismetSystemLibrary::QuitGame(this, Controller.Get(), EQuitPreference::Quit, false);
		}
	}
}

void UStratumMenu::FindPlayer()
{
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AStratumCharacterBase* Body = PC && PC->IsLocalController() ? Cast<AStratumCharacterBase>(PC->GetPawn()) : nullptr;
	if (Body == Player.Get() && PC == Controller.Get())
	{
		return;
	}

	Close();
	GiveInputBack();
	if (Player.IsValid())
	{
		Player->OnMenu.Remove(MenuHandle);
	}
	if (EscapeInput)
	{
		if (Controller.IsValid())
		{
			Controller->PopInputComponent(EscapeInput);
		}
		EscapeInput->DestroyComponent();
		EscapeInput = nullptr;
	}

	Player = Body;
	Controller = PC;
	if (Body)
	{
		MenuHandle = Body->OnMenu.AddUObject(this, &UStratumMenu::OnMenuKey);
		EscapeInput = NewObject<UInputComponent>(PC, NAME_None, RF_Transient);
		EscapeInput->RegisterComponent();
		EscapeInput->BindKey(EKeys::Escape, IE_Pressed, this, &UStratumMenu::OnMenuKey);
		PC->PushInputComponent(EscapeInput);
	}
}

bool UStratumMenu::IsListening() const
{
	return State == EState::Open && !Model->IsLocked();
}

bool UStratumMenu::IsTooEarly() const
{
	return Model->IsLocked() && GetWorld()->GetRealTimeSeconds() - SwitchedAt < StratumMenuInput::CardWaitTime;
}

bool UStratumMenu::IsRepeating() const
{
	for (const FKey& Key : { EKeys::Up, EKeys::Down, EKeys::Left, EKeys::Right,
		EKeys::Gamepad_DPad_Up, EKeys::Gamepad_DPad_Down, EKeys::Gamepad_DPad_Left, EKeys::Gamepad_DPad_Right })
	{
		if (Controller->IsInputKeyDown(Key))
		{
			return true;
		}
	}
	return false;
}

bool UStratumMenu::ShowEnding(const FText& Note)
{
	EndingNote = Note;
	return Player.IsValid() && Controller.IsValid() && !IsOpen() && Open(EStratumMenuPage::Ending);
}

bool UStratumMenu::Open(EStratumMenuPage Page)
{
	const TSharedRef<IStratumMenuSurface> NewSurface = IStratumMenuSurface::Make(*Player);
	if (Player->IsRecovering() || !NewSurface->CanOpen(*Player))
	{
		if (Page != EStratumMenuPage::Ending)
		{
			Stratum::PlaySound(this, TEXT("Button_Denied"), Player->GetActorLocation(), 0.4f, 1.f, 1000.f);
		}
		return false;
	}

	GiveInputBack();

	FStratumMenuActions Actions;
	Actions.Continue = [this] { Toggle(); };
	Actions.StartOver = [this] { CloseThen(EAfter::StartOver); };
	Actions.Quit = [this] { CloseThen(EAfter::Quit); };
	Actions.Changed = [this](const FStratumMenuEntry& Entry)
	{
		bChanged = true;
		Click();
		Stratum::Track(this, TEXT("Setting"), FString::Printf(TEXT("%s: %s"), *Entry.Label.ToString(), *Entry.GetValueText().ToString()));
	};
	FStratumMenuFacts Facts;
	Facts.bHands = NewSurface->HasHands();
	if (const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>())
	{
		Facts.PlayTime = Progress->GetPlayTime();
		Facts.Falls = Progress->GetFalls();
		Facts.Note = EndingNote;
	}
	Model = MakeShared<FStratumMenuModel>(MoveTemp(Actions), Page, Facts);
	Model->SetLocked(Page == EStratumMenuPage::Ending);
	Widget = SNew(SStratumMenu, Model.ToSharedRef());
	Surface = NewSurface;
	State = EState::Opening;
	SwitchedAt = GetWorld()->GetRealTimeSeconds();
	bChanged = false;
	bStickHeld = false;

	// The body stops now. It keeps its input until the sticks are released, so that it also notices the release.
	Controller->SetIgnoreMoveInput(true);
	Controller->SetIgnoreLookInput(true);
	TInlineComponentArray<UStratumInteractorComponent*> Interactors(Player.Get());
	for (UStratumInteractorComponent* Interactor : Interactors)
	{
		Interactor->EndInteract();
	}

	Surface->Open(*Controller, *Player, Widget.ToSharedRef(), Page == EStratumMenuPage::Ending);
	if (Model->IsLocked())
	{
		// Nobody asked for the card, so what is pressed now was meant for the game. The body must not follow it behind the card.
		TakeInput();
	}
	Click();
	Stratum::Track(this, TEXT("Menu"), Page == EStratumMenuPage::Ending ? TEXT("ending") : TEXT("open"));
	return true;
}

bool UStratumMenu::IsInputReleased() const
{
	const UStratumInputSet* Set = UStratumSettings::GetInputSet();
	const UEnhancedPlayerInput* Input = Cast<UEnhancedPlayerInput>(Controller->PlayerInput);
	if (Set && Input)
	{
		for (const UInputAction* Action : { Set->Move.Get(), Set->Turn.Get(), Set->Jump.Get(), Set->Interact.Get(), Set->InteractLeft.Get(), Set->InteractRight.Get() })
		{
			if (Action && Input->GetActionValue(Action).GetMagnitude() > 0.05f)
			{
				return false;
			}
		}
	}
	return true;
}

void UStratumMenu::TakeInput()
{
	State = EState::Open;
	Player->DisableInput(Controller.Get());

	MenuInput = NewObject<UEnhancedInputComponent>(Controller.Get(), NAME_None, RF_Transient);
	MenuInput->RegisterComponent();

	// The enhanced class hides the functions for plain keys, but handles them like any other component.
	UInputComponent& KeyInput = *MenuInput;
	const auto Bind = [this, &KeyInput](std::initializer_list<FKey> Keys, void (UStratumMenu::*Function)(), bool bRepeat)
	{
		for (const FKey& Key : Keys)
		{
			KeyInput.BindKey(Key, IE_Pressed, this, Function);
			if (bRepeat)
			{
				KeyInput.BindKey(Key, IE_Repeat, this, Function);
			}
		}
	};
	Bind({ EKeys::Up, EKeys::Gamepad_DPad_Up }, &UStratumMenu::OnUp, true);
	Bind({ EKeys::Down, EKeys::Gamepad_DPad_Down }, &UStratumMenu::OnDown, true);
	Bind({ EKeys::Left, EKeys::Gamepad_DPad_Left }, &UStratumMenu::OnLeft, true);
	Bind({ EKeys::Right, EKeys::Gamepad_DPad_Right }, &UStratumMenu::OnRight, true);
	Bind({ EKeys::Enter, EKeys::SpaceBar, EKeys::E, EKeys::Gamepad_FaceButton_Bottom }, &UStratumMenu::OnAccept, false);
	Bind({ EKeys::Gamepad_FaceButton_Right }, &UStratumMenu::OnMenuKey, false);

	// The actions cover the sticks and buttons of every kind of controller. Interact is left out, because it is also the mouse button.
	if (const UStratumInputSet* Set = UStratumSettings::GetInputSet())
	{
		MenuInput->BindAction(Set->Move, ETriggerEvent::Triggered, this, &UStratumMenu::OnMove);
		MenuInput->BindAction(Set->Turn, ETriggerEvent::Triggered, this, &UStratumMenu::OnTurn);
		MenuInput->BindAction(Set->InteractLeft, ETriggerEvent::Started, this, &UStratumMenu::OnLeftHand);
		MenuInput->BindAction(Set->InteractRight, ETriggerEvent::Started, this, &UStratumMenu::OnRightHand);
		if (Set->Menu)
		{
			MenuInput->BindAction(Set->Menu, ETriggerEvent::Started, this, &UStratumMenu::OnMenuKey);
		}
	}
	Controller->PushInputComponent(MenuInput);
	StickDirection = FIntPoint::ZeroValue;
}

void UStratumMenu::Close()
{
	if (!IsOpen())
	{
		return;
	}
	State = EState::Closed;

	if (APlayerController* PC = Controller.Get())
	{
		if (MenuInput)
		{
			PC->PopInputComponent(MenuInput);
		}
		Surface->Close(*PC);
	}
	bGiveBack = true;
	SwitchedAt = GetWorld()->GetRealTimeSeconds();
	if (MenuInput)
	{
		MenuInput->DestroyComponent();
		MenuInput = nullptr;
	}
	Surface.Reset();
	Widget.Reset();
	Model.Reset();

	if (bChanged && !bTesting)
	{
		UStratumUserSettings::Get()->SaveSettings();
	}
	bChanged = false;
	Stratum::Track(this, TEXT("Menu"), TEXT("closed"));
}

void UStratumMenu::GiveInputBack()
{
	if (!bGiveBack)
	{
		return;
	}
	bGiveBack = false;
	if (Controller.IsValid())
	{
		Controller->SetIgnoreMoveInput(false);
		Controller->SetIgnoreLookInput(false);
	}
	if (Player.IsValid())
	{
		// Without a controller to compare, because the body may already have lost it.
		Player->EnableInput(nullptr);
	}
}

void UStratumMenu::CloseThen(EAfter What)
{
	if (bTesting)
	{
		UE_LOG(LogStratum, Error, TEXT("MenuTest: an action was run that must not run in the test"));
		++TestFails;
		return;
	}
	After = What;
}

void UStratumMenu::Click() const
{
	FVector Eyes;
	FRotator View;
	Controller->GetPlayerViewPoint(Eyes, View);
	Stratum::PlaySound(this, TEXT("Button"), Eyes, 0.35f, 1.f, 1000.f);
}

void UStratumMenu::OnMenuKey()
{
	if (IsOpen() && Model->IsCareful())
	{
		Model->Leave();
	}
	else
	{
		Toggle();
	}
}

void UStratumMenu::OnUp()
{
	Model->Move(-1);
}

void UStratumMenu::OnDown()
{
	Model->Move(1);
}

void UStratumMenu::OnLeft()
{
	Model->Change(-1);
}

void UStratumMenu::OnRight()
{
	Model->Change(1);
}

void UStratumMenu::OnAccept()
{
	Model->Accept();
}

void UStratumMenu::OnMove(const FInputActionValue& Value)
{
	Stick += Value.Get<FVector2D>();
}

void UStratumMenu::OnTurn(const FInputActionValue& Value)
{
	Stick.X += Value.Get<float>();
}

void UStratumMenu::OnLeftHand()
{
	Press(true);
}

void UStratumMenu::OnRightHand()
{
	Press(false);
}

void UStratumMenu::Press(bool bLeft)
{
	// A hand that points nowhere confirms what the stick selected. Not on the card, where it is most likely a mistake.
	if (!Surface->Press(bLeft) && !Model->IsCareful())
	{
		Model->Accept();
	}
}

void UStratumMenu::UpdateStick()
{
	using namespace StratumMenuInput;
	const FVector2D Size = Stick.GetAbs();
	if (Size.GetMax() < StickRelease)
	{
		StickDirection = FIntPoint::ZeroValue;
		bStickHeld = false;
		return;
	}
	bStickHeld |= Model->IsLocked();
	if (State != EState::Open || bStickHeld || Size.GetMax() < StickPush)
	{
		return;
	}

	const FIntPoint Direction = Size.X > Size.Y ? FIntPoint(Stick.X > 0.0 ? 1 : -1, 0) : FIntPoint(0, Stick.Y > 0.0 ? 1 : -1);
	const double Now = GetWorld()->GetRealTimeSeconds();
	const bool bNew = Direction != StickDirection;
	if (!bNew && Now < StickRepeatAt)
	{
		return;
	}
	StickRepeatAt = Now + (bNew ? FirstRepeat : NextRepeat);
	StickDirection = Direction;
	if (Direction.Y != 0)
	{
		Model->Move(-Direction.Y);
	}
	else if (bNew || Model->GetSelectedEntry().IsOption())
	{
		// Holding the stick must not confirm an action twice.
		Model->Change(Direction.X);
	}
}

// --- Test --------------------------------------------------------------------

void UStratumMenu::PressKey(const FKey& Key) const
{
	Controller->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
	Controller->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
}

void UStratumMenu::PushStick(double Y) const
{
	const UStratumInputSet* Set = UStratumSettings::GetInputSet();
	UEnhancedInputLocalPlayerSubsystem* Input = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(Controller->GetLocalPlayer());
	if (Set && Input)
	{
		Input->InjectInputVectorForAction(Set->Move, FVector(0.0, Y, 0.0), {}, {});
	}
}

void UStratumMenu::TickTest(float DeltaTime)
{
	constexpr double StartTime = 3.0;
	constexpr double StepTime = 0.12;
	TestTime += DeltaTime;

	if (TestStep == INDEX_NONE)
	{
		if (TestTime < StartTime)
		{
			return;
		}
		StartTest();
		TestStep = 0;
		TestStepAt = TestTime;
	}
	if (TestPush != 0.0)
	{
		PushStick(TestPush);
	}
	TestFurthest = FMath::Max(TestFurthest, FVector::Dist2D(TestPlace, Player->GetActorLocation()));

	if (TestStep > 1 && TestStep < TestCloseStep && State != EState::Open)
	{
		UE_LOG(LogStratum, Error, TEXT("MenuTest: the menu closed by itself"));
		++TestFails;
		TestSteps.Reset();
	}

	if (TestTime >= TestStepAt && TestSteps.IsValidIndex(TestStep))
	{
		// A step can ask for more time by moving TestStepAt itself, or end the test by emptying the list. So it runs as a copy.
		TestStepAt = TestTime + StepTime;
		const TFunction<void()> Step = TestSteps[TestStep++];
		Step();
	}
	else if (!TestSteps.IsValidIndex(TestStep))
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: finished with %d failures"), TestFails);
		bTesting = false;
		if (FParse::Param(FCommandLine::Get(), TEXT("StratumMenuTestQuit")))
		{
			FPlatformMisc::RequestExit(false);
		}
	}
}

void UStratumMenu::StartTest()
{
	/** Values of the option that is being tested. */
	struct FValues
	{
		double Old = 0.0;
		double New = 0.0;
		FString OldText;
		FString NewText;
		FKey Back;
		bool bTeleport = false;
	};
	const TSharedRef<FValues> Values = MakeShared<FValues>();

	const auto Check = [this](bool bOk)
	{
		TestFails += bOk ? 0 : 1;
		return bOk ? TEXT("OK") : TEXT("FAILED");
	};
	const auto Wait = [this](double Seconds) { TestStepAt = TestTime + Seconds; };

	TestSteps.Add([this, Wait]
	{
		Player->OnMenu.Broadcast();
		Wait(1.0);
	});
	TestSteps.Add([this, Check, Wait]
	{
		const bool bOpen = State == EState::Open;
		UE_LOG(LogStratum, Display, TEXT("MenuTest: opened on %s, %s"), Surface.IsValid() ? Surface->GetName() : TEXT("nothing"), Check(bOpen));
		if (!bOpen)
		{
			TestSteps.Reset();
			return;
		}
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("MenuTest") / FString(Surface->GetName()) + TEXT(".png"), true, false);
		Wait(0.5);
	});

	// The stick has to move the selection and not the body.
	TestSteps.Add([this, Wait]
	{
		TestPlace = Player->GetActorLocation();
		TestFurthest = 0.0;
		TestPush = -1.0;
		Wait(0.25);
	});
	TestSteps.Add([this, Check, Wait]
	{
		TestPush = 0.0;
		const bool bMoved = Model->GetSelected() != 0;
		UE_LOG(LogStratum, Display, TEXT("MenuTest: stick selects '%s', %s. The body moved %.0f cm, %s"), *Model->GetSelectedEntry().Label.ToString(), Check(bMoved),
			TestFurthest, Check(TestFurthest < 20.0));
		Model->Select(0);
		Wait(0.3);
	});

	// This model only tells how many entries there are and of which kind.
	FStratumMenuActions NoActions;
	NoActions.Continue = NoActions.StartOver = NoActions.Quit = [] {};
	const FStratumMenuModel Plan(NoActions);
	for (int32 Index = 0; Index < Plan.GetEntries().Num(); ++Index)
	{
		const FStratumMenuEntry& Planned = Plan.GetEntries()[Index];
		if (Planned.IsHeading())
		{
			continue;
		}
		if (!Planned.IsOption())
		{
			TestSteps.Add([this, Index, Check]
			{
				UE_LOG(LogStratum, Display, TEXT("MenuTest: '%s' is an action and is not run, %s"), *Model->GetSelectedEntry().Label.ToString(), Check(Model->GetSelected() == Index));
				PressKey(EKeys::Down);
			});
			continue;
		}

		TestSteps.Add([this, Values]
		{
			const FStratumMenuEntry& Entry = Model->GetSelectedEntry();
			Values->Old = Entry.IsOption() ? Entry.Get() : 0.0;
			Values->OldText = Entry.GetValueText().ToString();
			Values->Back = EKeys::Left;
			PressKey(EKeys::Right);
		});
		TestSteps.Add([this, Values]
		{
			// At the end of a scale there is only the way back.
			const FStratumMenuEntry& Entry = Model->GetSelectedEntry();
			if (Entry.IsOption() && Entry.Get() == Values->Old)
			{
				Values->Back = EKeys::Right;
				PressKey(EKeys::Left);
			}
		});
		TestSteps.Add([this, Values]
		{
			const FStratumMenuEntry& Entry = Model->GetSelectedEntry();
			Values->New = Entry.IsOption() ? Entry.Get() : 0.0;
			Values->NewText = Entry.GetValueText().ToString();
			PressKey(Values->Back);
		});
		TestSteps.Add([this, Index, Values, Check]
		{
			const FStratumMenuEntry& Entry = Model->GetSelectedEntry();
			const bool bRight = Model->GetSelected() == Index && Entry.IsOption();
			UE_LOG(LogStratum, Display, TEXT("MenuTest: '%s' %s -> %s -> %s, %s"), *Entry.Label.ToString(), *Values->OldText, *Values->NewText,
				*Entry.GetValueText().ToString(), Check(bRight && Values->New != Values->Old && Entry.GetValueText().ToString() == Values->OldText));
			if (bRight)
			{
				// The file may hold a number between two steps.
				Entry.Set(Values->Old);
			}
			PressKey(EKeys::Down);
		});
	}

	// The other pages, for the pictures and to see that the way back works.
	for (const EStratumMenuPage Page : { EStratumMenuPage::Controls, EStratumMenuPage::Ending })
	{
		TestSteps.Add([this, Page, Wait]
		{
			Model->ShowPage(Page);
			Wait(0.5);
		});
		TestSteps.Add([this, Page, Check, Wait]
		{
			UE_LOG(LogStratum, Display, TEXT("MenuTest: page '%s' starts at '%s', %s"), *Model->GetTitle().ToString(), *Model->GetSelectedEntry().Label.ToString(),
				Check(Model->GetPage() == Page && Model->GetSelectedEntry().IsAction()));
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("MenuTest") / FString(Surface->GetName())
				+ (Page == EStratumMenuPage::Controls ? TEXT("_Controls.png") : TEXT("_Ending.png")), true, false);
			Wait(0.5);
		});
	}
	TestSteps.Add([this] { Model->ShowPage(EStratumMenuPage::Controls); });
	TestSteps.Add([this] { PressKey(EKeys::Enter); });
	TestSteps.Add([this, Check]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: back from the controls, %s"), Check(Model->GetPage() == EStratumMenuPage::Settings));
	});

	TestCloseStep = TestSteps.Num();
	TestSteps.Add([this, Wait]
	{
		PressKey(EKeys::Escape);
		Wait(0.5);
	});
	TestSteps.Add([this, Values, Check, Wait]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: closed with Escape, %s. The body listens again, %s"), Check(!IsOpen()), Check(Player->InputEnabled()));
		Values->bTeleport = UStratumUserSettings::Get()->bTeleportMovement;
		UStratumUserSettings::Get()->bTeleportMovement = false;
		TestPlace = Player->GetActorLocation();
		TestFurthest = 0.0;
		TestPush = 1.0;
		Wait(0.8);
	});
	TestSteps.Add([this, Values, Check]
	{
		TestPush = 0.0;
		UStratumUserSettings::Get()->bTeleportMovement = Values->bTeleport;
		UE_LOG(LogStratum, Display, TEXT("MenuTest: walked %.0f cm after closing, movement %s"), TestFurthest, Check(TestFurthest > 30.0));
	});
}
