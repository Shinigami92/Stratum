// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

#include "Stratum.h"

#include "Core/StratumRayTracing.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CoreDelegates.h"
#include "Modules/ModuleManager.h"

class FStratumModule : public FDefaultGameModuleImpl
{
public:
	virtual void StartupModule() override
	{
		// As early as the settings can be read, before the world loads.
		StartHandle = FCoreDelegates::GetOnPostEngineInit().AddLambda([]
		{
			if (StratumRayTracing::FollowChoice())
			{
				FPlatformMisc::RequestExit(false, TEXT("ray tracing takes over"));
			}
		});
	}

	virtual void ShutdownModule() override
	{
		FCoreDelegates::GetOnPostEngineInit().Remove(StartHandle);
	}

private:
	FDelegateHandle StartHandle;
};

IMPLEMENT_PRIMARY_GAME_MODULE(FStratumModule, Stratum, "Stratum");

DEFINE_LOG_CATEGORY(LogStratum)