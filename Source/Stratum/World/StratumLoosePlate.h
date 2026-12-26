#pragma once

#include "CoreMinimal.h"
#include "Core/StratumSaveable.h"
#include "GameFramework/Actor.h"
#include "StratumLoosePlate.generated.h"

class UBoxComponent;
class UStaticMeshComponent;

/** When a loose plate gives way. */
UENUM(BlueprintType)
enum class EStratumLooseWhen : uint8
{
	/** Before the player gets there. */
	Near,
	/** Once the player has stood on it and is off again. */
	Left
};

/**
 * A plate that nothing holds any more. It trembles and creaks while the player is close, and gives way a single time: its +X side tips down over an edge, then it falls and is gone for good.
 *
 * Never a trap. It never falls with the player on it: it either goes before they get there or after they have left it, and what lies below or behind it has to be a way without it.
 * The actor sits in the middle of its upper side. What one stands on is a box that never moves, only the mesh trembles.
 */
UCLASS()
class STRATUM_API AStratumLoosePlate : public AActor, public IStratumSaveable
{
	GENERATED_BODY()

public:
	AStratumLoosePlate();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loose")
	EStratumLooseWhen When = EStratumLooseWhen::Left;

	/** Length, width and thickness. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loose")
	FVector Size = FVector(265.f, 170.f, 6.f);

	/** The edge it tips over, along its own X from the middle. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loose", meta = (Units = "cm"))
	float Edge = 0.f;

	/** How it lies there, around that edge. Positive: the +X side is lower. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loose", meta = (Units = "deg"))
	float Lean = 1.2f;

	/** How far it trembles around that. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loose", meta = (ClampMin = "0", Units = "deg"))
	float Tremble = 0.7f;

	/** Only for Near: how close the player gets if they look at it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loose", meta = (Units = "cm"))
	float SeenFrom = 950.f;

	/** Only for Near: and how close if they never look. Far enough that nobody gets onto it before it goes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loose", meta = (Units = "cm"))
	float AtLeast = 560.f;

	/** Seconds from the first crack until it moves. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loose", meta = (ClampMin = "0", Units = "s"))
	float Warning = 0.55f;

	/** Seconds after which one hears it hit something far below. 0 is never. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loose", meta = (ClampMin = "0", Units = "s"))
	float CrashAfter = 3.2f;

	/** Names as in Stratum::PlaySound, none is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName CreakSound = TEXT("Plate_Creak");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName StepSound = TEXT("Plate_Step");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName SlipSound = TEXT("Plate_Slip");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName CrashSound = TEXT("Plate_Crash");

	/** True once it has let go. */
	UFUNCTION(BlueprintPure, Category = "Loose")
	bool IsGone() const { return bGone; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Loose")
	TObjectPtr<USceneComponent> Root;

	/** What one stands on. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Loose")
	TObjectPtr<UBoxComponent> Floor;

	/** Sits on the edge and turns there. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Loose")
	TObjectPtr<USceneComponent> Hinge;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Loose")
	TObjectPtr<UStaticMeshComponent> Mesh;

private:
	/** Looks a few times a second how close the player is. */
	void Check();
	void GiveWay();
	void SetGone();
	void Play(FName Sound, float Volume, float Radius) const;

	FTimerHandle CheckTimer;
	/** The player has stood on it. */
	bool bStoodOn = false;
	bool bPlayerOn = false;
	/** The first crack was heard. It counts as gone from here on, also in a saved game. */
	bool bGone = false;
	/** Seconds since then. */
	double Clock = 0.0;
	double NextCreak = 0.0;
	/** Degrees around the edge, and degrees per second. */
	double Angle = 0.0;
	double Spin = 0.0;
	/** Once it is off the edge. */
	bool bFalls = false;
	bool bCrashed = false;
	FVector Velocity = FVector::ZeroVector;
};
