#include "Mechanisms/StratumCarrierLine.h"

#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Stratum.h"
#include "World/StratumLoadArea.h"
#include "World/StratumSound.h"

namespace
{
	/** Always between 0 and Length, also for negative values. */
	double WrapDistance(double Distance, double Length)
	{
		if (Length <= 0.0)
		{
			return 0.0;
		}
		const double Rest = FMath::Fmod(Distance, Length);
		return Rest < 0.0 ? Rest + Length : Rest;
	}
}

AStratumCarrierLine::AStratumCarrierLine()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Preview = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Preview"));
	Preview->SetupAttachment(Root);
	Preview->SetMobility(EComponentMobility::Movable);
	Preview->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Preview->bAffectDistanceFieldLighting = false;

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumCarrierLine::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BuildPath();
	BuildStops();
	PutAt(Stops.IsEmpty() ? 0.0 : Stops[0]);

	Preview->SetStaticMesh(CarrierMesh);
	Preview->ClearInstances();
	const UWorld* World = GetWorld();
	if (World && !World->IsGameWorld() && !Corners.IsEmpty())
	{
		TArray<FTransform> Places;
		for (int32 Index = 0; Index < NumCarriers; ++Index)
		{
			Places.Add(GetPlace(CoastBase + Index * GetSpacing()));
		}
		Preview->AddInstances(Places, false);
	}
}

void AStratumCarrierLine::BeginPlay()
{
	Super::BeginPlay();
	Preview->ClearInstances();
	BuildPath();
	BuildStops();
	if (Corners.IsEmpty() || !CarrierMesh)
	{
		UE_LOG(LogStratum, Warning, TEXT("%s needs a mesh and a path with at least three corners"), *GetName());
		SetActorTickEnabled(false);
		return;
	}
	UE_LOG(LogStratum, Log, TEXT("%s: %.0f cm long, a carrier every %.0f cm, %d stops in between"), *GetName(), Length, GetSpacing(), Stops.Num());

	PutAt(Stops.IsEmpty() ? 0.0 : Stops[0]);
	MakeCarriers();
	if (bPowered && !bOnCall)
	{
		Run(GetNow(), CoastBase, true);
	}
	bMoves = bRuns;
	ShowCarriers();
	ShowLamps();
	SetActorTickEnabled(bRuns);
}

// --- The path ----------------------------------------------------------------

void AStratumCarrierLine::BuildPath()
{
	Corners.Reset();
	Length = 0.0;
	Bounds = FBox(ForceInit);

	TArray<FVector> Points;
	for (const FVector& Point : Path)
	{
		if (Points.IsEmpty() || !Point.Equals(Points.Last(), 1.0))
		{
			Points.Add(Point);
		}
	}
	while (Points.Num() > 1 && Points.Last().Equals(Points[0], 1.0))
	{
		Points.Pop();
	}
	const int32 Num = Points.Num();
	if (Num < 3)
	{
		return;
	}

	Corners.SetNum(Num);
	for (int32 Index = 0; Index < Num; ++Index)
	{
		FCorner& Corner = Corners[Index];
		const FVector Way = Points[(Index + 1) % Num] - Points[Index];
		Corner.At = Points[Index];
		Corner.From = Length;
		Corner.Side = Way.Size();
		Corner.Out = Way / Corner.Side;
		Length += Corner.Side;
		Bounds += Corner.At;
	}

	for (int32 Index = 0; Index < Num; ++Index)
	{
		const FCorner& Last = Corners[(Index + Num - 1) % Num];
		FCorner& Corner = Corners[Index];
		const double Cos = FMath::Clamp(FVector::DotProduct(Last.Out, Corner.Out), -1.0, 1.0);
		Corner.Angle = FMath::Acos(Cos);
		Corner.Axis = FVector::CrossProduct(Last.Out, Corner.Out).GetSafeNormal();
		if (Corner.Axis.IsZero())
		{
			// Straight on, or back the same way. Neither can be rounded.
			Corner.Angle = 0.0;
			continue;
		}
		const double Tan = FMath::Tan(0.5 * Corner.Angle);
		Corner.Cut = FMath::Min3(CornerRadius * Tan, 0.5 * Last.Side, 0.5 * Corner.Side);
		Corner.Radius = Corner.Cut / Tan;
		const FVector Begin = Corner.At - Last.Out * Corner.Cut;
		Corner.Center = Begin + (Corner.Out - Last.Out * Cos).GetSafeNormal() * Corner.Radius;
		Corner.Spoke = Begin - Corner.Center;
	}

	// The first straight part shows the mesh as it is. From there the turns add up.
	for (int32 Index = 1; Index < Num; ++Index)
	{
		Corners[Index].Before = Corners[Index - 1].Behind;
		Corners[Index].Behind = FQuat(Corners[Index].Axis, Corners[Index].Angle) * Corners[Index].Before;
	}
	Corners[0].Before = FQuat(Corners[0].Axis, -Corners[0].Angle);
}

