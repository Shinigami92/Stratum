#include "World/StratumLooseThing.h"

#include "Components/StaticMeshComponent.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Player/StratumCharacterBase.h"
#include "TimerManager.h"
#include "World/StratumSound.h"

namespace
{
	/** How fast it comes to a hand that takes it from afar, and how long it needs at least. */
	constexpr double ComeSpeed = 700.0;
	constexpr double ShortestWay = 0.08;

	/** Held back by a wall further than this from where it should be, it slips out of the hand. */
	constexpr double MostPull = 55.0;
	constexpr double PullTime = 0.15;

	/** A jump of the player. It comes along then, without anything in its way. */
	constexpr double JumpDistance = 250.0;

	constexpr double MostHoldSpeed = 2500.0;
	constexpr double MostThrowSpeed = 1600.0;
	constexpr double MostSpin = 20.0;

	/** Hands slow down just before they let go. So the best part of this long counts. */
	constexpr double ThrowMemory = 0.12;
	constexpr int32 ThrowSteps = 3;

	/** Slower than this for a while, it has come to rest. */
	constexpr double StillSpeed = 5.0;
	constexpr double StillSpin = 0.4;
	constexpr double StillTime = 0.35;
	/** What still wobbles after this long is stopped. */
	constexpr double LongestWobble = 5.0;

	/** After such a fall one hears it only as something that arrives far below. */
	constexpr double DeepSpeed = 2400.0;
	/** From there it is gone. */
	constexpr double DeepFall = 15000.0;

	constexpr double QuietestHit = 45.0;
	constexpr double LoudestHit = 700.0;

	/** Nobody sees it from further away. */
	constexpr float SeenFrom = 6000.f;

	FVector GetSpin(const FQuat& From, const FQuat& To, double Seconds)
	{
		FQuat Turn = To * From.Inverse();
		Turn.EnforceShortestArcWith(FQuat::Identity);
		return Turn.ToRotationVector() / Seconds;
	}
}

AStratumLooseThing::AStratumLooseThing()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	// The physics take it to the hand in the same frame.
	PrimaryActorTick.TickGroup = TG_PrePhysics;

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	SetRootComponent(Mesh);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Mesh->SetCollisionObjectType(ECC_PhysicsBody);
	Mesh->SetCollisionResponseToAllChannels(ECR_Block);
	Mesh->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Mesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Mesh->CanCharacterStepUpOn = ECB_No;
	Mesh->SetGenerateOverlapEvents(false);
	Mesh->SetNotifyRigidBodyCollision(true);
	Mesh->BodyInstance.bUseCCD = true;
	Mesh->bAffectDistanceFieldLighting = false;
	Mesh->LDMaxDrawDistance = SeenFrom;

	Part = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Part"));
	Part->SetupAttachment(Mesh);
	Part->SetMobility(EComponentMobility::Movable);
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Part->bAffectDistanceFieldLighting = false;
	Part->LDMaxDrawDistance = SeenFrom;

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumLooseThing::BeginPlay()
{
	Super::BeginPlay();
	Mesh->SetMassOverrideInKg(NAME_None, Mass);
	Mesh->OnComponentHit.AddDynamic(this, &AStratumLooseThing::OnHit);
	// Shown for a moment, so that the look is ready before somebody first points at it
	Mesh->SetOverlayMaterial(FocusLook);
	Part->SetOverlayMaterial(FocusLook);
	// On a lift it rides along from the start. Everything has to be there before it can tell.
	GetWorldTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this, [this]
	{
		UpdateLook();
		if (State == EState::Rest)
		{
			Rest(FindBase());
		}
	}));
}

// --- Taking it --------------------------------------------------------------------

void AStratumLooseThing::AddFocus()
{
	++FocusCount;
	UpdateLook();
}

void AStratumLooseThing::RemoveFocus()
{
	--FocusCount;
	UpdateLook();
}

