# Demo: progress of the unattended run

> [!CAUTION]
> **Spoilers.** This file gives away places, solutions and the big moments of the game. Play it first.

- **Start:** 2026-12-23 17:40
- **Nothing new after:** 20:10
- **Hard end:** 20:40

## Finished steps

1. **Route sketch and limits** (17:50): `DEMO_ROUTE.md`, `Source/Stratum/Player/StratumLimits.h`.
2. **Map `L_Demo`** (18:15): `Tools/Editor/build_demo.py`. The first walk with simple shapes ran to the end with 14 findings. They were fixed and checked with the real jumps and the ladder instead of the simple shapes.
3. **Jump, ladder, spheres, saving, controls, shortcut** (18:15): the whole route runs with both pawns without failures. `Tools/demo_checks.txt` tests what must not be possible (closed doors, railings, teleporting over gaps, no way back), falls and respawn. `Tools/run_save_check.sh` tests saving and loading. `Tools/shaft_checks.txt` tests that `L_Shaft` still works.
4. **Jumping part, point of no return, reveal** (18:20): pictures of all 43 places looked at. Stereo, 12 views: 5.4 to 9.0 ms on average.

5. **Sound and playtest tracking** (18:50): 41 generated sounds, placed in `Tools/Editor/demo_details.py`. Recorded and measured in the running game with `Tools/run_sound_check.sh`. The wind at the start door grows by about 20 dB from closed to open. Two fixes came from it: sounds from the side played in one ear only, and the first corridor was completely silent. `Tools/summarize_playtest.py` reads a real file.
6. **Reflections, bevels, particles, traces of people** (18:30): pictures looked at.
7. **Player body and settings menu** (18:35): menu test with both pawns, pictures of the body on flat and in VR. Stereo after steps 6 and 7 together, 13 views: 5.3 to 8.7 ms on average.

Asked for during the run: **z-fighting**. `Tools/Editor/coplanar.py` finds faces in one plane while the map is built and moves the smaller one by 6 mm or more (379 faces, none left). `Tools/find_flicker.py` compares pictures of the whole route and found none. The same check does find it in a control map built with the overlaps left in.

## Final round

On the finished map and code, 18:57 to 19:35. All with 0 failures.

| Test | Result |
|---|---|
| Whole route, flat and VR pawn, 60 fps | 1.1 km, z -45 to 105 m |
| Whole route at 40 fps (both pawns) and 144 fps (flat) | No difference in what can be jumped or climbed |
| What must not be possible, falls, respawn (`demo_checks.txt`) | Both pawns |
| Save, quit, load | Both pawns |
| Settings menu | Both pawns |
| `L_Shaft` with the new kit and code | Both pawns |
| Stereo, `L_Demo`, 13 views | 5.3 to 8.7 ms on average, slowest 1% at most 10.4 ms |
| Stereo, `L_Shaft`, 9 views | 5.0 to 9.7 ms on average, slowest 1% at most 11.3 ms |
| Z-fighting pictures, 37 places | None. The marked places are lamps, light spheres and drops |
| Pictures of all 43 places | Looked at, nothing broken |
| Packaged build (19:33) | Builds and starts. 15 pictures look the same as in the editor, menu test with both pawns. No whole playthrough, see `BACKLOG.md` |

The VR pawn was tested without a headset: simulated input, no tracked hands.

## First playtest on flat (2026-12-23, 19:59)

8:28 min, 1383 m, 3 falls, no errors in the log, 2.7 ms per frame. The end of the route was reached after 6:36.

| Found | Done |
|---|---|
| Distant walls were noisy | Full resolution, 4x MSAA on flat, relief flattened in the distance. Measured noise 1.16 to 0.48 |
| Nothing said that the demo was over | End card with time, falls, "Keep exploring", "Start over" and "Quit" |
| Z-fighting | 128 of 251 views on the played path to 6 |
| The flashlight was there without a reason | It is found on the chair in the power station |
| No sprint on the keyboard | Left Shift, gamepad and VR: press the left stick. Hold or tap. "Controls" page in the menu |
| No arms when looking down | Flat always shows the body, arms swing and hold rungs |
| Fall beside the first bridge (from the log) | Wrongly taken for a mistake: the player jumped on purpose to test the light spheres. Railings were added there, at the ring, the lobby, the gallery and beside the stairs. Which of them go again is in `BACKLOG.md` |

Checked again with 0 failures: whole route and `demo_checks.txt` with both pawns, saving, menu, `L_Shaft`, sound. Saves from before are ignored, so the demo starts from the beginning.

## First playtest in VR (2026-12-23, 22:27)

7:52 min, 805 m, 0 falls, 19 jumps, all four light spheres, end card reached after 7:23. No errors from the game in the log. The visible body was on.

- **Good:** no noisy walls, no z-fighting, jumping, sprinting, ladder, taking the lamp. The light spheres are a favorite: how they wake up, their sound and light. Keep them as they are.
- **Buttons on the Steam Frame** are in the wrong places, see `BACKLOG.md`.
- **Time:** corridor 1:00 as planned. Jumping part 0:19 instead of 1:00. The point of no return took 1:02 instead of 0:12, because of the search for the lamp button. The way to the lobby and back was skipped.
- **Frames:** 90 per second. SteamVR counted 236 dropped of 42,255. Most of them came in short stalls of about 40 ms every 10 seconds, which are not from the game: they also happen with the game closed, at the same moment as `nvidia_gpu_exporter.exe` reads the GPU. Not proven yet: play once with it stopped and compare.