FTransform AStratumCarrierLine::GetCornerPlace(const FCorner& Corner, double Part) const
{
	// Over the corner itself the way along the straight lines is longer than the arc. The speed is the same at both ends and lower in between.
	const double Arc = Corner.Angle * Corner.Radius;
	const double Lines = 2.0 * Corner.Cut;
	const double Square = Part * Part;
	const double Cube = Square * Part;
	const bool bSmooth = 3.0 * Arc > Lines;
	const double Along = bSmooth ? Arc * (3.0 * Square - 2.0 * Cube) + Lines * (Part - 3.0 * Square + 2.0 * Cube) : Arc * Part;
	const FQuat Turn(Corner.Axis, Corner.Radius > 0.0 ? Along / Corner.Radius : 0.0);
	return FTransform(bKeepUpright ? FQuat::Identity : Turn * Corner.Before, Corner.Center + Turn.RotateVector(Corner.Spoke));
}

FTransform AStratumCarrierLine::GetPlace(double Distance) const
{
	if (Corners.IsEmpty())
	{
		return FTransform::Identity;
	}
	Distance = WrapDistance(Distance, Length);
	int32 Index = Corners.Num() - 1;
	while (Index > 0 && Corners[Index].From > Distance)
	{
		--Index;
	}
	const FCorner& Corner = Corners[Index];
	const FCorner& Next = Corners[(Index + 1) % Corners.Num()];
	const double Along = Distance - Corner.From;
	if (Along < Corner.Cut)
	{
		return GetCornerPlace(Corner, 0.5 + 0.5 * Along / Corner.Cut);
	}
	const double Before = Corner.Side - Along;
	if (Before < Next.Cut)
	{
		return GetCornerPlace(Next, 0.5 - 0.5 * Before / Next.Cut);
	}
	return FTransform(bKeepUpright ? FQuat::Identity : Corner.Behind, Corner.At + Corner.Out * Along);
}

// --- The timetable -----------------------------------------------------------

double AStratumCarrierLine::FLeg::GetDistance(double Seconds) const
{
	if (Seconds <= 0.0)
	{
		return 0.0;
	}
	if (Seconds >= Time)
	{
		return Length;
	}
	int32 Index = Pieces.Num() - 1;
	while (Index > 0 && Pieces[Index].Time > Seconds)
	{
		--Index;
	}
	const FPiece& Piece = Pieces[Index];
	const double Since = Seconds - Piece.Time;
	return Piece.Distance + Piece.Speed * Since + 0.5 * Piece.Acceleration * FMath::Square(Since);
}

