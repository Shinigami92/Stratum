#include "World/StratumLooseStack.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Interaction/StratumOutlineComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Player/StratumCharacterBase.h"
#include "TimerManager.h"
#include "World/StratumLoadArea.h"
#include "World/StratumLooseThing.h"
#include "World/StratumSound.h"

namespace StratumLooseStack
{
	/** Pieces with less than this between them hold each other. */
	constexpr double Touching = 0.8;

	/** Slower than this for a while, all of it has come to rest. */
	constexpr double StillSpeed = 4.0;
	constexpr double StillSpin = 0.5;
	constexpr double StillTime = 0.4;
	/** What still wobbles after this long is stopped. */
	constexpr double LongestWobble = 6.0;
	constexpr double WobbleSpeed = 25.0;

	/** So far below the actor a piece is gone. */
	constexpr double DeepFall = 2500.0;

	/** Of the speed of what hits it, a piece gets this share right away. The rest comes from the physics. */
	constexpr double HitShare = 0.6;
	/** So hard somebody without a hand pulls out a piece that carries others: nobody can be careful with a key. What it carries comes along, what is below it only gets a little of it. */
	constexpr double YankSpeed = 125.0;
	constexpr double YankBelow = 25.0;

	constexpr double QuietestHit = 28.0;
	constexpr double LoudestHit = 320.0;
	/** Many pieces land at once. More sounds than this don't get louder, only denser. */
	constexpr double SoundPause = 0.028;

	constexpr double WatchFrom = 300.0;
	constexpr float WatchEvery = 0.25f;

	/** A hand, from behind the fist to the tips of the fingers. The fist is where the hand is. */
	constexpr float FistRadius = 4.4f;
	constexpr float FistHalfLength = 8.5f;
	constexpr double FistAhead = 3.5;
	/** Slower than this it only lies against a piece. */
	constexpr double LeastTouch = 4.0;
	/** Further in one frame is a jump of the player. */
	constexpr double HandLeap = 60.0;

	/** The same as in UStratumInteractorComponent. */
	constexpr double GraspAhead = 6.0;

	constexpr float SeenFrom = 6000.f;

	template <typename Kind>
	int32 FindBody(const TArray<TObjectPtr<Kind>>& Bodies, const UPrimitiveComponent* Body)
	{
		return Body ? Bodies.IndexOfByPredicate([Body](const Kind* It) { return It == Body; }) : INDEX_NONE;
	}
}

AStratumLooseStack::AStratumLooseStack()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	// What pushes is where the hand is before the physics of the same frame.
	PrimaryActorTick.TickGroup = TG_PrePhysics;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Root->SetMobility(EComponentMobility::Movable);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumLooseStack::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (GetWorld() && !GetWorld()->IsGameWorld())
	{
		MakeBodies();
	}
}

void AStratumLooseStack::BeginPlay()
{
	Super::BeginPlay();
	MakeBodies();
	GetWorldTimerManager().SetTimer(WatchTimer, this, &AStratumLooseStack::Watch, StratumLooseStack::WatchEvery, true, FMath::FRand() * StratumLooseStack::WatchEvery);
}

void AStratumLooseStack::MakeBodies()
{
	for (UStaticMeshComponent* Body : Bodies)
	{
		if (Body)
		{
			Body->DestroyComponent();
		}
	}
	Bodies.Reset();
	Parts.Reset();
	NumAwake = 0;
	for (const FStratumStackPiece& Piece : Pieces)
	{
		UStaticMeshComponent* Body = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		Body->SetMobility(EComponentMobility::Movable);
		Body->SetStaticMesh(Piece.Mesh);
		Body->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Body->SetCollisionObjectType(ECC_PhysicsBody);
		Body->SetCollisionResponseToAllChannels(ECR_Block);
		Body->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		Body->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Body->CanCharacterStepUpOn = ECB_No;
		Body->SetGenerateOverlapEvents(false);
		Body->SetCanEverAffectNavigation(false);
		Body->SetNotifyRigidBodyCollision(true);
		Body->bAffectDistanceFieldLighting = false;
		Body->LDMaxDrawDistance = StratumLooseStack::SeenFrom;
		Body->SetupAttachment(Root);
		Body->SetRelativeTransform(Piece.Place);
		Body->RegisterComponent();
		Body->SetMassOverrideInKg(NAME_None, Piece.Mass);
		Body->SetLinearDamping(0.05f);
		Body->SetAngularDamping(1.0f);
		Body->OnComponentHit.AddDynamic(this, &AStratumLooseStack::OnHit);
		AStratumLoadArea::Include(*Body);
		Bodies.Add(Body);
		Parts.AddDefaulted_GetRef().Start = Body->GetComponentLocation();
	}
}

