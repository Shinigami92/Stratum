#include "Player/StratumMovementComponent.h"

bool UStratumMovementComponent::StepUp(const FVector& GravDir, const FVector& Delta, const FHitResult& Hit, FStepDownResult* OutStepDownResult)
{
	if (Super::StepUp(GravDir, Delta, Hit, OutStepDownResult))
	{
		return true;
	}
	/** cm, a bit less than a player walks in a 60th of a second. */
	constexpr double Enough = 6.0;
	const double Length = Delta.Size();
	return Length > UE_KINDA_SMALL_NUMBER && Length < Enough && Super::StepUp(GravDir, Delta * (Enough / Length), Hit, OutStepDownResult);
}