AStratumCarrierLine::FLeg AStratumCarrierLine::MakeLeg(double From, double Way, double UpTime, double DownTime) const
{
	// Twice the acceleration: with an even one, the square of the speed is a straight line over the way.
	const double Up = 2.0 * Speed / FMath::Max(UpTime, 0.05);
	const double Down = 2.0 * Speed / FMath::Max(DownTime, 0.05);
	const double Full = FMath::Square(double(Speed));

	struct FSlow
	{
		double Begin = 0.0;
		double End = 0.0;
		double Square = 0.0;
	};
	TArray<FSlow> Slow;
	// X + Y * distance
	TArray<FVector2D> Lines = { FVector2D(Full, 0.0), FVector2D(0.0, Up), FVector2D(Down * Way, -Down) };
	const double Spacing = GetSpacing();
	for (const FStratumSlowPart& Part : SlowParts)
	{
		// One carrier after the other comes to it.
		const double Size = FMath::Clamp(double(Part.To) - Part.From, 0.0, Spacing);
		for (double Begin = WrapDistance(Part.From - From, Spacing) - Spacing; Begin < Way; Begin += Spacing)
		{
			const FSlow One = { Begin, Begin + Size, FMath::Square(FMath::Max(double(Part.Speed), 1.0)) };
			if (One.End > 0.0)
			{
				Slow.Add(One);
				Lines.Add(FVector2D(One.Square, 0.0));
				Lines.Add(FVector2D(One.Square + Down * One.Begin, -Down));
				Lines.Add(FVector2D(One.Square - Up * One.End, Up));
			}
		}
	}

	// As fast as it may be here, so that it can still brake for what comes.
	const auto GetSpeed = [&](double Along)
	{
		double Square = FMath::Min3(Full, Up * Along, Down * (Way - Along));
		for (const FSlow& One : Slow)
		{
			Square = FMath::Min(Square, One.Square + FMath::Max3(0.0, Down * (One.Begin - Along), Up * (Along - One.End)));
		}
		return FMath::Sqrt(FMath::Max(Square, 0.0));
	};

	// The acceleration only changes where two of the lines meet.
	TArray<double> Points = { 0.0, Way };
	for (int32 Index = 0; Index < Lines.Num(); ++Index)
	{
		for (int32 Other = 0; Other < Index; ++Other)
		{
			const double Slopes = Lines[Other].Y - Lines[Index].Y;
			const double Point = FMath::IsNearlyZero(Slopes) ? 0.0 : (Lines[Index].X - Lines[Other].X) / Slopes;
			if (Point > 0.0 && Point < Way)
			{
				Points.Add(Point);
			}
		}
	}
	Points.Sort();

	FLeg Leg;
	Leg.Length = Way;
	double Before = 0.0;
	for (int32 Index = 1; Index < Points.Num(); ++Index)
	{
		const double Side = Points[Index] - Points[Index - 1];
		const double Behind = GetSpeed(Points[Index]);
		if (Side > 0.001)
		{
			Leg.Pieces.Add({ Leg.Time, Points[Index - 1], Before, (FMath::Square(Behind) - FMath::Square(Before)) / (2.0 * Side) });
			Leg.Time += 2.0 * Side / FMath::Max(Before + Behind, 0.01);
		}
		Before = Behind;
	}
	return Leg;
}

void AStratumCarrierLine::BuildStops()
{
	/** Closer together it is one stop. */
	constexpr double Same = 5.0;

	Stops.Reset();
	Legs.Reset();
	RoundTime = 0.0;
	if (Corners.IsEmpty() || PauseAt.IsEmpty())
	{
		return;
	}

	// All carriers have the same distance from each other, so a stop comes again whenever they have moved on by one place.
	const double Spacing = GetSpacing();
	TArray<double> All;
	for (const float Place : PauseAt)
	{
		const double Distance = WrapDistance(Place, Spacing);
		All.Add(Spacing - Distance < 0.5 * Same ? 0.0 : Distance);
	}
	All.Sort();
	for (const double Distance : All)
	{
		if (Stops.IsEmpty() || (Distance - Stops.Last() > Same && Stops[0] + Spacing - Distance > Same))
		{
			Stops.Add(Distance);
		}
	}
	for (int32 Index = 0; Index < Stops.Num(); ++Index)
	{
		const double Next = Index + 1 < Stops.Num() ? Stops[Index + 1] : Stops[0] + Spacing;
		Legs.Add(MakeLeg(Stops[Index], Next - Stops[Index], PauseRamp, PauseRamp));
		RoundTime += Legs.Last().Time + PauseTime;
	}
}

