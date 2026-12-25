#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumMover.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumCarrierLine.generated.h"

class UAudioComponent;
class UInstancedStaticMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

/**
 * Platforms on a closed way that go round by themselves: a paternoster, slabs on a conveyor, cabins on a chain. The player can stand on them.
 * Where they are is a function of the clock, so nothing drifts and the next arrival can be known before.
 *
 * All distances are measured along the straight lines of Path, from its first point. The rounded corners don't change them, a carrier is only a little slower there.
 * The carriers have the same distance from each other: length of the path / NumCarriers. At the start, one of them is at the first point,
 * or at the first of the places in PauseAt.
 * With bOnCall it stands at every place in PauseAt until a control sends it to the next one, for cable cars that go when somebody wants them to.
 */
UCLASS()
class STRATUM_API AStratumCarrierLine : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumCarrierLine();

	/** Corners of the way, relative to the actor, at least three. The last one is joined to the first one. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line", meta = (MakeEditWidget))
	TArray<FVector> Path;

	/** Smaller by itself where two corners are too close together. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line", meta = (ClampMin = "0", Units = "cm"))
	float CornerRadius = 100.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line", meta = (ClampMin = "1", ClampMax = "64"))
	int32 NumCarriers = 6;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line", meta = (ClampMin = "1", Units = "CentimetersPerSecond"))
	float Speed = 35.f;

	/** With collision. Its pivot follows the path. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line")
	TObjectPtr<UStaticMesh> CarrierMesh;

	/** Optional, on every carrier, without collision. Only drawn while there is power. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line")
	TObjectPtr<UStaticMesh> LampMesh;

	/** Relative to the carrier. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line")
	FVector LampOffset = FVector::ZeroVector;

	/** Carriers keep the direction of the actor. Otherwise they turn with the path, and lie as in the mesh on its first straight part. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line")
	bool bKeepUpright = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line")
	bool bPowered = true;

	/** Seconds until it moves at full speed after it got power, and until it stands without power. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Line", meta = (ClampMin = "0", Units = "s"))
	float StartTime = 5.f;

	/** Whenever a carrier gets to one of these distances along the path, the whole line stands still for PauseTime. Empty: it never stops. Carriers that arrive together make one stop. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pauses")
	TArray<float> PauseAt;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pauses", meta = (ClampMin = "0", Units = "s"))
	float PauseTime = 4.5f;

	/** Seconds between standing and full speed, before and after every pause. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pauses", meta = (ClampMin = "0", Units = "s"))
	float PauseRamp = 2.f;

	/**
	 * Stands at every stop until a control sends Toggle, and goes to the next one then. On its way it follows no control, and power that fails doesn't stop it.
	 * Without power it ignores Toggle, like a mover. After loading it stands where it was going to.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pauses")
	bool bOnCall = false;

	/** Parts of the way with their own speed, for example where the line passes close to a wall. In cm along the path, for whichever carrier is there. Only with places in PauseAt. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pauses")
	TArray<FStratumSlowPart> SlowParts;

	/** Heard at the carrier closest to the player. Names as in Stratum::PlaySound, none is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName LoopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float LoopVolume = 1.f;

	/** Also after every pause. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName StartSound;

	/** Also at every pause. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName StopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (Units = "cm"))
	float SoundRadius = 4000.f;

	/** Heard once at a carrier that passes one of the distances in PassAt, for example a wheel that runs over a roller of its rope. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName PassSound;

	/** In cm along the path, as in PauseAt. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	TArray<float> PassAt;

	/** Where on the carrier that is heard, relative to it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FVector PassOffset = FVector::ZeroVector;

	/** Seconds until the pivot of some carrier is this close to the point, 0 if one is there now, -1 if that never happens (no power, or the path is further away). */
	UFUNCTION(BlueprintPure, Category = "Line")
	float GetTimeUntilCarrierAt(const FVector& WorldPoint, float Tolerance) const;

	UFUNCTION(BlueprintPure, Category = "Line")
	bool IsCarrierAt(const FVector& WorldPoint, float Tolerance) const;

	/** Along the straight lines. */
	UFUNCTION(BlueprintPure, Category = "Line")
	float GetPathLength() const { return static_cast<float>(Length); }

	/** How often the line stands still while a carrier moves on to the place of the next one. */
	UFUNCTION(BlueprintPure, Category = "Line")
	int32 GetNumStops() const { return Legs.Num(); }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Line")
	TObjectPtr<USceneComponent> Root;

	/** Shows in the editor where the carriers begin. Empty in the game. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Line")
	TObjectPtr<UInstancedStaticMeshComponent> Preview;

private:
	/** A corner of the path and the straight side behind it. */
	struct FCorner
	{
		FVector At = FVector::ZeroVector;
		/** Distance of the corner along the path, and length of the side. */
		double From = 0.0;
		double Side = 0.0;
		FVector Out = FVector::ForwardVector;

		/** The arc begins this far before the corner and ends this far behind it. 0: a sharp corner. */
		double Cut = 0.0;
		double Angle = 0.0;
		double Radius = 0.0;
		FVector Axis = FVector::UpVector;
		FVector Center = FVector::ZeroVector;
		/** From the center to where the arc begins. */
		FVector Spoke = FVector::ZeroVector;
		/** How a carrier that turns with the path lies before and behind the corner. */
		FQuat Before = FQuat::Identity;
		FQuat Behind = FQuat::Identity;
	};

	/** The way from one stop to the next: speeds up, goes on, slows down, and goes slowly through every part from SlowParts. */
	struct FLeg
	{
		/** From this moment and distance on it moves with this speed and acceleration. */
		struct FPiece
		{
			double Time = 0.0;
			double Distance = 0.0;
			double Speed = 0.0;
			double Acceleration = 0.0;
		};

		double Length = 0.0;
		double Time = 0.0;
		TArray<FPiece> Pieces;

		double GetDistance(double Seconds) const;
	};

	void BuildPath();
	void BuildStops();
	/** From: where on the path it begins. */
	FLeg MakeLeg(double From, double Way, double UpTime, double DownTime) const;
	double GetSpacing() const { return Length / FMath::Max(NumCarriers, 1); }

	/** Relative to the actor. Any distance is fine, the path goes round. */
	FTransform GetPlace(double Distance) const;
	FTransform GetCornerPlace(const FCorner& Corner, double Part) const;

	double GetNow() const;
	/** How far the first carrier has gone. Only grows. */
	double GetDistanceAt(double Clock) const;
	double GetRunDistance(double Seconds) const;
	/** Begins to move at this time from this distance, from standing still or with full speed. */
	void Run(double Clock, double From, bool bAtFullSpeed);
	void Stop(double Clock);
	/** Only with bOnCall: at the next stop it waits again. */
	void Arrive();
	/** Stands at this distance. */
	void PutAt(double Distance);

	void MakeCarriers();
	void ShowCarriers();
	void ShowLamps();
	bool GetEars(FVector& OutLocation) const;
	bool IsNoticed() const;
	void UpdateSound(float Pace, float Seconds);
	/** Before: ShownDistance of the last frame. */
	void PlayPasses(double Before) const;
	void PlayOnce(FName Sound) const;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Carriers;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Lamps;

	/** Where the line is heard. */
	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Speaker;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Loop;

	TArray<FCorner> Corners;
	double Length = 0.0;
	FBox Bounds = FBox(ForceInit);

	/** Distances between 0 and the spacing of the carriers at which some carrier is at a place to stop, and the way from each to the next. */
	TArray<double> Stops;
	TArray<FLeg> Legs;
	/** Seconds from one stop to the same stop with the next carrier. */
	double RoundTime = 0.0;

	/** While it moves: since when and from where. With pauses, the first way is shorter and ends at a stop. */
	bool bRuns = false;
	double RunFrom = 0.0;
	double RunBase = 0.0;
	FLeg FirstLeg;
	int32 FirstStop = 0;

	/** Before that, or without power: comes to rest from this speed. */
	double CoastFrom = 0.0;
	double CoastBase = 0.0;
	double CoastSpeed = 0.0;

	/** What the carriers show, and since when. */
	double ShownDistance = 0.0;
	float SinceShown = 0.f;
	bool bMoves = false;
	float Loudness = 0.f;
};