// --- What the others ask -----------------------------------------------------------

int32 AStratumLooseStack::GetNumMoved() const
{
	constexpr double Moved = 3.0;
	int32 Num = 0;
	for (int32 Index = 0; Index < Parts.Num(); ++Index)
	{
		Num += Parts[Index].State == EState::Gone || FVector::DistSquared(Parts[Index].Start, Bodies[Index]->GetComponentLocation()) > Moved * Moved;
	}
	return Num;
}

double AStratumLooseStack::GetReach() const
{
	double Most = 0.0;
	for (int32 Index = 0; Index < Parts.Num(); ++Index)
	{
		Most = Parts[Index].State == EState::Gone ? Most : FMath::Max(Most, FVector::Dist2D(GetActorLocation(), Bodies[Index]->Bounds.Origin));
	}
	return Most;
}

double AStratumLooseStack::GetTop() const
{
	double Top = -UE_BIG_NUMBER;
	for (int32 Index = 0; Index < Parts.Num(); ++Index)
	{
		Top = Parts[Index].State == EState::Gone ? Top : FMath::Max(Top, Bodies[Index]->Bounds.GetBox().Max.Z - GetActorLocation().Z);
	}
	return Top;
}

FVector AStratumLooseStack::GetHighest() const
{
	FVector Highest = GetActorLocation();
	for (int32 Index = 0; Index < Parts.Num(); ++Index)
	{
		if (Parts[Index].State != EState::Gone && Bodies[Index]->Bounds.Origin.Z > Highest.Z)
		{
			Highest = Bodies[Index]->Bounds.Origin;
		}
	}
	return Highest;
}

FVector AStratumLooseStack::GetMiddle() const
{
	constexpr double Share = 0.4;
	const double Wanted = GetActorLocation().Z + Share * GetTop();
	FVector Middle = GetActorLocation();
	double Least = UE_BIG_NUMBER;
	for (int32 Index = 0; Index < Parts.Num(); ++Index)
	{
		const double Off = Parts[Index].State == EState::Gone ? UE_BIG_NUMBER : FMath::Abs(Bodies[Index]->Bounds.Origin.Z - Wanted);
		if (Off < Least)
		{
			Least = Off;
			Middle = Bodies[Index]->Bounds.Origin;
		}
	}
	return Middle;
}

// --- Falling ----------------------------------------------------------------------

TArray<int32> AStratumLooseStack::Wake(int32 First)
{
	TArray<int32> Woken;
	TArray<int32> Open = { First };
	FBox Around(ForceInit);
	while (!Open.IsEmpty())
	{
		const int32 Index = Open.Pop(EAllowShrinking::No);
		if (Parts[Index].State != EState::Rest)
		{
			continue;
		}
		Parts[Index].State = EState::Loose;
		Parts[Index].StillFor = 0.0;
		Parts[Index].Speed = FVector::ZeroVector;
		++NumAwake;
		Woken.Add(Index);
		const FBox Box = Bodies[Index]->Bounds.GetBox().ExpandBy(StratumLooseStack::Touching);
		Around += Box;
		for (int32 Other = 0; Other < Parts.Num(); ++Other)
		{
			if (Parts[Other].State == EState::Rest && Bodies[Other]->Bounds.GetBox().Intersect(Box))
			{
				Open.Add(Other);
			}
		}
	}
	for (const int32 Index : Woken)
	{
		Bodies[Index]->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
		Bodies[Index]->SetSimulatePhysics(true);
	}
	if (!Woken.IsEmpty())
	{
		LooseFor = 0.0;
		SetActorTickEnabled(true);
		// What somebody has put on it
		for (TActorIterator<AStratumLooseThing> It(GetWorld()); It; ++It)
		{
			if (It->IsAtRest() && It->GetComponentsBoundingBox().Intersect(Around))
			{
				It->Wake();
			}
		}
	}
	return Woken;
}

