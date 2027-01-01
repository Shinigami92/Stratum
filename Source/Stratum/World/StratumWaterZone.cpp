#include "World/StratumWaterZone.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Engine/World.h"
#include "EngineUtils.h"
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

TOptional<double> AStratumWaterZone::GetDepthAt(const FVector& Body, double FeetZ) const
{
	if (!Surface || Surface->GetProgress() <= 0.f)
	{
		return {};
	}
	const FVector Local = GetActorTransform().InverseTransformPositionNoScale(Body).GetAbs();
	if (Local.X >= Extent.X || Local.Y >= Extent.Y || Local.Z >= Extent.Z)
	{
		return {};
	}
	return Surface->GetMovingMesh()->GetComponentLocation().Z - FeetZ;
}

bool AStratumWaterZone::IsFlooded(const UWorld* World, const FVector& Body, double FeetZ)
{
	for (TActorIterator<AStratumWaterZone> It(World); It; ++It)
	{
		const TOptional<double> Above = It->GetDepthAt(Body, FeetZ);
		if (Above && *Above > (It->Surface->GetProgress() < 1.f ? 0.0 : It->Depth))
		{
			return true;
		}
	}
	return false;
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
	if (const TOptional<double> Above = GetDepthAt(Player->GetActorLocation(), Player->GetFeetZ()); Above && *Above > Depth)
	{
		Player->Sink();
	}
}
