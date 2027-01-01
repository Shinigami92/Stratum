#include "Dev/StratumBenchmark.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SpotLightComponent.h"
#include "Dev/StratumPlaytest.h"
#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Mechanisms/StratumMover.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Player/StratumBodyComponent.h"
#include "Player/StratumCharacterBase.h"
#include "RenderTimer.h"
#include "StereoRenderTargetManager.h"
#include "Stratum.h"
#include "UnrealClient.h"
#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif

namespace
{
	const FName BenchTag(TEXT("Bench"));
	constexpr double WarmUpPerView = 1.0;
	constexpr double SettleTime = 2.5;
	constexpr double MeasureTime = 4.0;
	constexpr double ScreenshotTime = 0.5;

	double Average(const TArray<double>& Values)
	{
		double Sum = 0.0;
		for (const double Value : Values)
		{
			Sum += Value;
		}
		return Values.IsEmpty() ? 0.0 : Sum / Values.Num();
	}

	double Percentile(TArray<double> Values, double Fraction)
	{
		if (Values.IsEmpty())
		{
			return 0.0;
		}
		Values.Sort();
		return Values[FMath::Min(FMath::FloorToInt32(Values.Num() * Fraction), Values.Num() - 1)];
	}

	bool IsCompiling()
	{
#if WITH_EDITOR
		return FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
#else
		return false;
#endif
	}
}

bool UStratumBenchmark::ShouldCreateSubsystem(UObject* Outer) const
{
	FString Value;
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && FParse::Value(FCommandLine::Get(), TEXT("StratumBench="), Value) && Super::ShouldCreateSubsystem(Outer);
}

void UStratumBenchmark::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	FParse::Value(FCommandLine::Get(), TEXT("StratumBench="), Label);

	// Optional: only views whose name starts with one of these (04+11), and all cameras turned by this many degrees.
	FString OnlyView;
	FParse::Value(FCommandLine::Get(), TEXT("StratumBenchView="), OnlyView);
	TArray<FString> Wanted;
	OnlyView.ParseIntoArray(Wanted, TEXT("+"));
	float ExtraYaw = 0.0f;
	FParse::Value(FCommandLine::Get(), TEXT("StratumBenchYaw="), ExtraYaw);

	for (TActorIterator<ACameraActor> It(&InWorld); It; ++It)
	{
		if (It->Tags.Num() >= 2 && It->Tags[0] == BenchTag && 
			(Wanted.IsEmpty() || Wanted.ContainsByPredicate([&It](const FString& Part) { return It->Tags[1].ToString().StartsWith(Part); })))
		{
			It->AddActorWorldRotation(FRotator(0.0f, ExtraYaw, 0.0f));
			Views.Add(*It);
		}
	}
	Views.Sort([](const TWeakObjectPtr<ACameraActor>& A, const TWeakObjectPtr<ACameraActor>& B) { return A->Tags[1].LexicalLess(B->Tags[1]); });
	// Optional: every view once more without the actors whose name in the editor starts with this. A+B gives two more, A,B hides both at once.
	FString Hide;
	FParse::Value(FCommandLine::Get(), TEXT("StratumBenchHide="), Hide, false);
	TArray<FString> Hides;
	Hide.ParseIntoArray(Hides, TEXT("+"));
	const TArray<TWeakObjectPtr<ACameraActor>> Cameras = Hides.IsEmpty() ? TArray<TWeakObjectPtr<ACameraActor>>() : Views;
	for (const TWeakObjectPtr<ACameraActor>& Camera : Cameras)
	{
		Views.RemoveSingle(Camera);
		Views.Add(Camera);
		for (const FString& Part : Hides)
		{
			ACameraActor* Copy = InWorld.SpawnActor<ACameraActor>(Camera->GetActorLocation(), Camera->GetActorRotation());
			Copy->GetCameraComponent()->SetFieldOfView(Camera->GetCameraComponent()->FieldOfView);
			Copy->GetCameraComponent()->SetConstraintAspectRatio(Camera->GetCameraComponent()->bConstrainAspectRatio);
			Copy->Tags = { BenchTag, FName(*(Camera->Tags[1].ToString() + TEXT(" without ") + Part.Replace(TEXT(","), TEXT(" ")))) };
			Hidden.Add(Copy, Part);
			Views.Add(Copy);
		}
	}
	if (Views.IsEmpty() && OnlyView != TEXT("Body"))
	{
		UE_LOG(LogStratum, Error, TEXT("Benchmark: no matching cameras tagged Bench in this map"));
		Phase = EPhase::Done;
		FPlatformMisc::RequestExit(false);
		return;
	}

	for (const TCHAR* Name : { TEXT("r.VSync"), TEXT("t.MaxFPS") })
	{
		IConsoleManager::Get().FindConsoleVariable(Name)->Set(0, ECVF_SetByCode);
	}
	Output = TEXT("view,frames,width,height,frame_avg,frame_p99,gpu_avg,gpu_p99,game_avg,render_avg\n");
	LastTime = FPlatformTime::Seconds();
	SetPhase(EPhase::WarmUp);
}

