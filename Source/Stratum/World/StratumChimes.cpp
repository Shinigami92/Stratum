#include "World/StratumChimes.h"

#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Stratum.h"
#include "World/StratumSound.h"

namespace
{
	/** Further away nobody sees or hears it. */
	constexpr double ChimesHeardFrom = 4500.0;
	/** Nothing hangs further to the side than this. */
	constexpr double ChimesMostLean = 1.2;
	/** cm/s with which two of them have to meet for a full tone. */
	constexpr double ChimesFullStrike = 55.0;
}

AStratumChimes::AStratumChimes()
{
	PrimaryActorTick.bCanEverTick = true;

	Top = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Top"));
	SetRootComponent(Top);
	const auto Prepare = [this](UStaticMeshComponent* Part)
	{
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetCollisionProfileName(TEXT("NoCollision"));
		Part->SetCastShadow(false);
		Part->bAffectDistanceFieldLighting = false;
		Part->LDMaxDrawDistance = ChimesHeardFrom;
	};
	Prepare(Top);
	Striker = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Striker"));
	Striker->SetupAttachment(Top);
	Prepare(Striker);
	for (int32 i = 0; i < MaxPipes; ++i)
	{
		UStaticMeshComponent* Pipe = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Pipe_%d"), i + 1));
		Pipe->SetupAttachment(Top);
		Prepare(Pipe);
		Pipes.Add(Pipe);
	}
	Reach = CreateDefaultSubobject<UBoxComponent>(TEXT("Reach"));
	Reach->SetupAttachment(Top);
	Reach->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Reach->SetCollisionResponseToAllChannels(ECR_Ignore);
	Reach->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Reach->SetGenerateOverlapEvents(false);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumChimes::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	PutMeshes();
}

void AStratumChimes::BeginPlay()
{
	Super::BeginPlay();
	PutMeshes();
}

void AStratumChimes::PutMeshes()
{
	constexpr double Gravity = 981.0;
	Hanging.Reset();
	double Longest = StrikesAt;
	const int32 Num = FMath::Min(PipeMeshes.Num(), MaxPipes);
	for (int32 i = 0; i < Pipes.Num(); ++i)
	{
		Pipes[i]->SetStaticMesh(i < Num ? PipeMeshes[i] : nullptr);
		if (i >= Num || !PipeMeshes[i])
		{
			continue;
		}
		FHanging& Pipe = Hanging.AddDefaulted_GetRef();
		const double Angle = UE_DOUBLE_TWO_PI * i / Num;
		Pipe.From = FVector(Ring * FMath::Cos(Angle), Ring * FMath::Sin(Angle), -Drop);
		Pipe.Begin = StringLength;
		Pipe.End = -PipeMeshes[i]->GetBoundingBox().Min.Z;
		Pipe.Radius = PipeRadius;
		// A rod that hangs from its end
		Pipe.Rate = FMath::Sqrt(1.5 * Gravity / FMath::Max(Pipe.End, 1.0));
		Pipes[i]->SetRelativeLocation(Pipe.From);
		Longest = FMath::Max(Longest, Pipe.End);
	}
	FHanging& Middle = Hanging.AddDefaulted_GetRef();
	Middle.From = FVector(0.0, 0.0, -Drop);
	Middle.Begin = StrikesAt - 1.0;
	Middle.End = Striker->GetStaticMesh() ? -Striker->GetStaticMesh()->GetBoundingBox().Min.Z : StrikesAt;
	Middle.Radius = StrikerRadius;
	Middle.Rate = FMath::Sqrt(1.2 * Gravity / FMath::Max(Middle.End, 1.0));
	Striker->SetRelativeLocation(Middle.From);
	Reach->SetRelativeLocation(FVector(0.0, 0.0, -Drop - 0.5 * Longest));
	Reach->SetBoxExtent(FVector(Ring + 5.0, Ring + 5.0, 0.5 * Longest + 4.0));
	Show();
}

