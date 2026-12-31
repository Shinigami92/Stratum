#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/StratumInteractable.h"
#include "StratumLooseThing.generated.h"

class UPrimitiveComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UStratumInteractorComponent;

/**
 * Something small that can be taken, carried and thrown. Nothing in the world ever needs it, so it may fall into the deep and be gone.
 *
 * It goes where the hand is as a body with weight: it stops at walls and knocks against things. Let go, it keeps the speed of the hand.
 * A hand holds it the way it was grabbed: anywhere along its handle, or at its body, and it turns only as little as that needs. What hangs from its handle swings.
 * It lies still where it was placed until somebody takes it, and again as soon as it has come to rest, also on a lift. Then it costs nothing.
 * Players walk through it, so that nobody stumbles over it or stands on what they carry. It is not saved: whoever continues finds it where it was at first.
 */
UCLASS()
class STRATUM_API AStratumLooseThing : public AActor, public IStratumInteractable
{
	GENERATED_BODY()

public:
	AStratumLooseThing();

	/** The middle of the fist that holds it, in the space of the mesh. A hand that comes from afar takes it here. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hold")
	FVector Grip = FVector::ZeroVector;

	/** How far from Grip a hand that is at it may also hold it, against Along (X, below zero) and along it (Y). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hold", meta = (Units = "cm"))
	FVector2D GripRange = FVector2D::ZeroVector;

	/** What is held runs along this through the fist, towards the thumb. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hold")
	FVector Along = FVector::UpVector;

	/** The side that is in front of the fist, like the mug of its handle. Zero if that doesn't matter, like at a pipe. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hold")
	FVector Front = FVector::ZeroVector;

	/** No handle: the hand lies around it as around a ball, and it stays turned as it was. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hold")
	bool bThick = false;

	/** Front hangs down from the hand and swings, like a bucket. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hold")
	bool bHangs = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loose", meta = (ClampMin = "0.05", Units = "kg"))
	float Mass = 1.f;

	/** S_<Name>_1 to _4, see Stratum::PlaySound. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName HitSound = TEXT("Hit_Steel");

	UFUNCTION(BlueprintPure, Category = "Loose")
	bool IsHeld() const { return State == EState::Held; }

	/** It lies somewhere and nothing moves it. */
	UFUNCTION(BlueprintPure, Category = "Loose")
	bool IsAtRest() const { return State == EState::Rest; }

	/** It fell so deep that nobody will see it again. */
	UFUNCTION(BlueprintPure, Category = "Loose")
	bool IsGone() const { return State == EState::Gone; }

	/** From now on it falls, for example because what it stood on was taken away. What stands on it or leans against it falls as well. */
	void Wake(const FVector& Velocity = FVector::ZeroVector);

	/** For one that is made while the game runs, before it begins to play: a piece of something larger, see AStratumLooseStack. */
	void Become(UStaticMesh& InMesh, float InMass, FName InHitSound);

	virtual void Tick(float DeltaSeconds) override;

	virtual bool CanInteract(const FStratumInteraction& Interaction) const override { return State != EState::Gone; }
	virtual bool CanTakeFromAfar() const override { return true; }
	virtual bool IsForWholeHand() const override { return true; }
	virtual FStratumUse GetUse() const override;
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

	/** The soft dark patch below it while it lies on something flat. Without that, small things look as if they float when the only light is the lamp of the player. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Loose")
	TObjectPtr<UStaticMeshComponent> Contact;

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

	/** A thin bright edge around it while it could be taken, for every pawn: it is small, and nothing else says that it is loose. */
	void UpdateLook();
	void SetSimulated(bool bOn);
	/** It falls, alone. */
	void Loosen(const FVector& Velocity);
	void WakeNeighbors() const;
	/** How it lies in the hand from now on. */
	void ChooseHold(const UStratumInteractorComponent& Hand);
	/** How something hanging is turned now, in the world. Its handle goes along with the fist, the rest of it swings. */
	FQuat Swing(const FTransform& Fist, float DeltaSeconds);
	/** Where it should be in this frame. */
	FTransform GetGoal(const UStratumInteractorComponent& Hand, float DeltaSeconds);
	void Follow(float DeltaSeconds);
	void Fall(float DeltaSeconds);
	void LetGo(bool bThrow);
	void Rest(UPrimitiveComponent* Base);
	/** Lays the dark patch below it, if it lies on something flat and as large as itself. */
	void LayContact();
	/** What it lies on is only there while its place is loaded. So the patch waits until somebody comes close. */
	void WaitForContact();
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
	/** The point that is in the middle of the fist, in the space of the mesh. */
	FVector HoldAt = FVector::ZeroVector;
	/** The hand lies around it. Also around the body of something that has a handle, if it was grabbed there. */
	bool bHeldThick = false;
	/** It hangs from the hand that holds it. */
	bool bSwings = false;
	/** For what swings, in the world: where its handle points, the direction it hangs in and how fast that changes, and how the hand moves. */
	FVector HangsAlong = FVector::ZeroVector;
	FVector Hangs = FVector::DownVector;
	FVector HangSpeed = FVector::ZeroVector;
	FVector HandAt = FVector::ZeroVector;
	FVector HandSpeed = FVector::ZeroVector;
	FVector HandPull = FVector::ZeroVector;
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
	FTimerHandle ContactTimer;
	double LastHit = -1.0;
	double LastSound = -1.0;
};
