#include "World/StratumLightSphere.h"

#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/StratumProgress.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PawnMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Mechanisms/StratumControl.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"
#include "World/StratumLightRow.h"
#include "World/StratumSound.h"

const FStratumLaterView* FStratumLaterView::Find(const TArray<FStratumLaterView>& Views)
{
	const int32 Index = Views.FindLastByPredicate([](const FStratumLaterView& View) { return View.After && View.After->IsUsed(); });
	return Views.IsValidIndex(Index) ? &Views[Index] : nullptr;
}

AStratumLightSphere::AStratumLightSphere()
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));

	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Sphere = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Sphere"));
	Sphere->SetupAttachment(Root);
	Sphere->SetMobility(EComponentMobility::Movable);
	Sphere->SetStaticMesh(SphereMesh.Object);
	Sphere->SetRelativeScale3D(FVector(0.5f));
	Sphere->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Sphere->SetCastShadow(false);

	// In front of the sphere, so the wall behind it does not get a burnt-out spot.
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Root);
	Light->SetRelativeLocation(FVector(50.f, 0.f, 0.f));
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetIntensity(0.f);
	Light->SetAttenuationRadius(2500.f);
	Light->SetLightColor(FLinearColor(FColor(255, 214, 170)));
	Light->SetCastShadows(false);

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumLightSphere::BeginPlay()
{
	Super::BeginPlay();
	UpdateGlow();
	GetWorldTimerManager().SetTimer(CheckTimer, this, &AStratumLightSphere::CheckPlayer, 0.1f, true);
}

FTransform AStratumLightSphere::GetRespawnFeet() const
{
	const FStratumLaterView* Later = FStratumLaterView::Find(LaterViews);
	const float Yaw = Later ? Later->Yaw : RespawnYaw;
	const FVector Offset = Later && Later->bUseOffset ? Later->Offset : RespawnOffset;
	return FTransform(FRotator(0.0, GetActorRotation().Yaw + Yaw, 0.0), GetActorTransform().TransformPosition(Offset));
}

void AStratumLightSphere::CheckPlayer()
{
	const UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Progress || !Progress->IsReady() || !Pawn)
	{
		return;
	}

	// Falling past a sphere must not turn it into the way back.
	const UPawnMovementComponent* Movement = Pawn->GetMovementComponent();
	const bool bFalling = Movement && Movement->IsFalling();
	const bool bNear = !bFalling && FVector::DistSquared(Pawn->GetActorLocation(), Sphere->GetComponentLocation()) < FMath::Square(TouchDistance);
	const bool bCame = bNear && !bPlayerNear;
	bPlayerNear = bNear;
	if (bCame)
	{
		Touch();
	}
}

void AStratumLightSphere::Touch()
{
	UStratumProgress* Progress = GetWorld()->GetSubsystem<UStratumProgress>();
	if (!Progress || !Progress->IsReady() || (bAwake && Progress->GetLastSphere() == this))
	{
		return;
	}

	const bool bFirst = !bAwake;
	if (bFirst)
	{
		bAwake = true;
		Stratum::PlaySound(this, TEXT("Sphere_Wake"), Sphere->GetComponentLocation());
		StartHum();
		for (AStratumLightRow* Row : Lights)
		{
			if (Row)
			{
				Row->ApplyAction(EStratumControlAction::PowerOn);
			}
		}
		Pulse = 1.f;
		SetActorTickEnabled(true);
	}
	else
	{
		// Only heard, it shines already
		Stratum::PlaySound(this, TEXT("Sphere_Wake"), Sphere->GetComponentLocation(), 0.6f);
	}
	Progress->SetLastSphere(this);
	UE_LOG(LogStratum, Log, TEXT("%s %s"), *Stratum::GetLabel(this), bFirst ? TEXT("woke up") : TEXT("is the current sphere again"));
	Stratum::Track(this, TEXT("Sphere"), Stratum::GetLabel(this));
}

void AStratumLightSphere::Greet()
{
	Pulse = 1.f;
	SetActorTickEnabled(true);
	Stratum::PlaySound(this, TEXT("Sphere_Wake"), Sphere->GetComponentLocation(), 0.7f);
}

void AStratumLightSphere::StartHum()
{
	if (!Hum)
	{
		Hum = Stratum::SpawnLoop(TEXT("Sphere_Loop"), Sphere, 0.3f, 1200.f);
	}
}

void AStratumLightSphere::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	constexpr float WakeTime = 1.5f;
	constexpr float PulseTime = 1.f;
	const float Target = bAwake ? 1.f : 0.f;
	Glow = FMath::FInterpConstantTo(Glow, Target, DeltaSeconds, 1.f / WakeTime);
	Pulse = FMath::FInterpConstantTo(Pulse, 0.f, DeltaSeconds, 1.f / PulseTime);
	UpdateGlow();
	if (Glow == Target && Pulse == 0.f)
	{
		SetActorTickEnabled(false);
	}
}

void AStratumLightSphere::UpdateGlow()
{
	constexpr float Asleep = 0.05f;
	constexpr float Focused = 0.2f;
	const float Smooth = FMath::SmoothStep(0.f, 1.f, Glow);
	const float Swell = 1.f + 0.4f * FMath::Sin(Pulse * UE_PI);
	const float Rest = FocusCount > 0 ? Focused : Asleep;
	Sphere->SetCustomPrimitiveDataFloat(GlowDataIndex, FMath::Lerp(Rest, 1.f, Smooth) * Swell);
	Light->SetIntensity(Intensity * Smooth * Swell);
	Light->SetVisibility(Smooth > 0.f);
}

void AStratumLightSphere::AddFocus()
{
	++FocusCount;
	UpdateGlow();
}

void AStratumLightSphere::RemoveFocus()
{
	--FocusCount;
	UpdateGlow();
}

void AStratumLightSphere::BeginInteract(const FStratumInteraction& Interaction)
{
	Touch();
}

void AStratumLightSphere::SaveState(FStratumActorState& Out) const
{
	Out.bOn = bAwake;
}

void AStratumLightSphere::LoadState(const FStratumActorState& In)
{
	bAwake = In.bOn;
	Glow = bAwake ? 1.f : 0.f;
	Pulse = 0.f;
	UpdateGlow();
	SetActorTickEnabled(false);
	if (bAwake)
	{
		StartHum();
	}
}
