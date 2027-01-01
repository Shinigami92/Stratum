#include "Core/StratumProgress.h"

#include "Async/Async.h"
#include "Core/StratumSaveable.h"
#include "Core/StratumSaveGame.h"
#include "Dev/StratumPlaytest.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"
#include "Mechanisms/StratumControl.h"
#include "Mechanisms/StratumCrank.h"
#include "Mechanisms/StratumLever.h"
#include "Mechanisms/StratumMaglev.h"
#include "Mechanisms/StratumMover.h"
#include "Mechanisms/StratumRelay.h"
#include "Mechanisms/StratumSwitchable.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Player/StratumCharacterBase.h"
#include "Stratum.h"
#include "TimerManager.h"
#include "World/StratumAtmosphere.h"
#include "World/StratumLampPickup.h"
#include "World/StratumLightRow.h"
#include "World/StratumLightSphere.h"
#include "World/StratumLoadArea.h"
#include "World/StratumTrail.h"
#include "World/StratumTrigger.h"

namespace
{
	/** Longest time in the dark, in seconds. */
	constexpr double LongestWait = 20.0;

	/** Empty if there is no such file. */
	TArray<uint8> ReadSaveSlot(const FString& Slot)
	{
		TArray<uint8> Data;
		if (UGameplayStatics::DoesSaveGameExist(Slot, 0))
		{
			UGameplayStatics::LoadDataFromSlot(Data, Slot, 0);
		}
		return Data;
	}

	/** The engine ends every save with the name None and a zero. A file that was cut off while it was written lacks that. */
	bool IsWholeSave(const TArray<uint8>& Data)
	{
		constexpr uint8 End[] = { 5, 0, 0, 0, 'N', 'o', 'n', 'e', 0, 0, 0, 0, 0 };
		constexpr int32 Length = UE_ARRAY_COUNT(End);
		return Data.Num() > Length && FMemory::Memcmp(Data.GetData() + Data.Num() - Length, End, Length) == 0;
	}

	/** The zones look for the player ten times a second, and the areas that belong to them must not go before they have found them. */
	constexpr float HandOverTime = 1.f;

	// What a test needs to begin somewhere in the middle, see -StratumStart. It is in the download as well, because the tests before a release play exactly that file

	/** Puts something that was just switched where it will end up, without the way there. */
	void PutAtGoal(AActor* Actor)
	{
		// A relay is at its goal right away. Loaded while effects still wait, it would run all of them again.
		IStratumSaveable* Saveable = Cast<AStratumRelay>(Actor) ? nullptr : Cast<IStratumSaveable>(Actor);
		if (Saveable)
		{
			FStratumActorState State;
			Saveable->SaveState(State);
			Saveable->LoadState(State);
		}
	}

	/** Without their delays, but in the order those give them. */
	void RunAtOnce(const AActor& Sender, TArray<FStratumControlEffect> Effects)
	{
		Effects.StableSort([](const FStratumControlEffect& A, const FStratumControlEffect& B) { return A.Delay < B.Delay; });
		for (const FStratumControlEffect& Effect : Effects)
		{
			// Where a train stands is decided by the sphere, see StartNear
			const bool bPower = Effect.Action == EStratumControlAction::PowerOn || Effect.Action == EStratumControlAction::PowerOff;
			if (!bPower && Cast<AStratumMaglev>(Effect.Target.Get()))
			{
				continue;
			}
			AStratumRelay* Relay = Cast<AStratumRelay>(Effect.Target.Get());
			const bool bWaiting = Relay && !Relay->IsComplete();
			IStratumSwitchable::Send(&Sender, Effect.Target.Get(), Effect.Action);
			if (bWaiting && Relay->IsComplete())
			{
				// That was the last signal. Effects without a delay just ran, and the others don't wait for their timers.
				Relay->GetWorldTimerManager().ClearAllTimersForObject(Relay);
				RunAtOnce(*Relay, Relay->Effects.FilterByPredicate([](const FStratumControlEffect& Late) { return Late.Delay > 0.f; }));
			}
		}
		for (const FStratumControlEffect& Effect : Effects)
		{
			PutAtGoal(Effect.Target.Get());
		}
	}

