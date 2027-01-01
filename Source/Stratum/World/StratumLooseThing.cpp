#include "World/StratumLooseThing.h"

#include "Components/StaticMeshComponent.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Interaction/StratumOutlineComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Player/StratumCharacterBase.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumLooseStack.h"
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

	/** A hand this close to it takes hold where it is. From further away the thing comes the way it is best held. */
	constexpr double AtHand = 18.0;
	/** Further from the handle than this, and closer to its body, a hand holds it by the body. */
	constexpr double BesideHandle = 8.0;
	/** Nobody holds a handle quite straight. */
	constexpr double AskewInFist = 12.0;
	/** How far a mug may be turned around its handle. Further, and it would be where the knuckles are. */
	constexpr double MostAround = 55.0;

	/** What hangs: how far its handle gives way in the fist to stay level, and how much of that the hand does. */
	constexpr double MostSlip = 45.0;
	constexpr double MostLean = 20.0;
	/** From the handle to the middle of its weight, and how fast the swinging dies down. */
	constexpr double HangLength = 22.0;
	constexpr double HangDrag = 1.9;
	constexpr double MostPullOfHand = 3000.0;

	/** Pushed slower than this by a hand, it only lies against something that stands. So one can put things on each other. */
	constexpr double GentlePush = 18.0;
	/** Of the speed of the hand, and per second of how far it has got ahead. */
	constexpr double PushAhead = 6.0;

	/** At most this far around the shortest way from one direction to the other. */
	FQuat TurnTowards(const FVector& From, const FVector& To, double MostDegrees)
	{
		FVector Axis;
		double Angle = 0.0;
		FQuat::FindBetweenVectors(From, To).ToAxisAndAngle(Axis, Angle);
		return FQuat(Axis, FMath::Min(Angle, FMath::DegreesToRadians(MostDegrees)));
	}

	FVector GetLongestAxis(const FVector& Half)
	{
		return Half.X >= FMath::Max(Half.Y, Half.Z) ? FVector::XAxisVector : Half.Y >= Half.Z ? FVector::YAxisVector : FVector::ZAxisVector;
	}

	/** So far one end of a long thing may always turn in one step of the physics, also into something solid. They push it out again, because the lid of a crate is thicker. */
	constexpr double LeastTurn = 1.0;

	/**
	 * How much of its turn a held thing can make in the next step, 0 to 1. The physics turn it where it is, all at once, and only then look for what is in the way of its movement.
	 * With few frames per second one end of something that lies on a thin lid would be below that by then, and hook into it from there, although the hand lifts it.
	 */
	double GetFreeTurn(const UStaticMeshComponent& Mesh, const FVector& Spin, double Seconds)
	{
		const UStaticMesh* Shape = Mesh.GetStaticMesh();
		const double Angle = Spin.Size() * Seconds;
		if (!Shape || Angle < UE_KINDA_SMALL_NUMBER)
		{
			return 1.0;
		}
		constexpr double Piece = UE_DOUBLE_PI / 36.0;
		const int32 Pieces = FMath::CeilToInt32(Angle / Piece);
		const FVector Axis = Spin.GetUnsafeNormal();
		const FBoxSphereBounds Bounds = Shape->GetBounds();
		const FVector Long = GetLongestAxis(Bounds.BoxExtent);
		const FVector Center = Mesh.GetCenterOfMass();
		const FVector Middle = Mesh.GetComponentTransform().TransformPosition(Bounds.Origin) - Center;
		const FVector End = Mesh.GetComponentTransform().TransformVector(Long * FVector::DotProduct(Bounds.BoxExtent, Long));
		const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumLoose), false, Mesh.GetOwner());
		FCollisionResponseParams Blocks(Mesh.GetCollisionResponseToChannels());
		// Other loose things are there to be pushed away
		Blocks.CollisionResponse.SetResponse(ECC_PhysicsBody, ECR_Ignore);
		for (int32 Index = 1; Index <= Pieces; ++Index)
		{
			// The line through the middle of it, from end to end, must not get into anything
			const FQuat Turn(Axis, Angle * Index / Pieces);
			FHitResult Hit;
			if (Mesh.GetWorld()->LineTraceSingleByChannel(Hit, Center + Turn.RotateVector(Middle - End), Center + Turn.RotateVector(Middle + End), Mesh.GetCollisionObjectType(), Params, Blocks))
			{
				return FMath::Min(FMath::Max(double(Index - 1) / Pieces, LeastTurn / FMath::Max(End.Size() * Angle, LeastTurn)), 1.0);
			}
		}
		return 1.0;
	}

	/** Nobody sees it from further away. */
	constexpr float SeenFrom = 6000.f;

	/** The dark patch below it: so far it reaches out, and from so far it is seen. Its mesh is 1 x 1 m. */
	constexpr double ContactOut = 5.0;
	constexpr float ContactSeenFrom = 1800.f;
	constexpr double ContactMesh = 100.0;
	constexpr float ContactEvery = 0.7f;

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

	Contact = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Contact"));
	Contact->SetupAttachment(Mesh);
	Contact->SetMobility(EComponentMobility::Movable);
	Contact->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Contact->SetCastShadow(false);
	Contact->bAffectDistanceFieldLighting = false;
	Contact->LDMaxDrawDistance = ContactSeenFrom;
	Contact->SetHiddenInGame(true);
	// In the editor it would lie around everywhere.
	Contact->SetRelativeScale3D(FVector(0.01));

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumLooseThing::BeginPlay()
{
	Super::BeginPlay();
	Mesh->SetMassOverrideInKg(NAME_None, Mass);
	Mesh->OnComponentHit.AddDynamic(this, &AStratumLooseThing::OnHit);
	// On a lift it rides along from the start. Everything has to be there before it can tell.
	GetWorldTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this, [this]
	{
		if (State == EState::Rest)
		{
			Rest(FindBase());
		}
	}));
	GetWorldTimerManager().SetTimer(ContactTimer, this, &AStratumLooseThing::WaitForContact, ContactEvery, true, FMath::FRand() * ContactEvery);
}

