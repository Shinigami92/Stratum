# Stratum: backlog

> [!CAUTION]
> **Spoilers.** This file gives away places, solutions and the big moments of the game. Play it first.

What comes next, in the suggested order. Design and decisions are in `../DESIGN.md`, rules in `CLAUDE.md`. Remove items when they are done.

**State (2026-12-25):** `L_Strata` is the world now: one continuous map of 22 places in six strata, from the first door through machines, cisterns, a layer that is still growing and the mist to the planet, and back to the first door. About two hours, estimated from the meters and rides of the automatic player. Route and build: `WORLD_ROUTE.md`, reasons: `WORLD_PLAN.md`, ways back and far views: `WORLD_LOOPS.md`, measurements and decisions: `WORLD_PROGRESS.md`. `L_World`, `L_Demo` and the test maps stay for comparison.

## Milestones

1. **Test level, 10-minute demo, first world (done).** `L_Shaft`, `L_Demo`, `L_World`.
2. **2 hours (built, not yet played by a person).** See "Next".
3. **Full game (goal).** Maybe up to 5 hours for a playthrough. See "The full game" below.

## Next: play it

The first round in the headset: `../HEADSET_CHECK.md`, single spots: `HEADSET_SPOTS.md`.

**Played once in VR on 2026-12-25, to the end:** 137 minutes in three sessions (123 without repeated parts), 15.4 km, 5 falls, 45 of 46 spheres. Fun 5 of 5, length right. The list below comes from the survey after it and from the recording.

### From the first playthrough

**1. Broken**

- [x] All six chains to pull hang at 45 degrees: `AStratumLever` turns the handle like that of a lever also with `bPullDown`.
- [x] A drop of more than 2.5 m sends the player back even after landing on solid ground (`Landed`, `Tick` in `StratumCharacterBase.cpp`). Wanted after letting go of a ladder: drop to the ground and try again. The same rule sent the player back from the stairs in `rim`.
- [x] The broken tongue in the hall of `drain` (`Hall/Tongue`) can be seen but not stood on.
- [x] `Button_Cradle_*` turns the cradle around with every press, so with quick presses it never leaves. Better: it calls the cradle and ignores presses while it moves.
- [x] The last train drives towards the planet, although the shaft lies the other way. Its ride shows 1.1 km for 10.8 km, that of the first train 2.6 km for 9.9 km. Trains may take turns, they need not go straight.
- [x] Locked lift buttons in `rim` look broken instead of "not yet".
- [x] `wheel`: the hoist of L6 was taken for the way on, the only place where the player was lost.
- [x] Things in the distance move along with the train (`line`). The table at the start of the train puzzle pops in. Z-fighting in several places.
- [x] Single stutters of 30 to 75 ms where parts load (`board`, `drain`, `fans`, `seam`, `dawn`, `ring`), 126 ms once in `builders`. They come from playing with `UnrealEditor -game`, which loads uncooked files. The packaged game has none of them (`Tools/run_hitches.sh`), so play that one.

**2. One world, seen from everywhere**

- [x] Everything far away has one true place. Large landmarks stand where they are in the map and can be recognized from every open place, so the player can tell from two or three of them where they are.
- [x] Far more views back onto parts of places the player has been to, or will reach. Cheap stand-ins of the real places (as `Past_*` in `rise` and `Ahead_*` in `chain` do already), made from the real parts, instead of loading them. Done for strata 3 to 6, list in `WORLD_LOOPS.md` (Landmarks). Strata 1 and 2 already look into one real space (`deep`).
- [x] A check that compares every stand-in with the position of its original, and every backdrop with the map: `Tools/run_scripts.sh check_country`.

**3. Hands and controls**

- [x] Levers, cranks and chains are held: the hand closes around the handle and stays on it. Hands are drawn to ladder rungs while the trigger is pressed.
- [x] Walking direction: by the head (as now), by the hand, or kept while the stick is held. An option in the menu.
- [x] Dead zone of the stick as an option, and small sideways movement ignored while walking forward.
- [x] Crane in `builders`: a panel with arrow buttons instead of a lever and two chains.
- [ ] All of it tried in the headset: first table in `HEADSET_SPOTS.md`. Tests of the automatic player: `Tools/hold_checks.txt`.