void AStratumLooseThing::UpdateLook()
{
	UMaterialInterface* Look = FocusCount > 0 && State != EState::Held ? FocusLook.Get() : nullptr;
	Mesh->SetOverlayMaterial(Look);
	Part->SetOverlayMaterial(Look);
}

void AStratumLooseThing::SetSimulated(bool bOn)
{
	if (bOn)
	{
		DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	}
	if (Mesh->IsSimulatingPhysics() != bOn)
	{
		Mesh->SetSimulatePhysics(bOn);
	}
	SetActorTickEnabled(bOn);
}

void AStratumLooseThing::WakeNeighbors() const
{
	const FBox Around = Mesh->Bounds.GetBox().ExpandBy(3.0);
	for (TActorIterator<AStratumLooseThing> It(GetWorld()); It; ++It)
	{
		if (*It != this && It->IsAtRest() && It->Mesh->Bounds.GetBox().Intersect(Around))
		{
			It->Wake();
		}
	}
}

void AStratumLooseThing::Wake(const FVector& Velocity)
{
	if (State != EState::Rest)
	{
		return;
	}
	State = EState::Loose;
	StillFor = LooseFor = 0.0;
	FellFrom = GetActorLocation().Z;
	SpeedBefore = Velocity;
	SetSimulated(true);
	Mesh->SetEnableGravity(true);
	Mesh->SetLinearDamping(0.05f);
	// More than in air, so that round things don't rock for ever
	Mesh->SetAngularDamping(1.2f);
	Mesh->SetPhysicsLinearVelocity(Velocity);
}

void AStratumLooseThing::Depend(bool bOn)
{
	// The controllers and the movement of the body come first, so it is where the hand is in this frame.
	APawn* Pawn = HolderPawn.Get();
	USceneComponent* Parent = Holder.IsValid() ? Holder->GetAttachParent() : nullptr;
	UActorComponent* Movement = Pawn ? Pawn->GetMovementComponent() : nullptr;
	if (bOn)
	{
		if (Pawn)
		{
			AddTickPrerequisiteActor(Pawn);
		}
		if (Movement)
		{
			AddTickPrerequisiteComponent(Movement);
		}
		if (Parent)
		{
			AddTickPrerequisiteComponent(Parent);
		}
		return;
	}
	if (Pawn)
	{
		RemoveTickPrerequisiteActor(Pawn);
	}
	if (Movement)
	{
		RemoveTickPrerequisiteComponent(Movement);
	}
	if (Parent)
	{
		RemoveTickPrerequisiteComponent(Parent);
	}
}

void AStratumLooseThing::BeginInteract(const FStratumInteraction& Interaction)
{
	const UStratumInteractorComponent* Hand = Cast<UStratumInteractorComponent>(Interaction.Source);
	if (State == EState::Gone || !Hand)
	{
		return;
	}
	const bool bFromOtherHand = State == EState::Held;
	Depend(false);
	Holder = Interaction.Source;
	HolderPawn = Interaction.Pawn;
	Depend(true);
	State = EState::Held;
	SetSimulated(true);
	Mesh->SetEnableGravity(false);
	Mesh->SetLinearDamping(0.f);
	Mesh->SetAngularDamping(0.f);
	Mesh->SetPhysicsMaxAngularVelocityInDegrees(7200.f);
	// Otherwise it is in the way of what the other hand points at.
	Mesh->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	ChooseHold(*Hand);
	LastGoal = GetGoal(*Hand, 0.f);
	Arrives = FMath::Max(FVector::Dist(LastGoal.GetLocation(), GetActorLocation()) / ComeSpeed, ShortestWay);
	BlockedFor = 0.0;
	Steps.Reset();
	UpdateLook();
	WakeNeighbors();
	Stratum::PlaySound(this, TEXT("Cloth"), GetActorLocation(), 0.35f, 1.1f, 1200.f, 2);
	Stratum::Track(this, bFromOtherHand ? TEXT("PassThing") : TEXT("TakeThing"), Stratum::GetLabel(this));
}

