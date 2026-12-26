# Stratum: the world

> [!CAUTION]
> **Spoilers.** This file gives away places, solutions and the big moments of the game. Play it first.

The part of the design that a player should find out alone. Everything else is in `../DESIGN.md`.

## The world

Decided on 2026-12-23. The structure kept building long after anybody told it what for. It is not evil, it just goes on. Nobody explains this, it can only be seen:

- **Size without an end.** The structure is as large as a solar system and filled, not hollow. There is no outside, no sky and no last wall. A single room can be larger than a planet. The player never learns how large it is and never sees an end:
  - No visible floor, last ceiling or last wall. Layers fade into haze.
  - Behind the farthest thing there is always something else, such as a second space seen through a gap.
  - Traveling takes long. Lifts pass many levels nobody ever enters.
- **Built without a plan.** Doors to nowhere, stairs without a goal, balconies nobody can reach. The way the player takes still works, the pointless parts are around it. They must not look like a way on, see "Teaching the limits".
- **Layers grown over older ones.** Newer walls cover older structure, which shows through gaps. Edges are ragged, masses hang down from above. Flat walls in an even grid are the exception.
- **Cables and thick hoses.** They run along walls, sag between them and hang down in bundles. They are also a measure for size: the player stands next to one and then sees the same one far away.
- **Still growing.** Far away, parts move and something is being built. This belongs to the views after the shaft, not into the shaft.
- **Strata.** The world is divided into strata by massive layers. They can be seen once the player is out of the shaft.

**The giant room:** somewhere in the world there is a room so huge that its walls fade out into the mist. In its middle hangs a planet, about like Venus (12,100 km across), that has mostly been harvested. What is left is still at least 8,000 km across, and that is its real size in the map, not a small model close by. It is the biggest wow moment of the game and can be seen from several places, for example from something like a control center. A planet taken apart also shows where the material for all this comes from. In `L_Strata` it is place `blinds`, at minute 105, behind blinds that the player opens. Its surface is 500 km away there, so it is wider than one look, and it does not follow the head like something endlessly far away.

What makes it read as a planet (learned from two judges who had not seen it before): a round edge that the eye can complete, a large part of untouched natural surface, more mist in front of it than in front of the near towers, and no pattern of parallel lines, which looked like wood. The light on it needs a source that can be found: a field of lamps as large as a continent, up on the left.

How this is built in `L_Strata`:

| Rule | How |
|---|---|
| Size without an end | Nine far views along the way, see `WORLD_LOOPS.md`. Behind the farthest thing there is always one more. Shafts and halls have no floor and no ceiling that can be seen. Faint shapes stand inside every glow, or it looks like a lamp on a last wall |
| One country (user, 2026-12-25) | What stands far away has one true place, and every view takes it from there: `Tools/Editor/country.py`. So a player who knows two of the landmarks knows where they are. No view invents a tower of its own. `Tools/run_scripts.sh check_country` compares the views in the finished map |
| Looking back | Places show parts of others the player has been in or will reach, as cheap stand-ins made for that view: the first train still drives over its bridge, machines stand over the crack of `builders`, a lit window in the great wall is the gate that `rise` looks out of |
| Without a plan | Lost doors, stairs that end, balconies. None of them can be reached or seen as the way on |
| Layers | Grown walls as closed skins over old panels, ragged edges, masses that hang down. Panels that are hidden completely are left out |
| Every stratum has its own wall | One look at a wall says where one is: patched concrete in the shaft (rusty at the rim, cool with copper in the power station, ochre with red machines at the crane), riveted sheets with braces in the works, cast bays with drain holes and waterlines in the cisterns, grown ribs in the layer, panels in the mist, tall smooth slabs with deep joints at the planet. `wall_name()` in `round_place.py`, kits `build_kit_walls_*` and `shaft_look.py` |
| Cables, hoses | Thick ones start beside the way and can be followed with the eye into the distance |
| Still growing | Towers, walls and layers that machines build, 100 m to 9 km away. A block takes at least 40 seconds, or it looks like a toy (`AStratumBuilder`, `AStratumDrifter`, `AStratumCarrierLine`) |
| Black against pale | Haze behind the masses, soft and with wisps. A single volume shows its outline, so two or more |
| Traces of people | One or two per place, never explained, never the same group twice: a table for three, a rope with a bucket, a model of the tower out there |

**What makes things look huge:** detail at every size down to the smallest that can just be seen, uneven steps, thin lines instead of girders, more haze towards the bottom, and an object that does not fit into one look. What makes them look like toys: one size of detail, thick cables, clean ends, regular rows of lights.

**Style:** a bit more black shapes against pale haze. Dark blue is the base in the shaft. Every stratum has its own color, material and shapes, see `WORLD_PLAN.md`: rust and warm machines, turquoise water, pale fresh blocks, cold mist, sand-colored light in front of the planet.

**Controls belong to the place they stand in** (wish of the user, 2026-12-24). Levers, wheels, buttons, cranks and chains come in six families, one per stratum, in materials such as enamel, cast iron, bronze, sheet metal and wood. Nothing glows orange to be found. What shows them is their shape, a lamp of the room, and a small amber pilot lamp that is on while there is power and goes out once the control is used.

**Left out:** everything like the reference's Safeguard, Silicon Life, human settlements and weapons. The player stays alone.

## Demo: 10 minutes

One shaft, crossed from a small enclosed start to a far platform visible from the first minute, and a first look at how much bigger the world is.

| Minutes | Beat |
|---|---|
| 0–1 | Dark, tight corridor. Learn to move. Open the first door |
| 1–3 | The door opens onto the shaft. First sight of the distant structure |
| 3–6 | Bridges and stairs along the wall. One ladder. One route blocked by an unpowered mechanism. A door that does not open from this side |
| 6–8 | A jumping part leads to the power station. The lever wakes up the shaft, and somebody left a lamp there. A point of no return leads down to the lift. The starting door becomes a speck, then the lift enters a closed, dark shaft |
| 8–10 | The closed shaft ends and a far bigger space opens: the big reveal. Reach the far platform at its edge. A gondola crosses the shaft and leads back through the door from before. There a card says that the demo is over, with time and falls |

### Size

Estimates, to be corrected with the playtest tracking. Walking speed is 4 m/s on flat and 3 m/s in VR, sprinting 5.6 and 4.3 m/s. A bit less than half of the 10 minutes is walking, the rest is looking around, climbing, lifts, jumping parts and retries.

| | Test level | Demo |
|---|---|---|
| Walking route | about 300 m | 0.8 to 1.1 km |
| Height between lowest and highest point | 70 m | 150 to 200 m |
| Lift | 60 m, 20 s | about 150 m, 50 s, half of it in the closed shaft |
| Space of the big reveal | none | looks 3 to 5 km wide, only its edge can be reached |

The route is folded into about 200 x 200 x 200 m, so the shaft of the test level (200 x 200 x 800 m) is big enough. It feels bigger because the way loops through it, not because the paths are longer.

At the same pace, 1 hour needs about 5 to 6 km of route and 5 hours about 25 to 30 km. Shortcuts and revisited places reduce how much of that has to be built.

**In scope:** one map, door, lever, lift, ladder, lamp, fall recovery, both pawns, comfort settings, player body, jump, sound, light spheres with one shortcut, one jumping part, one point of no return, one big reveal, a few particle effects.

**Out of scope:** AI, combat, carried items, inventory, dialogue, standalone Android.
