#include "UI/SStratumMenu.h"

#include "Core/StratumUserSettings.h"
#include "Framework/Application/SlateApplication.h"
#include "InputCoreTypes.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "UI/SStratumSlider.h"
#include "UI/SStratumSwitch.h"
#include "UI/StratumKeyBindings.h"
#include "UI/StratumMenuModel.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SNullWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "StratumMenu"

namespace StratumMenuStyle
{
	/** The menu on a screen is narrower and higher than a panel, so the game stays visible beside it. */
	constexpr float ScreenWidth = 940.f;
	constexpr float ScreenHeight = 1040.f;
	/** Large text is larger by this much, and so is everything around it. */
	constexpr float LargeText = 1.25f;
	constexpr float RowHeight = 48.f;
	constexpr float HeadingHeight = 44.f;
	/** So many hints fit below the page. */
	constexpr int32 HintSlots = 4;
	constexpr float CardWidth = 900.f;
	constexpr float QuestionWidth = 800.f;
	/** So many values of a list can be seen at once. */
	constexpr int32 ListRows = 9;
	constexpr float ListRowHeight = 44.f;
	constexpr float ListArrowHeight = 26.f;

	static FSlateFontInfo Font(const TCHAR* Face, float Size)
	{
		return FCoreStyle::GetDefaultFontStyle(Face, Size);
	}
}

void SStratumMenu::Construct(const FArguments& InArgs, const TSharedRef<FStratumMenuModel>& InModel)
{
	Model = InModel;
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
}

FVector2f SStratumMenu::GetSize() const
{
	using namespace StratumMenuStyle;
	const UStratumUserSettings* Settings = UStratumUserSettings::Get();
	if (Model->GetFacts().bHands)
	{
		return FVector2f(Width, Height) / (Settings->bLargeTextInVR ? LargeText : 1.f);
	}
	const float Larger = Settings->bLargeText ? LargeText : 1.f;
	// The lines are as wide as before, so with large text the menu gets wider on the screen.
	return IsCard() ? FVector2f(Width, ScreenHeight) / Larger : FVector2f(ScreenWidth, ScreenHeight / Larger);
}

float SStratumMenu::GetValueWidth() const
{
	return Model->GetFacts().bHands && !UStratumUserSettings::Get()->bLargeTextInVR ? 520.f : 430.f;
}

bool SStratumMenu::IsCard() const
{
	return Model->GetTabs().IsEmpty();
}

bool SStratumMenu::NeedsPicture() const
{
	return Model->GetPage() == EStratumMenuPage::Display || Model->GetPage() == EStratumMenuPage::Graphics;
}

// --- Colors ------------------------------------------------------------------

void SStratumMenu::Refresh()
{
	Colors.Update(FSlateApplication::Get().FindWidgetWindow(AsShared()).Get());
	Hints = Model->GetHints();
	KeepValueInView();
	KeepLineInView();
}

TAttribute<FSlateColor> SStratumMenu::Tint(FLinearColor FStratumMenuColors::* Which) const
{
	return TAttribute<FSlateColor>::CreateLambda([this, Which] { return FSlateColor(Colors.*Which); });
}

// --- Page --------------------------------------------------------------------

TSharedRef<SWidget> SStratumMenu::MakeRule() const
{
	using namespace StratumMenuStyle;
	return SNew(SBox).HeightOverride_Lambda([this] { return FOptionalSize(GetLineWidth()); })[SNew(SImage).Image(&White).ColorAndOpacity(Tint(&FStratumMenuColors::Rule))];
}

float SStratumMenu::GetLineWidth() const
{
	return 1.f / FMath::Clamp(GetTickSpaceGeometry().GetAccumulatedLayoutTransform().GetScale(), 0.1f, 1.f);
}

