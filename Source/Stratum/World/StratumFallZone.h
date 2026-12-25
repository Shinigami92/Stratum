#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/StratumLightSphere.h"
#include "StratumFallZone.generated.h"

class APawn;
class UBoxComponent;

/**
 * A fall that fades out inside this box leads back to a place of its own, and not to the last light sphere.
 * For holes the player gets to long after that sphere.
 */
UCLASS()
class STRATUM_API AStratumFallZone : public AActor
{
	GENERATED_BODY()

public:
	AStratumFallZone();

	/** The zone at this place, if there is one. */
	static const AStratumFallZone* Find(const UWorld* World, const FVector& Location);

	/** Half the size of the box. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Falling", meta = (Units = "cm"))
	FVector Extent = FVector(500.f, 500.f, 200.f);

	/** Where the feet stand afterwards, in the world and not relative to this box. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Falling", meta = (Units = "cm"))
	FVector ReturnLocation = FVector::ZeroVector;

	/** Where the player looks afterwards, in the world. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Falling", meta = (Units = "deg"))
	float ReturnYaw = 0.f;

	/** Other views and places for later, in the world like ReturnYaw and ReturnLocation. The last one whose control was used wins. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Falling")
	TArray<FStratumLaterView> LaterViews;

	bool Contains(const FVector& Location) const;

	/** Position of the body and view direction, like UStratumProgress::GetRespawn. */
	FTransform GetRespawn(const APawn& Body) const;

	virtual void OnConstruction(const FTransform& Transform) override;

protected:
	/** Only drawn in the editor. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Falling")
	TObjectPtr<UBoxComponent> Box;
};
