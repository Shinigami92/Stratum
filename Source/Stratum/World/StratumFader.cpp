#include "World/StratumFader.h"

#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/StaticMeshActor.h"
#include "Stratum.h"
#include "World/StratumSound.h"

AStratumFader::AStratumFader()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumFader::BeginPlay()
{
	Super::BeginPlay();
	if (!Target)
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has no target"), *GetName());
	}
	Show();
}

bool AStratumFader::CanApply(EStratumControlAction Action) const
{
	return Action == EStratumControlAction::PowerOn && !bOn;
}

bool AStratumFader::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	bOn = true;
	SetActorTickEnabled(true);
	if (!StartSound.IsNone())
	{
		Stratum::PlaySound(this, *StartSound.ToString(), GetActorLocation(), 1.f, 1.f, 20000.f);
	}
	Stratum::Track(this, TEXT("Lights"), Stratum::GetLabel(this));
	UStratumProgress::RequestSave(this);
	return true;
}

void AStratumFader::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Part = FMath::FInterpConstantTo(Part, 1.f, DeltaSeconds, 1.f / Time);
	Show();
	if (Part >= 1.f)
	{
		SetActorTickEnabled(false);
	}
}

void AStratumFader::Show() const
{
	if (Target)
	{
		Target->GetStaticMeshComponent()->SetCustomPrimitiveDataFloat(DataIndex, FMath::Lerp(From, To, Part));
	}
}

void AStratumFader::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bOn;
}

void AStratumFader::LoadState(const FStratumActorState& In)
{
	bOn = In.bOn;
	Part = bOn ? 1.f : 0.f;
	SetActorTickEnabled(false);
	Show();
}
