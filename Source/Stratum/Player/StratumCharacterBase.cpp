#include "Player/StratumCharacterBase.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Core/StratumSettings.h"
#include "Core/StratumUserSettings.h"
#include "Dev/StratumMark.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedInputComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Mechanisms/StratumMaglev.h"
#include "Player/StratumBodyComponent.h"
#include "Player/StratumHandComponent.h"
#include "Player/StratumInputSet.h"
#include "Player/StratumMovementComponent.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumAtmosphere.h"
#include "World/StratumFallZone.h"
#include "World/StratumLadder.h"
#include "World/StratumLampPickup.h"
#include "World/StratumLightSphere.h"
#include "World/StratumSound.h"
#include "World/StratumWaterZone.h"

namespace
{
	/** The body floats a little above the floor, so a drop of exactly the limit measures slightly more. */
	constexpr float DropTolerance = 10.f;

	/** Landings below this sound soft. */
	constexpr float SoftDrop = 100.f;

	/** Shorter hops, for example when letting go of a ladder just above the floor, make no landing sound. */
	constexpr double SilentAirTime = 0.2;

	/** Distance between two rung sounds. */
	constexpr float RungSoundDistance = 50.f;

	constexpr float StepRadius = 2500.f;

	/** Sprinting that was switched on ends when the player stands still this long. */
	constexpr double SprintStopTime = 0.25;

	/** Light on whatever is close, in the unit of the engine for lights that don't follow the inverse square. */
	constexpr float LampBrightness = 6.5f;

	constexpr float LampReach = 4000.f;

	/**
	 * (1 - (distance / reach)^2)^this: 70 % at 9 m, 15 % at 20 m, nothing at 35 m. With the inverse square of a real lamp the floor at the player's feet and a lever within reach turn
	 * white as soon as there is enough light 10 m further on. Eyes get used to that, a picture doesn't.
	 */
	constexpr float LampFalloff = 6.5f;

	const TCHAR* GetStepSound(const UPrimitiveComponent* Floor)
	{
		const UStaticMeshComponent* FloorMesh = Cast<UStaticMeshComponent>(Floor);
		const UStaticMesh* Asset = FloorMesh ? FloorMesh->GetStaticMesh() : nullptr;
		if (Asset)
		{
			const FString Name = Asset->GetName();
			// What it is made of counts, not what it is called: there are stairs and deck slabs of concrete.
			const FString Made = GetNameSafe(FloorMesh->GetMaterial(0));
			if (Made.Contains(TEXT("Concrete")) || Made.Contains(TEXT("Stone")) || Made.Contains(TEXT("Sand")) || Made.Contains(TEXT("Slab")) || Made.Contains(TEXT("Brick")))
			{
				return TEXT("Step_Concrete");
			}
			// Thin steel with nothing below it
			for (const TCHAR* Part : { TEXT("Walkway"), TEXT("Deck"), TEXT("Beam"), TEXT("Bridge"), TEXT("Balcony"), TEXT("Gangway"), TEXT("Grate"), TEXT("Platform"), TEXT("Gantry"), TEXT("Blade") })
			{
				if (Name.Contains(Part))
				{
					return TEXT("Step_Bridge");
				}
			}
			if (Name.Contains(TEXT("Stair")) || Name.Contains(TEXT("Lift")) || Name.Contains(TEXT("Ladder"))
				|| Made.Contains(TEXT("Metal")) || Made.Contains(TEXT("Deck")) || Made.Contains(TEXT("Iron")) || Made.Contains(TEXT("Plate")))
			{
				return TEXT("Step_Metal");
			}
		}
		return TEXT("Step_Concrete");
	}
}

AStratumCharacterBase::AStratumCharacterBase(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UStratumMovementComponent>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(34.f, 90.f);
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->MaxWalkSpeed = 400.f;
	Movement->MaxStepHeight = 45.f;
	Movement->SetWalkableFloorAngle(46.f);
	Movement->BrakingDecelerationWalking = 2000.f;
	// Low, so the jump distance is decided at take-off and can be learned.
	Movement->AirControl = 0.05f;
	Movement->bCanWalkOffLedges = true;
	// Floors that turn carry the player around, but never turn the view.
	Movement->bIgnoreBaseRotation = true;

	// Subclasses attach the lamp to the camera or a hand.
	Lamp = CreateDefaultSubobject<USpotLightComponent>(TEXT("Lamp"));
	Lamp->SetupAttachment(GetCapsuleComponent());
	Lamp->SetIntensityUnits(ELightUnits::Unitless);
	Lamp->bUseInverseSquaredFalloff = false;
	Lamp->LightFalloffExponent = LampFalloff;
	Lamp->SetIntensity(LampBrightness);
	Lamp->SetAttenuationRadius(LampReach);
	Lamp->SetInnerConeAngle(4.f);
	Lamp->SetOuterConeAngle(36.f);
	Lamp->SetVisibility(false);

	VisibleBody = CreateDefaultSubobject<UStratumBodyComponent>(TEXT("VisibleBody"));
	VisibleBody->SetupAttachment(GetCapsuleComponent());

	LeftGlove = CreateDefaultSubobject<UStratumHandComponent>(TEXT("LeftGlove"));
	LeftGlove->SetupAttachment(VisibleBody);
	LeftGlove->bLeft = true;
	RightGlove = CreateDefaultSubobject<UStratumHandComponent>(TEXT("RightGlove"));
	RightGlove->SetupAttachment(VisibleBody);
}

