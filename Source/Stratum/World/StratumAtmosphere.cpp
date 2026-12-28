#include "World/StratumAtmosphere.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumGraphics.h"
#include "Core/StratumRayTracing.h"
#include "Engine/DirectionalLight.h"
#include "Engine/Engine.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/TextureCube.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "Mechanisms/StratumMaglev.h"
#include "Stratum.h"
#include "UObject/ConstructorHelpers.h"
#include "World/StratumAmbience.h"
#include "World/StratumBounce.h"

namespace
{
	/**
	 * A blend is written to the engine in this many steps and not in every frame: each change of the fog takes it out of the scene and puts it in again.
	 * That is cheap, but not free, and nobody sees steps of less than two percent.
	 */
	constexpr int32 BlendSteps = 60;

	/** Seconds between two searches for the mood around the player. */
	constexpr float MoodInterval = 0.1f;

	/** Whoever moves further than this in one frame was put somewhere else. */
	constexpr double MoodJump = 3000.0;

	/** At 0 the engine would take the light out of the scene and put it back later. This is dark enough. */
	constexpr float DarkestSun = 0.0001f;

	/** The box around the eyes in which there is dust. Has to match AIR_BOX in Tools/Editor/build_effects.py. */
	const FVector DustBox(900.0, 900.0, 700.0);

	/** Per second, how fast the dust follows a new mood. */
	constexpr float DustPace = 1.5f;

	/** A mote that flies past is as long as its way in this many seconds: one picture of the headset, so the lines of two pictures touch and nothing flickers. */
	constexpr float DustExposure = 1.f / 90.f;

	/** In cm/s: up to here all of the dust is seen from a ride, and from there on nothing of it. */
	constexpr float DustWhole = 700.f;
	constexpr float DustGone = 1800.f;

	/** Per second, how fast it follows a change of speed. */
	constexpr float PassingPace = 8.f;

	/** A roof is looked for this often, and up to this height over the eyes. What is larger than this is no cabin, only something with a roof. In cm. */
	constexpr float CabinInterval = 0.5f;
	constexpr double CabinRoof = 450.0;
	constexpr double LargestCabin = 1400.0;
	constexpr double LargestDeck = 3000.0;
	/** Without dust above the floor of an open lift, going down and going up. */
	constexpr double DeckWake = 400.0;
	constexpr double DeckClear = 45.0;
	constexpr double DeckDepth = 30.0;

	/** Seconds in which the dust in a cabin settles after the start, and is back after the stop. */
	constexpr float CabinFade = 0.8f;

	/** The walls of a train, in cm. AStratumMaglev only knows the room between them. */
	constexpr double TrainWall = 22.0;

#if !UE_BUILD_SHIPPING
	TAutoConsoleVariable<int32> CVarMoodBlend(TEXT("stratum.MoodBlend"), 1,
		TEXT("0: mist and light of a place are there at once when the camera gets there, for pictures and frame times."));

	TAutoConsoleVariable<int32> CVarDust(TEXT("stratum.Dust"), 1, TEXT("0: no dust in the air, for comparisons. The player has a setting for it. Above 1 the motes are this many times larger, for pictures of their ways."));
#endif

	/** On top of what every place has set, in steps of the exposure: -1 is half as bright. */
	TAutoConsoleVariable<float> CVarExposure(TEXT("stratum.Exposure"), -0.75f, TEXT("How much darker (below 0) or brighter the whole game is, in steps of the exposure. 0 is how bright it was until 2026-12-27."));

	/** With ray tracing the light from everywhere only reaches what sees the sky, and there is no sky in here. This much of it reaches everything. It was 2 until every surface sent light back (LightingMode in Config/Custom/RayTracing). */
	TAutoConsoleVariable<float> CVarRayAmbient(TEXT("stratum.RayAmbient"), 0.0f, TEXT("Ray tracing: how much of the ambient light reaches every corner of a closed hall. In the open it is never more than 1."));
	TAutoConsoleVariable<float> CVarRayAmbientDistance(TEXT("stratum.RayAmbientDistance"), 100.0f, TEXT("Ray tracing: how far away the next wall has to be for all of the ambient light, in cm."));

