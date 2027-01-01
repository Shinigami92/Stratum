# Stratum: design

A walking simulator / immersive sim about crossing an endless megastructure. What it is and what it was built for is left to the player to find out. Fully playable on a flat screen and in PC VR.

The game is heavily inspired by the manga BLAME!, its main reference. It may feel like being in that world, but the game itself never mentions it. Names, characters and designs are our own and must not be taken from it. What we take, and what the world is about, is in `spoilers/WORLD.md`.

## Pillars

1. **Scale you can feel.** Up to a few kilometers, distances are real and reachable. The player should regularly see where they were, or where they are going, and find it absurdly far away. Behind that the world goes on and on.
2. **Alone.** Nobody else is here, and nothing hunts you. Tension comes from height, darkness and distance.
3. **The structure is the story.** No dialogue, logs or objective markers. Mechanisms, wear, layout and a few traces of people are the only explanation.
4. **One world, two bodies.** Flat and VR share the same spaces, mechanisms and rules. Neither is a cut-down version.

## Core loop

See a distant landmark → find a route → get a mechanism working (door, lever, valve, lift) → cross or climb → arrive somewhere that changes the view → see the next landmark. Now and then a shortcut opens back to a place the player knows: at least one loop per stratum, seven in all, and the one of the last stratum leads back to the first door. A loop never skips a lever, and nobody can be locked out by taking one.

## Decisions (2026-12-22, extended 2026-12-23)

| Topic | Decision | Consequence |
|---|---|---|
| Traversal | Walk, sprint, jump, stairs, ladders, lifts. Maybe a grappling hook to unlock, not before the 2-hour part is finished | Ladder movement mode for both pawns. In VR: hand over hand, or skip by teleport |
| Falling | About 9 m of fall, then fade and return, see "Way back" below. Whoever lands on solid ground after up to 7 m goes on from there: people jump down on purpose, and being put back for it is annoying (playtests of 2026-12-25 and 2026-12-26). A fall counts from the last ground below the flight that one could have walked to, not from the height of the jump. So a running jump down a flight of stairs is only as deep as its steps, and a hole beside them still leads back (playtest of 2026-12-31). Inside a fall zone it is 2.5 m, or 4 m above the foot of a ladder, because there one could land where no way leads out again, also on something invisible or something that moves. A zone whose box reaches down over stairs of the way, and in which every floor leads on, has `bNoWayOut` off (`WAY_ON` in `place_lib.py`): there a jump is a jump, as everywhere else | A fall has to be clear (playtest of 2026-12-31): one falls on for up to half a second, hears and feels the impact or the splash (`Water` of a fall zone), and only then it gets dark for 0.4 s. After less than 4.5 m one still sees the landing. Then the sphere greets with its light and sound |
| Way back | To the last light sphere visited, if it is at most 60 m of walked way behind and no ride lies between. Else to the last safe ledge, and to the place of the fall zone if that one is close behind, too, or if the same ledge did not help three times (user, 2026-12-31) | Nobody gets back to a place where they have not been, or far behind the one they fell from. The pawn remembers its way since the sphere without the loops in it (`FStratumWayBack`), so no table of distances is needed. `bOnlyOwnPlace` of a zone is for places where the sphere can be behind a closed gate or under water |
| Challenges | Jumping puzzles and other parkour parts instead of enemies, some with a point of no return | The limits must be learned without text. Every point of no return leads back into the loop |
| Inhabitants | None | No AI, combat or damage |
| World | One continuous World Partition map for the whole game, no loading screens. Places are connected by routes, and lifts and the maglev are routes too (confirmed on 2026-12-24) | The map is `L_Strata`, its route and rules are in `spoilers/WORLD_ROUTE.md`. The scenery of every place has its own data layer. The place before and the one after are loaded, the rest is not (`AStratumLoadArea`, `strata.py`). Doors and lifts wait until the next place is ready. What can be seen from afar is made for that view and always loaded, instead of HLODs. Mechanisms are always loaded, so their state never depends on streaming |
| Trains | They drive in the direction in which the next place really lies, and may take turns (user, 2026-12-25). Nobody rides 10 km in real time, so the pieces in the middle of the tunnel stand for the missing kilometers (`FastTunnelMesh` of `AStratumMaglev`). Until 2026-12-30 they showed only long lines, but that looked like a stretched picture (user), so now rings, lamps and dark openings pass, 1.25 rings per second. All pieces look the same, because the player changes from one cabin into the other there | Nothing outside may stand still beside a train: command `moving` of the route test |
| Interaction | Mechanisms only. Every lever or button changes something the player can see or hear, right where they stand (after the first VR round, see `spoilers/WORLD_ROUTE.md`) | No inventory, and nothing one carries is ever needed. A few small things can be taken and thrown, as a try in the second level (user, 2026-12-26). In VR the hand stays on what it holds, see "Architecture". Not every control is for a lift |
| Light | Mostly fixed, plus a carried lamp and a few switched local lights. The lamp is found on the way, not there from the start | Places before it must work without it. Who misses it finds a spare one later, only then it is there. In VR it can be held in either hand. Its light falls off more flatly than a real one (`LampFalloff` in `StratumCharacterBase.cpp`), so that a wall right in front of the player does not burn out while the next room stays black. Baked lighting is possible |
| Body | The player sees their own hands, body, legs and feet | One rig for both pawns, with own gloves and boots. In VR legs are estimated, so the body is optional there. Elbows are estimated too, from the turn of the hand; cuff and wrist are parts of their own, so the glove bends against the sleeve. VR arms are posed after the controllers and the pawn have moved, and the forearms hang on the gloves, or they trail behind. On flat, arms swing with the steps and hold the rungs of ladders |
| Checkpoints | Light spheres built into the structure that save the game and light up their surroundings, and shortcuts that loop back to known places. The last one visited counts, also one that was visited before: it only sounds again then (user, 2026-12-31) | The map must be laid out in loops. Own objects, nothing copied from other games |
| Sound | Ambience, wind, steps, jump, falling, mechanisms. All generated by ourselves | Every sound has a source in the world, see below |
| Wow moments | Tight and quiet first, then a view that shows the world is far bigger than expected | At least one in the demo, one per region later. Planned in the layout, not added afterwards |
| Particles | Dust, drops, steam, sparks | Each has a source and shows something: wind, depth, light. Few, because of VR cost. Fine dust is everywhere around the player, different in every stratum and lit by its lamps (`AStratumAtmosphere`, values in `AIR` of `Tools/Editor/strata.py`). It belongs to the place and not to the lift or train: during a ride it flies past the player, in closed cabins only outside, and near walls and edges it is pushed aside. It can be turned off, and its cost was too small to measure (2026-12-26, nine views in stereo). In the largest halls there are 0 to 2 streams of air per place, only to look at: particles on a bent way through four points, moved by the material (`stream()` in `Tools/Editor/place_lib.py`, `build_kit_streams.py`). Nobody gets into them, the story does not explain them, and they keep clear of what a view is about. "Mist and particles" on low turns them off. In stereo they cost 0.14 ms on average and 0.5 ms at most, in the first view of the shaft (2026-12-28, 17 views with and without them) |
| Mood | Dark, with cold light from above through haze. White lamps light the rooms and are on from the start. Orange ones stand beside the way, are dark until the player comes close, then flicker twice, come on with a dull thud and stay on for good (user, 2026-12-30 and 2026-12-31) | Players leave a trail of light behind them, and nothing tells them so. What leads on is a white lamp far ahead, a shape in front of light, or the next orange lamp that comes on in time (`AStratumTrail`, `trail=True` in `place_lib.py`). A place where all orange lamps are still dark has to show where its floor ends. So far in the first two places. Lamps that belong to a lever, a light sphere or a home keep their own logic |

