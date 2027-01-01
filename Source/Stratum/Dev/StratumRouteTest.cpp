#include "Dev/StratumRouteTest.h"

#include "AudioMixerBlueprintLibrary.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/LightComponentBase.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Core/StratumSettings.h"
#include "Core/StratumUserSettings.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/GameViewportClient.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Engine/LocalPlayer.h"
#include "Engine/SceneCapture2D.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputActionValue.h"
#include "InputCoreTypes.h"
#include "InputKeyEventArgs.h"
#include "Interaction/StratumInteractable.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Mechanisms/StratumBlinds.h"
#include "Mechanisms/StratumCarrierLine.h"
#include "Mechanisms/StratumCrank.h"
#include "Mechanisms/StratumLever.h"
#include "Mechanisms/StratumMaglev.h"
#include "Mechanisms/StratumMover.h"
#include "Mechanisms/StratumRelay.h"
#include "Mechanisms/StratumSwitchable.h"
#include "Mechanisms/StratumTurntable.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Player/StratumCharacterBase.h"
#include "Player/StratumFlatCharacter.h"
#include "Player/StratumHandComponent.h"
#include "Player/StratumInputSet.h"
#include "Player/StratumUseHintComponent.h"
#include "Player/StratumVRCharacter.h"
#include "UI/SStratumUseHint.h"
#include "Stratum.h"
#include "UI/StratumMenu.h"
#include "UnrealClient.h"
#include "UnrealEngine.h"
#include "World/StratumDrifter.h"
#include "World/StratumFallZone.h"
#include "World/StratumHomeLamp.h"
#include "World/StratumLightSphere.h"
#include "World/StratumLoadArea.h"
#include "World/StratumLoosePlate.h"
#include "World/StratumLooseStack.h"
#include "World/StratumLooseThing.h"

namespace
{
	constexpr double StuckTime = 2.5;
	constexpr float FloorTolerance = 40.f;
	constexpr float RungSpacing = 25.f;
	constexpr float PullLength = 45.f;
	constexpr double PullTime = 0.4;
	const FVector HandRest(35.f, 22.f, 110.f);

	AStratumCharacterBase* GetPlayer(const UWorld* World)
	{
		const APlayerController* PC = World->GetFirstPlayerController();
		return PC ? Cast<AStratumCharacterBase>(PC->GetPawn()) : nullptr;
	}
}

bool UStratumRouteTest::ShouldCreateSubsystem(UObject* Outer) const
{
	FString Value;
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && FParse::Value(FCommandLine::Get(), TEXT("StratumRoute="), Value) && Super::ShouldCreateSubsystem(Outer);
}

/** The commands `over` and `back` have restarted the map, and with that the test is over. */
static bool GMapRestarted = false;

void UStratumRouteTest::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (GMapRestarted)
	{
		UE_LOG(LogStratum, Display, TEXT("Route test: the map has started again"));
		FPlatformMisc::RequestExit(false);
		return;
	}
	FParse::Value(FCommandLine::Get(), TEXT("StratumRoute="), Label);
	int32 Shots = 1;
	FParse::Value(FCommandLine::Get(), TEXT("StratumRouteShots="), Shots);
	bShots = Shots != 0;
	bControlShots = FParse::Param(FCommandLine::Get(), TEXT("StratumControlShots"));
	bFlicker = FParse::Param(FCommandLine::Get(), TEXT("StratumRouteFlicker"));
	bLampPairs = FParse::Param(FCommandLine::Get(), TEXT("StratumRouteLamp"));
	FParse::Value(FCommandLine::Get(), TEXT("StratumRouteFilm="), FilmEvery);
	NearPlane = GNearClippingPlane;
	bVR = Stratum::IsVRSession();
	// Shipping builds of the engine ignore this option and would test with 30
	if (float Frames = 0.f; FParse::Value(FCommandLine::Get(), TEXT("FPS="), Frames) && Frames > 0.f)
	{
		FApp::SetFixedDeltaTime(1.0 / Frames);
	}

	FString File = TEXT("Tools/demo_route.txt");
	FParse::Value(FCommandLine::Get(), TEXT("StratumRouteFile="), File);
	TArray<FString> All;
	FFileHelper::LoadFileToStringArray(All, *(FPaths::ProjectDir() / File));
	int32 OnlyPart = 0;
	FParse::Value(FCommandLine::Get(), TEXT("StratumRoutePart="), OnlyPart);
	int32 Part = 0;
	for (const FString& Text : All)
	{
		if (Text.StartsWith(TEXT("part")))
		{
			++Part;
			if (Part == OnlyPart)
			{
				Lines.Add(Text.Replace(TEXT("part"), TEXT("place"), ESearchCase::CaseSensitive));
			}
		}
		else if (!Text.IsEmpty() && !Text.StartsWith(TEXT("#")) && (OnlyPart == 0 || Part == OnlyPart))
		{
			Lines.Add(Text);
		}
	}
	for (const TCHAR* Name : { TEXT("r.VSync"), TEXT("t.MaxFPS") })
	{
		IConsoleManager::Get().FindConsoleVariable(Name)->Set(0, ECVF_SetByCode);
	}
	if (Lines.IsEmpty())
	{
		UE_LOG(LogStratum, Error, TEXT("Route test: %s is empty or missing"), *File);
	}
}

// --- Small helpers -----------------------------------------------------------

void UStratumRouteTest::Note(const FString& Text)
{
	const FString Row = FString::Printf(TEXT("%7.1f s  %s"), Time, *Text);
	UE_LOG(LogStratum, Display, TEXT("Route %s: %s"), *Label, *Row);
	Report += Row + TEXT("\n");
}

void UStratumRouteTest::Fail(const FString& Why)
{
	++Fails;
	const APawn* Pawn = GetPlayer(GetWorld());
	Note(FString::Printf(TEXT("FAIL line %d \"%s\": %s, at %s, feet %.0f"), Line + 1, Lines.IsValidIndex(Line) ? *Lines[Line] : TEXT(""), *Why,
		Pawn ? *Pawn->GetActorLocation().ToCompactString() : TEXT("no pawn"), FeetZ()));
	Shot(FString::Printf(TEXT("fail_%d"), Line + 1));
}

float UStratumRouteTest::FeetZ() const
{
	const AStratumCharacterBase* Player = GetPlayer(GetWorld());
	return Player ? Player->GetActorLocation().Z - Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 0.f;
}

AActor* UStratumRouteTest::FindLabel(const FString& Name) const
{
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (Stratum::GetLabel(*It) == Name)
		{
			return *It;
		}
	}
	return nullptr;
}

UStratumInteractorComponent* UStratumRouteTest::GetInteractor(bool bLeft) const
{
	TInlineComponentArray<UStratumInteractorComponent*> Found;
	GetPlayer(GetWorld())->GetComponents(Found);
	for (UStratumInteractorComponent* Interactor : Found)
	{
		if (!bVR || Interactor->GetName().StartsWith(bLeft ? TEXT("Left") : TEXT("Right")))
		{
			return Interactor;
		}
	}
	return nullptr;
}

USceneComponent* UStratumRouteTest::GetHand(bool bLeft) const
{
	const UStratumInteractorComponent* Interactor = bVR ? GetInteractor(bLeft) : nullptr;
	return Interactor ? Interactor->GetAttachParent() : nullptr;
}

void UStratumRouteTest::Press(const UInputAction* Action, const FVector& Value) const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (UEnhancedInputLocalPlayerSubsystem* Input = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()); Input && Action)
	{
		Input->InjectInputVectorForAction(Action, Value, {}, {});
	}
}

void UStratumRouteTest::Look(float Yaw, float Pitch) const
{
	AStratumCharacterBase* Player = GetPlayer(GetWorld());
	if (bVR)
	{
		Player->SetActorRotation(FRotator(0.f, Yaw, 0.f));
		Player->FindComponentByClass<UCameraComponent>()->SetRelativeRotation(FRotator(Pitch, 0.f, 0.f));
	}
	else
	{
		GetWorld()->GetFirstPlayerController()->SetControlRotation(FRotator(Pitch, Yaw, 0.f));
	}
}

void UStratumRouteTest::Face(const FVector2D& Point) const
{
	const FVector2D Way = Point - FVector2D(GetPlayer(GetWorld())->GetActorLocation());
	if (Way.SizeSquared() > 25.0)
	{
		Look(FMath::RadiansToDegrees(FMath::Atan2(Way.Y, Way.X)), 0.f);
	}
}

void UStratumRouteTest::StepTowards(const FVector2D& Point, float Amount) const
{
	Face(Point);
	Press(UStratumSettings::GetInputSet()->Move, FVector(0.0, Amount, 0.0));
}

void UStratumRouteTest::Shot(const FString& Name) const
{
	if (bShots)
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("RouteTests") / Label / Name + TEXT(".png"), bControlShots && !bVR, false);
	}
}

void UStratumRouteTest::CheckFloor(int32 Index)
{
	if (Args.IsValidIndex(Index) && FMath::Abs(FeetZ() - Arg(Index)) > FloorTolerance)
	{
		Fail(FString::Printf(TEXT("feet should be at %.0f"), Arg(Index)));
	}
}

// --- Steps -------------------------------------------------------------------

void UStratumRouteTest::Next()
{
	++Line;
	Phase = 0;
	StepStart = PhaseStart = LastProgress = Time;
	BestDistance = UE_BIG_NUMBER;
	Args.Reset();
	if (Lines.IsValidIndex(Line))
	{
		Lines[Line].ParseIntoArrayWS(Args);
		UE_LOG(LogStratum, Verbose, TEXT("Route %s: %s"), *Label, *Lines[Line]);
	}
}

bool UStratumRouteTest::TickWalk(const FVector2D& Point, float Tolerance, float Amount)
{
	const FVector2D Way = Point - FVector2D(GetPlayer(GetWorld())->GetActorLocation());
	const double Distance = Way.Size();
	if (Distance < Tolerance)
	{
		return true;
	}
	if (Distance < BestDistance - 5.0)
	{
		BestDistance = Distance;
		LastProgress = Time;
	}
	StepTowards(Point, Amount);
	return false;
}

float UStratumRouteTest::GetEdges() const
{
	const FPostProcessSettings& View = GetPlayer(GetWorld())->FindComponentByClass<UCameraComponent>()->PostProcessSettings;
	return View.bOverride_VignetteIntensity ? View.VignetteIntensity : FPostProcessSettings().VignetteIntensity;
}

void UStratumRouteTest::TickPace()
{
	constexpr double MeasureAt = 1.0, Tap = 0.1, SecondTap = 0.4;
	const AStratumCharacterBase* Player = GetPlayer(GetWorld());
	const double Elapsed = Time - StepStart;
	const bool bTwice = Args[3] == TEXT("twice");
	if (Args[3] == TEXT("hold") || ((bTwice || Args[3] == TEXT("tap")) && Elapsed < Tap) || (bTwice && Elapsed > SecondTap && Elapsed < SecondTap + Tap))
	{
		Press(UStratumSettings::GetInputSet()->Sprint);
	}
	if (Args[3] == TEXT("push"))
	{
		Press(UStratumSettings::GetInputSet()->Push, FVector(1.0, 0.0, 0.0));
	}
	const bool bThere = TickWalk(Target(1), 25.f);
	const bool bStuck = Time - LastProgress > StuckTime;
	if (!bThere && !bStuck)
	{
		if (Elapsed > MeasureAt)
		{
			const double Speed = Player->GetVelocity().Size2D();
			TopSpeed = FMath::Max(TopSpeed, Speed);
			LeastSpeed = FMath::Min(LeastSpeed, Speed);
		}
		return;
	}
	const double Expected = Arg(bVR ? 5 : 4);
	Note(FString::Printf(TEXT("pace with style %s, button %s: %.0f to %.0f cm/s, expected %.0f"), *RunStyle, *Args[3], LeastSpeed, TopSpeed, Expected));
	if (bStuck || FMath::Abs(TopSpeed - Expected) > 5.0 || FMath::Abs(LeastSpeed - Expected) > 5.0)
	{
		Fail(TEXT("wrong pace"));
	}
	TopSpeed = 0.0;
	LeastSpeed = UE_BIG_NUMBER;
	Next();
}

void UStratumRouteTest::AimAt(const FVector& Point, const FVector& Out) const
{
	if (bVR)
	{
		GetHand(false)->SetWorldLocationAndRotation(Point + Out * 25.f, (-Out).Rotation());
	}
	else
	{
		const FVector Eye = GetPlayer(GetWorld())->FindComponentByClass<UCameraComponent>()->GetComponentLocation();
		const FRotator Aim = (Point - Eye).Rotation();
		Look(Aim.Yaw, Aim.Pitch);
	}
}

