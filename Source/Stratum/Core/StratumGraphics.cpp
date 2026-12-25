#include "Core/StratumGraphics.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/Level.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace StratumGraphics
{
	/** Mark the changed variables, so they can be taken back. */
	const FName ShadowTag(TEXT("StratumShadows"));
	const FName DistanceTag(TEXT("StratumDistance"));

	/** Built by Tools/Editor/build_effects.py. A new effect has to be added here. */
	const FName ParticleMeshes[] = { TEXT("SM_Dust"), TEXT("SM_Drops"), TEXT("SM_Steam"), TEXT("SM_Sparks") };
	/** Built by kit_lib.haze_material. The mist itself always stays, because it hides where the world ends. Only the wisps in it cost much. */
	const FName MistMaterial(TEXT("M_Haze"));
	constexpr int32 WispIndex = 4;

	struct FVariable
	{
		const TCHAR* Name;
		float Value;
	};

	static void Set(std::initializer_list<FVariable> Variables, FName Tag)
	{
		for (const FVariable& Wanted : Variables)
		{
			if (IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Wanted.Name))
			{
				Variable->Set(Wanted.Value, ECVF_SetByCode, Tag);
			}
		}
	}

	static void Unset(FName Tag)
	{
		IConsoleManager::Get().UnsetAllConsoleVariablesWithTag(Tag, ECVF_SetByCode);
	}

	static void SetShadows(EStratumDetail Detail)
	{
		// Both rows name the same variables, so one can follow the other directly.
		switch (Detail)
		{
		case EStratumDetail::Low:
			Set({ { TEXT("r.ShadowQuality"), 0.f }, { TEXT("r.Shadow.MaxResolution"), 1024.f }, { TEXT("r.Shadow.RadiusThreshold"), 0.04f } }, ShadowTag);
			break;
		case EStratumDetail::Medium:
			Set({ { TEXT("r.ShadowQuality"), 3.f }, { TEXT("r.Shadow.MaxResolution"), 1024.f }, { TEXT("r.Shadow.RadiusThreshold"), 0.04f } }, ShadowTag);
			break;
		default:
			Unset(ShadowTag);
			break;
		}
	}

	static void SetDistance(EStratumDetail Detail)
	{
		// Instances and single meshes count in opposite directions. The first one builds all meshes anew, which takes a moment.
		switch (Detail)
		{
		case EStratumDetail::Low:
			Set({ { TEXT("foliage.LODDistanceScale"), 0.5f }, { TEXT("r.StaticMeshLODDistanceScale"), 2.f } }, DistanceTag);
			break;
		case EStratumDetail::Medium:
			Set({ { TEXT("foliage.LODDistanceScale"), 0.75f }, { TEXT("r.StaticMeshLODDistanceScale"), 1.33f } }, DistanceTag);
			break;
		case EStratumDetail::VeryHigh:
			Set({ { TEXT("foliage.LODDistanceScale"), 1.5f }, { TEXT("r.StaticMeshLODDistanceScale"), 0.67f } }, DistanceTag);
			break;
		default:
			Unset(DistanceTag);
			break;
		}
	}
}

bool UStratumGraphics::ShouldCreateSubsystem(UObject* Outer) const
{
	FString Bench;
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && !FParse::Value(FCommandLine::Get(), TEXT("StratumBench="), Bench) && Super::ShouldCreateSubsystem(Outer);
}

void UStratumGraphics::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	LevelHandle = FWorldDelegates::LevelAddedToWorld.AddUObject(this, &UStratumGraphics::OnLevelAdded);
}

void UStratumGraphics::Deinitialize()
{
	FWorldDelegates::LevelAddedToWorld.Remove(LevelHandle);
	Super::Deinitialize();
}

void UStratumGraphics::OnWorldEndPlay(UWorld& InWorld)
{
	// These belong to the engine and not to the world, so the next world or the editor must not inherit them.
	Field = nullptr;
	Apply(FStratumPicture());
	Super::OnWorldEndPlay(InWorld);
}

void UStratumGraphics::Follow(const UObject* World, FPictureField InField)
{
	const UWorld* Place = World ? World->GetWorld() : nullptr;
	if (UStratumGraphics* Graphics = Place ? Place->GetSubsystem<UStratumGraphics>() : nullptr)
	{
		Graphics->Field = InField;
	}
}

float UStratumGraphics::GetGamma(float Brightness, float Normal)
{
	// 50 to 150 % is as far as black stays black and lamps don't wash out.
	return Normal * FMath::Pow(1.37f, (FMath::Clamp(Brightness, 50.f, 150.f) - 100.f) / 50.f);
}

void UStratumGraphics::Tick(float DeltaTime)
{
	const FStratumPicture& Wanted = UStratumUserSettings::Get()->*Field;
	if (Wanted != Applied)
	{
		Apply(Wanted);
	}
}

void UStratumGraphics::Apply(const FStratumPicture& Wanted)
{
	const FStratumPicture Old = Applied;
	Applied = Wanted;
	if (Wanted.Brightness != Old.Brightness)
	{
		// The last step of the picture, so it doesn't touch the exposure that the maps set themselves.
		if (!NormalGamma.IsSet())
		{
			NormalGamma = GEngine->DisplayGamma;
		}
		GEngine->DisplayGamma = GetGamma(Wanted.Brightness, NormalGamma.GetValue());
	}
	if (Wanted.Shadows != Old.Shadows)
	{
		StratumGraphics::SetShadows(Wanted.Shadows);
	}
	if (Wanted.Distance != Old.Distance)
	{
		StratumGraphics::SetDistance(Wanted.Distance);
	}
	if (Wanted.Particles != Old.Particles)
	{
		for (const ULevel* Level : GetWorldRef().GetLevels())
		{
			if (Level && Level->bIsVisible)
			{
				ApplyParticles(*Level);
			}
		}
	}
}

void UStratumGraphics::OnLevelAdded(ULevel* Level, UWorld* World)
{
	// A new level comes with everything on.
	if (Level && World == GetWorld() && Applied.Particles < EStratumDetail::High)
	{
		ApplyParticles(*Level);
	}
}

void UStratumGraphics::ApplyParticles(const ULevel& Level) const
{
	const bool bParticles = Applied.Particles > EStratumDetail::Low;
	const bool bWisps = Applied.Particles > EStratumDetail::Medium;
	for (const AActor* Actor : Level.Actors)
	{
		if (!Actor)
		{
			continue;
		}
		TInlineComponentArray<UStaticMeshComponent*> Components(Actor);
		for (UStaticMeshComponent* Component : Components)
		{
			const UStaticMesh* Mesh = Component->GetStaticMesh();
			if (!Mesh)
			{
				continue;
			}
			if (MakeArrayView(StratumGraphics::ParticleMeshes).Contains(Mesh->GetFName()))
			{
				// Not the visibility: AStratumLoadArea shows and hides whole places with it.
				Component->SetRenderInMainPass(bParticles);
				Component->SetRenderInDepthPass(bParticles);
				continue;
			}
			const UMaterialInterface* Material = Component->GetMaterial(0);
			const UMaterial* Base = Material ? Material->GetMaterial() : nullptr;
			const TArray<float>& MadeWith = Component->GetDefaultCustomPrimitiveData().Data;
			if (Base && Base->GetFName() == StratumGraphics::MistMaterial && MadeWith.IsValidIndex(StratumGraphics::WispIndex))
			{
				Component->SetCustomPrimitiveDataFloat(StratumGraphics::WispIndex, bWisps ? MadeWith[StratumGraphics::WispIndex] : 0.f);
			}
		}
	}
}