	bool IsDustOff(const UWorld* World)
	{
#if !UE_BUILD_SHIPPING
		if (CVarDust.GetValueOnGameThread() == 0)
		{
			return true;
		}
#endif
		// Not there in benchmarks, which show everything
		const UStratumGraphics* Graphics = World->GetSubsystem<UStratumGraphics>();
		return Graphics && !Graphics->HasDust();
	}

	bool IsBlendOff()
	{
#if UE_BUILD_SHIPPING
		return false;
#else
		return CVarMoodBlend.GetValueOnGameThread() == 0;
#endif
	}
}

AStratumAtmosphere::AStratumAtmosphere()
{
	// A specified cubemap is worked out once at the start. Afterwards only brightness and color change, which costs nothing.
	static ConstructorHelpers::FObjectFinder<UTextureCube> GrayCube(TEXT("/Engine/EngineResources/GrayTextureCube.GrayTextureCube"));

	PrimaryActorTick.bCanEverTick = true;

	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Root->SetMobility(EComponentMobility::Movable);

	const FStratumLook Look = GetDefault<AStratumMood>()->GetLook();

	Fog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("Fog"));
	Fog->SetupAttachment(Root);
	Fog->SetMobility(EComponentMobility::Movable);
	Fog->FogDensity = Look.FogDensity;
	Fog->FogHeightFalloff = Look.FogHeightFalloff;
	Fog->FogInscatteringLuminance = Look.FogColor;
	Fog->DirectionalInscatteringLuminance = Look.FogGlow;
	Fog->DirectionalInscatteringExponent = 5.f;
	Fog->DirectionalInscatteringStartDistance = 3000.f;
	Fog->FogMaxOpacity = Look.FogMaxOpacity;

	Ambient = CreateDefaultSubobject<USkyLightComponent>(TEXT("Ambient"));
	Ambient->SetupAttachment(Root);
	Ambient->SetMobility(EComponentMobility::Movable);
	Ambient->SourceType = SLS_SpecifiedCubemap;
	Ambient->Cubemap = GrayCube.Object;
	Ambient->Intensity = Look.AmbientIntensity;
	Ambient->LightColor = Look.AmbientColor.ToFColor(true);

	// It shines through walls, because in stereo its shadows would be missing in the right eye.
	Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun"));
	Sun->SetupAttachment(Root);
	Sun->SetMobility(EComponentMobility::Movable);
	Sun->SetRelativeRotation(Look.SunRotation);
	Sun->Intensity = Look.SunIntensity;
	Sun->LightColor = Look.SunColor.ToFColor(true);
	Sun->SetCastShadows(false);

	Dust = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Dust"));
	Dust->SetupAttachment(Root);
	Dust->SetMobility(EComponentMobility::Movable);
	Dust->SetUsingAbsoluteRotation(true);
	Dust->SetUsingAbsoluteScale(true);
	Dust->SetCollisionProfileName(TEXT("NoCollision"));
	Dust->SetGenerateOverlapEvents(false);
	Dust->SetCanEverAffectNavigation(false);
	Dust->SetCastShadow(false);
	Dust->bAffectDistanceFieldLighting = false;
	Dust->bAffectDynamicIndirectLighting = false;
	Dust->bReceivesDecals = false;
	// It belongs to the eyes of the player, so the editor and the reflections don't show it.
	Dust->bVisibleInReflectionCaptures = false;
	Dust->SetVisibleFlag(false);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumAtmosphere::BeginPlay()
{
	Super::BeginPlay();
	if (TActorIterator<AExponentialHeightFog>(GetWorld()) || TActorIterator<ASkyLight>(GetWorld()) || TActorIterator<ADirectionalLight>(GetWorld()))
	{
		UE_LOG(LogStratum, Warning, TEXT("%s: this map has another fog, sky light or directional light. They get in the way of each other."), *GetName());
	}
	FindOthers();
	CollectMoods();
	Shown = ReadLook();
	Dust->SetStaticMesh(DustMesh);
	for (TActorIterator<AStratumMaglev> It(GetWorld()); It; ++It)
	{
		Trains.Add(*It);
	}

	// Before the first picture
	Follow(0.f);
}

