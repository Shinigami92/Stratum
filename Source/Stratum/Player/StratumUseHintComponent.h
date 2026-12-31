#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Interaction/StratumInteractable.h"
#include "StratumUseHintComponent.generated.h"

class FStratumKeyBindings;
class SStratumUseHint;
class UStaticMeshComponent;
class UStratumInteractorComponent;

/**
 * Says on the screen what the player can use: a bright edge around the part to use, and a small line with the key for it.
 * Belongs to the flat pawn. In VR the hands show it, and there is no screen to write on.
 */
UCLASS()
class STRATUM_API UStratumUseHintComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UStratumUseHintComponent();

	/** Whose focus counts. Set once by the pawn. */
	void Follow(UStratumInteractorComponent& InInteractor);

	/** A ladder is right in front of the player, who is not on it. Has to be said every frame. */
	void SetLadderAhead(bool bAhead) { bLadderAhead = bAhead; }
	/** The player has climbed, so from now on ladders explain themselves. */
	void OnClimbed() { bKnowsLadders = true; }
	bool KnowsLadders() const { return bKnowsLadders; }

	/** The line on the screen, or null as long as there was none. For tests. */
	const SStratumUseHint* GetHint() const { return Hint.Get(); }

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	/** What the player looks at and could use, near enough. */
	FStratumUse FindUse() const;
	/** Moves the bright edge to these parts. */
	void Mark(TArrayView<UStaticMeshComponent* const> Parts);
	void UpdateHint(EStratumUse Kind, bool bClimb, float DeltaTime);
	/** For whatever the player holds right now. */
	FText GetKeyText(bool bClimb) const;
	static FText GetText(EStratumUse Kind, bool bClimb);

	UPROPERTY(Transient)
	TObjectPtr<UStratumInteractorComponent> Interactor;

	TArray<TWeakObjectPtr<UStaticMeshComponent>> Marked;
	TSharedPtr<SStratumUseHint> Hint;
	TSharedPtr<FStratumKeyBindings> Keys;

	/** Used while looking at it. The line stays away until the player looks somewhere else, nobody has to read it twice. */
	TWeakObjectPtr<AActor> Known;
	/** For how long the same thing was in front of the player. */
	float LookedFor = 0.f;
	TWeakObjectPtr<AActor> LookedAt;
	bool bLadderAhead = false;
	bool bKnowsLadders = false;
};
