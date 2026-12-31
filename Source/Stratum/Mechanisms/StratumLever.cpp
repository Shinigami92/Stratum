#include "Mechanisms/StratumLever.h"

#include "Components/StaticMeshComponent.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumSound.h"

namespace
{
	/** As in Tools/Editor/control_shapes.py: LINK_PIN, LINK_WHEEL, LINK_AXIS. */
	constexpr double LinkPinRadius = 18.0;
	constexpr double LinkWheelRadius = 10.4;
	constexpr double LinkAxis = -32.8;

	/** How far above its knob a cord is tied to its lamp, as in SM_Cell_Cord. */
	constexpr double CordLength = 66.0;
	/** Seconds until the first hint after the player came near, and between two of them. */
	constexpr float FirstHint = 5.f;
	constexpr float MinHintPause = 13.f;
	constexpr float MaxHintPause = 18.f;
	/** Seconds until it hangs still again. */
	constexpr float HintLength = 7.f;
}

AStratumLever::AStratumLever()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	Handle = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Handle"));
	Handle->SetupAttachment(Mesh);
	Handle->SetMobility(EComponentMobility::Movable);
	// Can be pointed at, but a moving handle must not push the player around.
	Handle->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Handle->SetCollisionResponseToAllChannels(ECR_Ignore);
	Handle->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);

	auto MakeLink = [this](const TCHAR* Name, USceneComponent* Parent)
	{
		UStaticMeshComponent* Part = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Part->SetupAttachment(Parent);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCanEverAffectNavigation(false);
		return Part;
	};
	LinkBase = MakeLink(TEXT("LinkBase"), Mesh);
	LinkRack = MakeLink(TEXT("LinkRack"), Mesh);
	LinkPin = MakeLink(TEXT("LinkPin"), Handle);
	LinkWeight = MakeLink(TEXT("LinkWeight"), Mesh);
	LinkWeight->SetRelativeLocation(FVector(0.0, LinkAxis, 0.0));

	bOnce = true;
	WorkedSound = NAME_None;
}

void AStratumLever::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ApplyPull();
}

void AStratumLever::BeginPlay()
{
	Super::BeginPlay();
	HandleRest = Handle->GetRelativeLocation();
	ApplyPull();
	if (bCord && HintSwing > 0.f)
	{
		constexpr float Interval = 1.f;
		HintIn = FirstHint;
		GetWorldTimerManager().SetTimer(HintTimer, this, &AStratumLever::CheckHint, Interval, true);
	}
}

bool AStratumLever::CanInteract(const FStratumInteraction& Interaction) const
{
	return State != EState::Down && Super::CanInteract(Interaction);
}

FStratumUse AStratumLever::GetUse() const
{
	FStratumUse Use;
	// While it swings by itself another press does nothing
	const bool bStill = State == EState::Resting || State == EState::Held || State == EState::Kept;
	if (bStill && !IsSpent() && !IsBusy() && (HasPower() || RefuseEffects(false)))
	{
		Use.Kind = GoesBackNext() && !bPullDown ? EStratumUse::PushBack : EStratumUse::Pull;
		Use.Parts.Add(Handle);
	}
	return Use;
}

bool AStratumLever::RefuseEffects(bool bAnswer) const
{
	bool bAny = false;
	if (bCord && !bUsed)
	{
		for (const FStratumControlEffect& Effect : Effects)
		{
			IStratumSwitchable* Receiver = Effect.Action == EStratumControlAction::PowerOn ? Cast<IStratumSwitchable>(Effect.Target.Get()) : nullptr;
			bAny |= Receiver && Receiver->Refuse(bAnswer);
		}
	}
	return bAny;
}

bool AStratumLever::ActsOn(const AActor* Receiver) const
{
	return Super::ActsOn(Receiver) || (Receiver && Includes(BackEffects, Receiver));
}

bool AStratumLever::HasPower() const
{
	return GoesBackNext() ? BackEffects.IsEmpty() || CanRun(BackEffects) : Super::HasPower();
}

