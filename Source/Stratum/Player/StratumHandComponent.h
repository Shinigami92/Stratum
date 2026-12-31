#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "StratumHandComponent.generated.h"

class UStaticMesh;
class UStaticMeshComponent;

/** Only in constructors. Finds nothing while the scripts in Tools/Editor run, because they build these meshes again. */
UStaticMesh* StratumFindPlayerMesh(const TCHAR* Path);

/** What a hand does. The fingers go from one to the next on their own. */
enum class EStratumHandPose : uint8
{
	/** Nearly open, like a hand that does nothing. */
	Rest,
	/** Something can be operated: the index finger is stretched. */
	Point,
	/** Something can be grabbed. */
	Open,
	/** A fist around something. */
	Grip,
	/** Closed around the handle of the lamp. */
	Lamp,
	/** Around something thick that ends at the thumb, like the knob of a wheel. */
	Knob,
	/** Around something as thick as a fist, like a stone. */
	Ball
};

/**
 * A glove made of separate parts, moved by code. The origin is the middle of a closed fist, +X is where the fingers point,
 * +Z is the side of the thumb. The pawn places it and says what it does. It has no collision, and its shadow is that of UStratumBodyComponent::AddShadow.
 */
UCLASS()
class STRATUM_API UStratumHandComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	UStratumHandComponent();

	/** Set once by the pawn, before play begins. */
	bool bLeft = false;

	/** Shows or hides the glove. Returns true if it can be seen. */
	bool SetShown(bool bShow);

	/** Moves the fingers. Costs nothing once they have arrived. */
	void UpdatePose(EStratumHandPose Pose, float DeltaSeconds);

	/**
	 * Turns the cuff to the forearm. Direction goes from the elbow to the wrist, in the world. The glove itself stays where it is,
	 * so the wrist bends between both. Rolling the hand turns the cuff along, like a sleeve that is strapped to it.
	 */
	void SetForearm(const FVector& Direction);

	/** For cameras of tests. Normally only the player sees the own hands. */
	void SetOnlyOwnerSee(bool bOnly);

	/** Where the arm ends, in the space of this component. */
	static FVector GetWrist(bool bLeftHand);

protected:
	virtual void BeginPlay() override;

private:
	static constexpr int32 FingerCount = 5;

	/** Makes the parts once. False if the meshes are missing. */
	bool Prepare();
	void PlaceFingers();

	/** Not transient, so the meshes are packaged. */
	UPROPERTY()
	TObjectPtr<UStaticMesh> PalmMeshes[2];

	/** From the knuckle to the tip. */
	UPROPERTY()
	TObjectPtr<UStaticMesh> FingerMeshes[3];

	UPROPERTY()
	TObjectPtr<UStaticMesh> CuffMesh;

	UPROPERTY()
	TObjectPtr<UStaticMesh> WristMesh;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Palm;

	/** Covers the end of the sleeve and points along the forearm. */
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Cuff;

	/** The soft part in between, turned half of the way. */
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Wrist;

	/** In the order they are placed, see PlaceFingers. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Parts;

	/** How far each finger is bent, from the thumb to the little finger. 0 is straight, 1 a fist. */
	float Bent[FingerCount];
	bool bFailed = false;
};
