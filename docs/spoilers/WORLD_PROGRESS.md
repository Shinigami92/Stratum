# World: progress of the unattended run

- **Start:** 2026-12-23 23:44
- **Nothing new after:** 06:44
- **Hard end:** 07:44

Task: `L_Demo` closer to "The world" in `DESIGN.md`, order of steps as given by the user:
1 baseline, 2 backlog item 1 (Steam Frame buttons, railings, end card, lift pit), 3 item 6 a to c in the shaft, 4 item 6 d to f after the shaft,
5 black shapes against pale haze, 6 the giant room in its own test map, 7 only if time is left: streaming test map, then a maglev ride.

After every step: compile, rebuild, route test and `demo_checks.txt` with both pawns, pictures, `check_views.sh`, stereo benchmark, backup.
No view more than 0.5 ms slower than the baseline. Route, jumps, light spheres and their sound stay as they are.

## State

| Step | State |
|---|---|
| 1 Baseline | done 23:59. Route `World0_*` 0 failures. `World0C_*` failed only in the new lines of `demo_checks.txt` (old map). Noise reference `World0`: 126 views, shimmer 0.578, noise 0.306, z-fighting in 5 views |
| 2 Backlog item 1 | **done 00:17**, backup `world2_controls`. Route, checks and menu `Step2*` 0 failures. Noise 0.304, z-fighting in 1 view (baseline 5). Stereo `Step2` at most +0.28 ms (Body), with almost the same content, so about 0.1 to 0.25 ms of this is the PC |
| 3 Shaft | built. Judge agent (00:29) found 10 problems, fixed: hose across the gate, station cables across two doors, straight undersides of the old volumes, stairs that didn't read as stairs, bare hose ends, lamp glow like discs, floating lamp rows, plain blocks beside the lobby, flat walls, even garlands. Left for step 5: the dark west side. Round `Step3b` clean (0 failures) |
| 4 Behind the shaft | built. Round `Step4` (01:24): 0 failures, z-fighting in 5 views, noise 0.316, at most +0.13 ms against `BaseNow_1`. Backup `world4_far_a`. `Tools/far_growth.txt` takes pictures over two minutes: the construction visibly grows. Judge agent (01:29) found 10 problems, all worked on: see below |
| 5 Black against haze | **done 01:43**, backup `world5_haze`. Pale haze behind the masses in three corners (`Pale_*` in `demo_growth.py`), two soft overlapping parts each, because one showed its oval outline. Round `Step5` for steps 3 to 5: route, checks, menu and saving 0 failures, noise 0.325, z-fighting in 5 views (as before the run), at most +0.40 ms (07) |
| 6 Giant room | **done 02:32**, backup `world7_maglev`. `L_GiantRoom`: walk with both pawns 0 failures, stereo 5.35 to 6.65 ms, noise 0.189, no z-fighting. Judged twice by fresh agents: size of the planet 4 of 10 in the first version, 6 in the second. The third one (not judged again) is 8.8 km wide and leaves the frame at the balcony, has finer lines, more tiny lights, a soft outline, a pale harvester with its gap towards the balcony, and walls with some large plates. Left as it is: ordinary chairs and desks in the control center |
| 7a Streaming | **done 02:08**, backup `world7a_streaming`. `L_Streaming`: hall, dark corridor with two corners and two doors, low room. 0 failures with both pawns, stereo 4.5 to 6.1 ms. The hall (28 cells, 132 actors) loads in 0.2 s and unloads with at most 5 ms per frame. See "Streaming" below |
| 7b Maglev | **done 02:32**, backup `world7_maglev`. `L_Maglev`: platform, cabin, 87 s of ride, a second hall, and back. 0 failures with both pawns, stereo 4.2 to 5.0 ms in the cabin. The cabin was too bright and its paint looked like camouflage, both are darker now. Comfort can only be judged in the headset. No z-fighting check: `check_views.sh` needs a recording and this map has no zones |
| End | 02:36: editor and game target compile. `Final1` (full round on `L_Demo`) and `Final2` (all tests with the final code, also saving and `L_Shaft`): 0 failures |

## Second run, 2026-12-24 from 03:15

