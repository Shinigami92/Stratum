#include "World/StratumLampLink.h"

#include "Components/SpotLightComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/PackageName.h"
#include "Player/StratumCharacterBase.h"
#include "Stratum.h"
#include "UObject/UObjectIterator.h"

namespace
{
	/** Of the forward renderer, for the shadows of all lights that reach the same place. */
	constexpr int32 LampChannels = 4;
	/** Seconds between two searches for lights around the lamp, and how far beyond its own reach they are looked for, in cm. */
	constexpr double LampSearchTime = 0.25;
	constexpr double LampSearchMargin = 1000.0;

	TAutoConsoleVariable<bool> CVarLampApart(TEXT("stratum.LampApart"), true, TEXT("Whether the lamp of the player gets a new shadow channel when it meets another light with shadows."));

	/** Set by "Distant detail" in the menu, see StratumGraphics.cpp. */
	TAutoConsoleVariable<float> CVarWallReach(TEXT("stratum.WallReach"), 3.f, TEXT("How far away walls keep the colors of their texture, 1 is 130 m."));
	TAutoConsoleVariable<float> CVarWallRelief(TEXT("stratum.WallRelief"), 3.f, TEXT("How far away walls keep their relief, 1 is 60 m."));
	TAutoConsoleVariable<float> CVarWallContrast(TEXT("stratum.WallContrast"), 3.f, TEXT("How much stronger the texture of walls gets far away, where fine contrast is lost, 1 is not at all."));
}

bool UStratumLampLink::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UStratumLampLink::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);

	static const TCHAR* Package = TEXT("/Game/Stratum/Greybox/MPC_Stratum");
	if (!FPackageName::DoesPackageExist(Package))
	{
		UE_LOG(LogStratum, Verbose, TEXT("There is no %s, so no material knows about the lamp"), Package);
		return;
	}
	Collection = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Stratum/Greybox/MPC_Stratum.MPC_Stratum"));
	if (Collection)
	{
		static const IConsoleVariable* const Forward = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ForwardShading"));
		bForward = Forward && Forward->GetBool();
		// The lamp hangs on the camera, and that one is only in its place after all actors have moved.
		UpdateHandle = FWorldDelegates::OnWorldPostActorTick.AddUObject(this, &UStratumLampLink::Update);
	}
}

void UStratumLampLink::Deinitialize()
{
	FWorldDelegates::OnWorldPostActorTick.Remove(UpdateHandle);
	Super::Deinitialize();
}

void UStratumLampLink::Update(UWorld* World, ELevelTick TickType, float DeltaSeconds)
{
	if (World != GetWorld() || !Collection)
	{
		return;
	}
	UMaterialParameterCollectionInstance* Values = World->GetParameterCollectionInstance(Collection);
	const APlayerController* PC = World->GetFirstPlayerController();
	const AStratumCharacterBase* Player = PC ? Cast<AStratumCharacterBase>(PC->GetPawn()) : nullptr;
	USpotLightComponent* Light = Player ? Player->GetLampLight() : nullptr;
	if (Light && bForward && CVarLampApart.GetValueOnGameThread())
	{
		KeepApart(*Light, Player->IsLampOn());
	}
	if (!Values)
	{
		return;
	}

	static const FName ReachName(TEXT("WallReach"));
	static const FName PositionName(TEXT("LampPosition"));
	static const FName DirectionName(TEXT("LampDirection"));
	const FVector Position = Light ? Light->GetComponentLocation() : FVector::ZeroVector;
	const FVector Direction = Light ? Light->GetForwardVector() : FVector::ForwardVector;
	const bool bOn = Light && Player->IsLampOn();
	Values->SetVectorParameterValue(ReachName, FLinearColor(CVarWallRelief.GetValueOnGameThread(), CVarWallReach.GetValueOnGameThread(), CVarWallContrast.GetValueOnGameThread()));
	Values->SetVectorParameterValue(PositionName, FLinearColor(Position.X, Position.Y, Position.Z, bOn ? 1.f : 0.f));
	Values->SetVectorParameterValue(DirectionName, FLinearColor(Direction.X, Direction.Y, Direction.Z, Light ? Light->GetCosHalfConeAngle() : 1.f));
}

void UStratumLampLink::KeepApart(USpotLightComponent& Lamp, bool bOn)
{
	const bool bNew = bOn && !bWasOn;
	bWasOn = bOn;
	if (!bOn)
	{
		return;
	}

	UWorld* World = GetWorld();
	if (bNew || World->GetTimeSeconds() >= NextSearch)
	{
		NextSearch = World->GetTimeSeconds() + LampSearchTime;
		Around.Reset();
		// The cone may turn anywhere until the next search
		const FBoxSphereBounds Near(FSphere(Lamp.GetComponentLocation(), Lamp.AttenuationRadius + LampSearchMargin));
		for (TObjectIterator<ULightComponent> It; It; ++It)
		{
			if (*It != &Lamp && It->GetWorld() == World && It->SceneProxy && It->CastShadows && It->CastDynamicShadows && It->AffectsBounds(Near))
			{
				Around.Add(*It);
			}
		}
	}

	// The same question the renderer asks when it looks for a free channel
	const FBoxSphereBounds Cone(Lamp.GetBoundingSphere());
	TSet<const FLightSceneProxy*> Now;
	for (const TWeakObjectPtr<ULightComponent>& Other : Around)
	{
		if (Other.IsValid() && Other->SceneProxy && Other->AffectsBounds(Cone))
		{
			Now.Add(Other->SceneProxy);
		}
	}
	// It may have found no free channel in a crowd, and gets its shadow back behind it
	const bool bAlone = Apart.Num() >= LampChannels && Now.Num() < LampChannels;
	if (bNew)
	{
		Apart = MoveTemp(Now);
	}
	else if (bAlone || !Apart.Includes(Now))
	{
		UE_LOG(LogStratum, Verbose, TEXT("The lamp of the player gets a new shadow channel, %d lights with shadows around it"), Now.Num());
		Apart = MoveTemp(Now);
		Lamp.MarkRenderStateDirty();
	}
}
