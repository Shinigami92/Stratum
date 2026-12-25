#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumAmbience.generated.h"

class UAudioComponent;

/**
 * Wind, rumble and distant metal of the open shaft. What the player hears depends on how much room is around them:
 * a few line traces per frame measure it. In a closed corridor there is no wind, near an opening it comes from the open side.
 */
UCLASS()
class STRATUM_API UStratumAmbience : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UStratumAmbience, STATGROUP_Tickables); }

	/** 0 in closed rooms, 1 in the open shaft. Follows with a short delay. */
	UFUNCTION(BlueprintPure, Category = "Ambience")
	float GetOpenness() const { return Openness; }

	/** See Stratum::DuckSurroundings. */
	void Duck(float Amount, float Seconds);

	/** How much of the big shaft can be heard, 1 in the shaft itself. Comes from the mood of a place. */
	void SetWind(float Amount) { Wind = FMath::Max(Amount, 0.f); }

private:
	static constexpr int32 NumRays = 12;
	static constexpr int32 NumWinds = 3;

	struct FWindRay
	{
		FVector Direction = FVector::ForwardVector;
		/** 0 if a wall is right there, 1 if there is nothing within reach. */
		float Open = 0.f;
	};

	struct FDuck
	{
		float Amount = 0.f;
		double Until = 0.0;
	};

	void CreateLoops();
	void UpdateDuck(float DeltaTime);
	void TraceNext(const FVector& Listener, const AActor* Ignore);
	void UpdateLoops(const FVector& Listener, float DeltaTime);
	void UpdateCreaks(const FVector& Listener, float DeltaTime);

	/** Moves a loop to a place near the listener and its volume towards a target. */
	void Drive(UAudioComponent* Loop, const FVector& Location, float Volume, float DeltaTime) const;

	UPROPERTY(Transient)
	TObjectPtr<AActor> Holder;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAudioComponent>> Winds;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> OpenWind;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Rumble;

	FWindRay Rays[NumRays];
	FVector WindDirections[NumWinds];
	FVector OpenDirection = FVector::ForwardVector;
	int32 NextRay = 0;
	float RayBudget = 0.f;
	float Openness = 0.f;
	float Wind = 1.f;
	float CreakTimer = 30.f;
	TArray<FDuck> Ducks;
	/** How much the surroundings are held back right now. */
	float DuckAmount = 0.f;
	float MasterTimer = 0.f;
};
