#include "UI/StratumKeyBindings.h"

#include "Engine/LocalPlayer.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/PlayerController.h"
#include "GameplayTagContainer.h"
#include "Stratum.h"
#include "UserSettings/EnhancedInputUserSettings.h"

#define LOCTEXT_NAMESPACE "StratumMenu"

namespace StratumKeys
{
	const FName Menu(TEXT("Menu"));
	const FName MenuPad(TEXT("Menu_Pad"));

	static const FPlayerKeyMapping* Find(const UEnhancedInputUserSettings* Settings, FName Mapping)
	{
		const UEnhancedPlayerMappableKeyProfile* Profile = Settings ? Settings->GetActiveKeyProfile() : nullptr;
		const FKeyMappingRow* Row = Profile ? Profile->GetPlayerMappingRows().Find(Mapping) : nullptr;
		return Row && !Row->Mappings.IsEmpty() ? &*Row->Mappings.CreateConstIterator() : nullptr;
	}
}

FStratumKeyBindings::FStratumKeyBindings(const APlayerController& PC)
{
	const UEnhancedInputLocalPlayerSubsystem* Input = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC.GetLocalPlayer());
	Settings = Input ? Input->GetUserSettings() : nullptr;
}

const TArray<FStratumKeyRow>& FStratumKeyBindings::GetRows()
{
	static const TArray<FStratumKeyRow> Rows = {
		{ LOCTEXT("WalkForward", "Walk forward, climb"), TEXT("Walk_Forward"), NAME_None },
		{ LOCTEXT("WalkBack", "Walk back"), TEXT("Walk_Back"), NAME_None },
		{ LOCTEXT("WalkLeft", "Walk left"), TEXT("Walk_Left"), NAME_None },
		{ LOCTEXT("WalkRight", "Walk right"), TEXT("Walk_Right"), NAME_None },
		{ LOCTEXT("JumpKeys", "Jump, let go of a ladder"), TEXT("Jump"), TEXT("Jump_Pad") },
		{ LOCTEXT("SprintKeys", "Sprint, hold or tap"), TEXT("Sprint"), TEXT("Sprint_Pad") },
		{ LOCTEXT("UseKeys", "Use, take"), TEXT("Use"), TEXT("Use_Pad") },
		{ LOCTEXT("UseKeysToo", "Use, second key"), TEXT("Use_Second"), NAME_None },
		{ LOCTEXT("LampKeys", "Lamp, once found"), TEXT("Lamp"), TEXT("Lamp_Pad") },
		{ LOCTEXT("MenuKeys", "This menu"), StratumKeys::Menu, StratumKeys::MenuPad },
	};
	return Rows;
}

bool FStratumKeyBindings::IsGamepad(FName Mapping)
{
	return GetRows().ContainsByPredicate([Mapping](const FStratumKeyRow& Row) { return Row.Gamepad == Mapping; });
}

FText FStratumKeyBindings::GetLabel(FName Mapping)
{
	const FStratumKeyRow* Found = GetRows().FindByPredicate([Mapping](const FStratumKeyRow& Row) { return Row.Keyboard == Mapping || Row.Gamepad == Mapping; });
	return Found ? Found->Label : FText::FromName(Mapping);
}

FText FStratumKeyBindings::GetKeyText(const FKey& Key)
{
	static const TMap<FKey, FText> Short = {
		{ EKeys::Escape, LOCTEXT("BackKeys", "Esc") },
		{ EKeys::LeftMouseButton, LOCTEXT("MouseLeft", "Left click") },
		{ EKeys::RightMouseButton, LOCTEXT("MouseRight", "Right click") },
		{ EKeys::MiddleMouseButton, LOCTEXT("MouseMiddle", "Middle click") },
		{ EKeys::Gamepad_FaceButton_Bottom, LOCTEXT("PadA", "A") },
		{ EKeys::Gamepad_FaceButton_Right, LOCTEXT("PadB", "B") },
		{ EKeys::Gamepad_FaceButton_Left, LOCTEXT("PadX", "X") },
		{ EKeys::Gamepad_FaceButton_Top, LOCTEXT("PadY", "Y") },
		{ EKeys::Gamepad_LeftShoulder, LOCTEXT("PadLB", "LB") },
		{ EKeys::Gamepad_RightShoulder, LOCTEXT("PadRB", "RB") },
		{ EKeys::Gamepad_LeftTrigger, LOCTEXT("PadLT", "LT") },
		{ EKeys::Gamepad_RightTrigger, LOCTEXT("PadRT", "RT") },
		{ EKeys::Gamepad_LeftThumbstick, LOCTEXT("PadLS", "Press left stick") },
		{ EKeys::Gamepad_RightThumbstick, LOCTEXT("PadRS", "Press right stick") },
		{ EKeys::Gamepad_Special_Left, LOCTEXT("PadView", "View") },
		{ EKeys::Gamepad_Special_Right, LOCTEXT("PadMenu", "Menu") },
		{ EKeys::Gamepad_DPad_Up, LOCTEXT("PadUp", "D-pad up") },
		{ EKeys::Gamepad_DPad_Down, LOCTEXT("PadDown", "D-pad down") },
		{ EKeys::Gamepad_DPad_Left, LOCTEXT("PadLeft", "D-pad left") },
		{ EKeys::Gamepad_DPad_Right, LOCTEXT("PadRight", "D-pad right") },
	};
	if (const FText* Name = Short.Find(Key))
	{
		return *Name;
	}
	return Key.IsValid() ? Key.GetDisplayName() : LOCTEXT("NoKey", "None");
}

