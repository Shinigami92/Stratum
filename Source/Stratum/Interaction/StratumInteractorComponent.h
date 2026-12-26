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

	/** 1 for a right hand, -1 for a left one. 0 is no hand, then things are carried in front of the eyes. */
	float HandSide = 0.f;

	/** Where the closed fist is, seen from here. X is where the fingers would point, Z the side of the thumb. */
	FQuat FistTurn = FQuat::Identity;

	/** Without a hand: how far ahead of the eyes and how far below the view something is carried. */
	UPROPERTY(EditAnywhere, Category = "Interaction", meta = (Units = "cm"))
	float CarryDistance = 65.f;

	UPROPERTY(EditAnywhere, Category = "Interaction", meta = (Units = "cm"))
	float CarryBelow = 12.f;

	/** How much faster than the hand something flies that is thrown. */
	UPROPERTY(EditAnywhere, Category = "Interaction")
	float ThrowScale = 1.f;

	/** The fist in the world. */
	FTransform GetFist() const { return FTransform(GetComponentQuat() * FistTurn, GetComponentLocation()); }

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
	/** Something loose around a point. It is small and lies on something, so pointing at it often hits what it lies on. */
	AActor* FindLoose(const FVector& Location, float Around);
	void SetFocused(AActor* NewFocus);

	TWeakObjectPtr<AActor> Focused;
	TWeakObjectPtr<AActor> Held;
	bool bFocusNear = false;
};
