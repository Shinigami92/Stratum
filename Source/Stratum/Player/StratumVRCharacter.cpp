#include "Player/StratumVRCharacter.h"

#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Core/StratumUserSettings.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HeadMountedDisplayTypes.h"
#include "IXRTrackingSystem.h"
#include "InputActionValue.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Kismet/GameplayStatics.h"
#include "MotionControllerComponent.h"
#include "Player/StratumInputSet.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	constexpr float StandingEyeHeight = 165.f;
	constexpr int32 ArcPoints = 24;
	constexpr float TeleportPush = 0.7f;
	constexpr float SnapPush = 0.7f;
	constexpr float StickRelease = 0.3f;
	const FName FoveationTag(TEXT("StratumFoveation"));
}

AStratumVRCharacter::AStratumVRCharacter()
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));

	bUseControllerRotationYaw = false;
	GetCharacterMovement()->MaxWalkSpeed = 300.f;

	TrackingOrigin = CreateDefaultSubobject<USceneComponent>(TEXT("TrackingOrigin"));
	TrackingOrigin->SetupAttachment(GetCapsuleComponent());
	TrackingOrigin->SetRelativeLocation(FVector(0.f, 0.f, -GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()));

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(TrackingOrigin);
	Camera->SetRelativeLocation(FVector(0.f, 0.f, StandingEyeHeight));
	Camera->bLockToHmd = true;

	auto MakeHand = [this, &CubeMesh = Cube.Object](const TCHAR* Side, const FName Source,
		TObjectPtr<UMotionControllerComponent>& Hand, TObjectPtr<UStaticMeshComponent>& HandMesh, TObjectPtr<UStratumInteractorComponent>& Interactor)
	{
		Hand = CreateDefaultSubobject<UMotionControllerComponent>(*FString::Printf(TEXT("%sHand"), Side));
		Hand->SetupAttachment(TrackingOrigin);
		Hand->SetTrackingMotionSource(Source);

		HandMesh = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("%sHandMesh"), Side));
		HandMesh->SetupAttachment(Hand);
		HandMesh->SetStaticMesh(CubeMesh);
		HandMesh->SetRelativeScale3D(FVector(0.14f, 0.05f, 0.08f));
		HandMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		HandMesh->SetCastShadow(false);

		Interactor = CreateDefaultSubobject<UStratumInteractorComponent>(*FString::Printf(TEXT("%sInteractor"), Side));
		Interactor->SetupAttachment(Hand);
		Interactor->Reach = 25.f;
		Interactor->Radius = 8.f;
	};
	MakeHand(TEXT("Left"), TEXT("Left"), LeftHand, LeftHandMesh, LeftInteractor);
	MakeHand(TEXT("Right"), TEXT("Right"), RightHand, RightHandMesh, RightInteractor);

	Lamp->SetupAttachment(LeftHand);
	Lamp->SetRelativeLocation(FVector(10.f, 0.f, 0.f));

	TeleportArc = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("TeleportArc"));
	TeleportArc->SetupAttachment(GetCapsuleComponent());
	TeleportArc->SetStaticMesh(Sphere.Object);
	TeleportArc->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	TeleportArc->SetCastShadow(false);
	TeleportArc->SetVisibility(false);

	TeleportMarker = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("TeleportMarker"));
	TeleportMarker->SetupAttachment(GetCapsuleComponent());
	TeleportMarker->SetUsingAbsoluteLocation(true);
	TeleportMarker->SetUsingAbsoluteRotation(true);
	TeleportMarker->SetStaticMesh(Cylinder.Object);
	TeleportMarker->SetRelativeScale3D(FVector(0.7f, 0.7f, 0.02f));
	TeleportMarker->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	TeleportMarker->SetCastShadow(false);
	TeleportMarker->SetVisibility(false);
}

void AStratumVRCharacter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	IConsoleManager::Get().UnsetAllConsoleVariablesWithTag(FoveationTag);
	Super::EndPlay(EndPlayReason);
}

