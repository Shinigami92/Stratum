#include "UI/StratumMenuTest.h"

#include "Camera/CameraComponent.h"
#include "Core/StratumBenchmarkRun.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumGraphics.h"
#include "Core/StratumRayTracing.h"
#include "Core/StratumSettings.h"
#include "Core/StratumUserSettings.h"
#include "Engine/Engine.h"
#include "Engine/LocalPlayer.h"
#include "Engine/PointLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedInputSubsystems.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "Input/Events.h"
#include "InputAction.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Player/StratumCharacterBase.h"
#include "Player/StratumInputSet.h"
#include "Stratum.h"
#include "UI/SStratumMenu.h"
#include "UI/SStratumMenuHint.h"
#include "UI/StratumKeyBindings.h"
#include "UI/StratumMenu.h"
#include "UI/StratumMenuColors.h"
#include "UI/StratumMenuModel.h"
#include "World/StratumAtmosphere.h"
#include "UI/StratumMenuSurface.h"
#include "UI/StratumVideoMode.h"
#include "UnrealClient.h"
#include "UnrealEngine.h"
#include "UObject/StrongObjectPtr.h"
#include "World/StratumSound.h"

namespace StratumMenuTest
{
	constexpr double StartTime = 3.0;
	/** Long enough for a screenshot. */
	constexpr double PictureTime = 0.5;
	/** Longer than the menu ignores keys after it asked for one. */
	constexpr double AskTime = 0.4;
	/** A held key has to get across every slider in this time. */
	constexpr double HoldTime = 6.0;
	const TCHAR* const InputNames[] = { TEXT("keyboard"), TEXT("gamepad"), TEXT("stick"), TEXT("pointer"), TEXT("arrows") };

	static FIntPoint GetShownSize()
	{
		return FIntPoint(GSystemResolution.ResX, GSystemResolution.ResY);
	}

	/** Outlives the map. */
	static bool bCameFromBenchmark = false;

	/** Keeps the real mouse, keyboard and gamepad out. The test hands its own input to the menu directly, so whatever comes through here is somebody else. */
	class FKeepOut : public IInputProcessor
	{
	public:
		int32 Moves = 0;
		int32 Clicks = 0;
		int32 Sticks = 0;
		/** Real keys and buttons by name, and how often they came. */
		TMap<FName, int32> Keys;

		virtual void Tick(const float DeltaTime, FSlateApplication& SlateApp, TSharedRef<ICursor> Cursor) override {}
		virtual bool HandleKeyDownEvent(FSlateApplication& SlateApp, const FKeyEvent& InKeyEvent) override
		{
			++Keys.FindOrAdd(InKeyEvent.GetKey().GetFName());
			return true;
		}
		virtual bool HandleKeyUpEvent(FSlateApplication& SlateApp, const FKeyEvent& InKeyEvent) override { return true; }
		virtual bool HandleAnalogInputEvent(FSlateApplication& SlateApp, const FAnalogInputEvent& InAnalogInputEvent) override
		{
			Sticks += FMath::Abs(InAnalogInputEvent.GetAnalogValue()) > 0.1f ? 1 : 0;
			return true;
		}
		virtual bool HandleMouseMoveEvent(FSlateApplication& SlateApp, const FPointerEvent& MouseEvent) override
		{
			Moves += MouseEvent.GetCursorDelta().IsNearlyZero() ? 0 : 1;
			return true;
		}
		virtual bool HandleMouseButtonDownEvent(FSlateApplication& SlateApp, const FPointerEvent& MouseEvent) override
		{
			++Clicks;
			return true;
		}
		virtual bool HandleMouseButtonUpEvent(FSlateApplication& SlateApp, const FPointerEvent& MouseEvent) override { return true; }
		virtual bool HandleMouseButtonDoubleClickEvent(FSlateApplication& SlateApp, const FPointerEvent& MouseEvent) override { return true; }
		virtual bool HandleMouseWheelOrGestureEvent(FSlateApplication& SlateApp, const FPointerEvent& InWheelEvent, const FPointerEvent* InGestureEvent) override { return true; }

		FString Describe() const
		{
			FString Text = FString::Printf(TEXT("the mouse moved %d times and clicked %d times, sticks moved %d times, keys:"), Moves, Clicks, Sticks);
			for (const TPair<FName, int32>& Key : Keys)
			{
				Text += FString::Printf(TEXT(" %s %d times"), *Key.Key.ToString(), Key.Value);
			}
			return Keys.IsEmpty() ? Text + TEXT(" none") : Text;
		}
	};
}

FStratumMenuTest::FStratumMenuTest(UStratumMenu& InMenu)
	: Menu(InMenu)
	, NextAt(StratumMenuTest::StartTime)
	, KeepOut(MakeShared<StratumMenuTest::FKeepOut>())
{
	FSlateApplication::Get().RegisterInputPreProcessor(KeepOut);
	if (UStratumBenchmarkRun::IsHere(Menu.GetWorld()))
	{
		PlanRun();
	}
	else if (StratumMenuTest::bCameFromBenchmark)
	{
		Then([this] { UE_LOG(LogStratum, Display, TEXT("MenuTest: back from the benchmark in %s, OK"), *Menu.GetWorld()->GetName()); });
	}
	else
	{
		PlanOpen();
	}
}

FStratumMenuTest::~FStratumMenuTest()
{
	if (Menu.Widget.IsValid())
	{
		Menu.Widget->bIgnorePointer = false;
	}
	if (FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(KeepOut);
	}
	UE_LOG(LogStratum, Display, TEXT("MenuTest: left out what did not come from the test: %d moves made up by the engine, %s"), MadeUpMoves, *KeepOut->Describe());
}

// --- Steps -------------------------------------------------------------------

void FStratumMenuTest::Then(TFunction<void()> Run, double Wait)
{
	(bRunning ? Added : Steps).Add({ MoveTemp(Run), Wait });
}

void FStratumMenuTest::WaitFor(TFunction<bool()> Done, double Seconds)
{
	Then([this, Done = MoveTemp(Done), Seconds]
	{
		const double Until = Time + Seconds;
		const TSharedRef<TFunction<void()>> Look = MakeShared<TFunction<void()>>();
		const TWeakPtr<TFunction<void()>> Again = Look;
		*Look = [this, Done, Until, Again]
		{
			if (const TSharedPtr<TFunction<void()>> Next = Done() || Time > Until ? nullptr : Again.Pin())
			{
				Then([Next] { (*Next)(); }, 0.0);
			}
		};
		(*Look)();
	}, 0.0);
}

const TCHAR* FStratumMenuTest::Check(bool bOk)
{
	Fails += bOk ? 0 : 1;
	return bOk ? TEXT("OK") : TEXT("FAILED");
}

void FStratumMenuTest::Fail(const TCHAR* What)
{
	++Fails;
	UE_LOG(LogStratum, Error, TEXT("MenuTest: %s, FAILED"), What);
}

bool FStratumMenuTest::Tick(float DeltaTime)
{
	Time += DeltaTime;
	if (Menu.Widget.IsValid())
	{
		Menu.Widget->bIgnorePointer = true;
		MadeUpMoves = Menu.Widget->IgnoredMoves;
	}
	if (!Push.IsZero())
	{
		const UStratumInputSet* Set = UStratumSettings::GetInputSet();
		UEnhancedInputLocalPlayerSubsystem* Input = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(Menu.Controller->GetLocalPlayer());
		if (Set && Input)
		{
			Input->InjectInputVectorForAction(Set->Move, FVector(Push.X, Push.Y, 0.0), {}, {});
		}
	}
	if (RightPush != 0.f)
	{
		const UStratumInputSet* Set = UStratumSettings::GetInputSet();
		UEnhancedInputLocalPlayerSubsystem* Input = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(Menu.Controller->GetLocalPlayer());
		if (Set && Input)
		{
			const bool bHands = Menu.Surface->HasHands();
			Input->InjectInputVectorForAction(bHands ? Set->Push : Set->LookRate, bHands ? FVector(RightPush, 0.0, 0.0) : FVector(0.0, RightPush, 0.0), {}, {});
		}
	}
	Furthest = FMath::Max(Furthest, FVector::Dist2D(Place, Menu.Player->GetActorLocation()));
	if (Held.IsValid() && Time >= RepeatAt)
	{
		RepeatAt = Time + RepeatTime;
		Menu.Controller->InputKey(FInputKeyEventArgs::CreateSimulated(Held, IE_Repeat, 1.f));
	}

	if (bMustBeOpen && Menu.State != UStratumMenu::EState::Open)
	{
		UE_LOG(LogStratum, Error, TEXT("MenuTest: the menu closed by itself"));
		++Fails;
		bGiveUp = true;
	}
	if (bGiveUp)
	{
		Steps.Reset();
	}
	// A key takes a few frames until it has arrived. While shaders load, one frame can be longer than the whole wait.
	else if (++Frames < 5 || Time < NextAt)
	{
		return true;
	}

	if (!Steps.IsEmpty())
	{
		const FStep Step = MoveTemp(Steps[0]);
		Steps.RemoveAt(0);
		NextAt = Time + Step.Wait;
		Frames = 0;
		bRunning = true;
		Step.Run();
		bRunning = false;
		Steps.Insert(Added, 0);
		Added.Reset();
		return true;
	}

	UE_LOG(LogStratum, Display, TEXT("MenuTest: finished with %d failures"), Fails);
	if (FParse::Param(FCommandLine::Get(), TEXT("StratumMenuTestQuit")))
	{
		FPlatformMisc::RequestExit(false);
	}
	return false;
}

void FStratumMenuTest::TakePicture(const FString& Name) const
{
	// Every language has a folder of its own, to look at them beside each other.
	const int32 Language = UStratumUserSettings::GetLanguage();
	const FString File = (Language > 0 ? UStratumUserSettings::GetLanguages()[Language] : FString()) / FString::Printf(TEXT("%s_%s.png"), IStratumMenuSurface::Make(*Menu.Player)->GetName(), *Name);
	FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("MenuTest") / File, true, false);
}

// --- Input -------------------------------------------------------------------

void FStratumMenuTest::PressKey(const FKey& Key) const
{
	Menu.Controller->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
	Menu.Controller->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
}

void FStratumMenuTest::Accept(EInput Input) const
{
	if (Input == EInput::Gamepad)
	{
		PressKey(EKeys::Gamepad_FaceButton_Bottom);
	}
	else if (Input == EInput::Stick && Menu.Surface->HasHands())
	{
		Menu.Press(false);
	}
	else
	{
		PressKey(Input == EInput::Stick ? EKeys::E : EKeys::Enter);
	}
}

void FStratumMenuTest::GoBack(EInput Input) const
{
	if (Input == EInput::Stick && Menu.Surface->HasHands())
	{
		Menu.OnMenuKey();
	}
	else
	{
		PressKey(Input == EInput::Gamepad ? EKeys::Gamepad_FaceButton_Right : EKeys::Escape);
	}
}

void FStratumMenuTest::Move(EInput Input, int32 Direction)
{
	if (Input == EInput::Stick)
	{
		Push = FVector2D(0.0, -Direction);
	}
	else if (Input == EInput::Gamepad)
	{
		PressKey(Direction > 0 ? EKeys::Gamepad_DPad_Down : EKeys::Gamepad_DPad_Up);
	}
	else
	{
		PressKey(Direction > 0 ? EKeys::Down : EKeys::Up);
	}
}

