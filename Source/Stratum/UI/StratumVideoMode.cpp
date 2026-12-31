#include "UI/StratumVideoMode.h"

#include "Core/StratumUserSettings.h"
#include "Kismet/KismetSystemLibrary.h"
#include "UnrealEngine.h"

FStratumVideoMode::FStratumVideoMode()
{
	Kept.Size = FIntPoint(GSystemResolution.ResX, GSystemResolution.ResY);
	Kept.Mode = GSystemResolution.WindowMode;

	UKismetSystemLibrary::GetSupportedFullscreenResolutions(Sizes);
	if (Sizes.IsEmpty())
	{
		UKismetSystemLibrary::GetConvenientWindowedResolutions(Sizes);
	}
	Sizes.AddUnique(Kept.Size);
	Sizes.Sort([](const FIntPoint& A, const FIntPoint& B) { return A.X != B.X ? A.X < B.X : A.Y < B.Y; });
	// The same size can be listed once per refresh rate.
	for (int32 Index = Sizes.Num() - 1; Index > 0; --Index)
	{
		if (Sizes[Index] == Sizes[Index - 1])
		{
			Sizes.RemoveAt(Index);
		}
	}
	Choose(Kept);
}

bool FStratumVideoMode::CanChange()
{
	return !GIsEditor;
}

bool FStratumVideoMode::IsChanged() const
{
	return Mode != Kept.Mode || (HasSize() && Sizes[Size] != Kept.Size);
}

void FStratumVideoMode::Choose(const FShown& Wanted)
{
	Size = FMath::Max(Sizes.IndexOfByKey(Wanted.Size), 0);
	Mode = Wanted.Mode;
}

void FStratumVideoMode::Show(const FShown& Wanted)
{
	UStratumUserSettings* Settings = UStratumUserSettings::Get();
	Settings->SetScreenResolution(Wanted.Size);
	Settings->SetFullscreenMode(Wanted.Mode);
	Settings->ApplyResolutionSettings(false);
}

void FStratumVideoMode::Use()
{
	UStratumUserSettings* Settings = UStratumUserSettings::Get();
	Saved.Size = Settings->GetScreenResolution();
	Saved.Mode = Settings->GetFullscreenMode();
	Settings->BeginVideoTrial();

	FShown Wanted;
	Wanted.Size = HasSize() ? Sizes[Size] : Settings->GetDesktopResolution();
	Wanted.Mode = Mode;
	Show(Wanted);
}

void FStratumVideoMode::Keep()
{
	UStratumUserSettings* Settings = UStratumUserSettings::Get();
	Kept.Size = Settings->GetScreenResolution();
	Kept.Mode = Settings->GetFullscreenMode();
	Settings->ConfirmVideoMode();
	Settings->EndVideoTrial();
	Sizes.AddUnique(Kept.Size);
	Choose(Kept);
}

void FStratumVideoMode::GoBack()
{
	Show(Kept);
	Choose(Kept);
	// The file keeps what it had, also if the game was started with another size.
	UStratumUserSettings* Settings = UStratumUserSettings::Get();
	Settings->SetScreenResolution(Saved.Size);
	Settings->SetFullscreenMode(Saved.Mode);
	Settings->EndVideoTrial();
}
