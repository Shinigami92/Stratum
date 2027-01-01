# World: route

> [!CAUTION]
> **Spoilers.** This file gives away places, solutions and the big moments of the game. Play it first.

`L_Strata` is the world of the game since 2026-12-25: one continuous map, about 2 hours (123 minutes in the first playthrough), 22 places in six strata. The reasons are in `WORLD_PLAN.md`, the ways back and the far views in `WORLD_LOOPS.md`, how it was built in `WORLD_PROGRESS.md`. The first world, `L_World` (about 17 minutes), stays for comparison, see the end of this file.

Units are meters in the map, +X is north, +Y is east. The middle of the shaft is 0/0, the first door is at -100/5/0.

| | Place | Entrance (x / y / z) | What it is, and what the player does | Light spheres |
|---|---|---|---|---|
| **1** | `cell` | begins about 90 m behind the first door | A round room somebody lives in, whose lamp goes out, a corridor full of chalk strokes, a model of the shaft built of scrap, the first door: the last lamps of the shaft go out | |
| | `rim` | -100 / 5 / 0 | Ledges around the shaft, the first gap, a ladder, `Lever_Tank` inside a leaning tank. The dark ring is seen for the first time | `Rim` `Tank` `Break` (`Balcony` `Gangway` `Pier` only on the way home) |
| | `power` | -15 / 52 / -24 | Jumps around the pillar, the own lamp, `Lever_Power`: lamps go on up to the ring. The ring lights up for a breath and goes out again, it stays dark until the end | `Power` `Dark` |
| | `crane` | -10 / -30 / -40 | A gantry carries the player along the wall, `Lever_Brake` and `Lever_Crane` for one goal, `Lever_Descent` | `Crane` `Engine` `Loft` |
| | `descent` | -112 / -40 / -48 | The long lift, 452 m, with four openings and views into the depth | `Deep` |
| **2** | `weights` | -126 / -40 / -500 | Weights that move by themselves, `Lever_Weights` stops them | `Pit` `Weights` |
| | `wheel` | -146 / 28 / -468 | `Crank_Wheel` starts a wheel of 50 m, its cabins carry the player up, a cradle wound by hand goes along the outer wall | `Wheel` `Hub` `Lookout` |
| | `board` | -146 / 102 / -430 | What has power and what has not: `Lever_A`, `Lever_B`, `Lever_Supply`. The shutter in front of the endless space opens | `Leaning` `Board` `Supply` |
| | `line` | -116 / 220 / -452 | Wagons are moved until they are a way, then a train over 10 km, past a lit tower and over a bridge | `Yard` `Line` |
| **3** | `drain` | 9414 / 220 / -452 | Inside a pipe, a room that needs the own lamp, a crack with a view, a chain to pull | `Drain` |
| | `cistern` | 9644 / 260 / -464 | A lake is drained (`Crank_Valve_1`, `Chain_Valve_2`, `Lever_Plug`), below it is the way. A ledge under it shows where the water went: a flooded hall without end (`basin`, scenery) | `Lake` `Tower` `Drowned` |
| | `spiral` | 9714 / 198 / -512 | A float that rises with the water, platforms past the gaps | `Spiral` |
| | `fans` | 9714 / 142 / -476 | A blade as a bridge, `Lever_Wind` starts the wind | `Fans` `Axle` |
| **4** | `seam` | 9714 / -68 / -472 | Tight and grown together, paint that answers only the own lamp | `Seam` `Hum` `Plug` |
| | `builders` | 9774 / -258 / -452 | A crack that is being closed. One rides on the blocks, sets the last stones of a way with the crane, and a whole house is put beside it | `Rift` `Yard_2` `Site` |
| | `dawn` | 9944 / -298 / -382 | Out of the layer: the first horizon. The bridge onwards has a gap, so down and over eight roofs, through an attic full of kites, to `Lever_Plate`: the crane lays the roof plate into the gap | `Dawn` `Roofs` |
| **5** | `mist` | 9944 / -418 / -347 | A giant platform between docks, `Lever_Beacons`, a train that leaves for good | `Mist` `Outpost` |
| | `stacks` | 10074 / -678 / -347 | A mountain of cells. Lamps notice the player, `Lever_Column` moves a whole column | `Stacks` `Roof` |
| | `chain` | 10334 / -678 / -302 | Two cable cars, started by hand, a hollow tower in between, in it a weight that opens the way | `Chain` `Hollow` |
| **6** | `blinds` | 10764 / -678 / -282 | The hall in front of the planet. `Lever_Blinds`, then `Lever_Towers` wakes everything up | `Center` `Outside` |
| | `rise` | 10856 / -678 / -282 | Half a town rises and carries the player 390 m up, then a train back | `Rise` |
| | `ring` | the ring in the shaft, 90 m above the first door | `Crank_Ring`, `Lever_Ring`: the lamps of the first hour finish their way. Down with `Lift_Home` and home, through the first door to the first room | `Ring` |

