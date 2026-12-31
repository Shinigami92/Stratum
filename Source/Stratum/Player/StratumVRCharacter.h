#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "Interaction/StratumInteractable.h"
#include "Player/StratumCharacterBase.h"
#include "StratumVRCharacter.generated.h"

class UCameraComponent;
class UHapticFeedbackEffect_Curve;
class UInstancedStaticMeshComponent;
class UMotionControllerComponent;
class UStaticMeshComponent;
class UStratumInteractorComponent;
enum class EStratumHandPose : uint8;
struct FInputActionValue;
struct FPredictProjectilePathResult;

/** VR: headset and motion controllers. The camera only moves when the player moves. */
UCLASS()
class STRATUM_API AStratumVRCharacter : public AStratumCharacterBase
{
	GENERATED_BODY()

public:
	AStratumVRCharacter();

	virtual void Tick(float DeltaSeconds) override;

	/** True while the head is inside or behind something solid. The view is black then. */
	UFUNCTION(BlueprintPure, Category = "VR")
	bool IsHeadBlocked() const { return bHeadBlocked; }

	UFUNCTION(BlueprintPure, Category = "VR")
	UCameraComponent* GetCamera() const { return Camera; }

	UFUNCTION(BlueprintPure, Category = "VR")
	UMotionControllerComponent* GetHand(bool bLeft) const { return bLeft ? LeftHand : RightHand; }

	UFUNCTION(BlueprintPure, Category = "Interaction")
	UStratumInteractorComponent* GetInteractor(bool bLeft) const { return bLeft ? LeftInteractor : RightInteractor; }

	/** Where this hand points. The controller itself is held at an angle that is different for every kind of controller. */
	UFUNCTION(BlueprintPure, Category = "VR")
	USceneComponent* GetPointer(bool bLeft) const;

	/** True while the glove of this hand is closed around a handle, a wheel or a rung, and not where the controller is. */
	UFUNCTION(BlueprintPure, Category = "VR")
	bool IsGloveHolding(bool bLeft) const { return GetHold(bLeft).bGrips; }

	EStratumHandPose GetHandPose(bool bLeft) const;

	virtual void Feel(const USceneComponent* Source, float Strength, float Seconds) override;

	/** True while this hand holds on to a ladder. */
	UFUNCTION(BlueprintPure, Category = "Climbing")
	bool IsHolding(bool bLeft) const { return bLeft ? bLeftHolds : bRightHolds; }

	/** True if the arc currently points at a place the player can get to. */
	UFUNCTION(BlueprintPure, Category = "Teleport")
	bool IsTeleportValid() const { return bAimingTeleport && bTeleportValid; }

	/** True if a body can get from its place to the given floor: with a jump, or by simply walking there. */
	UFUNCTION(BlueprintCallable, Category = "Teleport")
	bool CanReach(const FVector& Floor) const;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void BindInput(UEnhancedInputComponent& Input, const UStratumInputSet& Set) override;
	virtual void OnRecovered() override;
	virtual void FaceYaw(float Yaw) override;
	virtual void EndClimb(EMovementMode NextMode) override;
	/** At the top it leads onto the ledge. Anywhere else only the hands let go. */
	virtual void JumpFromLadder() override;
	virtual EStratumRunStyle GetRunStyle() const override;
	virtual void Rumble(float Strength, float Seconds) override;
	virtual void TakeLamp(const USceneComponent* Source) override;
	virtual bool HasFixedPace() const override { return true; }

	/** Tracking space. Its floor is the bottom of the capsule. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<USceneComponent> TrackingOrigin;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UMotionControllerComponent> LeftHand;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UMotionControllerComponent> RightHand;

	/** Only tell where the hands point, see UpdatePointers. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UMotionControllerComponent> LeftAim;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UMotionControllerComponent> RightAim;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Interaction")
	TObjectPtr<UStratumInteractorComponent> LeftInteractor;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Interaction")
	TObjectPtr<UStratumInteractorComponent> RightInteractor;

	/** Hangs on the hand with the lamp and is tilted by UStratumUserSettings::LampAngle. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamp")
	TObjectPtr<USceneComponent> LampHolder;

	/** Looks like the one that was found. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamp")
	TObjectPtr<UStaticMeshComponent> LampModel;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamp")
	TObjectPtr<UStaticMeshComponent> LampGlass;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Teleport")
	TObjectPtr<UInstancedStaticMeshComponent> TeleportArc;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Teleport")
	TObjectPtr<UStaticMeshComponent> TeleportMarker;

	/** What each hand feels, the left one first. See Pulse. */
	UPROPERTY(Transient)
	TObjectPtr<UHapticFeedbackEffect_Curve> Pulses[2];

