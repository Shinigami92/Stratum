#include "Player/StratumWayBack.h"

namespace StratumWayBack
{
	/** Two places closer than this are the same one. */
	constexpr double SamePlace = 150.0;
	constexpr double SameFloor = 100.0;

	/** Nobody gets this far on foot between two looks. */
	constexpr double Leap = 1500.0;

	/** About 600 m. */
	constexpr int32 MaxPoints = 400;

	static bool IsSame(const FVector& A, const FVector& B, double Distance)
	{
		return FVector::DistSquaredXY(A, B) < FMath::Square(Distance) && FMath::Abs(A.Z - B.Z) < SameFloor;
	}
}

void FStratumWayBack::Restart(const FVector& Location)
{
	Points.Reset();
	Points.Add({ Location, 0.0, 0 });
	bRides = false;
	bCut = false;
}

void FStratumWayBack::Add(const FVector& Location)
{
	if (Points.IsEmpty())
	{
		Restart(Location);
		return;
	}
	// Back at a place of the way: everything in between was a detour
	const int32 Before = Points.IndexOfByPredicate([&Location](const FPoint& Point) { return StratumWayBack::IsSame(Point.Location, Location, StratumWayBack::SamePlace); });
	if (Before != INDEX_NONE)
	{
		Points.SetNum(Before + 1);
		bRides = false;
		return;
	}
	const double Step = FVector::Dist(Points.Last().Location, Location);
	const FPoint Next{ Location, Points.Last().Length + Step, Points.Last().Rides + (bRides || Step > StratumWayBack::Leap ? 1 : 0) };
	bRides = false;
	Points.Add(Next);
	if (Points.Num() > StratumWayBack::MaxPoints)
	{
		Points.RemoveAt(0, StratumWayBack::MaxPoints / 4);
		bCut = true;
	}
}

TOptional<double> FStratumWayBack::GetLengthFrom(int32 Index) const
{
	if (!Points.IsValidIndex(Index) || (Index == 0 && bCut) || bRides || Points[Index].Rides != Points.Last().Rides)
	{
		return {};
	}
	return Points.Last().Length - Points[Index].Length;
}

TOptional<double> FStratumWayBack::GetLengthSince(const FVector& Location) const
{
	return GetLengthFrom(Points.FindLastByPredicate([&Location](const FPoint& Point) { return StratumWayBack::IsSame(Point.Location, Location, 2.0 * StratumWayBack::SamePlace); }));
}
