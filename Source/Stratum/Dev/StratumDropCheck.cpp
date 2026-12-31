#include "Dev/StratumDropCheck.h"

#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PhysicsEngine/BodySetup.h"
#include "StaticMeshResources.h"
#include "Player/StratumLimits.h"
#include "World/StratumFallZone.h"
#include "World/StratumLadder.h"

namespace
{
	/** Size of a cell on the ground. */
	constexpr double GridCell = 40.0;
	constexpr double StepUp = 34.0;
	constexpr double SprintSpeed = 560.0;
	constexpr double WalkableZ = 0.7;
	/** Nobody walks further away from the way than this. */
	constexpr double FarFromWay = 6000.0;
	constexpr int32 MostNodes = 400000;
}

FStratumDropCheck::FStratumDropCheck(const ACharacter& InBody)
	: Body(InBody)
{
	const UCapsuleComponent* Capsule = Body.GetCapsuleComponent();
	Radius = Capsule->GetScaledCapsuleRadius() - 1.0;
	HalfHeight = Capsule->GetScaledCapsuleHalfHeight();
	bAllOpen = FParse::Param(FCommandLine::Get(), TEXT("StratumDropOpen"));
	for (TActorIterator<AStratumLadder> It(Body.GetWorld()); It; ++It)
	{
		FLink Link;
		if (It->FindStandingPlace(false, Body, Link.Foot, StratumLimits::SafeDrop) && It->FindStandingPlace(true, Body, Link.Ledge))
		{
			Link.Foot.Z -= HalfHeight;
			Link.Ledge.Z -= HalfHeight;
			Ladders.Add(Link);
		}
	}
}

const UPrimitiveComponent* FStratumDropCheck::FindGround(const FVector& Feet) const
{
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumDropGround), false, &Body);
	const FVector Middle = Feet + FVector(0.0, 0.0, HalfHeight + 2.0);
	FHitResult Hit;
	Body.GetWorld()->SweepSingleByChannel(Hit, Middle, Middle - FVector(0.0, 0.0, 8.0), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, HalfHeight), Params);
	return Hit.GetComponent();
}

int32 FStratumDropCheck::FindOrAdd(const FVector& Feet)
{
	const FIntVector Key(FMath::RoundToInt32(Feet.X / GridCell), FMath::RoundToInt32(Feet.Y / GridCell), 0);
	TArray<int32>& Here = Cells.FindOrAdd(Key);
	for (const int32 Index : Here)
	{
		if (FMath::Abs(Nodes[Index].Feet.Z - Feet.Z) < 30.0)
		{
			return Index;
		}
	}
	FNode Node;
	Node.Feet = Feet;
	Here.Add(Nodes.Add(Node));
	return Nodes.Num() - 1;
}

bool FStratumDropCheck::FindFloor(const FVector& Feet, double Up, double Down, FVector& OutFeet) const
{
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumDropFloor), false, &Body);
	const FCollisionShape Shape = FCollisionShape::MakeCapsule(Radius, HalfHeight);
	const FVector Middle = Feet + FVector(0.0, 0.0, HalfHeight);
	FHitResult Hit;
	if (!Body.GetWorld()->SweepSingleByChannel(Hit, Middle + FVector(0.0, 0.0, Up), Middle - FVector(0.0, 0.0, Down), FQuat::Identity, ECC_Pawn, Shape, Params)
		|| Hit.bStartPenetrating || Hit.ImpactNormal.Z < WalkableZ)
	{
		return false;
	}
	OutFeet = Hit.Location - FVector(0.0, 0.0, HalfHeight);
	return true;
}