Exact positions are in `Tools/Editor/strata.py`.

## Ways back

| | Way | Opens with |
|---|---|---|
| L1 | From the ring down to the balcony of `rim`, over the mended bridge through the first door. A stroke on the wall (`Cell_Chalk`), then the cord of the lamp (`Cell_Cord`), then the end card | `Lever_Ring`, on the way |
| L2 | A window high above stage 5: the own trail of lamps, the cars, the outpost from above | on the way in `rise` |
| L3 | From the top of the spiral to the first ledge of the lake | `Button_Lake` |
| L4 | From `board` to the foot of the shaft, 485 m below the first door, and up with the long lift and the short lift to the first ledge | `Lever_Supply` |
| L5 | From `fans` through the flap into the pipe of `drain`, and with the train back to the works | `Lever_Wind` |
| L6 | From the outer wall through a window, down a slanted rope into the hall of the counterweights | `Lever_Outside`, first half on the way |
| L7 | From the roof of `stacks` with a cable car over the mist to the roofs of `dawn`, 391 m, and back whenever one likes | `Lever_Cable` |
| | Short lift from the lobby of the long lift to the first ledge, `Weight_Lift`, a second round through the hall of the wheel, stairs in the lake | their own controls |

## What every control does

A control answers at once with something small and with something big that can be seen from where the player stands. Lamps that go on one after another are the reward in `power`, `stacks` and `ring` only.

| Control | What happens |
|---|---|
| `Lever_Power` | Lamps up the shaft, then all around the ring, but there they only hold 2.4 s: the line up there is dead |
| `Lever_Descent` | The long lift comes |
| `Lever_Weights` | The pounding stops, a rope starts to pull the wheel |
| `Crank_Wheel` | The wheel gets its first push, a chain tightens, then the hall moves |
| `Lever_Supply` | The shutter in front of the endless space opens, the yard has power, the door to the foot of the shaft opens |
| `Lever_Wagon_1` | A wagon with a garden rolls on, a home opens in the row. From there one walks inside |
| `Lever_Wagon_2` | The row moves, the crane above comes along with the wagon that hangs on it |
| `Lever_Wagon_3` | The row rolls out of the hall and pushes a wagon that leans over the depth |
| `Lever_Wagon_4` | Opened by 1 and 3. The row rolls back with the player, a train falls into the haze, the bridge to the exit comes down |
| `Lever_Plug` | The lake sinks, its lamps are still burning below |
| `Lever_Wind` | The third fan starts, wind for the whole stratum, the flap in the pipe opens |
| `Lever_Plate` | The crane over the first horizon lifts the last roof plate, turns and lays it into the broken bridge |
| `Lever_Beacons` | The line on the horizon wakes up, the giant train leaves for good, at the horizon the building goes on. After 15 s the lamps along the girder come on, from the outpost towards the docks, and the same row on the desk |
| `Lever_House` | Not needed to go on. In the flat of the unfinished house in `mist`, up with `Mist_Hoist`: the floors light up one after another down to the closed door of the front, and that opens. Behind it a small train goes round a town of blocks and lamps come on along its line, the large one in small. The house stays lit and can be seen again from the last roof |
| `Lever_Column` | A column of cells moves and becomes a stair |
| `Lever_Scale_1` to `Lever_Scale_4` | Each lets one plate down onto a giant weight in the hollow tower, or takes it up again. The weights hang on one rope, half of the bridge hangs on the right one. Way over the bridge: 2 and 4 down, or 1, 3 and 4 |
| `Lever_Cable` | Lamps at both ends of the ropeway, the hut on the roof of `dawn` opens, both cars go |
| `Button_Site_On`, `Button_Site_Back`, `Button_Site_Hook` | The crane goes on by one step, back by one step, and lowers what hangs on it or takes it up. Every order works. With the way built, a house of four storeys comes down beside it |
| `Lever_Blinds`, `Lever_Towers` | The view opens. Then the hall, the towers, the lights of the planet, and a town rises |
| `Lever_Ring` | The lamps reach the ring and run down again through all strata. `Lift_Home` gets power |

