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
| Falling | About 9 m of fall, then fade and return to the last safe ledge. Drops up to 2.5 m are survived | Shared safe-ledge tracking. If the ground is closer, the fade starts earlier |
| Inhabitants | None | No AI, combat or damage |
| World | One continuous World Partition map | HLOD for distant structure. Streaming must hold the VR frame budget |
| Interaction | Mechanisms only | No carrying, inventory or physics grabbing |
| Light | Mostly fixed, plus a carried lamp and a few switched local lights | Baked lighting is possible |
| Mood | Dark, with cold light from above through haze. Warm lamps only where a person can stand | Warm light doubles as a quiet guide along the route |

## Architecture

- **World and state (shared):** mechanisms, their state, safe-ledge tracking, saving.
- **Interaction (shared):** a mechanism exposes one interface. Pawns only supply *how* it is pointed at and driven: view ray + button on flat, hand + grip/trigger in VR.
- **Pawns (separate):** a flat pawn (mouse/keyboard, gamepad) and a VR pawn (motion controllers), chosen once at launch.
- **VR is opt-in:** it starts only with `-vr`. `bStartInVR` stays off.

## VR comfort rules

- Smooth and teleport movement, snap and smooth turning, vignette (off, while moving, always; off by default). All are player settings.
- The game never moves or rotates the camera on its own. Lifts are the exception: they move the player at constant speed, with a visible fixed frame around them.
- Walls are solid for the body, but nothing can stop the player's head. When the head gets into something solid the view fades to black within 0.12 s and comes back outside. The camera is never pushed back. Teleport does not work through walls.
- Falls fade to black after about 1.4 s and never show the landing.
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

**Decision (2026-12-22): A, Forward + MSAA.** B does not hold 90 fps in VR. A first headset test on 2026-12-22 felt smooth.

- **A)** Forward + MSAA (4x in the comparison, 2x since then), instanced meshes, LODs, fog, few dynamic lights.
- **B)** Deferred + Nanite + Lumen + virtual shadow maps + TSR on flat, reduced settings in VR.

**Rule:** choose A unless B holds 90 fps in VR (11.1 ms) without visual errors in either eye.

### Comparison of A and B

`L_Shaft`, 8 fixed views, RTX 4080 SUPER, i9-10940X, editor binaries with `-game`. Times in ms.

| Option | Resolution | Avg frame | Avg GPU | Slowest view, avg | Worst p99 | Views with p99 over 11.1 |
|---|---|---|---|---|---|---|
| A flat | 3840x2160 | 5.9 | 5.6 | 6.9 | 9.2 | 0 of 8 |
| B flat | 3840x2160 | 14.3 | 13.8 | 15.3 | 21.3 | 8 of 8 |
| **A stereo** | 2 x 2480x2480 | **8.5** | **8.1** | **10.2** | **12.7** | **5 of 8** |
| B stereo, full quality | 2 x 2480x2480 | 21.4 | 21.0 | 23.2 | 27.9 | 8 of 8 |
| B stereo, GI, reflections and shadows at level 1 | 2 x 2480x2480 | 15.7 | 15.3 | 17.5 | 23.9 | 8 of 8 |
| B stereo, same and 70% resolution | 2 x 1736x1736 | 10.4 | 9.9 | 11.0 | 16.6 | 8 of 8 |

Game thread: 1.4 to 1.8 ms everywhere. The GPU is the limit.

**How to read this**

- Stereo was measured with `-emulatestereo`, without a headset. SteamVR's compositor and the video stream to the Steam Frame cost extra and are not included.
- Wallpaper Engine and other desktop programs used about 12% of the GPU during all runs.
- A uses `InstanceLODDistanceScale` 3. At 1 it averages 7.6 ms but loses railings and wall detail close to the camera. At 6 it averages 9.0 ms.

### A after the first headset test (2026-12-23)

SteamVR requested 3040x3040 per eye, 50% more pixels than in the comparison. At that size the slowest view took 14.7 ms. Measured savings in that view:

| Change | Saves | Status |
|---|---|---|
| 2x instead of 4x MSAA | about 3.8 ms | Done |
| No sun shadows | about 2 ms | Done: `Light_Above` is weak and casts none |
| No ambient occlusion | 0.8 ms | Done, 0.01% of pixels changed. Replaced by edge darkening in the materials, see below |
| Coarser shading at the edge of the view (`xr.VRS.FoveationLevel 2`) | about 1 ms since the textures | On in VR, looked fine in the headset. See below |

