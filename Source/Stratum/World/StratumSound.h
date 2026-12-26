#pragma once

#include "CoreMinimal.h"

class UAudioComponent;
class USceneComponent;
class USoundBase;

// Windows headers turn this name into PlaySoundW
#ifdef PlaySound
#undef PlaySound
#endif

/** Which slider of the menu a sound follows. */
enum class EStratumSoundCategory : uint8
{
	/** Steps, doors, controls, machines: everything something does. */
	Effects,
	/** Wind, hum and distant metal: everything that is just there. */
	Surroundings,
	Music,
	Num
};

/** Sounds come from Tools/make_sounds.py and Tools/Editor/build_sounds.py. All functions are for the game thread and do nothing without audio. */
namespace Stratum
{
	/** Loads /Game/Stratum/Sounds/S_<Name>. Missing sounds are logged once and are silent. Keeps sounds in memory. */
	STRATUM_API USoundBase* FindSound(const TCHAR* Name);

	/** Plays S_<Name>_1 to S_<Name>_<Variants> at random, or S_<Name> if Variants is 0. Positioned in the world, heard up to Radius. */
	STRATUM_API void PlaySound(const UObject* World, const TCHAR* Name, const FVector& Location, float Volume = 1.f, float Pitch = 1.f, float Radius = 4000.f, int32 Variants = 0,
		EStratumSoundCategory Category = EStratumSoundCategory::Effects);

	/** The same from far away: it needs its time to reach the player. Nothing happens if the owner is gone until then. */
	STRATUM_API void PlayDistant(const AActor& Owner, const TCHAR* Name, const FVector& Location, float Volume = 1.f, float Pitch = 1.f, float Radius = 30000.f);

	/**
	 * A positioned loop that belongs to a component. The caller changes volume and pitch and stops it.
	 * Never null, also without audio or if the sound is missing, unless Parent is null or not in a world.
	 */
	STRATUM_API UAudioComponent* SpawnLoop(const TCHAR* Name, USceneComponent* Parent, float Volume = 1.f, float Radius = 4000.f, bool bAutoStart = true,
		EStratumSoundCategory Category = EStratumSoundCategory::Effects);

	/**
	 * Plays S_<Name>, for example Music_Planet, without a position. Null without audio or if there is no such sound.
	 * A piece that is not in memory yet starts as soon as it is loaded, without a hitch. PreloadMusic avoids that delay.
	 * Fade it out or stop it with the component, which destroys itself at the end. Destroying it also stops a piece that is still loading.
	 */
	STRATUM_API UAudioComponent* PlayMusic(const UObject* World, const TCHAR* Name, float Volume = 1.f, float FadeIn = 0.f);

	/** Loads a piece in the background. For places from where it can't be far to the moment that plays it. */
	STRATUM_API void PreloadMusic(const TCHAR* Name);

	/** Everything in the category Surroundings gets quieter by Amount (0 to 1) for this many seconds, with soft ends. The strongest one counts. */
	STRATUM_API void DuckSurroundings(const UObject* World, float Amount, float Seconds);

	/** Volume of the whole game, 0 to 1. Applies to everything at once, also to sounds that are already playing. */
	STRATUM_API void SetMasterVolume(float Volume);
	STRATUM_API float GetMasterVolume();

	/** Volume of one category, 0 to 1. Applies at once to loops and music. Short sounds follow from the next one on. */
	STRATUM_API void SetCategoryVolume(EStratumSoundCategory Category, float Volume);
	STRATUM_API float GetCategoryVolume(EStratumSoundCategory Category);

	/** What is left of the surroundings while something ducks them, 1 is all. Set by UStratumAmbience. */
	void SetSurroundingsDuck(float Remaining);

	/** Loads all sounds in the folder except music, so that the first step or door does not cause a hitch. */
	void PreloadSounds();

	/** Sets the master volume on the audio device of a world again. The engine resets it when maps change. */
	void ApplyMasterVolume(const UWorld* World, float Volume);
}
