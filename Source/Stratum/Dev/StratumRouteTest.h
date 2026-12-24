#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumRouteTest.generated.h"

class APawn;
class UInputAction;
class UStratumInteractorComponent;
class USceneComponent;

/**
 * Plays the demo without a person. Runs only with -StratumRoute=<Label>, then quits.
 * Reads Tools/demo_route.txt (or -StratumRouteFile=<path below the project>), written by Tools/Editor/build_demo.py, and presses
 * the same input actions a player would. Works with the flat pawn and, with -StratumPawn=VR, with the VR pawn without a headset.
 * Writes Saved/RouteTests/<Label>.txt and screenshots next to it. -StratumRouteShots=0 skips the pictures.
 *
 * Commands, one per line, positions in cm:
 *   walk x y [floor]                 straight there. With a floor height, the feet have to be at it (40 cm tolerance)
 *   jump x0 y0 x1 y1 floor           walk to x0/y0, jump there, land at x1/y1
 *   climb x y z0 z1 yaw              up a ladder at x/y, which faces the climber with this yaw
 *   use <label>                      point at a control and press it
 *   wait <label> <0|1>               until a mover arrived at its start or end
 *   still <label>                    a mover must not move
 *   ride <label> progress shot yaw pitch
 *   arrive <label> <0|1>             until something that moves by itself (CyclePause) gets to its start or end
 *   power <label>                    gives power to a mechanism, for parts that begin behind the lever that does it
 *   train <label> <part>             until a maglev train has passed this part of its way, in either direction. 0 and 1: stands at that station, doors open
 *   expect <label>                   a light sphere must be awake and be the place to return to
 *   blocked x y [jump]               walk there, but something has to be in the way, also when jumping
 *   at x y floor                     the player has to be there now
 *   fall x y [label]                 walk there and fall, the player has to come back to the last sphere, or to the place of this fall zone
 *   teleport x y <0|1> floor         VR only: teleport there. 0 means it has to be refused
 *   act name right forward seconds yaw pitch [jump after]     moves without turning, then takes a picture while still moving.
 *                                    Sprints if the name starts with it
 *   card name                        the card at the end of the demo has to open and to ignore all input for 2 s, also what is held
 *                                    beyond that. Takes a picture and closes it
 *   sprint x y [floor]               like walk, with the sprint button held
 *   lamp <0|1>                       press the lamp button. The lamp has to be on or off afterwards
 *   record name seconds              writes what can be heard to a wav file. Needs real time, see Tools/run_sound_check.sh
 *   place x y floor                  put the player there without walking
 *   part x y floor                   a part starts here. -StratumRoutePart=<number> plays only that part, so parts can run side by side
 *   shot name yaw pitch, sleep seconds, done
 */
UCLASS()
class UStratumRouteTest : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UStratumRouteTest, STATGROUP_Tickables); }

private:
	void Next();
	void Fail(const FString& Why);
	void Note(const FString& Text);
	void Finish();

	double Arg(int32 Index) const { return Args.IsValidIndex(Index) ? FCString::Atod(*Args[Index]) : 0.0; }
	FVector2D Target(int32 Index) const { return FVector2D(Arg(Index), Arg(Index + 1)); }
	float FeetZ() const;
	AActor* FindLabel(const FString& Label) const;
	UStratumInteractorComponent* GetInteractor(bool bLeft) const;
	USceneComponent* GetHand(bool bLeft) const;
	void Press(const UInputAction* Action, const FVector& Value = FVector(1.0)) const;
	void Face(const FVector2D& Point) const;
	void Look(float Yaw, float Pitch) const;
	void StepTowards(const FVector2D& Point, float Amount = 1.f) const;
	void Shot(const FString& Name) const;
	void CheckFloor(int32 Index);

	bool TickWalk(const FVector2D& Point, float Tolerance);
	void TickClimb(float DeltaTime);
	void TickUse();

	FString Label;
	TArray<FString> Lines;
	TArray<FString> Args;
	FString Report;
	int32 Line = -1;
	int32 Phase = 0;
	int32 Fails = 0;
	bool bVR = false;
	bool bShots = true;
	bool bFlicker = false;
	float NearPlane = 10.f;
	double Time = 0.0;
	double StepStart = 0.0;
	double PhaseStart = 0.0;
	double LastProgress = 0.0;
	double BestDistance = 0.0;
	double WalkedDistance = 0.0;
	double TopSpeed = 0.0;
	double LowestZ = 0.0;
	double HighestZ = 0.0;
	bool bLeftHolds = false;
	bool bWasRecovering = false;
	FVector LastLocation = FVector::ZeroVector;
	FVector Mark = FVector::ZeroVector;
};
