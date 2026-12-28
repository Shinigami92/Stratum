#include "Mechanisms/StratumPendulum.h"

#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/World.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumSound.h"

namespace
{
	/** Below this nobody sees it move any more. */
	constexpr double Still = UE_DOUBLE_PI / 180.0 * 0.12;
	/** A bit more than what it needs to strike: how far it swings at most. */
	constexpr double Spare = 1.12;
}

AStratumPendulum::AStratumPendulum()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	PrimaryActorTick.TickGroup = TG_PrePhysics;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Arm = CreateDefaultSubobject<USceneComponent>(TEXT("Arm"));
	Arm->SetupAttachment(Root);
	Arm->SetMobility(EComponentMobility::Movable);

	const auto Part = [this](const TCHAR* Name, USceneComponent* Parent)
	{
		UStaticMeshComponent* Made = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Made->SetupAttachment(Parent);
		Made->SetMobility(EComponentMobility::Movable);
		Made->SetCollisionProfileName(TEXT("NoCollision"));
		// It moves, so it must not touch the distance map of the scene
		Made->bAffectDistanceFieldLighting = false;
		return Made;
	};
	Weight = Part(TEXT("Weight"), Arm);
	PullRope = Part(TEXT("PullRope"), Root);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumPendulum::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Apply();
}

void AStratumPendulum::BeginPlay()
{
	Super::BeginPlay();
	Apply();
}

double AStratumPendulum::GetRate() const
{
	constexpr double Gravity = 981.0;
	return FMath::Sqrt(Gravity / FMath::Max(double(Length), 1.0));
}

double AStratumPendulum::GetReach() const
{
	return FMath::Sqrt(FMath::Square(Angle) + FMath::Square(Velocity / GetRate()));
}

bool AStratumPendulum::CanApply(EStratumControlAction Action) const
{
	return !bStruck && Action != EStratumControlAction::PowerOff;
}

bool AStratumPendulum::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	/** It hangs still for a moment at the far end. Whoever pulls there is early, but right. */
	constexpr double AtEnd = 0.8;
	const double Reach = GetReach();
	const bool bAtRest = Reach < 4.0 * Still;
	const bool bRight = bAtRest || Velocity < 0.0 || Angle > AtEnd * Reach;
	if (bAtRest)
	{
		Velocity = -0.35 * FMath::DegreesToRadians(double(Gain)) * GetRate();
	}
	if (bRight && !bPulled)
	{
		bPulled = true;
		Wanted = FMath::Min(Reach + FMath::DegreesToRadians(double(Gain)) * (bCareless ? double(CarelessShare) : 1.0), Spare * FMath::DegreesToRadians(double(StrikeAngle)));
		Play(PullSound, 1.f);
	}
	else if (!bRight)
	{
		bCareless = true;
		Play(PullSound, 0.35f);
	}
	Stratum::Track(this, TEXT("Pendulum"), FString::Printf(TEXT("%s pulled %s at %.0f degrees"), *Stratum::GetLabel(this), bRight ? TEXT("right") : TEXT("wrong"), GetAngle()));
	SetActorTickEnabled(true);
	// A wrong pull is answered like one that did nothing: weaker in the hand, and the handle blinks. So it can be told without sound
	return bRight;
}