FStratumDropCheck::EFlight FStratumDropCheck::Fly(const FVector& Feet, const FVector& Velocity, FVector& OutFeet) const
{
	constexpr double Step = 1.0 / 25.0;
	const double Gravity = Body.GetCharacterMovement()->GetGravityZ();
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumDropFlight), false, &Body);
	const FCollisionShape Shape = FCollisionShape::MakeCapsule(Radius, HalfHeight);
	FVector At = Feet + FVector(0.0, 0.0, HalfHeight + 2.0);
	FVector Speed = Velocity;
	const double Lowest = At.Z - StratumLimits::DeepDrop - 10.0;
	while (At.Z > Lowest)
	{
		const FVector Next = At + Speed * Step + FVector(0.0, 0.0, 0.5 * Gravity * Step * Step);
		Speed.Z += Gravity * Step;
		FHitResult Hit;
		if (!Body.GetWorld()->SweepSingleByChannel(Hit, At, Next, FQuat::Identity, ECC_Pawn, Shape, Params))
		{
			At = Next;
			continue;
		}
		if (Hit.bStartPenetrating)
		{
			return EFlight::Blocked;
		}
		if (Hit.ImpactNormal.Z >= WalkableZ)
		{
			OutFeet = Hit.Location - FVector(0.0, 0.0, HalfHeight);
			return OutFeet.Z > Feet.Z - StratumLimits::DeepDrop ? EFlight::Lands : EFlight::Falls;
		}
		// Along the wall from here on, or down from below something
		At = Hit.Location + Hit.ImpactNormal * 1.0;
		const FVector Flat = FVector(Hit.ImpactNormal.X, Hit.ImpactNormal.Y, 0.0).GetSafeNormal();
		Speed -= Flat * FMath::Min(FVector::DotProduct(Speed, Flat), 0.0);
		if (Hit.ImpactNormal.Z < -0.3)
		{
			Speed.Z = FMath::Min(Speed.Z, 0.0);
		}
	}
	return EFlight::Falls;
}

void FStratumDropCheck::Expand(int32 Index, TArray<int32>& OutNear, TArray<TPair<int32, FVector>>& OutDeep)
{
	const FVector Feet = Nodes[Index].Feet;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumDropStep), false, &Body);
	const FCollisionShape Shape = FCollisionShape::MakeCapsule(Radius, HalfHeight - StepUp * 0.5);
	const auto Land = [this, Index, &Feet, &OutNear, &OutDeep](const FVector& To)
	{
		const double Drop = Feet.Z - To.Z;
		if (Drop <= StratumLimits::SafeDrop)
		{
			OutNear.Add(FindOrAdd(To));
		}
		else if (const AStratumFallZone* Zone = AStratumFallZone::Find(Body.GetWorld(), To + FVector(0.0, 0.0, HalfHeight)); Zone && Zone->bNoWayOut && !bAllOpen)
		{
			Nodes[Index].bReturns = true;
		}
		else
		{
			OutDeep.Emplace(FindOrAdd(To), To);
		}
	};
	bool bEdge = false;
	const FIntPoint Here(FMath::RoundToInt32(Feet.X / GridCell), FMath::RoundToInt32(Feet.Y / GridCell));
	for (int32 X = -1; X <= 1; ++X)
	{
		for (int32 Y = -1; Y <= 1; ++Y)
		{
			if (X == 0 && Y == 0)
			{
				continue;
			}
			const FVector To((Here.X + X) * GridCell, (Here.Y + Y) * GridCell, Feet.Z);
			const FVector Raise(0.0, 0.0, HalfHeight + StepUp * 0.5 + 2.0);
			FHitResult Hit;
			FVector Floor;
			if (Body.GetWorld()->SweepSingleByChannel(Hit, Feet + Raise, To + Raise, FQuat::Identity, ECC_Pawn, Shape, Params))
			{
				bEdge = true;
			}
			else if (FindFloor(To, StepUp, StepUp + 6.0, Floor))
			{
				OutNear.Add(FindOrAdd(Floor));
			}
			else
			{
				bEdge = true;
			}
		}
	}
	if (bEdge)
	{
		const double Take = FMath::Sqrt(-2.0 * Body.GetCharacterMovement()->GetGravityZ() * StratumLimits::JumpHeight);
		constexpr int32 Ways = 16;
		for (int32 i = 0; i < Ways; ++i)
		{
			const double Angle = UE_DOUBLE_TWO_PI * i / Ways;
			const FVector Way(FMath::Cos(Angle), FMath::Sin(Angle), 0.0);
			for (const FVector& Speed : { Way * StratumLimits::JumpSpeed + FVector(0.0, 0.0, Take), Way * 0.4 * StratumLimits::JumpSpeed + FVector(0.0, 0.0, Take), Way * SprintSpeed, Way * 150.0 })
			{
				FVector To;
				const EFlight Flight = Fly(Feet, Speed, To);
				if (Flight == EFlight::Falls)
				{
					Nodes[Index].bReturns = true;
				}
				else if (Flight == EFlight::Lands && FVector::DistSquared2D(To, Feet) > FMath::Square(GridCell * 0.5))
				{
					Land(To);
				}
			}
		}
	}
	constexpr double Reach = 120.0;
	for (const FLink& Link : Ladders)
	{
		if (FVector::DistSquared(Link.Foot, Feet) < FMath::Square(Reach))
		{
			OutNear.Add(FindOrAdd(Link.Ledge));
		}
		if (FVector::DistSquared(Link.Ledge, Feet) < FMath::Square(Reach))
		{
			OutNear.Add(FindOrAdd(Link.Foot));
		}
	}
}