void AStratumLooseStack::Push(int32 Index, const FVector& Velocity)
{
	Parts[Index].Speed = Velocity.GetClampedToMaxSize(MostSpeed);
	Bodies[Index]->SetPhysicsLinearVelocity(Parts[Index].Speed);
}

bool AStratumLooseStack::Knock(const UPrimitiveComponent& Part, const FVector& Velocity)
{
	const int32 Index = StratumLooseStack::FindBody(Bodies, &Part);
	if (Index == INDEX_NONE || Parts[Index].State != EState::Rest)
	{
		return false;
	}
	Wake(Index);
	Push(Index, Velocity * StratumLooseStack::HitShare);
	Stratum::Track(this, TEXT("KnockStack"), Stratum::GetLabel(this));
	return true;
}

void AStratumLooseStack::WakeAround(const FBox& Around)
{
	for (int32 Index = 0; Index < Parts.Num(); ++Index)
	{
		if (Parts[Index].State == EState::Rest && Bodies[Index]->Bounds.GetBox().Intersect(Around))
		{
			Wake(Index);
		}
	}
}

void AStratumLooseStack::Remove(int32 Index)
{
	NumAwake -= Parts[Index].State == EState::Loose;
	Parts[Index].State = EState::Gone;
	UStratumOutlineComponent::Show(*Bodies[Index], false);
	Bodies[Index]->SetSimulatePhysics(false);
	Bodies[Index]->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Bodies[Index]->SetHiddenInGame(true, true);
}

void AStratumLooseStack::Rest()
{
	for (int32 Index = 0; Index < Parts.Num(); ++Index)
	{
		if (Parts[Index].State == EState::Loose)
		{
			Parts[Index].State = EState::Rest;
			Bodies[Index]->SetSimulatePhysics(false);
		}
	}
	NumAwake = 0;
	Stratum::Track(this, TEXT("StackRests"), FString::Printf(TEXT("%s %d moved"), *Stratum::GetLabel(this), GetNumMoved()));
}

void AStratumLooseStack::UpdatePieces(float DeltaSeconds)
{
	if (NumAwake == 0)
	{
		return;
	}
	LooseFor += DeltaSeconds;
	bool bAllStill = true;
	bool bNoneFast = true;
	for (int32 Index = 0; Index < Parts.Num(); ++Index)
	{
		FPart& Part = Parts[Index];
		if (Part.State != EState::Loose)
		{
			continue;
		}
		UStaticMeshComponent* Body = Bodies[Index];
		if (GetActorLocation().Z - Body->GetComponentLocation().Z > StratumLooseStack::DeepFall)
		{
			Remove(Index);
			continue;
		}
		const FVector Speed = Body->GetPhysicsLinearVelocity();
		// Only to the side and up. Down it may fall as fast as it likes.
		const FVector Aside = FVector(Speed.X, Speed.Y, FMath::Max(Speed.Z, 0.0));
		Part.Speed = Speed;
		if (Aside.SizeSquared() > FMath::Square(double(MostSpeed)))
		{
			Part.Speed = Aside.GetSafeNormal() * MostSpeed + FVector(0.0, 0.0, FMath::Min(Speed.Z, 0.0));
			Body->SetPhysicsLinearVelocity(Part.Speed);
		}
		const bool bStill = Speed.SizeSquared() < FMath::Square(StratumLooseStack::StillSpeed) && Body->GetPhysicsAngularVelocityInRadians().SizeSquared() < FMath::Square(StratumLooseStack::StillSpin);
		Part.StillFor = bStill ? Part.StillFor + DeltaSeconds : 0.0;
		bAllStill &= Part.StillFor > StratumLooseStack::StillTime;
		bNoneFast &= Speed.SizeSquared() < FMath::Square(StratumLooseStack::WobbleSpeed);
	}
	// All at once: one that rests earlier would hang in the air when what is below it moves on.
	if (NumAwake > 0 && (bAllStill || (LooseFor > StratumLooseStack::LongestWobble && bNoneFast)))
	{
		Rest();
	}
}

