#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StratumMover.generated.h"

class UStaticMeshComponent;

/** Moves one mesh between two positions at constant speed. Doors and lifts are both movers. */
UCLASS()
class STRATUM_API AStratumMover : public AActor
{
	GENERATED_BODY()

public:
	AStratumMover();

	/** End position, relative to the start. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover", meta = (MakeEditWidget))
	FVector EndOffset = FVector(0.f, 0.f, 300.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover", meta = (ClampMin = "1", Units = "CentimetersPerSecond"))
	float Speed = 100.f;

	/** Without power the mover ignores its controls. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mover")
	bool bPowered = true;

	UFUNCTION(BlueprintCallable, Category = "Mover")
	void MoveTo(bool bEnd);

	/** Sends the mover to the opposite end. While moving, it reverses. */
	UFUNCTION(BlueprintCallable, Category = "Mover")
	void Toggle() { MoveTo(!bTargetEnd); }

	UFUNCTION(BlueprintPure, Category = "Mover")
	bool IsMoving() const { return IsActorTickEnabled(); }

	/** 0 at the start, 1 at the end. */
	UFUNCTION(BlueprintPure, Category = "Mover")
	float GetProgress() const { return Progress; }

	virtual void Tick(float DeltaSeconds) override;

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mover")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mover")
	TObjectPtr<UStaticMeshComponent> MovingMesh;

private:
	float Progress = 0.f;
	bool bTargetEnd = false;
};
