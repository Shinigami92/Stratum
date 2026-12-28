#include "UI/StratumMenuFont.h"

#include "Fonts/CompositeFont.h"
#include "HAL/FileManager.h"
#include "Misc/Paths.h"
#include "Stratum.h"
#include "Styling/CoreStyle.h"

namespace StratumMenuFont
{
	static const FName Face = TEXT("Medium");

	/** Letters that the typeface does not have still come from the engine. */
	static TSharedRef<const FCompositeFont> Load()
	{
		const TSharedRef<FStandaloneCompositeFont> Font = MakeShared<FStandaloneCompositeFont>();
		static_cast<FCompositeFont&>(*Font) = *FCoreStyle::GetDefaultFont();

		const FString File = FPaths::ProjectContentDir() / TEXT("Stratum/Fonts/BarlowSemiCondensed-Medium.ttf");
		if (!IFileManager::Get().FileExists(*File))
		{
			UE_LOG(LogStratum, Warning, TEXT("The typeface of the menu is missing: %s"), *File);
			return Font;
		}
		FTypeface Typeface;
		Typeface.AppendFont(Face, File, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
		Font->DefaultTypeface = MoveTemp(Typeface);
		return Font;
	}

	FSlateFontInfo Get(float Size, int32 Spacing)
	{
		// Never given back. At the end of the game it would go after everything it needs for that.
		static const TSharedRef<const FCompositeFont>& Font = *new TSharedRef<const FCompositeFont>(Load());
		FSlateFontInfo Info(Font, Size, Face);
		Info.LetterSpacing = Spacing;
		return Info;
	}
}
