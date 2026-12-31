#include "Player/StratumBodyComponent.h"

#include "CollisionQueryParams.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/HitResult.h"
#include "Engine/Level.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "Player/StratumHandComponent.h"
#include "Stratum.h"
#include "World/StratumLadder.h"

namespace StratumBody
{
	TAutoConsoleVariable<int32> CVarBody(TEXT("Stratum.Body"), 1, TEXT("0 hides the body of the player, to compare pictures and frame times."));

	TAutoConsoleVariable<int32> CVarBodyShadow(TEXT("Stratum.BodyShadow"), 1, TEXT("0: the body of the player throws no shadow, to compare pictures and frame times. Only read when it is made."));

	/** In the order of EPart. */
	const TCHAR* const MeshNames[] = { TEXT("Hips"), TEXT("Waist"), TEXT("Chest"), TEXT("UpperArm"), TEXT("Forearm"), TEXT("Thigh"), TEXT("Shin"), TEXT("Boot"), TEXT("Toe") };

	/** The body the meshes were made for, see build_kit_player.py. All heights are above the ground. */
	constexpr double EyeHeight = 167.0;
	constexpr double NeckHeight = 148.0;
	constexpr double PelvisHeight = 98.0;
	constexpr double WaistAbovePelvis = 10.0;
	constexpr double RibsAboveWaist = 14.0;
	const FVector NeckInRibs(-1.0, 0.0, 26.0);
	/** Where the shoulder blade turns, and the joint of the arm. Mirrored for the left side. */
	const FVector CollarInRibs(-1.0, 3.0, 21.0);
	const FVector ShoulderInRibs(-1.0, 17.5, 19.0);
	const FVector HipInPelvis(0.0, 9.2, -5.0);
	constexpr double UpperArmLength = 29.0;
	constexpr double ForearmLength = 26.0;
	constexpr double ThighLength = 43.0;
	constexpr double ShinLength = 41.0;
	constexpr double AnkleHeight = 9.0;
	/** From the ankle to where the toes bend. */
	const FVector BallInFoot(12.0, 0.0, -7.5);
	constexpr double HipWidth = 9.2;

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

	FQuat Frame(const FVector& X, const FVector& Z)
	{
		return FQuat(FRotationMatrix::MakeFromXZ(X, Z));
	}

	/** Side is 0 for left and 1 for right. */
	FVector Mirror(const FVector& Right, int32 Side)
	{
		return FVector(Right.X, Side == 0 ? -Right.Y : Right.Y, Right.Z);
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

	// Every pose puts all parts into the world. If they also moved along with the capsule, each of them would move twice.
	SetUsingAbsoluteLocation(true);
	SetUsingAbsoluteRotation(true);
	SetUsingAbsoluteScale(true);

	constexpr int32 MeshCount = UE_ARRAY_COUNT(StratumBody::MeshNames);
	static_assert(MeshCount == UE_ARRAY_COUNT(Meshes) && MeshCount == UpperArm + (PartCount - UpperArm) / 2);
	for (int32 Index = 0; Index < MeshCount; ++Index)
	{
		// Quiet, because the game works without the body. Prepare() logs it once.
		const FString Path = FString::Printf(TEXT("/Game/Stratum/Greybox/SM_Player_%s.SM_Player_%s"), StratumBody::MeshNames[Index], StratumBody::MeshNames[Index]);
		Meshes[Index] = StratumFindPlayerMesh(*Path);
	}
	HeadMesh = StratumFindPlayerMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	NeckMesh = StratumFindPlayerMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
}

void UStratumBodyComponent::BeginPlay()
{
	Super::BeginPlay();
	// Not when it is first seen, that would be a hitch in the middle of the game.
	Prepare();
	for (const ULevel* Level : GetWorld()->GetLevels())
	{
		if (Level && Level->bIsVisible)
		{
			LightShadows(*Level);
		}
	}
	LevelHandle = FWorldDelegates::LevelAddedToWorld.AddUObject(this, &UStratumBodyComponent::OnLevelAdded);
}

void UStratumBodyComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	FWorldDelegates::LevelAddedToWorld.Remove(LevelHandle);
	Super::EndPlay(EndPlayReason);
}

void UStratumBodyComponent::OnLevelAdded(ULevel* Level, UWorld* World)
{
	if (Level && World == GetWorld())
	{
		LightShadows(*Level);
	}
}

