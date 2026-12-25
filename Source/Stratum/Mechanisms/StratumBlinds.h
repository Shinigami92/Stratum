#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumBlinds.generated.h"

class UAudioComponent;
class UBoxComponent;
class UInstancedStaticMeshComponent;
class UStaticMesh;

/**
 * Metal blinds in front of a window. Closed they are plates that overlap. When they open, one slat after the other turns, and then the first one
 * is pulled along and takes all others with it, until they hang together at the far side.
 *
 * The actor stands in the middle of the closed area. X points into the room, Y along the window. Rows open from the bottom up and gather at the top,
 * columns (bVertical) open from the left to the right as seen from the room and gather at the right.
 */
UCLASS()
class STRATUM_API AStratumBlinds : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumBlinds();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blinds", meta = (ClampMin = "1", ClampMax = "500"))
	int32 Slats = 24;

	/** Its longest side along Y and its thickness along X. It is scaled to SlatSize. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blinds")
	TObjectPtr<UStaticMesh> SlatMesh;

	/** X: thickness, Y: length of a slat, Z: its width. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blinds", meta = (Units = "cm"))
	FVector SlatSize = FVector(2.0, 400.0, 24.0);

	/** How far one slat covers the next one. Below 0 there are gaps, for lines of light on the floor. The blinds are Slats * (SlatSize.Z - Overlap) wide. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blinds", meta = (Units = "cm"))
	float Overlap = 2.f;

	/** Columns that stand next to each other, instead of rows. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blinds")
	bool bVertical = false;

	/** How far every slat turns around its long side. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blinds", meta = (ClampMin = "10", ClampMax = "90", Units = "deg"))
	float OpenAngle = 80.f;

	/** The slats also gather at one side, and the way is free. Otherwise they only turn, and nobody gets through. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blinds")
	bool bGather = true;

	/** For everything together. Closing takes as long. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blinds", meta = (ClampMin = "0.1", Units = "s"))
	float OpenTime = 10.f;

	/** Part of OpenTime: from the moment in which the first slat begins to turn until the last one does. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blinds", meta = (ClampMin = "0", Units = "s"))
	float WaveTime = 4.f;

	/** While they move. Names as in Stratum::PlaySound, none is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName LoopSound = TEXT("Blinds_Loop");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float LoopVolume = 1.f;

	/** For a slat that has turned, about a dozen per wave. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName ClackSound = TEXT("Blinds_Clack");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (Units = "cm"))
	float SoundRadius = 6000.f;

	/** Also while they are still moving there. */
	UFUNCTION(BlueprintPure, Category = "Blinds")
	bool IsOpening() const { return bOpen; }

	UFUNCTION(BlueprintPure, Category = "Blinds")
	bool IsOpen() const { return bOpen && Clock >= OpenTime; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Blinds")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Blinds")
	TObjectPtr<UInstancedStaticMeshComponent> SlatInstances;

	/** One plain wall instead of many thin plates. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Blinds")
	TObjectPtr<UBoxComponent> Blocker;

private:
	/** Distance between two closed slats. */
	double GetPitch() const { return FMath::Max(SlatSize.Z - Overlap, 1.0); }
	/** Seconds one slat needs to turn. */
	double GetTurnTime() const;
	/** When this slat begins to turn. */
	double GetTurnStart(int32 Index) const;

	/** Across the slats, in the order in which they open. 0 is the middle. */
	double GetClosedPlace(int32 Index) const { return (Index - 0.5 * (Slats - 1)) * GetPitch(); }
	FVector ToLocal(double Across) const { return bVertical ? FVector(0.0, -Across, 0.0) : FVector(0.0, 0.0, Across); }

	void Build();
	/** Puts every slat where it belongs at the current time. */
	void Show();
	void Clack(double Before) const;
	/** Closed again only when nobody stands in it. Returns false as long as somebody does. */
	bool UpdateBlocker();
	bool IsPlayerInside() const;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Loop;

	TArray<FTransform> Places;
	bool bOpen = false;
	/** Seconds since they began to open. Runs back when they close. */
	double Clock = 0.0;
};
