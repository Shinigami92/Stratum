#include "Core/StratumGraphics.h"

#include "Components/LocalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumRayTracing.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Level.h"
#include "Engine/Light.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "HDRHelper.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Player/StratumBodyComponent.h"
#include "RHI.h"
#include "RHIGlobals.h"
#include "Stratum.h"
#include "UObject/UObjectIterator.h"
#include "Widgets/SWindow.h"

namespace StratumGraphics
{
	/** Mark the changed variables, so they can be taken back. */
	const FName ShadowTag(TEXT("StratumShadows"));
	const FName DistanceTag(TEXT("StratumDistance"));
	const FName ScaleTag(TEXT("StratumScale"));
	const FName RayTag(TEXT("StratumRays"));
	const FName LampShadowTag(TEXT("StratumLampShadows"));
	/** Marks the lamps that got their size here, on the component. */
	const FName LampTag(TEXT("StratumLamp"));

	/** Built by Tools/Editor/build_effects.py and build_kit_streams.py. A new effect has to be added here. */
	const FName ParticleMeshes[] = { TEXT("SM_Dust"), TEXT("SM_Drops"), TEXT("SM_Steam"), TEXT("SM_Sparks"),
		TEXT("SM_Stream_Rise"), TEXT("SM_Stream_Way"), TEXT("SM_Stream_Sand") };
	/** Built by kit_lib.haze_material. The mist itself always stays, because it hides where the world ends. Only the wisps in it cost much. */
	const FName MistMaterial(TEXT("M_Haze"));
	constexpr int32 WispIndex = 4;

	TAutoConsoleVariable<bool> CVarRayLampShadows(TEXT("stratum.RayLampShadows"), true, TEXT("Ray tracing: every lamp throws shadows. Only read until it is on."));
	/** A lamp is no point, so its shadows get softer with the distance. Lamps are about 24 cm high. */
	static TAutoConsoleVariable<float> CVarRayLampSize(TEXT("stratum.RayLampSize"), 12.f, TEXT("Ray tracing: radius of a lamp in cm, for soft edges of its shadows"));

	/** A lamp without a size has shadows with hard edges. */
	static float GetLampSize()
	{
		return UStratumUserSettings::Get()->bSoftShadows ? CVarRayLampSize.GetValueOnGameThread() : 0.f;
	}

	/** What a lamp sits in, built by Tools/Editor/build_kit_lamps.py. Its light hangs in front of it, so it would throw huge shadows of itself. */
	const FString LampPart(TEXT("SM_Lamp_"));
	/** The same for lamps that have a case of their own, SM_Stacks_Lamp_Case and SM_Shaft_Lamp_Case. */
	const FString LampCase(TEXT("_Lamp_Case"));
	/** Measured in four halls: with it, dark and middle tones have the same brightness in nits as without HDR, for a white level of 200. At 1 they have a quarter of it. */
	static TAutoConsoleVariable<float> CVarHDRGamma(TEXT("stratum.HDRGamma"), 1.19f, TEXT("Above 1 lifts dark tones, only in HDR"));

