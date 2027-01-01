#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumTrail.generated.h"

class AStratumLightSphere;
class UInstancedStaticMeshComponent;
class UMaterialInterface;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;

/** One lamp beside the way. All places are relative to the actor. */
USTRUCT(BlueprintType)
struct FStratumTrailLamp
{
	GENERATED_BODY()

	/** What the save remembers it by, so it has to be the only one with this name in the map, and to keep it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp")
	FName Name;

	/** Which of the meshes of the actor its glass is. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp", meta = (ClampMin = "0", ClampMax = "2"))
	int32 Mesh = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp")
	FTransform Glass;

	/** Where its light is, on the side to which it shines. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp")
	FVector Light = FVector::ZeroVector;

	/** Candelas. 0: only its glass glows. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp", meta = (ClampMin = "0"))
	float Intensity = 5.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp", meta = (ClampMin = "0", Units = "cm"))
	float Radius = 1200.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp")
	bool bShadows = false;

	/** How close the player has to come. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp", meta = (ClampMin = "0", Units = "cm"))
	float Reach = 700.f;

	/** Lit air around it, half its size in every direction. 0: none. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp")
	FVector Haze = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp")
	FVector HazeAt = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp")
	FLinearColor HazeColor = FLinearColor(0.034f, 0.020f, 0.009f, 0.f);
};

/**
 * The orange lamps beside the way. Each of them is dark until the player has come close and can see it, then it flickers, comes on and stays on for good.
 * So whoever turns around sees where they have been. Nothing in the game says so.
 *
 * One actor for all lamps of a place, or of one hall of it. The glass is always there: its material reads from custom data 0 of the instance how bright it is (0 to 1).
 * Lights and lit air are made when a lamp comes on, so dark ones cost nothing.
 * Always loaded, because it has to remember them. A StratumLoadArea with a tag of this actor hides them together with their place.
 *
 * With bNeedsPower they stay dark until a control gives power, for a way that is walked twice: on the way back other lamps come on than on the way there.
 *
 * stratum.TrailLit 1 turns all of them on, to measure what they cost and for pictures. That is not saved.
 */
UCLASS()
class STRATUM_API AStratumTrail : public AActor, public IStratumSaveable, public IStratumSwitchable
{
	GENERATED_BODY()

public:
	/** As many different glasses can one actor have. */
	static constexpr int32 MaxMeshes = 3;

	AStratumTrail();

	/** Glasses, with M_Lamp_Trail. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trail")
	TArray<TObjectPtr<UStaticMesh>> Meshes;

	/** A sphere with a radius of 50. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trail")
	TObjectPtr<UStaticMesh> HazeMesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trail")
	TObjectPtr<UMaterialInterface> HazeMaterial;

	/** In any order. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trail")
	TArray<FStratumTrailLamp> Lamps;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trail")
	FColor LightColor = FColor(255, 204, 150);

	/** How loud a lamp is when it comes on: about like an own step from where the player makes it come on. The sound has three versions, _1 to _3, one for each way to flicker. None is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trail", meta = (ClampMin = "0"))
	float Volume = 0.8f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trail")
	FName Sound = TEXT("Lamp_On");

	/** Dark until it gets PowerOn, no matter who passes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trail")
	bool bNeedsPower = false;

	/** Those that somebody has passed who gets to this sphere. For saves from before there were such lamps, and for tests that begin at the sphere. */
	void LightUpTo(const AStratumLightSphere& Sphere);

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;

	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Trail")
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Glasses;

private:
	/** What a lamp is while the game runs. */
	struct FLamp
	{
		int32 Instance = INDEX_NONE;
		bool bOn = false;
		/** Seconds since it came on. Below 0 it still waits. */
		float Time = 0.f;
		/** Which way to flicker before it stays on. */
		int32 Start = 0;
		TWeakObjectPtr<UPointLightComponent> Light;
		TWeakObjectPtr<UStaticMeshComponent> Haze;
	};

	void Rebuild();
	void Check();
	/** Nothing solid is between these eyes and the front of the lamp. */
	bool IsSeen(const FVector& Eyes, const FStratumTrailLamp& Lamp) const;
	void TurnOn(int32 Index);
	/** Without the way there. */
	void ShowOn(int32 Index);
	void Show(int32 Index, float Level);

	/** Only counts with bNeedsPower. */
	bool bPowered = false;
	/** By the number of the lamp. */
	TArray<FLamp> States;
	int32 LastStart = 0;
	FTimerHandle CheckTimer;
	/** Where the player was at the last look. */
	TOptional<FVector> Last;
};