## Route layout

The mix makes the world. Straight ways and right angles are fine and fit the structure, they just must not be all there is.

- **Straight and winding take turns.** Long straight bridges show the scale. Between them the way bends, climbs, drops and passes under and around things.
- **Any angle.** Next to 90 degree corners there are others: some bridges cross the shaft diagonally, some ledges follow slanted walls, collapsed parts force a detour.
- **More than one way.** There are forks, side paths and places seen long before they are reached. Some lead back into the loop.
- **Tight and wide take turns.** Crawlspace-like gaps and low corridors open onto huge views.
- **The goal keeps coming back into view.** The way there turns away from it and returns, always from a new angle or height.

## Teaching the limits

The player must be able to judge how far they can jump and how deep they can drop before it matters. No text, only the layout:

- **Fixed measures.** Jump 3.4 m far and 0.7 m high, deepest drop that belongs to a way 2.5 m, the same everywhere and for both pawns (`StratumLimits.h`). Players may jump down up to 7 m on their own, so everything that deep below a way needs a way out or a fall zone: `Tools/run_drops.sh` finds the rest, also inside of the zones in `WAY_ON`. Sprinting makes long ways shorter, but not jumps longer. Railings are 1.1 m and cannot be jumped. Gaps and drops are clearly possible or clearly not, never close to the limit.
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
- **Music is for rare moments.** Three so far, the third is short and belongs to the title.
- **Each stratum sounds different.**
- **Walls and doors count.** In a closed corridor there is no wind. Near an opening it can be heard from that direction, and an opening door lets it in.
- **Quiet first.** Tight rooms are nearly silent, so stepping out into the shaft is also felt through sound. The start door is the first such moment.
- **A lever sounds in layers:** the hand, the teeth, the stop, and half a second later the room behind the plate. The large thing it moves has its own sound, at its own place.
- **A lever for something large looks like it:** its handle moves a rack, a wheel and a weight beside it, in the style of the region. Levers for small things stay plain.
- **Large and far away is quiet, but not silent.** Such sounds come later, as sound does, and raise the ambience of a place by 1 dB at most (measured with `Tools/run_sound_check.sh`). Walls don't hold them back, so their reach is about twice the distance one looks at them from.
- **Sound guides.** Wind means there is a way out into the open. A hum means there is a lamp or a mechanism.

