#include "UI/SStratumMenu.h"

#include "Core/StratumUserSettings.h"
#include "Framework/Application/SlateApplication.h"
#include "InputCoreTypes.h"
#include "Misc/App.h"
#include "Rendering/DrawElements.h"
#include "UI/SStratumMenuShapes.h"
#include "UI/SStratumSlider.h"
#include "UI/SStratumSwitch.h"
#include "UI/StratumKeyBindings.h"
#include "UI/StratumMenuFont.h"
#include "UI/StratumMenuModel.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SNullWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "StratumMenu"

/**
 * How it looks: one idea, and everything else plain. The light of a small lamp lies on the line that is selected.
 * So orange only means "here you are", nothing but the open list and a question has a box, and there are three sizes of text.
 */
namespace StratumMenuStyle
{
	/** The menu on a screen is narrower and higher than a panel, so the game stays visible beside it. */
	constexpr float ScreenWidth = 940.f;
	constexpr float ScreenHeight = 1040.f;
	/** Large text is larger by this much, and so is everything around it. */
	constexpr float LargeText = 1.25f;
	/** All text starts this far from the left side and ends this far from the right one. */
	constexpr float Edge = 36.f;
	/** Around everything on a panel, which ends where the screen just gets dark. */
	constexpr float PanelMargin = 26.f;

	constexpr float TabHeight = 68.f;
	/** Between two tabs. */
	constexpr float TabGap = 25.f;
	constexpr float RowHeight = 52.f;
	/** The first page has only a few lines, large and calm. */
	constexpr float StartRowHeight = 66.f;
	constexpr float HeadingHeight = 58.f;
	constexpr float FirstHeadingHeight = 52.f;
	/** A heading without a text. */
	constexpr float GapHeight = 12.f;
	constexpr float FactHeight = 42.f;
	constexpr float HelpHeight = 118.f;
	constexpr float WideHelpHeight = 100.f;
	constexpr float HintHeight = 48.f;
	/** The orange end of the selected line. */
	constexpr float StripWidth = 4.f;
	/** Letter spacing of headings, which are in capitals. */
	constexpr int32 HeadingSpacing = 120;

	/** So many hints fit below the page. */
	constexpr int32 HintSlots = 4;
	constexpr float CardWidth = 900.f;
	constexpr float QuestionWidth = 800.f;
	/** So many values of a list can be seen at once. */
	constexpr int32 ListRows = 9;
	constexpr float ListRowHeight = 44.f;
	constexpr float ListArrowHeight = 26.f;
	/** What can be hit of an arrow beside a slider, for a hand that is not steady. It is as high as the line. */
	constexpr float SliderArrowWidth = 40.f;
	/** From the frame of the list to its text. */
	constexpr float ListEdge = 18.f;

	/** An arrow that is held makes its second step after this time, and then one after the other. */
	constexpr double FirstNudge = 0.45;
	constexpr double NextNudge = 0.1;
	/** Lines and values per second with a stick that is pushed all the way. */
	constexpr float RollLines = 12.f;
	constexpr float RollValues = 12.f;
	/** The lines of another page, in seconds. */
	constexpr float PageFadeTime = 0.1f;
	/** What is left of the page behind a question. */
	constexpr float BehindQuestion = 0.12f;
}

void SStratumMenu::Construct(const FArguments& InArgs, const TSharedRef<FStratumMenuModel>& InModel)
{
	using namespace StratumMenuStyle;
	Model = InModel;
	bHands = Model->GetFacts().bHands;
	Colors.SetSolid(bHands);
	const TWeakPtr<SStratumMenu> Weak = StaticCastSharedRef<SStratumMenu>(AsShared());
	Model->OnPage = [Weak]
	{
		if (const TSharedPtr<SStratumMenu> Menu = Weak.Pin())
		{
			Menu->Rebuild();
		}
	};
	Model->OnList = [Weak]
	{
		if (const TSharedPtr<SStratumMenu> Menu = Weak.Pin())
		{
			Menu->RebuildList();
		}
	};
	Model->OnQuestion = [Weak]
	{
		if (const TSharedPtr<SStratumMenu> Menu = Weak.Pin())
		{
			Menu->RebuildQuestion();
		}
	};

	ChildSlot
	[
		SNew(SBox)
		.WidthOverride_Lambda([this] { return FOptionalSize(GetSize().X); })
		.HeightOverride_Lambda([this] { return FOptionalSize(GetSize().Y); })
		[
			SNew(SOverlay)
			+ SOverlay::Slot()
			[
				// On the screen the surface makes the whole side dark instead.
				SNew(SImage).Image(&White).ColorAndOpacity(Tint(&FStratumMenuColors::SolidPanel)).Visibility(bHands && !IsCard() ? EVisibility::HitTestInvisible : EVisibility::Collapsed)
			]
			+ SOverlay::Slot().Padding(bHands && !IsCard() ? FMargin(PanelMargin, PanelMargin * 0.5f) : FMargin(0.f))
			[
				SAssignNew(PageBox, SBox)
			]
			+ SOverlay::Slot()
			[
				SAssignNew(ListBox, SBox).Visibility(EVisibility::Collapsed)
			]
			+ SOverlay::Slot()
			[
				SAssignNew(QuestionBox, SBox)
			]
		]
	];
	Rebuild();
	RebuildQuestion();
	OpenedAt = Model->GetTime();
	SetRenderOpacity(0.f);
}

FVector2f SStratumMenu::GetSize() const
{
	using namespace StratumMenuStyle;
	const UStratumUserSettings* Settings = UStratumUserSettings::Get();
	if (bHands)
	{
		return FVector2f(Width, Height) / (Settings->bLargeTextInVR ? LargeText : 1.f);
	}
	const float Larger = Settings->bLargeText ? LargeText : 1.f;
	// The lines are as wide as before, so with large text the menu gets wider on the screen.
	return IsCard() ? FVector2f(Width, ScreenHeight) / Larger : FVector2f(ScreenWidth, ScreenHeight / Larger);
}

float SStratumMenu::GetValueWidth() const
{
	return bHands && !UStratumUserSettings::Get()->bLargeTextInVR ? 540.f : 448.f;
}

bool SStratumMenu::IsCard() const
{
	return Model->GetTabs().IsEmpty();
}

// --- Look --------------------------------------------------------------------

void SStratumMenu::Refresh()
{
	using namespace StratumMenuStyle;
	Colors.Update(FSlateApplication::Get().FindWidgetWindow(AsShared()).Get());
	Hints = Model->GetHints();
	PageKeys = Model->GetPageKeys();
	KeepValueInView();
	KeepLineInView();
	if (IsDragging() && Nudging != 0 && Model->GetTime() >= NudgeAt)
	{
		NudgeAt = Model->GetTime() + NextNudge;
		Model->Nudge(Dragged, Nudging, true);
	}

	// Nothing moves, it only fades. What is selected is there at once.
	const auto GetPart = [this](double Since, float Time) { return FMath::Clamp(static_cast<float>(Model->GetTime() - Since) / Time, 0.f, 1.f); };
	SetRenderOpacity(GetPart(OpenedAt, FadeTime));
	PageBox->SetRenderOpacity(Model->GetQuestion() ? BehindQuestion : 1.f);
	if (LinesView.IsValid())
	{
		LinesView->SetRenderOpacity(GetPart(PageAt, PageFadeTime));
	}
}

TAttribute<FSlateColor> SStratumMenu::Tint(FLinearColor FStratumMenuColors::* Which) const
{
	return TAttribute<FSlateColor>::CreateLambda([this, Which] { return FSlateColor(Colors.*Which); });
}

FSlateFontInfo SStratumMenu::Font(float Size, int32 Spacing) const
{
	return StratumMenuFont::Get(Size, Spacing);
}

