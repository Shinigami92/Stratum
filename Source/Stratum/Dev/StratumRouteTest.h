#pragma once

#include "CoreMinimal.h"
#include "Dev/StratumDropCheck.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumRouteTest.generated.h"

class APawn;
class UInputAction;
class UStratumInteractorComponent;
class ASceneCapture2D;
class USceneComponent;

/**
 * Plays the demo without a person. Runs only with -StratumRoute=<Label>, then quits.
 * Reads Tools/demo_route.txt (or -StratumRouteFile=<path below the project>), written by Tools/Editor/build_demo.py, and presses
 * the same input actions a player would. Works with the flat pawn and, with -StratumPawn=VR, with the VR pawn without a headset.
 * Writes Saved/RouteTests/<Label>.txt and screenshots next to it. -StratumRouteShots=0 skips the pictures, -StratumControlShots takes one more of every lever, button and wheel.
 *
 * Commands, one per line, positions in cm:
 *   walk x y [floor]                 straight there. With a floor height, the feet have to be at it (40 cm tolerance)
 *   jump x0 y0 x1 y1 floor           walk to x0/y0, jump there, land at x1/y1
 *   drop x0 y0 x1 y1 floor           walk to x0/y0, then over the edge without a jump, slowly enough to land at x1/y1
 *   leap x0 y0 x1 y1 [floor|back]    run to x0/y0 with the sprint button held, jump there at full speed, go on in the direction of x1/y1 and jump again at each landing until
 *                                    it is reached. Nobody may be put back on the way. `back`: over a real hole, so it has to lead back
 *   seed x y z length                a point on the way for the next `drops`, and how long the way is up to there, in meters
 *   drops from to                    whoever jumps down up to 7 m between these two lengths of the way must find back, see StratumDropCheck.h
 *   climb x y z0 z1 yaw              up a ladder at x/y, which faces the climber with this yaw
 *   use <label>                      point at a control and press it. A lever that can go back up has to reach its other side
 *   touch <x y z> <pitch yaw roll> [least]    VR: moves the right hand there from near the eyes, like somebody who touches something, and back. The glove has to stay
 *                                    at least this many cm behind the hand (0.5), and be back in it afterwards
 *   pull <label> [pitch yaw roll]    VR: take hold of the handle of a lever or a chain with a hand turned like this, pull it all the way and let go. The glove has to
 *                                    stay on it, and to come back afterwards. Flat: the same as use
 *   carry <label> <x y z> [shot]     takes something loose, moves the hand there (flat: looks there), and lets go. It has to follow all the way, to fall from there and to
 *                                    come to rest. With a name, pictures of it in the hand and afterwards
 *                                    From a small tower (AStratumLooseStack) it takes the highest piece
 *   throw <label> <yaw> <speed> <least>    takes something loose, swings it in this direction at this speed (m/s) and lets go. It has to fly at least this far (m)
 *   stack <label> <from> <to> <vr|flat|both> [shot]     until a small tower lies still. Then its top has to be between these two heights (cm above its foot), and no piece
 *                                    further than 2.5 m away. Only for this pawn, the other one goes on at once
 *   stick <head|hand|kept> <dead zone in degrees> <right> <forward> <turn> <expected> [hand]     VR: walks, turns the view by this on the way, and then has to walk to
 *                                    this side (degrees to the right of where it began), or not at all (-). `hand`: where the left hand points, seen from the view
 *   mark                             press the key that marks a place in the recording, there has to be one more afterwards
 *   crank <label> [part|knob]        point at a crank and hold it until it is all the way round, or only this part of it (0 to 1). In VR the hand turns the wheel at its rim, or at its knob
 *   wait <label> <0|1>               until a mover arrived at its start or end, also if a crank drives it. 0.5: until it is half way
 *   still <label>                    a mover must not move
 *   ride <label> progress shot yaw pitch
 *   arrive <label> <0|1>             until something that moves by itself (CyclePause) gets to its start or end
 *   turn <label> <stop>              until a turntable stands at this stop, counted from 0
 *   carrier <label> x y z [tolerance]     until the pivot of a carrier of this line is at the point (20 cm), then goes on at once.
 *                                    If the line has pauses, it waits for one that arrives, so there is the whole pause to step on it
 *   gone <label>                     until a drifter has left, or a mover is hidden at its end
 *   open <label>                     until blinds are open
 *   ready <label>                    until the places of a load area are loaded
 *   power <label>                    gives power to a mechanism, for parts that begin behind the lever that does it.
 *                                    Anything that can be switched: movers, turntables, carrier lines, blinds, lamps. A relay gets all its signals
 *   send <label>                     lets something move to its end, for parts that begin behind the lever that calls it
 *   train <label> <part>             until a maglev train has passed this part of its way, in either direction. 0 and 1: stands at that station, doors open
 *   expect <label>                   a light sphere must be awake and be the place to return to. None: no sphere yet
 *   blocked x y [jump]               walk there, but something has to be in the way, also when jumping
 *   at x y floor                     the player has to be there now
 *   view yaw tolerance               the player has to look in this direction now, for example after a fall
 *   fall x y [label] [sphere|zone|ledge]   walk there and fall, the player has to come back to the last sphere, to the place of this fall zone or to the last ledge.
 *                                    With the last word it has to be that one, otherwise the one the rule takes, see AStratumCharacterBase::FindReturn
 *   light                            back to the last light sphere, as from the menu. That is no fall
 *   linear <name> <yaw> <pitch>      the picture as the light of the scene, before exposure and colors, as <name>.exr. For Tools/Editor/build_menu_pictures.py
 *   unsaved <0|1> [name]             whether the last save could not be written. With a name, a picture of the menu, which has to say so
 *   earlier <0|1>                    whether there is a game from before the player started over
 *   over, back                       starts over, or brings the game from before back. Both restart the map, so nothing can come after them. See Tools/run_over_check.sh
 *   teleport x y <0|1> floor [trigger]   VR only: teleport there. 0 means it has to be refused. Aims with the stick, or with the trigger
 *   act name right forward seconds yaw pitch [jump after]     moves without turning, then takes a picture while still moving.
 *                                    Sprints if the name starts with it
 *   card name                        the card at the end of the demo has to open and to ignore all input for 2 s, also what is held
 *                                    beyond that. Takes a picture and closes it
 *   sprint x y [floor]               like walk, with the sprint button held
 *   calm <0|1>                       "Calm rides" for the rest of this run. Settings are never saved here
 *   run <hold|toggle|always|stick>   what makes the player run from here on, see EStratumRunStyle. Every run begins with hold
 *   pace x y <none|hold|tap|twice|push> <flat> <vr>     walk there without the sprint button, with it held, after one or two taps on it, or with the right stick pushed forward.
 *                                    After the first second it has to be this speed (cm/s)
 *   edges <0|1>                      whether the edges of the view have become darker since the last `calm`, like on a fast ride with "Calm rides"
 *   stray x y floor seconds seed     put the player there, then wander at random: walk, sprint, jump, fall, press what is in reach.
 *                                    Fails if the player cannot get away from a spot or falls without end. Tools/run_stray.sh does this everywhere
 *   lamp <0|1>                       press the lamp button if the lamp is not on (1) or off (0) yet. It has to be afterwards
 *   record name seconds              writes what can be heard to a wav file. Needs real time, see Tools/run_sound_check.sh
 *   listen name seconds              the same, but goes on at once, so that it also gets what the next commands do
 *   place x y floor                  put the player there without walking
 *   part x y floor                   a part starts here. -StratumRoutePart=<number> plays only that part, so parts can run side by side
 *   shot name yaw pitch, sleep seconds, cmd console command, done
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
	/** How dark the edges of the view are right now. */
	float GetEdges() const;
	void TickPace();

	bool TickWalk(const FVector2D& Point, float Tolerance, float Amount = 1.f);
	void TickClimb(float DeltaTime);
	void TickStray();
	void TickLeap();
	void TickUse();
	void TickPull();
	void TickTouch();
	/** Also for `throw`. */
	void TickCarry(float DeltaTime);
	void TickStick();
	/** The glove of the right hand is at what it holds, or where the controller is. */
	void CheckGlove(bool bHolds, double MostAskew = 2.0);
	/** Where the knob of a crank was when the hand took it, seen from the middle of the wheel. */
	FVector KnobFrom = FVector::ZeroVector;
	void TickCrank();
	/** Points at something from the flat camera, or with the right hand 25 cm in front of it. */
	void AimAt(const FVector& Point, const FVector& Out) const;
	void CheckFocus(const AActor* Control);
	/** Only on a screen and with pictures of the controls: the hint has to be there if a use would do something, and only then. */
	void CheckHint(const AActor* Control);
	/** The hint needs a moment before it can be read. */
	double GetHintTime() const { return bControlShots && !bVR ? 0.4 : 0.0; }
	void RestHand() const;

	FString Label;
	TArray<FString> Lines;
	TArray<FString> Args;
	FString Report;
	int32 Line = -1;
	int32 Phase = 0;
	/** For letting go of a ladder: whether the player was brought back in the dark. */
	bool bWentDark = false;
	/** For the command `moving`: what was drawn outside, and where it was seen from the player. */
	TArray<TPair<TWeakObjectPtr<UPrimitiveComponent>, FVector>> StillParts;
	int32 Fails = 0;
	bool bVR = false;
	bool bShots = true;
	FName LastHint;
	bool bControlShots = false;
	bool bFlicker = false;
	/** -StratumRouteLamp: every picture without and with the lamp of the player, <name>_off and <name>_on. For Tools/lamp_use.py. */
	bool bLampPairs = false;
	bool bLampBefore = false;
	/** For the command `linear`. */
	TWeakObjectPtr<ASceneCapture2D> Capture;
	/** -StratumRouteFilm=<seconds>: what the player sees while walking, a picture every so often. Not in the time of the other pictures. */
	double FilmEvery = 0.0;
	double NextFilm = 0.0;
	float NearPlane = 10.f;
	double Time = 0.0;
	/** What `listen` records, and until when. */
	FString Listening;
	double ListenUntil = 0.0;
	double StepStart = 0.0;
	double PhaseStart = 0.0;
	double LastProgress = 0.0;
	double BestDistance = 0.0;
	double WalkedDistance = 0.0;
	double TopSpeed = 0.0;
	/** As in the last `run`. */
	FString RunStyle = TEXT("hold");
	double LeastSpeed = UE_BIG_NUMBER;
	/** For `edges`: how dark they were at the last `option`, how dark they got since then, and when that was. */
	float EdgesBefore = 0.f;
	float EdgesMost = 0.f;
	double EdgesSince = 0.0;
	/** Where the feet were before the last jump of `leap`, and how many there were. */
	FVector LeapFrom = FVector::ZeroVector;
	int32 Leaps = 0;
	/** How far the stick is pushed over an edge, so that the body lands on the target and not behind it. */
	float DropPace = 1.f;
	double LowestZ = 0.0;
	double HighestZ = 0.0;
	bool bLeftHolds = false;
	bool bWasRecovering = false;
	bool bWasUsed = false;
	/** For carry and throw: where the hand began, and where the thing was let go. */
	FVector CarryFrom = FVector::ZeroVector;
	FVector LetGoAt = FVector::ZeroVector;
	/** For `pull`: where the handle was at first, and which way it pointed. */
	FVector PullFrom = FVector::ZeroVector;
	/** From the bar of a lever to its axis, when it is taken. */
	FVector PullIn = FVector::ZeroVector;
	bool bPullEnds = false;
	/** When to give up, for steps that know how long they may take. */
	double Deadline = 0.0;
	FVector LastLocation = FVector::ZeroVector;
	FVector Mark = FVector::ZeroVector;
	bool bPulled = false;

	// Wandering at random
	FRandomStream Stray;
	TArray<FStratumDropCheck::FSeed> DropSeeds;
	float StrayYaw = 0.f;
	double StrayTurn = 0.0;
	double StrayJump = 0.0;
	double StrayPress = 0.0;
	double StrayGrounded = 0.0;
	double StrayBack = 0.0;
	bool bStraySprints = false;
	int32 StrayFalls = 0;
};