## Architecture

- **World and state (shared):** mechanisms, their state, light spheres, fall recovery, saving.
- **Interaction (shared):** a mechanism exposes one interface. Pawns only supply *how* it is pointed at and driven: view ray + button on flat, hand + grip/trigger in VR.
- **One pull at a time:** what moves ignores a second pull until it has arrived (`bFinishFirst`), and the lamp at the control blinks until then. Two quick pulls once turned the crane around under a player who did not notice.
- **Holding (VR):** a mechanism also says where a hand holds it (`GetGrip`), ladders do the same. As long as the trigger is pressed, the glove closes around that place and stays there, wherever the controller goes, up to 60 cm away. Only the picture knows about it: what a lever or the climbing does still comes from the controller. A lever has to be pulled 85 % of the way, ticks in the hand that pulls it, and stays down until that hand lets go. A lamp in that hand hangs from the wrist and still shines where the controller points.
- **Loose things:** a few small things can be taken, carried and thrown (`AStratumLooseThing`, `thing_to_take` in `map_lib.py`, the list is in `loose_lib.py`). As long as the button is held they follow the hand, or on flat a point in front of the eyes, as bodies with weight: they stop at walls and knock against them. Let go, they keep the speed of the hand. In VR a thing is held the way it was grabbed: by its handle if the hand is there, else by the part that the hand is at. What hangs from a handle (bucket, kettle, radio) swings a little, a pendulum in the code and not in the physics. They go through the player, so that nobody stumbles or stands on what they carry, they rest without cost, ride on lifts, and are not saved. The way on never needs one, because each can fall into the deep. Small things in the furniture of a place (`TWINS`) become loose ones by themselves when the place is built, in every place. `TWINS_STAY` names the few that nobody can reach. Crates have a floor and four walls for the physics, so what is put into one lies in it. The body of the player is posed after the physics, or the glove would trail behind what it holds.
- **In front of things (VR):** all fingers stretch out before a hand takes a lever, a chain, a wheel or the lamp (`IsForWholeHand`), only buttons get a pointing finger. The own lamp makes room at once and hangs on the wrist.
- **Touching (VR):** gloves stop at the real surface of walls and things and glide along it, up to 30 cm in front of the hand, then they go through. Only the picture, see `KeepOut` in `StratumVRCharacter.cpp`. Trace channel `Hand`. What has no collision for the body gets the profile `HandOnly` from `map_lib.py`, except light, mist and paint.
- **Small tower:** many loose pieces that stand on each other are one actor (`AStratumLooseStack`), which is not simulated until something touches it: a hand in VR, a thing that hits it, or a use. A hand can take pieces out one by one and put them back. With a key only what lies on top comes off alone, any other piece brings down what it carries, because nobody can be careful with a key. It stands again after loading, and stays as it is after a fall of the player.
- **What can be used (screen):** somebody who sits at a screen has no hand to reach out with, so the part in front of them gets a thin bright edge, and below the middle stands the key and what it does (user, 2026-12-29). A mechanism says what a use would do and which parts one touches (`GetUse`), nothing while it has no power. The flat pawn asks for it (`UStratumUseHintComponent`), the VR pawn does not. The edge is a second, slightly larger mesh behind the part (`build_kit_outlines.py`), so the renderer needs nothing for it. "Show what can be used" in the menu turns both off. So far only levers and buttons have it (`SHOWN` in `build_kit_outlines.py`, 2026-12-31). On wheels the spokes and the hub got lines of their own and some faces were filled, so wheels, chains, cords and loose things only have the key, until it looks right on round parts too.
- **Shadow of the body:** it falls in the light of the world, but not of the own lamp, which sits so close that it would cover half the view. Hidden copies of its parts throw it, in a lighting channel of their own (`UStratumBodyComponent::AddShadow`): every lamp with shadows is in both channels, the carried one is not. The head exists only there. Lights that are made while the game runs have to go through `UStratumGraphics::SetUpLamp`. Off for the VR pawn (`bThrowsShadow`), until its cost next to a lamp is measured in stereo and somebody has seen it in the headset.
- **Pawns (separate):** a flat pawn (mouse/keyboard, gamepad) and a VR pawn (motion controllers), chosen once at launch.
- **VR is opt-in:** it starts only with `-vr`. `bStartInVR` stays off.

## VR comfort rules

