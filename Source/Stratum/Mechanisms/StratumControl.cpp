#include "Mechanisms/StratumControl.h"

#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Mechanisms/StratumMover.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumSound.h"

AStratumControl::AStratumControl()
{
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	SetRootComponent(Mesh);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

bool AStratumControl::CanInteract(const FStratumInteraction& Interaction) const
{
	return !(bOnce && bUsed);
}

void AStratumControl::AddFocus()
{
	++FocusCount;
	UpdateHighlight();
}

void AStratumControl::RemoveFocus()
{
	--FocusCount;
	UpdateHighlight();
}

void AStratumControl::BeginInteract(const FStratumInteraction& Interaction)
{
	++PressCount;
	Trigger();
	UpdateHighlight();
}

void AStratumControl::EndInteract(const FStratumInteraction& Interaction)
{
	--PressCount;
	UpdateHighlight();
}

bool AStratumControl::Trigger()
{
	if (bOnce && bUsed)
	{
		// The second hand came too late.
		return false;
	}
	if (!Target && Effects.IsEmpty())
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has no target"), *GetName());
	}

	bool bWorked = Target && RunEffect(Target, Action);
	for (const FStratumControlEffect& Effect : Effects)
	{
		if (Effect.Delay <= 0.f)
		{
			bWorked |= RunEffect(Effect.Target, Effect.Action);
			continue;
		}

		// What happens later can't be known yet, so what is possible now decides.
		const IStratumSwitchable* Switchable = Cast<IStratumSwitchable>(Effect.Target.Get());
		bWorked |= Switchable && Switchable->CanApply(Effect.Action);
		++PendingEffects;
		FTimerHandle Later;
		GetWorldTimerManager().SetTimer(Later, FTimerDelegate::CreateWeakLambda(this,
			[this, Receiver = TWeakObjectPtr<AActor>(Effect.Target.Get()), What = Effect.Action]
			{
				RunEffect(Receiver.Get(), What);
				UpdateHighlight();
				if (--PendingEffects == 0 && bOnce)
				{
					UStratumProgress::RequestSave(this);
				}
			}), Effect.Delay, false);
	}

	const FVector Location = Mesh->GetComponentLocation();
	if (bWorked)
	{
		bUsed = true;
		if (!WorkedSound.IsNone())
		{
			Stratum::PlaySound(this, *WorkedSound.ToString(), Location, 1.f, 1.f, 1500.f);
		}
		Stratum::Track(this, TEXT("Control"), Stratum::GetLabel(this));
		if (bOnce)
		{
			UStratumProgress::RequestSave(this);
		}
	}
	else
	{
		Stratum::PlaySound(this, TEXT("Button_Denied"), Location, 1.f, 1.f, 1500.f);
		Stratum::Track(this, TEXT("ControlDenied"), Stratum::GetLabel(this));
		Flicker();
	}
	return bWorked;
}

bool AStratumControl::RunEffect(AActor* Receiver, EStratumControlAction What)
{
	IStratumSwitchable* Switchable = Cast<IStratumSwitchable>(Receiver);
	if (!Switchable)
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has an effect on %s, which can't be switched"), *GetName(), *GetNameSafe(Receiver));
		return false;
	}
	return Switchable->ApplyAction(What);
}

bool AStratumControl::HasPower() const
{
	if (Target && Target->CanApply(Action))
	{
		return true;
	}
	for (const FStratumControlEffect& Effect : Effects)
	{
		const IStratumSwitchable* Switchable = Cast<IStratumSwitchable>(Effect.Target.Get());
		if (Switchable && Switchable->CanApply(Effect.Action))
		{
			return true;
		}
	}
	return false;
}

void AStratumControl::UpdateHighlight()
{
	// The short flicker of a dead control ends by itself.
	if (GetWorldTimerManager().IsTimerActive(FlickerTimer))
	{
		return;
	}
	if (bOnce && bUsed)
	{
		SetHighlight(1.f);
		return;
	}
	const bool bAlive = (PressCount > 0 || FocusCount > 0) && HasPower();
	SetHighlight(!bAlive ? 0.f : PressCount > 0 ? 1.f : 0.4f);
}

void AStratumControl::SetHighlight(float Value)
{
	Mesh->SetCustomPrimitiveDataFloat(HighlightDataIndex, Value);
}

void AStratumControl::Flicker()
{
	SetHighlight(0.2f);
	GetWorldTimerManager().SetTimer(FlickerTimer, FTimerDelegate::CreateWeakLambda(this, [this]
	{
		// The timer still counts as active in here. Not ClearTimer: that deletes this lambda while it runs, which crashed the packaged game.
		FlickerTimer.Invalidate();
		UpdateHighlight();
	}), 0.08f, false);
}

void AStratumControl::SaveState(FStratumActorState& Out) const
{
	// Until the last effect ran the control counts as unused. Otherwise quitting too early would lose the rest for good.
	Out.bOn = bUsed && PendingEffects == 0;
}

void AStratumControl::LoadState(const FStratumActorState& In)
{
	bUsed = In.bOn;
	UpdateHighlight();
}
