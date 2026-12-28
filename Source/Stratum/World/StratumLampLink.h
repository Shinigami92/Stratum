#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumLampLink.generated.h"

class UMaterialParameterCollection;

/**
 * Tells materials where the lamp of the player is, for paint that shines back only in its light, and how far away walls are drawn in detail.
 * Writes three vectors into MPC_Stratum every frame, after the camera moved:
 *   LampPosition    XYZ in world space in cm, W: 1 while the lamp is on, otherwise 0
 *   LampDirection   XYZ of length 1 away from the lamp, W: cosine of the angle between the middle and the edge of its cone
 *   WallReach       X: how far away walls keep their relief, 1 is 60 m. Y: and the colors of their texture, 1 is 130 m. Z: how much stronger their contrast gets there
 * The first two are floats. 20 km from the origin that is about 0.2 cm, enough for a cone of light.
 * Without the asset it does nothing.
 */
UCLASS()
class UStratumLampLink : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

private:
	void Update(UWorld* World, ELevelTick TickType, float DeltaSeconds);

	UPROPERTY(Transient)
	TObjectPtr<UMaterialParameterCollection> Collection;

	FDelegateHandle UpdateHandle;
};
