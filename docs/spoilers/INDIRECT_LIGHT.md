# Light that bounces

Light that falls on a floor or a wall also reaches what is around it. The renderer of the game (Forward, no Lumen) does not do that by itself, so it is collected ahead, hall by hall. Decided by the user on 2026-12-27, after comparing pictures: it goes in, at half of the strength of the first trial ("slightly better"), because the stronger one made the halls too bright.

## How it works

1. `Tools/bake_bounce.sh <hall>` starts the game in the hall and takes a small picture in all directions at thousands of points (`Source/Stratum/Dev/StratumBounceBake.h`). About a minute per hall.
2. `Tools/Editor/build_bounce.py` puts the result into `Content/Stratum/Bounce/DA_Bounce_<hall>` and lets every solid, lit material read it. `Tools/run_scripts.sh` runs it after every kit, because a kit writes its materials from scratch.
3. `UStratumBounce` (`Source/Stratum/World/StratumBounce.h`) fills one small texture with the hall the eyes are in and fades it in within 1.5 seconds. Outside of these halls the materials skip all of it.

The light from everywhere (`ambient_intensity` of the moods) makes shadows flat. Where light bounces, only 35 % of it are left (`Ambient` of the hall). `Strength` 2.5 is the strength the user has chosen. True to scale (1) nothing can be seen, because the surfaces are so dark.

**Halls so far:** the hall of the weights (`Weights`, 5236 points, 245 KB), and since 2026-12-28 the hall in front of the planet (`Blinds`, 2970 points, before and after the lever). There it shows most of all: a bright floor, large pale walls and arches that were black beside the light. The leaning tank (`Spiral`, 2197 points): the walls away from the lamps have a shape now.

**Tried and left out (2026-12-28):** the hall with the tree in `stacks`. Collected and compared, but nobody would see the difference (PSNR 41 to 42): the lamps shine on dark cables and steel. The same day the shaft of `fans` (gets darker, because it loses more of the light from everywhere than it gains) and the hall of `board` (hardly visible). It needs a hall where strong lamps fall on large, bright floors or walls. `builders` and `line` don't fit either, because their lamps move or are small.

**Costs** in stereo, 2 x 3040x3040, 2026-12-27: +0.2 ms in the hall (`418_Weights` 8.08 to 8.32 ms), up to +0.05 ms everywhere else. In `blinds` +0.1 ms (2026-12-28, `607_BlindsBack` 8.17 to 8.23 ms). In `spiral` +0.1 to +0.2 ms (`470_SpiralIn` 7.00 to 7.20 ms). The build with ray tracing leaves it out, there light bounces by itself.

## A new hall

- Add a loop to `Tools/bounce_bakes.txt`: a sphere close to it, a spot in the hall, the box and the distance of the points, in cm of the map. At most 64 x 64 x 32 points, 5 m apart is enough for a large hall.
- `Tools/bake_bounce.sh <hall>`, then `Tools/strata.sh finish`.
- Add two spots to `Tools/bounce_views.txt` and compare: `LOOPFILE=Tools/bounce_views.txt PAWNS=Flat Tools/run_strata.sh <label> loops <hall>`. In a running game, also in the headset: console, `stratum.Bounce 0` and `1`.
- Collect it again after the hall has got other lamps, large walls or floors, or another place in the map.

## A hall whose light changes

It is collected twice, with the same box: `<hall>` as it is before, `<hall>_After` from a sphere behind the lever (see `Blinds` in `Tools/bounce_bakes.txt`). The place gets a fader, `p.bounce('<hall>', seconds, x, y, z)`, and its lever an action `(L('Bounce_<hall>'), ACT.POWER_ON, delay)`. `strata_finish.py` puts the three together, and the game mixes both volumes while the fader runs. `LOOK` in `build_bounce.py` has the strength and the light from everywhere for halls that need other ones: behind the closed blinds it stays darker, or their opening would be worth less.

Lamps that can go on and off again, such as the one at home, are not possible with this.

## What else was tried

| Way | Costs in stereo | Why not |
|---|---|---|
| Weak lights where the light of lamps falls, found by rays | +0.2 to +0.4 ms | Goes through walls, only the 24 closest lamps, hardly visible in large halls |
| The light from everywhere takes its colors from a picture of the place | 0 | Floors under a bright ceiling glow evenly, also where it is dark. Jumps from one place to the next |
| Lumen | two to three times the frame time | See `docs/DESIGN.md` |