| A now | Resolution | Avg frame | Slowest view, avg | Worst p99 | Views with p99 over 11.1 |
|---|---|---|---|---|---|
| Stereo, before the haze | 2 x 3040x3040 | 8.3 | 10.5 | 13.9 | 4 of 8 |
| **Stereo, with haze and 7 LODs** | 2 x 3040x3040 | **8.7** | **10.8** | **13.8** | **5 of 8** |
| **Stereo, with edge darkening** | 2 x 3040x3040 | **8.2** | **10.1** | **12.6** | **3 of 8** |
| Stereo, without textures, slower PC | 2 x 3040x3040 | 9.4 | 11.5 | 16.0 | 7 of 8 |
| Stereo, with textures, slower PC | 2 x 3040x3040 | 10.0 | 11.9 | 19.6 | 7 of 8 |
| Stereo, with textures and foveation, slower PC | 2 x 3040x3040 | 9.0 | 11.1 | 15.7 | 7 of 8 |
| **Stereo, same with shuffled textures, quiet PC** | 2 x 3040x3040 | **7.5** | **9.3** | **10.9** | **0 of 8** |
| Flat, before the haze | 3840x2160 | 3.9 | 4.7 | 6.8 | 0 of 8 |
| Flat, with textures, slower PC | 3840x2160 | 4.7 | 5.5 | 8.5 | 0 of 8 |

Only rows measured on the same day compare directly. The edge darkening row came from a quiet PC, and in a direct comparison it makes things slightly slower, not faster. For the three "slower PC" rows everything took about 1 ms longer than that, with or without textures. The difference to the last stereo row is mostly the PC as well.

**LODs:** `build_kit.py` builds seven per mesh by rule instead of automatic reduction. A part disappears once it would be about 1.5 pixels wide in the headset, railings stay until about 360 m. Thin patterns such as the bridge slats belong in the material, where they fade out without a step.

**Haze:** `M_Haze` draws soft glowing ellipsoids with an exact formula per pixel, about 0.6 ms in the slowest views. It is additive, needs no sorting, matches in both eyes and is drawn with MSAA. It fades when the camera comes close, so large volumes stay off the route. Volumetric fog is not used.

**Edge darkening:** UE's ambient occlusion only dims ambient light in Forward, of which there is almost none, so it stays off. Instead, every lit material asks the engine's distance map of the scene how much room there is above the surface and darkens edges within 30 m of the camera. That also dims lamp light, follows doors and lifts, and matches in both eyes. Small relief on wall panels is baked into vertex colors by `build_kit.py`. Cost: 0.1 to 0.3 ms standing still, about 1.5 ms if the whole map were refreshed every frame.

**Textures:** all are our own, made by `Tools/Editor/build_textures.py` from noise formulas: concrete (8 m, 4096 px), metal and paint (2 m, 2048 px), each with color, normal and a mask for cavities, roughness and stains or rust. About 100 MB together, always loaded. The materials map them by position along the main axis of each face, so meshes need no UVs. Fine detail fades out at 60 m.

**Against repetition** (in `SURFACE`, `build_kit.py`): the concrete texture holds 16 different slabs of 2 m. Every slab in the world picks one at random, mirrored, on floors also turned. The joints between slabs hide the change. Metal and paint have no joints, so patches of about 1 m show different places of the texture and blend at their borders. Large stains come from two cloud layers of 29 m and 73 m at different angles, which practically never line up again. New surfaces should use one of these two ways.

**Foveation:** `AStratumVRCharacter` turns on coarser shading towards the edge of the lenses (`FoveationLevel`, 2 by default). Outlines stay sharp, but thin lines in textures, such as bridge slats and joints, get small steps out there at 1:1. That was hardly noticeable in the headset. To compare, start with `-ExecCmds="xr.VRS.FoveationLevel 0"`. `run_benchmark.ps1` uses the same setting for stereo.

### Visual errors in stereo

| Option | Error | What to do |
|---|---|---|
| A | Movable sun: shadows are missing at the outer edge of the right eye. UE renders them for the left eye's view only (`ShadowSetup.cpp`). | Fixed: no movable sun with shadows. Bake sunlight if it is wanted. |
| A | Fog does not cover empty background, which stays black. | Fixed: `Backdrop` sphere in `L_Shaft`. |
| B | Indirect light is missing at the outer edge of the right eye. | `r.Lumen.StereoOptimizations 0`, about 0.7 ms. Used in all B stereo rows. |

### Consequences for content

- No Nanite and no Lumen (`RenderUtils.cpp:1622` and `:2810`). Repeated geometry goes through `AStratumInstancedMesh`, with LODs on every detailed mesh.
- Indirect light has to be baked or faked. How is still open.
- **Open:** the slowest 1% of frames stay under 11.1 ms only while the PC is quiet. The rest of the cost is mostly geometry in views across the whole shaft (04 and 08). Next: HLOD for distant walls.

### Repeat the measurement

Close the editor, then `Tools\run_benchmark.ps1 -Option A -View Stereo` (or `B`, `Flat`). About 90 seconds per run, results in `Saved/Benchmarks`. The scene comes from three scripts in `Tools/Editor`, run in this order: `build_textures.py`, `build_kit.py`, `build_shaft.py`. The last two are enough when the textures stay the same.
