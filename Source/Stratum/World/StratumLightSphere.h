#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Interaction/StratumInteractable.h"
#include "StratumLightSphere.generated.h"

class AStratumControl;
class AStratumLightRow;
class UAudioComponent;
class UPointLightComponent;
class UStaticMeshComponent;

/** Where the player looks after coming back, once a control was used and the way goes on somewhere else. */
USTRUCT(BlueprintType)
struct FStratumLaterView
{
	GENERATED_BODY()

	/** Counts as soon as this was used. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "View")
	TObjectPtr<AStratumControl> After;

	/** Instead of the yaw of whoever has this view, and measured the same way. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "View", meta = (Units = "deg"))
	float Yaw = 0.f;

	/** The player also stands somewhere else. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "View")
	bool bUseOffset = false;

	/** Instead of the place of whoever has this view, and measured the same way. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "View", meta = (EditCondition = "bUseOffset", Units = "cm"))
	FVector Offset = FVector::ZeroVector;

	/** The last one whose control was used. Null if there is none. */
	static const FStratumLaterView* Find(const TArray<FStratumLaterView>& Views);
};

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

	/** Other views and places for later, relative to the actor like RespawnYaw and RespawnOffset. The last one whose control was used wins. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sphere")
	TArray<FStratumLaterView> LaterViews;

	/** Switched on when the sphere wakes up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sphere")
	TArray<TObjectPtr<AStratumLightRow>> Lights;

	/**
	 * Labels of everything the player has used and woken before getting here, controls and spheres in the order of use. Something used twice is in here twice.
	 * Only for tests that begin here, see -StratumStart. If empty, everything in the map gets power then.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sphere")
	TArray<FName> Before;

	/** Names of the lamps along the way (AStratumTrail) that came on before the player got here. The map script finds them. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sphere")
	TArray<FName> TrailBefore;

	/** Feet position and view direction in the world. */
	FTransform GetRespawnFeet() const;

	UFUNCTION(BlueprintPure, Category = "Sphere")
	bool IsAwake() const { return bAwake; }

	/** Wakes the sphere, or makes it the current one again. */
	UFUNCTION(BlueprintCallable, Category = "Sphere")
	void Touch();

	/** Lights up and sounds for a moment, because somebody was brought back here. */
	void Greet();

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
