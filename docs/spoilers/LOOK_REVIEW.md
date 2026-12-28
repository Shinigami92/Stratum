# How the look is judged and improved

> [!CAUTION]
> **Spoilers.** Names and pictures of places. Play the game first.

The user decides about the look. Agents only rate and suggest, and they were wrong before: they liked new house fronts in `rise`, the user preferred the old ones.

## One round

1. Walk through all places with the flat pawn: `PAWNS=Flat RESX=1920 RESY=1080 Tools/run_strata.sh <label> all`.
2. `python Tools/judge_views.py Saved/Night/critic<n> <label>` picks the same 44 views as always (`Tools/judge_views.txt`).
3. The agent `look-critic` (`.claude/agents`) rates them. Give it the folder and the one of the round before (the last one is `Saved/Night/critic7`).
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
| 6 (2026-12-28) | 6.77 | 5.77 | 6.48 | 6.64 | 6.32 | 6.40 |
| 6 with ray tracing | | | | | | 6.50 |
| 7 (2026-12-28) | 6.80 | 5.84 | 6.56 | 6.66 | 6.35 | 6.44 |

Rounds 1 to 5 came from the same agent. Round 6 came from a new one, which rated five views of round 5 again and was 0.06 away on average, but it had seen the old scores. It splits the five categories differently, so only the total can be compared. One view is uncertain by about 0.5.

## Open after round 7

Up: `spiral_1` +0.4, `blinds_2`, `builders_1`, `spiral_2` +0.3, `ring_1`, `rise_2` +0.2, `blinds_1`, `builders_2`, `drain_2`, `line_2` +0.1. Down: `dawn_1` -0.1. All others are the same. What would lift most, in the order of the critic:

- [ ] Holes in the plaster (`rise_1`, `rise_2` upper floors, `fans_1`, `crane_2`, `cistern_2`): most still show only the dark upper edge. Color and height from the same closed mask, fewer and larger holes, a bare inside with a narrow edge.
- [x] Walls in `dawn` (`dawn_1`, `dawn_2`): grain and wrinkles of half a metre made houses look like models. They have a material of their own now (`M_Fused_House`): poured concrete with seams and streaks.
- [ ] Rust and dirt in spots of one size, evenly spread (`fans_2`, `board_2`, `mist_2`, `wheel_1`): bind them to edges, joints and rivets, leave whole plates clean.
- [ ] Corners on round things: flange rings of the pipe in `drain_1`, winding and rim of the drum in `power_1`, the weight in `chain_1`.
- [ ] Plates of random brightness on large far surfaces (`chain_1`, `chain_2`, roofs in `ring_2`): a quarter of the difference per plate, more of it per storey.
- [ ] Boxes behind the controls (`spiral_1`, `line_1`, `mist_1`) are plain blocks: one housing of folded steel for all.
- [ ] Empty close to the camera: left wall of `builders_1`, below the grating in `ring_1`, floor in `seam_1`.
- [x] A stream of air was nearly opaque in `fans_1`. Half the strength.

## Open after round 6

- [x] Holes in the plaster (`rise_2`, `rise_1`, `fans_1`) lost their inside: the new groups of damage had borders so wide that most holes were half gone. Narrow border, and the bare render in the holes has a color of its own.
- [x] `blinds_2`: streaks on the cliffs of the planet, its paint came straight from above. It follows the cliffs down now, and the long streaks are gone. The pale and dark blocks beside each other were pieces of wall that each had their own direction and light, now they share both with their neighbours (`CLIFF_CALM` in `build_kit_planet.py`). A few jagged spots are left, they only show when zoomed in.
- [x] Corners of polygons: `drain_1` pipe, `power_1` cable drum, tanks in `line_2`.
- [x] `power_1` cable drum: real boards, two layers crosswise.
- [x] `builders_2`: crumbs in the red paint, the same rust on every part of the girder.
- [x] `dawn_2` left wall like crumpled foil. Its relief is a third of what it was.
- [x] `fans_2` big frame is cloudy, it needs the sharp rust of `rim_2`, plates and rivets. It is painted steel now (`M_Bar`), with straps over the joints and rivets. The rust of the big wheels looked woven on it.
- [x] Empty surfaces close to the camera: `builders_1` has plates, lines and pipes in racks beside the lift, the slab in `ring_1` a channel with a grating.
- [x] `mist_2`: the track sinks into the ground and no longer leads to the hut. Its rails have bright heads now, but in this view they mirror nothing bright. Looked at again, it stays.
- [x] `rim_1` with ray tracing: a pale spot on the ceiling without a lamp nearby. It is on the underside of the block that hangs over the bridge, and it is bounced light: it goes away without Lumen's indirect light and stays with all lamps off, so it comes from a part that glows by itself. Which one was not found. It is so faint that it stays.

