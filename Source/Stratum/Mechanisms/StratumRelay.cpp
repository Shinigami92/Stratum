#include "Mechanisms/StratumRelay.h"

#include "Components/SceneComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumLightRow.h"

AStratumRelay::AStratumRelay()
{
	PrimaryActorTick.bCanEverTick = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

bool AStratumRelay::ActsOn(const AActor* Receiver) const
{
	return Receiver && Effects.ContainsByPredicate([Receiver](const FStratumControlEffect& Effect) { return Effect.Target.Get() == Receiver; });
}

int32 AStratumRelay::GetSenderBit() const
{
	if (!bSendersKnown)
	{
		bSendersKnown = true;
		for (TActorIterator<AStratumControl> It(GetWorld()); It; ++It)
		{
			if (It->ActsOn(this))
			{
				Senders.Add(*It);
			}
		}
		for (TActorIterator<AStratumRelay> It(GetWorld()); It; ++It)
		{
			if (*It != this && It->ActsOn(this))
			{
				Senders.Add(*It);
			}
		}
		Senders.Sort([](const TWeakObjectPtr<const AActor>& A, const TWeakObjectPtr<const AActor>& B) { return A->GetFName().LexicalLess(B->GetFName()); });
		if (Senders.Num() < Needed)
		{
			UE_LOG(LogStratum, Warning, TEXT("%s needs %d signals, but only %d controls or relays have it as a target"), *GetName(), Needed, Senders.Num());
		}
	}
	const AActor* Sender = GetSender();
	const int32 Index = Sender ? Senders.IndexOfByKey(Sender) : INDEX_NONE;
	return Index >= 0 && Index < 31 ? 1 << Index : 0;
}

bool AStratumRelay::CanApply(EStratumControlAction Action) const
{
	return Action == EStratumControlAction::PowerOn && !IsComplete() && (Signals & GetSenderBit()) == 0;
}

bool AStratumRelay::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	if (const int32 Bit = GetSenderBit())
	{
		Signals |= Bit;
	}
	else
	{
		++Unnamed;
	}

	const int32 Count = GetCount();
	Stratum::Track(this, TEXT("Relay"), FString::Printf(TEXT("%s %d of %d"), *Stratum::GetLabel(this), Count, Needed));
	if (Lamps.IsValidIndex(Count - 1))
	{
		Send(this, Lamps[Count - 1], EStratumControlAction::PowerOn);
	}
	if (IsComplete())
	{
		RunEffects();
	}
	UStratumProgress::RequestSave(this);
	return true;
}

void AStratumRelay::RunEffects()
{
	bDone = true;
	for (const FStratumControlEffect& Effect : Effects)
	{
		if (Effect.Delay <= 0.f)
		{
			Send(this, Effect.Target, Effect.Action);
			continue;
		}
		++PendingEffects;
		FTimerHandle Later;
		GetWorldTimerManager().SetTimer(Later, FTimerDelegate::CreateWeakLambda(this,
			[this, Receiver = TWeakObjectPtr<AActor>(Effect.Target.Get()), Then = Effect.Action]
			{
				Send(this, Receiver.Get(), Then);
				if (--PendingEffects == 0)
				{
					UStratumProgress::RequestSave(this);
				}
			}), Effect.Delay, false);
	}
}

void AStratumRelay::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bDone && PendingEffects == 0;
	Out.Count = Signals;
	Out.Value = static_cast<float>(Unnamed);
}

void AStratumRelay::LoadState(const FStratumActorState& In)
{
	Signals = In.Count;
	Unnamed = FMath::RoundToInt32(In.Value);
	bDone = In.bOn;
	if (!bDone && IsComplete())
	{
		// Saved while its last effects still waited. All controls are used up by then, so without this the way would stay closed.
		FTimerHandle Later;
		GetWorldTimerManager().SetTimer(Later, this, &AStratumRelay::RunEffects, 1.f, false);
	}
}
