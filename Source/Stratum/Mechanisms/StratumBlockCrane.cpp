#include "Mechanisms/StratumBlockCrane.h"

#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Stratum.h"
#include "World/StratumLoadArea.h"
#include "World/StratumSound.h"

namespace
{
	/** FStratumActorState::Count has this many bits for the blocks at each stop. */
	constexpr int32 CraneBitsPerStop = 2;
	constexpr int32 MaxCraneStops = 15;
}

AStratumBlockCrane::AStratumBlockCrane()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	PrimaryActorTick.TickGroup = TG_PrePhysics;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	// Only the blocks are solid. Everything else hangs above all heads, and the hook waits for whoever is below it.
	const auto Make = [this](const TCHAR* Name, USceneComponent* Parent)
	{
		UStaticMeshComponent* Part = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Part->SetupAttachment(Parent);
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetCollisionProfileName(TEXT("NoCollision"));
		Part->SetGenerateOverlapEvents(false);
		Part->bAffectDistanceFieldLighting = false;
		return Part;
	};
	Bridge = Make(TEXT("Bridge"), Root);
	Trolley = Make(TEXT("Trolley"), Bridge);
	Rope = Make(TEXT("Rope"), Trolley);
	Hook = Make(TEXT("Hook"), Trolley);

	Preview = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Preview"));
	Preview->SetupAttachment(Root);
	Preview->SetMobility(EComponentMobility::Movable);
	Preview->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Preview->bAffectDistanceFieldLighting = false;

#if WITH_EDITORONLY_DATA
	// What was built is game state, so it must not reset when the player walks away.
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumBlockCrane::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	PutAtStart();

	Preview->SetStaticMesh(BlockMesh);
	Preview->ClearInstances();
	const UWorld* World = GetWorld();
	if (World && !World->IsGameWorld() && BlockMesh)
	{
		TArray<FTransform> Places;
		for (int32 Index = 0; Index < Stops.Num(); ++Index)
		{
			for (int32 Level = 0; Level < Counts[Index]; ++Level)
			{
				Places.Add(FTransform(GetBlockPlace(Index, Level)));
			}
		}
		if (bLoaded)
		{
			Places.Add(FTransform(FVector(TrolleyDrive.At, 0.0, HookDrive.At)));
		}
		Preview->AddInstances(Places, false);
	}
}

void AStratumBlockCrane::BeginPlay()
{
	Super::BeginPlay();
	Preview->ClearInstances();
	if (Stops.IsEmpty() || Stops.Num() > MaxCraneStops || !BlockMesh)
	{
		UE_LOG(LogStratum, Warning, TEXT("%s needs a mesh for its blocks and 1 to %d stops"), *GetName(), MaxCraneStops);
	}
	MakeBlocks();
	PutAtStart();
}

void AStratumBlockCrane::MakeBlocks()
{
	for (int32 Index = 0; Index < GetNumAtStart(); ++Index)
	{
		UStaticMeshComponent* Block = NewObject<UStaticMeshComponent>(this);
		Block->SetMobility(EComponentMobility::Movable);
		Block->SetStaticMesh(BlockMesh);
		Block->SetCollisionProfileName(TEXT("BlockAllDynamic"));
		Block->SetGenerateOverlapEvents(false);
		// A moving mesh would otherwise refresh the distance map of the scene every frame, see "Edge darkening" in docs/DESIGN.md
		Block->bAffectDistanceFieldLighting = false;
		Block->SetupAttachment(Root);
		Block->RegisterComponent();
		AddInstanceComponent(Block);
		AStratumLoadArea::Include(*Block);
		Blocks.Add(Block);
	}
}

int32 AStratumBlockCrane::GetNumAtStart() const
{
	int32 Num = bStartsLoaded ? 1 : 0;
	for (const FStratumCraneStop& Place : Stops)
	{
		Num += Place.Blocks;
	}
	return Num;
}

void AStratumBlockCrane::PutAtStart()
{
	Counts.Reset();
	for (const FStratumCraneStop& Place : Stops)
	{
		Counts.Add(Place.Blocks);
	}
	bLoaded = bStartsLoaded;
	Stop = FMath::Clamp(StartStop, 0, FMath::Max(Stops.Num() - 1, 0));
	PutAll();
}

