# Demo: route

> [!CAUTION]
> **Spoilers.** This file gives away places, solutions and the big moments of the game. Play it first.

Built by `Tools/Editor/build_demo.py` as `L_Demo`, and as the first part of the one map of the game, `L_World`: there, taking the shortcut back to the first ledge also opens a door to a lift that goes on down, see `WORLD_ROUTE.md`. Units here are meters, in the scripts cm. +X is north, +Y is east. The shaft is 200 x 200 m wide, its center is 0/0.

## Fixed limits

Never changed per place. In code: `Source/Stratum/Player/StratumLimits.h`.

| | Limit | Used in the level |
|---|---|---|
| Jump height | 0.7 m | Steps up of at most 0.5 m. Railings are 1.1 m and cannot be jumped: the engine lets a body land on an edge up to 0.34 m above its feet, so 0.76 m would be too high |
| Jump distance, same height | 3.4 m | Gaps of 1.5 to 2.4 m. Anything meant to be impossible is 5 m or more |
| Safe drop | 2.5 m | 0.5 m, 1 m, then 2 m. Anything meant to be deadly is 4 m or more |
| Teleport in VR | The same three limits, further only over ground that can be walked | |

Both pawns take off at 4.5 m/s and jump equally far, although VR walks at 3 m/s and flat at 4 m/s. Sprinting (4.3 and 5.6 m/s) does not make a jump longer: the take-off speed stays the same.

## From above

```
                                   NORTH (big space, 3 to 5 km)
                      far platform (z +105)
   landing  .-- pier --.   |=========|
      |____/            \__|         |
 x=100 ##[LIFT]##################|  gate   |##[POWER]### north wall (gate far above)
       | lobby |<~bridge~|stairs|tight|stairs|S3|drops|<-|
       |  z-45 |         +------ ledge going down -------+
       |      .                      .                /
       |        `.                    `.          /  JUMPING PART (z -14)
 WEST  |          `. sloping bridge     `.    /
  wall |             `.  +-------------+ S2                     EAST wall
       |                `| ring z-25   |  gallery z-14
       |                 |   PILLAR    |
       |                 +-------------+ .
       |                    gondola       `.  sloping bridge
       |                      `.             `.
       |                         `.             `.
 x=-100 ####[nook]####[DOOR]##[S1]##gap##[SHORTCUT]##drops##[platform]###  south wall
                        |                    |___ stairs ___[dock z+6.5]
                    corridor                      (behind the wall)
                      start          SOUTH
   y=-100                       0                                y=100
```

## From the side

```
 z +105   balcony =gate= far platform --- pier --- landing       big space opens here
            \\                                        ||
             \\  gondola, 6 m/s, 38 s                 || closed shaft, 75 m, 25 s
              \\                                      ||
 z +30         \\                                   __||__ housing begins
                \\                                    ||
                 \\                                   || open part of the lift, 75 m, 25 s
 z +6.5  dock <===='                                  ||
 z  +1.5 corridor, door, ledge, S1, shortcut door     ||
 z   0           platform                             ||
 z -14             \  gallery, S2 -- jumping part -- power station
 z -20..            \  ladder 6 m                  3 drops of 2 m = point of no return
 z -25               `ring                         S3, stairs down
 z -45                  `-- sloping bridge -- lobby --||
