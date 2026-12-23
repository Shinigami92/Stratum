# Stratum: backlog

What comes next, in the suggested order. Design and decisions are in `DESIGN.md`, rules in `CLAUDE.md`. Remove items when they are done.

**State (2026-12-23, evening):** a first version of the 10-minute demo in its own map `L_Demo`, playable from start to end on flat and in VR. It has jump, ladder, light spheres with saving, lever and lift, a jumping part, a point of no return, the big reveal, the shortcut, generated sound, particles, reflections, playtest tracking, a player body and a settings menu. Played once from start to end on flat and once in the headset, both on 2026-12-23. The VR round felt good: jumping, sprinting, ladder, lamp, calm walls, and above all the light spheres. How it was built and tested: `DEMO_PROGRESS.md`. The route: `DEMO_ROUTE.md`. `L_Shaft` is unchanged and stays the map for comparisons.

## Milestones

1. **Test level (done).** `L_Shaft` shows that movement, look and performance work. It stays as the map for playtests and benchmarks.
2. **10-minute demo (now).** `L_Demo`. Everything under "Next" serves it.
3. **Full game (goal).** 1 hour or more, maybe up to 5 hours for a playthrough. Not planned in detail before the demo is fun. See "The full game" below.

## Next: the 10-minute demo

1. **Play it.** First rounds on flat and in VR are done, results in `DEMO_PROGRESS.md`. Every playthrough is recorded: `python Tools/summarize_playtest.py` compares the time per zone with the plan. Questions: where do players get lost, where is it boring, which jump is too hard, which view makes them stop?
   - **Steam Frame buttons.** All four letter buttons (A, B, X, Y) are on the right controller, the left one has the D-pad. UE 5.9 does not know these controllers, so the game asks for Touch controllers and SteamVR translates (`drivers/frame_controller/resources/input/frame_controller_remapping.json`): Touch X becomes D-pad down, Y the other three D-pad directions, B all of B, X and Y, and the menu button becomes View ("Select"). In the VR round this cost about 40 seconds: searching for the lamp button switched turning and teleport 16 times.
     - Take the switches for teleport and snap turning off the controllers. They stay in the menu.
     - Then the lamp can move to Touch B, which is B, X and Y on the Steam Frame. This needs only `create_input.py`.
     - The menu on Menu ("Start") and separate X and Y are out of reach through Touch. They need the controllers' own profile. SteamVR offers `XR_VALVE_frame_controller_interaction`, and the engine lets own code add one (`IOpenXRExtensionPlugin::GetInteractionProfiles`).
     - Update the "Controls" page of the menu (`StratumMenuModel.cpp`) and the headset steps.
   - **Too many railings.** Open edges are welcome, see "Teaching the limits" in `DESIGN.md`. After the flat round, railings were added beside the first bridge, at the corners of the ring and the lobby, at the gallery, beside the stairs and next to the practice gap (commit `2a2f471`). Go through them and take out those that only take the thrill away. `demo_checks.txt` tests four of them.
   - **Too short.** Until the shortcut door it took 6:36 on flat and 7:23 in VR, instead of about 10 minutes. The jumping part took 0:31 and 0:19 (plan 1:00), nobody fell there by mistake in VR. Decide whether it needs more to do.
   - **End card.** In VR it was closed after 1.2 seconds. If that was a button pressed by chance, ignore input for the first 2 seconds.
   - **Lift pit.** When the lift is away, nothing closes the shaft at the bottom. Fine as an open edge, but falling in should lead back to a sensible place.
2. **Listen to it.** The sounds come from formulas (`Tools/make_sounds.py`). Loudness at the important places was measured in the running game, but how they sound was never judged by ear. Tune volume and character, first the wind at the start door.
3. **VR body.** Off by default (settings menu). It was on for the whole VR round without complaints, but nobody looked at it closely. Check hand rotation, elbows and the distance between chest and eyes in the headset. In the pictures, looking down steeper than about 80 degrees shows the inside of the chest.
   - The mannequin from the UE template is a stand-in. Replace it with an own design.
   - Flat: hands that reach for buttons and levers are missing.
4. **Parkour, second round.** Moving platforms, lifts to jump from, and sliding down steep surfaces. Sliding is new movement, starts only when the player chooses to, and needs a comfort check in the headset.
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
6. **Closer to the reference.** Wanted by the user on 2026-12-23, rules in "The world" in `DESIGN.md`. Today the shaft looks too planned: flat walls in an even grid, everything on the route has a purpose, a few straight pipes.
   - In the shaft:
     - a) **Built without a plan.** Doors to nowhere, stairs without a goal. Around the route, out of reach.
     - b) **Layers grown over older ones.** Ragged edges, hanging masses, older structure visible through gaps. The relief of all walls comes from only three panels (`wall_panel` in `build_kit.py`), so it repeats. New shapes solve both.
     - c) **Cables and thick hoses.** Along the walls, sagging across the shaft, hanging in bundles. Idea for the measure for size: one thick hose passes right beside the route and can then be followed with the eye up to the top of the shaft.
   - After the shaft, in the big space and in later regions:
     - d) **Still growing.** Moving parts in the far. `AStratumDrifter` can already turn things or move them back and forth, today only the ring around the big tower uses it. Idea: distant machines that place blocks, so a tower is taller on the way back.
     - e) **Strata.** Massive layers above and below the big space. Idea: a hole in the upper one shows how thick it is and lets light fall in from the stratum above.
     - f) **Size without an end.** Today the big space looks 3 to 5 km wide and reads as one large room. Never show an end, only layers that fade into haze. Put something behind the farthest thing, for example a second space seen through a gap in a layer. Let lifts pass many levels.
   - Watch out for:
     - Keep new shapes away from the route, the lift and the gondola. A pointless door or stair must not look like the way on.
     - In the headset only about 1 ms per frame is left, see "Performance reserve". Measure in stereo before and after.
     - Small relief far away brings back the noise of the first playtest. Prefer large parts, check with `Tools/check_views.sh`.
     - `build_demo.py` draws all random numbers from one generator (`rng`). New parts need their own, or every existing wall changes.