void AStratumCharacterBase::BeginPlay()
{
	Super::BeginPlay();
	SafeLocation = GetActorLocation();
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	WalkSpeed = Movement->MaxWalkSpeed;
	Movement->JumpZVelocity = FMath::Sqrt(2.f * FMath::Abs(Movement->GetGravityZ()) * StratumLimits::JumpHeight);
	GetWorldTimerManager().SetTimer(SafeLocationTimer, this, &AStratumCharacterBase::UpdateSafeLocation, 0.2f, true);
}

void AStratumCharacterBase::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	const UStratumInputSet* Set = UStratumSettings::GetInputSet();
	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (Set && ensure(Input))
	{
		BindInput(*Input, *Set);
	}
}

void AStratumCharacterBase::BindInput(UEnhancedInputComponent& Input, const UStratumInputSet& Set)
{
	Input.BindAction(Set.Lamp, ETriggerEvent::Started, this, &AStratumCharacterBase::ToggleLamp);
	// Input sets made before these actions existed don't have them.
	if (Set.Jump)
	{
		Input.BindAction(Set.Jump, ETriggerEvent::Started, this, &AStratumCharacterBase::PressJump);
	}
	if (Set.Sprint)
	{
		Input.BindAction(Set.Sprint, ETriggerEvent::Started, this, &AStratumCharacterBase::PressSprint);
		Input.BindAction(Set.Sprint, ETriggerEvent::Completed, this, &AStratumCharacterBase::ReleaseSprint);
	}
	if (Set.Menu)
	{
		Input.BindAction(Set.Menu, ETriggerEvent::Started, this, &AStratumCharacterBase::OpenMenu);
	}
#if !UE_BUILD_SHIPPING
	if (Set.Mark)
	{
		Input.BindAction(Set.Mark, ETriggerEvent::Started, this, &AStratumCharacterBase::MarkPlace);
	}
#endif
}

void AStratumCharacterBase::MarkPlace()
{
	const APlayerController* PC = GetController<APlayerController>();
	if (!PC)
	{
		return;
	}
	constexpr double Reach = 100000.0;
	FVector Eyes;
	FRotator View;
	PC->GetPlayerViewPoint(Eyes, View);
	FString Text = FString::Printf(TEXT("%d eyes %.0f %.0f %.0f view %.1f %.1f %.1f"), ++Marks, Eyes.X, Eyes.Y, Eyes.Z, FRotator::NormalizeAxis(View.Pitch), FRotator::NormalizeAxis(View.Yaw),
		FRotator::NormalizeAxis(View.Roll));
	// What is in the middle of the view. Things without collision are not found, then it is what is behind them.
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumMark), true, this);
	FHitResult Hit;
	if (GetWorld()->LineTraceSingleByChannel(Hit, Eyes, Eyes + View.Vector() * Reach, ECC_Visibility, Params))
	{
		const UStaticMeshComponent* Part = Cast<UStaticMeshComponent>(Hit.GetComponent());
		Text += FString::Printf(TEXT(" at %.0f %.0f %.0f %.0f cm away on %s of %s"), Hit.ImpactPoint.X, Hit.ImpactPoint.Y, Hit.ImpactPoint.Z, Hit.Distance,
			Part ? *GetNameSafe(Part->GetStaticMesh()) : *GetNameSafe(Hit.GetComponent()), *Stratum::GetLabel(Hit.GetActor()));
	}
	UE_LOG(LogStratum, Log, TEXT("Mark %s"), *Text);
	Stratum::SaveMark(*this, Marks, Text, [WeakThis = TWeakObjectPtr<AStratumCharacterBase>(this), Number = Marks](bool bSaved)
	{
		AStratumCharacterBase* Player = WeakThis.Get();
		if (!Player)
		{
			return;
		}
		// Two rising notes only once it is in the file, two falling ones if anything of it is missing
		UE_LOG(LogStratum, Log, TEXT("Mark %d %s"), Number, bSaved ? TEXT("is in the recording") : TEXT("could not be saved completely"));
		Stratum::PlaySound(Player, bSaved ? TEXT("Mark") : TEXT("Mark_Failed"), Player->GetPawnViewLocation(), 1.f, 1.f, StepRadius);
		if (bSaved)
		{
			Player->Rumble(0.7f, 0.15f);
		}
	});
}

void AStratumCharacterBase::OpenMenu()
{
	OnMenu.Broadcast();
}

bool AStratumCharacterBase::HasLamp() const
{
	return AStratumLampPickup::HasPlayerLamp(GetWorld());
}

bool AStratumCharacterBase::IsLampOn() const
{
	return Lamp->GetVisibleFlag();
}

void AStratumCharacterBase::SetLampOn(bool bOn)
{
	Lamp->SetVisibility(bOn && HasLamp());
}

void AStratumCharacterBase::ToggleLamp()
{
	SetLampOn(!IsLampOn());
}

void AStratumCharacterBase::PressSprint()
{
	const bool bBefore = IsSprinting();
	bSprintHeld = true;
	bSprintOn = !bSprintOn && GetRunStyle() == EStratumRunStyle::Toggle;
	TrackSprint(bBefore);
}

void AStratumCharacterBase::ReleaseSprint()
{
	bSprintHeld = false;
}

void AStratumCharacterBase::PushSprint(bool bPushed)
{
	const bool bBefore = IsSprinting();
	bSprintPushed = bPushed;
	TrackSprint(bBefore);
}

void AStratumCharacterBase::TrackSprint(bool bBefore) const
{
	if (IsSprinting() != bBefore)
	{
		Stratum::Track(this, bBefore ? TEXT("Walk") : TEXT("Sprint"));
	}
}