TSharedRef<SWidget> SStratumMenu::MakeLines()
{
	const TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
	const TArray<FStratumMenuEntry>& Entries = Model->GetEntries();
	for (int32 Index = 0; Index < Entries.Num(); ++Index)
	{
		if (Entries[Index].Kind == EStratumMenuKind::Keys && (Index == 0 || Entries[Index - 1].Kind != EStratumMenuKind::Keys))
		{
			Box->AddSlot().AutoHeight()[MakeKeysHead()];
		}
		Box->AddSlot().AutoHeight()[MakeRow(Index)];
	}
	return Box;
}

TSharedRef<SWidget> SStratumMenu::MakeLinesView()
{
	const auto Part = [this](TFunction<float()> Share, bool bSeen)
	{
		return SNew(SBox).WidthOverride(4.f)
			.HeightOverride_Lambda([this, Share = MoveTemp(Share)]
			{
				const float View = LinesView.IsValid() ? LinesView->GetTickSpaceGeometry().GetLocalSize().Y : 0.f;
				return FOptionalSize(View * Share() / FMath::Max(View + GetScrollEnd(), 1.f));
			})
			[
				SNew(SImage).Image(&White).ColorAndOpacity(Tint(bSeen ? &FStratumMenuColors::DimText : &FStratumMenuColors::Rule))
			];
	};
	return SAssignNew(LinesView, SOverlay).Clipping(EWidgetClipping::ClipToBounds)
		+ SOverlay::Slot().Padding(36.f, 0.f).VAlign(VAlign_Top)
		[
			// Moved up by the padding, so everything else finds the lines where they are drawn.
			SNew(SBox).Padding_Lambda([this] { return FMargin(0.f, -Scroll, 0.f, 0.f); })
			[
				SAssignNew(Lines, SBox).Padding(FMargin(0.f, 14.f, 0.f, 14.f))[MakeLines()]
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0.f, 0.f, 12.f, 0.f)
		[
			SNew(SVerticalBox).Visibility_Lambda([this] { return GetScrollEnd() > 0.f ? EVisibility::HitTestInvisible : EVisibility::Hidden; })
			+ SVerticalBox::Slot().AutoHeight()[Part([this] { return Scroll; }, false)]
			+ SVerticalBox::Slot().AutoHeight()[Part([this] { return LinesView.IsValid() ? LinesView->GetTickSpaceGeometry().GetLocalSize().Y : 0.f; }, true)]
			+ SVerticalBox::Slot().AutoHeight()[Part([this] { return GetScrollEnd() - Scroll; }, false)]
		];
}

float SStratumMenu::GetScrollEnd() const
{
	const float View = LinesView.IsValid() ? LinesView->GetTickSpaceGeometry().GetLocalSize().Y : 0.f;
	return View > 1.f && Lines.IsValid() ? FMath::Max(Lines->GetDesiredSize().Y - View, 0.f) : 0.f;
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
		const auto IsShown = [this, Index] { return Hints.IsValidIndex(Index) ? EVisibility::HitTestInvisible : EVisibility::Collapsed; };
		Bar->AddSlot().AutoWidth().VAlign(VAlign_Center)
		[
			SNew(STextBlock).Font(Font(TEXT("Bold"), 15)).ColorAndOpacity(Tint(&FStratumMenuColors::HelpText)).Visibility_Lambda(IsShown)
			.Text_Lambda([this, Index] { return Hints.IsValidIndex(Index) ? Hints[Index].Button : FText::GetEmpty(); })
		];
		Bar->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(9.f, 0.f, 28.f, 0.f)
		[
			SNew(STextBlock).Font(Font(TEXT("Regular"), 15)).ColorAndOpacity(Tint(&FStratumMenuColors::QuietText)).Visibility_Lambda(IsShown)
			.Text_Lambda([this, Index] { return Hints.IsValidIndex(Index) ? Hints[Index].What : FText::GetEmpty(); })
		];
	}
	return SNew(SBox).HeightOverride(40.f).Padding(FMargin(54.f, 0.f, 24.f, 0.f)).VAlign(VAlign_Center)[Bar];
}

