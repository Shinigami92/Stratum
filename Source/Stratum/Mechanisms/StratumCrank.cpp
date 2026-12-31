#include "Mechanisms/StratumCrank.h"

#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "GameFramework/Pawn.h"
#include "Mechanisms/StratumMover.h"
#include "Stratum.h"
#include "World/StratumSound.h"

namespace
{
	/** Degrees between two teeth of the ratchet. */
	constexpr double CrankTooth = 30.0;
	constexpr float CrankSoundRadius = 2500.f;
}

AStratumCrank::AStratumCrank()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	Wheel = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Wheel"));
	Wheel->SetupAttachment(Mesh);
	Wheel->SetMobility(EComponentMobility::Movable);
	// Can be pointed at, but a turning wheel must not push the player around.
	Wheel->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Wheel->SetCollisionResponseToAllChannels(ECR_Ignore);
	Wheel->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);

	WorkedSound = NAME_None;
}

void AStratumCrank::BeginPlay()
{
	Super::BeginPlay();
	if (!Driven && !Target && Effects.IsEmpty())
	{
		UE_LOG(LogStratum, Warning, TEXT("%s drives nothing and has no effects"), *GetName());
	}
	WheelRest = Wheel->GetRelativeRotation().Quaternion();
	ShowWheel();
	if (RidesAlong())
	{
		Driven->ForgetDriveOnWay();
	}
}

bool AStratumCrank::RidesAlong() const
{
	return Driven && IsAttachedTo(Driven);
}

FStratumUse AStratumCrank::GetUse() const
{
	FStratumUse Use;
	if (!IsSpent() && HasPower())
	{
		Use.Kind = EStratumUse::Turn;
		Use.Parts.Add(Wheel);
	}
	return Use;
}

void AStratumCrank::BeginInteract(const FStratumInteraction& Interaction)
{
	++PressCount;
	UpdateHighlight();
	if (IsSpent() || !Interaction.Source)
	{
		return;
	}
	if (Grips.IsEmpty())
	{
		TurnedAtPress = Turned;
		Pace = 0.f;
	}
	bSlipped = false;
	Grips.Add({ Interaction.Pawn, Interaction.Source });
	TakeHold();

	// The first answer comes at once, the wheel itself needs a moment.
	Stratum::PlaySound(this, TEXT("Crank_Click"), Wheel->GetComponentLocation(), 0.8f, 0.9f, CrankSoundRadius);
	FeelIt(0.4f, 0.05f);
	SetActorTickEnabled(true);
}

void AStratumCrank::EndInteract(const FStratumInteraction& Interaction)
{
	--PressCount;
	UpdateHighlight();

	const bool bLed = !Grips.IsEmpty() && Grips.Last().Source == Interaction.Source;
	Grips.RemoveAll([&Interaction](const FGrip& Grip) { return Grip.Source == Interaction.Source; });
	if (Grips.IsEmpty())
	{
		LetGo();
	}
	else if (bLed)
	{
		TakeHold();
	}
}

void AStratumCrank::TakeHold()
{
	constexpr float Grasp = 40.f;
	const FGrip& Grip = Grips.Last();
	bByHand = IsHandAt({ Grip.Pawn.Get(), Grip.Source.Get() }, *Wheel, Grasp);
	bHandMoves = false;
	HeldStill = 0.f;
	if (const USceneComponent* Source = Grip.Source.Get())
	{
		HandStart = ToWheel(Source->GetComponentLocation());
	}
}

bool AStratumCrank::IsHeld() const
{
	constexpr float HandReach = 160.f;
	constexpr float PointReach = 400.f;
	if (Grips.IsEmpty())
	{
		return false;
	}
	const APawn* Pawn = Grips.Last().Pawn.Get();
	const USceneComponent* Source = Grips.Last().Source.Get();
	// While the menu is open the body may never hear that the button was released.
	return Source && !(Pawn && Pawn->IsMoveInputIgnored())
		&& FVector::DistSquared(Source->GetComponentLocation(), Wheel->GetComponentLocation()) < FMath::Square(bByHand ? HandReach : PointReach);
}

