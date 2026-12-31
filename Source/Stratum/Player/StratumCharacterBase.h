#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Player/StratumLimits.h"
#include "Player/StratumWayBack.h"
#include "StratumCharacterBase.generated.h"

class AStratumFallZone;
class AStratumLadder;
class AStratumLightSphere;
class UAudioComponent;
class UEnhancedInputComponent;
class USpotLightComponent;
class UStratumBodyComponent;
class UStratumHandComponent;
class UStratumInputSet;
struct FStratumBodyState;
enum class EStratumRunStyle : uint8;

/** What both bodies share: walking, sprinting, jumping, climbing, coming back after a fall, the sounds of all that, and the lamp. */
UCLASS(Abstract)
class STRATUM_API AStratumCharacterBase : public ACharacter
{
	GENERATED_BODY()

public:
	AStratumCharacterBase(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());

	virtual void Tick(float DeltaSeconds) override;
	virtual void FellOutOfWorld(const UDamageType& DamageType) override;
	virtual void OnMovementModeChanged(EMovementMode PrevMovementMode, uint8 PreviousCustomMode) override;
	virtual void Landed(const FHitResult& Hit) override;
	virtual void SetActorHiddenInGame(bool bNewHidden) override;
	virtual void CheckJumpInput(float DeltaTime) override;
	virtual void BaseChange() override;

	/** The player asked for the menu. */
	DECLARE_MULTICAST_DELEGATE(FOnMenu);
	FOnMenu OnMenu;

	UFUNCTION(BlueprintPure, Category = "Falling")
	FVector GetSafeLocation() const { return SafeLocation; }

	/** Moves the player and what is remembered about places, while everything the player can see moves along. Nobody notices, not even in VR. */
	void ShiftBy(const FVector& Offset);

	/** How many places the player has marked, see MarkPlace. */
	int32 GetMarks() const { return Marks; }

	UFUNCTION(BlueprintPure, Category = "Falling")
	bool IsRecovering() const { return bRecovering; }

	/**
	 * Black and without any control, for as long as the place around the body is not loaded. Counts as recovering, so nothing falls and nothing sounds.
	 * Can be called again and again. Works before the first picture, too.
	 */
	void Freeze();

	/** Ends Freeze or the way back after a fall, and fades in. The body has to be in its place by now. */
	void Unfreeze();

	UFUNCTION(BlueprintPure, Category = "Falling")
	bool IsFrozen() const { return bFrozen; }

	/** Same as the jump button. On a ladder it lets go. */
	UFUNCTION(BlueprintCallable, Category = "Jumping")
	void PressJump();

	UFUNCTION(BlueprintPure, Category = "Climbing")
	bool IsClimbing() const { return Ladder != nullptr; }

	UFUNCTION(BlueprintPure, Category = "Climbing")
	AStratumLadder* GetLadder() const { return Ladder; }

	/** False until the lamp was found, on maps where there is one to find. */
	UFUNCTION(BlueprintPure, Category = "Lamp")
	bool HasLamp() const;

	UFUNCTION(BlueprintPure, Category = "Lamp")
	bool IsLampOn() const;

	/** For UStratumLampLink, which tells materials where the light comes from. */
	USpotLightComponent* GetLampLight() const { return Lamp; }

	UFUNCTION(BlueprintCallable, Category = "Lamp")
	void SetLampOn(bool bOn);

	/** True if a device decides when the next picture is shown, as a headset does. The time from one picture to the next says little about the work then. */
	virtual bool HasFixedPace() const { return false; }

	/** The player just took a lamp, with the given hand or, on flat, the camera. */
	virtual void TakeLamp(const USceneComponent* Source) { SetLampOn(true); }

	/** Vibration in whatever the player holds. Strength is 0 to 1. */
	virtual void Rumble(float Strength, float Seconds);

	/** Vibration only in the hand that holds something. Source is what it is used with, see FStratumInteraction. On flat there is only one thing to hold, the gamepad. */
	virtual void Feel(const USceneComponent* Source, float Strength, float Seconds) { Rumble(Strength, Seconds); }

	/** Runs, or would with the next step. What decides that is up to the player, see EStratumRunStyle. */
	UFUNCTION(BlueprintPure, Category = "Movement")
	bool IsSprinting() const;

	/** What the last fall led back to: sphere, zone, ledge or ladder. */
	const FString& GetLastReturn() const { return LastReturn; }

	/** Puts the player somewhere else at once, looking in the given direction. In VR only while the view is black. */
	UFUNCTION(BlueprintCallable, Category = "Movement")
	void PlaceBody(const FVector& Location, float ViewYaw);

	/** Water closed over whoever stands here: like the end of a fall, see AStratumWaterZone. */
	void Sink();

	/** Back to the last light sphere through the dark, because the player asked for it. Not a fall. Does nothing before the first sphere. */
	void ReturnToLight();

	double GetFeetZ() const;

protected:
	virtual void BeginPlay() override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void BindInput(UEnhancedInputComponent& Input, const UStratumInputSet& Set);

	/** Called after the body was put somewhere else. */
	virtual void OnRecovered() {}

