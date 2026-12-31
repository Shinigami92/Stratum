#include "Player/StratumUseHintComponent.h"

#include "Components/StaticMeshComponent.h"
#include "Core/StratumUserSettings.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Interaction/StratumOutlineComponent.h"
#include "Player/StratumCharacterBase.h"
#include "UI/SStratumUseHint.h"
#include "UI/StratumKeyBindings.h"
#include "UI/StratumMenu.h"

#define LOCTEXT_NAMESPACE "StratumHint"

UStratumUseHintComponent::UStratumUseHintComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UStratumUseHintComponent::Follow(UStratumInteractorComponent& InInteractor)
{
	Interactor = &InInteractor;
	AddTickPrerequisiteComponent(Interactor);
}

void UStratumUseHintComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	Mark({});
	if (UGameViewportClient* Viewport = Hint.IsValid() ? GetWorld()->GetGameViewport() : nullptr)
	{
		Viewport->RemoveViewportWidgetContent(Hint.ToSharedRef());
	}
	Hint.Reset();
	Super::EndPlay(EndPlayReason);
}

FStratumUse UStratumUseHintComponent::FindUse() const
{
	const AStratumCharacterBase* Player = Cast<AStratumCharacterBase>(GetOwner());
	const UStratumMenu* Menu = GetWorld()->GetSubsystem<UStratumMenu>();
	const bool bFree = Player && !Player->IsHidden() && !Player->IsRecovering() && !(Menu && Menu->IsOpen());
	if (!bFree || !Interactor || !UStratumUserSettings::Get()->bShowHints || Interactor->GetHeldActor() || !Interactor->IsFocusNear())
	{
		return FStratumUse();
	}
	const IStratumInteractable* Thing = Cast<IStratumInteractable>(Interactor->GetFocusedActor());
	return Thing ? Thing->GetUse() : FStratumUse();
}

void UStratumUseHintComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	const FStratumUse Use = FindUse();
	Mark(Use.Parts);

	AActor* Focus = Interactor ? Interactor->GetFocusedActor() : nullptr;
	AActor* Held = Interactor ? Interactor->GetHeldActor() : nullptr;
	if (Held)
	{
		Known = Held;
	}
	else if (Focus != Known.Get())
	{
		Known.Reset();
	}
	LookedFor = Focus && Focus == LookedAt.Get() ? LookedFor + DeltaTime : 0.f;
	LookedAt = Focus;

	// Somebody who only looks past it reads nothing. A wheel says it again, because it needs the key all the time.
	constexpr float Glance = 0.12f;
	const bool bTell = Use.Kind != EStratumUse::None && LookedFor >= Glance && (Use.Kind == EStratumUse::Turn || !Known.IsValid());
	const bool bClimb = !bTell && bLadderAhead && !bKnowsLadders && UStratumUserSettings::Get()->bShowHints && !Held;
	UpdateHint(bTell ? Use.Kind : EStratumUse::None, bClimb, DeltaTime);
	bLadderAhead = false;
}

void UStratumUseHintComponent::Mark(TArrayView<UStaticMeshComponent* const> Parts)
{
	for (const TWeakObjectPtr<UStaticMeshComponent>& Part : Marked)
	{
		if (Part.IsValid() && !Parts.Contains(Part.Get()))
		{
			UStratumOutlineComponent::Show(*Part, false);
		}
	}
	for (UStaticMeshComponent* Part : Parts)
	{
		if (!Marked.Contains(Part))
		{
			UStratumOutlineComponent::Show(*Part, true);
		}
	}
	Marked.Reset();
	for (UStaticMeshComponent* Part : Parts)
	{
		Marked.Add(Part);
	}
}

void UStratumUseHintComponent::UpdateHint(EStratumUse Kind, bool bClimb, float DeltaTime)
{
	const bool bWanted = Kind != EStratumUse::None || bClimb;
	if (!Hint.IsValid())
	{
		UGameViewportClient* Viewport = bWanted ? GetWorld()->GetGameViewport() : nullptr;
		if (!Viewport)
		{
			return;
		}
		SAssignNew(Hint, SStratumUseHint);
		Viewport->AddViewportWidgetContent(Hint.ToSharedRef(), 40);
	}
	if (bWanted)
	{
		Hint->Say(GetKeyText(bClimb), GetText(Kind, bClimb));
	}
	Hint->Refresh(DeltaTime, bWanted);
}

FText UStratumUseHintComponent::GetKeyText(bool bClimb) const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	const APlayerController* PC = Pawn ? Pawn->GetController<APlayerController>() : nullptr;
	const UStratumMenu* Menu = GetWorld()->GetSubsystem<UStratumMenu>();
	const bool bGamepad = Menu && Menu->IsOnGamepad();
	if (bClimb && bGamepad)
	{
		return LOCTEXT("LeftStick", "Left stick");
	}
	if (!Keys.IsValid() && PC)
	{
		const_cast<UStratumUseHintComponent*>(this)->Keys = MakeShared<FStratumKeyBindings>(*PC);
	}
	FKey Key = Keys.IsValid() ? Keys->GetKey(bClimb ? TEXT("Walk_Forward") : bGamepad ? TEXT("Use_Pad") : TEXT("Use")) : EKeys::Invalid;
	if (!Key.IsValid() && !bClimb && !bGamepad && Keys.IsValid())
	{
		Key = Keys->GetKey(TEXT("Use_Second"));
	}
	return FStratumKeyBindings::GetKeyText(Key);
}

FText UStratumUseHintComponent::GetText(EStratumUse Kind, bool bClimb)
{
	switch (Kind)
	{
	case EStratumUse::Press: return LOCTEXT("Press", "Press");
	case EStratumUse::Pull: return LOCTEXT("Pull", "Pull");
	case EStratumUse::PushBack: return LOCTEXT("PushBack", "Push back");
	case EStratumUse::Turn: return LOCTEXT("Turn", "Hold to turn");
	case EStratumUse::Take: return LOCTEXT("Take", "Take");
	case EStratumUse::Carry: return LOCTEXT("Carry", "Hold to carry");
	default: return bClimb ? LOCTEXT("Climb", "Climb") : FText::GetEmpty();
	}
}

#undef LOCTEXT_NAMESPACE