void SStratumMenu::Rebuild()
{
	using namespace StratumMenuStyle;
	Rows.Reset();
	Tabs.Reset();
	Hovered = FIntPoint(INDEX_NONE, 0);
	Dragged = INDEX_NONE;
	LinesView.Reset();
	Lines.Reset();
	Scroll = 0.f;
	LineSeen = INDEX_NONE;

	if (IsCard())
	{
		// The card at the end is only as large as its text.
		PageBox->SetHAlign(HAlign_Center);
		PageBox->SetVAlign(VAlign_Center);
		PageBox->SetContent(
			SNew(SBox).WidthOverride(CardWidth)
			[
				SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Tint(&FStratumMenuColors::Panel)).Padding(FMargin(40.f, 28.f))
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().Padding(18.f, 0.f, 0.f, 14.f)
					[
						SNew(STextBlock).Text(FStratumMenuModel::GetPageName(Model->GetPage())).Font(Font(TEXT("Light"), 28)).ColorAndOpacity(Tint(&FStratumMenuColors::Text))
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
		// A frame of one unit: the outer border shines through the gap.
		SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Tint(&FStratumMenuColors::Rule)).Padding_Lambda([this] { return FMargin(GetLineWidth()); })
		[
			SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Tint(&FStratumMenuColors::SolidPanel)).Padding(FMargin(0.f))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[MakeTabs()]
				+ SVerticalBox::Slot().AutoHeight()[MakeRule()]
				+ SVerticalBox::Slot().FillHeight(1.f)[MakeLinesView()]
				+ SVerticalBox::Slot().AutoHeight().Padding(36.f, 0.f)[MakeRule()]
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SBox).HeightOverride_Lambda([this] { return FOptionalSize(GetSize().X > 1100.f ? 84.f : 112.f); }).VAlign(VAlign_Center).Padding(FMargin(54.f, 0.f, 36.f, 0.f))
					[
						SNew(STextBlock).Font(Font(TEXT("Regular"), 20)).ColorAndOpacity(Tint(&FStratumMenuColors::HelpText)).AutoWrapText(true)
						.Text_Lambda([Shared] { return Shared->GetHelp(); })
					]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(36.f, 0.f)[MakeRule()]
				+ SVerticalBox::Slot().AutoHeight()[MakeHints()]
			]
		]);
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
		const bool bOpen = Page == Model->GetPage();
		SAssignNew(Tab.Box, SBox).HeightOverride(68.f)
		[
			SNew(SBorder).BorderImage(&White).Padding(FMargin(0.f))
			.BorderBackgroundColor_Lambda([this, Shared, bOpen] { return FSlateColor(bOpen && Shared->IsOnTabs() ? Colors.SelectedLine : FLinearColor::Transparent); })
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().FillHeight(1.f).HAlign(HAlign_Center).VAlign(VAlign_Center)
				[
					SNew(STextBlock).Text(FStratumMenuModel::GetPageName(Page)).Font(Font(TEXT("Regular"), Model->GetFacts().bHands ? 20 : 19)).ColorAndOpacity(Tint(bOpen ? &FStratumMenuColors::Text : &FStratumMenuColors::QuietText))
				]
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SBox).HeightOverride(3.f)[SNew(SImage).Image(&White).ColorAndOpacity(Tint(&FStratumMenuColors::Accent)).Visibility(bOpen ? EVisibility::HitTestInvisible : EVisibility::Hidden)]
				]
			]
		];
		Bar->AddSlot().FillWidth(1.f)[Tab.Box.ToSharedRef()];
	}
	return Bar;
}