void AStratumLooseThing::EndInteract(const FStratumInteraction& Interaction)
{
	// The other hand may have taken it in the meantime.
	if (State == EState::Held && Holder == Interaction.Source)
	{
		LetGo(true);
	}
}

void AStratumLooseThing::ChooseHold(const UStratumInteractorComponent& Hand)
{
	const FTransform Now = Mesh->GetComponentTransform();
	if (Hand.HandSide == 0.f)
	{
		// In front of the eyes and turned as it was, seen from the player.
		const FQuat View(FRotator(0.0, HolderPawn->GetViewRotation().Yaw, 0.0));
		InHand.SetRotation(View.Inverse() * Now.GetRotation());
		return;
	}

	const FTransform Fist = Hand.GetFist();
	HangsAlong = FVector::ZeroVector;
	const FQuat Turn = bHangs ? GetHangingFist(Fist, Hand.HandSide, 0.f) : Fist.GetRotation();
	if (bThick)
	{
		InHand.SetRotation(Turn.Inverse() * Now.GetRotation());
		// In front of the palm, not in the middle of the bones
		const double Radius = Mesh->GetStaticMesh() ? Mesh->GetStaticMesh()->GetBounds().BoxExtent.GetMin() : 4.0;
		InHand.SetLocation(FVector(2.6, -Hand.HandSide * (Radius - 1.6), 0.4) - InHand.GetRotation().RotateVector(Grip));
		return;
	}

	// Taken the way it lies there, if the hand is at it. Whatever comes from afar comes with the right end up.
	const FVector Axis = Now.TransformVectorNoScale(Along);
	const bool bNear = FVector::DistSquared(Fist.GetLocation(), Now.TransformPosition(Grip)) < FMath::Square(35.0);
	Side = bNear && FVector::DotProduct(Axis, Turn.GetAxisZ()) < -0.25 ? -1.0 : 1.0;
	const FVector Thumb = Turn.GetAxisZ() * Side;
	FQuat Goal;
	if (Front.IsNearlyZero())
	{
		Goal = FQuat::FindBetweenNormals(Axis, Thumb) * Now.GetRotation();
	}
	else
	{
		Goal = FQuat(FRotationMatrix::MakeFromZX(Thumb, bHangs ? FVector::DownVector : Turn.GetAxisX())) * FQuat(FRotationMatrix::MakeFromZX(Along, Front)).Inverse();
	}
	InHand.SetRotation(Turn.Inverse() * Goal);
	InHand.SetLocation(-InHand.GetRotation().RotateVector(Grip));
}

FQuat AStratumLooseThing::GetHangingFist(const FTransform& Fist, double HandSide, float DeltaSeconds)
{
	constexpr float TurnRate = 14.f;
	const FQuat Turn = Fist.GetRotation();
	// The more the thumb points up, the more the hand turns until its back is up, as anybody reaches for the handle of a bucket.
	const FVector Level = Turn.GetAxisZ() * FVector(1.0, 1.0, 0.0);
	const FVector Over = (Turn.GetAxisY() * -HandSide * FVector(1.0, 1.0, 0.0)).GetSafeNormal();
	const FVector Wanted = (Level + Over * (1.0 - Level.Size())).GetSafeNormal(UE_SMALL_NUMBER, HangsAlong.IsZero() ? FVector::ForwardVector : HangsAlong);
	HangsAlong = HangsAlong.IsZero() ? Wanted : FMath::VInterpTo(HangsAlong, Wanted, DeltaSeconds, TurnRate).GetSafeNormal2D(UE_SMALL_NUMBER, Wanted);
	return FQuat::FindBetweenNormals(Turn.GetAxisZ(), HangsAlong) * Turn;
}