void AStratumCrank::LetGo()
{
	Grips.Reset();
	Pace = 0.f;
	if (Turned != TurnedAtPress && !IsSpent())
	{
		UStratumProgress::RequestSave(this);
	}
	TurnedAtPress = Turned;
}

FVector AStratumCrank::ToWheel(const FVector& Location) const
{
	return Mesh->GetComponentTransform().InverseTransformPosition(Location) - Wheel->GetRelativeLocation();
}

double AStratumCrank::TurnByItself(float DeltaSeconds)
{
	constexpr float PaceTime = 0.4f;
	Pace = FMath::FInterpConstantTo(Pace, 1.f, DeltaSeconds, 1.f / PaceTime);
	const double Step = FMath::Min(double(TurnSpeed) * Pace * DeltaSeconds, GetWholeWay() - Turned);
	Turned += Step;
	return Step;
}

double AStratumCrank::FollowHand(float DeltaSeconds)
{
	/** Less is trembling. */
	constexpr double MinTravel = 5.0;
	/** A hand that only holds on wants it to go by itself, like a button. */
	constexpr float Patience = 0.5f;
	/** Closer to the axis a small movement would be a large angle. */
	constexpr double Hub = 6.0;
	/** No hand moves this far in one frame. Then tracking jumped. */
	constexpr double Jump = 90.0;

	const FVector Hand = ToWheel(Grips.Last().Source->GetComponentLocation());
	if (!bHandMoves)
	{
		if (FVector::DistSquared(Hand, HandStart) < FMath::Square(MinTravel))
		{
			HeldStill += DeltaSeconds;
			return HeldStill > Patience ? TurnByItself(DeltaSeconds) : 0.0;
		}
		bHandMoves = true;
		bHandAngleKnown = false;
		TurnedAtGrip = Turned;
		TurnedByHand = 0.0;
		Pace = 0.f;
	}

	if (FMath::Square(Hand.Y) + FMath::Square(Hand.Z) < FMath::Square(Hub))
	{
		bHandAngleKnown = false;
		return 0.0;
	}
	const double Angle = FMath::RadiansToDegrees(FMath::Atan2(Hand.Z, Hand.Y));
	double Step = bHandAngleKnown ? FMath::FindDeltaAngleDegrees(HandAngle, Angle) : 0.0;
	HandAngle = Angle;
	bHandAngleKnown = true;
	if (FMath::Abs(Step) > Jump)
	{
		return 0.0;
	}

	// Both directions count. Going back takes away only what this grip has done, so nobody can turn it the wrong way.
	const double Room = GetWholeWay() - TurnedAtGrip;
	const double Before = TurnedByHand;
	TurnedByHand = FMath::Clamp(TurnedByHand + Step, -Room, Room);
	Step = TurnedByHand - Before;
	Turned = FMath::Abs(TurnedByHand) >= Room ? GetWholeWay() : TurnedAtGrip + FMath::Abs(TurnedByHand);
	return Step;
}

