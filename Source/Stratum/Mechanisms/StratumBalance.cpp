#include "Mechanisms/StratumBalance.h"

#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/World.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumSound.h"

namespace
{
	constexpr int32 LeftSide = -1;
	constexpr int32 RightSide = -2;
	/** Units: closer than this to its place, nobody sees a difference. */
	constexpr double AtGoal = 0.03;
	/** Units per second. */
	constexpr double AtRest = 0.07;
}

AStratumBalance::AStratumBalance()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	// Before the characters, so that whoever stands on it goes along without a delay
	PrimaryActorTick.TickGroup = TG_PrePhysics;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Left = CreateDefaultSubobject<USceneComponent>(TEXT("Left"));
	Left->SetupAttachment(Root);
	Left->SetMobility(EComponentMobility::Movable);
	Right = CreateDefaultSubobject<USceneComponent>(TEXT("Right"));
	Right->SetupAttachment(Root);
	Right->SetMobility(EComponentMobility::Movable);
	Wheel = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Wheel"));
	Wheel->SetupAttachment(Root);
	Wheel->SetMobility(EComponentMobility::Movable);
	Wheel->SetCollisionProfileName(TEXT("NoCollision"));
	// It moves, so it must not touch the distance map of the scene
	Wheel->bAffectDistanceFieldLighting = false;

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumBalance::BeginPlay()
{
	Super::BeginPlay();

	LeftHome = Left->GetRelativeLocation().Z + double(StartLevel) * StepHeight;
	RightHome = Right->GetRelativeLocation().Z - double(StartLevel) * StepHeight;
	Hoists.SetNum(Loads.Num());
	for (int32 i = 0; i < Loads.Num(); ++i)
	{
		if (Loads[i].Load)
		{
			Hoists[i].Lifted = Loads[i].Load->GetActorLocation();
		}
		else
		{
			UE_LOG(LogStratum, Error, TEXT("%s: load %d is missing"), *Stratum::GetLabel(this), i);
		}
		AddRopes(Loads[i].Ropes, i);
	}
	AddRopes(LeftRopes, LeftSide);
	AddRopes(RightRopes, RightSide);
	Lean = Pull = StartLevel;
}

void AStratumBalance::AddRopes(const TArray<TObjectPtr<AActor>>& Actors, int32 Of)
{
	for (AActor* Actor : Actors)
	{
		if (Actor)
		{
			Ropes.Add({ Actor, Actor->GetActorScale3D(), GetHeightOf(Of), Of });
		}
	}
}

double AStratumBalance::GetHeightOf(int32 Rope) const
{
	if (Rope == LeftSide || Rope == RightSide)
	{
		return (Rope == LeftSide ? Left : Right)->GetComponentLocation().Z;
	}
	return Loads[Rope].Load ? Loads[Rope].Load->GetActorLocation().Z : 0.0;
}

int32 AStratumBalance::GetTiltOf(int32 Which) const
{
	int32 Level = StartLevel;
	for (int32 i = 0; i < Loads.Num(); ++i)
	{
		if (Which & (1 << i))
		{
			Level += Loads[i].bLeft ? Loads[i].Units : -Loads[i].Units;
		}
	}
	return Level;
}

int32 AStratumBalance::FindLoad() const
{
	const AActor* Sender = GetSender();
	return Sender ? Loads.IndexOfByPredicate([Sender](const FStratumBalanceLoad& Load) { return Load.Control == Sender; }) : INDEX_NONE;
}

bool AStratumBalance::CanApply(EStratumControlAction Action) const
{
	const int32 Index = FindLoad();
	return !bSolved && Index != INDEX_NONE && (Action == EStratumControlAction::MoveToEnd ? !IsDown(Index) : Action == EStratumControlAction::MoveToStart && IsDown(Index));
}