void UStratumBodyComponent::LightShadows(const ULevel& Level) const
{
	if (Head.IsEmpty())
	{
		return;
	}
	for (const AActor* Actor : Level.Actors)
	{
		if (!Actor || Actor == GetOwner())
		{
			continue;
		}
		Actor->ForEachComponent<ULightComponent>(false, [](ULightComponent* Light)
		{
			// The others would only be made anew for nothing. Who gets shadows later goes through UStratumGraphics::SetUpLamp.
			if (Light->CastShadows)
			{
				LightShadow(*Light);
			}
		});
	}
}

void UStratumBodyComponent::LightShadow(ULightComponent& Light)
{
	Light.SetLightingChannels(true, true, false);
}

UStaticMeshComponent* UStratumBodyComponent::AddShadow(UStaticMeshComponent& Part, UStaticMesh* Mesh)
{
	const UStratumBodyComponent* Body = Part.GetOwner()->FindComponentByClass<UStratumBodyComponent>();
	if (StratumBody::CVarBodyShadow.GetValueOnGameThread() == 0 || (Body && !Body->bThrowsShadow))
	{
		return nullptr;
	}
	UStaticMeshComponent* Shadow = NewObject<UStaticMeshComponent>(Part.GetOwner(), NAME_None, RF_Transient);
	Shadow->SetupAttachment(&Part);
	Shadow->SetStaticMesh(Mesh ? Mesh : Part.GetStaticMesh().Get());
	Shadow->SetCollisionProfileName(TEXT("NoCollision"));
	Shadow->SetGenerateOverlapEvents(false);
	Shadow->SetCanEverAffectNavigation(false);
	Shadow->bReceivesDecals = false;
	Shadow->bAffectDistanceFieldLighting = false;
	Shadow->bAffectDynamicIndirectLighting = false;
	// Never seen, only its shadow
	Shadow->SetHiddenInGame(true);
	Shadow->SetCastShadow(true);
	Shadow->bCastHiddenShadow = true;
	Shadow->SetLightingChannels(false, true, false);
	Shadow->BoundsScale = Part.BoundsScale;
	Shadow->bUseAttachParentBound = Part.bUseAttachParentBound;
	Shadow->RegisterComponent();
	return Shadow;
}

void UStratumBodyComponent::ShowShadows(const AActor& Body, bool bShow)
{
	Body.ForEachComponent<UStaticMeshComponent>(false, [bShow](UStaticMeshComponent* Part)
	{
		if (Part->LightingChannels.bChannel1 && !Part->LightingChannels.bChannel0)
		{
			Part->SetCastHiddenShadow(bShow);
		}
	});
}

bool UStratumBodyComponent::HasShadow() const
{
	return !Head.IsEmpty() && StratumBody::CVarBody.GetValueOnGameThread() != 0;
}

bool UStratumBodyComponent::SetShown(bool bShow)
{
	bShow = bShow && StratumBody::CVarBody.GetValueOnGameThread() != 0 && Prepare();
	if (!Parts.IsEmpty() && bShow != Parts[0]->GetVisibleFlag())
	{
		for (UStaticMeshComponent* Part : Parts)
		{
			Part->SetVisibility(bShow);
		}
		bFresh = true;
	}
	return bShow;
}

bool UStratumBodyComponent::Prepare()
{
	if (!Parts.IsEmpty() || bFailed)
	{
		return !bFailed;
	}
	for (const UStaticMesh* Mesh : Meshes)
	{
		if (!Mesh)
		{
			UE_LOG(LogStratum, Warning, TEXT("The meshes of the body are missing, so the player has none. Run build_kit_player.py"));
			bFailed = true;
			return false;
		}
	}

	for (int32 Index = 0; Index < PartCount; ++Index)
	{
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(GetOwner(), NAME_None, RF_Transient);
		Part->SetupAttachment(this);
		Part->SetStaticMesh(Meshes[Index < UpperArm ? Index : UpperArm + (Index - UpperArm) / 2]);
		Part->SetCollisionProfileName(TEXT("NoCollision"));
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		// The shadow is a part of its own, see AddShadow
		Part->SetCastShadow(false);
		Part->bReceivesDecals = false;
		// Whatever moves in there is drawn into the distance map of the scene again, every frame.
		Part->bAffectDistanceFieldLighting = false;
		Part->SetOnlyOwnerSee(true);
		Part->SetVisibility(false);
		Part->RegisterComponent();
		Parts.Add(Part);
		AddShadow(*Part);
	}
	// Moved by PoseHead, so they hang on the chest only to have something to hang on
	for (UStaticMesh* Mesh : { HeadMesh.Get(), HeadMesh.Get(), NeckMesh.Get() })
	{
		if (UStaticMeshComponent* Shadow = Mesh ? AddShadow(*Parts[EPart::Chest], Mesh) : nullptr)
		{
			Head.Add(Shadow);
		}
	}
	return true;
}

