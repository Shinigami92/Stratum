#include "Player/StratumHandComponent.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Player/StratumBodyComponent.h"
#include "Stratum.h"
#include "UObject/ConstructorHelpers.h"

namespace StratumHand
{
	/** Thumb, then index to little finger. Negative stretches the knuckle further back than the back of the hand, so the finger points up. */
	constexpr float Poses[][5] = {
		{ 0.35f, 0.20f, 0.28f, 0.34f, 0.40f },		// Rest
		{ 0.85f, -0.36f, 0.86f, 0.88f, 0.90f },		// Point
		{ 0.00f, 0.04f, 0.06f, 0.08f, 0.14f },		// Open
		{ 0.95f, 0.92f, 0.94f, 0.95f, 0.96f },		// Grip
		{ 0.90f, 0.88f, 0.92f, 0.93f, 0.95f },		// Lamp
		{ 0.80f, 0.58f, 0.64f, 0.57f, 0.40f },		// Knob
		{ 0.30f, 0.40f, 0.42f, 0.43f, 0.46f },		// Ball
	};

	/** Degrees at knuckle, middle and last joint of a fist. */
	constexpr float FistAngles[] = { 78.f, 98.f, 58.f };

	/** Lengths the meshes were made for, see build_kit_player.py. */
	constexpr float PartLengths[] = { 4.4f, 2.8f, 2.4f };

	/** How fast fingers follow. Quick enough that a grab feels immediate. */
	constexpr float FingerRate = 22.f;

	/** A finger of the right hand. The left one is mirrored in Y. */
	struct FFinger
	{
		FVector Knuckle;
		/** Where it points when it is straight. */
		FVector Direction;
		float Lengths[3];
		float Thickness;
	};

	const FFinger Fingers[] = {
		{ FVector(1.2, 3.1, 2.95), FVector(1.0, 0.0, 0.06), { 4.4f, 2.7f, 2.4f }, 1.f },
		{ FVector(1.6, 3.4, 0.95), FVector(1.0, 0.0, 0.0), { 4.8f, 3.0f, 2.5f }, 1.03f },
		{ FVector(1.1, 3.3, -1.05), FVector(1.0, 0.0, -0.05), { 4.4f, 2.8f, 2.5f }, 1.f },
		{ FVector(0.2, 2.9, -2.95), FVector(1.0, -0.02, -0.11), { 3.5f, 2.1f, 2.2f }, 0.88f },
	};

	/** The thumb has only two moving parts. Its first joint goes from next to the hand to across the fist. */
	const FVector ThumbKnuckle(-1.5, -0.4, 4.2);
	const FVector ThumbOpen(0.80, -0.30, 0.52);
	const FVector ThumbOpenBack(-0.50, -0.10, 0.85);
	const FVector ThumbClosed(0.55, -0.83, -0.05);
	const FVector ThumbClosedBack(-0.51, -0.37, 0.47);
	constexpr float ThumbLengths[] = { 3.4f, 3.0f };
	constexpr float ThumbThickness = 1.15f;
	constexpr float ThumbTipAngles[] = { 10.f, 52.f };

	/** The parts have their back on +Y. */
	FQuat Turn(FVector Direction, FVector Back, bool bLeft)
	{
		if (bLeft)
		{
			Direction.Y = -Direction.Y;
			Back.Y = -Back.Y;
		}
		return FQuat(FRotationMatrix::MakeFromXY(Direction, Back));
	}

	UStaticMesh* FindMesh(const TCHAR* Name)
	{
		// Quiet, because the game works without the gloves. Prepare() logs it once.
		const FString Path = FString::Printf(TEXT("/Game/Stratum/Greybox/%s.%s"), Name, Name);
		return StratumFindPlayerMesh(*Path);
	}
}

UStaticMesh* StratumFindPlayerMesh(const TCHAR* Path)
{
	// What a constructor finds can't be changed any more, and the scripts in Tools/Editor would crash when they build these meshes again
	FString Scripts;
	if (FParse::Value(FCommandLine::Get(), TEXT("Scripts="), Scripts))
	{
		return nullptr;
	}
	ConstructorHelpers::FObjectFinderOptional<UStaticMesh> Finder(Path, LOAD_Quiet | LOAD_NoWarn);
	return Finder.Get();
}

