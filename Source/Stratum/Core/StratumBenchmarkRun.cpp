#include "Core/StratumBenchmarkRun.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SpotLightComponent.h"
#include "Core/StratumRayTracing.h"
#include "Core/StratumUserSettings.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Player/StratumCharacterBase.h"
#include "RenderTimer.h"
#include "DynamicRHI.h"
#include "StereoRenderTargetManager.h"
#include "Stratum.h"
#include "UI/StratumMenu.h"
#include "UnrealClient.h"
#include "World/StratumAtmosphere.h"
#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif

#define LOCTEXT_NAMESPACE "StratumBenchmark"

namespace StratumBenchmarkRun
{
	const TCHAR* const Map = TEXT("/Game/Stratum/Maps/L_Benchmark");
	const TCHAR* const From = TEXT("From=");
	/** So that only its own values go away again, and not those of a headset. */
	const FName Tag(TEXT("StratumBenchmarkRun"));

	constexpr double FadeTime = 0.25;
	constexpr double DarkTime = 0.4;
	/** How long every room is shown for the shaders. */
	constexpr double WarmUpTime = 3.0;
	/** Until the picture is there and the first reflections and shadows are done. Not measured. */
	constexpr double SettleTime = 1.5;
	constexpr double MeasureTime = 12.0;

	static bool IsCompiling()
	{
#if WITH_EDITOR
		return FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
#else
		return false;
#endif
	}

	static float Average(const TArray<float>& Values)
	{
		double All = 0.0;
		for (const float Value : Values)
		{
			All += Value;
		}
		return Values.IsEmpty() ? 0.f : static_cast<float>(All / Values.Num());
	}

	static float Percentile(const TArray<float>& Sorted, double Part)
	{
		return Sorted.IsEmpty() ? 0.f : Sorted[FMath::Min(FMath::FloorToInt32(Sorted.Num() * Part), Sorted.Num() - 1)];
	}

	/** Size of the whole picture. A headset has one of its own. */
	static FIntPoint GetSize()
	{
		if (GEngine->IsStereoscopic3D())
		{
			IStereoRenderTargetManager* Targets = GEngine->StereoRenderingDevice->GetRenderTargetManager();
			if (Targets && Targets->ShouldUseSeparateRenderTarget())
			{
				uint32 Width = 0, Height = 0;
				Targets->CalculateRenderTargetSize(*GEngine->GameViewport->Viewport, Width, Height);
				return FIntPoint(Width, Height);
			}
		}
		return GEngine->GameViewport->Viewport->GetSizeXY();
	}
}

bool UStratumBenchmarkRun::IsHere(const UWorld* World)
{
	return World && UWorld::RemovePIEPrefix(World->GetOutermost()->GetName()) == StratumBenchmarkRun::Map;
}

void UStratumBenchmarkRun::Go(const UObject* WorldContext)
{
	const UWorld* World = GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::LogAndReturnNull);
	if (World)
	{
		UGameplayStatics::OpenLevel(World, StratumBenchmarkRun::Map, true, StratumBenchmarkRun::From + UWorld::RemovePIEPrefix(World->GetOutermost()->GetName()));
	}
}

FText UStratumBenchmarkRun::GetRoomName(FName Room)
{
	if (Room == TEXT("Lamps"))
	{
		return LOCTEXT("RoomLamps", "Many lamps");
	}
	if (Room == TEXT("Water"))
	{
		return LOCTEXT("RoomWater", "Water");
	}
	if (Room == TEXT("View"))
	{
		return LOCTEXT("RoomView", "Wide view");
	}
	return LOCTEXT("RoomCorridor", "Narrow corridor");
}

bool UStratumBenchmarkRun::ShouldCreateSubsystem(UObject* Outer) const
{
	FString Other;
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && IsHere(World) && !FParse::Value(FCommandLine::Get(), TEXT("StratumBench="), Other)
		&& !FParse::Value(FCommandLine::Get(), TEXT("StratumViews="), Other) && Super::ShouldCreateSubsystem(Outer);
}

void UStratumBenchmarkRun::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	FindRooms(InWorld);
	Start();
}

