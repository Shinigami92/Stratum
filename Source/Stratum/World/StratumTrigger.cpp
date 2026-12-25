#include "World/StratumTrigger.h"

#include "Components/BoxComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Stratum.h"
#include "TimerManager.h"

AStratumTrigger::AStratumTrigger()
{
	PrimaryActorTick.bCanEverTick = false;

	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	SetRootComponent(Box);
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetGenerateOverlapEvents(false);
	Box->InitBoxExtent(Extent);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumTrigger::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Box->SetBoxExtent(Extent, false);
}

void AStratumTrigger::BeginPlay()
{
	Super::BeginPlay();
	// Not all of them in the same frame: there can be a hundred
	GetWorldTimerManager().SetTimer(CheckTimer, this, &AStratumTrigger::Check, 0.12f, true, FMath::FRandRange(0.f, 0.12f));
}

bool AStratumTrigger::IsAwake() const
{
	for (const AStratumControl* Control : After)
	{
		if (Control && !Control->IsUsed())
		{
			return false;
		}
	}
	return true;
}

bool AStratumTrigger::SeesTarget() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!LookAt || !PC || GetWorld()->GetTimeSeconds() - CameAt >= LookPatience)
	{
		return true;
	}
	FVector Eyes;
	FRotator Rotation;
	PC->GetPlayerViewPoint(Eyes, Rotation);
	const FVector Way = (LookAt->GetActorLocation() - Eyes).GetSafeNormal();
	return FVector::DotProduct(Way, Rotation.Vector()) >= FMath::Cos(FMath::DegreesToRadians(LookAngle));
}

void AStratumTrigger::Check()
{
	const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn || !Progress || !Progress->IsReady())
	{
		return;
	}

	const FVector Local = GetActorTransform().InverseTransformPositionNoScale(Pawn->GetActorLocation()).GetAbs();
	const bool bIn = Local.X < Extent.X && Local.Y < Extent.Y && Local.Z < Extent.Z;
	if (!bIn)
	{
		CameAt = 0.0;
		if (bInside)
		{
			bInside = false;
			Run(LeaveEffects);
			if (bDone)
			{
				GetWorldTimerManager().ClearTimer(CheckTimer);
			}
		}
		return;
	}
	if (bInside || (bOnce && bDone) || !IsAwake())
	{
		return;
	}
	if (CameAt <= 0.0)
	{
		CameAt = GetWorld()->GetTimeSeconds();
	}
	if (!SeesTarget())
	{
		return;
	}

	bInside = true;
	bDone = bOnce;
	Stratum::Track(this, TEXT("Trigger"), Stratum::GetLabel(this));
	Run(Effects);
	if (bOnce)
	{
		if (LeaveEffects.IsEmpty())
		{
			GetWorldTimerManager().ClearTimer(CheckTimer);
		}
		UStratumProgress::RequestSave(this);
	}
}

void AStratumTrigger::Run(const TArray<FStratumControlEffect>& What)
{
	for (const FStratumControlEffect& Effect : What)
	{
		if (!Cast<IStratumSwitchable>(Effect.Target.Get()))
		{
			UE_LOG(LogStratum, Warning, TEXT("%s has an effect on %s, which can't be switched"), *GetName(), *GetNameSafe(Effect.Target));
			continue;
		}
		if (Effect.Delay <= 0.f)
		{
			Cast<IStratumSwitchable>(Effect.Target.Get())->ApplyAction(Effect.Action);
			continue;
		}
		++PendingEffects;
		FTimerHandle Later;
		GetWorldTimerManager().SetTimer(Later, FTimerDelegate::CreateWeakLambda(this, [this, Target = TWeakObjectPtr<AActor>(Effect.Target.Get()), Action = Effect.Action]
		{
			if (IStratumSwitchable* Switchable = Cast<IStratumSwitchable>(Target.Get()))
			{
				Switchable->ApplyAction(Action);
			}
			if (--PendingEffects == 0 && bOnce)
			{
				UStratumProgress::RequestSave(this);
			}
		}), Effect.Delay, false);
	}
}

void AStratumTrigger::SaveState(FStratumActorState& Out) const
{
	// As in AStratumControl: whoever quits before the last effect ran gets the rest after loading.
	// With LeaveEffects nobody knows whose effects wait, so it starts again.
	Out.bOn = bDone && (PendingEffects == 0 || LeaveEffects.IsEmpty());
	Out.Count = Out.bOn ? PendingEffects : 0;
}

void AStratumTrigger::LoadState(const FStratumActorState& In)
{
	bDone = In.bOn;
	bInside = false;
	CameAt = 0.0;
	if (bDone && In.Count > 0)
	{
		Run(FStratumControlEffect::GetWaiting(Effects, In.Count));
	}
}