bool AStratumCharacterBase::IsSprinting() const
{
	switch (GetRunStyle())
	{
	case EStratumRunStyle::Toggle:		return bSprintOn;
	case EStratumRunStyle::Always:		return !bSprintHeld;
	case EStratumRunStyle::RightStick:	return bSprintPushed;
	default:							return bSprintHeld;
	}
}

void AStratumCharacterBase::UpdateSprint(float DeltaSeconds)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (IsMoveInputIgnored())
	{
		// The menu is open, and the body may never hear that the button or the stick was released.
		bSprintHeld = bSprintPushed = false;
	}
	// While the button is held, the first step may still come.
	if (bSprintHeld || GetLastMovementInputVector().SizeSquared2D() > 0.05)
	{
		LastMoveInputAt = Now;
	}
	bSprintOn &= Now - LastMoveInputAt <= SprintStopTime;
	// Speeds up and slows down over a few steps.
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->MaxWalkSpeed = FMath::FInterpConstantTo(Movement->MaxWalkSpeed, IsSprinting() ? SprintSpeed : WalkSpeed, DeltaSeconds, 500.f);
}

void AStratumCharacterBase::Fade(float From, float To, float Duration) const
{
	const APlayerController* PC = GetController<APlayerController>();
	if (PC && PC->PlayerCameraManager)
	{
		PC->PlayerCameraManager->StartCameraFade(From, To, Duration, FLinearColor::Black, false, true);
	}
}

void AStratumCharacterBase::Rumble(float Strength, float Seconds)
{
	if (APlayerController* PC = GetController<APlayerController>())
	{
		PC->PlayDynamicForceFeedback(Strength, Seconds, true, true, true, true, EDynamicForceFeedbackAction::Start);
	}
}

double AStratumCharacterBase::GetFeetZ() const
{
	return GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
}

bool AStratumCharacterBase::HasFloorBelow(const FVector& BodyLocation) const
{
	const float Depth = GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + GetCharacterMovement()->MaxStepHeight;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumFloor), false, this);
	FHitResult Hit;
	return GetWorld()->LineTraceSingleByChannel(Hit, BodyLocation, BodyLocation - FVector(0.f, 0.f, Depth), ECC_Pawn, Params)
		&& Hit.ImpactNormal.Z >= GetCharacterMovement()->GetWalkableFloorZ();
}

void AStratumCharacterBase::BaseChange()
{
	Super::BaseChange();

	// The engine lets the player tick after the owner of the floor. If that is only attached to something that moves,
	// it has to be after that as well, or the player stands where the floor was one frame ago.
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	for (const TWeakObjectPtr<AActor>& Carrier : Carriers)
	{
		Movement->RemoveTickPrerequisiteActor(Carrier.Get());
	}
	Carriers.Reset();

	const USceneComponent* Floor = Cast<USceneComponent>(GetMovementBaseObject());
	if (!Floor || Floor->Mobility != EComponentMobility::Movable)
	{
		return;
	}
	// Starts with the owner itself: it may have been the carrier of the last floor, and was just removed above.
	for (const USceneComponent* Part = Floor; Part; Part = Part->GetAttachParent())
	{
		AActor* Carrier = Part->GetOwner();
		if (Carrier && Carrier != this && !Carriers.Contains(Carrier)
			&& Carrier->PrimaryActorTick.TickGroup <= Movement->PrimaryComponentTick.TickGroup)
		{
			Movement->AddTickPrerequisiteActor(Carrier);
			Carriers.Add(Carrier);
		}
	}
}

void AStratumCharacterBase::UpdateSafeLocation()
{
	const UCharacterMovementComponent* Movement = GetCharacterMovement();
	const UPrimitiveComponent* Floor = Movement->CurrentFloor.HitResult.GetComponent();
	if (!bRecovering && Movement->IsMovingOnGround() && Movement->GetImpartedMovementBaseVelocity().SizeSquared() > FMath::Square(10.f))
	{
		WayBack.Ride();
	}

	// Lifts and doors move away, so they never count as safe ground.
	if (bRecovering || !Movement->IsMovingOnGround() || !Floor || Floor->Mobility == EComponentMobility::Movable)
	{
		return;
	}

	const FVector Location = GetActorLocation();
	for (const FVector& Side : { FVector::ForwardVector, FVector::BackwardVector, FVector::RightVector, FVector::LeftVector })
	{
		if (!HasFloorBelow(Location + Side * SafeMargin))
		{
			return;
		}
	}
	SafeLocation = Location;
	UpdateWayBack();
}