float SStratumMenu::GetLineWidth() const
{
	return FMath::Max(bHands ? 2.f : 1.f, 1.f / FMath::Clamp(GetTickSpaceGeometry().GetAccumulatedLayoutTransform().GetScale(), 0.1f, 1.f));
}

FLinearColor SStratumMenu::GetLineColor(int32 Index) const
{
	const bool bMarked = Model->IsMarked(Index);
	if (Model->IsConfirming(Index))
	{
		return Colors.Accent;
	}
	if (Model->IsLocked() || Model->GetEntries()[Index].IsDimmed())
	{
		// The reason below is about this line, so it has to be readable.
		return bMarked ? Colors.QuietText : Colors.DimText;
	}
	return bMarked ? Colors.BrightText : Colors.Text;
}

FLinearColor SStratumMenu::GetArrowColor(int32 Index) const
{
	const FStratumMenuEntry& Entry = Model->GetEntries()[Index];
	return Model->IsMarked(Index) && !Entry.IsStuck() ? Colors.Accent : Entry.IsDimmed() ? Colors.DimText : Colors.QuietText;
}

FLinearColor SStratumMenu::GetSliderArrowColor(int32 Index, int32 Direction) const
{
	const FStratumMenuEntry& Entry = Model->GetEntries()[Index];
	if (Model->IsLocked() || Entry.IsStuck() || Entry.IsAtEnd(Direction))
	{
		return Colors.DimText;
	}
	return Model->IsMarked(Index) && HoveredArrow == FIntPoint(Index, Direction) ? Colors.BrightText : GetArrowColor(Index);
}

TSharedRef<SWidget> SStratumMenu::MakeGlow(TFunction<float()> Strength) const
{
	return SNew(SOverlay).Visibility(EVisibility::HitTestInvisible)
		+ SOverlay::Slot()
		[
			SNew(SStratumGlow).Stops_Lambda([this, Strength](const FGeometry& Area, TArray<FSlateGradientStop>& Stops)
			{
				const float Now = Strength();
				if (Now > 0.f)
				{
					const float Right = Area.GetLocalSize().X;
					// Falls to one half in the first third, and to nothing at the right end.
					constexpr int32 Steps = 12;
					for (int32 Step = 0; Step <= Steps; ++Step)
					{
						const float Part = static_cast<float>(Step) / Steps;
						const float Light = Part < 1.f / 3.f ? 0.3f - 0.45f * Part : 0.225f * (1.f - Part);
						Stops.Emplace(FVector2f(Right * Part, 0.f), Colors.GetGlow(Light * Now));
					}
				}
			})
		]
		+ SOverlay::Slot().HAlign(HAlign_Left)
		[
			SNew(SBox).WidthOverride(StratumMenuStyle::StripWidth)
			[
				SNew(SImage).Image(&White).ColorAndOpacity_Lambda([this, Strength] { return FSlateColor(Strength() > 0.f ? Colors.Accent : FLinearColor::Transparent); })
			]
		];
}

TSharedRef<SWidget> SStratumMenu::MakeKey(TFunction<FText()> Text) const
{
	return SNew(SStratumFrame).Thickness(bHands ? 2.f : 1.f).Padding(FMargin(8.f, 1.f)).Color_Lambda([this] { return Colors.DimText; })
		.Visibility_Lambda([Text] { return Text().IsEmpty() ? EVisibility::Collapsed : EVisibility::HitTestInvisible; })
		[
			SNew(STextBlock).Font(Font(StratumMenuFont::Small)).ColorAndOpacity(Tint(&FStratumMenuColors::HelpText)).Text_Lambda([Text] { return Text(); })
		];
}

TSharedRef<SWidget> SStratumMenu::MakeRule() const
{
	return SNew(SBox).Padding(FMargin(StratumMenuStyle::Edge, 0.f)).HeightOverride_Lambda([this] { return FOptionalSize(GetLineWidth()); })
		[
			SNew(SImage).Image(&White).ColorAndOpacity(Tint(&FStratumMenuColors::Rule))
		];
}

// --- Page --------------------------------------------------------------------

TSharedRef<SWidget> SStratumMenu::MakeLines()
{
	const TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
	const TArray<FStratumMenuEntry>& Entries = Model->GetEntries();
	for (int32 Index = 0; Index < Entries.Num(); ++Index)
	{
		if (IsStart() && Entries[Index].Kind == EStratumMenuKind::Fact)
		{
			// They stand at the bottom.
			continue;
		}
		if (Entries[Index].Kind == EStratumMenuKind::Keys && (Index == 0 || Entries[Index - 1].Kind != EStratumMenuKind::Keys))
		{
			Box->AddSlot().AutoHeight()[MakeKeysHead()];
		}
		Box->AddSlot().AutoHeight()[MakeRow(Index)];
	}
	return Box;
}

TSharedRef<SWidget> SStratumMenu::MakeStartFacts() const
{
	const TSharedRef<SHorizontalBox> Box = SNew(SHorizontalBox).Visibility(EVisibility::HitTestInvisible);
	for (const FStratumMenuEntry& Entry : Model->GetEntries())
	{
		if (Entry.Kind == EStratumMenuKind::Fact)
		{
			Box->AddSlot().AutoWidth()
			[
				SNew(STextBlock).Text(Entry.Label).Font(Font(StratumMenuFont::Small)).ColorAndOpacity(Tint(&FStratumMenuColors::QuietText))
			];
			Box->AddSlot().AutoWidth().Padding(9.f, 0.f, 28.f, 0.f)
			[
				SNew(STextBlock).Text(Entry.Fact).Font(Font(StratumMenuFont::Small)).ColorAndOpacity(Tint(&FStratumMenuColors::Text))
			];
		}
	}
	return Box;
}