FVector AStratumChimes::FHanging::GetPoint(double Below) const
{
	return From + FVector(Lean, -1.0).GetUnsafeNormal() * Below;
}

FStratumUse AStratumChimes::GetUse() const
{
	FStratumUse Use;
	Use.Kind = EStratumUse::Press;
	for (UStaticMeshComponent* Pipe : Pipes)
	{
		if (Pipe->GetStaticMesh())
		{
			Use.Parts.Add(Pipe);
		}
	}
	return Use;
}

void AStratumChimes::BeginInteract(const FStratumInteraction& Interaction)
{
	if (!Interaction.Source || Hanging.Num() < 2)
	{
		return;
	}
	const FTransform& There = GetActorTransform();
	const FVector Eye = There.InverseTransformPositionNoScale(Interaction.Source->GetComponentLocation());
	const FVector Way = There.InverseTransformVectorNoScale(Interaction.Source->GetForwardVector());
	int32 Best = 0;
	double BestDistance = UE_BIG_NUMBER;
	for (int32 i = 0; i < Hanging.Num() - 1; ++i)
	{
		FVector OnRay, OnPipe;
		FMath::SegmentDistToSegmentSafe(Eye, Eye + Way * 1000.0, Hanging[i].GetPoint(Hanging[i].Begin), Hanging[i].GetPoint(Hanging[i].End), OnRay, OnPipe);
		// Of two behind each other the closer one
		const double Distance = FVector::Dist(OnRay, OnPipe) + 0.15 * FVector::Dist(Eye, OnPipe);
		if (Distance < BestDistance)
		{
			Best = i;
			BestDistance = Distance;
		}
	}
	constexpr double Push = 85.0;
	const FVector2D Aside = FVector2D(Way).GetSafeNormal();
	Hanging[Best].Speed += Aside * (Push / Hanging[Best].End);
	Hanging.Last().Speed += Aside * (0.35 * Push / Hanging.Last().End);
	Sound(Best, 0.85);
}

void AStratumChimes::Sound(int32 Pipe, double Strength)
{
	/** Seconds. */
	constexpr double Shortest = 0.07;
	const double Now = GetWorld()->GetTimeSeconds();
	if (!Hanging.IsValidIndex(Pipe) || Strength < 0.05 || Now - Hanging[Pipe].LastTone < Shortest)
	{
		return;
	}
	Hanging[Pipe].LastTone = Now;
	LastStruck = Pipe;
	UE_LOG(LogStratum, Verbose, TEXT("Chime %d sounds, %.2f"), Pipe + 1, Strength);
	const FVector Where = GetActorTransform().TransformPositionNoScale(Hanging[Pipe].GetPoint(0.5 * Hanging[Pipe].End));
	Stratum::PlaySound(this, *FString::Printf(TEXT("%s_%d"), *ToneSound.ToString(), Pipe + 1), Where, Volume * static_cast<float>(FMath::Pow(FMath::Min(Strength, 1.0), 0.8)), 1.f, SoundRadius);
}