void AStratumLever::BeginInteract(const FStratumInteraction& Interaction)
{
	++PressCount;
	UpdateHighlight();

	const bool bBack = GoesBackNext();
	if (State != EState::Resting && State != (bBack ? EState::GoingDown : EState::GoingUp))
	{
		return;
	}
	// The first answer comes at once, whatever the hand does then.
	if (!bCord)
	{
		Stratum::PlaySound(this, TEXT("Lever_Grab"), Handle->GetComponentLocation(), 1.f, 1.f, 2000.f);
	}
	HeardPull = Pull;
	FeltBy = Interaction.Pawn;
	FeltWith = Interaction.Source;
	FeltPull = Pull;

	constexpr float Grasp = 60.f;
	bInHand = IsHandAt(Interaction, *Handle, Grasp);
	if (!bInHand)
	{
		SetState(bBack ? EState::GoingUp : EState::GoingDown);
		return;
	}

	Hand = Interaction.Source;
	HandStart = GetActorTransform().InverseTransformPosition(Interaction.Source->GetComponentLocation());
	HandTravel = 0.f;
	PullAtGrab = Pull;
	if (!GetSwingAngle(Interaction.Source->GetComponentLocation(), HandStartAngle))
	{
		HandStartAngle = FMath::Lerp(UpAngle, DownAngle, Pull);
	}
	SetState(EState::Held);
}

void AStratumLever::EndInteract(const FStratumInteraction& Interaction)
{
	--PressCount;
	UpdateHighlight();
	if (bInHand && FeltWith == Interaction.Source)
	{
		bInHand = false;
		FeltBy.Reset();
	}

	if (State == EState::Held && Hand == Interaction.Source)
	{
		// A press without pulling works like a button. And who pulled a good part of the way meant it.
		constexpr float MinTravel = 5.f;
		constexpr float MeantIt = 0.3f;
		const bool bBack = GoesBackNext();
		const bool bGoOn = HandTravel < MinTravel || (bBack ? 1.f - Pull : Pull) >= MeantIt;
		SetState(bGoOn != bBack ? EState::GoingDown : EState::GoingUp);
	}
}

bool AStratumLever::GetGrip(const FStratumInteraction& Interaction, FStratumGrip& Grip) const
{
	// The bar across the end of every handle, see control_shapes.py
	constexpr double AlongHandle = 33.0;
	/** The pilot lamp is in the middle of a handle on a chain, and there is room for a second hand. */
	constexpr double BesideLamp = 7.5;

	const FTransform& At = Handle->GetComponentTransform();
	if (bCord)
	{
		Grip.Location = At.GetLocation();
		Grip.Axis = At.GetUnitAxis(EAxis::Z);
		return true;
	}
	if (!bPullDown)
	{
		// The bar lies level however the handle stands, so the wrist is free to bend while it goes down
		Grip.Location = At.TransformPosition(FVector(AlongHandle, 0.0, 0.0));
		Grip.Axis = At.GetUnitAxis(EAxis::Y);
		return true;
	}
	if (Grip.Choice.IsZero() && Interaction.Source)
	{
		Grip.Choice.Y = At.InverseTransformPosition(Interaction.Source->GetComponentLocation()).Y < 0.0 ? -1.0 : 1.0;
	}
	Grip.Location = At.TransformPosition(FVector(0.0, BesideLamp * Grip.Choice.Y, 0.0));
	Grip.Axis = At.GetUnitAxis(EAxis::Y);
	return true;
}

bool AStratumLever::GetSwingAngle(const FVector& Location, float& OutAngle) const
{
	// Relative to the axis, with the handle's own yaw taken out, so that X points outwards and Z up.
	const FVector Local = Mesh->GetComponentTransform().InverseTransformPosition(Location) - Handle->GetRelativeLocation();
	const FVector Outwards = FRotator(0.0, Handle->GetRelativeRotation().Yaw, 0.0).UnrotateVector(Local);
	if (FVector2D(Outwards.X, Outwards.Z).SizeSquared() < FMath::Square(5.0))
	{
		return false;
	}
	OutAngle = FMath::RadiansToDegrees(FMath::Atan2(Outwards.Z, Outwards.X));
	return true;
}

