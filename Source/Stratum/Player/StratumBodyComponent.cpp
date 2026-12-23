#include "Player/StratumBodyComponent.h"

#include "CollisionQueryParams.h"
#include "Engine/HitResult.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ReferenceSkeleton.h"
#include "Stratum.h"
#include "UObject/ConstructorHelpers.h"
#include "World/StratumLadder.h"

namespace StratumBody
{
	TAutoConsoleVariable<int32> CVarBody(TEXT("Stratum.Body"), 1, TEXT("0 hides the body of the player, to compare pictures and frame times."));

	/** From the head bone to the eyes. */
	constexpr double EyesAboveHead = 8.0;
	/** Slightly bigger than the player, so the knees never lock. */
	constexpr double SlackScale = 1.02;

	constexpr float ToeOut = 7.f;
	constexpr double RungDistance = 25.0;
	/** Middle of the lowest rung of a ladder. */
	constexpr double FirstRung = 12.5;

	/** Standing feet stay where they are until the chest has turned this far. */
	constexpr float FeetTurnStart = 40.f;
	constexpr float FeetTurnEnd = 4.f;
	constexpr float FeetTurnMax = 75.f;

	FQuat Yaw(float Degrees)
	{
		return FQuat(FVector::UpVector, FMath::DegreesToRadians(Degrees));
	}

	/** Mesh space: X is left, Y is forward. */
	FVector ToMesh(double Forward, double Right, double Up)
	{
		return FVector(-Right, Forward, Up);
	}

	FQuat Frame(const FVector& X, const FVector& Y)
	{
		return FQuat(FRotationMatrix::MakeFromXY(X, Y));
	}

	/** Smooth, and the same at every frame rate. */
	float Approach(float Current, float Target, float DeltaSeconds, float Rate)
	{
		return FMath::Lerp(Target, Current, FMath::Exp(-Rate * DeltaSeconds));
	}

	float ApproachYaw(float Current, float Target, float DeltaSeconds, float Rate)
	{
		return Target - FMath::UnwindDegrees(Target - Current) * FMath::Exp(-Rate * DeltaSeconds);
	}
}

UStratumBodyComponent::UStratumBodyComponent()
{
	// The pawn poses the body after it has moved, so the component doesn't need a tick of its own.
	PrimaryComponentTick.bCanEverTick = false;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	// Without a tick the engine doesn't notice that the mesh was rendered, and would not send new poses.
	VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;

	SetCollisionProfileName(TEXT("NoCollision"));
	SetGenerateOverlapEvents(false);
	SetCanEverAffectNavigation(false);
	// The lamp sits right in front of the body, so its shadow would cover half the view.
	SetCastShadow(false);
	bReceivesDecals = false;
	SetOnlyOwnerSee(true);
	SetVisibility(false);
	// The bounds come from the rest pose. Bent legs and stretched arms reach out of it.
	BoundsScale = 2.f;
	bComponentUseFixedSkelBounds = true;

	// Quiet, because the game works without the body. Prepare() logs it once.
	static ConstructorHelpers::FObjectFinderOptional<USkeletalMesh> Mannequin(
		TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"), LOAD_Quiet | LOAD_NoWarn);
	BodyMesh = Mannequin.Get();
}

void UStratumBodyComponent::BeginPlay()
{
	Super::BeginPlay();
	// Not when it is first seen, that would be a hitch in the middle of the game.
	Prepare();
}

bool UStratumBodyComponent::SetShown(bool bShow)
{
	bShow = bShow && StratumBody::CVarBody.GetValueOnGameThread() != 0 && Prepare();
	if (bShow != GetVisibleFlag())
	{
		SetVisibility(bShow);
		bFresh = true;
	}
	return bShow;
}

bool UStratumBodyComponent::Prepare()
{
	if (bReady || bFailed)
	{
		return bReady;
	}
	if (BodyMesh)
	{
		SetSkinnedAssetAndUpdate(BodyMesh);
	}
	if (!BodyMesh || !FindBones())
	{
		UE_LOG(LogStratum, Warning, TEXT("The mannequin mesh is missing or has other bones, so the player has no body"));
		bFailed = true;
		return false;
	}

	// A hidden bone shrinks into its parent, which closes the hole as well.
	HideBoneByName(TEXT("neck_01"), PBO_None);
	for (int32 Index = 0; Index < GetNumMaterials(); ++Index)
	{
		if (UMaterialInstanceDynamic* Paint = CreateDynamicMaterialInstance(Index))
		{
			Paint->SetVectorParameterValue(TEXT("Paint Tint"), Tint);
			Paint->SetVectorParameterValue(TEXT("LogoTint"), Tint);
			// The material cuts out everything this close to the camera, also hands in front of the face. Less than the near plane turns it off.
			Paint->SetScalarParameterValue(TEXT("Head Cutout"), 1.f);
		}
	}
	bReady = true;
	return true;
}

bool UStratumBodyComponent::FindBones()
{
	const FReferenceSkeleton& Skeleton = BodyMesh->GetRefSkeleton();
	bool bFound = true;
	auto Find = [&Skeleton, &bFound](const FString& Name)
	{
		const int32 Bone = Skeleton.FindBoneIndex(FName(*Name));
		bFound &= Bone != INDEX_NONE;
		return Bone;
	};

	Bones.Pelvis = Find(TEXT("pelvis"));
	Bones.Neck = Find(TEXT("neck_01"));
	Bones.Head = Find(TEXT("head"));
	for (int32 Index = 0; Index < UE_ARRAY_COUNT(Bones.Spine); ++Index)
	{
		Bones.Spine[Index] = Find(FString::Printf(TEXT("spine_%02d"), Index + 1));
	}
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const TCHAR* Suffix = Side == 0 ? TEXT("_l") : TEXT("_r");
		auto FindSide = [&Find, Suffix](const TCHAR* Name) { return Find(FString(Name) + Suffix); };
		Bones.Clavicle[Side] = FindSide(TEXT("clavicle"));
		Bones.UpperArm[Side] = FindSide(TEXT("upperarm"));
		Bones.LowerArm[Side] = FindSide(TEXT("lowerarm"));
		Bones.ForearmTwist[Side][0] = FindSide(TEXT("lowerarm_twist_01"));
		Bones.ForearmTwist[Side][1] = FindSide(TEXT("lowerarm_twist_02"));
		Bones.Hand[Side] = FindSide(TEXT("hand"));
		Bones.Middle[Side] = FindSide(TEXT("middle_01"));
		Bones.Index[Side] = FindSide(TEXT("index_01"));
		Bones.Pinky[Side] = FindSide(TEXT("pinky_01"));
		const TCHAR* FingerNames[] = { TEXT("index"), TEXT("middle"), TEXT("ring"), TEXT("pinky") };
		for (int32 Finger = 0; Finger < UE_ARRAY_COUNT(FingerNames); ++Finger)
		{
			for (int32 Joint = 0; Joint < 3; ++Joint)
			{
				Bones.Fingers[Side][Finger][Joint] = FindSide(*FString::Printf(TEXT("%s_%02d"), FingerNames[Finger], Joint + 1));
			}
		}
		Bones.Thigh[Side] = FindSide(TEXT("thigh"));
		Bones.Calf[Side] = FindSide(TEXT("calf"));
		Bones.Foot[Side] = FindSide(TEXT("foot"));
		Bones.Ball[Side] = FindSide(TEXT("ball"));
	}
	if (!bFound || BoneSpaceTransforms.Num() != Skeleton.GetNum())
	{
		return false;
	}

	RestLocal = Skeleton.GetRefBonePose();
	RestMesh = RestLocal;
	for (int32 Bone = 0; Bone < RestMesh.Num(); ++Bone)
	{
		const int32 Parent = Skeleton.GetParentIndex(Bone);
		if (Parent != INDEX_NONE)
		{
			RestMesh[Bone] = RestLocal[Bone] * RestMesh[Parent];
		}
	}

	const FVector Foot = RestMesh[Bones.Foot[0]].GetLocation();
	AnkleHeight = Foot.Z;
	BallDistance = RestMesh[Bones.Ball[0]].GetLocation().Y - Foot.Y;
	HipWidth = FMath::Abs(RestMesh[Bones.Thigh[0]].GetLocation().X);
	EyeHeight = RestMesh[Bones.Head].GetLocation().Z + StratumBody::EyesAboveHead;
	return true;
}

