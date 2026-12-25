#include "World/StratumEnding.h"

#include "Components/BoxComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Mechanisms/StratumControl.h"
#include "Mechanisms/StratumMover.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "UI/StratumMenu.h"

AStratumEnding::AStratumEnding()
{
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	SetRootComponent(Box);
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetBoxExtent(Extent);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumEnding::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Box->SetBoxExtent(Extent);
}

void AStratumEnding::BeginPlay()
{
	Super::BeginPlay();
	bool bWanted = bEnabled;
#if !UE_BUILD_SHIPPING
	// For tests of places behind the last finished one
	bWanted &= !FParse::Param(FCommandLine::Get(), TEXT("StratumNoEnding"));
#endif
	if (bWanted)
	{
		GetWorldTimerManager().SetTimer(CheckTimer, this, &AStratumEnding::Check, 0.2f, true);
	}
}

void AStratumEnding::Check()
{
	UWorld* World = GetWorld();
	const UStratumProgress* Progress = World->GetSubsystem<UStratumProgress>();
	const APlayerController* PC = World->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (bShown || !Pawn || !Progress || !Progress->IsReady() || (Door && Door->GetProgress() < 1.f))
	{
		return;
	}

	const FVector Local = GetActorTransform().InverseTransformPositionNoScale(Pawn->GetActorLocation()).GetAbs();
	if (ArrivedAt < 0.0)
	{
		if (Local.X < Extent.X && Local.Y < Extent.Y && Local.Z < Extent.Z)
		{
			ArrivedAt = World->GetTimeSeconds();
			UE_LOG(LogStratum, Log, TEXT("The end of the demo was reached"));
			Stratum::Track(this, TEXT("Ending"));
		}
		return;
	}

	const double Now = World->GetTimeSeconds();
	if (UsedAt < 0.0 && Control && Control->IsUsed())
	{
		UsedAt = Now;
	}
	const bool bWaited = Control && UsedAt < 0.0 ? Now - ArrivedAt >= LongDelay : Now - FMath::Max(ArrivedAt, UsedAt) >= Delay;

	// From here on it does not matter where the player goes, but nobody is interrupted while walking. If the menu can't open right now, it is tried again.
	const bool bStands = Pawn->GetVelocity().Size2D() < 10.0;
	UStratumMenu* Menu = World->GetSubsystem<UStratumMenu>();
	if (bWaited && bStands && Menu && Menu->ShowEnding(Note))
	{
		bShown = true;
		GetWorldTimerManager().ClearTimer(CheckTimer);
		UStratumProgress::RequestSave(this);
	}
}

void AStratumEnding::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bShown;
}

void AStratumEnding::LoadState(const FStratumActorState& In)
{
	bShown = In.bOn;
}
