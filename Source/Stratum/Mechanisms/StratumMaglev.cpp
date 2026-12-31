#include "Mechanisms/StratumMaglev.h"

#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Player/StratumCharacterBase.h"
#include "Stratum.h"
#include "World/StratumLightSphere.h"
#include "World/StratumLoadArea.h"
#include "World/StratumSound.h"

namespace StratumMaglev
{
	/** A station appears and disappears in small steps behind the glow of the tunnel mouth, so that no single frame gets long. */
	constexpr int32 ActorsPerFrame = 3;

	/** Nobody walks or falls this far in one frame, so the player was put somewhere else. */
	constexpr double JumpDistance = 300.0;
	constexpr double RespawnTolerance = 150.0;

	/** A light sphere this near belongs to the station. */
	constexpr double StationReach = 10000.0;

#if !UE_BUILD_SHIPPING
	TAutoConsoleVariable<float> CVarShow(TEXT("stratum.MaglevShow"), -1.f,
		TEXT("0 to 1 holds every maglev train at this part of its way, with the player inside, for pictures and frame times. -1 lets it go."));
#endif

	/** With everything attached to it: a moving platform of a station has lamps of its own. */
	void Show(AActor& Actor, bool bShow)
	{
		Actor.SetActorHiddenInGame(!bShow);
		TArray<AActor*> Attached;
		Actor.GetAttachedActors(Attached, true, true);
		for (AActor* Child : Attached)
		{
			Child->SetActorHiddenInGame(!bShow);
		}
	}

	void MakeQuiet(UStaticMeshComponent* Mesh)
	{
		Mesh->SetMobility(EComponentMobility::Movable);
		Mesh->SetCollisionProfileName(TEXT("NoCollision"));
		Mesh->SetGenerateOverlapEvents(false);
		Mesh->SetCastShadow(false);
		// A moving mesh would otherwise refresh the distance map of the scene every frame, see "Edge darkening" in docs/DESIGN.md
		Mesh->bAffectDistanceFieldLighting = false;
		Mesh->bAffectDynamicIndirectLighting = false;
	}
}

// --- The ride as a formula -----------------------------------------------------

FStratumRide::FStratumRide(double InLength, double InSpeed, double InAcceleration, double InSoftTime)
	: Length(FMath::Max(InLength, 0.0))
	, Speed(FMath::Max(InSpeed, 1.0))
	, Acceleration(FMath::Max(InAcceleration, 1.0))
	, SoftTime(FMath::Max(InSoftTime, 0.01))
{
	// Start and stop together need Speed * StartTime. On a short way the train doesn't get to full speed.
	if (Speed * (Speed / Acceleration + SoftTime) > Length)
	{
		Speed = FMath::Max(0.5 * Acceleration * (FMath::Sqrt(SoftTime * SoftTime + 4.0 * Length / Acceleration) - SoftTime), 1.0);
	}
	SoftTime = FMath::Min(SoftTime, Speed / Acceleration);
	StartTime = Speed / Acceleration + SoftTime;
}

double FStratumRide::StartDistanceAt(double Time) const
{
	if (Time <= 0.0)
	{
		return 0.0;
	}
	if (Time >= StartTime)
	{
		return Speed * (Time - 0.5 * StartTime);
	}
	if (Time > 0.5 * StartTime)
	{
		// The second half of the start is the first half turned around
		return Speed * (Time - 0.5 * StartTime) + StartDistanceAt(StartTime - Time);
	}
	if (Time <= SoftTime)
	{
		// The acceleration is Acceleration / 2 * (1 - cos(pi * t / SoftTime)), this is its second integral
		const double Pi = UE_DOUBLE_PI;
		return 0.5 * Acceleration * (0.5 * Time * Time + FMath::Square(SoftTime / Pi) * (FMath::Cos(Pi * Time / SoftTime) - 1.0));
	}
	const double Rest = Time - SoftTime;
	return Acceleration * (SoftTime * SoftTime * (0.25 - 1.0 / FMath::Square(UE_DOUBLE_PI)) + 0.5 * SoftTime * Rest + 0.5 * Rest * Rest);
}

