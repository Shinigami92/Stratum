#include "World/StratumAmbience.h"

#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "World/StratumSound.h"

namespace
{
	constexpr float AmbienceReach = 4000.f;             // further than this counts as open
	constexpr float AmbienceSweepTime = 0.1f;           // all rays once in this time
	constexpr float AmbienceSourceDistance = 800.f;     // the loops stay this far from the listener
	constexpr float AmbienceLoopRadius = 20000.f;       // so large that AmbienceSourceDistance is at full volume
	constexpr float AmbienceWindVolume = 0.5f;
	constexpr float AmbienceOpenWindVolume = 0.45f;
	constexpr float AmbienceRumbleVolume = 0.35f;
	constexpr float AmbienceDuckSpeed = 2.f;            // higher is faster, about 1.5 s until nearly there
}

bool UStratumAmbience::ShouldCreateSubsystem(UObject* Outer) const
{
	FString Value;
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && !FParse::Value(FCommandLine::Get(), TEXT("StratumBench="), Value) && Super::ShouldCreateSubsystem(Outer);
}

void UStratumAmbience::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);

	for (int32 i = 0; i < NumWinds; ++i)
	{
		WindDirections[i] = FRotator(0.0, i * 360.0 / NumWinds, 0.0).Vector();
	}
	Stratum::SetSurroundingsDuck(1.f);
	Stratum::PreloadSounds();
}

void UStratumAmbience::Deinitialize()
{
	// In the editor the audio device lives on after playing
	Stratum::ApplyMasterVolume(GetWorld(), 1.f);
	Super::Deinitialize();
}

void UStratumAmbience::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	const UWorld* World = GetWorld();
	const APlayerController* Player = World ? World->GetFirstPlayerController() : nullptr;
	if (!Player || !World->HasBegunPlay() || !World->GetAudioDeviceRaw())
	{
		return;
	}

	// Camera fades with sound and map changes set it back to 1
	MasterTimer -= DeltaTime;
	if (MasterTimer <= 0.f)
	{
		MasterTimer = 0.25f;
		Stratum::ApplyMasterVolume(World, Stratum::GetMasterVolume());
	}

	UpdateDuck(DeltaTime);
	if (!Holder)
	{
		CreateLoops();
	}

	FVector Listener, Front, Right;
	Player->GetAudioListenerPosition(Listener, Front, Right);

	RayBudget = FMath::Min(RayBudget + DeltaTime * NumRays / AmbienceSweepTime, static_cast<float>(NumRays));
	for (; RayBudget >= 1.f; RayBudget -= 1.f)
	{
		TraceNext(Listener, Player->GetPawn());
	}

	UpdateLoops(Listener, DeltaTime);
	UpdateCreaks(Listener, DeltaTime);
}

void UStratumAmbience::Duck(float Amount, float Seconds)
{
	if (Amount > 0.f && Seconds > 0.f)
	{
		Ducks.Add({ FMath::Min(Amount, 1.f), GetWorld()->GetTimeSeconds() + Seconds });
	}
}

void UStratumAmbience::UpdateDuck(float DeltaTime)
{
	if (Ducks.IsEmpty() && DuckAmount == 0.f)
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	Ducks.RemoveAll([Now](const FDuck& Entry) { return Entry.Until <= Now; });
	float Target = 0.f;
	for (const FDuck& Entry : Ducks)
	{
		Target = FMath::Max(Target, Entry.Amount);
	}
	const float Before = DuckAmount;
	DuckAmount = FMath::FInterpTo(DuckAmount, Target, DeltaTime, AmbienceDuckSpeed);
	if (FMath::Abs(DuckAmount - Target) < 0.005f)
	{
		DuckAmount = Target;
	}
	if (DuckAmount != Before)
	{
		Stratum::SetSurroundingsDuck(1.f - DuckAmount);
	}
}

void UStratumAmbience::CreateLoops()
{
	FActorSpawnParameters Params;
	Params.ObjectFlags |= RF_Transient;
	Holder = GetWorld()->SpawnActor<AActor>(Params);
	if (!Holder)
	{
		return;
	}
	USceneComponent* Root = NewObject<USceneComponent>(Holder);
	Holder->SetRootComponent(Root);
	Root->RegisterComponent();

	// The same sound three times would add up to one place, so each plays at its own speed and from its own point in time
	for (int32 i = 0; i < NumWinds; ++i)
	{
		UAudioComponent* Blow = Stratum::SpawnLoop(TEXT("Wind_Loop"), Root, 0.f, AmbienceLoopRadius, false, EStratumSoundCategory::Surroundings);
		Blow->SetPitchMultiplier(0.9f + 0.11f * i);
		Blow->Play(i * 2.3f);
		Winds.Add(Blow);
	}
	OpenWind = Stratum::SpawnLoop(TEXT("Wind_Open_Loop"), Root, 0.f, AmbienceLoopRadius, true, EStratumSoundCategory::Surroundings);
	Rumble = Stratum::SpawnLoop(TEXT("Rumble_Loop"), Root, 0.f, AmbienceLoopRadius, true, EStratumSoundCategory::Surroundings);
}

