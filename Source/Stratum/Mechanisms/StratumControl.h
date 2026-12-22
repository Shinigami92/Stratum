#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/StratumInteractable.h"
#include "StratumControl.generated.h"

class AStratumMover;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class EStratumControlAction : uint8
{
	Toggle,
	MoveToStart,
	MoveToEnd
};

/** A button that drives a mover. */
UCLASS()
class STRATUM_API AStratumControl : public AActor, public IStratumInteractable
{
	GENERATED_BODY()

public:
	AStratumControl();

	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Control")
	TObjectPtr<AStratumMover> Target;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Control")
	EStratumControlAction Action = EStratumControlAction::Toggle;

	virtual void AddFocus() override;
	virtual void RemoveFocus() override;
	virtual void BeginInteract(const FStratumInteraction& Interaction) override;
	virtual void EndInteract(const FStratumInteraction& Interaction) override;

protected:
	/** Materials read the highlight (0 to 1) from custom primitive data at this index. */
	static constexpr int32 HighlightDataIndex = 0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Control")
	TObjectPtr<UStaticMeshComponent> Mesh;

private:
	void UpdateHighlight();

	int32 FocusCount = 0;
	int32 PressCount = 0;
};
