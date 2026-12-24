#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StratumZone.generated.h"

class UBoxComponent;

/** A named box along the route. The playtest file notes in which one the player is. Has no effect by itself; AStratumLoadLock uses zones to know where the player is. */
UCLASS()
class STRATUM_API AStratumZone : public AActor
{
	GENERATED_BODY()

public:
	AStratumZone();

	/** Shown in the summary. Names with "Jump" in them count as jumping parts. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Zone")
	FName ZoneName;

	/** Half the size of the box. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Zone", meta = (Units = "cm"))
	FVector Extent = FVector(500.f, 500.f, 200.f);

	bool Contains(const FVector& Location) const;
	double GetVolume() const;

	virtual void OnConstruction(const FTransform& Transform) override;

protected:
	/** Only drawn in the editor. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Zone")
	TObjectPtr<UBoxComponent> Box;
};