## What gives way

Three plates that nothing holds any more, one each in strata 3 to 5 (`AStratumLoosePlate`): `Fans_Plate` lies over the gap of the crossing and goes before one gets there, `Dawn_Sheet` holds until one has landed on it and is off again, `Mist_Plate_Loose` lies between two gaps of the girder. They creak and tremble from 15 m on. The gaps below them are as wide as all the others, so the way on and the way back are the same without them.

## Rules for new places

They are in `WORLD_PLAN.md` ("Rules for every place") and `Saved/Agents/places.md` (how a place is written). In short:

- One script per place (`Tools/Editor/place_<name>.py`), own coordinates, own random generator. It carries its own test route.
- Everything large and still is unloaded with its place (`AStratumLoadArea`, runtime Data Layer). The place before and the one after always are loaded, doors wait for them (`AStratumLoadDoor`).
- What is far away and larger than a place gets a `far_tag` and an area of its own.
- Nothing floats, nothing clips, lamps only through `wall_lamp`, `ceiling_lamp`, `post_lamp`, or `light_row(..., housed=True)` where no wall is behind them.
- One negative scale mirrors an instance. `flush()` in `map_lib.py` gives those an actor of their own, among others they would be drawn inside out.
- A sphere before every place where one can fall. Nobody can be locked out.

## Trying it

PowerShell, project root, editor closed, `$UE` is the folder of the engine. `-game -vr` with SteamVR running, or `-game -nohmd -windowed` for flat:

```powershell
& "$UE\Engine\Binaries\Win64\UnrealEditor.exe" "$PWD\Stratum.uproject" /Game/Stratum/Maps/L_Strata -game -vr -StratumNewGame
```

`-StratumNewGame` begins at the start, without it the last save goes on. Instead of it, `-StratumStart=<sphere>` starts right at a light sphere (`-StratumStart=Sphere_Ring`), as if everything that is needed before it had been used, and never saves.

## Build and test

Git Bash, project root, editor closed.