bool AStratumBalance::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	const int32 Index = FindLoad();
	Mask ^= 1 << Index;
	if (const AActor* Load = Loads[Index].Load)
	{
		Play(HoistSound, Load->GetActorLocation());
		if (!IsDown(Index) && Hoists[Index].At > 0.98)
		{
			Play(LiftSound, Load->GetActorLocation(), 0.7f);
		}
	}
	Stratum::Track(this, TEXT("Balance"), FString::Printf(TEXT("%s: %s %s, now %+d"), *Stratum::GetLabel(this), *Stratum::GetLabel(Loads[Index].Load), IsDown(Index) ? TEXT("down") : TEXT("up"), GetTilt()));
	if (Loop && !IsActorTickEnabled())
	{
		Loop->FadeIn(0.1f, 1.f, FMath::FRandRange(0.f, 5.f));
	}
	SetActorTickEnabled(true);
	UStratumProgress::RequestSave(this);
	return true;
}

bool AStratumBalance::TickLoads(double Seconds)
{
	/** Per second: how fast a hoist gets to its speed. */
	constexpr double Eager = 5.0;
	bool bThere = true;
	for (int32 i = 0; i < Hoists.Num(); ++i)
	{
		FHoist& Hoist = Hoists[i];
		const double Goal = IsDown(i) ? 1.0 : 0.0;
		if (Hoist.At == Goal)
		{
			continue;
		}
		Hoist.Pace += ((IsDown(i) ? 1.0 : -1.0) - Hoist.Pace) * FMath::Min(Eager * Seconds, 1.0);
		Hoist.At = FMath::Clamp(Hoist.At + Hoist.Pace * Seconds / FMath::Max(double(LoadTime), 0.1), 0.0, 1.0);
		if (Hoist.At == Goal)
		{
			Hoist.Pace = 0.0;
			if (IsDown(i))
			{
				Play(SetSound, Loads[i].Load ? Loads[i].Load->GetActorLocation() : GetActorLocation(), 1.f, 1.08f - 0.06f * Loads[i].Units);
			}
		}
		else
		{
			bThere = false;
		}
	}
	return bThere;
}

void AStratumBalance::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	constexpr double BalanceStep = 1.0 / 120.0;
	/** Per second: how fast the weight of a load comes onto the rope. */
	constexpr double Taut = 6.0;
	const double Rate = UE_DOUBLE_TWO_PI / FMath::Max(double(SwingTime), 0.5);
	const int32 Steps = FMath::Clamp(FMath::CeilToInt32(DeltaSeconds / BalanceStep), 1, 30);
	const double Step = double(DeltaSeconds) / Steps;
	bool bThere = false;
	for (int32 i = 0; i < Steps; ++i)
	{
		bThere = TickLoads(Step);
		int32 Lying = 0;
		for (int32 k = 0; k < Hoists.Num(); ++k)
		{
			Lying |= Hoists[k].At > 0.99 ? 1 << k : 0;
		}
		Pull += (GetTiltOf(Lying) - Pull) * FMath::Min(Taut * Step, 1.0);
		const double Before = Velocity;
		Velocity += (Rate * Rate * (Pull - Lean) - 2.0 * Damping * Rate * Velocity) * Step;
		Lean += Velocity * Step;
		if (Before * Velocity < 0.0 && FMath::Abs(Pull - Lean) > 0.04)
		{
			Play(TurnSound, Wheel->GetComponentLocation(), FMath::Clamp(static_cast<float>(FMath::Abs(Pull - Lean)) * 3.f, 0.25f, 1.f));
		}
	}

	const int32 Goal = GetTilt();
	if (bThere && FMath::Abs(Lean - Goal) < AtGoal && FMath::Abs(Velocity) < AtRest)
	{
		if (Goal == 0 && !bSolved)
		{
			Lock();
		}
		if (FMath::Abs(Lean - Goal) < 0.002 && FMath::Abs(Velocity) < 0.004)
		{
			Lean = Pull = Goal;
			Velocity = 0.0;
			SetActorTickEnabled(false);
		}
	}
	Show();

	if (!LoopSound.IsNone())
	{
		const float Share = FMath::Clamp(static_cast<float>(FMath::Abs(Velocity)) / 1.5f, 0.f, 1.f);
		if (!Loop && Share > 0.02f)
		{
			Loop = Stratum::SpawnLoop(*LoopSound.ToString(), Wheel, 0.f, SoundRadius);
		}
		if (Loop)
		{
			// Never exactly 0, a silent loop would be stopped by the engine
			Loop->SetVolumeMultiplier(FMath::Max(LoopVolume * FMath::Sqrt(Share), 0.001f));
			Loop->SetPitchMultiplier(0.75f + 0.4f * Share);
			if (!IsActorTickEnabled())
			{
				// Kept for the next time. Nothing else would destroy it.
				Loop->FadeOut(0.5f, 0.f);
			}
		}
	}
}