	/** Turns the view, not only the body. */
	virtual void FaceYaw(float Yaw) {}

	/** Holds the body on the ladder. How it moves from there is up to the pawn. */
	virtual void BeginClimb(AStratumLadder& NewLadder);

	/** Lets go. Does nothing when not climbing. */
	virtual void EndClimb(EMovementMode NextMode);

	/** The jump button was pressed on a ladder. */
	virtual void JumpFromLadder() {}

	/** Counts the way along the ladder and sounds the rungs. */
	void AddClimbedDistance(float Distance);

	/** True if a walkable surface lies within a step below the given body position. */
	bool HasFloorBelow(const FVector& BodyLocation) const;

	/** Where a falling body would land within this time, if it would. */
	TOptional<FVector> FindLanding(float Seconds) const;
	/**
	 * Lets WayZ sink with what lies below a jump, as long as it is never more than one drop of the way deeper. So a jump down a flight of stairs is as deep as its steps,
	 * not as deep as the stairs: one could have walked there. A hole beside them still counts from the last step.
	 */
	void FollowWayBelow();
	/** Still above the foot of the ladder that was let go, so the fall ends there. */
	bool IsAboveLadderFoot() const;
	/** How deep a fall may be that ends here and is shown to its end. */
	float GetAllowedDrop(const FVector& Landing) const;

	/** True while in the air because of a jump, and not because the ground ended. */
	bool IsJumping() const { return bJumping; }

	/**
	 * Shows or hides the visible body and poses it. Called at the end of the tick, when everything has moved.
	 * The pawn fills in eyes, view, chest direction and hands, the rest is the same for both. Returns true if the body is shown.
	 * If the hands are not tracked, the gloves go with the arms. Tracked ones are up to the pawn.
	 */
	bool UpdateBody(bool bShow, FStratumBodyState& State, float DeltaSeconds);

	void ToggleLamp();
	void Fade(float From, float To, float Duration) const;

	/** 0 to 1: how much darker the edges of the view should be because of a fast ride. Always 0 unless the player wants calm rides, see UStratumUserSettings::bCalmRides. */
	float UpdateCalm(float DeltaSeconds);

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamp")
	TObjectPtr<USpotLightComponent> Lamp;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<UStratumBodyComponent> VisibleBody;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<UStratumHandComponent> LeftGlove;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Body")
	TObjectPtr<UStratumHandComponent> RightGlove;

	UPROPERTY(Transient)
	TObjectPtr<AStratumLadder> Ladder;

	/**
	 * Speed while sprinting. Walking is MaxWalkSpeed of the movement component.
	 * Jumps always take off with StratumLimits::JumpSpeed, so sprinting never makes a gap possible that was not before.
	 */
	UPROPERTY(EditAnywhere, Category = "Movement", meta = (Units = "CentimetersPerSecond"))
	float SprintSpeed = 560.f;

	/** Drops up to this height are survived. Deeper falls fade out and return to the last light sphere or safe ground. */
	UPROPERTY(VisibleAnywhere, Category = "Falling", meta = (Units = "cm"))
	float MaxDrop = StratumLimits::DeepDrop;

	/** The same for a fall into a hole that nobody gets out of again, see AStratumFallZone::bNoWayOut. */
	UPROPERTY(VisibleAnywhere, Category = "Falling", meta = (Units = "cm"))
	float MaxDropInHole = StratumLimits::SafeDrop;

	/** Deeper falls last this long before they fade out, or less if the ground comes first. */
	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "cm"))
	float FallDistance = 900.f;

	/** The same as MaxDropInHole for whoever lets go of a ladder: one lands at its foot and can climb again. From higher up the picture goes dark, and one stands there. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Fall", meta = (ClampMin = "0", Units = "cm"))
	float MaxLadderDrop = 400.f;

	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "s"))
	float FadeOutTime = 0.4f;

	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "s"))
	float FadeInTime = 0.6f;

	/** Whoever fell too deep goes on falling this long before it gets dark, or until they hit the ground. Otherwise nobody understands that it was a fall. */
	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "s"))
	float FallOnTime = 0.5f;

	/** How long it stays dark after a fall. */
	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "s"))
	float DarkTime = 0.4f;

	/** A fall down to here ends on the feet, in the light, and only then it gets dark. Nobody would get up from a deeper one. */
	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "cm"))
	float ShownDrop = 450.f;

	/** The time for getting dark after such a landing. */
	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "s"))
	float LandFadeTime = 0.25f;

	/** A fall leads back to the last light sphere if it is no farther than this on foot. Otherwise to the last ledge, or to the place of the zone. */
	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "cm"))
	float MaxWayFromLight = 6000.f;

	/** The place of a zone is taken as long as it is no farther behind the player than this. */
	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "cm"))
	float MaxWayFromZone = 1500.f;

	/** Safe ground needs floor on all sides within this distance. */
	UPROPERTY(EditAnywhere, Category = "Falling", meta = (Units = "cm"))
	float SafeMargin = 70.f;

	/** A jump still counts this long after leaving the edge, and when pressed this long before landing. */
	UPROPERTY(EditAnywhere, Category = "Jumping", meta = (Units = "s"))
	float JumpGrace = 0.12f;

	/** Length of one step at walking pace. */
	UPROPERTY(EditAnywhere, Category = "Sound", meta = (Units = "cm"))
	float StepLength = 75.f;

	/** Length of one step at full speed on flat. With short steps the legs would have to make more than five a second. */
	UPROPERTY(EditAnywhere, Category = "Sound", meta = (Units = "cm"))
	float LongStepLength = 110.f;

	/** Length of one step while sprinting on flat. */
	UPROPERTY(EditAnywhere, Category = "Sound", meta = (Units = "cm"))
	float SprintStepLength = 160.f;

	/** Screen and headset each have their own setting. */
	virtual EStratumRunStyle GetRunStyle() const PURE_VIRTUAL(AStratumCharacterBase::GetRunStyle, return EStratumRunStyle(););

	/** The right stick is pushed forward. Only counts if the player runs with it. */
	void PushSprint(bool bPushed);
	bool IsSprintPushed() const { return bSprintPushed; }