double AStratumCarrierLine::GetRunDistance(double Seconds) const
{
	if (Legs.IsEmpty())
	{
		const double Ramp = FMath::Max(double(StartTime), 0.05);
		return Seconds < Ramp ? 0.5 * Speed * FMath::Square(Seconds) / Ramp : Speed * (Seconds - 0.5 * Ramp);
	}

	if (Seconds < FirstLeg.Time + PauseTime)
	{
		return FirstLeg.GetDistance(Seconds);
	}
	Seconds -= FirstLeg.Time + PauseTime;
	const double Rounds = FMath::FloorToDouble(Seconds / RoundTime);
	Seconds -= Rounds * RoundTime;
	double Distance = FirstLeg.Length + Rounds * GetSpacing();
	for (int32 Index = 0; Index < Legs.Num(); ++Index)
	{
		const FLeg& Leg = Legs[(FirstStop + Index) % Legs.Num()];
		if (Seconds < Leg.Time + PauseTime)
		{
			return Distance + Leg.GetDistance(Seconds);
		}
		Seconds -= Leg.Time + PauseTime;
		Distance += Leg.Length;
	}
	return Distance;
}

double AStratumCarrierLine::GetNow() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetTimeSeconds() : 0.0;
}

double AStratumCarrierLine::GetDistanceAt(double Clock) const
{
	if (bRuns && Clock >= RunFrom)
	{
		return RunBase + (bOnCall ? FirstLeg.GetDistance(Clock - RunFrom) : GetRunDistance(Clock - RunFrom));
	}
	const double Brake = Speed / FMath::Max(double(StartTime), 0.05);
	const double Seconds = FMath::Clamp(Clock - CoastFrom, 0.0, CoastSpeed / Brake);
	return CoastBase + CoastSpeed * Seconds - 0.5 * Brake * FMath::Square(Seconds);
}

void AStratumCarrierLine::Run(double Clock, double From, bool bAtFullSpeed)
{
	bRuns = true;
	RunFrom = Clock;
	RunBase = From;
	if (Legs.IsEmpty())
	{
		if (bAtFullSpeed)
		{
			const double Ramp = FMath::Max(double(StartTime), 0.05);
			RunFrom -= Ramp;
			RunBase -= GetRunDistance(Ramp);
		}
		return;
	}

	// To the next stop. It always begins from standing still, because it stops all the time anyway.
	const double Spacing = GetSpacing();
	// Waiting at a stop, it may be a hair before it. That is not where it goes to.
	const double Nearly = bOnCall ? 2.0 : 0.0;
	const double Offset = WrapDistance(From + Nearly, Spacing);
	FirstStop = Stops.IndexOfByPredicate([Offset](double Distance) { return Distance > Offset + 1.0; });
	double Way = 0.0;
	if (FirstStop != INDEX_NONE)
	{
		Way = Stops[FirstStop] - Offset;
	}
	else
	{
		FirstStop = 0;
		Way = Stops[0] + Spacing - Offset;
	}
	FirstLeg = MakeLeg(From, FMath::Max(Way + Nearly, 1.0), StartTime, PauseRamp);
}

void AStratumCarrierLine::Arrive()
{
	CoastFrom = RunFrom + FirstLeg.Time;
	CoastBase = RunBase + FirstLeg.Length;
	CoastSpeed = 0.0;
	bRuns = false;
}

void AStratumCarrierLine::Stop(double Clock)
{
	if (!bRuns)
	{
		return;
	}
	if (Clock >= RunFrom)
	{
		constexpr double Moment = 0.01;
		const double Here = GetDistanceAt(Clock);
		CoastSpeed = FMath::Clamp((GetDistanceAt(Clock + Moment) - Here) / Moment, 0.0, double(Speed));
		CoastBase = Here;
		CoastFrom = Clock;
	}
	bRuns = false;
}

void AStratumCarrierLine::PutAt(double Distance)
{
	bRuns = false;
	CoastFrom = GetNow();
	CoastBase = Distance;
	CoastSpeed = 0.0;
	ShownDistance = Distance;
	SinceShown = 0.f;
}

// --- Questions ---------------------------------------------------------------

bool AStratumCarrierLine::IsCarrierAt(const FVector& WorldPoint, float Tolerance) const
{
	if (Corners.IsEmpty())
	{
		return false;
	}
	const FVector Local = GetActorTransform().InverseTransformPosition(WorldPoint);
	const double Distance = GetDistanceAt(GetNow());
	for (int32 Index = 0; Index < NumCarriers; ++Index)
	{
		if (FVector::DistSquared(GetPlace(Distance + Index * GetSpacing()).GetLocation(), Local) <= FMath::Square(Tolerance))
		{
			return true;
		}
	}
	return false;
}

