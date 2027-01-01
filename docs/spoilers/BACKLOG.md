# Stratum: backlog

> [!CAUTION]
> **Spoilers.** This file gives away places, solutions and the big moments of the game. Play it first.

What is still to do, in order: the lowest number comes next. The user confirmed the order on 2027-01-01. What is done moves to [`DONE.md`](DONE.md), with the date and what one has to know about it later. The numbers of sections and marks below are those in `DONE.md`. Design and decisions are in `../DESIGN.md`, rules in `CLAUDE.md`.

**State (2027-01-01):** version 0.2.1 is on GitHub, built from `e6b4cb775`. Finished since then, for the next release: the spanner no longer gets caught at a low frame rate (`fbbfa6e0a`).

`L_Strata` is the world: one continuous map of 22 places in six strata, from the first door through machines, cisterns, a layer that is still growing and the mist to the planet, and back to the first door. About two hours, confirmed by the first playthrough. Route and build: `WORLD_ROUTE.md`, reasons: `WORLD_PLAN.md`, ways back and far views: `WORLD_LOOPS.md`, measurements and decisions: `WORLD_PROGRESS.md`. `L_World`, `L_Demo` and the older test maps stay in the project for comparison. They are not in the download any more, and the editor opens `L_Test` (user, 2026-12-26).

## Wishes of the user

1. **The benchmark page is too technical** (2026-12-31): it should show a graph of the frame times, and values that somebody who only plays understands at once. Today every room has two numbers in ms.
2. **Telescopes one can look through**, on the screen and in VR, with a better model (marks 141 and 148 of section 15). There are more of them in other places.
3. **Throwing with the mouse:** a tap takes, a tap puts down, holding winds up and throws.
4. **Far views**, the most frequent wish. They are liked, but look like stacked boxes. Left on 2026-12-31: 106 (`stacks`, still almost only mist), 112 and 116 (`chain`, pale block with a regular grid of windows), 56, 127, 147 (only a little better). 89 and 151 were not seen in a picture. Since 0.2.1 the cities have four kinds of facades, so look again first. The whole list of wishes was `drain` (63, 64), `fans` (89), `stacks` and `chain` (106, 109, 111, 112, 113, 116, 120, 121, 123, 127, 128, 129), `blinds` and `rise` (137, 147, 149).
5. **Sit down on a chair** (mark 1 of section 18).

## The game

6. **More physical puzzles like the crane.** The one in `builders` is right, others may be harder. The first one after it is in the tower of `chain` (2026-12-26, a new one since 2026-12-30), it still needs the headset.
7. **Levers with weight** (idea of Claude, not decided). The handle of a heavy lever follows the hand more slowly and pulses harder, on the flat screen the button is held longer. In the headset first: the glove must not come off the handle, and light levers stay as they are.
8. **Outline on wheels, chains and loose things.** Buttons and levers have one, on wheels and loose things its lines were not clean. Also the inner ring on the button of the works, and the small white spot at the handle of levers.
9. **The stretch before the planet.** From `Sphere_Hollow` to the first crank in `blinds` it took about 8 minutes in the first playthrough, maybe with a pause after loading. The puzzle in `chain` adds 1 to 3. Look at the next recording. If it drags, shorten the second cable car ride, not the puzzle.

## The look

10. **The score of the critic:** 6.44 of 10 on average after round 7, 6.50 with ray tracing after round 6, the goal is 8. How a round works, all scores and what is open: [`LOOK_REVIEW.md`](LOOK_REVIEW.md).
11. **Light that bounces, in more halls**, where it can be seen: strong lamps on large, bright floors or walls. `weights` and `blinds` have it, see `INDIRECT_LIGHT.md`. The home room has a light by hand that does the same, only with the user.
12. Low priority, an idea: small drafts at slits and flaps, with dust that shoots out and strips of cloth that flutter. Tried on 2026-12-28 in six places, "doesn't look that bad". Code, assets and a patch are in `Saved/Night/day28/old/wind_small` on the PC of the user.
13. Low priority: the player body.

## Small defects

