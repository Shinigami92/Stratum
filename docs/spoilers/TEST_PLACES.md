# Where to test what

> [!CAUTION]
> **Spoilers.** This file gives away places, solutions and the big moments of the game. Play it first.

Two ways to try one thing without playing up to it: the test level, which has every kind of control side by side, and the light spheres of the world, each of which can be a start.

## The test level, `L_Test`

One hall of 50 x 34 m. It is not in the packaged game, the engine plays it from the project. PowerShell, project folder:

```powershell
powershell -ExecutionPolicy Bypass -File Tools\play.ps1 -Test          # in VR, with SteamVR running
powershell -ExecutionPolicy Bypass -File Tools\play.ps1 -Test -Flat    # on the screen
```

It has a save of its own and always starts from the beginning. The hall lies ahead of you:

| Where | What is there | What it is for |
|---|---|---|
| Left, six open rooms | One per stratum, with its surfaces, light and air. In each, from the left: button, wheel, chain, lever that goes both ways, lever that springs back, lever that stays down. What works moves the small light above it | How controls feel, look and sound, and how the strata differ, the dust in the air too. In every second room the chain springs back, in the others it stays down |
| Straight ahead | 50 m between two lines on the floor | The ways to walk with the stick, the dead zone, sprinting |
| Right, first row | Steps of 25 cm, gaps of 1.5, 2.4 and 3 m, a ladder of 4 m, drops of 2.4, 2, 1.1 and 0.5 m. Beside the ladder 6 m down, which is too deep | Jumping, climbing, falling. `Sphere_Course` is where you come back to |
| Right, second row | A door, a lift, a gallery, a platform that goes to and fro by itself, a ladder at the end | Rides, comfort, edges in motion |
| Right, last row | A plate that turns, two buttons that only work together, lamps that come on when somebody walks by, a lamp to take | The view must not turn with the plate. Lamp in the hand while the other one works |

The automatic player goes through all of it in about 4 minutes with both pawns, in 75 seconds with `RENDER=0` before the command (no pictures). Git Bash, project folder, editor closed:

| Command | What it does |
|---|---|
| `Tools/test_level.sh` | Everything: `Controls_1`, `Controls_2`, `Walking`, `Mechanisms` |
| `PAWNS=VR Tools/test_level.sh Walking` | One part, one pawn |
| `Tools/run_menu_test.sh` | The settings menu, also in this level |
| `Tools/test_level.sh build` | Builds the map and the route again after a change in `Tools/Editor/build_test.py` |

A new kind of control or mechanism gets its place in there, together with its lines for the automatic player.

## In the world

`Tools\play.ps1 -Start <sphere>` begins there, as if everything before it had been done, and saves nothing. For the automatic player: `Tools/run_strata.sh <label> <place>`.

