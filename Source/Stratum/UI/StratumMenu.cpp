#include "UI/StratumMenu.h"

#include "Core/StratumBenchmarkRun.h"
#include "Core/StratumGraphics.h"
#include "Core/StratumProgress.h"
#include "Core/StratumRayTracing.h"
#include "Core/StratumSettings.h"
#include "Core/StratumUserSettings.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedPlayerInput.h"
#include "GameFramework/PlayerController.h"
#include "InputActionValue.h"
#include "InputCoreTypes.h"
#include "Interaction/StratumInteractorComponent.h"
#include "HAL/PlatformTime.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Player/StratumCharacterBase.h"
#include "Player/StratumInputSet.h"
#include "RenderCore.h"
#include "DynamicRHI.h"
#include "Stratum.h"
#include "UI/SStratumMenu.h"
#include "UI/SStratumMenuHint.h"
#include "UI/StratumKeyBindings.h"
#include "UI/StratumMenuModel.h"
#include "UI/StratumMenuSurface.h"
#include "UI/StratumMenuTest.h"
#include "UI/StratumVideoMode.h"
#include "World/StratumSound.h"

namespace StratumMenuInput
{
	constexpr double StickPush = 0.6;
	constexpr double MenuStickRelease = 0.3;
	constexpr double FirstRepeat = 0.45;
	constexpr double NextRepeat = 0.15;
	/** Whoever still holds something after this time does it on purpose. */
	constexpr double ReleaseTime = 1.0;
	/** A new player first gets a look at the world. */
	constexpr double WelcomeAfter = 2.0;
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
	UStratumUserSettings::Get()->ApplyVolumes();
	if (FParse::Param(FCommandLine::Get(), TEXT("StratumMenuTest")))
	{
		Test = MakeShared<FStratumMenuTest>(*this);
	}
}

void UStratumMenu::OnWorldEndPlay(UWorld& InWorld)
{
	// The mouse belongs to the window and not to the world, so it has to be given back even now.
	Close();
	HideHint();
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

	UStratumBenchmarkRun* Run = GetWorld()->GetSubsystem<UStratumBenchmarkRun>();
	Run ? ShowRun() : WelcomeOnce();
	if (Hint.IsValid())
	{
		Hint->Refresh(DeltaTime);
	}
	if (bToggle)
	{
		bToggle = false;
		if (!IsOpen())
		{
			if (Run)
			{
				Run->Stop();
			}
			Open(Run ? EStratumMenuPage::Benchmark : EStratumMenuPage::General);
		}
		else if (!IsTooEarly())
		{
			// There is nothing to do on the map of the benchmark without the menu
			Run ? CloseThen(EAfter::LeaveBenchmark) : Close();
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
		Model->Tick(GetWorld()->GetRealTimeSeconds());
		Widget->Refresh();
		ShowPictures();
		if (!Surface->Tick(*Controller) || Player->IsRecovering() || After != EAfter::Nothing)
		{
			Close();
		}
	}
	Stick = RightStick = FVector2D::ZeroVector;

	if (Test.IsValid() && !Test->Tick(DeltaTime))
	{
		Test.Reset();
	}

	if (After != EAfter::Nothing && !IsOpen())
	{
		const EAfter What = After;
		After = EAfter::Nothing;
		UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
		if (What == EAfter::BackToLight)
		{
			Player->ReturnToLight();
		}
		else if (What == EAfter::StartOver || What == EAfter::BringBack)
		{
			if (Progress)
			{
				What == EAfter::StartOver ? Progress->StartOver() : Progress->BringBackEarlierGame();
			}
		}
		else if (What == EAfter::Benchmark)
		{
			Run ? Run->Start() : UStratumBenchmarkRun::Go(this);
		}
		else if (What == EAfter::LeaveBenchmark)
		{
			if (Run)
			{
				Run->Leave();
			}
		}
		else if (What == EAfter::Quit || StratumRayTracing::StartOther())
		{
			UKismetSystemLibrary::QuitGame(this, Controller.Get(), EQuitPreference::Quit, false);
		}
	}
}

void UStratumMenu::ShowPictures() const
{
	UStratumGraphics::ShowPictures(this, Model->GetPage() == EStratumMenuPage::Brightness ? Surface->GetFreeArea() : FBox2f(ForceInit));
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
	HideHint();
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
		// This component gets the key before MenuInput and keeps it, because enhanced components have a lower priority.
		EscapeInput->BindKey(EKeys::Escape, IE_Pressed, this, &UStratumMenu::OnEscape);
		EscapeInput->BindKey(EKeys::AnyKey, IE_Pressed, this, &UStratumMenu::OnDeviceKey).bConsumeInput = false;
		PC->PushInputComponent(EscapeInput);

		// Nobody would answer in an automatic test.
		const bool bTest = FApp::IsUnattended() && !FParse::Param(FCommandLine::Get(), TEXT("StratumAsk"));
		const UStratumUserSettings* Settings = UStratumUserSettings::Get();
		const bool bNew = !(IStratumMenuSurface::Make(*Body)->HasHands() ? Settings->bAskedHowToMove : Settings->bFoundMenu) || FParse::Param(FCommandLine::Get(), TEXT("StratumAsk"));
		WelcomeAt = bNew && !bTest ? GetWorld()->GetRealTimeSeconds() + StratumMenuInput::WelcomeAfter : 0.0;
	}
}