void AStratumPendulum::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	constexpr double LongestStep = 1.0 / 240.0;
	/** 1 per second: how fast it gets to the swing it is meant to have. */
	constexpr double Pace = 1.6;
	const double Rate = GetRate();
	const int32 Steps = FMath::Clamp(FMath::CeilToInt32(DeltaSeconds / LongestStep), 1, 60);
	const double Step = double(DeltaSeconds) / Steps;
	for (int32 i = 0; i < Steps; ++i)
	{
		const double Before = Velocity;
		Wanted *= FMath::Exp(-Step / FadeTime);
		const double Reach = FMath::Max(GetReach(), 0.1 * Still);
		Velocity += (-FMath::Square(Rate) * FMath::Sin(Angle) + Pace * FMath::Clamp((Wanted - Reach) / Reach, -1.0, 1.0) * Velocity) * Step;
		Angle += Velocity * Step;

		if (!bStruck && Velocity > 0.0 && Angle >= FMath::DegreesToRadians(double(StrikeAngle)))
		{
			Strike();
			break;
		}
		if (Before * Velocity < 0.0)
		{
			// It turns around. Once it goes away from the puller again, the next pull counts
			bPulled = bPulled && Velocity < 0.0;
			bCareless = bCareless && Velocity < 0.0;
			Play(TurnSound, FMath::Clamp(static_cast<float>(FMath::Abs(Angle) / FMath::DegreesToRadians(double(StrikeAngle))), 0.f, 1.f));
		}
	}
	if (GetReach() < Still && Wanted < Still)
	{
		Angle = Velocity = Wanted = 0.0;
		SetActorTickEnabled(false);
	}
	Apply();
}

void AStratumPendulum::Strike()
{
	/** What is left of its speed after it hit something as heavy as itself, and how far it still swings. */
	constexpr double Rebound = -0.45;
	constexpr double Left = 0.45;
	bStruck = true;
	Velocity *= Rebound;
	Wanted = Left * FMath::DegreesToRadians(double(StrikeAngle));
	Play(StrikeSound, 1.f);
	Stratum::Track(this, TEXT("Pendulum"), FString::Printf(TEXT("%s strikes"), *Stratum::GetLabel(this)));
	RunEffects();
	UStratumProgress::RequestSave(this);
}

void AStratumPendulum::RunEffects()
{
	for (const FStratumControlEffect& Effect : Effects)
	{
		if (Effect.Delay <= 0.f)
		{
			Send(this, Effect.Target, Effect.Action);
			continue;
		}
		++PendingEffects;
		FTimerHandle Later;
		GetWorldTimerManager().SetTimer(Later, FTimerDelegate::CreateWeakLambda(this,
			[this, Receiver = TWeakObjectPtr<AActor>(Effect.Target.Get()), Then = Effect.Action]
			{
				Send(this, Receiver.Get(), Then);
				if (--PendingEffects == 0)
				{
					UStratumProgress::RequestSave(this);
				}
			}), Effect.Delay, false);
	}
}

void AStratumPendulum::Apply()
{
	Arm->SetRelativeRotation(FRotator(FMath::RadiansToDegrees(Angle), 0.0, 0.0));
	const FVector Tied = Arm->GetRelativeRotation().RotateVector(FVector(0.0, 0.0, -Length) + PullAt);
	const FVector Way = Tied - PullFrom;
	constexpr double RopeMesh = 1000.0;
	PullRope->SetRelativeLocationAndRotation(PullFrom, Way.ToOrientationQuat());
	PullRope->SetRelativeScale3D(FVector(Way.Size() / RopeMesh, PullThickness, PullThickness));
}

void AStratumPendulum::Play(FName Sound, float Volume) const
{
	if (!Sound.IsNone() && Volume > 0.05f)
	{
		Stratum::PlaySound(this, *Sound.ToString(), Weight->Bounds.Origin, Volume, 1.f, SoundRadius);
	}
}

void AStratumPendulum::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bStruck;
	Out.Count = PendingEffects;
}

void AStratumPendulum::LoadState(const FStratumActorState& In)
{
	bStruck = In.bOn;
	bPulled = false;
	bCareless = false;
	Angle = Velocity = Wanted = 0.0;
	Apply();
	SetActorTickEnabled(false);
	if (bStruck && In.Count > 0)
	{
		// Saved while its effects still waited. Nobody can strike a second time, so without this the way would stay closed.
		FTimerHandle Later;
		GetWorldTimerManager().SetTimer(Later, this, &AStratumPendulum::RunEffects, 1.f, false);
	}
}