| To test | Start at | Place | What is there |
|---|---|---|---|
| Lever, two for one goal | `Sphere_Crane`, `Sphere_Engine` | `crane` | `Lever_Crane` on the gantry, `Lever_Brake` and `Lever_Descent` in the engine hall |
| Lever in a tight, leaning room | `Sphere_Tank` | `rim` | `Lever_Tank`, and a ladder before it |
| Mechanism beside a lever: rack, wheel and a weight that goes up | `Sphere_Dark`, `Sphere_Axle`, `Sphere_Outpost` | `power`, `fans`, `mist`, also in `L_Test`, once per stratum | 13 levers that move something large, `LINKED` in `place_lib.py` |
| Burst of steam | `Sphere_Engine`, `Sphere_Fans` | `crane`, `fans`, also at `Lever_Works` in `L_Test` | `Lever_Brake`, `Lever_Fan_2A`, `AStratumSteamJet`. `LOOPFILE=Tools/steam_views.txt` shows it |
| Water that mirrors its lamps, a lake that drains | `Sphere_Lake`, `Sphere_Tower` | `cistern` | `M_Cistern_Lake`, `Lever_Cisterns`. `LOOPFILE=Tools/looks_views.txt` with `Look_Lake` and `Look_Tower` shows it, `Look_Dawn` and `Look_Void` the beams of light, `Look_Garden` the plants |
| Own lamp, paint that only it shows | `Sphere_Drain` | `drain` | The round room behind the first pipe below the silo. It has no light at all |
| Chain | `Sphere_Loft`, `Sphere_Lake`, `Sphere_Drain` | `crane`, `cistern`, `drain` | `Chain_Loft`, `Chain_Valve_2`, `Chain_Lid` |
| Wheel | `Sphere_Wheel`, `Sphere_Lake`, `Sphere_Center` | `wheel`, `cistern`, `blinds` | `Crank_Bridge`, `Crank_Valve_1`, the two bolts |
| Wheel on something that moves with it | `Sphere_Hub` | `wheel` | the cradle on the outer wall |
| Panel with several buttons | `Sphere_Site` | `builders` | the crane, `AStratumBlockCrane` |
| Covers, what has power and what has not | `Sphere_Board` | `board` | `Lever_A`, `Lever_B`, `Lever_Supply` |
| Ladders | `Sphere_Tank`, `Sphere_Stacks` | `rim`, `stacks` | short, several in a row |
| Water that rises and carries something | `Sphere_Spiral` | `spiral` | `Lever_Float`. Whoever stays behind sinks (`AStratumWaterZone`) and comes back above the water |
| Jumps and coming back after a fall | `Sphere_Rim`, `Sphere_Power`, `Sphere_Weights` | `rim`, `power`, `weights` | the first gap, jumps around a pillar, platforms that move |
| Plates that give way | `Sphere_Fans`, `Sphere_Roofs`, `Sphere_Mist` | `fans`, `dawn`, `mist` | `Fans_Plate` before the jump, `Dawn_Sheet` after it, `Mist_Plate_Loose` between two. `LOOPFILE=Tools/loose_views.txt` shows all three |
| The lamp in the hand | `Sphere_Power`, `Sphere_Seam` | `power`, `seam` | where it is found, and where only it shows the way |
| Long lift, gauge | `Sphere_Engine` | `crane`, `descent` | `Lift_Descent` |
| Platforms that go to and fro | `Sphere_Weights`, `Sphere_Mist` | `weights`, `mist` | weights, the giant platform |
| Carriers on a closed way | `Sphere_Wheel`, `Sphere_Rift` | `wheel`, `builders` | cabins, blocks |
| Cable cars | `Sphere_Chain`, `Sphere_Roof` | `chain`, `stacks` | `Crank_Car`, `Lever_Cable` |
| Scale with two giant weights, plates that levers put on them and take off again | `Sphere_Hollow` | `chain` | `Lever_Scale_1` to `4`, `AStratumBalance` |
| Wind chimes that ring when touched, walked into or used | `Sphere_Hollow`, one ledge back up | `chain` | `Chain_Chimes`, `AStratumChimes` |
| Lamp that goes out in steps, cord of a lamp, control that is dead until another one was used | new game, `Sphere_Ring` | `cell`, also in `L_Test` | `Cell_Home`, `Cell_Cord`, `Cell_Chalk` |
| Lamps that go out one after another | new game | `cell`, seen from the first door | `Shaft_Last`, `AStratumLastLamps` |
| Train | `Sphere_Line`, `Sphere_Rise` | `line`, `rise` | `AStratumMaglev`, both rides |
| Wagons, waiting for each other | `Sphere_Yard` | `line` | `Lever_Wagon_1` to `4` |
| Water | `Sphere_Lake`, `Sphere_Drowned` | `cistern` | the lake that sinks, the flooded hall |
| Things that turn close by | `Sphere_Fans`, `Sphere_Axle` | `fans` | blades, `Lever_Wind` |
| Blinds, music, the planet | `Sphere_Center`, `Sphere_Outside` | `blinds` | `Lever_Blinds`, `Lever_Towers` |
| Far views | `Sphere_Dawn`, `Sphere_Hub`, `Sphere_Drowned` | `dawn`, `wheel`, `cistern` | list in `WORLD_LOOPS.md` |
| Streams of air, falling sand | first door, `Sphere_Wheel`, `Sphere_Lake`, `Sphere_Hollow` | `shaft`, `wheel`, `cistern`, `chain` and other large halls | One comes with `Lever_Car`, all others are always there |
| Many small lamps that come on | `Sphere_Dark`, `Sphere_Ring` | `power`, `ring` | `Lever_Power`, `Lever_Ring` |
| The end, the card | `Sphere_Ring` | `ring` | `Lift_Home`, home |

What to look at in each place with the headset on is in `HEADSET_SPOTS.md`.
