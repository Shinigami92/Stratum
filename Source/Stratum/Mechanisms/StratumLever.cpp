#include "Mechanisms/StratumLever.h"

#include "Components/StaticMeshComponent.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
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
	ApplyPull();
}

bool AStratumLever::CanInteract(const FStratumInteraction& Interaction) const
{
	return State != EState::Down && Super::CanInteract(Interaction);
}

void AStratumLever::BeginInteract(const FStratumInteraction& Interaction)
{
	++PressCount;
	UpdateHighlight();

	if (State != EState::Resting && State != EState::GoingUp)
	{
		return;
	}
	if (!IsWithinGrasp(Interaction))
	{
		SetState(EState::GoingDown);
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

	if (State == EState::Held && Hand == Interaction.Source)
	{
		// A press without pulling works like a button. And who pulled a good part of the way meant it.
		constexpr float MinTravel = 5.f;
		constexpr float MeantIt = 0.3f;
		SetState(HandTravel < MinTravel || Pull >= MeantIt ? EState::GoingDown : EState::GoingUp);
	}
}

bool AStratumLever::IsWithinGrasp(const FStratumInteraction& Interaction) const
{
	constexpr float Grasp = 60.f;
	constexpr float EyeRadius = 15.f;
	if (!Interaction.Source)
	{
		return false;
	}

	const FVector Location = Interaction.Source->GetComponentLocation();
	if (Handle->Bounds.GetBox().ComputeSquaredDistanceToPoint(Location) > FMath::Square(Grasp))
	{
		return false;
	}

	// Somebody may stand right in front of the lever and look at it. Whatever sits at the eyes can't pull.
	const APlayerController* PC = Interaction.Pawn ? Interaction.Pawn->GetController<APlayerController>() : nullptr;
	if (PC)
	{
		FVector Eyes;
		FRotator Rotation;
		PC->GetPlayerViewPoint(Eyes, Rotation);
		return FVector::DistSquared(Eyes, Location) > FMath::Square(EyeRadius);
	}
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
	const EState OldState = State;
	State = NewState;
	if (NewState != EState::Held)
	{
		Hand.Reset();
	}
	// A pulled handle already made its sound when it left the rest.
	if (NewState == EState::GoingDown && (OldState != EState::Held || HandTravel <= 5.f))
	{
		Stratum::PlaySound(this, TEXT("Lever"), Handle->GetComponentLocation(), 1.f, 1.f, 2000.f);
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

	case EState::GoingDown:
		Pull = FMath::FInterpConstantTo(Pull, 1.f, DeltaSeconds, Step);
		ApplyPull();
		if (Pull >= 1.f)
		{
			Arrive();
		}
		break;

	case EState::GoingUp:
		Pull = FMath::FInterpConstantTo(Pull, 0.f, DeltaSeconds, Step);
		ApplyPull();
		if (Pull <= 0.f)
		{
			SetState(EState::Resting);
		}
		break;

	default:
		break;
	}
}

void AStratumLever::FollowHand()
{
	constexpr float LetGoDistance = 160.f;
	constexpr float Enough = 0.55f;
	/** A hand that goes straight down this far has pulled all the way, whatever the angle says. Easier while sitting. */
	constexpr double WholeDrop = 40.0;

	const USceneComponent* Source = Hand.Get();
	if (!Source || FVector::DistSquared(Source->GetComponentLocation(), Handle->GetComponentLocation()) > FMath::Square(LetGoDistance))
	{
		SetState(EState::GoingUp);
		return;
	}

	const float OldTravel = HandTravel;
	const FVector Local = GetActorTransform().InverseTransformPosition(Source->GetComponentLocation());
	HandTravel = FMath::Max(HandTravel, static_cast<float>(FVector::Dist(Local, HandStart)));
	if (OldTravel <= 5.f && HandTravel > 5.f)
	{
		Stratum::PlaySound(this, TEXT("Lever"), Handle->GetComponentLocation(), 1.f, 1.f, 2000.f);
	}

	// Only the change counts, so the handle does not jump into the hand.
	float Pulled = static_cast<float>((HandStart.Z - Local.Z) / WholeDrop);
	float Angle = 0.f;
	if (GetSwingAngle(Source->GetComponentLocation(), Angle) && !FMath::IsNearlyEqual(UpAngle, DownAngle))
	{
		Pulled = FMath::Max(Pulled, FMath::FindDeltaAngleDegrees(HandStartAngle, Angle) / (DownAngle - UpAngle));
	}
	Pull = FMath::Clamp(PullAtGrab + Pulled, 0.f, 1.f);
	ApplyPull();
	if (Pull >= Enough)
	{
		// The rest of the way goes by itself.
		SetState(EState::GoingDown);
	}
}

void AStratumLever::Arrive()
{
	const bool bWorked = Trigger();
	SetState(bWorked && bOnce ? EState::Down : EState::GoingUp);
	UpdateHighlight();
}

void AStratumLever::ApplyPull()
{
	FRotator Rotation = Handle->GetRelativeRotation();
	Rotation.Pitch = FMath::Lerp(UpAngle, DownAngle, Pull);
	Handle->SetRelativeRotation(Rotation);
}

void AStratumLever::SetHighlight(float Value)
{
	Super::SetHighlight(Value);
	Handle->SetCustomPrimitiveDataFloat(HighlightDataIndex, Value);
}

void AStratumLever::LoadState(const FStratumActorState& In)
{
	Super::LoadState(In);
	const bool bDown = bOnce && bUsed;
	Pull = bDown ? 1.f : 0.f;
	ApplyPull();
	SetState(bDown ? EState::Down : EState::Resting);
}
