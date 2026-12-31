#include "World/StratumFollower.h"

#include "Components/StaticMeshComponent.h"
#include "Mechanisms/StratumMover.h"
#include "Stratum.h"
#include "World/StratumDrifter.h"

namespace
{
	/** The pattern of M_Rope_Run comes back after this many radii. A number that only grows would get too rough for the strands after a while. */
	constexpr double Period = 440.0;
}

AStratumFollower::AStratumFollower()
{
	PrimaryActorTick.bCanEverTick = true;
	// After the movers and drifters, or the rope would be one frame behind its drum
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumFollower::BeginPlay()
{
	Super::BeginPlay();
	if (!Cast<AStratumDrifter>(Source) && !Cast<AStratumMover>(Source))
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has nothing to follow"), *GetName());
		SetActorTickEnabled(false);
		return;
	}
	for (const AActor* Rope : Ropes)
	{
		if (UStaticMeshComponent* Mesh = Rope ? Rope->FindComponentByClass<UStaticMeshComponent>() : nullptr)
		{
			Running.Add(Mesh);
		}
	}
	for (const FStratumFollowerWheel& Wheel : Wheels)
	{
		UStaticMeshComponent* Mesh = Wheel.Wheel ? Wheel.Wheel->FindComponentByClass<UStaticMeshComponent>() : nullptr;
		if (Mesh && !FMath::IsNearlyZero(Wheel.Radius))
		{
			Turning.Add({ Mesh, Mesh->GetRelativeRotation().Quaternion(), Wheel.Radius });
		}
	}
	if (Running.Num() != Ropes.Num() || Turning.Num() != Wheels.Num())
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has a rope or a wheel without a mesh"), *GetName());
	}
	Show(GetWay());
}

double AStratumFollower::GetWay() const
{
	if (const AStratumDrifter* Drifter = Cast<AStratumDrifter>(Source))
	{
		return Ratio * FMath::DegreesToRadians(Drifter->GetTurned()) * SourceRadius;
	}
	if (const AStratumMover* Mover = Cast<AStratumMover>(Source))
	{
		return Ratio * Mover->GetProgress() * Mover->EndOffset.Size();
	}
	return 0.0;
}

void AStratumFollower::Show(double Way)
{
	Shown = Way;
	const float Data = FMath::Fmod(Way / RopeRadius, Period);
	for (const TWeakObjectPtr<UStaticMeshComponent>& Mesh : Running)
	{
		if (Mesh.IsValid())
		{
			Mesh->SetCustomPrimitiveDataFloat(0, Data);
		}
	}
	for (const FTurning& Wheel : Turning)
	{
		if (Wheel.Mesh.IsValid())
		{
			Wheel.Mesh->SetRelativeRotation(Wheel.Start * FQuat(FVector::YAxisVector, FMath::Fmod(Way / Wheel.Radius, UE_DOUBLE_TWO_PI)));
		}
	}
}

void AStratumFollower::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const double Way = GetWay();
	if (!FMath::IsNearlyEqual(Way, Shown, 0.001))
	{
		Show(Way);
	}
}