void UStratumBodyComponent::AddYaw(float Degrees)
{
	ChestYaw = FMath::UnwindDegrees(ChestYaw + Degrees);
	FeetYaw = FMath::UnwindDegrees(FeetYaw + Degrees);
}

void UStratumBodyComponent::Land(float Strength)
{
	DipTarget = FMath::Max(DipTarget, FMath::Lerp(3.f, 13.f, Strength));
}

void UStratumBodyComponent::Pose(const FStratumBodyState& State, float DeltaSeconds)
{
	if (!bReady)
	{
		return;
	}

	// How big the player is. The mannequin is scaled to it, so its feet reach the ground from below the eyes.
	float Eyes = State.Eyes.Z - State.Floor.Z;
	if (State.bTracked)
	{
		// Crouching must not shrink the body.
		StandingEyes = bFresh ? FMath::Max(Eyes, 150.f) : FMath::Max(StandingEyes, FMath::Min(Eyes, 200.f));
		Eyes = StandingEyes;
	}
	const float Scale = FMath::Clamp(Eyes / EyeHeight, 0.85, 1.15) * StratumBody::SlackScale;

	const bool bOnRungs = State.Stance == EStratumStance::Ladder && State.Ladder
		&& State.Ladder->ToLocal(State.Floor).Z < State.Ladder->Height - 5.f;
	const float WantedAir = State.Stance == EStratumStance::Air ? 1.f : 0.f;
	const float WantedLadder = bOnRungs ? 1.f : 0.f;
	if (bFresh)
	{
		AirWeight = WantedAir;
		LadderWeight = WantedLadder;
		Dip = DipTarget = 0.f;
	}
	AirWeight = FMath::FInterpConstantTo(AirWeight, WantedAir, DeltaSeconds, WantedAir > 0.f ? 7.f : 14.f);
	LadderWeight = FMath::FInterpConstantTo(LadderWeight, WantedLadder, DeltaSeconds, 5.f);
	DipTarget = FMath::FInterpConstantTo(DipTarget, 0.f, DeltaSeconds, 45.f);
	Dip = StratumBody::Approach(Dip, DipTarget, DeltaSeconds, 25.f);

	UpdateFacing(State, DeltaSeconds);
	SetWorldTransform(FTransform(FRotator(0.f, ChestYaw - 90.f, 0.f), State.Floor, FVector(Scale)));
	UpdateGait(State, DeltaSeconds);

	BoneSpaceTransforms = RestLocal;
	PoseTorso(State);
	for (int32 Side = 0; Side < 2; ++Side)
	{
		FFootPose Foot = GetGroundFoot(State, Side, DeltaSeconds);
		auto Blend = [&Foot](const FFootPose& Other, float Weight)
		{
			Foot.Location = FMath::Lerp(Foot.Location, Other.Location, Weight);
			Foot.Yaw += FMath::UnwindDegrees(Other.Yaw - Foot.Yaw) * Weight;
			Foot.HeelUp = FMath::Lerp(Foot.HeelUp, Other.HeelUp, Weight);
		};
		if (AirWeight > 0.f)
		{
			Blend(GetAirFoot(State, Side), FMath::SmoothStep(0.f, 1.f, AirWeight));
		}
		if (bOnRungs)
		{
			LastLadderFoot[Side] = GetLadderFoot(State, Side);
		}
		if (LadderWeight > 0.f)
		{
			Blend(LastLadderFoot[Side], FMath::SmoothStep(0.f, 1.f, LadderWeight));
		}
		PoseLeg(Side, Foot);
		if (State.bTracked)
		{
			// Long arms look better than a hand that is not where the player feels it.
			PoseArm(Side, State.Hands[Side], 1.3);
		}
		else
		{
			PoseArm(Side, GetFreeHand(State, Side), 1.0);
			CurlFingers(Side, FMath::Lerp(0.3f, 0.75f, LadderWeight));
		}
	}
	RefreshBoneTransforms();
	bFresh = false;
}