double FStratumRide::StartSpeedAt(double Time) const
{
	if (Time <= 0.0)
	{
		return 0.0;
	}
	if (Time >= StartTime)
	{
		return Speed;
	}
	if (Time > 0.5 * StartTime)
	{
		return Speed - StartSpeedAt(StartTime - Time);
	}
	if (Time <= SoftTime)
	{
		return 0.5 * Acceleration * (Time - SoftTime / UE_DOUBLE_PI * FMath::Sin(UE_DOUBLE_PI * Time / SoftTime));
	}
	return Acceleration * (Time - 0.5 * SoftTime);
}

double FStratumRide::GetDistance(double Time) const
{
	const double Duration = GetDuration();
	return Time <= 0.5 * Duration ? StartDistanceAt(Time) : Length - StartDistanceAt(Duration - Time);
}

double FStratumRide::GetSpeed(double Time) const
{
	return StartSpeedAt(FMath::Min(Time, GetDuration() - Time));
}

// --- Setup ---------------------------------------------------------------------

AStratumMaglev::AStratumMaglev()
{
	PrimaryActorTick.bCanEverTick = true;
	// Before the player moves, so that the doors are where he sees them
	PrimaryActorTick.TickGroup = TG_PrePhysics;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	const auto MakeHolder = [this](const TCHAR* Name)
	{
		USceneComponent* Holder = CreateDefaultSubobject<USceneComponent>(Name);
		Holder->SetupAttachment(Root);
		Holder->SetMobility(EComponentMobility::Movable);
		return Holder;
	};
	HolderA = MakeHolder(TEXT("HolderA"));
	HolderB = MakeHolder(TEXT("HolderB"));

	const auto MakeMesh = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* Mesh = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Mesh->SetupAttachment(Root);
		StratumMaglev::MakeQuiet(Mesh);
		return Mesh;
	};
	MouthA = MakeMesh(TEXT("MouthA"));
	MouthB = MakeMesh(TEXT("MouthB"));
	MouthA->SetVisibility(false);
	MouthB->SetVisibility(false);
	DoorBack = MakeMesh(TEXT("DoorBack"));
	DoorFront = MakeMesh(TEXT("DoorFront"));
	DoorBack->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	DoorFront->SetCollisionProfileName(TEXT("BlockAllDynamic"));

	Tunnel = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Tunnel"));
	Tunnel->SetupAttachment(Root);
	StratumMaglev::MakeQuiet(Tunnel);
	FastTunnel = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("FastTunnel"));
	FastTunnel->SetupAttachment(Root);
	StratumMaglev::MakeQuiet(FastTunnel);

#if WITH_EDITORONLY_DATA
	// Where the train stands is game state, so it must not reset when the player walks away.
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumMaglev::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	// Only a preview: the train at station A with the beginning of the tunnel. Station B stays where it was built.
	SetUpMeshes();
	RideLength = Length;
	Place = 0.0;
	PlaceDoors();
	UpdateTunnel();
}

void AStratumMaglev::SetUpMeshes()
{
	Tunnel->ClearInstances();
	Tunnel->SetStaticMesh(TunnelMesh);
	FastTunnel->ClearInstances();
	FastTunnel->SetStaticMesh(FastTunnelMesh);
	ShownPieces = FIntVector(-1);
	MouthA->SetStaticMesh(MouthMesh);
	MouthB->SetStaticMesh(MouthMesh);
	DoorBack->SetStaticMesh(DoorMesh);
	DoorFront->SetStaticMesh(DoorMeshFront ? DoorMeshFront : DoorMesh);
}

