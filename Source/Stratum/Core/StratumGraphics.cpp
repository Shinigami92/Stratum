#include "Core/StratumGraphics.h"

#include "Components/LocalLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumRayTracing.h"
#include "Engine/Engine.h"
#include "Engine/Level.h"
#include "Engine/Light.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "RHIGlobals.h"
#include "Stratum.h"

namespace StratumGraphics
{
	/** Mark the changed variables, so they can be taken back. */
	const FName ShadowTag(TEXT("StratumShadows"));
	const FName DistanceTag(TEXT("StratumDistance"));
	const FName ScaleTag(TEXT("StratumScale"));

	/** Built by Tools/Editor/build_effects.py. A new effect has to be added here. */
	const FName ParticleMeshes[] = { TEXT("SM_Dust"), TEXT("SM_Drops"), TEXT("SM_Steam"), TEXT("SM_Sparks") };
	/** Built by kit_lib.haze_material. The mist itself always stays, because it hides where the world ends. Only the wisps in it cost much. */
	const FName MistMaterial(TEXT("M_Haze"));
	constexpr int32 WispIndex = 4;

	TAutoConsoleVariable<bool> CVarRayLampShadows(TEXT("stratum.RayLampShadows"), false, TEXT("Ray tracing: every lamp throws shadows. Only read until it is on."));
	/** Measured in four halls: with it, dark and middle tones have the same brightness in nits as without HDR, for a white level of 200. At 1 they have a quarter of it. */
	static TAutoConsoleVariable<float> CVarHDRGamma(TEXT("stratum.HDRGamma"), 1.19f, TEXT("Above 1 lifts dark tones, only in HDR"));

	struct FVariable
	{
		const TCHAR* Name;
		float Value;
	};

	static void Set(std::initializer_list<FVariable> Variables, FName Tag)
	{
		for (const FVariable& Wanted : Variables)
		{
			if (IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Wanted.Name))
			{
				Variable->Set(Wanted.Value, ECVF_SetByCode, Tag);
			}
		}
	}

	static void Unset(FName Tag)
	{
		IConsoleManager::Get().UnsetAllConsoleVariablesWithTag(Tag, ECVF_SetByCode);
	}

	static void SetShadows(EStratumDetail Detail)
	{
		// Both rows name the same variables, so one can follow the other directly.
		switch (Detail)
		{
		case EStratumDetail::Low:
			Set({ { TEXT("r.ShadowQuality"), 0.f }, { TEXT("r.Shadow.MaxResolution"), 1024.f }, { TEXT("r.Shadow.RadiusThreshold"), 0.04f } }, ShadowTag);
			break;
		case EStratumDetail::Medium:
			Set({ { TEXT("r.ShadowQuality"), 3.f }, { TEXT("r.Shadow.MaxResolution"), 1024.f }, { TEXT("r.Shadow.RadiusThreshold"), 0.04f } }, ShadowTag);
			break;
		default:
			Unset(ShadowTag);
			break;
		}
	}

	static void SetDistance(EStratumDetail Detail)
	{
		// Instances and single meshes count in opposite directions. The first one builds all meshes anew, which takes a moment.
		switch (Detail)
		{
		case EStratumDetail::Low:
			Set({ { TEXT("foliage.LODDistanceScale"), 0.5f }, { TEXT("r.StaticMeshLODDistanceScale"), 2.f } }, DistanceTag);
			break;
		case EStratumDetail::Medium:
			Set({ { TEXT("foliage.LODDistanceScale"), 0.75f }, { TEXT("r.StaticMeshLODDistanceScale"), 1.33f } }, DistanceTag);
			break;
		case EStratumDetail::VeryHigh:
			Set({ { TEXT("foliage.LODDistanceScale"), 1.5f }, { TEXT("r.StaticMeshLODDistanceScale"), 0.67f } }, DistanceTag);
			break;
		default:
			Unset(DistanceTag);
			break;
		}
	}
}

bool UStratumGraphics::ShouldCreateSubsystem(UObject* Outer) const
{
	FString Bench;
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && !FParse::Value(FCommandLine::Get(), TEXT("StratumBench="), Bench) && Super::ShouldCreateSubsystem(Outer);
}

void UStratumGraphics::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	LevelHandle = FWorldDelegates::LevelAddedToWorld.AddUObject(this, &UStratumGraphics::OnLevelAdded);
}

void UStratumGraphics::Deinitialize()
{
	FWorldDelegates::LevelAddedToWorld.Remove(LevelHandle);
	Super::Deinitialize();
}

