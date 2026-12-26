#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumViewCheck.generated.h"

class ACameraActor;
class USceneCaptureComponent2D;
class UTextureRenderTarget2D;

/**
 * Looks at the world from where a player really was and measures what flickers. Started by Tools/check_views.sh.
 *
 * -StratumViews=<Label>            Results in Saved/ViewChecks/<Label>.csv, pictures next to it
 * -StratumViewsFile=<File>         A recorded playthrough from Saved/Playtests, relative to the project
 * -StratumViewsEvery=<Seconds>     One view per this much play time, 1.5 by default
 * -StratumViewsAt=<Seconds,...>    Only these moments, and always with pictures
 * -StratumViewsPart=<n>/<Count>    Only every n-th view, to split the work between several games
 * -StratumViewsHoles               Looks for holes in the world instead: small spots where a wall is near and nothing at all behind it. In Saved/ViewChecks/<Label>_holes.csv, with a
 *                                  picture of every view that has some. Much faster, see Tools/check_holes.sh
 *
 * Every view is drawn several times while the world stands still:
 * - with another near clipping plane. Nothing may change, except where two surfaces fight for the same place.
 * - turned by fractions of a pixel. The more the picture changes, the more it shimmers when the player moves.
 */
UCLASS()
class UStratumViewCheck : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UStratumViewCheck, STATGROUP_Tickables); }

private:
	struct FView
	{
		double Time = 0.0;
		FVector Eyes = FVector::ZeroVector;
		FRotator Rotation = FRotator::ZeroRotator;
		/** What happened since the view before: event and actor label. */
		TArray<TPair<FString, FString>> Events;
		bool bMeasured = true;
	};

	void ReadViews(const FString& File);
	void ApplyEvents(const FView& View) const;
	void Aim(int32 Picture) const;
	void OnPicture(int32 Width, int32 Height, const TArray<FColor>& Pixels);
	void Measure();
	/** Writes down what stands at the marked cells. */
	void NameFighters(const TArray<uint8>& Fighting, const FIntPoint& Cells);
	/** Draws how far everything is away, and marks what is small and endlessly far. True if there is something. */
	bool FindHoles();
	void SaveHoles(const TArray<FColor>& Pixels);
	void Finish();

	TArray<FView> Views;
	TArray<TArray<FColor>> Pictures;
	FIntPoint Size = FIntPoint::ZeroValue;
	FString Label;
	FString Output;
	FString Fighters;
	FString Holes;
	/** Where they are in the picture, 0 to 1. */
	TArray<FBox2D> HoleBoxes;
	bool bHoles = false;

	UPROPERTY(Transient)
	TObjectPtr<USceneCaptureComponent2D> DepthCamera;

	UPROPERTY(Transient)
	TObjectPtr<UTextureRenderTarget2D> DepthPicture;

	TWeakObjectPtr<ACameraActor> Camera;
	FDelegateHandle PictureHandle;
	double PixelAngle = 0.02;
	float NearPlane = 10.f;
	int32 ViewIndex = 0;
	int32 Picture = -1;
	int32 Frames = 0;
	int32 Settle = 12;
	/** When the camera went to the current view, in seconds. */
	double ViewStart = 0.0;
	bool bWaiting = false;
	bool bSaveAll = false;
	bool bDone = false;
};