void AStratumVRCharacter::BeginPlay()
{
	Super::BeginPlay();

	// Set here and not in the config, because the engine would use it on a flat screen as well.
	const TPair<const TCHAR*, int32> Foveation[] = {
		{ TEXT("r.VRS.Enable"), FoveationLevel > 0 ? 1 : 0 },
		{ TEXT("r.VRS.ContrastAdaptiveShading"), 0 },
		{ TEXT("xr.VRS.FoveationLevel"), FoveationLevel },
	};
	for (const TPair<const TCHAR*, int32>& Setting : Foveation)
	{
		if (IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Setting.Key))
		{
			Variable->Set(Setting.Value, ECVF_SetByCode, FoveationTag);
		}
	}

	if (GEngine->XRSystem.IsValid())
	{
		GEngine->XRSystem->SetTrackingOrigin(EHMDTrackingOrigin::Stage);
	}
	LeftInteractor->OnFocusGained.AddWeakLambda(this, [this] { Pulse(EControllerHand::Left, 0.2f); });
	RightInteractor->OnFocusGained.AddWeakLambda(this, [this] { Pulse(EControllerHand::Right, 0.2f); });
}

void AStratumVRCharacter::BindInput(UEnhancedInputComponent& Input, const UStratumInputSet& Set)
{
	Super::BindInput(Input, Set);

	// The VR mapping context is a default context in the project settings, so it is already active.
	Input.BindAction(Set.Move, ETriggerEvent::Triggered, this, &AStratumVRCharacter::Move);
	Input.BindAction(Set.Move, ETriggerEvent::Completed, this, &AStratumVRCharacter::StopMove);
	Input.BindAction(Set.Turn, ETriggerEvent::Triggered, this, &AStratumVRCharacter::Turn);
	Input.BindAction(Set.Turn, ETriggerEvent::Completed, this, &AStratumVRCharacter::StopTurn);
	Input.BindAction(Set.InteractLeft, ETriggerEvent::Started, this, &AStratumVRCharacter::BeginInteractLeft);
	Input.BindAction(Set.InteractLeft, ETriggerEvent::Completed, this, &AStratumVRCharacter::EndInteractLeft);
	Input.BindAction(Set.InteractRight, ETriggerEvent::Started, this, &AStratumVRCharacter::BeginInteractRight);
	Input.BindAction(Set.InteractRight, ETriggerEvent::Completed, this, &AStratumVRCharacter::EndInteractRight);
	Input.BindAction(Set.ToggleTeleport, ETriggerEvent::Started, this, &AStratumVRCharacter::ToggleTeleport);
	Input.BindAction(Set.ToggleSnapTurn, ETriggerEvent::Started, this, &AStratumVRCharacter::ToggleSnapTurn);
}

void AStratumVRCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	FollowHead();
	UpdateHeadFade(DeltaSeconds);
	if (bAimingTeleport)
	{
		UpdateTeleportAim();
	}
	UpdateVignette(DeltaSeconds);
}

void AStratumVRCharacter::FollowHead()
{
	if (IsRecovering() || !GetCharacterMovement()->IsMovingOnGround())
	{
		return;
	}

	const FVector Body = GetActorLocation();
	const FVector Offset = (Camera->GetComponentLocation() - Body) * FVector(1.0, 1.0, 0.0);
	const double Distance = Offset.Size();
	if (Distance < 1.0)
	{
		return;
	}
	// Leaning over a ledge to look down must not drag the body off it.
	if (Distance < LeanAllowance && !HasFloorBelow(Body + Offset))
	{
		return;
	}

	SetActorLocation(Body + Offset, true);
	TrackingOrigin->AddWorldOffset(Body - GetActorLocation());
}

bool AStratumVRCharacter::IsLineBlocked(const FVector& From, const FVector& To) const
{
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumReach), false, this);
	return GetWorld()->LineTraceTestByChannel(From, To, ECC_Pawn, Params);
}

void AStratumVRCharacter::UpdateHeadFade(float DeltaSeconds)
{
	if (IsRecovering())
	{
		// The fall has its own fade.
		bHeadBlocked = false;
		HeadFade = 0.f;
		return;
	}

	// The body never enters a wall, so everything between it and the head has to be free.
	const FVector Head = Camera->GetComponentLocation();
	const FVector Body = GetActorLocation();
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumHead), false, this);
	bHeadBlocked = IsLineBlocked(FVector(Body.X, Body.Y, Head.Z), Head)
		|| GetWorld()->OverlapBlockingTestByChannel(Head, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(HeadRadius), Params);

	const float Previous = HeadFade;
	HeadFade = FMath::FInterpConstantTo(HeadFade, bHeadBlocked ? 1.f : 0.f, DeltaSeconds, 1.f / HeadFadeTime);
	const APlayerController* PC = GetController<APlayerController>();
	if (HeadFade != Previous && PC && PC->PlayerCameraManager)
	{
		PC->PlayerCameraManager->SetManualCameraFade(HeadFade, FLinearColor::Black, false);
	}
}

