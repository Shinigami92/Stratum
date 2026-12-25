#include "World/StratumMood.h"

#include "Components/BoxComponent.h"

namespace
{
	/** Density of one layer of mist at another height. The engine lets it fall by half every 1000 / Falloff cm. */
	float GetDensityAt(float Density, float Falloff, double FromZ, double ToZ)
	{
		// No real place needs more than this, and it keeps the number finite
		constexpr double MaxSteps = 20.0;
		return Density * static_cast<float>(FMath::Pow(2.0, FMath::Clamp(Falloff / 1000.0 * (FromZ - ToZ), -MaxSteps, MaxSteps)));
	}
}

void FStratumLook::MeasureFogAt(double Z)
{
	FogDensity = GetDensityAt(FogDensity, FogHeightFalloff, FogZ, Z);
	SecondFogDensity = GetDensityAt(SecondFogDensity, SecondFogHeightFalloff, SecondFogZ, Z);
	FogZ = SecondFogZ = Z;
}

FStratumLook FStratumLook::Blend(const FStratumLook& From, const FStratumLook& To, float Part)
{
	const auto Mix = [Part](const auto& A, const auto& B) { return FMath::Lerp(A, B, Part); };
	FStratumLook Out;
	Out.FogDensity = Mix(From.FogDensity, To.FogDensity);
	Out.FogHeightFalloff = Mix(From.FogHeightFalloff, To.FogHeightFalloff);
	Out.FogZ = To.FogZ;
	Out.FogColor = Mix(From.FogColor, To.FogColor);
	Out.FogGlow = Mix(From.FogGlow, To.FogGlow);
	Out.FogMaxOpacity = Mix(From.FogMaxOpacity, To.FogMaxOpacity);
	Out.FogStartDistance = Mix(From.FogStartDistance, To.FogStartDistance);
	Out.SecondFogDensity = Mix(From.SecondFogDensity, To.SecondFogDensity);
	// A layer that is not there has no shape of its own
	Out.SecondFogHeightFalloff = From.SecondFogDensity <= 0.f ? To.SecondFogHeightFalloff
		: To.SecondFogDensity <= 0.f ? From.SecondFogHeightFalloff : Mix(From.SecondFogHeightFalloff, To.SecondFogHeightFalloff);
	Out.SecondFogZ = To.SecondFogZ;
	Out.AmbientIntensity = Mix(From.AmbientIntensity, To.AmbientIntensity);
	Out.AmbientColor = Mix(From.AmbientColor, To.AmbientColor);
	Out.SunIntensity = Mix(From.SunIntensity, To.SunIntensity);
	Out.SunColor = Mix(From.SunColor, To.SunColor);
	Out.SunRotation = FQuat::Slerp(From.SunRotation, To.SunRotation, Part);
	Out.Exposure = Mix(From.Exposure, To.Exposure);
	Out.BackdropTint = Mix(From.BackdropTint, To.BackdropTint);
	Out.Wind = Mix(From.Wind, To.Wind);
	return Out;
}

AStratumMood::AStratumMood()
{
	PrimaryActorTick.bCanEverTick = false;

	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	SetRootComponent(Box);
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetGenerateOverlapEvents(false);
	Box->InitBoxExtent(Extent);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumMood::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Box->SetBoxExtent(Extent, false);
}

bool AStratumMood::Contains(const FVector& Location) const
{
	const FVector Local = GetActorTransform().InverseTransformPosition(Location).GetAbs();
	return Local.X <= Extent.X && Local.Y <= Extent.Y && Local.Z <= Extent.Z;
}

double AStratumMood::GetVolume() const
{
	const FVector Size = (Extent * GetActorScale3D()).GetAbs();
	return Size.X * Size.Y * Size.Z;
}

FStratumLook AStratumMood::GetLook() const
{
	FStratumLook Look;
	Look.FogDensity = FogDensity;
	Look.FogHeightFalloff = FogHeightFalloff;
	Look.FogZ = GetActorLocation().Z + FogHeightOffset;
	Look.FogColor = FogColor;
	Look.FogGlow = FogGlow;
	Look.FogMaxOpacity = FogMaxOpacity;
	Look.FogStartDistance = FogStartDistance;
	Look.SecondFogDensity = SecondFogDensity;
	Look.SecondFogHeightFalloff = SecondFogHeightFalloff;
	Look.SecondFogZ = Look.FogZ + SecondFogHeightOffset;
	Look.AmbientIntensity = AmbientIntensity;
	Look.AmbientColor = FLinearColor(AmbientColor);
	Look.SunIntensity = SunIntensity;
	Look.SunColor = FLinearColor(SunColor);
	Look.SunRotation = FRotator(SunPitch, SunYaw, 0.f).Quaternion();
	Look.Exposure = Exposure;
	Look.BackdropTint = BackdropTint;
	Look.Wind = Wind;
	return Look;
}
