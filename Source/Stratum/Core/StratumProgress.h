#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Tasks/Pipe.h"
#include "StratumProgress.generated.h"

class APawn;
class AStratumLightSphere;
class AStratumLoadArea;
class UStratumSaveGame;

/**
 * The last light sphere, saving and loading. Works only on maps with at least one light sphere.
 * At the start of any map the picture stays black until the places around the player are loaded, see AStratumLoadArea.
 * -StratumNewGame ignores the existing save, -StratumNoSave and the benchmark neither read nor write one.
 */
UCLASS()
class STRATUM_API UStratumProgress : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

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

	/**
	 * Requests every place that somebody at this point needs and holds it until ReleasePlaces. True once all of them are ready, and at once if there are none.
	 * To be asked again and again until then. After 20 s it is always true: a hole in the world is better than darkness that never ends.
	 */
	bool PreparePlaces(const FVector& Location);

	/** The player stands there now, so from here on the zones of the places decide. */
	void ReleasePlaces();

	/** False until the save is loaded and the player stands where they left off. Spheres wait for it. */
	bool IsReady() const { return bReady; }

	/** Saves on the next frame, so one press with many effects writes one file. */
	static void RequestSave(const UObject* WorldContext);

	/** Restarts the map without the save. If a light was reached, the save is kept as the game from before. */
	UFUNCTION(BlueprintCallable, Category = "Progress")
	void StartOver();

	/** True if there is a game from before StartOver that can be brought back. */
	bool HasEarlierGame() const { return bHasEarlierGame; }
	/** The last try to write the save did not work, for example because the disk is full. */
	bool HasSaveFailed() const { return bSaveFailed; }
	/** How long it was played, in seconds. */
	double GetEarlierGameTime() const { return EarlierGameTime; }
	/** Restarts the map with the game from before. The one that is played now takes its place. */
	void BringBackEarlierGame();

private:
	void TryStart();
	/** Reads the save, but changes nothing in the world yet. */
	void ReadSave();
	/** The sphere where this session begins. Null for a new game. */
	const AStratumLightSphere* FindStartSphere() const;
	/** Before the first picture: the player already is where they will stand, in the dark if something there is not loaded. */
	void HoldPlayer();
	/** Ends HoldPlayer once everything is there. False until then. */
	bool ShowPlayer();
	APawn* GetPlayer() const;
	/** Position of the body and view direction. */
	FTransform GetRespawnAt(const AStratumLightSphere& Sphere) const;

	/**
	 * -StratumStart=<label of a light sphere>: a test begins there, with the lamp and without touching the save,
	 * unless -StratumSaveSlot names another one. Not in shipping builds.
	 * What the player did before is what the sphere says in Before. Without that, everything that can have power gets it.
	 */
	bool StartAtSphere();
	void ApplyBefore(const AStratumLightSphere& Sphere);
	void ApplySave(const UStratumSaveGame& Save);
	void PlacePlayer(APawn& Pawn) const;
	void WriteSave();
	void OnSaved(bool bSuccess);
	void Restart();
	/** Finds out what HasEarlierGame says. */
	void FindEarlierGame();
	/** Null without a save, or if it does not fit this version. */
	static UStratumSaveGame* Load(const FString& Slot);
	/** Puts the save of one slot into another one. An empty slot empties the other one too. */
	static bool CopySlot(const TArray<uint8>& Data, const FString& To);
	/** Leaves this world once no save is being written any more. */
	void StartRestart();
	FString GetSlot() const;
	/** The same save once more. It is always written first, so one of the two is whole, whenever the game or the PC ends. */
	FString GetCopySlot() const { return GetSlot() + TEXT("_Copy"); }
	/** Holds the game from before StartOver. */
	FString GetEarlierSlot() const { return GetSlot() + TEXT("_Before"); }

	/** Read before the first picture, applied when all actors have begun to play. */
	UPROPERTY(Transient)
	TObjectPtr<UStratumSaveGame> SaveToApply;

	/** What PreparePlaces holds, for whom, and how long somebody has been waiting in the dark for it. In real time. */
	TArray<TWeakObjectPtr<AStratumLoadArea>> Places;
	FVector PlacesFor = FVector::ZeroVector;
	bool bPreparing = false;
	bool bGaveUp = false;
	double LastAsked = 0.0;
	double WaitedFor = 0.0;
	FTimerHandle PlacesTimer;

	/** Where the player begins. Remembered, because in VR the body can move with the head meanwhile. */
	TOptional<FVector> StartsAt;
	bool bPlaced = false;
	bool bShown = false;
	/** The benchmark and the view check move the player and the camera themselves. */
	bool bCameraTest = false;

	TWeakObjectPtr<AStratumLightSphere> LastSphere;
	/** From the sessions before this one. */
	double EarlierPlayTime = 0.0;
	int32 Falls = 0;
	int32 SavesRunning = 0;
	/** Writes one file after the other without waiting for the disk. */
	UE::Tasks::FPipe Writer{ TEXT("StratumSave") };
	bool bNoSave = false;
	bool bLoaded = false;
	bool bReady = false;
	bool bSaveRequested = false;
	bool bSaveFailed = false;
	bool bRestarting = false;
	bool bBringBack = false;
	bool bHasEarlierGame = false;
	double EarlierGameTime = 0.0;
};