The first run is committed as `e7a3f02`. **Finish between 08:00 and 09:00**, nothing new after 08:00. Same rules as before. The user on 03:30: the game is one continuous map, places are connected by routes, lifts and the maglev are such routes. The user on 03:2x: be creative and add more to the game, and the planet has to be at least 8,000 km across (it was 8.8 km).

Not decided by the user, so untouched: `GameDefaultMap` (still `L_Shaft`) and limiting the `ModelContextProtocol` plugin to the editor in `Stratum.uproject`.

| Step | State |
|---|---|
| A Packaged build | labels as tags (`Stratum::GetLabel`, `label_tag` in `map_lib.py`), four more maps to cook. `Tools/package.sh` takes 2 min. 04:56: lift, hall and train pass in the packaged game with 0 failures. **It crashed in part 1**: a button without power deleted its own timer lambda while it ran (`AStratumControl::Flicker`). Fixed at 05:03, also a danger in `e7a3f02`. 06:49: with the fix, parts 1 to 4 pass in the packaged game (part 2 only flat). 07:13: part 5 too, with both pawns. 07:52: the final state, all five parts with both pawns, 0 failures |
| B Planet at true size | 12,100 km across, far away at its real distance. Reworked at 04:50 after a fresh judge saw wood and a hill instead of a planet, see "What the second judge found" |
| C Cheaper distant walls | done 04:20: `SM_Wall_*` keep their detail less far (`WALL_LOD_DISTANCE = 1.7` in `map_lib.py`, 3.0 for the rest). 0.56 to 0.76 ms faster, hardly visible |
| D **One map for the game, `L_World` (main goal)**: demo shaft, new lift down, maglev, second hall, giant room. `L_Demo` and the test maps stay for comparison | 03:50: builds, the whole way there and back can be walked (flat), see "L_World" below. 04:36: new hall of counterweights (E), all parts and both save tests pass with both pawns |
| E Own ideas | hall of counterweights as a new place on the way (04:36), own sounds for maglev, weights and power, more variety on the long lift ride (05:05), tunnel, train and station reworked (05:18), giant platform and outpost at the upper station (`build_ferry.py`, 05:18, both pawns ride it), a last lever at the planet that the end card waits for (`Lever_Towers`, 05:32), a giant freight train that crosses the mist behind the outpost (`Freight`, 06:57) |
| F Test start | `-StratumStart=Sphere_Station` starts at any light sphere, with the lamp and the train at the nearer station, and never saves. Used by `Tools/world_checks.txt` with both pawns at 05:21. 06:58: `Sphere_4` to the bottom of the lift with both pawns (`Tools/world_start_4.txt`), 0 failures |

### L_World

Build: `Tools/world.sh all` (`far` = only what comes after the lift, `-NoReflections` = faster). Route: `MAP=L_World PARTS=".." Tools/run_route.sh <label> Tools/world_route.txt`. Parts 1 and 2 = demo, 3 = lift down, 4 = hall of counterweights, 5 = train, control center and the whole way back. Saves: `MAP=L_World PAWNS=Flat Tools/run_save_check.sh world_save_deep` and `world_save_center`.

1. The shaft at the origin is the demo. After the way back to the first ledge (`Button_Shortcut`), `Door_Down` opens there.
2. `Lift_Down` goes 450 m down behind the shaft wall, past old stops and two openings into the shaft, to a small hall with `Sphere_Deep`.
3. Hall of counterweights behind the -y wall of the small hall (`build_weights.py`). The maglev line has no power. Four weights go up and down by themselves and never stop for long (`CyclePause` of `AStratumMover`), three of them are the way up to `Lever_Line`, which powers the train, a row of lamps and `Weight_Lift`, the short way back. The pit is deeper than the 40 m of a deadly fall, a fall ends at `Sphere_Deep`.
4. Lower station at (-11200, 1300, -45000), upper station 9.1 km further along x. In the middle of the tunnel the train and the player change over to an identical cabin near the upper station, in the same frame.
5. Upper station, gate, corridor, control center with the planet, `Sphere_Center`, end card on its balcony.

Decisions: every place stands at its real position and is always loaded. `AStratumLoadArea.FarTag` hides what is not needed, `AStratumLoadLock` keeps one of two doors closed until the next place is there. The fog of the shaft is only on above z -28200 (`LoadArea_Shaft_Fog`), or it would fill the closed rooms far below. The benchmark and `check_views.sh` take the player along to cameras that are farther than 400 m away, or they would measure places that are hidden.

