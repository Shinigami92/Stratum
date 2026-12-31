#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumLampLink.generated.h"

class FLightSceneProxy;
class ULightComponent;
class UMaterialParameterCollection;
class USpotLightComponent;

/**
 * Tells materials where the lamp of the player is, for paint that shines back only in its light, and how far away walls are drawn in detail.
 * Writes three vectors into MPC_Stratum every frame, after the camera moved:
 *   LampPosition    XYZ in world space in cm, W: 1 while the lamp is on, otherwise 0
 *   LampDirection   XYZ of length 1 away from the lamp, W: cosine of the angle between the middle and the edge of its cone
 *   WallReach       X: how far away walls keep their relief, 1 is 60 m. Y: and the colors of their texture, 1 is 130 m. Z: how much stronger their contrast gets there
 * The first two are floats. 20 km from the origin that is about 0.2 cm, enough for a cone of light.
 * Without the asset it does nothing.
 *
 * It also keeps the lamp of the player from going dark in the shadow of another light, see KeepApart().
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

	/**
	 * The forward renderer has four channels for the shadows of all lights. A light gets one when it is added to the scene, which none of the lights around it has, and keeps it wherever it is
	 * carried. Near a light with the same channel both share their shadows: then the lamp lights nothing that is in the shadow of the other one, until it is turned off and on.
	 * So it is added again as soon as it meets a light with shadows that was not there the last time. If all channels are taken, it shines without a shadow.
	 */
	void KeepApart(USpotLightComponent& Lamp, bool bOn);

	UPROPERTY(Transient)
	TObjectPtr<UMaterialParameterCollection> Collection;

	FDelegateHandle UpdateHandle;

	/** Lights with shadows that are close enough to get into the cone of the lamp soon. */
	TArray<TWeakObjectPtr<ULightComponent>> Around;
	double NextSearch = 0.0;
	/** Those that reached into the cone of the lamp when it got its channel. Only compared, never used. */
	TSet<const FLightSceneProxy*> Apart;
	bool bForward = false;
	bool bWasOn = false;
};
