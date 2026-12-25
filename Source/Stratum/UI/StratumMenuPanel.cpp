#include "UI/StratumMenuPanel.h"

#include "CollisionQueryParams.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Materials/MaterialInterface.h"
#include "MotionControllerComponent.h"
#include "UI/SStratumMenu.h"
#include "UObject/ConstructorHelpers.h"
#include "Widgets/Layout/SScaleBox.h"

namespace StratumMenuPanel
{
	/** Pixels per unit of the layout. About as fine as the headset can show at this distance. */
	constexpr float Sharpness = 4.f / 3.f;
	/** Width in the world at the full distance. One line of text is about 1.1 degrees high there. */
	constexpr float WorldWidth = 133.f;
	constexpr float FullDistance = 150.f;
	/** Closer than this the eyes can't focus on it comfortably. */
	constexpr float MinDistance = 50.f;
	constexpr float LeaveDistance = 350.f;
	constexpr float BeamThickness = 0.3f;
	/** A panel that follows waits until the view is this far off, in degrees, and comes back to within the second angle. */
	constexpr double FollowFrom = 32.0;
	constexpr double FollowTo = 4.0;
	/** Higher is faster. */
	constexpr double FollowSpeed = 4.0;
	/** The maps use a fixed exposure of 2 stops. The menu is drawn before that, so it has to be darker by as much. */
	constexpr float Brightness = 0.25f;

	/** Not at the feet or straight above, where nobody can look for long. */
	static FRotator LimitPitch(const FRotator& View)
	{
		return FRotator(FMath::Clamp(FRotator::NormalizeAxis(View.Pitch), -30.0, 30.0), View.Yaw, 0.0);
	}

	/** Optional: a material that ignores depth, so nothing can cut through the panel. */
	const TCHAR* const OnTopMaterial = TEXT("/Game/Stratum/UI/M_Menu.M_Menu");
	const TCHAR* const BeamMaterial = TEXT("/Game/Stratum/Greybox/M_Control.M_Control");

	static UMaterialInterface* LoadMaterial(const TCHAR* Path)
	{
		return LoadObject<UMaterialInterface>(nullptr, Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
}

AStratumMenuPanel::AStratumMenuPanel()
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));

	PrimaryActorTick.bCanEverTick = false;

	Panel = CreateDefaultSubobject<UWidgetComponent>(TEXT("Panel"));
	SetRootComponent(Panel);
	Panel->SetWidgetSpace(EWidgetSpace::World);
	Panel->SetDrawSize(FVector2D(SStratumMenu::Width, SStratumMenu::Height) * StratumMenuPanel::Sharpness);
	Panel->SetBlendMode(EWidgetBlendMode::Transparent);
	Panel->SetTintColorAndOpacity(FLinearColor(StratumMenuPanel::Brightness, StratumMenuPanel::Brightness, StratumMenuPanel::Brightness, 1.f));
	Panel->SetTickWhenOffscreen(true);
	Panel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Panel->SetCastShadow(false);

	const auto MakeBeam = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* Beam = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Beam->SetupAttachment(Panel);
		Beam->SetStaticMesh(Cylinder.Object);
		// The beam runs from the hand to the panel, so it is placed in the world and not on the panel.
		Beam->SetUsingAbsoluteLocation(true);
		Beam->SetUsingAbsoluteRotation(true);
		Beam->SetUsingAbsoluteScale(true);
		Beam->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Beam->SetCastShadow(false);
		Beam->bAffectDistanceFieldLighting = false;
		Beam->SetVisibility(false);
		return Beam;
	};
	LeftBeam = MakeBeam(TEXT("LeftBeam"));
	RightBeam = MakeBeam(TEXT("RightBeam"));
}

