#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "StratumBodyComponent.generated.h"

class AStratumLadder;
class ULevel;
class ULightComponent;
class UStaticMesh;
class UStaticMeshComponent;

enum class EStratumStance : uint8
{
	Ground,
	Air,
	Ladder
};

/** What a pawn tells its body every frame. All places and directions are in the world. */
struct FStratumBodyState
{
	EStratumStance Stance = EStratumStance::Ground;

	/** The body hangs below the eyes and never moves them. */
	FVector Eyes = FVector::ZeroVector;
	FRotator View = FRotator::ZeroRotator;

	/** The ground under the middle of the body. */
	FVector Floor = FVector::ZeroVector;

	/** Where the chest points. */
	float Yaw = 0.f;

	/** Own movement. Lifts and teleports don't count, or the legs would walk. */
	FVector Velocity = FVector::ZeroVector;

	/** Length of one step at this speed. */
	float StepLength = 75.f;

	/** 0 to 1 over a left and a right step, so feet and step sounds match. Negative without step sounds. */
	float StepPhase = -1.f;

	/** The ladder being climbed, if any. */
	const AStratumLadder* Ladder = nullptr;

	/** VR: the neck follows the head exactly and the arms reach for the hands. */
	bool bTracked = false;
	/** Left and right glove, see UStratumHandComponent. */
	FTransform Hands[2];
};

/**
 * The visible body of the player, posed by code: legs that walk, jump and climb, a torso below the eyes, and arms.
 * In VR the arms reach for the hands, on flat they swing, hold on to rungs and balance in the air.
 * It is made of separate stiff parts, see build_kit_player.py. The gloves are not part of it. It never collides and never moves the camera.
 */