void AStratumCrank::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// If one hand is gone, the other one may still hold on.
	while (!Grips.IsEmpty() && !IsHeld())
	{
		Grips.Pop();
		if (Grips.IsEmpty())
		{
			LetGo();
		}
		else
		{
			TakeHold();
		}
	}

	const double Before = Turned;
	double Step = 0.0;
	if (IsSpent() || bSlipped)
	{
		// Nothing moves until it is used again, if ever.
	}
	else if (!Grips.IsEmpty())
	{
		Step = bByHand ? FollowHand(DeltaSeconds) : TurnByItself(DeltaSeconds);
	}
	else if (ReturnSpeed > 0.f)
	{
		Step = -FMath::Min(Turned, ReturnSpeed * GetWholeWay() * DeltaSeconds);
		Turned += Step;
	}

	if (Step != 0.0)
	{
		WheelAngle += Step;
		ShowWheel();
	}
	if (Turned != Before)
	{
		if (Driven)
		{
			Driven->DriveTo(GetProgress());
		}
		if (FMath::Abs(Turned - ClickedAt) >= CrankTooth)
		{
			ClickedAt = CrankTooth * FMath::RoundToDouble(Turned / CrankTooth);
			// The pawl is lifted while it runs back.
			if (!Grips.IsEmpty())
			{
				Stratum::PlaySound(this, TEXT("Crank_Click"), Wheel->GetComponentLocation(), 0.6f, FMath::FRandRange(0.95f, 1.05f), CrankSoundRadius);
				FeelIt(0.25f, 0.04f);
			}
		}
		if (Turned >= GetWholeWay())
		{
			Arrive();
		}
	}

	UpdateSound(Step, DeltaSeconds);
	const bool bReturns = ReturnSpeed > 0.f && Turned > 0.0 && !IsSpent();
	if (Grips.IsEmpty() && !bReturns && Loudness <= 0.f)
	{
		SetActorTickEnabled(false);
	}
}

void AStratumCrank::Arrive()
{
	const bool bWorked = (!Target && Effects.IsEmpty()) || Trigger();
	if (!bLatchAtEnd)
	{
		return;
	}
	if (!bWorked)
	{
		// Slips back by one tooth. The next turn tries it again.
		bSlipped = true;
		const double Back = FMath::Min(CrankTooth, 0.5 * GetWholeWay());
		Turned -= Back;
		WheelAngle -= Back;
		ClickedAt = Turned;
		ShowWheel();
		return;
	}
	bUsed = true;
	Stratum::PlaySound(this, TEXT("Crank_Latch"), Wheel->GetComponentLocation(), 1.f, 1.f, CrankSoundRadius);
	FeelIt(0.7f, 0.12f);
	UpdateHighlight();
	UStratumProgress::RequestSave(this);
}

void AStratumCrank::ShowWheel()
{
	Wheel->SetRelativeRotation(FQuat(FVector::XAxisVector, FMath::DegreesToRadians(WheelAngle)) * WheelRest);
}

void AStratumCrank::UpdateSound(double Degrees, float DeltaSeconds)
{
	const float Speed = DeltaSeconds > 0.f ? static_cast<float>(FMath::Abs(Degrees)) / DeltaSeconds : 0.f;
	const float Wanted = FMath::Clamp(Speed / FMath::Max(TurnSpeed, 1.f), 0.f, 1.f);
	Loudness = FMath::FInterpTo(Loudness, Wanted, DeltaSeconds, 10.f);
	if (Loudness < 0.02f && Wanted <= 0.f)
	{
		Loudness = 0.f;
		if (Loop && Loop->IsPlaying())
		{
			Loop->Stop();
		}
		return;
	}
	if (!Loop)
	{
		Loop = Stratum::SpawnLoop(TEXT("Crank_Loop"), Wheel, 0.f, CrankSoundRadius, false);
	}
	if (Loop)
	{
		Loop->SetVolumeMultiplier(Loudness);
		Loop->SetPitchMultiplier(FMath::Lerp(0.85f, 1.1f, Loudness));
		if (!Loop->IsPlaying())
		{
			Loop->Play();
		}
	}
}

void AStratumCrank::FeelIt(float Strength, float Seconds) const
{
	if (!Grips.IsEmpty())
	{
		Feel(Grips.Last().Pawn.Get(), Grips.Last().Source.Get(), Strength, Seconds);
	}
}

const FVector AStratumCrank::Knob(33.0, 0.0, 27.0);

