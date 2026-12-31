#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StratumPlaceLights.generated.h"

class AStratumControl;
class AStratumLightSphere;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UStaticMesh;

/**
 * A small bulb for every place of the way. It burns once the player got to that place, so whoever comes back sees how far they have been. Nothing in the game says so.
 * The bulbs are always there and only look at the spheres and the control, which remember for themselves, so there is nothing to save here.
 * The glass reads from custom data 0 of the instance how bright it is (0 to 1).
 */
UCLASS()
class STRATUM_API AStratumPlaceLights : public AActor
{
	GENERATED_BODY()

public:
	AStratumPlaceLights();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights")
	TObjectPtr<UStaticMesh> Mesh;

	/** Relative to the actor, in the order of the way. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights")
	TArray<FTransform> Bulbs;

	/** For each bulb the sphere where its place begins. A bulb also burns if one further along the way is awake: whoever is there came through here. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights")
	TArray<TObjectPtr<AStratumLightSphere>> Spheres;

	/** Optional: once this was used, all of them burn. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights")
	TObjectPtr<AStratumControl> Last;

	/** Candelas of the one soft light they share, while all of them burn. With fewer it is weaker. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights", meta = (ClampMin = "0"))
	float Intensity = 4.f;

	/** Where that light is, relative to the actor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights")
	FVector LightAt = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights", meta = (ClampMin = "0", Units = "cm"))
	float Radius = 900.f;

	virtual void OnConstruction(const FTransform& Transform) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lights")
	TObjectPtr<UInstancedStaticMeshComponent> Glass;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lights")
	TObjectPtr<UPointLightComponent> Light;

private:
	void Rebuild();
	void Check();
	int32 CountOpen() const;

	FTimerHandle CheckTimer;
	/** So many burn, from the first one on. */
	int32 Burning = 0;
};