void FStratumMenuTest::Hold(EInput Input)
{
	if (Input == EInput::Stick)
	{
		Push = FVector2D(1.0, 0.0);
		return;
	}
	if (Input == EInput::Arrows)
	{
		HeldAt = Menu.Widget->FindSliderArrow(Menu.Model->GetSelected(), 1);
		if (HeldAt.IsSet())
		{
			PointerMove(HeldAt.GetValue());
			PointerDown(HeldAt.GetValue(), EKeys::LeftMouseButton);
		}
		return;
	}
	// As fast as Windows and the engine repeat them
	const bool bGamepad = Input == EInput::Gamepad;
	Held = bGamepad ? EKeys::Gamepad_DPad_Right : EKeys::Right;
	RepeatAt = Time + (bGamepad ? 0.2 : 0.4);
	RepeatTime = bGamepad ? 0.1 : 0.033;
	Menu.Controller->InputKey(FInputKeyEventArgs::CreateSimulated(Held, IE_Pressed, 1.f));
}

void FStratumMenuTest::LetGo()
{
	Push = FVector2D::ZeroVector;
	if (HeldAt.IsSet())
	{
		PointerUp(HeldAt.GetValue());
		HeldAt.Reset();
	}
	if (Held.IsValid())
	{
		Menu.Controller->InputKey(FInputKeyEventArgs::CreateSimulated(Held, IE_Released, 0.f));
		Held = FKey();
	}
}

FVector2f FStratumMenuTest::GetPlace(const FVector2D& Position) const
{
	const FGeometry& Geometry = Menu.Widget->GetTickSpaceGeometry();
	return FVector2f(Geometry.LocalToAbsolute(FVector2f(Position) * FVector2f(Geometry.GetLocalSize())));
}

void FStratumMenuTest::PointerMove(const FVector2D& Position) const
{
	if (Menu.Surface->HasHands())
	{
		Menu.Widget->PointAt(Position);
		return;
	}
	const FVector2f To = GetPlace(Position);
	const TGuardValue<bool> Mine(Menu.Widget->bIgnorePointer, false);
	Menu.Widget->OnMouseMove(Menu.Widget->GetTickSpaceGeometry(), FPointerEvent(0u, To, To - FVector2f(3.f, 0.f), TSet<FKey>(), EKeys::Invalid, 0.f, FModifierKeysState()));
}

void FStratumMenuTest::PointerDown(const FVector2D& Position, const FKey& Button) const
{
	if (Menu.Surface->HasHands())
	{
		Menu.Widget->PressAt(Position);
		return;
	}
	const FVector2f At = GetPlace(Position);
	Menu.Widget->OnMouseButtonDown(Menu.Widget->GetTickSpaceGeometry(), FPointerEvent(0u, At, At, TSet<FKey>{ Button }, Button, 0.f, FModifierKeysState()));
}

void FStratumMenuTest::PointerUp(const FVector2D& Position) const
{
	if (Menu.Surface->HasHands())
	{
		Menu.Widget->Release();
		Menu.Widget->StopPointing();
		return;
	}
	const FVector2f At = GetPlace(Position);
	Menu.Widget->OnMouseButtonUp(Menu.Widget->GetTickSpaceGeometry(), FPointerEvent(0u, At, At, TSet<FKey>(), EKeys::LeftMouseButton, 0.f, FModifierKeysState()));
}

void FStratumMenuTest::Wheel(const FVector2D& Position, float Delta) const
{
	const FVector2f At = GetPlace(Position);
	Menu.Widget->OnMouseWheel(Menu.Widget->GetTickSpaceGeometry(), FPointerEvent(0u, At, At, TSet<FKey>(), EKeys::MouseWheelAxis, Delta, FModifierKeysState()));
}

void FStratumMenuTest::Click(const TOptional<FVector2D>& Position) const
{
	if (Position.IsSet())
	{
		PointerMove(Position.GetValue());
		PointerDown(Position.GetValue(), EKeys::LeftMouseButton);
		PointerUp(Position.GetValue());
	}
}

void FStratumMenuTest::Use(EInput Input, int32 Index, int32 Direction, double TargetPart)
{
	const bool bUp = Direction > 0;
	switch (Input)
	{
	case EInput::Keyboard:
		PressKey(bUp ? EKeys::Right : EKeys::Left);
		break;
	case EInput::Gamepad:
		PressKey(bUp ? EKeys::Gamepad_DPad_Right : EKeys::Gamepad_DPad_Left);
		break;
	case EInput::Stick:
		Push = FVector2D(Direction, 0.0);
		break;
	case EInput::Arrows:
		Click(Menu.Widget->FindSliderArrow(Index, Direction));
		break;
	default:
		if (Line(Index).Kind == EStratumMenuKind::Slider)
		{
			const TOptional<FVector2D> From = Menu.Widget->FindLine(Index, Line(Index).GetPart());
			const TOptional<FVector2D> To = Menu.Widget->FindLine(Index, FMath::Clamp(TargetPart, 0.0, 1.0));
			if (From.IsSet() && To.IsSet())
			{
				PointerMove(From.GetValue());
				PointerDown(From.GetValue(), EKeys::LeftMouseButton);
				PointerMove((From.GetValue() + To.GetValue()) * 0.5);
				PointerMove(To.GetValue());
				PointerUp(To.GetValue());
			}
		}
		else if (Line(Index).HasList())
		{
			const int32 Value = FMath::Clamp(Line(Index).GetValueIndex() + Direction, 0, Line(Index).Values.Num() - 1);
			Click(Menu.Widget->FindLine(Index, 0.5));
			Then([this, Value] { Click(Menu.Widget->FindValue(Value)); });
		}
		else
		{
			Click(Menu.Widget->FindLine(Index, bUp ? 0.8 : 0.2));
		}
		break;
	}
}

// --- Looking -----------------------------------------------------------------

const FStratumMenuEntry& FStratumMenuTest::Line(int32 Index) const
{
	return Menu.Model->GetEntries()[Index];
}

int32 FStratumMenuTest::FindLine(FName Name) const
{
	return Menu.Model->GetEntries().IndexOfByPredicate([Name](const FStratumMenuEntry& Entry) { return Entry.Name == Name; });
}

double FStratumMenuTest::ReadVariable(const TCHAR* Name)
{
	const IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Name);
	return Variable ? Variable->GetFloat() : -1.0;
}

bool FStratumMenuTest::IsInEffect(const FStratumMenuEntry& Entry) const
{
	const double Value = Entry.Get();
	if (Entry.Name == TEXT("VSync"))
	{
		return IsSame(ReadVariable(TEXT("r.VSync")), Value);
	}
	if (Entry.Name == TEXT("FrameLimit"))
	{
		return IsSame(ReadVariable(TEXT("t.MaxFPS")), Value >= Entry.Max ? 0.0 : Value);
	}
	if (Entry.Name == TEXT("Language"))
	{
		// "General" is another word in every language but the first.
		const FText Word = FStratumMenuModel::GetPageName(EStratumMenuPage::General);
		return Word.ToString().Equals(Word.BuildSourceString()) == (Value == 0.0);
	}
	if (Entry.Name == TEXT("Brightness"))
	{
		return IsSame(GEngine->DisplayGamma, UStratumGraphics::GetGamma(static_cast<float>(Value), NormalGamma));
	}
	if (Entry.Name == TEXT("Exposure"))
	{
		const UStratumGraphics* Graphics = Menu.Player->GetWorld()->GetSubsystem<UStratumGraphics>();
		return Graphics && IsSame(Graphics->GetExposure(), Value);
	}
	if (Entry.Name == TEXT("HDR"))
	{
		// On a monitor without HDR it stays chosen and does nothing.
		return UStratumGraphics::IsShowingHDR() == (Value > 0.0 && UStratumGraphics::CanUseHDR());
	}
	if (Entry.Name == TEXT("HDRWhite"))
	{
		return !UStratumGraphics::IsShowingHDR() || IsSame(ReadVariable(TEXT("r.HDR.PaperWhite")), Value);
	}
	if (Entry.Name == TEXT("HDRPeak"))
	{
		const bool bOwn = Value <= Entry.Min;
		return !UStratumGraphics::IsShowingHDR() || (ReadVariable(TEXT("r.HDR.Display.OverrideOSMaxLuminance")) > 0.0 && IsSame(ReadVariable(TEXT("r.HDR.Display.MaxLuminance")), Value)) != bOwn;
	}
	if (Entry.Name == TEXT("FieldOfView"))
	{
		const UCameraComponent* Camera = Menu.Player->FindComponentByClass<UCameraComponent>();
		return Camera && IsSame(Camera->FieldOfView, Value);
	}
	if (Entry.Name == TEXT("RenderScale") && StratumRayTracing::IsOn())
	{
		return IsSame(ReadVariable(TEXT("r.ScreenPercentage")), Value);
	}
	if (Entry.Name == TEXT("RayDetail") && StratumRayTracing::IsOn())
	{
		return IsSame(ReadVariable(TEXT("r.Lumen.Reflections.DownsampleFactor")), Value >= 2.0 ? 1.0 : 2.0) && IsSame(ReadVariable(TEXT("r.Lumen.FinalGatherMethod")), Value > 0.0 ? 1.0 : 0.0);
	}
	if (Entry.Name == TEXT("SoftShadows") && StratumRayTracing::IsOn())
	{
		for (TActorIterator<APointLight> It(Menu.GetWorld()); It; ++It)
		{
			if (!IsSame(It->PointLightComponent->SourceRadius > 0.f ? 1.0 : 0.0, Value))
			{
				return false;
			}
		}
		return true;
	}
	if (Entry.Name == TEXT("Edges") && !StratumRayTracing::IsOn())
	{
		return IsSame(ReadVariable(TEXT("r.MSAACount")), Value);
	}
	if (Entry.Name == TEXT("Shadows"))
	{
		const double Quality = ReadVariable(TEXT("r.ShadowQuality"));
		if (StratumRayTracing::IsOn() && !IsSame(ReadVariable(TEXT("r.MegaLights.Allowed")), Value > 0.0 ? 1.0 : 0.0))
		{
			return false;
		}
		return Value >= 2.0 ? Quality > 3.0 : IsSame(Quality, Value > 0.0 ? 3.0 : 0.0);
	}
	if (Entry.Name == TEXT("Distance"))
	{
		constexpr double Scales[] = { 0.5, 0.75, 1.0, 1.5 };
		return IsSame(ReadVariable(TEXT("foliage.LODDistanceScale")), Scales[FMath::Clamp(FMath::RoundToInt32(Value), 0, 3)]);
	}
	if (Entry.Name == TEXT("Particles"))
	{
		for (TActorIterator<AStaticMeshActor> It(Menu.GetWorld()); It; ++It)
		{
			const UStaticMeshComponent* Component = It->GetStaticMeshComponent();
			const UStaticMesh* Mesh = Component ? Component->GetStaticMesh() : nullptr;
			if (Mesh && Mesh->GetFName() == TEXT("SM_Dust"))
			{
				return Component->bRenderInMainPass == (Value > 0.0);
			}
		}
		return true;
	}
	if (Entry.Name == TEXT("Dust"))
	{
		const TActorIterator<AStratumAtmosphere> Atmosphere(Menu.GetWorld());
		return !Atmosphere || !Atmosphere->DustMesh || Atmosphere->IsDustShown() == (Value > 0.0);
	}
	if (Entry.Name == TEXT("MasterVolume"))
	{
		return IsSame(Stratum::GetMasterVolume() * 100.0, Value);
	}
	if (Entry.Name == TEXT("EffectsVolume"))
	{
		return IsSame(Stratum::GetCategoryVolume(EStratumSoundCategory::Effects) * 100.0, Value);
	}
	if (Entry.Name == TEXT("SurroundingsVolume"))
	{
		return IsSame(Stratum::GetCategoryVolume(EStratumSoundCategory::Surroundings) * 100.0, Value);
	}
	if (Entry.Name == TEXT("MusicVolume"))
	{
		return IsSame(Stratum::GetCategoryVolume(EStratumSoundCategory::Music) * 100.0, Value);
	}
	return true;
}

// --- Plan --------------------------------------------------------------------

