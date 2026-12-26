#include "World/StratumLoosePlate.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"
#include "World/StratumSound.h"

namespace
{
	/** From here on it trembles and creaks. */
	constexpr double CloseBy = 1500.0;
}

AStratumLoosePlate::AStratumLoosePlate()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Floor = CreateDefaultSubobject<UBoxComponent>(TEXT("Floor"));
	Floor->SetupAttachment(Root);
	Floor->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Floor->SetGenerateOverlapEvents(false);
	Floor->CanCharacterStepUpOn = ECB_Yes;

	Hinge = CreateDefaultSubobject<USceneComponent>(TEXT("Hinge"));
	Hinge->SetupAttachment(Root);
	Hinge->SetMobility(EComponentMobility::Movable);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Hinge);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionProfileName(TEXT("NoCollision"));
	Mesh->bAffectDistanceFieldLighting = false;

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumLoosePlate::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Floor->SetBoxExtent(0.5 * Size, false);
	Floor->SetRelativeLocation(FVector(0.0, 0.0, -0.5 * Size.Z));
	Hinge->SetRelativeLocationAndRotation(FVector(Edge, 0.0, -Size.Z), FRotator(-Lean, 0.0, 0.0));
	Mesh->SetRelativeLocation(FVector(-Edge, 0.0, Size.Z));
	Angle = Lean;
}

void AStratumLoosePlate::BeginPlay()
{
	Super::BeginPlay();
	Angle = Lean;
	GetWorldTimerManager().SetTimer(CheckTimer, this, &AStratumLoosePlate::Check, 0.05f, true, FMath::FRandRange(0.f, 0.05f));
}

void AStratumLoosePlate::Check()
{
	const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn || !Progress || !Progress->IsReady())
	{
		return;
	}
	/** Around the plate, so that nobody is half on it, and as high as a jump. */
	constexpr double Rim = 45.0, High = 260.0;
	const FVector Local = GetActorTransform().InverseTransformPositionNoScale(Pawn->GetActorLocation());
	const bool bOver = FMath::Abs(Local.X) < 0.5 * Size.X + Rim && FMath::Abs(Local.Y) < 0.5 * Size.Y + Rim && Local.Z > 0.0 && Local.Z < High;
	const double Away = Local.Size();
	SetActorTickEnabled(Away < CloseBy);

	if (When == EStratumLooseWhen::Near)
	{
		bool bNow = Away < AtLeast;
		if (!bNow && Away < SeenFrom)
		{
			FVector Eyes;
			FRotator Rotation;
			PC->GetPlayerViewPoint(Eyes, Rotation);
			constexpr double Seen = 0.88;
			bNow = FVector::DotProduct((GetActorLocation() - Eyes).GetSafeNormal(), Rotation.Vector()) > Seen;
		}
		if (bNow)
		{
			GiveWay();
		}
		return;
	}

	if (bOver && !bPlayerOn && Pawn->GetVelocity().Z > -10.0)
	{
		bPlayerOn = bStoodOn = true;
		Play(StepSound, 1.f, 2500.f);
	}
	else if (!bOver && bPlayerOn)
	{
		GiveWay();
	}
}

void AStratumLoosePlate::GiveWay()
{
	GetWorldTimerManager().ClearTimer(CheckTimer);
	bPlayerOn = false;
	bGone = true;
	Clock = 0.0;
	Play(CreakSound, 1.f, 3000.f);
	Stratum::Track(this, TEXT("Loose"), Stratum::GetLabel(this));
	SetActorTickEnabled(true);
	UStratumProgress::RequestSave(this);
}

void AStratumLoosePlate::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	const double Now = GetWorld()->GetTimeSeconds();
	if (!bGone)
	{
		if (bPlayerOn)
		{
			// Pressed down flat. It must not move below somebody's feet
			Angle = FMath::FInterpTo(Angle, 0.0, double(DeltaSeconds), 14.0);
		}
		else
		{
			// Never the same twice, and it stops now and then
			const double Wind = FMath::PerlinNoise1D(static_cast<float>(Now * 1.7)) * FMath::Max(0.0, 0.35 + FMath::PerlinNoise1D(static_cast<float>(Now * 0.31 + 40.0)) * 1.3);
			Angle = FMath::FInterpTo(Angle, Lean + Tremble * 2.0 * Wind, double(DeltaSeconds), 9.0);
			if (Now >= NextCreak)
			{
				if (NextCreak > 0.0)
				{
					Play(CreakSound, FMath::FRandRange(0.35f, 0.6f), 1800.f);
				}
				NextCreak = Now + FMath::FRandRange(2.2, 5.0);
			}
		}
		Hinge->SetRelativeRotation(FRotator(-Angle, 0.0, 0.0));
		return;
	}

	constexpr double Gravity = 981.0;
	/** Off the edge at this angle, and gone after this many seconds. */
	constexpr double LetsGo = 52.0, Longest = 7.0;
	const double Before = Clock;
	Clock += DeltaSeconds;
	if (Clock < Warning)
	{
		// It jerks once and holds for a moment
		Hinge->SetRelativeRotation(FRotator(-Angle - 1.6 * FMath::Sin(FMath::Min(Clock / 0.12, 1.0) * UE_DOUBLE_PI * 0.5), 0.0, 0.7 * FMath::Sin(Clock * 40.0) * FMath::Exp(-9.0 * Clock)));
		return;
	}
	if (Before < Warning)
	{
		Angle += 1.6;
		Floor->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Play(SlipSound, 1.f, 4000.f);
	}
	if (!bFalls)
	{
		// Slowly at first, like everything that tips
		Spin += (26.0 + 3.4 * Angle) * DeltaSeconds;
		Angle += Spin * DeltaSeconds;
		Hinge->SetRelativeRotation(FRotator(-Angle, 0.0, 0.0));
		if (Angle >= LetsGo)
		{
			bFalls = true;
			// What its middle does at this moment
			const FVector Arm = GetActorTransform().TransformVectorNoScale(FRotator(-Angle, 0.0, 0.0).RotateVector(FVector(-Edge + 0.25 * Size.X, 0.0, 0.0)));
			Velocity = FVector::CrossProduct(GetActorRightVector() * FMath::DegreesToRadians(Spin), Arm) + GetActorForwardVector() * 60.0;
		}
	}
	else
	{
		Velocity.Z -= Gravity * DeltaSeconds;
		Angle += 0.8 * Spin * DeltaSeconds;
		Hinge->AddWorldOffset(Velocity * DeltaSeconds);
		Hinge->SetRelativeRotation(FRotator(-Angle, 0.12 * (Angle - LetsGo), 0.0));
		if (CrashAfter > 0.f && !bCrashed && Clock > Warning + CrashAfter)
		{
			bCrashed = true;
			Play(CrashSound, 1.f, 12000.f);
		}
	}
	if (Clock > Longest)
	{
		SetGone();
	}
}

void AStratumLoosePlate::SetGone()
{
	bGone = true;
	Floor->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetVisibility(false);
	SetActorTickEnabled(false);
	GetWorldTimerManager().ClearTimer(CheckTimer);
}

void AStratumLoosePlate::Play(FName Sound, float Volume, float Radius) const
{
	if (!Sound.IsNone())
	{
		Stratum::PlaySound(this, *Sound.ToString(), Mesh->Bounds.Origin, Volume, FMath::FRandRange(0.94f, 1.06f), Radius);
	}
}

void AStratumLoosePlate::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bGone;
}

void AStratumLoosePlate::LoadState(const FStratumActorState& In)
{
	if (In.bOn)
	{
		SetGone();
	}
}