void AStratumAtmosphere::FindOthers()
{
	for (TActorIterator<APostProcessVolume> It(GetWorld()); It && !PostProcess; ++It)
	{
		if (It->bUnbound && It->bEnabled)
		{
			PostProcess = *It;
		}
	}
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It && !Backdrop; ++It)
	{
		const UStaticMeshComponent* Mesh = It->GetStaticMeshComponent();
		const UMaterialInterface* Material = Mesh ? Mesh->GetMaterial(0) : nullptr;
		if (Material && Material->GetName().StartsWith(TEXT("M_Backdrop")))
		{
			Backdrop = *It;
		}
	}
}

void AStratumAtmosphere::CollectMoods()
{
	Moods.Reset();
	for (TActorIterator<AStratumMood> It(GetWorld()); It; ++It)
	{
		Moods.Add(*It);
	}
	Moods.Sort([](const TWeakObjectPtr<const AStratumMood>& A, const TWeakObjectPtr<const AStratumMood>& B)
	{
		return A->Priority != B->Priority ? A->Priority > B->Priority : A->GetVolume() < B->GetVolume();
	});
}

const AStratumMood* AStratumAtmosphere::FindMood(const FVector& Location) const
{
	for (const TWeakObjectPtr<const AStratumMood>& Mood : Moods)
	{
		if (Mood.IsValid() && Mood->Contains(Location))
		{
			return Mood.Get();
		}
	}
	return nullptr;
}

bool AStratumAtmosphere::GetEyes(FVector& Out) const
{
	// The camera and not the body, so that cameras of benchmarks get what belongs to their place
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC)
	{
		return false;
	}
	FRotator Rotation;
	PC->GetPlayerViewPoint(Out, Rotation);
	return true;
}

void AStratumAtmosphere::Snap(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	if (World)
	{
		for (TActorIterator<AStratumAtmosphere> It(World); It; ++It)
		{
			It->bSnap = true;
		}
	}
}

float AStratumAtmosphere::GetExposureShift(const UWorld* World)
{
	// Nothing in the editor: the map would be saved with it
	if (!World || !World->IsGameWorld())
	{
		return 0.f;
	}
	// Not there in benchmarks
	const UStratumGraphics* Graphics = World->GetSubsystem<UStratumGraphics>();
	return CVarExposure.GetValueOnGameThread() + (Graphics ? Graphics->GetExposure() : 0.f);
}

void AStratumAtmosphere::SetAmbientShare(float Share)
{
	AmbientShare = Share;
	Ambient->SetIntensity(Shown.AmbientIntensity * AmbientShare);
}

void AStratumAtmosphere::ShowMood(AStratumMood* Mood)
{
	if (Mood)
	{
		FindOthers();
		Enter(*Mood, true, 0.0);
	}
}

void AStratumAtmosphere::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Follow(DeltaSeconds);
	const FVector2f Tuned(GetExposureShift(GetWorld()), CVarRayAmbient.GetValueOnGameThread());
	if (Tuned != LastTuned)
	{
		LastTuned = Tuned;
		Apply(Shown);
	}
}

void AStratumAtmosphere::Follow(float DeltaSeconds)
{
	FVector Eyes;
	if (!GetEyes(Eyes))
	{
		return;
	}
	const bool bAtOnce = bSnap || FVector::DistSquared(Eyes, LastEyes) > FMath::Square(MoodJump);
	LastEyes = Eyes;
	NextLook -= DeltaSeconds;
	if (bAtOnce || NextLook <= 0.f)
	{
		NextLook = MoodInterval;
		bSnap = false;
		const AStratumMood* Mood = FindMood(Eyes);
		if (!Mood)
		{
			// Between two boxes it stays as it is
			Mood = Current.Get();
		}
		if (Mood && (bAtOnce || Mood != Current.Get()))
		{
			Enter(*Mood, bAtOnce || IsBlendOff(), Eyes.Z);
		}
	}
	Blend(DeltaSeconds);
	MoveDust(Eyes, DeltaSeconds, bAtOnce);
}

bool AStratumAtmosphere::IsDustShown() const
{
	return Dust->GetVisibleFlag();
}

const AStratumMaglev* AStratumAtmosphere::FindTrain() const
{
	for (const TWeakObjectPtr<const AStratumMaglev>& Train : Trains)
	{
		if (Train.IsValid() && Train->IsRiding() && Train->HasPassenger())
		{
			return Train.Get();
		}
	}
	return nullptr;
}

