#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/StratumInteractable.h"
#include "StratumLooseStack.generated.h"

class AStratumLooseThing;
class UCapsuleComponent;
class UPrimitiveComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UStratumInteractorComponent;

/** One piece of an AStratumLooseStack. */
USTRUCT(BlueprintType)
struct STRATUM_API FStratumStackPiece
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Piece")
	TObjectPtr<UStaticMesh> Mesh;

	/** Seen from the actor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Piece")
	FTransform Place;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Piece", meta = (ClampMin = "0.01", Units = "kg"))
	float Mass = 0.05f;

	/** S_<Name>_1 to _4, see Stratum::PlaySound. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Piece")
	FName HitSound = TEXT("Hit_Wood");
};

/**
 * Small pieces that stand and lie on each other, like a model somebody built out of blocks. It collapses when something hits it, when a hand pushes it,
 * and when somebody takes a piece out: that piece is an AStratumLooseThing from then on, the others come down behind it.
 *
 * Until then nothing of it is simulated, so it costs nothing and stands for ever. The same once it has come to rest.
 * Players walk through the pieces, and they never fly far, so nobody stumbles over them and they stay around the place they stood.
 * It is not saved, like everything loose: whoever continues finds it standing. Coming back to a sphere after a fall changes nothing.
 */
UCLASS()
class STRATUM_API AStratumLooseStack : public AActor, public IStratumInteractable
{
	GENERATED_BODY()

public:
	AStratumLooseStack();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Stack")
	TArray<FStratumStackPiece> Pieces;

	/** No piece gets faster than this to the side, however hard something hits it. So they stay around the place where they stood. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Stack", meta = (ClampMin = "10", Units = "cm/s"))
	float MostSpeed = 210.f;

	/** Something flies or is pushed against a piece. True if that was at rest until now. */
	bool Knock(const UPrimitiveComponent& Part, const FVector& Velocity);

	/** Something in this box is taken away or begins to move. What was at rest there falls. */
	void WakeAround(const FBox& Around);

	/** Nothing of it moves. */
	UFUNCTION(BlueprintPure, Category = "Stack")
	bool IsAtRest() const { return NumAwake == 0; }

	/** How many pieces are not where they were at first, also those that were taken. */
	UFUNCTION(BlueprintPure, Category = "Stack")
	int32 GetNumMoved() const;

	/** How far the piece that is furthest away is from the actor, seen from above. Not the taken ones, somebody carries those wherever they like. */
	UFUNCTION(BlueprintPure, Category = "Stack")
	double GetReach() const;

	/** Where the highest piece ends, above the actor. */
	UFUNCTION(BlueprintPure, Category = "Stack")
	double GetTop() const;

	/** The middle of the highest piece. */
	UFUNCTION(BlueprintPure, Category = "Stack")
	FVector GetHighest() const;

	/** The middle of a piece that has others on it, somewhat below the middle of what stands. */
	UFUNCTION(BlueprintPure, Category = "Stack")
	FVector GetMiddle() const;

	/** The piece that was taken last, also after somebody has put it down. */
	UFUNCTION(BlueprintPure, Category = "Stack")
	AStratumLooseThing* GetLastTaken() const { return LastTaken.Get(); }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual bool CanInteract(const FStratumInteraction& Interaction) const override;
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

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Stack")
	TObjectPtr<USceneComponent> Root;

private:
	enum class EState : uint8 { Rest, Loose, Gone };

	/** What is known about the piece with the same number. */
	struct FPart
	{
		EState State = EState::Rest;
		FVector Start = FVector::ZeroVector;
		/** Before the last step of the physics. */
		FVector Speed = FVector::ZeroVector;
		double StillFor = 0.0;
	};

	/** A piece that somebody has taken, until they let go. */
	struct FTaken
	{
		TWeakObjectPtr<USceneComponent> Source;
		TWeakObjectPtr<AStratumLooseThing> Thing;
	};

	/** The hand of somebody close by. */
	struct FHand
	{
		TWeakObjectPtr<const UStratumInteractorComponent> Hand;
		FVector Location = FVector::ZeroVector;
		FVector Velocity = FVector::ZeroVector;
		bool bThere = false;
	};

	UFUNCTION()
	void OnHit(UPrimitiveComponent* Own, AActor* Other, UPrimitiveComponent* OtherPart, FVector Impulse, const FHitResult& Hit);

	void MakeBodies();
	/** Looks a few times a second whether somebody with hands is close. */
	void Watch();
	/** The piece a hand would take, or INDEX_NONE. */
	int32 FindPiece(const UStratumInteractorComponent& Hand) const;
	/** This piece, and everything that touches it, directly or through others. Returns their numbers. */
	TArray<int32> Wake(int32 First);
	void Push(int32 Index, const FVector& Velocity);
	/** It belongs to somebody else now, or fell into the deep. */
	void Remove(int32 Index);
	void Rest();
	void UpdateHands(float DeltaSeconds);
	void UpdatePieces(float DeltaSeconds);
	/** The bright edge around the piece that would be taken now. */
	void UpdateLook();

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Bodies;

	/** What pushes pieces where a hand is. As many as there are hands. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UCapsuleComponent>> Fists;

	TArray<FPart> Parts;
	TArray<FHand> Hands;
	TArray<FTaken> Taken;
	TWeakObjectPtr<AStratumLooseThing> LastTaken;
	TWeakObjectPtr<UStaticMeshComponent> Marked;
	FTimerHandle WatchTimer;
	int32 NumAwake = 0;
	int32 FocusCount = 0;
	/** Since the last piece was woken. */
	double LooseFor = 0.0;
	double LastSound = -1.0;
	double LastFeel = -1.0;
	/** Somebody with hands is close. */
	bool bWatched = false;
};
