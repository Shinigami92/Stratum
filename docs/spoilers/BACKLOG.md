# Stratum: backlog

What comes next, in the suggested order. Design and decisions are in `DESIGN.md`, rules in `CLAUDE.md`. Remove items when they are done.

**State (2026-12-24, 08:00):** The game is one continuous map now, `L_World`: the demo, a lift 450 m down, a hall of moving counterweights, the maglev, a station in the mist with a giant platform, and the control center in front of the planet (12,100 km across). Route and build: `WORLD_ROUTE.md`, measurements: `WORLD_PROGRESS.md`. The whole way was played twice in the headset on 2026-12-24. What the first round found was worked in, and the second one (17 minutes) felt much better. `L_Demo` alone is unchanged in its route and looks much closer to "The world" in `DESIGN.md`. Before that: a first version of the 10-minute demo in its own map `L_Demo`, playable from start to end on flat and in VR. It has jump, ladder, light spheres with saving, lever and lift, a jumping part, a point of no return, the big reveal, the shortcut, generated sound, particles, reflections, playtest tracking, a player body and a settings menu. Played once from start to end on flat and once in the headset, both on 2026-12-23. The VR round felt good: jumping, sprinting, ladder, lamp, calm walls, and above all the light spheres. How it was built and tested: `DEMO_PROGRESS.md`. The route: `DEMO_ROUTE.md`. `L_Shaft` is unchanged and stays the map for comparisons.

## Milestones

1. **Test level (done).** `L_Shaft` shows that movement, look and performance work. It stays as the map for playtests and benchmarks.
2. **10-minute demo (now).** `L_Demo`, also the first part of `L_World`. "The 10-minute demo" below serves it.
3. **Full game (goal).** 1 hour or more, maybe up to 5 hours for a playthrough. Not planned in detail before the demo is fun. See "The full game" below.

## Next: after the second VR round

Second round on 2026-12-24, 17 minutes. Good now: the long lift with its light on the plate and the slow openings, levers and lamp without any adjustment, the train. The lever in front of the planet gave goosebumps: that is the feeling the game wants to create now and then. Details in `WORLD_PROGRESS.md`, "After the second VR round". Ideas of the user from this round:

1. **The far train leaves for good.** After `Lever_Beacons` the player watches `Freight` go and expects it to vanish in the mist, but it turns around and comes back. It should get faster and faster until the mist has swallowed it, and not return. It also needs a sound one notices: today's loop (`Maglev_Loop` at 0.5, 170 m away) apparently went unnoticed.
   - Today it is a `StratumMover` in a cycle. It needs a run in one direction that speeds up, and has to stay gone after loading a save.
2. **Blinds in front of the planet.** The window of the control center is closed by metal blinds at first. The player has to activate something in the room, then they open and reveal the view.
   - The middle of the window is the open way onto the balcony, so the blinds have to close that too. `Lever_Towers` stays out there as the second step.
   - The route test, the save test at the center and the bench views 301 to 305 need the new step.
3. **Music, for the first time.** Try a short generated piece that fits the scene when `Lever_Towers` wakes the planet. The lights spread from 7.5 to 29.5 s after the lever, the platform rises past at about 25 s, the end card comes at 36 s.
   - "No background track over everything" in `DESIGN.md` stays. Music is for rare moments like this one.

Not answered by the second round:

- **Getting lost:** the player went to the dark train first again, tried its lever three times and then went to the weights, which is what it is meant to teach. But this player knew the way. Let somebody play who has never seen it.
- **Comfort for others:** the lift, the start and braking of the train, and the giant platform (6 m/s in the open, without walls) brought no complaints. Other people may be more sensitive.

Then: more to do in the new places (only the weights ask something of the player so far), a longer way at the upper station, streaming when the map grows.

## The 10-minute demo

1. **Play it.** First rounds on flat and in VR are done, results in `DEMO_PROGRESS.md`. Every playthrough is recorded: `python Tools/summarize_playtest.py` compares the time per zone with the plan. Questions: where do players get lost, where is it boring, which jump is too hard, which view makes them stop?
   - **Steam Frame buttons.** Done: teleport and snap turning are only in the menu, the lamp is on Touch B, which is B, X and Y on the Steam Frame. Check it in the headset. Left: the menu on Menu ("Start") and separate X and Y need the controllers' own profile. SteamVR offers `XR_VALVE_frame_controller_interaction`, and the engine lets own code add one (`IOpenXRExtensionPlugin::GetInteractionProfiles`).
   - **Too short.** Until the shortcut door it took 6:36 on flat and 7:23 in VR, instead of about 10 minutes. The jumping part took 0:31 and 0:19 (plan 1:00), nobody fell there by mistake in VR. Decide whether it needs more to do.
