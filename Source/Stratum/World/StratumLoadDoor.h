#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/StratumLoadTiming.h"
#include "StratumLoadDoor.generated.h"

class AStratumLoadArea;
class AStratumMover;
class AStratumZone;

/**
 * Keeps a door shut until the places on both sides of it are loaded, so nobody ever looks through it into nothing.
 * It opens when the player comes, and closes behind them. For a corridor with two doors that must never be open together, see AStratumLoadLock.
 */
UCLASS()
class STRATUM_API AStratumLoadDoor : public AActor
{
	GENERATED_BODY()

public:
	AStratumLoadDoor();

	/** Open at its end position. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	TObjectPtr<AStratumMover> Door;

	/** The door is open while the player is in one of these. They cover both sides of it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	TArray<TObjectPtr<AStratumZone>> Approach;

	/** All of these have to be ready. They are requested while the player is in the approach, and until the door is closed again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	TArray<TObjectPtr<AStratumLoadArea>> Areas;

	/** Doesn't close when the player walks on. Only once one of the areas is let go, when the player is far away, it closes until they come back. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	bool bStaysOpen = false;

	/** Optional: a control that has to be used first, or a mover or a row of lights that has to have power. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	TObjectPtr<AActor> Needs;

	/** Only measures, for a few seconds after the door began to open. */
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	void Check();
	bool HasWhatItNeeds() const;
	bool AreAreasReady() const;
	/** True if the closing door could hit this body. */
	bool IsInTheWay(const APawn& Pawn) const;
	void Request(bool bOn);
	void NoteOpening();

	FTimerHandle CheckTimer;
	bool bRequesting = false;

	/** For the log: since when the player stands in front of a door that is only closed because of loading. Negative when nobody waits. */
	double WaitingSince = -1.0;
	double GameTimeAtWait = 0.0;
	bool bOpened = false;

	/** The first seconds after the door began to open. A place is drawn for the first time then, which can cost a long frame. */
	FStratumLoadTiming Timing;
	float TimingLeft = 0.f;
};