void UStratumMenu::WelcomeOnce()
{
	if (Hint.IsValid() && (IsOpen() || Hint->IsOver()))
	{
		HideHint();
	}
	if (WelcomeAt <= 0.0)
	{
		return;
	}
	const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	const double Now = GetWorld()->GetRealTimeSeconds();
	if ((Progress && !Progress->IsReady()) || Player->IsRecovering() || IsOpen())
	{
		WelcomeAt = Now + StratumMenuInput::WelcomeAfter;
	}
	else if (Now > WelcomeAt)
	{
		WelcomeAt = 0.0;
		if (!IStratumMenuSurface::Make(*Player)->HasHands())
		{
			ShowHint();
		}
		else if (Open(EStratumMenuPage::Comfort))
		{
			UStratumUserSettings::Get()->bAskedHowToMove = true;
			bChanged = true;
			Model->AskHowToMove();
		}
	}
}

void UStratumMenu::ShowHint()
{
	UGameViewportClient* Viewport = GetWorld()->GetGameViewport();
	if (Hint.IsValid() || !Viewport)
	{
		return;
	}
	const TSharedRef<FStratumKeyBindings> Bindings = MakeShared<FStratumKeyBindings>(*Controller);
	Hint = SNew(SStratumMenuHint).Key(TAttribute<FText>::CreateWeakLambda(this, [this, Bindings] { return FStratumKeyBindings::GetKeyText(bGamepad ? Bindings->GetMenuKeyOfPad() : EKeys::Escape); }));
	Viewport->AddViewportWidgetContent(Hint.ToSharedRef(), 50);
}

void UStratumMenu::ShowRun()
{
	UStratumBenchmarkRun* Run = GetWorld()->GetSubsystem<UStratumBenchmarkRun>();
	UGameViewportClient* Viewport = GetWorld()->GetGameViewport();
	const bool bShow = Run && Run->IsRunning() && !IsOpen();
	if (!bShow)
	{
		HideHint();
	}
	else if (!Hint.IsValid() && Viewport && !IStratumMenuSurface::Make(*Player)->HasHands())
	{
		const TSharedRef<FStratumKeyBindings> Bindings = MakeShared<FStratumKeyBindings>(*Controller);
		Hint = SNew(SStratumMenuHint).Stays(true)
			.Key(TAttribute<FText>::CreateWeakLambda(this, [this, Bindings] { return FStratumKeyBindings::GetKeyText(bGamepad ? Bindings->GetMenuKeyOfPad() : EKeys::Escape); }))
			.Text(TAttribute<FText>::CreateWeakLambda(Run, [Run] { return Run->GetProgress(); }));
		Viewport->AddViewportWidgetContent(Hint.ToSharedRef(), 50);
	}
}