void AStratumAtmosphere::FindCabin(const USceneComponent& On, const FVector& Eyes, const FVector& Feet, const FVector& Speed)
{
	Cabin.Init();
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	FCollisionQueryParams Query(SCENE_QUERY_STAT(StratumCabin), false, PC ? PC->GetPawn() : nullptr);
	FHitResult Roof;
	GetWorld()->LineTraceSingleByChannel(Roof, Eyes, Eyes + FVector(0.0, 0.0, CabinRoof), ECC_Visibility, Query);
	const USceneComponent* Above = Roof.GetComponent();
	const bool bOpen = !Above || (Above != &On && !Above->IsAttachedTo(&On) && Above->GetOwner() != On.GetOwner());
	if (bOpen && FMath::Abs(Speed.Z) < 0.7 * Speed.Size())
	{
		// What moves sideways has its dust above it as well
		return;
	}
	const double Largest = bOpen ? LargestDeck : LargestCabin;
	const auto Add = [this, &On, Largest](const USceneComponent* Part)
	{
		const UStaticMeshComponent* Mesh = Cast<UStaticMeshComponent>(Part);
		if (Mesh && Mesh->GetStaticMesh() && Mesh->IsCollisionEnabled())
		{
			const FBox Box = Mesh->GetStaticMesh()->GetBoundingBox().TransformBy(Mesh->GetComponentTransform().GetRelativeTransform(On.GetComponentTransform()));
			if (Box.GetSize().GetMax() < Largest)
			{
				Cabin += Box;
			}
		}
	};
	Add(&On);
	if (!bOpen)
	{
		Add(Above);
	}
	TArray<USceneComponent*> Parts;
	On.GetChildrenComponents(true, Parts);
	for (const USceneComponent* Part : Parts)
	{
		Add(Part);
	}
	if (bOpen && Cabin.IsValid)
	{
		const FTransform& At = On.GetComponentTransform();
		Cabin.Min.Z = At.InverseTransformPosition(Feet - FVector(0.0, 0.0, DeckDepth)).Z;
		Cabin.Max.Z = At.InverseTransformPosition(Feet + FVector(0.0, 0.0, Speed.Z > 0.0 ? DeckWake : DeckClear)).Z;
	}
}

FVector AStratumAtmosphere::UpdateRide(const FVector& Eyes, float DeltaSeconds, bool bAtOnce)
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const ACharacter* Body = PC ? PC->GetPawn<ACharacter>() : nullptr;
	const USceneComponent* Now = Body ? Cast<USceneComponent>(Body->GetMovementBaseObject()) : nullptr;
	FVector Speed = FVector::ZeroVector;
	bool bInside = false;
	if (const AStratumMaglev* Train = FindTrain())
	{
		Speed = Train->GetPassingSpeed();
		Cabin = Train->Cabin.ExpandBy(TrainWall);
		CabinAt = Train->GetActorTransform();
		bInside = true;
	}
	else if (Now && Now == Floor.Get() && DeltaSeconds > 0.f)
	{
		const FTransform At = Now->GetComponentTransform();
		const FVector Moved = At.TransformPosition(FloorWas.InverseTransformPosition(Eyes)) - Eyes;
		// Somebody who is put somewhere else together with their floor did not travel there
		if (!Moved.IsNearlyZero(0.001) && Moved.SizeSquared() < FMath::Square(MoodJump))
		{
			Speed = -Moved / DeltaSeconds;
			NextCabinLook -= DeltaSeconds;
			if (NextCabinLook <= 0.f)
			{
				NextCabinLook = CabinInterval;
				FindCabin(*Now, Eyes, Body->GetActorLocation() - FVector(0.0, 0.0, Body->GetSimpleCollisionHalfHeight()), Speed);
			}
			CabinAt = At;
			bInside = Cabin.IsValid != 0;
		}
	}
	else
	{
		NextCabinLook = 0.f;
	}
	if (Now)
	{
		FloorWas = Now->GetComponentTransform();
	}
	Floor = Now;

	Passing = bAtOnce ? Speed : FMath::Lerp(Passing, Speed, 1.0 - FMath::Exp(-double(PassingPace) * DeltaSeconds));
	CabinShare = bAtOnce ? float(bInside) : FMath::FInterpConstantTo(CabinShare, float(bInside), DeltaSeconds, 1.f / CabinFade);
	return Passing;
}

