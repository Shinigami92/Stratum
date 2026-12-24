#include "Core/StratumProgress.h"

#include "Core/StratumSaveable.h"
#include "Core/StratumSaveGame.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Mechanisms/StratumMaglev.h"
#include "Mechanisms/StratumMover.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Player/StratumCharacterBase.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumLampPickup.h"
#include "World/StratumLightSphere.h"

bool UStratumProgress::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && Super::ShouldCreateSubsystem(Outer);
}

void UStratumProgress::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);

	FString Bench;
	bNoSave = FParse::Param(FCommandLine::Get(), TEXT("StratumNoSave")) || FParse::Value(FCommandLine::Get(), TEXT("StratumBench="), Bench);

	// This runs before the actors begin play, so everything else waits for the next frame.
	InWorld.GetTimerManager().SetTimerForNextTick(this, &UStratumProgress::TryStart);
}

void UStratumProgress::TryStart()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	if (!bLoaded)
	{
		if (!TActorIterator<AStratumLightSphere>(World))
		{
			// The level may still be arriving. After a while it is clear that this map has no spheres.
			if (World->GetTimeSeconds() < 10.0)
			{
				FTimerHandle Retry;
				World->GetTimerManager().SetTimer(Retry, this, &UStratumProgress::TryStart, 0.1f, false);
			}
			return;
		}
		bLoaded = true;
		const bool bNewGame = FParse::Param(FCommandLine::Get(), TEXT("StratumNewGame"));
		if (!StartAtSphere() && !bNoSave && !bNewGame && UGameplayStatics::DoesSaveGameExist(GetSlot(), 0))
		{
			const UStratumSaveGame* Save = Cast<UStratumSaveGame>(UGameplayStatics::LoadGameFromSlot(GetSlot(), 0));
			if (Save && Save->Version == UStratumSaveGame::CurrentVersion)
			{
				ApplySave(*Save);
			}
			else
			{
				UE_LOG(LogStratum, Warning, TEXT("The save %s does not fit this version and is ignored"), *GetSlot());
			}
		}
	}

	if (LastSphere.IsValid())
	{
		const APlayerController* PC = World->GetFirstPlayerController();
		APawn* Pawn = PC ? PC->GetPawn() : nullptr;
		if (!Pawn)
		{
			World->GetTimerManager().SetTimerForNextTick(this, &UStratumProgress::TryStart);
			return;
		}
		PlacePlayer(*Pawn);
		Stratum::Track(this, TEXT("Load"), Stratum::GetLabel(LastSphere.Get()));
	}
	bReady = true;
}

bool UStratumProgress::StartAtSphere()
{
#if !UE_BUILD_SHIPPING
	FString Label;
	if (!FParse::Value(FCommandLine::Get(), TEXT("StratumStart="), Label))
	{
		return false;
	}
	for (TActorIterator<AStratumLightSphere> It(GetWorld()); It; ++It)
	{
		if (Stratum::GetLabel(*It) != Label)
		{
			continue;
		}
		bNoSave = true;
		LastSphere = *It;
		FStratumActorState On;
		On.bOn = true;
		It->LoadState(On);
		for (TActorIterator<AStratumLampPickup> Lamp(GetWorld()); Lamp; ++Lamp)
		{
			Lamp->LoadState(On);
		}
		for (TActorIterator<AStratumMaglev> Train(GetWorld()); Train; ++Train)
		{
			Train->StartNear(It->GetActorLocation());
		}
		for (TActorIterator<AStratumMover> Mover(GetWorld()); Mover; ++Mover)
		{
			// Whatever the player would have switched on before, so that lifts also take a tester back
			if (!Mover->IsCycling())
			{
				Mover->ApplyAction(EStratumControlAction::PowerOn);
			}
		}
		UE_LOG(LogStratum, Log, TEXT("Test start at %s, nothing is saved"), *Label);
		return true;
	}
	UE_LOG(LogStratum, Warning, TEXT("-StratumStart: there is no light sphere %s in this map"), *Label);
#endif
	return false;
}

void UStratumProgress::ApplySave(const UStratumSaveGame& Save)
{
	EarlierPlayTime = Save.PlayTime;
	Falls = Save.Falls;
	int32 Restored = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		IStratumSaveable* Saveable = Cast<IStratumSaveable>(*It);
		const FStratumActorState* State = Saveable ? Save.Actors.Find(It->GetFName()) : nullptr;
		if (State)
		{
			Saveable->LoadState(*State);
			++Restored;
		}
		if (AStratumLightSphere* Sphere = Cast<AStratumLightSphere>(*It); Sphere && Sphere->GetFName() == Save.LastSphere)
		{
			LastSphere = Sphere;
		}
	}
	UE_LOG(LogStratum, Log, TEXT("Loaded %s: %d of %d actors, last sphere %s"), *GetSlot(), Restored, Save.Actors.Num(), *Save.LastSphere.ToString());
}

