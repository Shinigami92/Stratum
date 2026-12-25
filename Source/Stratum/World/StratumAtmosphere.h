#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/StratumMood.h"
#include "StratumAtmosphere.generated.h"

class APostProcessVolume;
class AStaticMeshActor;
class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class USkyLightComponent;

/**
 * The mist, the light from everywhere, the weak light from above and the exposure of a whole map. One per map, and no other fog, sky light or
 * directional light next to it: the engine only draws one fog.
 * Follows the eyes of the player, or the camera of a benchmark, and slowly turns into the AStratumMood they are in. Without one it stays as it is.
 * Costs nothing while nothing changes.
 */
UCLASS()
class STRATUM_API AStratumAtmosphere : public AActor
{
	GENERATED_BODY()

public:
	AStratumAtmosphere();

	/** The volume that sets the exposure. If empty, the first one without bounds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Atmosphere")
	TObjectPtr<APostProcessVolume> PostProcess;

	/** The sphere behind everything. Its material can read the tint from custom primitive data 0 to 2. If empty, the first mesh with a material named M_Backdrop. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Atmosphere")
	TObjectPtr<AStaticMeshActor> Backdrop;

	/** The player was put somewhere else while the picture is black: with the next frame everything looks as it does there, without a blend. */
	static void Snap(const UObject* WorldContext);

	/** For the editor: shows this mood at once, for pictures of a place and for its reflections. In the game the player's place decides again a moment later. */
	UFUNCTION(BlueprintCallable, Category = "Atmosphere")
	void ShowMood(AStratumMood* Mood);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Atmosphere")
	TObjectPtr<UExponentialHeightFogComponent> Fog;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Atmosphere")
	TObjectPtr<USkyLightComponent> Ambient;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Atmosphere")
	TObjectPtr<UDirectionalLightComponent> Sun;

private:
	void FindOthers();
	void CollectMoods();
	const AStratumMood* FindMood(const FVector& Location) const;
	bool GetEyes(FVector& Out) const;

	/** The moods in the order in which they win. */
	TArray<TWeakObjectPtr<const AStratumMood>> Moods;

	void Follow(float DeltaSeconds);
	void Enter(const AStratumMood& Mood, bool bAtOnce, double Height);
	void Blend(float DeltaSeconds);
	FStratumLook ReadLook() const;
	void Apply(const FStratumLook& Look);

	TWeakObjectPtr<const AStratumMood> Current;
	FStratumLook Shown;
	FStratumLook From;
	FStratumLook To;
	float BlendTime = 0.f;
	/** Seconds since the blend began. */
	float Blended = 0.f;
	int32 StepsDone = 0;
	bool bBlending = false;

	FVector LastEyes = FVector::ZeroVector;
	float NextLook = 0.f;
	bool bSnap = true;
};
