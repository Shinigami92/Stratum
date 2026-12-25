#include "Mechanisms/StratumBlinds.h"

#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Stratum.h"
#include "World/StratumSound.h"

AStratumBlinds::AStratumBlinds()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	SlatInstances = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("SlatInstances"));
	SlatInstances->SetupAttachment(Root);
	SlatInstances->SetMobility(EComponentMobility::Movable);
	SlatInstances->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SlatInstances->SetGenerateOverlapEvents(false);
	// Moving instances would refresh the distance map of the scene every frame, see "Edge darkening" in docs/DESIGN.md
	SlatInstances->bAffectDistanceFieldLighting = false;

	Blocker = CreateDefaultSubobject<UBoxComponent>(TEXT("Blocker"));
	Blocker->SetupAttachment(Root);
	Blocker->SetMobility(EComponentMobility::Movable);
	Blocker->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Blocker->SetGenerateOverlapEvents(false);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumBlinds::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Build();
}

void AStratumBlinds::BeginPlay()
{
	Super::BeginPlay();
	if (!SlatMesh)
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has no mesh for its slats"), *GetName());
	}
	Build();
}

void AStratumBlinds::Build()
{
	const FVector2D Area(SlatSize.Y, Slats * GetPitch());
	Blocker->SetBoxExtent(0.5 * FVector(FMath::Max(SlatSize.X, 10.0), bVertical ? Area.Y : Area.X, bVertical ? Area.X : Area.Y));

	SlatInstances->SetStaticMesh(SlatMesh);
	SlatInstances->ClearInstances();
	Places.Reset();
	if (SlatMesh)
	{
		Show();
		SlatInstances->AddInstances(Places, false);
	}
}

double AStratumBlinds::GetTurnTime() const
{
	// Without gathering, the last slat is done exactly at the end.
	constexpr double Part = 0.4;
	return FMath::Max(double(OpenTime) - WaveTime, 0.1) * (bGather ? Part : 1.0);
}

double AStratumBlinds::GetTurnStart(int32 Index) const
{
	return Slats > 1 ? FMath::Min(double(WaveTime), double(OpenTime)) * Index / (Slats - 1) : 0.0;
}

void AStratumBlinds::Show()
{
	// The mesh is moved and scaled so that it fills SlatSize around the axis it turns on.
	const FBoxSphereBounds Whole = SlatMesh->GetBounds();
	const FVector Size = 2.0 * Whole.BoxExtent;
	const FVector Scale(SlatSize.X / FMath::Max(Size.X, 0.01), SlatSize.Y / FMath::Max(Size.Y, 0.01), SlatSize.Z / FMath::Max(Size.Z, 0.01));
	const FQuat Lay = bVertical ? FQuat(FVector::XAxisVector, UE_DOUBLE_HALF_PI) : FQuat::Identity;

	// Plates that overlap lie at a small angle, or they would go through each other.
	const double Pitch = GetPitch();
	const double Closed = Overlap > 0.f ? FMath::Asin(FMath::Min(1.3 * SlatSize.X / Pitch, 0.7)) : 0.0;
	const double Open = FMath::DegreesToRadians(double(OpenAngle));

	// The first slat pulls the others along, each as soon as it touches it.
	const double Gathered = FMath::Min(1.1 * SlatSize.X / FMath::Max(FMath::Sin(Open), 0.2), Pitch);
	const double TurnTime = GetTurnTime();
	double First = GetClosedPlace(0);
	if (bGather && Clock > TurnTime)
	{
		const double Part = FMath::SmoothStep(0.0, 1.0, (Clock - TurnTime) / FMath::Max(OpenTime - TurnTime, 0.1));
		First = FMath::Lerp(First, GetClosedPlace(Slats - 1) - (Slats - 1) * Gathered, Part);
	}

	Places.SetNum(FMath::Max(Slats, 0));
	for (int32 Index = 0; Index < Places.Num(); ++Index)
	{
		const double Turned = FMath::SmoothStep(0.0, 1.0, (Clock - GetTurnStart(Index)) / TurnTime);
		const FQuat Rotation = Lay * FQuat(FVector::YAxisVector, FMath::Lerp(Closed, Open, Turned));
		const double Across = FMath::Max(GetClosedPlace(Index), First + Index * Gathered);
		Places[Index] = FTransform(Rotation, ToLocal(Across) - Rotation.RotateVector(Whole.Origin * Scale), Scale);
	}
}

