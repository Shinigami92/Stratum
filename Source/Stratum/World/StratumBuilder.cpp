#include "World/StratumBuilder.h"

#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumSound.h"

namespace
{
	// Parts of a cycle, as the moment at which each one ends. The last one is the way back.
	constexpr double RideUntil = 0.30;
	constexpr double SwingUntil = 0.56;
	constexpr double LowerUntil = 0.64;		// here the block is let go
	constexpr double RaiseUntil = 0.70;
	constexpr double SwingBackUntil = 0.84;

	/** 0 before From, 1 after To, with a soft start and stop. */
	double Ease(double Value, double From, double To)
	{
		return FMath::SmoothStep(0.0, 1.0, FMath::Clamp((Value - From) / (To - From), 0.0, 1.0));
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

AStratumBuilder::AStratumBuilder()
{
	PrimaryActorTick.bCanEverTick = true;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Placed = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Placed"));
	Placed->SetupAttachment(Root);
	MakeQuiet(Placed);

	for (int32 i = 0; i < MaxMachines; ++i)
	{
		const auto MakePart = [this, i](const TCHAR* Name, USceneComponent* Parent)
		{
			UStaticMeshComponent* Part = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("%s_%d"), Name, i));
			Part->SetupAttachment(Parent);
			MakeQuiet(Part);
			return Part;
		};
		Climbers.Add(MakePart(TEXT("Climber"), Root));
		Arms.Add(MakePart(TEXT("Arm"), Root));
		Loads.Add(MakePart(TEXT("Load"), Root));
		Lamps.Add(MakePart(TEXT("Lamp"), Climbers.Last()));
	}

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumBuilder::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	SetUp();
	Show(0.0);
}

void AStratumBuilder::BeginPlay()
{
	Super::BeginPlay();
	if (!BlockMesh || Blocks.IsEmpty() || Posts.IsEmpty())
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has no blocks, posts or mesh"), *GetName());
	}
	// Runs again each time a place is shown again, and the sound was stopped when it went
	SoundMachines(false);
	SetUp();
	Show(GetWorld()->GetTimeSeconds());
}

void AStratumBuilder::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// An area hides only components, see AStratumLoadArea, and a machine would show itself again. Costs nothing while nobody sees it.
	const bool bShown = Placed->GetVisibleFlag();
	SetActorHiddenInGame(!bShown);
	SoundMachines(bShown);
	if (bShown)
	{
		const int32 Before = Placed->GetInstanceCount();
		Show(GetWorld()->GetTimeSeconds());
		// After a time out of sight many are there at once, nobody set those down
		if (Placed->GetInstanceCount() == Before + 1)
		{
			SoundBlock(GetActorTransform().TransformPosition(Blocks[Before].GetLocation()));
		}
	}
}

float AStratumBuilder::GetSoundRadius() const
{
	/** What is this many times its size away looks small, but is still meant to be seen. */
	constexpr double Reach = 45.0;
	if (SoundRadius >= 0.f || !BlockMesh || Blocks.IsEmpty())
	{
		return FMath::Max(SoundRadius, 0.f);
	}
	const FVector Size = BlockMesh->GetBoundingBox().GetSize() * Blocks[0].GetScale3D() * GetActorScale3D();
	return static_cast<float>(FMath::Clamp(Reach * Size.GetAbsMax(), 15000.0, 300000.0));
}

void AStratumBuilder::SoundBlock(const FVector& Location)
{
	constexpr double SpeedOfSound = 34300.0;
	/** Later than this nobody would still see what it belongs to. */
	constexpr double Latest = 2.5;

	const float Radius = GetSoundRadius();
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (Radius <= 0.f || !PC)
	{
		return;
	}
	FVector Ears;
	FRotator Rotation;
	PC->GetPlayerViewPoint(Ears, Rotation);
	const double Distance = FVector::Dist(Ears, Location);
	if (Distance > Radius)
	{
		return;
	}
	FTimerHandle Later;
	GetWorldTimerManager().SetTimer(Later, FTimerDelegate::CreateWeakLambda(this, [this, Location, Radius]
	{
		Stratum::PlaySound(this, TEXT("Block_Set"), Location, SoundVolume, FMath::FRandRange(0.88f, 1.02f), Radius, 0, EStratumSoundCategory::Surroundings);
	}), float(FMath::Clamp(Distance / SpeedOfSound, 0.001, Latest)), false);
}

void AStratumBuilder::SoundMachines(bool bOn)
{
	// It never stops, so it is much less than a block that comes down now and then
	constexpr float LoopShare = 0.35f;
	constexpr float LoopReach = 0.5f;
	if (bOn && !Loop && GetSoundRadius() > 0.f && NumMachines() > 0)
	{
		Loop = Stratum::SpawnLoop(TEXT("Far_Load_Loop"), Climbers[0], LoopShare * SoundVolume, LoopReach * GetSoundRadius(), true, EStratumSoundCategory::Surroundings);
	}
	else if (!bOn && Loop)
	{
		Loop->DestroyComponent();
		Loop = nullptr;
	}
}