void AStratumChimes::FindTouches(double Seconds)
{
	const APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0);
	const FTransform& There = GetActorTransform();
	TArray<FTouch, TInlineAllocator<4>> Now;
	const auto Add = [&](const USceneComponent* Who, const FVector& Location, double Radius, double HalfLine)
	{
		FTouch& Touch = Now.AddDefaulted_GetRef();
		Touch.Who = Who;
		Touch.Location = There.InverseTransformPositionNoScale(Location);
		Touch.Radius = Radius;
		Touch.HalfLine = HalfLine;
		if (const FTouch* Before = Touches.FindByPredicate([Who](const FTouch& Other) { return Other.Who == Who; }))
		{
			// After a teleport it did not fly there
			constexpr double Fastest = 500.0;
			Touch.Velocity = ((Touch.Location - Before->Location) / FMath::Max(Seconds, 0.001)).GetClampedToMaxSize(Fastest);
		}
	};
	if (const ACharacter* Character = Cast<ACharacter>(Pawn))
	{
		// Narrower than what stops at walls: that is wider than any shoulder
		constexpr double Body = 0.62;
		const UCapsuleComponent* Capsule = Character->GetCapsuleComponent();
		const double Radius = Body * Capsule->GetScaledCapsuleRadius();
		Add(Capsule, Capsule->GetComponentLocation(), Radius, FMath::Max(Capsule->GetScaledCapsuleHalfHeight() - Radius, 0.0));
	}
	if (Pawn)
	{
		TInlineComponentArray<UStratumInteractorComponent*> Hands(Pawn);
		for (const UStratumInteractorComponent* Hand : Hands)
		{
			if (Hand->HandSide != 0.f)
			{
				constexpr double Fist = 7.0;
				Add(Hand, Hand->GetComponentLocation() + Hand->GetForwardVector() * 0.5 * Fist, Fist, 0.0);
			}
		}
	}
	Touches = Now;
}

void AStratumChimes::Meet(FHanging& It, int32 Pipe, const FTouch& Touch)
{
	const double Low = Touch.Location.Z - Touch.HalfLine;
	const double High = Touch.Location.Z + Touch.HalfLine;
	// The lowest part of it that is beside whoever is there: it gives way there most easily
	const double Below = FMath::Clamp(It.From.Z - (Touch.HalfLine > 0.0 ? FMath::Max(Low, It.From.Z - It.End) : Touch.Location.Z), It.Begin, It.End);
	const FVector Point = It.GetPoint(Below);
	const FVector Line(Touch.Location.X, Touch.Location.Y, FMath::Clamp(Point.Z, Low, High));
	const double Room = FMath::Square(Touch.Radius + It.Radius) - FMath::Square(Point.Z - Line.Z);
	const FVector2D Aside(Point - Line);
	if (Room <= 0.0 || Aside.SizeSquared() >= Room)
	{
		return;
	}
	const FVector2D Out = Aside.IsNearlyZero(0.01) ? FVector2D(1.0, 0.0) : Aside.GetSafeNormal();
	const double Faster = FVector2D::DotProduct(FVector2D(Touch.Velocity), Out) - FVector2D::DotProduct(It.Speed, Out) * Below;
	It.Lean += Out * ((FMath::Sqrt(Room) - Aside.Size()) / Below);
	if (Faster > 0.0)
	{
		if (!It.bTouched)
		{
			// Skin and cloth: softer than wood
			Sound(Pipe, FMath::Min(0.35 * Faster / ChimesFullStrike, 0.5));
		}
		It.Speed += Out * (Faster / Below);
	}
	It.bTouched = true;
}

void AStratumChimes::Knock(FHanging& A, int32 First, double WeightA, FHanging& B, int32 Second, double WeightB, double Below)
{
	const FVector2D Way(B.GetPoint(Below) - A.GetPoint(Below));
	const double Distance = Way.Size();
	const double Least = A.Radius + B.Radius;
	if (Distance >= Least || Distance < 0.001)
	{
		return;
	}
	constexpr double Bounce = 0.55;
	const FVector2D Out = Way / Distance;
	const double All = WeightA + WeightB;
	A.Lean -= Out * ((Least - Distance) * WeightB / All / Below);
	B.Lean += Out * ((Least - Distance) * WeightA / All / Below);
	const double Closing = FVector2D::DotProduct(A.Speed - B.Speed, Out);
	if (Closing > 0.0)
	{
		A.Speed -= Out * (Closing * (1.0 + Bounce) * WeightB / All);
		B.Speed += Out * (Closing * (1.0 + Bounce) * WeightA / All);
		const double Strength = Closing * Below / ChimesFullStrike;
		Sound(First, Strength);
		Sound(Second, First == INDEX_NONE ? Strength : 0.7 * Strength);
	}
}