TSharedRef<SWidget> SStratumMenu::MakeLinesView()
{
	using namespace StratumMenuStyle;
	const auto Part = [this](TFunction<float()> Share, bool bSeen)
	{
		return SNew(SBox).WidthOverride(4.f)
			.HeightOverride_Lambda([this, Share = MoveTemp(Share)]
			{
				const float View = LinesView.IsValid() ? LinesView->GetTickSpaceGeometry().GetLocalSize().Y : 0.f;
				return FOptionalSize(View * Share() / FMath::Max(View + GetScrollEnd(), 1.f));
			})
			[
				SNew(SImage).Image(&White).ColorAndOpacity(Tint(bSeen ? &FStratumMenuColors::QuietText : &FStratumMenuColors::Rule))
			];
	};
	const TArray<FStratumMenuEntry>& Entries = Model->GetEntries();
	const bool bHeading = !Entries.IsEmpty() && Entries[0].Kind == EStratumMenuKind::Heading;
	SAssignNew(LinesView, SOverlay).Clipping(EWidgetClipping::ClipToBounds)
		+ SOverlay::Slot().VAlign(VAlign_Bottom).Padding(Edge, 0.f, Edge, 16.f)
		[
			IsStart() ? MakeStartFacts() : SNullWidget::NullWidget
		]
		+ SOverlay::Slot().VAlign(VAlign_Top)
		[
			// Moved up by the padding, so everything else finds the lines where they are drawn.
			SNew(SBox).Padding_Lambda([this] { return FMargin(0.f, -Scroll, 0.f, 0.f); })
			[
				SAssignNew(Lines, SBox).Padding(FMargin(0.f, IsStart() ? 26.f : bHeading ? 0.f : 14.f, 0.f, 0.f))[MakeLines()]
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0.f, 0.f, 12.f, 0.f)
		[
			SNew(SVerticalBox).Visibility_Lambda([this] { return GetScrollEnd() > 0.f ? EVisibility::HitTestInvisible : EVisibility::Hidden; })
			+ SVerticalBox::Slot().AutoHeight()[Part([this] { return Scroll; }, false)]
			+ SVerticalBox::Slot().AutoHeight()[Part([this] { return LinesView.IsValid() ? LinesView->GetTickSpaceGeometry().GetLocalSize().Y : 0.f; }, true)]
			+ SVerticalBox::Slot().AutoHeight()[Part([this] { return GetScrollEnd() - Scroll; }, false)]
		];
	return LinesView.ToSharedRef();
}

float SStratumMenu::GetScrollEnd() const
{
	const float View = LinesView.IsValid() ? LinesView->GetTickSpaceGeometry().GetLocalSize().Y : 0.f;
	const float More = View > 1.f && Lines.IsValid() ? Lines->GetDesiredSize().Y - View : 0.f;
	// Not for a line that is a little thicker on a small window
	return More > 4.f ? More : 0.f;
}

void SStratumMenu::ScrollLines(float By)
{
	Scroll = FMath::Clamp(Scroll + By, 0.f, GetScrollEnd());
}

void SStratumMenu::KeepLineInView()
{
	using namespace StratumMenuStyle;
	const float View = LinesView.IsValid() ? LinesView->GetTickSpaceGeometry().GetLocalSize().Y : 0.f;
	if (View <= 1.f)
	{
		// Not drawn yet
		return;
	}
	// Large text can be turned off while the page is open.
	ScrollLines(0.f);
	const int32 Now = Model->GetSelectedEntry() ? Model->GetSelected() : INDEX_NONE;
	if (Now == LineSeen)
	{
		return;
	}
	if (Now == INDEX_NONE && !Rows.IsEmpty() && LineSeen == Rows.Last().Entry)
	{
		// Down from the last line. On a page with only one this is the way to read the rest.
		ScrollLines(GetScrollEnd());
	}
	LineSeen = Now;
	const int32 Index = Rows.IndexOfByPredicate([Now](const FRow& Row) { return Row.Entry == Now; });
	if (Index == INDEX_NONE)
	{
		return;
	}
	if (Index == 0 || Index == Rows.Num() - 1)
	{
		// With what stands above the first line and below the last one
		ScrollLines(Index == 0 ? -GetScrollEnd() : GetScrollEnd());
		return;
	}
	// One more line in both directions, to see that there is one
	const FGeometry& Line = Rows[Index].Line->GetTickSpaceGeometry();
	const float Top = FVector2f(LinesView->GetTickSpaceGeometry().AbsoluteToLocal(Line.LocalToAbsolute(FVector2f::ZeroVector))).Y;
	ScrollLines(FMath::Min(Top - RowHeight, 0.f) + FMath::Max(Top + 2.f * RowHeight - View, 0.f));
}

TSharedRef<SWidget> SStratumMenu::MakeHints()
{
	using namespace StratumMenuStyle;
	const TSharedRef<SHorizontalBox> Bar = SNew(SHorizontalBox);
	for (int32 Index = 0; Index < HintSlots; ++Index)
	{
		Bar->AddSlot().AutoWidth().VAlign(VAlign_Center)[MakeKey([this, Index] { return Hints.IsValidIndex(Index) ? Hints[Index].Button : FText::GetEmpty(); })];
		Bar->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(9.f, 0.f, 28.f, 0.f)
		[
			SNew(STextBlock).Font(Font(StratumMenuFont::Small)).ColorAndOpacity(Tint(&FStratumMenuColors::QuietText))
			.Visibility_Lambda([this, Index] { return Hints.IsValidIndex(Index) ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
			.Text_Lambda([this, Index] { return Hints.IsValidIndex(Index) ? Hints[Index].What : FText::GetEmpty(); })
		];
	}
	// Gets smaller where large text or a long language has no room for all of them.
	return SNew(SBox).HeightOverride(HintHeight).Padding(FMargin(Edge, 0.f)).VAlign(VAlign_Center)
	[
		SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly).HAlign(HAlign_Left)[Bar]
	];
}

void SStratumMenu::Rebuild()
{
	using namespace StratumMenuStyle;
	Rows.Reset();
	Tabs.Reset();
	Hovered = FIntPoint(INDEX_NONE, 0);
	HoveredArrow = FIntPoint(INDEX_NONE, 0);
	Dragged = INDEX_NONE;
	LinesView.Reset();
	Lines.Reset();
	Scroll = 0.f;
	LineSeen = INDEX_NONE;
	PageAt = Model->GetTime();

	if (IsCard())
	{
		// The card at the end is only as large as its text.
		PageBox->SetHAlign(HAlign_Center);
		PageBox->SetVAlign(VAlign_Center);
		PageBox->SetContent(
			SNew(SBox).WidthOverride(CardWidth)
			[
				SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Tint(&FStratumMenuColors::Panel)).Padding(FMargin(0.f, 34.f, 0.f, 26.f))
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().Padding(Edge, 0.f, Edge, 12.f)
					[
						SNew(STextBlock).Text(FStratumMenuModel::GetPageName(Model->GetPage())).Font(Font(StratumMenuFont::Title)).ColorAndOpacity(Tint(&FStratumMenuColors::BrightText))
					]
					+ SVerticalBox::Slot().AutoHeight()
					[
						MakeLines()
					]
				]
			]);
		return;
	}

	const TSharedPtr<FStratumMenuModel> Shared = Model;
	PageBox->SetHAlign(HAlign_Fill);
	PageBox->SetVAlign(VAlign_Fill);
	PageBox->SetContent(
		SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[MakeTabs()]
		+ SVerticalBox::Slot().AutoHeight()[MakeRule()]
		+ SVerticalBox::Slot().FillHeight(1.f)[MakeLinesView()]
		+ SVerticalBox::Slot().AutoHeight()[MakeRule()]
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(SBox).HeightOverride_Lambda([this] { return FOptionalSize(GetSize().X > 1100.f ? WideHelpHeight : HelpHeight); }).Padding(FMargin(Edge, 16.f, Edge, 0.f))
			[
				SNew(STextBlock).Font(Font(StratumMenuFont::Normal)).ColorAndOpacity(Tint(&FStratumMenuColors::HelpText)).AutoWrapText(true)
				.Text_Lambda([Shared] { return Shared->GetHelp(); })
			]
		]
		+ SVerticalBox::Slot().AutoHeight()[MakeHints()]);
}

TSharedRef<SWidget> SStratumMenu::MakeTabs()
{
	using namespace StratumMenuStyle;
	const TSharedPtr<FStratumMenuModel> Shared = Model;
	const TSharedRef<SHorizontalBox> Bar = SNew(SHorizontalBox);
	for (const EStratumMenuPage Page : Model->GetTabs())
	{
		FTab& Tab = Tabs.AddDefaulted_GetRef();
		Tab.Page = Page;
		const bool bOpen = Page == Model->GetTab();
		const auto IsHere = [Shared, bOpen] { return bOpen && Shared->IsOnTabs(); };
		SAssignNew(Tab.Box, SBox).HeightOverride(TabHeight)
		[
			SNew(SOverlay)
			+ SOverlay::Slot()
			[
				SNew(SImage).Image(&White).ColorAndOpacity_Lambda([this, IsHere] { return FSlateColor(IsHere() ? Colors.GetGlow(0.15f) : FLinearColor::Transparent); })
			]
			+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(TabGap * 0.5f, 0.f)
			[
				SNew(STextBlock).Text(FStratumMenuModel::GetPageName(Page)).Font(Font(StratumMenuFont::Normal)).ColorAndOpacity(Tint(bOpen ? &FStratumMenuColors::BrightText : &FStratumMenuColors::QuietText))
			]
			+ SOverlay::Slot().VAlign(VAlign_Bottom).Padding(TabGap * 0.5f, 0.f)
			[
				SNew(SBox).HeightOverride(3.f).Visibility(bOpen ? EVisibility::HitTestInvisible : EVisibility::Hidden)
				[
					SNew(SImage).Image(&White).ColorAndOpacity_Lambda([this, IsHere] { return FSlateColor(IsHere() ? Colors.Accent : Colors.BrightText); })
				]
			]
		];
		Bar->AddSlot().AutoWidth()[Tab.Box.ToSharedRef()];
	}

	const TSharedRef<SHorizontalBox> All = SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(1.f)
		[
			// Gets smaller where a long language has no room for all of them.
			SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly).HAlign(HAlign_Left).VAlign(VAlign_Bottom)[Bar]
		];
	for (int32 Index = 0; Index < 2; ++Index)
	{
		All->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(8.f, 0.f, 0.f, 0.f)[MakeKey([this, Index] { return PageKeys.IsValidIndex(Index) ? PageKeys[Index] : FText::GetEmpty(); })];
	}
	return SNew(SBox).HeightOverride(TabHeight).Padding(FMargin(Edge - TabGap * 0.5f, 0.f, Edge, 0.f))[All];
}