void UStratumBenchmarkRun::Deinitialize()
{
	SetLimits(false);
	Super::Deinitialize();
}

void UStratumBenchmarkRun::FindRooms(const UWorld& World)
{
	TArray<ACameraActor*> Cameras;
	for (TActorIterator<ACameraActor> It(&World); It; ++It)
	{
		if (It->Tags.Num() > 1)
		{
			Cameras.Add(*It);
		}
	}
	Cameras.Sort([](const ACameraActor& A, const ACameraActor& B) { return A.Tags[1].LexicalLess(B.Tags[1]); });
	for (ACameraActor* Camera : Cameras)
	{
		for (const FName& Tag : Camera->Tags)
		{
			FString Name = Tag.ToString();
			const bool bPath = Name.RemoveFromStart(TEXT("Path="));
			if (!bPath && !Name.RemoveFromStart(TEXT("Spot=")))
			{
				continue;
			}
			FRoom* Room = Rooms.FindByPredicate([&Name](const FRoom& Other) { return Other.Name == *Name; });
			if (!Room)
			{
				Room = &Rooms.AddDefaulted_GetRef();
				Room->Name = *Name;
			}
			if (bPath)
			{
				Room->Views.Add(Camera);
			}
			else
			{
				Room->Spot = Camera->GetActorTransform();
			}
		}
	}

	for (FRoom& Room : Rooms)
	{
		double Length = 0.0;
		for (int32 Index = 1; Index < Room.Views.Num(); ++Index)
		{
			Length += FVector::Dist(Room.Views[Index - 1]->GetActorLocation(), Room.Views[Index]->GetActorLocation());
		}
		double Gone = 0.0;
		double Yaw = 0.0;
		for (int32 Index = 0; Index < Room.Views.Num(); ++Index)
		{
			const FVector Location = Room.Views[Index]->GetActorLocation();
			const FRotator View = Room.Views[Index]->GetActorRotation();
			if (Index > 0)
			{
				Gone += FVector::Dist(Room.Views[Index - 1]->GetActorLocation(), Location);
			}
			// The short way round
			Yaw = Index > 0 ? Yaw + FRotator::NormalizeAxis(View.Yaw - Yaw) : View.Yaw;
			const float At = static_cast<float>(Length > 0.0 ? Gone / Length : 0.0);
			Room.Way.Points.Emplace(At, Location, FVector::ZeroVector, FVector::ZeroVector, CIM_CurveAutoClamped);
			Room.Turn.Points.Emplace(At, FVector2D(Yaw, View.Pitch), FVector2D::ZeroVector, FVector2D::ZeroVector, CIM_CurveAutoClamped);
		}
		Room.Way.AutoSetTangents();
		Room.Turn.AutoSetTangents();
	}
	if (Rooms.IsEmpty())
	{
		UE_LOG(LogStratum, Error, TEXT("Benchmark: no room in this map"));
	}
}

void UStratumBenchmarkRun::Start()
{
	Step = 0;
	Samples.Reset();
	Samples.SetNum(Rooms.Num());
	LastTime = FPlatformTime::Seconds();
	SetLimits(true);
	SetPhase(Rooms.IsEmpty() ? EPhase::Idle : EPhase::Wait);
}

void UStratumBenchmarkRun::Stop()
{
	if (IsRunning())
	{
		SetPhase(EPhase::Idle);
		SetLimits(false);
		Fly(false);
		UE_LOG(LogStratum, Display, TEXT("Benchmark: stopped"));
	}
}

void UStratumBenchmarkRun::Leave()
{
	SetPhase(EPhase::Idle);
	const FString Back = GetWorld()->URL.GetOption(StratumBenchmarkRun::From, nullptr);
	UGameplayStatics::OpenLevel(this, Back.IsEmpty() ? FName(*UGameMapsSettings::GetGameDefaultMap()) : FName(*Back));
}

FText UStratumBenchmarkRun::GetProgress() const
{
	if (!IsCounting())
	{
		return LOCTEXT("WarmUp", "stops the benchmark. It is warming up");
	}
	const int32 Room = Step % FMath::Max(Rooms.Num(), 1);
	return FText::Format(LOCTEXT("Progress", "stops the benchmark. Room {0} of {1}: {2}"), Room + 1, Rooms.Num(), GetRoomName(Rooms.IsValidIndex(Room) ? Rooms[Room].Name : FName()));
}