void UStratumProgress::PlacePlayer(APawn& Pawn) const
{
	FTransform Respawn;
	if (!GetRespawn(Respawn))
	{
		return;
	}
	const FRotator Rotation(0.f, Respawn.Rotator().Yaw, 0.f);
	if (AStratumCharacterBase* Body = Cast<AStratumCharacterBase>(&Pawn))
	{
		Body->PlaceBody(Respawn.GetLocation(), Rotation.Yaw);
	}
	else
	{
		Pawn.SetActorLocationAndRotation(Respawn.GetLocation(), Rotation, false, nullptr, ETeleportType::TeleportPhysics);
	}
}

bool UStratumProgress::GetRespawn(FTransform& Out) const
{
	const AStratumLightSphere* Sphere = LastSphere.Get();
	if (!Sphere)
	{
		return false;
	}
	const UWorld* World = GetWorld();
	const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	const float HalfHeight = Pawn ? Pawn->GetDefaultHalfHeight() : 90.f;

	// The small gap keeps the body from starting inside the floor.
	Out = Sphere->GetRespawnFeet();
	Out.AddToTranslation(FVector(0.f, 0.f, HalfHeight + 2.f));
	return true;
}

double UStratumProgress::GetPlayTime() const
{
	const UWorld* World = GetWorld();
	return EarlierPlayTime + (World ? World->GetTimeSeconds() : 0.0);
}

AStratumLightSphere* UStratumProgress::GetLastSphere() const
{
	return LastSphere.Get();
}

void UStratumProgress::SetLastSphere(AStratumLightSphere* Sphere)
{
	LastSphere = Sphere;
	RequestSave(this);
}

void UStratumProgress::RequestSave(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	UStratumProgress* Progress = World ? World->GetSubsystem<UStratumProgress>() : nullptr;
	if (!Progress || Progress->bNoSave || !Progress->bReady || Progress->bSaveRequested || Progress->bRestarting)
	{
		return;
	}
	Progress->bSaveRequested = true;
	World->GetTimerManager().SetTimerForNextTick(Progress, &UStratumProgress::WriteSave);
}

void UStratumProgress::WriteSave()
{
	bSaveRequested = false;
	if (bRestarting)
	{
		return;
	}

	UStratumSaveGame* Save = NewObject<UStratumSaveGame>();
	Save->Version = UStratumSaveGame::CurrentVersion;
	Save->PlayTime = GetPlayTime();
	Save->Falls = Falls;
	Save->LastSphere = LastSphere.IsValid() ? LastSphere->GetFName() : NAME_None;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (const IStratumSaveable* Saveable = Cast<IStratumSaveable>(*It))
		{
			Saveable->SaveState(Save->Actors.Add(It->GetFName()));
		}
	}

	// The file is written in the background, because a slow disk must not cost a frame in VR.
	++SavesRunning;
	UGameplayStatics::AsyncSaveGameToSlot(Save, GetSlot(), 0, FAsyncSaveGameToSlotDelegate::CreateUObject(this, &UStratumProgress::OnSaved));
}

void UStratumProgress::OnSaved(const FString& SlotName, const int32 UserIndex, bool bSuccess)
{
	--SavesRunning;
	if (!bSuccess)
	{
		UE_LOG(LogStratum, Warning, TEXT("Could not write the save %s"), *SlotName);
	}
	if (bRestarting && SavesRunning == 0)
	{
		Restart();
	}
}

void UStratumProgress::StartOver()
{
	if (bRestarting)
	{
		return;
	}
	bRestarting = true;
	Stratum::Track(this, TEXT("StartOver"));
	// A save that is still being written would come back after the deletion.
	if (SavesRunning == 0)
	{
		Restart();
	}
}

void UStratumProgress::Restart()
{
	if (!bNoSave && UGameplayStatics::DoesSaveGameExist(GetSlot(), 0))
	{
		UGameplayStatics::DeleteGameInSlot(GetSlot(), 0);
	}
	UGameplayStatics::OpenLevel(this, FName(*UWorld::RemovePIEPrefix(GetWorld()->GetOutermost()->GetName())));
}

FString UStratumProgress::GetSlot() const
{
	FString Slot = TEXT("Demo_") + UWorld::RemovePIEPrefix(GetWorld()->GetMapName());
	// Automatic tests use their own slot, so they never touch a real playthrough.
	FParse::Value(FCommandLine::Get(), TEXT("StratumSaveSlot="), Slot);
	return Slot;
}
