# Stratum: backlog

What comes next, in the suggested order. Design and decisions are in `DESIGN.md`, rules in `CLAUDE.md`. Remove items when they are done.

**State (2026-12-23, commit `4242776`):** one greybox shaft with corridor, door, bridges, stairs, lift, lamp and fall recovery. Playable on flat and in VR. Own textures, haze, edge darkening, solid walls, foveated shading in VR. The headset test before that commit was fine except for repeating textures. The fix for those is in the commit, headset feedback on it is still open.

## Milestones

1. **Test level (now).** `L_Shaft` shows that movement, look and performance work. It stays as the map for playtests and benchmarks.
2. **10-minute demo (next).** A real, designed level in its own map, for example `L_Demo`. Everything under "Next" serves it.
3. **Full game (goal).** 1 hour or more, maybe up to 5 hours for a playthrough. Not planned in detail before the demo is fun. See "The full game" below.

## Next: the 10-minute demo

1. **Player body.** Looking down shows hands, body, legs and feet. Comes first because climbing needs hands and feet.
   - Today there is no body on flat, and VR hands are plain boxes.
   - Start with the mannequin and its rigs in `Content/Characters/Mannequins` (from the UE template), replace it with an own design later.
   - Flat: first-person body, camera must not clip into it. Hands reach for buttons and levers.
   - VR: hands follow the controllers. Arms, legs and feet are estimated, which can look wrong. Test early in the headset and make the body optional there.
   - The body must not count as a wall for the head fade, teleport line or edge darkening.
2. **Ladder.** The riskiest piece for VR comfort.
   - Shared movement mode in `AStratumCharacterBase`. Hands and feet are placed on the rungs.
   - Flat: move keys or stick. VR: hand over hand, the world moves only as far as the player's hand does. Or skip it by teleport.
   - Letting go must lead into the normal fall and recovery. Add it to `playtest.py` and place one on the route.
3. **Jump.** For flat and VR, with keyboard, gamepad and VR controllers.
   - Only the old template class has it so far. Needs an input action, a height and a distance that fit the gaps.
   - VR: check comfort in the headset. Teleport reaches exactly as far, as high and as deep as a jump, so routes and puzzles stay the same.
   - Fix the numbers early and never change them per place, because the player has to learn them: jump distance, jump height, deepest safe drop (now 2.5 m).
   - Check that railings, lift and fall recovery still work when the player can jump.
4. **Playtest tracking.** The game quietly writes down how a playthrough went, so the level can be adjusted by numbers and not only by feeling. Comes before the new layout, so the first walk through it is already recorded.
   - One file per playthrough in `Saved/Playtests`, with date and flat or VR in the name. It stays on this PC, nothing is sent anywhere.
   - A few times per second: time, position, view direction, speed, frame time.
   - Events with place and time: door, lever, lift, light sphere, shortcut, ladder, jump, teleport, fall and return, head in a wall, changed comfort settings, pause and quit.
   - Named zones along the route (simple boxes in the map), so the result says "first bridge: 48 s" and not only coordinates.
   - A script, for example `Tools/summarize_playtest.py`, that shows per zone: time spent, share of walking, standing and looking around, falls, tries per jumping part, ways walked twice. Plus a map from above with the path and the places where the player stood or fell, and a comparison with the planned times in `DESIGN.md`.
   - Questions it has to answer: where do players get lost, where is it boring, which jump is too hard, which view makes them stop, is VR slower than flat?
   - Shared code for both pawns, no measurable cost per frame, switched off in shipping builds.
5. **New route layout.** Playtest feedback: the route is very linear, everything is straight and turns are simple 90 degree corners. Straight parts are fine, the goal is a good mix.
   - True today: `build_shaft.py` lays all pieces along X or Y, with one 80 m bridge straight from the door to the pillar and a single way through.
   - Plan it on paper first, as a sketch from above and from the side, and agree on it with the user before building. Include loops, spheres, shortcuts, jumping parts and the point of no return, so the route is not rebuilt for each of them.
   - Follow "Route layout" in `DESIGN.md`.
   - New kit pieces: walkways in odd angles and curves, ramps, broken and sagging bridges, stairs with landings, ledges of different widths, narrow gaps between volumes.
   - `SM_Block` is textured by world axes, so turned blocks would show skewed textures. Fix that in `SURFACE` in `build_kit.py` first.
   - Build it as a new map and keep `L_Shaft` as it is, so playtests and benchmarks stay comparable. The demo map needs its own playtest route and benchmark views.
