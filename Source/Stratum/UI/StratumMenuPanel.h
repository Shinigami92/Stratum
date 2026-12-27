#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StratumMenuPanel.generated.h"

class APawn;
class APlayerController;
class SStratumMenu;
class UMaterialInterface;
class UMotionControllerComponent;
class UStaticMeshComponent;
class UWidgetComponent;

/** The menu as a panel in the world, with a beam from every hand that points at it. Stays where it was opened, or follows the view. */
UCLASS(NotPlaceable, Transient)
class AStratumMenuPanel : public AActor
{
	GENERATED_BODY()

public:
	AStratumMenuPanel();

	/** Puts the panel in front of the player's eyes, closer if something is in the way, but always equally large to the eye. */
	void Show(const APlayerController& PC, const APawn& Body, const TSharedRef<SStratumMenu>& InMenu, bool bInFollow);

	/** Lets the hands point. Returns false once the player is too far away to use the panel. */
	bool UpdatePointing(const APlayerController& PC);

	/** Presses what this hand points at. Returns false if it points somewhere else. */
	bool Press(bool bLeft);

	/** Lets go of a slider that this hand pulls. */
	void Release(bool bLeft);

protected:
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UPROPERTY(VisibleAnywhere, Category = "Menu")
	TObjectPtr<UWidgetComponent> Panel;

	/** Not transient, so it is packaged. */
	UPROPERTY()
	TObjectPtr<UMaterialInterface> BeamMaterial;

	UPROPERTY(VisibleAnywhere, Category = "Menu")
	TObjectPtr<UStaticMeshComponent> LeftBeam;

	UPROPERTY(VisibleAnywhere, Category = "Menu")
	TObjectPtr<UStaticMeshComponent> RightBeam;

private:
	struct FHand
	{
		TWeakObjectPtr<UMotionControllerComponent> Controller;
		/** Hangs on the controller and tells where it points. */
		TWeakObjectPtr<USceneComponent> Pointer;
		/** Where it points on the panel, 0 to 1 from the top left. */
		TOptional<FVector2D> Aim;
		/** The same, but also set next to the panel, so that a slider can be pulled to its end without care. */
		TOptional<FVector2D> WideAim;
	};

	/** Puts the panel in this direction from the eyes. */
	void PlaceAt(const FVector& Eyes, const FRotator& Heading);
	/** Brings the panel back in front of eyes that turned away. */
	void Follow(const FVector& Eyes, const FRotator& View);
	/** Where the ray meets the panel, or the plane around it. */
	bool FindAim(const FVector& Start, const FVector& Direction, FVector2D& OutAim, double& OutDistance) const;
	void UpdateHand(FHand& Hand, UStaticMeshComponent& Beam);

	TSharedPtr<SStratumMenu> Menu;
	TWeakObjectPtr<const APawn> Player;
	bool bFollow = false;
	/** The panel is as bright as ever, however dark the world is. */
	void KeepReadable();
	float LastTint = 0.f;
	bool bComing = false;
	/** Direction of the panel from the eyes. */
	FRotator PanelHeading = FRotator::ZeroRotator;

	FHand Left;
	FHand Right;
	/** The hand that moves the dot. The other one takes over when it presses, or when this one points away. */
	bool bLeftLeads = false;
};
