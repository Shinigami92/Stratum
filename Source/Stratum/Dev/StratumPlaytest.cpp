#include "Dev/StratumPlaytest.h"

#include "Async/Async.h"
#include "Core/StratumBenchmarkRun.h"
#include "Core/StratumSettings.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Interaction/StratumInteractorComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Stratum.h"
#include "World/StratumZone.h"

bool Stratum::TakePlayerAlong(const UWorld* World, const FVector& Start, const FVector& Camera, const FRotator& View)
{
	const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	ACharacter* Player = PC ? PC->GetPawn<ACharacter>() : nullptr;
	const bool bFar = FVector::DistSquared(Start, Camera) > FMath::Square(40000.0);
	const FVector Goal = bFar ? Camera - 100.0 * FRotator(0.0, View.Yaw, 0.0).Vector() : Start;
	if (!Player || FVector::DistSquared(Player->GetActorLocation(), Goal) < FMath::Square(100.0))
	{
		return false;
	}
	// The floor may not be loaded yet, so nobody walks or falls here
	Player->GetCharacterMovement()->DisableMovement();
	Player->SetActorLocation(Goal, false, nullptr, ETeleportType::TeleportPhysics);
	return true;
}

FString Stratum::GetLabel(const AActor* Actor)
{
	if (!Actor)
	{
		return FString();
	}
#if !WITH_EDITOR
	for (const FName& Tag : Actor->Tags)
	{
		FString Label = Tag.ToString();
		if (Label.RemoveFromStart(TEXT("Label=")))
		{
			return Label;
		}
	}
#endif
	return Actor->GetActorNameOrLabel();
}

FString Stratum::GetVersion()
{
	FString Version;
	if (!FFileHelper::LoadFileToString(Version, *(FPaths::ProjectDir() / TEXT("version.txt")), FFileHelper::EHashOptions::None, FILEREAD_Silent))
	{
		return TEXT("not packaged");
	}
	return Version.TrimStartAndEnd();
}

void Stratum::Track(const UObject* World, const TCHAR* Event, const FString& Detail)
{
	const UWorld* Context = GEngine ? GEngine->GetWorldFromContextObject(World, EGetWorldErrorMode::ReturnNull) : nullptr;
	if (UStratumPlaytest* Playtest = Context ? Context->GetSubsystem<UStratumPlaytest>() : nullptr)
	{
		Playtest->AddEvent(Event, Detail);
	}
}

void Stratum::TrackNow(const UObject* World, const TCHAR* Event, const FString& Detail, TFunction<void(bool)> Done)
{
	const UWorld* Context = GEngine ? GEngine->GetWorldFromContextObject(World, EGetWorldErrorMode::ReturnNull) : nullptr;
	UStratumPlaytest* Playtest = Context ? Context->GetSubsystem<UStratumPlaytest>() : nullptr;
	if (!Playtest || !Playtest->IsRecording())
	{
		Done(false);
		return;
	}
	Playtest->AddEvent(Event, Detail);
	Playtest->Flush(MoveTemp(Done));
}

bool UStratumPlaytest::ShouldCreateSubsystem(UObject* Outer) const
{
	FString Bench;
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && !FParse::Value(FCommandLine::Get(), TEXT("StratumBench="), Bench) && !FParse::Value(FCommandLine::Get(), TEXT("StratumViews="), Bench) && Super::ShouldCreateSubsystem(Outer);
}

void UStratumPlaytest::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	State = EState::Waiting;
}

void UStratumPlaytest::OnWorldEndPlay(UWorld& InWorld)
{
	// Before the actors are gone.
	Finish();
	Super::OnWorldEndPlay(InWorld);
}

void UStratumPlaytest::Deinitialize()
{
	Finish();
	Super::Deinitialize();
}

void UStratumPlaytest::Tick(float DeltaTime)
{
	constexpr double SampleTime = 0.2;
	constexpr double FlushTime = 10.0;
	constexpr double SearchTime = 10.0;

	Time += DeltaTime;
	if (State == EState::Waiting)
	{
		FindZones();
		if (State == EState::Waiting && Time > SearchTime)
		{
			// A map without zones, such as the test level.
			State = EState::Done;
			Buffer.Empty();
		}
		if (State != EState::Recording)
		{
			return;
		}
	}

	++Frames;
	LastFrames[NextFrame++ % LastFrames.Num()] = 1000.f * DeltaTime;
	SinceSample += DeltaTime;
	SinceFlush += DeltaTime;
	if (SinceSample >= SampleTime)
	{
		UpdatePlayer();
		AddRow(FString::Printf(TEXT("%.2f"), SinceSample * 1000.0 / Frames), TEXT(""), FString());
		SinceSample = 0.0;
		Frames = 0;
	}
	if (SinceFlush >= FlushTime)
	{
		SinceFlush = 0.0;
		Flush();
	}
}