void UStratumBodyComponent::UpdateFacing(const FStratumBodyState& State, float DeltaSeconds)
{
	if (State.bTracked)
	{
		// The chest follows the head and hands slowly, but never further behind than a neck can turn.
		ChestYaw = bFresh ? State.Yaw : StratumBody::ApproachYaw(ChestYaw, State.Yaw, DeltaSeconds, 5.f);
		const float Behind = FMath::UnwindDegrees(ChestYaw - State.Yaw);
		ChestYaw = FMath::UnwindDegrees(State.Yaw + FMath::Clamp(Behind, -65.f, 65.f));
	}
	else
	{
		// On a ladder the body faces the rungs, wherever the player looks.
		if (State.Ladder)
		{
			LadderYaw = State.Ladder->GetActorRotation().Yaw + 180.f;
		}
		const float Offset = FMath::UnwindDegrees(LadderYaw - State.Yaw) * FMath::SmoothStep(0.f, 1.f, LadderWeight);
		ChestYaw = FMath::UnwindDegrees(State.Yaw + Offset);
	}
	if (bFresh)
	{
		FeetYaw = ChestYaw;
		bTurningFeet = false;
	}
}

void UStratumBodyComponent::UpdateGait(const FStratumBodyState& State, float DeltaSeconds)
{
	const FVector Wanted = GetComponentTransform().InverseTransformVectorNoScale(State.Velocity * FVector(1.0, 1.0, 0.0));
	Walk = bFresh ? Wanted : FMath::Lerp(Wanted, Walk, FMath::Exp(-12.f * DeltaSeconds));
	const float Speed = Walk.Size();
	const float WantedWalk = State.Stance == EStratumStance::Ground ? FMath::GetMappedRangeValueClamped(FVector2f(15.f, 80.f), FVector2f(0.f, 1.f), Speed) : 0.f;
	WalkWeight = bFresh ? WantedWalk : FMath::FInterpConstantTo(WalkWeight, WantedWalk, DeltaSeconds, 6.f);

	// The legs turn towards the way they walk, backward they turn away from it.
	const float Behind = FMath::UnwindDegrees(FeetYaw - ChestYaw);
	if (WalkWeight > 0.05f && Speed > 15.f)
	{
		const float Angle = FMath::RadiansToDegrees(FMath::Atan2(-Walk.X, Walk.Y));
		bBackward = FMath::Abs(Angle) > (bBackward ? 80.f : 105.f);
		const float Turn = FMath::Clamp((bBackward ? FMath::UnwindDegrees(Angle + 180.f) : Angle) * 0.6f, -55.f, 55.f);
		FeetYaw = StratumBody::ApproachYaw(FeetYaw, ChestYaw + Turn * WalkWeight, DeltaSeconds, 12.f);
		bTurningFeet = false;

		Phase = FMath::Frac(Phase + Speed * DeltaSeconds / (2.f * FMath::Max(State.StepLength, 30.f)));
		if (State.StepPhase >= 0.f)
		{
			// Half a turn off is the worst case, so the short way around is always right.
			const float Off = FMath::UnwindDegrees((State.StepPhase - Phase) * 360.f) / 360.f;
			Phase = FMath::Frac(Phase + 1.f + Off * (bFresh ? 1.f : FMath::Min(8.f * DeltaSeconds, 1.f)));
		}
	}
	else if (LadderWeight > 0.f || AirWeight > 0.f)
	{
		FeetYaw = StratumBody::ApproachYaw(FeetYaw, ChestYaw, DeltaSeconds, 10.f);
		bTurningFeet = false;
	}
	else
	{
		// Standing feet stay on the ground, and step around once the turn gets uncomfortable.
		bTurningFeet = FMath::Abs(Behind) > (bTurningFeet ? StratumBody::FeetTurnEnd : StratumBody::FeetTurnStart);
		if (bTurningFeet)
		{
			FeetYaw += FMath::Clamp(-Behind, -260.f * DeltaSeconds, 260.f * DeltaSeconds);
			Phase = FMath::Frac(Phase + 1.8f * DeltaSeconds);
		}
	}
	TurnWeight = bFresh ? 0.f : FMath::FInterpConstantTo(TurnWeight, bTurningFeet ? 1.f : 0.f, DeltaSeconds, 8.f);
	FeetYaw = FMath::UnwindDegrees(ChestYaw + FMath::Clamp(FMath::UnwindDegrees(FeetYaw - ChestYaw), -StratumBody::FeetTurnMax, StratumBody::FeetTurnMax));
}

