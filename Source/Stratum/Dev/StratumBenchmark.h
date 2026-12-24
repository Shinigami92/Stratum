#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumBenchmark.generated.h"

class ACameraActor;

/**
 * Renderer benchmark. Runs only with -StratumBench=<Label>, then quits.
 * Visits every camera tagged "Bench" (ordered by its second tag), measures each one, takes a screenshot
 * and writes Saved/Benchmarks/<Label>.csv.
 */
UCLASS()
class UStratumBenchmark : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UStratumBenchmark, STATGROUP_Tickables); }

private:
	enum class EPhase : uint8 { WarmUp, Settle, Measure, Screenshot, Done };

	struct FSamples
	{
		TArray<double> Frame, GPU, Game, Render;
	};

	/** The last view: the player looks down at their own body. */
	void AddBodyView();
	void ShowView(int32 Index);
	void SetPhase(EPhase NewPhase);
	void WriteRow();
	void Finish();

	FString Label;
	FString Output;
	TArray<TWeakObjectPtr<ACameraActor>> Views;
	/** Views that leave something out, to see what it costs: start of the names, separated by commas. */
	TMap<TWeakObjectPtr<ACameraActor>, FString> Hidden;
	TSet<TWeakObjectPtr<AActor>> HiddenNow;
	FSamples Samples;
	EPhase Phase = EPhase::WarmUp;
	int32 ViewIndex = 0;
	bool bBodyAdded = false;
	/** Where the player stood when the first view was shown. */
	TOptional<FVector> PlayerStart;
	double PhaseStart = 0.0;
	double LastTime = 0.0;
};
