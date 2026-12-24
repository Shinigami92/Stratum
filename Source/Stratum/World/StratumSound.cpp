#include "World/StratumSound.h"

#include "AudioDevice.h"
#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "Stratum.h"

namespace
{
	float StratumMasterVolume = 1.f;

	const TCHAR* const StratumSoundNames[] = {
		TEXT("Wind_Loop"), TEXT("Wind_Open_Loop"), TEXT("Hum_Loop"), TEXT("Rumble_Loop"), TEXT("FallWind_Loop"),
		TEXT("Step_Concrete_1"), TEXT("Step_Concrete_2"), TEXT("Step_Concrete_3"), TEXT("Step_Concrete_4"),
		TEXT("Step_Metal_1"), TEXT("Step_Metal_2"), TEXT("Step_Metal_3"), TEXT("Step_Metal_4"),
		TEXT("Step_Bridge_1"), TEXT("Step_Bridge_2"), TEXT("Step_Bridge_3"), TEXT("Step_Bridge_4"),
		TEXT("Ladder_1"), TEXT("Ladder_2"), TEXT("Ladder_3"), TEXT("Ladder_4"), TEXT("Cloth_1"), TEXT("Cloth_2"),
		TEXT("Jump"), TEXT("Land_Soft"), TEXT("Land_Hard"), TEXT("Door_Loop"), TEXT("Door_Stop"),
		TEXT("Lift_Loop"), TEXT("Lift_Start"), TEXT("Lift_Stop"), TEXT("Button"), TEXT("Button_Denied"), TEXT("Lever"),
		TEXT("Light_Thud"), TEXT("Sphere_Wake"), TEXT("Sphere_Loop"), TEXT("Drip"),
		TEXT("Creak_1"), TEXT("Creak_2"), TEXT("Creak_3"),
		TEXT("Maglev_Loop"), TEXT("Maglev_Start"), TEXT("Maglev_Stop"), TEXT("Power_Up"),
		TEXT("Weight_Loop"), TEXT("Weight_Start"), TEXT("Weight_Stop"), TEXT("Cavern_Loop")
	};

	/** Null if the asset does not exist. Loaded sounds stay in memory. */
	USoundBase* LoadStratumSound(const FString& Name)
	{
		static TMap<FString, TWeakObjectPtr<USoundBase>> Loaded;
		if (const TWeakObjectPtr<USoundBase>* Found = Loaded.Find(Name))
		{
			if (USoundBase* Sound = Found->Get())
			{
				return Sound;
			}
		}

		const FString Package = TEXT("/Game/Stratum/Sounds/S_") + Name;
		USoundBase* Sound = FPackageName::DoesPackageExist(Package)
			? LoadObject<USoundBase>(nullptr, *(Package + TEXT(".S_") + Name)) : nullptr;
		if (Sound)
		{
			Sound->AddToRoot();
			Loaded.Add(Name, Sound);
		}
		return Sound;
	}

	/** One setting per radius: full volume close by, then falling and getting duller, silent at the radius. */
	USoundAttenuation* FindSoundAttenuation(float Radius)
	{
		static TMap<int32, TWeakObjectPtr<USoundAttenuation>> Made;
		const int32 Key = FMath::Max(FMath::RoundToInt32(Radius / 50.f), 1);
		if (USoundAttenuation* Existing = Made.FindRef(Key).Get())
		{
			return Existing;
		}

		const float Outer = Key * 50.f;
		const float Inner = FMath::Clamp(Outer * 0.12f, 40.f, 2000.f);

		USoundAttenuation* Result = NewObject<USoundAttenuation>(GetTransientPackage());
		Result->AddToRoot();
		FSoundAttenuationSettings& Settings = Result->Attenuation;
		Settings.bAttenuate = true;
		Settings.bSpatialize = true;
		Settings.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
		Settings.FalloffMode = ENaturalSoundFalloffMode::Silent;
		Settings.dBAttenuationAtMax = -45.f;
		Settings.AttenuationShape = EAttenuationShape::Sphere;
		Settings.AttenuationShapeExtents = FVector(Inner, 0.0, 0.0);
		Settings.FalloffDistance = Outer - Inner;
		// Without this, a sound from the side plays in one ear only, which no real place does. The closer it is, the more it is all around.
		// Own steps and buttons at arm's length must not jump between the ears.
		Settings.NonSpatializedRadiusStart = FMath::Clamp(Outer * 0.6f, 120.f, 1200.f);
		Settings.NonSpatializedRadiusEnd = 30.f;
		// Air and structure swallow the high tones
		Settings.bAttenuateWithLPF = true;
		Settings.LPFRadiusMin = Inner;
		Settings.LPFRadiusMax = Outer;
		Settings.LPFFrequencyAtMin = 20000.f;
		Settings.LPFFrequencyAtMax = FMath::GetMappedRangeValueClamped(FVector2f(4000.f, 20000.f), FVector2f(3000.f, 1200.f), Outer);
		Made.Add(Key, Result);
		return Result;
	}
}