TSharedRef<SWidget> SStratumMenu::MakeFact(const FStratumMenuEntry& Entry) const
{
	using namespace StratumMenuStyle;
	return SNew(SBox).HeightOverride(FactHeight).VAlign(VAlign_Center).Padding(FMargin(Edge, 0.f))
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(1.f)
		[
			SNew(STextBlock).Text(Entry.Label).Font(Font(StratumMenuFont::Normal)).ColorAndOpacity(Tint(&FStratumMenuColors::QuietText))
		]
		+ SHorizontalBox::Slot().AutoWidth()
		[
			SNew(STextBlock).Text(Entry.Fact).Font(Font(StratumMenuFont::Normal)).ColorAndOpacity(Tint(&FStratumMenuColors::Text))
		]
	];
}

TSharedRef<SWidget> SStratumMenu::MakeRow(int32 Index)
{
	using namespace StratumMenuStyle;
	const FStratumMenuEntry& Entry = Model->GetEntries()[Index];
	switch (Entry.Kind)
	{
	case EStratumMenuKind::Fact:
		return MakeFact(Entry);
	case EStratumMenuKind::Note:
		return SNew(SBox).Padding(FMargin(Edge, 8.f, Edge, 8.f))
		[
			SNew(STextBlock).Text(Entry.Label).Font(Font(StratumMenuFont::Normal)).ColorAndOpacity(Tint(&FStratumMenuColors::Text)).AutoWrapText(true)
		];
	case EStratumMenuKind::Heading:
		return SNew(SBox).HeightOverride(Entry.Label.IsEmpty() ? GapHeight : Index == 0 ? FirstHeadingHeight : HeadingHeight).VAlign(VAlign_Bottom).Padding(FMargin(Edge, 0.f, Edge, 9.f))
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f)
			[
				SNew(STextBlock).Text(Entry.Label.ToUpper()).Font(Font(StratumMenuFont::Small, HeadingSpacing)).ColorAndOpacity(Tint(&FStratumMenuColors::QuietText))
			]
			+ SHorizontalBox::Slot().AutoWidth()
			[
				SNew(STextBlock).Text(Entry.Fact).Font(Font(StratumMenuFont::Small)).ColorAndOpacity(Tint(&FStratumMenuColors::QuietText))
			]
		];
	default:
		break;
	}

	FRow Row;
	Row.Entry = Index;
	TSharedRef<SWidget> Value = SNullWidget::NullWidget;
	if (Entry.Kind == EStratumMenuKind::Choice || Entry.Kind == EStratumMenuKind::Toggle)
	{
		Value = Entry.Kind == EStratumMenuKind::Choice ? MakeChoice(Index, Entry.HasList()) : MakeToggle(Index);
		Row.Value = Value;
	}
	else if (Entry.Kind == EStratumMenuKind::Slider)
	{
		Value = MakeSlider(Index, Row);
	}
	else if (Entry.Kind == EStratumMenuKind::Keys)
	{
		Value = MakeKeys(Index, Row);
	}

	const TSharedPtr<FStratumMenuModel> Shared = Model;
	const bool bLarge = IsStart() && Entry.IsAction();
	SAssignNew(Row.Line, SBox).HeightOverride(bLarge ? StartRowHeight : RowHeight)
	[
		SNew(SOverlay)
		+ SOverlay::Slot()
		[
			MakeGlow([Shared, Index] { return !Shared->IsMarked(Index) ? 0.f : Shared->GetEntries()[Index].IsDimmed() ? 0.5f : 1.f; })
		]
		+ SOverlay::Slot()
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()
			[
				SNew(SBox).WidthOverride(Edge).Padding(FMargin(15.f, 0.f, 0.f, 0.f)).HAlign(HAlign_Left).VAlign(VAlign_Center)
				[
					// Not how it was at the first start
					SNew(SBox).WidthOverride(6.f).HeightOverride(6.f).Visibility_Lambda([Shared, Index] { return Shared->IsChanged(Index) ? EVisibility::HitTestInvisible : EVisibility::Hidden; })
					[
						SNew(SImage).Image(&White).ColorAndOpacity_Lambda([this, Index] { return FSlateColor(GetLineColor(Index)); })
					]
				]
			]
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
			[
				SNew(STextBlock).Font(Font(bLarge ? StratumMenuFont::Title : StratumMenuFont::Normal))
				.Text_Lambda([Shared, Index]
				{
					const FStratumMenuEntry& Shown = Shared->GetEntries()[Index];
					return Shared->IsConfirming(Index) ? Shown.Confirm : Shown.Label;
				})
				.ColorAndOpacity_Lambda([this, Index] { return FSlateColor(GetLineColor(Index)); })
			]
			+ SHorizontalBox::Slot().AutoWidth()
			[
				Value
			]
		]
	];
	return Rows.Add_GetRef(MoveTemp(Row)).Line.ToSharedRef();
}

TSharedRef<SWidget> SStratumMenu::MakeValueText(int32 Index) const
{
	const TSharedPtr<FStratumMenuModel> Shared = Model;
	return SNew(STextBlock).Font(Font(StratumMenuFont::Normal))
		.Text_Lambda([Shared, Index] { return Shared->GetEntries()[Index].GetValueText(); })
		.ColorAndOpacity_Lambda([this, Shared, Index] { return FSlateColor(Shared->IsConfirming(Index) ? Colors.BrightText : GetLineColor(Index)); });
}

TSharedRef<SWidget> SStratumMenu::MakeToggle(int32 Index) const
{
	using namespace StratumMenuStyle;
	const TSharedPtr<FStratumMenuModel> Shared = Model;
	return SNew(SBox).WidthOverride(GetValueWidth()).Padding(FMargin(SStratumSlider::Margin, 0.f, Edge, 0.f))
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.f, 0.f, 15.f, 0.f)
		[
			SNew(SStratumSwitch)
			.IsOn_Lambda([Shared, Index] { return Shared->GetEntries()[Index].Get() > 0.0; })
			.Color_Lambda([this, Index] { return GetLineColor(Index); })
			.BackColor_Lambda([this] { return Colors.SolidPanel; })
		]
		+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
		[
			MakeValueText(Index)
		]
	];
}

TSharedRef<SWidget> SStratumMenu::MakeChoice(int32 Index, bool bList) const
{
	using namespace StratumMenuStyle;
	const auto Arrow = [this, Index](float Degrees) { return SNew(SStratumArrow).Degrees(Degrees).Color_Lambda([this, Index] { return GetArrowColor(Index); }); };
	// One arrow down for a list. With two values, one to each side: there it only goes back and forth.
	const TSharedRef<SHorizontalBox> Parts = SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[MakeValueText(Index)]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(12.f, 2.f, 0.f, 0.f)[Arrow(bList ? 0.f : 90.f)];
	if (!bList)
	{
		Parts->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(2.f, 2.f, 0.f, 0.f)[Arrow(270.f)];
	}
	return SNew(SBox).WidthOverride(GetValueWidth()).Padding(FMargin(SStratumSlider::Margin, 0.f, Edge, 0.f))[Parts];
}