- Smooth and teleport movement, snap and smooth turning, vignette (off, while moving, always; off by default). All are player settings. "While moving" includes rides faster than 1.5 m/s.
- Pushing the stick forward leads to where the player looks (default), to where the left hand points, or to where the player looked when the walk began. "Stick dead zone" in the menu is the angle around straight ahead that still counts as straight, 0 to 15 degrees, 0 by default.
- The benchmark is the only place where the view does not follow the head: it flies the same path as on a screen, so that results can be compared (the user on 2026-12-29). The page warns of it before, a second press is needed, a switch keeps the headset black meanwhile, and the menu button stops it. No body and no hands are drawn.
- The game never moves or rotates the camera on its own. Lifts are the exception: they move the player at constant speed, with a visible fixed frame around them, and solid sides where a wall passes closer than about 2.5 m. The long one speeds up and slows down softly, at most 1.6 m/s².
- Walls are solid for the body, but nothing can stop the player's head. When the head gets into something solid the view fades to black within 0.12 s and comes back outside. The camera is never pushed back. Teleport does not work through walls.
- Teleport is aimed with the stick, or by holding the trigger of a hand that has nothing to use. Letting go teleports. The marker only shows places where the whole body fits, so it never promises what does not work.
- Falls fade to black after about 1.4 s, or exactly at the impact if that comes within the next half second. Only after less than 4.5 m the landing is seen. The view never stands still or tilts for it, the head stays free the whole time. Somebody who jumps off a rising lift is faster than that sooner, so the speed counts as well as the depth.
- "Calm rides" (off by default, also on a screen) darkens the edges of the view, the more the faster a train or lift is (from 3 m/s). It changes nothing about the ride itself.
- "Running" in the menu (the user on 2026-12-31, instead of "Always run"): while the sprint button is held (default on a screen), on and off with one press (default in VR, because holding a stick down while pushing it is hard on the thumb), always, with the button for walking, or in VR with the right stick pushed forward. With the right stick it has to lean further to the side than usual to turn as well, because no thumb pushes exactly forward. Screen and headset each have their own.
- In the menu the right stick scrolls, left and right it counts like the left one. Only one of the two at a time, so scrolling never changes a value.
- Playing seated: the player can be raised in the menu, and what has to be picked up lies at about 1 m or can be pointed at from 1.6 m.
- Screen and headset have separate settings where the device makes the difference: picture and volumes are two sets (`FlatPicture`, `VRPicture`, `FlatVolumes`, `VRVolumes`), and the pawn says which one counts. Everything else in the menu exists only for one of them anyway. Saves are shared.
- On ladders the world moves only as far as the player's hand does. A trigger that is pressed up to 0.6 s too early still grabs the rung.
- What passes a rider's head closer than 60 cm does so slower than 1 m/s: lifts drive the first and last 2.3 m at 0.95 m/s. Lamps and pipes along a lift lie flat on the wall.
- A wall or block that moves beside a rider stays below about 25 degrees of the view per second.
- Everything to use can be reached seated: buttons and levers at 80 to 125 cm, chains at 150 cm.
- Nothing that turns may turn the view: whoever stands on something that turns is carried along, but keeps looking the same way.

## Scope

`L_Strata` is the game since 2026-12-25: 22 places in six strata, about 2 hours (123 minutes in the first playthrough). The first world `L_World` (17 minutes), the 10-minute demo `L_Demo` and the test level `L_Shaft` stay in the project for comparison, only `L_Strata` is in the download. The full game takes maybe up to 5 hours for a playthrough. Routes and plans are in `spoilers/`.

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

**Textures:** all are our own, made by `Tools/Editor/build_textures.py` from noise formulas: concrete (8 m, 4096 px), metal and paint (2 m, 2048 px), each with color, normal and a mask for cavities, roughness and stains or rust. About 100 MB together, always loaded. The materials map them by position along the main axis of each face, so meshes need no UVs. How far away they are read is part of "Distant detail" in the menu: relief to 180 m and color to 390 m on High, a third of that on Low, twice as far on Very high (`stratum.WallRelief`, `stratum.WallReach`). Mip maps average fine contrast away, so what is left of it is made up to three times stronger between 15 and 90 m (`stratum.WallContrast`). Nothing finer than a pixel is added, so it does not shimmer more than before.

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

What the lines on the page "Graphics" cost (2026-12-28, flat at 2560x1440, GPU time of ten large views, against everything on High with 4x, which takes 1.9 to 3.0 ms and repeats within 0.4 %). The help texts in the menu say the same in words, so measure again before changing one of the steps (`Tools/run_benchmark.ps1 -Picture "(Shadows=Low)"`, for the edges `-Cmds "r.MSAACount 2"`). Not measured in stereo or on another graphics card, except for "Distant detail", which was measured again in eight views after it got the walls. In stereo Low takes 3 % less and Very high 1 % more, 7 and 3 % at most. That walls keep their detail on High costs 0.2 ms in stereo in the largest view (8.65 to 8.88 ms) and nothing that can be measured in the others.