void AStratumLooseStack::OnHit(UPrimitiveComponent* Own, AActor* Other, UPrimitiveComponent* OtherPart, FVector Impulse, const FHitResult& Hit)
{
	const int32 Index = StratumLooseStack::FindBody(Bodies, Own);
	if (Index == INDEX_NONE || Parts[Index].State != EState::Loose)
	{
		return;
	}
	const double Time = GetWorld()->GetTimeSeconds();
	if (const int32 Fist = StratumLooseStack::FindBody(Fists, OtherPart); Fist != INDEX_NONE)
	{
		AStratumCharacterBase* Player = Hands[Fist].Hand.IsValid() ? Cast<AStratumCharacterBase>(Hands[Fist].Hand->GetOwner()) : nullptr;
		if (Player && Time - LastFeel > 0.05)
		{
			LastFeel = Time;
			Player->Feel(Hands[Fist].Hand.Get(), static_cast<float>(FMath::Clamp(Hands[Fist].Velocity.Size() / 400.0, 0.08, 0.4)), 0.02f);
		}
		return;
	}
	// Only what goes against the surface makes a noise.
	const double Strength = FMath::Abs(FVector::DotProduct(Parts[Index].Speed, Hit.ImpactNormal));
	if (Strength < StratumLooseStack::QuietestHit)
	{
		return;
	}
	if (Other == this && OtherPart)
	{
		Knock(*OtherPart, Parts[Index].Speed);
	}
	else if (AStratumLooseThing* Thing = Cast<AStratumLooseThing>(Other); Thing && Thing->IsAtRest())
	{
		Thing->Wake(0.3 * Parts[Index].Speed);
	}
	if (Time - LastSound < StratumLooseStack::SoundPause)
	{
		return;
	}
	LastSound = Time;
	const float Loud = FMath::Clamp((Strength - StratumLooseStack::QuietestHit) / (StratumLooseStack::LoudestHit - StratumLooseStack::QuietestHit), 0.0, 1.0);
	// Small ones sound higher.
	const float Pitch = FMath::Clamp(FMath::Pow(0.05f / Pieces[Index].Mass, 0.12f), 0.85f, 1.25f) * FMath::FRandRange(0.92f, 1.08f);
	Stratum::PlaySound(this, *Pieces[Index].HitSound.ToString(), Hit.ImpactPoint, FMath::Lerp(0.08f, 0.6f, FMath::Sqrt(Loud)), Pitch, 2500.f, 4);
}

// --- Hands ------------------------------------------------------------------------