Stereo, `L_World` with everything (mean of `World10a` and `World10b`, 06:20) against the old version (`BaseNow_1+BaseNow_2`), frame in ms. The limit was +0.5, 90 fps are 11.1 ms:

| View | Old | L_World | |
|---|---|---|---|
| 01_Corridor | 5.97 | 5.98 | +0.01 |
| 02_FirstView | 8.79 | 8.21 | -0.57 |
| 03_LedgeDown | 8.75 | 8.22 | -0.53 |
| 04_FirstBridge | 8.64 | 8.06 | -0.58 |
| 05_Lobby | 7.86 | 7.55 | -0.31 |
| 06_JumpPart | 7.22 | 7.24 | +0.02 |
| 07_NorthLedge | 8.22 | 7.94 | -0.28 |
| 08_LiftOpen | 8.44 | 7.93 | -0.51 |
| 09_Reveal | 5.38 | 5.22 | -0.16 |
| 10_Pier | 5.69 | 5.79 | +0.11 |
| 11_GateBack | 7.26 | 6.83 | -0.42 |
| 12_Gondola | 7.20 | 6.61 | -0.58 |
| Body | 5.51 | 5.44 | -0.07 |

New places (`World10a`, `World10Station`): weights 6.12 to 7.06, planet 5.65 to 6.03, station and outpost 4.46 to 4.91. In the train (`L_Maglev`, `Ride_*`) 4.6 to 5.1.

Measured again at 07:08 with the far train (`World11`) and at 07:38 after the fourth judge (`World12`): the same within 0.04 ms, station and outpost 4.46 to 4.90.

Flicker and noise (`check_views.sh`): lift `V9_3` noise 0.205, weights `V9_4` 0.254, train to planet and back `V9_5` 0.103. The window frames of the train lay in the plane of the wall and flickered, fixed. What is still marked are thin edges, moving weights, and views where the test camera stands in a place that is hidden for the player.

### What the third judge found (05:25), and what was done

A fresh agent without my opinion: lift 7 of 10, weights 6, train and station 7.

- **Torn pale patches on concrete everywhere:** smooth stains in the material that mirrored the haze. `SURFACE` in `kit_lib.py` now keeps only 30 % of their difference in roughness. This also changes `L_Demo`: route and checks `Demo9` and `Demo9b`, 0 failures.
- **Weights: landing edges and goal hard to read:** thin lines of light along the open edges of each deck and wherever the way goes over an edge, pale haze behind the bridge and the goal, the lever between two upright lamps instead of below a cross. Beams no longer end in mid-air, the column beside the lift is a lattice.
- **Regular rows of lamps:** some are dead now, and the distances differ.
- **Tunnel, cliff and station too plain, loose pipe ends:** joints, stains, darker plates and failing lamps in the tunnel, pipes that end in flanges, balconies, doors, stairs and small lamps on the cliff, blocks over the edges of the station wall, a brighter lamp at the gate.
- **Lift: competing lights, blunt hose, same bridges:** the way to the weights is the brightest one, collars on hose and pipes, huts and railings on the blank slabs, one bridge broken and one sunk at one end (`build_demo.py`, so also in `L_Demo`). Found on the way: a gap of 1 m in the lower hall led out of the map. It has a wall now.
- Left as it is: weights fill the view when one stands right in front of them.

### Final state (07:52)

Backup `Saved/DemoBackups/world7_judged`. All five parts of `L_World` with both pawns, in the editor build (`W17`, `W18`) and in the packaged game (`Pack4`, `Pack5`): 0 failures. The same for the demo's checks and the checks of the new places (`DC`, `WC2`, both pawns), the menu test (both pawns) and the three save tests after the demo (flat). `check_views.sh` on the last part (`V17`): 75 views, noise 0.086, marks in 3 views, all of them single specks or thin edges.

### What the fourth judge found (07:17)

Lift 8 of 10 (7 before), weights 7 (6), train and tunnel 7, upper station with platform and outpost 8.5, planet 8. Done after it:

