#include "UI/SStratumMenu.h"

#include "InputCoreTypes.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "UI/SStratumSlider.h"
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
	const FLinearColor Panel(0.010f, 0.012f, 0.015f, 0.97f);
	const FLinearColor SelectedLine(0.055f, 0.050f, 0.045f, 1.f);
	const FLinearColor Rule(0.10f, 0.095f, 0.085f, 1.f);
	const FLinearColor Text(0.74f, 0.71f, 0.64f, 1.f);
	/** Can be read, but does not push itself forward. */
	const FLinearColor QuietText(0.40f, 0.39f, 0.36f, 1.f);
	const FLinearColor DimText(0.24f, 0.24f, 0.23f, 1.f);
	/** The same warm light as on buttons and lamps. */
	const FLinearColor Accent(1.f, 0.42f, 0.11f, 1.f);
	/** Behind a question. */
	const FLinearColor Shade(0.f, 0.f, 0.f, 0.8f);

	/** Room for what stands on the right side of a line. */
	constexpr float ValueWidth = 520.f;
	constexpr float RowHeight = 50.f;
	constexpr float CardWidth = 900.f;
	constexpr float QuestionWidth = 800.f;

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
	Model->OnQuestion = [Weak]
	{
		if (const TSharedPtr<SStratumMenu> Menu = Weak.Pin())
		{
			Menu->RebuildQuestion();
		}
	};

	ChildSlot
	[
		SNew(SBox).WidthOverride(Width).HeightOverride(Height)
		[
			SNew(SOverlay)
			+ SOverlay::Slot()
			[
				SAssignNew(PageBox, SBox)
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

// --- Page --------------------------------------------------------------------

TSharedRef<SWidget> SStratumMenu::MakeRule() const
{
	using namespace StratumMenuStyle;
	return SNew(SBox).HeightOverride_Lambda([this] { return FOptionalSize(GetLineWidth()); })[SNew(SImage).Image(&White).ColorAndOpacity(Rule)];
}

float SStratumMenu::GetLineWidth() const
{
	return 1.f / FMath::Clamp(GetTickSpaceGeometry().GetAccumulatedLayoutTransform().GetScale(), 0.1f, 1.f);
}

TSharedRef<SWidget> SStratumMenu::MakeLines()
{
	const TSharedRef<SVerticalBox> Lines = SNew(SVerticalBox);
	const TArray<FStratumMenuEntry>& Entries = Model->GetEntries();
	for (int32 Index = 0; Index < Entries.Num(); ++Index)
	{
		if (Entries[Index].Kind == EStratumMenuKind::Keys && (Index == 0 || Entries[Index - 1].Kind != EStratumMenuKind::Keys))
		{
			Lines->AddSlot().AutoHeight()[MakeKeysHead()];
		}
		Lines->AddSlot().AutoHeight()[MakeRow(Index)];
	}
	return Lines;
}

void SStratumMenu::Rebuild()
{
	using namespace StratumMenuStyle;
	Rows.Reset();
	Tabs.Reset();
	Hovered = FIntPoint(INDEX_NONE, 0);
	Dragged = INDEX_NONE;

	if (Model->GetTabs().IsEmpty())
	{
		// The card at the end is only as large as its text.
		PageBox->SetHAlign(HAlign_Center);
		PageBox->SetVAlign(VAlign_Center);
		PageBox->SetContent(
			SNew(SBox).WidthOverride(CardWidth)
			[
				SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Panel).Padding(FMargin(40.f, 28.f))
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().Padding(18.f, 0.f, 0.f, 14.f)
					[
						SNew(STextBlock).Text(FStratumMenuModel::GetPageName(Model->GetPage())).Font(Font(TEXT("Light"), 28)).ColorAndOpacity(Text)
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
		SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Rule).Padding_Lambda([this] { return FMargin(GetLineWidth()); })
		[
			SNew(SBorder).BorderImage(&White).BorderBackgroundColor(FLinearColor(Panel.R, Panel.G, Panel.B, 1.f)).Padding(FMargin(0.f))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[MakeTabs()]
				+ SVerticalBox::Slot().AutoHeight()[MakeRule()]
				+ SVerticalBox::Slot().FillHeight(1.f).Padding(36.f, 22.f, 36.f, 0.f)[MakeLines()]
				+ SVerticalBox::Slot().AutoHeight().Padding(36.f, 0.f)[MakeRule()]
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SBox).HeightOverride(84.f).VAlign(VAlign_Center).Padding(FMargin(54.f, 0.f))
					[
						SNew(STextBlock).Font(Font(TEXT("Regular"), 18)).ColorAndOpacity(QuietText).AutoWrapText(true)
						.Text_Lambda([Shared] { return Shared->GetHelp(); })
					]
				]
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
			.BorderBackgroundColor_Lambda([Shared, bOpen] { return FSlateColor(bOpen && Shared->IsOnTabs() ? SelectedLine : FLinearColor::Transparent); })
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().FillHeight(1.f).HAlign(HAlign_Center).VAlign(VAlign_Center)
				[
					SNew(STextBlock).Text(FStratumMenuModel::GetPageName(Page)).Font(Font(TEXT("Regular"), 20)).ColorAndOpacity(bOpen ? Text : QuietText)
				]
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SBox).HeightOverride(3.f)[SNew(SImage).Image(&White).ColorAndOpacity(bOpen ? Accent : FLinearColor::Transparent)]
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
			SNew(STextBlock).Text(Entry.Label).Font(Font(TEXT("Regular"), 18)).ColorAndOpacity(Text)
		]
		+ SHorizontalBox::Slot().AutoWidth()
		[
			SNew(STextBlock).Text(Entry.Fact).Font(Font(TEXT("Regular"), 18)).ColorAndOpacity(Accent)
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
			SNew(STextBlock).Text(Entry.Label).Font(Font(TEXT("Regular"), 18)).ColorAndOpacity(Text).AutoWrapText(true)
		];
	case EStratumMenuKind::Heading:
		return SNew(SBox).HeightOverride(Entry.Label.IsEmpty() ? 26.f : 50.f).VAlign(VAlign_Bottom).Padding(FMargin(18.f, 0.f, 0.f, 6.f))
		[
			SNew(STextBlock).Text(Entry.Label).Font(Font(TEXT("Regular"), 16)).ColorAndOpacity(Accent)
		];
	default:
		break;
	}

	FRow Row;
	Row.Entry = Index;
	TSharedRef<SWidget> Value = SNullWidget::NullWidget;
	if (Entry.Kind == EStratumMenuKind::Choice)
	{
		Value = MakeChoice(Index);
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
		.BorderBackgroundColor_Lambda([Shared, Index] { return FSlateColor(Shared->IsMarked(Index) ? SelectedLine : FLinearColor::Transparent); })
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()
			[
				SNew(SBox).WidthOverride(6.f)
				[
					SNew(SImage).Image(&White)
					.ColorAndOpacity_Lambda([Shared, Index] { return FSlateColor(Shared->IsMarked(Index) ? Accent : FLinearColor::Transparent); })
				]
			]
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center).Padding(12.f, 0.f)
			[
				SNew(STextBlock).Font(Font(TEXT("Regular"), 20))
				.Text_Lambda([Shared, Index]
				{
					const FStratumMenuEntry& Shown = Shared->GetEntries()[Index];
					return Shared->IsConfirming(Index) ? Shown.Confirm : Shown.Label;
				})
				.ColorAndOpacity_Lambda([Shared, Index]
				{
					return FSlateColor(Shared->IsConfirming(Index) ? Accent : Shared->IsLocked() || Shared->GetEntries()[Index].IsDimmed() ? DimText : Text);
				})
			]
			+ SHorizontalBox::Slot().AutoWidth()
			[
				Value
			]
		]
	];
	return Rows.Add_GetRef(MoveTemp(Row)).Line.ToSharedRef();
}

