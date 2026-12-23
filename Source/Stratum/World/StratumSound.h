#pragma once

#include "CoreMinimal.h"

class UAudioComponent;
class USceneComponent;
class USoundBase;

// Windows headers turn this name into PlaySoundW
#ifdef PlaySound
#undef PlaySound
#endif

/** Sounds come from Tools/make_sounds.py and Tools/Editor/build_sounds.py. All functions are for the game thread and do nothing without audio. */
namespace Stratum
{
	/** Loads /Game/Stratum/Sounds/S_<Name>. Missing sounds are logged once and are silent. Keeps sounds in memory. */
	STRATUM_API USoundBase* FindSound(const TCHAR* Name);

	/** Plays S_<Name>_1 to S_<Name>_<Variants> at random, or S_<Name> if Variants is 0. Positioned in the world, heard up to Radius. */
	STRATUM_API void PlaySound(const UObject* World, const TCHAR* Name, const FVector& Location, float Volume = 1.f, float Pitch = 1.f, float Radius = 4000.f, int32 Variants = 0);

	/**
	 * A positioned loop that belongs to a component. The caller changes volume and pitch and stops it.
	 * Never null, also without audio or if the sound is missing, unless Parent is null or not in a world.
	 */
	STRATUM_API UAudioComponent* SpawnLoop(const TCHAR* Name, USceneComponent* Parent, float Volume = 1.f, float Radius = 4000.f, bool bAutoStart = true);

	/** Volume of the whole game, 0 to 1. Applies to everything at once, also to sounds that are already playing. */
	STRATUM_API void SetMasterVolume(float Volume);
	STRATUM_API float GetMasterVolume();

	/** Loads all sounds of the game, so that the first step or door does not cause a hitch. */
	void PreloadSounds();

	/** Sets the master volume on the audio device of a world again. The engine resets it when maps change. */
	void ApplyMasterVolume(const UWorld* World, float Volume);
}