14. **Flicker and stripes.** `rise`: slight flicker on the far walls (`Outside_Front`) and at `Drums_Exit`, and small dark wedges at the foot of the pillar (131). `fans`: the plate behind the lever for the wind shows fine stripes and dots from less than a meter away (at 971044, -1026, -47487, 3014.73 s of the run of section 18). It is not a shadow and no second surface lies in its plane, so probably `M_Bar_Block` itself.
15. **Things that stick into each other:** umbrella and suitcase in `mist`, two baskets each in `stacks` and `dawn`, suitcases and a cart in `chain`, kettle and stove in the room behind the window of `wheel`, where a plant also hovers 12 cm above its bucket.
16. **Walls of the shaft and of iron** have the same open ends at pillars that `cistern` had (17 of section 16). The repair in `wall_lib.py` works there once their kits are built again.
17. **Dead ends after a jump**, all known since 2026-12-28, each needs a look (they may be none), a ladder or a fall zone: `fans` from (971868, 3904, -47254), `drain` from (950510, 26097, -45610) and (950519, 21552, -46265), `cistern` from (968496, 23612, -50387), `dawn` from (994427, -37177, -34714) and (995242, -37177, -34715), three each in `descent` (pit of the lift) and `power`.
18. **Small things that throw no shadow**, because they only hang or lie there to be looked at: boots and broom in `cistern`, the crates and hoses on the gantry in `crane`, the washing in `spiral`, the tarp in `fans`. `check_no_shadow` lists them.
19. **Careful stacking** in the test level (`Stack`, line 19) ends lower than it should with 30 frames per second, with both pawns. With 60 it is fine (2027-01-01).

## Technical