| Command | What it does |
|---|---|
| `Tools/build_some.sh <label> <kit+kit or -> <place+place>` | Builds meshes, then places, then walks these places with both pawns. Results in `Saved/<label>.txt`, contact sheets in `Saved/Sheets/` |
| `Tools/run_strata.sh <label> <place+place>` | Only walks. `whole`: all of it in one go. `loops L1+L3`: the ways back. `ending`: the end |
| `Tools/run_scripts.sh check_overlap` | Which parts of one place lie inside the box of another, although streaming never shows both |
| `LOOPFILE=Tools/strata_water.txt Tools/run_strata.sh <label> loops all` | Rising water in `spiral`: who stays behind, and who falls in later, comes back above it and looks along the way. |
| `Tools/run_scripts.sh check_things [-Place=mist+dawn]` | Small things that hover, stand on an edge or stand inside each other. The list is in `Saved/Build_check_things.txt`. What hangs on a string or lies tipped over on purpose is listed too, look at the picture first |
| `Tools/run_scripts.sh export_touch`, then `node Tools/find_floating.mjs place <place>` or `meshes [name]` | What touches nothing: things in the level, and parts inside one mesh. Biggest first, in `Saved/Touch`. Ropes, rubble and everything far away are in the list too, so look for what is beside the way |
| `Tools/run_scripts.sh check_no_shadow` | Every mesh that throws no shadow, in `Saved/no_shadow.txt`. About a minute. Look here after a change to `cast_shadow`: what is in the level already keeps every property that its script does not write |
| `Tools/run_scripts.sh check_ghosts [-Place=rim+dawn]` | Things beside the way that one walks through although a body has room there. The list is in `Saved/Build_check_ghosts.txt`. One ray per height, so what only a single ray hits is mostly the edge of something small: leave it. |
| `Tools/compare_pictures.sh <before> <after> <sheet.png> [places] [least %]` | Which pictures of two rounds differ most, as pairs on one sheet |
| `Tools/run_scripts.sh set_air` | Gives all moods of the map the dust from `AIR` in `strata.py` after a change there, without building the places again |
| `Tools/test_level.sh` | One of every control and mechanism with both pawns, in a level of their own. That one and where to test what: `TEST_PLACES.md` |
| `Tools/run_menu_test.sh` | Every option of the settings menu with both pawns, about a minute |
| `Tools/run_starts.sh [Sphere+Sphere]` | Starts at every light sphere, as after loading: does the player stand or fall? About 6 minutes for all 46 |
| `LOOPFILE=Tools/hold_checks.txt PAWNS=VR Tools/run_strata.sh <label> loops all -StratumControlShots` | Hands that hold levers, chains, wheels and rungs, the ways to walk with the stick, and the buttons of the crane |
| `LOOPFILE=Tools/country_views.txt PAWNS=Flat Tools/run_strata.sh <label> loops` | A picture towards every landmark from all places that see far. The list is written by `python Tools/Editor/country_views.py` |
| `Tools/run_scripts.sh check_country` | Do all far views show the same things in the same places? |
| `Tools/run_hitches.sh <label> <places>` | Which frames of the packaged game take too long, and why. The first seconds always have some |
| `FPS=240 PAWNS=Flat Tools/run_strata.sh <label> <places>` | The same walk at a high frame rate, some things only go wrong there |
| `Tools/run_scripts.sh check_coplanar -Fighters=<label>` | Which two surfaces flicker where `check_views.sh <label>` marked something |
| `Tools/run_scripts.sh check_lods [-Meshes=SM_A+SM_B]` | The same within single meshes, with all their versions for the distance |
| `python Tools/Editor/check_names.py` | Loop variables that overwrite a function or a constant in the scripts |
| `Tools/run_stray.sh <label> <places or all>` | A player who does everything wrong: runs, jumps and uses at random |
| `Tools/compare_whole.sh <whole label> <single label>` | Compares the pictures of a flat `whole` run with those of the single walks by brightness. **Do this after every whole run, no agent or test does it by itself:** walks only notice collision, and a single walk never has the places before it. The lamp in the hand makes `crane` to `board` brighter, that is right |
| `MAP=L_Strata PAWNS=VR PARTS=0 Tools/run_route.sh Hands Tools/hands_poses.txt -StratumBodyInVR` | Ten pictures of gloves, arms and legs with the wrist bent and rolled in every direction, in `Saved/RouteTests/Hands_VR_0` |
| `python Tools/strata_minutes.py` | How long it takes, from the meters and rides of the last walks |
| `Tools/check_views.sh` | Looks for flicker, holes and noise in fixed views |
| `Tools/backup_step.sh <name>` | Copies scripts, code, docs and content to `Saved/DemoBackups/` |
| `Tools/run_scripts.sh build_reflections` | Bakes the reflections again. Needed once after cloning, git does not keep `*_BuiltData` |
| `python Tools/repo_size.py` | How large the repository is on GitHub and what the next commit adds. Runs before every push |

### Everything from nothing

Git Bash, project root, editor closed. Only needed when `Content/Stratum` is empty or shared code of the kits (`kit_lib.py`, `round_lib.py`, `wall_lib.py`) has changed. Each step needs the ones before it.

| | Command | What it does |
|---|---|---|
| 1 | `Tools/build.sh` | Compiles the editor target, the scripts use its classes |
| 2 | `python Tools/make_sounds.py && python Tools/make_sounds_strata.py && python Tools/make_music.py` | All sounds as files in `Saved/SoundSource`, a few minutes |
| 3 | `Tools/run_scripts.sh create_input` | Input actions and mappings in `Content/Stratum/Input` |
| 4 | `Tools/build_kits.sh` | All kits in the right order: textures, materials, meshes, effects, sounds. 8 runs of the editor, about an hour, longer when no shader was ever compiled. Stops at the first failure and says how to go on: `Tools/build_kits.sh <kit>` |
| 5 | `Tools/strata.sh all` | The map, all places, then the connections between them. About 8 minutes |
| 6 | `Tools/strata.sh shaft` | Only if `Tools/Editor/links/` was empty too: `shaft` keeps the ways of `cell`, `rim`, `power`, `crane` and `ring` free, and those are built after it |
| 7 | `Tools/run_strata.sh All whole` | Walks all of it |

