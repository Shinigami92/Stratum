# World: progress of the unattended runs

> [!CAUTION]
> **Spoilers.** This file gives away places, solutions and the big moments of the game. Play it first.

A log up to 2026-12-25, newest run first. It is not changed any more: names, numbers and files are as they were then. The state of today is in `BACKLOG.md`, the changes since are in the git history.

## Third run, from 2026-12-24 16:45: the 2-hour version

Task: `prompt.md`. No deadline, ends only when the user says so. Plan: `WORLD_PLAN.md`. New map: `L_Strata`, `L_World` stays as it is.

| Time | Step |
|---|---|
| 16:45 | Backup `world9_start`. Only `prompt.md` was uncommitted |
| 16:55 | Old state measured again: `Base16` (all views of `L_World`) and `Base16Station`. The PC is quieter now: the same content is 0.42 to 0.59 ms faster than in `World15`. **Compare with `Base16`.** Slowest view 8.08 (02), new places 5.5 to 6.9, station 4.1 to 4.6 |
| 17:00 | Four agents write code: loading and moods (`World/`, `Core/`), mechanisms (`Mechanisms/`, route test), menu and sound groups (`UI/`), round kit and objects (`build_kit_round.py`, `build_kit_things.py`). `WORLD_PLAN.md` written, a fresh agent judges it |
| 17:08 | Plan judged by the fresh agent and rewritten: 22 places, 11.6 km, about 120 min, one loop per stratum, nobody can be locked out. First version in `Saved/Agents/WORLD_PLAN_v1.md` |
| 17:09 | Tools for places: `strata.py` (where every place lies, what is loaded together), `place_lib.py` (everything a place script needs), `build_strata_base.py`, `strata_finish.py`, `strata_route.py`, `check_place.py`, `Tools/strata.sh`, `Tools/run_strata.sh`. Tried out in `L_Try` with one small place: works. `check_place.py` and the C++ of this run have not run yet |
| 17:15 | Written, not built: `place_shaft.py`, `place_cell.py`, `place_rim.py` (the pattern for the other places), `build_kit_rim.py`, `build_kit_controls.py` |
| 17:21 | All new code compiles. 17:28 round kit built, 17:30 `L_World` with the new code: flat parts 1 to 5 without failures |
| 17:45 | `L_Strata` has shaft, `cell`, `rim`, `power`, `crane`, `descent`, all with 0 problems. 1,504 m of way so far |
| 17:55 | Menu test 0 failures with both pawns (Escape did nothing while a new key was asked for, fixed). Surfaces built, 0 problems |
| 18:03 | Third walk: `cell`, `rim`, `descent` 0 failures with both pawns. `power` 1 (the lamp was given to the player at a test start), `crane` 3 (built before the last change of the route) |
| 18:08 | Fixed: crash of `build_kit_player` (meshes found in constructors can't be rebuilt, scripts don't look for them any more), hole in the wall beside the tank, the ring stands beside the pillar and is seen from the first door, lamps wait for the collision of the meshes. 27 sounds and 2 pieces of music imported. Fourth walk started, agent for `line` started |
| 18:36 | **Stage 1 walks with 0 failures with both pawns** (1,506 m, about 16 minutes by the formula, 20 were planned). `check_place.py` works (90 s for all places) and found 40 floating or badly placed parts, all fixed. Saving and loading works in the pillar and below the long lift (`strata_save_dark`, `strata_save_deep`). Every stratum has its own surfaces. Body and gloves pass their test. `weights` 0 failures with both pawns, `wheel` built, kit of `board` built |
| 18:46 | Backup `strata1_stage1`. **Stage 2 stands except the train**: `wheel` 0 failures with both pawns at the first walk, `board` built, 4 places where one gets stuck are being fixed. New sound for the strike of the weight, the pounding is now also silent in the lift. `L_World` with the VR pawn after all changes to the player: 0 failures in all 5 parts. Game target builds. `cistern`, `drain`, `spiral` are being written. Open: benchmark, nobody has listened to the new sounds |
| 19:14 | **Stages 1 and 2 are one connected way**: walked in one go with the flat pawn, 0 failures, 3,309 m, 1,637 s. `line` (yard with three rows of wagons, dark station, train, vault) passed at the first walk. `wheel` has a second loop (681 m). The end card of stage 2 works (`Tools/run_strata.sh E ending`). Backup `strata2_stage2`. A fresh agent judged stage 1: cell 5, rim 7, power 5, crane 6, descent 3 of 10, list in `Saved/Agents/judge_stage1.md`, being worked in. The own lamp dims near walls, so nothing burns out white |
| 19:26 | Both stages in one go with the VR pawn as well: 0 failures. A second judge looked at stage 2: weights 7, wheel 8, board 5, line 4 of 10, list in `Saved/Agents/judge_stage2.md`; `line` is being reworked. Saving at `board` works, tests are cut out of the route now (`Tools/make_save_tests.py`). Handles and light spheres have shape instead of a flat glow. **`drain` (566 m) and `cistern` (1,173 m) are built**, 0 problems, being walked. Writing: `spiral`, `fans`, `seam`, `builders`, stage 1 after the judge |
| 19:50 | **First benchmark of `L_Strata`** (`Strata19`, stereo, 48 views, 772 s, no video was being decoded): 3.4 to 8.6 ms in all places, only `425_FarSide` in the hall of the wheel is over the limit with 9.20. The first view of the shaft 8.56, the wheel 8.0 to 8.3, the lake 5.7 to 6.1, the train line 3.5 to 5.6. Both pawns walk `drain` with 0 failures, `cistern` with one blocked stair (fixed, being built). `spiral`, `fans`, `seam` are written, `builders` and the planet (`blinds`) are being written |
| 20:20 | **Stratum 3 is complete and `seam` and `builders` of stratum 4 stand**: 15 places hang together, all built with 0 problems. `line` (reworked: view out of the yard, tower with windows, shaft of light in the vault), `drain`, `cistern` (1,175 m), `fans`, `seam` (617 m), `builders` (380 m and four rides) walk with 0 failures with both pawns. `spiral` with the VR pawn too, the flat pawn misses its first ladder by 95 cm (sent to its author). `dawn`, `mist` and `blinds` with the planet are being written. Next: save tests, whole way of stages 1 to 3 in one go, judge |
| 20:40 | **Stratum 3 walks completely**: `drain`, `cistern`, `spiral` (ladders fixed, its window now looks into the drained lake), `fans` with 0 failures with both pawns, `seam`, `builders`, the reworked `rim` (604 m, second room with a hoist), `crane` (547 m, winch and loft) and `line` as well. End card moved to the end of `fans`. Running: the whole way in one go, save tests at four places, judge of stage 3. Being written: `dawn` + `mist`, `stacks` + `chain`, `blinds` with the planet |
| 20:58 | **The whole way so far in one go**, from the first door to the exit of `builders`: 7,360 m, 3,060 s (flat) and 7,325 m, 3,657 s (VR), everything in one game with streaming. One failure in each, and that was the test itself (it pressed the lamp button although the lamp was on, corrected). End card of stage 3: 0 failures with both pawns. Judge of stage 3: drain 5, cistern 6, spiral 7, fans 7, list in `Saved/Agents/judge_stage3.md`. Save tests at four places: the first runs did not save, because a test start at a sphere never saves. With an own slot it does now, tests have to run again. New: `Tools/run_stray.sh` lets the automatic player wander at random from 231 points and reports where it gets stuck, falls without end or finds no way back. Controls glow with a form now and not as a flat yellow area. `rise` and `ring` are being written. Backup `strata3_stage3` |
| 21:07 | Saving and loading at `wheel`, `board`, the lake and `seam` with a really loaded game: 0 failures. Reworked stage 1 (`cell`, `rim`, `power`, `crane`) 0 failures with both pawns |
| 21:27 | `dawn` (first horizon) 0 failures, `stacks` (mountain of cells, 625 m) only the missing entrance |
| 21:36 | **`blinds` with the planet** walks with both pawns, 566 m, only the missing entrance. At first the planet was flat grey (scale applied twice), now it has a round edge, mountains, a stepped pit and the lights that spread through it |
| 21:39 | Benchmark of the hall and the planet (`Blinds24`, stereo, `-Start Sphere_Outside` opens the blinds): planet 4.5 to 6.0 ms, hall 5.9 to 8.0 ms (looking back into it) |
| 21:47 | **Stray test** (`Tools/run_stray.sh <label> <place+place|all>`): somebody wanders at random from 306 points along the way for 25 s each, without a picture, 130 minutes of game in 8 minutes. 0 failures: nobody gets stuck, falls without end or ends up in a spot without a way back. Spots behind a mechanism are tried with the state after the next sphere |
| 21:46 | Judge of stratum 4 to 6: line 7, seam 6, builders 5, dawn 7, stacks 6, blinds 7, list in `Saved/Agents/judge_stage4.md`. Biggest points: from the balcony no edge of the planet is in view, a clean gear in the pit destroys its size, the flat block on the first horizon, `builders` all in one color |
| 21:54 | Old world `L_World`: route, checks, menu and saving 0 failures with both pawns. View check along the whole new way so far (`Strata3`, 199 views at 4K): one real spot of z-fighting (yard wall in `line`), fixed |
| 22:10 | **`mist`, `chain` and `ring` stand and are walked** (flat): `chain` 0 failures at the first walk, `mist` 1 (a waiting time of the test), `ring` 2 (sphere not awake, line for the card). From the end high above one looks down at the first door. Only `rise` (the way back up) is missing |
| 22:12 | The user looked in. New agents: look of all controls (`build_kit_controls.py`), design of loops and far views (`WORLD_LOOPS.md`) |
| 22:22 | New versions of `line`, `dawn` (a layer overhead instead of a sky, hanging towers, no flat block any more), `mist`, `stacks`, `chain`: 0 failures (flat). `cistern` reworked after the judge (water runs out of the arches, whirl, drowned hall visible) 0 failures |
| 22:42 | **All 22 places are built, `strata_finish` misses no label any more.** `rise` (a hanging town as a lift) and the end in `ring` are walked now. Floors of the grown layer are calmer (`FloorBump` in `build_surfaces.py`) |
| 22:46 | `ring` and `cistern` 0 failures. `rise`: 63 failures with one cause, the test began before the lever of the planet; new test command `send <label>`. **`WORLD_LOOPS.md`: 7 loops and 8 far views in 8 packages**, the first (P3: a space without end behind the long lift and `board`) is being built |
| 22:58 | Round 3 of the planet built, `seam` and `builders` in their new look (pale fresh blocks, red steel, grown walls as closed skins). `seam`, `builders`, `dawn`, **`rise` 0 failures** (flat). `blinds`: the lid of the post hid its lever from close by, now a cover slides aside before it comes up |
| 23:09 | **The way from the first door to the end stands: `blinds`, `rise`, `ring` and `rim` 0 failures with both pawns.** Planet benchmark `Blinds29`: 4.6 to 8.5 ms (`607_BlindsBack`, the hall from outside, is the slowest). Backup `strata4_stage6`. Next: `line` in its new look, then the packages with loops and far views |
| 23:15 | `line` in its new look **0 failures with both pawns** (station with a beam of cold light, inhabited tower with a lift, minerals). **New controls are written** (wish 1 of the user): six families of levers, buttons, cranks and chain handles, one per region, in enamel, cast iron, bronze, sheet metal and wood. Nothing glows orange anymore, a small amber lamp shows that there is power, and goes out when it is used up. Compiling and building them now, together with `deep`, the endless space behind `descent` and `board` (P3) |
| 23:33 | **`deep` stands (P3, wish 2 of the user):** the slow part of the long lift opens onto a space without end in which towers and hanging masses grow, and in `board` a 100 m block sinks after the lever and clears the same view. 4.6 to 5.3 ms in stereo, `cell`, `power`, `descent`, `wheel`, `board` 0 failures with both pawns with the new controls. New test option `-StratumControlShots`: a picture of every lever, button and wheel. Being written: L1 (way home from the ring), L3 (spiral to the lake), L5 (wind) with V4 and V5, the endless view from the bridge of `line` |
| 23:48 | **14 places walked with both pawns and the new controls, 28 walks, 0 failures.** Pictures of all of them looked at: in `seam` the grown wall swallowed two levers, so every place now measures with rays where the surface behind a control is and moves it out (`fit_controls` in `place_lib.py`). The hand lamp gets weaker in front of a control in focus, it burned out levers on posts. The end moves to stage 6 (`FINISHED = 6`), new `strata_ending.txt`: down by lift, home over the mended bridge to the first door |
| 00:03 | **The circle closes (L1):** `Lever_Ring` calls a platform that hung dead beside the balcony since minute 4, it goes 90 m down through the shaft the player has lit, and home over the mended bridge and a new gangway around the tank to the first door, where a second stool stands now. `ring` and `rim` 0 failures with both pawns. The check of the controls found a button that sat 24 cm inside a wall (call for the long lift from below) and lifts without a plate behind their button, both fixed. The light of the large lamps in the shaft was a flat orange patch, now the card reads the depth and lights the real relief of the wall (`wall_light_material` in `kit_lib.py`). L3 (spiral to the lake) is being built |
| 00:18 | **L3 stands:** the ramp of the spiral goes on behind its exit, a stair and a door lead back to the crank at the lake, which is empty now. Loop test with both pawns 0 failures (`Tools/run_strata.sh <label> loops L3`). `ring`, `spiral`, `cistern`, `descent` with the new light and controls 0 failures. From the ring one could see the sky through the wall at the first door, because `cell` was not loaded: `cell` stays loaded there and in `descent`. Built: the bridge of `line` (720 m, a space without end on both sides). Written: L2 and V7 (window in the drum hall of `rise`). Being written: L5, V4, V5, V6, L4, V3. A fresh judge looks at stages 1, 5 and 6 |
| 00:33 | `line` (bridge, new minerals), `crane`, `dawn`, `ring`, `rise` 0 failures with both pawns. **L2 stands:** a window and a gangway in the drum hall look back over stage 5; pale towers of the planet still stand in the window, `blinds` is now left out there (`p.here(..., without=...)`). Saving in the middle of L3: 0. **New ending: 0 failures**, the card comes at the first door. Judge: cell 6, rim 7, power 8, crane 6, descent 7, mist 7, stacks 6, chain 6, blinds 9, rise 6, ring 8 (`Saved/Agents/judge_stage1b.md`, `judge_stage56.md`). The points of stage 1, `stacks` and `chain` (its ride has a sky) are being worked on |
| 01:00 | **V6 stands:** two machines build towers at the horizon of `dawn` and `mist`, towers up to 9 km away, an unfinished layer in between. The first one after `Lever_Beacons` a load goes down 400 m. `dawn`, `mist`, `rise`, `power`, `fans`, `drain` 0 failures with both pawns, **L5** 0 (trough of the wind shaft). Steps in the inlet of `drain`: one could not get back up, now 11 treads of 20 cm instead of 5 of 40. New light on the walls behind large lamps: relief and plates instead of a cloud. The lamp in the hand dims for every lever in its beam. The end card has a new text without "demo". C++: machines of `AStratumBuilder` stay hidden when their area is hidden |
| 01:06 | Benchmark `B39` (stereo, 22 new views, everything opened): 4.4 to 7.8 ms, nothing above the limit of 9. Bridge of the train 4.39, wind shaft 7.80, `drain` 5.9 to 6.5, horizon of `dawn` 6.77, docks of `mist` 5.1 to 6.7, window in `rise` 5.82. Written by agents, being built: stage 1 after the judge (rubble, cave-in, machine room, tower at the crane), `stacks` and `chain` (no sky any more, four breaks in the grid). Being written: foot of the shaft (L4, V3), `rise`/`blinds`, hall of `drain`, docks of `mist` |
| 01:20 | **Stage 1 after the judge**: `cell`, `rim`, `power`, `crane`, also `wheel`, 0 failures with both pawns. The machine room of `rim` has its huge gears in light, rubble is broken stone, one shot stood inside a block. Built: `stacks`, `chain`, next `shaft`, `descent`, `board` with L4 |
| 01:38 | **L4 and V3 stand:** the way back from the board to the foot of the shaft and up to the first ledge, both pawns. Its test had two wrong waypoints, corrected, runs again with `S44`. `board` and `descent` 0 failures. Benchmark `B42`: 27 of 29 views below 9 ms, **over the limit: `403_FirstView` 9.78 and `410_Station` 9.03**, everything in the big shaft is 1 to 2 ms slower than in `Strata19`. `B45` measures it group by group. Backup `strata4_stage7`. |
| 01:41 | **Lamps:** strips of light on walls, ceilings and posts sit in a trough with caps and straps over the glass (`build_kit_lamps.py`, `housing` in `place_lib.py`). Every place gets it with its next build. `chain`: the air was twice as thick as in `dawn` and hid everything behind 700 m, now the same. |
| 01:45 | **Fresh judge for 11 places** (`Saved/Agents/judge_round5.md`): dawn 8, wheel, cistern, spiral, fans, stacks 7, line, board 6, weights, builders 5, seam 4. Four agents take its points: `seam`+`builders`, stage 2, water (`cistern`, `spiral`, `line`), `dawn`+`mist`. Central: every block thinner than 20 cm in two directions is painted steel now (`SM_Bar`, `steel()` in `map_lib.py`), concrete cracks on railings are gone everywhere. |
| 01:58 | `rise`, `blinds`, `ring`, `descent` after the judge: 0 failures with both pawns. The window over stage 5 is free (the wall of the planet stood in it, the far scene of `blinds` has its own area `Area_planet` now). **L2 and L4 0 failures with both pawns.** `L4_Back` fails only in the test (it put the player into a hall that was not loaded yet), the test command `place` waits for a floor now. Benchmark `B44`: 17 of 18 views below 9 ms, `607_BlindsBack` 9.62 (before 8.85). |
| 02:00 | **P8 is written:** a second way in the works, `outside`: out through the wall of the wheel hall, over the endless space on a cradle that one winds by hand, a lookout with a model of the growing tower, and a hoist back into the hall of the weights (L6, V8). Being built. |
| 02:30 | **The way outside stands** (L6, V8): out of the wheel hall, over the endless space on a cradle wound by hand, a window with a model of the tower that grows out there. Main way of `wheel` 762 m (679 before), 0 failures with both pawns. `S46`: cell, rim, power, crane, weights, wheel, line, spiral, cistern, stacks 0 failures with new lamp housings and painted steel, L3 0, **L4_Back 0** (the test waits for a floor now). `board` and L6 failed at the start only: the new sphere had the name of one in `blinds`, so the test began 1 km away. Renamed to `Sphere_Lookout`. `strata_finish.py` had reported the double name, the build output has to be read before the walks. |
| 02:33 | **The pale sky over the ride of `chain` was the dome of the planet.** `Area_blinds` kept the far tag it had before the planet got its own area (actors that exist keep what a script does not set), so it showed the whole planet as soon as `blinds` was loaded. What was built for that view was hidden behind it for hours. Tag is always set now, the log says how many far parts an area found, and parts that come with a place later are collected too. |
| 02:41 | `S47`: `fans` (three shutters fly away, the wall behind grows, pale green instead of turquoise in the first half), `drain` (hall lit from the next one, a crack without a bottom), `board`: 0 failures with both pawns. **L5 and L6 0 with both pawns.** `L5_Drain` 5 and 10 failures, all from the test: it checked the height on every tread of 29 cm. Top and floor are checked from the next build on. |
| 02:55 | `S48`: `dawn`, `mist`, `rim`, `blinds`, `chain` 0 failures with both pawns. **`chain` finally shows the endless structure all around**, no sky anymore. `mist` has one trace of people per dock and a side way up to a flat with a table for three (664 m, 599 before). |
| 03:10 | `B49_New` (stereo, 35 views with everything opened): 4.8 to 9.3 ms. **Over the limit: the hall of the wheel** (`423` 9.24, `424` 9.04, `426` 9.29, `425` 10.2) and `403` 9.2 to 9.5. GPU profile: a lamp with shadows of the hall of the weights draws them right through the wall (0.7 ms). New `light_area` in `place_lib.py` binds such lamps to zones. Small parts cost nothing that can be measured, the pixels of the large walls do. `../DESIGN.md` is up to date. Main way by the formula: **116 minutes** plus the loops beside it, so `dawn` gets a way over the roofs (3 min) and the lake a basin without end (V9). Being built one after another: `S50` cistern, spiral, line, drain, power; `S51` stacks, chain; `B52` cost of the lights; `S53` seam, builders. Agents: stage 2, dawn, basin, sounds, and a review of the C++ |
| 03:24 | `S50`: `cistern`, `spiral`, `line`, `drain`, `power` 0 failures with both pawns. Wagons with ribs, doors and wheels in three paints, one off its rails above the depth outside. Falls in the lake are thin threads now, the mist at their feet was an egg from above (fixed, comes with the next build of the kit). **All six loops 0 failures with both pawns** (`L5_Drain` too). New tests waiting: two falls (moving cradle, crack without a bottom) and ten more places to save and load |
| 03:36 | **All C++ of this run was reviewed by a fresh agent** (`Saved/Agents/review_cpp.md`), 14 findings fixed: quitting while the town of `rise` moves was a dead end (what still waits is saved now and runs after loading), the view jumped on a ladder when a lost controller came back, drifters ignored "power off", jumps from platforms went too far below 30 fps (`MaxPhysicsDeltaTime` in `DefaultEngine.ini`), "Particles: Low" was undone by the loading of places, and small ones. New save test `strata_save_ride` quits during that ride. Compiled for the game target, not run yet |
| 03:37 | `B50` (stereo, 35 views): 5.8 to 9.9 ms. Over the limit: `403` 9.87, `467_LedgeGone` 9.18, `437_FootPiece` 9.06. Lamps with shadows are the first thing to go there. Written: old coats of paint for the houses of `rise` (`M_Sand_Red`, `_White`, `_Blue`, `_Grey`) |
| 03:46 | `S51`: `stacks` (warm bridges and lit rooms in the cells, the slid column in orange) and `chain` (no pale sky any more, a wall of the endless structure ahead of the second car) 0 failures with both pawns. `B51`: 5.7 to 7.8 ms |
| 03:49 | `B52`: lamps cost 1.3 ms in the first view of the shaft and 2.2 to 2.8 ms in the halls of the works (views without any lamp: 6.0 to 8.2 ms instead of 8.4 to 10.3). Next: how much of that is shadows. P9 (V9, `basin`, the water without end under the exit of the cistern) is written and waits in the queue. New option `-StratumRouteFilm=<s>`: the automatic player takes a picture every few seconds, for a judge who has never seen the way |
| 03:58 | `S53`: `seam` (two materials that fight: old ochre walls and the dark grown layer, red steel, floors like growth rings), `builders` (pale fresh blocks under work lights, everything else dark blue) and `dawn` 0 failures with both pawns. **Sounds checked by numbers** (`Tools/measure_sound.py`, `Saved/Agents/sound/table_after.txt`): 31 files new, hits come when things stop, hum is no test tone any more, every mood has its own share of the shaft wind, steps follow the material of the floor. C++ part applied and compiled for the game target |
| 04:00 | `B53`: `seam`, `builders`, `dawn` 5.2 to 6.2 ms. An agent now searches the logic of all 22 places for dead ends (other order, turning back, falling, quitting at a bad time) |
| 04:09 | `S54`: `weights`, `wheel`, `board` 0 failures with both pawns. Pictures of stage 2 looked at: three moods in one stratum (blue steel with red weights, brown wheel hall, green switch hall), both windows into the endless space work. New first room, crane hall and the way over the roofs in `dawn` are written, all go into the round `R62` (whole map, all walks, all loops, all views). Docs know the roofs, the sea and L6 |
| 04:19 | `B54` (36 views of stage 1 and 2): 4.4 to 8.8 ms, above the limit only `403_FirstView` 9.83 and `425_FarSide` 9.06. For 403 seven lamps with shadows reached into the picture, in the next build at most two do |
| 04:21 | `B57`, what lamps cost in the heavy views: without shadows 403 8.80, 410 7.85, 418 7.34, 425 7.83, 467 7.15. Without point lights 403 8.10, 410 6.02, 418 7.73, 425 8.20, 467 7.53. So both are worth about 1 ms, in `power` the point lights 2.6 ms. New script `lights_in_view.py` lists for every view which lamps reach into it |
| 04:28 | Editor target built with the 14 fixes of the C++ review and the sounds. `power`, `seam`, `drain` 0 failures with the new lamp light (flatter, nothing close burns out). **The dead end of the town that rises is gone**: quit during the ride, load, the gate is open and the town comes back by itself (`strata_save_ride`, 0 failures). Two tests were wrong and not the game: the fall off the cradle leads to its own fall zone, and the town goes down again behind the player. Round `R62` runs: the whole map with everything of the last hour |
| 04:45 | **Whole map built again in 8 minutes, 27 scripts, 0 problems**, now with the first room and the crane hall reworked, the sea below the lake, the way over the roofs of `dawn`, colored houses in `rise` and all sound changes. First walks of it: `cell`, `rim`, `power` 0 failures. **Search for dead ends** (`Saved/Agents/dead_ends/report.md`, 42,169 states): none. Three weak spots fixed in the source, not built yet: a cradle that hung half way after quitting, no way back from the lobby to the levers of `crane`, a train that stayed away from who walks back after the end |
| 04:58 | **The way over the roofs of `dawn` walks at the first try** (432 m, 0 failures): eight roofs, an attic full of kites, the crane lays the plate into the bridge. The sea below the lake (`basin`) looks as hoped: water that falls out of the lake, everything mirrored, a lane of lamps. One failure so far in `R62`: a fall from the new quay led to the pier behind it, the border of the two zones lies farther out now. View through the slit in the first corridor gets three layers of depth. To do: far houses beside `mist` whose undersides one sees from the roofs |
| 05:08 | **`R62`: all 22 places with both pawns, 44 walks, 1 failure** (the fall in `cistern`, corrected). Main way 119.9 minutes by the estimate. Backup `strata4_stage9`. In work by agents: a cable car from the roof of `stacks` home to the roofs of `dawn` (L7), a part of `builders` where the player places blocks, a comfort check by numbers |
| 05:22 | **Comfort check of everything that moves** (by numbers, `Saved/Agents/comfort/report.md`). Fixed: the call button of the long lift was behind a wall, so sending the lift down empty locked the player out; lamps and pipes passed the head at 4 m/s in `rise` and `crane`; lifts now drive the first and last 2.3 m slowly; the 60 m block in `builders` passed the ride too fast (its slow part was in the wrong unit); falls after a jump off a rising lift were up to 1.3 s too long; the vignette also works on rides now, for those who chose it. Left for the headset: wheel (15 degrees per second) and shadows of fan 3 |
| 05:18 | All six loops walk with both pawns, 14 walks, 0 failures (`R62_L*`). `Tools/summarize_playtest.py` knows the new world: minutes per place against the estimate, where somebody stood for long, several files as one playthrough |
| 05:27 | **Fresh judge, round 6, all 22 places: 7.0 on average** (blinds 9, descent and stacks 8, lowest builders 5.5). Its best ten changes go to agents: own light for `chain`, bright site in `builders`, light behind the machines in `rim` and `crane`, then the ceiling over `dawn` and `mist` and the drained hall in `drain` |
| 05:27 | Railings get a form per stratum (`RAILS` in `place_lib.py`: heavy iron, sheet metal, sagging ropes, crossed bars, two tubes, broad hand rail), same height and same invisible wall. The window of `board` shows the growing tower in a dusk now, its third view was the same blue as the first two. Both from the judge |
| 05:31 | **A first-time player (agent, pictures only, then compared with the route) found 15 spots where one gets lost** (`Saved/Agents/first_player.md`). Fixed: railing and no line of light at the gap in `line` that looks jumpable; the way back in `spiral` and `fans` has cold lamps, the way on a warm one; the lamp in the silo of `drain` hangs behind the chain; the valve wheel in `cistern` that cannot be turned lies on the floor; a warm lamp rises out of the lake first; the missing bridge in `wheel` has lines of light; the lift in `weights` opens later than the door. Rest with the agents of the places |
| 05:36 | **Seventh loop as source: a cable car from the roof of `stacks` home to the roofs of `dawn`** (391 m, 84 s), with a new kind of line that waits until it is called (`bOnCall`, `SlowParts` in `StratumCarrierLine`). Goes into the build `U65` together with railings, comfort and player's fixes: 17 places |
| 05:43 | **`spiral` gets its own color** (chalk and dust, was turquoise like the places around it), `wheel` a niche with a goods lift that still runs at the stairs up, new shared parts `p.stand()` (steel stand under controls instead of pale blocks) and `p.duct()` (cable ducts in empty floors: `blinds`, `ring`), collars at the pillars in `drain`, air in front of the pillars behind the planet |
| 05:53 | **Stereo benchmark of the whole world, 153 views (`B62`):** average 6.8 ms, only two above the own limit of 9 ms: `403_FirstView` 9.34 (in work) and `649_RingEnd` 9.08. The new water without end (`basin`) and the roofs of `dawn` are below 8.4 |
| 06:03 | **`builders`: the player builds now.** A gap of 11 m is closed with three stones and a crane that two chains and a lever move (new C++ class `StratumBlockCrane`, 192 states checked, always solvable). Then a house comes down over the stones and one walks through it (`StratumCarefulMover` waits while somebody is below). In the build `U66` together with everything since `R62`: 18 places. `U65` stopped at a name used twice, from now on nothing is walked if a place wasn't built |
| 06:11 | **The shaft gets three looks of its own (agent, as source):** `rim` brown, rusty and patched with a water line in the tank, `power` cool grey with copper bars and insulators, `crane` ochre halls with red machines. Openings with pale mist and low lamps behind the machines, controls on pipe posts with conduits, 27 instead of 39 lights in view 403. Next round `U67`. An agent makes own walls for the strata below, because the same pattern of plates is in eight places |
| 06:38 | U66: 18 places and all seven loops walked with both pawns. The ropeway (L7) runs, 391 m over the mist and back. The new crane part in builders is the best the place ever had. Two findings, both fixed in source: the automatic player jumped past the first stone instead of stepping on it, and one loop test did not wait for the loading of the shaft. New for U67: ceilings over dawn and mist, own light in chain, a closing hole in seam, own looks of rim, power and crane, own walls in the cisterns, dark iron for the control stands, ragged silhouettes in the slit of cell |
| 07:21 | U67: 19 places built with 0 problems. rim, power and crane have looks of their own (rust, cool grey, red machines), the cisterns cast walls with drain holes and waterlines, the works riveted sheets with braces. The slit in cell shows ragged towers. Found by an agent that worked out the order of all kits: build_kit_ring.py could not run anymore, repaired. New: Tools/build_kits.sh and Tools/kit_order.py build and check everything from nothing. Sounds for the crane, the house, the ropeway, the closing hole and the fire below chain, and six comfort fixes, come with U68 |
| 07:34 | U67: 38 walks, 0 failures. First view 8.65 ms (was 9.34), end of the ring 8.58, so no known view is above 9 ms. GameDefaultMap is L_Strata now: all places walked, all wishes in, faster than the limit. U68, the last round, adds: slabs for the walls at the planet, the new yard of line, sounds and comfort fixes. The user is awake: no new parts after this one. docs/HEADSET_CHECK.md: checklist, first part without spoilers |
| 07:58 | U68: 5 kits and 12 places built with 0 problems, 24 walks with both pawns 0 failures. line 504 m and 9.2 minutes instead of 13.9 planned, the whole world 122.9 minutes by the formula. Pictures of all changed places looked at. Now the last round: loops, whole way flat and VR, ending, saves, menu, package, all views |
| 08:04 | U68 loops: 16 walks, 0 failures, also L4_Back. Backup strata4_final_a. T64 (whole way, ending, saves, menu, wandering) and the package are running, then B68 with all views. 156 python processes that agents had left behind were stopped by id |
| 08:10 | The ending walk (0 failures, both pawns) showed a warning: M_Hoist_Wheel had no flag for instanced meshes, so one wheel would be grey in the packaged game. Round stopped after 4 minutes, material fixed, no other material has it in any log. U69 builds it, then T64, package and B68 as planned |
| 08:28 | Package built (84 s, 0 errors). Save test dawn failed after loading: the cage is on the roof already, a player calls it with the button below, the test did not. make_save_tests.py does it now, 0 failures. The game itself was right |
| 08:43 | Packaged game: starts in L_Strata by itself, cell, power (VR), line and blinds (VR) walked in it with 0 failures, looks the same, no missing material. Save tests fans and blinds: wrong expectation in the test (the lever at the end closes the gates of fans on purpose, the post in blinds sinks back into the floor), corrected in make_save_tests.py, both 0 failures now |
| 09:32 | **Found in the pictures of the whole way (T64), not by any walk: from drain on parts of the world were covered.** After the train ride 23 parts of the planet (thousands of km) were visible that Area_planet wants hidden: Area_line_without_* hides everything not needed during the ride and showed all of it afterwards. AStratumLoadArea now counts how many areas hide a part, it shows only when none does. Single places never have the ride before them, so their pictures were right. Benchmark B68 stopped for this. New debug step dump <name> in the route test lists all visible parts around the player |
| 09:43 | **Fix checked.** Same stretch before and after: list of visible parts identical, pictures right in the editor version, in the package (P70, 0 errors, with VR pawn) and from line to dawn so far. New tool Tools/compare_whole.sh compares a whole run with the single walks. Open and in BACKLOG: water shows the lamps of the train cabin after the ride, one shadow in the stairwell of seam. Not fixed on purpose: no change of the loader after the last test |
| 10:10 | **End of the third run.** With the fix: whole way flat 0 failures (T70, 11,313 m, 5,357 s), its pictures match the single walks in all places, fall tests, 24 save tests and menu test 0 failures. Whole way with the VR pawn only before the fix (T64, 0 failures), after it the train ride and drain in the package. Benchmark B70: 403_FirstView 8.67 ms, 649_RingEnd 8.57. The full benchmark of all views was not repeated after the last changes. Wandering test not run in this round. Package P70 is current |
| 10:59 | **Feedback from the headset: hands felt unconnected when turned, the start was nearly silent.** Hands: the stiff cuff was part of the glove and swung off the sleeve, now cuff and wrist are parts of their own (build_kit_player.py), elbows follow the turn of the hand, arms are posed after controllers and movement, forearms hang on the gloves for the late update. Checked in pictures of nine poses, on a ladder with both pawns and in the package. Start: new Stove_Loop and Chimney_Loop, hum of the lamps, wind behind the first door louder (0.12 to 0.34). Only calculated, not heard: about as loud as the wind behind the door. No benchmark, no level tests, as wished. Package P71 |
| 14:05 | **First whole playthrough by a person, in VR, three sessions, reached the end.** Survey for feedback made. Return point of `Sphere_Hollow` moved onto the ledge (was over a gap), all 46 checkpoints tested, new tool `Tools/run_starts.sh`. `chain` and `blinds` walked with the VR pawn, 0 failures. Package rebuilt, with F9/F11 off in VR |
| 16:55 | One country: all far views of strata 3 to 6 take towers, walls and landmarks from `Tools/Editor/country.py`, `check_country` finds no difference in the map. Stereo 3.5 to 7.3 ms per frame |
| 17:40 | Flicker: walls of `stacks`, water and iron walls drew their sides twice. Marked cells along all three recordings from 3274 to 1493 |
| 18:10 | Sill at the attic of `dawn` could not be crossed above 165 fps, `UStratumMovementComponent`. Stutters come from playing uncooked, `Tools/play.ps1` starts the package |

