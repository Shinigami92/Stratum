#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumLightRow.generated.h"

class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UStaticMesh;

/**
 * Lamps that come on one after the other when they get power, and stay on. With HoldFor the first power is not enough: they go out again.
 * Dark lamps are not drawn. The dead fixtures around them are ordinary meshes.
 */
UCLASS()
class STRATUM_API AStratumLightRow : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumLightRow();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights")
	TObjectPtr<UStaticMesh> LampMesh;

	/** Relative to the actor, in the order in which they come on. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights")
	TArray<FTransform> Lamps;

	/** Time between two lamps. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights", meta = (ClampMin = "0", Units = "s"))
	float Interval = 0.35f;

	/** A dull thud per lamp, about a dozen per row. The sound needs its time to reach the player. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights")
	bool bThud = true;

	/** Played once at the actor when the row gets power. Names as in Stratum::PlaySound, none is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights")
	FName PowerSound;

	/** Real lights spread evenly over the row. Each one costs frame time. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights", meta = (ClampMin = "0"))
	int32 MaxLights = 0;

	/** Candelas. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights")
	float LightIntensity = 30.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights", meta = (Units = "cm"))
	float LightRadius = 1500.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights")
	FColor LightColor = FColor(255, 214, 170);

	/** If set: the first time the lamps only hold this long after the last one came on. Then they go out in the same order, and the next power is for good. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lights", meta = (ClampMin = "0", Units = "s"))
	float HoldFor = 0.f;

	UFUNCTION(BlueprintPure, Category = "Lights")
	bool IsOn() const { return bOn; }

	virtual void OnConstruction(const FTransform& Transform) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lights")
	TObjectPtr<UInstancedStaticMeshComponent> LampInstances;

private:
	void LightNext();
	void DarkNext();
	void PutOut();
	void ShowLamp(int32 Index);
	void Thud(const FVector& Location);

	/** By the number of their lamp. */
	UPROPERTY(Transient)
	TMap<int32, TObjectPtr<UPointLightComponent>> Lights;

	int32 NextLamp = 0;
	/** The next lamp that goes out. */
	int32 NextDark = 0;
	bool bOn = false;
	/** They have been out again once. */
	bool bFailed = false;
	FTimerHandle NextTimer;
};
