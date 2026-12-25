#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StratumLadder.generated.h"

class ACharacter;
class UInstancedStaticMeshComponent;
class UStaticMesh;
struct FStratumGrip;

/**
 * A ladder both bodies can climb. The origin is at its foot in the plane of the rungs, +X points away from the wall
 * towards the climber. The ledge it leads to lies at Height, behind the ladder (-X).
 */
UCLASS()
class STRATUM_API AStratumLadder : public AActor
{
	GENERATED_BODY()

public:
	AStratumLadder();

	/** From the foot to the ledge. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ladder", meta = (ClampMin = "100", Units = "cm"))
	float Height = 600.f;

	/** How far the rails go on above the ledge, so hands find something to hold at the top. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ladder", meta = (ClampMin = "0", Units = "cm"))
	float HandholdHeight = 100.f;

	/** Distance between the rails. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ladder", meta = (ClampMin = "20", Units = "cm"))
	float Width = 50.f;

	/** One meter of ladder, origin at the bottom center. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ladder")
	TObjectPtr<UStaticMesh> SegmentMesh;

	/** Stacks the segments again. Runs on its own when a value changes in the editor. */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Ladder")
	void Rebuild();

	FVector ToLocal(const FVector& Location) const { return GetActorTransform().InverseTransformPositionNoScale(Location); }
	FVector ToWorld(const FVector& Location) const { return GetActorTransform().TransformPositionNoScale(Location); }

	/** True if a hand at this place can close around a rung or a rail. */
	UFUNCTION(BlueprintPure, Category = "Ladder")
	bool CanGrip(const FVector& Hand) const;

	/** The rung or rail closest to a hand. Remembers it in the grip, so the hand stays there. */
	void GetGrip(const FVector& Hand, FStratumGrip& Grip) const;

	/** True if a body at this place can still belong to the ladder. */
	bool IsNear(const FVector& Body) const;

	/** True if the line passes through the ladder. */
	bool IsCrossedBy(const FVector& Start, const FVector& End) const;

	/**
	 * Finds room for a body on the ledge or at the foot. The result is a body position, not a floor position.
	 * MaxGap is how far the floor may lie below the end of the ladder.
	 */
	bool FindStandingPlace(bool bTop, const ACharacter& Body, FVector& OutLocation, float MaxGap = 40.f) const;

	/** The first ladder in this world that passes the test. There are only a few, so asking every frame is fine. */
	static AStratumLadder* Find(const UWorld* World, TFunctionRef<bool(const AStratumLadder&)> Test);

	virtual void OnConstruction(const FTransform& Transform) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ladder")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ladder")
	TObjectPtr<UInstancedStaticMeshComponent> Segments;
};
