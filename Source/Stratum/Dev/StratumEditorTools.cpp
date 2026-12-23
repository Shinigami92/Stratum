#include "Dev/StratumEditorTools.h"

#if WITH_EDITOR
#include "Editor.h"
#include "Engine/Level.h"
#include "Engine/MapBuildDataRegistry.h"
#include "Engine/World.h"
#endif

bool UStratumEditorTools::BuildReflections()
{
#if WITH_EDITOR
	UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
	if (World && World->Scene)
	{
		GEditor->BuildReflectionCaptures(World);
		return World->PersistentLevel->MapBuildData != nullptr;
	}
#endif
	return false;
}