UStratumBodyComponent::FFootPose UStratumBodyComponent::GetGroundFoot(const FStratumBodyState& State, int32 Side, float DeltaSeconds)
{
	const float Outward = Side == 0 ? -1.f : 1.f;
	const float LegYaw = FMath::UnwindDegrees(FeetYaw - ChestYaw);

	FFootPose Foot;
	Foot.Yaw = LegYaw + Outward * StratumBody::ToeOut * (1.f - WalkWeight);
	// The left foot stands a little ahead. Feet exactly side by side look like a statue.
	Foot.Location = StratumBody::Yaw(LegYaw).RotateVector(StratumBody::ToMesh(-0.35 * BallDistance - 3.0 * Outward, Outward * HipWidth * 1.05, 0.0));

	const float Scale = GetComponentScale().X;
	const float Speed = Walk.Size();
	const float FootPhase = FMath::Frac(Phase + 0.5f * Side);
	if (WalkWeight > 0.f)
	{
		// Part of the time a foot is on the ground, it moves back exactly as fast as the body moves forward.
		const float Stance = Speed <= 400.f ? FMath::GetMappedRangeValueClamped(FVector2f(100.f, 400.f), FVector2f(0.6f, 0.36f), Speed)
			: FMath::GetMappedRangeValueClamped(FVector2f(400.f, 560.f), FVector2f(0.36f, 0.27f), Speed);
		const float Reach = FMath::Min(Stance * State.StepLength / Scale, 42.f);
		float Along;
		float Lift = 0.f;
		float HeelUp;
		if (FootPhase < Stance)
		{
			const float Time = FootPhase / Stance;
			Along = Reach * (1.f - 2.f * Time);
			HeelUp = -12.f * (1.f - FMath::SmoothStep(0.f, 0.25f, Time)) + 35.f * FMath::SmoothStep(0.6f, 1.f, Time);
		}
		else
		{
			const float Time = (FootPhase - Stance) / (1.f - Stance);
			Along = Reach * (2.f * FMath::SmoothStep(0.f, 1.f, Time) - 1.f);
			Lift = FMath::GetMappedRangeValueClamped(FVector2f(100.f, 560.f), FVector2f(8.f, 22.f), Speed) * FMath::Sin(UE_PI * Time);
			HeelUp = FMath::Lerp(35.f, -12.f, FMath::SmoothStep(0.f, 1.f, Time));
		}

		const FVector Direction = Walk.GetSafeNormal();
		// Sideways the feet would run through each other at full length.
		const FVector LegForward = StratumBody::Yaw(LegYaw).RotateVector(FVector(0.0, 1.0, 0.0));
		const double Forward = FVector::DotProduct(Direction, LegForward);
		const FVector Path = LegForward * Forward + (Direction - LegForward * Forward) * 0.5;
		Foot.Location += (Path * Along + FVector(0.0, 0.0, Lift)) * WalkWeight;
		Foot.HeelUp = HeelUp * FMath::Max(Forward, 0.0) * WalkWeight;
	}
	Foot.Location.Z += 5.f * FMath::Max(FMath::Sin(2.f * UE_PI * FootPhase), 0.f) * TurnWeight * (1.f - WalkWeight);

	// Stairs and slopes: every foot finds its own ground.
	float Ground = 0.f;
	if (State.Stance == EStratumStance::Ground)
	{
		const FVector Sole = GetComponentTransform().TransformPosition(Foot.Location);
		const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumBodyFoot), false, GetOwner());
		FHitResult Hit;
		if (GetWorld()->LineTraceSingleByChannel(Hit, FVector(Sole.X, Sole.Y, State.Floor.Z + 40.0), FVector(Sole.X, Sole.Y, State.Floor.Z - 40.0), ECC_Pawn, Params)
			&& !Hit.bStartPenetrating && Hit.ImpactNormal.Z > 0.5)
		{
			Ground = (Hit.ImpactPoint.Z - State.Floor.Z) / Scale;
		}
	}
	FootFloor[Side] = bFresh ? Ground : StratumBody::Approach(FootFloor[Side], Ground, DeltaSeconds, 16.f);
	Foot.Location.Z += FootFloor[Side];
	return Foot;
}

