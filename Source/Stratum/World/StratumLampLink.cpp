#include "World/StratumLampLink.h"

#include "Components/SpotLightComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/PackageName.h"
#include "Player/StratumCharacterBase.h"
#include "Stratum.h"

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
	const USpotLightComponent* Light = Player ? Player->GetLampLight() : nullptr;
	if (!Values)
	{
		return;
	}

	static const FName PositionName(TEXT("LampPosition"));
	static const FName DirectionName(TEXT("LampDirection"));
	const FVector Position = Light ? Light->GetComponentLocation() : FVector::ZeroVector;
	const FVector Direction = Light ? Light->GetForwardVector() : FVector::ForwardVector;
	const bool bOn = Light && Player->IsLampOn();
	Values->SetVectorParameterValue(PositionName, FLinearColor(Position.X, Position.Y, Position.Z, bOn ? 1.f : 0.f));
	Values->SetVectorParameterValue(DirectionName, FLinearColor(Direction.X, Direction.Y, Direction.Z, Light ? Light->GetCosHalfConeAngle() : 1.f));
}
