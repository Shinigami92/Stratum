#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StratumWaterZone.generated.h"

class AStratumMover;
class UBoxComponent;

/**
 * Water that rises. Whoever stands too deep in it inside this box is brought back like after a fall, see AStratumFallZone and AStratumLightSphere for where to.
 * Nobody can swim, and a place that is under water for good must not hold anybody.
 */
UCLASS()
class STRATUM_API AStratumWaterZone : public AActor
{
	GENERATED_BODY()

public:
	AStratumWaterZone();

	/** Half the size of the box. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Water", meta = (Units = "cm"))
	FVector Extent = FVector(500.f, 500.f, 200.f);

	/** Its moving mesh is as high as the surface. Before it left its start nothing happens. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Water")
	TObjectPtr<AStratumMover> Surface;

	/** So far above the feet. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Water", meta = (ClampMin = "0", Units = "cm"))
	float Depth = 90.f;

	/** Whether a fall must not lead back to this place of a body, with its feet at this height. While the water still rises, wet feet are enough. */
	static bool IsFlooded(const UWorld* World, const FVector& Body, double FeetZ);

	virtual void OnConstruction(const FTransform& Transform) override;

protected:
	virtual void BeginPlay() override;

	/** Only drawn in the editor. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Water")
	TObjectPtr<UBoxComponent> Box;

private:
	void Check();

	/** How far the water stands above the feet of a body in this box. Nothing outside of the box, or before the water has left its start. */
	TOptional<double> GetDepthAt(const FVector& Body, double FeetZ) const;

	FTimerHandle CheckTimer;
};
