#include "Player/StratumCharacterBase.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Core/StratumSettings.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Player/StratumInputSet.h"
#include "Stratum.h"
#include "TimerManager.h"

AStratumCharacterBase::AStratumCharacterBase()
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(34.f, 90.f);
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->MaxWalkSpeed = 400.f;
	Movement->MaxStepHeight = 45.f;
	Movement->SetWalkableFloorAngle(46.f);
	Movement->BrakingDecelerationWalking = 2000.f;
	Movement->AirControl = 0.1f;
	Movement->bCanWalkOffLedges = true;

	// Subclasses attach the lamp to the camera or a hand.
	Lamp = CreateDefaultSubobject<USpotLightComponent>(TEXT("Lamp"));
	Lamp->SetupAttachment(GetCapsuleComponent());
	Lamp->SetIntensityUnits(ELightUnits::Candelas);
	Lamp->SetIntensity(400.f);
	Lamp->SetAttenuationRadius(4000.f);
	Lamp->SetInnerConeAngle(12.f);
	Lamp->SetOuterConeAngle(32.f);
	Lamp->SetVisibility(false);
}

void AStratumCharacterBase::BeginPlay()
{
	Super::BeginPlay();
	SafeLocation = GetActorLocation();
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
}

void AStratumCharacterBase::ToggleLamp()
{
	Lamp->ToggleVisibility();
}

void AStratumCharacterBase::Fade(float From, float To, float Duration) const
{
	const APlayerController* PC = GetController<APlayerController>();
	if (PC && PC->PlayerCameraManager)
	{
		PC->PlayerCameraManager->StartCameraFade(From, To, Duration, FLinearColor::Black, false, true);
	}
}

bool AStratumCharacterBase::HasFloorBelow(const FVector& BodyLocation) const
{
	const float Depth = GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + GetCharacterMovement()->MaxStepHeight;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumFloor), false, this);
	FHitResult Hit;
	return GetWorld()->LineTraceSingleByChannel(Hit, BodyLocation, BodyLocation - FVector(0.f, 0.f, Depth), ECC_Pawn, Params)
		&& Hit.ImpactNormal.Z >= GetCharacterMovement()->GetWalkableFloorZ();
}

void AStratumCharacterBase::UpdateSafeLocation()
{
	const UCharacterMovementComponent* Movement = GetCharacterMovement();
	const UPrimitiveComponent* Floor = Movement->CurrentFloor.HitResult.GetComponent();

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
}

void AStratumCharacterBase::OnMovementModeChanged(EMovementMode PrevMovementMode, uint8 PreviousCustomMode)
{
	Super::OnMovementModeChanged(PrevMovementMode, PreviousCustomMode);
	if (GetCharacterMovement()->IsFalling())
	{
		FallStartZ = GetActorLocation().Z;
	}
}

void AStratumCharacterBase::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bRecovering && GetCharacterMovement()->IsFalling())
	{
		const float Drop = FallStartZ - GetActorLocation().Z;
		if (Drop > FallDistance || (Drop > MaxDrop && WouldLandDuringFade()))
		{
			StartRecovery();
		}
	}
}

bool AStratumCharacterBase::WouldLandDuringFade() const
{
	const float Travel = -GetVelocity().Z * FadeOutTime - 0.5f * GetCharacterMovement()->GetGravityZ() * FMath::Square(FadeOutTime);
	const FVector Start = GetActorLocation();
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumLanding), false, this);
	FHitResult Hit;
	return GetWorld()->SweepSingleByChannel(Hit, Start, Start - FVector(0.f, 0.f, FMath::Max(Travel, 0.f)), FQuat::Identity, ECC_Pawn,
		GetCapsuleComponent()->GetCollisionShape(), Params);
}

void AStratumCharacterBase::FellOutOfWorld(const UDamageType& DamageType)
{
	// Never destroy the player. The world has holes, and that is fine.
	if (!bRecovering)
	{
		StartRecovery();
	}
}

void AStratumCharacterBase::StartRecovery()
{
	UE_LOG(LogStratum, Log, TEXT("Fell at %s, returning to %s"), *GetActorLocation().ToCompactString(), *SafeLocation.ToCompactString());
	bRecovering = true;
	Fade(0.f, 1.f, FadeOutTime);
	GetWorldTimerManager().SetTimer(RecoveryTimer, this, &AStratumCharacterBase::FinishRecovery, FadeOutTime, false);
}

void AStratumCharacterBase::FinishRecovery()
{
	GetCharacterMovement()->StopMovementImmediately();
	SetActorLocation(SafeLocation, false, nullptr, ETeleportType::TeleportPhysics);
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	OnRecovered();
	bRecovering = false;
	Fade(1.f, 0.f, FadeInTime);
}
