#include "Core/StratumRayTracing.h"

#include "Core/StratumUserSettings.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformProcess.h"
#include "HAL/PlatformProperties.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "RHIGlobals.h"
#include "Stratum.h"

#define LOCTEXT_NAMESPACE "StratumRayTracing"

namespace StratumRayTracing
{
	/** Beside Stratum.exe, a whole game of its own. See Tools/release.sh. */
	const TCHAR* const Folder = TEXT("RayTracing");
	/** The other build was started by this one, so it stays, whatever was chosen. */
	const TCHAR* const Switched = TEXT("StratumSwitched");

	/** The program of the other build in a packaged game. Empty if it isn't there. */
	static FString FindOther()
	{
		const FString Root = FPaths::ConvertRelativePathToFull(FPaths::RootDir());
		const FString Place = (IsOn() ? Root / TEXT("..") : Root / Folder) / TEXT("Stratum/Binaries/Win64");
		TArray<FString> Programs;
		IFileManager::Get().FindFiles(Programs, *(Place / TEXT("Stratum*.exe")), true, false);
		if (Programs.IsEmpty())
		{
			return FString();
		}
		FString Path = Place / Programs[0];
		FPaths::CollapseRelativeDirectories(Path);
		return Path;
	}

	bool IsOn()
	{
		static const IConsoleVariable* const Forward = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ForwardShading"));
		return Forward && Forward->GetInt() == 0;
	}

	FText WhyNot()
	{
		if (GIsEditor)
		{
			return LOCTEXT("InEditor", "Not in the editor, only in the game itself.");
		}
		// The build without it runs everywhere, so the way back is always open.
		if (!IsOn() && !GRHISupportsRayTracing)
		{
			return LOCTEXT("NoCard", "This graphics card or its driver has no ray tracing.");
		}
		if (FPlatformProperties::RequiresCookedData() && FindOther().IsEmpty())
		{
			return IsOn() ? LOCTEXT("NoPlain", "The files of the game without ray tracing are missing.")
				: LOCTEXT("NoFiles", "The files for it are missing. They belong into the folder RayTracing beside the game.");
		}
		return FText::GetEmpty();
	}

	/** Writes it down at once, because this program may end next. */
	static void Remember(bool bUse)
	{
		UStratumUserSettings* Settings = UStratumUserSettings::Get();
		if (Settings->bRayTracing != bUse)
		{
			Settings->bRayTracing = bUse;
			Settings->SaveSettings();
		}
	}

	bool StartOther()
	{
		const FText Reason = WhyNot();
		if (!Reason.IsEmpty())
		{
			UE_LOG(LogStratum, Warning, TEXT("Ray tracing can't be switched: %s"), *Reason.ToString());
			return false;
		}
		FString Program;
		FString Arguments = FString::Printf(TEXT("-nohmd -%s"), Switched);
		if (FPlatformProperties::RequiresCookedData())
		{
			Program = FindOther();
			// It lies in a folder of its own and would keep its own saves and settings
			Arguments += FString::Printf(TEXT(" -userdir=\"%s\""), *FPaths::ConvertRelativePathToFull(FPaths::ProjectUserDir()));
		}
		else
		{
			Program = FPaths::ConvertRelativePathToFull(FPlatformProcess::ExecutablePath());
			Arguments = FString::Printf(TEXT("\"%s\" -game %s%s"), *FPaths::ConvertRelativePathToFull(FPaths::GetProjectFilePath()), *Arguments, IsOn() ? TEXT("") : TEXT(" -CustomConfig=RayTracing"));
		}
		// Where a test began, see Tools/play.ps1
		FString Start;
		if (FParse::Value(FCommandLine::Get(), TEXT("StratumStart="), Start))
		{
			Arguments += FString::Printf(TEXT(" -StratumStart=%s"), *Start);
			if (FParse::Param(FCommandLine::Get(), TEXT("StratumNoSave")))
			{
				Arguments += TEXT(" -StratumNoSave");
			}
		}
		// Not chosen until it works, see RememberChoice.
		Remember(false);
		FProcHandle Started = FPlatformProcess::CreateProc(*Program, *Arguments, true, false, false, nullptr, 0, nullptr, nullptr);
		const bool bStarted = Started.IsValid();
		FPlatformProcess::CloseProc(Started);
		UE_LOG(LogStratum, Log, TEXT("Ray tracing %s: %s %s, %s"), IsOn() ? TEXT("off") : TEXT("on"), *Program, *Arguments, bStarted ? TEXT("started") : TEXT("did not start"));
		return bStarted;
	}

	bool FollowChoice()
	{
		const TCHAR* const Line = FCommandLine::Get();
		if (!FPlatformProperties::RequiresCookedData() || IsOn() || !UStratumUserSettings::Get()->bRayTracing || FApp::IsUnattended()
			|| FParse::Param(Line, TEXT("vr")) || FParse::Param(Line, Switched))
		{
			return false;
		}
		return StartOther();
	}

	void RememberChoice()
	{
		// Only what a player does counts, not a test.
		if (IsOn() && !GIsEditor && !FApp::IsUnattended())
		{
			Remember(true);
		}
	}

	/** What the line in the menu does after its question. Tests switch with it: -ExecCmds="stratum.SwitchRayTracing". */
	static FAutoConsoleCommand SwitchCommand(TEXT("stratum.SwitchRayTracing"), TEXT("Starts the other build, with or without ray tracing, and ends this one."),
		FConsoleCommandDelegate::CreateLambda([]
		{
			if (StartOther())
			{
				FPlatformMisc::RequestExit(false, TEXT("stratum.SwitchRayTracing"));
			}
		}), ECVF_Cheat);
}

#undef LOCTEXT_NAMESPACE