```

## Beats

| Zone | Minutes | Place (x, y, z) | What happens | Length |
|---|---|---|---|---|
| Corridor | 0–1 | -136/-7/1.5 to -100/5/1.5 | Dark, one corner, lamp, button, door. Almost silent | 45 m |
| Ledge | 1–2 | -98/5 to -98/45 | First view: straight ahead, 200 m away and 105 m up, the gate with the far platform. S1 beside the door. West: dead end with a chair | 45 m |
| Practice | 2 | gap at y 20 | 2 m gap above a pit of 0.8 m with a step out | 2 m |
| Shortcut door | 2 | y 45 | Closed from this side, light under the gap. The dock is visible above, out of reach | |
| Drops | 2–2.5 | y 53 to 76 | 0.5 m, then 1 m down to the platform | 23 m |
| First bridge | 2.5–3 | -94/70/0 to -16/12/-25 | Diagonal, slopes down, 14 degrees | 100 m |
| Ring | 3 | pillar, z -25 | Fork: lift lobby (no power) or up to the gallery. Cables lead from the lift to the power station | 40 m |
| Second bridge | 3–4 | 16/-12/-25 to 74/-65/-45 | To the lift. It has no power, the lamps are dead | 81 m, twice |
| Gallery | 4–4.5 | z -25 to -14 | Stairs, ladder of 6 m, S2 | 30 m |
| Jumping part | 4.5–5.5 | 16/13/-14 to 90/55/-14 | Broken bridge: gaps of 1.5, 2.0, 2.2 and 2.4 m, one narrow beam | 85 m |
| Power station | 5.5–6 | 100/55/-14 | Lever: power for the lift, lights wake row by row along the walls, the exit opens. A lamp burns on a bench by the exit, 1 m high, from here on the player carries it | 15 m |
| Point of no return | 6 | y 46 to 34, z -14 to -20 | Three drops of 2 m, S3 below | 20 m |
| North ledge | 6–7 | y 34 to -43, z -20 to -45 | Stairs along the wall, a gap 1.1 m wide between two volumes, a control raises a bridge | 80 m |
| Lift | 7–8 | 96/-75, z -45 to +105 | 25 s open: the start door becomes a speck. 25 s closed and dark. Light through slits, then the wall ends | 150 m up |
| Edge | 8–9 | outside, z +105 | The big reveal. Diagonal walkways over two piers | 120 m |
| Far platform | 9–9.5 | 90 to 130 / 20 to 50 / 105 | S4. View out into the big space, and back down to the start door | 40 m |
| Gondola | 9.5–10 | 87/42/105 to -97/65/6.5 | Diagonal across the whole shaft | 210 m |
| Shortcut | 10 | behind the south wall | Stairs down, the door opens from inside, S1 is 25 m away. About 3 s after stepping out, the end card opens once | 40 m |

Walking: about 0.8 km. Lowest to highest point: 150 m.

## Loops

- **Ring – lobby:** the second bridge is the way back at any time, also after the point of no return.
- **Point of no return:** S3 lies directly below it. The north ledge ends in the lobby, which the player already knows.
- **Whole demo:** the gondola and the shortcut door lead back to S1.
- **No dead ends:** the exit of the power station opens only with the lever, so nobody reaches the lift without power. Lift and gondola can be called at both ends.

## Open edges

`Tools/run_scripts.sh check_edges` lists all edges with a deep fall and no railing. Open on purpose: the dead end west of S1, one side of the first bridge at the ledge, two corners of the ring, the gallery beside the ladder, the stairs of the north ledge, two corners of the lobby, the jumping part, the three drops, the end of the raised bridge, the lift door, the landing and the piers outside. The list also shows roofs and the insides of walls, which nobody reaches.

## Lift pit

When the lift is away, its shaft is open at the bottom. Who falls in comes back beside the lift door in the lobby (`AStratumFallZone`), not to the last sphere.

## Around the route

Out of reach, only to look at. Nothing of it stands in the way or in an important view, `Tools/Editor/keep_out.py` checks that at every build.

- **Shaft** (`demo_growth.py`): ragged layers over the walls, hanging masses, lost doors and balconies, a broken staircase around the pillar, cables, and the thick hose from the first bridge up the shaft. Pale haze behind black masses in the west, south-west and east.
- **Big space** (`demo_far.py`): layers above and below with openings, towers, cranes that build a tower, a bridge and a hanging mass, a second paler space on the left. Everything there is 0.5 to 7 km away.

## Light spheres

| | Where | Wakes |
|---|---|---|
| S1 | Ledge, next to the start door | Lamps along the south ledge |
| S2 | Gallery, before the jumping part | Lamps around the pillar |
| S3 | Below the three drops | Lamps along the north ledge |
| S4 | Far platform | Lamps of the gate, visible from the start |