void AStratumAtmosphere::MoveDust(const FVector& Eyes, float DeltaSeconds, bool bAtOnce)
{
	const FVector Pass = UpdateRide(Eyes, DeltaSeconds, bAtOnce);
	Air = bAtOnce ? Shown.Air : FStratumAir::Blend(Air, Shown.Air, 1.f - FMath::Exp(-DustPace * DeltaSeconds));
	const AStratumMaglev* Train = FindTrain();
	// Too fast to be seen, long before that only lines are left. In the middle of a long ride nothing outside may show any speed
	const float Rush = FMath::GetRangePct(DustGone, DustWhole, float(Pass.Size()));
	const float Amount = Air.Amount * FMath::Clamp(Rush, 0.f, 1.f) * (Train ? 1.f - Train->GetFastShare() : 1.f);
	const bool bShow = DustMesh && Amount > 0.01f && !IsDustOff(GetWorld());
	if (bShow != Dust->GetVisibleFlag())
	{
		Dust->SetVisibility(bShow);
	}
	// In whole numbers of boxes nothing changes, so both stay small and exact, 10 km from the origin and after hours.
	const auto Part = [](const FVector& V) { return FVector(FMath::Frac(V.X), FMath::Frac(V.Y), FMath::Frac(V.Z)); };
	Drifted = Part(Drifted + (Air.Drift + (Train ? Train->GetPassingSpeed() : FVector::ZeroVector)) * DeltaSeconds / DustBox);
	if (!bShow)
	{
		return;
	}
	const FVector Shift = Part(Drifted - Eyes / DustBox);
	const FVector Along = 0.5 * Pass * DustExposure;
	Dust->SetWorldLocation(Eyes);
	Dust->SetCustomPrimitiveDataVector4(0, FVector4(Shift, Amount));
	float Size = Air.Size;
#if !UE_BUILD_SHIPPING
	Size *= FMath::Max(CVarDust.GetValueOnGameThread(), 1);
#endif
	Dust->SetCustomPrimitiveDataVector4(4, FVector4(Air.Color.R, Air.Color.G, Air.Color.B, Size));
	Dust->SetCustomPrimitiveDataVector4(8, FVector4(Air.Sway, Along.X, Along.Y, Along.Z));
	const bool bCabin = CabinShare > 0.f && Cabin.IsValid;
	const FVector Middle = bCabin ? CabinAt.TransformPosition(Cabin.GetCenter()) - Eyes : FVector::ZeroVector;
	const FVector Half = bCabin ? Cabin.GetExtent() * CabinAt.GetScale3D().GetAbs() : FVector::ZeroVector;
	Dust->SetCustomPrimitiveDataVector4(12, FVector4(Middle, FMath::DegreesToRadians(CabinAt.Rotator().Yaw)));
	Dust->SetCustomPrimitiveDataVector4(16, FVector4(Half, bCabin ? CabinShare : 0.f));
}

void AStratumAtmosphere::Enter(const AStratumMood& Mood, bool bAtOnce, double Height)
{
	Current = &Mood;
	To = Mood.GetLook();
	bBlending = !bAtOnce && Mood.BlendTime > 0.f;
	if (!bBlending)
	{
		Shown = To;
		Apply(Shown);
		return;
	}
	// Two layers of mist at different heights have nothing in between. Seen from the player they have: then only the density differs.
	From = Shown;
	From.MeasureFogAt(Height);
	To.MeasureFogAt(Height);
	BlendTime = Mood.BlendTime;
	Blended = 0.f;
	StepsDone = 0;
}

void AStratumAtmosphere::Blend(float DeltaSeconds)
{
	if (!bBlending)
	{
		return;
	}
	Blended += DeltaSeconds;
	const float Part = FMath::Min(Blended / BlendTime, 1.f);
	const int32 Step = FMath::FloorToInt32(Part * BlendSteps);
	if (Step == StepsDone)
	{
		return;
	}
	StepsDone = Step;
	bBlending = Part < 1.f;
	Shown = bBlending ? FStratumLook::Blend(From, To, FMath::SmoothStep(0.f, 1.f, Part)) : To;
	Apply(Shown);
}

