#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumMaglev.generated.h"

class APawn;
class AStratumLightSphere;
class AStratumLoadArea;
class UAudioComponent;
class UInstancedStaticMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

/**
 * How far a ride has come after some time: soft start, constant speed, soft stop. Closed formulas, so the frame rate has no influence.
 * The acceleration itself also fades in and out (over `SoftTime`), because a sudden push is what makes people sick in VR.
 */
struct FStratumRide
{
	FStratumRide() = default;
	FStratumRide(double InLength, double InSpeed, double InAcceleration, double InSoftTime);

	double GetDuration() const { return Speed > 0.0 ? Length / Speed + StartTime : 0.0; }
	double GetDistance(double Time) const;
	double GetSpeed(double Time) const;

	/** Needed to get to full speed, and again to stop. */
	double GetStartDistance() const { return 0.5 * Speed * StartTime; }

	/** May grow during the ride, as long as the train doesn't brake yet. */
	double Length = 0.0;
	double Speed = 0.0;

private:
	/** Distance and speed as if the ride had no end. */
	double StartDistanceAt(double Time) const;
	double StartSpeedAt(double Time) const;

	double Acceleration = 0.0;
	double SoftTime = 0.0;
	double StartTime = 0.0;
};

/** One end of the line, with everything that can be seen from there. */
USTRUCT(BlueprintType)
struct FStratumMaglevStation
{
	GENERATED_BODY()

	/** Moves past the train: platform, hall, the wall with the tunnel mouth, lights. Everything has to be Movable. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Station")
	TArray<TObjectPtr<AActor>> Scenery;

	/** So far away that it doesn't have to move. Only hidden together with the station. Has to be Movable if `Placed` is not zero. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Station")
	TArray<TObjectPtr<AActor>> Backdrop;

	/** Behind the closed doors of the station, so nobody sees it come and go: only visible while the train stands here. Does not move, and always solid. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Station")
	TArray<TObjectPtr<AActor>> Behind;

	/** Where the station was built, compared to the train of this actor. Keeps two stations apart. See bRealPlaces. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Station")
	FVector Placed = FVector::ZeroVector;

	/** Way from the standing train to the tunnel mouth. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Station", meta = (ClampMin = "0", Units = "cm"))
	float TunnelAt = 6000.f;

	/** Average color of the view out of the tunnel. That is all there is to see of the station from far away. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Station")
	FLinearColor Glow = FLinearColor::Black;

	/** Optional. Loaded when a ride to this station starts. The tunnel goes on until it is ready. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Station")
	TObjectPtr<AStratumLoadArea> LoadArea;
};

/**
 * A maglev train between two stations. The train stands still in the world for the whole ride, everything outside moves past it:
 * so the player can stand and walk inside like on any other floor, and in VR the cabin is a calm frame around the view.
 *
 * The actor's origin is the middle of the cabin floor, X points from station A to station B. The cabin itself is ordinary static scenery.
 * This actor has the doors, the tunnel (one piece, repeated) and the way: the distance from A is all the state there is.
 * With bToMinusX station B lies along -X instead, so that the train really goes where the map says.
 * A station shows only while its tunnel mouth is near. Both stations share the same place, so the one at which the train stands is always the
 * one the player finds, and nobody can be left behind.
 *
 * It leaves by its control inside (any action of IStratumSwitchable), only while the player is inside and the doorway is free.
 */
UCLASS()
class STRATUM_API AStratumMaglev : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumMaglev();