void FStratumDropCheck::Flood(TArray<int32>& Open, bool bOnWay, TArray<TPair<int32, int32>>& OutDeep)
{
	for (int32 k = 0; k < Open.Num() && Nodes.Num() < MostNodes; ++k)
	{
		const int32 Index = Open[k];
		if (Nodes[Index].bExpanded)
		{
			continue;
		}
		Nodes[Index].bExpanded = true;
		const FVector Feet = Nodes[Index].Feet;
		if (!Seeds2D.ContainsByPredicate([&Feet](const FVector& Seed) { return FVector::DistSquared(Seed, Feet) < FMath::Square(FarFromWay); }))
		{
			continue;
		}
		TArray<int32> Near;
		TArray<TPair<int32, FVector>> Deep;
		Expand(Index, Near, Deep);
		for (const int32 Next : Near)
		{
			if (Next == Index)
			{
				continue;
			}
			Nodes[Next].Before.AddUnique(Index);
			if (bOnWay && !Nodes[Next].bOnWay)
			{
				Nodes[Next].bOnWay = true;
				Nodes[Next].Order = Nodes[Index].Order;
			}
			if (!Nodes[Next].bExpanded)
			{
				Open.Add(Next);
			}
		}
		for (const TPair<int32, FVector>& Next : Deep)
		{
			if (Next.Key == Index)
			{
				continue;
			}
			Nodes[Next.Key].Before.AddUnique(Index);
			OutDeep.Emplace(Index, Next.Key);
			if (!bOnWay && !Nodes[Next.Key].bExpanded)
			{
				Open.Add(Next.Key);
			}
		}
	}
}

