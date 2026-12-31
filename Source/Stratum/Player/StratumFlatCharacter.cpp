#include "Player/StratumFlatCharacter.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SpotLightComponent.h"
#include "Core/StratumGraphics.h"
#include "Core/StratumUserSettings.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputActionValue.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Player/StratumBodyComponent.h"
#include "Player/StratumInputSet.h"
#include "Player/StratumUseHintComponent.h"
#include "World/StratumLadder.h"
#include "World/StratumSound.h"

namespace
{
	/** How far in front of the rungs a body gets onto the ladder, walking and in the air. */
	constexpr float ReachOnGround = 60.f;
	constexpr float ReachInAir = 80.f;

	/** How far the body may be off to the side, in addition to half the ladder. */
	constexpr float ReachSideways = 20.f;

	/** Walking off the edge above a ladder catches the body within this depth. */
	constexpr float CatchDepth = 100.f;

	/** From this far below the ledge the body climbs over. */
	constexpr float ClimbOverDepth = 30.f;
	constexpr float ClimbOverSpeed = 200.f;

	/** The body slides to the middle of the ladder this fast. */
	constexpr float AlignSpeed = 250.f;

	/** After letting go, the ladder doesn't grab the player again right away. */
	constexpr double LetGoTime = 0.4;

	/** Marks the changed picture settings, so they can be taken back. */
	const FName EdgeTag(TEXT("StratumFlatEdges"));
}

AStratumFlatCharacter::AStratumFlatCharacter()
{
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(GetCapsuleComponent());
	Camera->SetRelativeLocation(FVector(0.f, 0.f, 72.f));
	Camera->bUsePawnControlRotation = true;
	Camera->SetFieldOfView(StratumDefaults::FieldOfView);

	Interactor = CreateDefaultSubobject<UStratumInteractorComponent>(TEXT("Interactor"));
	Interactor->SetupAttachment(Camera);
	// Turning the view is all the swing there is.
	Interactor->ThrowScale = 2.f;

	UseHint = CreateDefaultSubobject<UStratumUseHintComponent>(TEXT("UseHint"));

	Lamp->SetupAttachment(Camera);
	// Where a hand would hold it, as in VR. Close to the eyes it lit everything from the front: no shadow could be seen and all surfaces looked flat.
	// It stays inside the capsule, so it never ends up in a wall, and points up a little to meet the middle of the view about 6 m away.
	Lamp->SetRelativeLocationAndRotation(FVector(5.f, 28.f, -58.f), FRotator(5.5f, -2.7f, 0.f));
}

void AStratumFlatCharacter::BeginPlay()
{
	Super::BeginPlay();
	UseHint->Follow(*Interactor);
	UStratumGraphics::Follow(this, &UStratumUserSettings::FlatPicture);
	UStratumUserSettings::Get()->UseVolumes(&UStratumUserSettings::FlatVolumes);
	UpdateView();
}

void AStratumFlatCharacter::UpdateView()
{
	const UStratumUserSettings* Settings = UStratumUserSettings::Get();
	const float Angle = FMath::Clamp(Settings->FieldOfView, StratumDefaults::MinFieldOfView, StratumDefaults::MaxFieldOfView);
	if (Angle != Camera->FieldOfView)
	{
		Camera->SetFieldOfView(Angle);
	}
	const int32 Wanted = Settings->FlatEdgeSamples;
	if (Wanted == EdgeSamples)
	{
		return;
	}
	EdgeSamples = Wanted;
	// Set here and not in the config, because VR has less time per pixel and uses the lower value from there.
	if (IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(TEXT("r.MSAACount")))
	{
		Variable->Set(EdgeSamples, ECVF_SetByCode, EdgeTag);
	}
}

void AStratumFlatCharacter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	IConsoleManager::Get().UnsetAllConsoleVariablesWithTag(EdgeTag);
	Super::EndPlay(EndPlayReason);
}

void AStratumFlatCharacter::BindInput(UEnhancedInputComponent& Input, const UStratumInputSet& Set)
{
	Super::BindInput(Input, Set);

	const APlayerController* PC = GetController<APlayerController>();
	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = PC ? ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()) : nullptr)
	{
		// Registered, so the player's own keys replace the ones in the asset.
		FModifyContextOptions Options;
		Options.bNotifyUserSettings = true;
		Subsystem->AddMappingContext(Set.FlatContext, 0, Options);
	}

	Input.BindAction(Set.Move, ETriggerEvent::Triggered, this, &AStratumFlatCharacter::Move);
	Input.BindAction(Set.LookDelta, ETriggerEvent::Triggered, this, &AStratumFlatCharacter::LookDelta);
	Input.BindAction(Set.LookRate, ETriggerEvent::Triggered, this, &AStratumFlatCharacter::LookRate);
	Input.BindAction(Set.Interact, ETriggerEvent::Started, this, &AStratumFlatCharacter::BeginInteract);
	Input.BindAction(Set.Interact, ETriggerEvent::Completed, this, &AStratumFlatCharacter::EndInteract);
}

void AStratumFlatCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float CalmRide = UpdateCalm(DeltaSeconds);
	Camera->PostProcessSettings.bOverride_VignetteIntensity = CalmRide > 0.f;
	// The edges are a little darker all the time, so it begins there and not at nothing
	static const float Usual = FPostProcessSettings().VignetteIntensity;
	Camera->PostProcessSettings.VignetteIntensity = FMath::Lerp(Usual, CalmVignette, CalmRide);
	if (IsClimbing())
	{
		UpdateClimb(DeltaSeconds);
	}
	else
	{
		LookForLadder();
	}
	if (IsClimbing())
	{
		UseHint->OnClimbed();
	}
	else if (!UseHint->KnowsLadders())
	{
		LookAtLadder();
	}
	ClimbInput = FVector2D::ZeroVector;
	UpdateView();

	FStratumBodyState State;
	State.Eyes = Camera->GetComponentLocation();
	State.View = GetControlRotation();
	State.Yaw = State.View.Yaw;
	UpdateBody(true, State, DeltaSeconds);
}

void AStratumFlatCharacter::Move(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	if (IsClimbing())
	{
		ClimbInput = Axis;
		return;
	}
	if (IsRecovering())
	{
		return;
	}
	AddMovementInput(GetActorForwardVector(), Axis.Y);
	AddMovementInput(GetActorRightVector(), Axis.X);
}

FVector2D AStratumFlatCharacter::AdjustLook(const FVector2D& Axis, float Sensitivity)
{
	return Axis * Sensitivity * FVector2D(1.0, UStratumUserSettings::Get()->bInvertLook ? -1.0 : 1.0);
}

void AStratumFlatCharacter::LookDelta(const FInputActionValue& Value)
{
	// The menu counts from a speed that most people like, and not from that of the engine.
	constexpr float Normal = 0.25f;
	const FVector2D Axis = AdjustLook(Value.Get<FVector2D>(), UStratumUserSettings::Get()->MouseSpeed * Normal);
	AddControllerYawInput(Axis.X);
	AddControllerPitchInput(Axis.Y);
}

EStratumRunStyle AStratumFlatCharacter::GetRunStyle() const
{
	return UStratumUserSettings::Get()->FlatRunStyle;
}

void AStratumFlatCharacter::LookRate(const FInputActionValue& Value)
{
	const FVector2D Axis = AdjustLook(Value.Get<FVector2D>(), UStratumUserSettings::Get()->StickSensitivity) * LookRateDegrees * GetWorld()->GetDeltaSeconds();
	if (APlayerController* PC = GetController<APlayerController>())
	{
		// Written directly, so the legacy input scales meant for the mouse don't apply.
		FRotator Rotation = PC->GetControlRotation();
		Rotation.Yaw += Axis.X;
		Rotation.Pitch = FMath::Clamp(FRotator::NormalizeAxis(Rotation.Pitch) + Axis.Y, -89.0, 89.0);
		PC->SetControlRotation(Rotation);
	}
}

void AStratumFlatCharacter::FaceYaw(float Yaw)
{
	if (APlayerController* PC = GetController<APlayerController>())
	{
		PC->SetControlRotation(FRotator(0.f, Yaw, 0.f));
	}
}

void AStratumFlatCharacter::BeginInteract()
{
	Interactor->BeginInteract();
}

void AStratumFlatCharacter::EndInteract()
{
	Interactor->EndInteract();
}

void AStratumFlatCharacter::LookForLadder()
{
	const bool bFalling = GetCharacterMovement()->IsFalling();
	if (IsRecovering() || !(bFalling || GetCharacterMovement()->IsMovingOnGround()) || GetWorld()->GetTimeSeconds() < LadderBlockedUntil)
	{
		return;
	}

	const FVector Push = GetLastMovementInputVector().GetSafeNormal2D();
	const FVector Facing = GetActorForwardVector();
	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	bool bFromTop = false;
	AStratumLadder* Found = AStratumLadder::Find(GetWorld(), [&](const AStratumLadder& Candidate)
	{
		const FVector Local = Candidate.ToLocal(GetActorLocation());
		const double Feet = Local.Z - HalfHeight;
		if (FMath::Abs(Local.Y) > Candidate.Width * 0.5f + ReachSideways)
		{
			return false;
		}

		// A jump over the edge is meant, a step over it leads onto the ladder.
		bFromTop = bFalling && !IsJumping() && Local.X > -50.0 && Local.X < ReachInAir
			&& Feet > Candidate.Height - CatchDepth && Feet < Candidate.Height + 10.0;
		if (bFromTop)
		{
			return true;
		}

		const FVector TowardLadder = -Candidate.GetActorForwardVector();
		return Local.X > 0.0 && Local.X < (bFalling ? ReachInAir : ReachOnGround)
			&& Feet > -20.0 && Feet < Candidate.Height - ClimbOverDepth
			&& FVector::DotProduct(Push, TowardLadder) > 0.5
			// Walking past or backing into a ladder is not climbing it.
			&& (bFalling || FVector::DotProduct(Facing, TowardLadder) > 0.5);
	});
	if (Found)
	{
		BeginClimb(*Found);
		bKeepDescending = bFromTop;
	}
}