| Setting | GPU time | Most in one view |
|---|---|---|
| Shadows medium / off | 0 / -4 % | 0 / -15 % |
| Mist and particles medium / low, no dust | 0 | 0 |
| Distant detail medium / low / very high | -1 / -3 / +2 % | -2 / -9 / +9 % |
| Edges 2x / 8x | -14 / +35 % | -19 / +45 % |
| Overall on low, with 2x | -20 % | -26 % |

### The 2-hour world (2026-12-25)

`L_Strata`, stereo, 2 x 3040x3040, own limit 9 ms on average per view, because the headset needs more than the benchmark shows. Numbers per view are in `spoilers/WORLD_PROGRESS.md`. What costs and what doesn't, from GPU profiles of the slowest views:

- **Pixels of large walls, not the number of parts.** All walls of the shaft cost 1.1 ms, all lamp housings, railings and small parts together less than can be measured. Cull distances for small parts are not worth it.
- **Lights with shadows cost 0.4 to 0.75 ms each as soon as their cone is in view, also right through a wall.** Not more than two per view. `light_area` in `place_lib.py` switches such a light on only in the zones that can see it.
- **Fixed costs** are about 3 ms in every view: depth, resolving MSAA, bloom, tone mapping.
- **All surfaces come from one shader** (`SKIN` in `build_surfaces.py`): stains, runs, dust in corners, worn edges, wet patches. Two looks into the distance map only within 30 m, fine wear as far as the relief (see Textures).
- The PC drifts by up to 0.6 ms between hours. Only measurements of the same hour can be compared.

### Better graphics for the flat screen, measured only (2026-12-26)

`L_Strata` with option B, 3840x2160, same PC, settings only on the command line. 10 views from the first five strata, times in ms. 60 fps allow 16.7. The first run of each variant compiled shaders and does not count.

| Variant | Avg frame | Slowest view, avg | Worst p99 |
|---|---|---|---|
| A, today, 4x MSAA | 4.1 | 5.5 | 8.6 |
| B, Lumen with ray tracing | 13.1 | 15.5 | 18.3 |
| B, Lumen without ray tracing (`r.Lumen.HardwareRayTracing 0`) | 13.4 | 15.9 | 17.6 |
| B with MegaLights (`r.MegaLights.EnableForProject 1`) | 14.8 | 17.1 | 18.2 |
| B at 67 % resolution, scaled up with TSR | 8.4 | 9.6 | 11.5 |
| **B without Nanite** (`-Set "r.Nanite.ForceEnableMeshes=0"`) | **11.9** | **14.3** | **16.3** |

- **60 fps:** every view reaches it on average with every variant except MegaLights, there one view (the largest hall) does not. The slowest 1 % of frames stay below 16.7 ms only without Nanite and at 67 %. This is an RTX 4080 SUPER, so slower cards need the 67 % or less. The soft 120 fps for low quality are what A does today.
- **Look:** the difference is small. Shadows are sharper and fall from more things, and close to lamps a little light bounces back. Most light in this world is haze and glowing parts, and those stay as they are. It is the same world, all places stay readable. For two to three times the frame time that is little, so new light made for it would have to come first.
- **What Nanite breaks:** its meshes are simplified too much. Grass, thin leaves and the dust in the air disappear, slits in far walls close, round tanks get corners, and the largest far scene tears open into shards (that scene was not measured without Nanite). 135 of 249 materials lack `Used with Nanite`, those meshes get the grey default material. The meshes have LODs of their own, so Nanite brings nothing here.
- **What breaks without Nanite too:** one wall material loses its ribs and turns pale (cause not looked into). Warm light of the lamps leaks onto the large pillar of the shaft. Water mirrors only what is in the picture or in the Lumen scene, so some reflections of lamps are missing.
- **What works:** mist, haze, beams of light and all glowing parts, without Nanite also the dust. The views of the last stratum took 9 to 13 ms in B (with Nanite), against 3 to 5 today.
- Not looked into: ghosting of TSR in motion, one window view that was covered in B, other graphics cards.

**Built since 2026-12-27**