	/** How far the head may lean over an edge before the body follows and falls. */
	UPROPERTY(EditAnywhere, Category = "VR", meta = (Units = "cm"))
	float LeanAllowance = 60.f;

	/** The view fades to black when something solid is this close to the eyes. */
	UPROPERTY(EditAnywhere, Category = "VR", meta = (Units = "cm"))
	float HeadRadius = 12.f;

	UPROPERTY(EditAnywhere, Category = "VR", meta = (Units = "s"))
	float HeadFadeTime = 0.12f;

	/** A glove goes to what it holds in this time, and back again. */
	UPROPERTY(EditAnywhere, Category = "VR", meta = (Units = "s"))
	float HoldTime = 0.09f;

	/** Who pulls the hand further away than this loses hold, until the button is pressed again. */
	UPROPERTY(EditAnywhere, Category = "VR", meta = (Units = "cm"))
	float HoldReach = 60.f;

	/** A button that is pressed this long before the hand gets to a ladder still grabs it. */
	UPROPERTY(EditAnywhere, Category = "Climbing", meta = (Units = "s"))
	float EarlyGrabTime = 0.6f;

	UPROPERTY(EditAnywhere, Category = "Teleport", meta = (Units = "CentimetersPerSecond"))
	float TeleportThrowSpeed = 900.f;

	/** Coarser shading towards the edge of the lenses. 0 is off, 1 to 3 save more and more. Edges of objects stay sharp. */
	UPROPERTY(EditDefaultsOnly, Category = "VR", meta = (ClampMin = 0, ClampMax = 3))
	int32 FoveationLevel = 2;

	UPROPERTY(EditAnywhere, Category = "VR")
	float VignetteStrength = 1.5f;

	/** Letting go of a ladder with the feet this far below the ledge still leads onto it. The hands are above the ledge by then. */
	UPROPERTY(EditAnywhere, Category = "Climbing", meta = (Units = "cm"))
	float LedgeReach = 90.f;

	/** How long the view takes to go dark before the step onto the ledge. The world stands still until then. */
	UPROPERTY(EditAnywhere, Category = "Climbing", meta = (Units = "s"))
	float LedgeFadeTime = 0.1f;

	/** A closed hand points this much lower than the controller. */
	UPROPERTY(EditAnywhere, Category = "VR", meta = (Units = "deg"))
	float GloveAngle = -28.f;

	/** The same for the hand with the lamp, so that the fist sits straight on its handle. */
	UPROPERTY(EditAnywhere, Category = "VR", meta = (Units = "deg"))
	float LampGloveAngle = -40.f;