void AStratumLooseThing::Become(UStaticMesh& InMesh, float InMass, FName InHitSound)
{
	Mesh->SetStaticMesh(&InMesh);
	Mass = InMass;
	HitSound = InHitSound;
	// Something long is held like a stick, anything else like a stone.
	const FBoxSphereBounds Bounds = InMesh.GetBounds();
	const FVector Half = Bounds.BoxExtent;
	const double Long = Half.GetMax();
	const double Wide = Half.X + Half.Y + Half.Z - Long - Half.GetMin();
	Grip = Bounds.Origin;
	Along = GetLongestAxis(Half);
	bThick = Long < 2.0 * Wide;
	GripRange = bThick ? FVector2D::ZeroVector : FVector2D(-0.6, 0.6) * Long;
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
	const bool bEdge = FocusCount > 0 && State != EState::Held && State != EState::Gone;
	UStratumOutlineComponent::Show(*Mesh, bEdge);
	UStratumOutlineComponent::Show(*Part, bEdge);
}

FStratumUse AStratumLooseThing::GetUse() const
{
	FStratumUse Use;
	if (State == EState::Rest || State == EState::Loose)
	{
		Use.Kind = EStratumUse::Carry;
	}
	return Use;
}

void AStratumLooseThing::SetSimulated(bool bOn)
{
	if (bOn)
	{
		DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
		GetWorldTimerManager().ClearTimer(ContactTimer);
		Contact->SetHiddenInGame(true);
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
	for (TActorIterator<AStratumLooseStack> It(GetWorld()); It; ++It)
	{
		It->WakeAround(Mesh->Bounds.GetBox().ExpandBy(1.0));
	}
}

void AStratumLooseThing::Wake(const FVector& Velocity)
{
	if (State == EState::Rest)
	{
		Loosen(Velocity);
		WakeNeighbors();
	}
}

void AStratumLooseThing::Loosen(const FVector& Velocity)
{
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
	bHeldThick = bSwings = false;
	if (Hand.HandSide == 0.f)
	{
		// In front of the eyes and turned as it was, seen from the player.
		const FQuat View(FRotator(0.0, HolderPawn->GetViewRotation().Yaw, 0.0));
		InHand.SetRotation(View.Inverse() * Now.GetRotation());
		return;
	}

	const FTransform Fist = Hand.GetFist();
	const FQuat Turn = Fist.GetRotation();
	const FVector Thumb = Turn.GetAxisZ();
	const FVector Axis = Now.TransformVectorNoScale(Along);
	FVector Closest = Now.TransformPosition(Grip);
	const double Away = Mesh->GetClosestPointOnCollision(Fist.GetLocation(), Closest);
	const bool bNear = Away >= 0.0 && Away < AtHand;
	const FVector Handle = Grip + Along * (bNear ? FMath::Clamp(FVector::DotProduct(Now.InverseTransformPosition(Fist.GetLocation()) - Grip, Along), GripRange.X, GripRange.Y) : 0.0);
	const double BesideIt = FVector::Dist(Fist.GetLocation(), Now.TransformPosition(Handle));
	bHeldThick = bThick || (bNear && BesideIt > BesideHandle && BesideIt > Away + 4.0);
	bSwings = bHangs && !bHeldThick;

	if (bHeldThick)
	{
		// It stays turned as it is. Something small lies in the palm, of something large the part that the hand is at.
		constexpr double Small = 7.0;
		const FBoxSphereBounds Bounds = Mesh->GetStaticMesh() ? Mesh->GetStaticMesh()->GetBounds() : FBoxSphereBounds(FVector::ZeroVector, FVector(4.0), 4.0);
		const bool bSmall = Bounds.BoxExtent.GetMax() < Small;
		HoldAt = bSmall ? Bounds.Origin : Now.InverseTransformPosition(Closest);
		InHand.SetRotation(Turn.Inverse() * Now.GetRotation());
		// In front of the palm, not in the middle of the bones
		InHand.SetLocation(FVector(2.6, -Hand.HandSide * (bSmall ? Bounds.BoxExtent.GetMin() - 1.6 : -1.6), 0.4) - InHand.GetRotation().RotateVector(HoldAt * GetActorScale3D()));
		return;
	}

	HoldAt = Handle;
	// Taken the way it lies there, if the hand is at it. Whatever comes from afar comes with the right end up.
	Side = bNear && FVector::DotProduct(Axis, Thumb) < (bSwings ? 0.0 : -0.25) ? -1.0 : 1.0;
	if (bSwings)
	{
		HangsAlong = Axis * Side;
		Hangs = Now.TransformVectorNoScale(Front);
		HangSpeed = HandSpeed = HandPull = FVector::ZeroVector;
		HandAt = Fist.GetLocation();
		InHand = FTransform(Turn.Inverse() * Swing(Fist, 0.f));
		InHand.SetLocation(-InHand.GetRotation().RotateVector(HoldAt * GetActorScale3D()));
		return;
	}
	FQuat Goal;
	if (Front.IsNearlyZero())
	{
		Goal = TurnTowards(Axis, Thumb * Side, bNear ? FMath::Max(FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Axis, Thumb * Side), -1.0, 1.0))) - AskewInFist, 0.0) : 180.0) * Now.GetRotation();
	}
	else
	{
		const FQuat Best = FQuat(FRotationMatrix::MakeFromZX(Thumb * Side, Turn.GetAxisX())) * FQuat(FRotationMatrix::MakeFromZX(Along, Front)).Inverse();
		Goal = Best;
		if (bNear)
		{
			// Around the handle it stays as it is, as far as there is room for the hand.
			const FVector Is = FVector::VectorPlaneProject(FQuat::FindBetweenNormals(Axis, Thumb * Side).RotateVector(Now.TransformVectorNoScale(Front)), Thumb).GetSafeNormal();
			Goal = TurnTowards(Turn.GetAxisX(), Is, MostAround) * Best;
		}
	}
	InHand.SetRotation(Turn.Inverse() * Goal);
	InHand.SetLocation(-InHand.GetRotation().RotateVector(HoldAt * GetActorScale3D()));
}

