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

	/** Hold it, or tap it to keep going until the player stops. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shared")
	TObjectPtr<UInputAction> Sprint;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shared")
	TObjectPtr<UInputAction> Lamp;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shared")
	TObjectPtr<UInputAction> Menu;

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

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UInputAction> InteractLeft;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UInputAction> InteractRight;

	/** Until there is a settings menu, these switch the comfort options directly. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UInputAction> ToggleTeleport;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "VR")
	TObjectPtr<UInputAction> ToggleSnapTurn;
};
