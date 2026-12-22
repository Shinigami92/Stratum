#include "Mechanisms/StratumControl.h"

#include "Components/StaticMeshComponent.h"
#include "Mechanisms/StratumMover.h"
#include "Stratum.h"

AStratumControl::AStratumControl()
{
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	SetRootComponent(Mesh);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));

#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

void AStratumControl::AddFocus()
{
	++FocusCount;
	UpdateHighlight();
}

void AStratumControl::RemoveFocus()
{
	--FocusCount;
	UpdateHighlight();
}

void AStratumControl::BeginInteract(const FStratumInteraction& Interaction)
{
	++PressCount;
	UpdateHighlight();

	if (!Target)
	{
		UE_LOG(LogStratum, Warning, TEXT("%s has no target"), *GetName());
		return;
	}
	switch (Action)
	{
	case EStratumControlAction::Toggle:			Target->Toggle(); break;
	case EStratumControlAction::MoveToStart:	Target->MoveTo(false); break;
	case EStratumControlAction::MoveToEnd:		Target->MoveTo(true); break;
	}
}

void AStratumControl::EndInteract(const FStratumInteraction& Interaction)
{
	--PressCount;
	UpdateHighlight();
}

void AStratumControl::UpdateHighlight()
{
	const float Highlight = PressCount > 0 ? 1.f : FocusCount > 0 ? 0.4f : 0.f;
	Mesh->SetCustomPrimitiveDataFloat(HighlightDataIndex, Highlight);
}