void UStratumRouteTest::CheckFocus(const AActor* Control)
{
	if (GetInteractor(false)->GetFocusedActor() != Control)
	{
		Fail(FString::Printf(TEXT("focus is on %s"), *GetNameSafe(GetInteractor(false)->GetFocusedActor())));
	}
	if (bControlShots && !bVR)
	{
		CheckHint(Control);
	}
}

void UStratumRouteTest::CheckHint(const AActor* Control)
{
	const AStratumFlatCharacter* Player = Cast<AStratumFlatCharacter>(GetPlayer(GetWorld()));
	const IStratumInteractable* Thing = Cast<IStratumInteractable>(Control);
	if (!Player || !Thing || !UStratumUserSettings::Get()->bShowHints)
	{
		return;
	}
	const SStratumUseHint* Hint = Player->GetUseHint()->GetHint();
	const bool bShown = Hint && Hint->GetRenderOpacity() > 0.8f;
	const bool bUseful = Thing->GetUse().Kind != EStratumUse::None;
	Note(bShown ? FString::Printf(TEXT("the hint says [%s] %s"), *Hint->GetKey().ToString(), *Hint->GetText().ToString()) : FString(TEXT("no hint")));
	// Used twice in a row it is not said again
	if (bShown != bUseful && !(bUseful && LastHint == Control->GetFName()))
	{
		Fail(bUseful ? TEXT("there is no hint for something that can be used") : TEXT("there is a hint for something dead"));
	}
	LastHint = Control->GetFName();
}

void UStratumRouteTest::RestHand() const
{
	if (bVR)
	{
		GetHand(false)->SetRelativeLocationAndRotation(HandRest, FRotator::ZeroRotator);
	}
}

void UStratumRouteTest::TickUse()
{
	const UStratumInputSet* Set = UStratumSettings::GetInputSet();
	AActor* Control = FindLabel(Args[1]);
	if (!Control)
	{
		Fail(TEXT("no such control"));
		Next();
		return;
	}
	// Aim again every frame, because the control may ride on a lift.
	if (const AStratumLooseStack* Stack = Cast<AStratumLooseStack>(Control))
	{
		// A piece somewhere in the middle, from where the player is. TickCarry takes the highest one.
		const FVector Piece = Stack->GetMiddle();
		AimAt(Piece, (GetPlayer(GetWorld())->GetActorLocation() - Piece).GetSafeNormal2D());
	}
	else
	{
		AimAt(Control->GetActorLocation(), Control->GetActorForwardVector());
	}
	const AStratumLever* Lever = Cast<AStratumLever>(Control);
	const bool bGoesBack = Lever && Lever->bCanGoBack;
	const double Elapsed = Time - StepStart - GetHintTime();
	if (Phase == 0 && Elapsed > 0.3)
	{
		CheckFocus(Control);
		if (bControlShots)
		{
			Shot(TEXT("use_") + Args[1]);
		}
		bWasUsed = bGoesBack && Lever->IsUsed();
		Phase = 1;
	}
	if (Phase == 1 && Elapsed < 0.5)
	{
		Press(bVR ? Set->InteractRight : Set->Interact);
	}
	if (Elapsed > 0.7)
	{
		if (bGoesBack)
		{
			if (Lever->IsMoving() && Elapsed < 3.0 + 2.0 * Lever->SwingTime)
			{
				return;
			}
			if (Lever->IsUsed() == bWasUsed)
			{
				Fail(TEXT("the lever did not go to its other side"));
			}
		}
		RestHand();
		Next();
	}
}

void UStratumRouteTest::CheckGlove(bool bHolds, double MostAskew)
{
	const AStratumVRCharacter* Player = Cast<AStratumVRCharacter>(GetPlayer(GetWorld()));
	const USceneComponent* Glove = nullptr;
	Player->ForEachComponent<UStratumHandComponent>(false, [&Glove](const UStratumHandComponent* Found) { Glove = Found->bLeft ? Glove : Found; });
	FStratumGrip Grip;
	const FVector Hand = GetHand(false)->GetComponentLocation();
	FVector Wanted = Hand;
	// A knob is thick and lies a bit askew in the fist.
	const bool bKnob = bHolds && Player->GetHandPose(false) == EStratumHandPose::Knob;
	const double Tolerance = bKnob ? 2.0 : 1.0;
	if (bHolds)
	{
		if (!GetInteractor(false)->GetGrip(Grip) || !Player->IsGloveHolding(false))
		{
			Fail(TEXT("the hand holds nothing"));
			return;
		}
		// It may hold on to the other side of a chain than this new grip.
		Wanted = bKnob ? Grip.Location : Glove->GetComponentLocation();
	}
	const double Off = FVector::Dist(Glove->GetComponentLocation(), Wanted);
	const FVector Along = Glove->GetComponentQuat().RotateVector(FVector::UpVector);
	const double Askew = bHolds ? FMath::RadiansToDegrees(FMath::Acos(FMath::Min(FMath::Abs(FVector::DotProduct(Along, Grip.Axis)), 1.0))) : 0.0;
	Note(FString::Printf(TEXT("glove %s: %.1f cm off, %.0f degrees askew, %.0f cm from the controller"), bHolds ? TEXT("holds") : TEXT("is free"), Off, Askew,
		FVector::Dist(Glove->GetComponentLocation(), Hand)));
	if (Off > Tolerance || Askew > (bKnob ? MostAskew + 16.0 : MostAskew) || Player->IsGloveHolding(false) != bHolds)
	{
		Fail(TEXT("the glove is not where it belongs"));
	}
}

void UStratumRouteTest::TickCarry(float DeltaTime)
{
	const UStratumInputSet* Set = UStratumSettings::GetInputSet();
	const AStratumLooseStack* Stack = Cast<AStratumLooseStack>(FindLabel(Args[1]));
	const bool bFromStack = Stack && Phase < 2;
	AStratumLooseThing* Thing = Stack ? Stack->GetLastTaken() : Cast<AStratumLooseThing>(FindLabel(Args[1]));
	if (!Thing && !bFromStack)
	{
		Fail(TEXT("no such thing"));
		Next();
		return;
	}
	const bool bThrow = Args[0] == TEXT("throw");
	const AStratumCharacterBase* Player = GetPlayer(GetWorld());
	const FVector Eyes = Player->FindComponentByClass<UCameraComponent>()->GetComponentLocation();
	const FVector Middle = bFromStack ? Stack->GetHighest() : Thing->GetComponentsBoundingBox().GetCenter();
	const double Elapsed = Time - PhaseStart;
	constexpr double SwingTime = 0.18;
	const FVector Direction = bThrow ? FRotator(12.0, Arg(2), 0.0).Vector() : FVector::ZeroVector;
	const auto Enter = [this](int32 NewPhase) { Phase = NewPhase; PhaseStart = Time; };
	const auto MoveHand = [this](const FVector& Location, const FVector& Ahead)
	{
		GetHand(false)->SetWorldLocationAndRotation(Location, Ahead.Rotation());
	};
	if (Phase > 0 && Phase < 4)
	{
		Press(bVR ? Set->InteractRight : Set->Interact);
	}
	if (bVR)
	{
		// The head follows it, for the pictures
		Player->FindComponentByClass<UCameraComponent>()->SetWorldRotation((Middle - Eyes).Rotation());
	}
	switch (Phase)
	{
	case 0:
		if (bVR)
		{
			// From above and from the side of the player, as one reaches onto a table
			AimAt(Middle, ((Eyes - Middle).GetSafeNormal2D() * 0.7 + FVector(0.0, 0.0, 0.7)).GetSafeNormal());
		}
		else
		{
			AimAt(Middle, FVector::ZeroVector);
		}
		if (Elapsed > 0.35)
		{
			CheckFocus(Stack ? static_cast<const AActor*>(Stack) : Thing);
			Enter(1);
		}
		break;
	case 1:
		// Until it is in the hand
		if (Elapsed > 0.5)
		{
			if (!Thing || !Thing->IsHeld())
			{
				Fail(TEXT("it was not taken"));
				Next();
				return;
			}
			CarryFrom = bVR ? GetHand(false)->GetComponentLocation() : Player->GetControlRotation().Vector();
			Enter(2);
		}
		break;
	case 2:
	{
		constexpr double MoveTime = 0.7;
		const FVector Chest = Eyes + FRotator(0.0, Player->GetActorRotation().Yaw, 0.0).RotateVector(FVector(38.0, 12.0, -30.0));
		const FVector To = bThrow ? Chest - Direction * Arg(3) * 100.0 * SwingTime * 0.5 : FVector(Arg(2), Arg(3), Arg(4));
		const double Share = FMath::SmoothStep(0.0, MoveTime, Elapsed);
		if (bVR)
		{
			const FVector At = FMath::Lerp(CarryFrom, To, Share);
			MoveHand(At, bThrow ? Direction : (To - Eyes).GetSafeNormal2D());
		}
		else
		{
			const FRotator Aim = FMath::Lerp(CarryFrom, bThrow ? FRotator(5.0, Arg(2) - 90.0, 0.0).Vector() : (To - Eyes).GetSafeNormal(), Share).Rotation();
			Look(Aim.Yaw, Aim.Pitch);
		}
		if (Elapsed > MoveTime + 0.25)
		{
			const UStratumHandComponent* Glove = nullptr;
			Player->ForEachComponent<UStratumHandComponent>(false, [&Glove](const UStratumHandComponent* Found) { Glove = Found->bLeft ? Glove : Found; });
			const double Off = bVR && Glove ? FVector::Dist(GetInteractor(false)->GetComponentLocation(), Glove->GetComponentLocation()) : 0.0;
			Note(FString::Printf(TEXT("carries %s, the glove is %.1f cm from the hand"), *Args[1], Off));
			if (!Thing->IsHeld() || (bThrow && Off > 2.0))
			{
				Fail(Thing->IsHeld() ? TEXT("it does not follow the hand") : TEXT("it slipped out of the hand"));
			}
			if (!bThrow && Args.IsValidIndex(5))
			{
				Shot(Args[5] + TEXT("_held"));
			}
			CarryFrom = bVR ? GetHand(false)->GetComponentLocation() : FVector::ZeroVector;
			Enter(3);
		}
		break;
	}
	case 3:
		if (bThrow && bVR)
		{
			MoveHand(CarryFrom + Direction * Arg(3) * 100.0 * Elapsed, Direction);
		}
		else if (bThrow)
		{
			// Turning by as much as gives this speed at the end of the arms
			Look(Arg(2) - 90.0 + FMath::RadiansToDegrees(Arg(3) * 100.0 / GetInteractor(false)->CarryDistance / GetInteractor(false)->ThrowScale) * Elapsed, 5.0);
		}
		LetGoAt = Middle;
		if (Elapsed > (bThrow ? SwingTime : 0.1))
		{
			Enter(4);
		}
		break;
	case 4:
		if (bThrow && bVR && Elapsed < 0.1)
		{
			MoveHand(CarryFrom + Direction * Arg(3) * 100.0 * (SwingTime + Elapsed * 0.5), Direction);
		}
		else if (Elapsed > 0.5)
		{
			RestHand();
		}
		if (Thing->IsAtRest() || Thing->IsGone() || Elapsed > 16.0)
		{
			const double Way = FVector::Dist2D(Middle, LetGoAt) / 100.0;
			Note(FString::Printf(TEXT("%s %s after %.1f s, %.2f m away and %.2f m deeper"), *Args[1], Thing->IsGone() ? TEXT("is gone") : TEXT("lies still"), Elapsed, Way, (LetGoAt.Z - Middle.Z) / 100.0));
			if (!Thing->IsAtRest() && !Thing->IsGone())
			{
				Fail(TEXT("it does not come to rest"));
			}
			else if (bThrow ? Way < Arg(4) : Way > 1.5)
			{
				Fail(TEXT("it is not where it should be"));
			}
			if (!bThrow && Args.IsValidIndex(5))
			{
				AimAt(Middle, FVector::UpVector);
				RestHand();
				Shot(Args[5] + TEXT("_rest"));
			}
			Enter(5);
		}
		break;
	default:
		if (Elapsed > 0.15)
		{
			Next();
		}
	}
}

