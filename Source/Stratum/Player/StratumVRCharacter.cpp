#include "Player/StratumVRCharacter.h"

#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Core/StratumGraphics.h"
#include "Core/StratumUserSettings.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/Engine.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedInputComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/InputSettings.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "HAL/IConsoleManager.h"
#include "Haptics/HapticFeedbackEffect_Curve.h"
#include "HeadMountedDisplayTypes.h"
#include "IXRTrackingSystem.h"
#include "InputActionValue.h"
#include "Interaction/StratumInteractable.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "MotionControllerComponent.h"
#include "Player/StratumBodyComponent.h"
#include "Player/StratumHandComponent.h"
#include "Player/StratumInputSet.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"
#include "World/StratumLampPickup.h"
#include "World/StratumLadder.h"
#include "World/StratumSound.h"

namespace
{
	constexpr float StandingEyeHeight = 165.f;
	constexpr int32 ArcPoints = 24;
	constexpr float TeleportPush = 0.7f;
	/** Holding the trigger this long aims a teleport. Whoever only missed a button stays where they are. */
	constexpr double TriggerAimTime = 0.1;
	constexpr float SnapPush = 0.7f;
	constexpr float StickRelease = 0.3f;
	/** For running with the right stick. More to the side than this it can still turn in steps, so both don't happen at once by accident. */
	constexpr float RunPush = 0.6f;
	/** While the right stick makes the player run, it has to lean this far to the side to turn as well. No thumb pushes exactly forward. */
	constexpr float RunTurnDeadZone = 0.35f;
	const FName HeadsetTag(TEXT("StratumHeadset"));

	/** Distance between two floor checks along the way to a teleport target. */
	constexpr double FloorSampleDistance = 40.0;
	/** A target exactly at the limit still counts. */
	constexpr double ReachTolerance = 5.0;
	/** Half the size of what has to fit over obstacles in a jump. */
	constexpr float JumpProbeRadius = 20.f;
	/** No hand is faster than this, in cm/s. If it seems to be, tracking jumped, and the body must not follow. */
	constexpr double MaxHandSpeed = 600.0;
	constexpr float BlinkTime = 0.25f;
	/** Grabbing with the feet at most this far below the ledge counts as getting on from above. */
	constexpr float MountDepth = 40.f;

	/** How much lower a controller points than it is held, if the headset can't tell. */
	constexpr double UsualAim = -25.0;
	/** The hands have to be this close to pass the lamp on. */
	constexpr double PassDistance = 25.0;
	/** The hand is at the handle, which is this far above the middle of the lamp. */
	constexpr float LampBelowHand = 10.5f;
	constexpr float LampGlassFront = 13.f;
	/** From the middle of the wrist to the handle of the lamp that hangs on it. */
	constexpr double LampStrap = 5.0;
	/** A hand at a knob is right in front of the wheel. This far up the arm there is room for the lamp. */
	constexpr double LampUpArm = 11.0;
	/** The middle of a knob in the right fist. It is thicker than a bar, so it lies further out of the palm. */
	const FVector KnobInFist(0.9, -1.1, 0.0);
	/** Materials read the light (0 to 1) from custom primitive data at this index. */
	constexpr int32 LampLightIndex = 0;

	/** Trace channel "Hand" in DefaultEngine.ini. Profile "HandOnly" is for things that stop nothing else. */
	constexpr ECollisionChannel HandChannel = ECC_GameTraceChannel2;
	/** Around the middle of the fist, and around a finger. */
	constexpr float PalmRadius = 4.f;
	constexpr float FingerRadius = 1.4f;
	/** A glove that stays further behind its hand goes through. */
	constexpr double MostStop = 30.0;
	/** Hands that move this far in one frame were not moved by an arm. */
	constexpr double HandJump = 40.0;

	/** From the middle of the fist to the tip of the longest finger. */
	double GetFingerLength(EStratumHandPose Pose)
	{
		switch (Pose)
		{
		case EStratumHandPose::Point:
		case EStratumHandPose::Open:
			return 12.0;
		case EStratumHandPose::Rest:
			return 8.0;
		default:
			return 0.0;
		}
	}

	/** No hand closes around something this far away from it. */
	constexpr double GraspReach = 45.0;

	/** A thumb never pushes exactly forward. Whoever wants it can let everything close to that count as such, and the rest moves up. */
	FVector2D ShapeStick(const FVector2D& Raw)
	{
		const double Cone = FMath::Clamp(double(UStratumUserSettings::Get()->StraightAngle), 0.0, double(StratumDefaults::MaxStraightAngle));
		const double Pushed = FMath::Min(Raw.Size(), 1.0);
		const double Aside = FMath::RadiansToDegrees(FMath::Atan2(FMath::Abs(Raw.X), FMath::Abs(Raw.Y)));
		const double Angle = FMath::DegreesToRadians(FMath::Max(Aside - Cone, 0.0) * 90.0 / (90.0 - Cone));
		return Pushed * FVector2D(FMath::Sign(Raw.X) * FMath::Sin(Angle), FMath::Sign(Raw.Y) * FMath::Cos(Angle));
	}

	/** The direction something points in from above. If it points straight down, its top still points forward. */
	FVector GetFlatForward(const USceneComponent& Part)
	{
		const FVector Forward = Part.GetForwardVector();
		return (Forward - Part.GetUpVector() * Forward.Z).GetSafeNormal2D();
	}
}

AStratumVRCharacter::AStratumVRCharacter()
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));

	bUseControllerRotationYaw = false;
	GetCharacterMovement()->MaxWalkSpeed = 300.f;
	// Fast enough to shorten long bridges. More than this is hard on the stomach.
	SprintSpeed = 430.f;
	// Until somebody has seen it in a headset. Costs nothing that can be measured in views 418, 423 and 439 in stereo, right beside a lamp it was not measured.
	VisibleBody->bThrowsShadow = false;

	TrackingOrigin = CreateDefaultSubobject<USceneComponent>(TEXT("TrackingOrigin"));
	TrackingOrigin->SetupAttachment(GetCapsuleComponent());
	TrackingOrigin->SetRelativeLocation(FVector(0.f, 0.f, -GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()));

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(TrackingOrigin);
	Camera->SetRelativeLocation(FVector(0.f, 0.f, StandingEyeHeight));
	Camera->bLockToHmd = true;

	auto MakeHand = [this](const TCHAR* Side, TObjectPtr<UMotionControllerComponent>& Hand, TObjectPtr<UMotionControllerComponent>& Aim,
		UStratumHandComponent* Glove, TObjectPtr<UStratumInteractorComponent>& Interactor)
	{
		Hand = CreateDefaultSubobject<UMotionControllerComponent>(*FString::Printf(TEXT("%sHand"), Side));
		Hand->SetupAttachment(TrackingOrigin);
		Hand->SetTrackingMotionSource(Side);

		Aim = CreateDefaultSubobject<UMotionControllerComponent>(*FString::Printf(TEXT("%sAim"), Side));
		Aim->SetupAttachment(TrackingOrigin);
		Aim->SetTrackingMotionSource(*FString::Printf(TEXT("%sAim"), Side));
		Aim->bDisableLowLatencyUpdate = true;

		// At the hand, but turned to where the controller points
		Interactor = CreateDefaultSubobject<UStratumInteractorComponent>(*FString::Printf(TEXT("%sInteractor"), Side));
		Interactor->SetupAttachment(Hand);
		Interactor->Reach = 25.f;
		Interactor->Radius = 8.f;
		Interactor->FarReach = 160.f;
		Interactor->HandSide = Glove->bLeft ? -1.f : 1.f;
		Interactor->ThrowScale = 1.15f;

		Glove->SetupAttachment(Interactor);
	};
	MakeHand(TEXT("Left"), LeftHand, LeftAim, LeftGlove, LeftInteractor);
	MakeHand(TEXT("Right"), RightHand, RightAim, RightGlove, RightInteractor);

	// See UpdateTrackedBody
	VisibleBody->PrimaryComponentTick.bCanEverTick = true;
	VisibleBody->PrimaryComponentTick.bStartWithTickEnabled = true;
	// What a hand carries is where it belongs only after the physics.
	VisibleBody->PrimaryComponentTick.TickGroup = TG_PostPhysics;

	LampHolder = CreateDefaultSubobject<USceneComponent>(TEXT("LampHolder"));
	LampHolder->SetupAttachment(RightInteractor);
	const auto MakeLampPart = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* Part = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Part->SetupAttachment(LampHolder);
		Part->SetRelativeLocation(FVector(0.f, 0.f, -LampBelowHand));
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCastShadow(false);
		// It moves all the time, and would be drawn into the distance map of the scene again every frame.
		Part->bAffectDistanceFieldLighting = false;
		Part->SetVisibility(false);
		return Part;
	};
	LampModel = MakeLampPart(TEXT("LampModel"));
	LampGlass = MakeLampPart(TEXT("LampGlass"));
	Lamp->SetupAttachment(LampHolder);
	Lamp->SetRelativeLocation(FVector(LampGlassFront, 0.f, -LampBelowHand));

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
	IConsoleManager::Get().UnsetAllConsoleVariablesWithTag(HeadsetTag);
	Super::EndPlay(EndPlayReason);
}

