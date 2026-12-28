#include "UI/StratumMenuSurface.h"

#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "MotionControllerComponent.h"
#include "Player/StratumCharacterBase.h"
#include "Styling/CoreStyle.h"
#include "UI/SStratumMenu.h"
#include "UI/StratumMenuPanel.h"
#include "Widgets/Images/SImage.h"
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
					SNew(SImage).Image(FCoreStyle::Get().GetBrush("GenericWhiteBox")).ColorAndOpacity_Lambda([Menu] { return FSlateColor(Menu->NeedsPicture() ? FLinearColor::Transparent : Menu->GetColors().GameShade); }).Visibility(EVisibility::HitTestInvisible)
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
			if (UGameViewportClient* Viewport = PC.GetWorld()->GetGameViewport())
			{
				Viewport->RemoveViewportWidgetContent(Content.ToSharedRef());
			}
			Content.Reset();
			PC.SetShowMouseCursor(bHadCursor);
			PC.SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
		}

	private:
		TSharedPtr<SWidget> Content;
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