FTransform AStratumLooseThing::GetGoal(const UStratumInteractorComponent& Hand, float DeltaSeconds)
{
	if (Hand.HandSide == 0.f)
	{
		const FRotator View = HolderPawn->GetViewRotation();
		const FQuat Turn = FQuat(FRotator(0.0, View.Yaw, 0.0)) * InHand.GetRotation();
		const FVector Middle = Hand.GetComponentLocation() + View.RotateVector(FVector(Hand.CarryDistance, 0.0, -Hand.CarryBelow));
		const FVector Center = Mesh->GetStaticMesh() ? Mesh->GetStaticMesh()->GetBounds().Origin : FVector::ZeroVector;
		return FTransform(Turn, Middle - Turn.RotateVector(Center), GetActorScale3D());
	}

	FTransform Fist = Hand.GetFist();
	if (bHangs)
	{
		Fist.SetRotation(GetHangingFist(Fist, Hand.HandSide, DeltaSeconds));
		const FQuat Turn = FQuat(FRotationMatrix::MakeFromZX(HangsAlong * Side, FVector::DownVector)) * FQuat(FRotationMatrix::MakeFromZX(Along, Front)).Inverse();
		InHand.SetRotation(Fist.GetRotation().Inverse() * Turn);
		InHand.SetLocation(-InHand.GetRotation().RotateVector(Grip));
	}
	FTransform Goal = InHand * Fist;
	Goal.SetScale3D(GetActorScale3D());
	return Goal;
}

bool AStratumLooseThing::GetGrip(const FStratumInteraction& Interaction, FStratumGrip& OutGrip) const
{
	const UStratumInteractorComponent* Hand = Cast<UStratumInteractorComponent>(Interaction.Source);
	if (State != EState::Held || Holder != Interaction.Source || Arrives > 0.0 || !Hand || Hand->HandSide == 0.f)
	{
		return false;
	}
	const FTransform Now(Mesh->GetComponentQuat(), Mesh->GetComponentLocation());
	const FTransform Fist = InHand.Inverse() * Now;
	OutGrip.Location = Fist.GetLocation();
	OutGrip.Axis = Fist.GetRotation().GetAxisZ();
	OutGrip.Rotation = Fist.GetRotation();
	OutGrip.bThick = bThick;
	return true;
}

// --- Moving -----------------------------------------------------------------------

void AStratumLooseThing::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (DeltaSeconds <= 0.f)
	{
		return;
	}
	if (State == EState::Held)
	{
		Follow(DeltaSeconds);
	}
	else if (State == EState::Loose)
	{
		Fall(DeltaSeconds);
	}
}

void AStratumLooseThing::Follow(float DeltaSeconds)
{
	const UStratumInteractorComponent* Hand = Cast<UStratumInteractorComponent>(Holder.Get());
	if (!Hand || !HolderPawn.IsValid())
	{
		LetGo(false);
		return;
	}
	if (!Mesh->GetVisibleFlag())
	{
		// The place it comes from is hidden by now, see AStratumLoadArea. But it is here.
		Mesh->SetVisibility(true, true);
	}

	const FTransform Goal = GetGoal(*Hand, DeltaSeconds);
	const FTransform Now = Mesh->GetComponentTransform();
	const double Off = FVector::Dist(Goal.GetLocation(), Now.GetLocation());
	if (FVector::Dist(Goal.GetLocation(), LastGoal.GetLocation()) > JumpDistance && Arrives <= 0.0)
	{
		LastGoal = Goal;
		Steps.Reset();
		SpeedBefore = FVector::ZeroVector;
		Mesh->SetWorldLocationAndRotation(Goal.GetLocation(), Goal.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);
		Mesh->SetPhysicsLinearVelocity(FVector::ZeroVector);
		Mesh->SetPhysicsAngularVelocityInRadians(FVector::ZeroVector);
		return;
	}

	Steps.Add({ (Goal.GetLocation() - LastGoal.GetLocation()) / DeltaSeconds, GetSpin(LastGoal.GetRotation(), Goal.GetRotation(), DeltaSeconds), DeltaSeconds });
	double Kept = 0.0;
	for (int32 Index = Steps.Num() - 1; Index >= 0; --Index)
	{
		Kept += Steps[Index].Seconds;
		if (Kept > ThrowMemory && Steps.Num() - Index > ThrowSteps)
		{
			Steps.RemoveAt(0, Index);
			break;
		}
	}
	LastGoal = Goal;

	const double Share = Arrives > DeltaSeconds ? DeltaSeconds / Arrives : 1.0;
	Arrives = FMath::Max(Arrives - DeltaSeconds, 0.0);
	BlockedFor = Arrives <= 0.0 && Off > MostPull ? BlockedFor + DeltaSeconds : 0.0;
	if (BlockedFor > PullTime)
	{
		LetGo(false);
		return;
	}

	// As fast as it takes to be there after this step of the physics. Whatever is in the way still stops it.
	const FVector Center = Now.InverseTransformPosition(Mesh->GetCenterOfMass());
	const FVector Velocity = (Goal.TransformPosition(Center) - Mesh->GetCenterOfMass()) * Share / DeltaSeconds;
	SpeedBefore = Velocity.GetClampedToMaxSize(MostHoldSpeed);
	Mesh->SetPhysicsLinearVelocity(SpeedBefore);
	Mesh->SetPhysicsAngularVelocityInRadians(GetSpin(Now.GetRotation(), Goal.GetRotation(), DeltaSeconds) * Share);
}