	/** From A to B. The tunnel takes what the stations leave (their TunnelAt), that should be a multiple of TunnelPiece. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Maglev", meta = (ClampMin = "1", Units = "cm"))
	float Length = 144000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Maglev", meta = (ClampMin = "1", Units = "CentimetersPerSecond"))
	float Speed = 2500.f;

	/** Highest acceleration, in cm/s². 100 is about a tenth of gravity. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Maglev", meta = (ClampMin = "1"))
	float Acceleration = 100.f;

	/** Time in which the acceleration fades in and out. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Maglev", meta = (ClampMin = "0.1", Units = "s"))
	float SoftTime = 4.f;

	/** Without power the lever does nothing. A running train still arrives. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Maglev")
	bool bPowered = true;

	/** Lamps in the cabins and at the first station that stay dark without power. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Maglev")
	TArray<TObjectPtr<AActor>> OnlyWithPower;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Stations")
	FStratumMaglevStation StationA;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Stations")
	FStratumMaglevStation StationB;

	/**
	 * Both stations are where they were built, and there is a cabin at each of them: `Placed` is the way from this actor to the one of station B.
	 * In the middle of the tunnel, where nothing else can be seen, the player goes from the same point of one cabin to the same point of the other.
	 * Off: everything of station B comes to the only cabin.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Stations")
	bool bRealPlaces = false;

	/** Closer than this to its tunnel mouth, a station is really there. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Stations", meta = (ClampMin = "0", Units = "cm"))
	float RevealDistance = 35000.f;

	/** The tunnel is drawn this far in both directions, and the glow of its mouth appears here. The tunnel material has to be black at this distance. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tunnel", meta = (ClampMin = "0", Units = "cm"))
	float DrawDistance = 70000.f;

	/** Starts at the origin and goes TunnelPiece along +X. Both ends have to fit together. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tunnel")
	TObjectPtr<UStaticMesh> TunnelMesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tunnel", meta = (ClampMin = "100", Units = "cm"))
	float TunnelPiece = 12000.f;

	/** Station B is along -X: everything outside passes the other way. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Maglev")
	bool bToMinusX = false;

	/**
	 * The middle pieces of the tunnel. These seconds stand for as many kilometers as lie between the stations. What passes in this mesh shows the speed, but
	 * calmly, or it could make a player sick: about one large thing per second. It has to repeat with every piece, because the player changes cabins here.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tunnel")
	TObjectPtr<UStaticMesh> FastTunnelMesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tunnel", meta = (ClampMin = "0"))
	int32 FastPieces = 0;

	/** Closes the mouth of the tunnel in the distance. Custom primitive data: 0 to 2 are the glow, 3 is how much of it shows. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tunnel")
	TObjectPtr<UStaticMesh> MouthMesh;

	/** One of the two halves: the origin is at the edge in the middle of the doorway, the mesh goes along -X and looks the same from both sides. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Doors")
	TObjectPtr<UStaticMesh> DoorMesh;

	/** The other half, in the same coordinates before it is turned around. Without it both halves show the same rust, like a picture and its mirror. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Doors")
	TObjectPtr<UStaticMesh> DoorMeshFront;

	/** Middle of the doorway, on the floor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Doors")
	FVector DoorPlace = FVector(0.f, -170.f, 0.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Doors", meta = (Units = "cm"))
	float DoorTravel = 80.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Doors", meta = (ClampMin = "0.1", Units = "s"))
	float DoorTime = 1.8f;

	/** Between the stop of the train and the doors. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Doors", meta = (ClampMin = "0", Units = "s"))
	float ArrivalPause = 0.8f;

	/** Whose middle is in here counts as inside. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Doors")
	FBox Cabin = FBox(FVector(-380.f, -150.f, -50.f), FVector(380.f, 150.f, 260.f));

	/** Whose middle is in here stands in the way of the doors. They open again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Doors")
	FBox Doorway = FBox(FVector(-120.f, -222.f, -50.f), FVector(120.f, -120.f, 260.f));

	/** Heard during the ride, louder and higher with speed. Names as in Stratum::PlaySound, none is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName RideSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float RideVolume = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName DepartSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName ArriveSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName DoorSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName DoorStopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (Units = "cm"))
	float SoundRadius = 4000.f;

	/** 0 at station A, 1 at station B. */
	UFUNCTION(BlueprintPure, Category = "Maglev")
	float GetProgress() const { return RideLength > 0.0 ? float(Place / RideLength) : 0.f; }

	UFUNCTION(BlueprintPure, Category = "Maglev")
	bool IsRiding() const { return Phase == EPhase::Riding; }

	/** Where the current ride goes, or the last one went. */
	UFUNCTION(BlueprintPure, Category = "Maglev")
	bool IsHeadingToB() const { return bToB; }

	/** Whether the player is in the cabin. */
	bool HasPassenger() const { return IsPassengerIn(Cabin); }

	/** How fast everything outside passes, in the world. The train itself stands still. */
	FVector GetPassingSpeed() const;

	/** 0 at the usual speed, 1 in the fast part. It takes one piece of tunnel to get there. */
	float GetFastShare() const;