	/** As if the player had used it a while ago. */
	void UseAtOnce(AStratumControl& Control)
	{
		FStratumActorState Used;
		Used.bOn = true;
		// Only a crank has a use for this: turned all the way
		Used.Value = 1.f;
		TArray<FStratumControlEffect> Effects = Control.Effects;
		if (Control.Target)
		{
			FStratumControlEffect First;
			First.Target = Control.Target;
			First.Action = Control.Action;
			Effects.Insert(First, 0);
		}
		const AStratumLever* Lever = Cast<AStratumLever>(&Control);
		if (Lever && Lever->bCanGoBack && Lever->IsUsed())
		{
			// The second use brings it back up
			Used.bOn = false;
			Effects = Lever->BackEffects;
		}
		Control.LoadState(Used);

		const AStratumCrank* Crank = Cast<AStratumCrank>(&Control);
		if (AStratumMover* Driven = Crank ? Crank->Driven.Get() : nullptr)
		{
			Driven->DriveTo(1.f);
			PutAtGoal(Driven);
		}
		RunAtOnce(Control, Effects);
	}
}

bool UStratumProgress::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && Super::ShouldCreateSubsystem(Outer);
}

void UStratumProgress::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);

	FString Name;
	const bool bBench = FParse::Value(FCommandLine::Get(), TEXT("StratumBench="), Name);
	bCameraTest = bBench || FParse::Value(FCommandLine::Get(), TEXT("StratumViews="), Name);
	bNoSave = bBench || FParse::Param(FCommandLine::Get(), TEXT("StratumNoSave"));

	ReadSave();
	FindEarlierGame();
	HoldPlayer();
	// This runs before the actors begin play, so everything else waits for the next frame.
	InWorld.GetTimerManager().SetTimerForNextTick(this, &UStratumProgress::TryStart);
}

void UStratumProgress::ReadSave()
{
	if (bNoSave || FParse::Param(FCommandLine::Get(), TEXT("StratumNewGame")) || !UGameplayStatics::DoesSaveGameExist(GetSlot(), 0))
	{
		return;
	}
	FString Slot = GetSlot();
	if (!IsWholeSave(ReadSaveSlot(Slot)))
	{
		const TArray<uint8> Copy = ReadSaveSlot(GetCopySlot());
		if (IsWholeSave(Copy))
		{
			UE_LOG(LogStratum, Warning, TEXT("The save %s was not written to its end, so its copy is used"), *Slot);
			CopySlot(Copy, Slot);
			Slot = GetCopySlot();
		}
	}
	SaveToApply = Load(Slot);
}

void UStratumProgress::Deinitialize()
{
	Writer.WaitUntilEmpty();
	Super::Deinitialize();
}

UStratumSaveGame* UStratumProgress::Load(const FString& Slot)
{
	UStratumSaveGame* Save = Cast<UStratumSaveGame>(UGameplayStatics::LoadGameFromSlot(Slot, 0));
	if (!Save || Save->Version != UStratumSaveGame::CurrentVersion)
	{
		UE_LOG(LogStratum, Warning, TEXT("The save %s does not fit this version and is ignored"), *Slot);
		return nullptr;
	}
	return Save;
}

void UStratumProgress::FindEarlierGame()
{
	const FString Slot = GetEarlierSlot();
	const UStratumSaveGame* Save = !bNoSave && UGameplayStatics::DoesSaveGameExist(Slot, 0) ? Load(Slot) : nullptr;
	bHasEarlierGame = Save != nullptr;
	EarlierGameTime = Save ? Save->PlayTime : 0.0;
}

const AStratumLightSphere* UStratumProgress::FindStartSphere() const
{
	FString Label;
	FParse::Value(FCommandLine::Get(), TEXT("StratumStart="), Label);
	for (TActorIterator<AStratumLightSphere> It(GetWorld()); It; ++It)
	{
		if (Label.IsEmpty() ? (SaveToApply && It->GetFName() == SaveToApply->LastSphere) : Stratum::GetLabel(*It) == Label)
		{
			return *It;
		}
	}
	return nullptr;
}

APawn* UStratumProgress::GetPlayer() const
{
	const UWorld* World = GetWorld();
	const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	return PC ? PC->GetPawn() : nullptr;
}

void UStratumProgress::HoldPlayer()
{
	AStratumCharacterBase* Body = Cast<AStratumCharacterBase>(GetPlayer());
	if (!Body || bCameraTest)
	{
		return;
	}
	if (const AStratumLightSphere* Sphere = FindStartSphere())
	{
		// Like another player start: doors, zones and areas see the player there from the beginning. The controls are not loaded yet, so TryStart does it again.
		const FTransform Respawn = GetRespawnAt(*Sphere);
		Body->SetActorLocationAndRotation(Respawn.GetLocation(), Respawn.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);
	}
	StartsAt = Body->GetActorLocation();
	// Whatever is requested now, the engine loads before the first picture. If it doesn't, the player waits in the dark.
	if (!PreparePlaces(StartsAt.GetValue()))
	{
		Body->Freeze();
	}
}