**4. Sound**

- [ ] More and better feedback when a lever is pulled.
- [ ] Large things far away are silent, above all what a lever sets in motion.

**5. Looks**

- [ ] Far views of `line` and `dawn`, the water and the draining in `cistern`, trees and plants (`line`), dust in the air everywhere, jets of wind or steam. The controls still look ordinary (3 of 5), the player body is low priority.

**6. Content**

- [ ] More physical puzzles like the crane, the first one in the tower of `chain`, which is too short.
- [ ] A reason for the journey, without words: the power went out, and the player brings it back. Explains the way home, why the giant train in `mist` is sent off, and makes the ending less sudden.
- [ ] `rise`: looking straight up to see where the lift goes is uncomfortable. Show the goal further ahead.
- [ ] `descent`: the lines of the lift gauge should always point to the side with the window.

**Keep:** the planet with music and lights (6 of 5), the big wheel, the window that opens onto a far view (probably the shutter in `board`), the stamping machine in `weights`, paint that only the own lamp shows, small views as a reward on wrong ways, `fans`, the first hour as a tutorial. No need was seen for the ways back, though all four unused ones were noticed.

What only a person can tell, most important first. In the headset, if nothing else is said.

1. **How long does it take?** The estimate counts normal levers, jumps and looking around, but it comes from one round in the old world. Every playthrough is recorded, `python Tools/summarize_playtest.py` shows the time per zone.
2. **Where does one get lost or bored?** Best with somebody who has never seen it. The judges found the way unclear in the first half of `stacks` and at the ledges of `builders`.
3. **Off the ladder.** Climb until both hands pulse, then let go. Once more with the stick, once with jump. Letting go in the middle still means falling.
4. **Hands and lamp.** The new gloves and the lamp in the fist hang on two estimated angles, `GloveAngle` (-28) and `LampGloveAngle` (-40). Does the hand feel like the own hand? The light of the lamp is flatter than a real one (`LampFalloff`), so that nothing close burns out: bright enough, far enough?
5. **Body on** (menu): look down, crouch, turn quickly. Distance between chest and eyes, elbows.
6. **Comfort of the new rides:** gantry in `crane`, cabins of the wheel, rides of `builders` through narrow gaps, giant platform, cable cars, the town that rises, 90 m down with `Lift_Home` at 6 m/s. Nothing the player stands on turns, the view must not turn either.
7. **Doing by hand what has a shape:** cranks, valve wheels, chains to pull, the new covers in front of levers. Can a hand reach a lever through a closed cover in `board`?
8. **The planet and the far spaces in stereo:** does it feel huge, or like a picture on a wall? Any jitter? Do thin ropes and small far lamps shimmer?
9. **Sounds and music by ear.** Everything comes from formulas (`Tools/make_sounds.py`). Loudness was measured, nobody has listened to it.

## Known weak points

From the fresh judges and a first-time player who only had the pictures. What they found in the last round was changed on 2026-12-25 (looks of `rim`, `power`, `crane`, `chain` and `builders`, own walls per stratum, the ceilings, the yard of `line`, new things in `seam`), nobody has judged it again since.