void AStratumVRCharacter::BeginPlay()
{
	Super::BeginPlay();
	UStratumGraphics::Follow(this, &UStratumUserSettings::VRPicture);
	UStratumUserSettings::Get()->UseVolumes(&UStratumUserSettings::VRVolumes);

	LeftInteractor->FistTurn = RightInteractor->FistTurn = FRotator(GloveAngle, 0.0, 0.0).Quaternion();

	// The body comes last. The controllers and the movement tick in any order with this pawn, and arms that were posed before them trail behind the hands.
	VisibleBody->HangForearms(LeftGlove, RightGlove);
	VisibleBody->OnLateTick.BindUObject(this, &AStratumVRCharacter::UpdateTrackedBody);
	VisibleBody->AddTickPrerequisiteActor(this);
	VisibleBody->AddTickPrerequisiteComponent(LeftHand);
	VisibleBody->AddTickPrerequisiteComponent(RightHand);
	VisibleBody->AddTickPrerequisiteComponent(GetCharacterMovement());

	// Set here and not in the config, because the engine would use it on a flat screen as well.
	const TPair<const TCHAR*, int32> Variables[] = {
		// These two are chosen for the screen in the menu, but here the headset sets the pace.
		{ TEXT("r.VSync"), 0 },
		{ TEXT("t.MaxFPS"), 0 },
		{ TEXT("r.VRS.Enable"), FoveationLevel > 0 ? 1 : 0 },
		{ TEXT("r.VRS.ContrastAdaptiveShading"), 0 },
		{ TEXT("xr.VRS.FoveationLevel"), FoveationLevel },
	};
	for (const TPair<const TCHAR*, int32>& Setting : Variables)
	{
		if (IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Setting.Key))
		{
			Variable->Set(Setting.Value, ECVF_SetByCode, HeadsetTag);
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

	// Nobody sees the keyboard with a headset on, so a stray key must not change the window. Full screen (F11) and the engine's screenshot (F9) in the same frame even crash the engine.
	if (IsRunningGame())
	{
		UInputSettings* Keys = GetMutableDefault<UInputSettings>();
		Keys->bF11TogglesFullscreen = false;
		Keys->bAltEnterTogglesFullscreen = false;
	}
	const APlayerController* Owning = GetController<APlayerController>();
	if (Owning && Owning->PlayerInput)
	{
		Owning->PlayerInput->DebugExecBindings.Empty();
	}

	// The VR mapping context is a default context in the project settings, so it is already active.
	Input.BindAction(Set.Move, ETriggerEvent::Triggered, this, &AStratumVRCharacter::Move);
	Input.BindAction(Set.Move, ETriggerEvent::Completed, this, &AStratumVRCharacter::StopMove);
	Input.BindAction(Set.Turn, ETriggerEvent::Triggered, this, &AStratumVRCharacter::Turn);
	Input.BindAction(Set.Turn, ETriggerEvent::Completed, this, &AStratumVRCharacter::StopTurn);
	Input.BindAction(Set.Push, ETriggerEvent::Triggered, this, &AStratumVRCharacter::PushRight);
	Input.BindAction(Set.Push, ETriggerEvent::Completed, this, &AStratumVRCharacter::StopPushRight);
	Input.BindAction(Set.InteractLeft, ETriggerEvent::Started, this, &AStratumVRCharacter::BeginInteractLeft);
	Input.BindAction(Set.InteractLeft, ETriggerEvent::Completed, this, &AStratumVRCharacter::EndInteractLeft);
	Input.BindAction(Set.InteractRight, ETriggerEvent::Started, this, &AStratumVRCharacter::BeginInteractRight);
	Input.BindAction(Set.InteractRight, ETriggerEvent::Completed, this, &AStratumVRCharacter::EndInteractRight);
}

void AStratumVRCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UpdateHeight();
	UpdatePointers();
	UpdateLamp();
	UpdateClimb(DeltaSeconds);
	UpdateReach();
	FollowHead();
	UpdateHeadFade(DeltaSeconds);
	if (IsMoveInputIgnored())
	{
		// The menu is open. It can change how the sticks work, and the body may never hear that they were released.
		// So a turn ends here, and below the aim of a teleport.
		StopTurn();
		bWalking = false;
	}
	if (IsMoveInputIgnored() || IsRecovering())
	{
		bLeftPressed = false;
		bRightPressed = false;
		GetHold(true).ReachedAt = GetHold(false).ReachedAt = -1.0;
		GetHold(true).IdleSince = GetHold(false).IdleSince = -1.0;
	}
	if (bAimingTeleport && (IsMoveInputIgnored() || !GetCharacterMovement()->IsMovingOnGround()))
	{
		// From the air the arc would reach further than a jump.
		bAimingTeleport = false;
		HideTeleportAim();
	}
	UpdateTriggerAim();
	if (bAimingTeleport)
	{
		UpdateTeleportAim();
	}
	UpdateVignette(DeltaSeconds);
	UpdateGloves(DeltaSeconds);
	// UpdateTrackedBody comes later, see BeginPlay
}

USceneComponent* AStratumVRCharacter::GetPointer(bool bLeft) const
{
	return GetInteractor(bLeft);
}

void AStratumVRCharacter::UpdateHeight()
{
	FVector Origin = TrackingOrigin->GetRelativeLocation();
	const double Height = UStratumUserSettings::Get()->HeightOffset - GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
	if (!FMath::IsNearlyEqual(Origin.Z, Height, 0.01))
	{
		Origin.Z = Height;
		TrackingOrigin->SetRelativeLocation(Origin);
	}
}

void AStratumVRCharacter::UpdatePointers()
{
	for (const bool bLeft : { true, false })
	{
		const UMotionControllerComponent* Hand = GetHand(bLeft);
		const UMotionControllerComponent* Aim = bLeft ? LeftAim : RightAim;
		FQuat Turn = FQuat::Identity;
		if (Hand->IsTracked())
		{
			// Always the same for one controller, so it doesn't matter that both were asked at the beginning of the frame.
			Turn = Aim->IsTracked() ? Hand->GetRelativeRotation().Quaternion().Inverse() * Aim->GetRelativeRotation().Quaternion() : FRotator(UsualAim, 0.0, 0.0).Quaternion();
		}
		GetPointer(bLeft)->SetRelativeRotation(Turn);
	}
}

void AStratumVRCharacter::UpdateLamp()
{
	const bool bShow = HasLamp();
	if (bShow && !LampModel->GetStaticMesh())
	{
		for (TActorIterator<AStratumLampPickup> It(GetWorld()); It; ++It)
		{
			LampModel->SetStaticMesh(It->GetMesh()->GetStaticMesh());
			LampGlass->SetStaticMesh(It->GetGlass()->GetStaticMesh());
			break;
		}
	}
	if (LampModel->GetVisibleFlag() != bShow)
	{
		LampModel->SetVisibility(bShow);
		LampGlass->SetVisibility(bShow);
	}
	LampGlass->SetCustomPrimitiveDataFloat(LampLightIndex, IsLampOn() ? 1.f : 0.02f);
}

