#include "UI/SStratumUseHint.h"

#include "Core/StratumUserSettings.h"
#include "Framework/Application/SlateApplication.h"
#include "UI/SStratumMenuShapes.h"
#include "UI/StratumMenuFont.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

void SStratumUseHint::Construct(const FArguments& InArgs)
{
	SetCanTick(false);
	SetVisibility(EVisibility::HitTestInvisible);
	SetRenderOpacity(0.f);
	const auto Tint = [this](FLinearColor FStratumMenuColors::* Which) { return TAttribute<FSlateColor>::CreateLambda([this, Which] { return FSlateColor(Colors.*Which); }); };
	const TSharedRef<SOverlay> Dark = SNew(SOverlay);
	// Dark enough to be read in front of a lit wall, and without an edge on any side
	constexpr int32 Layers = 5;
	for (int32 Layer = 0; Layer < Layers; ++Layer)
	{
		Dark->AddSlot().Padding(0.f, 3.f * Layer)
		[
			SNew(SStratumGlow).Stops_Lambda([this](const FGeometry& Mine, TArray<FSlateGradientStop>& Stops)
			{
				constexpr int32 Steps = 12;
				for (int32 Step = 0; Step <= Steps; ++Step)
				{
					const float Part = static_cast<float>(Step) / Steps;
					Stops.Emplace(FVector2f(Mine.GetLocalSize().X * Part, 0.f), Colors.GetPanel(0.17f * (1.f - FMath::SmoothStep(0.25f, 1.f, FMath::Abs(2.f * Part - 1.f)))));
				}
			})
		];
	}
	// Below the middle, where it does not cover what it is about
	constexpr float Height = 0.63f;
	ChildSlot.HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(TAttribute<FMargin>::CreateLambda([this] { return FMargin(0.f, GetTickSpaceGeometry().GetLocalSize().Y * Height, 0.f, 0.f); }))
	[
		SNew(SScaleBox).Stretch(EStretch::UserSpecified).UserSpecifiedScale_Lambda([this] { return Scale; })
		[
			SNew(SOverlay)
			+ SOverlay::Slot()
			[
				Dark
			]
			+ SOverlay::Slot().Padding(70.f, 16.f)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
				[
					SNew(SStratumFrame).Padding(FMargin(8.f, 1.f)).Color_Lambda([this] { return Colors.QuietText; })
					[
						SNew(STextBlock).Font(StratumMenuFont::Get(StratumMenuFont::Normal)).ColorAndOpacity(Tint(&FStratumMenuColors::BrightText)).Text_Lambda([this] { return ShownKey; })
					]
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(12.f, 0.f, 0.f, 0.f)
				[
					SNew(STextBlock).Font(StratumMenuFont::Get(StratumMenuFont::Normal)).ColorAndOpacity(Tint(&FStratumMenuColors::HelpText)).Text_Lambda([this] { return ShownText; })
				]
			]
		]
	];
}

void SStratumUseHint::Say(const FText& Key, const FText& Text)
{
	NextKey = Key;
	NextText = Text;
}

void SStratumUseHint::Refresh(float DeltaTime, bool bWanted)
{
	constexpr float FadeIn = 0.18f;
	constexpr float FadeOut = 0.22f;
	const bool bSame = ShownKey.EqualTo(NextKey) && ShownText.EqualTo(NextText);
	if (Opacity <= 0.f && !bSame)
	{
		ShownKey = NextKey;
		ShownText = NextText;
	}
	const bool bUp = bWanted && (bSame || Opacity <= 0.f);
	Opacity = FMath::FInterpConstantTo(Opacity, bUp ? 1.f : 0.f, FMath::Min(DeltaTime, 0.1f), 1.f / (bUp ? FadeIn : FadeOut));
	SetRenderOpacity(FMath::SmoothStep(0.f, 1.f, Opacity));
	if (Opacity > 0.f)
	{
		Scale = FMath::Max(GetTickSpaceGeometry().GetLocalSize().Y / 1080.f, 0.1f) * (UStratumUserSettings::Get()->bLargeText ? 1.25f : 1.f);
		Colors.Update(FSlateApplication::Get().FindWidgetWindow(AsShared()).Get());
	}
}
