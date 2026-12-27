#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumBounceBake.generated.h"

class ASceneCapture;

/**
 * Collects the light that bounces in a hall, see World/StratumBounce.h: takes a small picture in all directions at thousands of points of the running game.
 * Tools/bake_bounce.sh does all of it. Not in Shipping builds.
 */
UCLASS()
class UStratumBounceBake : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Tick(float DeltaTime) override;
	virtual bool IsTickableWhenPaused() const override { return true; }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UStratumBounceBake, STATGROUP_Tickables); }

	/** Collects the light in a box of the map (cm) into Saved/Bounce/<Name>.bin. Takes about a minute. */
	void Bake(const FString& Name, const FBox& Box, double Step);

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

	void BakeSome();
	void FinishBake();

	FVolume Baking;
	TArray<bool> Valid;
	int32 NextProbe = INDEX_NONE;
	UPROPERTY()
	TObjectPtr<ASceneCapture> Camera;
};