2. **Listen to it.** The sounds come from formulas (`Tools/make_sounds.py`). Loudness at the important places was measured in the running game, but how they sound was never judged by ear. Tune volume and character, first the wind at the start door.
3. **VR body.** Off by default (settings menu). It was on for the whole VR round without complaints, but nobody looked at it closely. Check hand rotation, elbows and the distance between chest and eyes in the headset. In the pictures, looking down steeper than about 80 degrees shows the inside of the chest.
   - The mannequin from the UE template is a stand-in. Replace it with an own design.
   - Flat: hands that reach for buttons and levers are missing.
4. **Parkour, second round.** Moving platforms are in the hall of counterweights now, play them first. Open: lifts to jump from, and sliding down steep surfaces. Sliding is new movement, starts only when the player chooses to, and needs a comfort check in the headset.
   - The 2 m slabs can only serve as a ruler if a joint lines up with the edge. Today the material shifts them randomly (`SURFACE` in `kit_lib.py`), so walls below ledges need a fixed offset.
5. **Look and feel.** What makes the game look and feel like a big production, most effect first. Reflections, bevels and the first particles are done.
   - Chosen from a long feature list on Reddit: <https://www.reddit.com/r/aigamedev/comments/1ym641u/ask_ai_to_consider_all_these_features_to_make/>. What does not fit is under "Decided against".
   - a) **Indirect light.** Light does not bounce, so shadows look dead. Compare baked light (needs `r.AllowStaticLighting` and lightmap UVs, the kit has none) with weak fill lights without shadows, placed by hand.
   - b) **Composition.** Silhouettes, leading lines, light against dark, one color mood per region, things that show scale. A bit more black shapes against pale haze, for example behind the route in two or three places. The dark blue stays the base.
   - c) **Details up close.** Worn edges, decals for stains, cracks and faded markings, damp spots with small puddles.
   - d) **Movement in the world.** Slightly swinging cables, slowly turning parts. Something special when a light sphere wakes up.
   - e) **Color grading.** One filmic look for the whole game, subtle bloom.
   - f) **No stutter.** Prepare shaders before play (PSO precaching), and check it in a packaged build.
   - g) **Shimmer on distant walls.** Much calmer since the first playtest, see "Noise on distant walls" in `DESIGN.md`. Check it in the headset, where the setting for edges is lower. Two small spots of z-fighting are left in dark places: a block on the east wall seen from the gondola, a pipe end low on the north wall.
   - Measure every step in stereo and compare pictures before and after.
6. **Closer to the reference.** First round done in the night of 2026-12-24, a to f of the old list. Results, measurements and what the judges found: `WORLD_PROGRESS.md`. Next:
   - Walk it on flat and in the headset. Does it feel endless? Do the pointless doors and stairs ever look like the way on?
   - The far space has few cables compared to the shaft.
   - The four layer shapes repeat if one looks for it. More shapes are cheap (`build_kit_growth.py`).
   - Watch out for: keep new shapes away from the route and the views (`keep_out.py` checks it), use an own random generator for every new part, and compare benchmarks only with a run of the old version from the same hour (see "Drift of the PC" in `WORLD_PROGRESS.md`).
7. **Packaged build.** `Tools/package.sh` works (first run 21 minutes, 1.2 GB). The automatic player walks `L_World` in it (`Tools/run_packaged.sh`). Open points:
   - It starts with `L_Shaft`, because that is still `GameDefaultMap`. `L_World` has to be named at the start.
   - At start the engine logs 6 errors `Failed to create pipeline state` while it prepares its own shaders. Nothing is missing in the pictures. Look at it together with 5 f.
   - The engine's `ModelContextProtocol` plugin is loaded in the packaged game as well. It opens no server, but it doesn't belong there. Limit it to the editor in `Stratum.uproject`.

## Splitting the demo between agents

Only when the user asks for it. About three agents, not one per item: the editor and GPU benchmarks can run only one at a time, maps and assets cannot be merged, and headset tests need the user.

- What worked for the demo: movement (`Player/`), world (`Mechanisms/`, `Core/`, `UI/`) and content (`Tools/Editor`, `World/`) as separate areas with fixed files, all in one folder, interfaces agreed on first.
- Agents write only code and scripts. They do not compile, open the editor or commit.
- The main session merges, compiles, generates the assets and does all editor work, benchmarks and playtests.
- Before they start, agree on the shared interfaces in code (what a sphere saves, how a control triggers an effect, how an event is tracked), so the parts fit together.

## The full game

