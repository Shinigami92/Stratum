#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumLastLamps.generated.h"

class UInstancedStaticMeshComponent;
class UStaticMesh;

/**
 * Lamps that still burn, until POWER_OFF: then they go out one after another, each of them softly, and never come back. The opposite of AStratumLightRow.
 * Only glowing surfaces, no lights. Their materials read how bright they are (0 to 1) from custom data 0 of the instance.
 */
UCLASS()
class STRATUM_API AStratumLastLamps : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumLastLamps();

	/** Relative to the actor, in the order in which they go out. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamps")
	TArray<FTransform> Lamps;

	/** The light of each lamp on the wall, a card this far behind it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamps", meta = (Units = "cm"))
	float GlowBehind = 120.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamps")
	FVector GlowScale = FVector::OneVector;

	/** How bright they are at the beginning. They are the last ones, and weak. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamps", meta = (ClampMin = "0", ClampMax = "2"))
	float Brightness = 1.f;

	/** Between two lamps. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamps", meta = (ClampMin = "0", Units = "s"))
	float Interval = 0.4f;

	/** Until one lamp is out. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamps", meta = (ClampMin = "0.2", Units = "s"))
	float FadeTime = 1.f;

	/** A dull thud with each of them, 0 for none. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float ThudVolume = 0.6f;

	/** Played once, where the actor is. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName Sound = TEXT("Power_Down");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (Units = "cm"))
	float SoundRadius = 45000.f;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamps")
	TObjectPtr<UInstancedStaticMeshComponent> Glass;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamps")
	TObjectPtr<UInstancedStaticMeshComponent> Glow;

private:
	void Rebuild();
	void Show(int32 Index, float Level);
	void TurnOff();

	float Elapsed = 0.f;
	bool bOut = false;
};