UStratumBodyComponent::FFootPose UStratumBodyComponent::GetAirFoot(const FStratumBodyState& State, int32 Side) const
{
	// Going up one knee is pulled in, coming down both legs reach for the ground.
	const float Rise = FMath::SmoothStep(-100.f, 300.f, static_cast<float>(State.Velocity.Z));
	const float Sway = FMath::Sin(GetWorld()->GetTimeSeconds() * 5.0 + Side * UE_PI) * 4.f * (1.f - Rise);
	const bool bLeft = Side == 0;
	const float Forward = bLeft ? FMath::Lerp(4.f, 14.f, Rise) : FMath::Lerp(-10.f, -20.f, Rise);
	const float Up = bLeft ? FMath::Lerp(8.f, 32.f, Rise) : FMath::Lerp(14.f, 18.f, Rise);

	FFootPose Foot;
	Foot.Location = StratumBody::ToMesh(Forward + Sway, (bLeft ? -1.f : 1.f) * HipWidth * 1.15, Up);
	Foot.Yaw = bLeft ? -StratumBody::ToeOut : StratumBody::ToeOut;
	Foot.HeelUp = bLeft ? FMath::Lerp(12.f, 20.f, Rise) : FMath::Lerp(20.f, 40.f, Rise);
	return Foot;
}

UStratumBodyComponent::FFootPose UStratumBodyComponent::GetLadderFoot(const FStratumBodyState& State, int32 Side) const
{
	// Each foot takes every second rung. It rests there while the body moves on, then goes to the next one.
	const double Body = State.Ladder->ToLocal(State.Floor).Z;
	const double Offset = Side * StratumBody::RungDistance;
	const double Rungs = (Body + 45.0 - Offset) / (2.0 * StratumBody::RungDistance);
	const double Rung = FMath::FloorToDouble(Rungs);
	const double Move = FMath::SmoothStep(0.65, 1.0, Rungs - Rung);

	const float Scale = GetComponentScale().X;
	// The climber looks along -X of the ladder, so its right side is -Y.
	const FVector Sole(BallDistance * Scale + 7.0 * FMath::Sin(UE_PI * Move), (Side == 0 ? 1.0 : -1.0) * HipWidth * Scale,
		FMath::Max(Offset + (Rung + Move) * 2.0 * StratumBody::RungDistance, 0.0) + 2.0);

	FFootPose Foot;
	Foot.Location = GetComponentTransform().InverseTransformPosition(State.Ladder->ToWorld(Sole));
	Foot.Yaw = FMath::UnwindDegrees(State.Ladder->GetActorRotation().Yaw + 180.f - ChestYaw);
	Foot.HeelUp = -5.f;
	return Foot;
}

void UStratumBodyComponent::PoseTorso(const FStratumBodyState& State)
{
	const FTransform& ToWorld = GetComponentTransform();
	const double Scale = GetComponentScale().X;
	const double NeckDrop = (EyeHeight - RestMesh[Bones.Neck].GetLocation().Z) * Scale;
	const double TorsoLength = RestMesh[Bones.Neck].GetLocation().Z - RestMesh[Bones.Pelvis].GetLocation().Z;

	// Where the neck has to be, and which way the spine tilts from the hips to it.
	FVector Neck;
	FVector Tilt;
	if (State.bTracked)
	{
		// The eyes turn around the top of the neck, and the neck itself bends half as far. So looking down moves them forward over the chest.
		const FQuat Head = State.View.Quaternion();
		const FQuat Bent = FQuat::Slerp(FRotator(0.0, State.Yaw, 0.0).Quaternion(), Head, 0.5);
		Neck = State.Eyes + Head.RotateVector(FVector(-8.0, 0.0, -6.0)) + Bent.RotateVector(FVector(-1.0, 0.0, 6.0 - NeckDrop));
		const double Crouch = FMath::Max(StandingEyes - (State.Eyes.Z - State.Floor.Z), 0.0);
		const FVector Lean = ToWorld.InverseTransformVectorNoScale((Neck - State.Floor) * FVector(1.0, 1.0, 0.0)) * 0.6 / (TorsoLength * Scale);
		Tilt = Lean.GetClampedToMaxSize(0.6) + FVector(0.0, 1.0, 0.0) * FMath::Min(Crouch * 0.008, 0.6);
	}
	else
	{
		// This camera stays where it is, so instead the chest gives way. It leans back, otherwise it would hide the legs.
		const float LookDown = FMath::SmoothStep(15.f, 75.f, static_cast<float>(-FRotator::NormalizeAxis(State.View.Pitch)));
		const FVector Ahead = FRotator(0.0, State.View.Yaw, 0.0).Vector();
		const float Bob = 1.5f * FMath::Cos(4.f * UE_PI * Phase) * WalkWeight;
		const float LowFoot = FMath::Clamp(FMath::Min(FootFloor[0], FootFloor[1]), -10.f, 0.f);
		Neck = State.Eyes - Ahead * (15.0 + 10.0 * LookDown) - FVector(0.0, 0.0, NeckDrop + Dip + 2.0 + Bob - LowFoot);
		Tilt = ToWorld.InverseTransformVectorNoScale(-Ahead) * FMath::Tan(FMath::DegreesToRadians(4.f + 9.f * LookDown));
	}

	// The hips turn half of the way with the legs, and the spine turns back to the chest.
	const float HipYaw = FMath::UnwindDegrees(FeetYaw - ChestYaw) * 0.5f;
	const FQuat FullTilt = FQuat::FindBetweenNormals(FVector::UpVector, (FVector::UpVector + Tilt).GetSafeNormal());
	auto Turn = [this, HipYaw, &FullTilt](int32 Bone, float Part)
	{
		FTransform Transform = GetBone(Bone);
		const FQuat Lean = FQuat::Slerp(FQuat::Identity, FullTilt, FMath::Lerp(0.3f, 1.f, Part));
		Transform.SetRotation(Lean * StratumBody::Yaw(HipYaw * (1.f - Part)) * RestMesh[Bone].GetRotation());
		SetBone(Bone, Transform);
	};
	Turn(Bones.Pelvis, 0.f);
	for (int32 Index = 0; Index < UE_ARRAY_COUNT(Bones.Spine); ++Index)
	{
		Turn(Bones.Spine[Index], (Index + 1.f) / UE_ARRAY_COUNT(Bones.Spine));
	}

	// Then the whole torso moves so the neck is exactly in its place. The legs bend to fit.
	FTransform Pelvis = GetBone(Bones.Pelvis);
	Pelvis.AddToTranslation(ToWorld.InverseTransformPosition(Neck) - GetBone(Bones.Neck).GetLocation());
	SetBone(Bones.Pelvis, Pelvis);
}

