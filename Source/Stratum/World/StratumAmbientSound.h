#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StratumAmbientSound.generated.h"

class AStratumMover;
class UAudioComponent;

/**
 * A loop at a fixed place: the hum of a lamp, steam, the wind behind a door.
 * With a Door, volume and dullness follow how far it is open, also halfway and while it closes.
 */
UCLASS()
class STRATUM_API AStratumAmbientSound : public AActor
{
	GENERATED_BODY()

public:
	AStratumAmbientSound();

	/** Name without S_, for example Hum_Loop. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound")
	FName SoundName = TEXT("Wind_Loop");

	/** With a door: the volume when it is fully open. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float Volume = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0.1"))
	float Pitch = 1.f;

	/** Silent beyond this distance. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "50", Units = "Centimeters"))
	float Radius = 1500.f;

	/** Optional. This sound comes through the gap of this door. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound|Door")
	TObjectPtr<AStratumMover> Door;

	/** The door is open at the start of its movement and closes towards the end. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound|Door")
	bool bOpenAtStart = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound|Door", meta = (ClampMin = "0"))
	float ClosedVolume = 0.06f;

	/** Only tones below this frequency get through the closed door. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound|Door", meta = (ClampMin = "100", ClampMax = "20000", Units = "Hertz"))
	float ClosedLowPass = 600.f;

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	void UpdateDoor();

	UPROPERTY(VisibleAnywhere, Category = "Sound")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Loop;

	float LastOpen = -1.f;
};