void AStratumCharacterBase::UpdateWayBack()
{
	constexpr double AtTheLight = 300.0;
	const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	const AStratumLightSphere* Light = Progress ? Progress->GetLastSphere() : nullptr;
	if (Light)
	{
		// The way begins at the light, also if the body is somewhere else by now. Then the step from there is one that nobody walks, see FStratumWayBack.
		const FVector Place = Light->GetRespawnFeet().GetLocation() + FVector(0.0, 0.0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		if (Light != WayFrom || FVector::DistSquared(Place, SafeLocation) < FMath::Square(AtTheLight))
		{
			WayFrom = Light;
			WayBack.Restart(Place);
		}
	}
	WayBack.Add(SafeLocation);
}

void AStratumCharacterBase::OnMovementModeChanged(EMovementMode PrevMovementMode, uint8 PreviousCustomMode)
{
	Super::OnMovementModeChanged(PrevMovementMode, PreviousCustomMode);
	const UWorld* World = GetWorld();
	const double Now = World ? World->GetTimeSeconds() : 0.0;
	if (GetCharacterMovement()->IsFalling())
	{
		// A late jump off an edge starts while already falling. It doesn't come through here, so the edge stays the start.
		FallStartZ = GetActorLocation().Z;
		WayZ = FallStartZ;
		AirStartTime = Now;
		CoyoteUntil = PrevMovementMode == MOVE_Walking && !bJumping ? Now + JumpGrace : -1.0;
	}
	else
	{
		bJumping = false;
		if (!bRecovering)
		{
			LadderFoot.Reset();
		}
	}
}

void AStratumCharacterBase::PressJump()
{
	if (IsClimbing())
	{
		JumpFromLadder();
	}
	else if (!bRecovering)
	{
		JumpWantedUntil = GetWorld()->GetTimeSeconds() + JumpGrace;
	}
}

void AStratumCharacterBase::CheckJumpInput(float DeltaTime)
{
	// The movement component calls this right before it moves, when the move input of this frame is known.
	// It replaces the jump of the engine, which knows neither a grace time nor a fixed take-off speed.
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	const bool bOnGround = Movement->IsMovingOnGround();
	if (bOnGround)
	{
		// Once the body is in the air nobody knows any more what it stood on.
		GroundVelocity = Movement->GetImpartedMovementBaseVelocity();
	}

	const double Now = GetWorld()->GetTimeSeconds();
	if (Now > JumpWantedUntil || bRecovering || IsClimbing())
	{
		return;
	}
	if (!bOnGround && !(Movement->IsFalling() && Now <= CoyoteUntil))
	{
		return;
	}
	JumpWantedUntil = -1.0;
	CoyoteUntil = -1.0;
	bJumping = true;

	Movement->Velocity = GetLastMovementInputVector().GetSafeNormal2D() * StratumLimits::JumpSpeed;
	Movement->Velocity.Z = Movement->JumpZVelocity;
	if (bOnGround)
	{
		// This adds the velocity of the ground.
		Movement->SetMovementMode(MOVE_Falling);
	}
	else
	{
		Movement->Velocity += GroundVelocity;
	}

	Stratum::PlaySound(this, TEXT("Jump"), GetActorLocation(), 0.6f, 1.f, StepRadius);
	Stratum::Track(this, TEXT("Jump"));
}

void AStratumCharacterBase::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);

	if (bFallsOn)
	{
		HitGround();
		if (bLandsInSight)
		{
			bLandsInSight = false;
			VisibleBody->Land(1.f);
			GoDark(LandFadeTime);
		}
		return;
	}
	if (bRecovering || GetWorld()->GetTimeSeconds() - AirStartTime < SilentAirTime)
	{
		return;
	}

	const float Drop = FMath::Max(0.f, static_cast<float>(FallStartZ - GetActorLocation().Z));
	if (WayZ - GetActorLocation().Z > GetAllowedDrop(GetActorLocation()) + DropTolerance)
	{
		// In a long frame the body can be at the bottom before the tick has seen how deep it is.
		StartRecovery();
		return;
	}
	const FVector Feet = GetActorLocation() - FVector(0.0, 0.0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const float Strength = FMath::Clamp(Drop / StratumLimits::SafeDrop, 0.f, 1.f);
	const bool bHard = Drop > SoftDrop;
	Stratum::PlaySound(this, bHard ? TEXT("Land_Hard") : TEXT("Land_Soft"), Feet, FMath::Lerp(0.4f, 1.f, Strength), 1.f, StepRadius);
	Rumble(FMath::Lerp(0.1f, 0.9f, Strength), FMath::Lerp(0.06f, 0.25f, Strength));
	VisibleBody->Land(Strength);
	if (bHard)
	{
		Stratum::Track(this, TEXT("Land"), FString::Printf(TEXT("%.1f"), Drop / 100.f));
	}
}

void AStratumCharacterBase::SetActorHiddenInGame(bool bNewHidden)
{
	Super::SetActorHiddenInGame(bNewHidden);
	UStratumBodyComponent::ShowShadows(*this, !bNewHidden);
}

void AStratumCharacterBase::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (Ladder && !Ladder->IsNear(GetActorLocation()))
	{
		// Something else moved the body away.
		EndClimb(MOVE_Falling);
	}
	if (!bRecovering && GetCharacterMovement()->IsFalling())
	{
		FollowWayBelow();
		const float Drop = WayZ - GetActorLocation().Z;
		// Whoever jumped off something that rises falls much longer until the depth is reached, so the speed of a fall from a ledge ends it as well.
		const bool bFast = -GetCharacterMovement()->Velocity.Z > FMath::Sqrt(2.f * -GetCharacterMovement()->GetGravityZ() * FallDistance);
		bool bTooDeep = Drop > FallDistance;
		if (!bTooDeep && Drop > MaxDropInHole + DropTolerance)
		{
			const TOptional<FVector> Landing = FindLanding(FadeOutTime);
			bTooDeep = Landing ? WayZ - Landing->Z > GetAllowedDrop(*Landing) + DropTolerance : bFast;
		}
		if (bTooDeep)
		{
			StartRecovery();
		}
	}
	UpdateSprint(DeltaSeconds);
	UpdateSteps(DeltaSeconds);
	UpdateFallWind(DeltaSeconds);
}

float AStratumCharacterBase::GetStepLength(float Speed) const
{
	return Speed <= 400.f ? FMath::GetMappedRangeValueClamped(FVector2f(150.f, 400.f), FVector2f(StepLength, LongStepLength), Speed)
		: FMath::GetMappedRangeValueClamped(FVector2f(400.f, 560.f), FVector2f(LongStepLength, SprintStepLength), Speed);
}