void AStratumBlockCrane::PutAll()
{
	Tasks.Reset();
	Phase = EPhase::Rolling;
	Pace = 1.0;
	TrolleyDrive.Put(Stops.IsValidIndex(Stop) ? Stops[Stop].Along : 0.0);
	HookDrive.Put(HangHeight);
	AwayDrive.Put(bPowered ? 0.0 : AwayOffset.Size());

	// Which block is where doesn't matter, they are all the same
	int32 Next = 0;
	Standing.Reset();
	Standing.SetNum(Stops.Num());
	for (int32 Index = 0; Index < Stops.Num(); ++Index)
	{
		for (int32 Level = 0; Level < Counts[Index]; ++Level, ++Next)
		{
			Standing[Index].Add(Next);
			if (Blocks.IsValidIndex(Next))
			{
				Blocks[Next]->SetRelativeLocation(GetBlockPlace(Index, Level), false, nullptr, ETeleportType::TeleportPhysics);
			}
		}
	}
	Hanging = bLoaded ? Next : INDEX_NONE;
	ShowAll();
}

FVector AStratumBlockCrane::GetBlockPlace(int32 Index, int32 Level) const
{
	return FVector(Stops[Index].Along, 0.0, Stops[Index].Floor + BlockHeight * (Level + 1));
}

// --- What the player wants ---------------------------------------------------

bool AStratumBlockCrane::CanUseHook() const
{
	// One work after the other, so that an impatient second pull doesn't take away again what the first one set down
	if (!Stops.IsValidIndex(Stop) || !Tasks.IsEmpty() || Phase != EPhase::Rolling)
	{
		return false;
	}
	return bLoaded ? Counts[Stop] < Stops[Stop].Room && !(bFetches && Stop == 0) : Counts[Stop] > 0;
}

void AStratumBlockCrane::UseHook()
{
	Tasks.Add(FTask{ Stop, !bLoaded });
	Counts[Stop] += bLoaded ? 1 : -1;
	bLoaded = !bLoaded;
	if (!bLoaded && bFetches && Counts[0] > 0)
	{
		Tasks.Add(FTask{ 0, true });
		--Counts[0];
		bLoaded = true;
		Stop = 0;
	}
}

void AStratumBlockCrane::SetPower(bool bOn)
{
	bPowered = bOn;
	if (!bOn)
	{
		// What has not happened yet does not happen any more
		Tasks.Reset();
		if (Phase == EPhase::Lowering)
		{
			Phase = EPhase::Raising;
		}
		for (int32 Index = 0; Index < Counts.Num(); ++Index)
		{
			Counts[Index] = Standing[Index].Num();
		}
		bLoaded = Hanging != INDEX_NONE;
	}
	PlayOnce(AwaySound);
}

bool AStratumBlockCrane::CanApply(EStratumControlAction Action) const
{
	switch (Action)
	{
	case EStratumControlAction::Toggle:			return bPowered && CanUseHook();
	case EStratumControlAction::MoveToStart:	return bPowered && Stop > 0;
	case EStratumControlAction::MoveToEnd:		return bPowered && Stop < Stops.Num() - 1;
	case EStratumControlAction::PowerOn:		return !bPowered;
	case EStratumControlAction::PowerOff:		return bPowered;
	default:									return false;
	}
}

bool AStratumBlockCrane::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	switch (Action)
	{
	case EStratumControlAction::Toggle:			UseHook(); break;
	case EStratumControlAction::MoveToStart:	--Stop; break;
	case EStratumControlAction::MoveToEnd:		++Stop; break;
	default:									SetPower(Action == EStratumControlAction::PowerOn); break;
	}
	StartMoving();

	FString Built;
	for (const int32 Count : Counts)
	{
		Built.AppendInt(Count);
	}
	Stratum::Track(this, TEXT("Crane"), FString::Printf(TEXT("%s at %d, blocks %s%s%s"), *Stratum::GetLabel(this), Stop, *Built, bLoaded ? TEXT(", loaded") : TEXT(""), bPowered ? TEXT("") : TEXT(", done")));
	UStratumProgress::RequestSave(this);
	return true;
}

// --- What the crane does ------------------------------------------------------

void AStratumBlockCrane::FDrive::Put(double Place)
{
	At = Place;
	Velocity = 0.0;
}

bool AStratumBlockCrane::FDrive::Step(double Seconds, double Goal, double MaxSpeed, double SpeedUp)
{
	/** Slow enough to stop at once, or it would creep up to the goal forever. */
	constexpr double Crawl = 6.0;

	const double Way = Goal >= At ? 1.0 : -1.0;
	const double Left = FMath::Abs(Goal - At);
	const double Allowed = FMath::Min(MaxSpeed, FMath::Sqrt(FMath::Square(Crawl) + 2.0 * SpeedUp * Left));
	Velocity = FMath::FInterpConstantTo(Velocity, Way * Allowed, Seconds, SpeedUp);
	if (Velocity * Way > Allowed)
	{
		Velocity = Way * Allowed;
	}
	if (Velocity * Way * Seconds >= Left)
	{
		Put(Goal);
		return true;
	}
	At += Velocity * Seconds;
	return false;
}