void UStratumBodyComponent::PoseLeg(int32 Side, const FFootPose& Foot)
{
	const FQuat FootYaw = StratumBody::Yaw(Foot.Yaw);
	const double Angle = FMath::DegreesToRadians(Foot.HeelUp);
	const FVector Forward(0.0, 1.0, 0.0);
	const FQuat FootTurn = FootYaw * FQuat::FindBetweenNormals(Forward, FVector(0.0, FMath::Cos(Angle), -FMath::Sin(Angle)));

	const FTransform& RestFoot = RestMesh[Bones.Foot[Side]];
	const FTransform& RestBall = RestMesh[Bones.Ball[Side]];
	FVector Ankle = Foot.Location + FVector(0.0, 0.0, AnkleHeight);
	if (Foot.HeelUp > 0.f)
	{
		// The foot rolls over the ball, so the toes stay on the ground.
		const FVector ToBall = RestBall.GetLocation() - RestFoot.GetLocation();
		Ankle += FootYaw.RotateVector(ToBall) - FootTurn.RotateVector(ToBall);
	}

	const FQuat HipTurn = GetBone(Bones.Pelvis).GetRotation() * RestMesh[Bones.Pelvis].GetRotation().Inverse();
	const FVector HipForward = HipTurn.RotateVector(Forward);
	// Knees point between hips and toes, slightly outward.
	const FVector Knee = HipForward + FootYaw.RotateVector(Forward) + StratumBody::ToMesh(0.0, Side == 0 ? -0.15 : 0.15, 0.0);
	SolveLimb(Bones.Thigh[Side], Bones.Calf[Side], Bones.Foot[Side], Ankle, FootTurn * RestFoot.GetRotation(), HipForward, Knee, 1.0);

	if (Foot.HeelUp > 0.f)
	{
		FTransform Ball = GetBone(Bones.Ball[Side]);
		Ball.SetRotation(FootYaw * RestBall.GetRotation());
		SetBone(Bones.Ball[Side], Ball);
	}
}