TArray<FStratumDropCheck::FFinding> FStratumDropCheck::Run(const TArray<FSeed>& Seeds, double From, double To)
{
	TArray<int32> Open;
	for (const FSeed& Seed : Seeds)
	{
		FVector Floor;
		if (FindFloor(Seed.Feet, 30.0, 150.0, Floor))
		{
			const int32 Index = FindOrAdd(Floor);
			if (!Nodes[Index].bOnWay)
			{
				Nodes[Index].bOnWay = true;
				Nodes[Index].Order = Seed.Order;
				Open.Add(Index);
			}
			Seeds2D.Add(Floor);
		}
	}
	TArray<TPair<int32, int32>> Deep;
	Flood(Open, true, Deep);
	Drops = Deep.Num();

	TArray<int32> Below;
	for (const TPair<int32, int32>& Drop : Deep)
	{
		if (!Nodes[Drop.Value].bOnWay)
		{
			Below.Add(Drop.Value);
		}
	}
	TArray<TPair<int32, int32>> Deeper;
	Flood(Below, false, Deeper);

	// From the way backwards along everything that leads to it
	TArray<int32> Back;
	for (int32 i = 0; i < Nodes.Num(); ++i)
	{
		Nodes[i].bReturns |= Nodes[i].bOnWay;
		if (Nodes[i].bReturns)
		{
			Back.Add(i);
		}
	}
	for (int32 k = 0; k < Back.Num(); ++k)
	{
		for (const int32 Before : Nodes[Back[k]].Before)
		{
			if (!Nodes[Before].bReturns)
			{
				Nodes[Before].bReturns = true;
				Back.Add(Before);
			}
		}
	}

	TSet<int32> Landed;
	Zones.Reset();
	for (const TArray<TPair<int32, int32>>* Some : { &Deep, &Deeper })
	{
		for (const TPair<int32, int32>& Drop : *Some)
		{
			const FNode& Under = Nodes[Drop.Value];
			const AStratumFallZone* Zone = AStratumFallZone::Find(Body.GetWorld(), Under.Feet + FVector(0.0, 0.0, HalfHeight));
			bool bKnown = false;
			Landed.Add(Drop.Value, &bKnown);
			if (!Zone || bKnown)
			{
				continue;
			}
			const FString Name = Zone->GetActorNameOrLabel();
			FZone* Found = Zones.FindByPredicate([&Name](const FZone& Old) { return Old.Name == Name; });
			if (!Found)
			{
				Found = &Zones.AddDefaulted_GetRef();
				Found->Name = Name;
			}
			++Found->Spots;
			if (!Under.bReturns)
			{
				++Found->DeadEnds;
				Found->DeadEnd = Under.Feet;
			}
			if (const UPrimitiveComponent* Ground = FindGround(Under.Feet))
			{
				const UMaterialInterface* Material = Ground->GetMaterial(0);
				const bool bMoving = Ground->Mobility == EComponentMobility::Movable;
				const bool bUnseen = !Ground->IsVisible() || (Ground->GetOwner() && Ground->GetOwner()->IsHidden()) || (Material && IsTranslucentBlendMode(*Material));
				Found->Moving += bMoving;
				Found->Unseen += bUnseen;
				if ((bMoving || bUnseen) && Ground->GetOwner())
				{
					Found->Things.AddUnique(Ground->GetOwner()->GetActorNameOrLabel());
				}
			}
		}
	}

	TArray<FFinding> Out;
	/** One finding for everything that is this close together. */
	constexpr double Together = 400.0;
	constexpr double LongEnough = 30.0;
	const auto Add = [&Out](const FFinding& New)
	{
		for (FFinding& Old : Out)
		{
			if ((Old.DeadEnd > 0) == (New.DeadEnd > 0) && FVector::DistSquared(Old.To, New.To) < FMath::Square(Together))
			{
				if (New.Skips > Old.Skips)
				{
					Old = New;
				}
				return;
			}
		}
		Out.Add(New);
	};
	for (const TPair<int32, int32>& Drop : Deep)
	{
		const FNode& Above = Nodes[Drop.Key];
		const FNode& Under = Nodes[Drop.Value];
		if (Above.Order < From || Above.Order > To)
		{
			continue;
		}
		FFinding New;
		New.From = Above.Feet;
		New.To = Under.Feet;
		if (const AStratumFallZone* Zone = AStratumFallZone::Find(Body.GetWorld(), Under.Feet + FVector(0.0, 0.0, HalfHeight)))
		{
			New.Zone = Zone->GetActorNameOrLabel();
		}
		if (Under.bOnWay)
		{
			New.Skips = Under.Order - Above.Order;
			if (New.Skips > LongEnough)
			{
				Add(New);
			}
		}
		else if (!Under.bReturns)
		{
			constexpr double Around = 1000.0;
			for (const FNode& Node : Nodes)
			{
				New.DeadEnd += !Node.bReturns && FVector::DistSquared(Node.Feet, New.To) < FMath::Square(Around);
			}
			Add(New);
		}
	}
	return Out;
}

