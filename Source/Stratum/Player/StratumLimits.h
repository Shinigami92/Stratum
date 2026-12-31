#pragma once

#include "CoreMinimal.h"

/**
 * What the body can do. The player has to learn these, so they are the same for both pawns and everywhere in the world.
 * Never change them for a single place: change the place instead.
 */
namespace StratumLimits
{
	/** Highest step up with a jump. The engine lets a body land on an edge up to 34 cm above its feet, so 76 cm would get over the railings (110 cm). */
	constexpr float JumpHeight = 70.f;

	/** Horizontal speed at take-off, also in VR where walking is slower. */
	constexpr float JumpSpeed = 450.f;

	/** How far that carries on level ground. Follows from the two values above and gravity. */
	constexpr float JumpDistance = 340.f;

	/** Deepest drop that belongs to a way. Nothing deeper is ever needed, and in a hole without a way out (AStratumFallZone::bNoWayOut) nothing deeper is survived. */
	constexpr float SafeDrop = 250.f;

	/** Whoever jumps down on purpose lands on solid ground from up to here. From everywhere below such a drop there has to be a way on, see Tools/run_drops.sh. */
	constexpr float DeepDrop = 700.f;
}