void AStratumLever::SetState(EState NewState)
{
	if (NewState == EState::GoingUp && !GoesBackNext() && Pull > 0.3f && !bCord)
	{
		// The spring does it, over all teeth at once
		Stratum::PlaySound(this, TEXT("Lever_Back"), Handle->GetComponentLocation(), bPullDown ? 0.6f : 1.f, 1.f, 2000.f);
	}
	State = NewState;
	if (NewState != EState::Held)
	{
		Hand.Reset();
	}
	SetActorTickEnabled((NewState != EState::Resting && NewState != EState::Down) || HintTime >= 0.f);
}

void AStratumLever::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (HintTime >= 0.f)
	{
		StepHint(DeltaSeconds);
	}

	const float Step = 1.f / FMath::Max(SwingTime, 0.05f);
	switch (State)
	{
	case EState::Held:
		FollowHand();
		break;

	case EState::Kept:
		if (!IsHandStillThere())
		{
			SetState(WayBack);
		}
		break;

	case EState::GoingDown:
		Pull = FMath::FInterpConstantTo(Pull, 1.f, DeltaSeconds, Step);
		ApplyPull();
		SoundTeeth();
		if (Pull >= 1.f)
		{
			// One that was only let go on its way back up has nothing to do down here.
			GoesBackNext() ? SetState(EState::Resting) : Arrive();
		}
		break;

	case EState::GoingUp:
		Pull = FMath::FInterpConstantTo(Pull, 0.f, DeltaSeconds, Step);
		ApplyPull();
		if (GoesBackNext())
		{
			SoundTeeth();
		}
		if (Pull <= 0.f)
		{
			GoesBackNext() ? ArriveBack() : SetState(EState::Resting);
		}
		break;

	default:
		break;
	}
}

void AStratumLever::GoBack(EState Way)
{
	WayBack = Way;
	SetState(IsHandStillThere() ? EState::Kept : Way);
}

bool AStratumLever::IsHandStillThere() const
{
	constexpr float LetGoDistance = 160.f;
	// While the menu is open nobody hears that the button was released.
	const APawn* Pawn = FeltBy.Get();
	const USceneComponent* Source = FeltWith.Get();
	return bInHand && Source && !(Pawn && Pawn->IsMoveInputIgnored())
		&& FVector::DistSquared(Source->GetComponentLocation(), Handle->GetComponentLocation()) < FMath::Square(LetGoDistance);
}

void AStratumLever::FollowHand()
{
	/** Nearly all the way, so that the hand has done it. */
	constexpr float Enough = 0.85f;
	/** Part of the way between two ticks in the hand. */
	constexpr float TickEvery = 0.11f;
	/** A hand that goes straight down this far has pulled all the way, whatever the angle says. Easier while sitting. */
	constexpr double WholeDrop = 44.0;

	const bool bBack = GoesBackNext();
	const USceneComponent* Source = Hand.Get();
	if (!Source || !IsHandStillThere())
	{
		SetState(bBack ? EState::GoingDown : EState::GoingUp);
		return;
	}

	const FVector Local = GetActorTransform().InverseTransformPosition(Source->GetComponentLocation());
	HandTravel = FMath::Max(HandTravel, static_cast<float>(FVector::Dist(Local, HandStart)));

	// Only the change counts, so the handle does not jump into the hand.
	float Pulled = static_cast<float>((HandStart.Z - Local.Z) / (bPullDown ? FMath::Max(double(Travel), 5.0) : WholeDrop));
	float Angle = 0.f;
	if (!bPullDown && GetSwingAngle(Source->GetComponentLocation(), Angle) && !FMath::IsNearlyEqual(UpAngle, DownAngle))
	{
		const float Turned = FMath::FindDeltaAngleDegrees(HandStartAngle, Angle) / (DownAngle - UpAngle);
		Pulled = bBack ? FMath::Min(Pulled, Turned) : FMath::Max(Pulled, Turned);
	}
	Pull = FMath::Clamp(PullAtGrab + Pulled, 0.f, 1.f);
	ApplyPull();
	SoundTeeth();
	if (FMath::Abs(Pull - FeltPull) >= TickEvery)
	{
		FeltPull = Pull;
		Feel(FeltBy.Get(), FeltWith.Get(), 0.2f, 0.025f);
	}
	if ((bBack ? 1.f - Pull : Pull) >= Enough)
	{
		// The rest of the way goes by itself.
		SetState(bBack ? EState::GoingUp : EState::GoingDown);
	}
}