void AStratumLooseThing::LetGo(bool bThrow)
{
	FVector Velocity = FVector::ZeroVector;
	FVector Spin = FVector::ZeroVector;
	if (const UStratumInteractorComponent* Hand = Cast<UStratumInteractorComponent>(Holder.Get()); Hand && bThrow && Arrives <= 0.0)
	{
		// The fastest few frames in a row. A single one would be the noise of the tracking.
		for (int32 First = 0; First + ThrowSteps <= Steps.Num(); ++First)
		{
			FVector Way = FVector::ZeroVector;
			FVector Turn = FVector::ZeroVector;
			double Seconds = 0.0;
			for (int32 Index = First; Index < First + ThrowSteps; ++Index)
			{
				Way += Steps[Index].Velocity * Steps[Index].Seconds;
				Turn += Steps[Index].Spin * Steps[Index].Seconds;
				Seconds += Steps[Index].Seconds;
			}
			if (Way.SizeSquared() > Velocity.SizeSquared() * Seconds * Seconds)
			{
				Velocity = Way / Seconds;
				Spin = Turn / Seconds;
			}
		}
		const FVector Walk = HolderPawn.IsValid() ? HolderPawn->GetVelocity() : FVector::ZeroVector;
		Velocity = (Walk + (Velocity - Walk) * Hand->ThrowScale).GetClampedToMaxSize(MostThrowSpeed);
		Spin = Spin.GetClampedToMaxSize(MostSpin);
	}
	Depend(false);
	Holder.Reset();
	HolderPawn.Reset();
	State = EState::Rest;
	Mesh->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Wake(Velocity);
	Mesh->SetPhysicsAngularVelocityInRadians(Spin);
	UpdateLook();
	Stratum::Track(this, TEXT("DropThing"), FString::Printf(TEXT("%s %.1f"), *Stratum::GetLabel(this), Velocity.Size() / 100.0));
}

UPrimitiveComponent* AStratumLooseThing::FindBase() const
{
	const FBoxSphereBounds& Bounds = Mesh->Bounds;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumLoose), false, this);
	FHitResult Hit;
	const FCollisionObjectQueryParams Kinds = FCollisionObjectQueryParams(ECC_TO_BITFIELD(ECC_WorldStatic) | ECC_TO_BITFIELD(ECC_WorldDynamic));
	return GetWorld()->LineTraceSingleByObjectType(Hit, Bounds.Origin, Bounds.Origin - FVector(0.0, 0.0, Bounds.BoxExtent.Z + 10.0), Kinds, Params) ? Hit.GetComponent() : nullptr;
}