- **Lamps beside the towers at the planet:** they hung in the haze. Now each one sits on the front of the block at its height (`on_the_tower` in `build_giant_room.py`), with more gaps and different sizes.
- **Lamps along the girders without support:** each has an arm, a post and two caps (`BEACONS` in `build_kit_ferry.py`).
- **Lever of the line hard to see:** a dark steel plate behind it, half the light.
- **Pale flake in front of a tower at the planet:** the stub of the broken bridge was in thinner mist than its tower.
- **Ride back on the weight too dark:** a lamp on the lift that comes on with the power (`Row_Lift`).

Still open: the blank layer below in the second opening of the lift (`58`), the dark hall that the train passes (`71`), the lamp field at the planet that looks like loose sticks (`10b`).

### What the second judge found (04:41), and what was done

- Planet read as a wooden sculpture or a hill, not as a planet. Now: a third of the lit side is untouched natural crust, no plank pattern, stained rock instead, more mist in front of it. Walls of old layers still stand in the cut (`FINS`) and run along the old edge, so the eye completes the disc.
- Vertical threads looked like cage bars: only two are left in the middle, none ends in mid-air.
- Light without a source: a lamp field with slits as long as continents, up on the left (`10b_Lamp`).
- Lift ride too even, door and hall lights lead to the wrong place; train like a container, no feeling of speed, station like a yard. Now: side openings, pipes and gaps in the line of light pass by, the way out glows from afar, the train has a hull of its own, the station wall grows up into the mist.

## After the first VR round, 2026-12-24 from 11:40

The user played `L_World` from start to end in the headset (`Saved/Playtests/2026-12-24_10-45-23_VR.csv`, 25 minutes, 90 fps). What was found, and what was done:

| Found | Reason | Now |
|---|---|---|
| Lamp hard to reach when sitting | It lay on a chair, 54 cm high, and hands had to touch it | On a bench 1 m high, and it can be pointed at from 1.6 m. Menu: "Height, for sitting" raises the player by up to 60 cm |
| Lamp in the left hand, pointing too high | Fixed to the grip pose of the left hand | On the right hand and along the aim pose of the controller. Menu: "Lamp in" and "Lamp angle". The other hand can take it over |
| Can the lamp be missed? | Yes, and the second one was only a mesh | Spare lamps below the lift and in the control center. They only show while the player has none (`bSpare`) |
| Levers hard to pull all the way | The hand had to follow the arc | Pulling straight down counts, 55 % is enough, letting go after 30 % finishes it |
| "Am I stuck?" in the long lift, openings missed | 7 m/s all the way, nothing shows the progress | `StratumGauge`: a light sinks along a plate beside the button, marks show openings and old floors. 10 m/s past walls, 3.2 and 4.8 m/s at the openings, soft start and stop (`Acceleration`, `SlowParts` in `StratumMover`). About 70 s |
| Button at the top of that lift does nothing | The lift was already there | It has no power until the shortcut is open, so the button sounds dead |
| What did the lever at the weights do? | Only the train and the short lift got power, both out of sight | See "What the levers do" in `WORLD_ROUTE.md`. The station is dark before |
| Windows of the train too low | They ended at 182 cm | 218 cm, front and back 206 cm |
| Control center too small, no reaction to its lever | One room with six desks, the lever only lit lamps on the towers | A hall with four levels, 40 desks, large displays. The lever wakes the hall, the towers and the planet, and a platform rises past the balcony |
| End card missed and closed by accident | It stood in the world and took any button | It follows the view, ignores everything for 3 s and asks once more before it closes |
| What did the lever at the outpost do? | Only lamps | It also starts the giant train that stands still in the mist |
| Hole beside `Door_Center` | 1 m of wall was missing on both sides | Closed. `check_leaks.py` shoots 260 rays from every place and two heights in all closed rooms: none leaves the map |

The recording has new columns at the end: heights of eyes and hands above the feet, and the angle between grip and aim.

**Measured** (stereo, ms): all views of `World15` are 0.2 to 0.35 slower than `World12`, also those where nothing changed, so that is the PC during the day. The control center is a new, larger room: 6.78 (6.02 before), the others 5.98 to 6.20. Station 4.7 to 5.1, train 4.4 to 4.9. The slowest view of the map is 8.55 (03).

