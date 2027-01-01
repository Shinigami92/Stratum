#include "World/StratumTrail.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Core/StratumGraphics.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PawnMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Player/StratumCharacterBase.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumLightSphere.h"
#include "World/StratumLoadArea.h"
#include "World/StratumSound.h"

namespace
{
	TAutoConsoleVariable<bool> CVarTrailLit(TEXT("stratum.TrailLit"), false, TEXT("All lamps along the way are on, also where nobody has been. For measurements and pictures, not saved."));

	/** Seconds between two looks at where the player is. */
	constexpr float CheckInterval = 0.1f;
	/** cm. Whoever is farther away after one look was put there, and has not passed what lies between. A teleport in VR is shorter. */
	constexpr double LongestStep = 1200.0;
	/** cm from the middle of the body up and down to a lamp. Beyond that it belongs to another floor. */
	constexpr double HighestAbove = 480.0;
	constexpr double LowestBelow = 260.0;
	/** cm/s. Whoever falls faster than that has not been here. */
	constexpr double FastFall = 700.0;
	/** A lamp tries twice in vain, then it burns. Seconds since it got power. */
	struct FStart
	{
		float SecondTry;
		float Burns;
	};

	/** Each has a sound of its own, made for these times: lamp_on() in make_sounds_strata.py. Never more than two tries, because this is also seen in VR. */
	constexpr FStart Starts[] = { { 0.27f, 0.64f }, { 0.19f, 0.72f }, { 0.36f, 0.6f } };
	constexpr float RiseTime = 0.3f;
	/** Until even the slowest one burns as bright as it gets. */
	constexpr float StartTime = 1.05f;

	float GetBrightness(float Time, const FStart& Start)
	{
		const auto Try = [Time](float At, float Level) { return Level * FMath::SmoothStep(At, At + 0.03f, Time) * (1.f - FMath::SmoothStep(At + 0.06f, At + 0.14f, Time)); };
		return FMath::Max3(Try(0.f, 0.4f), Try(Start.SecondTry, 0.55f), FMath::SmoothStep(Start.Burns, Start.Burns + RiseTime, Time));
	}
}

AStratumTrail::AStratumTrail()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	for (int32 i = 0; i < MaxMeshes; ++i)
	{
		UInstancedStaticMeshComponent* Glass = CreateDefaultSubobject<UInstancedStaticMeshComponent>(*FString::Printf(TEXT("Glass_%d"), i));
		Glass->SetupAttachment(GetRootComponent());
		Glass->SetMobility(EComponentMobility::Movable);
		Glass->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Glass->SetCastShadow(false);
		Glass->bAffectDistanceFieldLighting = false;
		Glass->NumCustomDataFloats = 1;
		Glasses.Add(Glass);
	}

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumTrail::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Rebuild();
}

void AStratumTrail::BeginPlay()
{
	Super::BeginPlay();
	Rebuild();
	if (Lamps.IsEmpty() || Meshes.IsEmpty() || Meshes.Num() > MaxMeshes || Meshes.Contains(nullptr))
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has no lamps, or its meshes are not right"), *Stratum::GetLabel(this));
	}
	// Not all of them in the same frame
	GetWorldTimerManager().SetTimer(CheckTimer, this, &AStratumTrail::Check, CheckInterval, true, FMath::FRandRange(0.f, CheckInterval));
}

void AStratumTrail::Rebuild()
{
	for (int32 i = 0; i < Glasses.Num(); ++i)
	{
		Glasses[i]->ClearInstances();
		Glasses[i]->SetStaticMesh(Meshes.IsValidIndex(i) ? Meshes[i] : nullptr);
	}
	States.SetNum(Lamps.Num());
	for (int32 i = 0; i < Lamps.Num(); ++i)
	{
		if (Glasses.IsValidIndex(Lamps[i].Mesh))
		{
			States[i].Instance = Glasses[Lamps[i].Mesh]->AddInstance(Lamps[i].Glass);
		}
		if (States[i].bOn)
		{
			ShowOn(i);
		}
	}
}

