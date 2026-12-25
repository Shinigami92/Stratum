#include "Mechanisms/StratumCarefulMover.h"

#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"

AStratumCarefulMover::AStratumCarefulMover()
{
}

bool AStratumCarefulMover::IsSomebodyInTheWay() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn)
	{
		return false;
	}
	const FVector Place = (GetActorTransform().InverseTransformPositionNoScale(Pawn->GetActorLocation()) - KeepOutCenter).GetAbs();
	return Place.X < KeepOutExtent.X && Place.Y < KeepOutExtent.Y && Place.Z < KeepOutExtent.Z;
}

void AStratumCarefulMover::Tick(float DeltaSeconds)
{
	constexpr float SoftStop = 0.8f;

	// Its own time runs slower and slower until it stands, so everything else is up to AStratumMover
	const float Before = Pace;
	Pace = FMath::FInterpConstantTo(Pace, IsSomebodyInTheWay() ? 0.f : 1.f, DeltaSeconds, 1.f / SoftStop);
	if (Pace != Before)
	{
		SetLoopShare(Pace);
	}
	Super::Tick(Pace * DeltaSeconds);
}
