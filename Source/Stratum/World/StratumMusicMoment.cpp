#include "World/StratumMusicMoment.h"

#include "Components/AudioComponent.h"
#include "Components/SceneComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumSound.h"

AStratumMusicMoment::AStratumMusicMoment()
{
	PrimaryActorTick.bCanEverTick = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

bool AStratumMusicMoment::CanApply(EStratumControlAction Action) const
{
	return Action == EStratumControlAction::PowerOn && !bPlayed;
}

bool AStratumMusicMoment::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	if (Music.IsNone())
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has no music"), *GetName());
		return false;
	}
	bPlayed = true;
	const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	if (Progress && !Progress->IsReady())
	{
		// A test starts at a later light, and what happened before it is made up for. This was heard long ago.
		return true;
	}
	Stratum::Track(this, TEXT("Music"), Music.ToString());
	UStratumProgress::RequestSave(this);
	Begin();
	return true;
}

void AStratumMusicMoment::Begin()
{
	if (Delay > 0.f)
	{
		bWaiting = true;
		Stratum::PreloadMusic(*Music.ToString());
		GetWorldTimerManager().SetTimer(Timer, this, &AStratumMusicMoment::Play, Delay, false);
	}
	else
	{
		Play();
	}
}

void AStratumMusicMoment::Play()
{
	bWaiting = false;
	Playing = Stratum::PlayMusic(this, *Music.ToString(), Volume, FadeIn);
	KeepQuiet();
}

void AStratumMusicMoment::KeepQuiet()
{
	// The component destroys itself at the end of the piece. The last seconds overlap, so that nothing comes up in between.
	constexpr float Every = 1.f;
	constexpr float Seconds = 2.5f;
	if (Playing.IsValid())
	{
		Stratum::DuckSurroundings(this, Duck, Seconds);
		GetWorldTimerManager().SetTimer(Timer, this, &AStratumMusicMoment::KeepQuiet, Every, false);
	}
}

void AStratumMusicMoment::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bPlayed;
	Out.Count = bWaiting ? 1 : 0;
}

void AStratumMusicMoment::LoadState(const FStratumActorState& In)
{
	bPlayed = In.bOn;
	bWaiting = false;
	GetWorldTimerManager().ClearTimer(Timer);
	if (Playing.IsValid())
	{
		Playing->DestroyComponent();
	}
	if (bPlayed && In.Count > 0)
	{
		Begin();
	}
}
