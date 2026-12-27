#pragma once

#include "CoreMinimal.h"

/**
 * The flat version with ray tracing. The engine picks its renderer once at the start, and every shader is compiled for it.
 * So this is a second build of the same game (Config/Custom/RayTracing, StratumRayTracing.Target.cs), and to switch means to start the other one.
 * Both use the same settings and saves. In the project itself the second build is the same program with other settings.
 */
namespace StratumRayTracing
{
	/** Whether this is the build with ray tracing. */
	STRATUM_API bool IsOn();

	/** Why the other build can't be started from here, for the player. Empty if it can. */
	STRATUM_API FText WhyNot();

	/** Starts the other build and remembers the choice. The caller has to leave this one. */
	STRATUM_API bool StartOther();

	/**
	 * Goes on with ray tracing if that was used last. For the start of a packaged game, true if the other build runs now.
	 * The other build itself remembers that it was used, and only once it has shown pictures for a while. So one that crashes at the start is not started again.
	 */
	STRATUM_API bool FollowChoice();
	STRATUM_API void RememberChoice();
}