void AStratumLever::Arrive()
{
	const bool bWorked = Trigger();
	if (!bWorked)
	{
		RefuseEffects(true);
	}
	FeelEnd(bWorked);
	SoundEnd(bWorked);
	// Down for good, down until the next use, or back up at once.
	if (bWorked && (bCanGoBack || bOnce) && !bCord)
	{
		SetState(bCanGoBack ? EState::Resting : EState::Down);
	}
	else
	{
		GoBack(EState::GoingUp);
	}
	UpdateHighlight();
}

void AStratumLever::ArriveBack()
{
	const bool bWorked = BackEffects.IsEmpty() || RunEffects(BackEffects);
	FeelEnd(bWorked);
	SoundEnd(bWorked);
	Answer(bWorked);
	bUsed = !bWorked;
	bWorked ? SetState(EState::Resting) : GoBack(EState::GoingDown);
	UpdateHighlight();
}

void AStratumLever::FeelEnd(bool bWorked)
{
	// Without power it hits nothing that gives way.
	Feel(FeltBy.Get(), FeltWith.Get(), bWorked ? 0.8f : 0.4f, bWorked ? 0.12f : 0.05f);
	if (!bInHand)
	{
		FeltBy.Reset();
	}
}

void AStratumLever::SoundTeeth()
{
	constexpr float Tooth = 0.125f;
	/** Faster than this they would run into each other. */
	constexpr double Shortest = 0.045;

	const double Now = GetWorld()->GetTimeSeconds();
	if (bCord || FMath::Abs(Pull - HeardPull) < Tooth || Now - HeardTime < Shortest)
	{
		return;
	}
	HeardPull = Pull;
	HeardTime = Now;
	// The spring behind them gets tighter
	Stratum::PlaySound(this, bPullDown ? TEXT("Chain_Tick") : TEXT("Lever_Tick"), Handle->GetComponentLocation(), 0.8f + 0.3f * Pull, 0.94f + 0.14f * Pull, 2000.f);
}

void AStratumLever::SoundEnd(bool bWorked)
{
	/** Between the switch and what it lets go in the walls. */
	constexpr float RoomDelay = 0.42f;
	constexpr float RoomRadius = 9000.f;

	if (bCord)
	{
		Stratum::PlaySound(this, TEXT("Cord_Click"), Handle->GetComponentLocation(), 1.f, 1.f, 1500.f);
		return;
	}
	if (!bWorked)
	{
		// Only the stop. Nothing behind it moves, the rest says Answer.
		Stratum::PlaySound(this, TEXT("Lever_Grab"), Mesh->GetComponentLocation(), 1.3f, 0.8f, 2000.f);
		return;
	}
	Stratum::PlaySound(this, TEXT("Lever_Set"), Mesh->GetComponentLocation(), 1.f, 1.f, 4000.f);
	const float Volume = RoomVolume * (bCanGoBack || !bOnce ? 0.5f : 1.f);
	if (Volume <= 0.f)
	{
		return;
	}
	FTimerHandle Later;
	GetWorldTimerManager().SetTimer(Later, FTimerDelegate::CreateWeakLambda(this, [this, Volume]
	{
		// It comes out of the wall behind the plate, and goes on in the hand that still holds
		Stratum::PlaySound(this, TEXT("Lever_Room"), GetActorTransform().TransformPosition(FVector(-300.0, 0.0, 150.0)), Volume, 1.f, RoomRadius);
		if (IsHandStillThere())
		{
			Feel(FeltBy.Get(), FeltWith.Get(), 0.25f * Volume, 0.35f);
		}
	}), RoomDelay, false);
}