void AStratumBalance::Show()
{
	const auto Raise = [](USceneComponent* Side, double Height)
	{
		FVector Place = Side->GetRelativeLocation();
		Place.Z = Height;
		Side->SetRelativeLocation(Place);
	};
	Raise(Left, LeftHome - Lean * StepHeight);
	Raise(Right, RightHome + Lean * StepHeight);
	Wheel->SetRelativeRotation(FRotator(0.0, 0.0, FMath::RadiansToDegrees(Lean * StepHeight / FMath::Max(double(WheelRadius), 1.0))));

	for (int32 i = 0; i < Loads.Num(); ++i)
	{
		if (AActor* Load = Loads[i].Load)
		{
			const double Lying = GetHeightOf(Loads[i].bLeft ? LeftSide : RightSide) + Loads[i].Rest;
			const double At = Hoists[i].At;
			FVector Place = Hoists[i].Lifted;
			// Soft where it hangs, and with some speed left where it is set down
			Place.Z = FMath::Lerp(Place.Z, Lying, At * At * (2.2 - 1.2 * At));
			Load->SetActorLocation(Place);
		}
	}
	for (const FRope& Rope : Ropes)
	{
		if (AActor* Actor = Rope.Actor.Get())
		{
			constexpr double RopeMesh = 1000.0;
			FVector Scale = Rope.Scale;
			Scale.X = FMath::Max(Scale.X + (Rope.Start - GetHeightOf(Rope.Of)) / RopeMesh, 0.001);
			Actor->SetActorScale3D(Scale);
		}
	}
}

void AStratumBalance::Lock()
{
	bSolved = true;
	Play(LockSound, Right->GetComponentLocation());
	Stratum::Track(this, TEXT("Balance"), FString::Printf(TEXT("%s: in balance"), *Stratum::GetLabel(this)));
	RunEffects();
	UStratumProgress::RequestSave(this);
}

void AStratumBalance::RunEffects()
{
	for (const FStratumControlEffect& Effect : Effects)
	{
		// What a saved game has done already stays as it is
		if (Effect.Delay <= 0.f)
		{
			Send(this, Effect.Target, Effect.Action);
			continue;
		}
		FTimerHandle Later;
		GetWorldTimerManager().SetTimer(Later, FTimerDelegate::CreateWeakLambda(this,
			[this, Receiver = TWeakObjectPtr<AActor>(Effect.Target.Get()), Then = Effect.Action]
			{
				Send(this, Receiver.Get(), Then);
				UStratumProgress::RequestSave(this);
			}), Effect.Delay, false);
	}
}

void AStratumBalance::PutAll()
{
	for (int32 i = 0; i < Hoists.Num(); ++i)
	{
		Hoists[i].At = IsDown(i) ? 1.0 : 0.0;
		Hoists[i].Pace = 0.0;
	}
	Lean = Pull = GetTilt();
	Velocity = 0.0;
	Show();
	SetActorTickEnabled(false);
}

void AStratumBalance::Play(FName Sound, const FVector& Location, float Volume, float Pitch) const
{
	if (!Sound.IsNone())
	{
		Stratum::PlaySound(this, *Sound.ToString(), Location, Volume, Pitch, SoundRadius);
	}
}

void AStratumBalance::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bSolved;
	Out.Count = Mask;
}

void AStratumBalance::LoadState(const FStratumActorState& In)
{
	Mask = In.Count & ((1 << Loads.Num()) - 1);
	bSolved = GetTilt() == 0;
	PutAll();
	if (bSolved)
	{
		// Also if it was saved before they had run: the controls are locked now, so without this the way would stay closed. Once everything else is loaded
		FTimerHandle Later;
		GetWorldTimerManager().SetTimer(Later, this, &AStratumBalance::RunEffects, 0.5f, false);
	}
}
