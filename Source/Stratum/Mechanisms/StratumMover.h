#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumMover.generated.h"

class UAudioComponent;
class UStaticMeshComponent;

/** Moves one mesh between two positions at constant speed. Doors and lifts are both movers. */
UCLASS()
class STRATUM_API AStratumMover : public AActor, public IStratumSwitchable, public IStratumSaveable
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

	/** Heard at the moving mesh while it moves. Names as in Stratum::PlaySound, none is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName LoopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float LoopVolume = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName StartSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName StopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (Units = "cm"))
	float SoundRadius = 4000.f;

	/** Returns false without power. */
	UFUNCTION(BlueprintCallable, Category = "Mover")
	bool MoveTo(bool bEnd);

	/** Sends the mover to the opposite end. While moving, it reverses. */
	UFUNCTION(BlueprintCallable, Category = "Mover")
	bool Toggle() { return MoveTo(!bTargetEnd); }

	UFUNCTION(BlueprintPure, Category = "Mover")
	bool IsMoving() const { return IsActorTickEnabled(); }

	/** 0 at the start, 1 at the end. */
	UFUNCTION(BlueprintPure, Category = "Mover")
	float GetProgress() const { return Progress; }

	UFUNCTION(BlueprintPure, Category = "Mover")
	UStaticMeshComponent* GetMovingMesh() const { return MovingMesh; }

	virtual void Tick(float DeltaSeconds) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mover")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mover")
	TObjectPtr<UStaticMeshComponent> MovingMesh;

private:
	void PlayOnce(FName Sound) const;
	void StartLoop();
	void StopLoop();

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Loop;

	float Progress = 0.f;
	bool bTargetEnd = false;
};
