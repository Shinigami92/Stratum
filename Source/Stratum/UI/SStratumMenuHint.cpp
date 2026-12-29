#include "UI/SStratumMenuHint.h"

#include "Core/StratumUserSettings.h"
#include "Framework/Application/SlateApplication.h"
#include "UI/SStratumMenuShapes.h"
#include "UI/StratumMenuFont.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "StratumMenu"

void SStratumMenuHint::Construct(const FArguments& InArgs)
{
	SetCanTick(false);
	bStays = InArgs._Stays;
	SetVisibility(EVisibility::HitTestInvisible);
	SetRenderOpacity(0.f);
	const auto Tint = [this](FLinearColor FStratumMenuColors::* Which) { return TAttribute<FSlateColor>::CreateLambda([this, Which] { return FSlateColor(Colors.*Which); }); };
	const TSharedRef<SOverlay> Dark = SNew(SOverlay);
	// Dark enough to be read in front of a lit floor. Several on top of each other, so there is no edge above and below.
	constexpr int32 Layers = 6;
	for (int32 Layer = 0; Layer < Layers; ++Layer)
	{
		Dark->AddSlot().Padding(0.f, 3.f * Layer)
		[
			SNew(SStratumGlow).Stops_Lambda([this](const FGeometry& Mine, TArray<FSlateGradientStop>& Stops)
			{
				constexpr int32 Steps = 8;
				for (int32 Step = 0; Step <= Steps; ++Step)
				{
					const float Part = static_cast<float>(Step) / Steps;
					Stops.Emplace(FVector2f(Mine.GetLocalSize().X * Part, 0.f), Colors.GetPanel(0.18f * (1.f - FMath::SmoothStep(0.3f, 1.f, Part))));
				}
			})
		];
	}
	ChildSlot.HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(TAttribute<FMargin>::CreateLambda([this] { return FMargin(0.f, 0.f, 0.f, 64.f * Scale); }))
	[
		SNew(SScaleBox).Stretch(EStretch::UserSpecified).UserSpecifiedScale_Lambda([this] { return Scale; })
		[
			SNew(SOverlay)
			+ SOverlay::Slot()
			[
				Dark
			]
			+ SOverlay::Slot().Padding(94.f, 22.f, 120.f, 22.f)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
				[
					SNew(SStratumFrame).Padding(FMargin(8.f, 1.f)).Color_Lambda([this] { return Colors.QuietText; })
					[
						SNew(STextBlock).Font(StratumMenuFont::Get(StratumMenuFont::Normal)).ColorAndOpacity(Tint(&FStratumMenuColors::BrightText)).Text(InArgs._Key)
					]
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(12.f, 0.f, 0.f, 0.f)
				[
					SNew(STextBlock).Font(StratumMenuFont::Get(StratumMenuFont::Normal)).ColorAndOpacity(Tint(&FStratumMenuColors::HelpText)).Text(InArgs._Text.IsSet() ? InArgs._Text : TAttribute<FText>(LOCTEXT("MenuHint", "opens the menu")))
				]
			]
		]
	];
}

void SStratumMenuHint::Refresh(float DeltaTime)
{
	constexpr float FadeIn = 0.8f;
	constexpr float FadeOut = 1.5f;
	// The first frames after a start can take long
	Shown += FMath::Min(DeltaTime, 0.1f);
	SetRenderOpacity(FMath::Clamp(bStays ? Shown / FadeIn : FMath::Min(Shown / FadeIn, (ShowTime - Shown) / FadeOut), 0.f, 1.f));
	Scale = FMath::Max(GetTickSpaceGeometry().GetLocalSize().Y / 1080.f, 0.1f) * (UStratumUserSettings::Get()->bLargeText ? 1.25f : 1.f);
	Colors.Update(FSlateApplication::Get().FindWidgetWindow(AsShared()).Get());
}

#undef LOCTEXT_NAMESPACE
