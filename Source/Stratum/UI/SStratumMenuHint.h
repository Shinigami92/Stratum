#pragma once

#include "CoreMinimal.h"
#include "UI/StratumMenuColors.h"
#include "Widgets/SCompoundWidget.h"

/** One line at the bottom left of the screen that says how the menu opens. It comes and goes by itself and never takes a click. */
class SStratumMenuHint : public SCompoundWidget
{
public:
	/** Seconds from the first to the last trace of it. */
	static constexpr float ShowTime = 10.f;

	SLATE_BEGIN_ARGS(SStratumMenuHint) {}
		/** Name of the key, for whatever the player holds right now. */
		SLATE_ATTRIBUTE(FText, Key)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	/** Every frame, with the time of the game. */
	void Refresh(float DeltaTime);

	bool IsOver() const { return Shown >= ShowTime; }

private:
	/** As large as the same text in the menu. */
	float Scale = 1.f;
	float Shown = 0.f;
	FStratumMenuColors Colors;
};