20. **Measure the frame times in stereo again** (skipped before 0.2.0, decided by the user). With the whole trail lit, 20 views needed 4.3 to 9.7 ms on 2026-12-31, the slowest 1 % was 12.0 ms in `403_FirstView`. Not measured: `descent` (437, 438), the last version of the planet, `chain` (542, 543), street and roof of `rise`, 627. The rooms of the benchmark for players (9.8 ms before) have to stay harder than the hardest spot.
    - The new facades far away cost 0.1 to 0.45 ms more (`403_FirstView` 8.55 -> 9.0, all others under 7.5). If the headset stutters at the first view, begin there.
    - In the headset the GPU needs 10.2 ms per frame on average (SteamVR's own count), 11.1 is the limit. The benchmark shows 5 to 9 ms, because it leaves out the video stream and SteamVR. The slowest 1 % of frames stay under 11.1 ms only while the PC is quiet. Next idea: HLOD for distant walls (benchmark views 04 and 08).
21. **Ray tracing on other graphics cards.** At 3840x2160 the ten slowest views take 19 to 27 ms on High, so they need a lower step or render resolution there.
22. **The trail of lamps, not tried by the automatic player:** in the ray tracing build, a teleport in VR past a lamp (does it still go on?), going back to an earlier light with half of the trail lit.
23. **`find_floating.mjs`** only looks at one place at a time, so what is held by the neighbour is listed too. Small rivets of iron walls stand up to 6 cm off.

## Only the user can do this

24. **The round in the headset with 0.2.1**, lists in `HEADSET_SPOTS.md`, the first two tables first. Quickest in the test level, `Tools\play.ps1 -Test`. Also there: how dark the game is ("Darker") and the benchmark, which flies without following the head. What only a person can tell:
    - The new hands and controls, then the other spots that were changed since.
    - Playing seated, and with the body on (menu). There is no feedback on either yet.
    - The flat version without ray tracing from the first door to the end. The user played the one with ray tracing on 2026-12-29 (section 15), without it only the automatic player has done that.
    - Where does somebody get lost or bored who has never seen it? The first player got lost only in `wheel` (changed since). The judges found the way unclear in the first half of `stacks` and at the ledges of `builders`. Every playthrough is recorded, `python Tools/summarize_playtest.py` shows the time per zone.
25. **Decide: exposure -1.0 as the default?** Today it is -0.75. The user likes -1.0 in `wheel`, `weights`, `cistern` and `fans`, always with HDR, and is not sure whether that is only their taste. Looked at without HDR on 2026-12-28: all 22 places walked at -1.0, 0 failures, 482 pictures. The share of nearly black pixels rises by about half (`wheel` 42 to 61 %, `drain` 32 to 51 %, `cistern` 30 to 48 %). Each of the darkest views still shows a lit target. It is tight without the own lamp in `wheel` (`02_BridgeMissing`, `03_ToTheClamp`, `12_Paternoster`) and at the flap of `drain` (`09_Flap`), where the floor is nearly black. Still open: the headset.
26. **Decide: white or orange lamps** on the frame in the shaft, seen from the ledge (mark 9 of section 15)? They are white and dim, and stay so until then. Pictures of both: `Saved/Night/phone/lamps_m09_*` on the PC of the user.
27. **Decide: may the lamps of the way that was not taken light up?** `Stacks_Second_Line`, seen from the roof of `stacks`. It was planned as a moment (`WORLD_PLAN.md`, place 18), but it breaks the rule that orange is only where the player has been. It stays as it is until then.

## Big, for later

28. **The full game**, maybe up to 5 hours for a playthrough. What decides whether that is possible:
    - **A new level:** the big lift goes up, and below it comes a second one that leads down (idea of the user, 51 of section 10).
    - **New things over time.** New kinds of mechanisms, movement and places, so hour three does not feel like hour one.
    - **Building by hand.** One script per place worked for 2 hours. For changes by a person the kit should also work for placing pieces in the editor. A rebuild deletes them today.
    - **Loading while playing** works in `L_Strata`: closed corridors and rides hide it, doors wait until the next place is there, saves load anywhere. The packaged game does not stutter while it loads (`Tools/run_hitches.sh`). Old places seen from afar are stand-ins made for that view, not HLODs, see `WORLD_LOOPS.md` (Landmarks).
    - **The giant room** stands since 2026-12-25 (`blinds`): a planet of real size, 12,100 km across, its surface 500 km away, 4.5 to 6.0 ms in stereo. Still wanted: seen from more than one place. It looks identical from all places within walking distance. If it should show another side, the way between two places has to be a very long ride, or the planet turns slowly. Machines that still take it apart would fit "Still growing".
    - **Maglev train** (idea of the user, 2026-12-23). `L_Strata` has two, over 10 km each, fast in the middle of the ride. In a longer game they can connect regions that lie thousands of kilometers apart: nobody can tell in a dark tunnel how far a ride goes, and `AStratumMaglev` can already wait in the tunnel until its destination is loaded.
29. **New ways to move.**
    - **Grappling hook** (maybe). Something the player finds and unlocks, which opens new routes and shortcuts. Being pulled is hard on VR comfort, so try a prototype in the headset before designing around it.
    - **Moving platforms** as lifts to jump from, and sliding down steep surfaces. Sliding is new movement, starts only when the player chooses to, and needs a comfort check in the headset.
    - **Giant moving platform.** The first one crosses the mist in `mist`. Another one in the shaft, first only to watch, is still open.
30. **Mac version, flat only** (idea of the user, 2026-12-25). To find out first: which Macs are fast enough, a Mac with Xcode to build and test on, and what signing by Apple costs, because without it macOS warns players about the download.

## Not in the order yet

- **Buttons of the Steam Frame.** Menu on "Start" and separate X and Y need the controllers' own profile (`XR_VALVE_frame_controller_interaction`).
- **Three dark places in a row:** `drain`, `spiral` and `fans`. `spiral` has a color of its own, two landmarks that one sees from below, and a part one rides on the rising water. It is still long without a wide view.
- **Jumps to measure by eye.** The 2 m slabs can only serve as a ruler if a joint lines up with the edge. Today the material shifts them randomly (`SURFACE` in `kit_lib.py`).
- **Stable actor file names.** Every rebuild of a place renames files in `__ExternalActors__` where actors are recreated instead of updated.

## Before the next release

The way to a release is in [`RELEASE.md`](../RELEASE.md).

- The round in the headset, number 24. 0.2.0 went out without it, decided by the user: a 0.x version may have minor problems.
- The zip file stays below 2 GiB, the most that GitHub takes per file of a release. `Tools/release.sh` prints the size and fails above the limit. Since 2026-12-31 everything is in one, with 1.76 GiB.
- Only if it goes over the limit again: the build for ray tracing becomes a patch on top of the normal one, not a whole game of its own (decided by the user on 2026-12-31). About 340 MiB of the content and 80 MiB of programs are the same in both, byte for byte, so together they would have about 1.35 GiB and still fit into one file. If even that is too much, the patch gets the second zip file. Not tried yet.

## Leave it as it is

- **Keep:** the planet with music and lights (6 of 5), the big wheel, the window that opens onto a far view (probably the shutter in `board`), the stamping machine in `weights`, paint that only the own lamp shows, its arrows and the small views as a reward on wrong ways, `fans`, the first hour as a tutorial. No need was seen for the ways back, though all four unused ones were noticed.
- **Right as it is, don't touch** (the user on 2026-12-30): how dark it is as a whole, HDR, the menu, the streams of air, the beams of light, the length, little music, the loose things, and the planet ("the most epic moment of the game").
- **Right in the run of 2026-12-31:** "Always" is the best way to run, the arrows at the sliders, the orange lamps, the vibration, the red bridge, the crane was clear.
- **Traces of people.** Never explained, few, and placed where the player pauses anyway. They tell the story of the world and give a human measure for its size. Every place has one or two, never the same group.

## Decided against

- **Dropping a light to judge depth.** It would lead towards an inventory, which the game does not have. Depth is taught by the layout and by sound instead.
- **Features often listed for "AAA" graphics that do not fit this game:**
  - Lumen, Nanite, virtual shadow maps, MegaLights, ray tracing: too slow for VR. For the flat screen there is a second build with Lumen and ray tracing since 0.2.0. Option B in `../DESIGN.md` took 21 ms at full quality, the limit is 11.1.
  - TAA, TSR, DLSS, frame generation: they tend to blur or ghost in VR. MSAA stays.
  - Motion blur, depth of field, camera shake, film grain, lens distortion, chromatic aberration: uncomfortable or distracting in VR.
  - Ocean, forests, weather, time of day, hair, faces, vehicles: not part of this world. The few plants that people left behind are, and they should look better (see "Looks").

## Working on the project

Editor closed, Git Bash, project root. Everything about building and testing the world is in `WORLD_ROUTE.md`.

| Command | What it does |
|---|---|
| `Tools/build.sh` | Compiles the editor target. `Tools/build.sh Stratum` for the game target |
| `Tools/build_some.sh <label> <kits or -> <places>` | Meshes, places, then a walk with both pawns |
| `Tools/run_strata.sh <label> whole` | An automatic player walks the whole world. Reports and pictures in `Saved/RouteTests` |
| `Tools/run_scripts.sh build_sounds` | The same way: `build_effects`, `build_textures`, every `build_kit_*` |
| `MAP=L_Strata LIMIT=900 Tools/run_save_check.sh <name> -StratumNoEnding` | Saving and loading, files `Tools/strata_save_*`, written by `Tools/make_save_tests.py` |
| `Tools/test_level.sh` | One of every control and mechanism with both pawns, about 4 minutes, 75 seconds with `RENDER=0`. See `TEST_PLACES.md` |
| `LOOPFILE=Tools/hold_checks.txt PAWNS=VR JOBS=4 Tools/run_strata.sh <label> loops all` | Hands and walking in the world itself, before a release |
| `Tools/run_menu_test.sh` | Changes every option of the settings menu |
| `Tools/run_over_check.sh` | Back to the last light, starting over and bringing the game from before back, over three starts with a save of its own |
| `Tools/run_sound_check.sh` | Records what can be heard at important places and measures it. Plays quietly through the speakers |
| `Tools/check_views.sh <label> <recording> ""` | Replays a recording from `Saved/Playtests` and looks for z-fighting and noise at 3840x2160 |
| `Tools/package.sh`, `Tools/run_packaged.sh` | Packages the game into `Saved/StagedBuilds/Windows`, and walks in it |
| `Tools/release.sh <version>`, `Tools/check_redist.py` | Makes the zip file for players in `Saved/Release` (Shipping, with ray tracing in it), and checks a package for engine plugins that must not be given away |

Playtest of `L_Shaft` in the editor: start it with `-ModelContextProtocolStartServer`, for VR also with `-StratumPawn=VR`. Then run this through `unreal-mcp`, toolset `editor_toolset.toolsets.python_scripting.PythonScriptingTools`, tool `execute_python`, with `'flat'` or `'vr'`:

```python
import runpy
root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Tools/Editor/'
res = await runpy.run_path(root + 'playtest.py')['run'](call_tool, 'vr')
res
```

Every round: change, compile, rebuild, test only what the change can break (table in `../../CONTRIBUTING.md`, "What a change needs"), look at the pictures, benchmark in stereo if something new is in view, then a commit (never a push, the user does that), then headset test steps for the user.
