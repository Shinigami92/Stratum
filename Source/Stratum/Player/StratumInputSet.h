#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "StratumInputSet.generated.h"

class UInputAction;
class UInputMappingContext;

/**
 * All input assets in one place. The VR mapping context is not listed here: OpenXR reads it at startup
 * from Project Settings > Enhanced Input > Default Mapping Contexts.
 */
UCLASS(BlueprintType)
class STRATUM_API UStratumInputSet : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shared")
	TObjectPtr<UInputAction> Move;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shared")
	TObjectPtr<UInputAction> Jump;

	/** What it does is up to the player, see EStratumRunStyle. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shared")
	TObjectPtr<UInputAction> Sprint;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shared")
	TObjectPtr<UInputAction> Lamp;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shared")
	TObjectPtr<UInputAction> Menu;

	/** Notes a place in the recording, see AStratumCharacterBase::MarkPlace. Does nothing in the released game. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shared")
	TObjectPtr<UInputAction> Mark;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flat")
	TObjectPtr<UInputMappingContext> FlatContext;

	/** Mouse: moves the view by the given amount. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flat")
	TObjectPtr<UInputAction> LookDelta;

	/** Gamepad: turns the view at the given rate. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flat")
	TObjectPtr<UInputAction> LookRate;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flat")
	TObjectPtr<UInputAction> Interact;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UInputAction> Turn;

	/** The same stick forward and back: scrolls the menu, and makes the player run if they want that, see EStratumRunStyle. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UInputAction> Push;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UInputAction> InteractLeft;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UInputAction> InteractRight;
};
