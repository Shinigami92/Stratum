#include "World/StratumLightRow.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Core/StratumGraphics.h"
#include "Core/StratumProgress.h"
#include "Core/StratumRayTracing.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumLoadArea.h"
#include "World/StratumSound.h"

namespace
{
	/** Seconds between two looks at where the player looks. */
	constexpr float LookInterval = 0.1f;
}

AStratumLightRow::AStratumLightRow()
{
	PrimaryActorTick.bCanEverTick = false;

	LampInstances = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("LampInstances"));
	SetRootComponent(LampInstances);
	LampInstances->SetMobility(EComponentMobility::Movable);
	LampInstances->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	LampInstances->SetCastShadow(false);
	LampInstances->bAffectDistanceFieldLighting = false;
	// Same as AStratumInstancedMesh, so lamps far away do not lose their detail too early.
	LampInstances->InstanceLODDistanceScale = 3.0f;

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumLightRow::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);

	// The editor shows the whole row. In the game it starts dark.
	LampInstances->SetStaticMesh(LampMesh);
	LampInstances->ClearInstances();
	const UWorld* World = GetWorld();
	if (World && !World->IsGameWorld())
	{
		LampInstances->AddInstances(Lamps, false);
	}
}

void AStratumLightRow::BeginPlay()
{
	Super::BeginPlay();
	LampInstances->SetStaticMesh(LampMesh);
	LampInstances->ClearInstances();
	if (!LampMesh || Lamps.IsEmpty())
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has no lamps or no mesh"), *GetActorNameOrLabel());
	}
}

bool AStratumLightRow::CanApply(EStratumControlAction Action) const
{
	return Action == EStratumControlAction::PowerOn && !bOn;
}

bool AStratumLightRow::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	PutOut();
	bOn = true;
	if (!PowerSound.IsNone())
	{
		Stratum::PlaySound(this, *PowerSound.ToString(), GetActorLocation(), 1.f, 1.f, 8000.f);
	}
	Stratum::Track(this, TEXT("Lights"), Stratum::GetLabel(this));
	UStratumProgress::RequestSave(this);

	LightNext();
	if (Interval <= 0.f)
	{
		while (NextLamp < Lamps.Num())
		{
			LightNext();
		}
	}
	else if (NextLamp < Lamps.Num())
	{
		GetWorldTimerManager().SetTimer(NextTimer, this, &AStratumLightRow::LightNext, Interval, true);
	}
	return true;
}

void AStratumLightRow::LightNext()
{
	if (Lamps.IsValidIndex(NextLamp))
	{
		constexpr int32 MaxThuds = 12;
		const int32 Every = FMath::DivideAndRoundUp(Lamps.Num(), MaxThuds);
		if (bThud && NextLamp % Every == 0)
		{
			Thud(GetActorTransform().TransformPosition(Lamps[NextLamp].GetLocation()));
		}
		ShowLamp(NextLamp++);
	}
	if (NextLamp >= Lamps.Num())
	{
		GetWorldTimerManager().ClearTimer(NextTimer);
		if (HoldFor > 0.f && !bFailed)
		{
			Waited = Seen = 0.f;
			GetWorldTimerManager().SetTimer(NextTimer, this, &AStratumLightRow::WaitForLook, LookInterval, true, HoldFor);
		}
	}
}

bool AStratumLightRow::IsLookedAt() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (DarkLookAngle <= 0.f || !PC || Lamps.IsEmpty())
	{
		return true;
	}
	FVector Middle = FVector::ZeroVector;
	for (const FTransform& Lamp : Lamps)
	{
		Middle += Lamp.GetLocation() / Lamps.Num();
	}
	FVector Eyes;
	FRotator View;
	PC->GetPlayerViewPoint(Eyes, View);
	const FVector Way = (GetActorTransform().TransformPosition(Middle) - Eyes).GetSafeNormal();
	return FVector::DotProduct(Way, View.Vector()) >= FMath::Cos(FMath::DegreesToRadians(DarkLookAngle));
}

void AStratumLightRow::WaitForLook()
{
	// Long enough to have seen that they are on
	constexpr float SeenFor = 0.6f;
	Waited += LookInterval;
	Seen = IsLookedAt() ? Seen + LookInterval : 0.f;
	if (DarkLookAngle <= 0.f || Seen >= SeenFor || Waited >= DarkPatience)
	{
		GetWorldTimerManager().SetTimer(NextTimer, this, &AStratumLightRow::DarkNext, FMath::Max(Interval, 0.05f), true, 0.f);
	}
}