void AStratumMaglev::BeginPlay()
{
	Super::BeginPlay();
	SetUpMeshes();
	PrepareStation(false);
	PrepareStation(true);

	const double Between = double(Length) - StationA.TunnelAt - StationB.TunnelAt;
	const double Pieces = Between / TunnelPiece;
	if (!TunnelMesh || Between <= 0.0 || !FMath::IsNearlyEqual(Pieces, FMath::RoundToDouble(Pieces), 0.001))
	{
		UE_LOG(LogStratum, Warning, TEXT("%s: %.0f m between the tunnel mouths should be a multiple of the %.0f m of one piece of tunnel, and it needs a mesh"),
			*GetName(), Between / 100.0, TunnelPiece / 100.0);
	}
	// The tunnel gets longer before the destination comes into sight. From there on the train has to have room to brake.
	const double Brake = FStratumRide(Length, Speed, Acceleration, SoftTime).GetStartDistance();
	if ((StationA.LoadArea || StationB.LoadArea) && DrawDistance + FMath::Min(StationA.TunnelAt, StationB.TunnelAt) < Brake)
	{
		UE_LOG(LogStratum, Warning, TEXT("%s: the train needs %.0f m to brake and cannot wait in the tunnel for a station that is still loading"), *GetName(), Brake / 100.0);
	}
	StandAt(false);
	ShowPower();
}

void AStratumMaglev::ShowPower()
{
	for (const TObjectPtr<AActor>& Lamp : OnlyWithPower)
	{
		if (Lamp)
		{
			Lamp->SetActorHiddenInGame(!bPowered);
		}
	}
}

void AStratumMaglev::PrepareStation(bool bB)
{
	FEnd End = GetEnd(bB);
	const auto IsMovable = [this](const AActor* Actor)
	{
		const USceneComponent* Body = Actor->GetRootComponent();
		if (Body && Body->Mobility == EComponentMobility::Movable)
		{
			return true;
		}
		UE_LOG(LogStratum, Warning, TEXT("%s: %s belongs to a station and has to be Movable"), *GetName(), *Stratum::GetLabel(Actor));
		return false;
	};
	for (const TObjectPtr<AActor>& Actor : End.Station.Scenery)
	{
		if (Actor && IsMovable(Actor))
		{
			Actor->SetActorLocation(Actor->GetActorLocation() - End.Station.Placed, false, nullptr, ETeleportType::TeleportPhysics);
			Actor->AttachToComponent(&End.Holder, FAttachmentTransformRules::KeepWorldTransform);
		}
	}
	for (const TObjectPtr<AActor>& Actor : End.Station.Backdrop)
	{
		if (Actor && !bRealPlaces && !End.Station.Placed.IsNearlyZero() && IsMovable(Actor))
		{
			Actor->SetActorLocation(Actor->GetActorLocation() - End.Station.Placed, false, nullptr, ETeleportType::TeleportPhysics);
		}
	}
	End.NumShown = End.Station.Scenery.Num() + End.Station.Backdrop.Num();
}

AStratumMaglev::FEnd AStratumMaglev::GetEnd(bool bB)
{
	return bB ? FEnd{ StationB, *HolderB, *MouthB, NumShownB } : FEnd{ StationA, *HolderA, *MouthA, NumShownA };
}

// --- Control and save ------------------------------------------------------------

bool AStratumMaglev::ApplyAction(EStratumControlAction Action)
{
	switch (Action)
	{
	case EStratumControlAction::Toggle:			return Leave(!bAtB);
	case EStratumControlAction::MoveToStart:	return Leave(false);
	case EStratumControlAction::MoveToEnd:		return Leave(true);
	case EStratumControlAction::PowerOn:
	case EStratumControlAction::PowerOff:
	{
		const bool bOn = Action == EStratumControlAction::PowerOn;
		if (bPowered == bOn)
		{
			return false;
		}
		bPowered = bOn;
		ShowPower();
		Stratum::Track(this, TEXT("Power"), FString::Printf(TEXT("%s %s"), *Stratum::GetLabel(this), bOn ? TEXT("on") : TEXT("off")));
		UStratumProgress::RequestSave(this);
		return true;
	}
	}
	return false;
}

bool AStratumMaglev::CanApply(EStratumControlAction Action) const
{
	switch (Action)
	{
	case EStratumControlAction::PowerOn:	return !bPowered;
	case EStratumControlAction::PowerOff:	return bPowered;
	default:								return bPowered && Phase == EPhase::Standing;
	}
}