bool AStratumVRCharacter::CanGrab(bool bLeft) const
{
	const UStratumInteractorComponent* Interactor = GetInteractor(bLeft);
	return Interactor->IsFocusNear() && CastChecked<IStratumInteractable>(Interactor->GetFocusedActor())->IsForWholeHand();
}

void AStratumVRCharacter::HangLamp(float DeltaSeconds)
{
	const UStratumUserSettings* Settings = UStratumUserSettings::Get();
	FHold& Hold = GetHold(Settings->bLampInLeftHand);
	const bool bMakeRoom = Hold.bGrips || Hold.RoomFor > 0.f;
	Hold.Room = FMath::FInterpConstantTo(Hold.Room, bMakeRoom ? 1.f : 0.f, DeltaSeconds, 1.f / HoldTime);
	USceneComponent* Hand = GetPointer(Settings->bLampInLeftHand);
	USceneComponent* Parent = Hold.bAway ? GetCapsuleComponent() : Hand;
	if (LampHolder->GetAttachParent() != Parent)
	{
		LampHolder->AttachToComponent(Parent, FAttachmentTransformRules::KeepRelativeTransform);
	}
	const FRotator Tilt(Settings->LampAngle, 0.0, 0.0);
	Hold.LampBack = FMath::FInterpConstantTo(Hold.LampBack, Hold.bGrips && Hold.bToMe ? 1.f : 0.f, DeltaSeconds, 1.f / HoldTime);
	if (!Hold.bAway && Hold.Room <= 0.f)
	{
		if (!LampHolder->GetRelativeLocation().IsZero() || !LampHolder->GetRelativeRotation().Equals(Tilt, 0.01))
		{
			LampHolder->SetRelativeLocationAndRotation(FVector::ZeroVector, Tilt);
		}
		return;
	}

	// It still shines to where the controller points.
	const FVector Wrist = GetGlove(Settings->bLampInLeftHand)->GetComponentTransform().TransformPosition(UStratumHandComponent::GetWrist(Settings->bLampInLeftHand));
	const FVector Strap = Wrist - Hold.Forearm * (LampUpArm * FMath::SmoothStep(0.f, 1.f, Hold.LampBack)) - FVector(0.0, 0.0, LampStrap);
	LampHolder->SetWorldLocationAndRotation(FMath::Lerp(Hand->GetComponentLocation() + Hold.Stop, Strap, double(FMath::SmoothStep(0.f, 1.f, Hold.Room))),
		Hand->GetComponentQuat() * Tilt.Quaternion());
}

bool AStratumVRCharacter::IsLampIn(bool bLeft) const
{
	return LampModel->GetVisibleFlag() && UStratumUserSettings::Get()->bLampInLeftHand == bLeft;
}

void AStratumVRCharacter::SetLampHand(bool bLeft)
{
	UStratumUserSettings* Settings = UStratumUserSettings::Get();
	if (Settings->bLampInLeftHand == bLeft)
	{
		return;
	}
	Settings->bLampInLeftHand = bLeft;
	// A test must not change what the player chose.
	if (!FParse::Param(FCommandLine::Get(), TEXT("StratumNoSave")))
	{
		Settings->SaveSettings();
	}
}

void AStratumVRCharacter::TakeLamp(const USceneComponent* Source)
{
	SetLampHand(Source == LeftInteractor);
	Super::TakeLamp(Source);
}

bool AStratumVRCharacter::PassLamp(bool bToLeft)
{
	if (!HasLamp() || UStratumUserSettings::Get()->bLampInLeftHand == bToLeft
		|| FMath::Min(FVector::Dist(GetHand(true)->GetComponentLocation(), GetHand(false)->GetComponentLocation()),
			FVector::Dist(GetHand(bToLeft)->GetComponentLocation(), LampModel->GetComponentLocation())) > PassDistance)
	{
		return false;
	}
	SetLampHand(bToLeft);
	Stratum::PlaySound(this, TEXT("Cloth"), GetHand(bToLeft)->GetComponentLocation(), 0.5f, 1.f, 1500.f, 2);
	return true;
}

bool AStratumVRCharacter::IsHandThere(bool bLeft) const
{
	// Without tracking it lies at the origin on the floor. If the tracking is lost later, it stays where it was.
	return !GetHand(bLeft)->GetRelativeLocation().IsNearlyZero();
}

EStratumHandPose AStratumVRCharacter::GetHandPose(bool bLeft) const
{
	if (const FHold& Hold = GetHold(bLeft); Hold.bGrips)
	{
		return Hold.Grip.bThick ? EStratumHandPose::Ball : Hold.bToMe ? EStratumHandPose::Knob : EStratumHandPose::Grip;
	}
	const bool bLamp = IsLampIn(bLeft);
	if (bLamp && GetHold(bLeft).RoomFor <= 0.f)
	{
		return EStratumHandPose::Lamp;
	}
	if (bAimingTeleport && bLeft == bAimsLeft)
	{
		return EStratumHandPose::Point;
	}
	if (bLeft ? bLeftPressed : bRightPressed)
	{
		return EStratumHandPose::Grip;
	}
	const AActor* Focused = GetInteractor(bLeft)->GetFocusedActor();
	if (bLamp || (Focused && CastChecked<IStratumInteractable>(Focused)->IsForWholeHand()))
	{
		return EStratumHandPose::Open;
	}
	// The menu is operated by pointing as well.
	if (Focused || (IsMoveInputIgnored() && !IsRecovering()))
	{
		return EStratumHandPose::Point;
	}
	const FVector Hand = GetHand(bLeft)->GetComponentLocation();
	return AStratumLadder::Find(GetWorld(), [&Hand](const AStratumLadder& Candidate) { return Candidate.CanGrip(Hand); })
		? EStratumHandPose::Open : EStratumHandPose::Rest;
}

void AStratumVRCharacter::UpdateGloves(float DeltaSeconds)
{
	for (const bool bLeft : { true, false })
	{
		UStratumHandComponent* Glove = GetGlove(bLeft);
		if (!Glove->SetShown(IsHandThere(bLeft)))
		{
			continue;
		}
		constexpr float RoomStays = 0.3f;
		FHold& Hold = GetHold(bLeft);
		Hold.RoomFor = CanGrab(bLeft) ? RoomStays : FMath::Max(Hold.RoomFor - DeltaSeconds, 0.f);
		const EStratumHandPose HandPose = GetHandPose(bLeft);
		Glove->UpdatePose(HandPose, DeltaSeconds);

		// The lamp is tilted by a setting, and the fist goes with its handle.
		const double Wanted = HandPose == EStratumHandPose::Lamp ? LampGloveAngle + UStratumUserSettings::Get()->LampAngle : GloveAngle;
		if (!FMath::IsNearlyEqual(Hold.Angle, Wanted, 0.01))
		{
			Hold.Angle = FMath::FInterpTo(Hold.Angle, Wanted, static_cast<double>(DeltaSeconds), 18.0);
			if (!Hold.bAway)
			{
				Glove->SetRelativeRotation(FRotator(Hold.Angle, 0.0, 0.0));
			}
		}
	}
}

bool AStratumVRCharacter::FindGrip(bool bLeft, FHold& Hold) const
{
	if (!Hold.On.IsValid() || Hold.bLost || !IsHandThere(bLeft))
	{
		return false;
	}
	const FVector Hand = GetHand(bLeft)->GetComponentLocation();
	if (IsHolding(bLeft))
	{
		Ladder->GetGrip(Hand, Hold.Grip);
	}
	else if (!GetInteractor(bLeft)->GetGrip(Hold.Grip))
	{
		return false;
	}
	Hold.bLost = FVector::DistSquared(Hand, Hold.Grip.Location) > FMath::Square(Hold.bGrips ? double(HoldReach) : GraspReach);
	return !Hold.bLost;
}

