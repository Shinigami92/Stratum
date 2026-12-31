#include "Mechanisms/StratumControl.h"

#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Mechanisms/StratumMover.h"
#include "Player/StratumCharacterBase.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumSound.h"

TArray<FStratumControlEffect> FStratumControlEffect::GetWaiting(const TArray<FStratumControlEffect>& All, int32 Waiting)
{
	TArray<FStratumControlEffect> Late = All.FilterByPredicate([](const FStratumControlEffect& Effect) { return Effect.Delay > 0.f; });
	Late.StableSort([](const FStratumControlEffect& A, const FStratumControlEffect& B) { return A.Delay < B.Delay; });
	Late.RemoveAt(0, FMath::Clamp(Late.Num() - Waiting, 0, Late.Num()));

	// Not all at the same time: two of them may act on the same thing, and then the last one counts.
	constexpr float First = 1.f;
	constexpr float Between = 0.002f;
	for (int32 i = 0; i < Late.Num(); ++i)
	{
		Late[i].Delay = First + Between * i;
	}
	return Late;
}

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

void AStratumControl::BeginPlay()
{
	Super::BeginPlay();

	// The mesh may carry other values in its defaults, from materials that use them for something else.
	SetHighlight(0.f);
	SetLamp(0.f);

	// Receivers don't tell when their power changes, so the lamp asks. Not before all of them are ready, and not all lamps in the same frame.
	constexpr float Interval = 0.25f;
	GetWorldTimerManager().SetTimer(LampTimer, this, &AStratumControl::UpdateLamp, Interval, true, FMath::FRandRange(0.1f, 0.1f + Interval));
}

bool AStratumControl::CanInteract(const FStratumInteraction& Interaction) const
{
	return !IsSpent() && !IsBusy();
}

FStratumUse AStratumControl::GetUse() const
{
	FStratumUse Use;
	if (!IsSpent() && !IsBusy() && HasPower())
	{
		Use.Kind = EStratumUse::Press;
		Use.Parts.Add(Mesh);
	}
	return Use;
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
	if (IsSpent())
	{
		// The second hand came too late.
		return false;
	}
	if (!IsAwake())
	{
		Answer(false);
		return false;
	}
	if (!Target && Effects.IsEmpty())
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has no target"), *GetName());
	}

	bool bWorked = Target && RunEffect(Target, Action);
	bWorked |= RunEffects(Effects);
	Answer(bWorked);
	return bWorked;
}

bool AStratumControl::RunEffects(const TArray<FStratumControlEffect>& What)
{
	bool bWorked = false;
	for (const FStratumControlEffect& Effect : What)
	{
		if (Effect.Delay <= 0.f)
		{
			bWorked |= RunEffect(Effect.Target, Effect.Action);
			continue;
		}

		// What happens later can't be known yet, so what is possible now decides.
		bWorked |= IStratumSwitchable::CanSend(this, Effect.Target, Effect.Action);
		++PendingEffects;
		FTimerHandle Later;
		GetWorldTimerManager().SetTimer(Later, FTimerDelegate::CreateWeakLambda(this,
			[this, Receiver = TWeakObjectPtr<AActor>(Effect.Target.Get()), Then = Effect.Action, Before = Dropped]
			{
				if (Before != Dropped)
				{
					return;
				}
				RunEffect(Receiver.Get(), Then);
				--PendingEffects;
				UpdateHighlight();
				if (PendingEffects == 0 && KeepsState())
				{
					UStratumProgress::RequestSave(this);
				}
			}), Effect.Delay, false);
	}
	return bWorked;
}

void AStratumControl::DropCalledOff()
{
	const auto IsOff = [](const FStratumControlEffect& Effect)
	{
		const IStratumSwitchable* Receiver = Cast<IStratumSwitchable>(Effect.Target.Get());
		return Receiver && Receiver->WasCalledOff();
	};
	// Only what can be used again. Anything else would stay used without having done all of it.
	if (IsBusy() && GetLastEffects().ContainsByPredicate(IsOff))
	{
		++Dropped;
		PendingEffects = 0;
		UpdateHighlight();
	}
}

void AStratumControl::Answer(bool bWorked)
{
	const FVector Location = Mesh->GetComponentLocation();
	if (bWorked)
	{
		bUsed = true;
		if (!WorkedSound.IsNone())
		{
			Stratum::PlaySound(this, *WorkedSound.ToString(), Location, 1.f, 1.f, 1500.f);
		}
		Stratum::Track(this, TEXT("Control"), Stratum::GetLabel(this));
		UpdateLamp();
		if (KeepsState())
		{
			UStratumProgress::RequestSave(this);
		}
	}
	else
	{
		if (!DeniedSound.IsNone())
		{
			Stratum::PlaySound(this, *DeniedSound.ToString(), Location, 1.f, 1.f, 1500.f);
		}
		Stratum::Track(this, TEXT("ControlDenied"), Stratum::GetLabel(this));
		Flicker();
	}
}

bool AStratumControl::RunEffect(AActor* Receiver, EStratumControlAction What)
{
	if (!Cast<IStratumSwitchable>(Receiver))
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has an effect on %s, which can't be switched"), *GetName(), *GetNameSafe(Receiver));
		return false;
	}
	return IStratumSwitchable::Send(this, Receiver, What);
}

bool AStratumControl::HasPower() const
{
	return IsAwake() && (IStratumSwitchable::CanSend(this, Target, Action) || CanRun(Effects));
}

