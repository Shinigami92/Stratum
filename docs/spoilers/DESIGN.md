# Stratum: design

A walking simulator / immersive sim about crossing a megastructure nobody explains. Fully playable on a flat screen and in PC VR.

The game is heavily inspired by the manga BLAME!, its main reference. It may feel like being in that world, but the game itself never mentions it. Names, characters and designs are our own and must not be taken from it. What we take is under "The world".

## Pillars

1. **Scale you can feel.** Up to a few kilometers, distances are real and reachable. The player should regularly see where they were, or where they are going, and find it absurdly far away. Behind that the world goes on and on, see "Size without an end".
2. **Alone.** Nobody else is here, and nothing hunts you. Tension comes from height, darkness and distance.
3. **The structure is the story.** No dialogue, logs or objective markers. Mechanisms, wear, layout and a few traces of people are the only explanation.
4. **One world, two bodies.** Flat and VR share the same spaces, mechanisms and rules. Neither is a cut-down version.

## The world

Decided on 2026-12-23. The structure kept building long after anybody told it what for. It is not evil, it just goes on. Nobody explains this, it can only be seen:

- **Size without an end.** The structure is as large as a solar system and filled, not hollow. There is no outside, no sky and no last wall. A single room can be larger than a planet. The player never learns how large it is and never sees an end:
  - No visible floor, last ceiling or last wall. Layers fade into haze.
  - Behind the farthest thing there is always something else, such as a second space seen through a gap.
  - Traveling takes long. Lifts pass many levels nobody ever enters.
- **Built without a plan.** Doors to nowhere, stairs without a goal, balconies nobody can reach. The way the player takes still works, the pointless parts are around it. They must not look like a way on, see "Teaching the limits".
- **Layers grown over older ones.** Newer walls cover older structure, which shows through gaps. Edges are ragged, masses hang down from above. Flat walls in an even grid are the exception.
- **Cables and thick hoses.** They run along walls, sag between them and hang down in bundles. They are also a measure for size: the player stands next to one and then sees the same one far away.
- **Still growing.** Far away, parts move and something is being built. This belongs to the views after the shaft, not into the shaft.
- **Strata.** The world is divided into strata by massive layers. They can be seen once the player is out of the shaft.

**The giant room:** somewhere in the world there is a room so huge that its walls fade out into the mist. In its middle hangs a planet, about like Venus (12,100 km across), that has mostly been harvested. What is left is still at least 8,000 km across, and that is its real size in the map, not a small model close by. It is the biggest wow moment of the game and can be seen from several places, for example from something like a control center. A planet taken apart also shows where the material for all this comes from. In `L_Strata` it is place `blinds`, at minute 105, behind blinds that the player opens. Its center is 500 km away there, so it is wider than one look, and it does not follow the head like something endlessly far away.

What makes it read as a planet (learned from two judges who had not seen it before): a round edge that the eye can complete, a large part of untouched natural surface, more mist in front of it than in front of the near towers, and no pattern of parallel lines, which looked like wood. The light on it needs a source that can be found: a field of lamps as large as a continent, up on the left.

How this is built in `L_Strata`:

| Rule | How |
|---|---|
| Size without an end | Nine far views along the way, see `WORLD_LOOPS.md`. Behind the farthest thing there is always one more. Shafts and halls have no floor and no ceiling that can be seen. Faint shapes stand inside every glow, or it looks like a lamp on a last wall |
| One country (user, 2026-12-25) | What stands far away has one true place, and every view takes it from there: `Tools/Editor/country.py`. So a player who knows two of the landmarks knows where they are. No view invents a tower of its own. `Tools/run_scripts.sh check_country` compares the views in the finished map |
| Looking back | Places show parts of others the player has been in or will reach, as cheap stand-ins made for that view: the first train still drives over its bridge, machines stand over the crack of `builders`, a lit window in the great wall is the gate that `rise` looks out of |
| Without a plan | Lost doors, stairs that end, balconies. None of them can be reached or seen as the way on |
| Layers | Grown walls as closed skins over old panels, ragged edges, masses that hang down. Panels that are hidden completely are left out |
| Every stratum has its own wall | One look at a wall says where one is: patched concrete in the shaft (rusty at the rim, cool with copper in the power station, ochre with red machines at the crane), riveted sheets with braces in the works, cast bays with drain holes and waterlines in the cisterns, grown ribs in the layer, panels in the mist, tall smooth slabs with deep joints at the planet. `wall_name()` in `round_place.py`, kits `build_kit_walls_*` and `shaft_look.py` |
| Cables, hoses | Thick ones start beside the way and can be followed with the eye into the distance |
| Still growing | Towers, walls and layers that machines build, 100 m to 9 km away. A block takes at least 40 seconds, or it looks like a toy (`AStratumBuilder`, `AStratumDrifter`, `AStratumCarrierLine`) |
| Black against pale | Haze behind the masses, soft and with wisps. A single volume shows its outline, so two or more |
| Traces of people | One or two per place, never explained, never the same group twice: a table for three, a rope with a bucket, a model of the tower out there |