void UStratumAmbience::TraceNext(const FVector& Listener, const AActor* Ignore)
{
	// Eight rays around, four upwards. Each varies a little every time, so together they see more than twelve directions.
	const int32 Index = NextRay;
	NextRay = (NextRay + 1) % NumRays;
	const bool bUp = Index >= 8;
	const double Yaw = (bUp ? (Index - 8) * 90.0 + 45.0 : Index * 45.0) + FMath::FRandRange(-22.0, 22.0);
	const double Pitch = bUp ? FMath::FRandRange(30.0, 60.0) : FMath::FRandRange(-4.0, 12.0);

	FWindRay& Ray = Rays[Index];
	Ray.Direction = FRotator(Pitch, Yaw, 0.0).Vector();

	FCollisionQueryParams Params(SCENE_QUERY_STAT(StratumAmbience), false, Ignore);
	FHitResult Hit;
	const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, Listener, Listener + Ray.Direction * AmbienceReach, ECC_Visibility, Params);
	Ray.Open = FMath::Lerp(Ray.Open, bHit ? Hit.Distance / AmbienceReach : 1.f, 0.35f);
}

void UStratumAmbience::UpdateLoops(const FVector& Listener, float DeltaTime)
{
	float Total = 0.f;
	FVector Mean = FVector::ZeroVector;
	for (const FWindRay& Ray : Rays)
	{
		// Squared, so that a long corridor does not count as open
		const float Amount = FMath::Square(Ray.Open);
		Total += Amount / NumRays;
		Mean += Ray.Direction * Amount;
	}
	const float Target = FMath::Pow(FMath::Clamp((Total - 0.05f) / 0.45f, 0.f, 1.f), 0.7f);
	Openness = FMath::FInterpTo(Openness, Target, DeltaTime, 2.5f);

	// Thin air and nothing in the way: the wind gets stronger towards the top of the route
	const float Height = FMath::Lerp(0.7f, 1.25f, FMath::SmoothStep(-5000.f, 10000.f, static_cast<float>(Listener.Z))) * Wind;

	for (int32 i = 0; i < Winds.Num(); ++i)
	{
		const FVector Sector = FRotator(0.0, i * 360.0 / NumWinds, 0.0).Vector();
		float Sum = 0.f, Weights = 0.f;
		FVector Toward = Sector * 0.05;
		for (const FWindRay& Ray : Rays)
		{
			const float Weight = FMath::Square(FMath::Max(static_cast<float>(Ray.Direction | Sector), 0.f));
			const float Amount = FMath::Square(Ray.Open) * Weight;
			Sum += Amount;
			Weights += Weight;
			Toward += Ray.Direction * Amount;
		}
		const float Open = FMath::Clamp((Sum / FMath::Max(Weights, 0.01f) - 0.1f) / 0.6f, 0.f, 1.f);
		WindDirections[i] = FMath::VInterpTo(WindDirections[i], Toward.GetSafeNormal(), DeltaTime, 3.f);
		Drive(Winds[i], Listener + WindDirections[i].GetSafeNormal() * AmbienceSourceDistance, AmbienceWindVolume * FMath::Pow(Open, 0.7f) * Height, DeltaTime);
	}

	if (!Mean.IsNearlyZero())
	{
		OpenDirection = FMath::VInterpTo(OpenDirection, Mean.GetSafeNormal(), DeltaTime, 2.f);
	}
	Drive(OpenWind, Listener + OpenDirection.GetSafeNormal() * AmbienceSourceDistance, AmbienceOpenWindVolume * FMath::Square(Openness) * Height, DeltaTime);
	Drive(Rumble, Listener - FVector::UpVector * AmbienceSourceDistance, AmbienceRumbleVolume * FMath::Square(Openness) * Wind, DeltaTime);
}

void UStratumAmbience::Drive(UAudioComponent* Loop, const FVector& Location, float Volume, float DeltaTime) const
{
	if (!Loop)
	{
		return;
	}
	Loop->SetWorldLocation(Location);
	const float Next = FMath::FInterpTo(Loop->VolumeMultiplier, Volume, DeltaTime, 3.f);
	if (FMath::Abs(Next - Loop->VolumeMultiplier) > 0.0005f)
	{
		Loop->SetVolumeMultiplier(Next);
	}
}

void UStratumAmbience::UpdateCreaks(const FVector& Listener, float DeltaTime)
{
	// The structure works now and then, somewhere far away. Only the time in the open counts.
	CreakTimer -= DeltaTime * Openness * Wind;
	if (CreakTimer > 0.f)
	{
		return;
	}
	CreakTimer = FMath::FRandRange(25.f, 70.f);
	const FVector Direction = FRotator(FMath::FRandRange(-50.0, 30.0), FMath::FRandRange(0.0, 360.0), 0.0).Vector();
	Stratum::PlaySound(GetWorld(), TEXT("Creak"), Listener + Direction * FMath::FRandRange(3500.0, 8000.0),
		FMath::FRandRange(0.6f, 1.f), FMath::FRandRange(0.75f, 1.05f), AmbienceLoopRadius, 3, EStratumSoundCategory::Surroundings);
}