- `Config/Custom/RayTracing/DefaultEngine.ini` has the settings, `Tools/package_rays.sh` makes the second build: the same program, cooked again with these settings. In the project: `-game -nohmd -CustomConfig=RayTracing`.
- "Turn ray tracing on" in the menu asks, starts the other build and leaves this one (`Source/Stratum/Core/StratumRayTracing.h`). Both use the same settings and saves. The choice is remembered only after the other build has run for 20 seconds, so one that crashes is not started again.
- The package needs shaders for Direct3D 12 only, so those for 11 are switched off there. Cooking takes about 9 minutes, the folder `RayTracing` has 1.6 GB.
- The walls of the seam have their ribs again (in a ray tracing shader `ddx()` is a plain 0, so `ddx(x).z` did not compile and the material was replaced by the default one). The water mirrors what is around it, also what is not in the picture (`r.Lumen.TranslucencyReflections.FrontLayer.EnableForProject`).
- Ambient light: none is added any more (`stratum.RayAmbient` 0, it was 2). It stood in for the light that did not bounce, and without it the three places are 2 to 10 % brighter than before. By default the engine only lets ambient light into rooms whose walls are 10 m away (`stratum.RayAmbientDistance`).
- `stratum.SwitchRayTracing` does the same as the line in the menu, for tests.
- **Reflections of what is not in the picture** (2026-12-28). Rays left out everything that looks smaller than about 1 degree, a lamp of 1.3 m from 40 m on. And Lumen does not know the colors of the instanced meshes that nearly the whole world is made of: without Nanite the engine leaves them out, so rays that hit them came back black. The part of the picture that is mirrored from the screen hid both, until the camera tilted. Now the rays find small things and light what they hit (`HitLighting`), for 0.6 to 1.1 ms at 2560x1440.
- **Light that bounces comes from every surface**, also from those outside the picture (`r.Lumen.HardwareRayTracing.LightingMode 1`), decided by the user on 2026-12-28. It costs 0.6 to 1.0 ms at 2560x1440 in `cell`, `fans` and `weights`, and makes them 9 to 19 % brighter. Shadows at the places the rays hit (`HitLighting.ShadowMode`) would cost another 0.6 to 2.1 ms and change nothing visible.
- One bounce is enough. Behind the furnace of the home room the path tracer (`showflag.PathTracing 1`) gives a brightness of 5.5 without a bounce, 6.6 with one and 6.7 with four, because the walls are dark.
- **Three steps in the menu** ("Light and reflections", `RayDetail`). Low and Medium look for reflections and indirect light more coarsely. Average time of the graphics card (RTX 4080 SUPER) in `cistern`, `fans`, `weights` and `chain`, and the slowest 1 % of the frames:

| | High | Medium | Low |
|---|---|---|---|
| 2560x1440 | 8.0 to 10.8 ms (9.0 to 11.6) | 6.8 to 9.0 (7.5 to 10.1) | 5.8 to 7.6 (6.6 to 8.5) |
| 3840x2160 | 14.0 to 19.9 (14.5 to 20.4) | 11.6 to 15.8 (12.2 to 16.4) | 10.2 to 13.5 (10.6 to 14.3) |

Measured on 2026-12-28 with soft shadows from every lamp and light from every surface, which costs 0.7 to 1.0 ms of it on High, 0.5 to 0.8 on Medium and 0.2 to 0.3 on Low at 2560x1440. 60 fps at 3840x2160 need Medium, or High with a lower render resolution.

**All places on High** (2026-12-28, 160 views at 2560x1440, same PC): 8.9 ms per frame on average, the graphics card 8.3 of it. Slowest are the lookout of `cistern` (`464_Lookout`, 13.8 ms) and the way back in `fans` (`454_FansBack`, 12.0). 4 views stay below 90 fps on average, in 47 the slowest 1 % of the frames does. No view falls below 60 fps, not even with those. The ten slowest views, time of the graphics card and its slowest 1 %:

| | High | Medium | Low |
|---|---|---|---|
| 2560x1440 | 10.2 to 13.3 ms (11.3 to 14.6) | 8.1 to 9.6 (9.2 to 10.6) | 7.0 to 8.5 (8.2 to 9.6) |
| 3840x2160 | 18.6 to 27.0 (19.7 to 28.3) | | |

`-Picture` of the benchmark can't set `RayDetail`. Values of a run that still compiles shaders are too low, because what is not ready yet is not drawn: repeat it when the frame time is far above that of the graphics card.

- More than one bounce in reflections (`r.Lumen.Reflections.MaxBounces`) brings nothing: 1 against 4 differs as much as 1 against 1 a few seconds later, in `cistern`, `fans` and `weights`. It costs 0.3 to 0.4 ms in halls and 1.1 to 2.1 ms over water at 2560x1440. 4 costs the same as 2.
- **Every lamp throws a shadow** (`stratum.RayLampShadows`), decided by the user on 2026-12-28 from pictures. MegaLights traces them with rays, so an edge gets softer the farther the shadow falls (`stratum.RayLampSize`, 12 cm). "Soft shadows" in the menu switches that off, as a matter of taste: then a lamp has no size, and every edge is sharp. Shadow maps are no good way to get hard shadows: after turning MegaLights off in the running game there are none in `fans` until every lamp is made anew, and also then some are missing in `weights`.
- What lamp shadows cost at 2560x1440: soft ones 10.2 ms for the whole picture in `weights`, 10.2 in `fans`, 9.6 in `stacks`, hard ones 0.2 to 0.3 ms less, shadow maps 0.7 to 1.2 ms less. MegaLights without its coarser pixels (`r.MegaLights.DownsampleMode 0`) takes 1.1 to 1.9 ms more and looks the same. The older ray shadows (`r.RayTracing.Shadows`) take 7 to 19 ms.
- Virtual shadow maps were never on: `UseVirtualShadowMaps()` needs `r.Nanite.ProjectEnabled`, and says nothing when it is off.
- The housing of a lamp (`SM_Lamp_*`, `*_Lamp_Case`) throws no shadow. Its light hangs in front of it, so half of the wall behind would be dark.
- Rows of lamps have only a few real lights, the rest only glows. With shadows the walls beside those stay black. `EveryLampWithRays` of `AStratumLightRow` makes every lamp a real light with ray tracing, so far in `stacks` at half the strength.

