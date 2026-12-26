#include "World/StratumSteamJet.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"
#include "World/StratumSound.h"

namespace
{
	/** The last puff is gone this long after the burst, as in JET of Tools/Editor/build_effects.py. */
	constexpr float HangsFor = 2.6f;
}

AStratumSteamJet::AStratumSteamJet()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	Jet = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Jet"));
	SetRootComponent(Jet);
	Jet->SetMobility(EComponentMobility::Movable);
	Jet->SetCollisionProfileName(TEXT("NoCollision"));
	Jet->SetCastShadow(false);
	Jet->SetVisibility(false);
}

void AStratumSteamJet::BeginPlay()
{
	Super::BeginPlay();
	Jet->SetVisibility(false);
	WaitForNext();
}

void AStratumSteamJet::WaitForNext()
{
	if (Pause.Y > 0.f)
	{
		GetWorldTimerManager().SetTimer(PauseTimer, this, &AStratumSteamJet::MaybeLetOff, FMath::FRandRange(FMath::Max(Pause.X, 0.5f), FMath::Max(Pause.Y, 0.6f)), false);
	}
}

void AStratumSteamJet::MaybeLetOff()
{
	constexpr double Near = 7000.0;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (PC && PC->GetPawn() && FVector::Dist(PC->GetPawn()->GetActorLocation(), GetActorLocation()) < Near)
	{
		LetOff();
	}
	WaitForNext();
}

bool AStratumSteamJet::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	LetOff();
	return true;
}

void AStratumSteamJet::LetOff()
{
	if (IsActorTickEnabled())
	{
		return;
	}
	Age = 0.f;
	Jet->SetVisibility(true);
	SetActorTickEnabled(true);
	Tick(0.f);
	if (Volume > 0.f)
	{
		Stratum::PlaySound(this, TEXT("Steam_Burst"), GetActorLocation(), Volume, FMath::FRandRange(0.93f, 1.07f), SoundRadius);
	}
}

void AStratumSteamJet::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	if (Age > Burst + HangsFor)
	{
		Jet->SetVisibility(false);
		SetActorTickEnabled(false);
		return;
	}
	Jet->SetCustomPrimitiveDataVector4(0, FVector4(Age, Burst, Reach, Gain));
}