void UStratumMenu::HideHint()
{
	if (UGameViewportClient* Viewport = Hint.IsValid() ? GetWorld()->GetGameViewport() : nullptr)
	{
		Viewport->RemoveViewportWidgetContent(Hint.ToSharedRef());
	}
	Hint.Reset();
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

bool UStratumMenu::ShowBenchmark()
{
	return Player.IsValid() && Controller.IsValid() && (IsOpen() || Open(EStratumMenuPage::Benchmark));
}

bool UStratumMenu::Open(EStratumMenuPage Page)
{
	const TSharedRef<IStratumMenuSurface> NewSurface = IStratumMenuSurface::Make(*Player);
	if (Player->IsRecovering() || !NewSurface->CanOpen(*Player))
	{
		if (Page != EStratumMenuPage::Ending && Page != EStratumMenuPage::Benchmark)
		{
			// Also in the hands, for whoever plays without sound
			Player->Rumble(0.4f, 0.1f);
			Stratum::PlaySound(this, TEXT("Button_Denied"), Player->GetActorLocation(), 0.4f, 1.f, 1000.f);
		}
		return false;
	}

	GiveInputBack();

	FStratumMenuActions Actions;
	Actions.Continue = [this] { Toggle(); };
	Actions.BackToLight = [this] { CloseThen(EAfter::BackToLight); };
	Actions.StartOver = [this] { CloseThen(EAfter::StartOver); };
	Actions.BringBack = [this] { CloseThen(EAfter::BringBack); };
	Actions.Quit = [this] { CloseThen(EAfter::Quit); };
	Actions.Changed = [this](const FStratumMenuEntry& Entry)
	{
		bChanged = true;
		Click();
		// In the language of the source, so recordings of all players read the same.
		Stratum::Track(this, TEXT("Setting"), FString::Printf(TEXT("%s: %s"), *Entry.Label.BuildSourceString(), *Entry.GetValueText().BuildSourceString()));
	};
	Actions.KeysChanged = [this]
	{
		bKeysChanged = true;
		Click();
		Stratum::Track(this, TEXT("Setting"), TEXT("keys"));
	};
	Actions.VideoKept = [this] { bChanged = true; };
	Actions.SwitchRayTracing = [this] { CloseThen(EAfter::SwitchRayTracing); };
	Actions.Benchmark = [this] { CloseThen(EAfter::Benchmark); };
	FStratumMenuFacts Facts;
	Facts.bHands = NewSurface->HasHands();
	Facts.bBenchmark = UStratumBenchmarkRun::IsHere(GetWorld());
	if (!Facts.bHands)
	{
		Keys = MakeShared<FStratumKeyBindings>(*Controller);
		Facts.Keys = Keys;
		Facts.Video = MakeShared<FStratumVideoMode>();
	}
	Facts.WorkTime = [] { return FPlatformTime::ToMilliseconds(FMath::Max3(GGameThreadTime, GRenderThreadTime, RHIGetGPUFrameCycles())); };
	if (const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>())
	{
		Facts.PlayTime = Progress->GetPlayTime();
		Facts.Falls = Progress->GetFalls();
		Facts.bHasLight = Progress->GetLastSphere() != nullptr;
		Facts.bHasEarlierGame = Progress->HasEarlierGame();
		Facts.EarlierPlayTime = Progress->GetEarlierGameTime();
		Facts.bSaveFailed = Progress->HasSaveFailed();
		Facts.Note = EndingNote;
	}
	Model = MakeShared<FStratumMenuModel>(MoveTemp(Actions), Page, Facts);
	Model->SetDevice(bGamepad ? EStratumMenuDevice::Gamepad : EStratumMenuDevice::Keyboard);
	Model->Tick(GetWorld()->GetRealTimeSeconds());
	Model->SetLocked(Page == EStratumMenuPage::Ending);
	Widget = SNew(SStratumMenu, Model.ToSharedRef());
	Surface = NewSurface;
	State = EState::Opening;
	SwitchedAt = GetWorld()->GetRealTimeSeconds();
	// Only what the player opened. The question in a headset and the card at the end come by themselves.
	bChanged = Page == EStratumMenuPage::General && !UStratumUserSettings::Get()->bFoundMenu;
	UStratumUserSettings::Get()->bFoundMenu |= bChanged;
	bKeysChanged = false;
	bStickHeld = false;

	// The body stops now. It keeps its input until the sticks are released, so that it also notices the release.
	Controller->SetIgnoreMoveInput(true);
	Controller->SetIgnoreLookInput(true);
	TInlineComponentArray<UStratumInteractorComponent*> Interactors(Player.Get());
	for (UStratumInteractorComponent* Interactor : Interactors)
	{
		Interactor->EndInteract();
	}

	Surface->Open(*Controller, *Player, Widget.ToSharedRef(), Page == EStratumMenuPage::Ending || Page == EStratumMenuPage::Benchmark);
	Widget->Refresh();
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
		for (const UInputAction* Action : { Set->Move.Get(), Set->Turn.Get(), Set->Push.Get(), Set->Jump.Get(), Set->Interact.Get(), Set->InteractLeft.Get(), Set->InteractRight.Get(), Set->Lamp.Get() })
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
	const auto Bind = [this, &KeyInput](std::initializer_list<FKey> Names, void (UStratumMenu::*Function)(), void (UStratumMenu::*Held)() = nullptr)
	{
		for (const FKey& Key : Names)
		{
			KeyInput.BindKey(Key, IE_Pressed, this, Function);
			if (Held)
			{
				KeyInput.BindKey(Key, IE_Repeat, this, Held);
			}
		}
	};
	Bind({ EKeys::Up, EKeys::Gamepad_DPad_Up }, &UStratumMenu::OnUp, &UStratumMenu::OnUp);
	Bind({ EKeys::Down, EKeys::Gamepad_DPad_Down }, &UStratumMenu::OnDown, &UStratumMenu::OnDown);
	Bind({ EKeys::Left, EKeys::Gamepad_DPad_Left }, &UStratumMenu::OnLeft, &UStratumMenu::OnLeftHeld);
	Bind({ EKeys::Right, EKeys::Gamepad_DPad_Right }, &UStratumMenu::OnRight, &UStratumMenu::OnRightHeld);
	Bind({ EKeys::PageDown, EKeys::Gamepad_RightShoulder }, &UStratumMenu::OnNextTab);
	Bind({ EKeys::PageUp, EKeys::Gamepad_LeftShoulder }, &UStratumMenu::OnPreviousTab);
	Bind({ EKeys::Enter, EKeys::SpaceBar, EKeys::E, EKeys::Gamepad_FaceButton_Bottom }, &UStratumMenu::OnAccept);
	Bind({ EKeys::Gamepad_FaceButton_Right }, &UStratumMenu::OnMenuKey);
	Bind({ EKeys::BackSpace, EKeys::Gamepad_FaceButton_Left }, &UStratumMenu::OnLineDefault);
	// Only listens, so the keys still go to whoever else wants them. Escape never gets here, see OnEscape.
	KeyInput.BindKey(EKeys::AnyKey, IE_Pressed, this, &UStratumMenu::OnAnyKey).bConsumeInput = false;

	// The actions cover the sticks and buttons of every kind of controller. Interact is left out, because it is also the mouse button.
	if (const UStratumInputSet* Set = UStratumSettings::GetInputSet())
	{
		MenuInput->BindAction(Set->Move, ETriggerEvent::Triggered, this, &UStratumMenu::OnMove);
		MenuInput->BindAction(Set->Turn, ETriggerEvent::Triggered, this, &UStratumMenu::OnTurn);
		MenuInput->BindAction(Set->Push, ETriggerEvent::Triggered, this, &UStratumMenu::OnPush);
		MenuInput->BindAction(Set->LookRate, ETriggerEvent::Triggered, this, &UStratumMenu::OnLook);
		MenuInput->BindAction(Set->InteractLeft, ETriggerEvent::Started, this, &UStratumMenu::OnLeftHand);
		MenuInput->BindAction(Set->InteractRight, ETriggerEvent::Started, this, &UStratumMenu::OnRightHand);
		MenuInput->BindAction(Set->InteractLeft, ETriggerEvent::Completed, this, &UStratumMenu::OnLeftHandUp);
		MenuInput->BindAction(Set->InteractRight, ETriggerEvent::Completed, this, &UStratumMenu::OnRightHandUp);
		if (Set->Menu)
		{
			MenuInput->BindAction(Set->Menu, ETriggerEvent::Started, this, &UStratumMenu::OnMenuKey);
		}
		if (Surface->HasHands())
		{
			// The two buttons of the right hand. On a keyboard these actions are on keys that do something else in here.
			MenuInput->BindAction(Set->Jump, ETriggerEvent::Started, this, &UStratumMenu::OnLineDefault);
			MenuInput->BindAction(Set->Lamp, ETriggerEvent::Started, this, &UStratumMenu::OnMenuKey);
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
	// A new resolution that nobody confirmed goes back, whatever closes the menu.
	Model->Finish();
	State = EState::Closed;

	if (APlayerController* PC = Controller.Get())
	{
		if (MenuInput)
		{
			PC->PopInputComponent(MenuInput);
		}
		Surface->Close(*PC);
	}
	UStratumGraphics::ShowPictures(this, FBox2f(ForceInit));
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

	if (!Test.IsValid())
	{
		if (bChanged)
		{
			UStratumUserSettings::Get()->SaveSettings();
		}
		if (bKeysChanged && Keys.IsValid())
		{
			Keys->Save();
		}
	}
	bChanged = false;
	bKeysChanged = false;
	Keys.Reset();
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
	if (Test.IsValid() && !UStratumBenchmarkRun::IsHere(GetWorld()))
	{
		Test->Fail(TEXT("an action was run that must not run in the test"));
		return;
	}
	After = What;
}

void UStratumMenu::Click() const
{
	if (!Controller.IsValid())
	{
		// The menu closes because the player is gone.
		return;
	}
	FVector Eyes;
	FRotator View;
	Controller->GetPlayerViewPoint(Eyes, View);
	Stratum::PlaySound(this, TEXT("Button"), Eyes, 0.35f, 1.f, 1000.f);
}

bool UStratumMenu::IsForPage() const
{
	return Model.IsValid() && !Model->IsTakingKeys();
}

void UStratumMenu::OnMenuKey()
{
	// Two different keys can call this in one frame, and on the card two calls are a choice.
	if (MenuKeyFrame == GFrameCounter || (IsOpen() && !IsForPage()))
	{
		return;
	}
	MenuKeyFrame = GFrameCounter;
	if (IsOpen() && (Model->IsCareful() || Model->IsWaiting() || Model->IsInside()))
	{
		Model->Leave();
	}
	else
	{
		Toggle();
	}
}

void UStratumMenu::OnEscape()
{
	if (IsOpen() && Model->IsTakingKeys())
	{
		Model->TakeKey(EKeys::Escape);
	}
	else
	{
		OnMenuKey();
	}
}

void UStratumMenu::OnDeviceKey(FKey Key)
{
	bGamepad = Key.IsGamepadKey();
	if (Model.IsValid())
	{
		Model->SetDevice(bGamepad ? EStratumMenuDevice::Gamepad : EStratumMenuDevice::Keyboard);
	}
}

void UStratumMenu::OnLineDefault()
{
	if (IsForPage())
	{
		Model->SetLineDefault();
	}
}

void UStratumMenu::OnUp()
{
	if (IsForPage())
	{
		Model->Move(-1);
	}
}

void UStratumMenu::OnDown()
{
	if (IsForPage())
	{
		Model->Move(1);
	}
}

void UStratumMenu::OnLeft()
{
	if (IsForPage())
	{
		Model->Change(-1);
	}
}

void UStratumMenu::OnRight()
{
	if (IsForPage())
	{
		Model->Change(1);
	}
}

void UStratumMenu::OnLeftHeld()
{
	if (IsForPage())
	{
		Model->Change(-1, true);
	}
}

void UStratumMenu::OnRightHeld()
{
	if (IsForPage())
	{
		Model->Change(1, true);
	}
}

void UStratumMenu::OnAccept()
{
	if (IsForPage())
	{
		Model->Accept();
	}
}

void UStratumMenu::OnNextTab()
{
	if (IsForPage())
	{
		Model->MoveTab(1);
	}
}

void UStratumMenu::OnPreviousTab()
{
	if (IsForPage())
	{
		Model->MoveTab(-1);
	}
}

void UStratumMenu::OnAnyKey(FKey Key)
{
	if (Model.IsValid())
	{
		Model->TakeKey(Key);
	}
}

void UStratumMenu::OnMove(const FInputActionValue& Value)
{
	Stick += Value.Get<FVector2D>();
}

void UStratumMenu::OnTurn(const FInputActionValue& Value)
{
	RightStick.X += Value.Get<float>();
}

void UStratumMenu::OnPush(const FInputActionValue& Value)
{
	RightStick.Y += Value.Get<float>();
}

void UStratumMenu::OnLook(const FInputActionValue& Value)
{
	RightStick.Y += Value.Get<FVector2D>().Y;
}

void UStratumMenu::OnLeftHand()
{
	Press(true);
}

void UStratumMenu::OnRightHand()
{
	Press(false);
}

void UStratumMenu::OnLeftHandUp()
{
	Surface->Release(true);
}

void UStratumMenu::OnRightHandUp()
{
	Surface->Release(false);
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
	// One thing at a time: whoever scrolls must not change a value because the thumb is a little to the side.
	if (FMath::Abs(RightStick.X) > FMath::Abs(RightStick.Y))
	{
		Stick.X += RightStick.X;
	}
	else if (State == EState::Open && !Model->IsLocked())
	{
		Widget->Roll(RightStick.Y);
	}
	const FVector2D Size = Stick.GetAbs();
	if (Size.GetMax() < MenuStickRelease)
	{
		StickDirection = FIntPoint::ZeroValue;
		bStickHeld = false;
		return;
	}
	// While a key is asked for, the stick does nothing. Afterwards it first has to be released.
	bStickHeld |= Model->IsLocked() || Model->IsTakingKeys();
	if (State != EState::Open || bStickHeld || Size.GetMax() < StickPush)
	{
		return;
	}

	if (Controller->GetInputAnalogKeyState(EKeys::Gamepad_LeftX) != 0.f || Controller->GetInputAnalogKeyState(EKeys::Gamepad_LeftY) != 0.f)
	{
		// A stick is not a key that was pressed.
		OnDeviceKey(EKeys::Gamepad_LeftX);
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
	else if (bNew || (Model->GetSelectedEntry() && Model->GetSelectedEntry()->IsOption() && !Model->IsWaiting()))
	{
		// Holding the stick must not confirm an action twice or rush through the pages.
		Model->Change(Direction.X, !bNew);
	}
}
