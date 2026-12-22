#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StratumInstancedMesh.generated.h"

class UHierarchicalInstancedStaticMeshComponent;

/** Many copies of one mesh in one actor. Used for the repeating structure of the world. */
UCLASS()
class STRATUM_API AStratumInstancedMesh : public AActor
{
	GENERATED_BODY()

public:
	AStratumInstancedMesh();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Instances")
	TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Instances;
};