7. **Packaged build.** `Tools/package.sh` works (first run 21 minutes, 1.2 GB). Pictures and the menu were checked in the packaged game, a whole playthrough was not. Open points:
   - It starts with `L_Shaft`, because that is still `GameDefaultMap`. `L_Demo` has to be named at the start.
   - At start the engine logs 6 errors `Failed to create pipeline state` while it prepares its own shaders. Nothing is missing in the pictures. Look at it together with 5 f.
   - Actor labels exist only in the editor. So the automatic player can't find lifts and controls here, and playtest files show internal names. Store the label as a tag.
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
- **Loading while playing.** No loading screens. World Partition unloads old places that cannot be seen anymore, within the VR frame time. Closed lift rides and tight corridors can hide it. Old places seen again from afar are shown as a simple version (HLOD). In `L_Demo` everything is always loaded (`is_spatially_loaded` is off in `build_demo.py`), so none of this has been tried yet.
- **The giant room.** Definitely wanted: walls that fade out into the mist, a mostly harvested planet in the middle, see "The world" in `DESIGN.md`. Seen from several places, for example a control center.
   - It does not need its real size. At thousands of kilometers, neither walking nor the two eyes in VR show any difference, so a smaller model closer to the camera looks the same. That also keeps it cheap.
   - For the same reason the planet looks identical from all places within walking distance. If it should show another side, the way between two places has to be a very long ride, or the planet turns slowly.
   - Machines that still take it apart would fit "Still growing".
   - Try it early as one view in a test map, in the headset: does it feel huge, or like a picture on a wall?
- **Maglev train** (idea of the user, 2026-12-23). For distances no lift or walk can cover, for example between two views of the giant room.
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

- **Giant moving platform.** It slowly crosses the shaft every few minutes, whether the player is there or not. First only something to watch, later the player finds out they can ride it. Lift comfort rules apply: constant speed, fixed frame around the player.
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

- Remove the untouched template content: `Content/FirstPerson`, `LevelPrototyping`, `Input` (keep `Characters` while the player body uses the mannequin), and the classes `StratumCharacter`, `StratumPlayerController`, `StratumCameraManager`. Check for references first.

## Working on the project

Editor closed, Git Bash, project root:

| Command | What it does |
|---|---|
| `Tools/build.sh` | Compiles the editor target. `Tools/build.sh Stratum` for the game target |
| `Tools/run_scripts.sh build_demo` | Rebuilds `L_Demo` from `Tools/Editor/build_demo.py` and `demo_details.py`. Existing actors are updated, not recreated |
| `Tools/run_scripts.sh build_kit+build_kit_demo+build_demo` | The same after changes to meshes. `build_sounds`, `build_effects` and `build_textures` work the same way |
| `Tools/run_scripts.sh rebuild_scene` | Rebuilds `L_Shaft` |
| `Tools/run_route.sh Full` | An automatic player walks the whole demo with both pawns, in about 90 seconds. Reports and pictures in `Saved/RouteTests` |
| `Tools/run_route.sh Check Tools/demo_checks.txt` | What must not be possible, falls, respawn, VR teleport |
| `Tools/package.sh` | Packages the game into `Saved/StagedBuilds/Windows` |
| `Tools/run_save_check.sh` | Saving and loading |
| `Tools/run_sound_check.sh` | Records what can be heard at important places and measures it. Plays quietly through the speakers |
| `PARTS=0 Tools/run_route.sh Body Tools/body_checks.txt -StratumBodyInVR` | Pictures of the player's own body |
| `MAP=L_Shaft PARTS=0 PAWNS=Flat Tools/run_route.sh Shaft Tools/shaft_checks.txt` | Checks that the test level still works |
| `Tools/check_views.sh <label> <recording> ""` | Replays a recording from `Saved/Playtests` and looks for z-fighting and noise at 3840x2160. `EVERY=2` seconds, `JOBS=2` at the same time. Results in `Saved/ViewChecks` |
| `Tools/run_scripts.sh check_edges` | Lists edges of the route without a railing |

Playtest of `L_Shaft` in the editor: start it with `-ModelContextProtocolStartServer`, for VR also with `-StratumPawn=VR`. Then run this through `unreal-mcp`, toolset `editor_toolset.toolsets.python_scripting.PythonScriptingTools`, tool `execute_python`, with `'flat'` or `'vr'`:

```python
import runpy
root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Tools/Editor/'
res = await runpy.run_path(root + 'playtest.py')['run'](call_tool, 'vr')
res
```

Every round so far: change, compile, rebuild, benchmark in stereo, route tests with both pawns, look at the pictures, then headset test steps for the user, then a commit suggestion.
