#include "Player/StratumFlatCharacter.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/PlayerController.h"
#include "InputActionValue.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Player/StratumInputSet.h"

AStratumFlatCharacter::AStratumFlatCharacter()
{
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(GetCapsuleComponent());
	Camera->SetRelativeLocation(FVector(0.f, 0.f, 72.f));
	Camera->bUsePawnControlRotation = true;
	Camera->SetFieldOfView(90.f);

	Interactor = CreateDefaultSubobject<UStratumInteractorComponent>(TEXT("Interactor"));
	Interactor->SetupAttachment(Camera);

	// Slightly off the eye, so the light shows shape instead of flattening it.
	Lamp->SetupAttachment(Camera);
	Lamp->SetRelativeLocation(FVector(0.f, 20.f, -25.f));
}

void AStratumFlatCharacter::BindInput(UEnhancedInputComponent& Input, const UStratumInputSet& Set)
{
	Super::BindInput(Input, Set);

	const APlayerController* PC = GetController<APlayerController>();
	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = PC ? ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()) : nullptr)
	{
		Subsystem->AddMappingContext(Set.FlatContext, 0);
	}

	Input.BindAction(Set.Move, ETriggerEvent::Triggered, this, &AStratumFlatCharacter::Move);
	Input.BindAction(Set.LookDelta, ETriggerEvent::Triggered, this, &AStratumFlatCharacter::LookDelta);
	Input.BindAction(Set.LookRate, ETriggerEvent::Triggered, this, &AStratumFlatCharacter::LookRate);
	Input.BindAction(Set.Interact, ETriggerEvent::Started, this, &AStratumFlatCharacter::BeginInteract);
	Input.BindAction(Set.Interact, ETriggerEvent::Completed, this, &AStratumFlatCharacter::EndInteract);
}

void AStratumFlatCharacter::Move(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	AddMovementInput(GetActorForwardVector(), Axis.Y);
	AddMovementInput(GetActorRightVector(), Axis.X);
}

void AStratumFlatCharacter::LookDelta(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	AddControllerYawInput(Axis.X);
	AddControllerPitchInput(Axis.Y);
}

void AStratumFlatCharacter::LookRate(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>() * LookRateDegrees * GetWorld()->GetDeltaSeconds();
	if (APlayerController* PC = GetController<APlayerController>())
	{
		// Written directly, so the legacy input scales meant for the mouse don't apply.
		FRotator Rotation = PC->GetControlRotation();
		Rotation.Yaw += Axis.X;
		Rotation.Pitch = FMath::Clamp(FRotator::NormalizeAxis(Rotation.Pitch) + Axis.Y, -89.0, 89.0);
		PC->SetControlRotation(Rotation);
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
