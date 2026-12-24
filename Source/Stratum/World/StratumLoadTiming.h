#pragma once

#include "CoreMinimal.h"
#include "HAL/PlatformTime.h"

/**
 * How long something took, and the longest frame meanwhile. In real time, because the route tests play in fixed time steps:
 * there every frame counts as 1/60 s of game time, no matter how long it really took.
 */
struct FStratumLoadTiming
{
	void Start()
	{
		Begin = Last = FPlatformTime::Seconds();
		Longest = 0.0;
		Frames = 0;
	}

	/** Once per frame. */
	void Step()
	{
		const double Now = FPlatformTime::Seconds();
		Longest = FMath::Max(Longest, Now - Last);
		Last = Now;
		++Frames;
	}

	FString ToString() const
	{
		return FString::Printf(TEXT("%.2f s, %d frames, %.1f ms on average, longest %.1f ms"),
			Last - Begin, Frames, 1000.0 * (Last - Begin) / FMath::Max(Frames, 1), 1000.0 * Longest);
	}

private:
	double Begin = 0.0;
	double Last = 0.0;
	double Longest = 0.0;
	int32 Frames = 0;
};
