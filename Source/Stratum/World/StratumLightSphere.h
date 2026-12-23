#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Interaction/StratumInteractable.h"
#include "StratumLightSphere.generated.h"

class AStratumLightRow;
class UAudioComponent;
class UPointLightComponent;
class UStaticMeshComponent;

/**
 * A checkpoint: a sphere set into the structure that wakes up when the player comes close.
 * It lights its surroundings, saves the game, and falls lead back to it.
 */
UCLASS()
class STRATUM_API AStratumLightSphere : public AActor, public IStratumInteractable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumLightSphere();

	/** Candelas when awake. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sphere")
	float Intensity = 40.f;

	/** The player wakes it by coming this close to the sphere. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sphere", meta = (Units = "cm"))
	float TouchDistance = 150.f;

	/** Where the player's feet are after a fall, relative to the actor. X points towards the player. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sphere", meta = (MakeEditWidget))
	FVector RespawnOffset = FVector(150.f, 0.f, 0.f);

	/** View direction after a fall, relative to the actor. 0 looks away from the sphere, 180 at it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sphere", meta = (Units = "deg"))
	float RespawnYaw = 0.f;

	/** Switched on when the sphere wakes up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sphere")
	TArray<TObjectPtr<AStratumLightRow>> Lights;

	/** Feet position and view direction in the world. */
	FTransform GetRespawnFeet() const;

	UFUNCTION(BlueprintPure, Category = "Sphere")
	bool IsAwake() const { return bAwake; }

	/** Wakes the sphere, or makes it the current one again. */
	UFUNCTION(BlueprintCallable, Category = "Sphere")
	void Touch();

	virtual void Tick(float DeltaSeconds) override;

	virtual void AddFocus() override;
	virtual void RemoveFocus() override;
	virtual void BeginInteract(const FStratumInteraction& Interaction) override;

	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	/** Materials read the glow (0 to 1) from custom primitive data at this index, like the highlight of controls. */
	static constexpr int32 GlowDataIndex = 0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sphere")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sphere")
	TObjectPtr<UStaticMeshComponent> Sphere;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sphere")
	TObjectPtr<UPointLightComponent> Light;

private:
	void CheckPlayer();
	void StartHum();
	void UpdateGlow();

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Hum;

	int32 FocusCount = 0;
	/** 0 asleep, 1 awake. */
	float Glow = 0.f;
	/** Runs from 1 to 0 after a touch. */
	float Pulse = 0.f;
	bool bAwake = false;
	bool bPlayerNear = false;
	FTimerHandle CheckTimer;
};