bool UStratumProgress::ShowPlayer()
{
	AStratumCharacterBase* Body = Cast<AStratumCharacterBase>(GetPlayer());
	if (bShown || bCameraTest || !Body)
	{
		return true;
	}
	if (!StartsAt.IsSet())
	{
		// The body came late
		StartsAt = Body->GetActorLocation();
	}
	if (!PreparePlaces(StartsAt.GetValue()))
	{
		Body->Freeze();
		return false;
	}
	bShown = true;
	if (Body->IsFrozen())
	{
		if (LastSphere.IsValid())
		{
			// Once more, because in VR the head may have moved on
			PlacePlayer(*Body);
		}
		Body->Unfreeze();
	}
	AStratumAtmosphere::Snap(this);
	ReleasePlaces();
	return true;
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
			if (!ShowPlayer() || World->GetTimeSeconds() < 10.0)
			{
				FTimerHandle Retry;
				World->GetTimerManager().SetTimer(Retry, this, &UStratumProgress::TryStart, 0.1f, false);
			}
			return;
		}
		bLoaded = true;
		if (!StartAtSphere() && SaveToApply)
		{
			ApplySave(*SaveToApply);
		}
		SaveToApply = nullptr;
	}

	if (LastSphere.IsValid() && !bPlaced)
	{
		APawn* Pawn = GetPlayer();
		if (!Pawn)
		{
			World->GetTimerManager().SetTimerForNextTick(this, &UStratumProgress::TryStart);
			return;
		}
		// Now it is known which controls were used, and with that where exactly
		bPlaced = true;
		bShown = false;
		PlacePlayer(*Pawn);
		StartsAt = Pawn->GetActorLocation();
	}
	if (!ShowPlayer())
	{
		World->GetTimerManager().SetTimerForNextTick(this, &UStratumProgress::TryStart);
		return;
	}
	if (LastSphere.IsValid())
	{
		Stratum::Track(this, TEXT("Load"), Stratum::GetLabel(LastSphere.Get()));
	}
	bReady = true;
}

bool UStratumProgress::PreparePlaces(const FVector& Location)
{
	UWorld* World = GetWorld();
	World->GetTimerManager().ClearTimer(PlacesTimer);
	const double Now = FPlatformTime::Seconds();
	if (!bPreparing || !Location.Equals(PlacesFor, 1.0))
	{
		bPreparing = true;
		bGaveUp = false;
		PlacesFor = Location;
		LastAsked = Now;
		WaitedFor = 0.0;

		const TArray<TWeakObjectPtr<AStratumLoadArea>> Before = MoveTemp(Places);
		Places.Reset();
		for (AStratumLoadArea* Area : AStratumLoadArea::FindAt(World, Location))
		{
			Area->Request(this, true);
			Places.Add(Area);
		}
		for (const TWeakObjectPtr<AStratumLoadArea>& Area : Before)
		{
			if (Area.IsValid() && !Places.Contains(Area))
			{
				Area->Request(this, false);
			}
		}
	}
	// A long frame counts little, because nothing could load meanwhile
	WaitedFor += FMath::Min(Now - LastAsked, 0.25);
	LastAsked = Now;

	const TWeakObjectPtr<AStratumLoadArea>* Missing = Places.FindByPredicate([](const TWeakObjectPtr<AStratumLoadArea>& Area) { return Area.IsValid() && !Area->IsReady(); });
	if (Missing && WaitedFor < LongestWait)
	{
		return false;
	}
	if (Missing && !bGaveUp)
	{
		bGaveUp = true;
		UE_LOG(LogStratum, Warning, TEXT("%s is not ready after %.0f s. The game goes on without it."), *Stratum::GetLabel(Missing->Get()), LongestWait);
	}
	return true;
}

void UStratumProgress::ReleasePlaces()
{
	bPreparing = false;
	if (!Places.IsEmpty())
	{
		GetWorld()->GetTimerManager().SetTimer(PlacesTimer, FTimerDelegate::CreateWeakLambda(this, [this]
		{
			for (const TWeakObjectPtr<AStratumLoadArea>& Area : Places)
			{
				if (Area.IsValid())
				{
					Area->Request(this, false);
				}
			}
			Places.Reset();
		}), HandOverTime, false);
	}
}