FQuat AStratumLooseThing::Swing(const FTransform& Fist, float DeltaSeconds)
{
	// The handle lies in the fist, but it is loose in there: it stays as level as the fist allows, and the more upright that is, the more all of it tilts.
	constexpr double FlatEnough = 0.2;
	constexpr float TurnRate = 14.f;
	const FVector Thumb = Fist.GetUnitAxis(EAxis::Z) * Side;
	const FVector Flat = FVector::VectorPlaneProject(Thumb, FVector::UpVector);
	const FVector Level = (Flat.Size() > FlatEnough ? Flat : FVector::VectorPlaneProject(HangsAlong, FVector::UpVector)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	const FVector Wanted = TurnTowards(Thumb, Level, MostSlip).RotateVector(Thumb);
	HangsAlong = DeltaSeconds > 0.f ? FMath::VInterpTo(HangsAlong, Wanted, DeltaSeconds, TurnRate).GetSafeNormal(UE_SMALL_NUMBER, Wanted) : HangsAlong;

	if (DeltaSeconds > 0.f)
	{
		// A weight on a string, and the hand pulls at the string. The tracking trembles, so that is averaged over a moment.
		constexpr double Average = 0.04;
		constexpr double LongestStep = 0.012;
		const FVector Speed = (Fist.GetLocation() - HandAt) / DeltaSeconds;
		const bool bJumped = FVector::DistSquared(Fist.GetLocation(), HandAt) > FMath::Square(JumpDistance);
		const FVector Pull = bJumped ? FVector::ZeroVector : ((Speed - HandSpeed) / DeltaSeconds).GetClampedToMaxSize(MostPullOfHand);
		HandPull = FMath::Lerp(HandPull, Pull, 1.0 - FMath::Exp(-DeltaSeconds / Average));
		HandSpeed = bJumped ? FVector::ZeroVector : Speed;
		HandAt = Fist.GetLocation();
		const FVector Weight = FVector(0.0, 0.0, -981.0) - HandPull;
		const int32 Num = FMath::Clamp(FMath::CeilToInt32(DeltaSeconds / LongestStep), 1, 8);
		const double Step = DeltaSeconds / Num;
		for (int32 Index = 0; Index < Num; ++Index)
		{
			HangSpeed += FVector::VectorPlaneProject(Weight, Hangs) / HangLength * Step;
			HangSpeed *= FMath::Exp(-HangDrag * Step);
			Hangs = (Hangs + HangSpeed * Step).GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
			HangSpeed = FVector::VectorPlaneProject(HangSpeed, Hangs);
		}
	}
	const FVector Down = FVector::VectorPlaneProject(Hangs, HangsAlong).GetSafeNormal(UE_SMALL_NUMBER, FVector::VectorPlaneProject(FVector::DownVector, HangsAlong).GetSafeNormal(UE_SMALL_NUMBER, Fist.GetUnitAxis(EAxis::X)));
	return FQuat(FRotationMatrix::MakeFromZX(HangsAlong * Side, Down)) * FQuat(FRotationMatrix::MakeFromZX(Along, Front)).Inverse();
}

FTransform AStratumLooseThing::GetGoal(const UStratumInteractorComponent& Hand, float DeltaSeconds)
{
	if (Hand.HandSide == 0.f)
	{
		const FRotator View = HolderPawn->GetViewRotation();
		const FQuat Turn = FQuat(FRotator(0.0, View.Yaw, 0.0)) * InHand.GetRotation();
		const FVector Middle = Hand.GetComponentLocation() + View.RotateVector(FVector(Hand.CarryDistance, 0.0, -Hand.CarryBelow));
		const FVector Center = Mesh->GetStaticMesh() ? Mesh->GetStaticMesh()->GetBounds().Origin : FVector::ZeroVector;
		return FTransform(Turn, Middle - Turn.RotateVector(Center * GetActorScale3D()), GetActorScale3D());
	}

	const FTransform Fist = Hand.GetFist();
	if (bSwings)
	{
		InHand.SetRotation(Fist.GetRotation().Inverse() * Swing(Fist, DeltaSeconds));
		InHand.SetLocation(-InHand.GetRotation().RotateVector(HoldAt * GetActorScale3D()));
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
	if (bSwings)
	{
		// The wrist gives way as well.
		OutGrip.Rotation = TurnTowards(OutGrip.Axis * Side, HangsAlong, MostLean) * Fist.GetRotation();
		OutGrip.Axis = OutGrip.Rotation->GetAxisZ();
	}
	OutGrip.bThick = bHeldThick;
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
	const FVector Spin = GetSpin(Now.GetRotation(), Goal.GetRotation(), DeltaSeconds) * Share;
	Mesh->SetPhysicsAngularVelocityInRadians(Spin * GetFreeTurn(*Mesh, Spin, DeltaSeconds));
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
	Mesh->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	// Alone: what it is put down on stays where it is.
	Loosen(Velocity);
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
	if (LooseFor > 0.0)
	{
		// At the beginning WaitForContact does it.
		LayContact();
	}
}

void AStratumLooseThing::WaitForContact()
{
	const APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0);
	if (Pawn && Mesh->IsVisible() && FVector::DistSquared(Pawn->GetActorLocation(), GetActorLocation()) < FMath::Square(double(ContactSeenFrom)))
	{
		GetWorldTimerManager().ClearTimer(ContactTimer);
		LayContact();
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumLoose), false, this);
		const FVector Middle = Mesh->Bounds.Origin;
		// It may lie on another loose thing.
		if (!FindBase() && !GetWorld()->LineTraceSingleByObjectType(Hit, Middle, Middle - FVector(0.0, 0.0, Mesh->Bounds.BoxExtent.Z + 10.0), FCollisionObjectQueryParams(ECC_PhysicsBody), Params))
		{
			UE_LOG(LogStratum, Warning, TEXT("%s lies on nothing solid at %s"), *Stratum::GetLabel(this), *GetActorLocation().ToCompactString());
		}
	}
}

