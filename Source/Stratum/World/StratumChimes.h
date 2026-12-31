#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/StratumInteractable.h"
#include "StratumChimes.generated.h"

class UBoxComponent;
class UStaticMesh;
class UStaticMeshComponent;

/**
 * Pipes on strings that sound in the wind. The wind moves what hangs in their middle, and that strikes them. So does everybody who walks into them,
 * a hand that touches them, and whoever uses them: then the pipe that is pointed at sounds, so one can play on them.
 * Every pipe has a tone of its own. The origin is where all of it hangs from.
 */
UCLASS()
class STRATUM_API AStratumChimes : public AActor, public IStratumInteractable
{
	GENERATED_BODY()

public:
	AStratumChimes();

	static constexpr int32 MaxPipes = 6;

	/** In a circle around the middle, the first one towards +X. Their origins are where their strings begin. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Chimes")
	TArray<TObjectPtr<UStaticMesh>> PipeMeshes;

	/** From the middle to the pipes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Chimes", meta = (ClampMin = "1", Units = "cm"))
	float Ring = 10.5f;

	/** How far below the origin their strings begin, and that of the piece in the middle. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Chimes", meta = (Units = "cm"))
	float Drop = 23.f;

	/** Below that: how long the strings are, and where the piece in the middle strikes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Chimes", meta = (Units = "cm"))
	float StringLength = 10.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Chimes", meta = (Units = "cm"))
	float StrikesAt = 36.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Chimes", meta = (Units = "cm"))
	float StrikerRadius = 4.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Chimes", meta = (Units = "cm"))
	float PipeRadius = 1.7f;

	/** S_<Name>_1 is the tone of the first pipe, and so on. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName ToneSound = TEXT("Chime");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float Volume = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (Units = "cm"))
	float SoundRadius = 2600.f;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual FStratumUse GetUse() const override;
	virtual void BeginInteract(const FStratumInteraction& Interaction) override;

protected:
	virtual void BeginPlay() override;

	/** The piece everything is tied to. It hangs still. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Chimes")
	TObjectPtr<UStaticMeshComponent> Top;

	/** What strikes the pipes, with what the wind takes hold of. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Chimes")
	TObjectPtr<UStaticMeshComponent> Striker;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Chimes")
	TArray<TObjectPtr<UStaticMeshComponent>> Pipes;

	/** What can be pointed at. Nobody stops at it. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Chimes")
	TObjectPtr<UBoxComponent> Reach;

private:
	/** Something that hangs on a string. Seen from the actor. */
	struct FHanging
	{
		FVector From = FVector::ZeroVector;
		/** How far it hangs to the side for every cm it hangs down, and how fast that changes. */
		FVector2D Lean = FVector2D::ZeroVector;
		FVector2D Speed = FVector2D::ZeroVector;
		/** Where the part begins that can be touched, and where it ends. */
		double Begin = 0.0;
		double End = 1.0;
		double Radius = 1.0;
		/** Of its swing, in radians per second. */
		double Rate = 4.0;
		double LastTone = -1.0;
		bool bTouched = false;

		FVector GetPoint(double Below) const;
	};

	/** Somebody who may touch it: an upright line with a radius. */
	struct FTouch
	{
		TWeakObjectPtr<const USceneComponent> Who;
		FVector Location = FVector::ZeroVector;
		FVector Velocity = FVector::ZeroVector;
		double HalfLine = 0.0;
		double Radius = 0.0;
	};

	void PutMeshes();
	void FindTouches(double Seconds);
	void Blow(double Seconds);
	void Step(double Seconds);
	void Meet(FHanging& Hanging, int32 Pipe, const FTouch& Touch);
	/** Two of them knock against each other this far below their strings. `First`, `Second`: number of a pipe, or none. */
	void Knock(FHanging& A, int32 First, double WeightA, FHanging& B, int32 Second, double WeightB, double Below);
	void Sound(int32 Pipe, double Strength);
	void Show();

	/** The pipes, and the striker as the last one. */
	TArray<FHanging> Hanging;
	TArray<FTouch> Touches;
	double NextGust = 1.0;
	int32 LastStruck = INDEX_NONE;
};