void FStratumMenuTest::PlanOpen()
{
	Then([this] { Menu.Player->OnMenu.Broadcast(); }, 1.0);
	Then([this]
	{
		const bool bOpen = Menu.State == UStratumMenu::EState::Open;
		UE_LOG(LogStratum, Display, TEXT("MenuTest: opened on %s, %s"), bOpen ? Menu.Surface->GetName() : TEXT("nothing"), Check(bOpen));
		bGiveUp = !bOpen;
		bMustBeOpen = bOpen;
		if (bOpen)
		{
			const bool bHands = Menu.Surface->HasHands();
			const UStratumUserSettings* Settings = UStratumUserSettings::Get();
			NormalGamma = GEngine->DisplayGamma / UStratumGraphics::GetGamma((bHands ? Settings->VRPicture : Settings->FlatPicture).Brightness, 1.f);

			// The stick has to move the selection and not the body.
			Place = Menu.Player->GetActorLocation();
			Furthest = 0.0;
			Push = FVector2D(0.0, -1.0);
		}
	}, 0.25);
	Then([this]
	{
		Push = FVector2D::ZeroVector;
		const FStratumMenuEntry* Entry = Menu.Model->GetSelectedEntry();
		UE_LOG(LogStratum, Display, TEXT("MenuTest: stick selects '%s', %s. The body moved %.0f cm, %s"), Entry ? *Entry->Label.BuildSourceString() : TEXT("nothing"),
			Check(Entry && Menu.Model->GetSelected() != 0), Furthest, Check(Furthest < 20.0));
		Menu.Model->Select(0);
	}, 0.3);
	Then([this]
	{
		const TArray<EStratumMenuPage>& Tabs = Menu.Model->GetTabs();
		// In several runs beside each other every one takes some of the pages, and the last one what comes after them.
		int32 Part = 0;
		int32 Parts = 1;
		FParse::Value(FCommandLine::Get(), TEXT("StratumMenuPart="), Part);
		FParse::Value(FCommandLine::Get(), TEXT("StratumMenuParts="), Parts);
		for (int32 Index = 0; Index < Tabs.Num(); ++Index)
		{
			if (Index % FMath::Max(Parts, 1) == Part)
			{
				Then([this, Before = Tabs[FMath::Max(Index - 1, 0)]] { Menu.Model->ShowPage(Before); });
				PlanPage(Tabs[Index], Index);
			}
		}
		if (Part != Parts - 1)
		{
			return;
		}
		PlanClose();
		if (Menu.Surface->HasHands())
		{
			PlanHowToMove();
		}
		else
		{
			PlanHint();
		}
		PlanCard();
	});
}

void FStratumMenuTest::PlanPage(EStratumMenuPage Page, int32 Way)
{
	// Every page is opened from the one before it, each time in another way.
	const TCHAR* const Ways[] = { TEXT("a click"), TEXT("Page Down"), TEXT("RB"), TEXT("the tabs") };
	const int32 Kind = Way % static_cast<int32>(UE_ARRAY_COUNT(Ways));
	const TCHAR* const How = Ways[Kind];
	switch (Kind)
	{
	case 0:
		Then([this, Page] { Click(Menu.Widget->FindTab(Page)); });
		break;
	case 1:
		Then([this] { PressKey(EKeys::PageDown); });
		break;
	case 2:
		Then([this] { PressKey(EKeys::Gamepad_RightShoulder); });
		break;
	default:
		Then([this] { PressKey(EKeys::Up); });
		Then([this] { PressKey(EKeys::Right); });
		Then([this] { PressKey(EKeys::Down); });
		break;
	}
	Then([this, Page, How]
	{
		const FStratumMenuEntry* Entry = Menu.Model->GetSelectedEntry();
		const bool bOpen = Menu.Model->GetPage() == Page;
		UE_LOG(LogStratum, Display, TEXT("MenuTest: page '%s' opened with %s, starts at '%s', %s"), *FStratumMenuModel::GetPageName(Page).BuildSourceString(), How,
			Entry ? *Entry->Label.BuildSourceString() : TEXT("nothing"), Check(bOpen && Entry));
		if (!bOpen)
		{
			// The other tests need the right page all the same.
			Menu.Model->ShowPage(Page);
		}
	}, StratumMenuTest::PictureTime);
	Then([this, Page] { TakePicture(FStratumMenuModel::GetPageName(Page).BuildSourceString()); }, StratumMenuTest::PictureTime);
	// Options that stand for several others only come back to where they were if they fit together.
	const TSharedRef<TStrongObjectPtr<UStratumUserSettings>> Mine = MakeShared<TStrongObjectPtr<UStratumUserSettings>>(DuplicateObject(UStratumUserSettings::Get(), GetTransientPackage()));
	Then([this, Page]
	{
		for (const TCHAR* Name : { TEXT("DetailLevel"), TEXT("MoveStyle") })
		{
			if (FindLine(Name) != INDEX_NONE)
			{
				Line(FindLine(Name)).Set(Line(FindLine(Name)).Default.GetValue());
			}
		}
		if (Page == EStratumMenuPage::General)
		{
			PlanStartOver();
			PlanHints();
		}
		PlanLines();
		for (const TCHAR* Name : { TEXT("FieldOfView"), TEXT("TurnSpeed"), TEXT("MasterVolume") })
		{
			if (FindLine(Name) != INDEX_NONE)
			{
				PlanHold(FindLine(Name));
			}
		}
		if (Page == EStratumMenuPage::Sound)
		{
			PlanVolumes();
		}
		if (Page == EStratumMenuPage::Controls && !Menu.Surface->HasHands())
		{
			PlanKeys();
		}
		if (Page == EStratumMenuPage::Display)
		{
			PlanHDR();
			PlanPictures();
			PlanVideo();
		}
		for (const TCHAR* Name : { TEXT("FieldOfView"), TEXT("MouseSensitivity"), TEXT("MasterVolume"), TEXT("Vignette"), TEXT("Body"), TEXT("Brightness"), TEXT("Jump") })
		{
			if (FindLine(Name) != INDEX_NONE)
			{
				PlanLineDefault(Name);
			}
		}
		if (Page == EStratumMenuPage::Graphics)
		{
			PlanTogether(TEXT("DetailLevel"), TEXT("Particles"));
			PlanBenchmark();
			UE_LOG(LogStratum, Display, TEXT("MenuTest: the speed stands above it: '%s', %s"), *Menu.Model->GetSpeedText().ToString(), Check(!Menu.Model->GetSpeedText().IsEmpty()));
		}
		if (Page == EStratumMenuPage::Comfort)
		{
			PlanTogether(TEXT("MoveStyle"), TEXT("Turning"));
		}
		PlanDefaults();
		PlanLargeText(Page);
		// Back to where a player would be who opens the page.
		Then([this, Page] { Menu.Model->ShowPage(Page); });
	});
	Then([Mine]
	{
		UStratumUserSettings* Settings = UStratumUserSettings::Get();
		const UStratumUserSettings* Old = Mine->Get();
		Settings->FlatPicture = Old->FlatPicture;
		Settings->VRPicture = Old->VRPicture;
		Settings->FlatEdgeSamples = Old->FlatEdgeSamples;
		Settings->bTeleportMovement = Old->bTeleportMovement;
		Settings->bSnapTurn = Old->bSnapTurn;
		Settings->Vignette = Old->Vignette;
	}, 0.0);
}

void FStratumMenuTest::PlanLines()
{
	for (int32 Index = 0; Index < Menu.Model->GetEntries().Num(); ++Index)
	{
		if (!Line(Index).IsSelectable())
		{
			continue;
		}
		if (Line(Index).IsOption())
		{
			PlanOption(Index);
			if (Line(Index).HasList())
			{
				PlanList(Index);
			}
			else if (Line(Index).Kind != EStratumMenuKind::Slider)
			{
				PlanFlip(Index);
			}
		}
		// The key goes on to the next line, so in the end every line was reached that way.
		Then([this, Index]
		{
			const bool bThere = Menu.Model->GetSelected() == Index && !Menu.Model->IsOnTabs() && Menu.Widget->IsLineSeen(Index);
			if (!bThere)
			{
				UE_LOG(LogStratum, Display, TEXT("MenuTest: line %d instead of %d, seen %d, on tabs %d, locked %d, list %d, question %d"), Menu.Model->GetSelected(), Index,
					Menu.Widget->IsLineSeen(Index), Menu.Model->IsOnTabs(), Menu.Model->IsLocked(), Menu.Model->IsListOpen(), Menu.Model->GetQuestion() != nullptr);
			}
			if (!Line(Index).IsOption())
			{
				UE_LOG(LogStratum, Display, TEXT("MenuTest: '%s' can be selected, %s"), *Line(Index).Label.BuildSourceString(), Check(bThere && !Line(Index).GetHelp().IsEmpty()));
			}
			else if (!bThere || Line(Index).Help.Get().IsEmpty())
			{
				Fail(*FString::Printf(TEXT("'%s' was not selected, or has no text that explains it"), *Line(Index).Label.BuildSourceString()));
			}
			PressKey(EKeys::Down);
		});
	}
	Then([this]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: the tabs come after the last line, %s"), Check(Menu.Model->IsOnTabs()));
	});
}

void FStratumMenuTest::PlanHDR()
{
	const int32 Switch = FindLine(TEXT("HDR"));
	if (Line(Switch).IsStuck())
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: no HDR on this PC, its options stay locked: %s"), *Line(Switch).GetHelp().ToString());
		return;
	}
	// PlanLines went through its options while it was off. Now while it is on.
	CheckColors();
	Then([this, Switch] { Line(Switch).Set(1.0); }, 0.5);
	Then([this] { TakePicture(TEXT("HDR")); }, StratumMenuTest::PictureTime);
	for (const TCHAR* Name : { TEXT("HDRWhite"), TEXT("HDRPeak") })
	{
		const int32 Index = FindLine(Name);
		Then([this, Index]
		{
			Menu.Model->Select(Index);
			UE_LOG(LogStratum, Display, TEXT("MenuTest: '%s' can be used in HDR, %s, and has steps of 1 nit, %s"), *Line(Index).Label.BuildSourceString(), Check(!Line(Index).IsStuck()),
				Check(IsSame(Line(Index).KeyStep, 1.0) && IsSame(Line(Index).DragStep, 1.0)));
		});
		PlanOption(Index);
		PlanHold(Index);
	}
	Then([this, Switch]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: brightness is locked in HDR, %s"), Check(Line(FindLine(TEXT("Brightness"))).IsStuck()));
		Line(Switch).Set(0.0);
	}, 0.5);
}