void AStratumMaglev::SaveState(FStratumActorState& Out) const
{
	// The player continues at the last light sphere, so what counts is the station that was there when he touched it.
	const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	const AStratumLightSphere* Sphere = Progress ? Progress->GetLastSphere() : nullptr;
	Out.bOn = Sphere == LastSphere.Get() ? bSphereAtB : bAtB;
	Out.bPowered = bPowered;
}

void AStratumMaglev::LoadState(const FStratumActorState& In)
{
	bPowered = In.bPowered;
	ShowPower();
	StandAt(In.bOn);
	if (!bPowered)
	{
		ShowPower();		// the station it stands at was shown with all its lamps
	}
}

void AStratumMaglev::StartNear(const FVector& Location)
{
	const FVector PlaceOfB = GetActorTransform().TransformPosition(StationB.Placed);
	if (bRealPlaces && FVector::DistSquared(Location, PlaceOfB) < FVector::DistSquared(Location, GetActorLocation()))
	{
		// The player can only have come here by train
		bPowered = true;
		ShowPower();
		StandAt(true);
	}
}

void AStratumMaglev::StandAt(bool bB)
{
	bCalledOff |= Phase == EPhase::Closing || Phase == EPhase::Riding;
	Phase = EPhase::Standing;
	bAtB = bToB = bB;
	RideLength = Length;
	SetLoop(RideLoop, RideSound, Root, RideVolume, false);
	SetLoop(DoorLoop, DoorSound, DoorBack, 1.f, false);
	SetSolid(!bB, false);
	SetPlace(bB ? RideLength : 0.0, true);
	SetSolid(bB, true);
	ShowBehind(!bB, false);
	ShowBehind(bB, true);
	Request(!bB, false);
	Request(bB, true);
	bDoorsMove = false;
	DoorsOpen = 1.f;
	PlaceDoors();
}

const APawn* AStratumMaglev::GetPassenger() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	return PC ? PC->GetPawn() : nullptr;
}

bool AStratumMaglev::IsPassengerIn(const FBox& Box) const
{
	const APawn* Pawn = GetPassenger();
	return Pawn && Box.IsInsideOrOn(GetActorTransform().InverseTransformPosition(Pawn->GetActorLocation()));
}

void AStratumMaglev::WatchPassenger()
{
	const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	const AStratumLightSphere* Sphere = Progress ? Progress->GetLastSphere() : nullptr;
	if (Sphere != LastSphere.Get())
	{
		LastSphere = Sphere;
		// Whoever walks all the way back after the end finds the train at the station it once left from. Nobody could call it.
		const FVector Other = GetActorLocation() + GetActorTransform().TransformVectorNoScale((StationB.Placed - StationA.Placed) * (bCabinB ? -1.0 : 1.0));
		if (bRealPlaces && Sphere && Phase == EPhase::Standing && !IsPassengerIn(Cabin)
			&& FVector::DistSquared(Sphere->GetActorLocation(), Other) < FMath::Square(StratumMaglev::StationReach))
		{
			UE_LOG(LogStratum, Log, TEXT("%s waits at station %s, the player walked there"), *GetName(), bAtB ? TEXT("A") : TEXT("B"));
			StandAt(!bAtB);
		}
		bSphereAtB = bAtB;
	}

	const APawn* Pawn = GetPassenger();
	if (!Pawn)
	{
		bPassengerSeen = false;
		return;
	}
	const FVector Now = Pawn->GetActorLocation();
	const bool bJumped = bPassengerSeen && FVector::Dist(Now, PassengerWas) > StratumMaglev::JumpDistance;
	PassengerWas = Now;
	bPassengerSeen = true;

	FTransform Respawn;
	if (bJumped && (Phase != EPhase::Standing || bAtB != bSphereAtB) && Progress && Progress->GetRespawn(Respawn)
		&& FVector::Dist(Now, Respawn.GetLocation()) < StratumMaglev::RespawnTolerance && !IsPassengerIn(Cabin))
	{
		UE_LOG(LogStratum, Log, TEXT("%s goes back to station %s, where the player came back"), *GetName(), bSphereAtB ? TEXT("B") : TEXT("A"));
		StandAt(bSphereAtB);
	}
}

