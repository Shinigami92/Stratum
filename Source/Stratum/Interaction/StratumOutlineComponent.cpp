#include "Interaction/StratumOutlineComponent.h"

#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"

UStratumOutlineComponent::UStratumOutlineComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	SetMobility(EComponentMobility::Movable);
	SetCollisionProfileName(TEXT("NoCollision"));
	SetGenerateOverlapEvents(false);
	SetCanEverAffectNavigation(false);
	SetCastShadow(false);
	bReceivesDecals = false;
	bAffectDistanceFieldLighting = false;
	bAffectDynamicIndirectLighting = false;
	bVisibleInRayTracing = false;
	bVisibleInReflectionCaptures = false;
	// Not the visible flag, that one belongs to AStratumLoadArea
	bHiddenInGame = true;
}

void UStratumOutlineComponent::Show(UStaticMeshComponent& Part, bool bShow)
{
	UStratumOutlineComponent* Edge = nullptr;
	for (USceneComponent* Child : Part.GetAttachChildren())
	{
		Edge = Edge ? Edge : Cast<UStratumOutlineComponent>(Child);
	}
	if (!Edge)
	{
		UStaticMesh* Mesh = bShow ? Part.GetStaticMesh() : nullptr;
		const UStratumMeshOutline* Data = Mesh ? Mesh->GetAssetUserData<UStratumMeshOutline>() : nullptr;
		if (!Data || !Data->Outline || !Part.GetOwner())
		{
			return;
		}
		Edge = NewObject<UStratumOutlineComponent>(Part.GetOwner(), NAME_None, RF_Transient);
		Edge->SetupAttachment(&Part);
		Edge->SetStaticMesh(Data->Outline);
		Edge->RegisterComponent();
	}
	if (Edge->bWanted != bShow)
	{
		Edge->bWanted = bShow;
		Edge->SetComponentTickEnabled(true);
	}
}

void UStratumOutlineComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	constexpr float FadeIn = 0.14f;
	constexpr float FadeOut = 0.25f;
	Strength = FMath::FInterpConstantTo(Strength, bWanted ? 1.f : 0.f, DeltaTime, 1.f / (bWanted ? FadeIn : FadeOut));
	SetCustomPrimitiveDataFloat(StrengthDataIndex, FMath::SmoothStep(0.f, 1.f, Strength));
	SetHiddenInGame(Strength <= 0.f);
	if (Strength == (bWanted ? 1.f : 0.f))
	{
		SetComponentTickEnabled(false);
	}
}