There is no step for lighting: all lights are movable. The reflections are built by `strata_finish.py` at the end of 5 and 6 and are in `L_Strata_BuiltData`.

Results: `Saved/Build_<script>.txt` for every kit and place, `Saved/build_kits.log` and `Saved/strata_build.log` for the last run, whole logs in `Saved/Logs/Rebuild_*.log`.

`python Tools/kit_order.py` checks the order in about 20 seconds without the engine, `python Tools/kit_order.py needs` also lists what every kit needs from which other one. A new kit goes into the list in `Tools/build_kits.sh`, behind all kits it needs.

Not in the list: `build_kit_ferry` (only `L_World`), `build_glow`, `build_haze` and `build_wall_lights` (parts of other kits, for tuning). `build_kit_demo`, `_growth`, `_far`, `_maglev`, `_giant` and `_weights` began with the older maps, but `L_Strata` uses them too.

# The first world, `L_World`

Decided on 2026-12-24. Every place stands at its real position, and lifts and the maglev are routes like any other. `L_Demo` and the test maps stay for comparison and for working on one place alone.

| Order | Place | Where (x / y / z) | How it goes on | Script |
|---|---|---|---|---|
| 1 | Shaft, the 10-minute demo, see `DEMO_ROUTE.md` | 0 / 0 / 0 | Taking the shortcut back to the first ledge (`Button_Shortcut`) gives power to the lift and opens `Door_Down` at the end of that ledge | `build_demo.py` |
| 2 | Long lift down, about 70 s: fast past blank walls, slow at two openings into the shaft. A light on a plate beside the button shows how far it is | -104 / -15 / 1.5 to -450 | A small hall with `Sphere_Deep` | `world_down.py` |
| 3 | Hall of counterweights | -114 / -32 / -450 | The train has no power. Up over three weights that move by themselves, `Lever_Line` 28 m up powers the train, its station and `Weight_Lift`, the short way back. Lamps then lead along the cables to the train | `build_weights.py` |
| 4 | Lower station, maglev, 9.1 km of tunnel | -112 / 13 / -450 | Lever in the cabin | `build_maglev.py` |
| 5 | Upper station, a balcony in the mist, `Sphere_Station` | 8988 / 13 / -450 | `Door_Gate` in the wall | `build_maglev.py` |
| 5b | Not needed to go on: the giant platform, 240 m through the mist, and the outpost with `Lever_Beacons` | 9004 / 22 to 303 / -450 | Back with the platform, it never stops for long | `build_ferry.py` |
| 6 | Corridor, control center in front of the planet, `Sphere_Center`: a hall of 20 x 22 m, four levels of desks that look at a window 14 m wide | 9032 / -8 / -452 | `Lever_Towers` on the balcony wakes everything up, see below. The end card comes 36 s after it, or after 90 s on the balcony without it | `build_giant_room.py` |

The whole way back works too: train, `Lift_Down` up again, first ledge.

### What the player learns on the way

- **Lift:** the world goes on far below the shaft. The old stops show that there were others.
- **Weights:** some things move by themselves and don't wait. Look first, then step on. The first weight is close to the ground of its hall, the gap between the second and third is above the pit.
- **No power, then power:** the dead lever in the train sends the player away, thick cables lead from the train to the hall.
- **Levers bring light back:** each place has one, and each lights more of the world than the last. The one at the planet lights the most.
- **Far train:** 170 m behind the outpost a train of giant size (`Freight`, 290 m long) stands still in the mist until the lever there starts it. Only to watch.
- **Giant platform:** it comes and goes whether anybody is there or not. Nobody says that it can be ridden.

### What the levers do

After the first VR round nobody could tell what three of the four levers had done. Now each one shows its result where the player stands, within seconds.