TSharedRef<SWidget> SStratumMenu::MakeFact(const FStratumMenuEntry& Entry) const
{
	using namespace StratumMenuStyle;
	return SNew(SBox).HeightOverride(42.f).VAlign(VAlign_Center).Padding(FMargin(18.f, 0.f))
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(1.f)
		[
			SNew(STextBlock).Text(Entry.Label).Font(Font(TEXT("Regular"), 18)).ColorAndOpacity(Tint(&FStratumMenuColors::Text))
		]
		+ SHorizontalBox::Slot().AutoWidth()
		[
			SNew(STextBlock).Text(Entry.Fact).Font(Font(TEXT("Regular"), 18)).ColorAndOpacity(Tint(&FStratumMenuColors::Accent))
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
		return SNew(SBox).Padding(FMargin(18.f, 10.f, 18.f, 6.f))
		[
			SNew(STextBlock).Text(Entry.Label).Font(Font(TEXT("Regular"), 18)).ColorAndOpacity(Tint(&FStratumMenuColors::Text)).AutoWrapText(true)
		];
	case EStratumMenuKind::Heading:
		return SNew(SBox).HeightOverride(Entry.Label.IsEmpty() ? 26.f : HeadingHeight).VAlign(VAlign_Bottom).Padding(FMargin(18.f, 0.f, 18.f, 6.f))
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f)
			[
				SNew(STextBlock).Text(Entry.Label).Font(Font(TEXT("Regular"), 16)).ColorAndOpacity(Tint(&FStratumMenuColors::Accent))
			]
			+ SHorizontalBox::Slot().AutoWidth()
			[
				SNew(STextBlock).Text(Entry.Fact).Font(Font(TEXT("Regular"), 16)).ColorAndOpacity(Tint(&FStratumMenuColors::QuietText))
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
		Value = Entry.HasList() ? MakeSelect(Index) : Entry.Kind == EStratumMenuKind::Choice ? MakeChoice(Index) : MakeToggle(Index);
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
	SAssignNew(Row.Line, SBox).HeightOverride(RowHeight)
	[
		SNew(SBorder).BorderImage(&White).Padding(FMargin(0.f)).VAlign(VAlign_Fill)
		.BorderBackgroundColor_Lambda([this, Shared, Index] { return FSlateColor(Shared->IsMarked(Index) ? Colors.SelectedLine : FLinearColor::Transparent); })
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()
			[
				SNew(SBox).WidthOverride(6.f)
				[
					SNew(SImage).Image(&White)
					.ColorAndOpacity_Lambda([this, Shared, Index] { return FSlateColor(Shared->IsMarked(Index) ? Colors.Accent : FLinearColor::Transparent); })
				]
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(12.f, 0.f, 0.f, 0.f)
			[
				SNew(STextBlock).Font(Font(TEXT("Regular"), 20))
				.Text_Lambda([Shared, Index]
				{
					const FStratumMenuEntry& Shown = Shared->GetEntries()[Index];
					return Shared->IsConfirming(Index) ? Shown.Confirm : Shown.Label;
				})
				.ColorAndOpacity_Lambda([this, Shared, Index]
				{
					return FSlateColor(Shared->IsConfirming(Index) ? Colors.Accent : Shared->IsLocked() || Shared->GetEntries()[Index].IsDimmed() ? Colors.DimText : Colors.Text);
				})
			]
			+ SHorizontalBox::Slot().FillWidth(1.f).HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(12.f, 0.f)
			[
				// Not how it was at the first start
				SNew(SBox).WidthOverride(7.f).HeightOverride(7.f)
				[
					SNew(SImage).Image(&White).ColorAndOpacity(Tint(&FStratumMenuColors::Accent))
					.Visibility_Lambda([Shared, Index] { return Shared->IsChanged(Index) ? EVisibility::HitTestInvisible : EVisibility::Hidden; })
				]
			]
			+ SHorizontalBox::Slot().AutoWidth()
			[
				Value
			]
		]
	];
	return Rows.Add_GetRef(MoveTemp(Row)).Line.ToSharedRef();
}

TSharedRef<SWidget> SStratumMenu::MakeArrow(bool bUp, TAttribute<FSlateColor> Color) const
{
	using namespace StratumMenuStyle;
	// The same sign as beside a value with two choices, turned.
	return SNew(STextBlock).Text(LOCTEXT("Next", ">")).Font(Font(TEXT("Bold"), 20)).ColorAndOpacity(Color)
		.RenderTransformPivot(FVector2D(0.5, 0.5)).RenderTransform(FSlateRenderTransform(FQuat2f(FMath::DegreesToRadians(bUp ? -90.f : 90.f))));
}

TSharedRef<SWidget> SStratumMenu::MakeToggle(int32 Index) const
{
	using namespace StratumMenuStyle;
	const TSharedPtr<FStratumMenuModel> Shared = Model;
	const auto IsOn = [Shared, Index] { return Shared->GetEntries()[Index].Get() > 0.0; };
	return SNew(SBox).WidthOverride(GetValueWidth())
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(SStratumSlider::Margin, 0.f, 16.f, 0.f)
		[
			SNew(SStratumSwitch)
			.IsOn_Lambda(IsOn)
			.Color_Lambda([this, Shared, Index, IsOn] { return Shared->GetEntries()[Index].IsDimmed() ? Colors.DimText : IsOn() ? Colors.Accent : Colors.QuietText; })
			.BackColor_Lambda([this] { return Colors.SolidPanel; })
		]
		+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
		[
			SNew(STextBlock).Font(Font(TEXT("Regular"), 20))
			.Text_Lambda([Shared, Index] { return Shared->GetEntries()[Index].GetValueText(); })
			.ColorAndOpacity_Lambda([this, Shared, Index] { return FSlateColor(Shared->GetEntries()[Index].IsDimmed() ? Colors.DimText : Colors.Text); })
		]
	];
}

