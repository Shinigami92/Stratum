#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/StratumLightSphere.h"
#include "StratumFallZone.generated.h"

class APawn;
class UBoxComponent;

/**
 * A fall that ends inside this box and too far from the last light sphere leads back to the last ledge, or to a place of its own if that is close behind the player,
 * see AStratumCharacterBase::FindReturn. For holes the player gets to long after that sphere.
 * Whoever comes down on solid ground in here is put back as well if it was deeper than one step of the way, see bNoWayOut.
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

	/**
	 * Nothing deeper than StratumLimits::SafeDrop is survived in here, because people might land where they never get out again: on a floor without stairs, on something
	 * invisible that ends falls, or on what moves. Off only for a box in which every floor leads on, above all if stairs of the way are in it: there a jump is a jump, as everywhere else.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Falling")
	bool bNoWayOut = true;

	/** Never to the last light sphere or the last ledge, always to the place of this zone. For places where those can be under water or behind a closed door. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Falling")
	bool bOnlyOwnPlace = false;

	/** Optional: water in this box, its surface is at the height of this actor. Whoever falls into it hears that. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Falling")
	TObjectPtr<AActor> Water;

	bool Contains(const FVector& Location) const;

	/** Position of the body and view direction, like UStratumProgress::GetRespawn. */
	FTransform GetRespawn(const APawn& Body) const;

	virtual void OnConstruction(const FTransform& Transform) override;

protected:
	/** Only drawn in the editor. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Falling")
	TObjectPtr<UBoxComponent> Box;
};
