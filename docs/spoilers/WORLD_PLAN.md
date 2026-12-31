# World: plan for the 2-hour version

> [!CAUTION]
> **Spoilers.** This file gives away places, solutions and the big moments of the game. Play it first.

Decided on 2026-12-24 in the unattended run, second version after a fresh agent judged the first one. The map is `L_Strata`. Built and played since 2026-12-25: this file keeps the reasons and the rules for new places. Where it differs from `WORLD_ROUTE.md`, that one is right.

**The idea in three sentences.** In the first minute the player sees a huge dark ring high up on the other side of the shaft, and no way to it. The way leads down, out, through and up again through six strata that share nothing but the structure itself. At the end the player steps out of that ring, looks down at the door of the beginning, and switches on everything in between.

## How minutes are counted

From the last round in the headset: 1,477 m in 17:05, of it about 5:15 in lifts and trains. `(1477 / 3.3 + 315) / 0.75` is 16:57. The quarter on top **already holds** normal levers, jumps, ladders and looking around, so these are not counted again (the first version of this plan did, and was 40 % too long on paper):

`minutes = (meters / 3.3 + seconds in rides) / 0.75 / 60 + seconds for finding out / 60`

"Finding out" is only what today's world does not have: forks, things that need an order, several controls for one goal. The first playthrough took 123 minutes without repeated parts, so the formula holds. Every finished stage is measured with the automatic walker, `python Tools/strata_minutes.py` compares its meters with those below.

| Place | m | ride s | find out s | | Place | m | ride s | find out s |
|---|---|---|---|---|---|---|---|---|
| cell | 100 | 0 | 10 | | seam | 650 | 0 | 120 |
| rim | 800 | 0 | 40 | | builders | 480 | 150 | 90 |
| power | 450 | 0 | 30 | | dawn | 470 | 30 | 50 |
| crane | 600 | 80 | 60 | | mist | 600 | 120 | 30 |
| descent | 120 | 85 | 0 | | stacks | 600 | 0 | 90 |
| weights | 500 | 60 | 30 | | chain | 450 | 90 | 40 |
| wheel | 760 | 90 | 120 | | blinds | 700 | 0 | 60 |
| board | 650 | 30 | 120 | | rise | 350 | 110 | 20 |
| line | 600 | 156 | 140 | | ring | 450 | 100 | 30 |
| drain | 450 | 0 | 30 | | | | | |
| cistern | 1000 | 0 | 90 | | | | | |
| spiral | 500 | 60 | 30 | | | | | |
| fans | 450 | 0 | 60 | | | | | |

Together 11.8 km, 1,075 s in rides, 1,160 s for finding out: **about 123 minutes** (`dawn` was made longer on 2026-12-25). If the finished world is shorter, more is added to it only where something new can be done. A shorter world that is good is better.

## Rules for every place

- **Meters come from layers, loops and second passes** through a place that has changed, not from corridors. No straight way longer than 40 m without a turn, a view or something to do.
- **Nobody can be locked out.** Everything that carries the player has a call at every stop, or comes back by itself. After a fall the player stands where the way on is possible. What closes for good only closes after a sphere behind it is lit.
- **Every sphere has a view direction** (the way on), and a second one if a control behind it changes the way.
- **What happened once stays** after loading: open doors, drained water, closed walls, trains that are gone.
- **Every control answers at once** with something small (a sound, dust, a chain that tightens), and with something big that can be seen from where the player stands. If the big thing is elsewhere, there is an opening to it or a loud sound from there.
- **Lamps going on one after another** are the reward in `power`, `stacks` and `ring` only. Elsewhere the answer is movement, sound, water, wind or darkness.
- **Nothing the player stands on turns.** It moves in straight lines, slowly, with a frame around it that stands still in the view.
- **One loop per stratum**, back to a place that is known.
- **What hangs, hangs from something**: rails, cables, hooks. What stands has a foot.
- No ladder over 6 m, clear height at least 2.2 m, ways at least 1.4 m wide except where a jump or a beam is the point.
- **The goal comes back into view**: the ring in stratum 1, its light in the opening of the lift, and from `dawn` on the whole shaft as a dark column on the horizon with the same cold light at its side.

