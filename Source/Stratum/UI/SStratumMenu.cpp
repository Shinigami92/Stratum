#include "UI/SStratumMenu.h"

#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "UI/StratumMenuModel.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SNullWidget.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "StratumMenu"

namespace StratumMenuStyle
{
	const FLinearColor Panel(0.010f, 0.012f, 0.015f, 0.97f);
	const FLinearColor SelectedLine(0.055f, 0.050f, 0.045f, 1.f);
	const FLinearColor Text(0.74f, 0.71f, 0.64f, 1.f);
	const FLinearColor DimText(0.24f, 0.24f, 0.23f, 1.f);
	/** The same warm light as on buttons and lamps. */
	const FLinearColor Accent(1.f, 0.42f, 0.11f, 1.f);

	static FSlateFontInfo Font(const TCHAR* Face, float Size)
	{
		return FCoreStyle::GetDefaultFontStyle(Face, Size);
	}
}

void SStratumMenu::Construct(const FArguments& InArgs, const TSharedRef<FStratumMenuModel>& InModel)
{
	Model = InModel;
	Model->OnPage = [Weak = TWeakPtr<SStratumMenu>(StaticCastSharedRef<SStratumMenu>(AsShared()))]
	{
		if (const TSharedPtr<SStratumMenu> Menu = Weak.Pin())
		{
			Menu->Rebuild();
		}
	};
	Rebuild();
}

void SStratumMenu::Rebuild()
{
	Rows.Reset();
	Hovered = INDEX_NONE;

	const TSharedRef<SVerticalBox> Lines = SNew(SVerticalBox);
	for (int32 Index = 0; Index < Model->GetEntries().Num(); ++Index)
	{
		Lines->AddSlot().AutoHeight()[MakeRow(Index)];
	}

	ChildSlot
	[
		SNew(SBox).WidthOverride(Width).HeightOverride(Height).VAlign(VAlign_Center)
		[
			SNew(SBorder).BorderImage(&White).BorderBackgroundColor(StratumMenuStyle::Panel).Padding(FMargin(40.f, 28.f))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(18.f, 0.f, 0.f, 14.f)
				[
					SNew(STextBlock).Text(Model->GetTitle()).Font(StratumMenuStyle::Font(TEXT("Light"), 28)).ColorAndOpacity(StratumMenuStyle::Text)
				]
				+ SVerticalBox::Slot().AutoHeight()
				[
					Lines
				]
			]
		]
	];
}

TSharedRef<SWidget> SStratumMenu::MakeRow(int32 Index)
{
	const FStratumMenuEntry& Entry = Model->GetEntries()[Index];
	if (!Entry.Fact.IsEmpty())
	{
		return SNew(SBox).HeightOverride(42.f).VAlign(VAlign_Center).Padding(FMargin(18.f, 0.f))
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f)
			[
				SNew(STextBlock).Text(Entry.Label).Font(StratumMenuStyle::Font(TEXT("Regular"), 18)).ColorAndOpacity(StratumMenuStyle::Text)
			]
			+ SHorizontalBox::Slot().AutoWidth()
			[
				SNew(STextBlock).Text(Entry.Fact).Font(StratumMenuStyle::Font(TEXT("Regular"), 18)).ColorAndOpacity(StratumMenuStyle::Accent)
			]
		];
	}
	if (Entry.bNote)
	{
		return SNew(SBox).Padding(FMargin(18.f, 4.f))
		[
			SNew(STextBlock).Text(Entry.Label).Font(StratumMenuStyle::Font(TEXT("Regular"), 20)).ColorAndOpacity(StratumMenuStyle::Text).AutoWrapText(true)
		];
	}
	if (Entry.IsHeading())
	{
		return SNew(SBox).HeightOverride(52.f).VAlign(VAlign_Bottom).Padding(FMargin(18.f, 0.f, 0.f, 6.f))
		[
			SNew(STextBlock).Text(Entry.Label).Font(StratumMenuStyle::Font(TEXT("Regular"), 13)).ColorAndOpacity(StratumMenuStyle::Accent)
		];
	}

	FRow& Row = Rows.AddDefaulted_GetRef();
	Row.Entry = Index;
	const TSharedPtr<FStratumMenuModel> Shared = Model;
	if (Entry.IsOption())
	{
		Row.Value = SNew(SBox).WidthOverride(330.f)[MakeValue(Index)];
	}
	const TSharedRef<SWidget> Value = Row.Value.IsValid() ? Row.Value.ToSharedRef() : SNullWidget::NullWidget;

	SAssignNew(Row.Line, SBox).HeightOverride(50.f)
	[
		SNew(SBorder).BorderImage(&White).Padding(FMargin(0.f)).VAlign(VAlign_Fill)
		.BorderBackgroundColor_Lambda([Shared, Index] { return FSlateColor(Shared->IsMarked(Index) ? StratumMenuStyle::SelectedLine : FLinearColor::Transparent); })
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()
			[
				SNew(SBox).WidthOverride(6.f)
				[
					SNew(SImage).Image(&White)
					.ColorAndOpacity_Lambda([Shared, Index] { return FSlateColor(Shared->IsMarked(Index) ? StratumMenuStyle::Accent : FLinearColor::Transparent); })
				]
			]
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center).Padding(12.f, 0.f)
			[
				SNew(STextBlock).Font(StratumMenuStyle::Font(TEXT("Regular"), 20))
				.Text_Lambda([Shared, Index]
				{
					const FStratumMenuEntry& Shown = Shared->GetEntries()[Index];
					return Shared->IsConfirming(Index) ? Shown.Confirm : Shown.Label;
				})
				.ColorAndOpacity_Lambda([Shared, Index]
				{
					const FStratumMenuEntry& Shown = Shared->GetEntries()[Index];
					return FSlateColor(Shared->IsConfirming(Index) ? StratumMenuStyle::Accent
						: Shared->IsLocked() || (Shown.IsIdle && Shown.IsIdle()) ? StratumMenuStyle::DimText : StratumMenuStyle::Text);
				})
			]
			+ SHorizontalBox::Slot().AutoWidth()
			[
				Value
			]
		]
	];
	return Row.Line.ToSharedRef();
}

