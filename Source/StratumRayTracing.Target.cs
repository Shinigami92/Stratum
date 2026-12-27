// The game for the flat screen with ray tracing: the same code and content with the settings from Config/Custom/RayTracing.
// See Source/Stratum/Core/StratumRayTracing.h and Tools/package.sh.

using UnrealBuildTool;

public class StratumRayTracingTarget : StratumTarget
{
	public StratumRayTracingTarget(TargetInfo Target) : base(Target)
	{
		CustomConfig = "RayTracing";
	}
}