void AStratumLooseThing::Fall(float DeltaSeconds)
{
	LooseFor += DeltaSeconds;
	UPrimitiveComponent* Base = FindBase();
	const FVector BaseAt = Base ? Base->GetComponentLocation() : FVector::ZeroVector;
	const FVector Carried = Base && LastBase == Base ? (BaseAt - LastBaseAt) / DeltaSeconds : FVector::ZeroVector;
	LastBase = Base;
	LastBaseAt = BaseAt;

	SpeedBefore = Mesh->GetPhysicsLinearVelocity();
	const bool bStill = FVector::DistSquared(SpeedBefore, Carried) < FMath::Square(StillSpeed) && Mesh->GetPhysicsAngularVelocityInRadians().SizeSquared() < FMath::Square(StillSpin);
	StillFor = bStill ? StillFor + DeltaSeconds : 0.0;
	if (StillFor > StillTime || (LooseFor > LongestWobble && Base && FVector::Dist(SpeedBefore, Carried) < 10.0 * StillSpeed))
	{
		Rest(Base);
	}
	else if (FellFrom - GetActorLocation().Z > DeepFall)
	{
		Vanish();
	}
}

void AStratumLooseThing::Rest(UPrimitiveComponent* Base)
{
	State = EState::Rest;
	SetSimulated(false);
	if (Base && Base->Mobility == EComponentMobility::Movable)
	{
		// A lift takes it along.
		AttachToComponent(Base, FAttachmentTransformRules::KeepWorldTransform);
	}
}

void AStratumLooseThing::Vanish()
{
	Stratum::PlayDistant(*this, TEXT("Hit_Deep"), GetActorLocation(), 0.8f, FMath::FRandRange(0.92f, 1.08f), 40000.f);
	State = EState::Gone;
	SetSimulated(false);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetHiddenInGame(true, true);
	Stratum::Track(this, TEXT("LostThing"), Stratum::GetLabel(this));
}

void AStratumLooseThing::OnHit(UPrimitiveComponent* Own, AActor* Other, UPrimitiveComponent* OtherPart, FVector Impulse, const FHitResult& Hit)
{
	const double Time = GetWorld()->GetTimeSeconds();
	const double Pause = Time - LastHit;
	LastHit = Time;
	if (State != EState::Held && State != EState::Loose)
	{
		return;
	}
	// Only what goes against the surface makes a noise.
	const double Strength = FMath::Abs(FVector::DotProduct(SpeedBefore, Hit.ImpactNormal));
	if (AStratumLooseThing* Thing = Cast<AStratumLooseThing>(Other); Thing && Strength > QuietestHit)
	{
		Thing->Wake(0.5 * SpeedBefore.GetClampedToMaxSize(400.0));
	}
	// Whatever is pressed against a wall touches it in every frame.
	if (Strength < QuietestHit || Time - LastSound < 0.07 || (State == EState::Held && Pause < 0.12))
	{
		return;
	}
	LastSound = Time;
	if (State == EState::Loose && SpeedBefore.Size() > DeepSpeed)
	{
		Stratum::PlayDistant(*this, TEXT("Hit_Deep"), Hit.ImpactPoint, 1.f, FMath::FRandRange(0.92f, 1.08f), 40000.f);
		return;
	}
	const float Loud = FMath::Clamp((Strength - QuietestHit) / (LoudestHit - QuietestHit), 0.0, 1.0);
	Stratum::PlaySound(this, *HitSound.ToString(), Hit.ImpactPoint, FMath::Lerp(0.12f, 0.9f, FMath::Sqrt(Loud)), FMath::FRandRange(0.93f, 1.07f), 3500.f, 4);
	if (AStratumCharacterBase* Body = State == EState::Held ? Cast<AStratumCharacterBase>(HolderPawn.Get()) : nullptr)
	{
		Body->Feel(Holder.Get(), FMath::Lerp(0.15f, 0.7f, Loud), 0.04f);
	}
}