void AStratumLooseThing::LayContact()
{
	if (!Mesh->GetStaticMesh())
	{
		return;
	}
	const FTransform Now = Mesh->GetComponentTransform();
	const FBox Box = Mesh->GetStaticMesh()->GetBoundingBox();
	// Its longest side seen from above is the direction of the patch.
	FVector Longest = FVector::ForwardVector;
	double Long = 0.0;
	for (const FVector& Axis : { FVector::XAxisVector, FVector::YAxisVector, FVector::ZAxisVector })
	{
		const FVector Edge = Now.TransformVector(Axis * FVector::DotProduct(Box.GetSize(), Axis));
		if (Edge.Size2D() > Long)
		{
			Long = Edge.Size2D();
			Longest = Edge;
		}
	}
	const FQuat Turn(FVector::UpVector, FMath::Atan2(Longest.Y, Longest.X));
	FBox Around(ForceInit);
	for (int32 Corner = 0; Corner < 8; ++Corner)
	{
		const FVector Point(Corner & 1 ? Box.Max.X : Box.Min.X, Corner & 2 ? Box.Max.Y : Box.Min.Y, Corner & 4 ? Box.Max.Z : Box.Min.Z);
		Around += Turn.UnrotateVector(Now.TransformPosition(Point) - Now.GetLocation());
	}
	// A box around something turned reaches deeper than the thing itself, so this looks a bit further down.
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumLoose), false, this);
	const FCollisionObjectQueryParams Kinds = FCollisionObjectQueryParams(ECC_TO_BITFIELD(ECC_WorldStatic) | ECC_TO_BITFIELD(ECC_WorldDynamic));
	const FVector Middle = Around.GetCenter();
	const FVector Half = Around.GetExtent();
	constexpr double Up = 4.0;
	constexpr double Down = 2.5;
	constexpr double Flat = 0.97;
	constexpr double Above = 0.5;
	double Floor = 0.0;
	for (int32 Corner = 0; Corner < 4; ++Corner)
	{
		const FVector Point = Now.GetLocation() + Turn.RotateVector(FVector(Middle.X + (Corner & 1 ? 0.85 : -0.85) * Half.X, Middle.Y + (Corner & 2 ? 0.85 : -0.85) * Half.Y, Around.Min.Z));
		FHitResult Hit;
		if (!GetWorld()->LineTraceSingleByObjectType(Hit, Point + FVector(0.0, 0.0, Up), Point - FVector(0.0, 0.0, Down), Kinds, Params) || Hit.ImpactNormal.Z < Flat || Hit.bStartPenetrating
			|| (Corner > 0 && FMath::Abs(Hit.ImpactPoint.Z - Floor) > 0.5))
		{
			return;
		}
		Floor = Hit.ImpactPoint.Z;
	}
	if (!Contact->GetStaticMesh())
	{
		// Not in the constructor: every editor would hold the file, and its kit could not be built beside another one. It lies below crates everywhere, so it is loaded and in every package.
		Contact->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Stratum/Greybox/SM_Contact_Solid.SM_Contact_Solid")));
	}
	const FVector At = Now.GetLocation() + Turn.RotateVector(FVector(Middle.X, Middle.Y, 0.0));
	Contact->SetWorldLocationAndRotation(FVector(At.X, At.Y, Floor + Above), Turn);
	Contact->SetWorldScale3D(FVector(2.0 * (Half.X + ContactOut) / ContactMesh, 2.0 * (Half.Y + ContactOut) / ContactMesh, 1.0));
	Contact->SetHiddenInGame(false);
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
	// In a hand it has the speed that takes it to where it should be. How hard it is pushed says the hand.
	const FVector Pushed = State == EState::Held ? (Steps.IsEmpty() ? FVector::ZeroVector : Steps.Last().Velocity) + PushAhead * (LastGoal.GetLocation() - Mesh->GetComponentLocation()) : SpeedBefore;
	const bool bPushes = FMath::Abs(FVector::DotProduct(Pushed, Hit.ImpactNormal)) > (State == EState::Held ? GentlePush : QuietestHit);
	double Kept = 0.0;
	if (AStratumLooseThing* Thing = Cast<AStratumLooseThing>(Other); Thing && bPushes && Thing->IsAtRest())
	{
		Thing->Wake(0.5 * Pushed.GetClampedToMaxSize(400.0));
		Kept = Mass / (Mass + Thing->Mass);
	}
	else if (AStratumLooseStack* Stack = Cast<AStratumLooseStack>(Other); Stack && OtherPart && bPushes && Stack->Knock(*OtherPart, Pushed))
	{
		Kept = Mass / (Mass + 0.3);
	}
	if (Kept > 0.0 && State == EState::Loose)
	{
		// It was like a wall until now, so what hit it has stopped. But it gives way.
		Mesh->SetPhysicsLinearVelocity(SpeedBefore * Kept);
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