void AStratumLever::CheckHint()
{
	constexpr double Near = 900.0;
	if (IsSpent())
	{
		GetWorldTimerManager().ClearTimer(HintTimer);
		return;
	}
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn || bUsed || State != EState::Resting || !HasPower() || FVector::DistSquared(Pawn->GetActorLocation(), Handle->GetComponentLocation()) > FMath::Square(Near))
	{
		HintIn = FirstHint;
		return;
	}
	HintIn -= GetWorldTimerManager().GetTimerRate(HintTimer);
	if (HintIn > 0.f || HintTime >= 0.f)
	{
		return;
	}
	HintIn = FMath::FRandRange(MinHintPause, MaxHintPause);
	HintTime = 0.f;
	SetActorTickEnabled(true);
	UE_LOG(LogStratum, Verbose, TEXT("%s swings by itself"), *Stratum::GetLabel(this));
	// Hardly louder than the room: the knob at its cord
	Stratum::PlaySound(this, TEXT("Cord_Click"), Handle->GetComponentLocation(), 0.1f, 0.8f, 800.f);
}

void AStratumLever::StepHint(float DeltaSeconds)
{
	/** Seconds for once to and fro, as a cord of this length does. */
	constexpr float Period = 1.63f;
	/** Degrees per second back to the middle in a hand: at once, but without a jump. */
	constexpr float HeldSpeed = 80.f;

	if (State != EState::Resting)
	{
		HintAngle = FMath::FInterpConstantTo(HintAngle, 0.f, DeltaSeconds, HeldSpeed);
		if (HintAngle == 0.f)
		{
			HintTime = -1.f;
		}
		ApplyPull();
		return;
	}
	HintTime += DeltaSeconds;
	const float Strength = FMath::SmoothStep(0.f, 0.7f, HintTime) * FMath::Square(1.f - FMath::Min(HintTime / HintLength, 1.f));
	HintAngle = HintSwing * Strength * FMath::Sin(UE_TWO_PI * HintTime / Period);
	if (HintTime >= HintLength)
	{
		HintAngle = 0.f;
		HintTime = -1.f;
		SetActorTickEnabled(false);
	}
	ApplyPull();
}

void AStratumLever::ApplyPull()
{
	if (bPullDown)
	{
		// The angle belongs to a lever. A chain hangs straight down.
		const FRotator Hangs(HintAngle, Handle->GetRelativeRotation().Yaw, 0.0);
		Handle->SetRelativeRotation(Hangs);
		// In the editor it only hangs there. Where, is known once the game runs.
		if (HasActorBegunPlay())
		{
			// A cord swings around the end at which it is tied
			const FVector Tied(0.0, 0.0, CordLength);
			Handle->SetRelativeLocation(HandleRest - FVector(0.0, 0.0, Travel * Pull) + Tied - Hangs.RotateVector(Tied));
		}
		return;
	}
	FRotator Rotation = Handle->GetRelativeRotation();
	Rotation.Pitch = FMath::Lerp(UpAngle, DownAngle, Pull);
	Handle->SetRelativeRotation(Rotation);
	if (LinkRack->GetStaticMesh())
	{
		const double Height = LinkPinRadius * FMath::Sin(FMath::DegreesToRadians(Rotation.Pitch));
		LinkRack->SetRelativeLocation(FVector(0.0, 0.0, Height));
		// The arm of the weight points up in its mesh. Its middle position is out to the side
		LinkWeight->SetRelativeRotation(FRotator(0.0, 0.0, -80.0 - FMath::RadiansToDegrees(Height / LinkWheelRadius)));
	}
}

void AStratumLever::SetHighlight(float Value)
{
	Super::SetHighlight(Value);
	Handle->SetCustomPrimitiveDataFloat(HighlightDataIndex, Value);
}

void AStratumLever::SetLamp(float Value)
{
	Super::SetLamp(Value);
	Handle->SetCustomPrimitiveDataFloat(LampDataIndex, Value);
}

void AStratumLever::LoadState(const FStratumActorState& In)
{
	Super::LoadState(In);
	const bool bDown = KeepsState() && bUsed && !bCord;
	Pull = bDown ? 1.f : 0.f;
	ApplyPull();
	SetState(bDown && !bCanGoBack ? EState::Down : EState::Resting);
}