void FStratumMenuTest::PlanOption(int32 Index)
{
	struct FMemo
	{
		double Old = 0.0;
		double OldPart = 0.0;
		double New = 0.0;
		int32 Direction = 1;
		bool bOk = true;
		FString Text;
	};
	const TSharedRef<FMemo> Memo = MakeShared<FMemo>();
	Then([this, Index, Memo]
	{
		Memo->Old = Line(Index).Get();
		Memo->OldPart = Line(Index).Kind == EStratumMenuKind::Slider ? Line(Index).GetPart() : 0.0;
	}, 0.0);

	for (int32 Input = 0; Input < static_cast<int32>(EInput::Num); ++Input)
	{
		const EInput With = static_cast<EInput>(Input);
		const TCHAR* const Name = StratumMenuTest::InputNames[Input];
		if (With == EInput::Arrows && Line(Index).Kind != EStratumMenuKind::Slider)
		{
			continue;
		}
		Then([this, Index, Memo, With]
		{
			Memo->Direction = 1;
			Use(With, Index, 1, Memo->OldPart + 0.25);
		});
		Then([this, Index, Memo]
		{
			Push = FVector2D::ZeroVector;
			if (IsSame(Line(Index).Get(), Memo->Old))
			{
				// At the end of a scale there is only the way back.
				Memo->Direction = -1;
			}
		}, 0.05);
		Then([this, Index, Memo, With]
		{
			if (Memo->Direction < 0)
			{
				Use(With, Index, -1, Memo->OldPart - 0.25);
			}
		});
		Then([this] { Push = FVector2D::ZeroVector; }, 0.05);
		Then([this, Index, Memo, With, Name]
		{
			Memo->New = Line(Index).Get();
			const FStratumMenuEntry& Entry = Line(Index);
			// What this PC can't do must not change either, and has to say why.
			bool bOk = Entry.IsStuck() ? IsSame(Memo->New, Memo->Old) && !Entry.WhyIdle.Get().IsEmpty() : !IsSame(Memo->New, Memo->Old) && IsInEffect(Entry);
			// One press is one step, and with an arrow the smallest there is.
			bOk &= Entry.Kind != EStratumMenuKind::Slider || With == EInput::Pointer || FMath::Abs(Memo->New - Memo->Old) <= (With == EInput::Arrows ? Entry.DragStep : Entry.KeyStep) + 0.01;
			Memo->bOk &= bOk;
			Memo->Text += FString::Printf(TEXT(", %s %s%s"), Name, *Line(Index).GetValueText().BuildSourceString(), bOk ? TEXT("") : TEXT(" (wrong)"));
			Use(With, Index, -Memo->Direction, Memo->OldPart);
		});
		Then([this] { Push = FVector2D::ZeroVector; }, 0.05);
		Then([this, Index, Memo, Name]
		{
			// The file may hold a number between two steps, so a slider only has to come back close to it.
			const FStratumMenuEntry& Entry = Line(Index);
			const double Off = FMath::Abs(Entry.Get() - Memo->Old);
			const bool bBack = Entry.Kind == EStratumMenuKind::Slider ? Off <= Entry.KeyStep + 0.01 : IsSame(Off, 0.0);
			if (!bBack || (!Entry.IsStuck() && IsSame(Entry.Get(), Memo->New)))
			{
				Memo->bOk = false;
				Memo->Text += FString::Printf(TEXT(" (%s does not go back)"), Name);
			}
			Entry.Set(Memo->Old);
		}, 0.05);
	}
	Then([this, Index, Memo]
	{
		const FStratumMenuEntry& Entry = Line(Index);
		UE_LOG(LogStratum, Display, TEXT("MenuTest: '%s' %s%s, %s"), *Entry.Label.BuildSourceString(), *Entry.GetValueText().BuildSourceString(), *Memo->Text,
			Check(Memo->bOk && IsSame(Entry.Get(), Memo->Old) && IsInEffect(Entry)));
	}, 0.0);
}

void FStratumMenuTest::PlanFlip(int32 Index)
{
	const TSharedRef<double> Old = MakeShared<double>(0.0);
	const TSharedRef<bool> bOk = MakeShared<bool>(true);
	Then([this, Index, Old] { *Old = Line(Index).Get(); }, 0.0);
	for (const EInput With : { EInput::Keyboard, EInput::Gamepad, EInput::Stick })
	{
		Then([this, With] { Accept(With); });
		Then([this, Index, With, Old, bOk]
		{
			*bOk &= IsSame(Line(Index).Get(), *Old) == Line(Index).IsStuck() && IsInEffect(Line(Index));
			Accept(With);
		});
		Then([this, Index, Old, bOk] { *bOk &= IsSame(Line(Index).Get(), *Old) && IsInEffect(Line(Index)); }, 0.0);
	}
	Then([this, Index, bOk]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: '%s' %s with Enter, A and E or a trigger, %s"), *Line(Index).Label.BuildSourceString(),
			Line(Index).IsStuck() ? TEXT("stays as it is") : TEXT("goes there and back"), Check(*bOk));
	}, 0.0);
}

void FStratumMenuTest::PlanList(int32 Index)
{
	struct FMemo
	{
		int32 Old = 0;
		int32 New = 0;
		EStratumMenuPage Page = EStratumMenuPage::General;
		bool bOk = true;
		FString Text;
	};
	const TSharedRef<FMemo> Memo = MakeShared<FMemo>();
	// Names what goes wrong, and with which kind of input
	const auto Look = [this, Memo](bool bOk, const TCHAR* Name, const TCHAR* What)
	{
		if (!bOk)
		{
			Memo->bOk = false;
			Memo->Text += FString::Printf(TEXT(" (%s: %s)"), Name, What);
		}
	};
	Then([this, Index, Memo]
	{
		Memo->Old = Line(Index).GetValueIndex();
		Memo->New = Memo->Old + (Line(Index).Values.IsValidIndex(Memo->Old + 1) ? 1 : -1);
		Memo->Page = Menu.Model->GetPage();
	}, 0.0);
	if (Line(Index).IsStuck())
	{
		Then([this] { Accept(EInput::Keyboard); });
		Then([this, Index]
		{
			UE_LOG(LogStratum, Display, TEXT("MenuTest: the list of '%s' stays closed while it is locked, %s"), *Line(Index).Label.BuildSourceString(), Check(!Menu.Model->IsListOpen()));
			Click(Menu.Widget->FindLine(Index, 0.5));
		});
		Then([this] { Check(!Menu.Model->IsListOpen()); }, 0.0);
		return;
	}
	for (const EInput With : { EInput::Keyboard, EInput::Gamepad, EInput::Stick })
	{
		const TCHAR* const Name = StratumMenuTest::InputNames[static_cast<int32>(With)];
		// The first time it is left without a change, the second time the value is taken.
		for (const bool bTake : { false, true })
		{
			Then([this, With] { Accept(With); });
			Then([this, Index, Memo, Look, With, Name]
			{
				Look(Menu.Model->GetListEntry() == &Line(Index) && Menu.Model->GetListSelected() == Memo->Old, Name, TEXT("does not open at its value"));
				Move(With, Memo->New - Memo->Old);
			});
			Then([this] { Push = FVector2D::ZeroVector; }, 0.05);
			Then([this, Index, Memo, Look, With, Name, bTake]
			{
				Look(Menu.Model->GetListSelected() == Memo->New && Menu.Widget->FindValue(Memo->New).IsSet(), Name, TEXT("does not move"));
				Look(Line(Index).GetValueIndex() == Memo->Old, Name, TEXT("changes too early"));
				bTake ? Accept(With) : GoBack(With);
			});
			Then([this, Index, Memo, Look, Name, bTake]
			{
				Look(!Menu.Model->IsListOpen() && Menu.IsOpen(), Name, TEXT("does not close"));
				Look(Line(Index).GetValueIndex() == (bTake ? Memo->New : Memo->Old) && IsInEffect(Line(Index)), Name, bTake ? TEXT("does not take the value") : TEXT("going back changes it"));
				Line(Index).Set(Line(Index).Values[Memo->Old]);
			}, 0.05);
		}
	}
	// PlanOption has taken values with the pointer. What is left is a press beside the list, here on a tab.
	Then([this, Index] { Click(Menu.Widget->FindLine(Index, 0.5)); });
	Then([this, Look]
	{
		Look(Menu.Model->IsListOpen(), TEXT("pointer"), TEXT("does not open"));
		TakePicture(FString::Printf(TEXT("List_%s"), *Menu.Model->GetListEntry()->Name.ToString()));
	}, StratumMenuTest::PictureTime);
	Then([this] { Click(Menu.Widget->FindTab(EStratumMenuPage::About)); });
	Then([this, Index, Memo, Look]
	{
		Look(!Menu.Model->IsListOpen() && Menu.Model->GetPage() == Memo->Page && Line(Index).GetValueIndex() == Memo->Old, TEXT("pointer"), TEXT("a press beside the list does not just close it"));
		UE_LOG(LogStratum, Display, TEXT("MenuTest: list of '%s' with %d values%s, %s"), *Line(Index).Label.BuildSourceString(), Line(Index).Values.Num(), *Memo->Text, Check(Memo->bOk));
	});
	PlanLongList(Index);
}

void FStratumMenuTest::PlanLongList(int32 Index)
{
	Then([this, Index]
	{
		Menu.Model->Select(Index);
		Accept(EInput::Keyboard);
	});
	Then([this, Index]
	{
		const int32 Last = Line(Index).Values.Num() - 1;
		if (!Menu.Widget->FindListArrow(true).IsSet())
		{
			// All of it can be seen.
			UE_LOG(LogStratum, Display, TEXT("MenuTest: the whole list can be seen, %s"), Check(Menu.Widget->FindValue(0).IsSet() && Menu.Widget->FindValue(Last).IsSet()));
			GoBack(EInput::Keyboard);
			return;
		}
		for (int32 Press = 0; Press < Last; ++Press)
		{
			Then([this] { PressKey(EKeys::Down); }, 0.02);
		}
		Then([this, Last]
		{
			UE_LOG(LogStratum, Display, TEXT("MenuTest: a long list follows the keys to its end, %s"), Check(Menu.Model->GetListSelected() == Last && Menu.Widget->FindValue(Last).IsSet()));
			for (int32 Turn = 0; Turn < Last; ++Turn)
			{
				Wheel(Menu.Widget->FindValue(Last).Get(FVector2D(0.5, 0.5)), 1.f);
			}
		});
		Then([this, Last]
		{
			UE_LOG(LogStratum, Display, TEXT("MenuTest: the wheel scrolls it back, %s"), Check(Menu.Widget->FindValue(0).IsSet() && !Menu.Widget->FindValue(Last).IsSet()));
			for (int32 Press = 0; Press < Last; ++Press)
			{
				Click(Menu.Widget->FindListArrow(false));
			}
		});
		// The wheel has selected what came under the mouse
		const TSharedRef<int32> Selected = MakeShared<int32>(INDEX_NONE);
		Then([this, Last, Selected]
		{
			UE_LOG(LogStratum, Display, TEXT("MenuTest: its arrows scroll it as well, %s"), Check(Menu.Model->IsListOpen() && Menu.Widget->FindValue(Last).IsSet()));
			*Selected = Menu.Model->GetListSelected();
			RightPush = 1.f;
		}, 0.5 + Last / 10.0);
		Then([this, Last, Selected]
		{
			RightPush = 0.f;
			UE_LOG(LogStratum, Display, TEXT("MenuTest: and so does the right stick, which selects nothing, %s"),
				Check(Menu.Model->IsListOpen() && Menu.Model->GetListSelected() == *Selected && Menu.Widget->FindValue(0).IsSet() && !Menu.Widget->FindValue(Last).IsSet()));
			GoBack(EInput::Keyboard);
		});
	});
}

void FStratumMenuTest::PlanHold(int32 Index)
{
	struct FMemo
	{
		double Old = 0.0;
		double Start = 0.0;
		bool bOk = true;
		FString Text;
	};
	const TSharedRef<FMemo> Memo = MakeShared<FMemo>();
	Then([this, Index, Memo]
	{
		Menu.Model->Select(Index);
		Memo->Old = Line(Index).Get();
	});
	for (const EInput With : { EInput::Keyboard, EInput::Gamepad, EInput::Stick, EInput::Arrows })
	{
		Then([this, Index, Memo, With]
		{
			Line(Index).Set(Line(Index).Min);
			Memo->Start = Time;
			Hold(With);
		}, 0.0);
		WaitFor([this, Index] { return IsSame(Line(Index).Get(), Line(Index).Max); }, StratumMenuTest::HoldTime);
		Then([this, Index, Memo, With]
		{
			LetGo();
			const bool bThere = IsSame(Line(Index).Get(), Line(Index).Max);
			Memo->bOk &= bThere;
			Memo->Text += FString::Printf(TEXT(", %s %.1f s%s"), StratumMenuTest::InputNames[static_cast<int32>(With)], Time - Memo->Start, bThere ? TEXT("") : TEXT(" (did not get there)"));
		});
	}
	// Let go in the middle, nothing may move any more
	Then([this, Index]
	{
		Line(Index).Set(Line(Index).Min);
		Hold(EInput::Arrows);
	}, 0.9);
	Then([this, Index, Memo]
	{
		LetGo();
		Memo->Start = Line(Index).Get();
	}, 0.7);
	Then([this, Index, Memo]
	{
		const bool bStops = Memo->Start > Line(Index).Min + Line(Index).DragStep && Memo->Start < Line(Index).Max && IsSame(Line(Index).Get(), Memo->Start);
		Memo->bOk &= bStops;
		Memo->Text += bStops ? TEXT(", stops when it is let go") : TEXT(", does not stop when it is let go");
		Line(Index).Set(Memo->Old);
		UE_LOG(LogStratum, Display, TEXT("MenuTest: '%s' held from end to end%s, %s"), *Line(Index).Label.BuildSourceString(), *Memo->Text, Check(Memo->bOk));
	});
}