**What a flat version with these graphics needs**

- **A build of its own.** `r.ForwardShading` and `r.MSAACount` can't be switched in a running game, and every shader depends on the first one. One project can make both builds: the same maps, code and saves, other `RendererSettings` for the second one. A second package of about the same size, and twice the shaders to compile.
- Nanite off, Lumen on, ray tracing as an option (it needs its own shaders, the gain in the pictures is small), a slider for the resolution with TSR.
- An evening of looking through all places: repair the one broken wall material, remove light that only fakes indirect light, set the exposure of dark places again.
- Every later change of a material or lamp has to be looked at in both.

Repeat it with `Tools\run_benchmark.ps1 -Option B -View Flat -Map L_Strata -Set "r.Nanite.ForceEnableMeshes=0"`. Pictures: `Saved/Benchmarks/Fl_*`.

### HDR on the flat screen (2026-12-27)

- Off by default. In the menu under "Display": HDR, white level (200 nits, from 80 to 1000: below that one can hardly read the menu any more), peak brightness (the monitor's own, or up to 2000). `UStratumGraphics` applies them, never for a headset and never in the editor. It switches without a restart. What counts is the monitor that the window is on (`SWindow::GetIsHDR`), not `GRHIIsHDREnabled`, which is one switch for all of them: on a monitor without HDR the setting stays chosen and does nothing, also after moving the window or switching HDR in Windows.
- `r.AllowHDR=1` only allows it and costs nothing while HDR is off.
- **UE 5.9 crashes with HDR**, even in an empty map: the shaders that lay the menu over the picture in a step of their own do not fit together (`SV_Position` in different registers). `r.HDR.UI.CompositeMode=0` leaves out that step. Try it again with every new version of the engine.
- **Without that step nobody converts the colors of the menu.** The window of the packaged game stores nits on the PQ curve in the colors of Rec. 2020, so 1.0 means 10000 nits. Orange (1, 0.42, 0.11) became 10000, 40 and 0.4 nits: red. `FStratumMenuColors` does the conversion now: primaries, white level, curve, and the alpha of dark layers. Everything new that is drawn on the screen with Slate needs it as well. A build with the editor has a linear window, where the menu can't get brighter than 80 nits, so judge the menu in HDR only in the packaged game.
- **The curve for HDR swallows dark rooms.** In four halls dark tones had a quarter of the brightness they have without HDR. `stratum.HDRGamma` (1.19) lifts them before the curve. Now dark and middle tones are equal within 20 %, black is a little deeper and lamps go beyond white.
- Pictures taken in HDR hold linear light, 1.0 is 80 nits and everything above is cut off.

### How bright the whole game is (2026-12-27)

- Every place sets its own exposure (`Exposure` of its `AStratumMood`). On top of all of them lies one number, `stratum.Exposure`, -0.75 since 2026-12-27: the game was made darker as a whole, for the screen and the headset. 0 is how it looked before.
- The player adds to it in the menu ("Exposure", 0 by default, one set for the screen and one for the headset). "Gamma" next to it only lifts dark tones.
- To compare: `Tools\play.ps1 -Exposure 0`, or 0.75 more in the menu. The menu itself stays as bright as it was.

### Visual errors in stereo

| Option | Error | What to do |
|---|---|---|
| A | Movable sun: shadows are missing at the outer edge of the right eye. UE renders them for the left eye's view only (`ShadowSetup.cpp`). | Fixed: no movable sun with shadows. Bake sunlight if it is wanted. |
| A | Fog does not cover empty background, which stays black. | Fixed: `Backdrop` sphere in `L_Shaft`. |
| B | Indirect light is missing at the outer edge of the right eye. | `r.Lumen.StereoOptimizations 0`, about 0.7 ms. Used in all B stereo rows. |

### Consequences for content

- No Nanite and no Lumen (`RenderUtils.cpp:1622` and `:2810`). Repeated geometry goes through `AStratumInstancedMesh`, with LODs on every detailed mesh.
- Indirect light is collected ahead, hall by hall, and read by the materials (`Source/Stratum/World/StratumBounce.h`). How it works, what it costs and how to add a hall: `spoilers/INDIRECT_LIGHT.md`.
- **Open:** the slowest 1% of frames stay under 11.1 ms only while the PC is quiet. The rest of the cost is mostly geometry in views across the whole shaft (04 and 08). Next: HLOD for distant walls.

### Two surfaces in one plane (z-fighting)

Two surfaces at exactly the same place flicker, because rounding decides which one is in front. `build_demo.py` prevents it for everything made of boxes: `coplanar.py` finds faces in the same plane, at any angle, and moves the smaller one by 6 mm or more. The map build reports what it could not fix. New meshes with large flat sides belong in `FLAT_PARTS` in `build_demo.py`. Inside a mesh, `Shape.separate()` in `kit_lib.py` does the same for its boxes. Pipes and other round parts are not checked, so their ends need their own distance to the border.

`Tools/check_views.sh` finds it in pictures along a recorded playthrough at full size: each view is drawn twice with different near clipping planes. That moves nothing in the picture, but it changes the rounding, so only fighting surfaces look different. Edges very close to the camera can give a false alarm. Along the path of the first playtest it went from 128 of 251 views to 6. Causes were panel ends in one plane, cut pipes in the plane of floors, and 45 degree bevels where the material could not decide for a texture direction. `Tools/find_flicker.py` is the older, coarser check of fixed places.

After the first playthrough of `L_Strata` (2026-12-25) the replay of all three recordings found 200 views with a few flickering cells. Most came from two kits that drew the same side twice: the side strip of every wall in `stacks`, and the sides of every recess in the water and iron walls. Fixed there, the marked cells went from 3274 to 1493, and half of the rest lies in haze or on moving parts. Two checks name the pair of surfaces: `check_coplanar` at the places that `check_views.sh` marked, `check_lods` within single meshes. `check_lods` also lists pairs that look the same, those do no harm.

### The benchmark for players (2026-12-29)

In the menu under "Graphics". About a minute in `L_Benchmark`, a small map of its own: a flight through four rooms, first once for the shaders, which does not count, then once more to measure it. The result says whether the goal is reached (30 to 240 fps, 90 at first), average, p95, p99, whether the graphics card or the processor is the limit, and all of it again for the run before. It stays on the PC: in the settings, and as a table in `Saved/Benchmarks`.

- **It gives nothing away:** no controls, no machines, no lamp to find, no room that looks like a place of the game. Whoever has never played can use it.
- **Honest means a little too heavy.** The hardest room costs 5 to 6 fps more than the hardest spot of the game, on a screen with ray tracing as well as in a headset (the user on 2026-12-29), so whoever reaches their goal here has some headroom everywhere. "Goal" goes by the slowest room, not by the average of all.
- **Four rooms, so that the result says what is slow:** many lamps with shadows, water between wet walls, a view of 600 m through haze, and a narrow corridor as the easy case.
- **The same flight in a headset.** The view does not follow the head there, see the comfort rules. A headset sets the pace, so what counts is the work for a picture, and how many came too late.
- It uses the settings of the player and only takes V-Sync and the limit of the frame rate away. It does not replace the measurements in `L_Strata`: those say which place of the game got slower.

Compared in the same hour on the PC above, ms per frame:

| | Ray tracing, 2560x1440, High | Headset, 2 x 3040x3040, High |
|---|---|---|
| Hardest spot of the game | 14.1, 71 fps (`464_Lookout`) | 9.3, 107 fps (`403_FirstView`) |
| Many lamps | 9.3 | 9.8, 102 fps |
| Water | 15.4, 65 fps | 9.8, 102 fps |
| Wide view | 8.7 | 8.0 |
| Narrow corridor | 8.3 | 4.6 |

The rooms with ray tracing are averages of the whole flight, those for the headset averages of the views along it, measured without a headset. The same spot differs by up to 1 ms from run to run, so compare more than once.

**Compare again before a release, and when the hardest spot of the game has changed:** `Tools/run_benchmark.ps1` with those views, `RAYS=1 Tools/run_game_benchmark.sh <label>`, and the views of `L_Benchmark` with `-Option A -View Stereo`. The rooms are made in `Tools/Editor/build_benchmark.py`. What makes them heavier: wet surfaces only cost something with ray tracing, clear water and layers of haze mostly in a headset, the reach of the lamps both.

### Repeat the measurement

Close the editor, then `Tools\run_benchmark.ps1 -Option A -View Stereo` (or `B`, `Flat`), for the demo with `-Map L_Demo`. About 2 minutes per run, results in `Saved/Benchmarks`. The scene comes from three scripts in `Tools/Editor`, run in this order: `build_textures.py`, `build_kit.py`, `build_shaft.py`. The last two are enough when the textures stay the same. `-Lamp` adds the lamp of the player to every view, for everything that changes shadows. `-Send Carrier_Rise` brings the town of `rise` up first, without it the views 620 to 631 look into an empty hall.