### Decisions of this run

- **The end card moves to the first door** once L1 is built: `Lever_Ring` sends a lift, the player rides 90 m down to the known balcony and walks home over the bridge that was broken. Whoever stays above has lamps and music as an ending. Easy to undo: `Ending_6` back onto the pier.
- **At most four writing agents**, so the packages follow one after another: P1 (way home), P3, then P2, P4, P5, P6, P7, P8.
- 19:14: Minutes now with `python Tools/strata_minutes.py`. Stages 1 and 2 are 40 minutes by the formula (49 planned), the automatic player needs 27. For the old world both gave the same, so the formula may be too kind to rides and puzzles. Until a person has played it, the honest answer is "30 to 40". Stage 1 gets about 400 m more.
- 19:14: `Door_Loop` in `board` stays shut for now. The way from there back to the long lift would be 157 m of corridor for little. Later, if there is a good idea for it.
- 19:14: The strength of the own lamp follows what it lights (`UpdateLamp`), handling and reach stay as they are.

- 18:36: `Tools/run_strata.sh` keeps the end card closed (`-StratumNoEnding`), `ENDING=1` lets it open. While the long lift goes down, the upper shaft stays loaded, because its first opening looks up to the pillar.

- 18:08: Movers can have a third stop. The automatic player walks over deep edges instead of jumping. The scenery of the ring belongs to `place_shaft.py`. All windows open on the second monitor. **The benchmark of stage 1 is still open.**

- **A place is a data layer.** Scenery of a place lies in its own runtime data layer and is really unloaded. Mechanisms are always loaded, because their state is the game. So saves work everywhere, and places may lie above each other (the grid of World Partition is flat).
- **One actor for fog and light** (`AStratumAtmosphere`), blended between boxes (`AStratumMood`), because the engine draws only one height fog.
- **Scripts of places are called** `place_<name>.py`, because `build_shaft.py` and `build_weights.py` exist already.
- **`L_Try` is a test map** of this run. It goes to `Saved/trash/` with its external actors before the user commits.
- **Agents are told in** `Saved/Agents/rules.md` what they may do, and in `Saved/Agents/places.md` how to write a place.

## First run, night of 2026-12-24

- **Start:** 2026-12-23 23:44
- **Nothing new after:** 06:44
- **Hard end:** 07:44

Task: `L_Demo` closer to `WORLD.md`, order of steps as given by the user:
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

**Finish between 08:00 and 09:00**, nothing new after 08:00. Same rules as before. The user on 03:30: the game is one continuous map, places are connected by routes, lifts and the maglev are such routes. The user on 03:2x: be creative and add more to the game, and the planet has to be at least 8,000 km across (it was 8.8 km).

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