void UStratumRouteTest::TickTouch()
{
	if (!bVR)
	{
		Next();
		return;
	}
	// Seconds: reach out, look at it, take the hand back
	constexpr double There = 0.6, Look1 = 0.8, Leave = 0.9, Back = 1.5, Over = 1.8;
	const double Elapsed = Time - StepStart;
	const FVector Eye = GetPlayer(GetWorld())->FindComponentByClass<UCameraComponent>()->GetComponentLocation();
	const FVector Goal(Arg(1), Arg(2), Arg(3));
	const FVector From = Eye + (Goal - Eye).GetSafeNormal() * 15.0 - FVector(0.0, 0.0, 20.0);
	const double Part = Elapsed < Leave ? FMath::SmoothStep(0.0, There, Elapsed) : 1.0 - FMath::SmoothStep(Leave, Back, Elapsed);
	const FRotator Aim = (Goal - Eye).Rotation();
	Look(Aim.Yaw, Aim.Pitch);
	GetHand(false)->SetWorldLocationAndRotation(FMath::Lerp(From, Goal, Part), FRotator(Arg(4), Arg(5), Arg(6)));

	const AStratumVRCharacter* Player = CastChecked<AStratumVRCharacter>(GetPlayer(GetWorld()));
	const USceneComponent* Glove = nullptr;
	Player->ForEachComponent<UStratumHandComponent>(false, [&Glove](const UStratumHandComponent* Found) { Glove = Found->bLeft ? Glove : Found; });
	const double Behind = FVector::Dist(Glove->GetComponentLocation(), GetHand(false)->GetComponentLocation());
	if (Phase == 0 && Elapsed > Look1)
	{
		Phase = 1;
		Note(FString::Printf(TEXT("the glove stopped %.1f cm before the hand"), Behind));
		Shot(FString::Printf(TEXT("touch_%d"), Line));
		if (Behind < (Args.Num() > 7 ? Arg(7) : 0.5))
		{
			Fail(TEXT("the glove went through"));
		}
	}
	if (Elapsed > Over)
	{
		if (Behind > 0.5)
		{
			Fail(FString::Printf(TEXT("the glove is still %.1f cm away from the hand"), Behind));
		}
		RestHand();
		Next();
	}
}

void UStratumRouteTest::TickPull()
{
	if (!bVR)
	{
		TickUse();
		return;
	}
	// Seconds: grab, look at it, pull most of the way, wait there, pull the rest, look at it again, let go
	constexpr double Grab = 0.3, Start = 0.7, Most = 1.7, Wait = 2.1, End = 2.5, LetGo = 3.2, Over = 3.6;
	/** Less than what counts as pulled. */
	constexpr double MostPart = 0.75;

	AStratumLever* Lever = Cast<AStratumLever>(FindLabel(Args[1]));
	if (!Lever)
	{
		Fail(TEXT("no such lever"));
		Next();
		return;
	}
	const double Elapsed = Time - StepStart;
	if (Phase == 0)
	{
		Phase = 1;
		FStratumGrip Grip;
		Lever->GetGrip({ GetPlayer(GetWorld()), GetInteractor(false) }, Grip);
		PullFrom = Grip.Location;
		bWasUsed = Lever->IsUsed();
		{
			const double Stands = FMath::DegreesToRadians(bWasUsed ? Lever->DownAngle : Lever->UpAngle);
			PullIn = -(Lever->GetActorForwardVector() * FMath::Cos(Stands) + FVector::UpVector * FMath::Sin(Stands));
		}
		bPullEnds = !Lever->bPullDown;
	}
	const FVector Out = Lever->GetActorForwardVector();
	const double Part = Elapsed < Start ? 0.0 : Elapsed < Most ? MostPart * (Elapsed - Start) / (Most - Start) : Elapsed < Wait ? MostPart
		: FMath::Min(FMath::Lerp(MostPart, 1.05, (Elapsed - Wait) / (End - Wait)), 1.05);
	FVector Hand = PullFrom - FVector(0.0, 0.0, Lever->Travel * Part);
	if (bPullEnds)
	{
		// Around the axis of the lever, which is 33 cm further along the handle
		const FVector Axis = PullFrom + PullIn * 33.0;
		const double Degrees = FMath::Abs(Lever->UpAngle - Lever->DownAngle) * Part;
		const FVector Around = FVector::CrossProduct(FVector::UpVector, Out).GetSafeNormal();
		const double Sign = bWasUsed ? -1.0 : 1.0;
		Hand = Axis + (PullFrom - Axis).RotateAngleAxis(Sign * Degrees, Around);
	}
	// A real hand is never exactly there.
	Hand += Out * 4.0 + FVector(0.0, 0.0, 2.0);
	const FQuat Turned = (-Out).ToOrientationQuat() * FRotator(Arg(2), Arg(3), Arg(4)).Quaternion();
	GetHand(false)->SetWorldLocationAndRotation(Hand, Turned);
	const FVector Eye = GetPlayer(GetWorld())->FindComponentByClass<UCameraComponent>()->GetComponentLocation();
	const FRotator Aim = (PullFrom - FVector(0.0, 0.0, 15.0) - Eye).Rotation();
	Look(Aim.Yaw, Aim.Pitch);

	if (Elapsed > Grab && Elapsed < LetGo)
	{
		Press(UStratumSettings::GetInputSet()->InteractRight);
	}
	const double Times[] = { Grab - 0.05, Start - 0.05, Wait - 0.05, LetGo - 0.05, Over };
	if (Phase > static_cast<int32>(UE_ARRAY_COUNT(Times)) || Elapsed < Times[Phase - 1])
	{
		return;
	}
	switch (Phase++)
	{
	case 1:
		CheckFocus(Lever);
		if (Cast<AStratumVRCharacter>(GetPlayer(GetWorld()))->GetHandPose(false) != EStratumHandPose::Open)
		{
			Fail(TEXT("the hand does not open in front of the lever"));
		}
		Shot(TEXT("pull_") + Args[1] + TEXT("_0"));
		break;
	case 2:
		Shot(TEXT("pull_") + Args[1] + TEXT("_1"));
		CheckGlove(true);
		break;
	case 3:
		Shot(TEXT("pull_") + Args[1] + TEXT("_2"));
		CheckGlove(true);
		if (Lever->IsUsed() != bWasUsed)
		{
			Fail(TEXT("it worked too early"));
		}
		break;
	case 4:
		Shot(TEXT("pull_") + Args[1] + TEXT("_3"));
		CheckGlove(true);
		if (Lever->bCanGoBack ? Lever->IsUsed() == bWasUsed : !Lever->IsUsed())
		{
			Fail(TEXT("it did not work"));
		}
		break;
	default:
		CheckGlove(false);
		RestHand();
		Next();
		break;
	}
}

void UStratumRouteTest::TickStick()
{
	constexpr double TurnAt = 0.3, MeasureAt = 0.55, Over = 0.9;
	if (!bVR)
	{
		Next();
		return;
	}
	UStratumUserSettings* Settings = UStratumUserSettings::Get();
	const double Elapsed = Time - StepStart;
	const FVector Location = GetPlayer(GetWorld())->GetActorLocation();
	if (Phase == 0)
	{
		Phase = 1;
		Settings->WalkDirection = Args[1] == TEXT("hand") ? EStratumWalkDirection::Hand : Args[1] == TEXT("kept") ? EStratumWalkDirection::Kept : EStratumWalkDirection::Head;
		Settings->StraightAngle = Arg(2);
		StrayYaw = GetPlayer(GetWorld())->GetActorRotation().Yaw;
		Mark = Location;
	}
	Look(StrayYaw + (Elapsed > TurnAt ? Arg(5) : 0.0), 0.f);
	GetHand(true)->SetRelativeRotation(FRotator(-20.0, Arg(7), 0.0));
	Press(UStratumSettings::GetInputSet()->Move, FVector(Arg(3), Arg(4), 0.0));
	if (Phase == 1 && Elapsed > MeasureAt)
	{
		Phase = 2;
		Mark = Location;
	}
	if (Elapsed < Over)
	{
		return;
	}
	const FVector Way = Location - Mark;
	const double Side = FMath::UnwindDegrees(Way.Rotation().Yaw - StrayYaw);
	const bool bStands = Way.Size2D() < 3.0;
	Note(FString::Printf(TEXT("stick %s: %.0f cm to %.0f degrees"), *Args[1], Way.Size2D(), Side));
	if (Args[6] == TEXT("-") ? !bStands : bStands || FMath::Abs(FMath::UnwindDegrees(Side - Arg(6))) > 3.0)
	{
		Fail(TEXT("walked the wrong way"));
	}
	Settings->WalkDirection = StratumDefaults::WalkDirection;
	Settings->StraightAngle = StratumDefaults::StraightAngle;
	GetHand(true)->SetRelativeRotation(FRotator::ZeroRotator);
	Look(StrayYaw, 0.f);
	Next();
}

void UStratumRouteTest::TickCrank()
{
	/** How the hand turns it, in degrees per second. */
	constexpr double HandSpeed = 200.0;

	const UStratumInputSet* Set = UStratumSettings::GetInputSet();
	const AStratumCrank* Crank = Cast<AStratumCrank>(FindLabel(Args[1]));
	const bool bKnob = Args.IsValidIndex(2) && Args[2] == TEXT("knob");
	if (!Crank)
	{
		Fail(TEXT("no such crank"));
		Next();
		return;
	}
	const UStaticMeshComponent* Wheel = Crank->GetWheel();
	const FVector Center = Wheel->GetComponentLocation();
	const double Elapsed = Time - StepStart - GetHintTime();
	if (Phase == 0)
	{
		AimAt(Center, Crank->GetActorForwardVector());
		if (Elapsed > 0.3)
		{
			CheckFocus(Crank);
			if (bControlShots)
			{
				Shot(TEXT("use_") + Args[1]);
			}
			Phase = 1;
			PhaseStart = Time;
		}
		return;
	}
	if (Crank->GetProgress() >= (Args.IsValidIndex(2) && !bKnob ? FMath::Min(Arg(2), 1.0) : 1.0))
	{
		Note(FString::Printf(TEXT("%s is all the way round after %.1f s"), *Args[1], Time - PhaseStart));
		RestHand();
		Next();
		return;
	}
	const double Held = Time - PhaseStart;
	if (Held > Crank->TurnsNeeded * 360.0 / FMath::Min(double(Crank->TurnSpeed), HandSpeed) + 5.0)
	{
		Fail(FString::Printf(TEXT("the crank is only at %.2f"), Crank->GetProgress()));
		RestHand();
		Next();
		return;
	}

	Press(bVR ? Set->InteractRight : Set->Interact);
	constexpr double TimeToGrab = 0.1;
	if (bVR && bKnob && Held < TimeToGrab)
	{
		// The hand goes there first, because a wheel that is taken from afar lies in the hand at its rim.
		const FVector Knob = Wheel->GetComponentTransform().TransformPosition(AStratumCrank::Knob);
		KnobFrom = Crank->GetActorRotation().UnrotateVector(Knob - Center);
		GetHand(false)->SetWorldLocationAndRotation(Knob, (-Crank->GetActorForwardVector()).Rotation());
		return;
	}
	if (!bVR || Held < TimeToGrab)
	{
		AimAt(Center, Crank->GetActorForwardVector());
		return;
	}
	const UStaticMesh* Shape = Wheel->GetStaticMesh();
	const double Rim = FMath::Max(Shape ? 0.8 * Shape->GetBounds().BoxExtent.Z : 0.0, 12.0);
	if (bControlShots && Phase < 4 && Held > 0.35 * Phase)
	{
		Shot(FString::Printf(TEXT("turn_%s_%d"), *Args[1], Phase++));
		// The hand may just be turning around on the rim. A knob it holds the same way all the time.
		CheckGlove(true, bKnob ? 2.0 : 90.0);
		if (bKnob && Phase > 1 && Cast<AStratumVRCharacter>(GetPlayer(GetWorld()))->GetHandPose(false) != EStratumHandPose::Knob)
		{
			Fail(TEXT("the hand holds the rim and not the knob"));
		}
	}
	const double Angle = FMath::DegreesToRadians(HandSpeed * (Held - TimeToGrab));
	FVector Local(5.0, Rim * FMath::Cos(Angle), Rim * FMath::Sin(Angle));
	if (bKnob)
	{
		Local = FQuat(FVector::ForwardVector, Angle).RotateVector(KnobFrom);
	}
	if (bControlShots)
	{
		const FRotator Aim = (Center - GetPlayer(GetWorld())->FindComponentByClass<UCameraComponent>()->GetComponentLocation()).Rotation();
		Look(Aim.Yaw, Aim.Pitch);
	}
	GetHand(false)->SetWorldLocationAndRotation(Center + Crank->GetActorRotation().RotateVector(Local), (-Crank->GetActorForwardVector()).Rotation());
}