## How to work on it

Git Bash, project root, editor closed:

| Command | What it does |
|---|---|
| `Tools/build.sh` | Compiles the editor target, prints errors |
| `Tools/run_scripts.sh build_kit_demo+build_demo` | Builds new meshes and the map headless. Independent scripts can run at the same time |
| `Tools/run_route.sh <label>` | Plays the whole route with the flat and the VR pawn at the same time. Reports and pictures in `Saved/RouteTests` |
| `Tools/run_route.sh Check Tools/demo_checks.txt` | What must not be possible, falls, respawn, VR teleport |
| `PAWNS=Flat Tools/run_route.sh Flicker Tools/demo_route.txt -StratumRouteFlicker`, then `python Tools/find_flicker.py Saved/RouteTests/Flicker_Flat_1 Saved/RouteTests/Flicker_Flat_2` | Looks for z-fighting |
| `Tools/run_save_check.sh`, `Tools/run_sound_check.sh` | Saving and loading. Loudness at 14 places |
| `powershell Tools/run_benchmark.ps1 -Option A -View Stereo -Map L_Demo` | GPU times. Nothing else may run at the same time |

## Decisions

- **No open editor and no unreal-mcp.** Everything runs headless with time limits, so nothing can hang the run.
- **Automatic player in C++** (`StratumRouteTest`), which presses the same input actions as a person. The waypoints come from the map script.
- **Jump:** 0.7 m high, 3.4 m far. At 0.9 m the test could land on the 1.1 m railings and get over them.
- **The gate is east of the pillar** (y 20 to 50 m), otherwise the pillar hides it from the start door.
- **The shortcut is a gondola** across the whole shaft (6 m/s, 35 s) instead of a second lift. It shows the whole route from above on the way back.
- **The exit of the power station opens only with the lever.** So nobody can reach the lift from below without power.
- **Gamepad:** jump is the right face button, because the bottom one already interacts.
- **Actors are found by label and updated.** `build_demo.py` removes only actors it made itself in `L_Demo` and no longer needs.

## Open problems

- VR, ladder from the top: the player is turned by 180 degrees during the black blink. Check in the headset.
- VR body: arms could not be tested without tracked controllers. In the pictures, looking down steeper than about 80 degrees shows the inside of the chest. Off by default.
- The settings menu was tested with stick and keyboard input. Mouse, gamepad buttons and pointing with a VR hand were not.
- `L_Demo_BuiltData.uasset` (30 MB) holds the reflections and is written again by every map build. `-DemoNoReflections` skips it while trying things out.
- The mannequin comes from the UE template and is only a stand-in.

## Headset test

Done once on 2026-12-23. About 20 minutes. Stop at any time if it feels bad, and note where. Controls: left stick walks, right stick turns, right A jumps, pressing the left stick sprints, right B switches the lamp once it is found (on the Steam Frame B, X or Y), trigger or grip uses things and holds rungs, the left menu button opens the settings (View on the Steam Frame). Teleport and snap turning are only in the menu.

1. **Start door.** Stand in the corridor, listen, then press the button right of the door. Does the wind come from the door and grow with the gap?
2. **Menu.** Open it here and once on the moving lift. Is it sharp, at a good height, does it stay in place? Point with a hand, then use only the stick. Change a value, close it, open it again.
3. **Practice gap** on the ledge to the right, 2 m wide. Jump it with A. Too floaty, too short, any discomfort? Then switch to teleport and try the same gap.
4. **First light sphere** next to the door. Does it feel like a checkpoint? Do the lamps along the ledge come on one after the other?
5. **Drops, first bridge, ring, stairs.** Do depth and height feel real? Do the drops of water help? Look at the far walls while turning your head: calm, or do they glitter? Sprint along the bridge: comfortable?
6. **Ladder.** Climb hand over hand to the top, go back down once, let go once in the middle. Is the last step onto the ledge smooth? From the top: is the turn during the blink confusing?
7. **Jumping part.** Fall on purpose once. Is the fade fine, do you know where you are afterwards?
8. **Lever and lamp.** Pull the lever down. Can you see and hear the shaft wake up? Do you notice the lamp on the chair? Take it with the trigger, switch it with B.
9. **Point of no return.** Is it clear before the drop that there is no way back?
10. **Lift and reveal.** Does the closed shaft feel tight, does the opening surprise you? Any stutter when it opens?
11. **Gondola and shortcut.** Is the long ride comfortable? Do you recognize the door from the start? A few seconds after stepping out of it the end card opens. Does it come at the right moment, can you read it, does "Keep exploring" close it?
12. **Body.** Turn "Visible body" on in the menu. Look at hands, elbows and feet, walk, climb. Better with or without it?
13. **Save.** Quit after a sphere, start again. Are you at the sphere, with doors and lights as you left them?

Afterwards: `python Tools/summarize_playtest.py` shows the time per zone and the falls.

## Next step

`BACKLOG.md`. The world around the route changed a lot in the night of 2026-12-24, see `WORLD_PROGRESS.md`.