## The strata

| | Stratum | Color and light | Shapes | Sound | Minutes |
|---|---|---|---|---|---|
| 1 | The shaft | dark blue, cold light from above, warm lamps | square, grown layers, one round pillar | wind, far creaking | 20 |
| 2 | The works | rust and amber, light from below | wheels, weights, slanted buttresses | slow heavy rhythm | 29 |
| 3 | The cisterns | black and teal, mirrored lamps | round, a leaning tank, one hexagon | drops, long echo, then wind | 21 |
| 4 | The layer | no light but the own lamp, later sparks | tight, crooked, 10 to 30 degree bends | hum, dull pounding | 15 |
| 5 | The mist | pale grey, black silhouettes | thin and tall, honeycomb of cells | open air, very quiet | 18 |
| 6 | The planet | sand-colored light through blinds | huge plain surfaces, arches | silence, once music | 17 |

## New things over time

| Minute | New | Place |
|---|---|---|
| 0 | walk, button, first gap, ladder | cell, rim |
| 4 | first lever, inside the tank | rim |
| 6 | jumps around a pillar, own lamp, point of no return | power |
| 10 | a gantry that carries the player along the wall, two levers for one goal | crane |
| 17 | long lift | descent |
| 20 | weights that move by themselves, silence as a reward | weights |
| 25 | crank, a wheel that starts to turn, paternoster | wheel |
| 32 | what has power and what has not | board |
| 39 | moving wagons until they are a way, train | line |
| 49 | walking inside a pipe, pulling a chain | drain |
| 52 | draining a lake, what was below it is the way | cistern |
| 61 | a tank that is filled, a float that rises with the water, platforms past the gaps | spiral |
| 66 | a fan blade as a bridge, wind that starts | fans |
| 70 | paint that only answers the own lamp, listening for the way | seam |
| 76 | riding on blocks that are being built in | builders |
| 83 | the first horizon | dawn |
| 85 | giant platform, a way along its girder, a train that leaves for good | mist |
| 92 | lamps that notice the player, moving a whole column of cells | stacks |
| 98 | cable car, pushed off by hand | chain |
| 104 | blinds, the planet, music | blinds |
| 109 | a town that rises | rise |
| 115 | the ring | ring |

## Big moments, and the quiet before them

1. **First door** (minute 1): tight and silent, then the shaft and the dark ring.
2. **Lamps through the shaft** (9): they run up to the ring and stop right below it. It stays dark.
3. **The wheel starts** (30): the crank gives it the first push. The chain tightens, dust falls, a groan, and then the whole hall moves.
4. **The lit tower** (46): the train slows down on a bridge over nothing, a single lit tower passes for twenty seconds.
5. **The lake sinks** (58): what looked like the floor was water, and below it lamps still burn, down and down.
6. **The third fan starts** (69): after the levers of the first two, wind for the whole stratum.
7. **The wall closes** (78): the structure sets a block of 60 m into the gap the player came through, in front of their eyes.
8. **The horizon** (84): out of the layer, and for the first time there is no wall.
9. **The train that leaves** (90).
10. **The planet** (107): the blinds open, then the lever, then music.
11. **The ring** (119): the lamps from the first hour finish their way, and far below others answer in the colors of the strata.

## Places

`S` = light spheres. Labels of levers and spheres are fixed here, scripts use exactly these. Heights and places are in `Tools/Editor/strata.py`, in the coordinates of the place unless noted. "Loop" is the way back to something known.

### Stratum 1: the shaft

