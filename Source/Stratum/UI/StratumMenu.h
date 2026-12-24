#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "StratumMenu.generated.h"

class APlayerController;
class AStratumCharacterBase;
class FStratumMenuModel;
enum class EStratumMenuPage : uint8;
class IStratumMenuSurface;
class SStratumMenu;
class UEnhancedInputComponent;
class UInputAction;
class UInputComponent;
struct FInputActionValue;

/**
 * The settings menu. Opens and closes on AStratumCharacterBase::OnMenu and on Escape.
 * The game goes on behind it, because stopping the world would also stop the hands and the lift the player stands on.
 * The body ignores all input until the menu closes. Settings apply at once and are saved when it closes.
 * The card at the end appears by itself, so it first ignores all input for a moment, follows the view in VR and wants every choice twice.
 * A button pressed by chance must not close it unread.
 *
 * -StratumMenuTest opens the menu 3 s after the start, changes every option and puts it back without saving, closes the menu,
 * checks that the player can walk again and logs all of it. The picture goes to Saved/MenuTest.
 * With -StratumMenuTestQuit the game ends afterwards.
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

	/** False while the card at the end still ignores all input. */
	UFUNCTION(BlueprintPure, Category = "Menu")
	bool IsListening() const;

	/** Takes effect in the next tick, so it is safe to call from input events and from the menu itself. */
	UFUNCTION(BlueprintCallable, Category = "Menu")
	void Toggle() { bToggle = true; }

	/** Opens the card at the end of the demo. Returns false if that is not possible right now. */
	bool ShowEnding(const FText& Note);

private:
	enum class EState : uint8
	{
		Closed,
		/** Visible, but sticks and buttons from before are not released yet. */
		Opening,
		Open
	};

	enum class EAfter : uint8 { Nothing, StartOver, Quit };

	void FindPlayer();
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
	void Click() const;
	void CloseThen(EAfter What);

	/** The menu button and Escape. */
	void OnMenuKey();
	void OnUp();
	void OnDown();
	void OnLeft();
	void OnRight();
	void OnAccept();
	void OnMove(const FInputActionValue& Value);
	void OnTurn(const FInputActionValue& Value);
	void OnLeftHand();
	void OnRightHand();
	void Press(bool bLeft);

	void StartTest();
	void TickTest(float DeltaTime);
	void PressKey(const FKey& Key) const;
	void PushStick(double Y) const;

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

	EState State = EState::Closed;
	EAfter After = EAfter::Nothing;
	bool bToggle = false;
	bool bChanged = false;
	/** First line of the card at the end. */
	FText EndingNote;
	/** The menu is closed, but the body still waits for its input. */
	bool bGiveBack = false;
	/** Opened or closed at this time. */
	double SwitchedAt = 0.0;

	/** What the sticks did in this frame. X is right, Y is up. */
	FVector2D Stick = FVector2D::ZeroVector;
	FIntPoint StickDirection = FIntPoint::ZeroValue;
	double StickRepeatAt = 0.0;
	/** Pushed since before the menu listened, so it has to be released first. */
	bool bStickHeld = false;

	/** Automatic test: small steps, one after the other. */
	TArray<TFunction<void()>> TestSteps;
	int32 TestStep = INDEX_NONE;
	/** Before this step the menu has to stay open. */
	int32 TestCloseStep = 0;
	double TestTime = 0.0;
	double TestStepAt = 0.0;
	/** Held on the stick between two steps. */
	double TestPush = 0.0;
	double TestFurthest = 0.0;
	FVector TestPlace = FVector::ZeroVector;
	int32 TestFails = 0;
	bool bTesting = false;
};