TSharedRef<SWidget> SStratumMenu::MakeSelect(int32 Index) const
{
	using namespace StratumMenuStyle;
	const TSharedPtr<FStratumMenuModel> Shared = Model;
	const auto IsChosen = [Shared, Index] { return Shared->IsMarked(Index) && !Shared->GetEntries()[Index].IsStuck(); };
	return SNew(SBox).WidthOverride(GetValueWidth()).Padding(FMargin(6.f, 5.f))
	[
		SNew(SBorder).BorderImage(&White).Padding_Lambda([this] { return FMargin(GetLineWidth()); })
		.BorderBackgroundColor_Lambda([this, IsChosen] { return FSlateColor(IsChosen() ? Colors.Accent : Colors.Rule); })
		[
			SNew(SBorder).BorderImage(&White).Padding(FMargin(18.f, 0.f, 12.f, 0.f)).VAlign(VAlign_Center)
			.BorderBackgroundColor(Tint(&FStratumMenuColors::SolidPanel))
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
				[
					SNew(STextBlock).Font(Font(TEXT("Regular"), 20))
					.Text_Lambda([Shared, Index] { return Shared->GetEntries()[Index].GetValueText(); })
					.ColorAndOpacity_Lambda([this, Shared, Index] { return FSlateColor(Shared->GetEntries()[Index].IsDimmed() ? Colors.DimText : Colors.Text); })
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
				[
					MakeArrow(false, TAttribute<FSlateColor>::CreateLambda([this, IsChosen] { return FSlateColor(IsChosen() ? Colors.Accent : Colors.DimText); }))
				]
			]
		]
	];
}

TSharedRef<SWidget> SStratumMenu::MakeChoice(int32 Index) const
{
	using namespace StratumMenuStyle;
	const TSharedPtr<FStratumMenuModel> Shared = Model;
	const auto Arrow = [this, Shared, Index](const FText& Sign)
	{
		return SNew(SBox).WidthOverride(44.f).HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(STextBlock).Text(Sign).Font(Font(TEXT("Bold"), 20))
			.ColorAndOpacity_Lambda([this, Shared, Index] { return FSlateColor(Shared->IsMarked(Index) ? Colors.Accent : Colors.DimText); })
		];
	};
	return SNew(SBox).WidthOverride(GetValueWidth())
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth()[Arrow(LOCTEXT("Previous", "<"))]
		+ SHorizontalBox::Slot().FillWidth(1.f).HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(STextBlock).Font(Font(TEXT("Regular"), 20))
			.Text_Lambda([Shared, Index] { return Shared->GetEntries()[Index].GetValueText(); })
			.ColorAndOpacity_Lambda([this, Shared, Index] { return FSlateColor(Shared->GetEntries()[Index].IsDimmed() ? Colors.DimText : Colors.Text); })
		]
		+ SHorizontalBox::Slot().AutoWidth()[Arrow(LOCTEXT("Next", ">"))]
	];
}