void FStratumMenuTest::PlanVolumes()
{
	Then([this]
	{
		UStratumUserSettings* Settings = UStratumUserSettings::Get();
		const bool bHands = Menu.Surface->HasHands();
		FStratumVolumes& Mine = bHands ? Settings->VRVolumes : Settings->FlatVolumes;
		FStratumVolumes& Other = bHands ? Settings->FlatVolumes : Settings->VRVolumes;
		const FStratumVolumes OldMine = Mine;
		const FStratumVolumes OldOther = Other;
		bool bOk = true;
		for (const TCHAR* Name : { TEXT("MasterVolume"), TEXT("EffectsVolume"), TEXT("SurroundingsVolume"), TEXT("MusicVolume") })
		{
			const FStratumMenuEntry& Entry = Line(FindLine(Name));
			const FStratumVolumes Before = Mine;
			Entry.Set(Entry.Get() > 50.0 ? 35.0 : 65.0);
			bOk &= !(Mine == Before) && Other == OldOther && IsInEffect(Entry);
		}
		Mine = OldMine;
		Settings->ApplyVolumes();
		UE_LOG(LogStratum, Display, TEXT("MenuTest: the volumes of the %s stay as they are, %s"), bHands ? TEXT("screen") : TEXT("headset"), Check(bOk));

		// A file from before there were two sets, and one that already has them
		const FString File = FPaths::ProjectSavedDir() / TEXT("MenuTest/OldVolumes.ini");
		const FString Section = UStratumUserSettings::StaticClass()->GetPathName();
		FFileHelper::SaveStringToFile(FString::Printf(TEXT("[%s]\nMasterVolume=0.35\nMusicVolume=0.6\n"), *Section), *File);
		FStratumVolumes Read;
		const bool bRead = UStratumUserSettings::ReadOldVolumes(File, Read);
		GConfig->SetString(*Section, TEXT("FlatVolumes"), TEXT("(Master=0.5)"), File);
		FStratumVolumes Unread;
		const bool bAgain = UStratumUserSettings::ReadOldVolumes(File, Unread);
		GConfig->UnloadFile(File);
		UE_LOG(LogStratum, Display, TEXT("MenuTest: volumes of older versions are carried over once, %s"),
			Check(bRead && IsSame(Read.Master, 0.35) && IsSame(Read.Music, 0.6) && IsSame(Read.Effects, StratumDefaults::CategoryVolume) && !bAgain && Unread == FStratumVolumes()));

		// The mouse was counted in other steps
		const FString MouseFile = FPaths::ProjectSavedDir() / TEXT("MenuTest/OldMouse.ini");
		FFileHelper::SaveStringToFile(FString::Printf(TEXT("[%s]\nLookSensitivity=0.25\n"), *Section), *MouseFile);
		float Speed = 0.f;
		const bool bMouse = UStratumUserSettings::ReadOldMouseSpeed(MouseFile, Speed);
		GConfig->SetString(*Section, TEXT("MouseSpeed"), TEXT("2.0"), MouseFile);
		float Kept = 3.f;
		const bool bMouseAgain = UStratumUserSettings::ReadOldMouseSpeed(MouseFile, Kept);
		GConfig->UnloadFile(MouseFile);
		UE_LOG(LogStratum, Display, TEXT("MenuTest: the mouse speed of older versions is carried over once, %s"), Check(bMouse && IsSame(Speed, 1.0) && !bMouseAgain && IsSame(Kept, 3.0)));

		// There was only one way to always run
		const FString RunFile = FPaths::ProjectSavedDir() / TEXT("MenuTest/OldRun.ini");
		FFileHelper::SaveStringToFile(FString::Printf(TEXT("[%s]\nbAlwaysRun=True\n"), *Section), *RunFile);
		const bool bRun = UStratumUserSettings::ReadOldAlwaysRun(RunFile);
		GConfig->SetString(*Section, TEXT("FlatRunStyle"), TEXT("Hold"), RunFile);
		const bool bRunAgain = UStratumUserSettings::ReadOldAlwaysRun(RunFile);
		GConfig->UnloadFile(RunFile);
		UE_LOG(LogStratum, Display, TEXT("MenuTest: 'Always run' of older versions is carried over once, %s"), Check(bRun && !bRunAgain));
	});
}

void FStratumMenuTest::PlanLargeText(EStratumMenuPage Page)
{
	const TSharedRef<bool> bOld = MakeShared<bool>(false);
	const TSharedRef<int32> Unseen = MakeShared<int32>(0);
	bool UStratumUserSettings::* const Large = Menu.Surface->HasHands() ? &UStratumUserSettings::bLargeTextInVR : &UStratumUserSettings::bLargeText;
	Then([this, bOld, Large, Page]
	{
		*bOld = UStratumUserSettings::Get()->*Large;
		UStratumUserSettings::Get()->*Large = true;
		Menu.Model->ShowPage(Page);
	}, StratumMenuTest::PictureTime);
	Then([this, Page]
	{
		TakePicture(FStratumMenuModel::GetPageName(Page).BuildSourceString() + TEXT("_Large"));
	}, StratumMenuTest::PictureTime);
	for (int32 Index = 0; Index < Menu.Model->GetEntries().Num(); ++Index)
	{
		if (Line(Index).IsSelectable())
		{
			Then([this, Index, Unseen]
			{
				*Unseen += Menu.Model->GetSelected() == Index && Menu.Widget->IsLineSeen(Index) ? 0 : 1;
				PressKey(EKeys::Down);
			}, 0.05);
		}
	}
	Then([this, Page]
	{
		TakePicture(FStratumMenuModel::GetPageName(Page).BuildSourceString() + TEXT("_Large_End"));
	}, StratumMenuTest::PictureTime);
	Then([this, bOld, Unseen, Large]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: with large text every line can be seen while it is selected, %s"), Check(*Unseen == 0));
		if (!Menu.Surface->HasHands())
		{
			// Back to the first line, the wheel moves the lines and nothing else
			for (int32 Turn = 0; Turn < 20; ++Turn)
			{
				Wheel(FVector2D(0.5, 0.5), 1.f);
			}
		}
	});
	Then([this, bOld, Large]
	{
		if (!Menu.Surface->HasHands())
		{
			const int32 First = Menu.Model->GetEntries().IndexOfByPredicate([](const FStratumMenuEntry& Entry) { return Entry.IsSelectable(); });
			UE_LOG(LogStratum, Display, TEXT("MenuTest: the wheel scrolls the page back up, %s"), Check(Menu.Widget->IsLineSeen(First) && Menu.Model->IsOnTabs()));
		}
		PlanRoll([this, bOld, Large] { UStratumUserSettings::Get()->*Large = *bOld; });
	});
}

void FStratumMenuTest::PlanRoll(TFunction<void()> After)
{
	// The mouse wheel has just gone to the top. Without a mouse the page is still at its end.
	const float Way = Menu.Surface->HasHands() ? 1.f : -1.f;
	const int32 First = Menu.Model->GetEntries().IndexOfByPredicate([](const FStratumMenuEntry& Entry) { return Entry.IsSelectable(); });
	const int32 Last = Menu.Model->GetEntries().FindLastByPredicate([](const FStratumMenuEntry& Entry) { return Entry.IsSelectable(); });
	if (Menu.Widget->IsLineSeen(First) && Menu.Widget->IsLineSeen(Last))
	{
		After();
		return;
	}
	const TSharedRef<TArray<double>> Values = MakeShared<TArray<double>>(ReadValues());
	Then([this, Way] { RightPush = Way; }, 1.5);
	Then([this, Way, First, Last, Values, After]
	{
		RightPush = 0.f;
		UE_LOG(LogStratum, Display, TEXT("MenuTest: the right stick scrolls the page %s and changes nothing else, %s"), Way > 0.f ? TEXT("up") : TEXT("down"),
			Check(Menu.Widget->IsLineSeen(Way > 0.f ? First : Last) && !Menu.Widget->IsLineSeen(Way > 0.f ? Last : First) && Menu.Model->IsOnTabs() && *Values == ReadValues()));
		After();
	});
}

TArray<double> FStratumMenuTest::ReadValues() const
{
	TArray<double> Values;
	for (const FStratumMenuEntry& Entry : Menu.Model->GetEntries())
	{
		Values.Add(Entry.Get ? Entry.Get() : 0.0);
	}
	return Values;
}

void FStratumMenuTest::PlanLineDefault(FName Name)
{
	struct FMemo
	{
		double Old = 0.0;
		FKey OldKey;
		bool bOk = true;
		FString Text;
	};
	const TSharedRef<FMemo> Memo = MakeShared<FMemo>();
	const int32 Index = FindLine(Name);
	const TSharedPtr<FStratumKeyBindings> Keys = Menu.Keys;
	const bool bKey = Line(Index).Kind == EStratumMenuKind::Keys;
	Then([this, Index, Memo, bKey, Keys, Name]
	{
		Menu.Model->Select(Index);
		Memo->Old = bKey ? 0.0 : Line(Index).Get();
		Memo->OldKey = bKey ? Keys->GetKey(Name) : FKey();
	});
	for (const EInput With : { EInput::Keyboard, EInput::Gamepad, EInput::Stick, EInput::Pointer })
	{
		Then([this, Index, bKey, Keys, Name]
		{
			if (bKey)
			{
				Keys->SetKey(Name, EKeys::P);
				Menu.Model->SelectColumn(false);
			}
			else
			{
				const FStratumMenuEntry& Entry = Line(Index);
				const double First = Entry.Kind == EStratumMenuKind::Slider ? Entry.Min : Entry.Values[0];
				Entry.Set(IsSame(First, Entry.Default.GetValue()) ? (Entry.Kind == EStratumMenuKind::Slider ? Entry.Max : Entry.Values.Last()) : First);
			}
		}, 0.05);
		Then([this, Index, Memo, With, bKey, Name]
		{
			if (With == EInput::Keyboard)
			{
				TakePicture(TEXT("Changed_") + Name.ToString());
			}
			// The button is only named while there is something to set back.
			const bool bNamed = Menu.Model->GetHints().ContainsByPredicate([](const FStratumMenuHint& Hint) { return Hint.What.EqualTo(NSLOCTEXT("StratumMenu", "HintDefault", "Default")); });
			Memo->bOk &= Menu.Model->IsChanged(Index) && bNamed;
		}, With == EInput::Keyboard ? StratumMenuTest::PictureTime : 0.05);
		Then([this, Index, With]
		{
			const TOptional<FVector2D> Place = Menu.Widget->FindLine(Index, 0.2);
			if (With == EInput::Keyboard || (With == EInput::Pointer && Menu.Surface->HasHands()))
			{
				PressKey(EKeys::BackSpace);
			}
			else if (With == EInput::Gamepad)
			{
				PressKey(EKeys::Gamepad_FaceButton_Left);
			}
			else if (With == EInput::Stick)
			{
				// The button A of a hand is an action and not a key
				Menu.OnLineDefault();
			}
			else if (Place.IsSet())
			{
				PointerDown(Place.GetValue(), EKeys::RightMouseButton);
			}
		});
		Then([this, Index, Memo, With, bKey, Keys, Name]
		{
			const bool bBack = bKey ? Keys->GetKey(Name) == Keys->GetDefaultKey(Name) : IsSame(Line(Index).Get(), Line(Index).Default.GetValue());
			Memo->bOk &= bBack && !Menu.Model->GetQuestion() && (bKey || IsInEffect(Line(Index)));
			Memo->Text += bBack ? TEXT("") : FString::Printf(TEXT(" (not with %s)"), StratumMenuTest::InputNames[static_cast<int32>(With)]);
		}, 0.0);
	}
	Then([this, Index, Memo, bKey, Keys, Name]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: only '%s' goes back to its default%s, %s"), *Line(Index).Label.BuildSourceString(), *Memo->Text, Check(Memo->bOk));
		bKey ? Keys->SetKey(Name, Memo->OldKey) : Line(Index).Set(Memo->Old);
	});
}