FQuat AStratumVRCharacter::GetHoldRotation(FHold& Hold, const FQuat& Free, bool bLeft, float DeltaSeconds) const
{
	const FVector& Axis = Hold.Grip.Axis;
	const auto GetTurned = [&Hold, &Axis, &Free](float Side)
	{
		const FVector Thumb = Axis * Side;
		const FQuat Least = FQuat::FindBetweenNormals(Free.GetAxisZ(), Thumb) * Free;
		if (!Hold.bToMe)
		{
			return Least;
		}
		/** A knob can lie in the fist a bit askew. That spares the wrist. */
		constexpr double Lean = UE_DOUBLE_PI / 12.0;
		/** The fist still follows the hand that turns around the knob, as far as a wrist can. */
		constexpr double MostTurn = UE_DOUBLE_PI / 9.0;
		const FQuat Straight(FRotationMatrix::MakeFromZX(Thumb, Hold.Reach));
		// Two opposite sides are undecided. As a sine there is no jump between them.
		const double Turn = FVector::DotProduct(Least.GetAxisX(), Straight.GetAxisY()) * FMath::Clamp(1.0 + FVector::DotProduct(Free.GetAxisZ(), Thumb), 0.0, 1.0);
		return FQuat(Thumb, MostTurn * Turn) * FQuat(Straight.GetAxisY(), Lean) * Straight;
	};
	const float SideBefore = Hold.ThumbSide;
	const bool bToMeBefore = Hold.bToMe;
	const FQuat Before = SideBefore != 0.f ? Hold.Slip * GetTurned(SideBefore) : FQuat::Identity;

	const FVector Shoulder = Camera->GetComponentLocation() + FRotator(0.0, Camera->GetComponentRotation().Yaw, 0.0).RotateVector(FVector(-10.0, bLeft ? -15.0 : 15.0, -20.0));
	const FVector Arm = Hold.Grip.Location - Shoulder;
	const double Away = FVector::DotProduct(Axis, Arm.GetSafeNormal());
	// Not a cord from above
	Hold.bToMe = FMath::Abs(Axis.Z) < 0.5 && FMath::Abs(Away) > (bToMeBefore ? 0.35 : 0.55);
	if (Hold.bToMe != bToMeBefore)
	{
		Hold.ThumbSide = 0.f;
	}

	/** Straight across the fist both sides are equally far. */
	constexpr double Undecided = 0.35;
	const double Thumb = FVector::DotProduct(Free.GetAxisZ(), Axis);
	if (Hold.bToMe)
	{
		// The thumb is on the side of the player, and the forearm comes from the shoulder, but with the elbow further out and down.
		constexpr double ElbowOut = 18.0;
		constexpr float ReachRate = 8.f;
		const float Side = Away > 0.0 ? -1.f : 1.f;
		const FVector Outward = FVector::CrossProduct(FVector::UpVector, Axis * -Side) * (bLeft ? -ElbowOut : ElbowOut);
		const FVector Reach = FVector::VectorPlaneProject(Arm - Outward + FVector(0.0, 0.0, ElbowOut), Axis);
		Hold.Reach = Hold.ThumbSide == 0.f ? Reach : FMath::VInterpTo(Hold.Reach, Reach, DeltaSeconds, ReachRate);
		Hold.ThumbSide = Side;
	}
	else if (Hold.ThumbSide == 0.f)
	{
		// Then the palm goes down, as everybody reaches for a rung.
		const auto GetPalm = [bLeft, &GetTurned](float Side) { return GetTurned(Side).RotateVector(FVector(0.0, bLeft ? 1.0 : -1.0, 0.0)).Z; };
		Hold.ThumbSide = FMath::Abs(Thumb) > Undecided ? FMath::Sign(Thumb) : GetPalm(1.f) <= GetPalm(-1.f) ? 1.f : -1.f;
	}
	else if (Thumb * Hold.ThumbSide < -Undecided)
	{
		// Around a wheel the hand has to let go at some point and take hold the other way.
		Hold.ThumbSide = -Hold.ThumbSide;
	}
	const FQuat Turned = GetTurned(Hold.ThumbSide);
	if (SideBefore != 0.f && (Hold.ThumbSide != SideBefore || Hold.bToMe != bToMeBefore))
	{
		Hold.Slip = Before * Turned.Inverse();
	}
	constexpr float SlipRate = 18.f;
	Hold.Slip = FQuat::Slerp(FQuat::Identity, Hold.Slip, FMath::Exp(-SlipRate * DeltaSeconds));
	return Hold.Slip * Turned;
}

bool AStratumVRCharacter::SweepHand(const FVector& From, const FVector& To, float Radius, FHitResult& Hit) const
{
	// The real surface: many things are a plain box for the body.
	FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumHand), true, this);
	constexpr int32 MostSkipped = 8;
	for (int32 Try = 0; Try < MostSkipped; ++Try)
	{
		if (!GetWorld()->SweepSingleByChannel(Hit, From, To, FQuat::Identity, HandChannel, FCollisionShape::MakeSphere(Radius), Params))
		{
			return false;
		}
		const UPrimitiveComponent* Found = Hit.GetComponent();
		if (!Found)
		{
			return false;
		}
		// Not at what nobody sees, and not at what a hand operates or holds on to.
		const AActor* Actor = Hit.GetActor();
		if (Found->IsA<UStaticMeshComponent>() && Found->IsVisible() && !Cast<IStratumInteractable>(Actor) && !Cast<AStratumLadder>(Actor))
		{
			return true;
		}
		Params.AddIgnoredComponent(Found);
	}
	return false;
}

FVector AStratumVRCharacter::SlideHand(const FVector& From, const FVector& To) const
{
	constexpr double Skin = 0.1;
	FVector At = From;
	FVector Way = To - From;
	for (int32 Try = 0; Try < 4 && !Way.IsNearlyZero(0.01); ++Try)
	{
		FHitResult Hit;
		if (!SweepHand(At, At + Way, PalmRadius, Hit))
		{
			return At + Way;
		}
		At = Hit.bStartPenetrating ? At + Hit.Normal * (Hit.PenetrationDepth + Skin) : Hit.Location + Hit.Normal * Skin;
		Way = FVector::VectorPlaneProject(To - At, Hit.Normal);
	}
	return At;
}

void AStratumVRCharacter::KeepOut(bool bLeft, FHold& Hold, const FTransform& Free, float DeltaSeconds)
{
	constexpr float GlideTime = 0.05f;
	const FVector Wanted = Free.GetLocation();
	const UPrimitiveComponent* Base = Cast<UPrimitiveComponent>(GetMovementBaseObject());
	const bool bRides = Base && Base->Mobility == EComponentMobility::Movable;
	const FVector From = bRides && Hold.LastOn == Base ? Base->GetComponentTransform().TransformPosition(Hold.LastThere) : Hold.Last;
	const bool bCan = !Hold.bGrips && !IsHolding(bLeft) && IsHandThere(bLeft) && !IsRecovering() && !IsMoveInputIgnored();

	FVector At = Wanted;
	if (!bCan || !Hold.bHasLast || FVector::DistSquared(From, Wanted) > FMath::Square(HandJump))
	{
		Hold.bThrough = bCan;
	}
	if (Hold.bThrough)
	{
		// Any small movement will do to find out what is there.
		FHitResult Hit;
		Hold.bThrough = SweepHand(Wanted, Wanted + Free.GetUnitAxis(EAxis::X), PalmRadius, Hit);
	}
	else if (bCan)
	{
		At = SlideHand(From, Wanted);
		if (const double Long = GetFingerLength(GetHandPose(bLeft)); Long > 0.0)
		{
			const FVector Tip = At + Free.GetUnitAxis(EAxis::X) * Long;
			FHitResult Hit;
			if (SweepHand(At, Tip, FingerRadius, Hit) && !Hit.bStartPenetrating)
			{
				At += Hit.Normal * FMath::Max(FVector::DotProduct(Hit.Location - Tip, Hit.Normal), 0.0);
			}
		}
		if (FVector::DistSquared(At, Wanted) > FMath::Square(MostStop))
		{
			Hold.bThrough = true;
			At = Wanted;
		}
	}
	Hold.bHasLast = bCan;
	Hold.Last = At;
	Hold.LastOn = bRides ? Base : nullptr;
	Hold.LastThere = bRides ? Base->GetComponentTransform().InverseTransformPosition(At) : At;

	// It stops at once, but glides back into the hand.
	const FVector Stop = At - Wanted;
	const bool bWasFree = Hold.Stop.IsZero();
	Hold.Stop = Stop.SizeSquared() >= Hold.Stop.SizeSquared() ? Stop : FMath::VInterpTo(Hold.Stop, Stop, DeltaSeconds, 1.f / GlideTime);
	if (Hold.Stop.IsNearlyZero(0.1))
	{
		Hold.Stop = FVector::ZeroVector;
	}
	else if (bWasFree)
	{
		Feel(GetInteractor(bLeft), 0.12f, 0.02f);
	}
}