bool AStratumCharacterBase::UpdateBody(bool bShow, FStratumBodyState& State, float DeltaSeconds)
{
	const bool bShown = VisibleBody->SetShown(bShow);
	if (!State.bTracked)
	{
		LeftGlove->SetShown(bShown);
		RightGlove->SetShown(bShown);
	}
	if (!bShown && !VisibleBody->HasShadow())
	{
		return false;
	}

	const UCharacterMovementComponent* Movement = GetCharacterMovement();
	const FVector Location = GetActorLocation();
	State.Floor = FVector(Location.X, Location.Y, GetFeetZ());
	State.Stance = IsClimbing() ? EStratumStance::Ladder : Movement->IsFalling() ? EStratumStance::Air : EStratumStance::Ground;
	State.Ladder = Ladder;
	State.Velocity += Movement->Velocity;
	const float Speed = Movement->Velocity.Size2D();
	State.StepLength = GetStepLength(State.Velocity.Size2D());
	if (!bRecovering && Movement->IsMovingOnGround() && Speed >= 20.f)
	{
		const float Progress = FMath::Clamp(WalkedDistance / GetStepLength(Speed), 0.f, 0.999f);
		State.StepPhase = (bLeftFoot ? 0.f : 0.5f) + 0.5f * Progress;
	}
	VisibleBody->Pose(State, DeltaSeconds);
	if (!State.bTracked)
	{
		const EStratumHandPose HandPose = State.Stance == EStratumStance::Ladder ? EStratumHandPose::Grip
			: State.Stance == EStratumStance::Air ? EStratumHandPose::Open : EStratumHandPose::Rest;
		for (UStratumHandComponent* Glove : { LeftGlove.Get(), RightGlove.Get() })
		{
			Glove->SetWorldTransform(VisibleBody->GetHand(Glove->bLeft ? 0 : 1));
			Glove->UpdatePose(HandPose, DeltaSeconds);
		}
	}
	if (!bShown)
	{
		// Only its shadow can be seen
		return false;
	}
	// After the gloves are in their place
	LeftGlove->SetForearm(VisibleBody->GetForearm(0));
	RightGlove->SetForearm(VisibleBody->GetForearm(1));
	return true;
}

void AStratumCharacterBase::UpdateSteps(float DeltaSeconds)
{
	// Riding a lift or walking around in the room doesn't show up in this speed, and should not sound like steps.
	const UCharacterMovementComponent* Movement = GetCharacterMovement();
	const float Speed = Movement->Velocity.Size2D();
	const float Length = GetStepLength(Speed);
	if (bRecovering || !Movement->IsMovingOnGround() || Speed < 20.f)
	{
		// The first step comes after half the way.
		WalkedDistance = Length * 0.5f;
		return;
	}

	WalkedDistance += Speed * DeltaSeconds;
	if (WalkedDistance >= Length)
	{
		WalkedDistance = 0.f;
		bLeftFoot = !bLeftFoot;
		const FVector Feet = GetActorLocation() - FVector(0.0, 0.0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		const float Volume = FMath::GetMappedRangeValueClamped(FVector2f(50.f, 560.f), FVector2f(0.25f, 0.75f), Speed);
		Stratum::PlaySound(this, GetStepSound(Movement->CurrentFloor.HitResult.GetComponent()), Feet, Volume, FMath::FRandRange(0.94f, 1.06f), StepRadius, 4);
	}
}

void AStratumCharacterBase::UpdateFallWind(float DeltaSeconds)
{
	const UCharacterMovementComponent* Movement = GetCharacterMovement();
	const bool bDescending = Movement->IsFalling() && Movement->Velocity.Z < 0.0;
	DescendTime = bDescending ? DescendTime + DeltaSeconds : 0.f;

	// Fades with the picture, not after it.
	const float Target = bDescending && (!bRecovering || bFallsOn)
		? FMath::GetMappedRangeValueClamped(FVector2f(0.5f, 1.4f), FVector2f(0.f, 1.f), DescendTime) : 0.f;
	const float FadeTime = bRecovering ? FMath::Max(FadeOutTime, 0.05f) : 0.25f;
	WindVolume = FMath::FInterpConstantTo(WindVolume, Target, DeltaSeconds, 1.f / FadeTime);

	if (WindVolume > 0.01f)
	{
		if (!IsValid(FallWind))
		{
			FallWind = Stratum::SpawnLoop(TEXT("FallWind_Loop"), GetRootComponent(), WindVolume, StepRadius);
		}
		if (FallWind)
		{
			FallWind->SetVolumeMultiplier(WindVolume);
			if (!FallWind->IsPlaying())
			{
				FallWind->Play();
			}
		}
	}
	else if (IsValid(FallWind) && FallWind->IsPlaying())
	{
		FallWind->Stop();
	}
}

TOptional<FVector> AStratumCharacterBase::FindLanding(float Seconds) const
{
	const float Travel = -GetVelocity().Z * Seconds - 0.5f * GetCharacterMovement()->GetGravityZ() * FMath::Square(Seconds);
	const FVector Start = GetActorLocation();
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumLanding), false, this);
	FHitResult Hit;
	const bool bLands = GetWorld()->SweepSingleByChannel(Hit, Start, Start - FVector(0.f, 0.f, FMath::Max(Travel, 0.f)), FQuat::Identity, ECC_Pawn,
		GetCapsuleComponent()->GetCollisionShape(), Params);
	return bLands ? TOptional<FVector>(Hit.Location) : TOptional<FVector>();
}

