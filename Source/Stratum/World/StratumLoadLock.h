#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/StratumLoadTiming.h"
#include "StratumLoadLock.generated.h"

class AStratumLoadArea;
class AStratumMover;
class AStratumZone;

/** One end of a lock: a door, and the place behind it. */
USTRUCT(BlueprintType)
struct FStratumLoadLockEnd
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	TObjectPtr<AStratumMover> Door;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	TObjectPtr<AStratumLoadArea> Area;

	/** The door is open while the player is in here. Covers both sides of the door. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	TObjectPtr<AStratumZone> Approach;

	/** Optional: whoever is in here is in the place behind this door. Without it, the closer door decides, which goes wrong if the place is large. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	TObjectPtr<AStratumZone> Home;
};

/**
 * A corridor with a door at each end that hides how one place is loaded and the other one unloaded.
 * The place ahead is loaded as soon as the player enters. Its door opens when the player comes close, the place is ready and
 * the door behind is closed. If loading takes longer than the walk, that door just opens a little later.
 *
 * Everything that is seen from inside with both doors closed must always be loaded: the corridor, its lights and the doors.
 * The corridor needs a corner, so nobody sees both doors at once.
 */
UCLASS()
class STRATUM_API AStratumLoadLock : public AActor
{
	GENERATED_BODY()

public:
	AStratumLoadLock();

	/** Exactly two. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	TArray<FStratumLoadLockEnd> Ends;

	/** The corridor between the doors. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading")
	TObjectPtr<AStratumZone> Inside;

	/** Outside of the homes and further away than this from both doors, the player needs neither of the two places. 0 is no limit. For maps with more than two places. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loading", meta = (ClampMin = "0", Units = "cm"))
	float Reach = 0.f;

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	bool IsComplete() const;
	void Update();
	void NoteOpening(int32 End, bool bMayOpen, bool bOpen);

	/** The place the player is in, or came from while in the corridor. */
	int32 Current = 0;

	/** For the log: how long the player stood in front of a closed door only because of loading. */
	struct FVisit
	{
		bool bStarted = false;
		bool bOpened = false;
		double Start = 0.0;
		double GameTimeAtStart = 0.0;
	};
	FVisit Visits[2];

	/** The first seconds after a door began to open. A place is drawn for the first time then, which can cost a long frame. */
	FStratumLoadTiming Timing;
	float TimingLeft = 0.f;
};