void AStratumLooseStack::Watch()
{
	const APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0);
	bWatched = false;
	if (Pawn && FVector::DistSquared(Pawn->GetActorLocation(), GetActorLocation()) < FMath::Square(StratumLooseStack::WatchFrom))
	{
		int32 Num = 0;
		TInlineComponentArray<UStratumInteractorComponent*> Found(Pawn);
		for (const UStratumInteractorComponent* Hand : Found)
		{
			if (Hand->HandSide == 0.f)
			{
				continue;
			}
			bWatched = true;
			if (!Hands.IsValidIndex(Num))
			{
				Hands.AddDefaulted();
				UCapsuleComponent* Fist = NewObject<UCapsuleComponent>(this, NAME_None, RF_Transient);
				Fist->SetMobility(EComponentMobility::Movable);
				Fist->InitCapsuleSize(StratumLooseStack::FistRadius, StratumLooseStack::FistHalfLength);
				Fist->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				// Nobody looks for things of this kind, so it is in the way of nothing but what is loose.
				Fist->SetCollisionObjectType(ECC_GameTraceChannel1);
				Fist->SetCollisionResponseToAllChannels(ECR_Ignore);
				Fist->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Block);
				Fist->SetGenerateOverlapEvents(false);
				Fist->SetCanEverAffectNavigation(false);
				Fist->CanCharacterStepUpOn = ECB_No;
				Fist->SetupAttachment(Root);
				Fist->RegisterComponent();
				Fists.Add(Fist);
			}
			Hands[Num++].Hand = Hand;
		}
	}
	if (bWatched)
	{
		SetActorTickEnabled(true);
	}
}

void AStratumLooseStack::UpdateHands(float DeltaSeconds)
{
	if (Hands.IsEmpty())
	{
		return;
	}
	FBox Around(ForceInit);
	for (int32 Index = 0; Index < Parts.Num(); ++Index)
	{
		if (Parts[Index].State != EState::Gone)
		{
			Around += Bodies[Index]->Bounds.GetBox();
		}
	}
	Around = Around.ExpandBy(30.0);
	for (int32 Number = 0; Number < Hands.Num(); ++Number)
	{
		FHand& Hand = Hands[Number];
		UCapsuleComponent* Fist = Fists[Number];
		const UStratumInteractorComponent* Source = bWatched ? Hand.Hand.Get() : nullptr;
		const FVector Location = Source ? Source->GetComponentLocation() + Source->GetForwardVector() * StratumLooseStack::FistAhead : FVector::ZeroVector;
		// What is in the hand already pushes by itself.
		const bool bThere = Source && !Source->GetHeldActor() && Around.IsInsideOrOn(Location);
		if (!bThere)
		{
			if (Hand.bThere)
			{
				Hand.bThere = false;
				Fist->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			}
			continue;
		}
		const FQuat Turn = FRotationMatrix::MakeFromZ(Source->GetForwardVector()).ToQuat();
		const FCollisionShape Shape = FCollisionShape::MakeCapsule(StratumLooseStack::FistRadius, StratumLooseStack::FistHalfLength);
		if (!Hand.bThere && GetWorld()->OverlapAnyTestByObjectType(Location, Turn, FCollisionObjectQueryParams(ECC_PhysicsBody), Shape))
		{
			// It has just let go of something. First it has to be clear of that, or it would kick it away.
			continue;
		}
		const bool bJumped = !Hand.bThere || FVector::DistSquared(Location, Hand.Location) > FMath::Square(StratumLooseStack::HandLeap);
		Hand.Velocity = bJumped || DeltaSeconds <= 0.f ? FVector::ZeroVector : (Location - Hand.Location) / DeltaSeconds;
		Hand.Location = Location;
		Hand.bThere = true;
		Fist->SetWorldLocationAndRotation(Location, Turn, false, nullptr, bJumped ? ETeleportType::TeleportPhysics : ETeleportType::None);
		if (!Fist->IsCollisionEnabled())
		{
			Fist->SetCollisionEnabled(ECollisionEnabled::PhysicsOnly);
		}
		if (Hand.Velocity.SizeSquared() < FMath::Square(StratumLooseStack::LeastTouch))
		{
			continue;
		}
		const FBox Reached = FBox::BuildAABB(Location, FVector(StratumLooseStack::FistHalfLength + 1.0));
		for (int32 Index = 0; Index < Parts.Num(); ++Index)
		{
			if (Parts[Index].State == EState::Rest && Bodies[Index]->Bounds.GetBox().Intersect(Reached) && Bodies[Index]->OverlapComponent(Location, Turn, Shape))
			{
				Wake(Index);
				Push(Index, Hand.Velocity);
				Stratum::Track(this, TEXT("PushStack"), Stratum::GetLabel(this));
			}
		}
		// What was taken out of it and put down again
		for (TActorIterator<AStratumLooseThing> It(GetWorld()); It; ++It)
		{
			if (It->GetOwner() == this && It->IsAtRest() && It->GetComponentsBoundingBox().Intersect(Reached))
			{
				const UPrimitiveComponent* Body = Cast<UPrimitiveComponent>(It->GetRootComponent());
				if (Body && Body->OverlapComponent(Location, Turn, Shape))
				{
					It->Wake(Hand.Velocity.GetClampedToMaxSize(MostSpeed));
				}
			}
		}
	}
}