FTransform UStratumBodyComponent::GetFreeHand(const FStratumBodyState& State, int32 Side)
{
	using namespace StratumBody;
	const double Outward = Side == 0 ? -1.0 : 1.0;
	// Everything here is in mesh space. An arm swings against the leg on its side. Sprinting bends the elbows and swings wider.
	const float Speed = Walk.Size();
	const float Run = FMath::SmoothStep(420.f, 540.f, Speed) * WalkWeight;
	const float FootPhase = FMath::Frac(Phase + 0.5f * Side);
	const float Swing = -FMath::Cos(2.f * UE_PI * FootPhase) * WalkWeight * (bBackward ? -0.6f : 1.f)
		* FMath::GetMappedRangeValueClamped(FVector2f(50.f, 400.f), FVector2f(0.3f, 1.f), Speed);
	const double Breath = FMath::Sin(GetWorld()->GetTimeSeconds() * 1.4) * 0.6;

	const double Hip = RestMesh[Bones.Pelvis].GetLocation().Z;
	const FVector Hanging = ToMesh(17.0 + 15.0 * Swing, Outward * (27.0 - 3.0 * FMath::Max(Swing, 0.f)), Hip - 3.0 + 6.0 * FMath::Max(Swing, 0.f) + Breath);
	const FVector Running = ToMesh(24.0 + 18.0 * Swing, Outward * (25.0 - 6.0 * FMath::Max(Swing, 0.f)), Hip + 17.0 + 12.0 * Swing);
	FVector Place = FMath::Lerp(Hanging, Running, Run);
	FVector Fingers = FMath::Lerp(ToMesh(0.35 + 0.35 * Swing, -0.1 * Outward, -1.0), ToMesh(1.0, -0.35 * Outward, 0.25 + 0.4 * Swing), Run).GetSafeNormal();
	FVector Thumb = FMath::Lerp(ToMesh(1.0, -0.35 * Outward, 0.35), ToMesh(-0.25, -0.2 * Outward, 1.0), Run).GetSafeNormal();

	// In the air the arms go out to keep the balance, higher the faster it goes down.
	if (AirWeight > 0.f)
	{
		const float Weight = FMath::SmoothStep(0.f, 1.f, AirWeight);
		const float Down = FMath::GetMappedRangeValueClamped(FVector2f(200.f, -500.f), FVector2f(0.f, 1.f), static_cast<float>(State.Velocity.Z));
		const double Paddle = FMath::Sin(GetWorld()->GetTimeSeconds() * 7.0 + Side * UE_PI) * 4.0 * Down;
		Place = FMath::Lerp(Place, ToMesh(26.0 + Paddle, Outward * FMath::Lerp(34.0, 50.0, Down), Hip + FMath::Lerp(14.0, 34.0, Down)), Weight);
		Fingers = FMath::Lerp(Fingers, ToMesh(0.8, 0.6 * Outward, -0.15), Weight).GetSafeNormal();
		Thumb = FMath::Lerp(Thumb, ToMesh(0.35, -0.6 * Outward, 0.6), Weight).GetSafeNormal();
	}
	FTransform Hand(Frame(Fingers, Thumb) * Frame(FVector::XAxisVector, FVector::ZAxisVector).Inverse(), Place);

	if (State.Stance == EStratumStance::Ladder && State.Ladder)
	{
		// Every hand takes every second rung, against the foot on its side. Near the top the rails go on, so there is always something to hold.
		const FTransform& ToWorldTransform = GetComponentTransform();
		const double Offset = (1 - Side) * RungDistance;
		const double Body = State.Ladder->ToLocal(State.Floor).Z;
		const double Rungs = (Body + 142.0 - Offset) / (2.0 * RungDistance);
		const double Rung = FMath::FloorToDouble(Rungs);
		const double Move = FMath::SmoothStep(0.6, 1.0, Rungs - Rung);
		const FVector Grip(3.0 + 9.0 * FMath::Sin(UE_PI * Move), (Side == 0 ? 1.0 : -1.0) * State.Ladder->Width * 0.32,
			Offset + FirstRung + (Rung + Move) * 2.0 * RungDistance);
		// The palm lies on the rung from above, the fingers go over it and down on the other side.
		const FVector Over = ToWorldTransform.InverseTransformVectorNoScale(State.Ladder->GetActorTransform().TransformVectorNoScale(FVector(-0.75, 0.0, 0.65)));
		const FVector Inward = ToWorldTransform.InverseTransformVectorNoScale(State.Ladder->GetActorTransform().TransformVectorNoScale(FVector(0.0, Side == 0 ? -1.0 : 1.0, 0.0)));
		LastLadderHand[Side] = FTransform(Frame(Over, Inward) * Frame(FVector::XAxisVector, FVector::ZAxisVector).Inverse(),
			ToWorldTransform.InverseTransformPosition(State.Ladder->ToWorld(Grip)));
	}
	if (LadderWeight > 0.f)
	{
		Hand.BlendWith(LastLadderHand[Side], FMath::SmoothStep(0.f, 1.f, LadderWeight));
	}

	// The caller expects a controller in the world.
	return FTransform(GetComponentQuat() * Hand.GetRotation(), GetComponentTransform().TransformPosition(Hand.GetLocation()));
}

void UStratumBodyComponent::CurlFingers(int32 Side, float Amount)
{
	const FTransform Hand = GetBone(Bones.Hand[Side]);
	const FQuat Turned = Hand.GetRotation() * RestMesh[Bones.Hand[Side]].GetRotation().Inverse();
	// Fingers bend around the line from the little finger to the index finger. Towards the palm is the other way round on the other hand.
	const FVector Across = Turned.RotateVector(RestMesh[Bones.Index[Side]].GetLocation() - RestMesh[Bones.Pinky[Side]].GetLocation()).GetSafeNormal();
	const FQuat Bend(Across, FMath::DegreesToRadians(75.f * Amount) * (Side == 0 ? 1.f : -1.f));
	for (int32 Finger = 0; Finger < 4; ++Finger)
	{
		for (const int32 Bone : Bones.Fingers[Side][Finger])
		{
			FTransform Transform = GetBone(Bone);
			Transform.SetRotation(Bend * Transform.GetRotation());
			SetBone(Bone, Transform);
		}
	}
}