Not followed: the hard circle in `drain_1` (that is the edge of the player's own lamp), more lamps for ray tracing in `wheel_1` (the user wants this hall dark enough to need the own lamp), `line_1` (black wagons in front of pale mist are the picture), `cell_2` and `cistern` (the ways can be seen or the player has the lamp).

## Done after round 5

- [x] Cloud rust on the big wheels (`rim_2`, `crane_2`, `fans_2`): sharp rust now.
- [x] `chain_1`: a work lamp at each weight.
- [x] `seam_1`: more light on the way on the right.
- [x] Holes in the plaster are spread too evenly (`blinds_1`, `rise_1`), inside they are as red as the wall in `rise_2`. The damage comes in groups now.
- [x] Wavy floors (`seam_1`, `dawn_1`).
- [x] Old embossed crumbs on metal: `spiral_1` box, `drain_2` left beam, `fans_1` left wall. They were spots of rust whose color was hidden and whose relief was not. It fades with the color now (`build_surfaces.py`).
- [x] Random plates: `ring_1` tower and right wall, `ring_2`, `cell_2` right wall, `descent_1` tower. `SM_Mega_*` and `SM_Layer_*` are built like buildings now, `cell` has the walls of the shaft.
- [x] Corners of polygons: `line_2` dome, `mist_1` wheel, `rim_2` inner rim, `blinds_1` arch.
- [x] `drain_1` side opening: plate and lamp housing were white. They are matt iron now (`M_Drain_Iron`), and there is a little haze in the opening.
- [x] Ways that are nearly black: `cell_2` stairs, `spiral_2` walkway, `dawn_2` gap between the roofs. They stay: with the lamp of the player the walkway and the roofs are clear, and the stairs in `cell`, where there is no lamp yet, can be seen without.
- [x] Small ones: `cell_2` rail ends, `cistern_2` white rail ends, `rim_1` lamp head like a plank. The red strips in `builders_1` are height marks and stay.

## Views of round 6

| View | Score | Change | Why | With ray tracing | Why |
|---|---|---|---|---|---|
| blinds_1 | 5.8 | +0.2 | Arches round, desks and cabinets readable, plaster damage in groups | 6.2 | Warm bounce shapes arches; cabinets black, grain on parapet |
| blinds_2 | 6.4 | 0 | Same; cliff texture still stretched into streaks | 6.4 | No visible difference |
| board_1 | 6.2 | 0 | Identical | 6.5 | Crack edges glow, lamp box throws shadow |
| board_2 | 6.4 | 0 | Same; white blotchy slab, crumbs on rail post | 6.8 | Railing shadows on bridge; slab shadow has stair-steps |
| builders_1 | 5.4 | 0 | Same; walls smooth and empty | 5.2 | Left wall and pillar fall into black |
| builders_2 | 6.8 | 0 | Same; rust patch repeats, crumbs on railing and console | 6.9 | Contact shadows, though right stairs fade |
| cell_1 | 6.8 | 0 | Identical | 7.1 | Bounce fills vault, lamps and marks cast shadows |
| cell_2 | 6.8 | +0.2 | Built shaft walls instead of random plates, rail corner closed | 6.8 | Warmer and calmer, but stairs and rail black |
| chain_1 | 5.8 | +0.4 | Work lamp gives the weight a lit side | 6.3 | Hatch shadows make weight solid, walls lit |
| chain_2 | 6.0 | 0 | Identical | 6.2 | Warm, unified light |
| cistern_1 | 7.2 | 0 | Same strong reflections | 7.0 | Tower and dome better, catwalk and door vanish |
| cistern_2 | 7.0 | +0.2 | Rail ends closed, no more broken highlights on walls | 7.1 | Railing shadows, real reflections; stairs black |
| crane_1 | 7.0 | 0 | Identical | 7.1 | Ceiling and beams warm; drum face darker |
| crane_2 | 5.8 | 0 | Wheel rust barely different, pillar still cuts the picture | 6.4 | Railing shadows, wheel rim readable |
| dawn_1 | 6.7 | +0.1 | Floor flat with cracks instead of waves | 6.7 | Practically the same |
| dawn_2 | 5.6 | 0 | Same; left wall like crumpled foil | 5.6 | Chair shadow gained, puddle reflection lost |
| descent_1 | 7.0 | 0 | Same strong depth | 7.0 | Practically the same |
| descent_2 | 6.2 | 0 | Same | 6.6 | Shaft walls get shape; far wheel black |
| drain_1 | 5.4 | +0.4 | White plate and lamp housing gone; rings still polygons | 5.3 | Light ends in hard circle, front black |
| drain_2 | 6.7 | +0.1 | Crumbs on left beam much weaker, not gone | 6.7 | Hands better, right slab lost |
| fans_1 | 6.8 | +0.2 | Ceiling plates cleaner; squiggles remain on the wall | 7.3 | Shadows of railings, cables and platform |
| fans_2 | 7.1 | +0.1 | Inner ring clean; big frame still cloudy | 6.9 | Frame gone, ring floats in black |
| line_1 | 6.4 | 0 | Identical | 6.0 | Wagons and track are black cutouts |
| line_2 | 5.7 | +0.1 | Front dome round; tanks behind still polygons | 5.7 | Practically the same |
| mist_1 | 6.7 | +0.1 | Big wheel is round now | 6.7 | Handle better, pylon reflections weaker |
| mist_2 | 6.1 | -0.1 | Track sinks into the ground, leading line lost | 6.2 | Puddles reflect the sky |
| power_1 | 6.2 | 0 | Identical | 6.4 | Table and drum stand on the floor |
| power_2 | 6.2 | 0 | Identical | 6.4 | Cabinets readable, less violet spill |
| rim_1 | 7.1 | +0.1 | Unlit lamp head reads as a lamp | 6.8 | House front and tank lost, light blot above |
| rim_2 | 7.3 | +0.3 | Sharp rust on spokes and hub, rim round | 7.3 | Better shadows, but pedestal black |
| ring_1 | 5.8 | +0.2 | Tower and right wall built with floors; slab still empty | 5.7 | Left building black |
| ring_2 | 6.5 | +0.3 | Buildings with floors instead of random plates | 7.2 | Bounce shows towers, much more depth |
| rise_1 | 5.2 | -0.2 | Plaster holes shrunk to scribbles, facade flatter | 5.3 | Slightly calmer light |
| rise_2 | 5.5 | -0.3 | Holes lost their inside, only squiggle lines left | 5.6 | Lamp posts lit, alley readable |
| seam_1 | 5.6 | +0.4 | Lamp on the right shows platform and way | 5.6 | Pipe shadows gained, floor middle darker |
| seam_2 | 6.6 | 0 | Same | 6.9 | Pipes and panels get relief |
| spiral_1 | 5.9 | +0.3 | Crumbs on the box are gone | 6.3 | Hall wall and brackets appear |
| spiral_2 | 6.4 | 0 | Calmer walkway; right half still black | 6.6 | Dome and walls readable; walkway darker |
| stacks_1 | 7.2 | 0 | Identical | 6.9 | Warm light on tower missing, pipes black |
| stacks_2 | 6.2 | 0 | Identical | 6.3 | Lamps light their bays |
| weights_1 | 7.0 | 0 | Identical | 7.4 | Lattice shadows on wall and girder |
| weights_2 | 6.8 | 0 | Identical | 7.1 | Shadow breaks up red deck; some grain |
| wheel_1 | 6.5 | -0.1 | Warm ring good, but right side lost its light | 5.9 | Ring black, stray orange snippets |
| wheel_2 | 7.6 | 0 | Still best view; tower behind is built now | 7.5 | Louvers and trusses lose edges |
