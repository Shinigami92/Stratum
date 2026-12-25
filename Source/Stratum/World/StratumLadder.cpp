#include "World/StratumLadder.h"

#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Interaction/StratumInteractable.h"

namespace
{
	constexpr float SegmentHeight = 100.f;

	/** How far a hand may be off and still grab. */
	constexpr float GripDepth = 20.f;
	/** Towards the climber a bit more. Who reaches for a rung mostly stops in front of it. */
	constexpr float GripFront = 30.f;
	constexpr float GripSide = 40.f;
	constexpr float GripEnd = 10.f;

	/** Of one segment, see ladder() in build_kit_demo.py. */
	constexpr float FirstRung = 12.5f;
	constexpr float RungSpacing = 25.f;

	/** Distances from the rungs where a body stands, best one first. */
	constexpr float LedgeDistances[] = { 75.f, 60.f, 95.f, 115.f };
	constexpr float FootDistances[] = { 50.f, 65.f, 80.f };
	/** If something stands in the way behind the ladder, a place next to it is still better than falling down again. */
	constexpr float LedgeSides[] = { 0.f, 45.f, -45.f };

	TArray<TWeakObjectPtr<AStratumLadder>> Ladders;
}

AStratumLadder::AStratumLadder()
{
	PrimaryActorTick.bCanEverTick = false;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Static);
	SetRootComponent(Root);

	Segments = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Segments"));
	Segments->SetupAttachment(Root);
	Segments->SetMobility(EComponentMobility::Static);
	// The body climbs in front of the rungs and steps through between the rails at the top.
	Segments->SetCollisionProfileName(TEXT("NoCollision"));
	// Same as AStratumInstancedMesh, or the rungs disappear much too close to the camera.
	Segments->InstanceLODDistanceScale = 3.f;

#if WITH_EDITORONLY_DATA
	// Somebody may hang on it.
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumLadder::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Rebuild();
}

void AStratumLadder::Rebuild()
{
	Segments->SetStaticMesh(SegmentMesh);
	Segments->ClearInstances();
	const int32 Count = FMath::Max(1, FMath::RoundToInt32((Height + HandholdHeight) / SegmentHeight));
	for (int32 Index = 0; SegmentMesh && Index < Count; ++Index)
	{
		Segments->AddInstance(FTransform(FVector(0.0, 0.0, Index * SegmentHeight)));
	}
}

void AStratumLadder::BeginPlay()
{
	Super::BeginPlay();
	Ladders.Add(this);
}

void AStratumLadder::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	Ladders.Remove(this);
	Super::EndPlay(EndPlayReason);
}

AStratumLadder* AStratumLadder::Find(const UWorld* World, TFunctionRef<bool(const AStratumLadder&)> Test)
{
	for (const TWeakObjectPtr<AStratumLadder>& Entry : Ladders)
	{
		// With several players in the editor, every world has its own ladders.
		AStratumLadder* Candidate = Entry.Get();
		if (Candidate && Candidate->GetWorld() == World && Test(*Candidate))
		{
			return Candidate;
		}
	}
	return nullptr;
}

bool AStratumLadder::CanGrip(const FVector& Hand) const
{
	const FVector Local = ToLocal(Hand);
	return Local.X >= -GripDepth && Local.X <= GripFront && FMath::Abs(Local.Y) <= GripSide
		&& Local.Z >= -GripEnd && Local.Z <= Height + HandholdHeight + GripEnd;
}

