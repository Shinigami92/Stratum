#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/StratumMood.h"
#include "StratumAtmosphere.generated.h"

class APostProcessVolume;
class AStaticMeshActor;
class AStratumMaglev;
class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class USkyLightComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UStratumBounceVolume;

/**
 * The mist, the light from everywhere, the weak light from above, the dust in the air and the exposure of a whole map. One per map, and no other fog, sky light or
 * directional light next to it: the engine only draws one fog.
 * Follows the eyes of the player, or the camera of a benchmark, and slowly turns into the AStratumMood they are in. Without one it stays as it is.
 * Costs nothing while nothing changes, except for the dust: a few thousand small quads around the eyes, moved by their material.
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

	/** SM_Air of Tools/Editor/build_effects.py. Without it there is no dust. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Atmosphere")
	TObjectPtr<UStaticMesh> DustMesh;

	/** Halls with light that bounces, see UStratumBounce. Put in by Tools/Editor/strata_finish.py. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Atmosphere")
	TArray<TObjectPtr<UStratumBounceVolume>> Bounces;

	/** How much of the light from everywhere is left, 0 to 1. Where light bounces there is less of it. */
	void SetAmbientShare(float Share);

	/** The player was put somewhere else while the picture is black: with the next frame everything looks as it does there, without a blend. */
	static void Snap(const UObject* WorldContext);

	/** How much darker (below 0) or brighter the whole game is than its places are set, in steps of the exposure: our own choice for all of them, and what the player has added. */
	static float GetExposureShift(const UWorld* World);

	/** Whether there is dust in the air around the eyes right now. */
	bool IsDustShown() const;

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

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Atmosphere")
	TObjectPtr<UStaticMeshComponent> Dust;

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
	/** Keeps the box of dust around the eyes. The motes themselves stay where they are in the world: whoever rides on something sees them fly past. */
	void MoveDust(const FVector& Eyes, float DeltaSeconds, bool bAtOnce);
	/** How fast the world passes what the player rides on or in. Zero on solid ground. */
	FVector UpdateRide(const FVector& Eyes, float DeltaSeconds, bool bAtOnce);
	/**
	 * Looks for a roof over the player that belongs to the floor they stand on. Then there is a cabin, and its air is not the one outside.
	 * On an open lift the air goes around the floor and never through it: going down, everything right above the floor would have come through it. Speed: how fast the world passes.
	 */
	void FindCabin(const USceneComponent& On, const FVector& Eyes, const FVector& Feet, const FVector& Speed);
	/** The train the player rides in. It stands still while everything outside moves, so its floor tells nothing. */
	const AStratumMaglev* FindTrain() const;
	FStratumLook ReadLook() const;
	void Apply(const FStratumLook& Look);

	TWeakObjectPtr<const AStratumMood> Current;
	FStratumLook Shown;
	FStratumLook From;
	FStratumLook To;
	FStratumAir Air;
	float AmbientShare = 1.f;
	/** What the exposure was shifted by, and the console variable for ray tracing, to see at once when one of them changes. */
	FVector2f LastTuned = FVector2f(-1000.f);
	/** How far all motes have drifted, in boxes. */
	FVector Drifted = FVector::ZeroVector;
	TArray<TWeakObjectPtr<const AStratumMaglev>> Trains;
	TWeakObjectPtr<const USceneComponent> Floor;
	FTransform FloorWas;
	float NextCabinLook = 0.f;
	/** How fast the world passes, a little smoothed: motes turn into lines along it. */
	FVector Passing = FVector::ZeroVector;
	/** The cabin the player rides in, in the space of CabinAt, and how much of the dust in it is gone, 0 to 1. Empty without one. */
	FBox Cabin = FBox(ForceInit);
	FTransform CabinAt;
	float CabinShare = 0.f;
	float BlendTime = 0.f;
	/** Seconds since the blend began. */
	float Blended = 0.f;
	int32 StepsDone = 0;
	bool bBlending = false;

	FVector LastEyes = FVector::ZeroVector;
	float NextLook = 0.f;
	bool bSnap = true;
};
