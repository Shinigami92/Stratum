#pragma once

#include "CoreMinimal.h"
#include "UI/StratumMenuColors.h"
#include "Widgets/SCompoundWidget.h"

/** A key and what it does with the thing in the middle of the screen, small and below it. Looks like SStratumMenuHint. */
class SStratumUseHint : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SStratumUseHint) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	/** What it says from now on. While something else can still be read, that goes away first. */
	void Say(const FText& Key, const FText& Text);
	/** Every frame, with the time of the game. */
	void Refresh(float DeltaTime, bool bWanted);

	const FText& GetKey() const { return ShownKey; }
	const FText& GetText() const { return ShownText; }

private:
	float Scale = 1.f;
	float Opacity = 0.f;
	FText ShownKey;
	FText ShownText;
	FText NextKey;
	FText NextText;
	FStratumMenuColors Colors;
};
