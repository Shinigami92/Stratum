#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StratumGauge.generated.h"

class AStratumMover;
class UStaticMeshComponent;

/** A pointer that shows how far a mover has come, such as the lamp in a long lift that sinks along a slot. No letters, no numbers. */
UCLASS()
class STRATUM_API AStratumGauge : public AActor
{
	GENERATED_BODY()

public:
	AStratumGauge();

	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Gauge")
	TObjectPtr<AStratumMover> Mover;

	/** Where the pointer is when the mover is at its end, relative to the actor. At the start it is at the actor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gauge", meta = (MakeEditWidget))
	FVector Travel = FVector(0.f, 0.f, -100.f);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Gauge")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Gauge")
	TObjectPtr<UStaticMeshComponent> Pointer;

private:
	float Shown = -1.f;
};