TSharedRef<SWidget> SStratumMenu::MakeSlider(int32 Index, FRow& Row) const
{
	using namespace StratumMenuStyle;
	const TSharedPtr<FStratumMenuModel> Shared = Model;
	return SNew(SBox).WidthOverride(GetValueWidth())
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Fill)
		[
			SAssignNew(Row.Value, SStratumSlider)
			.Part_Lambda([Shared, Index] { return Shared->GetEntries()[Index].GetPart(); })
			.FillColor_Lambda([this, Shared, Index] { return Shared->GetEntries()[Index].IsDimmed() ? Colors.DimText : Shared->IsMarked(Index) ? Colors.Accent : Colors.Text; })
			.LineColor_Lambda([this] { return Colors.DimText; })
		]
		+ SHorizontalBox::Slot().AutoWidth()
		[
			SNew(SBox).WidthOverride(130.f).HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(FMargin(0.f, 0.f, 18.f, 0.f))
			[
				SNew(STextBlock).Font(Font(TEXT("Regular"), 20))
				.Text_Lambda([Shared, Index] { return Shared->GetEntries()[Index].GetValueText(); })
				.ColorAndOpacity_Lambda([this, Shared, Index] { return FSlateColor(Shared->GetEntries()[Index].IsDimmed() ? Colors.DimText : Colors.Text); })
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
		SAssignNew(Row.Cells[Column], SBox).Padding(FMargin(6.f, 5.f))
		[
			SNew(SBorder).BorderImage(&White).Padding_Lambda([this] { return FMargin(GetLineWidth()); })
			.BorderBackgroundColor_Lambda([this, IsChosen, Mapping] { return FSlateColor(Mapping.IsNone() ? FLinearColor::Transparent : IsChosen() ? Colors.Accent : Colors.Rule); })
			[
				SNew(SBorder).BorderImage(&White).Padding(FMargin(4.f, 0.f)).HAlign(HAlign_Center).VAlign(VAlign_Center)
				.BorderBackgroundColor(Tint(&FStratumMenuColors::SolidPanel))
				[
					SNew(STextBlock).Font(Font(TEXT("Regular"), 18))
					.Text_Lambda([Shared, Mapping]
					{
						const TSharedPtr<FStratumKeyBindings>& Keys = Shared->GetFacts().Keys;
						return Mapping.IsNone() || !Keys.IsValid() ? FText::GetEmpty() : FStratumKeyBindings::GetKeyText(Keys->GetKey(Mapping));
					})
					.ColorAndOpacity_Lambda([this, IsChosen] { return FSlateColor(IsChosen() ? Colors.Accent : Colors.Text); })
				]
			]
		];
		Cells->AddSlot().FillWidth(1.f)[Row.Cells[Column].ToSharedRef()];
	}
	return SNew(SBox).WidthOverride(GetValueWidth())[Cells];
}

