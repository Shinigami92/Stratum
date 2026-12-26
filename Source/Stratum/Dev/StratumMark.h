#pragma once

#include "Components/SceneCaptureComponent2D.h"
#include "CoreMinimal.h"
#include "StratumMark.generated.h"

class AStratumCharacterBase;

/** Sees what only the player sees: gloves, arms and the lamp in the hand. */
UCLASS(NotBlueprintable, NotPlaceable, Transient)
class UStratumMarkCamera : public USceneCaptureComponent2D
{
	GENERATED_BODY()

public:
	virtual const AActor* GetViewOwner() const override { return GetOwner(); }
};

namespace Stratum
{
	/**
	 * Everything somebody needs afterwards to find out what the player saw at this moment, next to the recording of the playtest:
	 *   <recording>_mark01.png   what the eyes saw
	 *   <recording>_mark01.txt   eyes, body, both hands and what they hold and point at, all surfaces in the middle of the view, everything close by with or without collision,
	 *                            the state of all mechanisms and lamps nearby, loaded places, the last frames and the settings
	 * `Short` is the row in the recording itself. `Done` is called on the game thread once all of it is written, and says whether that worked.
	 */
	STRATUM_API void SaveMark(AStratumCharacterBase& Player, int32 Number, const FString& Short, TFunction<void(bool)> Done);
}
