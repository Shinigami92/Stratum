#include "UI/StratumMenuSurface.h"

#include "Containers/Ticker.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/App.h"
#include "MotionControllerComponent.h"
#include "Player/StratumCharacterBase.h"
#include "UI/SStratumMenu.h"
#include "UI/SStratumMenuShapes.h"
#include "UI/StratumMenuPanel.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"

namespace
{
	/** On the screen, with a mouse cursor. Keys still go to the game, where the menu listens. */
	class FStratumMenuScreen : public IStratumMenuSurface
	{
	public:
		virtual const TCHAR* GetName() const override { return TEXT("Screen"); }

		virtual void Open(APlayerController& PC, const AStratumCharacterBase& Body, const TSharedRef<SStratumMenu>& Menu, bool bFollow) override
		{
			UGameViewportClient* Viewport = PC.GetWorld()->GetGameViewport();
			if (!Viewport)
			{
				return;
			}
			Content = SNew(SOverlay)
				.Visibility(EVisibility::SelfHitTestInvisible)
				+ SOverlay::Slot()
				[
					SNew(SStratumGlow).Stops_Static(&FStratumMenuScreen::GetDarkSide, TWeakPtr<SStratumMenu>(Menu))
				]
				+ SOverlay::Slot()
				[
					SNew(SVerticalBox)
					.Visibility(EVisibility::SelfHitTestInvisible)
					+ SVerticalBox::Slot().FillHeight(0.05f)
					+ SVerticalBox::Slot().FillHeight(0.9f)
					[
						// At the left edge, always in the same place: beside it one sees what a setting does.
						SNew(SHorizontalBox)
						.Visibility(EVisibility::SelfHitTestInvisible)
						+ SHorizontalBox::Slot().FillWidth(0.03f)
						+ SHorizontalBox::Slot().FillWidth(0.94f)
						[
							SNew(SScaleBox).Stretch(EStretch::ScaleToFit).HAlign(Menu->IsCard() ? HAlign_Center : HAlign_Left).Visibility(EVisibility::SelfHitTestInvisible)[Menu]
						]
						+ SHorizontalBox::Slot().FillWidth(0.03f)
					]
					+ SVerticalBox::Slot().FillHeight(0.05f)
				];
			Viewport->AddViewportWidgetContent(Content.ToSharedRef(), 100);
			Shown = Menu;

			bHadCursor = PC.ShouldShowMouseCursor();
			PC.SetShowMouseCursor(true);
			PC.SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
		}