void UStratumRouteTest::TickLeap()
{
	enum { RunUp, Ground, Air, Arrived, PutBack };
	AStratumCharacterBase* Player = GetPlayer(GetWorld());
	const UStratumInputSet* Set = UStratumSettings::GetInputSet();
	const bool bBack = Args.IsValidIndex(5) && Args[5] == TEXT("back");
	const FVector2D At(Player->GetActorLocation());
	const FVector2D Way = (Target(3) - Target(1)).GetSafeNormal();
	const double Below = (LeapFrom.Z - FeetZ()) / 100.0;
	const double Further = FVector2D::Distance(At, FVector2D(LeapFrom)) / 100.0;
	const FString Where = FString::Printf(TEXT("at %.0f %.0f %.0f, %.1f m below and %.1f m away from jump %d"), At.X, At.Y, FeetZ(), Below, Further, Leaps);
	if (Player->IsRecovering())
	{
		if (Phase != PutBack)
		{
			const FString Text = TEXT("put back ") + Where;
			bBack && Leaps > 0 ? Note(Text) : Fail(Text);
			Phase = PutBack;
		}
		return;
	}
	if (Phase == PutBack)
	{
		Next();
		return;
	}
	if (Phase == Arrived)
	{
		if (Time - PhaseStart > 0.3)
		{
			if (bBack)
			{
				Fail(TEXT("this has to lead back, but it ended ") + Where);
			}
			else
			{
				CheckFloor(5);
			}
			Next();
		}
		return;
	}
	Press(Set->Sprint);
	const bool bOnGround = Player->GetCharacterMovement()->IsMovingOnGround();
	const auto Enter = [this](int32 New) { Phase = New; PhaseStart = LastProgress = Time; BestDistance = UE_BIG_NUMBER; };
	if (Phase == RunUp)
	{
		Leaps = 0;
		LeapFrom = FVector(At, FeetZ());
		if (TickWalk(Target(1), 20.f))
		{
			Enter(Ground);
		}
		else if (Time - LastProgress > StuckTime)
		{
			Fail(TEXT("stuck before the jump"));
			Next();
		}
		return;
	}
	// Always the same direction, also behind the second point: a jump down a stair carries far
	StepTowards(At + Way * 1000.0);
	const double Left = FVector2D::DotProduct(Target(3) - At, Way);
	if (Phase == Ground)
	{
		if (!bOnGround)
		{
			++Leaps;
			Enter(Air);
			return;
		}
		LeapFrom = FVector(At, FeetZ());
		if (Left < 60.0)
		{
			Enter(Arrived);
			return;
		}
		if (Left < BestDistance - 5.0)
		{
			BestDistance = Left;
			LastProgress = Time;
		}
		if (Time - LastProgress > StuckTime)
		{
			Fail(FString::Printf(TEXT("stuck at %.0f %.0f %.0f after %d jumps"), At.X, At.Y, FeetZ(), Leaps));
			Next();
			return;
		}
		// The body jumps where the last input pointed, see `jump`
		if (Time - PhaseStart > FMath::Max(0.03, 1.5 * GetWorld()->GetDeltaSeconds()))
		{
			Press(Set->Jump);
			TopSpeed = Player->GetVelocity().Size2D();
		}
	}
	else if (bOnGround)
	{
		Note(FString::Printf(TEXT("jump %d with %.0f cm/s landed "), Leaps, TopSpeed) + Where);
		TopSpeed = 0.0;
		Enter(Ground);
	}
	else if (Time - PhaseStart > 6.0)
	{
		Fail(TEXT("still in the air ") + Where);
		Next();
	}
}

void UStratumRouteTest::TickStray()
{
	/** Nobody needs that long to get 60 cm away from a spot, and no fall of the game takes that long. */
	constexpr double StuckAfter = 10.0, EndlessAfter = 9.0, AwayFromSpot = 60.0;

	const UStratumInputSet* Set = UStratumSettings::GetInputSet();
	AStratumCharacterBase* Player = GetPlayer(GetWorld());
	const FVector Start(Arg(1), Arg(2), Arg(3) + 92.0);
	auto Restart = [this, Player, &Start]
	{
		Player->PlaceBody(Start, Player->GetViewRotation().Yaw);
		Mark = Start;
		PhaseStart = StrayGrounded = Time;
		StrayBack = 0.0;
	};
	if (Phase == 0)
	{
		Phase = 1;
		Stray.Initialize(FMath::RoundToInt(Arg(5)));
		StrayFalls = 0;
		StrayTurn = StrayPress = 0.0;
		StrayJump = Time + 1.0;
		Restart();
		return;
	}
	if (Player->IsRecovering())
	{
		StrayFalls += Phase == 1;
		Phase = 2;
		StrayGrounded = PhaseStart = Time;
		return;
	}
	if (Phase == 2)
	{
		// Look around for a moment where the fall has ended, the player has to get away from there as well
		Phase = 1;
		StrayBack = Time + 4.0;
		Mark = Player->GetActorLocation();
		PhaseStart = Time;
	}
	if (Time - StepStart > Arg(4))
	{
		Note(FString::Printf(TEXT("strayed for %.0f s, %d falls"), Arg(4), StrayFalls));
		Next();
		return;
	}
	const UCharacterMovementComponent* Movement = Player->GetCharacterMovement();
	const FVector Location = Player->GetActorLocation();
	if (Movement->IsFalling())
	{
		if (Time - StrayGrounded > EndlessAfter)
		{
			Fail(TEXT("falls without end"));
			Restart();
			return;
		}
	}
	else
	{
		StrayGrounded = Time;
		if (StrayBack > 0.0 && Time > StrayBack)
		{
			Restart();
			return;
		}
	}
	if (FVector::Dist(Location, Mark) > AwayFromSpot)
	{
		Mark = Location;
		PhaseStart = Time;
	}
	else if (Time - PhaseStart > StuckAfter)
	{
		Fail(TEXT("does not get away from here"));
		Restart();
		return;
	}
	if (Time > StrayTurn)
	{
		// Often only a bit to the side, so there are long ways too. After a while on one spot in any direction
		const bool bAnywhere = Stray.FRand() < 0.4f || Time - PhaseStart > 1.5;
		StrayYaw = bAnywhere ? Stray.FRandRange(-180.f, 180.f) : FRotator::NormalizeAxis(StrayYaw + Stray.FRandRange(-50.f, 50.f));
		StrayTurn = Time + Stray.FRandRange(0.5f, 2.5f);
		bStraySprints = Stray.FRand() < 0.3f;
	}
	Look(StrayYaw, Stray.FRand() < 0.5f ? 0.f : -12.f);
	Press(Set->Move, FVector(0.0, 1.0, 0.0));
	if (bStraySprints)
	{
		Press(Set->Sprint);
	}
	if (Time > StrayJump)
	{
		Press(Set->Jump);
		if (Time > StrayJump + 0.1)
		{
			StrayJump = Time + Stray.FRandRange(0.8f, 5.f);
		}
	}
	if (Time > StrayPress)
	{
		Press(bVR ? Set->InteractRight : Set->Interact);
		if (Time > StrayPress + 0.2)
		{
			StrayPress = Time + Stray.FRandRange(1.f, 4.f);
		}
	}
}

void UStratumRouteTest::TickClimb(float DeltaTime)
{
	const UStratumInputSet* Set = UStratumSettings::GetInputSet();
	AStratumCharacterBase* Player = GetPlayer(GetWorld());
	const FVector Out = FRotator(0.0, Arg(5), 0.0).Vector();
	const FVector2D Foot = Target(1);
	const double Bottom = Arg(3), Top = Arg(4);
	const bool bGrounded = Player->GetCharacterMovement()->IsMovingOnGround();
	constexpr int32 LetGo = 100;

	if (Args.IsValidIndex(6))
	{
		// climb x y bottom top yaw height: lets go at this height over the bottom. One has to stand at the foot then, and nowhere else.
		if (Phase != LetGo && Player->IsClimbing() && FeetZ() - Bottom > Arg(6))
		{
			Phase = LetGo;
			PhaseStart = Time;
			bWentDark = false;
		}
		if (Phase == LetGo)
		{
			if (Time - PhaseStart < 0.1 && !bVR)
			{
				Press(Set->Jump);
			}
			bWentDark |= Player->IsRecovering();
			if (Time - PhaseStart > 1.0 && bGrounded && !Player->IsRecovering())
			{
				const double Missed = FVector::Dist(FVector(Foot, Bottom), FVector(FVector2D(Player->GetActorLocation()), FeetZ()));
				Note(FString::Printf(TEXT("let go %.0f cm up, stands %.0f cm from the foot of the ladder, picture went dark: %d"), Arg(6), Missed, bWentDark));
				if (Missed > 300.0)
				{
					Fail(TEXT("not at the foot of the ladder"));
				}
				Next();
			}
			return;
		}
	}
	if (Time - StepStart > 40.0)
	{
		Fail(TEXT("did not get up"));
		Player->SetActorLocation(FVector(Foot - FVector2D(Out) * 80.0, Top + 95.0), false, nullptr, ETeleportType::TeleportPhysics);
		Next();
		return;
	}
	if (bGrounded && FeetZ() > Top - 10.0)
	{
		Note(FString::Printf(TEXT("ladder climbed in %.1f s"), Time - StepStart));
		if (bVR)
		{
			GetHand(true)->SetRelativeLocationAndRotation(HandRest * FVector(1, -1, 1), FRotator::ZeroRotator);
			GetHand(false)->SetRelativeLocationAndRotation(HandRest, FRotator::ZeroRotator);
		}
		Next();
		return;
	}
	if (!bVR)
	{
		Look((-Out).Rotation().Yaw, 10.f);
		Press(Set->Move, FVector(0.0, 1.0, 0.0));
		if (Phase == 0 && FeetZ() > (Bottom + Top) * 0.5)
		{
			Phase = 1;
			Shot(TEXT("climb"));
		}
		return;
	}

	// Hand over hand: one hand grabs a rung, is pulled down, then the other grabs further up.
	if (Phase == 0)
	{
		if (TickWalk(Foot + FVector2D(Out) * 45.0, 8.f) || Time - StepStart > 3.0)
		{
			Look((-Out).Rotation().Yaw, 10.f);
			Phase = 1;
			PhaseStart = Time;
			bLeftHolds = false;
		}
		return;
	}
	USceneComponent* Hand = GetHand(bLeftHolds);
	const FVector Side = FVector::CrossProduct(FVector::UpVector, Out) * (bLeftHolds ? 12.0 : -12.0);
	if (Phase == 1)
	{
		if (FeetZ() > Top - 30.0)
		{
			return;     // both hands are open now, so the pawn has to put the player on the ledge
		}
		const double Rung = Bottom + RungSpacing * (FMath::RoundToDouble((FeetZ() + 145.0 - Bottom) / RungSpacing) - 0.5);
		// With pictures the button comes first and the hand later, as people do it.
		const double Early = bControlShots ? 0.2 : 0.0;
		Hand->SetWorldLocationAndRotation(FVector(Foot, Rung) + Side + Out * (Time - PhaseStart < Early ? 36.0 : 6.0), (-Out).Rotation());
		Press(bLeftHolds ? Set->InteractRight : Set->InteractLeft);     // the other hand still holds
		if (Time - PhaseStart > 0.1 + Early)
		{
			Phase = 2;
			PhaseStart = Time;
		}
		return;
	}
	Press(bLeftHolds ? Set->InteractLeft : Set->InteractRight);
	const double Pulled = Time - PhaseStart;
	if (bControlShots)
	{
		// Only the head turns to the hand that holds. The body goes on facing the ladder.
		UCameraComponent* Camera = Player->FindComponentByClass<UCameraComponent>();
		Camera->SetWorldRotation((Hand->GetComponentLocation() - Camera->GetComponentLocation()).Rotation());
	}
	if (bControlShots && Pulled > 0.1 + PullTime * 0.5 && Pulled - DeltaTime <= 0.1 + PullTime * 0.5)
	{
		Shot(FString::Printf(TEXT("rung_%.0f"), FeetZ() - Bottom));
	}
	if (Pulled > 0.1 && Pulled < 0.1 + PullTime)
	{
		Hand->AddRelativeLocation(FVector(0.0, 0.0, -PullLength * DeltaTime / PullTime));
	}
	if (Pulled > 0.15 + PullTime)
	{
		Phase = 1;
		PhaseStart = Time;
		bLeftHolds = !bLeftHolds;
	}
}