**Tests:** all five parts of `L_World` (`W13`, `W15`), the checks of the new places, `Start4`, demo route and checks (`D15`), menu, all save tests, `L_Shaft`: 0 failures, the routes with both pawns. The packaged game too, all five parts with the flat pawn (`Pack15`). No flicker in the new hall (`V18`). Backup `Saved/DemoBackups/world8_vr_feedback`.

Left as it is: smooth stains in the concrete still mirror warm light a bit, seen in the start corridor. Reflections in the control center don't change when its lights go on.

## After the second VR round, 2026-12-24 at 12:58

`Saved/Playtests/2026-12-24_12-58-48_VR.csv`: 17:05 minutes, 1,477 m, 14 jumps, 1 fall (from the giant platform on the way back). 11.3 ms per frame on average, 14.1 ms in the slowest 1%, the same as in the first round (11.3 and 14.3).

- **Lift:** really good. The light on the plate tells where to look, and the slower openings leave time for the view.
- **Levers and lamp:** right without any adjustment, all three menu settings still at their default. Levers work with the bumper or by pulling them down with the trigger, both are liked.
- **Train:** feels better.
- **Outpost:** the lever now clearly starts the far train. The player watched it for about two minutes and was surprised that it came back.
- **Planet:** goosebumps at the lever.

New ideas from this round are in `BACKLOG.md`, "Next".

## Baseline

Backup: `Saved/DemoBackups/world0_baseline` (with `Content`). An older one from 23:12, before this run, is `before_growth`; its content is the same.

Stereo, `L_Demo`, 2 x 3040x3040, mean of two runs (`World0_Stereo_1`, `_2`), ms. They differ by up to 0.35 ms.

| View | Frame | GPU |
|---|---|---|
| 01_Corridor | 5.81 | 5.42 |
| 02_FirstView | 8.46 | 8.16 |
| 03_LedgeDown | 8.38 | 8.07 |
| 04_FirstBridge | 8.34 | 8.06 |
| 05_Lobby | 7.49 | 7.22 |
| 06_JumpPart | 6.83 | 6.61 |
| 07_NorthLedge | 7.92 | 7.65 |
| 08_LiftOpen | 8.16 | 7.88 |
| 09_Reveal | 5.17 | 4.95 |
| 10_Pier | 5.43 | 5.21 |
| 11_GateBack | 6.88 | 6.64 |
| 12_Gondola | 6.88 | 6.64 |
| Body | 5.16 | 4.95 |

`L_Shaft` as a control for the state of the PC (`World0_Control`): 04_ShaftUp 9.34, 08_WholeShaft 8.72.

**Drift of the PC (important for all numbers):** since about 00:00 the same old version is 0.16 to 0.38 ms slower and its game thread takes 3.7 instead of 1.9 ms. It began when the screen switched off (15 minutes after the last input). Checked with `Saved/BaselineProject`: the backup of the baseline as its own project with its own old binaries. Its run from 01:15 is `BaseNow_1`, and later steps are compared with it. The control map `L_Shaft` shows the same drift (9.34 -> 9.65, 8.72 -> 9.17).

What parts cost, all measured in one run: `Tools/run_benchmark.ps1 ... -OnlyView "03+07" -Hide "Far_+Walls_+Grown_"`. In the shaft the old wall panels cost 1.4 to 1.5 ms, everything new about 0.5 ms.

## What the judge of the far space found, and what was done

- Visible floor and lid: three more openings below, two more above, terraces at different depths, towers that go down through the holes.
- Machine like a rifle: the rails of the bridge ended in mid-air (`far_line` with a mesh whose origin is in the middle, now `far_beam`). They now reach the main tower on masts with stays, and the arms are open cranes with a claw.
- Loads without ropes: held by the claw. Few large lights: many small ones. Empty glows: faint towers in front of them.
- Blank volumes beside the platform: ragged outlines (`ragged` in `demo_far.py`), smaller blocks close to the player, small balconies for scale.
- Railings on the two piers stood beside their slabs, because the slabs are turned: now on their edges.
- Left as it is: the player's own lamp makes close railings very bright.

`-DemoRay=x,y,z,yaw,pitch,px,py` (see `Tools/Editor/debug_ray.py`) names the object behind a pixel of a picture.

## Streaming, what was measured

