# World: loops and far views

> [!CAUTION]
> **Spoilers.** This file gives away places, solutions and the big moments of the game. Play it first.

Ways that open back to known places, and views into the endless structure that builds itself. State of 2026-12-26 for `L_Strata`: seven loops and nine views. The first player noticed the ways back but had no need to take them.

Units are cm in the coordinates of the place, if nothing else is said. "Map" means meters in the map. Exact positions are in the scripts, only the reasons are here.

## 1. Loops

| | Loop | Stages | On the way | Opens with | Scripts | State |
|---|---|---|---|---|---|---|
| L1 | From the ring down to the balcony, home to the first door | 6 to 1 | **yes** | `Lever_Ring` | `ring`, `rim` | 0 failures |
| L2 | Window in the drum hall over the whole of stage 5 | 6 to 5, view | beside | open | `rise` | 0 failures |
| L3 | Top of the spiral to the first ledge of the lake | 3 | beside | `Button_Lake` | `spiral`, `cistern` | 0 failures |
| L4 | Foot of the shaft, 485 m below the first door, and up to it | 2 to 1 | beside | `Lever_Supply` | `descent`, `board` | 0 failures, also from the train back |
| L5 | Trough below the fans, pipe, train | 3, back to the train | beside | `Lever_Wind` | `fans`, `drain` | 0 failures, both halves |
| L6 | Outer wall, window, down into the hall of counterweights | 2 | first half **yes** | `Lever_Outside` | `outside`, `wheel`, `weights` | 0 failures |
| L7 | Ropeway from the roof of `stacks` over the mist to the last roof of `dawn`, and back | 5 to 4 | beside | `Lever_Cable` | `stacks`, `mist`, `dawn` | walked with both pawns (`L7_Cable`) |

None of them lets the player skip a lever. A door that opens from one side only has its control there and a bare plate on the other side, and a row of lamps comes on with the control that opens it.

Smaller ways back inside one place are older: `Lift_Short` with `Door_Short`, the hoist hall in `rim`, `Weight_Lift`, `Wheel_Shortcut`, the loop stair in the lake, the ride of the builders, the third dock in `mist`, the roof of `stacks`, the cars of `chain`, the lowest level of `blinds`, `Lever_Train_B`.

### L1. Down from the ring to the first door

- **Before:** beside the balcony with the chair hangs a dead platform on two rails that go up into the dark. Its button only sounds dead (shot `14b_DeadPlatform` in the route of `rim`).
- **After `Lever_Ring`:** `Lift_Home` gets power after 44 s and comes up to the pier by itself, 90 m. It stops beside the chair.
- **The way home:** the broken bridge is whole. Instead of the three stairs of the plan a gangway leads around the tank. Both wait inside the rock and jump into place with `Ring_Arrival`, so nobody sees them before.
- **End card:** `Ending_6` lies in the first room and counts once the cord of the lamp was pulled, see `REASON.md`. Whoever stays on the pier has the lamps and the music as an ending.
- **Test:** part of the route of `ring`, shots `23_ItComes` to `32_TheRing`.

### L2. Window over stage 5

The hall of the drums ends at a gate of 17 x 11 m, 400 m above everything the player came through. A gangway leads out to the front. What lies out there belongs to `Area_past` and is only shown from in here, but it shows the same things in the same places as the horizon of `dawn`: both take them from `Tools/Editor/country.py`. The trail of lamps on the mountain is a fixed copy that is always lit. Test `L2`, from `Sphere_Rise`.

### L3. Top of the spiral to the lake

The ramp goes on for one more turn behind `Spiral_Door`. `Button_Lake` opens `Door_Lake` beside the first crank. Where there was black water up to the feet, there are 41 m of empty hall. Once the float was used the entrance of the tank stays shut, so this door is the only way between the two. Test `L3`, from `Sphere_Spiral`.

### L4. Foot of the shaft

- **Before:** `Door_Loop` in `board` with a dead row of lamps, seen from all three ledges, and a shut door with cold light under it below the long lift.
- **After `Lever_Supply`:** `Row_Loop` comes on, `Door_Loop` opens. Tunnel, `Door_Foot_Corner`, then a ledge at the wall of the shaft. In the corner lies the piece that is missing in the bridge up there, further on hangs the end of the fishing line. Whoever looks up sees `Row_Foot` come on, lamp after lamp up the pillar. Three stairs and one jump lead to `Door_Foot`, then come the long lift, `Lift_Short` and the first ledge.
- It is a ledge, not a floor. The shaft has no bottom anywhere in the game and must not get one.
- **Tests:** `L4` from `Sphere_Supply`, `L4_Back` from `Sphere_Line` for somebody who comes back from the next stage.

### L5. The flap that one notices

`Lever_Wind` presses a grate open right below its platform (`Fans_Grate_Left`, `Fans_Grate_Right`), `Row_Fans_Back` lights the trough, `Flap_Drain` opens at its other end with `Row_Drain_Back`. In `drain`, `Button_Drain_Steps` brings out steps up to `Line_Door`, and the train waits there with its light on. Tests `L5` from `Sphere_Axle` and `L5_Drain` from `Sphere_Drain`.