UStratumHandComponent::UStratumHandComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	PalmMeshes[0] = StratumHand::FindMesh(TEXT("SM_Player_Palm_L"));
	PalmMeshes[1] = StratumHand::FindMesh(TEXT("SM_Player_Palm_R"));
	FingerMeshes[0] = StratumHand::FindMesh(TEXT("SM_Player_Finger_A"));
	FingerMeshes[1] = StratumHand::FindMesh(TEXT("SM_Player_Finger_B"));
	FingerMeshes[2] = StratumHand::FindMesh(TEXT("SM_Player_Finger_C"));
	CuffMesh = StratumHand::FindMesh(TEXT("SM_Player_Cuff"));
	WristMesh = StratumHand::FindMesh(TEXT("SM_Player_Wrist"));
	for (int32 Finger = 0; Finger < FingerCount; ++Finger)
	{
		Bent[Finger] = StratumHand::Poses[0][Finger];
	}
}

FVector UStratumHandComponent::GetWrist(bool bLeftHand)
{
	return FVector(-8.2, bLeftHand ? -2.2 : 2.2, -0.2);
}

void UStratumHandComponent::BeginPlay()
{
	Super::BeginPlay();
	// Not when it is first seen, that would be a hitch in the middle of the game.
	Prepare();
}

bool UStratumHandComponent::Prepare()
{
	if (Palm || bFailed)
	{
		return Palm != nullptr;
	}
	if (!PalmMeshes[0] || !PalmMeshes[1] || !FingerMeshes[0] || !FingerMeshes[1] || !FingerMeshes[2] || !CuffMesh || !WristMesh)
	{
		UE_LOG(LogStratum, Warning, TEXT("The meshes of the gloves are missing, so the player has no hands. Run build_kit_player.py"));
		bFailed = true;
		return false;
	}

	// Separate components and not instances of one, because the late update of the hands in VR doesn't move instances.
	auto MakePart = [this](UStaticMesh* Mesh, USceneComponent* Parent)
	{
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(GetOwner(), NAME_None, RF_Transient);
		Part->SetupAttachment(Parent);
		Part->SetStaticMesh(Mesh);
		Part->SetCollisionProfileName(TEXT("NoCollision"));
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetCastShadow(false);
		Part->bReceivesDecals = false;
		// Whatever moves in there is drawn into the distance map of the scene again, every frame.
		Part->bAffectDistanceFieldLighting = false;
		Part->SetOnlyOwnerSee(true);
		Part->SetVisibility(false);
		return Part;
	};
	Palm = MakePart(PalmMeshes[bLeft ? 0 : 1], this);
	// The fingers use the bounds of the palm, which is cheaper. They have to fit in.
	Palm->BoundsScale = 2.5f;
	Palm->RegisterComponent();
	for (int32 Finger = 0; Finger < FingerCount; ++Finger)
	{
		for (int32 Joint = Finger == 0 ? 1 : 0; Joint < 3; ++Joint)
		{
			// The thumb is a first and a last part.
			UStaticMeshComponent* Part = MakePart(FingerMeshes[Finger == 0 && Joint == 1 ? 0 : Joint], Palm);
			Part->bUseAttachParentBound = true;
			Part->RegisterComponent();
			Parts.Add(Part);
		}
	}
	for (const bool bCuff : { true, false })
	{
		UStaticMeshComponent* Part = MakePart(bCuff ? CuffMesh : WristMesh, Palm);
		Part->bUseAttachParentBound = true;
		Part->RegisterComponent();
		(bCuff ? Cuff : Wrist) = Part;
	}
	UStratumBodyComponent::AddShadow(*Palm);
	for (UStaticMeshComponent* Part : Parts)
	{
		UStratumBodyComponent::AddShadow(*Part);
	}
	UStratumBodyComponent::AddShadow(*Cuff);
	UStratumBodyComponent::AddShadow(*Wrist);
	PlaceFingers();
	SetForearm(GetForwardVector());
	return true;
}