TSharedRef<SWidget> SStratumMenu::MakeChoice(int32 Index) const
{
	using namespace StratumMenuStyle;
	const TSharedPtr<FStratumMenuModel> Shared = Model;
	const auto Arrow = [Shared, Index](const FText& Sign)
	{
		return SNew(SBox).WidthOverride(44.f).HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(STextBlock).Text(Sign).Font(Font(TEXT("Bold"), 20))
			.ColorAndOpacity_Lambda([Shared, Index] { return FSlateColor(Shared->IsMarked(Index) ? Accent : DimText); })
		];
	};
	return SNew(SBox).WidthOverride(ValueWidth)
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth()[Arrow(LOCTEXT("Previous", "<"))]
		+ SHorizontalBox::Slot().FillWidth(1.f).HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(STextBlock).Font(Font(TEXT("Regular"), 20))
			.Text_Lambda([Shared, Index] { return Shared->GetEntries()[Index].GetValueText(); })
			.ColorAndOpacity_Lambda([Shared, Index] { return FSlateColor(Shared->GetEntries()[Index].IsDimmed() ? DimText : Text); })
		]
		+ SHorizontalBox::Slot().AutoWidth()[Arrow(LOCTEXT("Next", ">"))]
	];
}

TSharedRef<SWidget> SStratumMenu::MakeSlider(int32 Index, FRow& Row) const
{
	using namespace StratumMenuStyle;
	const TSharedPtr<FStratumMenuModel> Shared = Model;
	return SNew(SBox).WidthOverride(ValueWidth)
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Fill)
		[
			SAssignNew(Row.Value, SStratumSlider)
			.Part_Lambda([Shared, Index] { return Shared->GetEntries()[Index].GetPart(); })
			.FillColor_Lambda([Shared, Index] { return Shared->GetEntries()[Index].IsDimmed() ? DimText : Shared->IsMarked(Index) ? Accent : Text; })
			.LineColor(DimText)
		]
		+ SHorizontalBox::Slot().AutoWidth()
		[
			SNew(SBox).WidthOverride(130.f).HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(FMargin(0.f, 0.f, 18.f, 0.f))
			[
				SNew(STextBlock).Font(Font(TEXT("Regular"), 20))
				.Text_Lambda([Shared, Index] { return Shared->GetEntries()[Index].GetValueText(); })
				.ColorAndOpacity_Lambda([Shared, Index] { return FSlateColor(Shared->GetEntries()[Index].IsDimmed() ? DimText : Text); })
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
			.BorderBackgroundColor_Lambda([IsChosen, Mapping] { return FSlateColor(Mapping.IsNone() ? FLinearColor::Transparent : IsChosen() ? Accent : Rule); })
			[
				SNew(SBorder).BorderImage(&White).Padding(FMargin(4.f, 0.f)).HAlign(HAlign_Center).VAlign(VAlign_Center)
				.BorderBackgroundColor(Mapping.IsNone() ? FLinearColor::Transparent : FLinearColor(Panel.R, Panel.G, Panel.B, 1.f))
				[
					SNew(STextBlock).Font(Font(TEXT("Regular"), 18))
					.Text_Lambda([Shared, Mapping]
					{
						const TSharedPtr<FStratumKeyBindings>& Keys = Shared->GetFacts().Keys;
						return Mapping.IsNone() || !Keys.IsValid() ? FText::GetEmpty() : FStratumKeyBindings::GetKeyText(Keys->GetKey(Mapping));
					})
					.ColorAndOpacity_Lambda([IsChosen] { return FSlateColor(IsChosen() ? Accent : Text); })
				]
			]
		];
		Cells->AddSlot().FillWidth(1.f)[Row.Cells[Column].ToSharedRef()];
	}
	return SNew(SBox).WidthOverride(ValueWidth)[Cells];
}

