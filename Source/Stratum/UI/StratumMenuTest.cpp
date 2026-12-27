#include "UI/StratumMenuTest.h"

#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumGraphics.h"
#include "Core/StratumRayTracing.h"
#include "Core/StratumSettings.h"
#include "Core/StratumUserSettings.h"
#include "Engine/Engine.h"
#include "Engine/LocalPlayer.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "Input/Events.h"
#include "InputAction.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Player/StratumCharacterBase.h"
#include "Player/StratumInputSet.h"
#include "RHIGlobals.h"
#include "Stratum.h"
#include "UI/SStratumMenu.h"
#include "UI/StratumKeyBindings.h"
#include "UI/StratumMenu.h"
#include "UI/StratumMenuModel.h"
#include "World/StratumAtmosphere.h"
#include "UI/StratumMenuSurface.h"
#include "UI/StratumVideoMode.h"
#include "UnrealClient.h"
#include "UnrealEngine.h"
#include "World/StratumSound.h"

namespace StratumMenuTest
{
	constexpr double StartTime = 3.0;
	/** Long enough for a screenshot. */
	constexpr double PictureTime = 0.5;
	/** Longer than the menu ignores keys after it asked for one. */
	constexpr double AskTime = 0.4;

	static FIntPoint GetShownSize()
	{
		return FIntPoint(GSystemResolution.ResX, GSystemResolution.ResY);
	}
}

FStratumMenuTest::FStratumMenuTest(UStratumMenu& InMenu)
	: Menu(InMenu)
	, NextAt(StratumMenuTest::StartTime)
{
	PlanOpen();
}

// --- Steps -------------------------------------------------------------------

void FStratumMenuTest::Then(TFunction<void()> Run, double Wait)
{
	(bRunning ? Added : Steps).Add({ MoveTemp(Run), Wait });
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
	if (!Push.IsZero())
	{
		const UStratumInputSet* Set = UStratumSettings::GetInputSet();
		UEnhancedInputLocalPlayerSubsystem* Input = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(Menu.Controller->GetLocalPlayer());
		if (Set && Input)
		{
			Input->InjectInputVectorForAction(Set->Move, FVector(Push.X, Push.Y, 0.0), {}, {});
		}
	}
	Furthest = FMath::Max(Furthest, FVector::Dist2D(Place, Menu.Player->GetActorLocation()));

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
	else if (Time < NextAt)
	{
		return true;
	}

	if (!Steps.IsEmpty())
	{
		const FStep Step = MoveTemp(Steps[0]);
		Steps.RemoveAt(0);
		NextAt = Time + Step.Wait;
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
	const FString File = FString::Printf(TEXT("%s_%s.png"), Menu.Surface->GetName(), *Name);
	FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("MenuTest") / File, true, false);
}

// --- Input -------------------------------------------------------------------

