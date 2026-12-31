#pragma once

#include "CoreMinimal.h"

/**
 * The way the player came on foot since the last light sphere, without the detours: how far it would be to walk it again, and whether they have been at a place.
 * That decides where a fall leads back to, see AStratumCharacterBase::FindReturn. Known only by walking, so no place has to be told about its neighbors.
 */
struct FStratumWayBack
{
	/** The way begins here. */
	void Restart(const FVector& Location);

	/** The player stands on safe ground here. */
	void Add(const FVector& Location);

	/** Something carries the player. What lies behind may be out of reach now, or look different. */
	void Ride() { bRides = true; }

	/** Something has carried the player since they last stood on safe ground. */
	bool HasRidden() const { return bRides; }

	/** From the beginning to the last safe ground, in cm. Unset if a ride lies in between. */
	TOptional<double> GetLength() const { return GetLengthFrom(0); }

	/** From this place to the last safe ground, in cm. Unset if the player has not been there, or if a ride lies in between. */
	TOptional<double> GetLengthSince(const FVector& Location) const;

private:
	struct FPoint
	{
		FVector Location;
		double Length;
		int32 Rides;
	};

	TOptional<double> GetLengthFrom(int32 Index) const;

	TArray<FPoint> Points;
	bool bRides = false;
	/** The beginning was forgotten, because the way got too long. */
	bool bCut = false;
};