bool AStratumControl::IsAwake() const
{
	return !After.ContainsByPredicate([](const AStratumControl* Control) { return Control && !Control->IsUsed(); });
}

bool AStratumControl::CanRun(const TArray<FStratumControlEffect>& What) const
{
	return What.ContainsByPredicate([this](const FStratumControlEffect& Effect) { return IStratumSwitchable::CanSend(this, Effect.Target, Effect.Action); });
}

bool AStratumControl::Includes(const TArray<FStratumControlEffect>& What, const AActor* Receiver)
{
	return What.ContainsByPredicate([Receiver](const FStratumControlEffect& Effect) { return Effect.Target.Get() == Receiver; });
}

bool AStratumControl::ActsOn(const AActor* Receiver) const
{
	return Receiver && (Target.Get() == Receiver || Includes(Effects, Receiver));
}

bool AStratumControl::IsHandAt(const FStratumInteraction& Interaction, const UPrimitiveComponent& Part, float Grasp)
{
	constexpr float EyeRadius = 15.f;
	if (!Interaction.Source)
	{
		return false;
	}

	const FVector Location = Interaction.Source->GetComponentLocation();
	if (Part.Bounds.GetBox().ComputeSquaredDistanceToPoint(Location) > FMath::Square(Grasp))
	{
		return false;
	}

	// Somebody may stand right in front of it and look at it. Whatever sits at the eyes can't pull.
	const APlayerController* PC = Interaction.Pawn ? Interaction.Pawn->GetController<APlayerController>() : nullptr;
	if (PC)
	{
		FVector Eyes;
		FRotator Rotation;
		PC->GetPlayerViewPoint(Eyes, Rotation);
		return FVector::DistSquared(Eyes, Location) > FMath::Square(EyeRadius);
	}
	return true;
}

void AStratumControl::Feel(const APawn* Pawn, const USceneComponent* Source, float Strength, float Seconds)
{
	// It only plays something for the player, so nothing about the pawn changes.
	if (AStratumCharacterBase* Player = Cast<AStratumCharacterBase>(const_cast<APawn*>(Pawn)))
	{
		Player->Feel(Source, Strength, Seconds);
	}
}

void AStratumControl::UpdateHighlight()
{
	// The short flicker of a dead control ends by itself.
	if (GetWorldTimerManager().IsTimerActive(FlickerTimer))
	{
		return;
	}
	const bool bAlive = (PressCount > 0 || FocusCount > 0) && !IsSpent() && !IsBusy() && HasPower();
	SetHighlight(!bAlive ? 0.f : PressCount > 0 ? 1.f : 0.4f);
}

void AStratumControl::SetHighlight(float Value)
{
	Mesh->SetCustomPrimitiveDataFloat(HighlightDataIndex, Value);
}

void AStratumControl::UpdateLamp()
{
	DropCalledOff();
	const bool bOn = !IsSpent() && !IsBusy() && HasPower();
	if (bOn && IsUnderWay())
	{
		// Half a second dim, half a second bright. Dim first, so that the press itself is answered.
		constexpr int32 HalfPeriod = 2;
		constexpr float Dim = 0.12f;
		bLampOn = true;
		SetLamp((BlinkStep / HalfPeriod) % 2 ? 1.f : Dim);
		++BlinkStep;
	}
	else if (bOn != bLampOn || BlinkStep > 0)
	{
		bLampOn = bOn;
		BlinkStep = 0;
		SetLamp(bOn ? 1.f : 0.f);
	}
}

bool AStratumControl::IsUnderWay() const
{
	const AActor* Carrier = GetAttachParentActor();
	const auto Moves = [Carrier](const AActor* Receiver)
	{
		const AStratumMover* Mover = Cast<AStratumMover>(Receiver);
		return Mover && Mover != Carrier && !Mover->IsCycling() && !Mover->IsDriven() && Mover->IsMoving();
	};
	return Moves(Target) || Effects.ContainsByPredicate([&Moves](const FStratumControlEffect& Effect) { return Moves(Effect.Target); });
}

void AStratumControl::SetLamp(float Value)
{
	Mesh->SetCustomPrimitiveDataFloat(LampDataIndex, Value);
}

void AStratumControl::StepDyingLamp()
{
	constexpr float Values[] = { 0.8f, 0.1f, 0.6f, 0.f, 0.f, 0.45f, 0.3f, 0.2f, 0.12f, 0.06f };
	if (bLampOn || DyingLampStep >= static_cast<int32>(UE_ARRAY_COUNT(Values)))
	{
		GetWorldTimerManager().ClearTimer(DyingLampTimer);
		SetLamp(bLampOn ? 1.f : 0.f);
		return;
	}
	SetLamp(Values[DyingLampStep++]);
}

void AStratumControl::Flicker()
{
	if (!HasPower())
	{
		constexpr float Interval = 0.09f;
		DyingLampStep = 0;
		GetWorldTimerManager().SetTimer(DyingLampTimer, this, &AStratumControl::StepDyingLamp, Interval, true, 0.f);
	}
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
	// Whoever quits before the last effect ran gets the rest of them after loading.
	Out.bOn = bUsed;
	Out.Count = PendingEffects;
}

void AStratumControl::LoadState(const FStratumActorState& In)
{
	bUsed = In.bOn;
	if (In.Count > 0)
	{
		// They count as waiting again, so the next save is right too.
		RunEffects(FStratumControlEffect::GetWaiting(GetLastEffects(), In.Count));
	}
	UpdateHighlight();
}