	static TSharedPtr<SWindow> GetWindow()
	{
		return GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWindow() : nullptr;
	}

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
		// Instances and single meshes count in opposite directions. The first one builds all meshes anew, which takes a moment. For the walls see StratumLampLink.cpp.
		switch (Detail)
		{
		case EStratumDetail::Low:
			Set({ { TEXT("foliage.LODDistanceScale"), 0.5f }, { TEXT("r.StaticMeshLODDistanceScale"), 2.f }, { TEXT("stratum.WallReach"), 1.f }, { TEXT("stratum.WallRelief"), 1.f } }, DistanceTag);
			break;
		case EStratumDetail::Medium:
			Set({ { TEXT("foliage.LODDistanceScale"), 0.75f }, { TEXT("r.StaticMeshLODDistanceScale"), 1.33f }, { TEXT("stratum.WallReach"), 2.f }, { TEXT("stratum.WallRelief"), 2.f } }, DistanceTag);
			break;
		case EStratumDetail::VeryHigh:
			Set({ { TEXT("foliage.LODDistanceScale"), 1.5f }, { TEXT("r.StaticMeshLODDistanceScale"), 0.67f }, { TEXT("stratum.WallReach"), 6.f }, { TEXT("stratum.WallRelief"), 6.f } }, DistanceTag);
			break;
		default:
			Unset(DistanceTag);
			break;
		}
	}

	/** Measured on 2026-12-28 at 2560x1440 in four halls: High takes 6.3 to 8.4 ms, Medium 5.3 to 6.5, Low 4.7 to 5.7. See docs/DESIGN.md. */
	static void SetRays(EStratumDetail Detail)
	{
		const bool bLow = Detail == EStratumDetail::Low;
		if (!bLow && Detail != EStratumDetail::Medium)
		{
			Unset(RayTag);
			return;
		}
		// That rays light what they hit is no part of this: without it, reflections vanish when the camera tilts.
		Set({ { TEXT("r.Lumen.Reflections.DownsampleFactor"), 2.f }, { TEXT("r.Lumen.FinalGatherMethod"), bLow ? 0.f : 1.f }, { TEXT("r.Lumen.ScreenProbeGather.DownsampleFactor"), 32.f },
			{ TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO.DownsampleFactor"), 2.f }, { TEXT("r.Lumen.TranslucencyVolume.GridPixelSize"), 64.f },
			{ TEXT("r.Lumen.TranslucencyVolume.TraceFromVolume"), 0.f }, { TEXT("r.TSR.History.ScreenPercentage"), 100.f }, { TEXT("r.TSR.History.UpdateQuality"), bLow ? 1.f : 2.f } }, RayTag);
	}
}

bool UStratumGraphics::ShouldCreateSubsystem(UObject* Outer) const
{
	FString Value;
	const UWorld* World = Cast<UWorld>(Outer);
	const bool bMeasured = FParse::Value(FCommandLine::Get(), TEXT("StratumBench="), Value) && !FParse::Value(FCommandLine::Get(), TEXT("StratumPicture="), Value);
	return World && World->IsGameWorld() && !bMeasured && Super::ShouldCreateSubsystem(Outer);
}

void UStratumGraphics::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	LevelHandle = FWorldDelegates::LevelAddedToWorld.AddUObject(this, &UStratumGraphics::OnLevelAdded);
#if !UE_BUILD_SHIPPING
	FString Text;
	if (FParse::Value(FCommandLine::Get(), TEXT("StratumPicture="), Text, false))
	{
		FStratumPicture Picture;
		const bool bRead = FStratumPicture::StaticStruct()->ImportText(*Text, &Picture, nullptr, PPF_None, GLog, TEXT("StratumPicture")) != nullptr;
		UE_CLOG(!bRead, LogStratum, Error, TEXT("-StratumPicture: %s can't be read"), *Text);
		Fixed = Picture;
	}
#endif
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
	FStratumPicture Wanted = Fixed.Get(UStratumUserSettings::Get()->*Field);
	const double Now = GetWorldRef().GetRealTimeSeconds();
	if (Wanted.HDRPeak != Applied.HDRPeak || Wanted.HDRWhite != Applied.HDRWhite)
	{
		// The engine sets up the whole window again for each of them, which is too much for every frame while somebody pulls the slider.
		if (Now < HDRLevelsAt)
		{
			Wanted.HDRPeak = Applied.HDRPeak;
			Wanted.HDRWhite = Applied.HDRWhite;
		}
		else
		{
			HDRLevelsAt = Now + 0.05;
		}
	}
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