void UStratumBodyComponent::SetOnlyOwnerSee(bool bOnly)
{
	for (UStaticMeshComponent* Part : Parts)
	{
		Part->SetOnlyOwnerSee(bOnly);
	}
	if (const AActor* Owner = GetOwner())
	{
		Owner->ForEachComponent<UStratumHandComponent>(false, [bOnly](UStratumHandComponent* Glove) { Glove->SetOnlyOwnerSee(bOnly); });
	}
}

void UStratumBodyComponent::HangForearms(USceneComponent* LeftGlove, USceneComponent* RightGlove)
{
	if (!Parts.IsEmpty())
	{
		Parts[EPart::Forearm]->AttachToComponent(LeftGlove, FAttachmentTransformRules::KeepWorldTransform);
		Parts[EPart::Forearm + 1]->AttachToComponent(RightGlove, FAttachmentTransformRules::KeepWorldTransform);
	}
}

void UStratumBodyComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	OnLateTick.ExecuteIfBound(DeltaTime);
}

void UStratumBodyComponent::AddYaw(float Degrees)
{
	ChestYaw = FMath::UnwindDegrees(ChestYaw + Degrees);
	FeetYaw = FMath::UnwindDegrees(FeetYaw + Degrees);
}

void UStratumBodyComponent::ShiftBy(const FVector& Offset)
{
	// Nothing here moves with the pawn. The next pose takes this back.
	AddWorldOffset(Offset);
}

void UStratumBodyComponent::Land(float Strength)
{
	DipTarget = FMath::Max(DipTarget, FMath::Lerp(3.f, 13.f, Strength));
}

void UStratumBodyComponent::Pose(const FStratumBodyState& State, float DeltaSeconds)
{
	if (Parts.IsEmpty())
	{
		return;
	}
	if (!GetRelativeLocation().IsZero())
	{
		SetRelativeLocation(FVector::ZeroVector);
	}

	// How big the player is. The body is scaled to it, so its feet reach the ground from below the eyes.
	float Eyes = State.Eyes.Z - State.Floor.Z;
	if (State.bTracked)
	{
		// Crouching must not shrink the body.
		StandingEyes = bFresh ? FMath::Max(Eyes, 150.f) : FMath::Max(StandingEyes, FMath::Min(Eyes, 200.f));
		Eyes = StandingEyes;
	}
	const double Scale = FMath::Clamp(Eyes / StratumBody::EyeHeight, 0.85, 1.15) * StratumBody::SlackScale;
	if (State.bTracked)
	{
		// From the neck, because the eyes also sink when they only look down.
		const double NeckDrop = (StratumBody::EyeHeight - StratumBody::NeckHeight) * Scale;
		UpdateLegs(GetNeck(State, NeckDrop).Z + NeckDrop - State.Floor.Z, DeltaSeconds);
		constexpr double Shortest = 0.45;
		/** In cm of the body. Takes back a part of SlackScale, which bends the knees more than somebody does who just stands there. */
		constexpr double Straighter = 2.0;
		Legs = FMath::Clamp(1.0 - ((StandingEyes - RestingEyes) / Scale + Straighter) / (StratumBody::ThighLength + StratumBody::ShinLength), Shortest, 1.0);
	}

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
	Space = FTransform(FRotator(0.f, ChestYaw, 0.f), State.Floor, FVector(Scale));
	UpdateGait(State, DeltaSeconds);

	// Both feet first: how low they are decides how far the hips sink on stairs.
	FFootPose Feet[2];
	for (int32 Side = 0; Side < 2; ++Side)
	{
		FFootPose& Foot = Feet[Side];
		Foot = GetGroundFoot(State, Side, DeltaSeconds);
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
	}
	PoseTorso(State);
	PoseHead(State);
	for (int32 Side = 0; Side < 2; ++Side)
	{
		PoseLeg(Side, Feet[Side]);
		PoseArm(Side, State.bTracked ? State.Hands[Side] : GetFreeHand(State, Side), State.bTracked, DeltaSeconds);
	}
	bFresh = false;
}

