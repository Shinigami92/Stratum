#include "Dev/StratumRouteTest.h"

#include "AudioMixerBlueprintLibrary.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Core/StratumSettings.h"
#include "Core/StratumUserSettings.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputActionValue.h"
#include "InputCoreTypes.h"
#include "InputKeyEventArgs.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Mechanisms/StratumMaglev.h"
#include "Mechanisms/StratumMover.h"
#include "Mechanisms/StratumSwitchable.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Player/StratumCharacterBase.h"
#include "Player/StratumInputSet.h"
#include "Stratum.h"
#include "UI/StratumMenu.h"
#include "UnrealClient.h"
#include "World/StratumFallZone.h"
#include "World/StratumLightSphere.h"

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

void UStratumRouteTest::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	FParse::Value(FCommandLine::Get(), TEXT("StratumRoute="), Label);
	int32 Shots = 1;
	FParse::Value(FCommandLine::Get(), TEXT("StratumRouteShots="), Shots);
	bShots = Shots != 0;
	bFlicker = FParse::Param(FCommandLine::Get(), TEXT("StratumRouteFlicker"));
	NearPlane = GNearClippingPlane;
	bVR = Stratum::IsVRSession();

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
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("RouteTests") / Label / Name + TEXT(".png"), false, false);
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

bool UStratumRouteTest::TickWalk(const FVector2D& Point, float Tolerance)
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
	StepTowards(Point);
	return false;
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
	if (bVR)
	{
		const FVector Forward = Control->GetActorForwardVector();
		GetHand(false)->SetWorldLocationAndRotation(Control->GetActorLocation() + Forward * 25.f, (-Forward).Rotation());
	}
	else
	{
		const FVector Eye = GetPlayer(GetWorld())->FindComponentByClass<UCameraComponent>()->GetComponentLocation();
		const FRotator Aim = (Control->GetActorLocation() - Eye).Rotation();
		Look(Aim.Yaw, Aim.Pitch);
	}
	const double Elapsed = Time - StepStart;
	if (Phase == 0 && Elapsed > 0.3)
	{
		if (GetInteractor(false)->GetFocusedActor() != Control)
		{
			Fail(FString::Printf(TEXT("focus is on %s"), *GetNameSafe(GetInteractor(false)->GetFocusedActor())));
		}
		Phase = 1;
	}
	if (Phase == 1 && Elapsed < 0.5)
	{
		Press(bVR ? Set->InteractRight : Set->Interact);
	}
	if (Elapsed > 0.7)
	{
		if (bVR)
		{
			GetHand(false)->SetRelativeLocationAndRotation(HandRest, FRotator::ZeroRotator);
		}
		Next();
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
		Hand->SetWorldLocationAndRotation(FVector(Foot, Rung) + Side, (-Out).Rotation());
		Press(bLeftHolds ? Set->InteractRight : Set->InteractLeft);     // the other hand still holds
		if (Time - PhaseStart > 0.1)
		{
			Phase = 2;
			PhaseStart = Time;
		}
		return;
	}
	Press(bLeftHolds ? Set->InteractLeft : Set->InteractRight);
	const double Pulled = Time - PhaseStart;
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
		if (Time > 1.5)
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
			Next();
		}
		return;
	}
	if (!Lines.IsValidIndex(Line) || Args[0] == TEXT("done"))
	{
		Finish();
		return;
	}

	const FVector Location = Player->GetActorLocation();
	const double Moved = FVector::Dist2D(Location, LastLocation);
	WalkedDistance += Player->GetCharacterMovement()->IsMovingOnGround() && Moved < 50.0 ? Player->GetCharacterMovement()->Velocity.Size2D() * DeltaTime : 0.0;
	LastLocation = Location;
	LowestZ = FMath::Min(LowestZ, double(FeetZ()));
	HighestZ = FMath::Max(HighestZ, double(FeetZ()));

	const UStratumInputSet* Set = UStratumSettings::GetInputSet();
	const FString& Command = Args[0];
	const double Elapsed = Time - StepStart;
	auto PutAt = [this, Player](const FVector2D& Point, double Floor)
	{
		Player->PlaceBody(FVector(Point, Floor + 92.0), Player->GetViewRotation().Yaw);
	};

	if (Player->IsRecovering() && Command != TEXT("fall"))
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
		const int32 At = Command == TEXT("jump") ? 3 : 1;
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
			if (Air < 0.08)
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
	else if (Command == TEXT("climb"))
	{
		TickClimb(DeltaTime);
	}
	else if (Command == TEXT("use"))
	{
		TickUse();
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
			if (FVector::Dist2D(Mover->GetMovingMesh()->GetComponentLocation(), Location) > 300.0 || FMath::Abs(Mover->GetMovingMesh()->GetComponentLocation().Z - FeetZ()) > 30.0)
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
	else if (Command == TEXT("power"))
	{
		// For parts that begin behind a mechanism of an earlier part
		IStratumSwitchable* Switchable = Cast<IStratumSwitchable>(FindLabel(Args[1]));
		if (!Switchable)
		{
			Fail(TEXT("nothing to switch on"));
		}
		else
		{
			Switchable->ApplyAction(EStratumControlAction::PowerOn);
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
		if (Stratum::GetLabel(Last) == Args[1])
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
			if (Zone)
			{
				Expected = Zone->GetRespawn(*Player).GetLocation();
				Place = Args[3];
			}
			else if (Progress && Progress->GetRespawn(Respawn))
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
			if (Elapsed < 0.6)
			{
				Press(Set->Move, FVector(0.0, 1.0, 0.0));
			}
			else
			{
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
			Press(Set->Lamp);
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
	else if (Command == TEXT("place"))
	{
		PutAt(Target(1), Arg(3));
		Next();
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
		FFileHelper::SaveStringToFile(Report, *(FPaths::ProjectSavedDir() / TEXT("RouteTests") / Label + TEXT(".txt")));
	}
	else if (Phase == 1 && Time - PhaseStart > 0.5)
	{
		Phase = 2;
		FPlatformMisc::RequestExit(false);
	}
}