	/** True once the doors are open, so that the player can get out. */
	UFUNCTION(BlueprintPure, Category = "Maglev")
	bool IsOpenAt(bool bAtStationB) const { return Phase == EPhase::Standing && bAtB == bAtStationB && DoorsOpen >= 1.f; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual bool WasCalledOff() const override { return bCalledOff; }
	/** For a test that begins at a light sphere: stands at the upper station if that is closer. */
	void StartNear(const FVector& Location);

	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Maglev")
	TObjectPtr<USceneComponent> Root;

	/** Everything of a station hangs here, so moving it is one call. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Maglev")
	TObjectPtr<USceneComponent> HolderA;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Maglev")
	TObjectPtr<USceneComponent> HolderB;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Maglev")
	TObjectPtr<UStaticMeshComponent> MouthA;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Maglev")
	TObjectPtr<UStaticMeshComponent> MouthB;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Maglev")
	TObjectPtr<UInstancedStaticMeshComponent> Tunnel;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Maglev")
	TObjectPtr<UInstancedStaticMeshComponent> FastTunnel;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Maglev")
	TObjectPtr<UStaticMeshComponent> DoorBack;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Maglev")
	TObjectPtr<UStaticMeshComponent> DoorFront;

private:
	enum class EPhase : uint8
	{
		Standing,	// doors open
		Closing,	// the lever was pulled, waits until nobody is in the doorway
		Riding,
		Arrived		// stands, doors still closed
	};

	/** The parts of a station that belong together at runtime. */
	struct FEnd
	{
		const FStratumMaglevStation& Station;
		USceneComponent& Holder;
		UStaticMeshComponent& Mouth;
		int32& NumShown;
	};
	FEnd GetEnd(bool bB);

	bool Leave(bool bWantB);
	void Depart();
	void TickClosing(float DeltaSeconds);
	void TickRide(float DeltaSeconds);

	/** Everything as if the train had always been here: doors open, no sound. */
	void StandAt(bool bB);

	/** Lets everything outside show the train at this distance from A. `bAtOnce`: don't spread the work over some frames. */
	void SetPlace(double NewPlace, bool bAtOnce);
	void UpdateEnd(bool bB, double Dock, double ToMouth, bool bAtOnce);
	void UpdateTunnel();
	/** All pieces of tunnel, and the first fast one. */
	int32 GetNumPieces(double WholeLength) const;
	int32 GetFirstFastPiece() const;
	/** Takes this actor, everything that hangs on it and the passenger to the cabin of the other station. Only with bRealPlaces. */
	void MoveOn(bool bB);
	void SetSolid(bool bB, bool bSolid);
	void ShowBehind(bool bB, bool bShow);
	void ShowPower();
	void Request(bool bB, bool bOn);

	void PrepareStation(bool bB);
	void SetUpMeshes();

	void MoveDoors(bool bOpen, float DeltaSeconds);
	void PlaceDoors();

	const APawn* GetPassenger() const;
	bool IsPassengerIn(const FBox& Box) const;
	/** Someone who is brought back to the last light sphere has to find the station that was there when they touched it. */
	void WatchPassenger();

	void PlayOnce(FName Sound, const FVector& Offset) const;
	void SetLoop(TObjectPtr<UAudioComponent>& Loop, FName Sound, USceneComponent* Parent, float Volume, bool bOn);

#if !UE_BUILD_SHIPPING
	/** True while the console variable stratum.MaglevShow holds the train at one place. */
	bool TickShow();
	bool bHeld = false;
#endif

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> RideLoop;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> DoorLoop;

	FStratumRide Ride;
	double RideTime = 0.0;
	/** Distance from A. */
	double Place = 0.0;
	/** Length, plus the pieces of tunnel that were added while the destination was loading. */
	double RideLength = 0.0;
	double PauseLeft = 0.0;
	float DoorsOpen = 1.f;
	EPhase Phase = EPhase::Standing;
	/** The last pull of the lever did not lead to the other station. */
	bool bCalledOff = false;
	bool bDoorsMove = false;
	/** The station where the train stands or stood last. */
	bool bAtB = false;
	bool bToB = false;
	/** Which cabin this actor is around. Without bRealPlaces there is only the one at A. */
	bool bCabinB = false;

	/** The pieces of tunnel that exist right now: from, to, first fast one. */
	FIntVector ShownPieces = FIntVector(-1);

	int32 NumShownA = 0;
	int32 NumShownB = 0;

	TWeakObjectPtr<const AStratumLightSphere> LastSphere;
	/** The station at which the last light sphere was touched. */
	bool bSphereAtB = false;
	FVector PassengerWas = FVector::ZeroVector;
	bool bPassengerSeen = false;
};