bool UStratumProgress::StartAtSphere()
{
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
		// The game of whoever plays here stays as it is. A test of saving has a slot of its own
		FString OwnSlot;
		bNoSave = bNoSave || !FParse::Value(FCommandLine::Get(), TEXT("StratumSaveSlot="), OwnSlot);
		LastSphere = *It;
		FStratumActorState On;
		On.bOn = true;
		It->LoadState(On);
		const bool bKnown = !It->Before.IsEmpty();
		for (TActorIterator<AStratumLampPickup> Lamp(GetWorld()); Lamp; ++Lamp)
		{
			// Where the way is known, the lamp is still on its table if the player has not been there
			if (!bKnown || It->Before.Contains(FName(*Stratum::GetLabel(*Lamp))))
			{
				Lamp->LoadState(On);
			}
		}
		if (bKnown)
		{
			ApplyBefore(**It);
		}
		for (TActorIterator<AStratumTrail> Trail(GetWorld()); Trail; ++Trail)
		{
			Trail->LightUpTo(**It);
		}
		for (TActorIterator<AStratumMaglev> Train(GetWorld()); Train; ++Train)
		{
			Train->StartNear(It->GetActorLocation());
		}
		for (TActorIterator<AStratumMover> Mover(GetWorld()); Mover && !bKnown; ++Mover)
		{
			// Whatever the player would have switched on before, so that lifts also take a tester back
			if (!Mover->IsCycling())
			{
				Mover->ApplyAction(EStratumControlAction::PowerOn);
			}
		}
		UE_LOG(LogStratum, Log, TEXT("Test start at %s%s. %d controls and spheres were used before"), *Label, bNoSave ? TEXT(", nothing is saved") : TEXT(""), It->Before.Num());
		return true;
	}
	UE_LOG(LogStratum, Warning, TEXT("-StratumStart: there is no light sphere %s in this map"), *Label);
	return false;
}

void UStratumProgress::ApplyBefore(const AStratumLightSphere& Sphere)
{
	TMap<FName, AActor*> ByLabel;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (Cast<IStratumSaveable>(*It))
		{
			ByLabel.Add(FName(*Stratum::GetLabel(*It)), *It);
		}
	}

	FStratumActorState On;
	On.bOn = true;
	const auto LightUp = [&On](const AStratumLightSphere& Awake)
	{
		for (AStratumLightRow* Row : Awake.Lights)
		{
			if (Row)
			{
				Row->LoadState(On);
			}
		}
	};
	for (const FName& Label : Sphere.Before)
	{
		AActor* Actor = ByLabel.FindRef(Label);
		if (AStratumControl* Control = Cast<AStratumControl>(Actor))
		{
			UseAtOnce(*Control);
		}
		else if (AStratumLightSphere* Earlier = Cast<AStratumLightSphere>(Actor))
		{
			Earlier->LoadState(On);
			LightUp(*Earlier);
		}
		else if (AStratumTrigger* Trigger = Cast<AStratumTrigger>(Actor))
		{
			Trigger->LoadState(On);
			RunAtOnce(*Trigger, Trigger->Effects);
		}
		else if (!Cast<AStratumLampPickup>(Actor))		// StartAtSphere has taken those already
		{
			UE_LOG(LogStratum, Warning, TEXT("%s: there is no control, sphere or trigger %s in this map"), *Stratum::GetLabel(&Sphere), *Label.ToString());
		}
	}
	LightUp(Sphere);

	// Some receivers switch others in turn
	for (const TPair<FName, AActor*>& Pair : ByLabel)
	{
		if (Cast<IStratumSwitchable>(Pair.Value))
		{
			PutAtGoal(Pair.Value);
		}
	}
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
	for (TActorIterator<AStratumTrail> Trail(GetWorld()); Trail && LastSphere.IsValid(); ++Trail)
	{
		// The game was saved before there were such lamps
		if (!Save.Actors.Contains(Trail->GetFName()))
		{
			Trail->LightUpTo(*LastSphere);
		}
	}
	if (!LastSphere.IsValid() && !Save.LastSphere.IsNone())
	{
		UE_LOG(LogStratum, Warning, TEXT("The last sphere %s is not in this map any more, so the way starts at its beginning"), *Save.LastSphere.ToString());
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
	Out = GetRespawnAt(*Sphere);
	return true;
}