void AStratumVRCharacter::Move(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();

	if (UStratumUserSettings::Get()->bTeleportMovement)
	{
		if (!bAimingTeleport && Axis.Y > TeleportPush && GetCharacterMovement()->IsMovingOnGround())
		{
			bAimingTeleport = true;
		}
		else if (bAimingTeleport && Axis.Size() < StickRelease)
		{
			StopMove();
		}
		return;
	}

	const FRotator HeadYaw(0.f, Camera->GetComponentRotation().Yaw, 0.f);
	AddMovementInput(HeadYaw.RotateVector(FVector::ForwardVector), Axis.Y);
	AddMovementInput(HeadYaw.RotateVector(FVector::RightVector), Axis.X);
}

void AStratumVRCharacter::StopMove()
{
	if (!bAimingTeleport)
	{
		return;
	}
	bAimingTeleport = false;
	HideTeleportAim();

	if (bTeleportValid)
	{
		bTeleportValid = false;
		Fade(1.f, 0.f, 0.2f);
		TeleportTo(TeleportTarget, GetActorRotation());
	}
}

void AStratumVRCharacter::UpdateTeleportAim()
{
	FPredictProjectilePathParams Params(4.f, LeftHand->GetComponentLocation(), LeftHand->GetForwardVector() * TeleportThrowSpeed, 3.f, ECC_Pawn, this);
	Params.SimFrequency = 15.f;
	FPredictProjectilePathResult Path;
	const bool bHit = UGameplayStatics::PredictProjectilePath(this, Params, Path);

	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Ground = Path.HitResult.ImpactPoint;
	// A hand can reach through a wall, but teleporting from there must not work.
	bTeleportValid = bHit && !bHeadBlocked && !IsLineBlocked(Camera->GetComponentLocation(), LeftHand->GetComponentLocation())
		&& Path.HitResult.ImpactNormal.Z >= GetCharacterMovement()->GetWalkableFloorZ();
	if (bTeleportValid)
	{
		TeleportTarget = Ground + FVector(0.f, 0.f, HalfHeight + 3.f);
		const FCollisionQueryParams Query(SCENE_QUERY_STAT(StratumTeleport), false, this);
		const float Radius = GetCapsuleComponent()->GetScaledCapsuleRadius();
		// The lower part may touch a slope, so only test above step height.
		const float Step = GetCharacterMovement()->MaxStepHeight;
		const FCollisionShape Body = FCollisionShape::MakeCapsule(Radius, HalfHeight - Step * 0.5f);
		bTeleportValid = !GetWorld()->OverlapBlockingTestByChannel(TeleportTarget + FVector(0.f, 0.f, Step * 0.5f), FQuat::Identity, ECC_Pawn, Body, Query);
	}

	TArray<FTransform> Points;
	const int32 Count = Path.PathData.Num();
	for (int32 Index = 0; Index < ArcPoints && Count > 0; ++Index)
	{
		const FVector Location = Path.PathData[Index * (Count - 1) / (ArcPoints - 1)].Location;
		Points.Emplace(FQuat::Identity, Location, FVector(bTeleportValid ? 0.03f : 0.012f));
	}
	if (TeleportArc->GetInstanceCount() == Points.Num())
	{
		TeleportArc->BatchUpdateInstancesTransforms(0, Points, true, true, true);
	}
	else
	{
		TeleportArc->ClearInstances();
		TeleportArc->AddInstances(Points, false, true);
	}
	TeleportArc->SetVisibility(true);
	TeleportMarker->SetWorldLocation(Ground + FVector(0.f, 0.f, 1.f));
	TeleportMarker->SetVisibility(bTeleportValid);
}

void AStratumVRCharacter::HideTeleportAim()
{
	TeleportArc->SetVisibility(false);
	TeleportMarker->SetVisibility(false);
}