		virtual void Close(APlayerController& PC) override
		{
			if (!Content.IsValid())
			{
				return;
			}
			// The game already goes on while the last of the menu fades out. Only the window keeps it: whoever quits from the menu ends the game before the fade.
			Content->SetVisibility(EVisibility::HitTestInvisible);
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
				[Fading = TWeakPtr<SWidget>(Content), Viewport = TWeakObjectPtr<UGameViewportClient>(PC.GetWorld()->GetGameViewport())](float DeltaTime)
				{
					const TSharedPtr<SWidget> Old = Fading.Pin();
					if (!Old.IsValid())
					{
						return false;
					}
					const float Left = Old->GetRenderOpacity() - DeltaTime / SStratumMenu::FadeTime;
					Old->SetRenderOpacity(FMath::Max(Left, 0.f));
					if (Left <= 0.f && Viewport.IsValid())
					{
						Viewport->RemoveViewportWidgetContent(Old.ToSharedRef());
					}
					return Left > 0.f;
				}));
			Content.Reset();
			PC.SetShowMouseCursor(bHadCursor);
			PC.SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
		}

		virtual FBox2f GetFreeArea() const override
		{
			const TSharedPtr<SStratumMenu> Menu = Shown.Pin();
			if (!Content.IsValid() || !Menu.IsValid())
			{
				return FBox2f(ForceInit);
			}
			// Beside the soft edge
			const float Edge = Content->GetTickSpaceGeometry().AbsoluteToLocal(Menu->GetTickSpaceGeometry().LocalToAbsolute(FVector2f(SStratumMenu::ClearFrom, 0.f))).X;
			const FSlateRect All = Content->GetTickSpaceGeometry().GetLayoutBoundingRect();
			const FSlateRect Panel = Menu->GetTickSpaceGeometry().GetLayoutBoundingRect();
			const FVector2f Size = UE::Slate::CastToVector2f(All.GetSize());
			// Not before both were drawn once, and not if the window is too narrow.
			constexpr float Margin = 0.03f;
			const float Left = Size.X > 1.f ? Edge / Content->GetTickSpaceGeometry().GetLocalSize().X : 1.f;
			return Panel.Right > Panel.Left && Left < 0.85f ? FBox2f(FVector2f(Left, (Panel.Top - All.Top) / Size.Y), FVector2f(1.f - Margin, (Panel.Bottom - All.Top) / Size.Y)) : FBox2f(ForceInit);
		}

	private:
		/** The left side of the screen gets dark from the top to the bottom, with a soft edge behind the values. Behind the card at the end it is the whole screen. */
		static void GetDarkSide(const FGeometry& Mine, TArray<FSlateGradientStop>& Stops, TWeakPtr<SStratumMenu> Shown)
		{
			const TSharedPtr<SStratumMenu> Menu = Shown.Pin();
			if (!Menu.IsValid() || Menu->GetPaintSpaceGeometry().GetLocalSize().X < 1.f)
			{
				// Not drawn yet
				return;
			}
			// It is not a part of the menu, but fades with it.
			const float Seen = Menu->GetRenderOpacity();
			const auto Add = [&Stops, Seen](float X, const FLinearColor& Color) { Stops.Emplace(FVector2f(X, 0.f), Color.CopyWithNewOpacity(Color.A * Seen)); };
			if (Menu->IsCard())
			{
				Add(0.f, Menu->GetColors().GameShade);
				return;
			}
			constexpr int32 Steps = 12;
			for (int32 Step = 0; Step <= Steps; ++Step)
			{
				const float Part = static_cast<float>(Step) / Steps;
				const FVector2f Place(FMath::Lerp(SStratumMenu::SolidUntil, SStratumMenu::ClearFrom, Part), 0.f);
				// Both as they are painted. The other geometry also counts where the window lies on the desktop.
				Add(FVector2f(Mine.AbsoluteToLocal(Menu->GetPaintSpaceGeometry().LocalToAbsolute(Place))).X, Menu->GetColors().GetPanel(1.f - FMath::SmoothStep(0.f, 1.f, Part)));
			}
		}

		TSharedPtr<SWidget> Content;
		TWeakPtr<SStratumMenu> Shown;
		bool bHadCursor = false;
	};

	/** A panel in the world, with hands pointing at it. */
	class FStratumMenuWorld : public IStratumMenuSurface
	{
	public:
		virtual const TCHAR* GetName() const override { return TEXT("World"); }
		virtual bool HasHands() const override { return true; }

		/** On a ladder the hands carry the body, so they can't point at anything. */
		virtual bool CanOpen(const AStratumCharacterBase& Body) const override { return !Body.IsClimbing(); }

		virtual void Open(APlayerController& PC, const AStratumCharacterBase& Body, const TSharedRef<SStratumMenu>& Menu, bool bFollow) override
		{
			FActorSpawnParameters Params;
			Params.ObjectFlags |= RF_Transient;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			Panel = PC.GetWorld()->SpawnActor<AStratumMenuPanel>(Params);
			if (Panel.IsValid())
			{
				Panel->Show(PC, Body, Menu, bFollow);
			}
		}

		virtual void Close(APlayerController& PC) override
		{
			if (Panel.IsValid())
			{
				Panel->Destroy();
			}
			Panel.Reset();
		}

		virtual bool Tick(const APlayerController& PC) override { return Panel.IsValid() && Panel->UpdatePointing(PC); }
		virtual bool Press(bool bLeft) override { return Panel.IsValid() && Panel->Press(bLeft); }

		virtual void Release(bool bLeft) override
		{
			if (Panel.IsValid())
			{
				Panel->Release(bLeft);
			}
		}

	private:
		TWeakObjectPtr<AStratumMenuPanel> Panel;
	};
}

TSharedRef<IStratumMenuSurface> IStratumMenuSurface::Make(const AStratumCharacterBase& Body)
{
	if (Body.FindComponentByClass<UMotionControllerComponent>())
	{
		return MakeShared<FStratumMenuWorld>();
	}
	return MakeShared<FStratumMenuScreen>();
}