FTransform UStratumProgress::GetRespawnAt(const AStratumLightSphere& Sphere) const
{
	const APawn* Pawn = GetPlayer();
	const float HalfHeight = Pawn ? Pawn->GetDefaultHalfHeight() : 90.f;

	// The small gap keeps the body from starting inside the floor.
	FTransform Out = Sphere.GetRespawnFeet();
	Out.AddToTranslation(FVector(0.f, 0.f, HalfHeight + 2.f));
	return Out;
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

	TArray<uint8> Data;
	UGameplayStatics::SaveGameToMemory(Save, Data);

	// The files are written in the background, because a slow disk must not cost a frame in VR. Without a whole copy the save itself stays as it is, for example when the disk is full.
	++SavesRunning;
	Writer.Launch(TEXT("StratumSave"), [Data = MoveTemp(Data), Slot = GetSlot(), Copy = GetCopySlot(), Weak = TWeakObjectPtr<UStratumProgress>(this)]
	{
		const bool bSaved = UGameplayStatics::SaveDataToSlot(Data, Copy, 0) && UGameplayStatics::SaveDataToSlot(Data, Slot, 0);
		AsyncTask(ENamedThreads::GameThread, [Weak, bSaved]
		{
			if (UStratumProgress* Progress = Weak.Get())
			{
				Progress->OnSaved(bSaved);
			}
		});
	}, UE::Tasks::ETaskPriority::Default, UE::Tasks::EExtendedTaskPriority::None, UE::Tasks::ETaskFlags::DoNotRunInsideBusyWait);
}

void UStratumProgress::OnSaved(bool bSuccess)
{
	--SavesRunning;
	bSaveFailed = !bSuccess;
	if (!bSuccess)
	{
		UE_LOG(LogStratum, Warning, TEXT("Could not write the save %s"), *GetSlot());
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
	Stratum::Track(this, TEXT("StartOver"));
	StartRestart();
}

void UStratumProgress::BringBackEarlierGame()
{
	if (bRestarting || !bHasEarlierGame)
	{
		return;
	}
	Stratum::Track(this, TEXT("BringBack"));
	bBringBack = true;
	StartRestart();
}

void UStratumProgress::StartRestart()
{
	bRestarting = true;
	// A save that is still being written would come back after the deletion.
	if (SavesRunning == 0)
	{
		Restart();
	}
}

void UStratumProgress::Restart()
{
	if (!bNoSave)
	{
		const TArray<uint8> Now = ReadSaveSlot(GetSlot());
		bool bDone = false;
		if (bBringBack)
		{
			// Both change places or none does. The game from before stays where it is until it is written to its new place as well.
			const TArray<uint8> Before = ReadSaveSlot(GetEarlierSlot());
			bDone = !Before.IsEmpty() && CopySlot(Before, GetSlot());
			if (bDone && !CopySlot(Now, GetEarlierSlot()))
			{
				CopySlot(Before, GetEarlierSlot());
				bDone = false;
			}
			if (!bDone && !Before.IsEmpty())
			{
				CopySlot(Now, GetSlot());
			}
		}
		else
		{
			// Without a light there is nothing worth keeping, and a copy that is already there stays. The copy comes first, so nothing is lost if the disk is full.
			const bool bKeep = LastSphere.IsValid() && !Now.IsEmpty();
			bDone = (!bKeep || CopySlot(Now, GetEarlierSlot())) && CopySlot({}, GetSlot());
		}
		if (!bDone)
		{
			UE_LOG(LogStratum, Warning, TEXT("Could not write the saves of %s, so they stay as they are"), *GetSlot());
		}
	}
	UGameplayStatics::OpenLevel(this, FName(*UWorld::RemovePIEPrefix(GetWorld()->GetOutermost()->GetName())));
}

bool UStratumProgress::CopySlot(const TArray<uint8>& Data, const FString& To)
{
	if (Data.IsEmpty())
	{
		return !UGameplayStatics::DoesSaveGameExist(To, 0) || UGameplayStatics::DeleteGameInSlot(To, 0);
	}
	return UGameplayStatics::SaveDataToSlot(Data, To, 0);
}

FString UStratumProgress::GetSlot() const
{
	FString Slot = TEXT("Demo_") + UWorld::RemovePIEPrefix(GetWorld()->GetMapName());
	// Automatic tests use their own slot, so they never touch a real playthrough.
	FParse::Value(FCommandLine::Get(), TEXT("StratumSaveSlot="), Slot);
	return Slot;
}