UCLASS()
class STRATUM_API UStratumBodyComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	UStratumBodyComponent();

	/** Shows or hides the body. Returns true if it can be seen. */
	bool SetShown(bool bShow);

	/** Whether body and gloves throw a shadow in the light of the world. The pawn decides, because every lamp with shadows close by costs time for it. Read when the parts are made. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	bool bThrowsShadow = true;

	/** True if the body throws a shadow, also while it is hidden itself. Then it has to be posed. */
	bool HasShadow() const;

	/**
	 * A part that only exists as a shadow, for all lights of the world but not for the lamp the player carries: that one sits right in front of the body, and half the view would be dark.
	 * Lights see it on a lighting channel of its own, see LightShadow. Mesh is that of the part itself if left out.
	 */
	static UStaticMeshComponent* AddShadow(UStaticMeshComponent& Part, UStaticMesh* Mesh = nullptr);

	/** For an actor that is hidden as a whole, because hidden parts go on throwing shadows. */
	static void ShowShadows(const AActor& Body, bool bShow);

	/** From now on this light throws the shadow of the body too. */
	static void LightShadow(ULightComponent& Light);

	void Pose(const FStratumBodyState& State, float DeltaSeconds);

	/** Where the glove belongs after Pose, in the world. 0 is left. */
	const FTransform& GetHand(int32 Side) const { return Hands[Side]; }

	/** From the elbow to the wrist after Pose, in the world. 0 is left. */
	const FVector& GetForearm(int32 Side) const { return Forearms[Side]; }

	/**
	 * VR: a tick of its own, once the pawn, its movement and the controllers have moved. Posed any earlier, the arms trail behind the hands.
	 * Needs PrimaryComponentTick.bCanEverTick.
	 */
	TDelegate<void(float)> OnLateTick;

	/**
	 * VR: the forearms hang on the gloves. The gloves are moved once more right before they are drawn, to where the controllers are by then,
	 * and that takes along only what hangs on them.
	 */
	void HangForearms(USceneComponent* LeftGlove, USceneComponent* RightGlove);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** The view was turned by the game, not by the neck of the player. The body turns along instead of following slowly. */
	void AddYaw(float Degrees);

	/** The body was put somewhere else. The next pose starts from scratch. */
	void Restart() { bFresh = true; }

	/** The world was moved together with the player. */
	void ShiftBy(const FVector& Offset);

	/** Bends the knees. Strength is 0 to 1. */
	void Land(float Strength);

	/** For cameras of tests. Normally only the player sees the own body. Also counts for the gloves. */
	void SetOnlyOwnerSee(bool bOnly);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	/** The parts that exist once come first, then those with a left and a right one. */
	enum EPart
	{
		Hips,
		Waist,
		Chest,
		UpperArm,
		Forearm = UpperArm + 2,
		Thigh = Forearm + 2,
		Shin = Thigh + 2,
		Boot = Shin + 2,
		Toe = Boot + 2,
		PartCount = Toe + 2
	};

	/** One foot, relative to the middle of the body in body space. */
	struct FFootPose
	{
		/** The sole below the ankle. */
		FVector Location = FVector::ZeroVector;
		/** Relative to the chest. */
		float Yaw = 0.f;
		/** The heel is lifted by this angle, or the toes if it is negative. */
		float HeelUp = 0.f;
	};

	/** Two parts with a joint between them, in body space. */
	struct FLimb
	{
		FVector Joint;
		FVector End;
		/** The side of knee or elbow. */
		FVector Bend;
		double Stretch;
	};

	/** Makes the parts once. False if the meshes are missing. */
	bool Prepare();

	/** VR: the base of the neck, below and behind the eyes. */
	static FVector GetNeck(const FStratumBodyState& State, double Drop);
	/** VR: finds out at which height the player stands or sits, from where the eyes would be if they looked straight ahead. */
	void UpdateLegs(float Height, float DeltaSeconds);
	void UpdateFacing(const FStratumBodyState& State, float DeltaSeconds);
	void UpdateGait(const FStratumBodyState& State, float DeltaSeconds);
	FFootPose GetGroundFoot(const FStratumBodyState& State, int32 Side, float DeltaSeconds);
	FFootPose GetAirFoot(const FStratumBodyState& State, int32 Side) const;
	FFootPose GetLadderFoot(const FStratumBodyState& State, int32 Side) const;

	void OnLevelAdded(ULevel* Level, UWorld* World);
	/** For all lights of this level that throw shadows. */
	void LightShadows(const ULevel& Level) const;

	void PoseTorso(const FStratumBodyState& State);
	/** Nobody sees the own head, only its shadow. */
	void PoseHead(const FStratumBodyState& State);
	void PoseLeg(int32 Side, const FFootPose& Foot);
	void PoseArm(int32 Side, const FTransform& Glove, bool bTracked, float DeltaSeconds);
	/** Flat: where a glove is, in the world. */
	FTransform GetFreeHand(const FStratumBodyState& State, int32 Side);

	/** Bends two parts so that they end at the target. The pole says where knee or elbow point. */
	static FLimb SolveLimb(const FVector& Root, const FVector& Target, double UpperLength, double LowerLength,
		const FVector& Pole, const FVector& OtherPole, double MaxStretch);

	/** Everything is given in body space. */
	void Place(int32 Part, const FVector& Location, const FQuat& Rotation, double Stretch = 1.0);

	/** Not transient, so the meshes are packaged. In the order of EPart, but only one for both sides. */
	UPROPERTY()
	TObjectPtr<UStaticMesh> Meshes[9];

	UPROPERTY()
	TObjectPtr<UStaticMesh> HeadMesh;

	UPROPERTY()
	TObjectPtr<UStaticMesh> NeckMesh;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Parts;

	/** Skull, jaw and neck, only in shadows. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Head;

	FDelegateHandle LevelHandle;

	/** Body space: the ground below the middle of the body, X where the chest points, Z up, scaled to the size of the player. */
	FTransform Space;
	FTransform Pelvis;
	FTransform Ribs;
	FTransform Hands[2];
	FVector Forearms[2] = { FVector::ForwardVector, FVector::ForwardVector };
	/** VR: where the elbows point, smoothed, in body space. */
	FVector ElbowPoles[2] = { FVector::ZeroVector, FVector::ZeroVector };

	bool bFailed = false;
	bool bFresh = true;

	/** World yaw. */
	float ChestYaw = 0.f;
	float FeetYaw = 0.f;
	float LadderYaw = 0.f;
	bool bTurningFeet = false;
	float TurnWeight = 0.f;
	bool bBackward = false;

	/** Smoothed velocity in body space. */
	FVector Walk = FVector::ZeroVector;
	float WalkWeight = 0.f;
	float Phase = 0.f;
	float FootFloor[2] = { 0.f, 0.f };

	float AirWeight = 0.f;
	float LadderWeight = 0.f;
	FFootPose LastLadderFoot[2];
	/** In body space. */
	FTransform LastLadderHand[2];

	float Dip = 0.f;
	float DipTarget = 0.f;
	/** VR: the highest the eyes have been, which is how tall the player is. */
	float StandingEyes = 0.f;
	/** VR: at this height of the eyes the body stands upright. Less than StandingEyes for somebody who plays seated. */
	float RestingEyes = 0.f;
	/** VR: around where the eyes are, and for how long already, in seconds. */
	float SteadyEyes = 0.f;
	float SteadyTime = 0.f;
	/** VR: how far the eyes are below RestingEyes, in cm. */
	float Crouch = 0.f;
	/** Length of the legs, 1 is normal. Torso and arms keep their size, because the real arms are not shorter in a chair. */
	float Legs = 1.f;
};