	/** Where the body starts when it gets onto a ladder from above. More than the body radius, or it scrapes along the ledge. */
	UPROPERTY(EditAnywhere, Category = "Climbing", meta = (Units = "cm"))
	float ClimbDistance = 42.f;

private:
	/** What a glove holds. It stays there wherever the controller goes, and only the picture knows about it. */
	struct FHold
	{
		TWeakObjectPtr<AActor> On;
		FStratumGrip Grip;
		bool bGrips = false;
		/** Pulled away too far. */
		bool bLost = false;
		/** The glove hangs on the body and is put into the world every frame. Otherwise it hangs on the controller. */
		bool bAway = false;
		/** The last change: how long ago, and where the glove was then, seen from where a free hand would have it. */
		float Time = 0.f;
		FTransform From;
		/** 1 if the thumb is on the side the axis of the grip points to, -1 on the other one, 0 as long as nothing is held. */
		float ThumbSide = 0.f;
		/** The axis of the grip points at the player, like the knob of a wheel. Then the forearm says where the fingers go. */
		bool bToMe = false;
		/** The way they go then, smoothed, in cm. */
		FVector Reach = FVector::ZeroVector;
		/** What is left of turning around in the hand. */
		FQuat Slip = FQuat::Identity;
		/** Pitch of a free glove relative to where the controller points. */
		double Angle = 0.0;
		/** How far the lamp in this hand has made room for something else, from 0 in the hand to 1 at the wrist. */
		float Room = 0.f;
		/** How far the lamp at the wrist went up the arm, from 0 to 1. */
		float LampBack = 0.f;
		/** From the elbow to the wrist in the last picture, in the world. */
		FVector Forearm = FVector::ForwardVector;
		/** What the hand could grab may slip out of its reach for a moment. The lamp must not jump back and forth because of that. */
		float RoomFor = 0.f;
		/** From where the hand really is to where the glove stopped at a surface. */
		FVector Stop = FVector::ZeroVector;
		/** Where it stopped last, in the world, and seen from what the player stood on if that can move. */
		FVector Last = FVector::ZeroVector;
		FVector LastThere = FVector::ZeroVector;
		TWeakObjectPtr<const UPrimitiveComponent> LastOn;
		bool bHasLast = false;
		/** The hand is so far behind a surface that the glove went through as well. Until it is out again, nothing stops it. */
		bool bThrough = false;
		/** When the button was pressed without anything to grab. Negative if that is over. */
		double ReachedAt = -1.0;
		/** When its button was pressed with nothing there to use. */
		double IdleSince = -1.0;
	};

	void Move(const FInputActionValue& Value);
	void StopMove();
	void Turn(const FInputActionValue& Value);
	void StopTurn();
	/** The right stick forward and back. */
	void PushRight(const FInputActionValue& Value);
	void StopPushRight() { PushSprint(false); }
	void BeginInteractLeft() { BeginInteract(true); }
	void EndInteractLeft() { EndInteract(true); }
	void BeginInteractRight() { BeginInteract(false); }
	void EndInteractRight() { EndInteract(false); }
	/** Operates what the hand points at, or grabs a ladder. */
	void BeginInteract(bool bLeft);
	void EndInteract(bool bLeft);

	/** Turns what hangs on the hands to where the controllers point. */
	void UpdatePointers();
	void UpdateLamp();
	/** In the hand, or at its wrist while the hand holds something else or is about to. */
	void HangLamp(float DeltaSeconds);
	/** Gloves stop at walls and things and glide along them. Only the picture: whatever the hand does comes from where it really is. */
	void KeepOut(bool bLeft, FHold& Hold, const FTransform& Free, float DeltaSeconds);
	FVector SlideHand(const FVector& From, const FVector& To) const;
	bool SweepHand(const FVector& From, const FVector& To, float Radius, FHitResult& Hit) const;
	/** True if the hand could grab what is right in front of it. */
	bool CanGrab(bool bLeft) const;
	bool IsLampIn(bool bLeft) const;

	FHold& GetHold(bool bLeft) { return Holds[bLeft ? 0 : 1]; }
	const FHold& GetHold(bool bLeft) const { return Holds[bLeft ? 0 : 1]; }
	/** Puts the gloves onto what they hold, once that has moved. */
	void UpdateHolds(float DeltaSeconds);
	/** Asks what the hand uses, or the ladder, where the glove belongs. False if it belongs to the controller. */
	bool FindGrip(bool bLeft, FHold& Hold) const;
	/** Turns a free hand as little as possible, until what it holds lies in it. Unless that points at the player: no wrist could do that turn. */
	FQuat GetHoldRotation(FHold& Hold, const FQuat& Free, bool bLeft, float DeltaSeconds) const;
	/** Hands that are already closed grab the ladder when they get there. */
	void UpdateReach();
	/** The other hand can take the lamp over. Returns false if it isn't close enough. */
	bool PassLamp(bool bToLeft);
	void SetLampHand(bool bLeft);
	/** Applies UStratumUserSettings::HeightOffset. */
	void UpdateHeight();