void AStratumVRCharacter::UpdateHolds(float DeltaSeconds)
{
	for (const bool bLeft : { true, false })
	{
		FHold& Hold = GetHold(bLeft);
		UStratumHandComponent* Glove = GetGlove(bLeft);
		USceneComponent* Pointer = GetPointer(bLeft);

		AActor* On = IsHolding(bLeft) ? static_cast<AActor*>(Ladder.Get()) : GetInteractor(bLeft)->GetHeldActor();
		if (Hold.On != On)
		{
			// The glove comes after what it holds has moved.
			if (AActor* Last = Hold.On.Get(); Last && GetHold(!bLeft).On != Last)
			{
				VisibleBody->RemoveTickPrerequisiteActor(Last);
			}
			if (On)
			{
				VisibleBody->AddTickPrerequisiteActor(On);
			}
			Hold.On = On;
			Hold.bLost = false;
			Hold.Grip = FStratumGrip();
			Hold.ThumbSide = 0.f;
			Hold.bToMe = false;
			Hold.Slip = FQuat::Identity;
		}

		FTransform Free = FTransform(FRotator(Hold.Angle, 0.0, 0.0)) * FTransform(Pointer->GetComponentQuat(), Pointer->GetComponentLocation());
		const bool bGrips = FindGrip(bLeft, Hold);
		KeepOut(bLeft, Hold, Free, DeltaSeconds);
		Free.AddToTranslation(Hold.Stop);
		if (bGrips != Hold.bGrips)
		{
			Hold.bGrips = bGrips;
			Hold.Time = 0.f;
			Hold.From = FTransform(Glove->GetComponentQuat(), Glove->GetComponentLocation()).GetRelativeTransform(Free);
			if (!Hold.bAway)
			{
				// Right before a picture is drawn everything on a controller is moved to where that is by then. What is held must not.
				Hold.bAway = true;
				Glove->AttachToComponent(GetCapsuleComponent(), FAttachmentTransformRules::KeepWorldTransform);
			}
		}
		if (!Hold.bAway && !Hold.Stop.IsZero())
		{
			Hold.bAway = true;
			Hold.Time = HoldTime;
			Glove->AttachToComponent(GetCapsuleComponent(), FAttachmentTransformRules::KeepWorldTransform);
		}
		if (!Hold.bAway)
		{
			continue;
		}
		Hold.Time += DeltaSeconds;
		if (!bGrips && Hold.Time >= HoldTime && Hold.Stop.IsZero())
		{
			Hold.bAway = false;
			Glove->AttachToComponent(Pointer, FAttachmentTransformRules::KeepRelativeTransform);
			Glove->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator(Hold.Angle, 0.0, 0.0));
			continue;
		}
		FTransform Goal = Free;
		if (bGrips && Hold.Grip.Rotation)
		{
			Goal = FTransform(*Hold.Grip.Rotation, Hold.Grip.Location);
		}
		else if (bGrips)
		{
			Goal = FTransform(GetHoldRotation(Hold, Free.GetRotation(), bLeft, DeltaSeconds), Hold.Grip.Location);
			if (Hold.bToMe)
			{
				Goal.AddToTranslation(-Goal.GetRotation().RotateVector(KnobInFist * FVector(1.0, bLeft ? -1.0 : 1.0, 1.0)));
			}
		}
		FTransform Shown;
		Shown.Blend(Hold.From * Free, Goal, FMath::SmoothStep(0.f, HoldTime, Hold.Time));
		Glove->SetWorldLocationAndRotation(Shown.GetLocation(), Shown.GetRotation());
	}
}

void AStratumVRCharacter::UpdateTrackedBody(float DeltaSeconds)
{
	UpdateHolds(DeltaSeconds);
	HangLamp(DeltaSeconds);

	// For tests, without changing the settings of the player.
	static const bool bForced = FParse::Param(FCommandLine::Get(), TEXT("StratumBodyInVR"));
	const bool bShow = bForced || UStratumUserSettings::Get()->bBodyInVR;

	FStratumBodyState State;
	State.bTracked = true;
	if (bShow || VisibleBody->HasShadow())
	{
		State.Eyes = Camera->GetComponentLocation();
		State.View = Camera->GetComponentRotation();
		State.Velocity = RoomVelocity;

		FVector Facing = GetFlatForward(*Camera);
		const FQuat HeadYaw = Facing.ToOrientationQuat();
		FVector Reach = FVector::ZeroVector;
		for (const bool bLeft : { true, false })
		{
			FTransform& Target = State.Hands[bLeft ? 0 : 1];
			Target = GetGlove(bLeft)->GetComponentTransform();
			if (!IsHandThere(bLeft))
			{
				// The arm just hangs down.
				Target.SetLocation(State.Eyes + HeadYaw.RotateVector(FVector(0.0, bLeft ? -28.0 : 28.0, -85.0)));
				Target.SetRotation(HeadYaw * FRotator(-75.0, 0.0, 0.0).Quaternion());
			}
			Reach += (Target.GetLocation() - State.Eyes) * 0.5;
		}
		if (Reach.Size2D() > 15.0 && FVector::DotProduct(Reach.GetSafeNormal2D(), Facing) > 0.2)
		{
			Facing += Reach.GetSafeNormal2D() * 0.5;
		}
		State.Yaw = Facing.Rotation().Yaw;
	}

	if (!UpdateBody(bShow, State, DeltaSeconds))
	{
		// Without a body the cuffs still point to where the elbows probably are: beside the ribs.
		const FVector Eyes = Camera->GetComponentLocation();
		const FQuat HeadYaw = FRotator(0.0, Camera->GetComponentRotation().Yaw, 0.0).Quaternion();
		for (const bool bLeft : { true, false })
		{
			UStratumHandComponent* Glove = GetGlove(bLeft);
			const FTransform& Hand = Glove->GetComponentTransform();
			const FVector Elbow = Eyes + HeadYaw.RotateVector(FVector(-10.0, bLeft ? -26.0 : 26.0, -48.0));
			const FVector Wrist = Hand.TransformPositionNoScale(UStratumHandComponent::GetWrist(bLeft));
			Glove->SetForearm((Wrist - Elbow).GetSafeNormal() + Hand.GetUnitAxis(EAxis::X) * 0.6);
			GetHold(bLeft).Forearm = (Wrist - Elbow).GetSafeNormal();
		}
		return;
	}
	for (const bool bLeft : { true, false })
	{
		GetHold(bLeft).Forearm = VisibleBody->GetForearm(bLeft ? 0 : 1);
	}
}

