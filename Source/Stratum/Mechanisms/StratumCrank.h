#pragma once

#include "CoreMinimal.h"
#include "Mechanisms/StratumControl.h"
#include "StratumCrank.generated.h"

class APawn;
class UAudioComponent;

/**
 * A wheel to turn by hand. What it drives follows it all the way, so the player sees at once what the work is for.
 * It turns around the actor's X axis, which points out of the wall.
 *
 * A hand at the wheel moves it around the axis, in whichever direction it likes, and can let go and take hold again.
 * Pointing at it from further away, or a hand that just holds on, turns it by itself. The effects run when it arrives at its end.
 */
UCLASS()
class STRATUM_API AStratumCrank : public AStratumControl
{
	GENERATED_BODY()

public:
	AStratumCrank();

	/** Optional. Its way from start to end is the whole way of the crank. It needs no power for that. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Crank")
	TObjectPtr<AStratumMover> Driven;

	/** True if it sits on what it drives, like the wheel of a cradle. Quitting half way then starts at the beginning, where the player can get at it. */
	bool RidesAlong() const;

	/** Turns for the whole way. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crank", meta = (ClampMin = "0.1"))
	float TurnsNeeded = 2.5f;

	/** When it turns by itself. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crank", meta = (ClampMin = "1", Units = "deg/s"))
	float TurnSpeed = 180.f;

	/** Part of the whole way that it runs back per second while nobody holds it. 0: it stays where it is. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crank", meta = (ClampMin = "0"))
	float ReturnSpeed = 0.f;

	/** Clicks in at the end and stays there for good. Otherwise the effects run every time it gets there. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crank")
	bool bLatchAtEnd = true;

	/** 0 at the start, 1 at the end. */
	UFUNCTION(BlueprintPure, Category = "Crank")
	float GetProgress() const { return static_cast<float>(Turned / GetWholeWay()); }

	const UStaticMeshComponent* GetWheel() const { return Wheel; }

	/** The middle of the knob, seen from the wheel. Of every wheel, see control_shapes.py. */
	static const FVector Knob;

	virtual void Tick(float DeltaSeconds) override;

	/** The wheel is large and easy to point at, so nobody has to bend down to it. */
	virtual bool CanTakeFromAfar() const override { return true; }
	virtual bool IsForWholeHand() const override { return true; }
	virtual FStratumUse GetUse() const override;
	virtual void BeginInteract(const FStratumInteraction& Interaction) override;
	virtual void EndInteract(const FStratumInteraction& Interaction) override;
	virtual bool GetGrip(const FStratumInteraction& Interaction, FStratumGrip& Grip) const override;
	virtual void SaveState(FStratumActorState& Out) const override;
	virtual void LoadState(const FStratumActorState& In) override;

protected:
	virtual void BeginPlay() override;
	virtual void SetHighlight(float Value) override;
	virtual void SetLamp(float Value) override;
	virtual bool HasPower() const override { return Turned < GetWholeWay(); }
	virtual bool IsSpent() const override { return bLatchAtEnd && bUsed; }
	virtual bool KeepsState() const override { return true; }

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Crank")
	TObjectPtr<UStaticMeshComponent> Wheel;

private:
	/** Whoever holds the wheel. */
	struct FGrip
	{
		TWeakObjectPtr<APawn> Pawn;
		TWeakObjectPtr<USceneComponent> Source;
	};

	/** In degrees. */
	double GetWholeWay() const { return FMath::Max(TurnsNeeded, 0.1f) * 360.0; }

	void TakeHold();
	/** False if whoever holds it went away or opened the menu. */
	bool IsHeld() const;
	void LetGo();

	/** Both return how far the wheel turns in this frame, in degrees. */
	double FollowHand(float DeltaSeconds);
	double TurnByItself(float DeltaSeconds);

	/** Seen from the axis of the wheel, in the directions of the crank. */
	FVector ToWheel(const FVector& Location) const;
	void Arrive();
	void ShowWheel();
	void UpdateSound(double Degrees, float DeltaSeconds);
	void FeelIt(float Strength, float Seconds) const;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Loop;

	/** The last one turns the wheel. The other hand may take hold before the first one lets go. */
	TArray<FGrip, TInlineAllocator<2>> Grips;

	/** The way so far in degrees, whichever direction the wheel was turned in. */
	double Turned = 0.0;
	double TurnedAtPress = 0.0;
	/** What the wheel shows. */
	double WheelAngle = 0.0;
	FQuat WheelRest = FQuat::Identity;
	double ClickedAt = 0.0;

	/** Since the hand took hold: where that was, how far the wheel turned and in which direction. */
	bool bByHand = false;
	bool bHandMoves = false;
	FVector HandStart = FVector::ZeroVector;
	double TurnedAtGrip = 0.0;
	double TurnedByHand = 0.0;
	double HandAngle = 0.0;
	bool bHandAngleKnown = false;
	float HeldStill = 0.f;

	/** Part of TurnSpeed while it turns by itself. */
	float Pace = 0.f;
	float Loudness = 0.f;
	/** Its effects did nothing, so it has to be used again. */
	bool bSlipped = false;
};