void AStratumLooseStack::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (DeltaSeconds <= 0.f)
	{
		return;
	}
	UpdatePieces(DeltaSeconds);
	UpdateHands(DeltaSeconds);
	UpdateLook();
	if (NumAwake == 0 && FocusCount <= 0 && Taken.IsEmpty() && !bWatched)
	{
		SetActorTickEnabled(false);
	}
}

// --- Taking a piece ----------------------------------------------------------------

int32 AStratumLooseStack::FindPiece(const UStratumInteractorComponent& Hand) const
{
	const FVector Start = Hand.GetComponentLocation();
	const FVector Ahead = Hand.GetForwardVector();
	FVector There = Start + Ahead * StratumLooseStack::GraspAhead;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumStack), false, Hand.GetOwner());
	FHitResult Hit;
	if (GetWorld()->SweepSingleByChannel(Hit, Start, Start + Ahead * FMath::Max(Hand.Reach, Hand.FarReach), FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(Hand.Radius), Params))
	{
		if (const int32 Index = StratumLooseStack::FindBody(Bodies, Hit.GetComponent()); Index != INDEX_NONE)
		{
			return Index;
		}
		// A hand that is at the piece may point past it.
		There = Hand.HandSide == 0.f || Hit.Distance > Hand.Reach ? Hit.ImpactPoint : There;
	}
	int32 Best = INDEX_NONE;
	double BestDistance = UE_BIG_NUMBER;
	for (int32 Index = 0; Index < Parts.Num(); ++Index)
	{
		const double Distance = Parts[Index].State == EState::Gone ? UE_BIG_NUMBER : FVector::DistSquared(Bodies[Index]->Bounds.Origin, There);
		if (Distance < BestDistance)
		{
			Best = Index;
			BestDistance = Distance;
		}
	}
	return Best;
}

bool AStratumLooseStack::CanInteract(const FStratumInteraction& Interaction) const
{
	return Parts.ContainsByPredicate([](const FPart& Part) { return Part.State != EState::Gone; });
}

FStratumUse AStratumLooseStack::GetUse() const
{
	FStratumUse Use;
	Use.Kind = EStratumUse::Carry;
	return Use;
}

void AStratumLooseStack::AddFocus()
{
	++FocusCount;
	SetActorTickEnabled(true);
}

void AStratumLooseStack::RemoveFocus()
{
	--FocusCount;
	SetActorTickEnabled(true);
}

void AStratumLooseStack::UpdateLook()
{
	UStaticMeshComponent* Now = nullptr;
	const APawn* Pawn = FocusCount > 0 ? UGameplayStatics::GetPlayerPawn(this, 0) : nullptr;
	if (Pawn)
	{
		TInlineComponentArray<UStratumInteractorComponent*> Found(Pawn);
		for (const UStratumInteractorComponent* Hand : Found)
		{
			if (!Now && Hand->GetFocusedActor() == this && !Hand->GetHeldActor())
			{
				const int32 Index = FindPiece(*Hand);
				Now = Index == INDEX_NONE ? nullptr : Bodies[Index].Get();
			}
		}
	}
	if (Marked != Now)
	{
		if (Marked.IsValid())
		{
			UStratumOutlineComponent::Show(*Marked, false);
		}
		if (Now)
		{
			UStratumOutlineComponent::Show(*Now, true);
		}
		Marked = Now;
	}
}