TSharedRef<SWidget> SStratumMenu::MakeSlider(int32 Index, FRow& Row) const
{
	using namespace StratumMenuStyle;
	const TSharedPtr<FStratumMenuModel> Shared = Model;
	for (const int32 Direction : { -1, 1 })
	{
		// The left one stands where the values of the other lines begin.
		SAssignNew(Row.Arrows[Direction > 0 ? 1 : 0], SBox).WidthOverride(SliderArrowWidth).HAlign(Direction > 0 ? HAlign_Right : HAlign_Left).VAlign(VAlign_Center).Padding(FMargin(SStratumSlider::Margin, 2.f, SStratumSlider::Margin, 0.f))
		[
			SNew(SStratumArrow).Degrees(Direction > 0 ? 270.f : 90.f).Color_Lambda([this, Index, Direction] { return GetSliderArrowColor(Index, Direction); })
		];
	}
	return SNew(SBox).WidthOverride(GetValueWidth())
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth()[Row.Arrows[0].ToSharedRef()]
		+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Fill)
		[
			SAssignNew(Row.Value, SStratumSlider)
			.Part_Lambda([Shared, Index] { return Shared->GetEntries()[Index].GetPart(); })
			.FillColor_Lambda([this, Shared, Index] { return Shared->IsMarked(Index) && !Shared->GetEntries()[Index].IsDimmed() ? Colors.Accent : GetLineColor(Index); })
			.LineColor_Lambda([this] { return Colors.DimText; })
		]
		+ SHorizontalBox::Slot().AutoWidth()[Row.Arrows[1].ToSharedRef()]
		+ SHorizontalBox::Slot().AutoWidth()
		[
			SNew(SBox).WidthOverride(112.f + Edge).HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(FMargin(0.f, 0.f, Edge, 0.f))
			[
				MakeValueText(Index)
			]
		]
	];
}

TSharedRef<SWidget> SStratumMenu::MakeKeys(int32 Index, FRow& Row) const
{
	using namespace StratumMenuStyle;
	const TSharedPtr<FStratumMenuModel> Shared = Model;
	const TSharedRef<SHorizontalBox> Cells = SNew(SHorizontalBox);
	for (int32 Column = 0; Column < 2; ++Column)
	{
		const bool bGamepad = Column == 1;
		const FName Mapping = bGamepad ? Model->GetEntries()[Index].Gamepad : Model->GetEntries()[Index].Keyboard;
		const auto IsChosen = [Shared, Index, bGamepad] { return Shared->IsMarked(Index) && Shared->IsOnGamepad() == bGamepad; };
		SAssignNew(Row.Cells[Column], SBox).HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(FMargin(0.f, 0.f, 8.f, 0.f))
		[
			// Some languages have long names for keys.
			SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly).HAlign(HAlign_Left)
			[
				SNew(SStratumFrame).Thickness(bHands ? 2.f : 1.f).Padding(FMargin(10.f, 2.f)).Visibility(Mapping.IsNone() ? EVisibility::Hidden : EVisibility::HitTestInvisible)
				.Color_Lambda([this, IsChosen] { return IsChosen() ? Colors.Accent : Colors.DimText; })
				[
					SNew(STextBlock).Font(Font(StratumMenuFont::Normal))
					.Text_Lambda([Shared, Mapping]
					{
						const TSharedPtr<FStratumKeyBindings>& Keys = Shared->GetFacts().Keys;
						return Mapping.IsNone() || !Keys.IsValid() ? FText::GetEmpty() : FStratumKeyBindings::GetKeyText(Keys->GetKey(Mapping));
					})
					.ColorAndOpacity_Lambda([this, IsChosen] { return FSlateColor(IsChosen() ? Colors.BrightText : Colors.Text); })
				]
			]
		];
		Cells->AddSlot().FillWidth(1.f)[Row.Cells[Column].ToSharedRef()];
	}
	return SNew(SBox).WidthOverride(GetValueWidth()).Padding(FMargin(SStratumSlider::Margin, 0.f, Edge, 0.f))[Cells];
}

TSharedRef<SWidget> SStratumMenu::MakeKeysHead() const
{
	using namespace StratumMenuStyle;
	const auto Name = [this](const FText& Device)
	{
		return SNew(STextBlock).Text(Device).Font(Font(StratumMenuFont::Small)).ColorAndOpacity(Tint(&FStratumMenuColors::QuietText));
	};
	return SNew(SBox).HeightOverride(36.f).HAlign(HAlign_Right)
	[
		SNew(SBox).WidthOverride(GetValueWidth()).Padding(FMargin(SStratumSlider::Margin, 0.f, Edge, 0.f))
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)[Name(LOCTEXT("KeyboardHead", "Keyboard and mouse"))]
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)[Name(LOCTEXT("GamepadHead", "Gamepad"))]
		]
	];
}

// --- List --------------------------------------------------------------------

void SStratumMenu::RebuildList()
{
	using namespace StratumMenuStyle;
	ListSlots.Reset();
	ListFrame.Reset();
	ListArrows[0].Reset();
	ListArrows[1].Reset();
	HoveredSlot = INDEX_NONE;
	Dragged = INDEX_NONE;
	// Whatever is under the pointer afterwards was not pointed at on purpose, but the next move counts.
	Hovered = FIntPoint(INDEX_NONE, 0);

	const FStratumMenuEntry* Entry = Model->GetListEntry();
	ListBox->SetVisibility(Entry ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed);
	if (!Entry)
	{
		ListBox->SetContent(SNullWidget::NullWidget);
		return;
	}

	const TSharedPtr<FStratumMenuModel> Shared = Model;
	const int32 Count = FMath::Min(Entry->Values.Num(), ListRows);
	const bool bScrolls = Entry->Values.Num() > Count;
	ListSeen = Model->GetListSelected();
	ListFirst = FMath::Clamp(ListSeen - Count / 2, 0, Entry->Values.Num() - Count);

	const TSharedRef<SVerticalBox> Values = SNew(SVerticalBox);
	const auto AddArrow = [this, Shared, &Values, Count](bool bUp)
	{
		TSharedPtr<SWidget>& Arrow = ListArrows[bUp ? 0 : 1];
		SAssignNew(Arrow, SBox).HeightOverride(ListArrowHeight).HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SStratumArrow).Degrees(bUp ? 180.f : 0.f).Color_Lambda([this, Shared, Count, bUp]
			{
				const FStratumMenuEntry* Open = Shared->GetListEntry();
				const bool bMore = Open && (bUp ? ListFirst > 0 : ListFirst + Count < Open->Values.Num());
				return bMore ? Colors.Text : Colors.Rule;
			})
		];
		Values->AddSlot().AutoHeight()[Arrow.ToSharedRef()];
	};
	if (bScrolls)
	{
		AddArrow(true);
	}
	for (int32 Slot = 0; Slot < Count; ++Slot)
	{
		const auto IsChosen = [this, Shared, Slot] { return Shared->GetListSelected() == ListFirst + Slot; };
		TSharedPtr<SWidget>& Line = ListSlots.AddDefaulted_GetRef();
		SAssignNew(Line, SBox).HeightOverride(ListRowHeight)
		[
			SNew(SOverlay)
			+ SOverlay::Slot()[MakeGlow([IsChosen] { return IsChosen() ? 1.f : 0.f; })]
			+ SOverlay::Slot().VAlign(VAlign_Center).Padding(ListEdge - 1.f, 0.f, 12.f, 0.f)
			[
				SNew(STextBlock).Font(Font(StratumMenuFont::Normal))
				.Text_Lambda([this, Shared, Slot]
				{
					const FStratumMenuEntry* Open = Shared->GetListEntry();
					return Open && Open->Values.IsValidIndex(ListFirst + Slot) ? Open->Format(Open->Values[ListFirst + Slot]) : FText::GetEmpty();
				})
				.ColorAndOpacity_Lambda([this, Shared, Slot, IsChosen]
				{
					// The value that is set right now is bright as well.
					const FStratumMenuEntry* Open = Shared->GetListEntry();
					return FSlateColor(IsChosen() || (Open && Open->HasValue(ListFirst + Slot)) ? Colors.BrightText : Colors.Text);
				})
			]
		];
		Values->AddSlot().AutoHeight()[Line.ToSharedRef()];
	}
	if (bScrolls)
	{
		AddArrow(false);
	}

	// Below its line, with the values below each other. Where that is too low, as far down as it fits.
	const FRow* Row = Rows.FindByPredicate([this](const FRow& Other) { return Other.Entry == Model->GetListLine(); });
	const FGeometry& Mine = GetTickSpaceGeometry();
	const FVector2f Corner = Row ? FVector2f(Mine.AbsoluteToLocal(Row->Line->GetTickSpaceGeometry().LocalToAbsolute(FVector2f::ZeroVector))) : FVector2f::ZeroVector;
	const float ValueLeft = Row ? FVector2f(Mine.AbsoluteToLocal(Row->Value->GetTickSpaceGeometry().LocalToAbsolute(FVector2f::ZeroVector))).X + SStratumSlider::Margin : 0.f;
	const float ListWidth = GetValueWidth() - SStratumSlider::Margin - Edge + ListEdge;
	const float ListHeight = Count * ListRowHeight + (bScrolls ? 2.f * ListArrowHeight : 0.f) + 4.f;
	constexpr float Room = 12.f;
	const FVector2f Size = GetSize();
	ListBox->SetHAlign(HAlign_Left);
	ListBox->SetVAlign(VAlign_Top);
	ListBox->SetPadding(FMargin(FMath::Clamp(ValueLeft - ListEdge, Room, FMath::Max(Size.X - ListWidth, Room)), FMath::Clamp(Corner.Y + RowHeight - 2.f, Room, FMath::Max(Size.Y - Room - ListHeight, Room)), 0.f, 0.f));
	ListBox->SetContent(
		SAssignNew(ListFrame, SBox).WidthOverride(ListWidth)
		[
			SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Tint(&FStratumMenuColors::SolidPanel)).Padding(FMargin(0.f))
			[
				SNew(SStratumFrame).Thickness(bHands ? 2.f : 1.f).Padding(FMargin(1.f)).Color_Lambda([this] { return Colors.QuietText; })[Values]
			]
		]);
}