6. **Light spheres and shortcuts.** Checkpoints in the spirit of Dark Souls 1, but with our own objects: glowing spheres instead of bonfires.
   - Touching a sphere wakes it and saves the game: position, doors, lift, power and opened shortcuts.
   - The route loops back. A door that opens from one side only, a ladder to drop or a lift to call connects a late place with an early sphere. The goal is the "Ah, here I am!" moment and a feeling of progress.
   - A fall brings the player back to the last sphere, no longer to the last ledge. Opened doors, shortcuts and power stay as they are. Until spheres exist, the ledge recovery stays.
   - Place spheres close to hard parts, so a fall costs a minute at most.
   - Spheres are part of the structure, not floating markers: set into a niche, a mast, a socket in the wall, with cables running to them. Waking one also lights fixtures around it, for example a row of old lamps along the ledge. These stay on and can be seen from far away, so looking back from high up shows where the player has been.
   - The shortcut door: about 2 to 4 minutes into the walk the player passes a door that does not open from this side, with light under the gap. Much later they open it from the other side and know where they are.
   - The demo needs at least two spheres and this one shortcut.
7. **Parkour parts.** Jumping puzzles and other challenges on the way, since there are no enemies.
   - Ideas: gaps, narrow beams, moving platforms, lifts to jump from, steep surfaces to slide down.
   - Points of no return: the player slides or drops down and cannot go back until they find a shortcut that leads into the known loop again.
   - Never a dead end: below every such drop there is a way on, and a light sphere soon after it.
   - Teach the limits without text, see "Teaching the limits" in `DESIGN.md`. This has to come before the first dangerous jump.
   - The 2 m slabs can only serve as a ruler if a joint lines up with the edge. Today the material shifts them randomly (`SURFACE` in `build_kit.py`), so walls below ledges need a fixed offset.
   - Sliding is new movement. It starts only when the player chooses to, and needs a comfort check in the headset.
   - For the demo: one harmless practice place, one real jumping part, one point of no return with its shortcut.
8. **The big reveal.** The one moment of the demo people talk about. The feeling to aim for: the long lift ride in Elden Ring that ends in a huge world underground, and the giant structures on the horizon in Destiny. Our own place and shapes, nothing copied.
   - The lift leaves the open shaft and enters a closed one: tight, dark, nearly silent, for about half a minute. First a draft can be heard, then light falls through gaps, then the wall ends and a space opens that makes the first shaft look small.
   - What makes it huge: a few clear shapes instead of many details, layers fading into haze, tiny lights far away for scale, something slow moving in the distance, and a part of the way ahead visible in it.
   - The ride keeps to the lift rules for VR: constant speed, fixed frame around the player. The view opens to the side the player is likely to face, but the camera is never turned.
   - It has to hold 90 fps in VR. Add it to the benchmark views from the start.
9. **Look and feel.** What makes the game look and feel like a big production, most effect first. Steps a and b are small and can be done in the test level at any time.
   - Chosen from a long feature list on Reddit: <https://www.reddit.com/r/aigamedev/comments/1ym641u/ask_ai_to_consider_all_these_features_to_make/>. What does not fit is under "Decided against".
   - a) **Reflections.** Metal and damp concrete have nothing to reflect today. Place reflection captures: corridor, ledge, pillar, lift, shaft.
   - b) **Bevels.** All edges are razor sharp. Small bevels in `build_kit.py` catch the light. Near LODs only, and watch the triangle count.
   - c) **Indirect light.** Light does not bounce, so shadows look dead. Compare baked light (needs `r.AllowStaticLighting` and lightmap UVs, the kit has none) with weak fill lights without shadows, placed by hand.
   - d) **Composition.** Silhouettes, leading lines, light against dark, one color mood per region, things that show scale. Part of the layout sketch, costs almost no frame time.
   - e) **Details up close.** Worn edges, decals for stains, cracks and faded markings, damp spots with small puddles.
   - f) **Game feel.** A jump still counts just after leaving the edge or when pressed slightly too early. Controller vibration, soft starts and stops, feet that stand properly on steps.
   - g) **Movement in the world.** Hanging cables, slowly turning parts. Steam, drops and dust come with the particles, echo and muffled sound with the sound item.
   - h) **Color grading.** One filmic look for the whole game, subtle bloom.
   - i) **No stutter.** Prepare shaders before play (PSO precaching), and check it in a packaged build.
   - Measure every step in stereo and compare pictures before and after.