USoundBase* Stratum::FindSound(const TCHAR* Name)
{
	check(IsInGameThread());
	static TSet<FString> Missing;
	const FString Key(Name);
	if (Missing.Contains(Key))
	{
		return nullptr;
	}
	USoundBase* Sound = LoadStratumSound(Key);
	if (!Sound)
	{
		Missing.Add(Key);
		UE_LOG(LogStratum, Warning, TEXT("Sound S_%s is missing. Run Tools/make_sounds.py and Tools/Editor/build_sounds.py."), Name);
	}
	return Sound;
}

void Stratum::PlaySound(const UObject* World, const TCHAR* Name, const FVector& Location, float Volume, float Pitch, float Radius, int32 Variants)
{
	if (!GEngine || !GEngine->UseSound() || !World || Volume <= 0.f)
	{
		return;
	}

	FString FullName(Name);
	if (Variants > 0)
	{
		// Never the same one twice in a row
		static TMap<FString, int32> LastVariant;
		int32& Last = LastVariant.FindOrAdd(FullName, 0);
		int32 Next = FMath::RandRange(1, Variants);
		if (Next == Last && Variants > 1)
		{
			Next = Next % Variants + 1;
		}
		Last = Next;
		FullName += FString::Printf(TEXT("_%d"), Next);
	}

	if (USoundBase* Sound = FindSound(*FullName))
	{
		UGameplayStatics::PlaySoundAtLocation(World, Sound, Location, FRotator::ZeroRotator, Volume, FMath::Max(Pitch, 0.1f), 0.f, FindSoundAttenuation(Radius));
	}
}

UAudioComponent* Stratum::SpawnLoop(const TCHAR* Name, USceneComponent* Parent, float Volume, float Radius, bool bAutoStart)
{
	if (!Parent || !Parent->GetWorld())
	{
		return nullptr;
	}

	AActor* Owner = Parent->GetOwner();
	UAudioComponent* Loop = NewObject<UAudioComponent>(Owner ? static_cast<UObject*>(Owner) : static_cast<UObject*>(Parent));
	Loop->bAutoActivate = false;
	Loop->bAutoDestroy = false;
	Loop->bStopWhenOwnerDestroyed = true;
	Loop->VolumeMultiplier = Volume;
	Loop->AttenuationSettings = FindSoundAttenuation(Radius);
	Loop->Sound = GEngine && GEngine->UseSound() ? FindSound(Name) : nullptr;
	Loop->SetupAttachment(Parent);
	Loop->RegisterComponentWithWorld(Parent->GetWorld());
	if (bAutoStart && Loop->Sound)
	{
		Loop->Play();
	}
	return Loop;
}

void Stratum::SetMasterVolume(float Volume)
{
	StratumMasterVolume = FMath::Clamp(Volume, 0.f, 1.f);
	if (!GEngine)
	{
		return;
	}
	for (const FWorldContext& Context : GEngine->GetWorldContexts())
	{
		if (Context.World() && Context.World()->IsGameWorld())
		{
			ApplyMasterVolume(Context.World(), StratumMasterVolume);
		}
	}
}

float Stratum::GetMasterVolume()
{
	return StratumMasterVolume;
}

void Stratum::ApplyMasterVolume(const UWorld* World, float Volume)
{
	if (FAudioDevice* Device = World ? World->GetAudioDeviceRaw() : nullptr)
	{
		Device->SetTransientPrimaryVolume(Volume);
	}
}

void Stratum::PreloadSounds()
{
	if (!GEngine || !GEngine->UseSound())
	{
		return;
	}
	int32 Missing = 0;
	for (const TCHAR* Name : StratumSoundNames)
	{
		Missing += LoadStratumSound(Name) ? 0 : 1;
	}
	if (Missing > 0)
	{
		UE_LOG(LogStratum, Warning, TEXT("%d of %d sounds are missing. Run Tools/make_sounds.py and Tools/Editor/build_sounds.py."), Missing, int32(UE_ARRAY_COUNT(StratumSoundNames)));
	}
}