void FStratumMenuTest::PressKey(const FKey& Key) const
{
	Menu.Controller->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
	Menu.Controller->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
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
		return GRHIIsHDREnabled == (Value > 0.0);
	}
	if (Entry.Name == TEXT("HDRWhite"))
	{
		return !GRHIIsHDREnabled || IsSame(ReadVariable(TEXT("r.HDR.PaperWhite")), Value);
	}
	if (Entry.Name == TEXT("HDRPeak"))
	{
		const bool bOwn = Value <= Entry.Min;
		return !GRHIIsHDREnabled || (ReadVariable(TEXT("r.HDR.Display.OverrideOSMaxLuminance")) > 0.0 && IsSame(ReadVariable(TEXT("r.HDR.Display.MaxLuminance")), Value)) != bOwn;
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
	if (Entry.Name == TEXT("Edges") && !StratumRayTracing::IsOn())
	{
		return IsSame(ReadVariable(TEXT("r.MSAACount")), Value);
	}
	if (Entry.Name == TEXT("Shadows"))
	{
		const double Quality = ReadVariable(TEXT("r.ShadowQuality"));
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
		UE_LOG(LogStratum, Display, TEXT("MenuTest: stick selects '%s', %s. The body moved %.0f cm, %s"), Entry ? *Entry->Label.ToString() : TEXT("nothing"),
			Check(Entry && Menu.Model->GetSelected() != 0), Furthest, Check(Furthest < 20.0));
		Menu.Model->Select(0);
	}, 0.3);
	Then([this]
	{
		const TArray<EStratumMenuPage>& Tabs = Menu.Model->GetTabs();
		for (int32 Index = 0; Index < Tabs.Num(); ++Index)
		{
			PlanPage(Tabs[Index], Index);
		}
		PlanClose();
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
		UE_LOG(LogStratum, Display, TEXT("MenuTest: page '%s' opened with %s, starts at '%s', %s"), *FStratumMenuModel::GetPageName(Page).ToString(), How,
			Entry ? *Entry->Label.ToString() : TEXT("nothing"), Check(bOpen && Entry));
		if (!bOpen)
		{
			// The other tests need the right page all the same.
			Menu.Model->ShowPage(Page);
		}
	}, StratumMenuTest::PictureTime);
	Then([this, Page] { TakePicture(FStratumMenuModel::GetPageName(Page).ToString()); }, StratumMenuTest::PictureTime);
	Then([this, Page]
	{
		PlanLines();
		if (Page == EStratumMenuPage::Controls && !Menu.Surface->HasHands())
		{
			PlanKeys();
		}
		if (Page == EStratumMenuPage::Display)
		{
			PlanHDR();
			PlanVideo();
		}
		PlanDefaults();
		// Back to where a player would be who opens the page.
		Then([this, Page] { Menu.Model->ShowPage(Page); });
	});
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
		}
		// The key goes on to the next line, so in the end every line was reached that way.
		Then([this, Index]
		{
			const bool bThere = Menu.Model->GetSelected() == Index && !Menu.Model->IsOnTabs();
			if (!Line(Index).IsOption())
			{
				UE_LOG(LogStratum, Display, TEXT("MenuTest: '%s' can be selected, %s"), *Line(Index).Label.ToString(), Check(bThere && !Line(Index).Help.IsEmpty()));
			}
			else if (!bThere || Line(Index).Help.IsEmpty())
			{
				Fail(*FString::Printf(TEXT("'%s' was not selected, or has no text that explains it"), *Line(Index).Label.ToString()));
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
	Then([this, Switch] { Line(Switch).Set(1.0); }, 0.5);
	for (const TCHAR* Name : { TEXT("HDRWhite"), TEXT("HDRPeak") })
	{
		const int32 Index = FindLine(Name);
		Then([this, Index]
		{
			Menu.Model->Select(Index);
			UE_LOG(LogStratum, Display, TEXT("MenuTest: '%s' can be used in HDR, %s"), *Line(Index).Label.ToString(), Check(!Line(Index).IsStuck()));
		});
		PlanOption(Index);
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

	const TCHAR* const Names[] = { TEXT("keyboard"), TEXT("gamepad"), TEXT("stick"), TEXT("pointer") };
	for (int32 Input = 0; Input < static_cast<int32>(EInput::Num); ++Input)
	{
		const EInput With = static_cast<EInput>(Input);
		const TCHAR* const Name = Names[Input];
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
			const bool bOk = Entry.IsStuck() ? IsSame(Memo->New, Memo->Old) && !Entry.WhyIdle.IsEmpty() : !IsSame(Memo->New, Memo->Old) && IsInEffect(Entry);
			Memo->bOk &= bOk;
			Memo->Text += FString::Printf(TEXT(", %s %s%s"), Name, *Line(Index).GetValueText().ToString(), bOk ? TEXT("") : TEXT(" (wrong)"));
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
		UE_LOG(LogStratum, Display, TEXT("MenuTest: '%s' %s%s, %s"), *Entry.Label.ToString(), *Entry.GetValueText().ToString(), *Memo->Text,
			Check(Memo->bOk && IsSame(Entry.Get(), Memo->Old) && IsInEffect(Entry)));
	}, 0.0);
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
		UE_LOG(LogStratum, Display, TEXT("MenuTest: page '%s' goes back to its defaults, %s"), *FStratumMenuModel::GetPageName(Menu.Model->GetPage()).ToString(), Check(bAll));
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