float AStratumCarrierLine::GetTimeUntilCarrierAt(const FVector& WorldPoint, float Tolerance) const
{
	if (IsCarrierAt(WorldPoint, Tolerance))
	{
		return 0.f;
	}

	// Every part of the path that comes close enough, and how far it is until a carrier gets into it
	const FVector Local = GetActorTransform().InverseTransformPosition(WorldPoint);
	const double Now = GetNow();
	const double Distance = GetDistanceAt(Now);
	double Way = UE_BIG_NUMBER;
	const auto AddPlace = [this, Distance, &Way](double Place) { Way = FMath::Min(Way, WrapDistance(Place - Distance, GetSpacing())); };
	for (int32 Index = 0; Index < Corners.Num(); ++Index)
	{
		const FCorner& Corner = Corners[Index];
		const double End = Corner.Side - Corners[(Index + 1) % Corners.Num()].Cut;
		const double Along = FMath::Clamp(FVector::DotProduct(Local - Corner.At, Corner.Out), Corner.Cut, FMath::Max(End, Corner.Cut));
		const double Away = FVector::DistSquared(Corner.At + Corner.Out * Along, Local);
		if (Away < FMath::Square(Tolerance))
		{
			AddPlace(Corner.From + FMath::Max(Along - FMath::Sqrt(FMath::Square(double(Tolerance)) - Away), Corner.Cut));
		}

		constexpr int32 Samples = 16;
		for (int32 Sample = 0; Corner.Cut > 0.0 && Sample <= Samples; ++Sample)
		{
			const double Part = double(Sample) / Samples;
			if (FVector::DistSquared(GetCornerPlace(Corner, Part).GetLocation(), Local) < FMath::Square(Tolerance))
			{
				AddPlace(Corner.From + (2.0 * Part - 1.0) * Corner.Cut);
				break;
			}
		}
	}
	if (Way >= UE_BIG_NUMBER)
	{
		return -1.f;
	}

	// The distance only grows, so the time can be closed in from both sides.
	constexpr double Longest = 3600.0;
	double Late = 1.0;
	while (GetDistanceAt(Now + Late) < Distance + Way)
	{
		Late *= 2.0;
		if (Late > Longest)
		{
			return -1.f;
		}
	}
	double Early = 0.0;
	while (Late - Early > 0.01)
	{
		const double Middle = 0.5 * (Early + Late);
		(GetDistanceAt(Now + Middle) < Distance + Way ? Early : Late) = Middle;
	}
	return static_cast<float>(Late);
}

// --- What can be seen and heard ----------------------------------------------

void AStratumCarrierLine::MakeCarriers()
{
	const auto Make = [this](UStaticMesh* Mesh, USceneComponent* Parent)
	{
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetStaticMesh(Mesh);
		Part->SetGenerateOverlapEvents(false);
		// A moving mesh would otherwise refresh the distance map of the scene every frame, see "Edge darkening" in docs/DESIGN.md
		Part->bAffectDistanceFieldLighting = false;
		Part->SetupAttachment(Parent);
		return Part;
	};
	for (int32 Index = 0; Index < NumCarriers; ++Index)
	{
		UStaticMeshComponent* Carrier = Make(CarrierMesh, Root);
		Carrier->SetCollisionProfileName(TEXT("BlockAllDynamic"));
		Carrier->SetRelativeTransform(GetPlace(ShownDistance + Index * GetSpacing()));
		Carrier->RegisterComponent();
		AddInstanceComponent(Carrier);
		// Areas that hide this place may have looked for its parts already. Without this they hung in the air beside the first train
		AStratumLoadArea::Include(*Carrier);
		Carriers.Add(Carrier);
		if (LampMesh)
		{
			UStaticMeshComponent* Lamp = Make(LampMesh, Carrier);
			Lamp->SetCollisionProfileName(TEXT("NoCollision"));
			Lamp->SetCastShadow(false);
			Lamp->SetRelativeLocation(LampOffset);
			Lamp->RegisterComponent();
			AddInstanceComponent(Lamp);
			AStratumLoadArea::Include(*Lamp);
			Lamps.Add(Lamp);
		}
	}

	if (!LoopSound.IsNone() || !StartSound.IsNone() || !StopSound.IsNone())
	{
		Speaker = NewObject<USceneComponent>(this);
		Speaker->SetMobility(EComponentMobility::Movable);
		Speaker->SetupAttachment(Root);
		Speaker->RegisterComponent();
		AddInstanceComponent(Speaker);
	}
}

