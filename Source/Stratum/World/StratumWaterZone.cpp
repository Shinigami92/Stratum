#include "World/StratumWaterZone.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Mechanisms/StratumMover.h"
#include "Player/StratumCharacterBase.h"
#include "Stratum.h"
#include "TimerManager.h"

AStratumWaterZone::AStratumWaterZone()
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

void AStratumWaterZone::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Box->SetBoxExtent(Extent, false);
}

void AStratumWaterZone::BeginPlay()
{
	Super::BeginPlay();
	if (!Surface)
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has no surface"), *GetName());
		return;
	}
	GetWorldTimerManager().SetTimer(CheckTimer, this, &AStratumWaterZone::Check, 0.1f, true);
}

void AStratumWaterZone::Check()
{
	if (!Surface || Surface->GetProgress() <= 0.f)
	{
		return;
	}
	const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AStratumCharacterBase* Player = PC ? Cast<AStratumCharacterBase>(PC->GetPawn()) : nullptr;
	if (!Player || !Progress || !Progress->IsReady())
	{
		return;
	}
	const FVector Local = GetActorTransform().InverseTransformPositionNoScale(Player->GetActorLocation()).GetAbs();
	if (Local.X < Extent.X && Local.Y < Extent.Y && Local.Z < Extent.Z && Surface->GetMovingMesh()->GetComponentLocation().Z - Player->GetFeetZ() > Depth)
	{
		Player->Sink();
	}
}