void AStratumBuilder::SetUp()
{
	Placed->ClearInstances();
	Placed->SetStaticMesh(BlockMesh);
	for (int32 i = 0; i < MaxMachines; ++i)
	{
		Climbers[i]->SetStaticMesh(ClimberMesh);
		Climbers[i]->SetRelativeScale3D(FVector(MachineScale));
		Arms[i]->SetStaticMesh(ArmMesh);
		Arms[i]->SetRelativeScale3D(FVector(MachineScale));
		Loads[i]->SetStaticMesh(BlockMesh);
		Lamps[i]->SetStaticMesh(LampMesh);
		Lamps[i]->SetRelativeTransform(Lamp);
	}
}

void AStratumBuilder::Show(double Time)
{
	const int32 Machines = NumMachines();
	const bool bReady = BlockMesh && !Blocks.IsEmpty() && Machines > 0 && Cycle > 0.f;
	for (int32 i = bReady ? Machines : 0; i < MaxMachines; ++i)
	{
		Climbers[i]->SetVisibility(false, true);
		Arms[i]->SetVisibility(false);
		Loads[i]->SetVisibility(false);
	}
	if (!bReady)
	{
		return;
	}

	// Block i leaves at i * Step and is let go at i * Step + LowerUntil * Cycle. Forwards until the last machine is back, then backwards.
	const double Step = double(Cycle) / Machines;
	const double Start = (FMath::Clamp(PlacedAtStart, 0, Blocks.Num()) - 1) * Step + LowerUntil * Cycle;
	const double Span = (Blocks.Num() - 1) * Step + Cycle - Start;
	const double Along = FMath::Fmod(Time, 2.0 * Span);
	const double Now = Start + (Along <= Span ? Along : 2.0 * Span - Along);

	ShowPlaced(FMath::Clamp(FMath::FloorToInt32((Now - LowerUntil * Cycle) / Step + 1e-6) + 1, 0, Blocks.Num()));
	for (int32 i = 0; i < Machines; ++i)
	{
		ShowMachine(i, Now, Step);
	}
}

void AStratumBuilder::ShowPlaced(int32 Count)
{
	const int32 Before = Placed->GetInstanceCount();
	if (Count > Before)
	{
		Placed->AddInstances(TArray<FTransform>(&Blocks[Before], Count - Before), false);
	}
	for (int32 i = Before - 1; i >= Count; --i)
	{
		Placed->RemoveInstance(i);
	}
}

void AStratumBuilder::ShowMachine(int32 Machine, double Time, double Step)
{
	const double Rounds = (Time - Machine * Step) / Cycle;
	const int32 Block = FMath::FloorToInt32(Rounds) * NumMachines() + Machine;
	const bool bWorking = Blocks.IsValidIndex(Block);		// otherwise it waits where it cannot be seen
	const double Part = Rounds - FMath::FloorToDouble(Rounds);

	Climbers[Machine]->SetVisibility(bWorking, true);
	Arms[Machine]->SetVisibility(bWorking);
	Loads[Machine]->SetVisibility(bWorking && Part < LowerUntil);
	if (!bWorking)
	{
		return;
	}

	const FVector Post = Posts[Machine];
	const FVector Target = Blocks[Block].GetLocation();
	const double Ride = Part < SwingBackUntil ? Ease(Part, 0.0, RideUntil) : 1.0 - Ease(Part, SwingBackUntil, 1.0);
	const double Swing = Part < RaiseUntil ? Ease(Part, RideUntil, SwingUntil) : 1.0 - Ease(Part, RaiseUntil, SwingBackUntil);
	const double Lower = Part < LowerUntil ? Ease(Part, SwingUntil, LowerUntil) : 1.0 - Ease(Part, LowerUntil, RaiseUntil);

	const FVector2D ToTarget(Target.X - Post.X, Target.Y - Post.Y);
	const double AimYaw = FMath::RadiansToDegrees(FMath::Atan2(ToTarget.Y, ToTarget.X));
	const double StartYaw = FMath::RadiansToDegrees(FMath::Atan2(-Post.Y, -Post.X)) + RestYaw;
	const double Yaw = StartYaw + FMath::FindDeltaAngleDegrees(StartYaw, AimYaw) * Swing;
	const double Reach = FMath::Lerp(double(RestReach), ToTarget.Size(), Swing);
	const double Height = FMath::Lerp(Post.Z, Target.Z + Clearance, Ride) - Clearance * Lower;

	const FRotator ArmRotation(0.0, Yaw, 0.0);
	const FVector Hand = FVector(Post.X, Post.Y, Height) + ArmRotation.Vector() * Reach;
	Climbers[Machine]->SetRelativeLocationAndRotation(FVector(Post.X, Post.Y, Height), FRotator(0.0, StartYaw, 0.0));
	Arms[Machine]->SetRelativeLocationAndRotation(Hand, ArmRotation);
	// Turns with the arm and ends up exactly as the placed block will stand
	const FQuat Turn(FVector::UpVector, FMath::DegreesToRadians(Yaw - AimYaw));
	Loads[Machine]->SetRelativeTransform(FTransform(Turn * Blocks[Block].GetRotation(), Hand, Blocks[Block].GetScale3D()));
}