void AStratumCarrierLine::ShowCarriers()
{
	for (int32 Index = 0; Index < Carriers.Num(); ++Index)
	{
		const FTransform Place = GetPlace(ShownDistance + Index * GetSpacing());
		if (bKeepUpright)
		{
			Carriers[Index]->SetRelativeLocation(Place.GetLocation());
		}
		else
		{
			Carriers[Index]->SetRelativeLocationAndRotation(Place.GetLocation(), Place.GetRotation());
		}
	}
}

void AStratumCarrierLine::ShowLamps()
{
	for (UStaticMeshComponent* Lamp : Lamps)
	{
		Lamp->SetHiddenInGame(!bPowered);
	}
}

bool AStratumCarrierLine::GetEars(FVector& OutLocation) const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (PC)
	{
		FRotator Rotation;
		PC->GetPlayerViewPoint(OutLocation, Rotation);
	}
	return PC != nullptr;
}

bool AStratumCarrierLine::IsNoticed() const
{
	constexpr double Near = 6000.0;
	FVector Ears;
	return WasRecentlyRendered(0.3f)
		|| (GetEars(Ears) && Bounds.ComputeSquaredDistanceToPoint(GetActorTransform().InverseTransformPosition(Ears)) < FMath::Square(FMath::Max(Near, double(SoundRadius))));
}

void AStratumCarrierLine::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// Where nobody is, it is enough to be roughly right. The clock goes on anyway.
	constexpr float Rarely = 0.25f;
	SinceShown += DeltaSeconds;
	if (SinceShown <= 0.f || (SinceShown < Rarely && !IsNoticed()))
	{
		return;
	}

	const double Distance = GetDistanceAt(GetNow());
	const float Pace = static_cast<float>(FMath::Clamp((Distance - ShownDistance) / (SinceShown * Speed), 0.0, 1.0));
	if (Distance != ShownDistance)
	{
		const double Before = ShownDistance;
		ShownDistance = Distance;
		ShowCarriers();
		PlayPasses(Before);
	}
	UpdateSound(Pace, SinceShown);
	SinceShown = 0.f;
	if (bOnCall && bRuns && GetNow() >= RunFrom + FirstLeg.Time)
	{
		Arrive();
	}
	if (!bRuns && Pace <= 0.f && Loudness <= 0.f)
	{
		SetActorTickEnabled(false);
	}
}

void AStratumCarrierLine::UpdateSound(float Pace, float Seconds)
{
	const bool bMovesNow = Pace > 0.f;
	const bool bChanged = bMovesNow != bMoves;
	bMoves = bMovesNow;
	if (!Speaker)
	{
		return;
	}

	FVector Ears;
	if (GetEars(Ears) && !Carriers.IsEmpty())
	{
		FVector Closest = Carriers[0]->GetComponentLocation();
		for (const UStaticMeshComponent* Carrier : Carriers)
		{
			if (FVector::DistSquared(Carrier->GetComponentLocation(), Ears) < FVector::DistSquared(Closest, Ears))
			{
				Closest = Carrier->GetComponentLocation();
			}
		}
		// The sound glides from one carrier to the next, a jump would be heard.
		const FVector Here = Speaker->GetComponentLocation();
		const bool bFar = FVector::DistSquared(Here, Ears) > FMath::Square(double(SoundRadius));
		Speaker->SetWorldLocation(bFar ? Closest : FMath::VInterpTo(Here, Closest, Seconds, 3.f));
	}

	if (bChanged)
	{
		PlayOnce(bMoves ? StartSound : StopSound);
	}
	if (LoopSound.IsNone())
	{
		return;
	}
	Loudness = FMath::FInterpTo(Loudness, Pace, Seconds, 6.f);
	if (Loudness < 0.02f && Pace <= 0.f)
	{
		Loudness = 0.f;
		if (Loop && Loop->IsPlaying())
		{
			Loop->Stop();
		}
		return;
	}
	if (!Loop)
	{
		Loop = Stratum::SpawnLoop(*LoopSound.ToString(), Speaker, 0.f, SoundRadius, false);
	}
	if (Loop)
	{
		Loop->SetVolumeMultiplier(LoopVolume * Loudness);
		if (!Loop->IsPlaying())
		{
			Loop->Play();
		}
	}
}

