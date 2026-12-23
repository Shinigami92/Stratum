#pragma once

#include "CoreMinimal.h"
#include "Components/PoseableMeshComponent.h"
#include "StratumBodyComponent.generated.h"

class AStratumLadder;
class USkeletalMesh;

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
	/** Left and right controller. */
	FTransform Hands[2];
};

/**
 * The visible body of the player, posed by code: legs that walk, jump and climb, a torso below the eyes, and arms.
 * In VR the arms reach for the controllers, on flat they swing, hold on to rungs and balance in the air.
 * It uses only the mannequin mesh, no animations. It never collides and never moves the camera.
 */
UCLASS()
class STRATUM_API UStratumBodyComponent : public UPoseableMeshComponent
{
	GENERATED_BODY()

public:
	UStratumBodyComponent();

	/** Multiplies the paint of the mannequin, which is much too bright for this world. */
	UPROPERTY(EditAnywhere, Category = "Body")
	FLinearColor Tint = FLinearColor(0.06f, 0.065f, 0.07f);

	/** Shows or hides the body. Returns true if it has to be posed. A hidden body costs nothing. */
	bool SetShown(bool bShow);

	void Pose(const FStratumBodyState& State, float DeltaSeconds);

	/** The view was turned by the game, not by the neck of the player. The body turns along instead of following slowly. */
	void AddYaw(float Degrees);

	/** The body was put somewhere else. The next pose starts from scratch. */
	void Restart() { bFresh = true; }

	/** Bends the knees. Strength is 0 to 1. */
	void Land(float Strength);

protected:
	virtual void BeginPlay() override;

private:
	/** One foot, relative to the middle of the body in mesh space. */
	struct FFootPose
	{
		/** The sole below the ankle. */
		FVector Location = FVector::ZeroVector;
		/** Relative to the chest. */
		float Yaw = 0.f;
		/** The heel is lifted by this angle, or the toes if it is negative. */
		float HeelUp = 0.f;
	};

	struct FBones
	{
		int32 Pelvis = INDEX_NONE;
		int32 Spine[5];
		int32 Neck = INDEX_NONE;
		int32 Head = INDEX_NONE;
		int32 Clavicle[2];
		int32 UpperArm[2];
		int32 LowerArm[2];
		int32 ForearmTwist[2][2];
		int32 Hand[2];
		int32 Middle[2];
		int32 Index[2];
		int32 Pinky[2];
		/** Index to pinky, three bones each. */
		int32 Fingers[2][4][3];
		int32 Thigh[2];
		int32 Calf[2];
		int32 Foot[2];
		int32 Ball[2];
	};

	/** Sets up the mesh once. False if there is none. */
	bool Prepare();
	bool FindBones();

	void UpdateFacing(const FStratumBodyState& State, float DeltaSeconds);
	void UpdateGait(const FStratumBodyState& State, float DeltaSeconds);
	FFootPose GetGroundFoot(const FStratumBodyState& State, int32 Side, float DeltaSeconds);
	FFootPose GetAirFoot(const FStratumBodyState& State, int32 Side) const;
	FFootPose GetLadderFoot(const FStratumBodyState& State, int32 Side) const;

	void PoseTorso(const FStratumBodyState& State);
	void PoseLeg(int32 Side, const FFootPose& Foot);
	void PoseArm(int32 Side, const FTransform& Controller, double MaxStretch);
	/** Flat: where a hand is, given like a controller in the hand. */
	FTransform GetFreeHand(const FStratumBodyState& State, int32 Side);
	/** Bends all fingers around what the hand holds. 0 is the rest pose, 1 a fist. */
	void CurlFingers(int32 Side, float Amount);

	/** Bends two bones so the third gets to the target. The poles say where knee or elbow point, before and after. */
	void SolveLimb(int32 Upper, int32 Lower, int32 End, const FVector& Target, const FQuat& EndRotation,
		const FVector& OldPole, const FVector& NewPole, double MaxStretch);

	FTransform GetBone(int32 Bone) const;
	void SetBone(int32 Bone, const FTransform& Transform);

	/** Not transient, so the mesh is packaged. */
	UPROPERTY()
	TObjectPtr<USkeletalMesh> BodyMesh;

	FBones Bones;
	/** The pose the mesh was made in, relative to its parents and in mesh space. */
	TArray<FTransform> RestLocal;
	TArray<FTransform> RestMesh;
	double AnkleHeight = 0.0;
	double BallDistance = 0.0;
	double HipWidth = 0.0;
	double EyeHeight = 0.0;

	bool bReady = false;
	bool bFailed = false;
	bool bFresh = true;

	/** World yaw. */
	float ChestYaw = 0.f;
	float FeetYaw = 0.f;
	float LadderYaw = 0.f;
	bool bTurningFeet = false;
	float TurnWeight = 0.f;
	bool bBackward = false;

	/** Smoothed velocity in mesh space. */
	FVector Walk = FVector::ZeroVector;
	float WalkWeight = 0.f;
	float Phase = 0.f;
	float FootFloor[2] = { 0.f, 0.f };

	float AirWeight = 0.f;
	float LadderWeight = 0.f;
	FFootPose LastLadderFoot[2];
	/** In mesh space. */
	FTransform LastLadderHand[2];

	float Dip = 0.f;
	float DipTarget = 0.f;
	/** VR: the highest the eyes have been, which is how tall the player is. */
	float StandingEyes = 0.f;
};