TSharedRef<SWidget> SStratumMenu::MakeValue(int32 Index)
{
	const TSharedPtr<FStratumMenuModel> Shared = Model;
	const auto Arrow = [Shared, Index](const FText& Sign)
	{
		return SNew(SBox).WidthOverride(44.f).HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(STextBlock).Text(Sign).Font(StratumMenuStyle::Font(TEXT("Bold"), 20))
			.ColorAndOpacity_Lambda([Shared, Index] { return FSlateColor(Shared->IsMarked(Index) ? StratumMenuStyle::Accent : StratumMenuStyle::DimText); })
		];
	};

	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth()[Arrow(LOCTEXT("Previous", "<"))]
		+ SHorizontalBox::Slot().FillWidth(1.f).HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(STextBlock).Font(StratumMenuStyle::Font(TEXT("Regular"), 20))
			.Text_Lambda([Shared, Index] { return Shared->GetEntries()[Index].GetValueText(); })
			.ColorAndOpacity_Lambda([Shared, Index]
			{
				const FStratumMenuEntry& Shown = Shared->GetEntries()[Index];
				return FSlateColor(Shown.IsIdle && Shown.IsIdle() ? StratumMenuStyle::DimText : StratumMenuStyle::Text);
			})
		]
		+ SHorizontalBox::Slot().AutoWidth()[Arrow(LOCTEXT("Next", ">"))];
}

const SStratumMenu::FRow* SStratumMenu::FindRow(const FVector2f& Absolute) const
{
	return Rows.FindByPredicate([&Absolute](const FRow& Row) { return Row.Line->GetTickSpaceGeometry().IsUnderLocation(Absolute); });
}

void SStratumMenu::Hover(const FVector2f& Absolute)
{
	if (Model->IsLocked())
	{
		// Not remembered either, so a hand that already points at an entry selects it as soon as that is possible.
		return;
	}
	const FRow* Row = FindRow(Absolute);
	const int32 Entry = Row ? Row->Entry : INDEX_NONE;
	if (Entry != Hovered)
	{
		Hovered = Entry;
		Model->Select(Entry);
	}
}

void SStratumMenu::Press(const FVector2f& Absolute)
{
	const FRow* Row = FindRow(Absolute);
	if (!Row)
	{
		return;
	}
	Model->Select(Row->Entry);

	// The left half of a value goes back, everything else goes on.
	if (Row->Value.IsValid())
	{
		const FGeometry& Value = Row->Value->GetTickSpaceGeometry();
		if (Value.IsUnderLocation(Absolute) && Value.AbsoluteToLocal(Absolute).X < Value.GetLocalSize().X * 0.5f)
		{
			Model->Change(-1);
			return;
		}
	}
	Model->Accept();
}

void SStratumMenu::PointAt(const FVector2D& Position)
{
	const FGeometry& Mine = GetTickSpaceGeometry();
	Pointer = FVector2f(Position) * FVector2f(Mine.GetLocalSize());
	Hover(FVector2f(Mine.LocalToAbsolute(Pointer.GetValue())));
}

void SStratumMenu::PressAt(const FVector2D& Position)
{
	const FGeometry& Mine = GetTickSpaceGeometry();
	Press(FVector2f(Mine.LocalToAbsolute(FVector2f(Position) * FVector2f(Mine.GetLocalSize()))));
}

void SStratumMenu::StopPointing()
{
	Pointer.Reset();
	Hovered = INDEX_NONE;
}

FReply SStratumMenu::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	Hover(FVector2f(MouseEvent.GetScreenSpacePosition()));
	return FReply::Handled();
}

FReply SStratumMenu::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		Press(FVector2f(MouseEvent.GetScreenSpacePosition()));
	}
	return FReply::Handled();
}

FReply SStratumMenu::OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	// Fast clicks through the values arrive as double clicks.
	return OnMouseButtonDown(MyGeometry, MouseEvent);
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
