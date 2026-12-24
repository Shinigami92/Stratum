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