void AStratumChimes::Blow(double Seconds)
{
	const int32 Num = Hanging.Num() - 1;
	NextGust -= Seconds;
	if (NextGust > 0.0 || Num < 2)
	{
		return;
	}
	NextGust = FMath::FRandRange(2.4, 6.0);
	// The long ones hang lower and are struck more often
	int32 To = FMath::Min(FMath::RandHelper(Num), FMath::RandHelper(Num));
	if (To == LastStruck)
	{
		To = (To + 1 + FMath::RandHelper(Num - 1)) % Num;
	}
	FHanging& Middle = Hanging.Last();
	const double Gap = Ring - StrikerRadius - PipeRadius;
	const FVector2D Way = FVector2D(Hanging[To].From).GetSafeNormal();
	Middle.Speed += Way * (Middle.Rate * Gap / StrikesAt * FMath::FRandRange(1.25, 2.3));
	for (FHanging& It : Hanging)
	{
		It.Speed += Way * FMath::FRandRange(0.0, 0.06);
	}
}

void AStratumChimes::Step(double Seconds)
{
	const int32 Num = Hanging.Num() - 1;
	for (int32 i = 0; i <= Num; ++i)
	{
		FHanging& It = Hanging[i];
		constexpr double Fade = 0.4;
		It.Speed -= It.Lean * (It.Rate * It.Rate * Seconds);
		It.Speed *= FMath::Exp(-Fade * Seconds);
		It.Lean += It.Speed * Seconds;
		It.bTouched &= !Touches.IsEmpty();
	}
	for (int32 i = 0; i < Num; ++i)
	{
		Knock(Hanging[Num], INDEX_NONE, 0.35, Hanging[i], i, 1.0, StrikesAt);
		for (int32 k = i + 1; k < Num; ++k)
		{
			Knock(Hanging[i], i, 1.0, Hanging[k], k, 1.0, 0.9 * FMath::Min(Hanging[i].End, Hanging[k].End));
		}
	}
	for (int32 i = 0; i <= Num; ++i)
	{
		FHanging& It = Hanging[i];
		const bool bBefore = It.bTouched;
		It.bTouched = false;
		for (const FTouch& Touch : Touches)
		{
			const bool bAlready = It.bTouched;
			It.bTouched = bBefore || bAlready;
			const FVector2D LeanBefore = It.Lean;
			Meet(It, i < Num ? i : INDEX_NONE, Touch);
			It.bTouched = bAlready || It.Lean != LeanBefore;
		}
		if (It.Lean.SizeSquared() > ChimesMostLean * ChimesMostLean)
		{
			It.Lean = It.Lean.GetSafeNormal() * ChimesMostLean;
			It.Speed = FVector2D::ZeroVector;
		}
	}
}

void AStratumChimes::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	const APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0);
	const bool bNear = Pawn && !IsHidden() && FVector::DistSquared(Pawn->GetActorLocation(), GetActorLocation()) < ChimesHeardFrom * ChimesHeardFrom;
	SetActorTickInterval(bNear ? 0.f : 0.5f);
	if (!bNear)
	{
		Touches.Reset();
		return;
	}
	constexpr double SwingStep = 1.0 / 200.0;
	const double Seconds = FMath::Min(double(DeltaSeconds), 0.1);
	FindTouches(Seconds);
	Blow(Seconds);
	const int32 Steps = FMath::Max(FMath::CeilToInt32(Seconds / SwingStep), 1);
	for (int32 i = 0; i < Steps; ++i)
	{
		Step(Seconds / Steps);
	}
	Show();
}

void AStratumChimes::Show()
{
	const auto Turn = [](UStaticMeshComponent* Part, const FHanging& It)
	{
		Part->SetRelativeRotation(FQuat::FindBetweenNormals(FVector::DownVector, FVector(It.Lean, -1.0).GetUnsafeNormal()));
	};
	for (int32 i = 0; i < Hanging.Num() - 1; ++i)
	{
		Turn(Pipes[i], Hanging[i]);
	}
	Turn(Striker, Hanging.Last());
}
