#include "World/StratumSound.h"

#include "AssetRegistry/AssetData.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "AudioDevice.h"
#include "AudioDeviceManager.h"
#include "AudioThread.h"
#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/PlatformProperties.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundClass.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "UObject/SoftObjectPath.h"
#include "World/StratumAmbience.h"

namespace
{
	float StratumMasterVolume = 1.f;

	const TCHAR* const StratumSoundFolder = TEXT("/Game/Stratum/Sounds");
	/** Long pieces. They are not loaded with everything else. */
	const TCHAR* const StratumMusicPrefix = TEXT("S_Music_");

	constexpr int32 NumSoundCategories = static_cast<int32>(EStratumSoundCategory::Num);
	float StratumCategoryVolumes[NumSoundCategories] = { 1.f, 1.f, 1.f };
	float StratumSurroundingsDuck = 1.f;

	/** What the category lets through right now. */
	float GetCategoryGain(EStratumSoundCategory Category)
	{
		return StratumCategoryVolumes[static_cast<int32>(Category)] * (Category == EStratumSoundCategory::Surroundings ? StratumSurroundingsDuck : 1.f);
	}

	/**
	 * The engine multiplies the volume of its class into every loop and every piece of music, without touching the volume the owner sets.
	 * Made in code, so there is no asset that a sound could miss.
	 */
	USoundClass* FindSoundClass(EStratumSoundCategory Category)
	{
		static USoundClass* Classes[NumSoundCategories] = {};
		static const TCHAR* const Names[NumSoundCategories] = { TEXT("StratumEffects"), TEXT("StratumSurroundings"), TEXT("StratumMusic") };
		const int32 Index = static_cast<int32>(Category);
		if (!Classes[Index])
		{
			Classes[Index] = NewObject<USoundClass>(GetTransientPackage(), Names[Index], RF_Transient);
			Classes[Index]->AddToRoot();
			Classes[Index]->Properties.Volume = GetCategoryGain(Category);
			// A device that starts later finds the class by itself.
			if (FAudioDeviceManager* Devices = FAudioDeviceManager::Get())
			{
				Devices->RegisterSoundClass(Classes[Index]);
			}
		}
		return Classes[Index];
	}

	void ApplyCategoryVolume(EStratumSoundCategory Category)
	{
		if (!GEngine || !GEngine->UseSound())
		{
			return;
		}
		// The audio thread reads the properties of the class in every update.
		FAudioThread::RunCommandOnAudioThread([Class = FindSoundClass(Category), Gain = GetCategoryGain(Category)] { Class->Properties.Volume = Gain; });
	}

	FString GetSoundPackage(const FString& Name)
	{
		return FString(StratumSoundFolder) / TEXT("S_") + Name;
	}

	/** Pieces that were loaded ahead. Playing one hands it over to its component, so it leaves the memory afterwards. */
	TMap<FString, TWeakObjectPtr<USoundBase>>& GetPreloadedMusic()
	{
		static TMap<FString, TWeakObjectPtr<USoundBase>> Loaded;
		return Loaded;
	}

	void LoadMusic(const FString& Name, TFunction<void(USoundBase*)> Done)
	{
		const FSoftObjectPath Path(GetSoundPackage(Name) + TEXT(".S_") + Name);
		Path.LoadAsync(FLoadSoftObjectPathAsyncDelegate::CreateLambda([Done = MoveTemp(Done)](const FSoftObjectPath& Loaded, UObject* Object)
		{
			USoundBase* Sound = Cast<USoundBase>(Object);
			if (!Sound)
			{
				UE_LOG(LogStratum, Warning, TEXT("Music %s could not be loaded"), *Loaded.ToString());
			}
			UGameplayStatics::PrimeSound(Sound);
			Done(Sound);
		}));
	}

	void StartMusic(UAudioComponent& Music, USoundBase* Sound, float FadeIn)
	{
		Music.SetSound(Sound);
		if (FadeIn > 0.f)
		{
			Music.FadeIn(FadeIn);
		}
		else
		{
			Music.Play();
		}
	}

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

