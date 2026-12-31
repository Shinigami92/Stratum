#pragma once

#include "CoreMinimal.h"

class ACharacter;
class UPrimitiveComponent;

/**
 * Where does somebody end who jumps down on purpose? From points on the way it floods everything one can walk, jump and climb to, takes every drop between StratumLimits::SafeDrop and
 * StratumLimits::DeepDrop from there, and looks whether there is a way back to the way. Used by the command `drops` of UStratumRouteTest, see Tools/run_drops.sh.
 * Doors and lifts stand where they are, so everything behind them needs a point of its own.
 */
class FStratumDropCheck
{
public:
	struct FSeed
	{
		FVector Feet = FVector::ZeroVector;
		/** Length of the way up to here, in meters. */
		double Order = 0.0;
	};

	struct FFinding
	{
		FVector From = FVector::ZeroVector;
		FVector To = FVector::ZeroVector;
		/** No way back: how many spots there are down there. Otherwise 0. */
		int32 DeadEnd = 0;
		/** How much of the way it leaves out, in meters. */
		double Skips = 0.0;
		/** The fall zone it ends in, or empty. */
		FString Zone;
	};

	/** What a fall zone looks like if it lets people land, see AStratumFallZone::bNoWayOut. */
	struct FZone
	{
		FString Name;
		/** Spots in it that one gets to with a deep drop. */
		int32 Spots = 0;
		/** How many of them have no way back, and one of them. */
		int32 DeadEnds = 0;
		FVector DeadEnd = FVector::ZeroVector;
		/** How many lie on something that can move, and may be somewhere else then. */
		int32 Moving = 0;
		/** How many lie on something that nobody sees, or on water. */
		int32 Unseen = 0;
		/** What moves or cannot be seen. */
		TArray<FString> Things;
	};

	/** Something without collision that one can walk into. */
	struct FClip
	{
		FString Actor;
		FString Mesh;
		int32 Instance = INDEX_NONE;
		/** Where one stands in it. */
		FVector Feet = FVector::ZeroVector;
		/** On how many spots, counted up to 50. */
		int32 Spots = 0;
	};

	FStratumDropCheck(const ACharacter& InBody);

	/** Only drops from the part of the way between these two lengths count. */
	TArray<FFinding> Run(const TArray<FSeed>& Seeds, double From, double To);

	/** After Run: everything one can stand in, at least 40 cm above the floor. Only what is solid to the eye, no light, haze or steam. */
	TArray<FClip> FindClips() const;

	/** After Run: every fall zone that somebody lands in. With -StratumDropOpen all of them let people land, to find out which ones could. */
	const TArray<FZone>& GetZones() const { return Zones; }

	/** How many spots one can stand on. */
	int32 NumSpots() const { return Nodes.Num(); }
	int32 NumDrops() const { return Drops; }

private:
	struct FNode
	{
		FVector Feet;
		double Order = 0.0;
		/** Reached without a deep drop. */
		bool bOnWay = false;
		bool bExpanded = false;
		/** One can get back to the way from here, or falls from here and is put back. */
		bool bReturns = false;
		TArray<int32, TInlineAllocator<8>> Before;
	};

	/** What lies below these feet. */
	const UPrimitiveComponent* FindGround(const FVector& Feet) const;
	int32 FindOrAdd(const FVector& Feet);
	bool FindFloor(const FVector& Feet, double Up, double Down, FVector& OutFeet) const;
	/** All places one gets to from here with one step, jump or climb, and those with a deep drop. */
	void Expand(int32 Index, TArray<int32>& OutNear, TArray<TPair<int32, FVector>>& OutDeep);
	enum class EFlight : uint8
	{
		Lands,
		/** Deeper than allowed: the player is put back. */
		Falls,
		Blocked
	};
	EFlight Fly(const FVector& Feet, const FVector& Velocity, FVector& OutFeet) const;
	void Flood(TArray<int32>& Open, bool bOnWay, TArray<TPair<int32, int32>>& OutDeep);

	const ACharacter& Body;
	double Radius = 34.0;
	double HalfHeight = 88.0;
	TArray<FNode> Nodes;
	TMap<FIntVector, TArray<int32>> Cells;
	TArray<FVector> Seeds2D;
	TArray<FZone> Zones;
	int32 Drops = 0;
	bool bAllOpen = false;

	struct FLink
	{
		FVector Foot;
		FVector Ledge;
	};
	TArray<FLink> Ladders;
};