double AStratumBlockCrane::GetWorkHeight(const FTask& Task) const
{
	return Stops[Task.Stop].Floor + BlockHeight * (Standing[Task.Stop].Num() + (Task.bTake ? 0 : 1));
}

bool AStratumBlockCrane::IsSomebodyInTheWay() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn || !BlockMesh || (Phase == EPhase::Raising && Hanging == INDEX_NONE))
	{
		return false;
	}
	/** Whoever stands on the block has the middle of the body less than this above it. */
	constexpr double Above = 130.0;
	const FVector Place = GetActorTransform().InverseTransformPositionNoScale(Pawn->GetActorLocation());
	const FVector Half = BlockMesh->GetBounds().BoxExtent;
	return FMath::Abs(Place.X - TrolleyDrive.At) < Half.X + KeepAway && FMath::Abs(Place.Y) < Half.Y + KeepAway && Place.Z < HookDrive.At + Above;
}

double AStratumBlockCrane::GetHookTime(double DeltaSeconds)
{
	constexpr double SoftStop = 0.25;
	Pace = FMath::FInterpConstantTo(Pace, IsSomebodyInTheWay() ? 0.0 : 1.0, DeltaSeconds, 1.0 / SoftStop);
	return Pace * DeltaSeconds;
}

void AStratumBlockCrane::Grip()
{
	const FTask Task = Tasks[0];
	Tasks.RemoveAt(0);
	TArray<int32>& Here = Standing[Task.Stop];
	if (Task.bTake && !Here.IsEmpty())
	{
		Hanging = Here.Pop();
		PlayOnce(TakeSound);
	}
	else if (!Task.bTake && Hanging != INDEX_NONE)
	{
		if (Blocks.IsValidIndex(Hanging))
		{
			Blocks[Hanging]->SetRelativeLocation(GetBlockPlace(Task.Stop, Here.Num()));
		}
		Here.Add(Hanging);
		Hanging = INDEX_NONE;
		PlayOnce(SetSound);
	}
	GripLeft = GripTime;
	Phase = EPhase::Gripping;
}

void AStratumBlockCrane::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Stops.IsEmpty())
	{
		SetActorTickEnabled(false);
		return;
	}

	// The hook comes up first, then the crane goes aside
	const bool bStays = bPowered || Phase != EPhase::Rolling;
	bool bDone = AwayDrive.Step(DeltaSeconds, bStays ? 0.0 : AwayOffset.Size(), AwaySpeed, 0.4 * AwaySpeed);
	switch (Phase)
	{
	case EPhase::Rolling:
	{
		const int32 To = Tasks.IsEmpty() ? Stop : Tasks[0].Stop;
		const bool bThere = TrolleyDrive.Step(DeltaSeconds, Stops[To].Along, TrolleySpeed, Acceleration);
		if (bThere && !Tasks.IsEmpty() && AwayDrive.At <= 0.0)
		{
			Phase = EPhase::Lowering;
		}
		bDone = bDone && bThere && Tasks.IsEmpty();
		break;
	}
	case EPhase::Lowering:
		bDone = false;
		if (HookDrive.Step(GetHookTime(DeltaSeconds), GetWorkHeight(Tasks[0]), HookSpeed, Acceleration))
		{
			Grip();
		}
		break;

	case EPhase::Gripping:
		bDone = false;
		GripLeft -= DeltaSeconds;
		if (GripLeft <= 0.0)
		{
			Phase = EPhase::Raising;
		}
		break;

	case EPhase::Raising:
		bDone = false;
		if (HookDrive.Step(GetHookTime(DeltaSeconds), HangHeight, HookSpeed, Acceleration))
		{
			Phase = EPhase::Rolling;
		}
		break;
	}
	ShowAll();

	const double Rolling = FMath::Max(FMath::Abs(TrolleyDrive.Velocity) / FMath::Max(TrolleySpeed, 1.f), FMath::Abs(AwayDrive.Velocity) / FMath::Max(AwaySpeed, 1.f));
	// While the hook waits it keeps its speed, only its time stands still
	const double Hoisting = Pace * FMath::Abs(HookDrive.Velocity) / FMath::Max(HookSpeed, 1.f);
	DriveLoop(TrolleyLoop, LoopSound, Trolley, LoopVolume, Rolling, DeltaSeconds);
	DriveLoop(HookLoop, HookLoopSound, Hook, HookLoopVolume, Hoisting, DeltaSeconds);

	if (bDone)
	{
		SetActorTickEnabled(false);
		for (UAudioComponent* Loop : { TrolleyLoop.Get(), HookLoop.Get() })
		{
			if (Loop)
			{
				Loop->FadeOut(0.2f, 0.f);
			}
		}
	}
}