- **Three dark places in a row:** `drain`, `spiral` and `fans`. `spiral` has a color of its own now, it is still long without a wide view.
- **The tube lamp with three segments** is in every stratum.
- **Old random plates** are left in `L_Strata` only on the walls of the shaft and around it (`ring`, `rim`, `crane`, `power`), but there they are in the picture for about 7 of the 123 minutes. One own kit for the shaft in the same size and one style for radius 12 in `round_place.py` cover nearly all of it, then only names change. The inside of the large ring needs no new kit: `SM_Wall_In_25_Iron_A`, `_B` and `_D` fit. List with seconds and lines: `Saved/Agents/walls/left_over.md`.
- **Old paint** that only answers the own lamp has five arrows, four in `seam` and one in `power`. Somebody who lived there left them, and a faint light shows the same way. Whoever wants no arrows takes the marks Dots, Rays and Bands instead (`place_seam.py`, `place_power.py`).
- **White streaks on black water after the train ride** (`drain`, `cistern`, seen in `05_BlackWater`, `15_*`, `02_S*`). The water mirrors the lamps of the train cabin instead of its own hall. In Forward every object looks its reflection capture up once. If none is registered around it at that moment, it keeps capture 0, which is the smallest one: the cabin (`FPrimitiveSceneInfo::CacheReflectionCaptures`). `Drain_Water` moves its pieces for this reason, but that only helps objects that had found one before. Likely cure, not tried: `AStratumLoadArea` calls `MarkRenderStateDirty` for the water once its place is ready, a few pieces per frame. Not done on the last morning, because it changes the loading of every place.
- **A round shadow in the light of the own lamp** in the stairwell of `seam` (`11_Stairwell` to `11b_Closed`), once, in a run that began at `Sphere_Supply`. Not in the whole run from the first door. Not looked into.
- **Indirect light** is missing everywhere, see below.

## Along the way

- **Traces of people.** Never explained, few, and placed where the player pauses anyway. They tell the story of the world and give a human measure for its size. Every place has one or two, never the same group.
- **Jumps to measure by eye.** The 2 m slabs can only serve as a ruler if a joint lines up with the edge. Today the material shifts them randomly (`SURFACE` in `kit_lib.py`).
- **Indirect light.** Light does not bounce. Compare baked light (needs `r.AllowStaticLighting` and lightmap UVs, the kit has none) with weak fill lights placed by hand.
- **Moving platforms** as lifts to jump from, and sliding down steep surfaces. Sliding is new movement, starts only when the player chooses to, and needs a comfort check in the headset.
- **Buttons of the Steam Frame.** Menu on "Start" and separate X and Y need the controllers' own profile (`XR_VALVE_frame_controller_interaction`).
- **Stable actor file names.** Every rebuild of a place renames files in `__ExternalActors__` where actors are recreated instead of updated.

## The full game

Things that decide whether 5 hours are possible.

- **Building by hand.** One script per place worked for 2 hours. For changes by a person the kit should also work for placing pieces in the editor. A rebuild deletes them today.
- **Loading while playing** works in `L_Strata`: closed corridors and rides hide it, doors wait until the next place is there, saves load anywhere. Next: watch for stutter in the headset and in the packaged game. Old places seen again from afar as a simple version (HLOD) are not built.
- **The giant room.** Definitely wanted: walls that fade out into the mist, a mostly harvested planet in the middle, see `WORLD.md`. Seen from several places, for example a control center.
   - Its center is 9,100 km away, at real size. That costs nothing: 5.5 to 6.1 ms in stereo.
   - For the same reason the planet looks identical from all places within walking distance. If it should show another side, the way between two places has to be a very long ride, or the planet turns slowly.
   - Machines that still take it apart would fit "Still growing".
- **Maglev train** (idea of the user, 2026-12-23). A slow train rides in `L_Strata`, the fast one for distances no lift or walk can cover only in `L_World` and `L_Maglev`. In a longer game it can connect regions that lie thousands of kilometers apart: nobody can tell in a dark tunnel how far a ride goes, and `AStratumMaglev` can already wait in the tunnel until its destination is loaded.
- **New things over time.** New kinds of mechanisms, movement (grappling hook) and places, so hour three does not feel like hour one.

## Later