**What makes things look huge:** detail at every size down to the smallest that can just be seen, uneven steps, thin lines instead of girders, more haze towards the bottom, and an object that does not fit into one look. What makes them look like toys: one size of detail, thick cables, clean ends, regular rows of lights.

**Style:** a bit more black shapes against pale haze. Dark blue is the base in the shaft. Every stratum has its own color, material and shapes, see `WORLD_PLAN.md`: rust and warm machines, turquoise water, pale fresh blocks, cold mist, sand-colored light in front of the planet.

**Controls belong to the place they stand in** (wish of the user, 2026-12-24). Levers, wheels, buttons, cranks and chains come in six families, one per stratum, in materials such as enamel, cast iron, bronze, sheet metal and wood. Nothing glows orange to be found. What shows them is their shape, a lamp of the room, and a small amber pilot lamp that is on while there is power and goes out once the control is used.

**Left out:** everything like the reference's Safeguard, Silicon Life, human settlements and weapons. The player stays alone.

## Core loop

See a distant landmark → find a route → get a mechanism working (door, lever, valve, lift) → cross or climb → arrive somewhere that changes the view → see the next landmark. Now and then a shortcut opens back to a place the player knows: at least one loop per stratum, seven in all, and the one of the last stratum leads back to the first door. A loop never skips a lever, and nobody can be locked out by taking one.

## Decisions (2026-12-22, extended 2026-12-23)

| Topic | Decision | Consequence |
|---|---|---|
| Traversal | Walk, sprint, jump, stairs, ladders, lifts. Maybe later a grappling hook to unlock | Ladder movement mode for both pawns. In VR: hand over hand, or skip by teleport |
| Falling | About 9 m of fall, then fade and return to the last light sphere. Drops up to 2.5 m are survived, and up to 4 m when letting go of a ladder above its foot (after the first playthrough) | Before the first sphere, the last safe ledge is used. If the ground is closer, the fade starts earlier |
| Challenges | Jumping puzzles and other parkour parts instead of enemies, some with a point of no return | The limits must be learned without text. Every point of no return leads back into the loop |
| Inhabitants | None | No AI, combat or damage |
| World | One continuous World Partition map for the whole game, no loading screens. Places are connected by routes, and lifts and the maglev are routes too (confirmed on 2026-12-24) | The map is `L_Strata`, its route and rules are in `WORLD_ROUTE.md`. The scenery of every place has its own data layer. The place before and the one after are loaded, the rest is not (`AStratumLoadArea`, `strata.py`). Doors and lifts wait until the next place is ready. What can be seen from afar is made for that view and always loaded, instead of HLODs. Mechanisms are always loaded, so their state never depends on streaming |
| Trains | They drive in the direction in which the next place really lies, and may take turns (user, 2026-12-25). Nobody rides 10 km in real time, so in the middle of the ride the train is so fast that lamps become lines (`FastTunnelMesh` of `AStratumMaglev`) | Nothing outside may stand still beside a train: command `moving` of the route test |
| Interaction | Mechanisms only. Every lever or button changes something the player can see or hear, right where they stand (after the first VR round, see "What the levers do" in `WORLD_ROUTE.md`) | No carrying, inventory or physics grabbing. Not every control is for a lift |
| Light | Mostly fixed, plus a carried lamp and a few switched local lights. The lamp is found on the way, not there from the start | Places before it must work without it. Who misses it finds a spare one later, only then it is there. In VR it can be held in either hand. Its light falls off more flatly than a real one (`LampFalloff` in `StratumCharacterBase.cpp`), so that a wall right in front of the player does not burn out while the next room stays black. Baked lighting is possible |
| Body | The player sees their own hands, body, legs and feet | One rig for both pawns, with own gloves and boots. In VR legs are estimated, so the body is optional there. Elbows are estimated too, from the turn of the hand; cuff and wrist are parts of their own, so the glove bends against the sleeve. VR arms are posed after the controllers and the pawn have moved, and the forearms hang on the gloves, or they trail behind. On flat, arms swing with the steps and hold the rungs of ladders |
| Checkpoints | Light spheres built into the structure that save the game and light up their surroundings, and shortcuts that loop back to known places | The map must be laid out in loops. Own objects, nothing copied from other games |
| Sound | Ambience, wind, steps, jump, falling, mechanisms. All generated by ourselves | Every sound has a source in the world, see below |
| Wow moments | Tight and quiet first, then a view that shows the world is far bigger than expected | At least one in the demo, one per region later. Planned in the layout, not added afterwards |
| Particles | Dust, drops, steam, sparks | Each has a source and shows something: wind, depth, light. Few, because of VR cost |
| Mood | Dark, with cold light from above through haze. Warm lamps only where a person can stand | Warm light doubles as a quiet guide along the route |