TSharedRef<SWidget> SStratumMenu::MakeKeysHead() const
{
	using namespace StratumMenuStyle;
	const auto Name = [this](const FText& Device)
	{
		return SNew(STextBlock).Text(Device).Font(Font(TEXT("Regular"), 16)).ColorAndOpacity(Tint(&FStratumMenuColors::Accent));
	};
	return SNew(SBox).HeightOverride(36.f).HAlign(HAlign_Right)
	[
		SNew(SBox).WidthOverride(GetValueWidth())
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f).HAlign(HAlign_Center).VAlign(VAlign_Center)[Name(LOCTEXT("KeyboardHead", "Keyboard and mouse"))]
			+ SHorizontalBox::Slot().FillWidth(1.f).HAlign(HAlign_Center).VAlign(VAlign_Center)[Name(LOCTEXT("GamepadHead", "Gamepad"))]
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
			MakeArrow(bUp, TAttribute<FSlateColor>::CreateLambda([this, Shared, Count, bUp]
			{
				const FStratumMenuEntry* Open = Shared->GetListEntry();
				const bool bMore = Open && (bUp ? ListFirst > 0 : ListFirst + Count < Open->Values.Num());
				return FSlateColor(bMore ? Colors.Accent : Colors.Rule);
			}))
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
			SNew(SBorder).BorderImage(&White).Padding(FMargin(0.f)).VAlign(VAlign_Fill)
			.BorderBackgroundColor_Lambda([this, IsChosen] { return FSlateColor(IsChosen() ? Colors.SelectedLine : FLinearColor::Transparent); })
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth()
				[
					SNew(SBox).WidthOverride(6.f)
					[
						SNew(SImage).Image(&White).ColorAndOpacity_Lambda([this, IsChosen] { return FSlateColor(IsChosen() ? Colors.Accent : FLinearColor::Transparent); })
					]
				]
				+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center).Padding(12.f, 0.f)
				[
					SNew(STextBlock).Font(Font(TEXT("Regular"), 20))
					.Text_Lambda([this, Shared, Slot]
					{
						const FStratumMenuEntry* Open = Shared->GetListEntry();
						return Open && Open->Values.IsValidIndex(ListFirst + Slot) ? Open->Format(Open->Values[ListFirst + Slot]) : FText::GetEmpty();
					})
					.ColorAndOpacity_Lambda([this, Shared, Slot]
					{
						// The value that is set right now
						const FStratumMenuEntry* Open = Shared->GetListEntry();
						return FSlateColor(Open && Open->HasValue(ListFirst + Slot) ? Colors.Accent : Colors.Text);
					})
				]
			]
		];
		Values->AddSlot().AutoHeight()[Line.ToSharedRef()];
	}
	if (bScrolls)
	{
		AddArrow(false);
	}

	// Below its line. Where that is too low, as far down as it fits.
	const FRow* Row = Rows.FindByPredicate([this](const FRow& Other) { return Other.Entry == Model->GetListLine(); });
	const FGeometry& Mine = GetTickSpaceGeometry();
	const FVector2f Corner = Row ? FVector2f(Mine.AbsoluteToLocal(Row->Value->GetTickSpaceGeometry().LocalToAbsolute(FVector2f::ZeroVector))) : FVector2f::ZeroVector;
	const float ListHeight = Count * ListRowHeight + (bScrolls ? 2.f * ListArrowHeight : 0.f) + 4.f;
	constexpr float Edge = 12.f;
	const FVector2f Size = GetSize();
	ListBox->SetHAlign(HAlign_Left);
	ListBox->SetVAlign(VAlign_Top);
	ListBox->SetPadding(FMargin(FMath::Clamp(Corner.X + 6.f, Edge, Size.X - GetValueWidth()), FMath::Clamp(Corner.Y + RowHeight - 5.f, Edge, FMath::Max(Size.Y - Edge - ListHeight, Edge)), 0.f, 0.f));
	ListBox->SetContent(
		SAssignNew(ListFrame, SBox).WidthOverride(GetValueWidth() - 12.f)
		[
			SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Tint(&FStratumMenuColors::Accent)).Padding_Lambda([this] { return FMargin(GetLineWidth()); })
			[
				SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Tint(&FStratumMenuColors::SolidPanel)).Padding(FMargin(0.f))
				[
					Values
				]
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
	const TSharedRef<SHorizontalBox> Buttons = SNew(SHorizontalBox);
	for (int32 Index = 0; Index < Question->Answers.Num(); ++Index)
	{
		const auto IsChosen = [Shared, Index] { return Shared->GetQuestion() && Shared->GetQuestion()->Selected == Index; };
		TSharedPtr<SWidget>& Box = Answers.AddDefaulted_GetRef();
		SAssignNew(Box, SBox).HeightOverride(58.f).Padding(FMargin(8.f, 0.f))
		[
			SNew(SBorder).BorderImage(&White).Padding_Lambda([this] { return FMargin(GetLineWidth()); })
			.BorderBackgroundColor_Lambda([this, IsChosen] { return FSlateColor(IsChosen() ? Colors.Accent : Colors.Rule); })
			[
				SNew(SBorder).BorderImage(&White).HAlign(HAlign_Center).VAlign(VAlign_Center)
				.BorderBackgroundColor_Lambda([this, IsChosen] { return FSlateColor(IsChosen() ? Colors.SelectedLine : Colors.SolidPanel); })
				[
					SNew(STextBlock).Text(Question->Answers[Index].Label).Font(Font(TEXT("Regular"), 20)).ColorAndOpacity(Tint(&FStratumMenuColors::Text))
				]
			]
		];
		Buttons->AddSlot().FillWidth(1.f)[Box.ToSharedRef()];
	}

	QuestionBox->SetContent(
		SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Tint(&FStratumMenuColors::Shade)).HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SBox).WidthOverride(QuestionWidth)
			[
				SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Tint(&FStratumMenuColors::Rule)).Padding_Lambda([this] { return FMargin(GetLineWidth()); })
				[
					SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Tint(&FStratumMenuColors::SolidPanel)).Padding(FMargin(32.f, 28.f))
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight().Padding(8.f, 0.f, 8.f, 14.f)
						[
							SNew(STextBlock).Text(Question->Title).Font(Font(TEXT("Light"), 26)).ColorAndOpacity(Tint(&FStratumMenuColors::Text))
						]
						+ SVerticalBox::Slot().AutoHeight().Padding(8.f, 0.f, 8.f, 8.f)
						[
							SNew(STextBlock).Text(Question->Text).Font(Font(TEXT("Regular"), 19)).ColorAndOpacity(Tint(&FStratumMenuColors::Text)).AutoWrapText(true)
						]
						+ SVerticalBox::Slot().AutoHeight().Padding(8.f, 0.f, 8.f, 22.f)
						[
							SNew(STextBlock).Font(Font(TEXT("Regular"), 19)).ColorAndOpacity(Tint(&FStratumMenuColors::Accent))
							.Visibility_Lambda([Shared] { return Shared->GetSecondsLeft() > 0 ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; })
							.Text_Lambda([Shared] { return FText::Format(LOCTEXT("SecondsLeft", "{0} s"), FText::AsNumber(Shared->GetSecondsLeft())); })
						]
						+ SVerticalBox::Slot().AutoHeight()[Buttons]
					]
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
		// Up and down don't matter while pulling.
		const FRow* Pulled = Rows.FindByPredicate([this](const FRow& Other) { return Other.Entry == Dragged; });
		if (Pulled && Pulled->Value.IsValid())
		{
			Model->Drag(Dragged, SStratumSlider::GetPartAt(Pulled->Value->GetTickSpaceGeometry(), Absolute));
		}
		return;
	}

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
	case EStratumMenuKind::Choice:
	{
		// The two halves of a value are its arrows. The label goes to the other value. A choice with more than two values opens its list, wherever it is pressed.
		const FGeometry& Value = Row->Value->GetTickSpaceGeometry();
		if (!Model->GetEntries()[Entry].HasList() && Value.IsUnderLocation(Absolute))
		{
			Model->Change(Value.AbsoluteToLocal(Absolute).X < Value.GetLocalSize().X * 0.5f ? -1 : 1);
		}
		else
		{
			Model->Accept();
		}
		break;
	}
	case EStratumMenuKind::Slider:
	{
		const FGeometry& Value = Row->Value->GetTickSpaceGeometry();
		if (!Model->IsLocked() && Value.IsUnderLocation(Absolute))
		{
			Dragged = Entry;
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
		Hovered = FIntPoint(INDEX_NONE, 0);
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