**1 `cell`** · 100 m
- *Mood:* one warm cage lamp, nearly silent. A round room 12 m wide with a shallow dome, a sleeping place somebody left.
- *Way:* a vaulted corridor bends three times by 15 degrees and gets lower. One slit shows a single light very far away.
- *Somebody:* chalk strokes for thousands of days in the corridor, the last row stops midway. Then a deeper room with a model of the shaft built of scrap, 4.5 m high: a dot of light at the first door, a red thread for the way they planned.
- *Does:* `Button_Cell` opens `Door_Cell`, a round frame. Behind it wind.

**2 `rim`** · 800 m · S `Sphere_Rim`, `Sphere_Tank`, `Sphere_Break`
- *Mood:* square shaft, 200 m wide, no floor and no top. The ring hangs in the east wall, 110 m higher, 44 m across, with one tiny cold light in it.
- *Way:* the ledge follows the wall to a half-buried tank and goes **through** it: inside a round, rusty space with a ladder, a broken ring ledge and a hole with a view straight down. `Lever_Tank` lowers a stair segment that hangs on chains, the way out on the upper side. Then outside again, gaps above drops that grow step by step, a bridge in a wide curve (radius 80 m) over the corner, broken in its middle. Down a ladder, along the hoses below it, up on the other side.
- *Blocked:* `Door_Short` has no handle on this side. One passes it early.

**3 `power`** · 450 m · S `Sphere_Power`, `Sphere_Dark`
- *Shape:* the round pillar in the middle of the shaft. The way goes around it one and a half times, so after every jump there is another view. The far side cannot be seen before.
- *Does:* seven jumps over the remains of a ring walkway, one of them down onto a pipe. Round station inside the pillar: the own lamp on a bench, a second one at `Sphere_Dark` for those who missed it, `Lever_Power`.
- *Big moment:* lamps go on one after another along all four walls, up towards the ring, and stop.
- *Then:* point of no return, three drops inside the pillar, a tight passage in the dark for the new lamp. On its wall the first marks of the paint that only shines in its light: nobody needs them here.

**4 `crane`** · 600 m, ride 80 s · S `Sphere_Crane`, `Sphere_Engine`
- *Shape:* a gantry, 14 m wide, that hangs from two rails below the south ledge and runs in a straight line along the wall. Its hook and cable swing free below.
- *Does:* `Lever_Crane` on it, buttons at every stop. Three stops: the pier, the engine hall in the wall, the lobby of the lift. The engine hall has two floors around the winch of the lift: `Lever_Brake` below and `Lever_Descent` above. Only both together let the winch turn, and its cable runs visibly down to the lobby.
- *Loop:* from the lobby `Lever_Short` opens `Door_Short` to the first ledge.

**5 `descent`** · 120 m, ride 85 s · S `Sphere_Deep`
- The long lift with the light on its plate. Fast past blank walls, slow at three openings: the shaft from below with the lamps of `power` in it, the wheel of stratum 2 that stands still, a black space in which something huge moves. All the way down a dull pounding gets louder.

### Stratum 2: the works

**6 `weights`** · 500 m, rides 60 s · S `Sphere_Weights`, `Sphere_Pit`
- *Mood:* light from below, rust. Counterweights 8 m wide go up and down by themselves, one of them strikes its stop with every stroke: that is the pounding.
- *Does:* four weights as moving steps, the last gap above the pit. One hangs at an angle and moves along a slanted wall. `Lever_Weights` holds the striking one: for the first time since the lift it is **quiet**. A rope from it runs through a slot into the next hall and pulls the clamp off the wheel, seen through the slot.
- *Loop:* `Weight_Lift`, the held weight, is the short way back to the entrance.

**7 `wheel`** · 760 m, rides 90 s · S `Sphere_Wheel`, `Sphere_Hub`, `Sphere_Lookout`
- *Shape:* round hall, 60 m across, 80 m high. In it a wheel of 46 m, standing still. Ring ledges at three heights.
- *Does:* first down to the foundation, where the clamp was, then `Crank_Bridge` raises a bridge through the hub of the wheel. On the other side `Crank_Wheel` pushes it.
- *Big moment:* the wheel turns, and with it the paternoster in the wall. Its cabins have no doors, they stop 4.5 s at every ledge, their back wall is open towards the wheel. The top ledge is a stop too. One cabin that goes down has a burning lamp and a chair in it.
- *Seen:* the opening of the long lift, from the other side.