## Route layout

The mix makes the world. Straight ways and right angles are fine and fit the structure, they just must not be all there is.

- **Straight and winding take turns.** Long straight bridges show the scale. Between them the way bends, climbs, drops and passes under and around things.
- **Any angle.** Next to 90 degree corners there are others: some bridges cross the shaft diagonally, some ledges follow slanted walls, collapsed parts force a detour.
- **More than one way.** There are forks, side paths and places seen long before they are reached. Some lead back into the loop.
- **Tight and wide take turns.** Crawlspace-like gaps and low corridors open onto huge views.
- **The goal keeps coming back into view.** The way there turns away from it and returns, always from a new angle or height.

## Teaching the limits

The player must be able to judge how far they can jump and how deep they can drop before it matters. No text, only the layout:

- **Fixed measures.** Jump 3.4 m far and 0.7 m high, deepest safe drop 2.5 m, the same everywhere and for both pawns (`StratumLimits.h`). Sprinting makes long ways shorter, but not jumps longer. Railings are 1.1 m and cannot be jumped. Gaps and drops are clearly possible or clearly not, never close to the limit.
- **The same at every frame rate.** Up to 2026-12-25 one could not get over a sill of 25 cm at 165 frames per second and more, because the engine moves the body only by the way of one frame when it steps up. `UStratumMovementComponent` tries a failed step again with 6 cm. Walk new places with `FPS=240 Tools/run_strata.sh` too.
- **A ruler in the world.** Concrete slabs are 2 m high: dropping down one slab is safe, two are not.
- **Practice first.** The first gap sits above a shallow drop where a miss costs nothing. The first drops grow step by step on the normal route.
- **Feedback before the limit.** The deeper the drop, the harder the landing sounds and feels: body, sound, controller vibration. The camera is not shaken in VR.
- **Open edges are welcome.** Not every edge has a railing. Standing beside a deep drop should feel a bit scary, and the light spheres make a fall cheap. `Tools/run_scripts.sh check_edges` lists every open edge of the route, as an overview and not as a list of mistakes.
- **What moves by itself waits a moment.** Weights and the giant platform stand still at both ends (4.5 and 14 seconds), start and stop softly and never react to the player. The first one can be watched from a safe floor before stepping on.
- **Long ways show how far it still is, without letters or numbers.** In the long lift a light sinks along a plate with marks for the openings and old floors.
- **Points of no return look like one.** The place below is visible from the edge, with light on the way on. The first one is short and its shortcut is close.

## Sound

- **Every sound has a reason.** It comes from a place in the world: wind from openings to the shaft, hum from lamps, steps from the floor being walked on. No background track over everything.
- **Music is for rare moments.** Two so far: when the lever of the planet is pulled, and at the end.
- **Each stratum sounds different:** pounding machines, water, humming grown walls, wide wind, silence in front of the planet.
- **Walls and doors count.** In a closed corridor there is no wind. Near an opening it can be heard from that direction, and an opening door lets it in.
- **Quiet first.** Tight rooms are nearly silent, so stepping out into the shaft is also felt through sound. The start door is the first such moment.
- **Sound guides.** Wind means there is a way out into the open. A hum means there is a lamp or a mechanism.

## Architecture

- **World and state (shared):** mechanisms, their state, light spheres, fall recovery, saving.
- **Interaction (shared):** a mechanism exposes one interface. Pawns only supply *how* it is pointed at and driven: view ray + button on flat, hand + grip/trigger in VR.
- **Pawns (separate):** a flat pawn (mouse/keyboard, gamepad) and a VR pawn (motion controllers), chosen once at launch.
- **VR is opt-in:** it starts only with `-vr`. `bStartInVR` stays off.

## VR comfort rules