bool FStratumKeyBindings::CanUse(const FKey& Key, FName Mapping)
{
	if (!Key.IsValid() || Key.IsAnalog() || Key.IsTouch() || Key.IsGesture() || Key.IsVirtual())
	{
		return false;
	}
	if (IsGamepad(Mapping))
	{
		// Sticks walk and look, and motion controllers also count as gamepads.
		const FString Name = Key.ToString();
		if (!Name.StartsWith(TEXT("Gamepad_")) || Name.Contains(TEXT("Stick_")) || Name.Contains(TEXT("Special_Left_")))
		{
			return false;
		}
		return Mapping != StratumKeys::MenuPad || !(Key == EKeys::Gamepad_FaceButton_Bottom || Key == EKeys::Gamepad_DPad_Up || Key == EKeys::Gamepad_DPad_Down
			|| Key == EKeys::Gamepad_DPad_Left || Key == EKeys::Gamepad_DPad_Right || Key == EKeys::Gamepad_LeftShoulder || Key == EKeys::Gamepad_RightShoulder
			|| Key == EKeys::Gamepad_FaceButton_Left);
	}

	// Escape always opens the menu, F11 switches to full screen and the others belong to Windows or the console.
	if (Key.IsGamepadKey() || Key == EKeys::Escape || Key == EKeys::F11 || Key == EKeys::Tilde || Key == EKeys::LeftCommand || Key == EKeys::RightCommand)
	{
		return false;
	}
	// The key for the menu also closes it, so it can't be one that does something in there.
	return Mapping != StratumKeys::Menu || !(Key.IsMouseButton() || Key == EKeys::Enter || Key == EKeys::SpaceBar || Key == EKeys::E || Key == EKeys::Up || Key == EKeys::Down
		|| Key == EKeys::Left || Key == EKeys::Right || Key == EKeys::PageUp || Key == EKeys::PageDown || Key == EKeys::BackSpace);
}

bool FStratumKeyBindings::IsAvailable() const
{
	return GetRows().ContainsByPredicate([this](const FStratumKeyRow& Row) { return StratumKeys::Find(Settings.Get(), Row.Keyboard) != nullptr; });
}

FKey FStratumKeyBindings::GetKey(FName Mapping) const
{
	const FPlayerKeyMapping* Found = StratumKeys::Find(Settings.Get(), Mapping);
	return Found ? Found->GetCurrentKey() : EKeys::Invalid;
}

FKey FStratumKeyBindings::GetMenuKeyOfPad() const
{
	return GetKey(StratumKeys::MenuPad);
}

FKey FStratumKeyBindings::GetDefaultKey(FName Mapping) const
{
	const FPlayerKeyMapping* Found = StratumKeys::Find(Settings.Get(), Mapping);
	return Found ? Found->GetDefaultKey() : EKeys::Invalid;
}

FName FStratumKeyBindings::FindOther(const FKey& Key, FName Mapping) const
{
	for (const FStratumKeyRow& Row : GetRows())
	{
		for (const FName Name : { Row.Keyboard, Row.Gamepad })
		{
			if (!Name.IsNone() && Name != Mapping && GetKey(Name) == Key)
			{
				return Name;
			}
		}
	}
	return NAME_None;
}

void FStratumKeyBindings::SetKey(FName Mapping, const FKey& Key)
{
	if (const FPlayerKeyMapping* Found = StratumKeys::Find(Settings.Get(), Mapping))
	{
		FMapPlayerKeyArgs Args;
		Args.MappingName = Mapping;
		Args.Slot = Found->GetSlot();
		Args.HardwareDeviceId = Found->GetHardwareDeviceId().HardwareDeviceIdentifier;
		Args.NewKey = Key;
		FGameplayTagContainer Failure;
		Settings->MapPlayerKey(Args, Failure);
		UE_CLOG(!Failure.IsEmpty(), LogStratum, Warning, TEXT("Can't set the key for %s: %s"), *Mapping.ToString(), *Failure.ToString());
	}
}

void FStratumKeyBindings::Swap(FName Mapping, FName Other)
{
	const FKey Mine = GetKey(Mapping);
	const FKey Theirs = GetKey(Other);
	SetKey(Mapping, Theirs);
	SetKey(Other, Mine);
}

void FStratumKeyBindings::ResetAll()
{
	if (Settings.IsValid())
	{
		FGameplayTagContainer Failure;
		Settings->ResetKeyProfileIdToDefault(Settings->GetActiveKeyProfileId(), Failure);
	}
}

void FStratumKeyBindings::Save()
{
	if (Settings.IsValid())
	{
		// Small, and the game may end right after this.
		Settings->SaveSettings();
	}
}

#undef LOCTEXT_NAMESPACE