void FStratumMenuTest::PlanTogether(FName Name, FName Part)
{
	const int32 All = FindLine(Name);
	const int32 One = FindLine(Part);
	const double Old = Line(All).Get();
	const double OldPart = Line(One).Get();
	Line(All).Set(0.0);
	const bool bMoved = IsSame(Line(All).Get(), 0.0);
	Line(One).Set(IsSame(Line(One).Get(), Line(One).Values[0]) ? Line(One).Values.Last() : Line(One).Values[0]);
	const FString Mixed = Line(All).GetValueText().BuildSourceString();
	const bool bOwn = !Line(All).HasValue(Line(All).GetValueIndex());
	Line(All).Set(Old);
	UE_LOG(LogStratum, Display, TEXT("MenuTest: '%s' sets others, %s, is '%s' once one of them was changed, %s, and sets them back, %s"), *Line(All).Label.BuildSourceString(), Check(bMoved), *Mixed, Check(bOwn),
		Check(IsSame(Line(All).Get(), Old) && IsSame(Line(One).Get(), OldPart)));
}

void FStratumMenuTest::PlanStartOver()
{
	// The test runs without saving, so only the question itself can be looked at. Tools/run_over_check.sh does the rest.
	for (const bool bEscape : { false, true })
	{
		Then([this]
		{
			Menu.Model->Select(FindLine(TEXT("StartOver")));
			PressKey(EKeys::Enter);
		}, StratumMenuTest::PictureTime);
		Then([this, bEscape]
		{
			const FStratumMenuQuestion* Question = Menu.Model->GetQuestion();
			UE_LOG(LogStratum, Display, TEXT("MenuTest: starting over asks first, and 'Not now' is selected, %s"), Check(Question && Question->Answers.Num() == 2 && Question->Selected == 0 && Question->Fallback == 0));
			TakePicture(TEXT("StartOver"));
			PressKey(bEscape ? EKeys::Escape : EKeys::Enter);
		}, 0.3);
		Then([this] { UE_LOG(LogStratum, Display, TEXT("MenuTest: and then nothing happens, %s"), Check(!Menu.Model->GetQuestion() && Menu.After == UStratumMenu::EAfter::Nothing)); });
	}
	Then([this] { Menu.Model->ShowPage(EStratumMenuPage::General); });
}

void FStratumMenuTest::PlanPictures()
{
	const auto Open = [this]
	{
		Then([this]
		{
			Menu.Model->ShowPage(EStratumMenuPage::Display);
			Menu.Model->Select(FindLine(TEXT("SetBrightness")));
			PressKey(EKeys::Enter);
		}, 0.5);
	};
	const auto IsBack = [this](const TCHAR* How)
	{
		Then([this, How]
		{
			const UStratumGraphics* Graphics = Menu.GetWorld()->GetSubsystem<UStratumGraphics>();
			UE_LOG(LogStratum, Display, TEXT("MenuTest: %s leads back from the pictures, %s"), How,
				Check(Menu.IsOpen() && Menu.Model->GetPage() == EStratumMenuPage::Display && Menu.Model->GetSelected() == FindLine(TEXT("SetBrightness")) && !Graphics->IsShowingPictures()));
		});
	};
	Open();
	Then([this]
	{
		const UStratumGraphics* Graphics = Menu.GetWorld()->GetSubsystem<UStratumGraphics>();
		const bool bOpen = Menu.Model->GetPage() == EStratumMenuPage::Brightness;
		UE_LOG(LogStratum, Display, TEXT("MenuTest: the page with two pictures opens and shows them, %s"), Check(bOpen && Menu.Model->GetTab() == EStratumMenuPage::Display && Graphics->IsShowingPictures()));
		if (bOpen)
		{
			TakePicture(TEXT("Brightness"));
			Menu.Model->Select(FindLine(TEXT("Exposure")));
			PlanOption(FindLine(TEXT("Exposure")));
		}
	}, StratumMenuTest::PictureTime);
	Then([this] { PressKey(EKeys::Escape); }, 0.3);
	IsBack(TEXT("Escape"));
	Open();
	Then([this] { PressKey(EKeys::Gamepad_FaceButton_Right); }, 0.3);
	IsBack(TEXT("B"));
	Open();
	Then([this]
	{
		Menu.Model->Select(FindLine(TEXT("Done")));
		PressKey(EKeys::Enter);
	}, 0.3);
	IsBack(TEXT("Done"));
	Open();
	Then([this] { PressKey(EKeys::PageDown); }, 0.3);
	Then([this]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: from the pictures Page Down opens the next tab, %s"), Check(Menu.Model->GetPage() == EStratumMenuPage::Graphics));
		Menu.Model->ShowPage(EStratumMenuPage::Display);
	}, 0.3);
}

void FStratumMenuTest::PlanBenchmark()
{
	const auto Open = [this]
	{
		Then([this]
		{
			Menu.Model->ShowPage(EStratumMenuPage::Graphics);
			Menu.Model->Select(FindLine(TEXT("Benchmark")));
			PressKey(EKeys::Enter);
		}, 0.5);
	};
	const auto SetResult = [this](bool bResult)
	{
		UStratumUserSettings* Settings = UStratumUserSettings::Get();
		FStratumBenchmarks& Runs = Menu.Surface->HasHands() ? Settings->VRBenchmarks : Settings->FlatBenchmarks;
		Runs = FStratumBenchmarks();
		if (bResult)
		{
			for (const TCHAR* Name : { TEXT("Lamps"), TEXT("Water"), TEXT("View"), TEXT("Corridor") })
			{
				FStratumBenchmarkPart& Room = Runs.Last.Rooms.AddDefaulted_GetRef();
				Room.Room = Name;
				Room.Pictures = 1500;
				Room.Average = 8.f;
				Room.Most = 10.f;
				Room.Nearly = 12.f;
				Room.Card = 7.f;
				Room.Processor = 3.f;
			}
			Runs.Last.All = Runs.Last.Rooms[0];
			Runs.Last.Width = 2560;
			Runs.Last.Height = 1440;
			Runs.Last.Detail = static_cast<int32>(EStratumDetail::High);
			Runs.Last.Missed = 12;
			Runs.Before = Runs.Last;
		}
	};
	const TSharedRef<TPair<FStratumBenchmarks, FStratumBenchmarks>> Mine = MakeShared<TPair<FStratumBenchmarks, FStratumBenchmarks>>(UStratumUserSettings::Get()->FlatBenchmarks, UStratumUserSettings::Get()->VRBenchmarks);
	Then([SetResult] { SetResult(false); });
	Open();
	Then([this]
	{
		const FStratumMenuEntry* Entry = Menu.Model->GetSelectedEntry();
		UE_LOG(LogStratum, Display, TEXT("MenuTest: the benchmark opens and nothing was measured yet, %s"),
			Check(Menu.Model->GetPage() == EStratumMenuPage::Benchmark && Menu.Model->GetTab() == EStratumMenuPage::Graphics && Entry && Entry->Name == TEXT("RunBenchmark")));
		TakePicture(TEXT("BenchmarkEmpty"));
		// The first press only asks, because it leads out of the game
		PressKey(EKeys::Enter);
	}, StratumMenuTest::PictureTime);
	Then([this]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: it asks before it leaves the game, %s"), Check(Menu.IsOpen() && Menu.Model->IsConfirming(FindLine(TEXT("RunBenchmark")))));
		PressKey(EKeys::Escape);
	}, 0.3);
	Then([this, SetResult]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: Escape leads back from the benchmark, %s"),
			Check(Menu.IsOpen() && Menu.Model->GetPage() == EStratumMenuPage::Graphics && Menu.Model->GetSelected() == FindLine(TEXT("Benchmark"))));
		SetResult(true);
	}, 0.3);
	Open();
	Then([this] { TakePicture(TEXT("Benchmark")); }, StratumMenuTest::PictureTime);
	Then([this]
	{
		// The slowest 1 in 100 took 12 ms, 5 in 100 took 10, and on average it was 8
		const TPair<double, const TCHAR*> Goals[] = { { 72.0, TEXT("Reached") }, { 90.0, TEXT("Reached, with short dips") }, { 120.0, TEXT("Only on average") }, { 144.0, TEXT("Not reached") } };
		const FStratumMenuEntry* const Verdict = Menu.Model->GetEntries().FindByPredicate([](const FStratumMenuEntry& Entry) { return Entry.Kind == EStratumMenuKind::Fact; });
		FStratumBenchmarks& Runs = Menu.Surface->HasHands() ? UStratumUserSettings::Get()->VRBenchmarks : UStratumUserSettings::Get()->FlatBenchmarks;
		for (const TPair<double, const TCHAR*>& Goal : Goals)
		{
			Runs.Goal = FMath::RoundToInt32(Goal.Key);
			const FString Says = Verdict ? Verdict->Fact.Get().BuildSourceString() : FString();
			UE_LOG(LogStratum, Display, TEXT("MenuTest: %d fps are '%s', %s"), Runs.Goal, *Says, Check(Says == Goal.Value));
		}
		Menu.Model->Select(FindLine(TEXT("BenchmarkGoal")));
		PlanOption(FindLine(TEXT("BenchmarkGoal")));
	});
	Then([this]
	{
		// A headset has to be warned before its view flies away, and only a headset
		const int32 Dark = FindLine(TEXT("DarkBenchmark"));
		const bool bWarns = Menu.Model->GetEntries().ContainsByPredicate([](const FStratumMenuEntry& Entry) { return Entry.Kind == EStratumMenuKind::Note && Entry.Label.BuildSourceString().Contains(TEXT("does not follow your head")); });
		UE_LOG(LogStratum, Display, TEXT("MenuTest: the page %s of the flight, %s"), bWarns ? TEXT("warns") : TEXT("does not warn"), Check(bWarns == Menu.Surface->HasHands() && bWarns == (Dark != INDEX_NONE)));
		if (Dark != INDEX_NONE)
		{
			Menu.Model->Select(Dark);
			PlanFlip(Dark);
		}
	});
	Then([this, Mine]
	{
		UStratumUserSettings::Get()->FlatBenchmarks = Mine->Key;
		UStratumUserSettings::Get()->VRBenchmarks = Mine->Value;
		Menu.Model->ShowPage(EStratumMenuPage::Graphics);
	}, 0.3);
}