void UStratumBenchmarkRun::SetLimits(bool bOff)
{
	for (const TCHAR* Name : { TEXT("r.VSync"), TEXT("t.MaxFPS") })
	{
		IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Name);
		if (Variable && bOff)
		{
			Variable->Set(0, ECVF_SetByCode, StratumBenchmarkRun::Tag);
		}
	}
	if (!bOff)
	{
		IConsoleManager::Get().UnsetAllConsoleVariablesWithTag(StratumBenchmarkRun::Tag);
	}
}

double UStratumBenchmarkRun::GetLookTime() const
{
	return IsCounting() ? StratumBenchmarkRun::SettleTime + StratumBenchmarkRun::MeasureTime : StratumBenchmarkRun::WarmUpTime;
}

void UStratumBenchmarkRun::SetPhase(EPhase NewPhase)
{
	Phase = NewPhase;
	PhaseStart = FPlatformTime::Seconds();
}

void UStratumBenchmarkRun::Enter()
{
	AStratumCharacterBase& Body = *Player;
	const FRoom& Room = Rooms[Step % Rooms.Num()];
	// Stays like that for the whole flight. Only the key for the menu has to work.
	Body.Freeze();
	Body.EnableInput(nullptr);
	Fly(true);
	LeadTo(0.0);
	AStratumAtmosphere::Snap(this);
}

void UStratumBenchmarkRun::Fly(bool bOn)
{
	AStratumCharacterBase* Body = Player.Get();
	APlayerController* PC = Body ? Body->GetController<APlayerController>() : nullptr;
	if (!PC || bOn == Flight.IsValid())
	{
		return;
	}
	if (bOn)
	{
		ACameraActor* Camera = GetWorld()->SpawnActor<ACameraActor>();
		UCameraComponent* Lens = Camera->GetCameraComponent();
		Lens->bLockToHmd = false;
		Lens->bConstrainAspectRatio = false;
		if (const UCameraComponent* Eyes = Body->FindComponentByClass<UCameraComponent>())
		{
			Lens->SetFieldOfView(Eyes->FieldOfView);
			Lens->PostProcessSettings = Eyes->PostProcessSettings;
			Lens->PostProcessBlendWeight = Eyes->PostProcessBlendWeight;
		}
		// The lamp of the player is on most of the time in the game. Held a little lower and to the right, like there.
		const USpotLightComponent& Lamp = *Body->GetLampLight();
		USpotLightComponent* Light = NewObject<USpotLightComponent>(Camera);
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetupAttachment(Lens);
		Light->SetRelativeLocationAndRotation(FVector(5.0, 28.0, -58.0), FRotator(5.5, -2.7, 0.0));
		Light->IntensityUnits = Lamp.IntensityUnits;
		Light->bUseInverseSquaredFalloff = Lamp.bUseInverseSquaredFalloff;
		Light->LightFalloffExponent = Lamp.LightFalloffExponent;
		Light->Intensity = Lamp.Intensity;
		Light->LightColor = Lamp.LightColor;
		Light->AttenuationRadius = Lamp.AttenuationRadius;
		Light->InnerConeAngle = Lamp.InnerConeAngle;
		Light->OuterConeAngle = Lamp.OuterConeAngle;
		Light->RegisterComponent();
		Flight = Camera;
		PC->SetViewTarget(Camera);
		Body->SetActorHiddenInGame(true);
		return;
	}
	Flight->Destroy();
	Flight.Reset();
	// The camera of a spot is as high as the eyes of somebody who stands there
	constexpr double Eyes = 165.0;
	const FTransform& Spot = Rooms[0].Spot;
	Body->PlaceBody(Spot.GetLocation() + FVector(0.0, 0.0, Body->GetActorLocation().Z - Body->GetFeetZ() - Eyes), Spot.Rotator().Yaw);
	Body->Unfreeze();
	Body->GetCharacterMovement()->DisableMovement();
	Body->SetActorHiddenInGame(false);
	PC->SetViewTarget(Body);
	// Now and not with the next picture, because the menu opens where the player looks
	PC->PlayerCameraManager->UpdateCamera(0.f);
	AStratumAtmosphere::Snap(this);
}