void SStratumMenu::ScrollList(int32 By)
{
	if (const FStratumMenuEntry* Entry = Model->GetListEntry())
	{
		ListFirst = FMath::Clamp(ListFirst + By, 0, FMath::Max(Entry->Values.Num() - ListSlots.Num(), 0));
	}
}

void SStratumMenu::ForgetHovered()
{
	Hovered = FIntPoint(INDEX_NONE, 0);
	HoveredArrow = FIntPoint(INDEX_NONE, 0);
	HoveredSlot = INDEX_NONE;
}

void SStratumMenu::Roll(float Push)
{
	using namespace StratumMenuStyle;
	if (Push == 0.f || Model->IsTakingKeys() || Model->GetQuestion() || IsDragging())
	{
		ListRolled = 0.f;
		return;
	}
	// Slow close to the middle, to stop at the right place
	const float By = -Push * FMath::Min(FMath::Abs(Push), 1.f) * static_cast<float>(FApp::GetDeltaTime());
	if (Model->IsListOpen())
	{
		ListRolled += By * RollValues;
		const int32 Values = FMath::TruncToInt32(ListRolled);
		if (Values != 0)
		{
			ListRolled -= Values;
			ScrollList(Values);
			ForgetHovered();
			// As with the wheel
			ListSeen = Model->GetListSelected();
		}
		return;
	}
	const float Before = Scroll;
	ScrollLines(By * RollLines * RowHeight);
	if (Scroll != Before)
	{
		ForgetHovered();
	}
}

void SStratumMenu::KeepValueInView()
{
	const int32 Now = Model->GetListSelected();
	if (Model->IsListOpen() && Now != ListSeen)
	{
		ListSeen = Now;
		ScrollList(FMath::Min(Now - ListFirst, 0) + FMath::Max(Now - ListFirst - ListSlots.Num() + 1, 0));
	}
}

// --- Question ----------------------------------------------------------------

void SStratumMenu::RebuildQuestion()
{
	using namespace StratumMenuStyle;
	Answers.Reset();
	HoveredAnswer = INDEX_NONE;
	Dragged = INDEX_NONE;
	// Whatever is under the pointer afterwards was not pointed at on purpose, but the next move counts.
	Hovered = FIntPoint(INDEX_NONE, 0);

	const FStratumMenuQuestion* Question = Model->GetQuestion();
	QuestionBox->SetVisibility(Question ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed);
	if (!Question)
	{
		QuestionBox->SetContent(SNullWidget::NullWidget);
		return;
	}

	const TSharedPtr<FStratumMenuModel> Shared = Model;
	const float Thin = bHands ? 2.f : 1.f;
	const TSharedRef<SHorizontalBox> Buttons = SNew(SHorizontalBox);
	for (int32 Index = 0; Index < Question->Answers.Num(); ++Index)
	{
		const auto IsChosen = [Shared, Index] { return Shared->GetQuestion() && Shared->GetQuestion()->Selected == Index; };
		TSharedPtr<SWidget>& Box = Answers.AddDefaulted_GetRef();
		SAssignNew(Box, SBox).HeightOverride(56.f)
		[
			SNew(SOverlay)
			+ SOverlay::Slot()[MakeGlow([IsChosen] { return IsChosen() ? 1.f : 0.f; })]
			+ SOverlay::Slot()
			[
				SNew(SStratumFrame).Thickness(Thin).HAlign(HAlign_Center).VAlign(VAlign_Center).Color_Lambda([this, IsChosen] { return IsChosen() ? Colors.Accent : Colors.DimText; })
				[
					SNew(STextBlock).Text(Question->Answers[Index].Label).Font(Font(StratumMenuFont::Normal)).ColorAndOpacity_Lambda([this, IsChosen] { return FSlateColor(IsChosen() ? Colors.BrightText : Colors.Text); })
				]
			]
		];
		Buttons->AddSlot().FillWidth(1.f).Padding(Index == 0 ? 0.f : 8.f, 0.f, Index == Question->Answers.Num() - 1 ? 0.f : 8.f, 0.f)[Box.ToSharedRef()];
	}

	QuestionBox->SetHAlign(HAlign_Center);
	QuestionBox->SetVAlign(VAlign_Center);
	QuestionBox->SetContent(
		SNew(SBox).WidthOverride(QuestionWidth)
		[
			SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Tint(&FStratumMenuColors::SolidPanel)).Padding(FMargin(0.f))
			[
				SNew(SStratumFrame).Thickness(Thin).Padding(FMargin(Edge, 28.f, Edge, 32.f)).Color_Lambda([this] { return Colors.DimText; })
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 14.f)
					[
						SNew(STextBlock).Text(Question->Title).Font(Font(StratumMenuFont::Title)).ColorAndOpacity(Tint(&FStratumMenuColors::BrightText)).AutoWrapText(true)
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, Question->Until > 0.0 ? 8.f : 28.f)
					[
						SNew(STextBlock).Text(Question->Text).Font(Font(StratumMenuFont::Normal)).ColorAndOpacity(Tint(&FStratumMenuColors::HelpText)).AutoWrapText(true)
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 24.f)
					[
						SNew(STextBlock).Font(Font(StratumMenuFont::Normal)).ColorAndOpacity(Tint(&FStratumMenuColors::BrightText))
						.Visibility_Lambda([Shared] { return Shared->GetSecondsLeft() > 0 ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; })
						.Text_Lambda([Shared] { return FText::Format(LOCTEXT("SecondsLeft", "{0} s"), FText::AsNumber(Shared->GetSecondsLeft())); })
					]
					+ SVerticalBox::Slot().AutoHeight()[Buttons]
				]
			]
		]);
}