**8 `board`** · 650 m, ride 30 s · S `Sphere_Leaning`, `Sphere_Board`, `Sphere_Supply`
- *Shape:* a long hall with walls that lean by 30 degrees, held by buttresses. Three cables as thick as a person run from one plate to a bridge, a lift and a round gate. All three are seen from the plate.
- *Does:* there is power for one thing only. `Lever_A` moves the bridge, `Lever_B` the lift, one goes up when the other comes down. Over the bridge one gets to a ledge from which the lift can be reached, but not with the lift dead. The way: bridge first, across, and there a second handle for B. The lift leads up to `Lever_Supply`. After it both stay on and the gate opens. The cables light up where the power is. The lift comes back down by itself when somebody steps onto the lower floor (`Board_Lift_Return`): the first guest jumped off on the way up and lost track.
- *Loop:* `Door_Loop` opens to the hall below the long lift.

**9 `line`** · 600 m, ride 160 s · S `Sphere_Yard`, `Sphere_Line`
- *New: the yard.* Three rows of wagons between the entrance and the station. `Lever_Wagon_1` to `3` stand on platforms between the tracks and each moves more than its row: a garden rolls on and a home opens, the crane comes along, a leaning wagon is pushed out over the depth. The way back leads through the inside of a row. `Lever_Wagon_4`, opened by 1 and 3, takes the player along and drops a train into the haze. No order locks anybody in or out. No ladder and no rungs on any wagon: over the roofs one would reach the way out without a single lever, in every position of the rows.
- The dark station wakes up along the player's way. `Lever_Train` in the cabin. 9.5 km of tunnel, twice an opening: a hall of the works, then slowly over a bridge above nothing with a single lit tower. Arrives in a round vault where water drips.

### Stratum 3: the cisterns

**10 `drain`** · 450 m · S `Sphere_Drain`
- *Quiet part.* Inside a pipe, 4 m wide, with bends of 30 degrees, a thin film of water, light through gratings. Two side pipes, one leads back to a grating above the station. Through an opening something black and perfectly flat, in which a drop makes rings.
- *Does:* `Chain_Lid` hangs from the ceiling. Pulled down, it lifts a round lid. Below it a round room without any light: only the paint that answers the own lamp tells which of five small pipes goes on.

**11 `cistern`** · 1000 m · S `Sphere_Lake`, `Sphere_Tower`, `Sphere_Drowned`
- *Shape:* a cylinder 120 m across with a dome. In the middle a slim tower with a vertical row of lamps, most of them below the surface.
- *The water:* drops and rings near the edge, a railing with one gap. Who steps in stands on the ledge again after a short fade.
- *Does:* `Crank_Valve_1` lowers the lake by 5 m: a stair and a lower ring come free, one lamp of the tower after another comes out of the water. `Chain_Valve_2`, hanging above that ring, by 7 m: a bridge to the tower. `Lever_Plug` on the tower takes the plug out.
- *Seen from the controls (since 2026-12-30):* beside the wheel of the first valve a painted rod sinks with the lake, and water rushes past the window of a pipe until it draws air. In front of the chain a drowned mast with burning lamps comes out of the lake and sheds its water.
- *Big moment:* 28 m in 45 seconds, a roar that gets deeper. Lamps below the water, faint before, are lamps of a drowned hall. The way goes down to it, through its rooms and out at its bottom.
- *Loop:* the drowned stair leads up to the first ledge.
- *Seen (added on 2026-12-25):* where the water went. From a ledge below the lake one looks into a flooded hall without end (`basin`).