void UStratumGraphics::ShowPictures(const UObject* World, const FBox2f& Area)
{
	const UWorld* Place = World ? World->GetWorld() : nullptr;
	UStratumGraphics* Graphics = Place ? Place->GetSubsystem<UStratumGraphics>() : nullptr;
	if (!Graphics)
	{
		return;
	}
	const FViewport* Viewport = Place->GetGameViewport() ? Place->GetGameViewport()->Viewport : nullptr;
	const FVector2f Screen = Viewport ? FVector2f(Viewport->GetSizeXY()) : FVector2f::ZeroVector;
	if (!Area.bIsValid || Screen.X < 1.f || Screen.Y < 1.f)
	{
		if (APostProcessVolume* Volume = Graphics->Pictures.Get())
		{
			Volume->Destroy();
		}
		return;
	}
	if (!Graphics->Pictures.IsValid())
	{
		UMaterialInterface* Material = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Stratum/UI/M_Menu_Pictures.M_Menu_Pictures"));
		FActorSpawnParameters Parameters;
		Parameters.ObjectFlags |= RF_Transient;
		APostProcessVolume* Volume = Material ? Graphics->GetWorldRef().SpawnActor<APostProcessVolume>(Parameters) : nullptr;
		if (!Volume)
		{
			return;
		}
		Graphics->PictureMaterial = UMaterialInstanceDynamic::Create(Material, Volume);
		Volume->bUnbound = true;
		Volume->Priority = 1001.f;
		Volume->Settings.AddBlendable(Graphics->PictureMaterial.Get(), 1.f);
		Graphics->Pictures = Volume;
	}
	if (UMaterialInstanceDynamic* Material = Graphics->PictureMaterial.Get())
	{
		// One above the other, as large as they fit, 16:9 like the screen they were taken for.
		constexpr float Gap = 0.025f;
		const FVector2f Room = Area.GetSize() * Screen;
		const float Height = FMath::Min((Room.Y - Gap * Screen.Y) * 0.5f, Room.X * 9.f / 16.f);
		const FVector2f Size = FVector2f(Height * 16.f / 9.f, Height) / Screen;
		const FVector2f Middle = Area.GetCenter();
		const auto Place16By9 = [Material, &Size, &Middle](FName Name, float Top)
		{
			const float Left = Middle.X - 0.5f * Size.X;
			Material->SetVectorParameterValue(Name, FLinearColor(Left, Top, Left + Size.X, Top + Size.Y));
		};
		Place16By9(TEXT("UpperPlace"), Middle.Y - 0.5f * Gap - Size.Y);
		Place16By9(TEXT("LowerPlace"), Middle.Y + 0.5f * Gap);
	}
}

void UStratumGraphics::TickHDRTones()
{
	APostProcessVolume* Volume = HDRTones.Get();
	if (!IsShowingHDR())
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
		if (!Actor)
		{
			continue;
		}
		// Only lamps that stand in a place, and AStratumLightRow calls SetUpLamp itself. The own lamp and the lights of mechanisms know what they want.
		const ALight* Lamp = Cast<ALight>(Actor);
		if (ULocalLightComponent* Light = Lamp ? Cast<ULocalLightComponent>(Lamp->GetLightComponent()) : nullptr)
		{
			SetUpLamp(*Light);
			continue;
		}
		TInlineComponentArray<UStaticMeshComponent*> Components(Actor);
		for (UStaticMeshComponent* Component : Components)
		{
			const UStaticMesh* Mesh = Component->GetStaticMesh();
			if (Mesh && (Mesh->GetName().StartsWith(StratumGraphics::LampPart) || Mesh->GetName().EndsWith(StratumGraphics::LampCase)))
			{
				Component->SetCastShadow(false);
			}
		}
	}
}