// --- Pointing ----------------------------------------------------------------

const SStratumMenu::FRow* SStratumMenu::FindRow(const FVector2f& Absolute) const
{
	if (LinesView.IsValid() && !LinesView->GetTickSpaceGeometry().IsUnderLocation(Absolute))
	{
		// Lines that are scrolled away still lie somewhere.
		return nullptr;
	}
	return Rows.FindByPredicate([&Absolute](const FRow& Row) { return Row.Line->GetTickSpaceGeometry().IsUnderLocation(Absolute); });
}

FIntPoint SStratumMenu::FindSliderArrowAt(const FRow* Row, const FVector2f& Absolute)
{
	for (const int32 Direction : { -1, 1 })
	{
		const SWidget* Arrow = Row ? Row->Arrows[Direction > 0 ? 1 : 0].Get() : nullptr;
		if (Arrow && Arrow->GetTickSpaceGeometry().IsUnderLocation(Absolute))
		{
			return FIntPoint(Row->Entry, Direction);
		}
	}
	return FIntPoint(INDEX_NONE, 0);
}

int32 SStratumMenu::FindAnswerAt(const FVector2f& Absolute) const
{
	return Answers.IndexOfByPredicate([&Absolute](const TSharedPtr<SWidget>& Box) { return Box->GetTickSpaceGeometry().IsUnderLocation(Absolute); });
}

int32 SStratumMenu::FindSlotAt(const FVector2f& Absolute) const
{
	return ListSlots.IndexOfByPredicate([&Absolute](const TSharedPtr<SWidget>& Line) { return Line->GetTickSpaceGeometry().IsUnderLocation(Absolute); });
}

void SStratumMenu::Hover(const FVector2f& Absolute)
{
	if (Model->IsLocked())
	{
		// Not remembered either, so a hand that already points at an entry selects it as soon as that is possible.
		return;
	}
	if (Model->GetQuestion())
	{
		const int32 Answer = FindAnswerAt(Absolute);
		if (Answer != HoveredAnswer)
		{
			HoveredAnswer = Answer;
			Model->SelectAnswer(Answer);
		}
		return;
	}
	if (Model->IsListOpen())
	{
		const int32 Slot = FindSlotAt(Absolute);
		if (Slot != HoveredSlot)
		{
			HoveredSlot = Slot;
			if (Slot != INDEX_NONE)
			{
				Model->SelectValue(ListFirst + Slot);
			}
		}
		return;
	}

	const FRow* Row = FindRow(Absolute);
	if (IsDragging())
	{
		// Up and down don't matter while pulling, and a hand that holds an arrow may tremble.
		const FRow* Pulled = Nudging == 0 ? Rows.FindByPredicate([this](const FRow& Other) { return Other.Entry == Dragged; }) : nullptr;
		if (Pulled && Pulled->Value.IsValid())
		{
			Model->Drag(Dragged, SStratumSlider::GetPartAt(Pulled->Value->GetTickSpaceGeometry(), Absolute));
		}
		return;
	}

	HoveredArrow = FindSliderArrowAt(Row, Absolute);
	const bool bGamepad = Row && Row->Cells[1].IsValid() && Row->Cells[1]->GetTickSpaceGeometry().IsUnderLocation(Absolute);
	const FIntPoint Now(Row ? Row->Entry : INDEX_NONE, bGamepad ? 1 : 0);
	if (Now != Hovered)
	{
		Hovered = Now;
		if (Row)
		{
			Model->Select(Row->Entry);
			Model->SelectColumn(bGamepad);
			// What is under the pointer can be seen, so the page stays where it is.
			LineSeen = Model->GetSelected();
		}
	}
}

void SStratumMenu::Press(const FVector2f& Absolute)
{
	if (Model->GetQuestion())
	{
		Model->Answer(FindAnswerAt(Absolute));
		return;
	}
	if (Model->IsListOpen())
	{
		const int32 Slot = FindSlotAt(Absolute);
		const auto IsOn = [&Absolute](const TSharedPtr<SWidget>& Part) { return Part.IsValid() && Part->GetTickSpaceGeometry().IsUnderLocation(Absolute); };
		if (Slot != INDEX_NONE)
		{
			Model->TakeValue(ListFirst + Slot);
		}
		else if (IsOn(ListArrows[0]) || IsOn(ListArrows[1]))
		{
			// One line stays, so that nobody loses the place.
			ScrollList((ListSlots.Num() - 1) * (IsOn(ListArrows[0]) ? -1 : 1));
		}
		else if (!IsOn(ListFrame))
		{
			Model->CloseList();
		}
		return;
	}
	if (const FTab* Tab = Tabs.FindByPredicate([&Absolute](const FTab& Other) { return Other.Box->GetTickSpaceGeometry().IsUnderLocation(Absolute); }))
	{
		// Building the page replaces the tabs, so the name is copied first.
		const EStratumMenuPage Page = Tab->Page;
		Model->ShowPage(Page);
		return;
	}
	const FRow* Row = FindRow(Absolute);
	if (!Row)
	{
		return;
	}
	const int32 Entry = Row->Entry;
	Model->Select(Entry);
	switch (Model->GetEntries()[Entry].Kind)
	{
	case EStratumMenuKind::Slider:
	{
		const FGeometry& Value = Row->Value->GetTickSpaceGeometry();
		const int32 Direction = FindSliderArrowAt(Row, Absolute).Y;
		if (Model->IsLocked())
		{
			break;
		}
		if (Direction != 0)
		{
			Dragged = Entry;
			Nudging = Direction;
			NudgeAt = Model->GetTime() + StratumMenuStyle::FirstNudge;
			Model->Nudge(Entry, Direction);
		}
		else if (Value.IsUnderLocation(Absolute))
		{
			Dragged = Entry;
			Nudging = 0;
			Model->Drag(Entry, SStratumSlider::GetPartAt(Value, Absolute));
		}
		break;
	}
	case EStratumMenuKind::Keys:
		for (int32 Column = 0; Column < 2; ++Column)
		{
			if (Row->Cells[Column]->GetTickSpaceGeometry().IsUnderLocation(Absolute))
			{
				Model->SelectColumn(Column == 1);
				// An empty cell has nothing to change.
				if (Model->IsOnGamepad() == (Column == 1))
				{
					Model->Accept();
				}
				return;
			}
		}
		break;
	default:
		Model->Accept();
		break;
	}
}

void SStratumMenu::Release()
{
	if (IsDragging())
	{
		Dragged = INDEX_NONE;
		Model->EndDrag();
	}
}

FVector2f SStratumMenu::ToAbsolute(const FVector2D& Position) const
{
	const FGeometry& Mine = GetTickSpaceGeometry();
	return FVector2f(Mine.LocalToAbsolute(FVector2f(Position) * FVector2f(Mine.GetLocalSize())));
}

FVector2D SStratumMenu::ToPosition(const FVector2f& Absolute) const
{
	const FGeometry& Mine = GetTickSpaceGeometry();
	const FVector2f Size = FVector2f(Mine.GetLocalSize());
	const FVector2f Local = FVector2f(Mine.AbsoluteToLocal(Absolute));
	return FVector2D(Local.X / FMath::Max(Size.X, 1.f), Local.Y / FMath::Max(Size.Y, 1.f));
}

void SStratumMenu::PointAt(const FVector2D& Position)
{
	Pointer = FVector2f(Position) * FVector2f(GetTickSpaceGeometry().GetLocalSize());
	Hover(ToAbsolute(Position));
}

void SStratumMenu::PressAt(const FVector2D& Position)
{
	Press(ToAbsolute(Position));
}

