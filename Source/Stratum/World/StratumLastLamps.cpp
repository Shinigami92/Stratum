#include "World/StratumLastLamps.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "World/StratumSound.h"

AStratumLastLamps::AStratumLastLamps()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	Glass = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Glass"));
	Glow = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Glow"));
	for (UInstancedStaticMeshComponent* Each : { Glass.Get(), Glow.Get() })
	{
		Each->SetupAttachment(GetRootComponent());
		Each->SetMobility(EComponentMobility::Movable);
		Each->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Each->SetCastShadow(false);
		Each->NumCustomDataFloats = 1;
	}

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumLastLamps::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Rebuild();
}

void AStratumLastLamps::BeginPlay()
{
	Super::BeginPlay();
	Rebuild();
}

void AStratumLastLamps::Rebuild()
{
	const FTransform Behind(FQuat::Identity, FVector(-GlowBehind, 0.0, 0.0), GlowScale);
	Glass->ClearInstances();
	Glow->ClearInstances();
	for (int32 i = 0; i < Lamps.Num() && !bOut; ++i)
	{
		Glass->AddInstance(Lamps[i]);
		Glow->AddInstance(Behind * Lamps[i]);
		Show(i, 1.f);
	}
}

void AStratumLastLamps::Show(int32 Index, float Level)
{
	Glass->SetCustomDataValue(Index, 0, Brightness * Level, true);
	Glow->SetCustomDataValue(Index, 0, Brightness * Level, true);
}

bool AStratumLastLamps::CanApply(EStratumControlAction Action) const
{
	return Action == EStratumControlAction::PowerOff && !bOut;
}

bool AStratumLastLamps::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	bOut = true;
	Elapsed = 0.f;
	SetActorTickEnabled(true);
	if (!Sound.IsNone())
	{
		Stratum::PlaySound(this, *Sound.ToString(), GetActorLocation(), 1.f, 1.f, SoundRadius);
	}
	Stratum::Track(this, TEXT("Lights"), Stratum::GetLabel(this));
	UStratumProgress::RequestSave(this);
	return true;
}

void AStratumLastLamps::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Before = Elapsed;
	Elapsed += DeltaSeconds;
	for (int32 i = 0; i < Lamps.Num(); ++i)
	{
		// Only those that change in this frame
		const float From = Interval * i;
		if (Elapsed > From && Before < From + FadeTime)
		{
			if (Before <= From && ThudVolume > 0.f)
			{
				Stratum::PlayDistant(*this, TEXT("Light_Thud"), GetActorTransform().TransformPosition(Lamps[i].GetLocation()), ThudVolume, FMath::FRandRange(0.68f, 0.76f), SoundRadius);
			}
			Show(i, 1.f - FMath::SmoothStep(0.f, 1.f, (Elapsed - From) / FadeTime));
		}
	}
	if (Elapsed > Interval * (Lamps.Num() - 1) + FadeTime)
	{
		TurnOff();
	}
}

void AStratumLastLamps::TurnOff()
{
	bOut = true;
	SetActorTickEnabled(false);
	Glass->ClearInstances();
	Glow->ClearInstances();
}

void AStratumLastLamps::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bOut;
}

void AStratumLastLamps::LoadState(const FStratumActorState& In)
{
	if (In.bOn)
	{
		TurnOff();
	}
}