void UStratumGraphics::SetUpLamp(ULocalLightComponent& Light)
{
	UStratumBodyComponent::LightShadow(Light);
	if (!StratumRayTracing::IsOn() || !StratumGraphics::CVarRayLampShadows.GetValueOnGameThread())
	{
		return;
	}
	Light.SetCastShadows(true);
	if (UPointLightComponent* Point = Cast<UPointLightComponent>(&Light))
	{
		Point->ComponentTags.AddUnique(StratumGraphics::LampTag);
		Point->SetSourceRadius(StratumGraphics::GetLampSize());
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
	const EStratumDetail WantedDetail = UStratumUserSettings::Get()->RayDetail;
	if (WantedDetail != RayDetail)
	{
		RayDetail = WantedDetail;
		StratumGraphics::SetRays(WantedDetail);
	}
	// MegaLights traces the shadows of lamps with rays. It only goes off when shadows are low and there are none at all: shadow maps would only come back once every lamp is made anew.
	const bool bWantedTraced = Applied.Shadows != EStratumDetail::Low;
	if (bWantedTraced != bTracedShadows)
	{
		bTracedShadows = bWantedTraced;
		if (bTracedShadows)
		{
			StratumGraphics::Unset(StratumGraphics::LampShadowTag);
		}
		else
		{
			StratumGraphics::Set({ { TEXT("r.MegaLights.Allowed"), 0.f } }, StratumGraphics::LampShadowTag);
		}
	}
	const float WantedSize = StratumGraphics::GetLampSize();
	if (WantedSize != LampSize)
	{
		LampSize = WantedSize;
		for (UPointLightComponent* Lamp : TObjectRange<UPointLightComponent>())
		{
			if (Lamp->GetWorld() == GetWorld() && Lamp->ComponentHasTag(StratumGraphics::LampTag))
			{
				SetUpLamp(*Lamp);
			}
		}
	}
}

bool UStratumGraphics::CanUseHDR()
{
	const TSharedPtr<SWindow> Window = StratumGraphics::GetWindow();
	if (GIsEditor || !Window.IsValid() || !GRHISupportsHDROutput)
	{
		return false;
	}
	const FVector2f Corner = FVector2f(Window->GetPositionInScreen());
	const FVector2f End = Corner + FVector2f(Window->GetSizeInScreen());
	const FIntRect Place(FMath::RoundToInt32(Corner.X), FMath::RoundToInt32(Corner.Y), FMath::RoundToInt32(End.X), FMath::RoundToInt32(End.Y));
	FDisplayInformationArray Displays;
	RHIGetDisplaysInformation(Displays);
	// The one with the largest part of the window, like the engine does it.
	int64 Largest = 0;
	bool bResult = UStratumUserSettings::Get()->IsHDREnabled();
	for (const FDisplayInformation& Display : Displays)
	{
		FIntRect Part = Place;
		Part.Clip(Display.DesktopCoordinates);
		const int64 Size = static_cast<int64>(FMath::Max(Part.Width(), 0)) * FMath::Max(Part.Height(), 0);
		if (Size > Largest)
		{
			Largest = Size;
			bResult = Display.bHDRSupported;
		}
	}
	// A minimized window is on none of them, then everything stays as it is.
	return bResult;
}

bool UStratumGraphics::IsShowingHDR()
{
	const TSharedPtr<SWindow> Window = StratumGraphics::GetWindow();
	return Window.IsValid() && Window->GetIsHDR();
}

bool UStratumGraphics::IsHDRWrong(const FStratumPicture& Wanted)
{
	return (Wanted.bHDR && CanUseHDR()) != UStratumUserSettings::Get()->IsHDREnabled();
}

void UStratumGraphics::ApplyHDR(const FStratumPicture& Wanted)
{
	UStratumUserSettings* Settings = UStratumUserSettings::Get();
	const bool bWasOn = Settings->IsHDREnabled();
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
	// Only the switch itself. The sliders have a step for every nit.
	if (Settings->IsHDREnabled() != bWasOn)
	{
		UE_LOG(LogStratum, Log, TEXT("HDR %s, white at %.0f nits, peak %.0f nits (0 is the monitor's own)"), bWasOn ? TEXT("off") : TEXT("on"), Wanted.HDRWhite, Wanted.HDRPeak);
	}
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