### L6. The outside (with V8)

Why here: `weights` and `wheel` are 14 minutes long, had loops only inside their own halls and no view farther than 80 m.

- **Before:** high in the wall of the hall of counterweights is a hole with pale cold light in it, 19 m above the last platform. Nobody gets there.
- **On the way:** the second ledge of the wheel hall has broken off. A round door leads out through the wall, onto the outer face of the structure, in front of the space of V1. `Crank_Outside` winds a cradle 27 m across, with the player on it. On the other side somebody lived in that window. They counted what is built out there, and built a model of the tower that stands in line with the real one.
- **`Lever_Outside`** opens `Door_Outside` back into the wheel hall, behind the break. `Lever_Wheel_Gate` at the top of that hall then gives power to `Weights_Hoist` (until 2026-12-25 it was `Lever_Outside`, and the first player took it for the way on), a platform on a slanted rope down into the hall of counterweights. Until then hoods cover its three buttons (`Weights_Hoist_Cover_0` to `2`): the first guest pressed them again and again. That is the loop: the pounding is over, the weights hang still, and one comes out of the hole one saw from below.
- **Nobody is locked out:** whoever falls off the cradle comes back to the balcony. `Trigger_Cradle_Back` gives the cradle power and brings it there too.
- **Test:** `L6` from `Sphere_Lookout`, the way out is part of the route of `wheel` (shots `14_LedgeGone` to `21_SecondLedge`).

### L7. The ropeway

- **Before:** at the end of the last roof of `dawn` a car hangs on a rope that goes off into the mist, towards the dark mountain. `Button_Cable` only sounds dead. Beside it stands a shut hut with a dark window.
- **`Lever_Cable`** on the roof of `stacks`, 30 m behind `Sphere_Roof`, gives power to everything: lamps at both ends and on the shoulder of the mountain, both cars, and the door of the hut 400 m away. After 8.5 s the cars go.
- **The ride:** 391 m, about 90 s, 6 m/s. Along the hollow with the own trail behind, at 1 to 2 m/s over a mast on the shoulder of the mountain with the cells at arm's length, then the ground is gone. The other car comes up out of the mist and passes, then the docks and the platform from above, the harbor, and the roof one left an hour ago.
- **New there:** the hut, and a ladder to its roof. From up there one sees the plate one has laid, and the way behind it.
- **Who was here:** two people, one at each end. One sent plants down, the other one filled baskets. On the shoulder below the mast stand two stools and a crate with two cups. The power went with a load in both cars.
- **Nobody is stuck:** two cars go against each other, so one hangs at each end, and the control at an end sends both. The lines are `AStratumCarrierLine` with `bOnCall`: on its way a car follows no control, and after loading it stands where it was going to.
- **Slow at the mast:** nothing big beside a rider may move more than about 25 degrees of the view per second, so `SLOW` in `build_kit_cable.py` belongs to the distance of the cells there.
- **Test:** `L7_Cable` from `Sphere_Roof`, there and back. Saving on the way: `strata_save_cable`.

## 2. Far views

| Minute | View | Where | What one sees | Answers a lever |
|---|---|---|---|---|
| 1 | first door | `rim` | the shaft, 200 m | |
| 17 | **V1** second opening of the long lift | `descent`, `deep` | a tower that is being built, 1 km away. `Descent_Machine` passes in front of it | |
| 27 | **V8** outer wall | `outside`, `deep` | the same space from outside, over and under the player, loads pass, a leaf of the wall is built | `Crank_Wheel` starts two more loads |
| 33 | **V2** window in the leaning wall | `board`, `deep` | first a block hangs in front of it (`Board_Load`), then it sinks (`Trigger_Board_Window`) | `Lever_Supply` |
| 34 | **V3** foot of the shaft, with L4 | `descent` | 485 m straight up | the lamps of `power`, later of the ring |
| 41 | bridge of the train | `line` | 720 m over a space without end on both sides | |
| 45 | **V4** crack in the pipe | `drain` | there is no bottom: another layer far below, `Drain_Far_Tower` | |
| 55 | **V9** where the lake went | ledge between `cistern` and `spiral`, `basin` | the underside of the lake on thick pillars, its water still falling, below it a flooded hall until the mist takes it. Everything stands on its own reflection. A gantry sets a pillar out of five pieces and begins anew | `Chain_Basin`: lamps along a lane through the water, out to a tower |
| 65 | **V5** window beside the third fan | `fans` | six shutters turn or tear out, behind them `Fans_Far_Wall` grows | `Lever_Wind` |
| 72, 77 | slit, end of the crack | `seam`, `builders` | blocks pass, blocks are placed | |
| 79 to 97 | **V6** horizon | `dawn`, `mist`, `stacks`, `chain` | two towers grow 3 km away, `Horizon_Load` goes down 400 m | `Lever_Beacons` |
| 105 | **V7** same as L2 | `rise` | where one came from | |
| 113 | the ring | `ring` | the whole shaft, lit | `Lever_Ring` |

