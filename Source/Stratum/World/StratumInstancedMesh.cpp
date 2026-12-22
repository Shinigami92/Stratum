#include "World/StratumInstancedMesh.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"

AStratumInstancedMesh::AStratumInstancedMesh()
{
	PrimaryActorTick.bCanEverTick = false;

	Instances = CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("Instances"));
	SetRootComponent(Instances);
	Instances->SetMobility(EComponentMobility::Static);
	// The default drops railings and wall detail much too close to the camera. See the renderer section in docs/DESIGN.md.
	Instances->InstanceLODDistanceScale = 3.0f;
}