void SStratumMenu::StopPointing()
{
	Pointer.Reset();
	Hovered = FIntPoint(INDEX_NONE, 0);
	HoveredArrow = FIntPoint(INDEX_NONE, 0);
	HoveredAnswer = INDEX_NONE;
	HoveredSlot = INDEX_NONE;
}

bool SStratumMenu::IsLineSeen(int32 Entry) const
{
	const FRow* Row = Rows.FindByPredicate([Entry](const FRow& Other) { return Other.Entry == Entry; });
	const auto IsSeen = [this, Row](float Y) { return FindRow(FVector2f(Row->Line->GetTickSpaceGeometry().GetAbsolutePositionAtCoordinates(FVector2f(0.5f, Y)))) == Row; };
	return Row && IsSeen(0.05f) && IsSeen(0.95f);
}

TOptional<FVector2D> SStratumMenu::FindLine(int32 Entry, double Part) const
{
	const FRow* Row = Rows.FindByPredicate([Entry](const FRow& Other) { return Other.Entry == Entry; });
	if (!Row)
	{
		return {};
	}
	if (Row->Cells[0].IsValid())
	{
		return ToPosition(FVector2f(Row->Cells[Part < 0.5 ? 0 : 1]->GetTickSpaceGeometry().GetAbsolutePositionAtCoordinates(FVector2f(0.5f, 0.5f))));
	}
	if (Row->Value.IsValid())
	{
		return ToPosition(SStratumSlider::GetPlaceOf(Row->Value->GetTickSpaceGeometry(), Part));
	}
	return ToPosition(FVector2f(Row->Line->GetTickSpaceGeometry().GetAbsolutePositionAtCoordinates(FVector2f(0.5f, 0.5f))));
}

TOptional<FVector2D> SStratumMenu::FindSliderArrow(int32 Entry, int32 Direction) const
{
	const FRow* Row = Rows.FindByPredicate([Entry](const FRow& Other) { return Other.Entry == Entry; });
	const SWidget* Arrow = Row ? Row->Arrows[Direction > 0 ? 1 : 0].Get() : nullptr;
	return Arrow ? ToPosition(FVector2f(Arrow->GetTickSpaceGeometry().GetAbsolutePositionAtCoordinates(FVector2f(0.5f, 0.5f)))) : TOptional<FVector2D>();
}

TOptional<FVector2D> SStratumMenu::FindTab(EStratumMenuPage Page) const
{
	const FTab* Tab = Tabs.FindByPredicate([Page](const FTab& Other) { return Other.Page == Page; });
	if (!Tab)
	{
		return {};
	}
	return ToPosition(FVector2f(Tab->Box->GetTickSpaceGeometry().GetAbsolutePositionAtCoordinates(FVector2f(0.5f, 0.5f))));
}

TOptional<FVector2D> SStratumMenu::FindAnswer(int32 Index) const
{
	if (!Answers.IsValidIndex(Index))
	{
		return {};
	}
	return ToPosition(FVector2f(Answers[Index]->GetTickSpaceGeometry().GetAbsolutePositionAtCoordinates(FVector2f(0.5f, 0.5f))));
}

TOptional<FVector2D> SStratumMenu::FindValue(int32 Index) const
{
	const int32 Slot = Index - ListFirst;
	if (!Model->IsListOpen() || !ListSlots.IsValidIndex(Slot))
	{
		return {};
	}
	return ToPosition(FVector2f(ListSlots[Slot]->GetTickSpaceGeometry().GetAbsolutePositionAtCoordinates(FVector2f(0.5f, 0.5f))));
}

TOptional<FVector2D> SStratumMenu::FindListArrow(bool bUp) const
{
	const TSharedPtr<SWidget>& Arrow = ListArrows[bUp ? 0 : 1];
	if (!Arrow.IsValid())
	{
		return {};
	}
	return ToPosition(FVector2f(Arrow->GetTickSpaceGeometry().GetAbsolutePositionAtCoordinates(FVector2f(0.5f, 0.5f))));
}

// --- Mouse -------------------------------------------------------------------

FReply SStratumMenu::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (bIgnorePointer)
	{
		IgnoredMoves += FVector2f(MouseEvent.GetCursorDelta()).IsNearlyZero() ? 0 : 1;
		return FReply::Handled();
	}
	// Slate also sends moves without a move when a page changes. They must not take the selection away from the keys.
	if (IsDragging() || !FVector2f(MouseEvent.GetCursorDelta()).IsNearlyZero())
	{
		Model->SetDevice(EStratumMenuDevice::Keyboard);
		Hover(FVector2f(MouseEvent.GetScreenSpacePosition()));
	}
	return FReply::Handled();
}

FReply SStratumMenu::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FVector2f Place = FVector2f(MouseEvent.GetScreenSpacePosition());
	const bool bLeft = MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton;
	if (Model->IsTakingKeys() && !(bLeft && FindAnswerAt(Place) != INDEX_NONE))
	{
		// A mouse button can be the new key, but "Cancel" can still be clicked.
		Model->TakeKey(MouseEvent.GetEffectingButton());
	}
	else if (MouseEvent.GetEffectingButton() == EKeys::RightMouseButton && FindRow(Place) && !Model->IsWaiting())
	{
		Hover(Place);
		Model->SetLineDefault();
	}
	else if (bLeft)
	{
		Press(Place);
		if (IsDragging())
		{
			// So the slider also follows outside of the menu.
			return FReply::Handled().CaptureMouse(SharedThis(this));
		}
	}
	return FReply::Handled();
}

FReply SStratumMenu::OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		Release();
		if (HasMouseCapture())
		{
			return FReply::Handled().ReleaseMouseCapture();
		}
	}
	return FReply::Handled();
}

FReply SStratumMenu::OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	// Fast clicks through the values arrive as double clicks.
	return OnMouseButtonDown(MyGeometry, MouseEvent);
}

FReply SStratumMenu::OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (Model->IsTakingKeys())
	{
		Model->TakeKey(MouseEvent.GetWheelDelta() > 0.f ? EKeys::MouseScrollUp : EKeys::MouseScrollDown);
	}
	else if (Model->IsListOpen())
	{
		ScrollList(MouseEvent.GetWheelDelta() > 0.f ? -1 : 1);
		// Now there is another value under the mouse
		HoveredSlot = INDEX_NONE;
		Hover(FVector2f(MouseEvent.GetScreenSpacePosition()));
		// The list stays where the wheel put it, even if the selected value can't be seen any more.
		ListSeen = Model->GetListSelected();
	}
	else if (!Model->GetQuestion() && !IsDragging())
	{
		ScrollLines(MouseEvent.GetWheelDelta() * -2.f * StratumMenuStyle::RowHeight);
		// Now there is another line under the mouse. It counts once the mouse moves.
		ForgetHovered();
	}
	return FReply::Handled();
}

void SStratumMenu::OnMouseCaptureLost(const FCaptureLostEvent& CaptureLostEvent)
{
	Release();
	SCompoundWidget::OnMouseCaptureLost(CaptureLostEvent);
}

FCursorReply SStratumMenu::OnCursorQuery(const FGeometry& MyGeometry, const FPointerEvent& CursorEvent) const
{
	return FCursorReply::Cursor(EMouseCursor::Default);
}

int32 SStratumMenu::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
	int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	LayerId = SCompoundWidget::OnPaint(Args, AllottedGeometry, MyCullingRect, OutDrawElements, LayerId, InWidgetStyle, bParentEnabled);
	if (Pointer.IsSet())
	{
		const FVector2f Size(12.f, 12.f);
		FSlateDrawElement::MakeBox(OutDrawElements, ++LayerId, AllottedGeometry.ToPaintGeometry(Size, FSlateLayoutTransform(Pointer.GetValue() - Size * 0.5f)),
			&White, ESlateDrawEffect::None, Colors.Accent);
	}
	return LayerId;
}

#undef LOCTEXT_NAMESPACE