FStratumLook AStratumAtmosphere::ReadLook() const
{
	FStratumLook Look;
	Look.FogDensity = Fog->FogDensity;
	Look.FogHeightFalloff = Fog->FogHeightFalloff;
	Look.FogZ = Fog->GetComponentLocation().Z;
	Look.FogColor = Fog->FogInscatteringLuminance;
	Look.FogGlow = Fog->DirectionalInscatteringLuminance;
	Look.FogMaxOpacity = Fog->FogMaxOpacity;
	Look.FogStartDistance = Fog->StartDistance;
	Look.SecondFogDensity = Fog->SecondFogData.FogDensity;
	Look.SecondFogHeightFalloff = Fog->SecondFogData.FogHeightFalloff;
	Look.SecondFogZ = Look.FogZ + Fog->SecondFogData.FogHeightOffset;
	Look.AmbientIntensity = Ambient->Intensity;
	Look.AmbientColor = FLinearColor(Ambient->LightColor);
	Look.SunIntensity = Sun->Intensity;
	Look.SunColor = FLinearColor(Sun->LightColor);
	Look.SunRotation = Sun->GetComponentQuat();
	Look.Exposure = PostProcess ? PostProcess->Settings.AutoExposureBias : 0.f;
	return Look;
}

void AStratumAtmosphere::Apply(const FStratumLook& Look)
{
	// All of this together is one change for the renderer. None of it needs a new sky light or touches a mesh, except the backdrop.
	Fog->SetFogDensity(Look.FogDensity);
	Fog->SetFogHeightFalloff(Look.FogHeightFalloff);
	Fog->SetFogInscatteringColor(Look.FogColor);
	Fog->SetDirectionalInscatteringColor(Look.FogGlow);
	Fog->SetFogMaxOpacity(Look.FogMaxOpacity);
	Fog->SetStartDistance(Look.FogStartDistance);
	FExponentialHeightFogData Second;
	Second.FogDensity = Look.SecondFogDensity;
	Second.FogHeightFalloff = Look.SecondFogHeightFalloff;
	Second.FogHeightOffset = static_cast<float>(Look.SecondFogZ - Look.FogZ);
	Fog->SetSecondFogData(Second);
	FVector FogPlace = Fog->GetComponentLocation();
	if (FogPlace.Z != Look.FogZ)
	{
		FogPlace.Z = Look.FogZ;
		Fog->SetWorldLocation(FogPlace);
	}

	Ambient->SetIntensity(Look.AmbientIntensity * AmbientShare);
	Ambient->SetLightColor(Look.AmbientColor);

	Sun->SetIntensity(FMath::Max(Look.SunIntensity, DarkestSun));
	Sun->SetLightColor(Look.SunColor);
	Sun->SetWorldRotation(Look.SunRotation);

	if (PostProcess)
	{
		FPostProcessSettings& Settings = PostProcess->Settings;
		Settings.bOverride_AutoExposureBias = true;
		Settings.AutoExposureBias = Look.Exposure + GetExposureShift(GetWorld());
		if (StratumRayTracing::IsOn())
		{
			Settings.bOverride_LumenSkylightLeaking = true;
			// In the open the rays reach the ambient light by themselves, more of it takes the contrast away. The light from above tells how open a place is.
			const float Closed = CVarRayAmbient.GetValueOnGameThread();
			const float Open = FMath::GetMappedRangeValueClamped(FVector2f(0.06f, 0.3f), FVector2f(0.f, 1.f), Look.SunIntensity);
			Settings.LumenSkylightLeaking = FMath::Lerp(Closed, FMath::Min(Closed, 1.f), Open);
			// Where the next wall is closer than this, less of it arrives. With the 10 m of the engine narrow rooms were black.
			Settings.bOverride_LumenFullSkylightLeakingDistance = true;
			Settings.LumenFullSkylightLeakingDistance = CVarRayAmbientDistance.GetValueOnGameThread();
		}
	}
	if (UStaticMeshComponent* Mesh = Backdrop ? Backdrop->GetStaticMeshComponent() : nullptr)
	{
		Mesh->SetCustomPrimitiveDataVector3(0, FVector(Look.BackdropTint.R, Look.BackdropTint.G, Look.BackdropTint.B));
	}

	// Not there in the editor
	const UWorld* World = GetWorld();
	if (UStratumAmbience* Ambience = World ? World->GetSubsystem<UStratumAmbience>() : nullptr)
	{
		Ambience->SetWind(Look.Wind);
	}
}