// --- The ride ----------------------------------------------------------------------

bool AStratumMaglev::Leave(bool bWantB)
{
	if (!bPowered)
	{
		UE_LOG(LogStratum, Log, TEXT("%s has no power"), *GetName());
		bCalledOff = true;
		return false;
	}
	if (Phase != EPhase::Standing)
	{
		return false;
	}
	if (bWantB == bAtB)
	{
		return true;
	}
	if (!IsPassengerIn(Cabin))
	{
		UE_LOG(LogStratum, Log, TEXT("%s waits, the player is not inside"), *GetName());
		bCalledOff = true;
		return false;
	}
	bCalledOff = false;
	bToB = bWantB;
	Phase = EPhase::Closing;
	Stratum::Track(this, TEXT("Maglev"), FString::Printf(TEXT("%s to %s"), *Stratum::GetLabel(this), bToB ? TEXT("B") : TEXT("A")));
	return true;
}

void AStratumMaglev::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
#if !UE_BUILD_SHIPPING
	if (TickShow())
	{
		return;
	}
#endif
	WatchPassenger();
	switch (Phase)
	{
	case EPhase::Standing:
		MoveDoors(true, DeltaSeconds);
		break;
	case EPhase::Closing:
		TickClosing(DeltaSeconds);
		break;
	case EPhase::Riding:
		TickRide(DeltaSeconds);
		break;
	case EPhase::Arrived:
		PauseLeft -= DeltaSeconds;
		if (PauseLeft <= 0.0)
		{
			Phase = EPhase::Standing;
		}
		break;
	}
}

void AStratumMaglev::TickClosing(float DeltaSeconds)
{
	const bool bInside = IsPassengerIn(Cabin);
	const bool bInDoorway = IsPassengerIn(Doorway);
	if (!bInside && !bInDoorway)
	{
		// He got out again. The doors open and the train stays.
		Phase = EPhase::Standing;
		bCalledOff = true;
		return;
	}
	MoveDoors(bInDoorway, DeltaSeconds);
	if (DoorsOpen <= 0.f && bInside && !bInDoorway)
	{
		// Ends the sound of the doors
		MoveDoors(false, DeltaSeconds);
		Depart();
	}
}

void AStratumMaglev::Depart()
{
	RideLength = Length;
	Ride = FStratumRide(Length, Speed, Acceleration, SoftTime);
	RideTime = 0.0;
	Phase = EPhase::Riding;
	SetSolid(bAtB, false);
	ShowBehind(bAtB, false);
	Request(bToB, true);
	PlayOnce(DepartSound, FVector::ZeroVector);
	SetLoop(RideLoop, RideSound, Root, RideVolume, true);
	UE_LOG(LogStratum, Log, TEXT("%s leaves for station %s, %.0f m in %.1f s"), *GetName(), bToB ? TEXT("B") : TEXT("A"), Length / 100.0, Ride.GetDuration());
}

void AStratumMaglev::TickRide(float DeltaSeconds)
{
	RideTime += DeltaSeconds;

	const FStratumMaglevStation& Goal = bToB ? StationB : StationA;
	if (Goal.LoadArea && !Goal.LoadArea->IsReady() && Ride.Length - Ride.GetDistance(RideTime) - Goal.TunnelAt < DrawDistance)
	{
		// The tunnel looks the same everywhere, so nobody sees one more piece of it. The train is far from braking here.
		Ride.Length += TunnelPiece;
		RideLength += TunnelPiece;
	}

	if (RideTime >= Ride.GetDuration())
	{
		bAtB = bToB;
		RideLength = Length;
		SetPlace(bAtB ? RideLength : 0.0, true);
		SetSolid(bAtB, true);
		ShowBehind(bAtB, true);
		SetLoop(RideLoop, RideSound, Root, RideVolume, false);
		PlayOnce(ArriveSound, FVector::ZeroVector);
		PauseLeft = ArrivalPause;
		Phase = EPhase::Arrived;
		UE_LOG(LogStratum, Log, TEXT("%s arrived at station %s after %.1f s"), *GetName(), bAtB ? TEXT("B") : TEXT("A"), RideTime);
		return;
	}

	const double Travelled = Ride.GetDistance(RideTime);
	SetPlace(bToB ? Travelled : RideLength - Travelled, false);
	if (RideLoop)
	{
		const float Share = FMath::Clamp(float(Ride.GetSpeed(RideTime) / Ride.Speed), 0.f, 1.f);
		const float Fast = GetFastShare();
		RideLoop->SetVolumeMultiplier(RideVolume * FMath::Lerp(0.15f, 1.f, Share) * FMath::Lerp(1.f, 1.3f, Fast));
		RideLoop->SetPitchMultiplier(FMath::Lerp(0.7f, 1.1f, Share) * FMath::Lerp(1.f, 1.5f, Fast));
	}
}