TArray<FStratumDropCheck::FClip> FStratumDropCheck::FindClips() const
{
	/** Heights of the body that are looked at, above the feet. Lower things are stepped over. */
	constexpr double Heights[] = { 45.0, 70.0, 95.0, 120.0, 145.0, 165.0 };
	/** That far something may reach into the body without being noticed. */
	constexpr double Allowed = 12.0;
	constexpr double Block = 500.0;
	constexpr int32 MostSpots = 50;
	constexpr double Huge = 20000.0;

	TMap<FIntPoint, TArray<int32>> Blocks;
	for (int32 i = 0; i < Nodes.Num(); ++i)
	{
		if (Nodes[i].bOnWay)
		{
			Blocks.FindOrAdd(FIntPoint(FMath::FloorToInt32(Nodes[i].Feet.X / Block), FMath::FloorToInt32(Nodes[i].Feet.Y / Block))).Add(i);
		}
	}
	TArray<FClip> Out;
	const double Reach = Radius - Allowed;
	for (TActorIterator<AActor> It(Body.GetWorld()); It; ++It)
	{
		if (It->IsHidden() || It->IsA<APawn>())
		{
			continue;
		}
		TInlineComponentArray<UStaticMeshComponent*> Parts(*It);
		for (const UStaticMeshComponent* Part : Parts)
		{
			const UStaticMesh* Mesh = Part->GetStaticMesh();
			if (!Mesh || !Part->IsVisible() || !Mesh->GetRenderData() || Mesh->GetRenderData()->LODResources.IsEmpty())
			{
				continue;
			}
			const UBodySetup* Setup = Mesh->GetBodySetup();
			if (Part->IsCollisionEnabled() && Part->GetCollisionResponseToChannel(ECC_Pawn) == ECR_Block && Setup && Setup->AggGeom.GetElementCount() > 0)
			{
				continue;
			}
			const UMaterialInterface* Material = Part->GetMaterial(0);
			if (!Material || IsTranslucentBlendMode(*Material))
			{
				continue;
			}
			const FStaticMeshLODResources& Lod = Mesh->GetRenderData()->LODResources[0];
			const FPositionVertexBuffer& Points = Lod.VertexBuffers.PositionVertexBuffer;
			const FIndexArrayView Indices = Lod.IndexBuffer.GetArrayView();
			const FBox Box = Mesh->GetBoundingBox();
			const UInstancedStaticMeshComponent* Many = Cast<UInstancedStaticMeshComponent>(Part);
			const int32 Count = Many ? Many->GetInstanceCount() : 1;
			for (int32 Index = 0; Index < Count; ++Index)
			{
				FTransform At = Part->GetComponentTransform();
				if (Many)
				{
					Many->GetInstanceTransform(Index, At, true);
				}
				const FBox Around = Box.TransformBy(At).ExpandBy(FVector(Radius, Radius, 0.0));
				if (Around.GetSize().GetMax() > Huge)
				{
					continue;
				}
				TArray<int32> Close;
				for (int32 X = FMath::FloorToInt32(Around.Min.X / Block); X <= FMath::FloorToInt32(Around.Max.X / Block); ++X)
				{
					for (int32 Y = FMath::FloorToInt32(Around.Min.Y / Block); Y <= FMath::FloorToInt32(Around.Max.Y / Block); ++Y)
					{
						for (const int32 Node : Blocks.FindRef(FIntPoint(X, Y)))
						{
							const FVector& Feet = Nodes[Node].Feet;
							if (Around.IsInsideXY(Feet) && Around.Min.Z < Feet.Z + Heights[UE_ARRAY_COUNT(Heights) - 1] && Around.Max.Z > Feet.Z + Heights[0])
							{
								Close.Add(Node);
							}
						}
					}
				}
				if (Close.IsEmpty())
				{
					continue;
				}
				TArray<FVector> World;
				World.Reserve(Points.GetNumVertices());
				for (uint32 v = 0; v < Points.GetNumVertices(); ++v)
				{
					World.Add(At.TransformPosition(FVector(Points.VertexPosition(v))));
				}
				FClip Clip;
				for (const int32 Node : Close)
				{
					const FVector& Feet = Nodes[Node].Feet;
					bool bInside = false;
					for (int32 t = 0; t + 2 < Indices.Num() && !bInside; t += 3)
					{
						const FVector& A = World[Indices[t]];
						const FVector& B = World[Indices[t + 1]];
						const FVector& C = World[Indices[t + 2]];
						if (FMath::Min3(A.X, B.X, C.X) > Feet.X + Reach || FMath::Max3(A.X, B.X, C.X) < Feet.X - Reach || FMath::Min3(A.Y, B.Y, C.Y) > Feet.Y + Reach
							|| FMath::Max3(A.Y, B.Y, C.Y) < Feet.Y - Reach || FMath::Max3(A.Z, B.Z, C.Z) < Feet.Z + Heights[0])
						{
							continue;
						}
						for (const double Height : Heights)
						{
							const FVector Point = Feet + FVector(0.0, 0.0, Height);
							if (FVector::DistSquared(FMath::ClosestPointOnTriangleToPoint(Point, A, B, C), Point) < FMath::Square(Reach))
							{
								bInside = true;
								break;
							}
						}
					}
					if (bInside)
					{
						Clip.Feet = Clip.Spots == 0 ? Feet : Clip.Feet;
						if (++Clip.Spots >= MostSpots)
						{
							break;
						}
					}
				}
				if (Clip.Spots > 0)
				{
					Clip.Actor = It->GetActorNameOrLabel();
					Clip.Mesh = Mesh->GetName();
					Clip.Instance = Many ? Index : INDEX_NONE;
					Out.Add(Clip);
				}
			}
		}
	}
	return Out;
}
