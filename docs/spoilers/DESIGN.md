# Stratum: design

A walking simulator / immersive sim about crossing a megastructure nobody explains. Fully playable on a flat screen and in PC VR.

The setting is original. The mood owes something to BLAME!; names, characters and designs must not be taken from it.

## Pillars

1. **Scale you can feel.** Distances are real and reachable. The player should regularly see where they were, or where they are going, and find it absurdly far away.
2. **Alone.** Nobody else is here, and nothing hunts you. Tension comes from height, darkness and distance.
3. **The structure is the story.** No dialogue, logs or objective markers. Mechanisms, wear and layout are the only explanation.
4. **One world, two bodies.** Flat and VR share the same spaces, mechanisms and rules. Neither is a cut-down version.

## Core loop

See a distant landmark → find a route → get a mechanism working (door, lever, valve, lift) → cross or climb → arrive somewhere that changes the view → see the next landmark.

## Decisions (2026-12-22)

| Topic | Decision | Consequence |
|---|---|---|
| Traversal | Walk, stairs, ladders, lifts | Ladder movement mode for both pawns. In VR: hand over hand, or skip by teleport |
| Falling | Short drop, then fade and return to the last safe ledge | Shared safe-ledge tracking. No long fall motion |
| Inhabitants | None | No AI, combat or damage |
| World | One continuous World Partition map | HLOD for distant structure. Streaming must hold the VR frame budget |
| Interaction | Mechanisms only | No carrying, inventory or physics grabbing |
| Light | Mostly fixed, plus a carried lamp and a few switched local lights | Baked lighting is possible |

## Architecture

- **World and state (shared):** mechanisms, their state, safe-ledge tracking, saving.
- **Interaction (shared):** a mechanism exposes one interface. Pawns only supply *how* it is pointed at and driven: view ray + button on flat, hand + grip/trigger in VR.
- **Pawns (separate):** a flat pawn (mouse/keyboard, gamepad) and a VR pawn (motion controllers), chosen once at launch.
- **VR is opt-in:** it starts only with `-vr`. `bStartInVR` stays off.

## VR comfort rules

- Smooth and teleport movement, snap and smooth turning, optional vignette. All are player settings.
- The game never moves or rotates the camera on its own. Lifts are the exception: they move the player at constant speed, with a visible fixed frame around them.
- Falls fade to black quickly and never show the landing.
- On ladders the world moves only as far as the player's hand does.

## Vertical slice: 10 minutes

One shaft, crossed from a small enclosed start to a far platform visible from the first minute.

| Minutes | Beat |
|---|---|
| 0–1 | Dark, tight corridor. Learn to move and use the lamp. Open the first door |
| 1–3 | The door opens onto the shaft. First sight of the distant structure |
| 3–6 | Bridges and stairs along the wall. One ladder. One route blocked by an unpowered mechanism |
| 6–8 | Restore power to a lift and ride it. The starting door becomes a speck |
| 8–10 | Reach the far platform. It turns out to be the edge of something larger |

**In scope:** one map, door, lever, lift, ladder, lamp, fall recovery, both pawns, comfort settings, checkpoint save.

**Out of scope:** AI, combat, carried items, inventory, dialogue, standalone Android.

## Renderer decision

**Status: not decided. Nothing has been measured yet.**

- **A)** Forward + MSAA, instanced meshes, LOD/HLOD, fog, few dynamic lights.
- **B)** Deferred + Nanite + Lumen on flat, reduced settings in VR.

**Rule:** choose A unless B holds 90 fps in VR (11.1 ms) without visual errors in either eye.

**Known before measuring** (UE 5.9.0 source and local logs):

- Forward shading disables Nanite (`RenderUtils.cpp:1622`) and Lumen (`RenderUtils.cpp:2810`), so A and B exclude each other. Each switch needs a restart and a shader recompile.
- Nanite can draw both eyes in one pass (`r.Nanite.MultipleSceneViewsInOnePass`).
- Lumen uses one shared view origin for both eyes (`LumenSceneRendering.cpp:3285`).
- SteamVR recommends 2480×2480 per eye at 90 Hz for the Steam Frame.

**Method:** same map, same camera positions and same resolution for both options. Record average and 99th-percentile frame, GPU, game-thread and render-thread times.

| Config | Mode | Resolution | Avg ms | p99 ms | GPU ms | Visual errors |
|---|---|---|---|---|---|---|
| A | Flat | | | | | |
| A | VR | | | | | |
| B | Flat | | | | | |
| B | VR | | | | | |
