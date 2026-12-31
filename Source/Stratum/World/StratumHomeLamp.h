#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumHomeLamp.generated.h"

class UAudioComponent;
class UPointLightComponent;
class UStaticMeshComponent;

/**
 * The lamp of the first room. POWER_OFF: its light sinks in a few soft steps, and its hum with it. POWER_ON: it comes back in one.
 * The actor sits where its light is. The glass reads how bright it is (0 to 1) from custom primitive data 0.
 */
UCLASS()
class STRATUM_API AStratumHomeLamp : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumHomeLamp();

	/** How bright it still is after each step. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp")
	TArray<float> Steps = { 0.55f, 0.22f, 0.f };

	/** How long one step takes. Slow enough that nothing flickers. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp", meta = (ClampMin = "0.2", Units = "s"))
	float StepTime = 1.3f;

	/** Between two steps. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp", meta = (ClampMin = "0", Units = "s"))
	float RestTime = 1.1f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp", meta = (ClampMin = "0.2", Units = "s"))
	float WakeTime = 2.2f;

	/** What the walls throw back does not go out: there is still the stove, and the cold light from the roof. More than 1, because eyes get used to the dark. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp", meta = (ClampMin = "0", ClampMax = "4"))
	float SoftLeft = 2.4f;

	/** And its color then. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp")
	FColor SoftLeftColor = FColor(176, 200, 236);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float Volume = 0.24f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "50", Units = "cm"))
	float SoundRadius = 800.f;

	virtual void Tick(float DeltaSeconds) override;

	bool IsLit() const { return bOn; }

	/** It just answers that there is no power. */
	bool IsRefusing() const { return bRefusing; }

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual bool Refuse(bool bAnswer) override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	/** With shadows. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamp")
	TObjectPtr<UPointLightComponent> Light;

	/** Without shadows, somewhere in the middle of the room. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamp")
	TObjectPtr<UPointLightComponent> Soft;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamp")
	TObjectPtr<UStaticMeshComponent> Glass;

	/** Around the glass. Without a shadow, or it would lie on the ceiling as large as the room. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamp")
	TObjectPtr<UStaticMeshComponent> Cage;

private:
	void Show(float NewLevel);
	/** Level at this time after the action. Returns false once it is over. */
	bool GetLevelAt(float Time, float& Out) const;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Hum;

	float FullLight = 0.f;
	float FullSoft = 0.f;
	FLinearColor FullColor = FLinearColor::White;
	float Level = 1.f;
	/** Of the action that still runs. */
	float Elapsed = 0.f;
	bool bOn = true;
	/** It is dark and somebody pulled its cord: it flares up once and dies away. */
	bool bRefusing = false;
};