void UStratumHandComponent::SetForearm(const FVector& Direction)
{
	if (!Cuff || !Wrist)
	{
		return;
	}
	const FVector Along = GetComponentQuat().UnrotateVector(Direction).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	const FQuat Bend = FQuat::FindBetweenNormals(FVector::ForwardVector, Along);
	// Both sides share the meshes. Half a roll brings the back of the right hand to the back of the left one.
	const FQuat Side = bLeft ? FQuat(FVector::ForwardVector, UE_DOUBLE_PI) : FQuat::Identity;
	const FVector Location = GetWrist(bLeft);
	Cuff->SetRelativeLocationAndRotation(Location, Bend * Side);
	Wrist->SetRelativeLocationAndRotation(Location, FQuat::Slerp(FQuat::Identity, Bend, 0.5) * Side);
}

bool UStratumHandComponent::SetShown(bool bShow)
{
	bShow = bShow && Prepare();
	if (Palm && Palm->GetVisibleFlag() != bShow)
	{
		Palm->SetVisibility(bShow, true);
	}
	return bShow;
}

void UStratumHandComponent::SetOnlyOwnerSee(bool bOnly)
{
	if (Prepare())
	{
		Palm->SetOnlyOwnerSee(bOnly);
		for (UStaticMeshComponent* Part : Parts)
		{
			Part->SetOnlyOwnerSee(bOnly);
		}
		Cuff->SetOnlyOwnerSee(bOnly);
		Wrist->SetOnlyOwnerSee(bOnly);
	}
}

void UStratumHandComponent::UpdatePose(EStratumHandPose Pose, float DeltaSeconds)
{
	const float* Wanted = StratumHand::Poses[static_cast<int32>(Pose)];
	const float Keep = FMath::Exp(-StratumHand::FingerRate * DeltaSeconds);
	bool bMoved = false;
	for (int32 Finger = 0; Finger < FingerCount; ++Finger)
	{
		const float Off = Bent[Finger] - Wanted[Finger];
		if (Off != 0.f)
		{
			Bent[Finger] = FMath::Abs(Off) < 0.005f ? Wanted[Finger] : Wanted[Finger] + Off * Keep;
			bMoved = true;
		}
	}
	if (bMoved && Palm)
	{
		PlaceFingers();
	}
}

void UStratumHandComponent::PlaceFingers()
{
	using namespace StratumHand;
	const FVector Mirror(1.0, bLeft ? -1.0 : 1.0, 1.0);
	int32 Next = 0;

	// Puts one part behind the other. Each one bends away from the back of the hand.
	auto Place = [this, &Next](FTransform& Joint, float Angle, float Length, float MeshLength, float Thickness)
	{
		Joint.SetRotation(Joint.GetRotation() * FQuat(FVector::UpVector, FMath::DegreesToRadians(-Angle)));
		Parts[Next++]->SetRelativeTransform(FTransform(Joint.GetRotation(), Joint.GetLocation(), FVector(Length / MeshLength, Thickness, Thickness)));
		Joint.AddToTranslation(Joint.GetRotation().RotateVector(FVector(Length, 0.0, 0.0)));
	};

	FTransform Thumb(FQuat::Slerp(Turn(ThumbOpen, ThumbOpenBack, bLeft), Turn(ThumbClosed, ThumbClosedBack, bLeft), Bent[0]), ThumbKnuckle * Mirror);
	Place(Thumb, 0.f, ThumbLengths[0], PartLengths[0], ThumbThickness);
	Place(Thumb, FMath::Lerp(ThumbTipAngles[0], ThumbTipAngles[1], Bent[0]), ThumbLengths[1], PartLengths[2], ThumbThickness);

	for (int32 Index = 0; Index < UE_ARRAY_COUNT(Fingers); ++Index)
	{
		const FFinger& Finger = Fingers[Index];
		const float Amount = Bent[Index + 1];
		FTransform Joint(Turn(Finger.Direction, FVector::RightVector, bLeft), Finger.Knuckle * Mirror);
		for (int32 Part = 0; Part < 3; ++Part)
		{
			// Only the knuckle can go further back than straight.
			Place(Joint, FistAngles[Part] * (Part == 0 ? Amount : FMath::Max(Amount, 0.f)), Finger.Lengths[Part], PartLengths[Part], Finger.Thickness);
		}
	}
}