void AStratumCharacterBase::FollowWayBelow()
{
	const FVector Start = GetActorLocation();
	const double Deepest = WayZ - MaxDropInHole;
	if (Start.Z <= Deepest)
	{
		return;
	}
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumWayBelow), false, this);
	FHitResult Hit;
	if (GetWorld()->SweepSingleByChannel(Hit, Start, FVector(Start.X, Start.Y, Deepest), FQuat::Identity, ECC_Pawn, GetCapsuleComponent()->GetCollisionShape(), Params)
		&& !Hit.bStartPenetrating && GetCharacterMovement()->IsWalkable(Hit))
	{
		WayZ = FMath::Min(WayZ, Hit.Location.Z);
	}
}

bool AStratumCharacterBase::IsAboveLadderFoot() const
{
	constexpr double Beside = 300.0;
	constexpr double Below = 60.0;
	return LadderFoot && FVector::DistSquaredXY(*LadderFoot, GetActorLocation()) < FMath::Square(Beside) && GetActorLocation().Z > LadderFoot->Z - Below;
}

float AStratumCharacterBase::GetAllowedDrop(const FVector& Landing) const
{
	const AStratumFallZone* Zone = AStratumFallZone::Find(GetWorld(), Landing);
	if (!Zone || !Zone->bNoWayOut)
	{
		return MaxDrop;
	}
	return IsAboveLadderFoot() ? FMath::Max(MaxDropInHole, MaxLadderDrop) : MaxDropInHole;
}

void AStratumCharacterBase::FellOutOfWorld(const UDamageType& DamageType)
{
	// Never destroy the player. The world has holes, and that is fine.
	if (!bRecovering)
	{
		StartRecovery();
	}
}

void AStratumCharacterBase::Sink()
{
	if (bRecovering)
	{
		return;
	}
	if (!GetCharacterMovement()->IsFalling())
	{
		// The last fall is long over.
		FallStartZ = GetActorLocation().Z;
		WayZ = FallStartZ;
	}
	NoteFall();
	FadeAway();
}

void AStratumCharacterBase::StartRecovery()
{
	NoteFall();
	BeginRecovery();
	bFallsOn = true;
	bHasHit = false;

	// Both count as positive downwards here
	const double Speed = FMath::Max(-GetVelocity().Z, 0.0);
	const double Gravity = FMath::Max(-GetCharacterMovement()->GetGravityZ(), 1.f);
	const auto GetTime = [Speed, Gravity](double Height) { return static_cast<float>((FMath::Sqrt(Speed * Speed + 2.0 * Gravity * FMath::Max(Height, 0.0)) - Speed) / Gravity); };

	const bool bIsDown = GetCharacterMovement()->IsMovingOnGround();
	const float Longest = FallOnTime + FadeOutTime;
	const TOptional<FVector> Landing = bIsDown ? TOptional<FVector>(GetActorLocation()) : FindLanding(Longest);
	float HitTime = Landing ? GetTime(GetActorLocation().Z - Landing->Z) : Longest;
	const AActor* Water = FallZone.IsValid() ? FallZone->Water.Get() : nullptr;
	const double AboveWater = Water ? GetFeetZ() - Water->GetActorLocation().Z : -1.0;
	bHitsWater = AboveWater > 0.0 && GetTime(AboveWater) < HitTime + 0.01f;
	if (bHitsWater)
	{
		HitTime = GetTime(AboveWater);
	}
	if (bIsDown)
	{
		// In a long frame the body is at the bottom already
		HitGround();
		GoDark(LandFadeTime);
		return;
	}
	bLandsInSight = Landing && !bHitsWater && FallStartZ - Landing->Z <= ShownDrop && HitTime <= FallOnTime;
	// If that landing does not come, it gets dark all the same
	constexpr float Late = 0.25f;
	const float FadeTime = bLandsInSight ? FadeOutTime : FMath::Clamp(HitTime, 0.1f, FadeOutTime);
	const float Wait = bLandsInSight ? HitTime + Late : HitTime - FadeTime;
	if (Wait <= 0.f)
	{
		GoDark(FadeTime);
		return;
	}
	GetWorldTimerManager().SetTimer(RecoveryTimer, FTimerDelegate::CreateUObject(this, &AStratumCharacterBase::GoDark, FadeTime), Wait, false);
}

void AStratumCharacterBase::GoDark(float FadeTime)
{
	Fade(0.f, 1.f, FadeTime);
	GetWorldTimerManager().SetTimer(RecoveryTimer, this, &AStratumCharacterBase::EndFall, FadeTime, false);
}

void AStratumCharacterBase::EndFall()
{
	// Nobody sees any more how deep it goes on, and nothing down there should notice the body.
	HitGround();
	bFallsOn = false;
	bLandsInSight = false;
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	GetWorldTimerManager().SetTimer(RecoveryTimer, this, &AStratumCharacterBase::FinishRecovery, DarkTime, false);
}

void AStratumCharacterBase::HitGround()
{
	if (bHasHit)
	{
		return;
	}
	bHasHit = true;
	const FVector Feet(GetActorLocation().X, GetActorLocation().Y, GetFeetZ());
	UE_LOG(LogStratum, Log, TEXT("The fall ends %s at %s"), bHitsWater ? TEXT("in water") : TEXT("hard"), *Feet.ToCompactString());
	Stratum::PlaySound(this, bHitsWater ? TEXT("Splash") : TEXT("Land_Hard"), Feet, 1.f, bHitsWater ? 1.f : 0.85f, StepRadius);
	Rumble(bHitsWater ? 0.5f : 1.f, 0.3f);
}