void AStratumMenuPanel::Show(const APlayerController& PC, const APawn& Body, const TSharedRef<SStratumMenu>& InMenu, bool bInFollow)
{
	using namespace StratumMenuPanel;

	Menu = InMenu;
	Player = &Body;
	bFollow = bInFollow;
	if (UMaterialInterface* Material = LoadMaterial(OnTopMaterial))
	{
		Panel->SetMaterial(0, Material);
	}
	Panel->SetSlateWidget(SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[InMenu]);

	UMaterialInterface* Glow = LoadMaterial(BeamMaterial);
	for (UStaticMeshComponent* Beam : { LeftBeam.Get(), RightBeam.Get() })
	{
		if (Glow)
		{
			Beam->SetMaterial(0, Glow);
		}
		Beam->SetCustomPrimitiveDataFloat(0, 0.3f);
	}

	TInlineComponentArray<UMotionControllerComponent*> Controllers(&Body);
	for (UMotionControllerComponent* Controller : Controllers)
	{
		// Others only tell where a controller points
		const bool bLeft = Controller->MotionSource == FName(TEXT("Left"));
		if (!bLeft && Controller->MotionSource != FName(TEXT("Right")))
		{
			continue;
		}
		FHand& Hand = bLeft ? Left : Right;
		Hand.Controller = Controller;
		Hand.Pointer = Controller;
		for (const TObjectPtr<USceneComponent>& Child : Controller->GetAttachChildren())
		{
			if (Cast<UStratumInteractorComponent>(Child))
			{
				Hand.Pointer = Child;
			}
		}
	}

	// Level and at eye height, wherever the head looks up or down.
	FVector Eyes;
	FRotator View;
	PC.GetPlayerViewPoint(Eyes, View);
	PlaceAt(Eyes, bFollow ? LimitPitch(View) : FRotator(0.0, View.Yaw, 0.0));

	// On a lift the panel rides along.
	USceneComponent* Floor = Cast<USceneComponent>(Body.GetMovementBaseObject());
	if (Floor && Floor->Mobility == EComponentMobility::Movable)
	{
		AttachToComponent(Floor, FAttachmentTransformRules::KeepWorldTransform);
	}
}

void AStratumMenuPanel::PlaceAt(const FVector& Eyes, const FRotator& Heading)
{
	using namespace StratumMenuPanel;

	PanelHeading = Heading;
	const FVector Up = FRotationMatrix(Heading).GetUnitAxis(EAxis::Z);
	const FVector Forward = Heading.Vector();
	const FVector Side = FRotationMatrix(Heading).GetUnitAxis(EAxis::Y);

	// Nine lines from the eyes through the panel. If one hits a wall, the panel moves closer and shrinks with the distance.
	const FVector2D Half(WorldWidth * 0.5, WorldWidth * 0.5 * SStratumMenu::Height / SStratumMenu::Width);
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumMenu), false, Player.Get());
	double Free = 1.0;
	for (int32 X = -1; X <= 1; ++X)
	{
		for (int32 Y = -1; Y <= 1; ++Y)
		{
			const FVector End = Eyes + Forward * FullDistance + Side * (Half.X * X) + Up * (Half.Y * Y);
			FHitResult Hit;
			if (GetWorld()->LineTraceSingleByChannel(Hit, Eyes, End, ECC_Visibility, Params))
			{
				Free = FMath::Min(Free, static_cast<double>(Hit.Time) - 0.05);
			}
		}
	}
	const double Distance = FMath::Max(Free * FullDistance, static_cast<double>(MinDistance));
	const double Scale = WorldWidth / Panel->GetDrawSize().X * Distance / FullDistance;
	SetActorTransform(FTransform((-Forward).Rotation(), Eyes + Forward * Distance, FVector(Scale)));
}

void AStratumMenuPanel::Follow(const FVector& Eyes, const FRotator& View)
{
	using namespace StratumMenuPanel;
	const FRotator Goal = LimitPitch(View);
	const FRotator Off = (Goal - PanelHeading).GetNormalized();
	bComing = FMath::Max(FMath::Abs(Off.Yaw), FMath::Abs(Off.Pitch) * 1.4) > (bComing ? FollowTo : FollowFrom);
	if (bComing)
	{
		PlaceAt(Eyes, PanelHeading + Off * FMath::Min(1.0, FollowSpeed * GetWorld()->GetDeltaSeconds()));
	}
}