void AStratumVRCharacter::FollowHead()
{
	RoomVelocity = FVector::ZeroVector;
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
	RoomVelocity = ((GetActorLocation() - Body) / FMath::Max(GetWorld()->GetDeltaSeconds(), 0.001f)).GetClampedToMaxSize(300.0);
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
	if (bStepping)
	{
		// So does the step onto a ledge.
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
	FVector2D Axis = Value.Get<FVector2D>();
	bStickPushed = Axis.Size() >= StickRelease;
	bStickSpent &= bStickPushed;
	if (bStickSpent || IsMoveInputIgnored())
	{
		bWalking = false;
		// While the menu opens, a teleport must not be aimed.
		return;
	}
	if (IsClimbing())
	{
		bWalking = false;
		// Only hands move the body on a ladder. But at the top, forward is the way on.
		bStickSpent = Axis.Y > TeleportPush && StepOntoLedge();
		return;
	}

	if (UStratumUserSettings::Get()->bTeleportMovement)
	{
		if (!bAimingTeleport && Axis.Y > TeleportPush && GetCharacterMovement()->IsMovingOnGround())
		{
			StartTeleportAim(true, false);
		}
		else if (bAimingTeleport && Axis.Size() < StickRelease)
		{
			StopMove();
		}
		return;
	}

	Axis = ShapeStick(Axis);
	if (Axis.IsZero())
	{
		bWalking = false;
		return;
	}
	WalkYaw = GetWalkYaw();
	bWalking = true;
	const FRotator Way(0.f, WalkYaw, 0.f);
	AddMovementInput(Way.RotateVector(FVector::ForwardVector), Axis.Y);
	AddMovementInput(Way.RotateVector(FVector::RightVector), Axis.X);
}

float AStratumVRCharacter::GetWalkYaw() const
{
	switch (UStratumUserSettings::Get()->WalkDirection)
	{
	case EStratumWalkDirection::Hand:
		return GetFlatForward(*GetPointer(true)).Rotation().Yaw;
	case EStratumWalkDirection::Kept:
		if (bWalking)
		{
			return WalkYaw;
		}
		break;
	default:
		break;
	}
	return Camera->GetComponentRotation().Yaw;
}

void AStratumVRCharacter::StopMove()
{
	bStickPushed = false;
	bStickSpent = false;
	bWalking = false;
	if (!bTriggerAims)
	{
		FinishTeleport();
	}
}

bool AStratumVRCharacter::IsTriggerDown(bool bLeft) const
{
	// The grip button uses things too, but who closes a fist wants to take something.
	static const FKey Touch[] = { FKey(TEXT("OculusTouch_Left_Trigger_Click")), FKey(TEXT("OculusTouch_Right_Trigger_Click")) };
	static const FKey Index[] = { FKey(TEXT("ValveIndex_Left_Trigger_Click")), FKey(TEXT("ValveIndex_Right_Trigger_Click")) };
	const APlayerController* PC = GetController<APlayerController>();
	const int32 Side = bLeft ? 0 : 1;
	return PC && (PC->IsInputKeyDown(Touch[Side]) || PC->IsInputKeyDown(Index[Side]));
}

void AStratumVRCharacter::UpdateTriggerAim()
{
	if (bAimingTeleport || !UStratumUserSettings::Get()->bTeleportMovement || IsClimbing() || bStepping || !GetCharacterMovement()->IsMovingOnGround())
	{
		return;
	}
	for (const bool bLeft : { true, false })
	{
		const double Since = GetHold(bLeft).IdleSince;
		if (Since >= 0.0 && GetWorld()->GetTimeSeconds() - Since >= TriggerAimTime && IsTriggerDown(bLeft))
		{
			StartTeleportAim(bLeft, true);
			return;
		}
	}
}

void AStratumVRCharacter::StartTeleportAim(bool bLeft, bool bTrigger)
{
	bAimingTeleport = true;
	bTeleportValid = false;
	bAimsLeft = bLeft;
	bTriggerAims = bTrigger;
}

void AStratumVRCharacter::FinishTeleport()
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
		const FVector Start = GetActorLocation();
		Fade(1.f, 0.f, 0.2f);
		if (!TeleportTo(TeleportTarget, GetActorRotation()))
		{
			UE_LOG(LogStratum, Warning, TEXT("No room for a teleport to %s, although it was shown as possible"), *TeleportTarget.ToCompactString());
		}
		Stratum::Track(this, TEXT("Teleport"), FString::Printf(TEXT("%.1f"), FVector::Dist(Start, GetActorLocation()) / 100.0));
	}
}

void AStratumVRCharacter::UpdateTeleportAim()
{
	const USceneComponent* Pointer = GetPointer(bAimsLeft);
	FPredictProjectilePathParams Params(4.f, Pointer->GetComponentLocation(), Pointer->GetForwardVector() * TeleportThrowSpeed, 3.f, ECC_Pawn, this);
	Params.SimFrequency = 15.f;
	FPredictProjectilePathResult Path;
	const bool bHit = UGameplayStatics::PredictProjectilePath(this, Params, Path);

	// A hand can reach through a wall, but teleporting from there must not work.
	bTeleportValid = !bHeadBlocked && !IsLineBlocked(Camera->GetComponentLocation(), GetHand(bAimsLeft)->GetComponentLocation())
		&& ((bHit && AimAtFloor(Path.HitResult)) || AimAtLadder(Path)) && SettleBody(TeleportTarget);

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
	TeleportMarker->SetWorldLocation(TeleportTarget - FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.f));
	TeleportMarker->SetVisibility(bTeleportValid);
}

bool AStratumVRCharacter::SettleBody(FVector& Target) const
{
	// The checks of the aim leave out what is below step height, but there the body can stand only on top of it.
	const float Step = GetCharacterMovement()->MaxStepHeight;
	const FCollisionShape Body = FCollisionShape::MakeCapsule(GetCapsuleComponent()->GetScaledCapsuleRadius(), GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumTeleportSettle), false, this);
	for (const float Raise : { Step, Step * 0.5f })		// less where the ceiling is low
	{
		FHitResult Hit;
		if (!GetWorld()->SweepSingleByChannel(Hit, Target + FVector(0.0, 0.0, Raise), Target, FQuat::Identity, ECC_Pawn, Body, Params))
		{
			return true;
		}
		if (!Hit.bStartPenetrating)
		{
			Target.Z = Hit.Location.Z + 1.0;
			return true;
		}
	}
	return !GetWorld()->OverlapBlockingTestByChannel(Target, FQuat::Identity, ECC_Pawn, Body, Params);
}

bool AStratumVRCharacter::AimAtFloor(const FHitResult& Hit)
{
	if (Hit.ImpactNormal.Z < GetCharacterMovement()->GetWalkableFloorZ())
	{
		return false;
	}

	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float Radius = GetCapsuleComponent()->GetScaledCapsuleRadius();
	// The lower part may touch a slope, so only test above step height.
	const float Step = GetCharacterMovement()->MaxStepHeight;
	const FCollisionShape Body = FCollisionShape::MakeCapsule(Radius, HalfHeight - Step * 0.5f);
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(StratumTeleport), false, this);
	const FVector Target = Hit.ImpactPoint + FVector(0.f, 0.f, HalfHeight + 3.f);
	if (GetWorld()->OverlapBlockingTestByChannel(Target + FVector(0.f, 0.f, Step * 0.5f), FQuat::Identity, ECC_Pawn, Body, Query)
		|| !CanReach(Hit.ImpactPoint))
	{
		return false;
	}
	TeleportTarget = Target;
	return true;
}

bool AStratumVRCharacter::AimAtLadder(const FPredictProjectilePathResult& Path)
{
	const AStratumLadder* Target = nullptr;
	for (int32 Index = 1; Index < Path.PathData.Num() && !Target; ++Index)
	{
		const FVector Start = Path.PathData[Index - 1].Location;
		const FVector End = Path.PathData[Index].Location;
		Target = AStratumLadder::Find(GetWorld(), [&Start, &End](const AStratumLadder& Candidate) { return Candidate.IsCrossedBy(Start, End); });
	}
	if (!Target)
	{
		return false;
	}

	// The player has to be able to get to the near end, the ladder does the rest.
	const bool bUp = Target->ToLocal(GetActorLocation()).Z < Target->Height * 0.5f;
	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	FVector Foot;
	FVector Ledge;
	if (!Target->FindStandingPlace(false, *this, Foot, bUp ? StratumLimits::JumpHeight : StratumLimits::SafeDrop)
		|| !Target->FindStandingPlace(true, *this, Ledge)
		|| !CanReach((bUp ? Foot : Ledge) - FVector(0.0, 0.0, HalfHeight + 3.0)))
	{
		return false;
	}
	TeleportTarget = bUp ? Ledge : Foot;
	return true;
}

bool AStratumVRCharacter::CanReach(const FVector& Floor) const
{
	const FVector From(GetActorLocation().X, GetActorLocation().Y, GetFeetZ());
	const double Rise = Floor.Z - From.Z;
	if (Rise <= StratumLimits::JumpHeight + ReachTolerance && Rise >= -StratumLimits::SafeDrop - ReachTolerance
		&& FVector::Dist2D(From, Floor) <= StratumLimits::JumpDistance + ReachTolerance)
	{
		// The arc can pass over a railing that is too high to jump over.
		const double ProbeZ = From.Z + StratumLimits::JumpHeight + JumpProbeRadius + 2.0;
		const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumJumpReach), false, this);
		if (!GetWorld()->SweepTestByChannel(FVector(From.X, From.Y, ProbeZ), FVector(Floor.X, Floor.Y, ProbeZ), FQuat::Identity, ECC_Pawn,
			FCollisionShape::MakeSphere(JumpProbeRadius), Params))
		{
			return true;
		}
	}
	return IsWalkableLine(From, Floor);
}