void AStratumCharacterBase::NoteFall()
{
	const float Drop = FallStartZ - GetActorLocation().Z;
	UE_LOG(LogStratum, Log, TEXT("Fell at %s"), *GetActorLocation().ToCompactString());
	Stratum::Track(this, TEXT("Fall"), FString::Printf(TEXT("%.1f"), Drop / 100.f));
	if (UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>())
	{
		Progress->AddFall();
	}
	const FVector Place = GetActorLocation();
	FallZone = AStratumFallZone::Find(GetWorld(), Place);
	// Over open depth a fall only counts after 9 m, and not every zone is that deep. Then it is the last one the body fell through.
	constexpr double Step = 100.0;
	for (double Z = Place.Z + Step; !FallZone.IsValid() && Z < FallStartZ; Z += Step)
	{
		FallZone = AStratumFallZone::Find(GetWorld(), FVector(Place.X, Place.Y, Z));
	}
	bReturnToLadder = IsAboveLadderFoot();
}

void AStratumCharacterBase::ReturnToLight()
{
	const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	FTransform Light;
	if (bRecovering || !Progress || !Progress->GetRespawn(Light))
	{
		return;
	}
	UE_LOG(LogStratum, Log, TEXT("Wants back to the light from %s"), *GetActorLocation().ToCompactString());
	Stratum::Track(this, TEXT("BackToLight"));
	FallZone = nullptr;
	bReturnToLadder = false;
	bReturnToLight = true;
	FadeAway();
}

void AStratumCharacterBase::FadeAway()
{
	BeginRecovery();
	Fade(0.f, 1.f, FadeOutTime);
	GetWorldTimerManager().SetTimer(RecoveryTimer, this, &AStratumCharacterBase::FinishRecovery, FadeOutTime, false);
}

void AStratumCharacterBase::BeginRecovery()
{
	bRecovering = true;
	EndClimb(MOVE_Falling);
	JumpWantedUntil = -1.0;

	if (UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>())
	{
		// Nearly always it is loaded already. If not, it has the time of the fade as a head start.
		FTransform Return;
		bool bTurns = false;
		FindReturn(Return, bTurns);
		Progress->PreparePlaces(Return.GetLocation());
	}
}

const TCHAR* AStratumCharacterBase::FindReturn(FTransform& Out, bool& bOutTurns) const
{
	if (bReturnToLadder && LadderFoot)
	{
		bOutTurns = false;
		Out = FTransform(*LadderFoot);
		return TEXT("ladder");
	}
	bOutTurns = true;
	const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	const AStratumFallZone* Zone = bReturnToLight ? nullptr : FallZone.Get();
	const TOptional<double> FromLight = WayBack.GetLength();
	const bool bLightIsNear = FromLight && *FromLight <= MaxWayFromLight && !(Zone && Zone->bOnlyOwnPlace);
	if ((!Zone || bLightIsNear) && Progress && Progress->GetRespawn(Out))
	{
		return TEXT("sphere");
	}
	if (Zone && !IsLedgeBetter(*Zone))
	{
		Out = Zone->GetRespawn(*this);
		return TEXT("zone");
	}
	bOutTurns = false;
	Out = FTransform(SafeLocation);
	return TEXT("ledge");
}

bool AStratumCharacterBase::IsLedgeBetter(const AStratumFallZone& Zone) const
{
	if (Zone.bOnlyOwnPlace || WayBack.HasRidden())
	{
		// What carried the player there is somewhere else now
		return false;
	}
	if (AStratumWaterZone::IsFlooded(GetWorld(), SafeLocation, SafeLocation.Z - GetDefaultHalfHeight()))
	{
		return false;
	}
	// Whoever falls again and again from the same place may not get any further there
	constexpr int32 MaxReturns = 3;
	if (LedgeReturns >= MaxReturns && FVector::DistSquared(LastLedge, SafeLocation) < FMath::Square(500.0))
	{
		return false;
	}
	const TOptional<double> Behind = WayBack.GetLengthSince(Zone.GetRespawn(*this).GetLocation());
	return !Behind || *Behind > MaxWayFromZone;
}

void AStratumCharacterBase::FinishRecovery()
{
	constexpr float AskAgainTime = 0.05f;
	FTransform Return;
	bool bTurns = false;
	const TCHAR* Reason = FindReturn(Return, bTurns);
	UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	if (Progress && !Progress->PreparePlaces(Return.GetLocation()))
	{
		Freeze();
		GetWorldTimerManager().SetTimer(RecoveryTimer, this, &AStratumCharacterBase::FinishRecovery, AskAgainTime, false);
		return;
	}

	if (bTurns)
	{
		PlaceBody(Return.GetLocation(), Return.Rotator().Yaw);
	}
	else
	{
		MoveBodyTo(Return.GetLocation());
	}
	FallZone = nullptr;
	bReturnToLadder = false;
	bReturnToLight = false;
	LadderFoot.Reset();
	LastReturn = Reason;
	const TOptional<double> FromLight = WayBack.GetLength();
	UE_LOG(LogStratum, Log, TEXT("Returned to %s at %s, the fall was %s from the last light"), Reason, *GetActorLocation().ToCompactString(),
		FromLight ? *FString::Printf(TEXT("%.0f m on foot"), *FromLight / 100.0) : TEXT("a ride away"));
	Stratum::Track(this, TEXT("Return"), Reason);
	if (LastReturn == TEXT("ledge"))
	{
		LedgeReturns = FVector::DistSquared(LastLedge, GetActorLocation()) < FMath::Square(500.0) ? LedgeReturns + 1 : 1;
		LastLedge = GetActorLocation();
	}
	Unfreeze();
	if (AStratumLightSphere* Light = Progress && LastReturn == TEXT("sphere") ? Progress->GetLastSphere() : nullptr)
	{
		Light->Greet();
	}
	else if (LastReturn != TEXT("ladder"))
	{
		// No light near enough to say it, so its voice alone, from right here
		Stratum::PlaySound(this, TEXT("Sphere_Wake"), GetActorLocation(), 0.25f, 1.f, StepRadius);
	}
	AStratumAtmosphere::Snap(this);
	if (Progress)
	{
		Progress->ReleasePlaces();
	}
}