FVector UStratumBodyComponent::GetNeck(const FStratumBodyState& State, double Drop)
{
	// The eyes turn a little around the top of the neck, but most of it is the neck that bends. So looking down moves them forward over the chest.
	const FQuat Head = State.View.Quaternion();
	const FQuat Bent = FQuat::Slerp(FRotator(0.0, State.Yaw, 0.0).Quaternion(), Head, 0.7);
	return State.Eyes + Head.RotateVector(FVector(-5.0, 0.0, -3.0)) + Bent.RotateVector(FVector(-4.0, 0.0, 3.0 - Drop));
}

void UStratumBodyComponent::UpdateLegs(float Height, float DeltaSeconds)
{
	// Whoever keeps the head low and steady for this long sits in a chair, and in the game that stands. A crouch in between bends the knees.
	constexpr float SitsAfter = 5.f;
	constexpr float Sway = 6.f;
	constexpr float SettleRate = 1.5f;
	if (bFresh || FMath::Abs(Height - SteadyEyes) > Sway)
	{
		SteadyEyes = Height;
		SteadyTime = 0.f;
	}
	SteadyTime += DeltaSeconds;
	if (bFresh || Height >= RestingEyes)
	{
		// Standing up counts at once, or the feet would leave the ground.
		RestingEyes = FMath::Min(Height, StandingEyes);
	}
	else if (SteadyTime > SitsAfter)
	{
		RestingEyes = FMath::FInterpTo(RestingEyes, FMath::Max(Height, FMath::Min(SteadyEyes, RestingEyes)), DeltaSeconds, SettleRate);
	}
	Crouch = FMath::Max(RestingEyes - Height, 0.f);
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
	const FVector Wanted = Space.InverseTransformVectorNoScale(State.Velocity * FVector(1.0, 1.0, 0.0));
	Walk = bFresh ? Wanted : FMath::Lerp(Wanted, Walk, FMath::Exp(-12.f * DeltaSeconds));
	const float Speed = Walk.Size();
	const float WantedWalk = State.Stance == EStratumStance::Ground ? FMath::GetMappedRangeValueClamped(FVector2f(15.f, 80.f), FVector2f(0.f, 1.f), Speed) : 0.f;
	WalkWeight = bFresh ? WantedWalk : FMath::FInterpConstantTo(WalkWeight, WantedWalk, DeltaSeconds, 6.f);

	// The legs turn towards the way they walk, backward they turn away from it.
	const float Behind = FMath::UnwindDegrees(FeetYaw - ChestYaw);
	if (WalkWeight > 0.05f && Speed > 15.f)
	{
		const float Angle = FMath::RadiansToDegrees(FMath::Atan2(Walk.Y, Walk.X));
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
	Foot.Location = StratumBody::Yaw(LegYaw).RotateVector(FVector(-0.35 * StratumBody::BallInFoot.X - 3.0 * Outward, Outward * StratumBody::HipWidth * 1.05, 0.0));

	const float Scale = Space.GetScale3D().X;
	const float Speed = Walk.Size();
	const float FootPhase = FMath::Frac(Phase + 0.5f * Side);
	if (WalkWeight > 0.f)
	{
		// Part of the time a foot is on the ground, it moves back exactly as fast as the body moves forward.
		const float Stance = Speed <= 400.f ? FMath::GetMappedRangeValueClamped(FVector2f(100.f, 400.f), FVector2f(0.6f, 0.36f), Speed)
			: FMath::GetMappedRangeValueClamped(FVector2f(400.f, 560.f), FVector2f(0.36f, 0.27f), Speed);
		const float Reach = FMath::Min(Stance * State.StepLength / Scale, 42.f * Legs);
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
		const FVector LegForward = StratumBody::Yaw(LegYaw).RotateVector(FVector::ForwardVector);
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
		const FVector Sole = Space.TransformPosition(Foot.Location);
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
	Foot.Location = FVector(Forward + Sway, (bLeft ? -1.f : 1.f) * StratumBody::HipWidth * 1.15, Up);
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

	const double Scale = Space.GetScale3D().X;
	// The climber looks along -X of the ladder, so its right side is -Y.
	const FVector Sole(StratumBody::BallInFoot.X * Scale + 7.0 * FMath::Sin(UE_PI * Move), (Side == 0 ? 1.0 : -1.0) * StratumBody::HipWidth * Scale,
		FMath::Max(Offset + (Rung + Move) * 2.0 * StratumBody::RungDistance, 0.0) + 2.0);

	FFootPose Foot;
	Foot.Location = Space.InverseTransformPosition(State.Ladder->ToWorld(Sole));
	Foot.Yaw = FMath::UnwindDegrees(State.Ladder->GetActorRotation().Yaw + 180.f - ChestYaw);
	Foot.HeelUp = -5.f;
	return Foot;
}

void UStratumBodyComponent::PoseTorso(const FStratumBodyState& State)
{
	using namespace StratumBody;
	const double Scale = Space.GetScale3D().X;
	const double NeckDrop = (EyeHeight - NeckHeight) * Scale;
	const double TorsoLength = NeckHeight - PelvisHeight;

	// Where the neck has to be, and which way the spine tilts from the hips to it.
	FVector Neck;
	FVector Tilt;
	if (State.bTracked)
	{
		Neck = GetNeck(State, NeckDrop);
		const FVector Lean = Space.InverseTransformVectorNoScale((Neck - State.Floor) * FVector(1.0, 1.0, 0.0)) * 0.6 / (TorsoLength * Scale);
		Tilt = Lean.GetClampedToMaxSize(0.6) + FVector::ForwardVector * FMath::Min(Crouch * 0.008, 0.6);
	}
	else
	{
		// This camera stays where it is, so instead the chest gives way. It leans back, otherwise it would hide the legs.
		const float LookDown = FMath::SmoothStep(15.f, 75.f, static_cast<float>(-FRotator::NormalizeAxis(State.View.Pitch)));
		const FVector Ahead = FRotator(0.0, State.View.Yaw, 0.0).Vector();
		const float Bob = 1.5f * FMath::Cos(4.f * UE_PI * Phase) * WalkWeight;
		const float LowFoot = FMath::Clamp(FMath::Min(FootFloor[0], FootFloor[1]), -10.f, 0.f);
		Neck = State.Eyes - Ahead * (15.0 + 10.0 * LookDown) - FVector(0.0, 0.0, NeckDrop + Dip + 2.0 + Bob - LowFoot);
		Tilt = Space.InverseTransformVectorNoScale(-Ahead) * FMath::Tan(FMath::DegreesToRadians(4.f + 9.f * LookDown));
	}

	// The hips turn half of the way with the legs, and the spine turns back to the chest.
	const float HipYaw = FMath::UnwindDegrees(FeetYaw - ChestYaw) * 0.5f;
	const FQuat FullTilt = FQuat::FindBetweenNormals(FVector::UpVector, (FVector::UpVector + Tilt).GetSafeNormal());
	auto Turn = [HipYaw, &FullTilt](float Part)
	{
		return FQuat::Slerp(FQuat::Identity, FullTilt, FMath::Lerp(0.3f, 1.f, Part)) * Yaw(HipYaw * (1.f - Part));
	};
	const FQuat PelvisTurn = Turn(0.f);
	const FQuat WaistTurn = Turn(0.5f);
	const FQuat RibsTurn = Turn(1.f);

	// From the neck down, so that it is exactly in its place. The legs bend to fit.
	Ribs = FTransform(RibsTurn, Space.InverseTransformPosition(Neck) - RibsTurn.RotateVector(NeckInRibs));
	const FVector Spine = Ribs.GetLocation() - WaistTurn.RotateVector(FVector(0.0, 0.0, RibsAboveWaist));
	Pelvis = FTransform(PelvisTurn, Spine - PelvisTurn.RotateVector(FVector(0.0, 0.0, WaistAbovePelvis)));

	Place(EPart::Hips, Pelvis.GetLocation(), PelvisTurn);
	Place(EPart::Waist, Spine, WaistTurn);
	Place(EPart::Chest, Ribs.GetLocation(), RibsTurn);
}

void UStratumBodyComponent::PoseHead(const FStratumBodyState& State)
{
	using namespace StratumBody;
	constexpr int32 HeadParts = 3;
	if (Head.Num() < HeadParts)
	{
		return;
	}
	const double Scale = Space.GetScale3D().X;
	/** The shapes of the engine are this large. */
	constexpr double ShapeSize = 100.0;
	const FQuat View = State.View.Quaternion();
	const FVector Skull = State.Eyes + View.RotateVector(FVector(-8.5, 0.0, 3.0) * Scale);
	const FVector Jaw = State.Eyes + View.RotateVector(FVector(-5.0, 0.0, -6.5) * Scale);
	Head[0]->SetWorldTransform(FTransform(View, Skull, FVector(20.0, 15.6, 21.0) * Scale / ShapeSize));
	Head[1]->SetWorldTransform(FTransform(View, Jaw, FVector(14.0, 12.0, 13.0) * Scale / ShapeSize));

	const FVector Below = Space.TransformPosition(Ribs.TransformPosition(NeckInRibs - FVector(0.0, 0.0, 6.0)));
	const FVector Up = Skull - Below;
	Head[2]->SetWorldTransform(FTransform(FQuat::FindBetweenVectors(FVector::UpVector, Up), (Skull + Below) * 0.5, FVector(11.0 * Scale, 11.0 * Scale, Up.Size()) / ShapeSize));
}

void UStratumBodyComponent::PoseLeg(int32 Side, const FFootPose& Foot)
{
	using namespace StratumBody;
	const FQuat FootYaw = Yaw(Foot.Yaw);
	const double Angle = FMath::DegreesToRadians(Foot.HeelUp);
	const FQuat FootTurn = FootYaw * FQuat::FindBetweenNormals(FVector::ForwardVector, FVector(FMath::Cos(Angle), 0.0, -FMath::Sin(Angle)));

	FVector Ankle = Foot.Location + FVector(0.0, 0.0, AnkleHeight);
	if (Foot.HeelUp > 0.f)
	{
		// The foot rolls over the ball, so the toes stay on the ground.
		Ankle += FootYaw.RotateVector(BallInFoot) - FootTurn.RotateVector(BallInFoot);
	}

	const FVector HipForward = Pelvis.GetRotation().GetForwardVector();
	// Knees point between hips and toes, slightly outward.
	const FVector Knee = HipForward + FootYaw.GetForwardVector() + Mirror(FVector(0.0, 0.15, 0.0), Side);
	const FVector Hip = Pelvis.TransformPosition(Mirror(HipInPelvis, Side));
	const FLimb Leg = SolveLimb(Hip, Ankle, ThighLength * Legs, ShinLength * Legs, Knee, HipForward, 1.0);

	Place(EPart::Thigh + Side, Hip, Frame(Leg.Joint - Hip, Leg.Bend), Legs);
	Place(EPart::Shin + Side, Leg.Joint, Frame(Leg.End - Leg.Joint, Leg.Bend), Legs);
	Place(EPart::Boot + Side, Leg.End, FootTurn);
	Place(EPart::Toe + Side, Leg.End + FootTurn.RotateVector(BallInFoot), Foot.HeelUp > 0.f ? FootYaw : FootTurn);
}

FTransform UStratumBodyComponent::GetFreeHand(const FStratumBodyState& State, int32 Side)
{
	using namespace StratumBody;
	const double Outward = Side == 0 ? -1.0 : 1.0;
	// Everything here is in body space. An arm swings against the leg on its side. Sprinting bends the elbows and swings wider.
	const float Speed = Walk.Size();
	const float Run = FMath::SmoothStep(420.f, 540.f, Speed) * WalkWeight;
	const float FootPhase = FMath::Frac(Phase + 0.5f * Side);
	const float Swing = -FMath::Cos(2.f * UE_PI * FootPhase) * WalkWeight * (bBackward ? -0.6f : 1.f)
		* FMath::GetMappedRangeValueClamped(FVector2f(50.f, 400.f), FVector2f(0.3f, 1.f), Speed);
	const double Breath = FMath::Sin(GetWorld()->GetTimeSeconds() * 1.4) * 0.6;

	// Below the shoulder and nearly straight, or the forearm would not come out of the cuff of the glove.
	const FVector Hanging(Ribs.GetLocation().X + 15.0 + 15.0 * Swing, Outward * (26.0 - 3.0 * FMath::Max(Swing, 0.f)), Ribs.GetLocation().Z - 37.0 + 6.0 * FMath::Max(Swing, 0.f) + Breath);
	const FVector Running(24.0 + 18.0 * Swing, Outward * (25.0 - 6.0 * FMath::Max(Swing, 0.f)), PelvisHeight + 17.0 + 12.0 * Swing);
	FVector Location = FMath::Lerp(Hanging, Running, Run);
	FVector Fingers = FMath::Lerp(FVector(0.35 + 0.35 * Swing, -0.1 * Outward, -1.0), FVector(1.0, -0.35 * Outward, 0.25 + 0.4 * Swing), Run).GetSafeNormal();
	FVector Thumb = FMath::Lerp(FVector(1.0, -0.35 * Outward, 0.35), FVector(-0.25, -0.2 * Outward, 1.0), Run).GetSafeNormal();

	// In the air the arms go out to keep the balance, higher the faster it goes down.
	if (AirWeight > 0.f)
	{
		const float Weight = FMath::SmoothStep(0.f, 1.f, AirWeight);
		const float Down = FMath::GetMappedRangeValueClamped(FVector2f(200.f, -500.f), FVector2f(0.f, 1.f), static_cast<float>(State.Velocity.Z));
		const double Paddle = FMath::Sin(GetWorld()->GetTimeSeconds() * 7.0 + Side * UE_PI) * 4.0 * Down;
		Location = FMath::Lerp(Location, FVector(26.0 + Paddle, Outward * FMath::Lerp(34.0, 50.0, Down), PelvisHeight + FMath::Lerp(14.0, 34.0, Down)), Weight);
		Fingers = FMath::Lerp(Fingers, FVector(0.8, 0.6 * Outward, -0.15), Weight).GetSafeNormal();
		Thumb = FMath::Lerp(Thumb, FVector(0.35, -0.6 * Outward, 0.6), Weight).GetSafeNormal();
	}
	FTransform Hand(Frame(Fingers, Thumb), Location);

	if (State.Stance == EStratumStance::Ladder && State.Ladder)
	{
		// Every hand takes every second rung, against the foot on its side. Near the top the rails go on, so there is always something to hold.
		const double Offset = (1 - Side) * RungDistance;
		const double Body = State.Ladder->ToLocal(State.Floor).Z;
		const double Rungs = (Body + 142.0 - Offset) / (2.0 * RungDistance);
		const double Rung = FMath::FloorToDouble(Rungs);
		const double Move = FMath::SmoothStep(0.6, 1.0, Rungs - Rung);
		// The rung is in the middle of the fist.
		const FVector Grip(9.0 * FMath::Sin(UE_PI * Move), (Side == 0 ? 1.0 : -1.0) * State.Ladder->Width * 0.32,
			Offset + FirstRung + (Rung + Move) * 2.0 * RungDistance);
		// The palm lies on the rung from the front, the fingers go over it and down on the other side.
		const FTransform& LadderTransform = State.Ladder->GetActorTransform();
		const FVector Over = Space.InverseTransformVectorNoScale(LadderTransform.TransformVectorNoScale(FVector(-0.55, 0.0, 0.85)));
		const FVector Inward = Space.InverseTransformVectorNoScale(LadderTransform.TransformVectorNoScale(FVector(0.0, Side == 0 ? -1.0 : 1.0, 0.0)));
		LastLadderHand[Side] = FTransform(Frame(Over, Inward), Space.InverseTransformPosition(State.Ladder->ToWorld(Grip)));
	}
	if (LadderWeight > 0.f)
	{
		Hand.BlendWith(LastLadderHand[Side], FMath::SmoothStep(0.f, 1.f, LadderWeight));
	}
	return FTransform(Space.GetRotation() * Hand.GetRotation(), Space.TransformPosition(Hand.GetLocation()));
}

void UStratumBodyComponent::PoseArm(int32 Side, const FTransform& Glove, bool bTracked, float DeltaSeconds)
{
	using namespace StratumBody;
	const FVector WristInGlove = UStratumHandComponent::GetWrist(Side == 0);
	const FVector Wrist = Space.InverseTransformPosition(Glove.TransformPositionNoScale(WristInGlove));
	const FQuat Hand = Space.GetRotation().Inverse() * Glove.GetRotation();

	// The shoulder gives way a little towards the hand.
	const FVector Collar = Ribs.TransformPosition(Mirror(CollarInRibs, Side));
	FVector Shoulder = Ribs.TransformPosition(Mirror(ShoulderInRibs, Side));
	const FQuat Reach = FQuat::FindBetweenNormals((Shoulder - Collar).GetSafeNormal(), (Wrist - Collar).GetSafeNormal());
	Shoulder = Collar + FQuat::Slerp(FQuat::Identity, Reach, 0.15).RotateVector(Shoulder - Collar);

	FVector Pole = Mirror(FVector(-0.6, 0.35, -0.7), Side);
	if (bTracked)
	{
		// Nobody tracks the elbow, but the hand tells a lot about it: it likes to be behind the hand, so that the wrist stays straight.
		// With the palm down it goes outward, with the palm up it goes in to the ribs.
		const double BackUp = (Side == 0 ? -1.0 : 1.0) * Hand.GetAxisY().Z;
		Pole -= Hand.GetAxisX() * 0.8;
		Pole += BackUp > 0.0 ? Mirror(FVector(0.0, 0.75, 0.3), Side) * BackUp : Mirror(FVector(0.0, 0.35, 0.3), Side) * BackUp;
		ElbowPoles[Side] = bFresh ? Pole : FMath::Lerp(Pole, ElbowPoles[Side], FMath::Exp(-18.f * DeltaSeconds));
		Pole = ElbowPoles[Side];
	}
	// Long arms look better than a hand that is not where the player feels it.
	const FLimb Arm = SolveLimb(Shoulder, Wrist, UpperArmLength, ForearmLength, Pole, FVector::BackwardVector, bTracked ? 1.3 : 1.0);
	const FVector Along = (Arm.End - Arm.Joint).GetSafeNormal();

	// How far the hand is rolled around the forearm. 0 is with the thumb on the other side than the elbow. The sleeve follows a part of it, more towards the wrist.
	// The sine has no jump where a whole turn begins again.
	FQuat Bend;
	FQuat Roll;
	(Frame(Along, -Arm.Bend).Inverse() * Hand).ToSwingTwist(FVector::ForwardVector, Bend, Roll);
	const FQuat SleeveRoll(FVector::ForwardVector, 0.7 * FMath::Sin(Roll.GetTwistAngle(FVector::ForwardVector)));

	Place(EPart::UpperArm + Side, Shoulder, Frame(Arm.Joint - Shoulder, Arm.Bend), Arm.Stretch);
	Place(EPart::Forearm + Side, Arm.Joint, Frame(Along, Arm.Bend) * SleeveRoll, Arm.Stretch);

	// If the arm is too short, the glove stays at its end.
	const FQuat Rotation = Glove.GetRotation();
	Hands[Side] = FTransform(Rotation, Space.TransformPosition(Arm.End) - Rotation.RotateVector(WristInGlove));
	Forearms[Side] = Space.TransformVectorNoScale(Along);
}

UStratumBodyComponent::FLimb UStratumBodyComponent::SolveLimb(const FVector& Root, const FVector& Target, double UpperLength, double LowerLength,
	const FVector& Pole, const FVector& OtherPole, double MaxStretch)
{
	FLimb Limb;
	double Distance = FVector::Dist(Root, Target);
	Limb.Stretch = FMath::Clamp(Distance / ((UpperLength + LowerLength) * 0.999), 1.0, MaxStretch);
	UpperLength *= Limb.Stretch;
	LowerLength *= Limb.Stretch;
	Distance = FMath::Clamp(Distance, FMath::Abs(UpperLength - LowerLength) + 1.0, (UpperLength + LowerLength) * 0.999);

	const FVector Direction = (Target - Root).GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
	// If the pole points along the limb, the other one is as good as any.
	Limb.Bend = (Pole - Direction * FVector::DotProduct(Pole, Direction)).GetSafeNormal(0.01, OtherPole);

	const double Cos = FMath::Clamp((FMath::Square(UpperLength) + FMath::Square(Distance) - FMath::Square(LowerLength)) / (2.0 * UpperLength * Distance), -1.0, 1.0);
	const double Sin = FMath::Sqrt(1.0 - Cos * Cos);
	Limb.Joint = Root + (Direction * Cos + Limb.Bend * Sin) * UpperLength;
	Limb.End = Root + Direction * Distance;
	return Limb;
}

void UStratumBodyComponent::Place(int32 Part, const FVector& Location, const FQuat& Rotation, double Stretch)
{
	const double Scale = Space.GetScale3D().X;
	const FTransform Placed(Space.GetRotation() * Rotation, Space.TransformPosition(Location), FVector(Scale * Stretch, Scale, Scale));
	if (Parts[Part]->GetAttachParent() == this)
	{
		Parts[Part]->SetRelativeTransform(Placed);
	}
	else
	{
		Parts[Part]->SetWorldTransform(Placed);
	}
}