- **Giant moving platform.** The first one crosses the mist at the upper station (`build_ferry.py`), nobody has to ride it. Another one in the shaft, first only to watch, is still open.
- **Grappling hook** (maybe). Something the player finds and unlocks, which opens new routes and shortcuts. Being pulled is hard on VR comfort, so try a prototype in the headset before designing around it.
- **Performance reserve.** In the headset the GPU needs 10.2 ms per frame on average (SteamVR's own count), 11.1 is the limit. The benchmark shows 5 to 9 ms, because it leaves out the video stream and SteamVR. The slowest 1% of frames stay under 11.1 ms only while the PC is quiet. Next idea: HLOD for distant walls (benchmark views 04 and 08).
- **Better graphics on the flat screen** (idea of the user, 2026-12-25). The flat version may look better than VR one day. Targets there: low quality with a soft 120 fps, high quality with 60 fps, for example with ray tracing. VR keeps its 90 fps and its renderer. To solve first: today both share one renderer (Forward, MSAA), which is a setting of the whole project, so the flat version may need a build of its own. Places must stay readable and look like the same world in both. Option B of the comparison in `../DESIGN.md` (Lumen, Nanite, virtual shadow maps) took 14.3 ms on average at 3840x2160 in the test level, 60 fps allow 16.7. The large places were never measured with it.
- **Mac version, flat only** (idea of the user, 2026-12-25). To find out first: which Macs are fast enough, a Mac with Xcode to build and test on, and what signing by Apple costs, because without it macOS warns players about the download.

## Decided against

- **Dropping a light to judge depth.** It would lead towards an inventory, which the game does not have. Depth is taught by the layout and by sound instead.
- **Features often listed for "AAA" graphics that do not fit this game:**
  - Lumen, Nanite, virtual shadow maps, MegaLights, ray tracing: too slow for VR. For the flat screen it is an idea again, see "Later". Option B in `../DESIGN.md` took 21 ms at full quality, the limit is 11.1.
  - TAA, TSR, DLSS, frame generation: they tend to blur or ghost in VR. MSAA stays.
  - Motion blur, depth of field, camera shake, film grain, lens distortion, chromatic aberration: uncomfortable or distracting in VR.
  - Ocean, foliage, weather, time of day, hair, faces, vehicles: not part of this world.

## Needs a decision from the user

- Which map the editor opens at the start. The game starts in `L_Strata` since 2026-12-25, the editor still opens `L_Shaft` (`EditorStartupMap` in `Config/DefaultEngine.ini`), because `L_Strata` takes longer to load.
- Remove `L_World` and what only it uses, once `L_Strata` has been played.

## Working on the project

Editor closed, Git Bash, project root. Everything about building and testing the world is in `WORLD_ROUTE.md`.

| Command | What it does |
|---|---|
| `Tools/build.sh` | Compiles the editor target. `Tools/build.sh Stratum` for the game target |
| `Tools/build_some.sh <label> <kits or -> <places>` | Meshes, places, then a walk with both pawns |
| `Tools/run_strata.sh <label> whole` | An automatic player walks the whole world. Reports and pictures in `Saved/RouteTests` |
| `Tools/run_scripts.sh build_sounds` | The same way: `build_effects`, `build_textures`, every `build_kit_*` |
| `MAP=L_Strata LIMIT=900 Tools/run_save_check.sh <name> -StratumNoEnding` | Saving and loading, files `Tools/strata_save_*`, written by `Tools/make_save_tests.py` |
| `Tools/run_menu_test.sh` | Changes every option of the settings menu |
| `Tools/run_sound_check.sh` | Records what can be heard at important places and measures it. Plays quietly through the speakers |
| `Tools/check_views.sh <label> <recording> ""` | Replays a recording from `Saved/Playtests` and looks for z-fighting and noise at 3840x2160 |
| `Tools/package.sh`, `Tools/run_packaged.sh` | Packages the game into `Saved/StagedBuilds/Windows`, and walks in it |
| `Tools/release.sh <version>`, `Tools/check_redist.py` | Makes the zip file for players in `Saved/Release` (Shipping), and checks a package for engine plugins that must not be given away |

Playtest of `L_Shaft` in the editor: start it with `-ModelContextProtocolStartServer`, for VR also with `-StratumPawn=VR`. Then run this through `unreal-mcp`, toolset `editor_toolset.toolsets.python_scripting.PythonScriptingTools`, tool `execute_python`, with `'flat'` or `'vr'`:

```python
import runpy
root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Tools/Editor/'
res = await runpy.run_path(root + 'playtest.py')['run'](call_tool, 'vr')
res
```

Every round so far: change, compile, rebuild, benchmark in stereo, route tests with both pawns, look at the pictures, then headset test steps for the user, then a commit suggestion.
