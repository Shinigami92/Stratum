#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Tasks/Pipe.h"
#include "StratumPlaytest.generated.h"

class APlayerController;
class AStratumZone;

namespace Stratum
{
	/** Notes an event for the playtest file, with time and place of the player. */
	STRATUM_API void Track(const UObject* World, const TCHAR* Event, const FString& Detail = FString());

	/** Like Track, but written to the file at once. `Done` is called on the game thread and says whether it is really in there. */
	STRATUM_API void TrackNow(const UObject* World, const TCHAR* Event, const FString& Detail, TFunction<void(bool)> Done);

	/** The name an actor has in the editor. A packaged game doesn't know it, so the map scripts also store it as a tag, "Label=...". */
	STRATUM_API FString GetLabel(const AActor* Actor);

	/** Version and commit of a packaged game, from the file that Tools/write_version.sh puts into it. */
	STRATUM_API FString GetVersion();

	/**
	 * For tests that look through a camera of their own: a large map only shows the place where the player is. So for a camera that is
	 * far from Start the player waits behind it, and at Start for all others. True if the player had to move.
	 */
	STRATUM_API bool TakePlayerAlong(const UWorld* World, const FVector& Start, const FVector& Camera, const FRotator& View);
}

/**
 * Writes down how a playthrough went, for Tools/summarize_playtest.py. One file per playthrough in Saved/Playtests,
 * nothing leaves this PC. Players may put the file into a bug report, so it must never contain anything personal.
 * Only on maps with zones and not during benchmarks.
 * -StratumPlaytestName=<Name> is added to the file name.
 */
UCLASS()
class UStratumPlaytest : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Deinitialize() override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void OnWorldEndPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual bool IsTickable() const override { return State == EState::Waiting || State == EState::Recording; }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UStratumPlaytest, STATGROUP_Tickables); }

	void AddEvent(const TCHAR* Event, const FString& Detail);

	bool IsRecording() const { return State == EState::Recording; }
	const FString& GetFile() const { return File; }

	/** Time, zone and the last frames in one line. */
	FString DescribeNow() const;

	/** Everything so far goes to the file. `Done` is called on the game thread and says whether that worked. */
	void Flush(TFunction<void(bool)> Done = nullptr);

private:
	enum class EState : uint8 { Idle, Waiting, Recording, Done };

	void FindZones();
	void UpdatePlayer();
	FString GetZoneAt(const FVector& Position) const;
	void AddRow(const FString& FrameTime, const TCHAR* Event, const FString& Detail);
	void Finish();

	struct FZone
	{
		TWeakObjectPtr<const AStratumZone> Actor;
		FString Name;
	};

	/** Smallest first, so a zone inside another one wins. */
	TArray<FZone> Zones;
	/** Rows that are not in the file yet. */
	FString Buffer;
	FString File;
	/** Keeps the writes in order without waiting for the disk. */
	UE::Tasks::FPipe Writer{ TEXT("StratumPlaytest") };

	/** The last known state of the player. It stays when the pawn is already gone at the end. */
	FVector Location = FVector::ZeroVector;
	FRotator View = FRotator::ZeroRotator;
	/** The last columns: eyes and hands. */
	FString Pose = TEXT(",,,");
	double Speed = 0.0;

	double Time = 0.0;
	double SinceSample = 0.0;
	double SinceFlush = 0.0;
	int32 Frames = 0;
	/** How long the last frames took in ms, the oldest is overwritten next. */
	TStaticArray<float, 270> LastFrames{ InPlace, 0.f };
	int32 NextFrame = 0;
	EState State = EState::Idle;
};