void UStratumPlaytest::FindZones()
{
	if (UStratumBenchmarkRun::IsHere(GetWorld()))
	{
		// Nobody plays there
		return;
	}
	for (TActorIterator<AStratumZone> It(GetWorld()); It; ++It)
	{
		Zones.Add({ *It, It->ZoneName.IsNone() ? It->GetName() : It->ZoneName.ToString() });
	}
	if (Zones.IsEmpty())
	{
		return;
	}
	Zones.Sort([](const FZone& A, const FZone& B) { return A.Actor->GetVolume() < B.Actor->GetVolume(); });

	FString Extra;
	if (FParse::Value(FCommandLine::Get(), TEXT("StratumPlaytestName="), Extra))
	{
		Extra = TEXT("_") + FPaths::MakeValidFileName(Extra, TEXT('_'));
	}
	const FString Name = FDateTime::Now().ToString(TEXT("%Y-%m-%d_%H-%M-%S")) + (Stratum::IsVRSession() ? TEXT("_VR") : TEXT("_Flat")) + Extra;
	File = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Playtests") / Name + TEXT(".csv"));
	// Events from the first frames are already in the buffer.
	Buffer = TEXT("time,x,y,z,yaw,pitch,speed,frame_ms,zone,event,detail,eyes,left_hand,right_hand,aim\n") + Buffer;
	State = EState::Recording;
	UE_LOG(LogStratum, Log, TEXT("Playtest: %d zones, writing to %s"), Zones.Num(), *File);
	AddEvent(TEXT("Start"), UWorld::RemovePIEPrefix(GetWorld()->GetMapName()));

	AddEvent(TEXT("Version"), Stratum::GetVersion());

	// In VR the headset decides, and the window only shows a copy
	const UGameViewportClient* Viewport = GetWorld()->GetGameViewport();
	if (Viewport && !Stratum::IsVRSession())
	{
		FVector2D Size;
		Viewport->GetViewportSize(Size);
		AddEvent(TEXT("Screen"), FString::Printf(TEXT("%.0fx%.0f %s"), Size.X, Size.Y, Viewport->IsFullScreenViewport() ? TEXT("fullscreen") : TEXT("window")));
	}
}

void UStratumPlaytest::UpdatePlayer()
{
	const APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (Pawn)
	{
		FVector Eyes;
		PC->GetPlayerViewPoint(Eyes, View);
		Location = Pawn->GetActorLocation();
		Speed = Pawn->GetVelocity().Size();

		// Heights above the feet, and how much lower the right controller points than it is held
		const double Feet = Location.Z - Pawn->GetSimpleCollisionHalfHeight();
		Pose = FString::Printf(TEXT("%.0f"), Eyes.Z - Feet);
		TInlineComponentArray<UStratumInteractorComponent*> Hands(Pawn);
		Pose += Hands.Num() < 2 ? FString(TEXT(",,,")) : FString::Printf(TEXT(",%.0f,%.0f,%.1f"), Hands[0]->GetComponentLocation().Z - Feet,
			Hands[1]->GetComponentLocation().Z - Feet, FRotator::NormalizeAxis(Hands[1]->GetRelativeRotation().Pitch));
	}
}

FString UStratumPlaytest::GetZoneAt(const FVector& Position) const
{
	for (const FZone& Zone : Zones)
	{
		const AStratumZone* Actor = Zone.Actor.Get();
		if (Actor && Actor->Contains(Position))
		{
			return Zone.Name;
		}
	}
	return FString();
}

FString UStratumPlaytest::DescribeNow() const
{
	const int32 Count = FMath::Clamp(NextFrame, 1, LastFrames.Num());
	double Sum = 0.0, Longest = 0.0;
	FString Last;
	for (int32 i = 0; i < Count; ++i)
	{
		const float Frame = LastFrames[(NextFrame + LastFrames.Num() - 1 - i) % LastFrames.Num()];
		Sum += Frame;
		Longest = FMath::Max<double>(Longest, Frame);
		Last += i < 20 ? FString::Printf(TEXT(" %.1f"), Frame) : FString();
	}
	return FString::Printf(TEXT("time %.2f s, zone %s, last %d frames %.1f ms on average, longest %.1f ms, newest first:%s"), Time, *GetZoneAt(Location), Count, Sum / Count, Longest, *Last);
}

void UStratumPlaytest::AddEvent(const TCHAR* Event, const FString& Detail)
{
	if (State == EState::Waiting || State == EState::Recording)
	{
		UpdatePlayer();
		AddRow(FString(), Event, Detail);
	}
}

void UStratumPlaytest::AddRow(const FString& FrameTime, const TCHAR* Event, const FString& Detail)
{
	auto Clean = [](FString Text)
	{
		for (const TCHAR* Bad : { TEXT(","), TEXT("\""), TEXT("\n"), TEXT("\r") })
		{
			Text.ReplaceInline(Bad, TEXT(" "));
		}
		return Text;
	};
	Buffer += FString::Printf(TEXT("%.2f,%.0f,%.0f,%.0f,%.1f,%.1f,%.0f,%s,%s,%s,%s,%s\n"), Time, Location.X, Location.Y, Location.Z,
		FRotator::NormalizeAxis(View.Yaw), FRotator::NormalizeAxis(View.Pitch), Speed, *FrameTime, *Clean(GetZoneAt(Location)), *Clean(Event), *Clean(Detail), *Pose);
}

void UStratumPlaytest::Flush(TFunction<void(bool)> Done)
{
	if (Buffer.IsEmpty() || File.IsEmpty())
	{
		if (Done)
		{
			Done(false);
		}
		return;
	}
	Writer.Launch(TEXT("StratumPlaytest"), [Rows = MoveTemp(Buffer), Path = File, Done = MoveTemp(Done)]() mutable
	{
		const bool bSaved = FFileHelper::SaveStringToFile(Rows, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
		if (Done)
		{
			AsyncTask(ENamedThreads::GameThread, [bSaved, Done = MoveTemp(Done)] { Done(bSaved); });
		}
	});
	Buffer.Empty();
}

void UStratumPlaytest::Finish()
{
	if (State == EState::Recording)
	{
		AddEvent(TEXT("Quit"), FString());
		Flush();
		UE_LOG(LogStratum, Log, TEXT("Playtest written to %s"), *File);
	}
	State = EState::Done;
	Writer.WaitUntilEmpty();
}
