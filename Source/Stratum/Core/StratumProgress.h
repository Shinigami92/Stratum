#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumProgress.generated.h"

class APawn;
class AStratumLightSphere;
class UStratumSaveGame;

/**
 * The last light sphere, saving and loading. Works only on maps with at least one light sphere.
 * -StratumNewGame ignores the existing save, -StratumNoSave and the benchmark neither read nor write one.
 */
UCLASS()
class STRATUM_API UStratumProgress : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

	/** Where a fall leads back to: body position and view direction. False until a sphere was touched. */
	bool GetRespawn(FTransform& Out) const;

	/** Called by a sphere that was touched. Remembers it and saves. */
	void SetLastSphere(AStratumLightSphere* Sphere);

	UFUNCTION(BlueprintPure, Category = "Progress")
	AStratumLightSphere* GetLastSphere() const;

	/** Seconds since the start of this playthrough, over all sessions. */
	UFUNCTION(BlueprintPure, Category = "Progress")
	double GetPlayTime() const;

	UFUNCTION(BlueprintPure, Category = "Progress")
	int32 GetFalls() const { return Falls; }

	void AddFall() { ++Falls; }

	/** False until the save is loaded and the player stands where they left off. Spheres wait for it. */
	bool IsReady() const { return bReady; }

	/** Saves on the next frame, so one press with many effects writes one file. */
	static void RequestSave(const UObject* WorldContext);

	/** Deletes the save and restarts the map. */
	UFUNCTION(BlueprintCallable, Category = "Progress")
	void StartOver();

private:
	void TryStart();
	/** -StratumStart=<label of a light sphere>: a test begins there, with the lamp and without touching the save. Not in shipping builds. */
	bool StartAtSphere();
	void ApplySave(const UStratumSaveGame& Save);
	void PlacePlayer(APawn& Pawn) const;
	void WriteSave();
	void OnSaved(const FString& SlotName, const int32 UserIndex, bool bSuccess);
	void Restart();
	FString GetSlot() const;

	TWeakObjectPtr<AStratumLightSphere> LastSphere;
	/** From the sessions before this one. */
	double EarlierPlayTime = 0.0;
	int32 Falls = 0;
	int32 SavesRunning = 0;
	bool bNoSave = false;
	bool bLoaded = false;
	bool bReady = false;
	bool bSaveRequested = false;
	bool bRestarting = false;
};