void AStratumCharacterBase::Freeze()
{
	APlayerController* PC = GetController<APlayerController>();
	if (!bFrozen)
	{
		bFrozen = true;
		bRecovering = true;
		JumpWantedUntil = -1.0;
		EndClimb(MOVE_Falling);
		// Like the menu does: nothing stays in the hand, and sticks that are held now do nothing.
		ForEachComponent<UStratumInteractorComponent>(false, [](UStratumInteractorComponent* Interactor) { Interactor->EndInteract(); });
		if (PC)
		{
			PC->SetIgnoreMoveInput(true);
			PC->SetIgnoreLookInput(true);
		}
	}
	if (PC && PC->PlayerCameraManager)
	{
		// At once. StartCameraFade would wait for the next update of the camera, and the first picture comes before that.
		PC->PlayerCameraManager->SetManualCameraFade(1.f, FLinearColor::Black, false);
	}
	// Each time, because a menu that closes gives the input back, and a body that begins to play may start to walk or fall.
	DisableInput(nullptr);
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
}

void AStratumCharacterBase::Unfreeze()
{
	if (bFrozen)
	{
		bFrozen = false;
		if (APlayerController* PC = GetController<APlayerController>())
		{
			PC->SetIgnoreMoveInput(false);
			PC->SetIgnoreLookInput(false);
		}
		EnableInput(nullptr);
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
	bRecovering = false;
	Fade(1.f, 0.f, FadeInTime);
}

void AStratumCharacterBase::MoveBodyTo(const FVector& Location)
{
	EndClimb(MOVE_Falling);
	GetCharacterMovement()->StopMovementImmediately();
	SetActorLocation(Location, false, nullptr, ETeleportType::TeleportPhysics);
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	VisibleBody->Restart();
	OnRecovered();
}

void AStratumCharacterBase::ShiftBy(const FVector& Offset)
{
	SetActorLocation(GetActorLocation() + Offset, false, nullptr, ETeleportType::TeleportPhysics);
	VisibleBody->ShiftBy(Offset);
	SafeLocation += Offset;
	WayBack.Ride();
	// Whoever is in the air on the way has not fallen any deeper by this.
	FallStartZ += Offset.Z;
	WayZ += Offset.Z;
}

void AStratumCharacterBase::PlaceBody(const FVector& Location, float ViewYaw)
{
	MoveBodyTo(Location);
	FaceYaw(ViewYaw);
}

void AStratumCharacterBase::BeginClimb(AStratumLadder& NewLadder)
{
	Ladder = &NewLadder;
	ClimbedDistance = 0.f;
	JumpWantedUntil = -1.0;
	// Custom movement does nothing by itself: no gravity, and the pawn moves the body.
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->SetMovementMode(MOVE_Custom);
	Stratum::PlaySound(this, TEXT("Ladder"), GetActorLocation(), 0.5f, 1.f, StepRadius, 4);
	Stratum::Track(this, TEXT("LadderStart"), NewLadder.GetName());
}

void AStratumCharacterBase::EndClimb(EMovementMode NextMode)
{
	if (!Ladder)
	{
		return;
	}
	const FString LadderName = Ladder->GetName();
	FVector Foot;
	const bool bHasFoot = NextMode == MOVE_Falling && !bRecovering && Ladder->FindStandingPlace(false, *this, Foot, StratumLimits::SafeDrop);
	Ladder = nullptr;
	// A new fall starts here, see OnMovementModeChanged.
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->SetMovementMode(NextMode);
	if (bHasFoot)
	{
		LadderFoot = Foot;
	}
	Stratum::Track(this, TEXT("LadderEnd"), LadderName);
}

void AStratumCharacterBase::AddClimbedDistance(float Distance)
{
	ClimbedDistance += FMath::Abs(Distance);
	if (ClimbedDistance >= RungSoundDistance)
	{
		ClimbedDistance = 0.f;
		Stratum::PlaySound(this, TEXT("Ladder"), GetActorLocation(), 0.5f, FMath::FRandRange(0.95f, 1.05f), StepRadius, 4);
		Rumble(0.12f, 0.04f);
	}
}

float AStratumCharacterBase::UpdateCalm(float DeltaSeconds)
{
	float Rush = 0.f;
	if (UStratumUserSettings::Get()->bCalmRides)
	{
		// In a train the world passes and the body stands still. Everything else carries the body.
		Rush = FMath::GetMappedRangeValueClamped(FVector2f(300.f, 800.f), FVector2f(0.f, 1.f), static_cast<float>(GetCharacterMovement()->GetImpartedMovementBaseVelocity().Size()));
		for (TActorIterator<AStratumMaglev> Train(GetWorld()); Train; ++Train)
		{
			if (Train->IsRiding() && Train->HasPassenger())
			{
				const float Share = FMath::GetMappedRangeValueClamped(FVector2f(300.f, 2500.f), FVector2f(0.f, 0.7f), static_cast<float>(Train->GetPassingSpeed().Size()));
				Rush = FMath::Max(Rush, FMath::Lerp(Share, 1.f, Train->GetFastShare()));
			}
		}
	}
	// Slowly, so that the edge itself is nothing that moves
	Calm = FMath::FInterpConstantTo(Calm, Rush, DeltaSeconds, 0.7f);
	return Calm;
}