**12 `spiral`** · 500 m, rides 60 s · S `Sphere_Spiral`
- *Shape:* a second tank, 50 m across, empty, leaning by 12 degrees. A ramp winds up its wall, 24 m per two turns, with parts broken out.
- *Does:* at the lower gap a float lies on the last of the water. Its lever shuts the entrance and lets the water of the lake come out of the pipe under the roof: it rises by 9 m and carries the player to where the ramp goes on (until 2026-12-27 there were ladders). At the upper two, platforms on straight tracks go to and fro past the gap and wait at both ends.
- *Seen:* a window looks down into the drained lake. Since 2026-12-30 a plumb bob of 13 m hangs from the dome: it is seen from every turn, first its tip from below, then its belt with the scale, and shows how much all else leans. It is the giant brother of the one in `board`.

**13 `fans`** · 450 m · S `Sphere_Fans`, `Sphere_Axle`
- *Shape:* a hexagonal shaft, 26 m wide, lying. Three fans in it, blades like bridges. The air stands still.
- *Does:* `Lever_Fan_1` turns a fan by one step, until a blade lies flat between hub and ledge. The second fan needs two levers from two sides. Then `Lever_Wind`: the third one starts.
- *Big moment:* dust, a deep tone, everything loose begins to move. The way leads through its hollow axle, with the blades passing outside.
- *Loop:* the wind opens `Flap_Drain` in the pipe of the beginning, and with it a way back to the vault.

### Stratum 4: the layer

**14 `seam`** · 650 m · S `Sphere_Seam`, `Sphere_Hum`, `Sphere_Plug`
- *Mood:* no light at all. Crooked, low, bends of 10 to 30 degrees. The structure is one single mass here.
- *New:* old paint that shines only in the light of the own lamp. It marks the way at three forks. A spare lamp hangs at the entrance. Wrong ways are short and end at something to see.
- *Does:* two levers in two arms, `Lever_Seam_1` and `2`. The second can be heard before it is seen, it hums. Both arms start at the plug: `Door_Plug`, 2 m thick, moves half way with a loud scrape after the first and opens after the second.

**15 `builders`** · 480 m, rides 150 s · S `Sphere_Rift`, `Sphere_Yard_2`, `Sphere_Site`
- *Shape:* a crack, 40 m wide, without ends. Working light, sparks. Here the structure grows.
- *Big moment, early:* the first ride goes back past the gap one came through. Once `Sphere_Rift` is lit and the player rides, a horn-like groan, then a block of 60 m comes from ahead and closes it.
- *Does:* blocks of 6 x 4 m travel along the crack on hooks and rails, first at walking height above a net, then over the depth. They stop where one can change. The hooks lift them too, so most of the height is ridden and not climbed.
- *Loop:* a stopped block leads back to the first ledge.

**16 `dawn`** · 470 m · S `Sphere_Dawn`, `Sphere_Roofs`
- A stair in three flights with rooms between them, the light gets paler with every one. Out on top of the layer: roofs, edges and towers in the mist, no wall anywhere. Far away the shaft, a dark column with one cold light.
- *Way (added on 2026-12-25):* the bridge onwards has a gap of 6 m. Down to the houses in front of the block, over four roofs, through an attic full of kites (one of them hangs in the first shaft), across the street, over four roofs back.
- *Does:* `Lever_Plate`. The crane that held the last roof plate since the player came up the stairs lifts it, turns and lays it into the gap.

### Stratum 5: the mist

**17 `mist`** · 600 m, rides 120 s · S `Sphere_Mist`, `Sphere_Outpost`
- The giant platform comes and goes, 240 m through the mist. The girder it hangs from can be walked too: a narrow way with gaps, for those who don't want to wait or fell off.
- At the outpost `Lever_Beacons`, facing the far train: it starts, gets faster and faster, loud, and is gone for good. The platform then also stops at the third dock, the way on.
- It never rains here, so the people of these roofs took their water out of the mist: tall cloths in frames with a gutter and a barrel, and a tank on legs above their house.

