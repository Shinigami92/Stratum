#include "World/StratumLampPickup.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumBenchmarkRun.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "EngineUtils.h"
#include "Player/StratumCharacterBase.h"
#include "World/StratumSound.h"

namespace
{
	/** Materials read the light (0 to 1) from custom primitive data at this index, like the highlight of controls. */
	constexpr int32 LightDataIndex = 0;
}

AStratumLampPickup::AStratumLampPickup()
{
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	SetRootComponent(Mesh);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));

	Glass = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Glass"));
	Glass->SetupAttachment(Mesh);
	Glass->SetMobility(EComponentMobility::Movable);
	Glass->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Glass->SetCastShadow(false);

	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Mesh);
	Glow->SetRelativeLocation(FVector(22.f, 0.f, 3.f));
	Glow->SetMobility(EComponentMobility::Movable);
	Glow->SetIntensityUnits(ELightUnits::Candelas);
	Glow->SetIntensity(3.f);
	Glow->SetAttenuationRadius(500.f);
	Glow->SetCastShadows(false);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumLampPickup::BeginPlay()
{
	Super::BeginPlay();
	UpdateLook();
}

bool AStratumLampPickup::HasPlayerLamp(const UWorld* World)
{
	if (UStratumBenchmarkRun::IsHere(World))
	{
		// Whoever measures before they play must not see what there is to find
		return false;
	}
	bool bAny = false;
	for (TActorIterator<AStratumLampPickup> It(World); It; ++It)
	{
		if (It->bTaken)
		{
			return true;
		}
		bAny = true;
	}
	return !bAny;
}

bool AStratumLampPickup::IsThere() const
{
	return !bTaken && !(bSpare && HasPlayerLamp(GetWorld()));
}

FStratumUse AStratumLampPickup::GetUse() const
{
	FStratumUse Use;
	if (IsThere())
	{
		Use.Kind = EStratumUse::Take;
		Use.Parts.Add(Mesh);
		Use.Parts.Add(Glass);
	}
	return Use;
}

void AStratumLampPickup::UpdateLook()
{
	const bool bThere = IsThere();
	// Not the visible flag: that one belongs to AStratumLoadArea. This also hides glass and glow.
	Mesh->SetHiddenInGame(!bThere, true);
	Mesh->SetCollisionEnabled(bThere ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	Glass->SetCustomPrimitiveDataFloat(LightDataIndex, FocusCount > 0 ? 1.f : 0.45f);
}

void AStratumLampPickup::UpdateAll() const
{
	for (TActorIterator<AStratumLampPickup> It(GetWorld()); It; ++It)
	{
		It->UpdateLook();
	}
}

void AStratumLampPickup::AddFocus()
{
	++FocusCount;
	UpdateLook();
}

void AStratumLampPickup::RemoveFocus()
{
	--FocusCount;
	UpdateLook();
}

void AStratumLampPickup::BeginInteract(const FStratumInteraction& Interaction)
{
	if (!IsThere())
	{
		return;
	}
	bTaken = true;
	UpdateAll();
	Stratum::PlaySound(this, TEXT("Button"), GetActorLocation(), 0.8f, 1.f, 1500.f);
	Stratum::PlaySound(this, TEXT("Cloth"), GetActorLocation(), 0.5f, 1.f, 1500.f, 2);
	Stratum::Track(this, TEXT("LampFound"));
	if (AStratumCharacterBase* Body = Cast<AStratumCharacterBase>(Interaction.Pawn))
	{
		// It burns when it is found, so it burns in the hand as well. That also shows what was gained.
		Body->TakeLamp(Interaction.Source);
	}
	UStratumProgress::RequestSave(this);
}

void AStratumLampPickup::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bTaken;
}

void AStratumLampPickup::LoadState(const FStratumActorState& In)
{
	bTaken = In.bOn;
	UpdateAll();
}