void AStratumLightRow::DarkNext()
{
	bOn = false;
	bFailed = true;
	if (NextDark < Lamps.Num())
	{
		if (bThud)
		{
			Stratum::PlayDistant(*this, TEXT("Light_Thud"), GetActorTransform().TransformPosition(Lamps[NextDark].GetLocation()), 0.7f, FMath::FRandRange(0.58f, 0.66f));
		}
		LampInstances->RemoveInstance(0);
		TObjectPtr<UPointLightComponent> Light;
		if (Lights.RemoveAndCopyValue(NextDark, Light) && Light)
		{
			Light->DestroyComponent();
		}
		++NextDark;
	}
	if (NextDark >= Lamps.Num())
	{
		PutOut();
		RunDarkEffects();
		UStratumProgress::RequestSave(this);
	}
}

void AStratumLightRow::RunDarkEffects()
{
	bDarkDone = DarkEffects.IsEmpty();
	for (const FStratumControlEffect& Effect : DarkEffects)
	{
		++PendingEffects;
		FTimerHandle Later;
		GetWorldTimerManager().SetTimer(Later, FTimerDelegate::CreateWeakLambda(this,
			[this, Receiver = TWeakObjectPtr<AActor>(Effect.Target.Get()), Then = Effect.Action]
			{
				Send(this, Receiver.Get(), Then);
				if (--PendingEffects == 0)
				{
					bDarkDone = true;
					UStratumProgress::RequestSave(this);
				}
			}), FMath::Max(Effect.Delay, 0.01f), false);
	}
}

void AStratumLightRow::PutOut()
{
	GetWorldTimerManager().ClearTimer(NextTimer);
	LampInstances->ClearInstances();
	for (const TPair<int32, TObjectPtr<UPointLightComponent>>& Pair : Lights)
	{
		if (Pair.Value)
		{
			Pair.Value->DestroyComponent();
		}
	}
	Lights.Empty();
	NextLamp = 0;
	NextDark = 0;
}

void AStratumLightRow::ShowLamp(int32 Index)
{
	LampInstances->AddInstance(Lamps[Index]);

	// The lights sit in the middle of equal parts of the row, so lamp Index has one if the count grows there.
	const bool bEvery = EveryLampWithRays > 0.f && StratumRayTracing::IsOn();
	const int32 Count = bEvery ? Lamps.Num() : FMath::Min(MaxLights, Lamps.Num());
	const int32 Half = Lamps.Num() / 2;
	if (Count <= 0 || (Index * Count + Half) / Lamps.Num() == ((Index + 1) * Count + Half) / Lamps.Num())
	{
		return;
	}
	UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
	Light->SetupAttachment(LampInstances);
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetRelativeLocation(Lamps[Index].GetLocation());
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetIntensity(bEvery ? LightIntensity * EveryLampWithRays : LightIntensity);
	Light->SetAttenuationRadius(LightRadius);
	Light->SetLightColor(FLinearColor(LightColor));
	Light->SetCastShadows(false);
	UStratumGraphics::SetUpLamp(*Light);
	Light->RegisterComponent();
	AddInstanceComponent(Light);
	Lights.Add(Index, Light);
	AStratumLoadArea::Include(*Light);
}

void AStratumLightRow::Thud(const FVector& Location)
{
	Stratum::PlayDistant(*this, TEXT("Light_Thud"), Location, 1.f, FMath::FRandRange(0.94f, 1.06f));
}

void AStratumLightRow::SaveState(FStratumActorState& Out) const
{
	// A game saved while they still hold goes on with them out
	Out.bOn = bOn && (HoldFor <= 0.f || bFailed);
	Out.Count = HoldFor > 0.f && (bOn || bFailed) ? 1 : 0;
	Out.Value = bDarkDone ? 1.f : 0.f;
}

void AStratumLightRow::LoadState(const FStratumActorState& In)
{
	GetWorldTimerManager().ClearTimer(NextTimer);
	if (HoldFor > 0.f)
	{
		bFailed = In.Count > 0 || In.bOn;
		bDarkDone = In.Value > 0.f || (bFailed && DarkEffects.IsEmpty());
		if (bFailed && !bDarkDone)
		{
			// Saved before the last of what comes after them. The way on may wait for it
			FTimerHandle Later;
			GetWorldTimerManager().SetTimer(Later, this, &AStratumLightRow::RunDarkEffects, 1.f, false);
		}
		// Saves from before HoldFor have no count: they had stayed on
		if (!In.bOn || In.Count == 0)
		{
			PutOut();
			bOn = false;
			return;
		}
	}
	if (In.bOn)
	{
		bOn = true;
		while (NextLamp < Lamps.Num())
		{
			ShowLamp(NextLamp++);
		}
	}
}
