# How the look is judged and improved

> [!CAUTION]
> **Spoilers.** Names and pictures of places. Play the game first.

The user decides about the look. Agents only rate and suggest, and they were wrong before: they liked new house fronts in `rise`, the user preferred the old ones.

## One round

1. Walk through all places with the flat pawn: `PAWNS=Flat RESX=1920 RESY=1080 Tools/run_strata.sh <label> all`.
2. `python Tools/judge_views.py Saved/Night/critic<n> <label>` picks the same 44 views as always (`Tools/judge_views.txt`).
3. The agent `look-critic` (`.claude/agents`) rates them. Give it the folder and the one of the round before (the last one is `Saved/Night/critic5`).
4. Check every point in the picture and in the code, then fix what lifts most, many places at once if possible.
5. Walk again, `python Tools/blind_pairs.py <out> <key file> <new label> <old label+old label> <least %> <most>`, and a **new** agent `look-compare` says which version is better without knowing which one is new. Don't tell it. Take back what loses.
6. Show the user a GIF of every visible redesign, one view per file, zoomed in, and wait before building more like it.

Darkness: don't raise the exposure and don't add lamps only because pictures look dark. In the test of 2026-12-28 the user found `wheel` too bright and liked the game even darker. The player has a lamp and should need it.

## Scores so far

| Round | Light | Materials | Detail | Composition | Believability | Total |
|---|---|---|---|---|---|---|
| 1 | | | | | | 5.91 |
| 2 | | | | | | 6.01 |
| 3 | | | | | | 6.12 |
| 4 | 6.34 | 5.52 | 6.36 | 6.50 | 6.34 | 6.21 |
| 5 (2026-12-28) | 6.50 | 5.75 | 6.41 | 6.59 | 6.39 | 6.33 |

All five rounds came from the same agent, which kept its scale. A new one may rate differently, so let it rate some pictures of round 5 again first. One view is uncertain by about 0.5.

## Open after round 5

- [x] Cloud rust on the big wheels (`rim_2`, `crane_2`, `fans_2`): sharp rust now, not rated yet.
- [x] `chain_1`: a work lamp at each weight. Not rated yet.
- [x] `seam_1`: more light on the way on the right. Not rated yet.
- [x] Holes in the plaster are spread too evenly (`blinds_1`, `rise_1`), inside they are as red as the wall in `rise_2`. The damage comes in groups now.
- [x] Wavy floors (`seam_1`, `dawn_1`).
- [x] Old embossed crumbs on metal: `spiral_1` box, `drain_2` left beam, `fans_1` left wall. They were spots of rust whose color was hidden and whose relief was not. It fades with the color now (`build_surfaces.py`). Not rated yet.
- [x] Random plates: `ring_1` tower and right wall, `ring_2`, `cell_2` right wall, `descent_1` tower. `SM_Mega_*` and `SM_Layer_*` are built like buildings now, `cell` has the walls of the shaft.
- [x] Corners of polygons: `line_2` dome, `mist_1` wheel, `rim_2` inner rim, `blinds_1` arch.
- [x] `drain_1` side opening: plate and lamp housing were white. They are matt iron now (`M_Drain_Iron`), and there is a little haze in the opening.
- [x] Ways that are nearly black: `cell_2` stairs, `spiral_2` walkway, `dawn_2` gap between the roofs. They stay: with the lamp of the player the walkway and the roofs are clear, and the stairs in `cell`, where there is no lamp yet, can be seen without.
- [x] Small ones: `cell_2` rail ends, `cistern_2` white rail ends, `rim_1` lamp head like a plank. The red strips in `builders_1` are height marks and stay.

## Views of round 5

| View | Score | Change | Why |
|---|---|---|---|
| blinds_1 | 5.6 | +0.4 | Real holes in the plaster, proper lamp housings; cabinets almost invisible |
| blinds_2 | 6.4 | 0 | Same picture; cliff texture still stretched into streaks |
| board_1 | 6.2 | 0 | Darker, otherwise the same |
| board_2 | 6.4 | 0 | Railing has a foot and a closed corner; pale slab still blotchy |
| builders_1 | 5.4 | +0.2 | Calm floor with tie holes; walls smooth and empty, red strips still there |
| builders_2 | 6.8 | 0 | Cleaner concrete; same rust patch repeated on the girder |
| cell_1 | 6.8 | +0.2 | Darkness makes the lamp and the tally marks stronger |
| cell_2 | 6.6 | 0 | Lit table is a good focus; rail ends still open, a lot sinks into black |
| chain_1 | 5.4 | -0.2 | The well-built weight is now nearly black on black |
| chain_2 | 6.0 | +0.2 | Handle now stands out clearly |
| cistern_1 | 7.2 | +0.2 | Platform with real breaks, railing with feet |
| cistern_2 | 6.8 | 0 | Better wall damage; white handrail ends still there |
| crane_1 | 7.0 | +0.2 | Broken concrete edges, better contrast |
| crane_2 | 5.8 | 0 | Disc still has cloud rust, pillar still cuts the picture |
| dawn_1 | 6.6 | +0.2 | Stronger silhouettes and windows; floor still wavy |
| dawn_2 | 5.6 | 0 | Better floor, but the middle is one black mass |
| descent_1 | 7.0 | 0 | Same strong depth |
| descent_2 | 6.2 | +0.2 | Concrete without black dots |
| drain_1 | 5.0 | +0.2 | Better rust and a side opening; a new white plate disturbs |
| drain_2 | 6.6 | 0 | Same |
| fans_1 | 6.6 | +0.2 | The two lamps are separated |
| fans_2 | 7.0 | 0 | Same; ring and frame still cloudy |
| line_1 | 6.4 | 0 | Wagons are pure silhouettes now, still readable |
| line_2 | 5.6 | 0 | Same |
| mist_1 | 6.6 | 0 | Railing feet; big wheel still a polygon |
| mist_2 | 6.2 | +0.4 | Puddle reads as water, track leads to the lit hut |
| power_1 | 6.2 | +0.2 | Much calmer concrete |
| power_2 | 6.2 | +0.2 | Same reason |
| rim_1 | 7.0 | 0 | Unlit lamp head still looks like a plank |
| rim_2 | 7.0 | 0 | Cloud rust on spokes and hub unchanged |
| ring_1 | 5.6 | +0.4 | Built block; foreground still an empty slab |
| ring_2 | 6.2 | +0.2 | Built blocks; the walls around them are still random plates |
| rise_1 | 5.4 | +0.4 | Tank stands, plaster has depth; large roof still empty |
| rise_2 | 5.8 | +0.4 | Holes with shadow edges, better night mood |
| seam_1 | 5.2 | 0 | Rail corner closed; wavy floor stays, right side black |
| seam_2 | 6.6 | 0 | Same |
| spiral_1 | 5.6 | 0 | Sharper floor; box in front still has the old embossed pattern |
| spiral_2 | 6.4 | 0 | Better wall lower left; right half black |
| stacks_1 | 7.2 | 0 | Same |
| stacks_2 | 6.2 | +0.2 | The black hole on the right is a room now |
| weights_1 | 7.0 | +0.2 | Richer colour and contrast |
| weights_2 | 6.8 | +0.2 | Red deck less washed out |
| wheel_1 | 6.6 | +0.2 | Tunnel is round |
| wheel_2 | 7.6 | 0 | Still the best view |
