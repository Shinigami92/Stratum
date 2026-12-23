#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "StratumEditorTools.generated.h"

/** What the scripts in Tools/Editor need and Python cannot reach. Does nothing outside the editor. */
UCLASS()
class STRATUM_API UStratumEditorTools : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Renders the reflection captures of the open map. The result is stored in <map>_BuiltData and has to be saved. */
	UFUNCTION(BlueprintCallable, Category = "Stratum|Editor", meta = (DevelopmentOnly))
	static bool BuildReflections();
};