bool AStratumCrank::GetGrip(const FStratumInteraction& Interaction, FStratumGrip& Grip) const
{
	constexpr double RimRadius = 27.0;
	constexpr double RimOut = 24.0;
	/** Closer to the end of the knob than to the wheel: the fist needs room in front of the rim, and the thumb lies over the end. */
	constexpr double FistOut = 3.6;
	/** This close, a hand takes the knob and not the rim. */
	constexpr double KnobReach = 14.0;
	/** A wheel that turns by itself takes the knob away from a hand that stays where it is. */
	constexpr double KnobGone = 30.0;
	constexpr double Hub = 4.0;
	// What the grip remembers in Choice.X. Choice.Y is the angle on the rim.
	constexpr double AtKnob = 1.0;
	constexpr double AtRim = 2.0;

	if (!Interaction.Source)
	{
		return false;
	}
	const FVector Hand = Interaction.Source->GetComponentLocation();
	const FVector KnobAt = Wheel->GetComponentTransform().TransformPosition(Knob);
	const FVector Local = ToWheel(Hand);
	if (Grip.Choice.X == 0.0)
	{
		Grip.Choice = FVector(FVector::Dist(Hand, KnobAt) < KnobReach ? AtKnob : AtRim, UE_DOUBLE_HALF_PI, 0.0);
	}
	else if (Grip.Choice.X == AtKnob && FVector::Dist(Hand, KnobAt) > KnobGone)
	{
		Grip.Choice.X = AtRim;
	}
	if (Grip.Choice.X == AtKnob)
	{
		// Around the knob, not along it
		Grip.Axis = Wheel->GetComponentTransform().GetUnitAxis(EAxis::X);
		Grip.Location = KnobAt + Grip.Axis * FistOut;
		return true;
	}

	// Wherever the hand is around the axis. While it turns the wheel, that stays the same spot of the rim.
	if (FMath::Square(Local.Y) + FMath::Square(Local.Z) > FMath::Square(Hub))
	{
		Grip.Choice.Y = FMath::Atan2(Local.Z, Local.Y);
	}
	const double Y = FMath::Cos(Grip.Choice.Y);
	const double Z = FMath::Sin(Grip.Choice.Y);
	const FTransform& Still = Mesh->GetComponentTransform();
	Grip.Location = Still.TransformPosition(Wheel->GetRelativeLocation() + FVector(RimOut, RimRadius * Y, RimRadius * Z));
	Grip.Axis = Still.TransformVectorNoScale(FVector(0.0, -Z, Y));
	return true;
}

void AStratumCrank::SetHighlight(float Value)
{
	Super::SetHighlight(Value);
	Wheel->SetCustomPrimitiveDataFloat(HighlightDataIndex, Value);
}

void AStratumCrank::SetLamp(float Value)
{
	Super::SetLamp(Value);
	Wheel->SetCustomPrimitiveDataFloat(LampDataIndex, Value);
}

void AStratumCrank::SaveState(FStratumActorState& Out) const
{
	Super::SaveState(Out);
	Out.Value = RidesAlong() && !IsSpent() ? 0.f : GetProgress();
}

void AStratumCrank::LoadState(const FStratumActorState& In)
{
	Super::LoadState(In);
	Grips.Reset();
	Turned = FMath::Clamp(double(In.Value), 0.0, 1.0) * GetWholeWay();
	if (IsSpent())
	{
		Turned = GetWholeWay();
	}
	else if (bLatchAtEnd && Turned >= GetWholeWay())
	{
		// Turned to the end, but it did not count. One more click tries again.
		Turned -= FMath::Min(CrankTooth, 0.5 * GetWholeWay());
	}
	WheelAngle = ClickedAt = TurnedAtPress = Turned;
	bSlipped = false;
	if (HasActorBegunPlay())
	{
		ShowWheel();
	}
	// One that runs back by itself goes on with that.
	SetActorTickEnabled(ReturnSpeed > 0.f && Turned > 0.0 && !IsSpent());
	UpdateHighlight();
}
