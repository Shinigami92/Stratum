#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumLaidLine.generated.h"

class AStratumDrifter;
class UInstancedStaticMeshComponent;
class UStaticMeshComponent;

/**
 * A line on masts along +X that a train lays: a drum on its last wagon turns, and behind it the line hangs from mast to mast. What lies behind the drum at the beginning hangs there already.
 * POWER_ON makes it live: its lamps come on one after another, up to the drum, and then with every new mast. Only to look at, from far away.
 */
UCLASS()
class STRATUM_API AStratumLaidLine : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumLaidLine();

	/** A drifter with bLeaves that goes along +X of this actor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line")
	TObjectPtr<AStratumDrifter> Train;

	/** Where the drum is while the train stands, in this actor's directions. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line", meta = (MakeEditWidget))
	FVector Drum = FVector::ZeroVector;

	/** Where the line leaves the drum, from its middle upwards. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line", meta = (Units = "cm"))
	float DrumRadius = 640.f;

	/** The foot of the first mast. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line", meta = (MakeEditWidget))
	FVector FirstMast = FVector::ZeroVector;

	/** The length of the span mesh. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line", meta = (ClampMin = "100", Units = "cm"))
	float Spacing = 6000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line", meta = (ClampMin = "2"))
	int32 NumMasts = 40;

	/** Where the line hangs, above the foot of a mast. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line", meta = (Units = "cm"))
	float HangsAt = 1400.f;

	/** Between two lamps, as long as there are masts. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line", meta = (ClampMin = "0.01", Units = "s"))
	float LampInterval = 0.2f;

	/** Every one of these has no lamp any more. 0 for none. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line", meta = (ClampMin = "0"))
	int32 BrokenEvery = 9;

	virtual void Tick(float DeltaSeconds) override;
	virtual void OnConstruction(const FTransform& Transform) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Line")
	TObjectPtr<UInstancedStaticMeshComponent> Masts;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Line")
	TObjectPtr<UInstancedStaticMeshComponent> Spans;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Line")
	TObjectPtr<UInstancedStaticMeshComponent> Lamps;

	/** Its axis is Y. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Line")
	TObjectPtr<UStaticMeshComponent> DrumMesh;

	/** From the last mast to the drum, 1000 long along +X. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Line")
	TObjectPtr<UStaticMeshComponent> LoosePart;

private:
	void Rebuild();
	void Update(float DeltaSeconds);
	FVector GetMast(int32 Index) const { return FirstMast + FVector(double(Spacing) * Index, 0.0, 0.0); }

	/** Masts the line has reached, and those with a lamp that is on. */
	int32 Laid = 0;
	int32 Lit = 0;
	float LampClock = 0.f;
	bool bLive = false;
	/** After loading everything is there at once. */
	bool bAtOnce = false;
};