private:
	void OpenMenu();
	/** Notes this place and view in the recording, for bugs in the world. Not in the released game. */
	void MarkPlace();
	void PressSprint();
	void ReleaseSprint();
	/** For the recording, if this has just changed. */
	void TrackSprint(bool bBefore) const;
	void UpdateSprint(float DeltaSeconds);
	float GetStepLength(float Speed) const;
	void UpdateSafeLocation();
	void UpdateSteps(float DeltaSeconds);
	void UpdateFallWind(float DeltaSeconds);
	/** A fall that is too deep: one goes on falling, hits something, and it gets dark. */
	void StartRecovery();
	/** What is the same for every fall. */
	void NoteFall();
	/** From here on the player can do nothing until FinishRecovery. */
	void BeginRecovery();
	/** The picture is gone after this time, and with it the fall is over. */
	void GoDark(float FadeTime);
	void EndFall();
	/** What a fall sounds and feels like where it ends. Only once. */
	void HitGround();
	/** Into the dark, and then to where FindReturn says. */
	void FadeAway();
	void FinishRecovery();
	/** Whether the last ledge is a better way back than the own place of this zone. */
	bool IsLedgeBetter(const AStratumFallZone& Zone) const;
	void UpdateWayBack();
	/** Where a fall leads back to, and how that is called in the log. Only a ledge says nothing about the view. */
	const TCHAR* FindReturn(FTransform& Out, bool& bOutTurns) const;
	void MoveBodyTo(const FVector& Location);

	/** What carries the floor under the player, so it moves before the player does. See BaseChange. */
	TArray<TWeakObjectPtr<AActor>> Carriers;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> FallWind;

	float WalkSpeed = 400.f;
	/** Switched on with the button, see EStratumRunStyle::Toggle. */
	bool bSprintOn = false;
	bool bSprintHeld = false;
	bool bSprintPushed = false;
	double LastMoveInputAt = 0.0;

	int32 Marks = 0;
	FVector SafeLocation = FVector::ZeroVector;
	double FallStartZ = 0.0;
	/** Where a fall is measured from: the start, or the last ground below that one could have walked to, see FollowWayBelow(). For how a landing feels, FallStartZ counts. */
	double WayZ = 0.0;
	/** Where one stands below the ladder that was just let go. Only while falling from it. */
	TOptional<FVector> LadderFoot;
	bool bReturnToLadder = false;
	double AirStartTime = 0.0;
	double JumpWantedUntil = -1.0;
	double CoyoteUntil = -1.0;
	/** Velocity of the ground the body stood on last. A late jump takes it along like one in time. */
	FVector GroundVelocity = FVector::ZeroVector;
	bool bJumping = false;
	bool bRecovering = false;
	/** Fell too deep and is still on the way down. */
	bool bFallsOn = false;
	/** That fall ends on the feet before it gets dark. */
	bool bLandsInSight = false;
	bool bHitsWater = false;
	bool bHasHit = false;
	/** The player asked for the way back, so it leads to the sphere and nowhere else. */
	bool bReturnToLight = false;
	bool bFrozen = false;
	/** The zone the current fall leads back from. Remembered, because the body goes on falling during the fade. */
	TWeakObjectPtr<const AStratumFallZone> FallZone;
	float WalkedDistance = 0.f;
	/** The foot that touched the ground last. */
	bool bLeftFoot = false;
	float ClimbedDistance = 0.f;
	float DescendTime = 0.f;
	float WindVolume = 0.f;
	FStratumWayBack WayBack;
	/** The light where WayBack begins. */
	TWeakObjectPtr<const AStratumLightSphere> WayFrom;
	FString LastReturn;
	/** The ledge the last fall led back to, and how often in a row. */
	FVector LastLedge = FVector::ZeroVector;
	int32 LedgeReturns = 0;
	float Calm = 0.f;
	FTimerHandle SafeLocationTimer;
	FTimerHandle RecoveryTimer;
};
