#pragma once

#include "CoreMinimal.h"

class FStratumMenuModel;
enum class EStratumMenuPage : uint8;
struct FStratumMenuEntry;

/** What stands on each page of the menu. */
namespace StratumMenuPages
{
	/** The actions of the lines call the model, so they must not outlive it. */
	TArray<FStratumMenuEntry> Make(EStratumMenuPage Page, FStratumMenuModel& Model);
}