10. **Sound.** Nothing exists yet. All sounds are generated by ourselves, like the textures.
   - Every sound has a source in the world that makes sense, see "Sound" in `DESIGN.md`.
   - First piece, the start door: the corridor is quiet, only the lamp hums and steps echo. Behind the closed door the wind is at most a faint, dull hiss at the gap. As the door opens, the wind comes in with it, from the direction of the door. Drive volume and dullness with `GetProgress()` of the door (`AStratumMover`), so it also works half open and when closing.
   - Surroundings: wind only where there is open space, stronger near edges and higher up. Hum at lamps, distant metal and deep rumble in the shaft.
   - How: a script like `build_textures.py` that writes the sounds, or MetaSounds for those that change all the time, such as wind. Try both on the wind first.
   - Player: steps per surface (concrete, metal, bridge), jump, landing (heavier the deeper the drop), ladder, clothing. Wind rush while falling, fading out with the picture.
   - Mechanisms: door, lift, buttons, lever, interaction feedback.
   - Positioned in the room, so it also works in VR. Check in the headset that the wind really comes from the door. Volume settings go into the settings menu.
11. **Particles.** Same rule as for sound: each effect has a source and says something about the place.
   - Shows wind: dust and flakes drift where wind blows, and stand still in closed rooms.
   - Shows depth: water drops or sparks fall from above and disappear far below. Helps to judge how deep it goes.
   - Shows light and life: dust in the light of a lamp, steam from vents, sparks at a broken cable, something special when a light sphere wakes up.
   - Try dust in lamp light and falling drops first. Few and small, because see-through effects are expensive in VR, and measure each one. Not close to the eyes.
12. **Levers and buttons that matter.** Each one changes something the player can see or hear in the world, and not always a lift.
   - Ideas: turn a bridge into place, open a huge gate, lower a ladder, drain or vent a shaft, stop a fan that blocks a passage, move a platform for a jumping part, wake up the lights of a whole wall.
   - For the demo: power for the lift, and one more action that changes the way itself.
   - Power can be seen: lights come on along the shaft wall, row by row into the distance, each with a dull thud that arrives later the further away it is.
   - One control can have several effects, so `AStratumControl` needs more than one target.
   - `AStratumMover` already has `bPowered`. Missing: the lever, wiring, and a visible and audible sign that power is off or on.
   - The lever must work with mouse and keyboard, gamepad and VR hands.
13. **Settings menu.** Comfort options (`UStratumUserSettings`), volume and VR body in the game, usable on flat and in VR.
14. **More wall shapes.** The relief of blocks and pipes comes from only three panels (`wall_panel` in `build_kit.py`), so it repeats.

## Splitting the demo between agents

Only when the user asks for it. About three agents, not one per item: the editor and GPU benchmarks can run only one at a time, maps and assets cannot be merged, and headset tests need the user.

| Phase | Who | What |
|---|---|---|
| 0. Movement test | Main session | Player body and ladder, then a headset test of climbing. The rest builds on it |
| 1. Plan | Main session with the user | Fixed jump and drop limits, sketch of the route |
| 2. Build | Agent A, movement | Jump, moving platforms, sliding. One agent, because all of it changes the same player code |
| | Agent B, world | Playtest tracking, controls with several effects, light spheres, saving, shortcut door, settings menu |
| | Agent C, content | Scripts for sounds, particles, bevels, decals, new kit pieces and wall shapes |
| 3. Assemble | Main session | Build the level, parkour parts and big reveal, then tune, measure and test |