V1, V2 and V8 look into one place, `deep`. It is scenery: no zones of its own, it is loaded through `keep` in `strata.py`. `outside` works the same way and is only loaded with `weights`, `wheel` and `board`, never with the shaft.

### Landmarks

Since 2026-12-25 the far views of strata 3 to 6 show one country. Everything large has one place in the map (`Tools/Editor/country.py`), whoever sees two of these knows where they are:

| Name | Where, meters of the map | What one recognizes | Seen from |
|---|---|---|---|
| `lamps` | 8365 / -86 | a line of cold lamps from top to bottom, one lamp goes up and down | train, `fans`, `dawn`, `mist`, `stacks`, `chain`, `rise` |
| `lit` | 9085 / 252 | warm windows, two shafts, and between them the bridge on which the first train still drives | the same |
| growing wall | 9114 / -58 | machines build it, course on course, beside `lit` | train, `fans` |
| `grows`, `hangs` | 7444 / -1948, 7554 / -638 | machines build a tower upwards, another one downwards | `dawn` to `chain`, `rise` |
| `gate` | 10430 / -230 | two thin towers, tied together four times | `dawn` to `chain`, `rise` |
| `collar` | 10300 / -1120 | a thick one with two collars | `dawn` to `chain`, `rise` |
| great wall | x = 10850 | no end to any side, a lit window high up: the gate of `rise` | `dawn` to `chain` |
| crack | 9845 / -276 | white dust, three gantries, a block that goes down: `builders` from outside | `dawn`, `mist`, `stacks`, `rise` |
| shaft | 0 / 0 | one cold light, 10 km away. Drawn closer and smaller, but in the true direction | `dawn` to `chain`, `rise` |

### What they are made of

Since 2026-12-31 (the user: "they look like stacked boxes"). Positions stay in `country.py` and the place files, the shapes come from three families, all built by `build_kit_deep.py` with one unlit material per look (`FAR_SHADE_FINE` in `build_kit_far.py`):

| Family | Script | Where |
|---|---|---|
| works: pointed windows, buttresses, viaducts with houses, keeps that hang upside down, cranes with cabins | `far_gothic.py` | `wheel`, `outside`, `board`, `deep`, below `drain`, `fans`, `chain` |
| city: slender towers with bands of light, needles, twin towers, hanging high-rises that disappear in the mist | `far_city.py` | `dawn`, `mist`, `stacks`, seen from `chain` and `rise` |
| foundry: ladles, molds, a pour with sparks | `line_works.py` | first ride of `line` |

The material decides which windows are lit: whole stretches of a tower are dark, few are lively, some lights are cold, and here and there a single large hall is lit. Every copy of a mesh decides anew. `build_kit_deep.py` leaves out meshes that are newer than the three shape scripts (`ALL = True` builds all of them, 25 minutes).

Rules: behind the farthest thing there is always one more, faint shapes inside every glow, no rows, loads hang on ropes, few warm lamps and only where somebody could stand. A block that takes less than 40 s looks like a toy.

## 3. Not built

| Idea | Why not |
|---|---|
| Slit in the engine hall of `crane` (the first V8) | the shaft is at the limit of 9 ms, and the outer wall gives more for the same work |
| Last train passes the lit tower (the first L6) | the dark ride is the rest before the end |
| Look down into the crack from the roof of `dawn` (the first L7) | 80 m beside the way, and one was in there five minutes ago |
| Light from above in `seam` | 90 m of corridor without anything new |
| The lake below the building site | they lie at least 266 m beside each other |
| Roof of `dawn` through the dome of the lake | 560 m apart |
| `stacks` or `mist` on foot back into the crack | 120 to 380 m of open air, and the platform of `mist` is the one crossing |
| Stage 3 on foot to stage 2 | 9.4 km, only the train |
| `chain` to `rise` | `blinds` lies between them, and skipping the planet is no gift |

The longest stretch without a far view was minute 45 to 65, the rest of `drain` with `cistern` and `spiral`. V9 now lies in the middle of it.

## 4. Tests

- `Tools/run_strata.sh <label> loops [L1+L3]` walks the loops beside the way. Every block in `Tools/strata_loops.txt` is written by its place script (`write_loop`), so never change it by hand. Reports: `Saved/RouteTests/<label>_<pawn>_<loop>.txt`.
- L1 and the way out of L6 are part of the main route: `Tools/run_strata.sh <label> ring`, `Tools/run_strata.sh <label> weights+wheel`.
- After every change: save in the middle of the loop, load, walk back, and once come back from the next stage. `Tools/run_stray.sh <label> <places>`.
- Views, in stereo, nothing above 9 ms (`Tools/run_benchmark.ps1`): V1 `417`, `418`. V2 `435`, `436`. V3 and L4 `428`, `429`, `437` to `439`. V4 `458`. V5 `456`. V6 `510`, `514`, `521`. V7 `628`, `629`. V8 and L6 `447` to `449`, `466` to `468`. L7 `527`, `528`, `535`.
- For the headset: `Lift_Home` (90 m down, open on two sides), V1, the edge of V4, the cradle of V8 (27 m sideways, open, driven by the player's own crank), and the car of L7 (84 s, open on all sides, the other car passes 3.5 m away).
