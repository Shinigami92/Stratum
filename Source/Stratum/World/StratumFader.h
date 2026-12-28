#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumFader.generated.h"

class UStaticMeshComponent;

/**
 * Lets one number that a material reads grow slowly after a control gave power, such as how far the lights have spread over the planet.
 * The number is custom primitive data of the first mesh of the target, which can also be a mover. Without a target only UStratumBounce reads it, for the light in a hall.
 */
UCLASS()
class STRATUM_API AStratumFader : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumFader();

	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Fader")
	TObjectPtr<AActor> Target;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fader", meta = (ClampMin = "0"))
	int32 DataIndex = 0;

	/** The number before and after. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fader")
	float From = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fader")
	float To = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fader", meta = (ClampMin = "0.1", Units = "s"))
	float Time = 10.f;

	/** Heard at this actor when it starts. Names as in Stratum::PlaySound, none is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fader")
	FName StartSound;

	/** 0 before, 1 after. */
	float GetPart() const { return Part; }

	virtual void Tick(float DeltaSeconds) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

private:
	UStaticMeshComponent* FindMesh() const;
	void Show() const;

	bool bOn = false;
	float Part = 0.f;
};
