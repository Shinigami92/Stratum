#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumBounceTrial.generated.h"

class ASceneCapture;
class ULocalLightComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UMeshComponent;
class UPointLightComponent;
class USkyLightComponent;
class UVolumeTexture;

/**
 * Only a trial, off in the game: three ways to let light bounce. Switched by the console variable stratum.Bounce, so that all of them can be seen from the same spot.
 *   0  the game as it is
 *   1  weak lights without shadows where the light of the lamps falls, found by rays
 *   2  the light from everywhere takes its colors and directions from a picture of the place, taken where the closest reflection capture is
 *   3  light that stratum.BounceBake has collected in a small volume, read by copies of the materials in /Game/Stratum/Trial (Tools/Editor/build_bounce_trial.py)
 * Not in Shipping builds.
 */
UCLASS()
class UStratumBounceTrial : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Tick(float DeltaTime) override;
	virtual bool IsTickableWhenPaused() const override { return true; }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UStratumBounceTrial, STATGROUP_Tickables); }

	/** Collects the light in a box of the map (cm) into Saved/Bounce/<Name>.bin. Takes about a minute. */
	void Bake(const FString& Name, const FBox& Box, double Step);
	/** Adds the materials around the eyes to Saved/Bounce/materials.txt. */
	void ListMaterials() const;

private:
	struct FVolume
	{
		FString Name;
		FVector Min = FVector::ZeroVector;
		double Step = 0.0;
		FIntVector Size = FIntVector::ZeroValue;
		/** For every probe: red, green and blue, each from all directions (W) and its direction (X, Y, Z). */
		TArray<FVector4f> Light;
	};

	bool GetEyes(FVector& Out) const;
	void Clear();

	/** Remembers the light from everywhere as the place has it. */
	bool TakeSky();
	void UpdateFills(const FVector& Eyes);
	void UpdateSky(const FVector& Eyes);
	void UpdateVolume(const FVector& Eyes);
	void LoadVolumes();
	void ShowVolume(const FVolume& Volume);

	void BakeSome();
	void FinishBake();

	int32 Mode = 0;
	float NextLook = 0.f;

	UPROPERTY()
	TArray<TObjectPtr<UPointLightComponent>> Fills;
	uint32 LampsHash = 0;

	UPROPERTY()
	TObjectPtr<USkyLightComponent> Sky;
	/** What it was before. */
	float SkyIntensity = 0.f;
	FLinearColor SkyColor = FLinearColor::White;
	FVector SkyFrom = FVector::ZeroVector;

	TArray<FVolume> Volumes;
	int32 Shown = INDEX_NONE;
	UPROPERTY()
	TArray<TObjectPtr<UVolumeTexture>> Textures;
	UPROPERTY()
	TMap<TObjectPtr<UMaterialInterface>, TObjectPtr<UMaterialInstanceDynamic>> Copies;
	struct FSwapped
	{
		TWeakObjectPtr<UMeshComponent> Mesh;
		int32 Slot = 0;
		TWeakObjectPtr<UMaterialInterface> Before;
	};
	TArray<FSwapped> Swapped;
	TSet<TWeakObjectPtr<UMeshComponent>> Seen;

	FVolume Baking;
	TArray<bool> Valid;
	int32 NextProbe = INDEX_NONE;
	UPROPERTY()
	TObjectPtr<ASceneCapture> Camera;
};