void AStratumLooseStack::BeginInteract(const FStratumInteraction& Interaction)
{
	const UStratumInteractorComponent* Hand = Cast<UStratumInteractorComponent>(Interaction.Source);
	const int32 Index = Hand && Interaction.Pawn ? FindPiece(*Hand) : INDEX_NONE;
	if (Index == INDEX_NONE)
	{
		return;
	}
	const FTransform There = Bodies[Index]->GetComponentTransform();
	const FBox Box = Bodies[Index]->Bounds.GetBox();
	const FBox Upon = FBox(FVector(Box.Min.X, Box.Min.Y, Box.Max.Z - StratumLooseStack::Touching), Box.Max + FVector(0.0, 0.0, StratumLooseStack::Touching));
	const TArray<int32> Woken = Wake(Index);
	const bool bCarries = Woken.ContainsByPredicate([this, Index, &Box, &Upon](int32 Other)
	{
		const FBox There = Bodies[Other]->Bounds.GetBox();
		return Other != Index && There.GetCenter().Z > Box.Max.Z && There.Intersect(Upon);
	});
	Remove(Index);
	AStratumLooseThing* Thing = GetWorld()->SpawnActorDeferred<AStratumLooseThing>(AStratumLooseThing::StaticClass(), There, this, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (!Thing)
	{
		return;
	}
	Thing->Become(*Bodies[Index]->GetStaticMesh(), Pieces[Index].Mass, Pieces[Index].HitSound);
	Thing->Tags.Add(*FString::Printf(TEXT("Label=%s_%d"), *Stratum::GetLabel(this), Index));
#if WITH_EDITOR
	Thing->SetActorLabel(FString::Printf(TEXT("%s_%d"), *Stratum::GetLabel(this), Index));
#endif
	Thing->FinishSpawning(There);

	if (Hand->HandSide == 0.f && bCarries)
	{
		// What lies on top comes off alone. Anything else brings down what it carries, the higher that stands the faster.
		const double High = FMath::Max(GetTop() + GetActorLocation().Z - Box.Max.Z, 1.0);
		const FVector Towards = (Interaction.Source->GetComponentLocation() - There.GetLocation()).GetSafeNormal2D();
		for (const int32 Other : Woken)
		{
			if (Other != Index)
			{
				const double Up = (Bodies[Other]->Bounds.Origin.Z - Box.Max.Z) / High;
				Push(Other, Towards * (Up < 0.0 ? StratumLooseStack::YankBelow : StratumLooseStack::YankSpeed * FMath::Min(0.7 + 0.5 * Up, 1.2)));
			}
		}
	}
	Thing->BeginInteract(Interaction);
	Taken.Add({ Interaction.Source, Thing });
	LastTaken = Thing;
	// Whoever asks where the piece is waits for this actor, so this one waits for the piece.
	AddTickPrerequisiteActor(Thing);
	SetActorTickEnabled(true);
	Stratum::Track(this, TEXT("TakePiece"), Stratum::GetLabel(this));
}

void AStratumLooseStack::EndInteract(const FStratumInteraction& Interaction)
{
	for (int32 Index = Taken.Num() - 1; Index >= 0; --Index)
	{
		if (Taken[Index].Source == Interaction.Source)
		{
			if (AStratumLooseThing* Thing = Taken[Index].Thing.Get())
			{
				RemoveTickPrerequisiteActor(Thing);
				Thing->EndInteract(Interaction);
			}
			Taken.RemoveAt(Index);
		}
	}
}

bool AStratumLooseStack::GetGrip(const FStratumInteraction& Interaction, FStratumGrip& OutGrip) const
{
	const FTaken* Found = Taken.FindByPredicate([&Interaction](const FTaken& It) { return It.Source == Interaction.Source; });
	return Found && Found->Thing.IsValid() && Found->Thing->GetGrip(Interaction, OutGrip);
}