void UStratumBenchmark::AddBodyView()
{
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	UStratumBodyComponent* Body = Pawn ? Pawn->FindComponentByClass<UStratumBodyComponent>() : nullptr;
	if (!Body)
	{
		return;
	}
	bBodyAdded = true;

	FString OnlyView;
	FParse::Value(FCommandLine::Get(), TEXT("StratumBenchView="), OnlyView);
	const FString Name = TEXT("Body");
	if (!OnlyView.IsEmpty() && !Name.StartsWith(OnlyView))
	{
		return;
	}
	// The pawn has to look down as well, or it hides its body. Normally only its own view shows it.
	const FRotator Down(-60.0, Pawn->GetActorRotation().Yaw, 0.0);
	PC->SetControlRotation(Down);
	Body->SetOnlyOwnerSee(false);
	ACameraActor* Camera = GetWorld()->SpawnActor<ACameraActor>(Pawn->GetPawnViewLocation(), Down);
	Camera->GetCameraComponent()->SetFieldOfView(90.f);
	Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
	Camera->Tags = { BenchTag, FName(*Name) };
	Views.Add(Camera);
}

void UStratumBenchmark::ShowView(int32 Index)
{
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (PC && Views[Index].IsValid() && PC->GetViewTarget() != Views[Index].Get())
	{
		if (const APawn* Pawn = PC->GetPawn())
		{
			PlayerStart = PlayerStart.Get(Pawn->GetActorLocation());
			Stratum::TakePlayerAlong(GetWorld(), *PlayerStart, Views[Index]->GetActorLocation(), Views[Index]->GetActorRotation());
			const AStratumCharacterBase* Character = Cast<AStratumCharacterBase>(Pawn);
			if (Character && FParse::Param(FCommandLine::Get(), TEXT("StratumBenchLamp")))
			{
				// One for all views. Held a little lower and to the right, as on the flat screen
				if (!Lamp)
				{
					const USpotLightComponent& Own = *Character->GetLampLight();
					Lamp = NewObject<USpotLightComponent>(this);
					Lamp->SetMobility(EComponentMobility::Movable);
					Lamp->IntensityUnits = Own.IntensityUnits;
					Lamp->bUseInverseSquaredFalloff = Own.bUseInverseSquaredFalloff;
					Lamp->LightFalloffExponent = Own.LightFalloffExponent;
					Lamp->Intensity = Own.Intensity;
					Lamp->LightColor = Own.LightColor;
					Lamp->AttenuationRadius = Own.AttenuationRadius;
					Lamp->InnerConeAngle = Own.InnerConeAngle;
					Lamp->OuterConeAngle = Own.OuterConeAngle;
					Lamp->RegisterComponentWithWorld(GetWorld());
				}
				const FTransform Eyes(Views[Index]->GetActorRotation(), Views[Index]->GetActorLocation());
				Lamp->SetWorldTransform(FTransform(FRotator(5.5, -2.7, 0.0), FVector(5.0, 28.0, -58.0)) * Eyes);
			}
		}
		PC->SetViewTarget(Views[Index].Get());
#if WITH_EDITOR
		if (!Hidden.IsEmpty())
		{
			TArray<FString> Parts;
			Hidden.FindRef(Views[Index].Get()).ParseIntoArray(Parts, TEXT(","));
			for (TActorIterator<AActor> It(GetWorld()); It; ++It)
			{
				const bool bHide = Parts.ContainsByPredicate([&It](const FString& Part) { return It->GetActorLabel().StartsWith(Part); });
				if (bHide != HiddenNow.Contains(*It))
				{
					It->SetActorHiddenInGame(bHide);
					bHide ? (void)HiddenNow.Add(*It) : (void)HiddenNow.Remove(*It);
				}
			}
		}
#endif
	}
}

bool UStratumBenchmark::IsUnderWay()
{
	FString Name;
	if (!FParse::Value(FCommandLine::Get(), TEXT("StratumBenchSend="), Name))
	{
		return false;
	}
	for (TActorIterator<AStratumMover> It(GetWorld()); It; ++It)
	{
		if (Stratum::GetLabel(*It) == Name)
		{
			if (!bSent)
			{
				bSent = true;
				It->MoveTo(true);
				return true;
			}
			return It->GetProgress() < 1.f;
		}
	}
	UE_CLOG(!bSent, LogStratum, Error, TEXT("Benchmark: there is no mover %s"), *Name);
	bSent = true;
	return false;
}

