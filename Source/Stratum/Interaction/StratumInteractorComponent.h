#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "StratumInteractorComponent.generated.h"

struct FStratumGrip;
struct FStratumInteraction;

/** Finds the interactable in front of it and operates it. Sits on the camera on flat and on each hand in VR. */
UCLASS(ClassGroup = Stratum, meta = (BlueprintSpawnableComponent))
class STRATUM_API UStratumInteractorComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	UStratumInteractorComponent();

	DECLARE_MULTICAST_DELEGATE(FOnFocusGained);
	FOnFocusGained OnFocusGained;

	UPROPERTY(EditAnywhere, Category = "Interaction", meta = (Units = "cm"))
	float Reach = 250.f;

	UPROPERTY(EditAnywhere, Category = "Interaction", meta = (Units = "cm"))
	float Radius = 5.f;

	/** Things to take can be reached from this far, see IStratumInteractable::CanTakeFromAfar. No effect below Reach. */
	UPROPERTY(EditAnywhere, Category = "Interaction", meta = (Units = "cm"))
	float FarReach = 0.f;

	/** Returns true if something was operated. */
	bool BeginInteract();
	void EndInteract();

	UFUNCTION(BlueprintPure, Category = "Interaction")
	AActor* GetFocusedActor() const { return Focused.Get(); }

	/** False if it is only pointed at from further away than Reach. */
	bool IsFocusNear() const { return Focused.IsValid() && bFocusNear; }

	/** What is being used, from the press until the button is released. */
	UFUNCTION(BlueprintPure, Category = "Interaction")
	AActor* GetHeldActor() const { return Held.Get(); }

	/** Where to hold on to it, see IStratumInteractable::GetGrip. */
	bool GetGrip(FStratumGrip& Grip);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	FStratumInteraction MakeInteraction();
	AActor* FindInteractable();
	/** The first thing within Distance, if the player can operate it. */
	AActor* FindWithin(float Distance);
	void SetFocused(AActor* NewFocus);

	TWeakObjectPtr<AActor> Focused;
	TWeakObjectPtr<AActor> Held;
	bool bFocusNear = false;
};
