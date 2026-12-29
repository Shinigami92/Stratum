#pragma once

#include "CoreMinimal.h"
#include "StratumBenchmarkResult.generated.h"

/** What the pictures of one room took, or those of all rooms together. All times are milliseconds. */
USTRUCT()
struct FStratumBenchmarkPart
{
	GENERATED_BODY()

	/** Empty for all rooms together. */
	UPROPERTY(Config)
	FName Room;

	UPROPERTY(Config)
	int32 Pictures = 0;

	UPROPERTY(Config)
	float Average = 0.f;

	/** 95 and 99 of 100 pictures were faster than this. */
	UPROPERTY(Config)
	float Most = 0.f;

	UPROPERTY(Config)
	float Nearly = 0.f;

	/** What the graphics card and the processor worked on average. The slower one sets the pace. */
	UPROPERTY(Config)
	float Card = 0.f;

	UPROPERTY(Config)
	float Processor = 0.f;
};

/** One run of the benchmark, and what the picture was set to. */
USTRUCT()
struct FStratumBenchmarkResult
{
	GENERATED_BODY()

	UPROPERTY(Config)
	FStratumBenchmarkPart All;

	UPROPERTY(Config)
	TArray<FStratumBenchmarkPart> Rooms;

	UPROPERTY(Config)
	int32 Width = 0;

	UPROPERTY(Config)
	int32 Height = 0;

	/** An EStratumDetail, the same as "Overall" in the menu. VeryHigh for a mix of its own. */
	UPROPERTY(Config)
	int32 Detail = 0;

	UPROPERTY(Config)
	bool bRayTracing = false;

	/** Only with a headset, which sets the pace: pictures that came too late. */
	UPROPERTY(Config)
	int32 Missed = 0;

	bool IsSet() const { return All.Pictures > 0; }

	/** The slowest room by one of the times. */
	float GetSlowest(float FStratumBenchmarkPart::* Time) const
	{
		float Slowest = All.*Time;
		for (const FStratumBenchmarkPart& Room : Rooms)
		{
			Slowest = FMath::Max(Slowest, Room.*Time);
		}
		return Slowest;
	}
};

/** What the player wants to reach, and how the last two runs went. A screen and a headset each have their own. */
USTRUCT()
struct FStratumBenchmarks
{
	GENERATED_BODY()

	static constexpr int32 DefaultGoal = 90;

	/** Pictures per second. */
	UPROPERTY(Config)
	int32 Goal = DefaultGoal;

	UPROPERTY(Config)
	FStratumBenchmarkResult Last;

	/** The one before that, to see what a setting changed. */
	UPROPERTY(Config)
	FStratumBenchmarkResult Before;
};