- Smooth and teleport movement, snap and smooth turning, vignette (off, while moving, always; off by default). All are player settings. "While moving" includes rides faster than 1.5 m/s.
- The game never moves or rotates the camera on its own. Lifts are the exception: they move the player at constant speed, with a visible fixed frame around them. The long one speeds up and slows down softly, at most 1.6 m/s².
- Walls are solid for the body, but nothing can stop the player's head. When the head gets into something solid the view fades to black within 0.12 s and comes back outside. The camera is never pushed back. Teleport does not work through walls.
- Falls fade to black after about 1.4 s and never show the landing. Somebody who jumps off a rising lift is faster than that sooner, so the speed counts as well as the depth.
- Playing seated: the player can be raised in the menu, and what has to be picked up lies at about 1 m or can be pointed at from 1.6 m.
- On ladders the world moves only as far as the player's hand does.
- What passes a rider's head closer than 60 cm does so slower than 1 m/s: lifts drive the first and last 2.3 m at 0.95 m/s. Lamps and pipes along a lift lie flat on the wall.
- A wall or block that moves beside a rider stays below about 25 degrees of the view per second.
- Everything to use can be reached seated: buttons and levers at 80 to 125 cm, chains at 150 cm.
- Nothing that turns may turn the view: whoever stands on something that turns is carried along, but keeps looking the same way.

## Scope

`L_Strata` is the game since 2026-12-25: 22 places in six strata, about 2 hours, see `WORLD_ROUTE.md` and `WORLD_PLAN.md`. The first world `L_World` (17 minutes), the 10-minute demo below (`L_Demo`, see `DEMO_ROUTE.md`) and the test level `L_Shaft` stay for comparison. The full game takes maybe up to 5 hours for a playthrough.

## Demo: 10 minutes

One shaft, crossed from a small enclosed start to a far platform visible from the first minute, and a first look at how much bigger the world is.

| Minutes | Beat |
|---|---|
| 0–1 | Dark, tight corridor. Learn to move. Open the first door |
| 1–3 | The door opens onto the shaft. First sight of the distant structure |
| 3–6 | Bridges and stairs along the wall. One ladder. One route blocked by an unpowered mechanism. A door that does not open from this side |
| 6–8 | A jumping part leads to the power station. The lever wakes up the shaft, and somebody left a lamp there. A point of no return leads down to the lift. The starting door becomes a speck, then the lift enters a closed, dark shaft |
| 8–10 | The closed shaft ends and a far bigger space opens: the big reveal. Reach the far platform at its edge. A gondola crosses the shaft and leads back through the door from before. There a card says that the demo is over, with time and falls |

### Size

Estimates, to be corrected with the playtest tracking. Walking speed is 4 m/s on flat and 3 m/s in VR, sprinting 5.6 and 4.3 m/s. A bit less than half of the 10 minutes is walking, the rest is looking around, climbing, lifts, jumping parts and retries.

| | Test level | Demo |
|---|---|---|
| Walking route | about 300 m | 0.8 to 1.1 km |
| Height between lowest and highest point | 70 m | 150 to 200 m |
| Lift | 60 m, 20 s | about 150 m, 50 s, half of it in the closed shaft |
| Space of the big reveal | none | looks 3 to 5 km wide, only its edge can be reached |

The route is folded into about 200 x 200 x 200 m, so the shaft of the test level (200 x 200 x 800 m) is big enough. It feels bigger because the way loops through it, not because the paths are longer.

At the same pace, 1 hour needs about 5 to 6 km of route and 5 hours about 25 to 30 km. Shortcuts and revisited places reduce how much of that has to be built.

**In scope:** one map, door, lever, lift, ladder, lamp, fall recovery, both pawns, comfort settings, player body, jump, sound, light spheres with one shortcut, one jumping part, one point of no return, one big reveal, a few particle effects.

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

### The demo map (2026-12-23)

`L_Demo`, stereo, 2 x 3040x3040, same PC as above. Goal: under 11.1 ms on average in every view.

| State | Avg frame | Slowest view, avg | Worst p99 | Views with p99 over 11.1 |
|---|---|---|---|---|
| Whole route, no details | 7.6 | 9.0 | 11.3 | 2 of 12 |
| **With particles, reflections, bevels and a view of the player's body** | 7.2 (7.3 for the same 12 views) | 8.7 | 10.4 | 0 of 13 |

- **Bevels** almost triple the triangles of the nearest LOD, but only a few panels are ever that close. The difference between the two rows is within the noise of the measurement.
- **Reflections:** 19 captures, built by `build_demo.py` and stored in `L_Demo_BuiltData`. They show the lamps that are on from the start, not those that a lever or sphere wakes up.
- Not included: the headset's own costs, sound, and the light traces for the wind.
- **After the first playtest** (calmer walls, more railings, lamp): stereo 5.2 to 8.6 ms on average, worst p99 10.4. Flat at 3840x2160 with 4x MSAA: 3.0 to 6.0 ms, worst p99 7.4.