void UStratumRouteTest::Tick(float DeltaTime)
{
	AStratumCharacterBase* Player = GetPlayer(GetWorld());
	if (!Player || !Player->HasActorBegunPlay())
	{
		return;
	}
	Time += DeltaTime;
	if (Line < 0)
	{
		const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
		if (Time > 1.5 && (!Progress || Progress->IsReady()) && !Player->IsRecovering())
		{
			LowestZ = HighestZ = FeetZ();
			LastLocation = Player->GetActorLocation();
			if (bVR)
			{
				GetHand(true)->SetRelativeLocation(HandRest * FVector(1, -1, 1));
				GetHand(false)->SetRelativeLocation(HandRest);
				// Not saved, only for this run
				UStratumUserSettings::Get()->bTeleportMovement = false;
			}
			// So that whatever walks after a sprint really walks
			UStratumUserSettings::Get()->FlatRunStyle = UStratumUserSettings::Get()->VRRunStyle = EStratumRunStyle::Hold;
			UStratumUserSettings::Get()->bCalmRides = StratumDefaults::bCalmRides;
			Next();
		}
		return;
	}
	if (!Listening.IsEmpty() && Time > ListenUntil)
	{
		UAudioMixerBlueprintLibrary::StopRecordingOutput(this, EAudioRecordingExportType::WavFile, Listening, Label);
		Listening.Reset();
	}
	if (!Lines.IsValidIndex(Line) || Args[0] == TEXT("done"))
	{
		if (!Listening.IsEmpty())
		{
			return;
		}
		Finish();
		return;
	}

	const FVector Location = Player->GetActorLocation();
	const double Moved = FVector::Dist2D(Location, LastLocation);
	WalkedDistance += Player->GetCharacterMovement()->IsMovingOnGround() && Moved < 50.0 ? Player->GetCharacterMovement()->Velocity.Size2D() * DeltaTime : 0.0;
	LastLocation = Location;
	LowestZ = FMath::Min(LowestZ, double(FeetZ()));
	HighestZ = FMath::Max(HighestZ, double(FeetZ()));
	EdgesMost = FMath::Max(EdgesMost, GetEdges());

	const UStratumInputSet* Set = UStratumSettings::GetInputSet();
	const FString& Command = Args[0];
	const double Elapsed = Time - StepStart;
	if (FilmEvery > 0.0 && Time >= NextFilm && Command != TEXT("shot") && Command != TEXT("act") && Command != TEXT("card"))
	{
		NextFilm = Time + FilmEvery;
		// Named by the time in hundredths, so a film can have many pictures per second.
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("RouteTests") / Label / FString::Printf(TEXT("film_%06d.png"), FMath::RoundToInt32(Time * 100.0)), false, false);
	}
	auto PutAt = [this, Player](const FVector2D& Point, double Floor)
	{
		Player->PlaceBody(FVector(Point, Floor + 92.0), Player->GetViewRotation().Yaw);
	};

	if (Command == TEXT("stray"))
	{
		TickStray();
		return;
	}
	if (Command == TEXT("leap"))
	{
		TickLeap();
		return;
	}
	if (Player->IsRecovering() && Command != TEXT("fall") && Command != TEXT("light") && !(Command == TEXT("climb") && Args.IsValidIndex(6)))
	{
		if (!bWasRecovering)
		{
			bWasRecovering = true;
			Fail(TEXT("fell"));
		}
		return;
	}
	if (bWasRecovering)
	{
		// Go on behind the place that went wrong, so one mistake does not hide the rest.
		bWasRecovering = false;
		const int32 At = Command == TEXT("jump") || Command == TEXT("drop") ? 3 : 1;
		if (Args.IsValidIndex(At + 2))
		{
			PutAt(Target(At), Arg(At + 2));
		}
		Next();
		return;
	}

	if (Command == TEXT("sprint"))
	{
		// The button is held like a player would, so the speed has to come from it
		Press(Set->Sprint);
		TopSpeed = FMath::Max(TopSpeed, Player->GetVelocity().Size2D());
	}
	if (Command == TEXT("walk") || Command == TEXT("sprint"))
	{
		if (TickWalk(Target(1), 25.f))
		{
			CheckFloor(3);
			if (Command == TEXT("sprint"))
			{
				Note(FString::Printf(TEXT("sprinted with %.0f cm/s"), TopSpeed));
				if (TopSpeed < Player->GetCharacterMovement()->GetMaxSpeed() - 5.0 || !Player->IsSprinting())
				{
					Fail(TEXT("not sprinting"));
				}
				TopSpeed = 0.0;
			}
			Next();
		}
		else if (Time - LastProgress > StuckTime)
		{
			Fail(TEXT("stuck"));
			PutAt(Target(1), Args.IsValidIndex(3) ? Arg(3) : FeetZ());
			Next();
		}
	}
	else if (Command == TEXT("jump"))
	{
		if (Phase == 0)
		{
			if (TickWalk(Target(1), 15.f))
			{
				Phase = 1;
				PhaseStart = Time;
			}
			else if (Time - LastProgress > StuckTime)
			{
				Fail(TEXT("stuck before the jump"));
				PutAt(Target(3), Arg(5));
				Next();
			}
		}
		else
		{
			const double Air = Time - PhaseStart;
			StepTowards(Target(3));
			// The body jumps where the last input pointed, so look there first. The flat one turns a frame later,
			// so that takes two frames. It matters for tests with -FPS=30
			const double Frame = GetWorld()->GetDeltaSeconds();
			if (Air > FMath::Max(0.03, 1.5 * Frame) && Air < FMath::Max(0.12, 3.5 * Frame))
			{
				Press(Set->Jump);
			}
			else if (Air > 0.3 && Player->GetCharacterMovement()->IsMovingOnGround())
			{
				const double Missed = FVector2D::Distance(Target(3), FVector2D(Location));
				if (Missed > 170.0)
				{
					Fail(FString::Printf(TEXT("landed %.0f cm from the target"), Missed));
					PutAt(Target(3), Arg(5));
				}
				CheckFloor(5);
				Next();
			}
			else if (Air > 4.0)
			{
				Fail(TEXT("did not land"));
				PutAt(Target(3), Arg(5));
				Next();
			}
		}
	}
	else if (Command == TEXT("drop"))
	{
		// Jumps always carry far, so a careful player walks over the edge instead, just as fast as it takes to land there
		if (Phase == 0)
		{
			if (TickWalk(Target(1), 15.f))
			{
				Phase = 1;
				PhaseStart = Time;
				const UCharacterMovementComponent* Movement = Player->GetCharacterMovement();
				const double AirTime = FMath::Sqrt(2.0 * FMath::Max(FeetZ() - Arg(5), 20.0) / FMath::Abs(Movement->GetGravityZ()));
				DropPace = FMath::Clamp(FVector2D::Distance(Target(1), Target(3)) / AirTime / Movement->GetMaxSpeed(), 0.4, 1.0);
			}
			else if (Time - LastProgress > StuckTime)
			{
				Fail(TEXT("stuck before the edge"));
				PutAt(Target(3), Arg(5));
				Next();
			}
		}
		else if (Player->GetCharacterMovement()->IsMovingOnGround() && FMath::Abs(FeetZ() - Arg(5)) < FloorTolerance)
		{
			const double Missed = FVector2D::Distance(Target(3), FVector2D(Location));
			if (Missed > 170.0)
			{
				Fail(FString::Printf(TEXT("landed %.0f cm from the target"), Missed));
				PutAt(Target(3), Arg(5));
			}
			Next();
		}
		else if (Time - PhaseStart > 5.0)
		{
			Fail(TEXT("did not get down"));
			PutAt(Target(3), Arg(5));
			Next();
		}
		else if (FVector2D::Distance(Target(3), FVector2D(Location)) > 20.0)
		{
			StepTowards(Target(3), DropPace);
		}
	}
	else if (Command == TEXT("climb"))
	{
		TickClimb(DeltaTime);
	}
	else if (Command == TEXT("use"))
	{
		TickUse();
	}
	else if (Command == TEXT("pull"))
	{
		TickPull();
	}
	else if (Command == TEXT("carry") || Command == TEXT("throw"))
	{
		TickCarry(DeltaTime);
	}
	else if (Command == TEXT("touch"))
	{
		TickTouch();
	}
	else if (Command == TEXT("stick"))
	{
		TickStick();
	}
	else if (Command == TEXT("pace"))
	{
		TickPace();
	}
	else if (Command == TEXT("run"))
	{
		const int32 Style = TArray<FString>({ TEXT("hold"), TEXT("toggle"), TEXT("always"), TEXT("stick") }).Find(Args[1]);
		if (Style == INDEX_NONE)
		{
			Fail(TEXT("there is no such way to run"));
		}
		else
		{
			RunStyle = Args[1];
			UStratumUserSettings::Get()->FlatRunStyle = UStratumUserSettings::Get()->VRRunStyle = static_cast<EStratumRunStyle>(Style);
		}
		Next();
	}
	else if (Command == TEXT("calm"))
	{
		UStratumUserSettings* Settings = UStratumUserSettings::Get();
		Settings->bCalmRides = Arg(1) > 0.0;
		// Whoever has chosen darker edges for walking has them all the time, and would not see a difference
		Settings->Vignette = EStratumVignette::Off;
		EdgesBefore = EdgesMost = GetEdges();
		EdgesSince = Time;
		Next();
	}
	else if (Command == TEXT("edges"))
	{
		const bool bDarker = EdgesMost > EdgesBefore + 0.3f;
		Note(FString::Printf(TEXT("edges of the view with 'Calm rides' %s: %.2f at first, up to %.2f in the %.1f s since then, now %.2f"), UStratumUserSettings::Get()->bCalmRides ? TEXT("on") : TEXT("off"),
			EdgesBefore, EdgesMost, Time - EdgesSince, GetEdges()));
		if (bDarker != (Arg(1) > 0.0))
		{
			Fail(bDarker ? TEXT("the edges became darker") : TEXT("the edges stayed as they were"));
		}
		Next();
	}
	else if (Command == TEXT("mark"))
	{
#if UE_BUILD_SHIPPING
		Note(TEXT("players have no key for marks"));
		Next();
#else
		if (Phase == 0)
		{
			Phase = 1 + Player->GetMarks();
			Press(UStratumSettings::GetInputSet()->Mark);
		}
		else if (Elapsed > 0.2)
		{
			if (Player->GetMarks() != Phase)
			{
				Fail(TEXT("no mark was set"));
			}
			Next();
		}
#endif
	}
	else if (Command == TEXT("crank"))
	{
		TickCrank();
	}
	else if (Command == TEXT("wait") || Command == TEXT("ride") || Command == TEXT("still"))
	{
		AStratumMover* Mover = Cast<AStratumMover>(FindLabel(Args[1]));
		if (!Mover)
		{
			Fail(TEXT("no such mover"));
			Next();
			return;
		}
		if (Command == TEXT("still"))
		{
			if (Mover->IsMoving())
			{
				Fail(TEXT("it moves"));
				Next();
			}
			else if (Elapsed > 0.5)
			{
				Note(FString::Printf(TEXT("%s stands still, as it should"), *Args[1]));
				Next();
			}
			return;
		}
		float Limit = Mover->EndOffset.Size() / Mover->Speed + 5.f;
		if (Mover->Acceleration > 0.f)
		{
			// Speeding up and slowing down, also around every slow part
			Limit += (1 + Mover->SlowParts.Num()) * Mover->Speed / Mover->Acceleration;
			for (const FStratumSlowPart& Part : Mover->SlowParts)
			{
				Limit += (Part.To - Part.From) * (1.f / Part.Speed - 1.f / Mover->Speed);
			}
		}
		const bool bArrived = Mover->GetProgress() >= Arg(2) && (Arg(2) > 0.0 || Mover->GetProgress() <= 0.f);
		if (Elapsed > Limit)
		{
			Fail(FString::Printf(TEXT("progress is only %.2f"), Mover->GetProgress()));
			Next();
		}
		else if (Command == TEXT("wait"))
		{
			if (bArrived)
			{
				Next();
			}
		}
		else if (Phase == 0 && bArrived)
		{
			// Platforms are up to 8 m wide
			const FBoxSphereBounds Platform = Mover->GetMovingMesh()->Bounds;
			const FVector FromMiddle = (Location - Platform.Origin).GetAbs();
			if (FromMiddle.X > Platform.BoxExtent.X || FromMiddle.Y > Platform.BoxExtent.Y || FMath::Abs(Mover->GetMovingMesh()->GetComponentLocation().Z - FeetZ()) > 30.0)
			{
				Fail(TEXT("the player is not on it"));
			}
			Phase = 1;
			PhaseStart = Time;
		}
		else if (Phase >= 1)
		{
			Look(Arg(4), Arg(5));
			if (Phase == 1 && Time - PhaseStart > 0.1)
			{
				Phase = 2;
				Shot(Args[3]);
			}
			if (Time - PhaseStart > 0.2)
			{
				Next();
			}
		}
	}
	else if (Command == TEXT("arrive"))
	{
		// Waits for the moment in which something that moves by itself gets to its start (0) or end (1), so there is the whole pause to step on it.
		const AStratumMover* Mover = Cast<AStratumMover>(FindLabel(Args[1]));
		const bool bThere = Mover && !Mover->IsMoving() && FMath::IsNearlyEqual(Mover->GetProgress(), float(Arg(2)), 0.01f);
		if (!Mover || !Mover->IsCycling() || Elapsed > Mover->GetCycleTime() + 5.f)
		{
			Fail(TEXT("it does not come"));
			Next();
		}
		else if (Phase == 0 && !bThere)
		{
			Phase = 1;
		}
		else if (Phase == 1 && bThere)
		{
			Next();
		}
	}
	else if (Command == TEXT("power") || Command == TEXT("send"))
	{
		// For parts that begin behind a mechanism of an earlier part. In one go it has been used long ago, and this changes nothing
		IStratumSwitchable* Switchable = Cast<IStratumSwitchable>(FindLabel(Args[1]));
		if (!Switchable)
		{
			Fail(TEXT("nothing to switch on"));
		}
		else
		{
			// A relay waits for several signals. These come from nobody it knows, so each one counts.
			const AStratumRelay* Relay = Cast<AStratumRelay>(FindLabel(Args[1]));
			const int32 Signals = Relay ? FMath::Max(Relay->Needed - Relay->GetCount(), 1) : 1;
			for (int32 Index = 0; Index < Signals; ++Index)
			{
				Switchable->ApplyAction(Command == TEXT("send") ? EStratumControlAction::MoveToEnd : EStratumControlAction::PowerOn);
			}
		}
		Next();
	}
	else if (Command == TEXT("turn"))
	{
		const AStratumTurntable* Table = Cast<AStratumTurntable>(FindLabel(Args[1]));
		const int32 Stop = static_cast<int32>(Arg(2));
		if (!Table || !Table->Stops.IsValidIndex(Stop))
		{
			Fail(TEXT("no such turntable or stop"));
			Next();
		}
		else if (Table->IsAtStop(Stop))
		{
			Next();
		}
		else if (Elapsed > 360.0 / FMath::Max(Table->Speed, 0.1f) + 2.0 * Table->RampTime + 5.0)
		{
			Fail(FString::Printf(TEXT("it is %s stop %d"), Table->IsTurning() ? TEXT("on the way to") : TEXT("at"), Table->GetStop()));
			Next();
		}
	}
	else if (Command == TEXT("carrier"))
	{
		const AStratumCarrierLine* Carriers = Cast<AStratumCarrierLine>(FindLabel(Args[1]));
		const FVector Point(Arg(2), Arg(3), Arg(4));
		const float Wait = Carriers ? Carriers->GetTimeUntilCarrierAt(Point, Args.IsValidIndex(5) ? Arg(5) : 20.f) : -1.f;
		if (Wait < 0.f)
		{
			Fail(Carriers ? TEXT("no carrier ever gets there") : TEXT("no such line"));
			Next();
			return;
		}
		if (Phase == 0 && (Wait > 0.f || Carriers->PauseAt.IsEmpty()))
		{
			Phase = 1;
			Deadline = Time + Wait + 5.0;
		}
		if (Phase == 1 && Wait <= 0.f)
		{
			Next();
		}
		else if (Phase == 1 ? Time > Deadline : Elapsed > Carriers->PauseTime + 60.0)
		{
			Fail(TEXT("the carrier does not come"));
			Next();
		}
	}
	else if (Command == TEXT("gone") || Command == TEXT("open") || Command == TEXT("ready"))
	{
		const AActor* Actor = FindLabel(Args[1]);
		const AStratumDrifter* Drifter = Cast<AStratumDrifter>(Actor);
		const AStratumMover* Mover = Cast<AStratumMover>(Actor);
		const AStratumBlinds* Blinds = Cast<AStratumBlinds>(Actor);
		const AStratumLoadArea* Area = Cast<AStratumLoadArea>(Actor);
		const AStratumLoosePlate* Plate = Cast<AStratumLoosePlate>(Actor);
		const bool bGone = Command == TEXT("gone");
		const bool bOpen = Command == TEXT("open");
		const double Limit = bGone ? 180.0 : 60.0;
		if (bGone ? !Drifter && !Mover && !Plate : bOpen ? !Blinds : !Area)
		{
#if UE_BUILD_SHIPPING
			// Drifters have no tag with their label, and shipping builds don't know the labels of the editor
			if (bGone)
			{
				Note(FString::Printf(TEXT("%s can't be checked in a shipping build"), *Args[1]));
				Next();
				return;
			}
#endif
			Fail(TEXT("no such actor"));
			Next();
		}
		else if (bGone ? (Drifter ? Drifter->HasLeft() : Plate ? Plate->IsGone() : Mover->IsGone()) : bOpen ? Blinds->IsOpen() : Area->IsReady())
		{
			Note(FString::Printf(TEXT("%s is %s after %.1f s"), *Args[1], *Command, Elapsed));
			Next();
		}
		else if (Elapsed > Limit)
		{
			Fail(TEXT("it takes too long"));
			Next();
		}
	}
	else if (Command == TEXT("view"))
	{
		// The camera follows one frame later.
		if (Elapsed > 0.1)
		{
			FVector Eyes;
			FRotator Rotation;
			GetWorld()->GetFirstPlayerController()->GetPlayerViewPoint(Eyes, Rotation);
			if (FMath::Abs(FMath::FindDeltaAngleDegrees(Rotation.Yaw, Arg(1))) > Arg(2))
			{
				Fail(FString::Printf(TEXT("the player looks at %.0f degrees"), Rotation.Yaw));
			}
			Next();
		}
	}
	else if (Command == TEXT("lit"))
	{
		// lit <lamp> <0|1|try>: is it on, or does it just answer a cord without power
		const AStratumHomeLamp* Lamp = Cast<AStratumHomeLamp>(FindLabel(Args[1]));
		const bool bTry = Args[2] == TEXT("try");
		if (!Lamp)
		{
			Fail(TEXT("no such lamp"));
			Next();
		}
		else if (bTry ? Lamp->IsRefusing() && !Lamp->IsLit() : Lamp->IsLit() == (Arg(2) > 0.5) && !Lamp->IsRefusing())
		{
			Note(FString::Printf(TEXT("%s: %s after %.1f s"), *Args[1], *Args[2], Elapsed));
			Next();
		}
		else if (Elapsed > 4.0)
		{
			Fail(FString::Printf(TEXT("it is %s"), Lamp->IsRefusing() ? TEXT("still answering") : Lamp->IsLit() ? TEXT("on") : TEXT("dark")));
			Next();
		}
	}
	else if (Command == TEXT("stack"))
	{
		const AStratumLooseStack* Stack = Cast<AStratumLooseStack>(FindLabel(Args[1]));
		if (Args.IsValidIndex(4) && Args[4] == (bVR ? TEXT("flat") : TEXT("vr")))
		{
			Next();
			return;
		}
		// A moment for what the last command did
		if (Stack && (Elapsed < 0.1 || !Stack->IsAtRest()) && Elapsed < 20.0)
		{
			return;
		}
		if (!Stack)
		{
			Fail(TEXT("no such tower"));
		}
		else
		{
			constexpr double MostReach = 250.0;
			Note(FString::Printf(TEXT("%s: its top is %.1f cm high, %d of %d pieces moved, the furthest is %.0f cm away, still after %.1f s"), *Args[1], Stack->GetTop(), Stack->GetNumMoved(), Stack->Pieces.Num(), Stack->GetReach(), Elapsed));
			if (!Stack->IsAtRest())
			{
				Fail(TEXT("it does not come to rest"));
			}
			else if (Stack->GetTop() < Arg(2) || Stack->GetTop() > Arg(3))
			{
				Fail(TEXT("it is not as high as it should be"));
			}
			else if (Stack->GetReach() > MostReach)
			{
				Fail(TEXT("a piece flew away"));
			}
			if (Args.IsValidIndex(5))
			{
				Shot(Args[5]);
			}
		}
		Next();
	}
	else if (Command == TEXT("train"))
	{
		const AStratumMaglev* Train = Cast<AStratumMaglev>(FindLabel(Args[1]));
		const double Part = Arg(2);
		if (!Train)
		{
			Fail(TEXT("no such train"));
			Next();
		}
		else if (Part <= 0.0 || Part >= 1.0 ? Train->IsOpenAt(Part >= 1.0)
			: Train->IsRiding() && (Train->IsHeadingToB() ? Train->GetProgress() >= Part : Train->GetProgress() <= Part))
		{
			Note(FString::Printf(TEXT("%s is at %.3f of its way"), *Args[1], Train->GetProgress()));
			Next();
		}
		else if (Elapsed > 150.0)
		{
			Fail(FString::Printf(TEXT("the train is at %.3f of its way"), Train->GetProgress()));
			Next();
		}
	}
	else if (Command == TEXT("expect"))
	{
		const AActor* Last = GetWorld()->GetSubsystem<UStratumProgress>() ? GetWorld()->GetSubsystem<UStratumProgress>()->GetLastSphere() : nullptr;
		if (Last ? Stratum::GetLabel(Last) == Args[1] : Args[1] == TEXT("None"))
		{
			Note(FString::Printf(TEXT("%s is awake"), *Args[1]));
			Next();
		}
		else if (Elapsed > 1.0)
		{
			Fail(FString::Printf(TEXT("last sphere is %s"), *Stratum::GetLabel(Last)));
			Next();
		}
	}
	else if (Command == TEXT("light"))
	{
		const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
		if (Phase == 0)
		{
			Phase = 1;
			BestDistance = Progress ? Progress->GetFalls() : 0.0;
			Player->ReturnToLight();
			if (!Player->IsRecovering())
			{
				Fail(TEXT("does not go back to the light"));
				Next();
			}
		}
		else if (!Player->IsRecovering())
		{
			FTransform Respawn;
			if (!Progress || !Progress->GetRespawn(Respawn) || FVector::Dist(Respawn.GetLocation(), Location) > 60.0)
			{
				Fail(FString::Printf(TEXT("came back to the wrong place, expected %s"), *Respawn.GetLocation().ToCompactString()));
			}
			else if (Progress->GetFalls() != FMath::RoundToInt32(BestDistance))
			{
				Fail(TEXT("the way back to the light counts as a fall"));
			}
			else
			{
				Note(FString::Printf(TEXT("back at %s, without a fall"), *Stratum::GetLabel(Progress->GetLastSphere())));
			}
			Next();
		}
	}
	else if (Command == TEXT("linear"))
	{
		Look(Arg(2), Arg(3));
		// Haze is not exposed like the rest, so in a picture without exposure it has four times its share.
		const auto DimHaze = [this](float Part)
		{
			for (const AStaticMeshActor* Each : TActorRange<AStaticMeshActor>(GetWorld()))
			{
				UStaticMeshComponent* Mesh = Each->GetStaticMeshComponent();
				const UMaterialInterface* Look = Mesh->GetMaterial(0);
				const TArray<float>& Data = Mesh->GetDefaultCustomPrimitiveData().Data;
				for (int32 Index = 0; Index < 3 && Look && Look->GetName() == TEXT("M_Haze") && Data.IsValidIndex(Index); ++Index)
				{
					Mesh->SetCustomPrimitiveDataFloat(Index, Data[Index] * Part);
				}
			}
		};
		if (Phase == 0 && Elapsed > 0.5)
		{
			Phase = 1;
			Shot(Args[1]);
		}
		else if (Phase == 1 && Elapsed > 1.0)
		{
			Phase = 2;
			DimHaze(0.25f);
			const UCameraComponent* Camera = Player->FindComponentByClass<UCameraComponent>();
			FActorSpawnParameters Parameters;
			Parameters.ObjectFlags |= RF_Transient;
			ASceneCapture2D* Taker = GetWorld()->SpawnActor<ASceneCapture2D>(Camera->GetComponentLocation(), Camera->GetComponentRotation(), Parameters);
			UTextureRenderTarget2D* Target = NewObject<UTextureRenderTarget2D>(Taker);
			Target->RenderTargetFormat = RTF_RGBA16f;
			Target->InitAutoFormat(1280, 720);
			USceneCaptureComponent2D* Component = Taker->GetCaptureComponent2D();
			Component->TextureTarget = Target;
			Component->CaptureSource = SCS_SceneColorHDRNoAlpha;
			Component->FOVAngle = Camera->FieldOfView;
			// The mist needs a few frames until it is still
			Component->bAlwaysPersistRenderingState = true;
			Component->bCaptureEveryFrame = true;
			Component->HiddenActors.Add(Player);
			Capture = Taker;
		}
		else if (Phase == 2 && Elapsed > 3.5)
		{
			DimHaze(1.f);
			UKismetRenderingLibrary::ExportRenderTarget(this, Capture->GetCaptureComponent2D()->TextureTarget, FPaths::ProjectSavedDir() / TEXT("RouteTests") / Label, Args[1] + TEXT(".exr"));
			Capture->Destroy();
			Next();
		}
	}
	else if (Command == TEXT("unsaved"))
	{
		if (Phase == 0)
		{
			const bool bFailed = GetWorld()->GetSubsystem<UStratumProgress>()->HasSaveFailed();
			if (bFailed != (Arg(1) > 0.0))
			{
				Fail(bFailed ? TEXT("the last save could not be written") : TEXT("the last save was written"));
			}
			if (!Args.IsValidIndex(2) || !bShots)
			{
				Next();
				return;
			}
			Phase = 1;
			Press(UStratumSettings::GetInputSet()->Menu);
		}
		else if (Phase == 1 && Elapsed > 1.0)
		{
			Phase = 2;
			if (!GetWorld()->GetSubsystem<UStratumMenu>()->IsOpen())
			{
				Fail(TEXT("the menu did not open"));
			}
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("RouteTests") / Label / Args[2] + TEXT(".png"), true, false);
		}
		else if (Phase == 2 && Elapsed > 1.4)
		{
			Phase = 3;
			Press(UStratumSettings::GetInputSet()->Menu);
		}
		else if (Phase == 3 && Elapsed > 2.4)
		{
			Next();
		}
	}
	else if (Command == TEXT("earlier"))
	{
		const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
		const bool bThere = Progress && Progress->HasEarlierGame();
		const FString Text = bThere ? FString::Printf(TEXT("there is a game from before, %.0f s long"), Progress->GetEarlierGameTime()) : FString(TEXT("there is no game from before"));
		bThere == (Arg(1) > 0.0) ? Note(Text) : Fail(Text);
		Next();
	}
	else if (Command == TEXT("over") || Command == TEXT("back"))
	{
		if (Phase == 0)
		{
			// Written now, because the next world begins without it.
			Phase = 1;
			Note(FString::Printf(TEXT("RESULT %s: %d failures, then %s"), *Label, Fails, *Command));
			FFileHelper::SaveStringToFile(Report, *(FPaths::ProjectSavedDir() / TEXT("RouteTests") / Label + TEXT(".txt")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
			GMapRestarted = true;
			UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
			Command == TEXT("over") ? Progress->StartOver() : Progress->BringBackEarlierGame();
		}
	}
	else if (Command == TEXT("blocked"))
	{
		const double Distance = FVector2D::Distance(Target(1), FVector2D(Location));
		if (Phase == 0)
		{
			Phase = 1;
			Mark = Location;
			BestDistance = Distance;
		}
		StepTowards(Target(1));
		if (Args.IsValidIndex(3) && FMath::Frac(Elapsed) < 0.05)
		{
			Press(Set->Jump);
		}
		if (Distance < 40.0)
		{
			Fail(TEXT("nothing in the way"));
			Next();
		}
		else if (Elapsed > BestDistance / 250.0 + 1.0)
		{
			Note(FString::Printf(TEXT("blocked %.0f cm before %s %s"), Distance, *Args[1], *Args[2]));
			Next();
		}
	}
	else if (Command == TEXT("fall"))
	{
		if (Player->IsRecovering())
		{
			Phase = 1;
		}
		else if (Phase == 0)
		{
			StepTowards(Target(1));
			if (Elapsed > 12.0)
			{
				Fail(TEXT("did not fall"));
				Next();
			}
		}
		else
		{
			FTransform Respawn;
			const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
			const AStratumFallZone* Zone = Args.IsValidIndex(3) ? Cast<AStratumFallZone>(FindLabel(Args[3])) : nullptr;
			FVector Expected = Player->GetSafeLocation();
			FString Place = TEXT("the last ledge");
			const FString& ReturnedTo = Player->GetLastReturn();
			if (Args.IsValidIndex(4) && Args[4] != ReturnedTo)
			{
				Fail(FString::Printf(TEXT("came back to the %s instead of the %s"), *ReturnedTo, *Args[4]));
				Next();
				return;
			}
			if (Zone && ReturnedTo == TEXT("zone"))
			{
				Expected = Zone->GetRespawn(*Player).GetLocation();
				Place = Args[3];
			}
			else if (ReturnedTo == TEXT("sphere") && Progress && Progress->GetRespawn(Respawn))
			{
				Expected = Respawn.GetLocation();
				Place = Stratum::GetLabel(Progress->GetLastSphere());
			}
			if (Args.IsValidIndex(3) && !Zone)
			{
				Fail(TEXT("no such fall zone"));
			}
			else if (FVector::Dist(Expected, Location) > 60.0)
			{
				Fail(FString::Printf(TEXT("came back to the wrong place, expected %s"), *Expected.ToCompactString()));
			}
			else
			{
				Note(FString::Printf(TEXT("fell and came back to %s"), *Place));
			}
			Next();
		}
	}
	else if (Command == TEXT("teleport"))
	{
		if (!bVR)
		{
			if (Arg(3) > 0.0)
			{
				PutAt(Target(1), Arg(4));
			}
			Next();
			return;
		}
		UStratumUserSettings::Get()->bTeleportMovement = true;
		if (Phase == 0)
		{
			Mark = Location;
			Phase = 1;
		}
		if (Phase == 1)
		{
			Face(Target(1));
			// Aim the thrown arc (900 cm/s) so that it lands at the target.
			USceneComponent* Hand = GetHand(true);
			Hand->SetRelativeLocation(FVector(30.f, 0.f, 130.f));
			const FVector From = Hand->GetComponentLocation();
			const FVector2D Way = Target(1) - FVector2D(From);
			const double D = Way.Size(), H = Arg(4) - From.Z, V2 = 900.0 * 900.0, G = -GetWorld()->GetGravityZ();
			const double Root = V2 * V2 - G * (G * D * D + 2.0 * H * V2);
			const double Pitch = Root > 0.0 ? FMath::RadiansToDegrees(FMath::Atan2(V2 - FMath::Sqrt(Root), G * D)) : 45.0;
			Hand->SetWorldRotation(FRotator(Pitch, FMath::RadiansToDegrees(FMath::Atan2(Way.Y, Way.X)), 0.0));
			// With "trigger" at the end of the line the way of the real key, otherwise the stick
			const bool bTrigger = Args.IsValidIndex(5) && Args[5] == TEXT("trigger");
			const auto Pull = [this](EInputEvent Event)
			{
				UGameViewportClient* Client = GetWorld()->GetGameViewport();
				Client->InputKey(FInputKeyEventArgs(Client->Viewport, FInputDeviceId::CreateFromInternalId(0), FKey(TEXT("OculusTouch_Left_Trigger_Click")), Event,
					FPlatformTime::Cycles64()));
			};
			if (bTrigger && !bPulled)
			{
				bPulled = true;
				Pull(IE_Pressed);
			}
			if (Elapsed < 0.6)
			{
				if (!bTrigger)
				{
					Press(Set->Move, FVector(0.0, 1.0, 0.0));
				}
			}
			else
			{
				if (bTrigger)
				{
					bPulled = false;
					Pull(IE_Released);
				}
				Phase = 2;
			}
		}
		else if (Elapsed > 1.0)
		{
			const double Missed = FVector2D::Distance(Target(1), FVector2D(Location));
			const bool bMoved = FVector::Dist2D(Mark, Location) > 60.0;
			if (Arg(3) > 0.0 && Missed > 80.0)
			{
				Fail(FString::Printf(TEXT("teleport refused or %.0f cm off"), Missed));
				PutAt(Target(1), Arg(4));
			}
			else if (Arg(3) <= 0.0 && bMoved)
			{
				Fail(TEXT("teleport should have been refused"));
				PutAt(FVector2D(Mark), Mark.Z - 90.0);
			}
			else
			{
				Note(Arg(3) > 0.0 ? TEXT("teleported") : TEXT("teleport refused, as it should"));
			}
			UStratumUserSettings::Get()->bTeleportMovement = false;
			GetHand(true)->SetRelativeLocationAndRotation(HandRest * FVector(1, -1, 1), FRotator::ZeroRotator);
			Next();
		}
	}
	else if (Command == TEXT("shot"))
	{
		Look(Arg(2), Arg(3));
		if (!bShots)
		{
			Next();
		}
		else if (bLampPairs)
		{
			// Off, picture, on, picture, and back to what it was
			constexpr double Step = 0.15;
			if (Phase == 0)
			{
				Phase = 1;
				bLampBefore = Player->IsLampOn();
				Player->SetLampOn(false);
			}
			else if (Phase == 1 && Elapsed > Step)
			{
				Phase = 2;
				Shot(Args[1] + TEXT("_off"));
			}
			else if (Phase == 2 && Elapsed > 2.0 * Step)
			{
				Phase = 3;
				Player->SetLampOn(true);
			}
			else if (Phase == 3 && Elapsed > 3.0 * Step)
			{
				Phase = 4;
				if (Player->IsLampOn())
				{
					Shot(Args[1] + TEXT("_on"));
				}
			}
			else if (Phase == 4 && Elapsed > 4.0 * Step)
			{
				Player->SetLampOn(bLampBefore);
				Next();
			}
		}
		else if (Phase == 0 && Elapsed > 0.2)
		{
			Phase = 1;
			Shot(Args[1]);
		}
		else if (bFlicker && Phase >= 1 && Elapsed > 0.3 && Elapsed < 0.5)
		{
			// The same picture again with another near clipping plane. That moves nothing in the picture, but the depth is rounded
			// differently, so only surfaces that fight for the same place look different.
			GNearClippingPlane = NearPlane * 0.73f;
			if (Phase == 1 && Elapsed > 0.4)
			{
				Phase = 2;
				Shot(Args[1] + TEXT("_b"));
			}
		}
		else if (Elapsed > 0.3)
		{
			GNearClippingPlane = NearPlane;
			Next();
		}
	}
	else if (Command == TEXT("hands"))
	{
		// Pitch, yaw and roll of both hands, then where they are: ahead, to the side, up. The left one is mirrored. Only for the VR pawn, for pictures.
		const FVector Place(Arg(4), Arg(5), Arg(6));
		GetHand(false)->SetRelativeLocationAndRotation(Place, FRotator(Arg(1), Arg(2), Arg(3)));
		GetHand(true)->SetRelativeLocationAndRotation(Place * FVector(1, -1, 1), FRotator(Arg(1), -Arg(2), -Arg(3)));
		Next();
	}
	else if (Command == TEXT("dump"))
	{
		// Everything that is drawn or shines around the player, to compare two ways that lead to the same spot
		TArray<FString> Seen;
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			It->ForEachComponent<USceneComponent>(false, [&](const USceneComponent* Part)
			{
				const bool bDrawn = Part->IsA<UPrimitiveComponent>() || Part->IsA<ULightComponentBase>();
				if (bDrawn && Part->IsRegistered() && Part->IsVisible() && !It->IsHidden()
					&& FMath::Sqrt(Part->Bounds.ComputeSquaredDistanceFromBoxToPoint(GetPlayer(GetWorld())->GetActorLocation())) < 6000.0)
				{
					const UStaticMeshComponent* Mesh = Cast<UStaticMeshComponent>(Part);
					Seen.Add(FString::Printf(TEXT("%s | %s | %s | at %s | half %s"), *Stratum::GetLabel(*It), *Part->GetName(),
						Mesh ? *GetNameSafe(Mesh->GetStaticMesh()) : *Part->GetClass()->GetName(), *Part->Bounds.Origin.ToCompactString(), *Part->Bounds.BoxExtent.ToCompactString()));
				}
			});
		}
		Seen.Sort();
		FFileHelper::SaveStringArrayToFile(Seen, *(FPaths::ProjectSavedDir() / TEXT("RouteTests") / Label + TEXT("_") + Args[1] + TEXT(".dump")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
		Next();
	}
	else if (Command == TEXT("act"))
	{
		// Phase 0 moves, 1 is after the jump, 2 waits until the picture is done
		Look(Arg(5), Arg(6));
		Press(UStratumSettings::GetInputSet()->Move, FVector(Arg(2), Arg(3), 0.0));
		if (Args[1].StartsWith(TEXT("sprint")))
		{
			Press(UStratumSettings::GetInputSet()->Sprint);
		}
		if (Phase == 0 && Args.IsValidIndex(7) && Elapsed > Arg(7))
		{
			Phase = 1;
			PhaseStart = Time;
		}
		if (Phase == 1 && Time - PhaseStart < 0.1)
		{
			Press(UStratumSettings::GetInputSet()->Jump);
		}
		if (Phase < 2 && Elapsed > Arg(4))
		{
			Phase = 2;
			Shot(Args[1]);
		}
		else if (Phase == 2 && Elapsed > Arg(4) + 0.05)
		{
			Next();
		}
	}
	else if (Command == TEXT("lamp"))
	{
		if (Phase == 0)
		{
			Phase = 1;
			// Whoever comes a long way may have it on already
			if (Player->IsLampOn() != (Arg(1) > 0.0))
			{
				Press(Set->Lamp);
			}
		}
		else if (Elapsed > 0.3)
		{
			if (Player->IsLampOn() != (Arg(1) > 0.0))
			{
				Fail(Player->IsLampOn() ? TEXT("the lamp is on") : TEXT("the lamp is off"));
			}
			else
			{
				Note(Arg(1) > 0.0 ? TEXT("the lamp is on") : TEXT("the lamp is off, as it should"));
			}
			Next();
		}
	}
	else if (Command == TEXT("card"))
	{
		// Phase 0 waits for the card, 1 presses everything too early, 2 holds some of it until the card listens, 3 lets go,
		// 4 takes the picture, 5 presses everything once by chance, 6 and 7 press the menu button twice and so close the card
		const UStratumMenu* Menu = GetWorld()->GetSubsystem<UStratumMenu>();
		const double Shown = Time - PhaseStart;
		if (Phase == 0 && Menu->IsOpen())
		{
			Phase = 1;
			PhaseStart = Time;
			Note(FString::Printf(TEXT("the card opened after %.1f s"), Elapsed));
		}
		else if (Phase == 0 && Elapsed > 8.0)
		{
			Fail(TEXT("the card did not open"));
			Next();
		}
		else if (Phase >= 1 && Phase <= 4 && !Menu->IsOpen())
		{
			Fail(FString::Printf(TEXT("the card closed after %.1f s"), Shown));
			Next();
		}
		else if (Phase == 1 && Shown > 1.0)
		{
			Phase = 2;
			if (Menu->IsListening())
			{
				Fail(TEXT("the card listens too early"));
			}
			Press(Set->Menu);
			APlayerController* PC = GetWorld()->GetFirstPlayerController();
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Enter, IE_Pressed, 1.f));
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Enter, IE_Released, 0.f));
		}
		else if (Phase == 2)
		{
			// On other pages each of these would run the first action.
			Press(Set->InteractRight);
			Press(Set->Move, FVector(1.0, 0.0, 0.0));
			Phase = Shown > 3.5 ? 3 : 2;
		}
		else if (Phase == 3 && Shown > 3.8)
		{
			Phase = 4;
			if (!Menu->IsListening())
			{
				Fail(TEXT("the card still ignores all input"));
			}
			if (bShots)
			{
				FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("RouteTests") / Label / Args[1] + TEXT(".png"), true, false);
			}
		}
		else if (Phase == 4 && Shown > 4.1)
		{
			// All at once, as if somebody grabbed the controllers. Only the menu button counts, and only as the first half of a choice.
			Phase = 5;
			PhaseStart = Time;
			Press(Set->Menu);
			Press(Set->InteractLeft);
			Press(Set->InteractRight);
			Press(Set->Turn, FVector(1.0, 0.0, 0.0));
		}
		else if (Phase == 5 && Shown > 1.0)
		{
			if (!Menu->IsOpen())
			{
				Fail(TEXT("one press closed the card"));
			}
			Phase = 6;
			PhaseStart = Time;
			Press(Set->Menu);
		}
		else if (Phase == 6 && Shown > 0.7)
		{
			// The stick from before may have taken back the first half of the choice, so it can need another press. Never more than two in a row.
			Phase = 7;
			PhaseStart = Time;
			if (Menu->IsOpen())
			{
				Press(Set->Menu);
			}
		}
		else if (Phase == 7 && Shown > 1.5)
		{
			if (Menu->IsOpen())
			{
				Fail(TEXT("the card did not close"));
			}
			Next();
		}
	}
	else if (Command == TEXT("record"))
	{
		if (Phase == 0)
		{
			Phase = 1;
			UAudioMixerBlueprintLibrary::StartRecordingOutput(this, Arg(2));
		}
		else if (Elapsed > Arg(2))
		{
			// Lands in Saved/BouncedWavFiles, other places are not allowed
			UAudioMixerBlueprintLibrary::StopRecordingOutput(this, EAudioRecordingExportType::WavFile, Args[1], Label);
			Next();
		}
	}
	else if (Command == TEXT("listen"))
	{
		// One at a time
		if (Listening.IsEmpty())
		{
			Listening = Args[1];
			ListenUntil = Time + Arg(2);
			UAudioMixerBlueprintLibrary::StartRecordingOutput(this, Arg(2));
			Next();
		}
	}
	else if (Command == TEXT("place"))
	{
		// Nobody can walk to a place that is not loaded, but this command goes there anyway: held up until there is a floor. Where there is none, the player falls.
		// Loading takes as long as ever while the time of a test runs up to three times as fast, so 40 s are about 15
		const FVector Feet(Target(1), Arg(3));
		PutAt(Target(1), Arg(3));
		if (Phase == 0)
		{
			Phase = 1;
			PhaseStart = Time;
		}
		FHitResult Floor;
		const FCollisionQueryParams Ignore(SCENE_QUERY_STAT(StratumRoutePlace), false, Player);
		if (Time - PhaseStart > 40.0 || GetWorld()->LineTraceSingleByChannel(Floor, Feet + FVector(0.0, 0.0, 50.0), Feet - FVector(0.0, 0.0, 300.0), ECC_Pawn, Ignore))
		{
			Next();
		}
	}
	else if (Command == TEXT("at"))
	{
		const double Missed = FVector2D::Distance(Target(1), FVector2D(Location));
		if (Missed > 100.0)
		{
			Fail(FString::Printf(TEXT("%.0f cm away"), Missed));
		}
		else
		{
			Note(TEXT("at the right place"));
		}
		CheckFloor(3);
		Next();
	}
	else if (Command == TEXT("press"))
	{
		// All keys in the same frame, on the same way as from the keyboard. The report says what they did to the window
		UGameViewportClient* Client = GetWorld()->GetGameViewport();
		if (Phase == 0)
		{
			Phase = 1;
			Note(FString::Printf(TEXT("window before: mode %d, %d x %d"), static_cast<int32>(GSystemResolution.WindowMode), GSystemResolution.ResX, GSystemResolution.ResY));
			for (int32 Index = 1; Index < Args.Num(); ++Index)
			{
				for (const EInputEvent Event : { IE_Pressed, IE_Released })
				{
					Client->InputKey(FInputKeyEventArgs(Client->Viewport, FInputDeviceId::CreateFromInternalId(0), FKey(*Args[Index]), Event, FPlatformTime::Cycles64()));
				}
			}
			Note(FString::Printf(TEXT("pressed, screenshot %s"), FScreenshotRequest::IsScreenshotRequested() ? TEXT("requested") : TEXT("not requested")));
		}
		else if (Elapsed > 1.0)
		{
			Note(FString::Printf(TEXT("window after: mode %d, %d x %d"), static_cast<int32>(GSystemResolution.WindowMode), GSystemResolution.ResX, GSystemResolution.ResY));
			Next();
		}
	}
	else if (Command == TEXT("moving"))
	{
		// For rides on which the world passes the player: whatever is drawn outside and stays where it is seems to float along. moving [seconds] [distance]
		const APawn* Body = GetWorld()->GetFirstPlayerController()->GetPawn();
		if (Phase == 0)
		{
			Phase = 1;
			StillParts.Reset();
			const double Near = Args.Num() > 2 ? Arg(2) : 700.0;
			for (TObjectIterator<UPrimitiveComponent> It; It; ++It)
			{
				if (It->GetWorld() == GetWorld() && It->IsRegistered() && It->IsVisible() && It->WasRecentlyRendered(0.1f)
					&& FBox::BuildAABB(It->Bounds.Origin, It->Bounds.BoxExtent).ComputeSquaredDistanceToPoint(Body->GetActorLocation()) > FMath::Square(Near))
				{
					StillParts.Emplace(*It, It->Bounds.Origin - Body->GetActorLocation());
				}
			}
		}
		else if (Elapsed > (Args.Num() > 1 ? Arg(1) : 1.0))
		{
			int32 Still = 0;
			for (const TPair<TWeakObjectPtr<UPrimitiveComponent>, FVector>& Part : StillParts)
			{
				const UPrimitiveComponent* Mesh = Part.Key.Get();
				if (Mesh && Mesh->WasRecentlyRendered(0.1f) && FVector::Dist(Mesh->Bounds.Origin - Body->GetActorLocation(), Part.Value) < 5.0)
				{
					++Still;
					Note(FString::Printf(TEXT("stays: %s %s, %.0f m away, %.0f m large"), *Stratum::GetLabel(Mesh->GetOwner()), *Mesh->GetName(), Part.Value.Size() / 100.0, Mesh->Bounds.SphereRadius / 50.0));
				}
			}
			Note(FString::Printf(TEXT("%d of %d parts outside stay where they are"), Still, StillParts.Num()));
			Next();
		}
	}
	else if (Command == TEXT("cmd"))
	{
		// The rest of the line goes to the console
		GEngine->Exec(GetWorld(), *FString::Join(TArrayView<const FString>(Args).RightChop(1), TEXT(" ")));
		Next();
	}
	else if (Command == TEXT("seed"))
	{
		// As many as there are at once, a tick for each would take minutes
		while (Args.Num() > 4 && Args[0] == TEXT("seed"))
		{
			DropSeeds.Add({ FVector(Arg(1), Arg(2), Arg(3)), Arg(4) });
			Next();
		}
	}
	else if (Command == TEXT("drops"))
	{
		FStratumDropCheck Check(*Player);
		const TArray<FStratumDropCheck::FFinding> Findings = Check.Run(DropSeeds, Arg(1), Arg(2));
		for (const FStratumDropCheck::FFinding& Found : Findings)
		{
			const FString Text = FString::Printf(TEXT("from %.0f %.0f %.0f to %.0f %.0f %.0f, %.1f m deep%s"), Found.From.X, Found.From.Y, Found.From.Z, Found.To.X, Found.To.Y, Found.To.Z,
				(Found.From.Z - Found.To.Z) / 100.0, Found.Zone.IsEmpty() ? TEXT("") : *FString::Printf(TEXT(", in %s"), *Found.Zone));
			if (Found.DeadEnd > 0)
			{
				Fail(FString::Printf(TEXT("dead end %s, %d spots"), *Text, Found.DeadEnd));
			}
			else
			{
				Note(FString::Printf(TEXT("shortcut %s, leaves out %.0f m"), *Text, Found.Skips));
			}
		}
		for (const FStratumDropCheck::FZone& Zone : Check.GetZones())
		{
			Note(FString::Printf(TEXT("zone %s: %d spots, %d dead ends (%.0f %.0f %.0f), %d on what moves, %d on what nobody sees: %s"), *Zone.Name, Zone.Spots, Zone.DeadEnds,
				Zone.DeadEnd.X, Zone.DeadEnd.Y, Zone.DeadEnd.Z, Zone.Moving, Zone.Unseen, *FString::Join(Zone.Things, TEXT(" "))));
		}
		Note(FString::Printf(TEXT("drops: %d seeds, %d spots, %d deep drops, %d findings"), DropSeeds.Num(), Check.NumSpots(), Check.NumDrops(), Findings.Num()));
		FString Table = TEXT("actor,mesh,instance,x,y,z,spots\n");
		for (const FStratumDropCheck::FClip& Clip : Check.FindClips())
		{
			Table += FString::Printf(TEXT("%s,%s,%d,%.0f,%.0f,%.0f,%d\n"), *Clip.Actor, *Clip.Mesh, Clip.Instance, Clip.Feet.X, Clip.Feet.Y, Clip.Feet.Z, Clip.Spots);
		}
		FFileHelper::SaveStringToFile(Table, *(FPaths::ProjectSavedDir() / TEXT("RouteTests") / Label + TEXT("_clips.csv")));
		DropSeeds.Reset();
		Next();
	}
	else if (Command == TEXT("sleep"))
	{
		if (Elapsed > Arg(1))
		{
			Next();
		}
	}
	else
	{
		Fail(TEXT("unknown command"));
		Next();
	}
}

void UStratumRouteTest::Finish()
{
	if (Phase == 0)
	{
		Phase = 1;
		PhaseStart = Time;
		Note(FString::Printf(TEXT("RESULT %s: %d failures, %.0f m walked, lowest %.1f m, highest %.1f m, pawn %s"), *Label, Fails, WalkedDistance / 100.0,
			LowestZ / 100.0, HighestZ / 100.0, *GetNameSafe(GetPlayer(GetWorld())->GetClass())));
		FFileHelper::SaveStringToFile(Report, *(FPaths::ProjectSavedDir() / TEXT("RouteTests") / Label + TEXT(".txt")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	}
	else if (Phase == 1 && Time - PhaseStart > 0.5)
	{
		Phase = 2;
		FPlatformMisc::RequestExit(false);
	}
}
