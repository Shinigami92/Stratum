#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StratumDrifter.generated.h"

class UStaticMeshComponent;

/** Something huge that slowly turns or travels in the distance. Only to look at: no collision, no shadow. */
UCLASS()
class STRATUM_API AStratumDrifter : public AActor
{
	GENERATED_BODY()

public:
	AStratumDrifter();

	/** Degrees per second around the actor's own axes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter")
	FRotator TurnRate = FRotator::ZeroRotator;

	/** There and back between the start and this offset, in the actor's own directions. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter", meta = (MakeEditWidget))
	FVector Travel = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter", meta = (ClampMin = "0", Units = "CentimetersPerSecond"))
	float Speed = 200.f;

	/** Where on the way it starts: 0 at the start, 1 at the other end, 2 back again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter", meta = (ClampMin = "0", ClampMax = "2"))
	float Phase = 0.f;

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Drifter")
	TObjectPtr<USceneComponent> Root;

	/** Moves inside the actor, so the actor keeps its place in the level. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Drifter")
	TObjectPtr<UStaticMeshComponent> Mesh;

private:
	double Traveled = 0.0;
};