**18 `stacks`** · 600 m · S `Sphere_Stacks`, `Sphere_Roof`
- *Shape:* thousands of equal empty cells, 3 m wide, stacked to a mountain, cut open at places. White light inside. Three parts, each with its landmark: a cut through the whole mountain, a cell with a tree of cables, a hanging stair.
- *New:* lamps go on where the player walks and stay on. Once they go on somewhere ahead by themselves.
- *Does:* `Lever_Column` moves a whole column of cells up by one floor, until its doorways line up with those of the way.
- *Way:* a fork. Outside over ledges and gaps with the view, or inside through dark cells and stairs. Both meet at `Sphere_Roof`.
- *Seen from the roof:* the own trail, a thin line of lit cells up the dark mountain. Next to it a second line the player did not walk.

**19 `chain`** · 450 m, rides 90 s · S `Sphere_Chain`, `Sphere_Hollow`
- A cable car over the mist. `Crank_Car` pushes it off. It ends in the middle of a hollow tower: around its inside down, across and up to the second car on the other side. A real cable, a carriage above it, soft start and stop. The shaft on the horizon once more.
- *Does:* the tower is a scale. Two weights as high as a house hang on one rope over a wheel of 15 m, and the first half of the bridge hangs on the right one. It stands two steps too high, because two slabs lie on the left one. Above them hang four plates of 2, 1, 1 and 3 slabs, and four levers at the ledge stand in the same order: down lays a plate on its weight, up takes it off again. Every slab is one step of 1.8 m, and posts at the ledge have a tooth for each. Level is 2 and 4, or 1, 3 and 4. Every pull shows its whole effect, every one can be undone, the order never matters, and all four in a row are not the answer. Until 2026-12-30 one had to pull a chain here in the rhythm of a swinging weight: nobody understood that one pull is not enough.

### Stratum 6: the planet

**20 `blinds`** · 700 m · S `Sphere_Center`, `Sphere_Outside`
- *Shape:* the control hall, four levels of desks. The window, 30 m wide and three floors high, is closed by metal blinds. Lines of sand-colored light on the floor. Screens wake where the player walks.
- *Does:* `Lever_Blinds` on the lowest level opens the blinds in a wave from left to right. Through a door in the frame outside, along the front of the hall in the open, down to a balcony with `Lever_Towers`.
- *Big moment:* the planet, 500 km away, wider than one can see at once. The lights spread over the harvested part, and for the first time there is music.
- *Loop:* the balcony has a stair back into the lowest level.

**21 `rise`** · 350 m, ride 110 s · S `Sphere_Rise`
- The platform with half a town on it rises past the balcony and stops there. One can walk between its houses while it goes up along the towers, until the ceiling takes it. In one house stands the chair from the paternoster.

**22 `ring`** · 450 m, ride 100 s · S `Sphere_Ring`
- A train in the dark back to the shaft, without openings. Its doors open almost directly onto the ring: 200 m away and 110 m below the lit door of the beginning.
- The shaft went on without the player: the bridge that was broken in the first hour is whole, and one ledge they used is walled in.
- `Lever_Ring`: the lamps go on from the ring down to where they had stopped in the first hour, then all the way down, and in the depth others answer: amber, teal, sparks, pale. End card.

## Where everything is

The shaft is at the origin. The works are below it to the west, the train goes 9.5 km to the cisterns, the layer lies above them, and on top of it the mist with the stacks. The planet's room begins behind the stacks. The rising town ends 392 m higher, level with the ring, and the second train brings the player back. Exact places: `Tools/Editor/strata.py`.

## Stages

One stratum is one stage. Each ends with a place that works as an end: 1 the hall below the long lift, 2 the vault at the end of the line, 3 the end of the wind tunnel, 4 the horizon, 5 the arrival of the cable car, 6 the ring. The end card stands at the last finished one. Stage 1 is measured before stage 2 is finished, and the table above is corrected then.