void FStratumMenuTest::PlanRun()
{
	const auto IsFlying = [this]
	{
		const UStratumBenchmarkRun* Run = Menu.GetWorld()->GetSubsystem<UStratumBenchmarkRun>();
		return Run && Run->IsRunning() && !Menu.IsOpen() && Menu.Player->IsHidden() && Menu.Controller->GetViewTarget() != Menu.Player.Get();
	};
	const auto IsBack = [this]
	{
		const UStratumBenchmarkRun* Run = Menu.GetWorld()->GetSubsystem<UStratumBenchmarkRun>();
		return Run && !Run->IsRunning() && Menu.IsOpen() && Menu.Model->GetPage() == EStratumMenuPage::Benchmark && !Menu.Player->IsHidden() && Menu.Controller->GetViewTarget() == Menu.Player.Get();
	};
	const TSharedRef<double> Before = MakeShared<double>(0.0);
	WaitFor(IsFlying, 60.0);
	Then([this, IsFlying]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: the benchmark flies without a body, %s"), Check(IsFlying()));
	}, 2.5);
	Then([this]
	{
		TakePicture(TEXT("BenchmarkFlight"));
	}, StratumMenuTest::PictureTime);
	Then([this]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: the key for the menu works on the flight, %s"), Check(Menu.Player->InputEnabled()));
		Menu.Player->OnMenu.Broadcast();
	}, 1.5);
	Then([this, IsBack]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: it stops the benchmark and opens the page, t.MaxFPS is %.0f, %s"), ReadVariable(TEXT("t.MaxFPS")), Check(IsBack()));
		TakePicture(TEXT("BenchmarkStopped"));
	}, StratumMenuTest::PictureTime);
	Then([this, Before]
	{
		*Before = FPlatformTime::Seconds();
		Menu.Model->Select(FindLine(TEXT("RunBenchmark")));
		PressKey(EKeys::Enter);
	}, 0.5);
	Then([this]
	{
		// A headset asks once more
		if (Menu.IsOpen() && Menu.Model->IsConfirming(FindLine(TEXT("RunBenchmark"))))
		{
			PressKey(EKeys::Enter);
		}
	}, 1.5);
	Then([this, IsFlying]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: it starts again from the page, %s"), Check(IsFlying()));
	});
	WaitFor(IsBack, 180.0);
	Then([this, IsBack, Before]
	{
		const UStratumUserSettings* Settings = UStratumUserSettings::Get();
		const FStratumBenchmarkResult& Last = (Menu.Player->HasFixedPace() ? Settings->VRBenchmarks : Settings->FlatBenchmarks).Last;
		UE_LOG(LogStratum, Display, TEXT("MenuTest: the result came after %.0f s with %d rooms and %d pictures, %s"), FPlatformTime::Seconds() - *Before, Last.Rooms.Num(), Last.All.Pictures,
			Check(IsBack() && Last.IsSet() && Last.Rooms.Num() == 4));
	}, 1.5);
	Then([this] { TakePicture(TEXT("BenchmarkDone")); }, StratumMenuTest::PictureTime);
	Then([this]
	{
		StratumMenuTest::bCameFromBenchmark = true;
		Menu.Model->Select(FindLine(TEXT("LeaveBenchmark")));
		PressKey(EKeys::Enter);
	}, 60.0);
	Then([this] { Fail(TEXT("the way back to the game does not work")); });
}

void FStratumMenuTest::PlanHints()
{
	const auto Look = [this](const TCHAR* What, EStratumMenuDevice Device)
	{
		Then([this, What, Device]
		{
			const TArray<FStratumMenuHint> Hints = Menu.Model->GetHints();
			FString Text;
			for (const FStratumMenuHint& Hint : Hints)
			{
				Text += FString::Printf(TEXT(" [%s] %s"), *Hint.Button.BuildSourceString(), *Hint.What.BuildSourceString());
			}
			UE_LOG(LogStratum, Display, TEXT("MenuTest: after %s the hints are%s, %s"), What, *Text, Check(Menu.Model->GetDevice() == Device && Hints.Num() >= 2));
		});
	};
	const bool bHands = Menu.Surface->HasHands();
	Then([this] { PressKey(EKeys::Gamepad_DPad_Down); });
	Look(TEXT("a gamepad"), bHands ? EStratumMenuDevice::Hands : EStratumMenuDevice::Gamepad);
	Then([this] { TakePicture(TEXT("Hints_Gamepad")); }, StratumMenuTest::PictureTime);
	Then([this] { PressKey(EKeys::Up); });
	Look(TEXT("a key"), bHands ? EStratumMenuDevice::Hands : EStratumMenuDevice::Keyboard);
	Then([this] { Menu.Model->ShowPage(EStratumMenuPage::General); });
}

void FStratumMenuTest::PlanHowToMove()
{
	const TSharedRef<TStrongObjectPtr<UStratumUserSettings>> Mine = MakeShared<TStrongObjectPtr<UStratumUserSettings>>(DuplicateObject(UStratumUserSettings::Get(), GetTransientPackage()));
	Then([] { UStratumUserSettings::Get()->SetMoveStyle(EStratumMoveStyle::Free); });
	for (const bool bAnswer : { false, true })
	{
		Then([this] { Menu.WelcomeAt = 0.1; });
		WaitFor([this] { return Menu.IsListening(); }, 4.0);
		Then([this, bAnswer]
		{
			const FStratumMenuQuestion* Question = Menu.IsOpen() ? Menu.Model->GetQuestion() : nullptr;
			UE_LOG(LogStratum, Display, TEXT("MenuTest: a new player is asked how to move, %s"), Check(Question && Question->Answers.Num() == 3 && Question->Selected == 1));
			bGiveUp = !Question;
			if (Question)
			{
				TakePicture(TEXT("HowToMove"));
			}
		}, StratumMenuTest::PictureTime);
		Then([this, bAnswer]
		{
			if (bAnswer)
			{
				Click(Menu.Widget->FindAnswer(0));
			}
			else
			{
				PressKey(EKeys::Escape);
			}
		}, 0.5);
		Then([this, bAnswer]
		{
			const EStratumMoveStyle Now = UStratumUserSettings::Get()->GetMoveStyle();
			UE_LOG(LogStratum, Display, TEXT("MenuTest: %s, and the menu closes, %s"), bAnswer ? TEXT("the answer counts") : TEXT("without an answer it is the normal way"),
				Check(!Menu.IsOpen() && Now == (bAnswer ? EStratumMoveStyle::Calm : EStratumMoveStyle::Normal) && UStratumUserSettings::Get()->bAskedHowToMove && Menu.WelcomeAt == 0.0));
		});
	}
	Then([Mine]
	{
		UStratumUserSettings* Settings = UStratumUserSettings::Get();
		Settings->bTeleportMovement = Mine->Get()->bTeleportMovement;
		Settings->bSnapTurn = Mine->Get()->bSnapTurn;
		Settings->Vignette = Mine->Get()->Vignette;
		Settings->bAskedHowToMove = Mine->Get()->bAskedHowToMove;
	});
}

void FStratumMenuTest::PlanHint()
{
	for (const bool bPad : { true, false })
	{
		Then([this, bPad]
		{
			UStratumUserSettings::Get()->bFoundMenu = false;
			Menu.WelcomeAt = 0.1;
			Menu.bGamepad = bPad;
		});
		WaitFor([this] { return Menu.Hint.IsValid() && Menu.Hint->GetRenderOpacity() >= 1.f; }, 4.0);
		Then([this, bPad]
		{
			const bool bSeen = Menu.Hint.IsValid() && Menu.Hint->GetRenderOpacity() >= 1.f && !Menu.IsOpen();
			UE_LOG(LogStratum, Display, TEXT("MenuTest: a new player reads how the menu opens, %s"), Check(bSeen && FStratumKeyBindings(*Menu.Controller).GetMenuKeyOfPad().IsGamepadKey()));
			TakePicture(bPad ? TEXT("Hint_Gamepad") : TEXT("Hint"));
		}, StratumMenuTest::PictureTime);
		if (bPad)
		{
			WaitFor([this] { return !Menu.Hint.IsValid(); }, SStratumMenuHint::ShowTime + 2.0);
			Then([this] { UE_LOG(LogStratum, Display, TEXT("MenuTest: it goes away by itself, %s"), Check(!Menu.Hint.IsValid() && !UStratumUserSettings::Get()->bFoundMenu)); });
			continue;
		}
		Then([this] { PressKey(EKeys::Escape); }, 0.5);
		Then([this]
		{
			UE_LOG(LogStratum, Display, TEXT("MenuTest: it goes away as soon as the menu opens, and does not come again, %s"),
				Check(Menu.IsOpen() && !Menu.Hint.IsValid() && UStratumUserSettings::Get()->bFoundMenu));
			PressKey(EKeys::Escape);
		}, 0.5);
	}
}

void FStratumMenuTest::CheckColors()
{
	// The way of a color in the packaged game: 8 bits on the sRGB curve up to the graphics card, linear again there, and then nits on the PQ curve in the colors of Rec. 2020.
	const FStratumMenuColors Normal;
	int32 Worst = 0;
	for (const float White : { 80.f, 200.f, 400.f })
	{
		for (const FLinearColor& Color : { Normal.SolidPanel, Normal.Rule, Normal.Text, Normal.BrightText, Normal.HelpText, Normal.QuietText, Normal.DimText, Normal.Accent })
		{
			const FLinearColor Sent(FStratumMenuColors::Convert(Color, EStratumMenuTarget::HDR, White).ToFColor(true));
			const FColor Seen = FStratumMenuColors::ConvertBack(Sent, EStratumMenuTarget::HDR, White).ToFColor(true);
			const FColor Meant = Color.ToFColor(true);
			Worst = FMath::Max3(Worst, FMath::Abs(Seen.R - Meant.R), FMath::Max(FMath::Abs(Seen.G - Meant.G), FMath::Abs(Seen.B - Meant.B)));
		}
	}
	UE_LOG(LogStratum, Display, TEXT("MenuTest: in HDR the colors of the menu are at most %d of 255 off, %s"), Worst, Check(Worst <= 6));
}

void FStratumMenuTest::PlanDefaults()
{
	const int32 Index = FindLine(TEXT("Defaults"));
	if (Index == INDEX_NONE)
	{
		return;
	}
	const TSharedRef<TMap<int32, double>> Old = MakeShared<TMap<int32, double>>();
	Then([this, Index, Old]
	{
		for (int32 Other = 0; Other < Menu.Model->GetEntries().Num(); ++Other)
		{
			const FStratumMenuEntry& Entry = Line(Other);
			if (Entry.IsOption() && Entry.Default.IsSet())
			{
				Old->Add(Other, Entry.Get());
				const bool bSlider = Entry.Kind == EStratumMenuKind::Slider;
				const double First = bSlider ? Entry.Min : Entry.Values[0];
				const double Last = bSlider ? Entry.Max : Entry.Values.Last();
				Entry.Set(IsSame(First, Entry.Default.GetValue()) ? Last : First);
			}
		}
		Menu.Model->Select(Index);
		PressKey(EKeys::Enter);
	}, 0.2);
	Then([this, Index]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: defaults ask first, %s"), Check(Menu.Model->IsConfirming(Index)));
		PressKey(EKeys::Enter);
	}, 0.2);
	Then([this, Old]
	{
		bool bAll = true;
		for (const TPair<int32, double>& Pair : *Old)
		{
			const FStratumMenuEntry& Entry = Line(Pair.Key);
			bAll &= IsSame(Entry.Get(), Entry.Default.GetValue()) && IsInEffect(Entry);
			Entry.Set(Pair.Value);
		}
		const TSharedPtr<FStratumKeyBindings> Keys = Menu.Keys;
		if (Menu.Model->GetPage() == EStratumMenuPage::Controls && Keys.IsValid())
		{
			for (const TPair<FName, FKey>& Pair : OldKeys)
			{
				bAll &= Keys->GetKey(Pair.Key) == Keys->GetDefaultKey(Pair.Key);
				Keys->SetKey(Pair.Key, Pair.Value);
			}
		}
		UE_LOG(LogStratum, Display, TEXT("MenuTest: page '%s' goes back to its defaults, %s"), *FStratumMenuModel::GetPageName(Menu.Model->GetPage()).BuildSourceString(), Check(bAll));
	}, 0.2);
}

void FStratumMenuTest::PlanAsk(FName Keyboard, bool bGamepad)
{
	Then([this, Keyboard, bGamepad]
	{
		Menu.Model->Select(FindLine(Keyboard));
		PressKey(bGamepad ? EKeys::Right : EKeys::Left);
	});
	Then([this, bGamepad] { PressKey(bGamepad ? EKeys::Gamepad_FaceButton_Bottom : EKeys::Enter); }, StratumMenuTest::AskTime);
}