void AStratumLadder::GetGrip(const FVector& Hand, FStratumGrip& Grip) const
{
	/** Half a fist, and a bit of air next to the rail. */
	constexpr double FistRoom = 7.0;
	// What the grip remembers in Choice.X. Y and Z are the place.
	constexpr double AtRung = 1.0;
	constexpr double AtRail = 2.0;

	if (Grip.Choice.IsZero())
	{
		const FVector Local = ToLocal(Hand);
		const double Rail = Width * 0.5;
		const double Top = Segments->GetInstanceCount() * SegmentHeight;
		if (FMath::Abs(Local.Y) > Rail - 0.5 * FistRoom)
		{
			Grip.Choice = FVector(AtRail, Local.Y < 0.0 ? -Rail : Rail, FMath::Clamp(Local.Z, FistRoom, FMath::Max(Top - FistRoom, FistRoom)));
		}
		else
		{
			const double Rung = FMath::RoundToDouble((Local.Z - FirstRung) / RungSpacing) * RungSpacing + FirstRung;
			Grip.Choice = FVector(AtRung, FMath::Clamp(Local.Y, FistRoom - Rail, Rail - FistRoom), FMath::Clamp(Rung, double(FirstRung), Top - FirstRung));
		}
	}
	Grip.bEnds = false;
	Grip.Location = ToWorld(FVector(0.0, Grip.Choice.Y, Grip.Choice.Z));
	Grip.Axis = Grip.Choice.X == AtRail ? GetActorUpVector() : GetActorRightVector();
}

bool AStratumLadder::IsNear(const FVector& Body) const
{
	const FVector Local = ToLocal(Body);
	return FMath::Abs(Local.X) < 200.0 && FMath::Abs(Local.Y) < 200.0 && Local.Z > -200.0 && Local.Z < Height + 400.0;
}

bool AStratumLadder::IsCrossedBy(const FVector& Start, const FVector& End) const
{
	const float Side = Width * 0.5f + 10.f;
	const FBox Box(FVector(-10.0, -Side, 0.0), FVector(20.0, Side, Height + HandholdHeight));
	const FVector From = ToLocal(Start);
	const FVector To = ToLocal(End);
	return FMath::LineBoxIntersection(Box, From, To, To - From);
}

bool AStratumLadder::FindStandingPlace(bool bTop, const ACharacter& Body, FVector& OutLocation, float MaxGap) const
{
	const UCharacterMovementComponent* Movement = Body.GetCharacterMovement();
	const float HalfHeight = Body.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float Radius = Body.GetCapsuleComponent()->GetScaledCapsuleRadius();
	// The lower part may touch a slope, so only test above step height.
	const float Step = Movement->MaxStepHeight;
	const FCollisionShape Shape = FCollisionShape::MakeCapsule(Radius, HalfHeight - Step * 0.5f);
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumLadder), false, &Body);
	const float End = bTop ? Height : 0.f;

	for (const float Side : MakeArrayView(LedgeSides, bTop ? static_cast<int32>(UE_ARRAY_COUNT(LedgeSides)) : 1))
	{
		for (const float Distance : bTop ? MakeArrayView(LedgeDistances) : MakeArrayView(FootDistances))
		{
			const float X = bTop ? -Distance : Distance;
			FHitResult Hit;
			if (!GetWorld()->LineTraceSingleByChannel(Hit, ToWorld(FVector(X, Side, End + 60.0)), ToWorld(FVector(X, Side, End - MaxGap)), ECC_Pawn, Params)
				|| Hit.bStartPenetrating || Hit.ImpactNormal.Z < Movement->GetWalkableFloorZ())
			{
				continue;
			}
			const FVector Location = Hit.ImpactPoint + FVector(0.0, 0.0, HalfHeight + 3.0);
			if (GetWorld()->OverlapBlockingTestByChannel(Location + FVector(0.0, 0.0, Step * 0.5), FQuat::Identity, ECC_Pawn, Shape, Params))
			{
				continue;
			}
			// Next to the ladder there could be a wall in between.
			if (Side != 0.f && GetWorld()->LineTraceTestByChannel(ToWorld(FVector(-20.0, 0.0, End + 120.0)), Location, ECC_Pawn, Params))
			{
				continue;
			}
			OutLocation = Location;
			return true;
		}
	}
	return false;
}
