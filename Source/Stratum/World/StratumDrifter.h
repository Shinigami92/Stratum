#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "Mechanisms/StratumSwitchable.h"
#include "StratumDrifter.generated.h"

class UAudioComponent;
class UStaticMeshComponent;

/**
 * Something huge that slowly turns or travels in the distance. Only to look at: no collision, no shadow. Without power it stands still until a control starts it.
 * With bLeaves it stands there until then, whatever bPowered says, and goes away for good.
 */
UCLASS()
class STRATUM_API AStratumDrifter : public AActor, public IStratumSwitchable, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumDrifter();

	/** Degrees per second around the actor's own axes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter")
	FRotator TurnRate = FRotator::ZeroRotator;

	/** There and back between the start and this offset, in the actor's own directions. The scale of the actor doesn't stretch it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter", meta = (MakeEditWidget))
	FVector Travel = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter", meta = (ClampMin = "0", Units = "CentimetersPerSecond"))
	float Speed = 200.f;

	/** Where on the way it starts: 0 at the start, 1 at the other end, 2 back again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter", meta = (ClampMin = "0", ClampMax = "2"))
	float Phase = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter")
	bool bPowered = true;

	/** Seconds until it moves at full speed after it got power. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter", meta = (ClampMin = "0", Units = "s"))
	float StartTime = 8.f;

	/** Heard at Speaker when it starts. Names as in Stratum::PlaySound, none is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter")
	FName StartSound;

	/** Relative to the actor. What is huge and far away would be silent, so its sound comes from closer. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter", meta = (MakeEditWidget))
	FVector Speaker = FVector::ZeroVector;

	/** Goes to Travel once when it gets power, faster and faster up to Speed. There it disappears and never comes back, also in a loaded game. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter")
	bool bLeaves = false;

	/** Only with bLeaves. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter", meta = (ClampMin = "1", Units = "CentimetersPerSecondSquared"))
	float LeaveAcceleration = 60.f;

	/** Heard at the mesh while it moves. Names as in Stratum::PlaySound, none is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter")
	FName LoopSound;

	/** Up to 4, for what has to be noticed from far away. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter", meta = (ClampMin = "0", ClampMax = "4"))
	float LoopVolume = 1.f;

	/** How far the loop can be heard. It gets quieter over the whole distance. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drifter", meta = (ClampMin = "1", Units = "cm"))
	float LoopRadius = 60000.f;

	/** True once something with bLeaves is gone. */
	UFUNCTION(BlueprintPure, Category = "Drifter")
	bool HasLeft() const { return bGone; }

	/** How far along Travel it is. */
	double GetTraveled() const { return Traveled; }

	/** Degrees it has turned since the level began, on all axes together. For what it drives, see AStratumFollower. */
	double GetTurned() const { return Turned; }

	virtual void Tick(float DeltaSeconds) override;

	virtual bool ApplyAction(EStratumControlAction Action) override;
	virtual bool CanApply(EStratumControlAction Action) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Drifter")
	TObjectPtr<USceneComponent> Root;

	/** Moves inside the actor, so the actor keeps its place in the level. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Drifter")
	TObjectPtr<UStaticMeshComponent> Mesh;

private:
	void TickLeaving(float DeltaSeconds);
	/** Puts the mesh where it is on its way to and fro. */
	void PlaceMesh();
	void SetGone();
	void UpdateSound(float Loudness, float Pitch);

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Loop;

	double Traveled = 0.0;
	double Turned = 0.0;
	/** Part of the full speed, 0 to 1. */
	float Pace = 0.f;

	bool bLeaving = false;
	bool bGone = false;
	/** Seconds since it began to leave. */
	double LeaveClock = 0.0;
};