		const FString Package = GetSoundPackage(Name);
		USoundBase* Sound = FPackageName::DoesPackageExist(Package)
			? LoadObject<USoundBase>(nullptr, *(Package + TEXT(".S_") + Name)) : nullptr;
		if (Sound)
		{
			Sound->AddToRoot();
			Loaded.Add(Name, Sound);
		}
		return Sound;
	}

	/** How many sounds share the name: S_<Name>, S_<Name>_2, S_<Name>_3 and so on. */
	int32 CountSisters(const FString& Name)
	{
		static TMap<FString, int32> Counted;
		int32& Count = Counted.FindOrAdd(Name, 0);
		if (Count == 0)
		{
			Count = 1;
			while (FPackageName::DoesPackageExist(GetSoundPackage(FString::Printf(TEXT("%s_%d"), *Name, Count + 1))))
			{
				++Count;
			}
		}
		return Count;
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

void Stratum::PlayDistant(const AActor& Owner, const TCHAR* Name, const FVector& Location, float Volume, float Pitch, float Radius)
{
	static constexpr float SpeedOfSound = 34300.f;

	const APlayerController* PC = Owner.GetWorld()->GetFirstPlayerController();
	FVector Ears = Location;
	FRotator Rotation;
	if (PC)
	{
		PC->GetPlayerViewPoint(Ears, Rotation);
	}
	FTimerHandle Later;
	Owner.GetWorldTimerManager().SetTimer(Later, FTimerDelegate::CreateWeakLambda(&Owner, [&Owner, Sound = FString(Name), Location, Volume, Pitch, Radius]
	{
		PlaySound(&Owner, *Sound, Location, Volume, Pitch, Radius);
	}), FMath::Max(FVector::Dist(Ears, Location) / SpeedOfSound, 0.001), false);
}

void Stratum::PlaySound(const UObject* World, const TCHAR* Name, const FVector& Location, float Volume, float Pitch, float Radius, int32 Variants, EStratumSoundCategory Category)
{
	Volume *= GetCategoryGain(Category);
	if (!GEngine || !GEngine->UseSound() || !World || Volume <= 0.f)
	{
		return;
	}

	FString FullName(Name);
	// Without a number from the caller: what comes again and again has sisters, and the first of them has no number.
	const bool bSisters = Variants <= 0;
	if (bSisters)
	{
		Variants = CountSisters(FullName);
		Pitch *= Variants > 1 ? FMath::FRandRange(0.96f, 1.04f) : 1.f;
	}
	if (Variants > 1 || !bSisters)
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
		if (!bSisters || Next > 1)
		{
			FullName += FString::Printf(TEXT("_%d"), Next);
		}
	}

	if (USoundBase* Sound = FindSound(*FullName))
	{
		UGameplayStatics::PlaySoundAtLocation(World, Sound, Location, FRotator::ZeroRotator, Volume, FMath::Max(Pitch, 0.1f), 0.f, FindSoundAttenuation(Radius));
	}
}

UAudioComponent* Stratum::SpawnLoop(const TCHAR* Name, USceneComponent* Parent, float Volume, float Radius, bool bAutoStart, EStratumSoundCategory Category)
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
	Loop->SoundClassOverride = FindSoundClass(Category);
	Loop->AttenuationSettings = FindSoundAttenuation(Radius);
	Loop->Sound = GEngine && GEngine->UseSound() ? FindSound(Name) : nullptr;
	Loop->SetupAttachment(Parent);
	Loop->RegisterComponentWithWorld(Parent->GetWorld());
	if (bAutoStart && Loop->Sound)
	{
		// Two doors that open together must not play the same samples at the same time, and no loop begins at zero. The shortest one takes 6 s.
		Loop->FadeIn(0.1f, 1.f, FMath::FRandRange(0.f, 5.f));
	}
	return Loop;
}