void AStratumTrail::Check()
{
	const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	const AStratumCharacterBase* Body = Cast<AStratumCharacterBase>(Pawn);
	if (CVarTrailLit.GetValueOnGameThread())
	{
		for (int32 i = 0; i < Lamps.Num(); ++i)
		{
			Show(i, 1.f);
		}
		GetWorldTimerManager().ClearTimer(CheckTimer);
		return;
	}
	if (!Pawn || !Progress || !Progress->IsReady() || (Body && Body->IsFrozen()) || (bNeedsPower && !bPowered))
	{
		Last.Reset();
		return;
	}

	const FVector Now = Pawn->GetActorLocation();
	// Whoever teleports or rides past has passed it too
	const FVector Before = Last.IsSet() && FVector::DistSquared(Last.GetValue(), Now) < FMath::Square(LongestStep) ? Last.GetValue() : Now;
	Last = Now;
	const UPawnMovementComponent* Movement = Pawn->GetMovementComponent();
	if (Movement && Movement->IsFalling() && Pawn->GetVelocity().Z < -FastFall)
	{
		return;
	}

	FVector Eyes;
	FRotator View;
	PC->GetPlayerViewPoint(Eyes, View);
	bool bLeft = false;
	for (int32 i = 0; i < Lamps.Num(); ++i)
	{
		if (States[i].bOn)
		{
			continue;
		}
		bLeft = true;
		const FVector Lamp = GetActorTransform().TransformPosition(Lamps[i].Glass.GetLocation());
		const FVector Closest = FMath::ClosestPointOnSegment(Lamp, Before, Now);
		const double Up = Lamp.Z - Closest.Z;
		if (Up < HighestAbove && Up > -LowestBelow && FVector::DistSquared(Lamp, Closest) < FMath::Square(Lamps[i].Reach) && IsSeen(Closest + Eyes - Now, Lamps[i]))
		{
			TurnOn(i);
		}
	}
	if (!bLeft)
	{
		GetWorldTimerManager().ClearTimer(CheckTimer);
	}
}

bool AStratumTrail::IsSeen(const FVector& Eyes, const FStratumTrailLamp& Lamp) const
{
	// Not the lamp itself: the collision of a wall may be a plain box in front of its relief
	constexpr double InFront = 60.0;
	constexpr double Tolerance = 25.0;
	const FVector Glass = Lamp.Glass.GetLocation();
	const FVector Goal = GetActorTransform().TransformPosition(Glass + (Lamp.Light - Glass).GetSafeNormal() * InFront);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumTrail), false, GetWorld()->GetFirstPlayerController()->GetPawn());
	FHitResult Hit;
	return !GetWorld()->LineTraceSingleByChannel(Hit, Eyes, Goal, ECC_Visibility, Params) || FVector::DistSquared(Hit.ImpactPoint, Goal) < FMath::Square(Tolerance);
}

void AStratumTrail::TurnOn(int32 Index)
{
	FLamp& State = States[Index];
	State.bOn = true;
	State.Time = -FMath::FRandRange(0.f, 0.15f);
	// Never twice the same in a row
	LastStart = (LastStart + FMath::RandRange(1, UE_ARRAY_COUNT(Starts) - 1)) % UE_ARRAY_COUNT(Starts);
	State.Start = LastStart;
	SetActorTickEnabled(true);
	Stratum::Track(this, TEXT("Trail"), Lamps[Index].Name.ToString());
	UE_LOG(LogStratum, Verbose, TEXT("Lamp %s comes on"), *Lamps[Index].Name.ToString());
	UStratumProgress::RequestSave(this);
}

void AStratumTrail::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	bool bBusy = false;
	for (int32 i = 0; i < States.Num(); ++i)
	{
		FLamp& State = States[i];
		if (!State.bOn || State.Time >= StartTime)
		{
			continue;
		}
		const float Before = State.Time;
		State.Time += DeltaSeconds;
		if (Before <= 0.f && State.Time > 0.f && !Sound.IsNone())
		{
			// All of them are about as loud where the player makes them come on, near or far. With one radius for all, those in large halls could not be heard.
			constexpr float RadiusPerReach = 3.5f;
			constexpr float SmallestRadius = 1600.f;
			// Hardly any difference in pitch, so that it stays together with the light and one knows it again
			Stratum::PlaySound(this, *FString::Printf(TEXT("%s_%d"), *Sound.ToString(), State.Start + 1), GetActorTransform().TransformPosition(Lamps[i].Glass.GetLocation()), Volume,
				FMath::FRandRange(0.98f, 1.02f), FMath::Max(Lamps[i].Reach * RadiusPerReach, SmallestRadius));
		}
		Show(i, GetBrightness(State.Time, Starts[State.Start]));
		bBusy |= State.Time < StartTime;
	}
	SetActorTickEnabled(bBusy);
}