void AStratumVRCharacter::OnRecovered()
{
	bAimingTeleport = false;
	HideTeleportAim();
}

void AStratumVRCharacter::Turn(const FInputActionValue& Value)
{
	const float Axis = Value.Get<float>();
	const UStratumUserSettings* Settings = UStratumUserSettings::Get();

	if (Settings->bSnapTurn)
	{
		if (bSnapTurnReady && FMath::Abs(Axis) > SnapPush)
		{
			bSnapTurnReady = false;
			TurnBy(FMath::Sign(Axis) * Settings->SnapTurnDegrees);
		}
		else if (FMath::Abs(Axis) < StickRelease)
		{
			bSnapTurnReady = true;
		}
		return;
	}
	bSmoothTurning = true;
	TurnBy(Axis * Settings->SmoothTurnDegreesPerSecond * GetWorld()->GetDeltaSeconds());
}

void AStratumVRCharacter::StopTurn()
{
	bSnapTurnReady = true;
	bSmoothTurning = false;
}

void AStratumVRCharacter::TurnBy(float Degrees)
{
	const FVector Before = Camera->GetComponentLocation();
	AddActorWorldRotation(FRotator(0.f, Degrees, 0.f));
	TrackingOrigin->AddWorldOffset(Before - Camera->GetComponentLocation());
}

void AStratumVRCharacter::UpdateVignette(float DeltaSeconds)
{
	// Riding a lift is not self-motion, so only the player's own movement counts.
	const bool bMoving = bSmoothTurning || GetCharacterMovement()->Velocity.SizeSquared() > FMath::Square(20.f);
	const EStratumVignette Mode = UStratumUserSettings::Get()->Vignette;
	const bool bShow = Mode == EStratumVignette::Always || (Mode == EStratumVignette::WhileMoving && bMoving);
	const float Target = bShow ? VignetteStrength : 0.f;
	Vignette = FMath::FInterpTo(Vignette, Target, DeltaSeconds, 8.f);
	Camera->PostProcessSettings.bOverride_VignetteIntensity = true;
	Camera->PostProcessSettings.VignetteIntensity = Vignette;
}

void AStratumVRCharacter::BeginInteractLeft()
{
	if (LeftInteractor->BeginInteract())
	{
		Pulse(EControllerHand::Left, 0.6f);
	}
}

void AStratumVRCharacter::EndInteractLeft()
{
	LeftInteractor->EndInteract();
}

void AStratumVRCharacter::BeginInteractRight()
{
	if (RightInteractor->BeginInteract())
	{
		Pulse(EControllerHand::Right, 0.6f);
	}
}

void AStratumVRCharacter::EndInteractRight()
{
	RightInteractor->EndInteract();
}

void AStratumVRCharacter::Pulse(EControllerHand Hand, float Amplitude)
{
	APlayerController* PC = GetController<APlayerController>();
	if (!PC)
	{
		return;
	}
	PC->SetHapticsByValue(0.5f, Amplitude, Hand);
	FTimerHandle Stop;
	GetWorldTimerManager().SetTimer(Stop, FTimerDelegate::CreateWeakLambda(PC, [PC, Hand] { PC->SetHapticsByValue(0.f, 0.f, Hand); }), 0.05f, false);
}

void AStratumVRCharacter::ToggleTeleport()
{
	UStratumUserSettings* Settings = UStratumUserSettings::Get();
	Settings->bTeleportMovement = !Settings->bTeleportMovement;
	Settings->SaveConfig();
	bAimingTeleport = false;
	HideTeleportAim();
	UE_LOG(LogStratum, Log, TEXT("VR movement: %s"), Settings->bTeleportMovement ? TEXT("teleport") : TEXT("smooth"));
}

void AStratumVRCharacter::ToggleSnapTurn()
{
	UStratumUserSettings* Settings = UStratumUserSettings::Get();
	Settings->bSnapTurn = !Settings->bSnapTurn;
	Settings->SaveConfig();
	bSmoothTurning = false;
	bSnapTurnReady = true;
	UE_LOG(LogStratum, Log, TEXT("VR turning: %s"), Settings->bSnapTurn ? TEXT("snap") : TEXT("smooth"));
}
