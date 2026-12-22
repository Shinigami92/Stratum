#include "Interaction/StratumInteractorComponent.h"

#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Interaction/StratumInteractable.h"

UStratumInteractorComponent::UStratumInteractorComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UStratumInteractorComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	// Keep the focus on whatever is being held, even if the player looks away.
	if (!Held.IsValid())
	{
		SetFocused(FindInteractable());
	}
}

void UStratumInteractorComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	EndInteract();
	SetFocused(nullptr);
	Super::EndPlay(EndPlayReason);
}

bool UStratumInteractorComponent::BeginInteract()
{
	AActor* Target = Focused.Get();
	if (Held.IsValid() || !Target)
	{
		return false;
	}
	Held = Target;
	CastChecked<IStratumInteractable>(Target)->BeginInteract(MakeInteraction());
	return true;
}

void UStratumInteractorComponent::EndInteract()
{
	if (AActor* Target = Held.Get())
	{
		CastChecked<IStratumInteractable>(Target)->EndInteract(MakeInteraction());
	}
	Held.Reset();
}

FStratumInteraction UStratumInteractorComponent::MakeInteraction()
{
	return FStratumInteraction{ Cast<APawn>(GetOwner()), this };
}

AActor* UStratumInteractorComponent::FindInteractable()
{
	const FVector Start = GetComponentLocation();
	const FVector End = Start + GetForwardVector() * Reach;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumInteract), false, GetOwner());

	FHitResult Hit;
	if (!GetWorld()->SweepSingleByChannel(Hit, Start, End, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(Radius), Params))
	{
		return nullptr;
	}

	AActor* Actor = Hit.GetActor();
	const IStratumInteractable* Interactable = Cast<IStratumInteractable>(Actor);
	return Interactable && Interactable->CanInteract(MakeInteraction()) ? Actor : nullptr;
}

void UStratumInteractorComponent::SetFocused(AActor* NewFocus)
{
	AActor* OldFocus = Focused.Get();
	if (OldFocus == NewFocus)
	{
		return;
	}
	if (OldFocus)
	{
		CastChecked<IStratumInteractable>(OldFocus)->RemoveFocus();
	}
	Focused = NewFocus;
	if (NewFocus)
	{
		CastChecked<IStratumInteractable>(NewFocus)->AddFocus();
		OnFocusGained.Broadcast();
	}
}
