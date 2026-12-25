#include "World/StratumAmbientSound.h"

#include "Components/AudioComponent.h"
#include "Mechanisms/StratumMover.h"
#include "World/StratumSound.h"

AStratumAmbientSound::AStratumAmbientSound()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumAmbientSound::BeginPlay()
{
	Super::BeginPlay();

	// Runs again each time a place is shown again
	if (Loop)
	{
		Loop->DestroyComponent();
	}
	LastOpen = -1.f;
	Loop = Stratum::SpawnLoop(*SoundName.ToString(), Root, Door ? ClosedVolume : Volume, Radius, false, EStratumSoundCategory::Surroundings);
	if (!Loop)
	{
		return;
	}
	Loop->SetPitchMultiplier(Pitch);
	if (Door)
	{
		Loop->bEnableLowPassFilter = true;
		UpdateDoor();
		SetActorTickEnabled(true);
	}
	// Lamps next to each other must not hum in step. A place can be loaded while one already hears it, so it fades in.
	Loop->FadeIn(1.5f, 1.f, FMath::FRandRange(0.f, 5.f));
}

void AStratumAmbientSound::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UpdateDoor();
}

void AStratumAmbientSound::UpdateDoor()
{
	if (!Loop || !Door)
	{
		return;
	}
	const float Open = bOpenAtStart ? 1.f - Door->GetProgress() : Door->GetProgress();
	if (Open == LastOpen)
	{
		return;
	}
	LastOpen = Open;

	// A narrow gap already lets a lot through
	const float Amount = FMath::Pow(FMath::Clamp(Open, 0.f, 1.f), 0.6f);
	const float LowPass = FMath::Max(ClosedLowPass, 100.f);
	const float Frequency = LowPass * FMath::Pow(20000.f / LowPass, Amount);
	Loop->SetVolumeMultiplier(FMath::Lerp(ClosedVolume, Volume, Amount));
	Loop->LowPassFilterFrequency = Frequency;
	Loop->SetLowPassFilterFrequency(Frequency);
}
