#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Interaction/StratumInteractable.h"
#include "StratumLampPickup.generated.h"

class UPointLightComponent;
class UStaticMeshComponent;

/**
 * The lamp somebody left behind. Until one is taken the player has none.
 * On maps without this actor the player carries the lamp from the start.
 */
UCLASS()
class STRATUM_API AStratumLampPickup : public AActor, public IStratumInteractable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumLampPickup();

	/** For whoever missed the first one. Only there as long as the player has no lamp. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lamp")
	bool bSpare = false;

	UFUNCTION(BlueprintPure, Category = "Lamp")
	bool IsTaken() const { return bTaken; }

	/** True if the player has a lamp: one was taken, or there is none to find in this world. */
	static bool HasPlayerLamp(const UWorld* World);

	const UStaticMeshComponent* GetMesh() const { return Mesh; }
	const UStaticMeshComponent* GetGlass() const { return Glass; }

	virtual bool CanInteract(const FStratumInteraction& Interaction) const override { return IsThere(); }
	virtual bool CanTakeFromAfar() const override { return true; }
	virtual bool IsForWholeHand() const override { return true; }
	virtual FStratumUse GetUse() const override;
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
	/** Not taken, and not a spare one nobody needs. */
	bool IsThere() const;
	void UpdateLook();
	/** After one was taken, the spare ones go. */
	void UpdateAll() const;

	int32 FocusCount = 0;
	bool bTaken = false;
};