void UStratumBodyComponent::PoseArm(int32 Side, const FTransform& Controller, double MaxStretch)
{
	const FTransform& ToWorld = GetComponentTransform();
	const FVector Fingers = ToWorld.InverseTransformVectorNoScale(Controller.GetUnitAxis(EAxis::X));
	const FVector Thumb = ToWorld.InverseTransformVectorNoScale(Controller.GetUnitAxis(EAxis::Z));

	// A controller lies in the palm, pointing where the fingers point, with the thumb on top.
	const FTransform& RestHand = RestMesh[Bones.Hand[Side]];
	const FVector RestFingers = RestMesh[Bones.Middle[Side]].GetLocation() - RestHand.GetLocation();
	const FVector RestThumb = RestMesh[Bones.Index[Side]].GetLocation() - RestMesh[Bones.Pinky[Side]].GetLocation();
	const FQuat HandRotation = StratumBody::Frame(Fingers, Thumb) * StratumBody::Frame(RestFingers, RestThumb).Inverse() * RestHand.GetRotation();
	const FVector Wrist = ToWorld.InverseTransformPosition(Controller.GetLocation()) - Fingers * RestFingers.Size() * 0.6;

	// The shoulder gives way a little towards the hand.
	const FVector Shoulder = GetBone(Bones.UpperArm[Side]).GetLocation();
	FTransform Clavicle = GetBone(Bones.Clavicle[Side]);
	const FQuat Reach = FQuat::FindBetweenNormals((Shoulder - Clavicle.GetLocation()).GetSafeNormal(), (Wrist - Clavicle.GetLocation()).GetSafeNormal());
	Clavicle.SetRotation(FQuat::Slerp(FQuat::Identity, Reach, 0.15) * Clavicle.GetRotation());
	SetBone(Bones.Clavicle[Side], Clavicle);

	const FVector Back(0.0, -1.0, 0.0);
	const FVector Elbow = StratumBody::ToMesh(-0.6, Side == 0 ? -0.35 : 0.35, -0.7);
	SolveLimb(Bones.UpperArm[Side], Bones.LowerArm[Side], Bones.Hand[Side], Wrist, HandRotation, Back, Elbow, MaxStretch);

	// The forearm twists along with the hand, or the wrist looks wrung out.
	const FTransform Forearm = GetBone(Bones.LowerArm[Side]);
	const FVector Axis = (Wrist - Forearm.GetLocation()).GetSafeNormal();
	const FQuat Unturned = Forearm.GetRotation() * RestMesh[Bones.LowerArm[Side]].GetRotation().Inverse() * RestHand.GetRotation();
	const float Roll = FMath::UnwindRadians(static_cast<float>((HandRotation * Unturned.Inverse()).GetNormalized().GetTwistAngle(Axis)));
	const double Length = FVector::Dist(RestMesh[Bones.LowerArm[Side]].GetLocation(), RestHand.GetLocation());
	for (const int32 Twist : Bones.ForearmTwist[Side])
	{
		const float Part = FVector::Dist(RestMesh[Bones.LowerArm[Side]].GetLocation(), RestMesh[Twist].GetLocation()) / Length;
		FTransform Transform = GetBone(Twist);
		Transform.SetRotation(FQuat(Axis, Roll * FMath::Clamp(Part, 0.f, 1.f)) * Transform.GetRotation());
		SetBone(Twist, Transform);
	}
}

void UStratumBodyComponent::SolveLimb(int32 Upper, int32 Lower, int32 End, const FVector& Target, const FQuat& EndRotation,
	const FVector& OldPole, const FVector& NewPole, double MaxStretch)
{
	FTransform UpperBone = GetBone(Upper);
	FTransform LowerBone = GetBone(Lower);
	FTransform EndBone = GetBone(End);
	const FVector Root = UpperBone.GetLocation();
	const FVector OldUpper = LowerBone.GetLocation() - Root;
	const FVector OldLower = EndBone.GetLocation() - LowerBone.GetLocation();
	const FVector OldHinge = FVector::CrossProduct(OldUpper, OldPole);

	double UpperLength = OldUpper.Size();
	double LowerLength = OldLower.Size();
	double Distance = FVector::Dist(Root, Target);
	const double Stretch = FMath::Clamp(Distance / ((UpperLength + LowerLength) * 0.999), 1.0, MaxStretch);
	UpperLength *= Stretch;
	LowerLength *= Stretch;
	Distance = FMath::Clamp(Distance, FMath::Abs(UpperLength - LowerLength) + 1.0, (UpperLength + LowerLength) * 0.999);

	const FVector Direction = (Target - Root).GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
	// If the pole points along the limb, the old bend is as good as any.
	const FVector Bend = (NewPole - Direction * FVector::DotProduct(NewPole, Direction)).GetSafeNormal(0.01, OldPole);
	const FVector NewHinge = FVector::CrossProduct(Direction, Bend);

	const double Cos = FMath::Clamp((FMath::Square(UpperLength) + FMath::Square(Distance) - FMath::Square(LowerLength)) / (2.0 * UpperLength * Distance), -1.0, 1.0);
	const double Sin = FMath::Sqrt(1.0 - Cos * Cos);
	const FVector Joint = Root + (Direction * Cos + Bend * Sin) * UpperLength;
	const FVector EndPoint = Root + Direction * Distance;

	UpperBone.SetRotation((StratumBody::Frame(Joint - Root, NewHinge) * StratumBody::Frame(OldUpper, OldHinge).Inverse() * UpperBone.GetRotation()).GetNormalized());
	LowerBone.SetRotation((StratumBody::Frame(EndPoint - Joint, NewHinge) * StratumBody::Frame(OldLower, OldHinge).Inverse() * LowerBone.GetRotation()).GetNormalized());
	LowerBone.SetLocation(Joint);
	EndBone.SetRotation(EndRotation.GetNormalized());
	EndBone.SetLocation(EndPoint);
	SetBone(Upper, UpperBone);
	SetBone(Lower, LowerBone);
	SetBone(End, EndBone);
}

FTransform UStratumBodyComponent::GetBone(int32 Bone) const
{
	const FReferenceSkeleton& Skeleton = BodyMesh->GetRefSkeleton();
	FTransform Transform = BoneSpaceTransforms[Bone];
	for (int32 Parent = Skeleton.GetParentIndex(Bone); Parent != INDEX_NONE; Parent = Skeleton.GetParentIndex(Parent))
	{
		Transform = Transform * BoneSpaceTransforms[Parent];
	}
	return Transform;
}

void UStratumBodyComponent::SetBone(int32 Bone, const FTransform& Transform)
{
	const int32 Parent = BodyMesh->GetRefSkeleton().GetParentIndex(Bone);
	BoneSpaceTransforms[Bone] = Parent == INDEX_NONE ? Transform : Transform.GetRelativeTransform(GetBone(Parent));
	BoneSpaceTransforms[Bone].NormalizeRotation();
}
