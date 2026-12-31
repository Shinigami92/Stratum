#pragma once

#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/AssetUserData.h"
#include "StratumOutlineComponent.generated.h"

/** Kept in a mesh that can be used: what draws the edge around it. The same shape with smooth normals, made by Tools/Editor/build_kit_outlines.py. */
UCLASS(BlueprintType)
class STRATUM_API UStratumMeshOutline : public UAssetUserData
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Outline")
	TObjectPtr<UStaticMesh> Outline;
};

/**
 * A thin bright edge around one part of something, for as long as it can be used.
 * It is a slightly larger copy behind the part, so it needs no custom depth and works with and without ray tracing. It fades by itself, and costs nothing once it is gone.
 */
UCLASS()
class STRATUM_API UStratumOutlineComponent : public UStaticMeshComponent
{
	GENERATED_BODY()

public:
	UStratumOutlineComponent();

	/** Fades the edge around this part in or out. Does nothing if its mesh has no outline. */
	static void Show(UStaticMeshComponent& Part, bool bShow);

	/** 0 to 1. */
	float GetStrength() const { return Strength; }

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	/** The material reads the strength from custom primitive data at this index. */
	static constexpr int32 StrengthDataIndex = 0;

	bool bWanted = false;
	float Strength = 0.f;
};