void UStratumBenchmark::SetPhase(EPhase NewPhase)
{
	Phase = NewPhase;
	PhaseStart = FPlatformTime::Seconds();
}

void UStratumBenchmark::Tick(float DeltaTime)
{
	const double Now = FPlatformTime::Seconds();
	const double FrameMs = (Now - LastTime) * 1000.0;
	LastTime = Now;
	const double Elapsed = Now - PhaseStart;

	switch (Phase)
	{
	case EPhase::WarmUp:
		if (!bBodyAdded)
		{
			AddBodyView();
		}
		if (IsUnderWay())
		{
			PhaseStart = Now;
			break;
		}
		// Look at everything once, so shaders and streaming are done before anything is measured.
		// Its clock stands still while something compiles. Beginning again would never end in a large map, where every place brings something new.
		if (IsCompiling())
		{
			PhaseStart += FrameMs / 1000.0;
		}
		if (Views.IsEmpty())
		{
			break;
		}
		ShowView(FMath::Min(FMath::FloorToInt32(Elapsed / WarmUpPerView), Views.Num() - 1));
		if (Elapsed > WarmUpPerView * Views.Num())
		{
			SetPhase(EPhase::Settle);
		}
		break;

	case EPhase::Settle:
		ShowView(ViewIndex);
		if (Elapsed > SettleTime)
		{
			Samples = FSamples();
			SetPhase(EPhase::Measure);
		}
		break;

	case EPhase::Measure:
		Samples.Frame.Add(FrameMs);
		Samples.GPU.Add(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
		Samples.Game.Add(FPlatformTime::ToMilliseconds(GGameThreadTime));
		Samples.Render.Add(FPlatformTime::ToMilliseconds(GRenderThreadTime));
		if (Elapsed > MeasureTime)
		{
			WriteRow();
			if (FParse::Param(FCommandLine::Get(), TEXT("StratumBenchProfile")))
			{
				// Writes the GPU time of every pass to the log.
				GEngine->Exec(GetWorld(), TEXT("ProfileGPU"));
			}
			const FString File = FPaths::ProjectSavedDir() / TEXT("Benchmarks") / Label / Views[ViewIndex]->Tags[1].ToString() + TEXT(".png");
			FScreenshotRequest::RequestScreenshot(File, false, false);
			SetPhase(EPhase::Screenshot);
		}
		break;

	case EPhase::Screenshot:
		if (Elapsed > ScreenshotTime)
		{
			if (++ViewIndex < Views.Num())
			{
				SetPhase(EPhase::Settle);
			}
			else
			{
				Finish();
			}
		}
		break;

	case EPhase::Done:
		break;
	}
}

void UStratumBenchmark::WriteRow()
{
	// Size of the whole image. In stereo a headset has its own target; the emulated one draws both eyes into the window.
	FIntPoint Size = GEngine->GameViewport->Viewport->GetSizeXY();
	if (GEngine->IsStereoscopic3D())
	{
		IStereoRenderTargetManager* Targets = GEngine->StereoRenderingDevice->GetRenderTargetManager();
		if (Targets && Targets->ShouldUseSeparateRenderTarget())
		{
			uint32 Width = 0, Height = 0;
			Targets->CalculateRenderTargetSize(*GEngine->GameViewport->Viewport, Width, Height);
			Size = FIntPoint(Width, Height);
		}
	}

	const FString Row = FString::Printf(TEXT("%s,%d,%d,%d,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f"), *Views[ViewIndex]->Tags[1].ToString(), Samples.Frame.Num(), Size.X, Size.Y,
		Average(Samples.Frame), Percentile(Samples.Frame, 0.99), Average(Samples.GPU), Percentile(Samples.GPU, 0.99), Average(Samples.Game), Average(Samples.Render));
	UE_LOG(LogStratum, Display, TEXT("Benchmark %s: %s"), *Label, *Row);
	Output += Row + TEXT("\n");
	// After every view, so that a run which is stopped leaves what it has
	FFileHelper::SaveStringToFile(Output, *(FPaths::ProjectSavedDir() / TEXT("Benchmarks") / Label + TEXT(".csv")));
}

void UStratumBenchmark::Finish()
{
	UE_LOG(LogStratum, Display, TEXT("Benchmark %s written to Saved/Benchmarks/%s.csv"), *Label, *Label);
	SetPhase(EPhase::Done);
	FPlatformMisc::RequestExit(false);
}