### Noise on distant walls (2026-12-23)

The first playtest on a 4K screen showed noisy walls in the distance. Texture filtering was not the reason. Two things were:

- UE draws large screens at a lower resolution by default (4K at 1920x1080) and scales up. `r.ScreenPercentage.Default.Desktop.Mode=0` turns that off.
- The relief of the far walls is thousands of edges 1 to 3 pixels wide. Each step swaps bright and dark ones.

`Tools/check_views.sh` replays the recorded path and measures how much areas of 4x4 pixels change during a tiny turn. 12 views at 3840x2160:

| State | Noise, avg | Worst 1% |
|---|---|---|
| As played: half resolution, 2x MSAA | 1.16 | 9.6 |
| Full resolution | 0.90 | 6.8 |
| Full resolution, 4x MSAA | 0.83 | 6.3 |
| Full resolution, 8x MSAA | 0.81 | 6.2 |
| Full resolution, TSR (needs another renderer setup) | 0.71 | 5.6 |
| **Full resolution, 4x MSAA, relief flattened in the distance** | **0.48** | **3.9** |

- **Relief flattening** (`SURFACE` in `kit_lib.py`): once the side of a relief part is only a few pixels wide, it slowly takes over direction and shade of the wall's front. The depth of each part is in the blue vertex color. `FlattenFrom`, `FlattenTo` and `FlattenMost` set where and how much.
- **Edge smoothing** is a setting on flat (2x, 4x, 8x), 4x by default. VR stays at 2x from the config, so it costs nothing there.

### The 2-hour world (2026-12-25)

`L_Strata`, stereo, 2 x 3040x3040, own limit 9 ms on average per view, because the headset needs more than the benchmark shows. Numbers per view are in `WORLD_PROGRESS.md`. What costs and what doesn't, from GPU profiles of the slowest views:

- **Pixels of large walls, not the number of parts.** All walls of the shaft cost 1.1 ms, all lamp housings, railings and small parts together less than can be measured. Cull distances for small parts are not worth it.
- **Lights with shadows cost 0.4 to 0.75 ms each as soon as their cone is in view, also right through a wall.** Not more than two per view. `light_area` in `place_lib.py` switches such a light on only in the zones that can see it.
- **Fixed costs** are about 3 ms in every view: depth, resolving MSAA, bloom, tone mapping.
- **All surfaces come from one shader** (`SKIN` in `build_surfaces.py`): stains, runs, dust in corners, worn edges, wet patches. Two looks into the distance map only within 30 m, fine wear only within 60 m.
- The PC drifts by up to 0.6 ms between hours. Only measurements of the same hour can be compared.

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

### Two surfaces in one plane (z-fighting)

Two surfaces at exactly the same place flicker, because rounding decides which one is in front. `build_demo.py` prevents it for everything made of boxes: `coplanar.py` finds faces in the same plane, at any angle, and moves the smaller one by 6 mm or more. The map build reports what it could not fix. New meshes with large flat sides belong in `FLAT_PARTS` in `build_demo.py`. Inside a mesh, `Shape.separate()` in `kit_lib.py` does the same for its boxes. Pipes and other round parts are not checked, so their ends need their own distance to the border.

`Tools/check_views.sh` finds it in pictures along a recorded playthrough at full size: each view is drawn twice with different near clipping planes. That moves nothing in the picture, but it changes the rounding, so only fighting surfaces look different. Edges very close to the camera can give a false alarm. Along the path of the first playtest it went from 128 of 251 views to 6. Causes were panel ends in one plane, cut pipes in the plane of floors, and 45 degree bevels where the material could not decide for a texture direction. `Tools/find_flicker.py` is the older, coarser check of fixed places.

After the first playthrough of `L_Strata` (2026-12-25) the replay of all three recordings found 200 views with a few flickering cells. Most came from two kits that drew the same side twice: the side strip of every wall in `stacks`, and the sides of every recess in the water and iron walls. Fixed there, the marked cells went from 3274 to 1493, and half of the rest lies in haze or on moving parts. Two checks name the pair of surfaces: `check_coplanar` at the places that `check_views.sh` marked, `check_lods` within single meshes. `check_lods` also lists pairs that look the same, those do no harm.

### Repeat the measurement

Close the editor, then `Tools\run_benchmark.ps1 -Option A -View Stereo` (or `B`, `Flat`), for the demo with `-Map L_Demo`. About 2 minutes per run, results in `Saved/Benchmarks`. The scene comes from three scripts in `Tools/Editor`, run in this order: `build_textures.py`, `build_kit.py`, `build_shaft.py`. The last two are enough when the textures stay the same.