// --- What is outside -----------------------------------------------------------------

void AStratumMaglev::MoveOn(bool bB)
{
	if (!bRealPlaces || bCabinB == bB)
	{
		return;
	}
	bCabinB = bB;
	// Asked before anything moves
	const bool bTakesPassenger = IsPassengerIn(Cabin);
	const FVector Way = GetActorTransform().TransformVectorNoScale((StationB.Placed - StationA.Placed) * (bB ? 1.0 : -1.0));
	SetActorLocation(GetActorLocation() + Way, false, nullptr, ETeleportType::TeleportPhysics);

	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (AStratumCharacterBase* Body = PC && bTakesPassenger ? Cast<AStratumCharacterBase>(PC->GetPawn()) : nullptr)
	{
		Body->ShiftBy(Way);
		PassengerWas = Body->GetActorLocation();
		UE_LOG(LogStratum, Log, TEXT("%s goes on with the player from the cabin at station %s to the one at %s, %.1f km"),
			*GetName(), bB ? TEXT("A") : TEXT("B"), bB ? TEXT("B") : TEXT("A"), Way.Size() / 100000.0);
	}
}

void AStratumMaglev::SetPlace(double NewPlace, bool bAtOnce)
{
	Place = NewPlace;
	// During a ride only towards its goal: the tunnel may get longer while the station is loading, and with it the middle moves
	const bool bBeyondMiddle = Place - StationA.TunnelAt > 0.5 * (RideLength - StationA.TunnelAt - StationB.TunnelAt);
	if (Phase != EPhase::Riding || bBeyondMiddle == bToB)
	{
		MoveOn(bBeyondMiddle);
	}
	UpdateEnd(false, -Place, Place - StationA.TunnelAt, bAtOnce);
	UpdateEnd(true, RideLength - Place, RideLength - StationB.TunnelAt - Place, bAtOnce);
	UpdateTunnel();
}

void AStratumMaglev::UpdateEnd(bool bB, double Dock, double ToMouth, bool bAtOnce)
{
	FEnd End = GetEnd(bB);
	const TArray<TObjectPtr<AActor>>& Scenery = End.Station.Scenery;
	const TArray<TObjectPtr<AActor>>& Backdrop = End.Station.Backdrop;
	const int32 Num = Scenery.Num() + Backdrop.Num();

	const bool bShow = ToMouth < RevealDistance;
	const int32 Goal = bShow ? Num : 0;
	const int32 Before = End.NumShown;
	for (int32 Left = bAtOnce ? Num : StratumMaglev::ActorsPerFrame; Left > 0 && End.NumShown != Goal; --Left)
	{
		const int32 Index = bShow ? End.NumShown++ : --End.NumShown;
		if (AActor* Actor = Index < Scenery.Num() ? Scenery[Index].Get() : Backdrop[Index - Scenery.Num()].Get())
		{
			StratumMaglev::Show(*Actor, bShow);
		}
	}
	if (Before > 0 && End.NumShown == 0)
	{
		Request(bB, false);
	}
	// Also once when it is hidden: its sounds go on, and they must not lie around the station where the train stands
	if (End.NumShown > 0 || bAtOnce)
	{
		End.Holder.SetRelativeLocation(FVector(bToMinusX ? -Dock : Dock, 0.0, 0.0));
	}

	// From far away the way out of the tunnel is only a small glow that slowly gets brighter
	const bool bMouth = ToMouth > 0.0 && ToMouth < DrawDistance && End.NumShown < Num;
	End.Mouth.SetVisibility(bMouth);
	if (bMouth)
	{
		const double Open = 1.0 - FMath::SmoothStep(double(RevealDistance), double(DrawDistance), ToMouth);
		const double MouthAt = Dock + (bB ? -End.Station.TunnelAt : End.Station.TunnelAt);
		End.Mouth.SetRelativeLocation(FVector(bToMinusX ? -MouthAt : MouthAt, 0.0, 0.0));
		End.Mouth.SetCustomPrimitiveDataVector4(0, FVector4(End.Station.Glow.R, End.Station.Glow.G, End.Station.Glow.B, Open));
	}
}