Things that decide whether 1 to 5 hours are possible. Keep them in mind while building the demo, but do not build them yet.

- **Several regions.** Each with its own mood, shapes, light and sound, connected by shortcuts and lifts, so the world folds back onto itself. Idea: a region is a stratum, and the way to the next one leads through the massive layer between them.
- **Building levels faster.** One script per level does not scale to hours. The kit has to work for placing pieces by hand in the editor, with scripts for walls and repeated parts.
- **Loading while playing.** No loading screens. World Partition unloads old places that cannot be seen anymore, within the VR frame time. Closed lift rides and tight corridors can hide it. Old places seen again from afar are shown as a simple version (HLOD). In `L_Demo` everything is always loaded (`is_spatially_loaded` is off in `build_demo.py`). `L_Streaming` is the first test: a hall and a room with a dark corridor between them. It works, results in `WORLD_PROGRESS.md`. Next: measure it in a packaged build, garbage collection takes about 30 ms in the editor build. Loading a save inside a place that is not loaded yet is not solved.
- **The giant room.** Definitely wanted: walls that fade out into the mist, a mostly harvested planet in the middle, see "The world" in `DESIGN.md`. Seen from several places, for example a control center.
   - Its center is 9,100 km away, at real size. That costs nothing: 5.5 to 6.1 ms in stereo.
   - For the same reason the planet looks identical from all places within walking distance. If it should show another side, the way between two places has to be a very long ride, or the planet turns slowly.
   - Machines that still take it apart would fit "Still growing".
   - The first view is from a control center, in `L_World` and `L_GiantRoom`. Try it in the headset: does it feel huge, or like a picture on a wall?
- **Maglev train** (idea of the user, 2026-12-23). For distances no lift or walk can cover, for example between two views of the giant room. The first ride works in `L_Maglev`, how it is built is in `WORLD_PROGRESS.md`. In `L_World` it connects two real places, 9.1 km apart, with its own sounds. Next: ride it in the headset (start, braking, the lights of the tunnel, the moment the hall opens), then connect it with streaming (`AStratumMaglev` can already wait in the tunnel until its destination is loaded).
   - Getting it to run is a task like the lift: power for the track, a lever in the cabin. The track can be seen long before, as a line that leads into the haze.
   - Dark tunnels between the stations hide unloading and loading. Nobody can tell in there how far the train goes, so a ride of minutes can stand for thousands of kilometers. Then the tunnel ends and the windows show a new place.
   - The train can stand still while tunnel and track move past it. That avoids trouble with standing and walking inside at high speed.
   - Comfort in VR as in the lift: the cabin is the fixed frame, constant speed, very soft start and stop, no sharp curves. Try it in the headset before planning around it.
- **New things over time.** New kinds of mechanisms, movement (grappling hook) and places, so hour three does not feel like hour one.

## Along the way

- **Traces of people.** A chair facing the edge, a worn handrail, a rope somebody left. Never explained, few, and placed where the player pauses anyway. They tell the story of the world and give a human measure for its size. The first ones are in the demo.

## Small fixes

- **Stable actor file names.** `build_shaft.py` deletes and recreates all actors, so every rebuild renames hundreds of files in `__ExternalActors__`. Update existing actors instead, so commits stay small.

## Later