UAudioComponent* Stratum::PlayMusic(const UObject* World, const TCHAR* Name, float Volume, float FadeIn)
{
	check(IsInGameThread());
	UWorld* Place = World ? World->GetWorld() : nullptr;
	AActor* Owner = Place ? Place->GetWorldSettings() : nullptr;
	if (!GEngine || !GEngine->UseSound() || !Owner)
	{
		return nullptr;
	}
	const FString Key(Name);
	if (!FPackageName::DoesPackageExist(GetSoundPackage(Key)))
	{
		UE_LOG(LogStratum, Warning, TEXT("Music S_%s is missing. Run Tools/make_sounds.py and Tools/Editor/build_sounds.py."), Name);
		return nullptr;
	}

	UAudioComponent* Music = NewObject<UAudioComponent>(Owner);
	Music->bAutoActivate = false;
	Music->bAutoDestroy = true;
	Music->bStopWhenOwnerDestroyed = true;
	Music->bAllowSpatialization = false;
	Music->VolumeMultiplier = Volume;
	Music->SoundClassOverride = FindSoundClass(EStratumSoundCategory::Music);
	Music->RegisterComponentWithWorld(Place);

	TWeakObjectPtr<USoundBase> Ready;
	if (GetPreloadedMusic().RemoveAndCopyValue(Key, Ready) && Ready.IsValid())
	{
		StartMusic(*Music, Ready.Get(), FadeIn);
		Ready->RemoveFromRoot();
		return Music;
	}
	LoadMusic(Key, [Weak = TWeakObjectPtr<UAudioComponent>(Music), FadeIn](USoundBase* Sound)
	{
		UAudioComponent* Waiting = Weak.Get();
		if (Waiting && Sound)
		{
			StartMusic(*Waiting, Sound, FadeIn);
		}
		else if (Waiting)
		{
			Waiting->DestroyComponent();
		}
	});
	return Music;
}

void Stratum::PreloadMusic(const TCHAR* Name)
{
	check(IsInGameThread());
	const FString Key(Name);
	if (!GEngine || !GEngine->UseSound() || GetPreloadedMusic().Contains(Key) || !FPackageName::DoesPackageExist(GetSoundPackage(Key)))
	{
		return;
	}
	// Counts as asked for from now on, so a second call does not load it again.
	GetPreloadedMusic().Add(Key);
	LoadMusic(Key, [Key](USoundBase* Sound)
	{
		TWeakObjectPtr<USoundBase>* Entry = GetPreloadedMusic().Find(Key);
		if (Entry && Sound)
		{
			Sound->AddToRoot();
			*Entry = Sound;
		}
	});
}

void Stratum::DuckSurroundings(const UObject* World, float Amount, float Seconds)
{
	const UWorld* Place = World ? World->GetWorld() : nullptr;
	if (UStratumAmbience* Ambience = Place ? Place->GetSubsystem<UStratumAmbience>() : nullptr)
	{
		Ambience->Duck(Amount, Seconds);
	}
}

void Stratum::SetSurroundingsDuck(float Remaining)
{
	StratumSurroundingsDuck = FMath::Clamp(Remaining, 0.f, 1.f);
	ApplyCategoryVolume(EStratumSoundCategory::Surroundings);
}

void Stratum::SetCategoryVolume(EStratumSoundCategory Category, float Volume)
{
	StratumCategoryVolumes[static_cast<int32>(Category)] = FMath::Clamp(Volume, 0.f, 1.f);
	ApplyCategoryVolume(Category);
}

float Stratum::GetCategoryVolume(EStratumSoundCategory Category)
{
	return StratumCategoryVolumes[static_cast<int32>(Category)];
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
	IAssetRegistry* Registry = IAssetRegistry::Get();
	if (!Registry)
	{
		return;
	}
	if (!FPlatformProperties::RequiresCookedData())
	{
		// Without the editor nothing may have looked into the folder yet. A packaged game brings the finished list along.
		Registry->ScanPathsSynchronous({ FString(StratumSoundFolder) });
	}
	TArray<FAssetData> Assets;
	Registry->GetAssetsByPath(StratumSoundFolder, Assets);
	int32 Count = 0;
	for (const FAssetData& Asset : Assets)
	{
		const FString Name = Asset.AssetName.ToString();
		if (Name.StartsWith(TEXT("S_")) && !Name.StartsWith(StratumMusicPrefix))
		{
			Count += LoadStratumSound(Name.RightChop(2)) ? 1 : 0;
		}
	}
	if (Count == 0)
	{
		UE_LOG(LogStratum, Warning, TEXT("No sounds in %s. Run Tools/make_sounds.py and Tools/Editor/build_sounds.py."), StratumSoundFolder);
	}
}
