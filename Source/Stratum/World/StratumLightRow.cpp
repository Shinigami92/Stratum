#include "World/StratumLightRow.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumLoadArea.h"
#include "World/StratumSound.h"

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
	}
}

void AStratumLightRow::ShowLamp(int32 Index)
{
	LampInstances->AddInstance(Lamps[Index]);

	// The lights sit in the middle of equal parts of the row, so lamp Index has one if the count grows there.
	const int32 Count = FMath::Min(MaxLights, Lamps.Num());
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
	Light->SetIntensity(LightIntensity);
	Light->SetAttenuationRadius(LightRadius);
	Light->SetLightColor(FLinearColor(LightColor));
	Light->SetCastShadows(false);
	Light->RegisterComponent();
	AddInstanceComponent(Light);
	AStratumLoadArea::Include(*Light);
}

void AStratumLightRow::Thud(const FVector& Location)
{
	static constexpr float SpeedOfSound = 34300.f;
	static constexpr float Radius = 30000.f;

	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	FVector Ears = Location;
	FRotator Rotation;
	if (PC)
	{
		PC->GetPlayerViewPoint(Ears, Rotation);
	}
	const float Delay = FMath::Max(FVector::Dist(Ears, Location) / SpeedOfSound, 0.001);
	const float Pitch = FMath::FRandRange(0.94f, 1.06f);
	FTimerHandle Later;
	GetWorldTimerManager().SetTimer(Later, FTimerDelegate::CreateWeakLambda(this, [this, Location, Pitch]
	{
		Stratum::PlaySound(this, TEXT("Light_Thud"), Location, 1.f, Pitch, Radius);
	}), Delay, false);
}

void AStratumLightRow::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bOn;
}

void AStratumLightRow::LoadState(const FStratumActorState& In)
{
	GetWorldTimerManager().ClearTimer(NextTimer);
	if (In.bOn)
	{
		bOn = true;
		while (NextLamp < Lamps.Num())
		{
			ShowLamp(NextLamp++);
		}
	}
}
