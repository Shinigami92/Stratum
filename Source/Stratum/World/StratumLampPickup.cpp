#include "World/StratumLampPickup.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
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

void AStratumLampPickup::UpdateLook()
{
	Mesh->SetVisibility(!bTaken);
	Glass->SetVisibility(!bTaken);
	Mesh->SetCollisionEnabled(bTaken ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
	Glass->SetCustomPrimitiveDataFloat(LightDataIndex, FocusCount > 0 ? 1.f : 0.45f);
	Glow->SetVisibility(!bTaken);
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
	if (bTaken)
	{
		return;
	}
	bTaken = true;
	UpdateLook();
	Stratum::PlaySound(this, TEXT("Button"), GetActorLocation(), 0.8f, 1.f, 1500.f);
	Stratum::PlaySound(this, TEXT("Cloth"), GetActorLocation(), 0.5f, 1.f, 1500.f, 2);
	Stratum::Track(this, TEXT("LampFound"));
	if (AStratumCharacterBase* Body = Cast<AStratumCharacterBase>(Interaction.Pawn))
	{
		// It burns when it is found, so it burns in the hand as well. That also shows what was gained.
		Body->SetLampOn(true);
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
	UpdateLook();
}
