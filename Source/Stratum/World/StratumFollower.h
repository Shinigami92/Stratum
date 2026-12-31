#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StratumFollower.generated.h"

class UStaticMeshComponent;

/** A wheel that a rope or a rail turns. */
USTRUCT(BlueprintType)
struct FStratumFollowerWheel
{
	GENERATED_BODY()

	/** Its first mesh turns around its own Y axis. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Follower")
	TObjectPtr<AActor> Wheel;

	/** Where the rope or the rail touches it. Below 0 it turns the other way. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Follower", meta = (Units = "cm"))
	float Radius = 100.f;
};

/**
 * Lets ropes run and wheels turn as far as something else moves: the ropes of a winch with its drum, the wheels of a crane with its way.
 * A rope stays where it is, its material (M_Rope_Run) reads from custom primitive data how far the steel has come and moves its strands by that.
 * Only to look at. It has no state of its own, everything follows from where the source is.
 */
UCLASS()
class STRATUM_API AStratumFollower : public AActor
{
	GENERATED_BODY()

public:
	AStratumFollower();

	/** AStratumDrifter that turns, or AStratumMover. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Follower")
	TObjectPtr<AActor> Source;

	/** Where the rope lies on a source that turns. A mover counts with the way it goes, times Ratio. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Follower", meta = (ClampMin = "0", Units = "cm"))
	float SourceRadius = 100.f;

	/** How far the rope goes for each cm of the source. Below 0 it goes the other way. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Follower")
	float Ratio = 1.f;

	/** The first mesh of each gets the way as custom primitive data 0, in radii of the rope. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Follower")
	TArray<TObjectPtr<AActor>> Ropes;

	/** Of the rope itself: a thin one has finer strands and has to show the same speed. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Follower", meta = (ClampMin = "0.1", Units = "cm"))
	float RopeRadius = 20.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Follower")
	TArray<FStratumFollowerWheel> Wheels;

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	/** How far the source has moved the rope, in cm. */
	double GetWay() const;
	void Show(double Way);

	struct FTurning
	{
		TWeakObjectPtr<UStaticMeshComponent> Mesh;
		FQuat Start = FQuat::Identity;
		double Radius = 1.0;
	};
	TArray<FTurning> Turning;
	TArray<TWeakObjectPtr<UStaticMeshComponent>> Running;
	double Shown = 0.0;
};