int32 AStratumMaglev::GetNumPieces(double WholeLength) const
{
	return FMath::Max(FMath::RoundToInt32((WholeLength - StationA.TunnelAt - StationB.TunnelAt) / TunnelPiece), 0);
}

int32 AStratumMaglev::GetFirstFastPiece() const
{
	const int32 Pieces = GetNumPieces(Length);
	if (!FastTunnelMesh || FastPieces <= 0)
	{
		return MAX_int32;
	}
	// Pieces that were added while the goal was loading lie at the goal
	return FMath::Max(Pieces - FastPieces, 0) / 2 + (bToB ? 0 : GetNumPieces(RideLength) - Pieces);
}

FVector AStratumMaglev::GetPassingSpeed() const
{
	if (Phase != EPhase::Riding)
	{
		return FVector::ZeroVector;
	}
	// See UpdateEnd: on the way to B everything comes from +X, unless B is along -X
	const double Along = Ride.GetSpeed(RideTime) * (bToB == bToMinusX ? 1.0 : -1.0);
	return GetActorTransform().TransformVectorNoScale(FVector(Along, 0.0, 0.0));
}

float AStratumMaglev::GetFastShare() const
{
	const int32 First = GetFirstFastPiece();
	if (First == MAX_int32)
	{
		return 0.f;
	}
	const double In = (Place - StationA.TunnelAt) / TunnelPiece - First;
	return FMath::SmoothStep(0.f, 1.f, static_cast<float>(FMath::Min(In, FastPieces - In)));
}

void AStratumMaglev::UpdateTunnel()
{
	if (!TunnelMesh || TunnelPiece <= 0.f)
	{
		return;
	}
	// Seen from the train. Only the pieces around it exist, and they only change when one comes or goes.
	const double Start = StationA.TunnelAt - Place;
	const int32 Pieces = GetNumPieces(RideLength);
	const int32 First = FMath::Clamp(FMath::FloorToInt32((-DrawDistance - Start) / TunnelPiece), 0, Pieces);
	const int32 End = FMath::Clamp(FMath::FloorToInt32((DrawDistance - Start) / TunnelPiece) + 1, First, Pieces);
	for (UInstancedStaticMeshComponent* Part : { Tunnel.Get(), FastTunnel.Get() })
	{
		Part->SetRelativeLocation(FVector(bToMinusX ? -Start : Start, 0.0, 0.0));
	}

	const int32 FirstFast = GetFirstFastPiece();
	const FIntVector Wanted(First, End, FirstFast);
	if (Wanted == ShownPieces)
	{
		return;
	}
	ShownPieces = Wanted;
	TArray<FTransform> Slow;
	TArray<FTransform> Fast;
	for (int32 i = First; i < End; ++i)
	{
		const bool bFast = i >= FirstFast && i - FirstFast < FastPieces;
		// A piece begins at its origin and goes along +X, also when the way goes along -X
		(bFast ? Fast : Slow).Emplace(FVector((bToMinusX ? -(i + 1.0) : double(i)) * TunnelPiece, 0.0, 0.0));
	}
	Tunnel->ClearInstances();
	Tunnel->AddInstances(Slow, false);
	FastTunnel->ClearInstances();
	FastTunnel->AddInstances(Fast, false);
}