void FStratumMenuTest::PlanKeys()
{
	const TSharedPtr<FStratumKeyBindings> Keys = Menu.Keys;
	if (!Keys.IsValid() || !Keys->IsAvailable())
	{
		Fail(TEXT("the input assets don't name their keys. Run Tools/Editor/create_input.py"));
		return;
	}
	OldKeys.Reset();
	for (const FStratumKeyRow& Row : FStratumKeyBindings::GetRows())
	{
		for (const FName Name : { Row.Keyboard, Row.Gamepad })
		{
			if (!Name.IsNone())
			{
				OldKeys.Add(Name, Keys->GetKey(Name));
				if (!Keys->GetKey(Name).IsValid())
				{
					Fail(*FString::Printf(TEXT("there is no key for %s"), *Name.ToString()));
				}
			}
		}
	}

	// From here on every key is known, whatever the player has chosen.
	Then([Keys] { Keys->ResetAll(); });
	const auto IsAsking = [this] { return Menu.Model->GetQuestion() && !Menu.Model->GetQuestion()->KeyFor.IsNone(); };
	const auto IsOffering = [this] { return Menu.Model->GetQuestion() && Menu.Model->GetQuestion()->KeyFor.IsNone() && Menu.Model->GetQuestion()->Answers.Num() == 2; };

	PlanAsk(TEXT("Jump"), false);
	Then([this, IsAsking]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: asks for a new key, %s"), Check(IsAsking()));
		TakePicture(TEXT("Key"));
	}, StratumMenuTest::PictureTime);
	Then([this] { PressKey(EKeys::G); }, 0.3);
	Then([this, Keys]
	{
		const UStratumInputSet* Set = UStratumSettings::GetInputSet();
		const UEnhancedInputLocalPlayerSubsystem* Input = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(Menu.Controller->GetLocalPlayer());
		const TArray<FKey> Used = Set && Input ? Input->QueryKeysMappedToAction(Set->Jump) : TArray<FKey>();
		UE_LOG(LogStratum, Display, TEXT("MenuTest: jump is on '%s', %s. The game listens to it, %s"), *FStratumKeyBindings::GetKeyText(Keys->GetKey(TEXT("Jump"))).ToString(),
			Check(Keys->GetKey(TEXT("Jump")) == EKeys::G && !Menu.Model->GetQuestion()), Check(Used.Contains(EKeys::G) && !Used.Contains(EKeys::SpaceBar)));
	});

	// A key that is already in use, first without and then with the swap.
	PlanAsk(TEXT("Jump"), false);
	Then([this] { PressKey(EKeys::F); }, 0.3);
	Then([this, IsOffering]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: warns about a key that is used twice, %s"), Check(IsOffering()));
		TakePicture(TEXT("Swap"));
	}, StratumMenuTest::PictureTime);
	Then([this] { PressKey(EKeys::Escape); }, 0.2);
	Then([this, Keys]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: cancel changes nothing, %s"),
			Check(!Menu.Model->GetQuestion() && Keys->GetKey(TEXT("Jump")) == EKeys::G && Keys->GetKey(TEXT("Lamp")) == EKeys::F));
	});
	PlanAsk(TEXT("Jump"), false);
	Then([this] { PressKey(EKeys::F); }, 0.3);
	Then([this] { Click(Menu.Widget->FindAnswer(1)); }, 0.2);
	Then([this, Keys]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: jump and lamp swapped, %s"),
			Check(!Menu.Model->GetQuestion() && Keys->GetKey(TEXT("Jump")) == EKeys::F && Keys->GetKey(TEXT("Lamp")) == EKeys::G));
	});

	// The gamepad has its own button for the same thing.
	PlanAsk(TEXT("Jump"), true);
	Then([this] { PressKey(EKeys::K); }, 0.2);
	Then([this, IsAsking]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: a key is not a button of the gamepad, %s"), Check(IsAsking()));
		PressKey(EKeys::Gamepad_LeftTrigger);
	}, 0.2);
	Then([this, Keys]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: jump is on '%s' of the gamepad, %s"), *FStratumKeyBindings::GetKeyText(Keys->GetKey(TEXT("Jump_Pad"))).ToString(),
			Check(Keys->GetKey(TEXT("Jump_Pad")) == EKeys::Gamepad_LeftTrigger && Keys->GetKey(TEXT("Jump")) == EKeys::F));
	});

	// Nobody can lock himself out of the menu, and Escape is never a new key.
	PlanAsk(TEXT("Menu"), false);
	Then([this] { PressKey(EKeys::SpaceBar); }, 0.2);
	Then([this, IsAsking]
	{
		// The question names the key, so this also shows that the key arrived.
		const bool bNamed = IsAsking() && Menu.Model->GetQuestion()->Text.ToString().Contains(FStratumKeyBindings::GetKeyText(EKeys::SpaceBar).ToString());
		UE_LOG(LogStratum, Display, TEXT("MenuTest: the menu refuses a key that it uses itself, %s"), Check(bNamed));
		PressKey(EKeys::Escape);
	}, 0.2);
	Then([this, Keys]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: Escape only cancels, %s"), Check(!Menu.Model->GetQuestion() && Keys->GetKey(TEXT("Menu")) == EKeys::Tab));
		// An open question would let everything after this fail as well.
		Menu.Model->Finish();
	});

	Then([this] { Click(Menu.Widget->FindLine(FindLine(TEXT("Use_Second")), 0.0)); }, StratumMenuTest::AskTime);
	Then([this] { PointerDown(FVector2D(0.5, 0.05), EKeys::MiddleMouseButton); }, 0.2);
	Then([this, Keys]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: use is on '%s', %s"), *FStratumKeyBindings::GetKeyText(Keys->GetKey(TEXT("Use_Second"))).ToString(),
			Check(Keys->GetKey(TEXT("Use_Second")) == EKeys::MiddleMouseButton));
	});
}

void FStratumMenuTest::PlanVideo()
{
	struct FMemo
	{
		FIntPoint Shown;
		EWindowMode::Type Mode = EWindowMode::Windowed;
		FIntPoint SavedSize;
		EWindowMode::Type SavedMode = EWindowMode::Windowed;
	};
	const TSharedPtr<FStratumVideoMode> Video = Menu.Model->GetFacts().Video;
	const TSharedRef<FMemo> Memo = MakeShared<FMemo>();
	if (!Video.IsValid() || !FStratumVideoMode::CanChange())
	{
		return;
	}

	Memo->Shown = StratumMenuTest::GetShownSize();
	Memo->Mode = Video->GetMode();
	Memo->SavedSize = UStratumUserSettings::Get()->GetScreenResolution();
	Memo->SavedMode = UStratumUserSettings::Get()->GetFullscreenMode();
	const int32 Other = Video->GetSizes().IndexOfByPredicate([Memo](const FIntPoint& Size) { return Size != Memo->Shown; });
	if (Other == INDEX_NONE)
	{
		Fail(TEXT("there is only one resolution"));
		return;
	}

	const auto PlanTry = [this, Video](int32 Size, EWindowMode::Type Mode)
	{
		Then([this, Video, Size, Mode]
		{
			Video->SetMode(Mode);
			Video->SetSize(Size);
			Menu.Model->Select(FindLine(TEXT("UseVideo")));
			PressKey(EKeys::Enter);
		}, 1.0);
	};
	const auto IsBack = [Memo] { return StratumMenuTest::GetShownSize() == Memo->Shown && GSystemResolution.WindowMode == Memo->Mode; };

	PlanTry(Other, EWindowMode::Windowed);
	Then([this, Memo]
	{
		const FIntPoint Now = StratumMenuTest::GetShownSize();
		const int32 Left = Menu.Model->GetSecondsLeft();
		UE_LOG(LogStratum, Display, TEXT("MenuTest: shows %d x %d instead of %d x %d, %s. Goes back in %d s, %s"), Now.X, Now.Y, Memo->Shown.X, Memo->Shown.Y, Check(Now != Memo->Shown),
			Left, Check(Menu.Model->GetQuestion() && Left > 10));
		TakePicture(TEXT("Video"));
	}, 15.0);
	Then([this, IsBack] { UE_LOG(LogStratum, Display, TEXT("MenuTest: went back by itself, %s"), Check(!Menu.Model->GetQuestion() && IsBack())); });

	PlanTry(Other, EWindowMode::Windowed);
	Then([this] { PressKey(EKeys::Escape); }, 1.0);
	Then([this, IsBack] { UE_LOG(LogStratum, Display, TEXT("MenuTest: went back with Escape, %s"), Check(!Menu.Model->GetQuestion() && IsBack())); });

	const auto PlanKeep = [this]
	{
		Then([this] { PressKey(EKeys::Right); });
		Then([this] { PressKey(EKeys::Enter); }, 0.5);
	};
	PlanTry(Other, EWindowMode::Windowed);
	PlanKeep();
	Then([this, IsBack, Video] { UE_LOG(LogStratum, Display, TEXT("MenuTest: stays if confirmed, %s"), Check(!Menu.Model->GetQuestion() && !IsBack() && !Video->IsChanged())); });
	// The list can have changed, so the old size is looked up again.
	Then([this, Video, Memo, PlanTry, PlanKeep]
	{
		PlanTry(FMath::Max(Video->GetSizes().IndexOfByKey(Memo->Shown), 0), Memo->Mode);
		PlanKeep();
	});
	Then([this, IsBack, Memo]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: the first resolution is back, %s"), Check(IsBack()));
		// The engine saves these when the game ends.
		UStratumUserSettings* Settings = UStratumUserSettings::Get();
		Settings->SetScreenResolution(Memo->SavedSize);
		Settings->SetFullscreenMode(Memo->SavedMode);
		Settings->ConfirmVideoMode();
	});
}

void FStratumMenuTest::PlanClose()
{
	const TSharedRef<bool> bTeleport = MakeShared<bool>(false);
	Then([this]
	{
		bMustBeOpen = false;
		PressKey(EKeys::Escape);
	}, 0.5);
	Then([this, bTeleport]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: closed with Escape, %s. The body listens again, %s"), Check(!Menu.IsOpen()), Check(Menu.Player->InputEnabled()));
		*bTeleport = UStratumUserSettings::Get()->bTeleportMovement;
		UStratumUserSettings::Get()->bTeleportMovement = false;
		Place = Menu.Player->GetActorLocation();
		Furthest = 0.0;
		Push = FVector2D(0.0, 1.0);
	}, 0.8);
	Then([this, bTeleport]
	{
		Push = FVector2D::ZeroVector;
		UStratumUserSettings::Get()->bTeleportMovement = *bTeleport;
		UE_LOG(LogStratum, Display, TEXT("MenuTest: walked %.0f cm after closing, movement %s"), Furthest, Check(Furthest > 30.0));
	}, 0.5);
}

void FStratumMenuTest::PlanCard()
{
	Then([this]
	{
		const bool bShown = Menu.ShowEnding(FText::FromString(TEXT("This is where the note of the place stands.")));
		UE_LOG(LogStratum, Display, TEXT("MenuTest: the card at the end opens, %s, and does not listen yet, %s"), Check(bShown), Check(!Menu.IsListening()));
		bGiveUp = !bShown;
	}, 3.5);
	Then([this]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: the card listens, %s"), Check(Menu.IsListening()));
		TakePicture(TEXT("Ending"));
	}, StratumMenuTest::PictureTime);
	Then([this] { PressKey(EKeys::Escape); }, 0.3);
	Then([this]
	{
		UE_LOG(LogStratum, Display, TEXT("MenuTest: one press does not close the card, %s"), Check(Menu.IsOpen()));
		PressKey(EKeys::Escape);
	}, 0.5);
	Then([this] { UE_LOG(LogStratum, Display, TEXT("MenuTest: the second one does, %s"), Check(!Menu.IsOpen())); });
}
