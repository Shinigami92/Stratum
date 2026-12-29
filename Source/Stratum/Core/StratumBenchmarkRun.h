#pragma once

#include "CoreMinimal.h"
#include "Core/StratumBenchmarkResult.h"
#include "Math/InterpCurve.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumBenchmarkRun.generated.h"

class ACameraActor;
class AStratumCharacterBase;

/**
 * The benchmark for players, opened from the page "Graphics". Exists only in its own map L_Benchmark (Tools/Editor/build_benchmark.py) and begins there by itself.
 * It shows every room once for the shaders, which does not count, and once more to measure it. Then the menu opens with the result.
 * The view goes along the same path for everybody, so that results can be compared. That is the only place where a headset doesn't lead the view:
 * the page warns of it before the start, and bDarkBenchmark keeps the headset black meanwhile. The body is not to be seen, and stands somewhere in the end.
 * Uses the settings of the player and only takes away the limits of the frame rate. The result stays on this PC: in the settings, and as Saved/Benchmarks/Game_<time>.csv.
 *
 * UStratumBenchmark in Dev is another one. It measures single views of any map from the command line.
 * For tests: -StratumBenchmarkQuit ends the game after the result.
 */
UCLASS()
class STRATUM_API UStratumBenchmarkRun : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	/** True in the map of the benchmark. Nothing of the game is there, so its menu is a smaller one. */
	static bool IsHere(const UWorld* World);
	/** From the game into that map. The game goes on from its last light afterwards. */
	static void Go(const UObject* WorldContext);
	static FText GetRoomName(FName Room);

	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UStratumBenchmarkRun, STATGROUP_Tickables); }

	/** From the first room on. */
	void Start();
	/** Without a result. */
	void Stop();
	/** Back to the map the player came from. */
	void Leave();

	bool IsRunning() const { return Phase != EPhase::Idle && Phase != EPhase::Show; }
	/** Where it is right now, for the line at the edge of the screen. */
	FText GetProgress() const;

private:
	enum class EPhase : uint8
	{
		Idle,
		/** Until there is a body, and nothing is compiled any more. */
		Wait,
		FadeOut,
		/** In the next room, before the first picture of it. */
		Dark,
		Look,
		/** The menu with the result has to open. */
		Show
	};

	struct FRoom
	{
		FName Name;
		TArray<ACameraActor*> Views;
		/** Along the way from 0 to 1: where, and yaw and pitch. */
		FInterpCurveVector Way;
		FInterpCurveVector2D Turn;
		/** Where the player stands afterwards. */
		FTransform Spot;
	};

	struct FSamples
	{
		TArray<float> Frame, Card, Processor;
	};

	void FindRooms(const UWorld& World);
	void SetPhase(EPhase NewPhase);
	void Enter();
	/** From the body to a camera of its own, or back. */
	void Fly(bool bOn);
	/** Puts the view where it is after this part of the way. */
	void LeadTo(double Part);
	void Measure(double Frame);
	bool IsCounting() const { return Step >= Rooms.Num(); }
	double GetLookTime() const;
	void Finish();
	static FStratumBenchmarkPart Sum(FName Room, const FSamples& Samples);
	void SetLimits(bool bOff);

	TWeakObjectPtr<AStratumCharacterBase> Player;
	/** The view during the run. Does not know about a headset. */
	TWeakObjectPtr<ACameraActor> Flight;
	TArray<FRoom> Rooms;
	/** The same order as Rooms. */
	TArray<FSamples> Samples;
	/** First every room for the shaders, then every room again. */
	int32 Step = 0;
	EPhase Phase = EPhase::Idle;
	double PhaseStart = 0.0;
	double LastTime = 0.0;
	bool bHeld = false;
};