void AStratumBlockCrane::DriveLoop(TObjectPtr<UAudioComponent>& InLoop, FName Sound, USceneComponent* Part, float Volume, double Share, float DeltaSeconds)
{
	if (Sound.IsNone() || (!InLoop && Share <= 0.0))
	{
		return;
	}
	if (!InLoop)
	{
		InLoop = Stratum::SpawnLoop(*Sound.ToString(), Part, 0.f, SoundRadius, false);
		if (!InLoop)
		{
			return;
		}
	}
	// Already at a quarter of its speed it is half as loud
	const float Fast = static_cast<float>(FMath::Clamp(Share, 0.0, 1.0));
	const float Loudness = FMath::FInterpTo(InLoop->IsPlaying() ? InLoop->VolumeMultiplier : 0.f, Volume * FMath::Sqrt(Fast), DeltaSeconds, 9.f);
	const bool bSilent = Fast <= 0.f && Loudness < 0.01f;
	InLoop->SetVolumeMultiplier(bSilent ? 0.f : Loudness);
	if (bSilent)
	{
		if (InLoop->IsPlaying())
		{
			InLoop->Stop();
		}
		return;
	}
	InLoop->SetPitchMultiplier(FMath::Lerp(0.85f, 1.05f, Fast));
	if (!InLoop->IsPlaying())
	{
		InLoop->Play(FMath::FRandRange(0.f, 5.f));
	}
}

void AStratumBlockCrane::ShowAll()
{
	constexpr double RopeLength = 100.0;

	const FVector Away = GetAway();
	Bridge->SetRelativeLocation(Away + FVector(0.0, 0.0, RailHeight));
	Trolley->SetRelativeLocation(FVector(TrolleyDrive.At, 0.0, 0.0));
	Hook->SetRelativeLocation(FVector(0.0, 0.0, HookDrive.At - RailHeight));
	Rope->SetRelativeScale3D(FVector(1.0, 1.0, FMath::Max(RailHeight - HookDrive.At, 1.0) / RopeLength));
	if (Blocks.IsValidIndex(Hanging))
	{
		Blocks[Hanging]->SetRelativeLocation(Away + FVector(TrolleyDrive.At, 0.0, HookDrive.At));
	}
}

void AStratumBlockCrane::StartMoving()
{
	if (IsMoving())
	{
		return;
	}
	PlayOnce(StartSound);
	SetActorTickEnabled(true);
}

void AStratumBlockCrane::PlayOnce(FName Sound) const
{
	if (!Sound.IsNone())
	{
		Stratum::PlaySound(this, *Sound.ToString(), Hook->GetComponentLocation(), 1.f, 1.f, SoundRadius);
	}
}

// --- Saved games -----------------------------------------------------------------

void AStratumBlockCrane::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bLoaded;
	Out.bPowered = bPowered;
	Out.Value = static_cast<float>(Stop);
	Out.Count = 0;
	for (int32 Index = 0; Index < FMath::Min(Counts.Num(), MaxCraneStops); ++Index)
	{
		Out.Count |= Counts[Index] << (CraneBitsPerStop * Index);
	}
}

void AStratumBlockCrane::LoadState(const FStratumActorState& In)
{
	bPowered = In.bPowered;
	SetActorTickEnabled(false);
	for (UAudioComponent* Loop : { TrolleyLoop.Get(), HookLoop.Get() })
	{
		if (Loop)
		{
			Loop->Stop();
		}
	}

	TArray<int32> Saved;
	int32 Sum = In.bOn ? 1 : 0;
	bool bFits = true;
	for (int32 Index = 0; Index < Stops.Num(); ++Index)
	{
		const int32 Num = Index < MaxCraneStops ? (In.Count >> (CraneBitsPerStop * Index)) & ((1 << CraneBitsPerStop) - 1) : 0;
		Saved.Add(Num);
		Sum += Num;
		bFits = bFits && Num <= FMath::Max(Stops[Index].Room, Stops[Index].Blocks);
	}
	if (!bFits || Sum != GetNumAtStart())
	{
		// The place was changed since then. With a block too few there might be no way across
		UE_LOG(LogStratum, Warning, TEXT("%s: the saved blocks don't fit any more, it begins again"), *GetName());
		PutAtStart();
		return;
	}
	Counts = Saved;
	bLoaded = In.bOn;
	Stop = FMath::Clamp(FMath::RoundToInt32(In.Value), 0, FMath::Max(Stops.Num() - 1, 0));
	PutAll();
}