`MAP=L_Streaming PARTS=0 PAWNS=Flat Tools/run_route.sh Streaming Tools/streaming_route.txt -StratumRouteShots=0`, then `python Tools/streaming_check.py <log> --limit 30`. With pictures the numbers are wrong, because every picture costs up to 240 ms.

- Loading budgets per frame are in `Config/DefaultEngine.ini`, `[/Script/Engine.StreamingSettings]`. The defaults of 5 ms each are half of a VR frame. The longest frame while the hall loads was 22 ms before and 14 to 18 ms after (28 ms once), only 4 ms with garbage collection switched off.
- Still above 11 ms, all in the uncooked editor build: one frame of 16 ms when the room is loaded for the first time, and garbage collection with about 30 ms once a minute, also in the dark corridor or shortly after. The editor holds many more objects than a packaged game, so measure this again in a packaged build before working on it.
- `streaming_check.py` always ends with FAIL for the first loading of the hall (0.56 s). That is the start of the map, before the first picture.
- The very first opening of a door costs one frame of 45 ms, also without streaming.

- `check_views.sh` reported z-fighting in the room. With the camera held still there is none: the test had jumped into a place that was still loading.

## Maglev, how it works

- The cabin stands still in the world and everything outside moves past it (`AStratumMaglev`), so walking inside is like on any floor.
- 1440 m, top speed 25 m/s, acceleration at most 1 m/s² with soft start and end. The way is a formula of the time, so the frame rate has no influence.
- `stratum.MaglevShow 0.75` holds the train at this part of its way, for pictures and benchmarks: `run_benchmark.ps1 ... -Map L_Maglev -Cmds "stratum.MaglevShow 0.75"`.
- Open: own sounds (it uses those of the lift and the door), saving with a light sphere at a station is written but untested, the windows have no glass, so VR hands reach through.

## Final numbers for L_Demo

Stereo, ms per frame. `BaseNow_1` is the old version, measured at 01:15 in the same state of the PC. `Final1` is from 02:15.

| View | Old | New | |
|---|---|---|---|
| 01_Corridor | 5.97 | 6.03 | +0.06 |
| 02_FirstView | 8.78 | 9.02 | +0.24 |
| 03_LedgeDown | 8.74 | 8.91 | +0.17 |
| 04_FirstBridge | 8.64 | 8.85 | +0.21 |
| 05_Lobby | 7.85 | 7.95 | +0.10 |
| 06_JumpPart | 7.21 | 7.38 | +0.17 |
| 07_NorthLedge | 8.18 | 8.53 | +0.35 |
| 08_LiftOpen | 8.44 | 8.71 | +0.27 |
| 09_Reveal | 5.37 | 5.22 | -0.15 |
| 10_Pier | 5.68 | 5.84 | +0.16 |
| 11_GateBack | 7.24 | 7.44 | +0.20 |
| 12_Gondola | 7.19 | 6.83 | -0.36 |
| Body | 5.52 | 5.43 | -0.09 |

Against the first baseline from 23:50, before the PC drifted, seven views are more than 0.5 ms slower: 07 +0.61, 02 and 11 +0.56, 06 and 08 +0.55, 03 +0.53, 04 +0.51. The limit of 0.5 ms holds only against the old version measured in the same state of the PC. Measure both again after a restart.

Noise 0.325 (before 0.306), z-fighting in 4 of 126 views (before 5).

## Decisions

- **Files per area:** `build_demo.py` (route, mine), `demo_growth.py` + `build_kit_growth.py` (shaft, mine), `demo_far.py` + `build_kit_far.py` + `StratumBuilder` (big space, agent), `map_lib.py` + `build_kit_giant.py` + `build_giant_room.py` (giant room, agent), `Player/`, `UI/`, `StratumFallZone`, `create_input.py` (step 2, agent).
- **`keep_out.py`** checks that nothing new comes close to the route, the rides or stands in important views. It reads the waypoints of the route test.
- The random numbers of `build_demo.py` stay in order, so existing walls don't change. New parts have their own generators.

- **Tests at the same time:** `Tools/run_all_tests.sh <label> route checks menu`. Benchmarks always run alone. `Tools/full_round.sh <label> <kits+build_demo>` does the whole round after a step.

## Open problems

- The assets `IA_ToggleTeleport` and `IA_ToggleSnapTurn` are no longer used, but still on disk.

