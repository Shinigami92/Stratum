#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumBounce.generated.h"

class AStratumAtmosphere;
class AStratumFader;
class UMaterialParameterCollection;
class UTextureRenderTargetVolume;

/**
 * The light that bounces off floors and walls in one hall, collected ahead at a grid of points (Tools/bake_bounce.sh), with the lamps that were on in that moment.
 * Belongs to the map it was collected in: after a hall has moved or got other lamps, it has to be collected again.
 */
UCLASS(BlueprintType)
class STRATUM_API UStratumBounceVolume : public UDataAsset
{
	GENERATED_BODY()

public:
	/** The first point, in the map. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Bounce")
	FVector Min = FVector::ZeroVector;

	/** Between two points, in cm. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Bounce")
	double Step = 0.0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Bounce")
	FIntVector Size = FIntVector::ZeroValue;

	/** True to scale (1) nothing of it can be seen, the surfaces of this world are too dark. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bounce", meta = (ClampMin = "0.0"))
	float Strength = 2.5f;

	/** Share of the light from everywhere that is left in this hall. That light makes shadows flat. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bounce", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float Ambient = 0.35f;

	/** Takes over what stratum.BounceBake has written. False if the file is broken or has more points than the texture. */
	UFUNCTION(BlueprintCallable, Category = "Bounce", meta = (DevelopmentOnly))
	bool ReadBake(const FString& File);

	FBox GetBox() const { return FBox(Min, Min + FVector(Size - FIntVector(1)) * Step); }
	const TArray<uint8>& GetLight() const { return Light; }

private:
	/** All points for red, then for green, then for blue. Each has its direction (X, Y, Z) and what comes from everywhere (W), as half floats. */
	UPROPERTY()
	TArray<uint8> Light;
};

/** One hall with light that bounces. Its light can change once, when the blinds open for example. */
USTRUCT(BlueprintType)
struct FStratumBounceHall
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bounce")
	TObjectPtr<UStratumBounceVolume> Volume;

	/** The same points once Change has got power. Empty if it always stays the same. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bounce")
	TObjectPtr<UStratumBounceVolume> After;

	/** Has no target of its own. Goes from the first volume to the second one. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bounce")
	TObjectPtr<AStratumFader> Change;
};

/**
 * Shows the UStratumBounceVolume of the hall the eyes are in (AStratumAtmosphere::Bounces). Its light goes into one small texture that all materials read (Tools/Editor/build_bounce.py),
 * so nothing has to be exchanged on the meshes. Outside of such halls the materials skip it. Slowly comes and goes, only a jump to another place changes it at once.
 * stratum.Bounce 0 switches it off, for pictures of both.
 */
UCLASS()
class STRATUM_API UStratumBounce : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	/** Points that fit into the texture, RT_Bounce. Red, green and blue lie above each other in it. */
	static const FIntVector MaxSize;

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UStratumBounce, STATGROUP_Tickables); }

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	/** Index into AStratumAtmosphere::Bounces, or INDEX_NONE. */
	int32 FindHall(const FVector& Eyes) const;
	/** How far a hall has gone from before to after, 0 to 1. */
	static float GetChange(const FStratumBounceHall& Hall);
	void Fill(const FStratumBounceHall& Hall, float Change) const;
	void Apply() const;

	UPROPERTY()
	TObjectPtr<UMaterialParameterCollection> Collection;
	UPROPERTY()
	TObjectPtr<UTextureRenderTargetVolume> Texture;
	/** The hall in the texture, and how far it had changed when it got there. */
	int32 Shown = INDEX_NONE;
	float ShownChange = 0.f;
	TWeakObjectPtr<AStratumAtmosphere> Atmosphere;
	FVector LastEyes = FVector(TNumericLimits<float>::Max());
	/** How far it has come in, 0 to 1. */
	float Share = 0.f;
};