TSharedRef<SWidget> SStratumMenu::MakeKeysHead() const
{
	using namespace StratumMenuStyle;
	const auto Name = [](const FText& Device)
	{
		return SNew(STextBlock).Text(Device).Font(Font(TEXT("Regular"), 16)).ColorAndOpacity(Accent);
	};
	return SNew(SBox).HeightOverride(36.f).HAlign(HAlign_Right)
	[
		SNew(SBox).WidthOverride(ValueWidth)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f).HAlign(HAlign_Center).VAlign(VAlign_Center)[Name(LOCTEXT("KeyboardHead", "Keyboard and mouse"))]
			+ SHorizontalBox::Slot().FillWidth(1.f).HAlign(HAlign_Center).VAlign(VAlign_Center)[Name(LOCTEXT("GamepadHead", "Gamepad"))]
		]
	];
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
			.BorderBackgroundColor_Lambda([IsChosen] { return FSlateColor(IsChosen() ? Accent : Rule); })
			[
				SNew(SBorder).BorderImage(&White).HAlign(HAlign_Center).VAlign(VAlign_Center)
				.BorderBackgroundColor_Lambda([IsChosen] { return FSlateColor(IsChosen() ? SelectedLine : FLinearColor(Panel.R, Panel.G, Panel.B, 1.f)); })
				[
					SNew(STextBlock).Text(Question->Answers[Index].Label).Font(Font(TEXT("Regular"), 20)).ColorAndOpacity(Text)
				]
			]
		];
		Buttons->AddSlot().FillWidth(1.f)[Box.ToSharedRef()];
	}

	QuestionBox->SetContent(
		SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Shade).HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SBox).WidthOverride(QuestionWidth)
			[
				SNew(SBorder).BorderImage(&White).BorderBackgroundColor(Rule).Padding_Lambda([this] { return FMargin(GetLineWidth()); })
				[
					SNew(SBorder).BorderImage(&White).BorderBackgroundColor(FLinearColor(Panel.R, Panel.G, Panel.B, 1.f)).Padding(FMargin(32.f, 28.f))
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight().Padding(8.f, 0.f, 8.f, 14.f)
						[
							SNew(STextBlock).Text(Question->Title).Font(Font(TEXT("Light"), 26)).ColorAndOpacity(Text)
						]
						+ SVerticalBox::Slot().AutoHeight().Padding(8.f, 0.f, 8.f, 8.f)
						[
							SNew(STextBlock).Text(Question->Text).Font(Font(TEXT("Regular"), 19)).ColorAndOpacity(Text).AutoWrapText(true)
						]
						+ SVerticalBox::Slot().AutoHeight().Padding(8.f, 0.f, 8.f, 22.f)
						[
							SNew(STextBlock).Font(Font(TEXT("Regular"), 19)).ColorAndOpacity(Accent)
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
	return Rows.FindByPredicate([&Absolute](const FRow& Row) { return Row.Line->GetTickSpaceGeometry().IsUnderLocation(Absolute); });
}

int32 SStratumMenu::FindAnswerAt(const FVector2f& Absolute) const
{
	return Answers.IndexOfByPredicate([&Absolute](const TSharedPtr<SWidget>& Box) { return Box->GetTickSpaceGeometry().IsUnderLocation(Absolute); });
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
		// The two halves of a value are its arrows. The label goes through all values, over and over.
		const FGeometry& Value = Row->Value->GetTickSpaceGeometry();
		if (Value.IsUnderLocation(Absolute))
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

// --- Mouse -------------------------------------------------------------------

FReply SStratumMenu::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	// Slate also sends moves without a move when a page changes. They must not take the selection away from the keys.
	if (IsDragging() || !FVector2f(MouseEvent.GetCursorDelta()).IsNearlyZero())
	{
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
			&White, ESlateDrawEffect::None, StratumMenuStyle::Accent);
	}
	return LayerId;
}

#undef LOCTEXT_NAMESPACE