- **Giant moving platform.** The first one crosses the mist at the upper station (`build_ferry.py`), nobody has to ride it. Another one in the shaft, first only to watch, is still open.
- **Grappling hook** (maybe). Something the player finds and unlocks, which opens new routes and shortcuts. Being pulled is hard on VR comfort, so try a prototype in the headset before designing around it.
- **Performance reserve.** In the headset the GPU needs 10.2 ms per frame on average (SteamVR's own count), 11.1 is the limit. The benchmark shows 5 to 9 ms, because it leaves out the video stream and SteamVR. The slowest 1% of frames stay under 11.1 ms only while the PC is quiet. Next idea: HLOD for distant walls (benchmark views 04 and 08).

## Decided against

- **Dropping a light to judge depth.** It would lead towards an inventory, which the game does not have. Depth is taught by the layout and by sound instead.
- **Features often listed for "AAA" graphics that do not fit this game:**
  - Lumen, Nanite, virtual shadow maps, MegaLights, ray tracing: too slow for VR. Option B in `DESIGN.md` took 21 ms at full quality, the limit is 11.1.
  - TAA, TSR, DLSS, frame generation: they tend to blur or ghost in VR. MSAA stays.
  - Motion blur, depth of field, camera shake, film grain, lens distortion, chromatic aberration: uncomfortable or distracting in VR.
  - Ocean, foliage, weather, time of day, hair, faces, vehicles: not part of this world.

## Needs a decision from the user

- Make `L_World` the default map. The game still starts in `L_Shaft` (`GameDefaultMap` in `Config/DefaultEngine.ini`).
- Limit the `ModelContextProtocol` plugin to the editor in `Stratum.uproject`. Today it is part of the packaged game.
- Remove the untouched template content: `Content/FirstPerson`, `LevelPrototyping`, `Input` (keep `Characters` while the player body uses the mannequin), and the classes `StratumCharacter`, `StratumPlayerController`, `StratumCameraManager`. Check for references first.

## Working on the project

Editor closed, Git Bash, project root:

| Command | What it does |
|---|---|
| `Tools/build.sh` | Compiles the editor target. `Tools/build.sh Stratum` for the game target |
| `Tools/run_scripts.sh build_demo` | Rebuilds `L_Demo` from `Tools/Editor/build_demo.py` and `demo_details.py`. Existing actors are updated, not recreated |
| `Tools/run_scripts.sh build_kit+build_kit_demo+build_demo` | The same after changes to meshes. `build_sounds`, `build_effects` and `build_textures` work the same way |
| `Tools/run_scripts.sh rebuild_scene` | Rebuilds `L_Shaft` |
| `Tools/world.sh all` | Rebuilds `L_World`, everything about it is in `WORLD_ROUTE.md` |
| `-StratumStart=Sphere_Deep` as an argument of the game | A test start at a light sphere, with the lamp. Never saves. In `L_World`: `Sphere_1` to `Sphere_4` in the shaft, `Sphere_Deep`, `Sphere_Station`, `Sphere_Center` |
| `Tools/run_route.sh Full` | An automatic player walks the whole demo with both pawns, in about 90 seconds. Reports and pictures in `Saved/RouteTests` |
| `Tools/run_route.sh Check Tools/demo_checks.txt` | What must not be possible, falls, respawn, VR teleport |
| `Tools/package.sh` | Packages the game into `Saved/StagedBuilds/Windows` |
| `Tools/run_save_check.sh` | Saving and loading |
| `Tools/run_sound_check.sh` | Records what can be heard at important places and measures it. Plays quietly through the speakers |
| `PARTS=0 Tools/run_route.sh Body Tools/body_checks.txt -StratumBodyInVR` | Pictures of the player's own body |
| `MAP=L_Shaft PARTS=0 PAWNS=Flat Tools/run_route.sh Shaft Tools/shaft_checks.txt` | Checks that the test level still works |
| `Tools/check_views.sh <label> <recording> ""` | Replays a recording from `Saved/Playtests` and looks for z-fighting and noise at 3840x2160. `EVERY=2` seconds, `JOBS=2` at the same time. Results in `Saved/ViewChecks` |
| `Tools/full_round.sh <label> build_demo` | Everything after a change of `L_Demo`: build, route, checks, menu, pictures, noise, stereo benchmark with comparison. About 7 minutes, the benchmark needs a quiet PC |
| `Tools/run_scripts.sh build_kit_giant+build_giant_room` | Rebuilds `L_GiantRoom`. Test: `MAP=L_GiantRoom PARTS=0 Tools/run_route.sh Giant Tools/giant_room_views.txt` |
| `Tools/run_scripts.sh build_streaming` | Rebuilds `L_Streaming`. Test: `MAP=L_Streaming PARTS=0 Tools/run_route.sh Streaming Tools/streaming_route.txt -StratumRouteShots=0`, then `python Tools/streaming_check.py <log>` |
| `Tools/run_scripts.sh build_kit_maglev+build_maglev` | Rebuilds `L_Maglev`. Test: `LIMIT=600 MAP=L_Maglev PARTS=0 Tools/run_route.sh Maglev Tools/maglev_route.txt` |
| `Tools/run_scripts.sh check_edges` | Lists edges of the route without a railing |
| `Tools/run_scripts.sh check_leaks` | Looks for holes in the closed rooms of `L_World` |

Playtest of `L_Shaft` in the editor: start it with `-ModelContextProtocolStartServer`, for VR also with `-StratumPawn=VR`. Then run this through `unreal-mcp`, toolset `editor_toolset.toolsets.python_scripting.PythonScriptingTools`, tool `execute_python`, with `'flat'` or `'vr'`:

```python
import runpy
root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Tools/Editor/'
res = await runpy.run_path(root + 'playtest.py')['run'](call_tool, 'vr')
res
```

Every round so far: change, compile, rebuild, benchmark in stereo, route tests with both pawns, look at the pictures, then headset test steps for the user, then a commit suggestion.
