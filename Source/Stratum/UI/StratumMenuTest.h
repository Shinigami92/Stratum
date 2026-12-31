#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"

class UStratumMenu;
namespace StratumMenuTest { class FKeepOut; }
enum class EStratumMenuPage : uint8;
struct FStratumMenuEntry;

/**
 * -StratumMenuTest: 3 s after the start this opens the menu and goes through every page. Every option is changed with the keyboard, the gamepad,
 * the stick, the pointer and the arrows beside a slider, and put back. Lists are opened, left and used with all of them, and sliders are held. It also checks what the setting does, where that can be read back, and tries out new keys,
 * a new resolution, going back to defaults and the card at the end. Nothing is saved.
 * Everything is logged with "MenuTest:" in front, and there is a picture of every page in Saved/MenuTest.
 * With -StratumMenuTestQuit the game ends afterwards.
 */
class FStratumMenuTest
{
public:
	explicit FStratumMenuTest(UStratumMenu& InMenu);
	~FStratumMenuTest();

	/** Returns false when it is done. */
	bool Tick(float DeltaTime);
	void Fail(const TCHAR* What);

private:
	/** Arrows: the pointer on the arrows beside a slider. */
	enum class EInput : uint8 { Keyboard, Gamepad, Stick, Pointer, Arrows, Num };

	struct FStep
	{
		TFunction<void()> Run;
		/** Seconds until the next step. */
		double Wait = 0.0;
	};

	// --- Steps ---
	/** Runs after everything that is planned so far. Called from a step, it comes right after that step. */
	void Then(TFunction<void()> Run, double Wait = 0.12);
	/** Goes on when this is true, or after this many seconds. */
	void WaitFor(TFunction<bool()> Done, double Seconds);
	/** Counts a failure and names the result for the log. */
	const TCHAR* Check(bool bOk);
	void TakePicture(const FString& Name) const;

	void PlanOpen();
	void PlanPage(EStratumMenuPage Page, int32 Way);
	void PlanLines();
	void PlanOption(int32 Index);
	/** Everything one can do with the list of a choice. */
	void PlanList(int32 Index);
	/** A list that is longer than what can be seen of it. */
	void PlanLongList(int32 Index);
	/** Enter, A or a trigger on a line with two values: to the other one and back. */
	void PlanFlip(int32 Index);
	/** From one end of a slider to the other with a held key, a held button, a held stick and a held arrow, which stops when it is let go. */
	void PlanHold(int32 Index);
	/** Screen and headset must not change each other's volumes. */
	void PlanVolumes();
	void CheckColors();
	void PlanDefaults();
	void PlanKeys();
	/** Asks for a new key on this line, as if the player had pressed Enter there. */
	void PlanAsk(FName Keyboard, bool bGamepad);
	void PlanHDR();
	void PlanVideo();
	/** Every line of the page in turn, with large text, where most of them have to be scrolled to. */
	void PlanLargeText(EStratumMenuPage Page);
	/** From one end of the page to the other with the right stick, if there is something to scroll. */
	void PlanRoll(TFunction<void()> After);
	TArray<double> ReadValues() const;
	/** One line back to how it was at the first start, with every kind of input. */
	void PlanLineDefault(FName Name);
	/** An option that stands for several others. */
	void PlanTogether(FName Name, FName Part);
	/** Both start in the question and end with the answer that changes nothing. */
	void PlanStartOver();
	/** The page with two dark pictures, and every way back from it. */
	void PlanPictures();
	void PlanBenchmark();
	/** In the map of the benchmark: stop it, start it again, wait for the result and go back to the game. */
	void PlanRun();
	/** Whether the line at the bottom names the buttons of what was used last. */
	void PlanHints();
	/** What a new player with a headset is asked. */
	void PlanHowToMove();
	/** On a screen: how the menu opens is said once, until the player knows it. */
	void PlanHint();
	void PlanClose();
	void PlanCard();

	// --- Input ---
	void PressKey(const FKey& Key) const;
	/** Enter, A or a trigger that points nowhere. */
	void Accept(EInput Input) const;
	/** Escape, B or the menu button of a hand. */
	void GoBack(EInput Input) const;
	/** One line up (-1) or down (1). The stick stays there until it is let go. */
	void Move(EInput Input, int32 Direction);
	/** To the right, on the selected line. */
	void Hold(EInput Input);
	void LetGo();
	void Use(EInput Input, int32 Index, int32 Direction, double TargetPart);
	/** Mouse or hand, whatever the menu is shown for. Coordinates as in SStratumMenu. */
	FVector2f GetPlace(const FVector2D& Position) const;
	void PointerMove(const FVector2D& Position) const;
	void PointerDown(const FVector2D& Position, const FKey& Button) const;
	void PointerUp(const FVector2D& Position) const;
	void Wheel(const FVector2D& Position, float Delta) const;
	void Click(const TOptional<FVector2D>& Position) const;

	// --- Looking ---
	const FStratumMenuEntry& Line(int32 Index) const;
	int32 FindLine(FName Name) const;
	/** True if the game really does what this option says, or if there is no way to tell. */
	bool IsInEffect(const FStratumMenuEntry& Entry) const;
	static double ReadVariable(const TCHAR* Name);
	/** Settings are floats, and percent are made from them. */
	static bool IsSame(double A, double B) { return FMath::IsNearlyEqual(A, B, 0.01); }

	UStratumMenu& Menu;
	TArray<FStep> Steps;
	/** From the step that is running. */
	TArray<FStep> Added;
	bool bRunning = false;
	/** Something is so wrong that the rest makes no sense. */
	bool bGiveUp = false;
	/** The menu must not close by itself now. */
	bool bMustBeOpen = false;
	int32 Fails = 0;
	double Time = 0.0;
	double NextAt = 0.0;
	/** Since the last step. */
	int32 Frames = 0;
	int32 MadeUpMoves = 0;
	/** Real mouse, keys and gamepad would disturb the test. */
	TSharedRef<StratumMenuTest::FKeepOut> KeepOut;

	/** Held on the stick. */
	FVector2D Push = FVector2D::ZeroVector;
	/** The right stick, up is 1. */
	float RightPush = 0.f;
	/** A held key or button repeats itself. */
	FKey Held;
	/** Where the pointer is held down. */
	TOptional<FVector2D> HeldAt;
	double RepeatAt = 0.0;
	double RepeatTime = 0.0;
	FVector Place = FVector::ZeroVector;
	double Furthest = 0.0;
	/** What the engine has at a brightness of 100 %. */
	float NormalGamma = 2.2f;
	TMap<FName, FKey> OldKeys;
};