void AStratumFlatCharacter::LookAtLadder()
{
	/** From here on the ladder is what the player walks to. */
	constexpr float Near = 140.f;
	if (IsRecovering() || !GetCharacterMovement()->IsMovingOnGround())
	{
		return;
	}
	const FVector Facing = GetActorForwardVector();
	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	UseHint->SetLadderAhead(AStratumLadder::Find(GetWorld(), [&](const AStratumLadder& Candidate)
	{
		const FVector Local = Candidate.ToLocal(GetActorLocation());
		const double Feet = Local.Z - HalfHeight;
		return Local.X > 0.0 && Local.X < Near && FMath::Abs(Local.Y) < Candidate.Width * 0.5f + ReachSideways
			&& Feet > -20.0 && Feet < Candidate.Height - ClimbOverDepth && FVector::DotProduct(Facing, -Candidate.GetActorForwardVector()) > 0.8;
	}) != nullptr);
}

void AStratumFlatCharacter::UpdateClimb(float DeltaSeconds)
{
	if (bClimbingOver)
	{
		UpdateClimbOver(DeltaSeconds);
		return;
	}

	// Forward is up, wherever the player looks.
	double Input = ClimbInput.Y;
	if (bKeepDescending)
	{
		Input = -ClimbInput.Size();
		bKeepDescending = !ClimbInput.IsNearlyZero(0.1);
	}
	Input = FMath::Clamp(Input, -1.0, 1.0);

	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Local = Ladder->ToLocal(GetActorLocation());
	if (Input > 0.0 && Local.Z - HalfHeight >= Ladder->Height - ClimbOverDepth)
	{
		// Without room on the ledge the player stays on the ladder.
		if (Ladder->FindStandingPlace(true, *this, ClimbOverTarget))
		{
			bClimbingOver = true;
			Stratum::PlaySound(this, TEXT("Cloth"), GetActorLocation(), 0.5f, 1.f, 1500.f, 2);
		}
		return;
	}

	FVector Next = FMath::VInterpConstantTo(Local, FVector(ClimbDistance, 0.0, Local.Z), DeltaSeconds, AlignSpeed);
	// Coming from above, the body first has to get clear of the edge.
	const bool bClear = FMath::Abs(Local.X - ClimbDistance) < 5.0;
	if (Input > 0.0 || bClear)
	{
		Next.Z += Input * ClimbSpeed * DeltaSeconds;
	}
	FHitResult Hit;
	SetActorLocation(Ladder->ToWorld(Next), true, &Hit);
	AddClimbedDistance(Ladder->ToLocal(GetActorLocation()).Z - Local.Z);

	if (Input < 0.0 && bClear)
	{
		if (Hit.bBlockingHit && Hit.ImpactNormal.Z >= GetCharacterMovement()->GetWalkableFloorZ())
		{
			EndClimb(MOVE_Walking);
		}
		else if (Next.Z - HalfHeight <= 0.0)
		{
			// The last rung. If the ladder ends above the floor, the rest is a drop.
			LadderBlockedUntil = GetWorld()->GetTimeSeconds() + LetGoTime;
			EndClimb(MOVE_Falling);
		}
	}
}

void AStratumFlatCharacter::UpdateClimbOver(float DeltaSeconds)
{
	// First up, then over the edge. Room on the ledge was checked before.
	FVector Location = GetActorLocation();
	if (Location.Z < ClimbOverTarget.Z)
	{
		Location.Z = FMath::Min(Location.Z + ClimbOverSpeed * DeltaSeconds, ClimbOverTarget.Z);
	}
	else
	{
		Location = FMath::VInterpConstantTo(Location, ClimbOverTarget, DeltaSeconds, ClimbOverSpeed);
	}
	SetActorLocation(Location);

	if (Location.Equals(ClimbOverTarget, 1.0))
	{
		EndClimb(MOVE_Walking);
	}
}

void AStratumFlatCharacter::EndClimb(EMovementMode NextMode)
{
	bClimbingOver = false;
	bKeepDescending = false;
	Super::EndClimb(NextMode);
}

void AStratumFlatCharacter::JumpFromLadder()
{
	if (!bClimbingOver)
	{
		LadderBlockedUntil = GetWorld()->GetTimeSeconds() + LetGoTime;
		EndClimb(MOVE_Falling);
	}
}
