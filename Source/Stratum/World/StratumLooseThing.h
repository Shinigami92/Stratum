#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/StratumInteractable.h"
#include "StratumLooseThing.generated.h"

class UMaterialInterface;
class UPrimitiveComponent;
class UStaticMeshComponent;
class UStratumInteractorComponent;

/**
 * Something small that can be taken, carried and thrown. Nothing in the world ever needs it, so it may fall into the deep and be gone.
 *
 * It goes where the hand is as a body with weight: it stops at walls and knocks against things. Let go, it keeps the speed of the hand.
 * It lies still where it was placed until somebody takes it, and again as soon as it has come to rest, also on a lift. Then it costs nothing.
 * Players walk through it, so that nobody stumbles over it or stands on what they carry. It is not saved: whoever continues finds it where it was at first.
 */
UCLASS()
class STRATUM_API AStratumLooseThing : public AActor, public IStratumInteractable
{
	GENERATED_BODY()

public:
	AStratumLooseThing();

	/** The middle of the fist that holds it, in the space of the mesh. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hold")
	FVector Grip = FVector::ZeroVector;

	/** What is held runs along this through the fist, towards the thumb. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hold")
	FVector Along = FVector::UpVector;

	/** The side that is in front of the fist, like the mug of its handle. Zero if that doesn't matter, like at a pipe. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hold")
	FVector Front = FVector::ZeroVector;

	/** No handle: the hand lies around it as around a ball, and it stays turned as it was. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hold")
	bool bThick = false;

	/** Front always hangs down from the hand, like a bucket. The hand turns to the handle then. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hold")
	bool bHangs = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loose", meta = (ClampMin = "0.05", Units = "kg"))
	float Mass = 1.f;

	/** S_<Name>_1 to _4, see Stratum::PlaySound. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName HitSound = TEXT("Hit_Steel");

	/** Lies over it while it could be taken. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loose")
	TObjectPtr<UMaterialInterface> FocusLook;

	UFUNCTION(BlueprintPure, Category = "Loose")
	bool IsHeld() const { return State == EState::Held; }

	/** It lies somewhere and nothing moves it. */
	UFUNCTION(BlueprintPure, Category = "Loose")
	bool IsAtRest() const { return State == EState::Rest; }

	/** It fell so deep that nobody will see it again. */
	UFUNCTION(BlueprintPure, Category = "Loose")
	bool IsGone() const { return State == EState::Gone; }

	/** From now on it falls, for example because what it stood on was taken away. */
	void Wake(const FVector& Velocity = FVector::ZeroVector);

	virtual void Tick(float DeltaSeconds) override;

	virtual bool CanInteract(const FStratumInteraction& Interaction) const override { return State != EState::Gone; }
	virtual bool CanTakeFromAfar() const override { return true; }
	virtual bool IsForWholeHand() const override { return true; }
	virtual void AddFocus() override;
	virtual void RemoveFocus() override;
	virtual void BeginInteract(const FStratumInteraction& Interaction) override;
	virtual void EndInteract(const FStratumInteraction& Interaction) override;
	virtual bool GetGrip(const FStratumInteraction& Interaction, FStratumGrip& OutGrip) const override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Loose")
	TObjectPtr<UStaticMeshComponent> Mesh;

	/** A second material, for example the wood of a handle. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Loose")
	TObjectPtr<UStaticMeshComponent> Part;

private:
	enum class EState : uint8 { Rest, Held, Loose, Gone };

	/** Where it was in the last frames, to throw it. */
	struct FStep
	{
		FVector Velocity;
		FVector Spin;
		double Seconds;
	};

	UFUNCTION()
	void OnHit(UPrimitiveComponent* Own, AActor* Other, UPrimitiveComponent* OtherPart, FVector Impulse, const FHitResult& Hit);

	void UpdateLook();
	void SetSimulated(bool bOn);
	/** What stands on it or leans against it falls as well. */
	void WakeNeighbors() const;
	/** How it lies in the hand from now on. */
	void ChooseHold(const UStratumInteractorComponent& Hand);
	/** The fist that holds something hanging: its thumb is level, whatever the controller does. */
	FQuat GetHangingFist(const FTransform& Fist, double HandSide, float DeltaSeconds);
	/** Where it should be in this frame. */
	FTransform GetGoal(const UStratumInteractorComponent& Hand, float DeltaSeconds);
	void Follow(float DeltaSeconds);
	void Fall(float DeltaSeconds);
	void LetGo(bool bThrow);
	void Rest(UPrimitiveComponent* Base);
	void Vanish();
	/** What it lies on, if that is close below. */
	UPrimitiveComponent* FindBase() const;
	void Depend(bool bOn);

	EState State = EState::Rest;
	int32 FocusCount = 0;

	TWeakObjectPtr<USceneComponent> Holder;
	TWeakObjectPtr<APawn> HolderPawn;
	/** Seen from the fist, or from the direction the player looks in. */
	FTransform InHand;
	/** 1 or -1: which way around it lies in the fist. */
	double Side = 1.0;
	/** Where the thumb points that holds something hanging, level in the world. Zero until then. */
	FVector HangsAlong = FVector::ZeroVector;
	/** Seconds until it is in the hand. */
	double Arrives = 0.0;
	double BlockedFor = 0.0;
	FTransform LastGoal;
	TArray<FStep> Steps;

	double StillFor = 0.0;
	double LooseFor = 0.0;
	double FellFrom = 0.0;
	TWeakObjectPtr<UPrimitiveComponent> LastBase;
	FVector LastBaseAt = FVector::ZeroVector;
	/** Before the last step of the physics. */
	FVector SpeedBefore = FVector::ZeroVector;
	double LastHit = -1.0;
	double LastSound = -1.0;
};