void AStratumBlinds::Clack(double Before) const
{
	if (ClackSound.IsNone())
	{
		return;
	}
	constexpr int32 MaxClacks = 12;
	const int32 Every = FMath::Max(FMath::DivideAndRoundUp(Slats, MaxClacks), 1);
	const double TurnTime = GetTurnTime();
	for (int32 Index = 0; Index < Slats; Index += Every)
	{
		// At the end of its turn, whichever way it goes
		const double Moment = GetTurnStart(Index) + (bOpen ? TurnTime : 0.0);
		if (bOpen ? Before < Moment && Clock >= Moment : Before > Moment && Clock <= Moment)
		{
			Stratum::PlaySound(this, *ClackSound.ToString(), GetActorTransform().TransformPosition(ToLocal(GetClosedPlace(Index))), 0.8f, FMath::FRandRange(0.92f, 1.08f), SoundRadius);
		}
	}
}

bool AStratumBlinds::IsPlayerInside() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn)
	{
		return false;
	}
	const FBox Wall = FBox::BuildAABB(FVector::ZeroVector, Blocker->GetUnscaledBoxExtent());
	const FVector Body = GetActorTransform().InverseTransformPosition(Pawn->GetActorLocation());
	return Wall.ExpandBy(FVector(60.0, 60.0, 100.0)).IsInside(Body);
}

bool AStratumBlinds::UpdateBlocker()
{
	const bool bFree = bGather && Clock > GetTurnTime();
	const bool bIsFree = Blocker->GetCollisionEnabled() == ECollisionEnabled::NoCollision;
	if (bFree == bIsFree)
	{
		return true;
	}
	if (!bFree && IsPlayerInside())
	{
		return false;
	}
	Blocker->SetCollisionEnabled(bFree ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
	return true;
}

void AStratumBlinds::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	const double End = bOpen ? double(OpenTime) : 0.0;
	if (Clock != End)
	{
		const double Before = Clock;
		Clock = FMath::Clamp(Clock + (bOpen ? DeltaSeconds : -DeltaSeconds), 0.0, double(OpenTime));
		if (SlatMesh)
		{
			Show();
			SlatInstances->BatchUpdateInstancesTransforms(0, Places, false, false, true);
		}
		Clack(Before);
		if (Clock == End && Loop)
		{
			Loop->FadeOut(0.3f, 0.f);
		}
	}
	if (UpdateBlocker() && Clock == End)
	{
		SetActorTickEnabled(false);
	}
}

bool AStratumBlinds::CanApply(EStratumControlAction Action) const
{
	switch (Action)
	{
	case EStratumControlAction::Toggle:			return true;
	case EStratumControlAction::PowerOn:
	case EStratumControlAction::MoveToEnd:		return !bOpen;
	case EStratumControlAction::MoveToStart:	return bOpen;
	default:									return false;
	}
}

bool AStratumBlinds::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	const double End = bOpen ? double(OpenTime) : 0.0;
	const bool bRests = Clock == End;
	bOpen = !bOpen;
	if (bRests)
	{
		if (Loop)
		{
			Loop->FadeIn(0.2f, 1.f, FMath::FRandRange(0.f, 5.f));
		}
		else if (!LoopSound.IsNone())
		{
			Loop = Stratum::SpawnLoop(*LoopSound.ToString(), Root, LoopVolume, SoundRadius);
		}
	}
	SetActorTickEnabled(true);
	Stratum::Track(this, TEXT("Blinds"), FString::Printf(TEXT("%s %s"), *Stratum::GetLabel(this), bOpen ? TEXT("open") : TEXT("close")));
	UStratumProgress::RequestSave(this);
	return true;
}

void AStratumBlinds::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bOpen;
}

void AStratumBlinds::LoadState(const FStratumActorState& In)
{
	bOpen = In.bOn;
	Clock = bOpen ? double(OpenTime) : 0.0;
	if (SlatMesh)
	{
		Show();
		SlatInstances->BatchUpdateInstancesTransforms(0, Places, false, false, true);
	}
	if (Loop)
	{
		Loop->Stop();
	}
	// Ticks on only if the player stands where the closed blinds have to be.
	SetActorTickEnabled(!UpdateBlocker());
}
