#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StratumMood.generated.h"

class UBoxComponent;

/** The fine things in the air around the eyes: dust, soot, droplets. They only show where light falls on them. */
struct FStratumAir
{
	float Amount = 0.f;
	float Size = 0.3f;
	float Sway = 14.f;
	FLinearColor Color = FLinearColor::White;
	FVector Drift = FVector::ZeroVector;

	static FStratumAir Blend(const FStratumAir& From, const FStratumAir& To, float Part);
};

/** Mist and light from everywhere at one moment, with heights in the world. */
struct FStratumLook
{
	float FogDensity = 0.f;
	float FogHeightFalloff = 0.f;
	/** World height at which the mist has its density. */
	double FogZ = 0.0;
	FLinearColor FogColor = FLinearColor::Black;
	FLinearColor FogGlow = FLinearColor::Black;
	float FogMaxOpacity = 1.f;
	float FogStartDistance = 0.f;
	float SecondFogDensity = 0.f;
	float SecondFogHeightFalloff = 0.f;
	double SecondFogZ = 0.0;
	float AmbientIntensity = 0.f;
	FLinearColor AmbientColor = FLinearColor::White;
	float SunIntensity = 0.f;
	FLinearColor SunColor = FLinearColor::White;
	FQuat SunRotation = FQuat::Identity;
	float Exposure = 0.f;
	FLinearColor BackdropTint = FLinearColor::Black;
	float Wind = 1.f;
	FStratumAir Air;

	/** The same mist, only described from another height. */
	void MeasureFogAt(double Z);

	/** From one look to another. Both have to be measured at the same height. */
	static FStratumLook Blend(const FStratumLook& From, const FStratumLook& To, float Part);
};

/**
 * How mist and light from everywhere look while the player is in this box, see AStratumAtmosphere.
 * The defaults are those of the big shaft.
 */
UCLASS()
class STRATUM_API AStratumMood : public AActor
{
	GENERATED_BODY()

public:
	AStratumMood();

	/** Half the size of the box. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mood", meta = (Units = "cm"))
	FVector Extent = FVector(500.f, 500.f, 200.f);

	/** Where boxes overlap, the higher one counts. Among equals it is the smaller box. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mood")
	int32 Priority = 0;

	/** Seconds until everything looks like this after the player came in. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mood", meta = (ClampMin = "0", Units = "s"))
	float BlendTime = 3.f;

	/** As in the height fog of the engine. 0.008 is the big shaft. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mist", meta = (ClampMin = "0"))
	float FogDensity = 0.008f;

	/** How fast it gets thinner upwards: half as thick every 1000 / this cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mist", meta = (ClampMin = "0.0001"))
	float FogHeightFalloff = 0.01f;

	/** The mist has its density at the height of this actor plus this. Below it is thicker. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mist", meta = (Units = "cm"))
	float FogHeightOffset = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mist")
	FLinearColor FogColor = FLinearColor(0.017f, 0.025f, 0.036f);

	/** Added in the direction of the light from above. The engine multiplies it with the brightness of that light, so without SunIntensity there is no glow. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mist")
	FLinearColor FogGlow = FLinearColor(0.07f, 0.105f, 0.155f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mist", meta = (ClampMin = "0", ClampMax = "1"))
	float FogMaxOpacity = 0.98f;

	/** The mist begins this far from the eyes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mist", meta = (ClampMin = "0", Units = "cm"))
	float FogStartDistance = 0.f;

	/** A second layer, for example a thick one on the ground. 0 is none. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mist", meta = (ClampMin = "0"))
	float SecondFogDensity = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mist", meta = (ClampMin = "0.0001"))
	float SecondFogHeightFalloff = 0.2f;

	/** From the height of the first layer. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mist", meta = (Units = "cm"))
	float SecondFogHeightOffset = 0.f;

	/** Light from everywhere. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Light", meta = (ClampMin = "0"))
	float AmbientIntensity = 0.08f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Light")
	FColor AmbientColor = FColor(150, 175, 215);

	/** Weak light from one direction, without shadows. It shines through walls. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Light", meta = (ClampMin = "0"))
	float SunIntensity = 0.2f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Light")
	FColor SunColor = FColor(185, 205, 255);

	/** -90 is straight down. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Light", meta = (Units = "deg"))
	float SunPitch = -68.f;

	/** In the world, not relative to this box. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Light", meta = (Units = "deg"))
	float SunYaw = 25.f;

	/** Exposure bias of the camera in stops, brighter by one is twice as bright. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Light")
	float Exposure = 2.f;

	/** Added to the black behind everything. Mist covers it like any other surface. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Light")
	FLinearColor BackdropTint = FLinearColor(0.f, 0.f, 0.f);

	/** How much is in the air, 0 is nothing. 1 is about three motes per cubic meter, 2 is the most there is. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dust", meta = (ClampMin = "0", ClampMax = "2"))
	float DustAmount = 0.f;

	/** Half the width of a mote. They differ, this is the middle. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dust", meta = (ClampMin = "0", Units = "cm"))
	float DustSize = 0.3f;

	/** How far a mote wanders around its way. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dust", meta = (ClampMin = "0", Units = "cm"))
	float DustSway = 14.f;

	/** Of the motes themselves. How bright they are comes from the lamps around them. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dust")
	FLinearColor DustColor = FLinearColor(0.7f, 0.7f, 0.7f);

	/** Where all of them go, in cm per second and in the directions of the world. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dust")
	FVector DustDrift = FVector(0.f, 0.f, -1.5f);

	bool Contains(const FVector& Location) const;
	double GetVolume() const;
	FStratumLook GetLook() const;

	virtual void OnConstruction(const FTransform& Transform) override;

protected:
	/** How much of the wind, the rumble and the creaking of the big shaft can be heard here. See UStratumAmbience. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound", meta = (ClampMin = "0"))
	float Wind = 1.f;

	/** Only drawn in the editor. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mood")
	TObjectPtr<UBoxComponent> Box;
};
