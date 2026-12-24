# World: route

`L_World` is the one continuous map of the game (decided on 2026-12-24). Every place stands at its real position, and lifts and the maglev are routes like any other. `L_Demo` and the test maps stay for comparison and for working on one place alone.

Units are meters, +X is north, +Y is east. The center of the shaft is 0/0.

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

## What the player learns on the way

- **Lift:** the world goes on far below the shaft. The old stops show that there were others.
- **Weights:** some things move by themselves and don't wait. Look first, then step on. The first weight is close to the ground of its hall, the gap between the second and third is above the pit.
- **No power, then power:** the dead lever in the train sends the player away, thick cables lead from the train to the hall.
- **Levers bring light back:** each place has one, and each lights more of the world than the last. The one at the planet lights the most.
- **Far train:** 170 m behind the outpost a train of giant size (`Freight`, 290 m long) stands still in the mist until the lever there starts it. Only to watch.
- **Giant platform:** it comes and goes whether anybody is there or not. Nobody says that it can be ridden.

## What the levers do

After the first VR round nobody could tell what three of the four levers had done. Now each one shows its result where the player stands, within seconds.

| Lever | What happens |
|---|---|
| `Lever_Line` (weights) | Lamps run through the hall (0.4 s), the short lift gets power (1 s), then the train and its station (3 s) and a line of lamps from the hall to the train (7 to 13 s). Before that the station and the train are dark |
| `Lever_Beacons` (outpost) | Lamps along the girders (0.6 s), up two towers (8.6 s). `Freight`, which stands still far away in the mist until then, starts after 5 s, comes past the outpost about 25 s after the lever and goes there and back from then on |
| `Lever_Towers` (planet) | All screens in the hall, row by row (0.7 s), the ceiling lamps (1.6 s), lamps up the towers (3 and 6 s), then the lights of the planet spread over it (7.5 to 29.5 s, `StratumFader` on `Planet`). A platform with half a town on it rises past the balcony about 25 s after the lever (`Carrier`) |

## Rules for new places

- A lever shows its result where the player stands, and what it powers further away gets a line of lamps that leads there.
- Nothing floats. Everything hangs from, stands on or runs along something that can be seen, also lifts, platforms and lamps.
- Nothing clips. Pipes and cables go around doors, and what moves touches nothing on its whole way.
- Every closed room goes into the list in `Tools/Editor/check_leaks.py`.
- A script per place, with its own origin, its own tag in `map_lib.Map(...)` and its own random generator. `build_world.py` runs them and writes the test route.
- What is big and can't be seen from elsewhere gets a tag `Far_<Name>` and an `AStratumLoadArea` with a `Zone`. Today this only hides things, everything stays in memory. Real streaming (as in `L_Streaming`) is needed when the map gets much larger.
- Two places that would be in each other's way are never shown at the same time: `AStratumLoadLock` keeps one of two doors closed. The mist at the upper station and the giant room overlap.
- A sphere before every place where one can fall.

## Trying it

PowerShell, editor closed. `-game -vr` with SteamVR running, or `-game -nohmd -windowed` for flat:

```powershell
& "E:\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" "D:\shinigami\Documents\Unreal Projects\Stratum\Stratum.uproject" /Game/Stratum/Maps/L_World -game -vr -StratumNewGame
```

`-StratumNewGame` begins at the start, without it the last save goes on. Instead of it, `-StratumStart=<sphere>` starts right at a light sphere, with the lamp, and never saves: `Sphere_4` (shortly before the end of the demo), `Sphere_Deep` (below the lift, then the weights), `Sphere_Station` (giant platform and gate), `Sphere_Center` (the planet).

## Build and test

| Command (Git Bash, project root, editor closed) | What it does |
|---|---|
| `Tools/world.sh all` | Builds the whole map, 2 to 3 minutes. `far`: only what comes after the lift. `-NoReflections`: faster |
| `MAP=L_World PARTS="1 2 3 4 5" LIMIT=560 Tools/run_route.sh World Tools/world_route.txt` | Walks all of it with both pawns. 1 and 2: shaft, 3: lift, 4: weights, 5: train, outpost, control center and the whole way back |
| `MAP=L_World PARTS=1 Tools/run_route.sh WorldChecks Tools/world_checks.txt`, and with `PARTS=2 LIMIT=560` and `-StratumStart=Sphere_Station` at the end | Railings, falls and coming back in the places after the demo |
| `MAP=L_World LIMIT=560 Tools/run_route.sh Start4 Tools/world_start_4.txt -StratumStart=Sphere_4` | From the gondola through the shortcut and down the lift, started at `Sphere_4` |
| `MAP=L_World PAWNS=Flat Tools/run_save_check.sh world_save_deep` | Saving below the shaft. `world_save_station`: at the upper station, `world_save_center`: at the planet |
| `Tools/run_scripts.sh check_leaks` | Looks for holes in closed rooms through which one could see out of the map, about a minute |
| `Tools/package.sh`, then `MAP=L_World PARTS=5 Tools/run_packaged.sh Packaged Tools/world_route.txt` | The same in the packaged game. It runs in real time, part 5 takes 12 minutes. `FIXED=1` is faster |