void AStratumMenuPanel::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	Panel->SetSlateWidget(nullptr);
	Menu.Reset();
	Super::EndPlay(EndPlayReason);
}

bool AStratumMenuPanel::FindAim(const FVector& Start, const FVector& Direction, FVector2D& OutAim, double& OutDistance) const
{
	const FVector Normal = Panel->GetForwardVector();
	const double Towards = -FVector::DotProduct(Direction, Normal);
	if (Towards < 0.05)
	{
		return false;
	}
	OutDistance = FVector::DotProduct(Start - Panel->GetComponentLocation(), Normal) / Towards;
	if (OutDistance < 0.0)
	{
		return false;
	}

	// Seen from the front, the panel's Y axis points to the left.
	const FVector Local = Panel->GetComponentTransform().InverseTransformPosition(Start + Direction * OutDistance);
	OutAim = FVector2D(0.5, 0.5) - FVector2D(Local.Y, Local.Z) / Panel->GetDrawSize();
	return true;
}

void AStratumMenuPanel::UpdateHand(FHand& Hand, UStaticMeshComponent& Beam)
{
	Hand.Aim.Reset();
	Hand.WideAim.Reset();
	const UMotionControllerComponent* Controller = Hand.Controller.Get();
	FVector2D Aim;
	double Distance = 0.0;
	const USceneComponent* Pointer = Hand.Pointer.Get();
	if (Controller && Pointer && Controller->IsTracked() && FindAim(Pointer->GetComponentLocation(), Pointer->GetForwardVector(), Aim, Distance))
	{
		Hand.WideAim = Aim;
		if (Aim.X >= 0.0 && Aim.X <= 1.0 && Aim.Y >= 0.0 && Aim.Y <= 1.0)
		{
			Hand.Aim = Aim;
		}
		// The engine's cylinder is 100 cm long and wide and stands on its Z axis.
		const FVector Direction = Pointer->GetForwardVector();
		const double Thickness = StratumMenuPanel::BeamThickness / 100.0;
		Beam.SetWorldTransform(FTransform(FRotationMatrix::MakeFromZ(Direction).ToQuat(), Pointer->GetComponentLocation() + Direction * Distance * 0.5,
			FVector(Thickness, Thickness, Distance / 100.0)));
	}
	Beam.SetVisibility(Hand.Aim.IsSet());
}

bool AStratumMenuPanel::UpdatePointing(const APlayerController& PC)
{
	FVector Eyes;
	FRotator View;
	PC.GetPlayerViewPoint(Eyes, View);
	if (bFollow)
	{
		Follow(Eyes, View);
	}
	UpdateHand(Left, *LeftBeam);
	UpdateHand(Right, *RightBeam);

	// The hand that pulls a slider keeps it, wherever it points meanwhile.
	const bool bPulls = Menu.IsValid() && Menu->IsDragging();
	if (!bPulls && !(bLeftLeads ? Left : Right).Aim.IsSet())
	{
		bLeftLeads = Left.Aim.IsSet();
	}
	const FHand& Lead = bLeftLeads ? Left : Right;
	if (Menu.IsValid())
	{
		if (bPulls && Lead.WideAim.IsSet())
		{
			Menu->PointAt(Lead.WideAim.GetValue());
		}
		else if (Lead.Aim.IsSet())
		{
			Menu->PointAt(Lead.Aim.GetValue());
		}
		else
		{
			Menu->StopPointing();
		}
	}

	return FVector::Dist(Eyes, GetActorLocation()) < StratumMenuPanel::LeaveDistance;
}

bool AStratumMenuPanel::Press(bool bLeft)
{
	const FHand& Hand = bLeft ? Left : Right;
	if (!Menu.IsValid() || !Hand.Aim.IsSet())
	{
		return false;
	}
	Menu->Release();
	bLeftLeads = bLeft;
	Menu->PointAt(Hand.Aim.GetValue());
	Menu->PressAt(Hand.Aim.GetValue());
	return true;
}

void AStratumMenuPanel::Release(bool bLeft)
{
	if (Menu.IsValid() && bLeft == bLeftLeads)
	{
		Menu->Release();
	}
}
