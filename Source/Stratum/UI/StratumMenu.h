#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumMenu.generated.h"

class APlayerController;
class AStratumCharacterBase;
class FStratumKeyBindings;
class FStratumMenuModel;
class FStratumMenuTest;
enum class EStratumMenuPage : uint8;
class IStratumMenuSurface;
class SStratumMenu;
class SStratumMenuHint;
class UEnhancedInputComponent;
class UInputAction;
class UInputComponent;
struct FInputActionValue;

/**
 * The menu. Opens and closes on AStratumCharacterBase::OnMenu and on Escape.
 * The game goes on behind it, because stopping the world would also stop the hands and the lift the player stands on.
 * The body ignores all input until the menu closes. Settings apply at once and are saved when it closes.
 * The card at the end appears by itself, so it first ignores all input for a moment, follows the view in VR and wants every choice twice.
 * A button pressed by chance must not close it unread.
 *
 * What stands in it: StratumMenuPages. How it behaves: FStratumMenuModel. What it looks like: SStratumMenu.
 * This class connects them with the player's input. Its test is FStratumMenuTest, started with -StratumMenuTest.
 */
UCLASS()
class STRATUM_API UStratumMenu : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void OnWorldEndPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UStratumMenu, STATGROUP_Tickables); }

	UFUNCTION(BlueprintPure, Category = "Menu")
	bool IsOpen() const { return State != EState::Closed; }

	/** True if the player pressed something on a gamepad last, and nothing on the keyboard or the mouse since then. */
	bool IsOnGamepad() const { return bGamepad; }

	/** False while the card at the end still ignores all input. */
	UFUNCTION(BlueprintPure, Category = "Menu")
	bool IsListening() const;

	/** Takes effect in the next tick, so it is safe to call from input events and from the menu itself. */
	UFUNCTION(BlueprintCallable, Category = "Menu")
	void Toggle() { bToggle = true; }

	/** Opens the card at the end of the demo. Returns false if that is not possible right now. */
	bool ShowEnding(const FText& Note);

	/** Opens the page with the result of the benchmark. Returns false if that is not possible right now. */
	bool ShowBenchmark();

private:
	/** Presses keys, moves the pointer and looks at what happens in here. */
	friend class FStratumMenuTest;

	enum class EState : uint8
	{
		Closed,
		/** Visible, but sticks and buttons from before are not released yet. */
		Opening,
		Open
	};

	enum class EAfter : uint8 { Nothing, BackToLight, StartOver, BringBack, Quit, SwitchRayTracing, Benchmark, LeaveBenchmark };

	void FindPlayer();
	/** The two dark pictures beside the page that needs them. */
	void ShowPictures() const;
	bool Open(EStratumMenuPage Page);
	/** Gives the input to the menu. */
	void TakeInput();
	/** Hides the menu. The body gets its input back once everything is released, so closing does not also make a step or a turn. */
	void Close();
	void GiveInputBack();
	bool IsInputReleased() const;
	/** True while the card at the end can't even be closed. */
	bool IsTooEarly() const;
	/** True while a key is held that would go on moving the selection. */
	bool IsRepeating() const;
	void UpdateStick();
	/** True if this press belongs to the page, and not to a question that waits for a key. */
	bool IsForPage() const;
	void Click() const;
	void CloseThen(EAfter What);
	/** Once a new player stands in the world: with a headset asks how they want to move, on a screen says how the menu opens. */
	void WelcomeOnce();
	void ShowHint();
	void HideHint();
	/** While the benchmark runs: how far it is, and how one gets out of it. */
	void ShowRun();

	/** The menu button. */
	void OnMenuKey();
	/** Does the same, and always gets the player out of the question for a new key. */
	void OnEscape();
	/** Any key at any time: remembers whether the player holds a gamepad. */
	void OnDeviceKey(FKey Key);
	/** Only the selected line back to how it was at the first start. */
	void OnLineDefault();
	void OnUp();
	void OnDown();
	void OnLeft();
	void OnRight();
	/** The key is still held. */
	void OnLeftHeld();
	void OnRightHeld();
	void OnAccept();
	void OnNextTab();
	void OnPreviousTab();
	/** Every key there is, for the question which one to use. */
	void OnAnyKey(FKey Key);
	void OnMove(const FInputActionValue& Value);
	void OnTurn(const FInputActionValue& Value);
	/** The right stick up and down, of the right hand and of a gamepad. */
	void OnPush(const FInputActionValue& Value);
	void OnLook(const FInputActionValue& Value);
	void OnLeftHand();
	void OnRightHand();
	void OnLeftHandUp();
	void OnRightHandUp();
	void Press(bool bLeft);

	TWeakObjectPtr<APlayerController> Controller;
	TWeakObjectPtr<AStratumCharacterBase> Player;
	FDelegateHandle MenuHandle;

	/** Always listens for Escape. */
	UPROPERTY(Transient)
	TObjectPtr<UInputComponent> EscapeInput;

	/** Listens for everything else while the menu is open. */
	UPROPERTY(Transient)
	TObjectPtr<UEnhancedInputComponent> MenuInput;

	TSharedPtr<FStratumMenuModel> Model;
	TSharedPtr<SStratumMenu> Widget;
	TSharedPtr<IStratumMenuSurface> Surface;
	TSharedPtr<FStratumKeyBindings> Keys;

	EState State = EState::Closed;
	EAfter After = EAfter::Nothing;
	bool bGamepad = false;
	/** The time for WelcomeOnce. 0 for never. */
	double WelcomeAt = 0.0;
	TSharedPtr<SStratumMenuHint> Hint;
	bool bToggle = false;
	bool bChanged = false;
	bool bKeysChanged = false;
	/** Frame of the last OnMenuKey. The key for the menu can be one that also closes it. */
	uint64 MenuKeyFrame = 0;
	/** First line of the card at the end. */
	FText EndingNote;
	/** The menu is closed, but the body still waits for its input. */
	bool bGiveBack = false;
	/** Opened or closed at this time. */
	double SwitchedAt = 0.0;

	/** What the sticks did in this frame. X is right, Y is up. */
	FVector2D Stick = FVector2D::ZeroVector;
	/** The right one alone. Up and down scrolls, and in a hand the sides count like those of the left one. */
	FVector2D RightStick = FVector2D::ZeroVector;
	FIntPoint StickDirection = FIntPoint::ZeroValue;
	double StickRepeatAt = 0.0;
	/** Pushed since before the menu listened, so it has to be released first. */
	bool bStickHeld = false;

	/** Only with -StratumMenuTest. Nothing is saved while it runs. */
	TSharedPtr<FStratumMenuTest> Test;
};
