#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Interaction/StratumInteractable.h"
#include "StratumLampPickup.generated.h"

class UPointLightComponent;
class UStaticMeshComponent;

/**
 * The lamp somebody left behind. Until it is taken the player has none.
 * On maps without this actor the player carries the lamp from the start.
 */
UCLASS()
class STRATUM_API AStratumLampPickup : public AActor, public IStratumInteractable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumLampPickup();

	UFUNCTION(BlueprintPure, Category = "Lamp")
	bool IsTaken() const { return bTaken; }

	virtual bool CanInteract(const FStratumInteraction& Interaction) const override { return !bTaken; }
	virtual void AddFocus() override;
	virtual void RemoveFocus() override;
	virtual void BeginInteract(const FStratumInteraction& Interaction) override;

	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	/** The glass points along +X. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamp")
	TObjectPtr<UStaticMeshComponent> Mesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamp")
	TObjectPtr<UStaticMeshComponent> Glass;

	/** Still burning, so it can be found in the dark. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Lamp")
	TObjectPtr<UPointLightComponent> Glow;

private:
	void UpdateLook();

	int32 FocusCount = 0;
	bool bTaken = false;
};