bool AStratumVRCharacter::IsWalkableLine(const FVector& From, const FVector& To) const
{
	const double Step = GetCharacterMovement()->MaxStepHeight;
	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	// Steps and slopes are fine, so only what is above step height can be in the way. Slightly slimmer than the body, which may touch a wall.
	const FCollisionShape Body = FCollisionShape::MakeCapsule(GetCapsuleComponent()->GetScaledCapsuleRadius() - 2.f, HalfHeight - Step * 0.5);
	const FVector BodyOffset(0.0, 0.0, HalfHeight + Step * 0.5);
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumWalkReach), false, this);

	FVector Last = From;
	const int32 Count = FMath::Max(1, FMath::CeilToInt32(FVector::Dist2D(From, To) / FloorSampleDistance));
	for (int32 Index = 1; Index <= Count; ++Index)
	{
		const FVector Point = FMath::Lerp(From, To, static_cast<double>(Index) / Count);
		FHitResult Hit;
		if (!GetWorld()->LineTraceSingleByChannel(Hit, FVector(Point.X, Point.Y, Last.Z + Step), FVector(Point.X, Point.Y, Last.Z - Step), ECC_Pawn, Params)
			|| Hit.bStartPenetrating || Hit.ImpactNormal.Z < GetCharacterMovement()->GetWalkableFloorZ()
			|| GetWorld()->SweepTestByChannel(Last + BodyOffset, Hit.ImpactPoint + BodyOffset, FQuat::Identity, ECC_Pawn, Body, Params))
		{
			return false;
		}
		Last = Hit.ImpactPoint;
	}
	return FMath::Abs(Last.Z - To.Z) <= Step;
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
	CenterHead();
}

void AStratumVRCharacter::CenterHead()
{
	TrackingOrigin->AddWorldOffset((GetActorLocation() - Camera->GetComponentLocation()) * FVector(1.0, 1.0, 0.0));
}

void AStratumVRCharacter::FaceYaw(float Yaw)
{
	TurnBy(FMath::FindDeltaAngleDegrees(Camera->GetComponentRotation().Yaw, static_cast<double>(Yaw)));
}

void AStratumVRCharacter::Blink(const FVector& Location)
{
	Fade(1.f, 0.f, BlinkTime);
	SetActorLocation(Location, false, nullptr, ETeleportType::TeleportPhysics);
	CenterHead();
}

void AStratumVRCharacter::Turn(const FInputActionValue& Value)
{
	const float Axis = Value.Get<float>();
	const UStratumUserSettings* Settings = UStratumUserSettings::Get();
	if (IsMoveInputIgnored())
	{
		return;
	}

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
	const float DeadZone = Settings->VRRunStyle == EStratumRunStyle::RightStick && IsSprintPushed() ? RunTurnDeadZone : 0.f;
	const float Pushed = FMath::Clamp((FMath::Abs(Axis) - DeadZone) / (1.f - DeadZone), 0.f, 1.f);
	bSmoothTurning = Pushed > 0.f;
	TurnBy(FMath::Sign(Axis) * Pushed * Settings->SmoothTurnDegreesPerSecond * GetWorld()->GetDeltaSeconds());
}

void AStratumVRCharacter::PushRight(const FInputActionValue& Value)
{
	if (!IsMoveInputIgnored())
	{
		// Once it runs, a thumb that gives way a little does not end it.
		PushSprint(Value.Get<float>() > (IsSprintPushed() ? StickRelease : RunPush));
	}
}

EStratumRunStyle AStratumVRCharacter::GetRunStyle() const
{
	return UStratumUserSettings::Get()->VRRunStyle;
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
	VisibleBody->AddYaw(Degrees);
	WalkYaw += Degrees;
	TrackingOrigin->AddWorldOffset(Before - Camera->GetComponentLocation());
}

void AStratumVRCharacter::UpdateVignette(float DeltaSeconds)
{
	// Whoever chose the vignette also wants it on a ride, but not on a floor that only creeps.
	const UCharacterMovementComponent* Movement = GetCharacterMovement();
	const bool bCarried = Movement->IsMovingOnGround() && Movement->GetImpartedMovementBaseVelocity().SizeSquared() > FMath::Square(150.f);
	const bool bMoving = bSmoothTurning || bCarried || Movement->Velocity.SizeSquared() > FMath::Square(20.f);
	const EStratumVignette Mode = UStratumUserSettings::Get()->Vignette;
	const bool bShow = Mode == EStratumVignette::Always || (Mode == EStratumVignette::WhileMoving && bMoving);
	const float Target = VignetteStrength * FMath::Max(bShow ? 1.f : 0.f, UpdateCalm(DeltaSeconds));
	Vignette = FMath::FInterpTo(Vignette, Target, DeltaSeconds, 8.f);
	Camera->PostProcessSettings.bOverride_VignetteIntensity = true;
	Camera->PostProcessSettings.VignetteIntensity = Vignette;
}

void AStratumVRCharacter::BeginInteract(bool bLeft)
{
	(bLeft ? bLeftPressed : bRightPressed) = true;
	if (GetInteractor(bLeft)->BeginInteract() || (!IsClimbing() && PassLamp(bLeft)))
	{
		Pulse(bLeft ? EControllerHand::Left : EControllerHand::Right, 0.6f);
	}
	else
	{
		GrabLadder(bLeft);
		GetHold(bLeft).ReachedAt = GetHold(bLeft).IdleSince = IsHolding(bLeft) ? -1.0 : GetWorld()->GetTimeSeconds();
	}
}

void AStratumVRCharacter::UpdateReach()
{
	for (const bool bLeft : { true, false })
	{
		double& ReachedAt = GetHold(bLeft).ReachedAt;
		if (ReachedAt < 0.0)
		{
			continue;
		}
		// Who hangs on a ladder with the other hand can only want the next rung.
		if (IsClimbing() || GetWorld()->GetTimeSeconds() - ReachedAt <= EarlyGrabTime)
		{
			GrabLadder(bLeft);
		}
		else
		{
			ReachedAt = -1.0;
		}
	}
}

void AStratumVRCharacter::EndInteract(bool bLeft)
{
	(bLeft ? bLeftPressed : bRightPressed) = false;
	GetHold(bLeft).ReachedAt = GetHold(bLeft).IdleSince = -1.0;
	GetInteractor(bLeft)->EndInteract();
	ReleaseLadder(bLeft);
	if (bTriggerAims && bLeft == bAimsLeft)
	{
		FinishTeleport();
	}
}

void AStratumVRCharacter::GrabLadder(bool bLeft)
{
	const FVector Hand = GetHand(bLeft)->GetComponentLocation();
	if (IsRecovering() || bStepping || bHeadBlocked)
	{
		return;
	}
	AStratumLadder* Target = AStratumLadder::Find(GetWorld(), [this, &Hand](const AStratumLadder& Candidate)
	{
		return Candidate.CanGrip(Hand) && (!Ladder || Ladder.Get() == &Candidate);
	});
	// A hand can reach through a wall, but there is nothing to hold on to.
	if (!Target || IsLineBlocked(Camera->GetComponentLocation(), Hand))
	{
		return;
	}

	GetHold(bLeft).ReachedAt = -1.0;
	if (IsClimbing())
	{
		Stratum::PlaySound(this, TEXT("Ladder"), Hand, 0.5f, FMath::FRandRange(0.95f, 1.05f), 2500.f, 4);
	}
	else
	{
		bAimingTeleport = false;
		HideTeleportAim();
		BeginClimb(*Target);
		MountFromAbove();
		// Whoever starts up here came from the ledge and knows it.
		bLedgeFelt = IsBelowLedge();
		// Still walking towards the edge is not a wish to get back up.
		bStickSpent = bStickPushed;
	}
	(bLeft ? bLeftHolds : bRightHolds) = true;
	FollowWith(bLeft);
	Pulse(bLeft ? EControllerHand::Left : EControllerHand::Right, 0.6f);
}

