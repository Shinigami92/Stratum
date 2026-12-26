#include "World/StratumHomeLamp.h"

#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "World/StratumSound.h"

AStratumHomeLamp::AStratumHomeLamp()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	SetRootComponent(Light);
	Soft = CreateDefaultSubobject<UPointLightComponent>(TEXT("Soft"));
	Soft->SetupAttachment(Light);
	for (UPointLightComponent* Each : { Light.Get(), Soft.Get() })
	{
		Each->SetMobility(EComponentMobility::Movable);
		Each->SetIntensityUnits(ELightUnits::Candelas);
	}
	Soft->SetCastShadows(false);

	Glass = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Glass"));
	Cage = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Cage"));
	for (UStaticMeshComponent* Each : { Glass.Get(), Cage.Get() })
	{
		Each->SetupAttachment(Light);
		Each->SetMobility(EComponentMobility::Movable);
		Each->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Each->SetCastShadow(false);
	}
	Glass->SetDefaultCustomPrimitiveDataFloat(0, 1.f);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumHomeLamp::BeginPlay()
{
	Super::BeginPlay();
	FullLight = Light->Intensity;
	FullSoft = Soft->Intensity;
	FullColor = Light->GetLightColor();
	Hum = Stratum::SpawnLoop(TEXT("Hum_Loop"), Light, Volume, SoundRadius, false, EStratumSoundCategory::Surroundings);
	Show(bOn ? 1.f : 0.f);
}

bool AStratumHomeLamp::CanApply(EStratumControlAction Action) const
{
	return Action == (bOn ? EStratumControlAction::PowerOff : EStratumControlAction::PowerOn);
}

bool AStratumHomeLamp::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	bOn = !bOn;
	Elapsed = 0.f;
	SetActorTickEnabled(true);
	Stratum::Track(this, TEXT("Lights"), Stratum::GetLabel(this));
	UStratumProgress::RequestSave(this);
	return true;
}

bool AStratumHomeLamp::GetLevelAt(float Time, float& Out) const
{
	if (bOn)
	{
		Out = FMath::SmoothStep(0.f, 1.f, Time / FMath::Max(WakeTime, 0.1f));
		return Time < WakeTime;
	}
	float From = 1.f;
	for (const float To : Steps)
	{
		if (Time < StepTime + RestTime)
		{
			Out = FMath::Lerp(From, To, FMath::SmoothStep(0.f, 1.f, Time / FMath::Max(StepTime, 0.1f)));
			return true;
		}
		Time -= StepTime + RestTime;
		From = To;
	}
	Out = 0.f;
	return false;
}

void AStratumHomeLamp::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Elapsed += DeltaSeconds;
	float Now = 0.f;
	if (!GetLevelAt(Elapsed, Now))
	{
		SetActorTickEnabled(false);
		if (!bOn)
		{
			// Its shell gets cold
			Stratum::PlaySound(this, TEXT("Lamp_Cool"), Glass->GetComponentLocation(), 1.f, 1.f, 1200.f, 0, EStratumSoundCategory::Surroundings);
		}
	}
	Show(Now);
}

void AStratumHomeLamp::Show(float NewLevel)
{
	Level = FMath::Clamp(NewLevel, 0.f, 1.f);

	// A wire that cools down gets red before it gets dark
	const FLinearColor Embers(1.f, 0.33f, 0.09f);
	const float Red = 0.75f * FMath::Square(1.f - Level);
	Light->SetIntensity(FullLight * Level);
	Light->SetLightColor(FMath::Lerp(FullColor, Embers, Red));
	Soft->SetIntensity(FullSoft * FMath::Lerp(SoftLeft, 1.f, Level));
	Soft->SetLightColor(FMath::Lerp(FLinearColor(SoftLeftColor), FullColor, Level));
	Glass->SetCustomPrimitiveDataFloat(0, Level);

	if (!Hum)
	{
		return;
	}
	if (Level <= 0.f)
	{
		Hum->Stop();
		return;
	}
	if (!Hum->IsPlaying())
	{
		Hum->Play();
	}
	Hum->SetVolumeMultiplier(Volume * Level);
	Hum->SetPitchMultiplier(FMath::Lerp(0.62f, 1.f, Level));
}

void AStratumHomeLamp::SaveState(FStratumActorState& Out) const
{
	// The other way round, so that a lamp nobody touched burns
	Out.bOn = !bOn;
}

void AStratumHomeLamp::LoadState(const FStratumActorState& In)
{
	bOn = !In.bOn;
	SetActorTickEnabled(false);
	Show(bOn ? 1.f : 0.f);
}