void UStratumBenchmarkRun::LeadTo(double Part)
{
	if (!Flight.IsValid())
	{
		return;
	}
	const FRoom& Room = Rooms[Step % Rooms.Num()];
	const FVector Location = Room.Way.Eval(static_cast<float>(Part));
	const FVector2D Turn = Room.Turn.Eval(static_cast<float>(Part));
	Flight->SetActorLocationAndRotation(Location, FRotator(Turn.Y, Turn.X, 0.0));
	// Comes along, because rooms are there for whoever is in them
	Player->SetActorLocation(Location, false, nullptr, ETeleportType::TeleportPhysics);
}

void UStratumBenchmarkRun::Measure(double Frame)
{
	const float Card = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
	const float Processor = FPlatformTime::ToMilliseconds(FMath::Max(GGameThreadTime, GRenderThreadTime));
	FSamples& Now = Samples[Step % Rooms.Num()];
	Now.Frame.Add(static_cast<float>(Frame));
	Now.Card.Add(Card);
	Now.Processor.Add(Processor);
}

void UStratumBenchmarkRun::Tick(float DeltaTime)
{
	const double Now = FPlatformTime::Seconds();
	const double Frame = (Now - LastTime) * 1000.0;
	LastTime = Now;
	if (Phase == EPhase::Idle)
	{
		return;
	}
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	Player = PC ? Cast<AStratumCharacterBase>(PC->GetPawn()) : nullptr;
	if (!Player.IsValid())
	{
		return;
	}
	if (!bHeld)
	{
		// Nobody walks here, not even while the menu is open
		bHeld = true;
		Player->Controller->SetIgnoreMoveInput(true);
		Player->Controller->SetIgnoreLookInput(true);
	}
	const double Elapsed = Now - PhaseStart;

	switch (Phase)
	{
	case EPhase::Wait:
		if (Elapsed > StratumBenchmarkRun::FadeTime && !StratumBenchmarkRun::IsCompiling())
		{
			PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, StratumBenchmarkRun::FadeTime, FLinearColor::Black, false, true);
			SetPhase(EPhase::FadeOut);
		}
		break;

	case EPhase::FadeOut:
		if (Elapsed > StratumBenchmarkRun::FadeTime)
		{
			Enter();
			SetPhase(EPhase::Dark);
		}
		break;

	case EPhase::Dark:
		if (Elapsed > StratumBenchmarkRun::DarkTime)
		{
			if (!Player->HasFixedPace() || !UStratumUserSettings::Get()->bDarkBenchmark)
			{
				PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, StratumBenchmarkRun::FadeTime, FLinearColor::Black, false, true);
			}
			SetPhase(EPhase::Look);
		}
		break;

	case EPhase::Look:
		if (IsCounting() && Elapsed > StratumBenchmarkRun::SettleTime)
		{
			Measure(Frame);
		}
		if (Elapsed < GetLookTime())
		{
			LeadTo(Elapsed / GetLookTime());
		}
		else if (++Step < 2 * Rooms.Num())
		{
			PC->PlayerCameraManager->StartCameraFade(PC->PlayerCameraManager->FadeAmount, 1.f, StratumBenchmarkRun::FadeTime, FLinearColor::Black, false, true);
			SetPhase(EPhase::FadeOut);
		}
		else
		{
			Finish();
		}
		break;

	case EPhase::Show:
		if (UStratumMenu* Menu = GetWorld()->GetSubsystem<UStratumMenu>(); !Menu || Menu->ShowBenchmark())
		{
			SetPhase(EPhase::Idle);
		}
		break;

	default:
		break;
	}
}