void AStratumVRCharacter::MountFromAbove()
{
	const FVector Local = Ladder->ToLocal(GetActorLocation());
	// Close to the edge the middle of the body is already past the rungs, but the ledge is still below it.
	if (Local.X >= ClimbDistance - 10.f || GetFeetZ() < Ladder->ToWorld(FVector(0.0, 0.0, Ladder->Height - MountDepth)).Z)
	{
		return;
	}

	Fade(1.f, 0.f, BlinkTime);
	FVector Front(ClimbDistance, Local.Y, Local.Z);
	if (FVector::DotProduct(Camera->GetForwardVector(), Ladder->GetActorForwardVector()) > 0.0)
	{
		// The player looks out over the edge. Going half around the ladder keeps the hand on the rail and the rungs in front of the eyes.
		AddActorWorldRotation(FRotator(0.f, 180.f, 0.f));
		VisibleBody->AddYaw(180.f);
		Front.X = FMath::Max(-Local.X, Front.X);
		Front.Y = -Local.Y;
	}
	SetActorLocation(Ladder->ToWorld(Front), false, nullptr, ETeleportType::TeleportPhysics);
}

bool AStratumVRCharacter::IsBelowLedge() const
{
	// Not from the lower half of a short ladder. Whoever lets go there is just getting off.
	const double Reach = FMath::Min(LedgeReach, Ladder->Height * 0.5f);
	return GetFeetZ() >= Ladder->ToWorld(FVector(0.0, 0.0, Ladder->Height - Reach)).Z;
}

bool AStratumVRCharacter::FindLedge(FVector& OutLocation) const
{
	const FVector Body = GetActorLocation();
	if (Ladder->ToLocal(Body).X < 0.0 && HasFloorBelow(Body))
	{
		const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumLedge), false, this);
		FHitResult Hit;
		if (GetWorld()->SweepSingleByChannel(Hit, Body, Body - FVector(0.0, 0.0, GetCharacterMovement()->MaxStepHeight), FQuat::Identity, ECC_Pawn,
			GetCapsuleComponent()->GetCollisionShape(), Params) && !Hit.bStartPenetrating && Hit.ImpactNormal.Z >= GetCharacterMovement()->GetWalkableFloorZ())
		{
			OutLocation = Hit.Location + FVector(0.0, 0.0, 2.0);
			return true;
		}
	}
	return Ladder->FindStandingPlace(true, *this, OutLocation);
}

bool AStratumVRCharacter::StepOntoLedge()
{
	if (!IsClimbing() || !IsBelowLedge())
	{
		return false;
	}
	if (bStepping)
	{
		return true;
	}
	if (!FindLedge(StepTarget))
	{
		return false;
	}
	bStepping = true;
	bLeftHolds = false;
	bRightHolds = false;
	Fade(HeadFade, 1.f, LedgeFadeTime);
	GetWorldTimerManager().SetTimer(StepTimer, this, &AStratumVRCharacter::FinishStep, FMath::Max(LedgeFadeTime, 0.01f), false);
	return true;
}

void AStratumVRCharacter::FinishStep()
{
	if (!bStepping)
	{
		return;
	}
	bStepping = false;
	HeadFade = 0.f;
	Blink(StepTarget);
	Stratum::PlaySound(this, TEXT("Cloth"), StepTarget, 0.5f, 1.f, 1500.f, 2);
	EndClimb(MOVE_Walking);
}

void AStratumVRCharacter::JumpFromLadder()
{
	StepOntoLedge();
}

void AStratumVRCharacter::FollowWith(bool bLeft)
{
	bLeftLeads = bLeft;
	LastHandOffset = GetHand(bLeft)->GetRelativeLocation();
	bLeadWasTracked = GetHand(bLeft)->IsTracked();
}

void AStratumVRCharacter::UpdateClimb(float DeltaSeconds)
{
	if (!IsClimbing() || bStepping)
	{
		return;
	}

	const FVector Offset = GetHand(bLeftLeads)->GetRelativeLocation();
	const FVector Delta = TrackingOrigin->GetComponentTransform().TransformVector(LastHandOffset - Offset);
	// Also when something is in the way: the body must not catch up later in a movement the hand doesn't make.
	LastHandOffset = Offset;
	// A lost controller stays where it was seen last. When it is found again it is somewhere else at once, which is no pull.
	const bool bTracked = GetHand(bLeftLeads)->IsTracked();
	const bool bFoundOrLost = bTracked != bLeadWasTracked;
	bLeadWasTracked = bTracked;
	constexpr double Tremble = 5.0;
	if (bFoundOrLost || Delta.SizeSquared() > FMath::Square(MaxHandSpeed * DeltaSeconds + Tremble))
	{
		return;
	}

	// One direction after the other, so a wall in front doesn't stop the way up.
	for (const FVector& Axis : { FVector::UpVector, Ladder->GetActorRightVector(), Ladder->GetActorForwardVector() })
	{
		const FVector Part = Axis * FVector::DotProduct(Delta, Axis);
		if (!Part.IsZero())
		{
			SetActorLocation(GetActorLocation() + Part, true);
		}
	}

	// From here on letting go leads onto the ledge. The hands tell, because nothing can be seen of it.
	const bool bBelowLedge = IsBelowLedge();
	FVector Ledge;
	if (bBelowLedge && !bLedgeFelt && FindLedge(Ledge))
	{
		Rumble(0.35f, 0.12f);
	}
	bLedgeFelt = bBelowLedge;
}

void AStratumVRCharacter::ReleaseLadder(bool bLeft)
{
	if (!IsHolding(bLeft))
	{
		return;
	}
	(bLeft ? bLeftHolds : bRightHolds) = false;

	if (bLeftHolds || bRightHolds)
	{
		FollowWith(bLeftHolds);
		return;
	}

	// At the top nobody has to climb over the edge by hand.
	if (!StepOntoLedge())
	{
		EndClimb(MOVE_Falling);
	}
}

void AStratumVRCharacter::EndClimb(EMovementMode NextMode)
{
	bLeftHolds = false;
	bRightHolds = false;
	// A button that is still pressed does not grab the ladder again that was just left.
	GetHold(true).ReachedAt = GetHold(false).ReachedAt = -1.0;
	if (bStepping)
	{
		// Something else took the body off the ladder while the view was going dark.
		bStepping = false;
		GetWorldTimerManager().ClearTimer(StepTimer);
		Fade(1.f, 0.f, BlinkTime);
	}
	Super::EndClimb(NextMode);
}

void AStratumVRCharacter::Rumble(float Strength, float Seconds)
{
	Pulse(EControllerHand::Left, Strength, Seconds);
	Pulse(EControllerHand::Right, Strength, Seconds);
}

void AStratumVRCharacter::Feel(const USceneComponent* Source, float Strength, float Seconds)
{
	Pulse(Source == LeftInteractor ? EControllerHand::Left : EControllerHand::Right, Strength, Seconds);
}

void AStratumVRCharacter::Pulse(EControllerHand Hand, float Amplitude, float Seconds)
{
	APlayerController* PC = GetController<APlayerController>();
	if (!PC)
	{
		return;
	}
	// An effect, because the engine stops both controllers in every frame and only sends effects again after that. SetHapticsByValue would last a single frame.
	TObjectPtr<UHapticFeedbackEffect_Curve>& Effect = Pulses[Hand == EControllerHand::Left ? 0 : 1];
	if (!Effect)
	{
		Effect = NewObject<UHapticFeedbackEffect_Curve>(this);
	}
	// The engine counts the first frame before it plays it, so a short pulse could be over before anybody feels it.
	const float End = Seconds + GetWorld()->GetDeltaSeconds();
	FRichCurve& Strength = *Effect->HapticDetails.Amplitude.GetRichCurve();
	Strength.Reset();
	Strength.AddKey(0.f, FMath::Clamp(Amplitude, 0.f, 1.f));
	Strength.AddKey(End, FMath::Clamp(Amplitude, 0.f, 1.f));
	FRichCurve& Frequency = *Effect->HapticDetails.Frequency.GetRichCurve();
	Frequency.Reset();
	Frequency.AddKey(0.f, 0.5f);
	PC->PlayHapticEffect(Effect, Hand);
}