| Lever | What happens |
|---|---|
| `Lever_Line` (weights) | Lamps run through the hall (0.4 s), the short lift gets power (1 s), then the train and its station (3 s) and a line of lamps from the hall to the train (7 to 13 s). Before that the station and the train are dark |
| `Lever_Beacons` (outpost) | Lamps along the girders (0.6 s), up two towers (8.6 s). `Freight`, which stands still far away in the mist until then, starts after 5 s, comes past the outpost about 25 s after the lever and goes there and back from then on |
| `Lever_Towers` (planet) | All screens in the hall, row by row (0.7 s), the ceiling lamps (1.6 s), lamps up the towers (3 and 6 s), then the lights of the planet spread over it (7.5 to 29.5 s, `StratumFader` on `Planet`). A platform with half a town on it rises past the balcony about 25 s after the lever (`Carrier`) |

### Rules for new places

- A lever shows its result where the player stands, and what it powers further away gets a line of lamps that leads there.
- Nothing floats. Everything hangs from, stands on or runs along something that can be seen, also lifts, platforms and lamps.
- Nothing clips. Pipes and cables go around doors, and what moves touches nothing on its whole way.
- Every closed room goes into the list in `Tools/Editor/check_leaks.py`.
- A script per place, with its own origin, its own tag in `map_lib.Map(...)` and its own random generator. `build_world.py` runs them and writes the test route.
- What is big and can't be seen from elsewhere gets a tag `Far_<Name>` and an `AStratumLoadArea` with a `Zone`. Today this only hides things, everything stays in memory. Real streaming (as in `L_Streaming`) is needed when the map gets much larger.
- Two places that would be in each other's way are never shown at the same time: `AStratumLoadLock` keeps one of two doors closed. The mist at the upper station and the giant room overlap.
- A sphere before every place where one can fall.

### Trying it

PowerShell, project root, editor closed, `$UE` is the folder of the engine. `-game -vr` with SteamVR running, or `-game -nohmd -windowed` for flat:

```powershell
& "$UE\Engine\Binaries\Win64\UnrealEditor.exe" "$PWD\Stratum.uproject" /Game/Stratum/Maps/L_World -game -vr -StratumNewGame
```

`-StratumNewGame` begins at the start, without it the last save goes on. Instead of it, `-StratumStart=<sphere>` starts right at a light sphere, with the lamp, and never saves: `Sphere_4` (shortly before the end of the demo), `Sphere_Deep` (below the lift, then the weights), `Sphere_Station` (giant platform and gate), `Sphere_Center` (the planet).

### Build and test

| Command (Git Bash, project root, editor closed) | What it does |
|---|---|
| `Tools/world.sh all` | Builds the whole map, 2 to 3 minutes. `far`: only what comes after the lift. `-NoReflections`: faster |
| `MAP=L_World PARTS="1 2 3 4 5" LIMIT=560 Tools/run_route.sh World Tools/world_route.txt` | Walks all of it with both pawns. 1 and 2: shaft, 3: lift, 4: weights, 5: train, outpost, control center and the whole way back |
| `MAP=L_World PARTS=1 Tools/run_route.sh WorldChecks Tools/world_checks.txt`, and with `PARTS=2 LIMIT=560` and `-StratumStart=Sphere_Station` at the end | Railings, falls and coming back in the places after the demo |
| `MAP=L_World LIMIT=560 Tools/run_route.sh Start4 Tools/world_start_4.txt -StratumStart=Sphere_4` | From the gondola through the shortcut and down the lift, started at `Sphere_4` |
| `MAP=L_World PAWNS=Flat Tools/run_save_check.sh world_save_deep` | Saving below the shaft. `world_save_station`: at the upper station, `world_save_center`: at the planet |
| `Tools/run_scripts.sh check_leaks` | Looks for holes in closed rooms through which one could see out of the map, about a minute |
| `Tools/run_scripts.sh check_lamps -Place=dawn` | Which lamps are blocked where they stand, and which views lose their light once every lamp throws a shadow (ray tracing), with the lamp and what is in its way. `-Search=<lamp>:<step>` tries places around a lamp without building. All places take two minutes |
| `PAWNS=Flat RESX=960 RESY=540 Tools/run_strata.sh Lamp all -StratumRouteLamp`, then `python Tools/lamp_use.py Lamp` | Takes every picture without and with the lamp of the player and lists how much it changes, so one finds halls that are lit too well |