FStratumBenchmarkPart UStratumBenchmarkRun::Sum(FName Room, const FSamples& Samples)
{
	FStratumBenchmarkPart Part;
	Part.Room = Room;
	Part.Pictures = Samples.Frame.Num();
	Part.Average = StratumBenchmarkRun::Average(Samples.Frame);
	Part.Card = StratumBenchmarkRun::Average(Samples.Card);
	Part.Processor = StratumBenchmarkRun::Average(Samples.Processor);
	TArray<float> Sorted = Samples.Frame;
	Sorted.Sort();
	Part.Most = StratumBenchmarkRun::Percentile(Sorted, 0.95);
	Part.Nearly = StratumBenchmarkRun::Percentile(Sorted, 0.99);
	return Part;
}

void UStratumBenchmarkRun::Finish()
{
	SetLimits(false);
	const bool bPaced = Player->HasFixedPace();
	UStratumUserSettings* Settings = UStratumUserSettings::Get();
	FStratumBenchmarks& Mine = bPaced ? Settings->VRBenchmarks : Settings->FlatBenchmarks;

	FStratumBenchmarkResult Result;
	FSamples Together;
	for (int32 Index = 0; Index < Rooms.Num(); ++Index)
	{
		FSamples& Of = Samples[Index];
		if (bPaced && !Of.Frame.IsEmpty())
		{
			// A headset shows a picture every so often, however fast it was made. So what counts is the work, and how often a picture missed its turn.
			TArray<float> Sorted = Of.Frame;
			Sorted.Sort();
			const float Turn = StratumBenchmarkRun::Percentile(Sorted, 0.1);
			for (int32 Picture = 0; Picture < Of.Frame.Num(); ++Picture)
			{
				Result.Missed += FMath::Max(FMath::RoundToInt32(Of.Frame[Picture] / Turn) - 1, 0);
				const float Work = FMath::Max(Of.Card[Picture], Of.Processor[Picture]);
				Of.Frame[Picture] = Of.Card[Picture] > 0.f ? Work : Of.Frame[Picture];
			}
		}
		Result.Rooms.Add(Sum(Rooms[Index].Name, Of));
		Together.Frame.Append(Of.Frame);
		Together.Card.Append(Of.Card);
		Together.Processor.Append(Of.Processor);
	}
	Result.All = Sum(NAME_None, Together);
	const FIntPoint Size = StratumBenchmarkRun::GetSize();
	Result.Width = Size.X;
	Result.Height = Size.Y;
	Result.Detail = static_cast<int32>((bPaced ? Settings->VRPicture : Settings->FlatPicture).GetLevel());
	Result.bRayTracing = StratumRayTracing::IsOn();
	if (Mine.Last.IsSet())
	{
		Mine.Before = Mine.Last;
	}
	Mine.Last = Result;
	Settings->SaveSettings();

	FString Table = TEXT("room,pictures,width,height,average,p95,p99,card,processor\n");
	for (int32 Index = 0; Index <= Result.Rooms.Num(); ++Index)
	{
		const FStratumBenchmarkPart& Part = Result.Rooms.IsValidIndex(Index) ? Result.Rooms[Index] : Result.All;
		const FString Row = FString::Printf(TEXT("%s,%d,%d,%d,%.2f,%.2f,%.2f,%.2f,%.2f"), Part.Room.IsNone() ? TEXT("All") : *Part.Room.ToString(), Part.Pictures, Result.Width, Result.Height,
			Part.Average, Part.Most, Part.Nearly, Part.Card, Part.Processor);
		UE_LOG(LogStratum, Display, TEXT("Benchmark: %s"), *Row);
		Table += Row + TEXT("\n");
	}
	UE_LOG(LogStratum, Display, TEXT("Benchmark: done, %d pictures missed"), Result.Missed);
	FFileHelper::SaveStringToFile(Table, *(FPaths::ProjectSavedDir() / TEXT("Benchmarks") / FDateTime::Now().ToString(TEXT("Game_%Y-%m-%d_%H-%M-%S.csv"))));
	Fly(false);
	SetPhase(EPhase::Show);
	if (FParse::Param(FCommandLine::Get(), TEXT("StratumBenchmarkQuit")))
	{
		SetPhase(EPhase::Idle);
		FPlatformMisc::RequestExit(false, TEXT("StratumBenchmarkQuit"));
	}
}

#undef LOCTEXT_NAMESPACE