void AStratumCarrierLine::PlayPasses(double Before) const
{
	// After loading or a long frame it may have gone a long way at once, that is no passing
	if (PassSound.IsNone() || PassAt.IsEmpty() || Length <= 0.0 || ShownDistance <= Before || ShownDistance - Before > Speed)
	{
		return;
	}
	for (int32 Index = 0; Index < Carriers.Num(); ++Index)
	{
		const double Offset = Index * GetSpacing();
		for (const float At : PassAt)
		{
			// How often this carrier has been here since the beginning
			if (FMath::FloorToDouble((ShownDistance + Offset - At) / Length) > FMath::FloorToDouble((Before + Offset - At) / Length))
			{
				Stratum::PlaySound(this, *PassSound.ToString(), Carriers[Index]->GetComponentTransform().TransformPositionNoScale(PassOffset), 1.f, 1.f, SoundRadius);
				break;
			}
		}
	}
}

void AStratumCarrierLine::PlayOnce(FName Sound) const
{
	if (!Sound.IsNone() && Speaker)
	{
		Stratum::PlaySound(this, *Sound.ToString(), Speaker->GetComponentLocation(), 1.f, 1.f, SoundRadius);
	}
}

// --- State -------------------------------------------------------------------

bool AStratumCarrierLine::CanApply(EStratumControlAction Action) const
{
	switch (Action)
	{
	case EStratumControlAction::Toggle:		return bPowered || !bOnCall;
	case EStratumControlAction::PowerOn:	return !bPowered;
	case EStratumControlAction::PowerOff:	return bPowered;
	default:								return false;
	}
}

bool AStratumCarrierLine::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	const double Now = GetNow();
	if (bOnCall && Action == EStratumControlAction::Toggle)
	{
		// On its way already: no error, like the call button of a lift that comes
		if (!bRuns && !Legs.IsEmpty())
		{
			Run(Now, CoastBase, false);
			SetActorTickEnabled(!Carriers.IsEmpty());
			Stratum::Track(this, TEXT("Mover"), FString::Printf(TEXT("%s goes on"), *Stratum::GetLabel(this)));
			UStratumProgress::RequestSave(this);
		}
		return true;
	}
	bPowered = !bPowered;
	if (bOnCall)
	{
		// Only the lamps. Nobody gets stuck between two stops.
	}
	else if (bPowered)
	{
		// If it is still coming to rest, it does that first.
		const double Rest = CoastFrom + CoastSpeed * FMath::Max(double(StartTime), 0.05) / Speed;
		const double Begin = FMath::Max(Now, Rest);
		Run(Begin, GetDistanceAt(Begin), false);
	}
	else
	{
		Stop(Now);
	}
	ShowLamps();
	SetActorTickEnabled(!Carriers.IsEmpty());
	Stratum::Track(this, TEXT("Power"), FString::Printf(TEXT("%s %s"), *Stratum::GetLabel(this), bPowered ? TEXT("on") : TEXT("off")));
	UStratumProgress::RequestSave(this);
	return true;
}

void AStratumCarrierLine::SaveState(FStratumActorState& Out) const
{
	Out.bPowered = bPowered;
	const double Distance = bOnCall && bRuns ? RunBase + FirstLeg.Length : GetDistanceAt(GetNow());
	Out.Value = static_cast<float>(WrapDistance(Distance, Length));
}

void AStratumCarrierLine::LoadState(const FStratumActorState& In)
{
	if (Carriers.IsEmpty())
	{
		return;
	}
	bPowered = In.bPowered;
	PutAt(In.Value);
	if (bPowered && !bOnCall)
	{
		Run(GetNow(), CoastBase, true);
	}
	bMoves = bRuns;
	ShowCarriers();
	ShowLamps();
	SetActorTickEnabled(true);
}