void AStratumTrail::ShowOn(int32 Index)
{
	States[Index].bOn = true;
	States[Index].Time = StartTime;
	Show(Index, 1.f);
}

void AStratumTrail::Show(int32 Index, float Level)
{
	const FStratumTrailLamp& Lamp = Lamps[Index];
	FLamp& State = States[Index];
	if (Glasses.IsValidIndex(Lamp.Mesh) && State.Instance != INDEX_NONE)
	{
		Glasses[Lamp.Mesh]->SetCustomDataValue(State.Instance, 0, Level, true);
	}

	if (!State.Light.IsValid() && Level > 0.f && Lamp.Intensity > 0.f)
	{
		UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
		Light->SetupAttachment(GetRootComponent());
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetRelativeLocation(Lamp.Light);
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetIntensity(Lamp.Intensity * Level);
		Light->SetAttenuationRadius(Lamp.Radius);
		Light->SetLightColor(FLinearColor(LightColor));
		Light->SetCastShadows(Lamp.bShadows);
		UStratumGraphics::SetUpLamp(*Light);
		Light->RegisterComponent();
		AddInstanceComponent(Light);
		State.Light = Light;
		AStratumLoadArea::Include(*Light);
	}
	if (UPointLightComponent* Light = State.Light.Get())
	{
		Light->SetIntensity(Lamp.Intensity * Level);
	}

	if (!State.Haze.IsValid() && Level > 0.f && Lamp.Haze.X > 0.0 && HazeMesh && HazeMaterial)
	{
		UStaticMeshComponent* Haze = NewObject<UStaticMeshComponent>(this);
		Haze->SetupAttachment(GetRootComponent());
		Haze->SetMobility(EComponentMobility::Movable);
		Haze->SetStaticMesh(HazeMesh);
		Haze->SetMaterial(0, HazeMaterial);
		Haze->SetRelativeLocation(Lamp.HazeAt);
		constexpr double SphereRadius = 50.0;
		Haze->SetRelativeScale3D(Lamp.Haze / SphereRadius);
		Haze->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Haze->SetCastShadow(false);
		Haze->bAffectDistanceFieldLighting = false;
		// As haze() in map_lib.py: color, where it ends at the top, noise, size of the noise
		Haze->SetCustomPrimitiveDataFloat(4, -1.6f);
		Haze->SetCustomPrimitiveDataFloat(5, 4.f);
		Haze->RegisterComponent();
		AddInstanceComponent(Haze);
		State.Haze = Haze;
		AStratumLoadArea::Include(*Haze);
	}
	if (UStaticMeshComponent* Haze = State.Haze.Get())
	{
		const FLinearColor Color = Lamp.HazeColor * Level;
		Haze->SetCustomPrimitiveDataVector4(0, FVector4(Color.R, Color.G, Color.B, 0.0));
	}
}

void AStratumTrail::LightUpTo(const AStratumLightSphere& Sphere)
{
	for (int32 i = 0; i < Lamps.Num(); ++i)
	{
		if (Sphere.TrailBefore.Contains(Lamps[i].Name))
		{
			ShowOn(i);
		}
	}
}

bool AStratumTrail::CanApply(EStratumControlAction Action) const
{
	return Action == EStratumControlAction::PowerOn && bNeedsPower && !bPowered;
}

bool AStratumTrail::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	bPowered = true;
	UStratumProgress::RequestSave(this);
	return true;
}

void AStratumTrail::SaveState(FStratumActorState& Out) const
{
	Out.bPowered = bPowered;
	for (int32 i = 0; i < States.Num(); ++i)
	{
		if (States[i].bOn)
		{
			Out.Names.Add(Lamps[i].Name);
		}
	}
}

void AStratumTrail::LoadState(const FStratumActorState& In)
{
	// Saves from before there was power have bPowered too, but lamps that need it were not in them
	bPowered = In.bPowered;
	for (int32 i = 0; i < Lamps.Num(); ++i)
	{
		if (In.Names.Contains(Lamps[i].Name))
		{
			ShowOn(i);
		}
	}
}