- Agents write only code and scripts, each in its own worktree. They do not open the editor, and they do not commit.
- The main session merges, compiles, generates the assets and does all editor work, benchmarks and playtests.
- Before phase 2, agree on the shared interfaces in code (what a sphere saves, how a control triggers an effect, how an event is tracked), so the parts fit together.

## The full game

Things that decide whether 1 to 5 hours are possible. Keep them in mind while building the demo, but do not build them yet.

- **Several regions.** Each with its own mood, shapes, light and sound, connected by shortcuts and lifts, so the world folds back onto itself.
- **Building levels faster.** One script per level does not scale to hours. The kit has to work for placing pieces by hand in the editor, with scripts for walls and repeated parts.
- **Loading while playing.** World Partition streaming within the VR frame time. Closed lift rides and tight corridors can hide it.
- **New things over time.** New kinds of mechanisms, movement (grappling hook) and places, so hour three does not feel like hour one.

## Along the way

- **Traces of people.** A chair facing the edge, a worn handrail, a rope somebody left. Never explained, few, and placed where the player pauses anyway. They tell the story of the world and give a human measure for its size.

## Small fixes

- **Stable actor file names.** `build_shaft.py` deletes and recreates all actors, so every rebuild renames hundreds of files in `__ExternalActors__`. Update existing actors instead, so commits stay small.

## Later

- **Giant moving platform.** It slowly crosses the shaft every few minutes, whether the player is there or not. First only something to watch, later the player finds out they can ride it. Lift comfort rules apply: constant speed, fixed frame around the player.
- **Grappling hook** (maybe). Something the player finds and unlocks, which opens new routes and shortcuts. Being pulled is hard on VR comfort, so try a prototype in the headset before designing around it.
- **Performance reserve.** The slowest 1% of frames stay under 11.1 ms only while the PC is quiet. Next idea: HLOD for distant walls (benchmark views 04 and 08).

## Decided against

- **Dropping a light to judge depth.** It would lead towards an inventory, which the game does not have. Depth is taught by the layout and by sound instead.
- **Features often listed for "AAA" graphics that do not fit this game:**
  - Lumen, Nanite, virtual shadow maps, MegaLights, ray tracing: too slow for VR. Option B in `DESIGN.md` took 21 ms at full quality, the limit is 11.1.
  - TAA, TSR, DLSS, frame generation: they tend to blur or ghost in VR. MSAA stays.
  - Motion blur, depth of field, camera shake, film grain, lens distortion, chromatic aberration: uncomfortable or distracting in VR.
  - Ocean, foliage, weather, time of day, hair, faces, vehicles: not part of this world.

## Needs a decision from the user

- Remove the untouched template content: `Content/FirstPerson`, `LevelPrototyping`, `Input` (keep `Characters` while the player body uses the mannequin), and the classes `StratumCharacter`, `StratumPlayerController`, `StratumCameraManager`. Check for references first.

## Working on the project

Rebuild the scene with the editor closed (Git Bash, project root). Run `build_textures.py` the same way first, but only when textures changed:

```bash
"/e/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$PWD/Stratum.uproject" -ExecutePythonScript="$PWD/Tools/Editor/rebuild_scene.py" -unattended -nosplash -nosound -log=Rebuild.log
```

Playtest: start the editor with `-ModelContextProtocolStartServer`, for VR also with `-StratumPawn=VR`. Then run this through `unreal-mcp`, toolset `editor_toolset.toolsets.python_scripting.PythonScriptingTools`, tool `execute_python`, with `'flat'` or `'vr'`:

```python
import runpy
root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Tools/Editor/'
res = await runpy.run_path(root + 'playtest.py')['run'](call_tool, 'vr')
res
```

Every round so far: change, compile, rebuild, benchmark in stereo, both playtests, then headset test steps for the user, then a commit suggestion.
