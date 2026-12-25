#include "Mechanisms/StratumLever.h"

#include "Components/StaticMeshComponent.h"
#include "GameFramework/Pawn.h"
#include "World/StratumSound.h"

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
}

bool AStratumLever::CanInteract(const FStratumInteraction& Interaction) const
{
	return State != EState::Down && Super::CanInteract(Interaction);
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
	Stratum::PlaySound(this, TEXT("Lever"), Handle->GetComponentLocation(), 1.f, 1.f, 2000.f);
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
	// Of every handle, see control_shapes.py
	constexpr double AlongHandle = 33.0;
	/** The pilot lamp is in the middle of a handle on a chain, and there is room for a second hand. */
	constexpr double BesideLamp = 7.5;

	const FTransform& At = Handle->GetComponentTransform();
	Grip.bEnds = !bPullDown;
	if (Grip.bEnds)
	{
		Grip.Location = At.TransformPosition(FVector(AlongHandle, 0.0, 0.0));
		Grip.Axis = -At.GetUnitAxis(EAxis::X);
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
	State = NewState;
	if (NewState != EState::Held)
	{
		Hand.Reset();
	}
	SetActorTickEnabled(NewState != EState::Resting && NewState != EState::Down);
}

void AStratumLever::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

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
		if (Pull >= 1.f)
		{
			// One that was only let go on its way back up has nothing to do down here.
			GoesBackNext() ? SetState(EState::Resting) : Arrive();
		}
		break;

	case EState::GoingUp:
		Pull = FMath::FInterpConstantTo(Pull, 0.f, DeltaSeconds, Step);
		ApplyPull();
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
	FeelEnd(bWorked);
	// Down for good, down until the next use, or back up at once.
	if (bWorked && (bCanGoBack || bOnce))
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

void AStratumLever::ApplyPull()
{
	if (bPullDown)
	{
		// The angle belongs to a lever. A chain hangs straight down.
		Handle->SetRelativeRotation(FRotator(0.0, Handle->GetRelativeRotation().Yaw, 0.0));
		// In the editor it only hangs there. Where, is known once the game runs.
		if (HasActorBegunPlay())
		{
			Handle->SetRelativeLocation(HandleRest - FVector(0.0, 0.0, Travel * Pull));
		}
		return;
	}
	FRotator Rotation = Handle->GetRelativeRotation();
	Rotation.Pitch = FMath::Lerp(UpAngle, DownAngle, Pull);
	Handle->SetRelativeRotation(Rotation);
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
	const bool bDown = KeepsState() && bUsed;
	Pull = bDown ? 1.f : 0.f;
	ApplyPull();
	SetState(bDown && !bCanGoBack ? EState::Down : EState::Resting);
}