void UStratumGraphics::OnWorldEndPlay(UWorld& InWorld)
{
	// These belong to the engine and not to the world, so the next world or the editor must not inherit them.
	// Only HDR stays, or the screen would switch twice on the way to the next world. It is never on in the editor.
	Field = nullptr;
	FStratumPicture Normal;
	Normal.bHDR = Applied.bHDR;
	Normal.HDRPeak = Applied.HDRPeak;
	Normal.HDRWhite = Applied.HDRWhite;
	Apply(Normal);
	Super::OnWorldEndPlay(InWorld);
}

void UStratumGraphics::Follow(const UObject* World, FPictureField InField)
{
	const UWorld* Place = World ? World->GetWorld() : nullptr;
	if (UStratumGraphics* Graphics = Place ? Place->GetSubsystem<UStratumGraphics>() : nullptr)
	{
		Graphics->Field = InField;
	}
}

float UStratumGraphics::GetGamma(float Brightness, float Normal)
{
	// 50 to 150 % is as far as black stays black and lamps don't wash out.
	return Normal * FMath::Pow(1.37f, (FMath::Clamp(Brightness, 50.f, 150.f) - 100.f) / 50.f);
}

void UStratumGraphics::Tick(float DeltaTime)
{
	const FStratumPicture& Wanted = UStratumUserSettings::Get()->*Field;
	if (Wanted != Applied || IsHDRWrong(Wanted))
	{
		Apply(Wanted);
	}
	TickHDRTones();
	if (StratumRayTracing::IsOn())
	{
		TickRayTracing(DeltaTime);
	}
}

void UStratumGraphics::TickHDRTones()
{
	APostProcessVolume* Volume = HDRTones.Get();
	if (!GRHIIsHDREnabled)
	{
		if (Volume)
		{
			Volume->Destroy();
		}
		return;
	}
	if (!Volume)
	{
		FActorSpawnParameters Parameters;
		Parameters.ObjectFlags |= RF_Transient;
		Volume = GetWorldRef().SpawnActor<APostProcessVolume>(Parameters);
		if (!Volume)
		{
			return;
		}
		Volume->bUnbound = true;
		Volume->Priority = 1000.f;
		Volume->Settings.bOverride_ColorGamma = true;
		HDRTones = Volume;
	}
	Volume->Settings.ColorGamma = FVector4(1.0, 1.0, 1.0, StratumGraphics::CVarHDRGamma.GetValueOnGameThread());
}

void UStratumGraphics::SetLampShadows(const ULevel& Level)
{
	for (AActor* Actor : Level.Actors)
	{
		// Only lamps that stand in a place. The own lamp and the lights of mechanisms know what they want.
		const ALight* Lamp = Cast<ALight>(Actor);
		ULocalLightComponent* Light = Lamp ? Cast<ULocalLightComponent>(Lamp->GetLightComponent()) : nullptr;
		if (Light && !Light->CastShadows)
		{
			Light->SetCastShadows(true);
		}
	}
}

void UStratumGraphics::TickRayTracing(float DeltaTime)
{
	if (!bLampShadows && StratumGraphics::CVarRayLampShadows.GetValueOnGameThread())
	{
		bLampShadows = true;
		for (const ULevel* Level : GetWorldRef().GetLevels())
		{
			if (Level && Level->bIsVisible)
			{
				SetLampShadows(*Level);
			}
		}
	}
	// Long enough to say that it works on this PC.
	constexpr float Proven = 20.f;
	const float Before = Shown;
	Shown += DeltaTime;
	if (Before < Proven && Shown >= Proven)
	{
		StratumRayTracing::RememberChoice();
	}
	const float Wanted = FMath::Clamp(UStratumUserSettings::Get()->RenderScale, 50.f, 100.f);
	if (Wanted != RenderScale)
	{
		RenderScale = Wanted;
		StratumGraphics::Set({ { TEXT("r.ScreenPercentage"), Wanted } }, StratumGraphics::ScaleTag);
	}
}

bool UStratumGraphics::CanUseHDR()
{
	return !GIsEditor && UStratumUserSettings::Get()->SupportsHDRDisplayOutput();
}

bool UStratumGraphics::IsHDRWrong(const FStratumPicture& Wanted)
{
	return (Wanted.bHDR && CanUseHDR()) != UStratumUserSettings::Get()->IsHDREnabled();
}

