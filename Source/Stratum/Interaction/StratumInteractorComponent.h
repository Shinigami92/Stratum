#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "StratumInteractorComponent.generated.h"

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

	/** Returns true if something was operated. */
	bool BeginInteract();
	void EndInteract();

	UFUNCTION(BlueprintPure, Category = "Interaction")
	AActor* GetFocusedActor() const { return Focused.Get(); }

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	FStratumInteraction MakeInteraction();
	AActor* FindInteractable();
	void SetFocused(AActor* NewFocus);

	TWeakObjectPtr<AActor> Focused;
	TWeakObjectPtr<AActor> Held;
};