	/** Moves the body under the head, so walking in the room works. */
	void FollowHead();
	/** The headset cannot be stopped by a wall, and pushing the camera back would be forced motion. So the view goes dark. */
	void UpdateHeadFade(float DeltaSeconds);
	bool IsLineBlocked(const FVector& From, const FVector& To) const;
	/** Rotates around the head, not around the body. */
	void TurnBy(float Degrees);
	/** World yaw of the way that pushing the stick forward leads. */
	float GetWalkYaw() const;
	void GrabLadder(bool bLeft);
	void ReleaseLadder(bool bLeft);
	/** The body moves opposite to the leading hand, so that hand stays where it is in the world. Nothing else moves it. */
	void UpdateClimb(float DeltaSeconds);
	/** From now on this hand moves the body, starting from where it is. */
	void FollowWith(bool bLeft);
	/** Gets the body from the ledge to the front of the ladder, in the dark. */
	void MountFromAbove();
	/** True if the feet are close enough to the top to step onto the ledge. */
	bool IsBelowLedge() const;
	/** Room for the body on the ledge. Whoever is over it already stays there. */
	bool FindLedge(FVector& OutLocation) const;
	/** Leaves the ladder at the top: the view goes dark, then the body moves. Returns false if it is too far down or there is no room. */
	bool StepOntoLedge();
	void FinishStep();
	/** Moves the player in the dark. */
	void Blink(const FVector& Location);
	/** Puts the head back over the body. Only while the view is black. */
	void CenterHead();

	/** Optional, see UStratumUserSettings::bBodyInVR. Its arms end in the gloves. */
	void UpdateTrackedBody(float DeltaSeconds);

	UStratumHandComponent* GetGlove(bool bLeft) const { return bLeft ? LeftGlove : RightGlove; }
	/** False as long as this controller was never seen. */
	bool IsHandThere(bool bLeft) const;
	void UpdateGloves(float DeltaSeconds);

	/** For who would rather aim with the trigger than with the stick. Only a hand that has nothing else to do. */
	void UpdateTriggerAim();
	bool IsTriggerDown(bool bLeft) const;
	void StartTeleportAim(bool bLeft, bool bTrigger);
	void UpdateTeleportAim();
	/** Goes where the aim points to, if it can. */
	void FinishTeleport();
	/** Raises the target until the whole body fits there, as on a step in front of a higher one. False: it does not fit. */
	bool SettleBody(FVector& Target) const;
	bool AimAtFloor(const FHitResult& Hit);
	bool AimAtLadder(const FPredictProjectilePathResult& Path);
	bool IsWalkableLine(const FVector& From, const FVector& To) const;
	void HideTeleportAim();
	void UpdateVignette(float DeltaSeconds);
	void Pulse(EControllerHand Hand, float Amplitude, float Seconds = 0.05f);

	bool bHeadBlocked = false;
	float HeadFade = 0.f;
	bool bAimingTeleport = false;
	bool bTeleportValid = false;
	/** The hand that aims, and whether its trigger does it, not the stick. */
	bool bAimsLeft = true;
	bool bTriggerAims = false;
	bool bSnapTurnReady = true;
	bool bSmoothTurning = false;
	FVector TeleportTarget = FVector::ZeroVector;
	bool bLeftHolds = false;
	bool bRightHolds = false;
	/** The hand that grabbed last moves the body. */
	bool bLeftLeads = false;
	/** Where the leading hand was in tracking space when the body last followed it. */
	FVector LastHandOffset = FVector::ZeroVector;
	bool bLeadWasTracked = false;
	/** On the way onto the ledge. Nothing moves the body until the view is dark. */
	bool bStepping = false;
	FVector StepTarget = FVector::ZeroVector;
	FTimerHandle StepTimer;
	/** So the hands only tell once that the ledge is in reach. */
	bool bLedgeFelt = false;
	/** The grab button of each hand, for the gloves. */
	bool bLeftPressed = false;
	bool bRightPressed = false;
	FHold Holds[2];
	bool bWalking = false;
	/** Where the last step went, see EStratumWalkDirection::Kept. */
	float WalkYaw = 0.f;
	bool bStickPushed = false;
	/** The stick did something on the ladder, so it has to go back to the middle before it walks. */
	bool bStickSpent = false;
	/** How fast the player walks around in the room. */
	FVector RoomVelocity = FVector::ZeroVector;
	float Vignette = 0.f;
};