void UStratumGraphics::ApplyHDR(const FStratumPicture& Wanted)
{
	UStratumUserSettings* Settings = UStratumUserSettings::Get();
	const bool bPeak = Wanted.HDRPeak > 0.f;
	Settings->SetHDRPaperWhiteNits(Wanted.HDRWhite);
	Settings->SetHDRCalibrationUsed(bPeak);
	Settings->SetMaximumHDRDisplayNits(bPeak ? FMath::RoundToInt32(Wanted.HDRPeak) : 1000);
	Settings->SetHDREnabled(Wanted.bHDR && CanUseHDR());
	// The engine reads the other settings only after a variable has changed.
	if (IConsoleVariable* White = IConsoleManager::Get().FindConsoleVariable(TEXT("r.HDR.PaperWhite")))
	{
		White->Set(Wanted.HDRWhite, ECVF_SetByCode);
	}
	if (IConsoleVariable* Peak = IConsoleManager::Get().FindConsoleVariable(TEXT("r.HDR.Display.OverrideOSMaxLuminance")))
	{
		Peak->Set(bPeak, ECVF_SetByCode);
	}
	UE_LOG(LogStratum, Log, TEXT("HDR %s, white at %.0f nits, peak %.0f nits (0 is the monitor's own)"), Settings->IsHDREnabled() ? TEXT("on") : TEXT("off"), Wanted.HDRWhite, Wanted.HDRPeak);
}

void UStratumGraphics::Apply(const FStratumPicture& Wanted)
{
	const FStratumPicture Old = Applied;
	Applied = Wanted;
	if (Wanted.Brightness != Old.Brightness)
	{
		// The last step of the picture, so it doesn't touch the exposure that the maps set themselves.
		if (!NormalGamma.IsSet())
		{
			NormalGamma = GEngine->DisplayGamma;
		}
		GEngine->DisplayGamma = GetGamma(Wanted.Brightness, NormalGamma.GetValue());
	}
	if (IsHDRWrong(Wanted) || Wanted.HDRPeak != Old.HDRPeak || Wanted.HDRWhite != Old.HDRWhite)
	{
		ApplyHDR(Wanted);
	}
	if (Wanted.Shadows != Old.Shadows)
	{
		StratumGraphics::SetShadows(Wanted.Shadows);
	}
	if (Wanted.Distance != Old.Distance)
	{
		StratumGraphics::SetDistance(Wanted.Distance);
	}
	if (Wanted.Particles != Old.Particles)
	{
		for (const ULevel* Level : GetWorldRef().GetLevels())
		{
			if (Level && Level->bIsVisible)
			{
				ApplyParticles(*Level);
			}
		}
	}
}

void UStratumGraphics::OnLevelAdded(ULevel* Level, UWorld* World)
{
	// A new level comes with everything on.
	if (Level && World == GetWorld() && Applied.Particles < EStratumDetail::High)
	{
		ApplyParticles(*Level);
	}
	if (Level && World == GetWorld() && bLampShadows)
	{
		SetLampShadows(*Level);
	}
}

void UStratumGraphics::ApplyParticles(const ULevel& Level) const
{
	const bool bParticles = Applied.Particles > EStratumDetail::Low;
	const bool bWisps = Applied.Particles > EStratumDetail::Medium;
	for (const AActor* Actor : Level.Actors)
	{
		if (!Actor)
		{
			continue;
		}
		TInlineComponentArray<UStaticMeshComponent*> Components(Actor);
		for (UStaticMeshComponent* Component : Components)
		{
			const UStaticMesh* Mesh = Component->GetStaticMesh();
			if (!Mesh)
			{
				continue;
			}
			if (MakeArrayView(StratumGraphics::ParticleMeshes).Contains(Mesh->GetFName()))
			{
				// Not the visibility: AStratumLoadArea shows and hides whole places with it.
				Component->SetRenderInMainPass(bParticles);
				Component->SetRenderInDepthPass(bParticles);
				continue;
			}
			const UMaterialInterface* Material = Component->GetMaterial(0);
			const UMaterial* Base = Material ? Material->GetMaterial() : nullptr;
			const TArray<float>& MadeWith = Component->GetDefaultCustomPrimitiveData().Data;
			if (Base && Base->GetFName() == StratumGraphics::MistMaterial && MadeWith.IsValidIndex(StratumGraphics::WispIndex))
			{
				Component->SetCustomPrimitiveDataFloat(StratumGraphics::WispIndex, bWisps ? MadeWith[StratumGraphics::WispIndex] : 0.f);
			}
		}
	}
}