void AStratumMaglev::SetSolid(bool bB, bool bSolid)
{
	for (const TObjectPtr<AActor>& Actor : (bB ? StationB : StationA).Scenery)
	{
		if (Actor)
		{
			Actor->SetActorEnableCollision(bSolid);
		}
	}
}

void AStratumMaglev::ShowBehind(bool bB, bool bShow)
{
	for (const TObjectPtr<AActor>& Actor : (bB ? StationB : StationA).Behind)
	{
		if (Actor)
		{
			StratumMaglev::Show(*Actor, bShow);
		}
	}
}

void AStratumMaglev::Request(bool bB, bool bOn)
{
	if (AStratumLoadArea* Area = (bB ? StationB : StationA).LoadArea)
	{
		Area->Request(this, bOn);
	}
}

// --- Doors and sound -------------------------------------------------------------------

void AStratumMaglev::MoveDoors(bool bOpen, float DeltaSeconds)
{
	const float Goal = bOpen ? 1.f : 0.f;
	if (DoorsOpen == Goal)
	{
		if (bDoorsMove)
		{
			bDoorsMove = false;
			SetLoop(DoorLoop, DoorSound, DoorBack, 1.f, false);
			PlayOnce(DoorStopSound, DoorPlace);
		}
		return;
	}
	if (!bDoorsMove)
	{
		bDoorsMove = true;
		SetLoop(DoorLoop, DoorSound, DoorBack, 1.f, true);
	}
	DoorsOpen = FMath::FInterpConstantTo(DoorsOpen, Goal, DeltaSeconds, 1.f / DoorTime);
	PlaceDoors();
}

void AStratumMaglev::PlaceDoors()
{
	const double Shift = FMath::SmoothStep(0.0, 1.0, double(DoorsOpen)) * DoorTravel;
	DoorBack->SetRelativeLocation(DoorPlace - FVector(Shift, 0.0, 0.0));
	DoorFront->SetRelativeLocationAndRotation(DoorPlace + FVector(Shift, 0.0, 0.0), FRotator(0.0, 180.0, 0.0));
}

void AStratumMaglev::PlayOnce(FName Sound, const FVector& Offset) const
{
	if (!Sound.IsNone())
	{
		Stratum::PlaySound(this, *Sound.ToString(), GetActorTransform().TransformPosition(Offset), 1.f, 1.f, SoundRadius);
	}
}

void AStratumMaglev::SetLoop(TObjectPtr<UAudioComponent>& Loop, FName Sound, USceneComponent* Parent, float Volume, bool bOn)
{
	if (!bOn)
	{
		if (Loop)
		{
			Loop->FadeOut(0.3f, 0.f);
		}
	}
	else if (Loop)
	{
		Loop->FadeIn(0.1f);
	}
	else if (!Sound.IsNone())
	{
		Loop = Stratum::SpawnLoop(*Sound.ToString(), Parent, Volume, SoundRadius);
	}
}

// --- For pictures and measurements --------------------------------------------------------

#if !UE_BUILD_SHIPPING
bool AStratumMaglev::TickShow()
{
	const float Show = StratumMaglev::CVarShow.GetValueOnGameThread();
	if (Show < 0.f)
	{
		if (bHeld)
		{
			bHeld = false;
			StandAt(bAtB);
		}
		return false;
	}
	if (!bHeld)
	{
		bHeld = true;
		StandAt(bAtB);
		// No longer Standing, so that the lever does nothing
		Phase = EPhase::Arrived;
		SetSolid(bAtB, false);
		DoorsOpen = 0.f;
		PlaceDoors();
	}
	SetPlace(FMath::Clamp(double(Show), 0.0, 1.0) * RideLength, true);

	// The station is not solid now, so nobody may stand there
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (AStratumCharacterBase* Body = PC ? Cast<AStratumCharacterBase>(PC->GetPawn()) : nullptr; Body && Body->HasActorBegunPlay() && !IsPassengerIn(Cabin))
	{
		Body->PlaceBody(GetActorTransform().TransformPosition(FVector(-250.0, 0.0, 92.0)), GetActorRotation().Yaw);
	}
	return true;
}
#endif
