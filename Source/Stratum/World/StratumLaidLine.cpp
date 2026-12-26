#include "World/StratumLaidLine.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "World/StratumDrifter.h"

AStratumLaidLine::AStratumLaidLine()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	Masts = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Masts"));
	Spans = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Spans"));
	Lamps = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Lamps"));
	DrumMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DrumMesh"));
	LoosePart = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("LoosePart"));
	for (UStaticMeshComponent* Each : TArray<UStaticMeshComponent*>{ Masts, Spans, Lamps, DrumMesh, LoosePart })
	{
		Each->SetupAttachment(GetRootComponent());
		Each->SetMobility(EComponentMobility::Movable);
		Each->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Each->SetCastShadow(false);
	}

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumLaidLine::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Rebuild();
}

void AStratumLaidLine::BeginPlay()
{
	Super::BeginPlay();
	if (Train)
	{
		AddTickPrerequisiteActor(Train);
	}
	Rebuild();
}

void AStratumLaidLine::Rebuild()
{
	Masts->ClearInstances();
	Spans->ClearInstances();
	Lamps->ClearInstances();
	Laid = Lit = 0;
	for (int32 i = 0; i < NumMasts; ++i)
	{
		Masts->AddInstance(FTransform(GetMast(i)));
	}
	Update(0.f);
}

bool AStratumLaidLine::CanApply(EStratumControlAction Action) const
{
	return Action == EStratumControlAction::PowerOn && !bLive;
}

bool AStratumLaidLine::ApplyAction(EStratumControlAction Action)
{
	if (!CanApply(Action))
	{
		return false;
	}
	bLive = true;
	LampClock = LampInterval;
	SetActorTickEnabled(true);
	Stratum::Track(this, TEXT("Lights"), Stratum::GetLabel(this));
	UStratumProgress::RequestSave(this);
	return true;
}

void AStratumLaidLine::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Update(DeltaSeconds);
	if (Laid >= NumMasts && Lit >= NumMasts && (!Train || Train->HasLeft()))
	{
		SetActorTickEnabled(false);
	}
}

void AStratumLaidLine::Update(float DeltaSeconds)
{
	/** The line only reaches a mast once the drum is this far past it. */
	constexpr double Behind = 1200.0;

	const FVector Hang(0.0, 0.0, HangsAt);
	const bool bGone = Train && Train->HasLeft();
	const double Way = Train ? Train->GetTraveled() : 0.0;
	const FVector DrumNow = Drum + FVector(Way, 0.0, 0.0);
	const int32 Reached = bGone ? NumMasts : FMath::Clamp(FMath::FloorToInt32((DrumNow.X - Behind - FirstMast.X) / Spacing) + 1, 0, NumMasts);
	for (; Laid < Reached; ++Laid)
	{
		if (Laid > 0)
		{
			Spans->AddInstance(FTransform(GetMast(Laid - 1) + Hang));
		}
	}

	LampClock = bLive ? LampClock + DeltaSeconds : 0.f;
	while (bLive && Lit < Laid && (bAtOnce || LampClock >= LampInterval))
	{
		if (BrokenEvery <= 0 || Lit % BrokenEvery != BrokenEvery / 2)
		{
			Lamps->AddInstance(FTransform(GetMast(Lit) + Hang));
		}
		++Lit;
		LampClock -= LampInterval;
	}
	if (Lit >= Laid)
	{
		// The next one waits for its mast, not for the clock
		LampClock = LampInterval;
	}

	DrumMesh->SetVisibility(!bGone);
	// Behind the last mast it is too far away for anybody to see where the line ends
	const bool bLoose = !bGone && Laid > 0 && Laid < NumMasts;
	LoosePart->SetVisibility(bLoose);
	if (bGone)
	{
		return;
	}
	// The line leaves it at the top, so the top goes backwards
	DrumMesh->SetRelativeLocationAndRotation(DrumNow, FRotator(FMath::RadiansToDegrees(FMath::Fmod(Way / FMath::Max(double(DrumRadius), 1.0), UE_DOUBLE_TWO_PI)), 0.0, 0.0));
	if (bLoose)
	{
		constexpr double MeshLength = 1000.0;
		const FVector From = GetMast(Laid - 1) + Hang;
		const FVector To = DrumNow + FVector(0.0, 0.0, DrumRadius);
		LoosePart->SetRelativeTransform(FTransform((To - From).Rotation(), From, FVector(FVector::Dist(From, To) / MeshLength, 1.0, 1.0)));
	}
}

void AStratumLaidLine::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bLive;
}

void AStratumLaidLine::LoadState(const FStratumActorState& In)
{
	// How far it has come is known by the train, which may be loaded after this
	bLive = In.bOn;
	bAtOnce = bLive;
	SetActorTickEnabled(bLive);
}
