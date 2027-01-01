"""`stacks`, place 18 of L_Strata: a mountain of thousands of equal empty cells, 3 m wide. See docs/spoilers/WORLD_PLAN.md. Needs build_kit_stacks.py, build_kit_drain.py for the puddles (and the shared kits).

The mountain is a grid of cells, `solid`. What the way needs is taken out of it, then every face that is left gets the meshes of the kit, 18 cells in one.
Cells one can walk through are built one by one, `near`. Where they lead is written down as ways() and flights(), everything between them is a closed wall.
So that it is not one endless grid, every block of it has its own color, `color_of`, some blocks have larger cells or none at all, and in five places it is broken: BURNT and FELL
are holes, the third is overgrown, the fourth are pipes as thick as a cell that go straight through it, and in the fifth somebody still lives: HOME.
It is wet and overgrown from the start: that is the material of the blocks, puddles() and fringe().

The way (own coordinates, floors of 3 m, x to the east, the cut lies along x between y = -16.5 and -4.5 m):
  Entry     three dark cells. Lamps go on where one walks, and stay on
  Cut       through the whole mountain, 12 m wide, 90 m high. Along its right side, over a row of cells that fell across it to the left side, two floors up, back over
            two cells that stand out of the walls (jump), up again on the right side, through a row of cells to the left once more, and down onto a ledge out of
            two cells that slid out of the wall. Lamps go on ahead by themselves, up to
  Column    Sphere_Stacks, Lever_Column. 19 floors move up by one, then a doorway leads through
  Tree      a hall of 18 x 18 m. Cables grow out of the depth into every cell. Around it and up
  Fork      outside over ledges, gaps, ladders and another fallen row along the wall of the hollow, or inside through dark cells and stairs one row behind
  Roof      Sphere_Roof. Across the hollow one sees the own trail, and then a second line goes on that one did not walk
  Stair     hangs on ropes from an arm 40 m above it, over nothing. Then the door to `chain`
  Ropeway   loop L7: behind the roof stands the other end of the rope that began on the last roof of `dawn`. Lever_Cable sends its cars, see place_mist.py
"""
import importlib
import math
import os
import random
import re
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import place_lib
import round_place as rp
import strata
import build_kit_stacks as kit
import build_kit_cable as ropeway
importlib.reload(place_lib)
importlib.reload(rp)
importlib.reload(kit)
importlib.reload(ropeway)
from place_lib import ACT, COLD, L, WARM

p = place_lib.Place('stacks')
r = p.rng
mix = random.Random('what is in the cells')            # an own one, so that the mountain stays as it is when this changes

# --- To tune ------------------------------------------------------------------------------------

M = kit.M
T = kit.WALL / 2
CABLE = 6.0                             # radius of SM_Cable
LINED = {}                              # cell -> yaw of its lining, for what goes through the ceiling between the ribs
LOW = -20                               # lowest floor that is built. Below it is mist
CUT = (0, 35, -5, -1)                   # cells: x from, to, y from, to (the last ones not included, as everywhere here)
HALL = (25, 31, -13, -7, 1, 13)         # around the tree: x, y and floors
HOLLOW_X, HOLLOW_Y = (35, 60), (-15, 16)
ROOF = (60, 68, -16, -2, 18)            # and its floor
TOWER = (82, 86, -3, 4, 19)             # with the exit in it

COLUMN = (7950.0, -1050.0)              # its middle
COLUMN_Z, COLUMN_UP = 1200.0, 300.0
COLUMN_SPEED, COLUMN_SOFT = 70.0, 40.0

TRAIL = (255, 234, 205)                 # color of the real lights of the trail
TRAIL_LIGHT, TRAIL_RADIUS = 7.5, 1050
SECOND_LINE = 0.38                      # seconds from lamp to lamp

EXIT_X, EXIT_Z = 26000.0, 4500.0


def cx(i):
    return (i + 0.5) * M


def cy(j):
    return j * M


# --- The mountain --------------------------------------------------------------------------------

solid = set()           # (i, j, k)
keep_free = set()       # air that belongs to the way: nothing may grow into it, and the cells beside it are plain ones
keep_there = set()      # what carries or hides something


def cells(i0, i1, j0, j1, k0, k1):
    return ((i, j, k) for i in range(i0, i1) for j in range(j0, j1) for k in range(k0, k1))


def height(i, j):
    """Floors of the mountain above the entrance. None is air."""
    if i < 0 or i > 74 or abs(j) > 29 or CUT[0] <= i < CUT[1] and CUT[2] <= j < CUT[3]:
        return None
    if i < 35:
        d = abs(j + 3)
        h = min(13 + 1.5 * i, 33) - 0.62 * max(0, d - 5)
        if i > 23:
            h = min(h, 33 - 2.1 * (i - 23))
        return h
    if j <= -16:
        return min(13.5 + 0.34 * (i - 35) + 1.7 * (-16 - j), 30 - 0.25 * max(0, -24 - j)) - 1.4 * max(0, i - 71)
    if j >= 16:
        return 6 - 0.12 * (i - 35) - 0.5 * (j - 16)
    if i >= 60:
        return min(18, 15 - 0.8 * (j + 2)) - 2.0 * max(0, i - 68)
    return None


heights = {}
i = 0
while i < 75:
    wide = r.randint(2, 4)
    j = -29
    while j < 30:
        deep = r.randint(2, 5)
        shift = r.choice((-3, -2, -1, -1, 0, 0, 1, 2, 3))
        for a in range(i, min(i + wide, 75)):
            for b in range(j, min(j + deep, 30)):
                h = height(a, b)
                if h is not None:
                    middle = height(min(i + wide // 2, 74), min(j + deep // 2, 29))
                    heights[a, b] = round((h if middle is None or abs(middle - h) > 6 else middle) + shift)
        j += deep
    i += wide
for i in range(60, 68):                 # the roof is flat
    for j in range(-16, -2):
        heights[i, j] = ROOF[4]
for i in range(33, 61):                 # the walls behind both branches are high enough
    for j in range(-19, -15) if i > 34 else range(-19, -7):
        level = 9 + max(0, min(i - 35, 25)) * 0.37
        heights[i, j] = max(heights.get((i, j), 0), round(level + 5 + r.choice((0, 1, 1, 2))))
for (i, j), h in heights.items():
    solid.update((i, j, k) for k in range(LOW, h))
solid.update(cells(67, 74, -25, -16, LOW, 33))          # it carries the arm over the hanging stair
solid.update(cells(69, 75, -17, -1, 29, 32))
solid.update(cells(75, 83, -4, 1, 29, 31))
solid.update(cells(*TOWER[:4], LOW, TOWER[4]))
solid -= set(cells(*HALL))
solid -= set(cells(27, 30, -12, -8, HALL[5], 36))       # open to the sky, so the tree stands black in front of it


def free(i0, i1, j0, j1, k0, k1):
    """Air the way needs."""
    found = set(cells(i0, i1, j0, j1, k0, k1))
    keep_free.update(found)
    solid.difference_update(found)


def there(i0, i1, j0, j1, k0, k1):
    """Cells that have to stand here."""
    found = set(cells(i0, i1, j0, j1, k0, k1))
    solid.update(found)
    keep_there.update(found)


# Along the way, see below: first the ledges, then what they rest on
free(2, 12, -3, -1, 0, 2)               # ledges A and B
free(10, 11, -5, -1, 0, 3)              # the fallen row
free(6, 12, -5, -4, 3, 5)               # ledge C
free(6, 7, -5, -1, 3, 5)                # the jump back
free(10, 27, -3, -1, 4, 8)              # ledges D, E, F
free(18, 23, -5, -3, 5, 8)              # ledge G and the cells that slid out
free(24, 29, -5, -1, LOW, 16)           # the column, and the view of it
free(35, 37, -16, -6, 8, 12)            # the west side of the hollow
free(35, 42, -15, -14, 9, 12)           # the north side, first ledge
free(41, 53, -15, -13, 11, 16)          # the second fallen row and the jump after it
free(51, 60, -15, -14, 15, 21)
free(60, 68, -16, -2, 18, 22)
free(68, 82, -8, 2, 13, 22)             # around the hanging stair
for a in ((25, 31, -8, -7), (25, 31, -13, -12), (25, 26, -13, -7), (30, 31, -13, -7)):
    free(*a, 5, 11)                     # the ledges of the hall
there(6, 7, -5, -4, 2, 3)
there(6, 7, -3, -1, 2, 3)
there(26, 27, -2, -1, 5, 6)             # both sides of the column
there(26, 27, -5, -4, 5, 6)
there(43, 45, -15, -14, 9, 11)          # below and above the second fallen row
there(49, 50, -15, -14, 11, 13)
there(51, 52, -15, -14, 11, 13)

# Nothing is even: whole groups of cells are missing, others stand out
AIR = {(1, 0): '+x', (-1, 0): '-x', (0, 1): '+y', (0, -1): '-y'}


SIDES_OF = {'+x': (1, 0), '-x': (-1, 0), '+y': (0, 1), '-y': (0, -1)}


def surface(k0, k1):
    """Random cell of a face, with the direction out of it."""
    pool = [(c, d) for c in sorted(solid) if k0 <= c[2] < k1 for d in AIR if (c[0] + d[0], c[1] + d[1], c[2]) not in solid and -1 < c[0] + d[0] < 75 and abs(c[1] + d[1]) < 30]
    return pool


glowing = {}            # (cell, side): cells with a cold lamp in them
faces_there = surface(-14, 32)
for n in range(150):
    (i, j, k), (dx, dy) = r.choice(faces_there)
    wide, high, deep = r.randint(2, 5), r.randint(2, 6), r.randint(1, 3)
    bite = n % 5 < 3
    group = set()
    for a in range(wide):
        for b in range(high):
            for c in range(deep if bite else 1):
                group.add((i - dx * c - dy * a, j - dy * c - dx * a, k + b) if bite else (i + dx - dy * a, j + dy - dx * a, k + b))
    if bite:
        group = {c for c in group if c in solid and c not in keep_there}
        # the way, the hall and the outside keep their walls
        if any((c[0] + e, c[1] + f, c[2] + g) in keep_free or (HALL[0] - 2 <= c[0] < HALL[1] + 2 and HALL[2] - 2 <= c[1] < HALL[3] + 2) for c in group for e in (-1, 0, 1) for f in (-1, 0, 1) for g in (-1, 0, 1)):
            continue
        solid -= group
        if deep > 1 and r.random() < 0.8:                       # one lamp in the depth
            back = (i - dx * deep - dy * (wide // 2), j - dy * deep - dx * (wide // 2), k + r.randrange(high))
            glowing[back, AIR[dx, dy]] = True
    elif not any(c in keep_free or (c[0], c[1], c[2] - 1) in keep_free for c in group):
        solid |= {c for c in group if -1 < c[0] < 75 and abs(c[1]) < 30}

# What lost its hold is gone
held = {c for c in solid if c[2] == LOW}
border = list(held)
while border:
    i, j, k = border.pop()
    for c in ((i + 1, j, k), (i - 1, j, k), (i, j + 1, k), (i, j - 1, k), (i, j, k + 1), (i, j, k - 1)):
        if c in solid and c not in held:
            held.add(c)
            border.append(c)
solid = held

# Lit cells by themselves, in uneven groups. They show how far it goes. Not where the trail will be
for (i, j, k), _ in r.sample(surface(-10, 30), 22):
    if (i >= 33 and j <= -7) or i < CUT[1] and CUT[2] - 3 <= j < CUT[3] + 2:
        continue
    for a, b in ((0, 0), (0, 1), (1, 0), (1, 1), (0, 2))[:r.randint(1, 5)]:
        for side, (dx, dy) in SIDES_OF.items():
            c = (i + (a if dy else 0), j + (a if dx else 0), k + b)
            if c in solid and (c[0] + dx, c[1] + dy, c[2]) not in solid and r.random() < 0.8:
                glowing[c, side] = True
# In the cut they are set by hand: far away between the walls, first seen from the first ledge
for side, group in (('+y', ((20, 10), (20, 11), (21, 10), (26, 4), (27, 4), (27, 5), (30, 13), (31, 1), (31, 2), (32, 9), (32, 10), (33, 9), (23, -3), (24, -3), (24, -4),
                             (8, -3), (9, -3), (9, -4), (5, -6), (6, -6), (12, -8), (12, -9))),
                    ('-y', ((23, 12), (24, 12), (24, 13), (29, 3), (30, 3), (31, 10), (32, 10), (32, 11), (28, -4), (13, 1), (14, 1), (14, 2), (13, 2), (15, 2)))):
    for i, k in group:
        c = (i, CUT[2] - 1 if side == '+y' else CUT[3], k)
        solid.add(c)
        glowing[c, side] = True
for j, k in ((-5, 5), (-4, 5), (-4, 6), (-3, 11), (-2, 11), (-2, 12), (-3, 0), (-5, 14)):        # and at its end, behind the hollow
    solid.add((60, j, k))
    glowing[(60, j, k), '-x'] = True

# Somebody still lives in four of them, on the left of the cut before the fallen row: warm light, a balcony, washing, a stove pipe. See 'Home' below
HOME = {(7, CUT[2] - 1, 1): 'Home', (8, CUT[2] - 1, 1): 'Table', (7, CUT[2] - 1, 2): 'Cloth', (8, CUT[2] - 1, 2): 'Bed'}
for c in HOME:
    solid.add(c)
    glowing[c, '+y'] = True

# And one across from the balcony, between the cold ones
ACROSS = {(14, CUT[3], 2): 'Home'}

# Four large breaks in the grid. They come last, so that the mountain around them stays as it was
BURNT = (8, 14, -9, -5, 6, 11)          # in the cut on the left, over the ledge after the fallen row
FELL = (60, 64, -13, -6, 4, 13)         # the wall below the roof, across from the fork
BLACK = (24, 35, 3, 11, -8, 40)         # and a whole block that burned, on the far side of the hollow. Seen from the fork's ledges and from the roof
rough = random.Random('breaks')


def torn(box, deep):
    """Takes a hole with uneven edges out of a wall. `deep`: (axis, sign) into the wall."""
    i0, i1, j0, j1, k0, k1 = box
    gone = set()
    for c in cells(*box):
        edge = min([c[2] - k0, k1 - 1 - c[2]] + ([c[0] - i0, i1 - 1 - c[0]] if deep[0] else [c[1] - j0, j1 - 1 - c[1]]))
        inner = (c[deep[0]] - (i0, j0)[deep[0]]) if deep[1] > 0 else ((i1, j1)[deep[0]] - 1 - c[deep[0]])
        if (edge > 0 or rough.random() < 0.45) and inner < 4 - (rough.random() < 0.4) - (edge < 1):
            gone.add(c)
    gone = {c for c in gone if c in solid and c not in keep_there and not any((c[0] + e, c[1] + g, c[2] + h) in keep_free for e in (-1, 0, 1) for g in (-1, 0, 1) for h in (-1, 0, 1))}
    solid.difference_update(gone)
    for c, side in list(glowing):
        if c in gone:
            del glowing[c, side]
    return gone


HOLES = torn(BURNT, (1, -1)) | torn(FELL, (0, 1))         # dark inside, whatever color the wall around them has
for c, side in (((10, -10, 8), '+y'), ((11, -10, 8), '+y'), ((64, -11, 7), '-x'), ((64, -10, 7), '-x'), ((64, -10, 8), '-x')):          # and far in there somebody still has light
    if c in solid:
        glowing[c, side] = True

# --- Cells one can stand in ------------------------------------------------------------------------

near, walls, no_floor, bare = set(), {}, set(), set()
SIDES = {'+x': (1, 0), '-x': (-1, 0), '+y': (0, 1), '-y': (0, -1)}
OUT = {'+x': 0, '-x': 180, '+y': 90, '-y': -90}


def key(c, side):
    i, j, k = c
    return {'+x': ('x', i + 1, j, k), '-x': ('x', i, j, k), '+y': ('y', i, j + 1, k), '-y': ('y', i, j, k)}[side]


def between(a, b):
    return next(s for s, d in SIDES.items() if (a[0] + d[0], a[1] + d[1]) == (b[0], b[1]))


def room(c, **sides):
    """`sides`: xp, xm, yp, ym = 'open', 'door', 'shut', 'slit', 'half' (a parapet), 'low' (a lower one) or 'plain'"""
    near.add(c)
    for name, kind in sides.items():
        walls[key(c, ('+' if name[1] == 'p' else '-') + name[0])] = kind
    return c


def ways(*path, kind='door'):
    for a in path:
        near.add(a)
    for a, b in zip(path, path[1:]):
        walls[key(a, between(a, b))] = kind


def flight(a, side):
    """Stairs up from cell `a`, over the next two. Returns the cell where they end."""
    (dx, dy), (i, j, k) = SIDES[side], a
    one, two = (i + dx, j + dy, k), (i + 2 * dx, j + 2 * dy, k)
    end = (i + 3 * dx, j + 3 * dy, k + 1)
    up = [(c[0], c[1], k + 1) for c in (one, two)]
    near.update((a, one, two, *up, end))
    no_floor.update(up)
    bare.update((one, two, *up))
    for b, c in ((a, one), (one, two), (up[0], up[1]), (up[1], end)):
        walls[key(b, side)] = 'open'
    walls[key(up[0], {'+x': '-x', '-x': '+x', '+y': '-y', '-y': '+y'}[side])] = 'plain'
    p.add('Stairs', 'SM_Stacks_Stair', *start_of(one, side), yaw=OUT[side], collide=True)
    return end


def start_of(c, side):
    dx, dy = SIDES[side]
    return cx(c[0]) - dx * M / 2, cy(c[1]) - dy * M / 2, c[2] * M


# Entry
room((0, 0, 0), xm='open')
ways((0, 0, 0), (1, 0, 0), (2, 0, 0), (2, -1, 0))
room((2, 0, 0), xp='half')                      # behind it is the first cell with light in it
room((2, -1, 0), ym='open')
# Beside ledge A, through three cells, and beside ledge B
room((3, -1, 0), ym='half')
room((4, -1, 0), ym='shut')
room((5, -1, 0), ym='open')
ways((5, -1, 0), (6, -1, 0), (7, -1, 0), (8, -1, 0))
room((6, -1, 0), ym='slit')
room((7, -1, 0), ym='shut', yp='half')
for j in range(0, 5):                           # a look through five empty cells
    room((7, j, 0), yp='door' if j < 4 else 'shut')
room((8, -1, 0), ym='open')
room((9, -1, 0), ym='slit')
room((10, -1, 0), ym='shut')
# The left side, two floors up
room((10, -6, 1), yp='open')
ways((10, -6, 1), (10, -7, 1))
A = flight((10, -7, 1), '+x')                   # (13, -7, 2)
ways(A, (13, -6, 2))
room((13, -6, 2), yp='half')
B = flight((13, -6, 2), '-x')                   # (10, -6, 3)
for c, kind in (((12, -6, 2), 'slit'), ((11, -6, 2), 'shut'), ((12, -6, 3), 'half'), ((11, -6, 3), 'slit')):
    room(c, yp=kind)
room(B, yp='open')
for i, kind in ((9, 'shut'), (8, 'half'), (7, 'slit')):         # beside ledge C
    room((i, -6, 3), yp=kind)
room((6, -6, 3), yp='shut')
# The right side again
room((6, -1, 3), ym='open')
ways((6, -1, 3), (7, -1, 3))
C = flight((7, -1, 3), '+x')                    # (10, -1, 4)
for c, kind in (((8, -1, 3), 'slit'), ((9, -1, 3), 'shut'), ((8, -1, 4), 'shut'), ((9, -1, 4), 'half')):
    room(c, ym=kind)
room(C, ym='open')
for i, kind in ((11, 'shut'), (12, 'slit'), ):
    room((i, -1, 4), ym=kind)
for i, kind in ((11, 'half'), (12, 'shut'), (13, 'shut'), (14, 'open'), (15, 'slit'), (21, 'shut'), (22, 'half'), (23, 'shut'), (24, 'slit'), (25, 'shut'), (26, 'shut')):
    room((i, -1, 5), ym=kind)
room((14, -1, 5), yp='slit')
# A row of cells from wall to wall, and stairs behind the left one
ways((15, -2, 5), (15, -3, 5), (15, -4, 5), (15, -5, 5), (15, -6, 5))
room((15, -2, 5), xm='door', xp='half')
room((15, -3, 5), xm='half', xp='open')
room((15, -4, 5), xm='slit', xp='half')
room((15, -5, 5), xm='shut', xp='slit')
P = flight((15, -6, 5), '+x')                   # (18, -6, 6)
for c, kind in (((16, -6, 5), 'slit'), ((17, -6, 5), 'shut'), ((16, -6, 6), 'shut'), ((17, -6, 6), 'half'), (P, 'open'), ((19, -6, 6), 'shut'), ((20, -6, 6), 'half')):
    room(c, yp=kind)
# Both sides of the column
room((26, -2, 5), xm='open', ym='open', xp='half')
room((26, -5, 5), yp='open', xm='slit', xp='shut')
ways((26, -5, 5), (26, -6, 5), (26, -7, 5))
room((26, -7, 5), ym='door')
# Out of the hall, and the fork
room((31, -8, 8), xm='door')
ways((31, -8, 8), (32, -8, 8), (33, -8, 8), (34, -8, 8))
room((34, -8, 8), xp='open')
for j, kind in ((-7, 'half'), (-9, 'slit'), (-10, 'shut')):
    room((34, j, 8), xp=kind)
for j, kind in ((-13, 'shut'), (-14, 'slit'), (-15, 'shut')):
    room((34, j, 9), xp=kind)

for c, side, kind in (((25, -7, 5), 'ym', 'shut'), ((24, -8, 5), 'xp', 'slit'), ((24, -9, 5), 'xp', 'shut'), ((24, -12, 6), 'xp', 'half'), ((24, -13, 6), 'xp', 'shut'),
                      ((25, -14, 6), 'yp', 'half'), ((26, -14, 6), 'yp', 'shut'), ((29, -14, 7), 'yp', 'slit'), ((30, -14, 7), 'yp', 'shut'),
                      ((31, -13, 7), 'xm', 'shut'), ((31, -12, 7), 'xm', 'half'), ((31, -9, 8), 'xm', 'shut')):
    room(c, **{side: kind})

# Outside: what stands behind the ledges
for i, kind in ((35, 'shut'), (36, 'open'), (37, 'slit'), (38, 'shut'), (39, 'half'), (40, 'shut'), (41, 'shut')):
    room((i, -16, 9), yp=kind)
room((40, -16, 11), yp='open')
ways((40, -16, 11), (41, -16, 11), (42, -16, 11))
room((41, -16, 11), yp='slit')
room((42, -16, 11), yp='open')
room((51, -16, 15), yp='open')
ways((51, -16, 15), (52, -16, 15))
room((52, -16, 15), yp='open')
for i, kind in ((55, 'half'), (56, 'shut')):
    room((i, -16, 16), yp=kind)
room((57, -16, 17), yp='shut')
room((59, -16, 18), yp='shut')
room((46, -16, 12), yp='shut')
room((50, -16, 13), yp='shut')

# Inside: one row behind, always a floor or more above the other way. `window`: the cell in front of it, open to the hollow, so its lamp can be seen from the roof
def window(c, front='half', back='open'):
    i, j, k = c
    if j == -17:
        room((i, -16, k), yp=front, ym=back)
        return (i, -16, k)
    room((34, j, k), xp=front, xm=back)
    return (34, j, k)


ways((33, -8, 8), (33, -9, 8), (33, -10, 8), (33, -11, 8))
D = flight((33, -11, 8), '-y')                  # (33, -14, 9)
E = flight(D, '-y')                             # (33, -17, 10)
F = flight(E, '+x')                             # (36, -17, 11)
ways(F, (37, -17, 11))
G = flight((37, -17, 11), '+x')                 # (40, -17, 12)
ways(G, (41, -17, 12))
H = flight((41, -17, 12), '+x')                 # (44, -17, 13)
ways(H, (45, -17, 13))
I = flight((45, -17, 13), '+x')                 # (48, -17, 14)
ways(I, (49, -17, 14))
J = flight((49, -17, 14), '+x')                 # (52, -17, 15)
ways(J, (53, -17, 15))
K = flight((53, -17, 15), '+x')                 # (56, -17, 16)
N = flight(K, '+x')                             # (59, -17, 17)
ways(N, (59, -18, 17))
O = flight((59, -18, 17), '+x')                 # (62, -18, 18)
ways(O, (62, -17, 18), (62, -16, 18))
room((62, -16, 18), yp='open')
room((61, -16, 18), yp='shut', xm='shut')
room((63, -16, 18), yp='shut', xp='shut')
WINDOWS = {c: window(c, *more) for c, *more in (((33, -10, 8), 'half'), ((33, -11, 8), 'slit', 'half'), ((33, -14, 9), 'slit', 'half'), ((36, -17, 11), 'half'), ((37, -17, 11), 'low'),
           ((40, -17, 12), 'half'), ((44, -17, 13), 'half'), ((45, -17, 13), 'slit', 'half'), ((48, -17, 14), 'half'), ((49, -17, 14), 'half'), ((53, -17, 15), 'half', 'half'),
           ((58, -17, 17), 'half', 'half'))}
room((41, -17, 12), ym='open')                  # the chimney: a look down where five floors are missing
for k in range(7, 14):
    room((41, -18, k))
    if k > 7:
        no_floor.add((41, -18, k))
    bare.add((41, -18, k))

# The exit
ways((82, 0, 15), (83, 0, 15), (84, 0, 15), (85, 0, 15))
room((82, 0, 15), xm='open')
room((82, -1, 15), xm='half')
room((82, 1, 15), xm='shut')
room((84, 0, 15), ym='slit')
room((84, -1, 15), ym='half', yp='slit')
room((85, 0, 15), xp='open')

for c in near:
    solid.discard(c)
taken = solid | near


def build_near():
    slabs = {c for c in near if c not in no_floor} | {(i, j, k + 1) for i, j, k in near if (i, j, k + 1) not in no_floor}
    for i, j, k in sorted(slabs):
        e = {s: 0 if (i + d[0], j + d[1], k) in slabs else T for s, d in SIDES.items()}
        p.block('Cells_Wet', i * M - e['-x'], (i + 1) * M + e['+x'], cy(j) - M / 2 - e['-y'], cy(j) + M / 2 + e['+y'], k * M - kit.WALL, k * M)
    corners, done = set(), set()
    niches = {}             # cells of the mountain one looks into from inside. Behind them is nothing but the backs of its faces, so they get walls of their own
    for c in sorted(near):
        i, j, k = c
        corners.update((a, b, k) for a in (i, i + 1) for b in (j, j + 1))
        for side in SIDES:
            q = key(c, side)
            if q in done:
                continue
            done.add(q)
            x, y = (q[1] * M, cy(q[2])) if q[0] == 'x' else (cx(q[1]), (q[2] - 0.5) * M)
            z, yaw = k * M, 0 if q[0] == 'x' else 90
            kind = walls.get(q, 'shut')
            if kind == 'shut' and r.random() < 0.3 and (i + SIDES[side][0], j + SIDES[side][1], k) in solid:
                kind = 'plain'
            if kind in ('door', 'shut', 'slit'):
                p.add('Cells', {'door': 'SM_Stacks_Frame', 'shut': 'SM_Stacks_Shut', 'slit': 'SM_Stacks_Slit'}[kind], x, y, z, yaw=yaw, collide=True)
            elif kind in ('plain', 'half', 'low'):
                high = {'plain': kit.CLEAR, 'half': 104, 'low': 84}[kind]
                a, b = (T - 2, kit.CLEAR / 2) if q[0] == 'x' else (kit.CLEAR / 2, T - 2)
                p.block('Cells_Wet', x - a, x + a, y - b, y + b, z, z + high)
                if kind != 'plain':
                    a, b = (T + 4, kit.CLEAR / 2 - 1) if q[0] == 'x' else (kit.CLEAR / 2 - 1, T + 4)
                    p.block('Cells_Wet', x - a, x + a, y - b, y + b, z + high - 2, z + high + 6)
            if c in no_floor and (i + SIDES[side][0], j + SIDES[side][1], k) not in no_floor:       # where the slab is missing, its edge still runs around
                a, b = (T - 1, kit.CLEAR / 2) if q[0] == 'x' else (kit.CLEAR / 2, T - 1)
                p.block('Cells_Wet', x - a, x + a, y - b, y + b, z - kit.WALL + 1, z - 1)
        if c not in bare:
            LINED[c] = r.choice((0, 90, 180, 270))
            p.add('Cells', 'SM_Stacks_Lining', cx(i), cy(j), k * M, yaw=LINED[c])
        for side, d in SIDES.items():
            q = (i + d[0], j + d[1], k)
            if q in solid and q != (3, 0, 0) and walls.get(key(c, side)) in ('slit', 'half', 'low', 'open'):          # that one has a face of its own, see below
                niches.setdefault(q, set()).add(side)
    for (i, j, k), sides in sorted(niches.items()):
        x0, x1, y0, y1, z0, z1 = i * M + 3, (i + 1) * M - 3, cy(j) - M / 2 + 3, cy(j) + M / 2 - 3, k * M - 6, k * M + kit.CLEAR + 6
        p.block('Cells_Wet', x0, x1, y0, y1, z0 - 12, z0)
        p.block('Cells_Wet', x0, x1, y0, y1, z1, z1 + 12)
        for side, box in (('+x', (x1 - 12, x1, y0, y1)), ('-x', (x0, x0 + 12, y0, y1)), ('+y', (x0, x1, y1 - 12, y1)), ('-y', (x0, x1, y0, y0 + 12))):
            if {'+x': '-x', '-x': '+x', '+y': '-y', '-y': '+y'}[side] not in sides:
                p.block('Cells_Wet', *box, z0, z1)
    print(f'Stratum Stacks: {len(niches)} cells of the mountain closed behind openings of the way: {sorted(niches)}')
    for i, j, k in sorted(corners):
        p.block('Cells_Wet', i * M - T, i * M + T, (j - 0.5) * M - T, (j - 0.5) * M + T, k * M - (1 if (i, j, k) not in slabs else 0), k * M + kit.CLEAR)


build_near()

# --- Faces of the mountain ----------------------------------------------------------------------


ENDS = []               # of the cables in the hall, see tree() in build_kit_stacks.py
kit.tree(ENDS)
BRANCHES = set()        # (cell, side): where one of them goes in. Nothing hangs in front of these
for points, _ in ENDS:
    at = [(HALL[0] + HALL[1]) / 2 * M + points[-1][0], ((HALL[2] + HALL[3]) / 2 - 0.5) * M + points[-1][1]]
    ax = 0 if abs(points[-1][0]) > abs(points[-1][1]) else 1
    at[ax] = at[ax] - points[-1][ax] + math.copysign(kit.HALF_HALL + M / 2, points[-1][ax])
    BRANCHES.add(((math.floor(at[0] / M), math.floor(at[1] / M + 0.5), math.floor(points[-1][2] / M)), ('-' if points[-1][ax] > 0 else '+') + 'xy'[ax]))
FILLED = ('Bed', 'Shelf', 'Cloth', 'Pipes', 'Broken')
LIT = ('Bed', 'Shelf', 'Table', 'Stove', 'Cloth')              # Cloth is a silhouette, the others are not
coarse = {(i // 3, j // 3, k // 3) for i, j, k in keep_free}
close = {(a + x, b + y, c + z) for a, b, c in coarse for x in range(-4, 5) for y in range(-4, 5) for z in range(-4, 5)}         # up to 40 m from the way


def build_faces():
    planes = {}
    for i, j, k in solid:
        for side, (dx, dy) in SIDES.items():
            c = (i + dx, j + dy, k)
            if c in taken:
                continue
            u, plane = (j, i) if dx else (i, j)
            planes.setdefault((side, plane), {})[u, k] = c in keep_free or ((i, j, k), side) in glowing or ((i, j, k), side) in opened
    in_light = {}                                       # what the lit cells have: the ones around never have the same
    count = {'larger': 0, 'blind': 0, 'large': 0, 'small': 0, 'double': 0, 'deep': 0}
    for (side, plane), mask in sorted(planes.items()):
        dx, dy = SIDES[side]
        left = {q for q, plain in mask.items() if not plain}
        # 3 cm in front of the block: at a corner the side of a wall otherwise lies in one plane with the front of the wall around the corner, and all corners of the mountain flicker
        reach = ((plane + (dx > 0)) * M if dx else (plane + (0.5 if dy > 0 else -0.5)) * M) + 3.0 * (dx + dy)
        bag = []

        def put(mesh, u, k, wide, out=0.0, group=None, mirror=1, scale=1.0):
            low = -1.0 - ((plane * 7 + u * 3 + k * 5) % 11) * 0.3                    # never in one plane with a ledge
            out += ((plane + u * 5 + k * 3) % 7) * 0.7                               # nor with the wall above it and beside it, they overlap a little
            middle = (u + (wide - 1) / 2) * M + (0 if dx else M / 2)
            at = (reach + dx * out, middle) if dx else (middle, reach + dy * out)
            c = (plane, u + wide // 2, k) if dx else (u + wide // 2, plane, k)
            p.add(group or tinted('Faces', c if wide == 1 else (c[0], c[1], k + wide), (dx, dy, 0)), mesh, *at, k * M + low, yaw=OUT[side], scale=(1, mirror * scale, scale), collide=not group)

        def something():
            """All of them once before one comes again."""
            if not bag:
                bag.extend(FILLED + ('A',))
                mix.shuffle(bag)
            return bag.pop()

        def lit_with(c):
            around = [what for q, what in in_light.items() if math.dist(q, c) < 4.5]
            what = min(mix.sample(LIT, len(LIT)), key=around.count)
            in_light[c] = what
            return what

        def nearby(u, k):
            i, j = (plane, u) if dx else (u, plane)
            return (i // 3, j // 3, k // 3) in close

        span = range(min(q[0] for q in mask), max(q[0] for q in mask) + 1)
        for n in (6, 5, 4):                             # here and there the cells are larger, so that the eye finds something else than one grid
            for k in range(LOW, 36 - n):
                for u in span:
                    block = [(u + a, k + b) for a in range(n) for b in range(2 * n)]
                    if (u, k) not in left or not all(q in left for q in block) or random.Random(f'larger {side} {plane} {u} {k}').random() > 0.009:
                        continue
                    left.difference_update(block)
                    put('SM_Stacks_Wall_E', u, k, n, scale=n / 3)
                    count['larger'] += 1
        for k in range(LOW, 36):
            for u in span:
                block = [(u + a, k + b) for a in range(3) for b in range(6)]
                if (u, k) in left and all(q in left for q in block):
                    left.difference_update(block)
                    r.choice('ABC')                             # keeps the numbers after it as they were
                    what, out = mix.choice('ABCB'), r.choice((0, 0, 8, 18, 30, 46))
                    if random.Random(f'blind {side} {plane // 3} {(u + k // 6) // 6} {k // 12}').random() < 0.16:         # two next to each other, more often than one alone
                        put('SM_Stacks_Wall_Blind', u, k, 3, out)
                        count['blind'] += 1
                        continue
                    put(f'SM_Stacks_Wall_{what if nearby(u + 1, k + 3) else "E"}', u, k, 3, out)
                    count['large'] += 1
        first = 1 if side in ('+x', '-y') else -1               # the cell that lies at +Y of a mesh turned to this side
        done = set()
        for (u, k), plain in sorted(mask.items()):
            if plain or (u, k) in left:
                cell = (plane, u, k) if dx else (u, plane, k)
                lit = (cell, side) in glowing
                open_ = lit or (cell, side) in opened or r.random() < 0.6
                if (u, k) in done:
                    continue
                count['small'] += 1
                chance = mix.random()
                if not plain and chance < 0.14:                 # two in one
                    other = (u + first, k) if chance < 0.07 else (u, k + 1)
                    if other in left and other not in done:
                        done.add(other)
                        put('SM_Stacks_Face_Wide' if chance < 0.07 else 'SM_Stacks_Face_High', u, k, 1)
                        count['double'] += 1
                        continue
                fill = 'A' if lit or not nearby(u, k) else ('Bed', 'A')[(u + k) % 2] if (cell, side) in opened else something()          # nothing in front of a lamp
                if (cell, side) in BRANCHES and fill in ('Cloth', 'Broken'):
                    fill = 'A'
                put(f'SM_Stacks_Face_{fill}' if open_ else 'SM_Stacks_Face_B', u, k, 1)
                if lit:
                    what = HOME.get(cell)
                    if cell in ACROSS:                          # these two keep the numbers after it as they were
                        lit_with(cell)
                        mix.choice((1, -1))
                        what = ACROSS[cell]
                    put(f'SM_Stacks_Lit_{what or lit_with(cell)}', u, k, 1, group='Lit_Warm' if what else 'Lit', mirror=1 if what else mix.choice((1, -1)))
        # Below the last floor it goes on, larger than it is. Finer where one sees it from the cable car
        fine = side == '+x' and plane > 58 or dy and (plane > 25 or plane < -25)
        most, size, floors = (5, 1.75, 5) if fine else (8, 3, 1)
        row = sorted(u for u, k in mask if k == LOW)
        while row:
            n = 1
            while n < len(row) and n < most and row[n] == row[0] + n:
                n += 1
            middle = (row[0] + (n - 1) / 2) * M + (0 if dx else M / 2)
            for q in range(floors):
                p.add(tinted('Faces', (plane, row[0], LOW) if dx else (row[0], plane, LOW)), 'SM_Stacks_Wall_E', *((reach, middle) if dx else (middle, reach)), LOW * M - 1800 * size * (q + 1) - 2, yaw=OUT[side], scale=(1, n / 3, size))
                count['deep'] += 1
            row = row[n:]
    return count


def build_slabs():
    """Tops and undersides, as few plates as possible."""
    for up in (1, -1):
        levels = {}
        for i, j, k in solid:
            if (i, j, k + up) not in taken and not (up < 0 and k <= LOW):
                levels.setdefault(k, set()).add((i, j))
        for k, open_ in sorted(levels.items()):
            for i, j in sorted(open_):
                if (i, j) not in open_:
                    continue
                a = b = 1
                color = color_of((i, j, k))
                fits = {(i + c, j + d) for c in range(8) for d in range(8) if (i + c, j + d) in open_ and color_of((i + c, j + d, k)) == color}
                while (i + a, j) in fits and a < 8:
                    a += 1
                while b < 8 and all((i + c, j + b) in fits for c in range(a)):
                    b += 1
                open_ -= {(i + c, j + d) for c in range(a) for d in range(b)}
                x0, x1, y0, y1 = i * M - 2, (i + a) * M + 2, (j - 0.5) * M - 2, (j + b - 0.5) * M + 2
                z = (k + 1) * M + r.uniform(0.4, 1.8) if up > 0 else k * M - r.uniform(0.4, 1.8)            # a little over the edges of the cells, never two in one plane
                p.block(tinted('Slabs', (i, j, k), (0, 0, up)), x0, x1, y0, y1, z - 30 if up > 0 else z, z if up > 0 else z + 30)
                if up > 0 and not any((i + c, j + d, k + 1) in keep_free for c in range(a) for d in range(b)):
                    for _ in range(r.randint(0, 2)):                        # what stands on roofs
                        w, d, h = r.uniform(40, 220), r.uniform(40, 160), r.uniform(20, 170)
                        x, y = r.uniform(x0 + w / 2, x1 - w / 2), r.uniform(y0 + d / 2, y1 - d / 2)
                        p.block(tinted('Things', (i, j, k), (0, 0, up)), x - w / 2, x + w / 2, y - d / 2, y + d / 2, z - 1, z + h, False)


# These lamps go on by themselves, across the cut and always ahead, up to where the way will be
AHEAD = [(15, 7), (16, 7), (17, 8), (18, 8), (19, 7), (20, 8), (21, 8), (22, 8), (23, 7), (24, 7), (25, 6)]
opened = {((i, CUT[2] - 1, k), '+y') for i, k in AHEAD}
for cell_, _ in opened:
    solid.add(cell_)
COLORS, EDGES = {}, {}


def color_of(c):
    """A name from TINTS of the kit. The edges between them are uneven."""
    i, j, k = c
    if (i, j, k) not in COLORS:
        group = i // 2, j // 2, k // 2
        if group not in EDGES:
            d = random.Random(f'edge {group}')
            EDGES[group] = d.choice((-1, 0, 0, 1)), d.choice((-1, 0, 0, 1)), d.choice((-1, 0, 0, 1, 2))
        a, b, e = EDGES[group]
        i, j, k = i + a, j + b, k + e
        found = None
        for name, (i0, i1, j0, j1, k0, k1) in (('Burnt', (7, 15, -30, -5, 5, 14)), ('Burnt', BLACK), ('Moss', (15, 24, -30, -5, 9, 40)), ('Moss', (13, 21, -1, 8, 8, 24)), ('Moss', (34, 46, 12, 30, -30, 40)),
                                               ('Slate', (59, 80, -14, -5, -30, 40)), ('Ochre', (59, 80, -5, 4, -30, 40)), ('Ochre', (26, 34, -30, -5, -8, 12))):
            if i0 <= i < i1 and j0 <= j < j1 and k0 <= k < k1:
                found = name
                break
        if found is None:                               # by chance, in blocks of about 7 x 6 x 9 cells that don't stand in line
            shift = 3 * (k // 9)
            found = random.Random(f'block {(i + shift) // 7} {(j + shift) // 6} {k // 9}').choices(('Wet', 'Slate', 'Ochre', 'Moss', 'Burnt'), (53, 22, 12, 10, 3))[0]
        COLORS[c] = found
    return COLORS[c]


def tinted(group, c, out=(0, 0, 0)):
    name = 'Burnt' if tuple(a + b for a, b in zip(c, out)) in HOLES else color_of(c)
    return f'{group}_{name}'


COUNT = build_faces()
build_slabs()

# --- Ledges, and what lies across --------------------------------------------------------------------


def straight(group, a, b, wide, high=None, longest=1400):
    """A bar from a to b in pieces, because the mist is worked out per vertex."""
    far = math.dist(a, b)
    n = max(1, math.ceil(far / longest))
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    pitch = math.degrees(math.atan2(b[2] - a[2], math.hypot(b[0] - a[0], b[1] - a[1])))
    for q in range(n):
        at = [a[k] + (b[k] - a[k]) * (q + 0.5) / n for k in range(3)]
        p.add(group, 'SM_Block', *at, yaw=yaw, pitch=pitch, scale=(far / n / 100, wide / 100, (high or wide) / 100))


def rope(group, a, b, thick=1.0):
    """The cable of the kit between two points, in pieces of 15 m at most."""
    far = math.dist(a, b)
    n = max(1, math.ceil(far / 1500))
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    pitch = math.degrees(math.atan2(b[2] - a[2], math.hypot(b[0] - a[0], b[1] - a[1])))
    for q in range(n):
        p.add(group, 'SM_Cable', *(a[k] + (b[k] - a[k]) * q / n for k in range(3)), yaw=yaw, pitch=pitch, scale=(far / n / 1000, thick, thick))


def stair(x, y, z, yaw, wall=None):
    """One of the kit outside. `wall`: the direction to the wall that holds it."""
    p.add('Stairs', 'SM_Stacks_Stair', x, y, z, yaw=yaw, collide=True)
    if wall is None:
        return
    a, b = math.radians(yaw), math.radians(wall)
    for t in (150, 450):
        sx, sy, top = x + t * math.cos(a), y + t * math.sin(a), z + t / 2 - 40
        p.turned('Stairs/Arms', sx + 5 * math.cos(b), sy + 5 * math.sin(b), top, 240, 22, 26, wall, collide=False)
        p.turned('Stairs/Arms', sx + 70 * math.cos(b), sy + 70 * math.sin(b), top - 25, 110, 18, 60, wall, collide=False)


def fringe(side, plane, u, z, long=300.0, deep=1.0):
    """Moss that hangs from an edge at `plane`. `u`: its middle along the edge."""
    p.add('Vines', 'SM_Stacks_Moss', *((u, plane) if side[1] == 'y' else (plane, u)), z, yaw=OUT[side], scale=(1, rough.choice((1, -1)) * long / 300, deep))


def ledge(group, side, plane, u0, u1, z, wide=360, rails=()):
    """Like the one of place_lib.py, but on slanted corbels at uneven distances, and moss grows over its edge."""
    out = 1 if side[0] == '+' else -1
    turned = side[1] == 'y'

    def box(a0, a1, d0, d1, low, high):
        d0, d1 = sorted((plane + out * d0, plane + out * d1))
        p.block(f'{group}_Wet', *((a0, a1, d0, d1) if turned else (d0, d1, a0, a1)), low, high)

    box(u0, u1, -20, wide, z - 40, z)
    box(u0 + 6, u1 - 6, wide - 46, wide - 14, z - 70, z - 39)               # a beam below the edge
    u = u0 + mix.uniform(26, 60)
    while u < u1 - 20:
        d = plane + out * 1.0
        p.add(f'{group}_Wet', 'SM_Stacks_Corbel', *((u, d) if turned else (d, u)), z - 39, yaw=OUT[side], scale=((wide - 40) / 176, mix.choice((1, 1, 1.5)), mix.choice((0.8, 1, 1))))
        step = mix.choice((170, 260, 330, 390))
        u = u1 - 34 if u < u1 - 120 < u + step else u + step
    u = u0 + rough.uniform(0, 160)
    while u < u1 - 110:
        long = min(rough.uniform(120, 420), u1 - 4 - u)
        fringe(side, plane + out * (wide - 1), u + long / 2, z - rough.uniform(0.0, 0.6), long, rough.uniform(0.6, 1.5))
        u += long + rough.choice((20, 90, 240, 420))
    for a, b in rails:
        d = plane + out * (wide - 9)
        p.rail(f'{group}/Rail', *((a, d, b, d) if turned else (d, a, d, b)), z)


RIGHT, LEFT = (CUT[3] - 0.5) * M, (CUT[2] - 0.5) * M            # -450 and -1650
ledge('Ledge_A', '-y', RIGHT, 590, 1810, 0, 200, rails=((590, 1190),))
ledge('Ledge_B', '-y', RIGHT, 2390, 3350, 0, 200, rails=((2720, 2990),))
FALL_1 = math.degrees(math.asin(300 / 1055.0))                  # across the cut, up by one floor
p.add('Fallen_Wet', 'SM_Stacks_Fallen', 3150, LEFT - 5 + kit.FALLEN * math.cos(math.radians(FALL_1)), 300 - kit.FALLEN * math.sin(math.radians(FALL_1)), yaw=-90, pitch=FALL_1, collide=True)
ledge('Ledge_C', '+y', LEFT, 2090, 3310, 900, 200, rails=((2500, 3000),))
ledge('Ledge_D', '-y', RIGHT, 2990, 3310, 1200, 200, rails=((2990, 3300),))
stair(3300, RIGHT - 118, 1200, 0, 90)
ledge('Ledge_E', '-y', RIGHT, 3890, 4490, 1500, 200, rails=((3890, 4190),))
ledge('Ledge_G', '+y', LEFT, 5390, 6232, 1800, 200, rails=((5700, 6232),))
ledge('Ledge_F', '-y', RIGHT, 6200, 7784, 1500, 300, rails=((6660, 7784),))
# Two cells that slid out of the wall, one meter lower than the others
SLID = (6310, 6602, LEFT - 60, LEFT + 590, 1700)
sx0, sx1, sy0, sy1, sz = SLID
for x, z in ((6230, 1767), (6270, 1733)):
    p.block('Slid_Wet', x, x + 42, LEFT + 2, LEFT + 198, z - 30, z)
p.block('Slid_Wet', sx0, sx1, sy0, sy1, sz - 30, sz)
p.block('Slid_Wet', sx0, sx1, sy0, sy1, sz + 262, sz + 292)
for y in (LEFT + 14, (LEFT + sy1) / 2 + 50, sy1 - 15):
    for x in (sx0 + 15, sx1 - 15):
        p.block('Slid_Wet', x - 14, x + 14, y - 14, y + 14, sz - 1, sz + 263)
p.block('Slid_Wet', sx1 - 24, sx1 - 4, LEFT + 14, (LEFT + sy1) / 2 + 50, sz - 1, sz + 104)
p.block('Slid_Wet', sx0 + 4, sx0 + 24, (LEFT + sy1) / 2 + 50, sy1 - 15, sz - 1, sz + 104)
p.block('Slid_Wet', sx1 - 23, sx1 - 5, (LEFT + sy1) / 2 + 50, sy1 - 15, sz + 160, sz + 263)
for x in (sx0 + 40, sx1 - 40):                                  # it hangs on what once were its cables
    straight('Slid', (x, LEFT - 20, 3050), (x, LEFT + 560, 3050), 30, 44)
    for y in (LEFT + 170, LEFT + 530):
        rope('Slid', (x, y, sz + 280), (x + r.uniform(-6, 6), y, 3050), 1.6)
        p.block('Slid_Wet', x - 20, x + 20, y - 20, y + 20, sz + 290, sz + 304, False)
        p.block('Slid_Wet', x - 22, x + 22, y - 12, y + 12, 3010, 3090, False)

# What is left in the four breaks. None of it can be reached
def loose(group, box, number, low, wide=(60, 260), thick=(14, 34)):
    """Pieces of slabs and walls on the floor of a hole."""
    x0, x1, y0, y1 = box
    for _ in range(number):
        w, d, h = rough.uniform(*wide), rough.uniform(*wide) * 0.7, rough.uniform(*thick)
        p.add(group, 'SM_Block', rough.uniform(x0, x1), rough.uniform(y0, y1), low + rough.uniform(0, 90), yaw=rough.uniform(0, 180), pitch=rough.uniform(-38, 38), roll=rough.uniform(-25, 25),
              scale=(w / 100, d / 100, h / 100))


i0, i1, j0, j1, k0, k1 = BURNT                          # charred beams, and floors that hang down from one side
x0, x1, back, low, high = i0 * M, i1 * M, (j1 - 4.5) * M, k0 * M, k1 * M
loose('Slabs_Burnt', (x0 + 250, x1 - 250, back + 150, LEFT - 100), 26, low + 10)
for q in range(9):
    x, z = x0 + 170 + q * 185 + rough.uniform(-50, 50), low + rough.choice((300, 600, 900, 1200)) + rough.uniform(-30, 10)
    straight('Slabs_Burnt', (x, back - 60, z), (x + rough.uniform(-160, 160), LEFT - rough.uniform(-90, 420), z - rough.uniform(30, 640)), rough.uniform(16, 30), rough.uniform(20, 44))
for x, z, roll, wide in ((x0 + 420, low + 880, 40, 520), (x0 + 1180, low + 1180, 58, 460), (x0 + 1330, low + 560, 33, 380)):
    p.add('Slabs_Burnt', 'SM_Block', x, back + 330, z, roll=roll, pitch=rough.uniform(-7, 7), scale=(wide / 100, 5.6, 0.26))
for q in range(7):                                      # what was in the concrete
    x, z = x0 + 200 + q * 230 + rough.uniform(-60, 60), high - rough.uniform(10, 60)
    rope('Slid', (x, LEFT - 300, z), (x + rough.uniform(-60, 60), LEFT - rough.uniform(150, 420), z - rough.uniform(260, 900)), rough.uniform(0.7, 1.5))
i0, i1, j0, j1, k0, k1 = FELL                           # three rows of cells that fell into the hole they came out of, one of them looks out
x, y0, y1, low, high = i0 * M, (j0 - 0.5) * M, (j1 - 0.5) * M, k0 * M, k1 * M
for group, *at_, yaw, pitch, roll in (('Slabs_Slate', x + 210, y0 + 130, high - 330, 78, -47, 74), ('Slabs_Ochre', x + 900, y1 - 560, low + 1010, 171, -31, 62), ('Slabs_Slate', x + 330, y1 - 330, high + 60, 100, -79, 68)):
    p.add(group, 'SM_Stacks_Fallen', *at_, yaw=yaw, pitch=pitch, roll=roll)
loose('Slabs_Slate', (x + 130, x + 950, y0 + 250, y1 - 250), 34, low + 20, (90, 300))
for y, z, pitch in ((y0 + 620, high - 420, -28), (y1 - 900, low + 1500, -41)):
    p.add('Slabs_Slate', 'SM_Block', x + 420, y, z, pitch=pitch, roll=rough.uniform(-9, 9), scale=(6.4, 3.9, 0.3))
for q in range(8):
    y, z = y0 + 240 + q * 230, high - rough.uniform(0, 40)
    rope('Slid', (x + 40, y, z), (x - rough.uniform(10, 60), y + rough.uniform(-70, 70), z - rough.uniform(300, 1300)), rough.uniform(1.0, 2.2))


def on_floor(x, y, z, room=12):
    """Whether one of the blocks that stand here already is at this point"""
    for (_, mesh, _), items in p.batches.items():
        if mesh == 'SM_Block':
            for bx, by, bz, yaw, pitch, roll, scale in items:
                if abs(z - bz) < 50 * scale[2] and math.hypot(x - bx, y - by) < 75 * max(scale[:2]) + room:
                    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                    if abs((x - bx) * c + (y - by) * s) < 50 * scale[0] + room and abs((y - by) * c - (x - bx) * s) < 50 * scale[1] + room:
                        return True
    return False


def vines(side, plane, u, k, longest, low, wide=1.0):
    """From the floor `k` of a wall at `plane` down to `low` at most. `u`: along the wall."""
    out = 1 if side[0] == '+' else -1
    d = plane + out * rough.uniform(30, 90)
    long = min(longest * rough.uniform(0.45, 1.0), k * M - low)
    while on_floor(*((u, d) if side[1] == 'y' else (d, u)), k * M - 4):         # a ledge or a stair goes on here
        d += 10 * out
        if abs(d - plane) > 400:
            return
    if long > 150:
        p.add('Vines', 'SM_Stacks_Vines', *((u, d) if side[1] == 'y' else (d, u)), k * M + 3, yaw=OUT[side], scale=(wide, wide * rough.choice((1, -1)) * rough.uniform(0.9, 1.25), long / 1150))


for i, k in ((2, 4), (3, 7), (4, 5), (5, 9), (12, 5)):                          # from the first look into the cut on, longer and longer
    vines('+y', LEFT, cx(i) + rough.uniform(-60, 60), k, 700, -600)
for i, k in ((2, 3), (4, 4), (6, 3), (8, 3), (9, 3)):
    vines('-y', RIGHT, cx(i) + rough.uniform(-60, 60), k, 560, 290)
for i, k in ((15, 11), (16, 13), (17, 13), (18, 12), (18, 15), (19, 14), (20, 11), (21, 13), (22, 15), (23, 12), (17, 17), (20, 18), (22, 19), (16, 16)):         # the left side, over the lamps that go ahead
    vines('+y', LEFT, cx(i) + rough.uniform(-60, 60), k, 1300, 9 * M + 30)
for i, k in ((13, 10), (14, 12), (15, 11), (15, 14), (19, 10), (19, 13), (20, 12), (20, 16), (14, 16), (19, 17), (13, 14)):                                     # the right side
    vines('-y', RIGHT, cx(i) + rough.uniform(-60, 60), k, 1400, 7 * M + 60)
for n in range(16):                                     # and across the hollow, only seen from far away
    vines('-y', (HOLLOW_Y[1] - 0.5) * M, 10700 + 195 * n, rough.choice((1, 2, 3, 4, 5)), 2600, -4000, 1.7)
for n, (x, thick) in enumerate(((5260, 1.15), (5440, 1.6), (5650, 1.0))):               # the pipes: nobody asked the cells
    y = RIGHT - 60 * thick - 26
    for q in range(16):
        p.add('Pipes', 'SM_Pipe', x, y, -6000 + 1000 * q - 90 * n, yaw=-90, scale=(thick, thick, 1))
    p.block('Pipes', x - 78 * thick, x + 78 * thick, y - 30, RIGHT + 8, 2140 - 90 * n, 2180 - 90 * n, False)

# The hall
hx0, hx1, hy0, hy1 = HALL[0] * M, HALL[1] * M, (HALL[2] - 0.5) * M, (HALL[3] - 0.5) * M
MIDDLE, HALF = ((hx0 + hx1) / 2, (hy0 + hy1) / 2), (hy1 - hy0) / 2
ledge('Hall_1', '-y', hy1, hx0, hx0 + 750, 1500, 200, rails=((hx0 + 200, hx0 + 750),))
ledge('Hall_2', '+x', hx0, hy1 - 600, hy1 - 200, 1500, 200, rails=((hy1 - 600, hy1 - 200),))
stair(hx0 + 118, hy1 - 600, 1500, -90, 180)
ledge('Hall_3', '+x', hx0, hy0 + 200, hy0 + 600, 1800, 200)
ledge('Hall_4', '+y', hy0, hx0, hx0 + 600, 1800, 200, rails=((hx0 + 200, hx0 + 600),))
stair(hx0 + 600, hy0 + 118, 1800, 0, -90)
ledge('Hall_5', '+y', hy0, hx1 - 600, hx1, 2100, 200, rails=((hx1 - 600, hx1 - 200),))
ledge('Hall_6', '-x', hx1, hy0 + 200, hy0 + 600, 2100, 200)
stair(hx1 - 118, hy0 + 600, 2100, 90, 0)
ledge('Hall_7', '-x', hx1, hy1 - 600, hy1, 2400, 200, rails=((hy1 - 600, hy1),))
for part in ('', '_Olive', '_Rust'):
    p.add('Tree', f'SM_Stacks_Tree{part}', *MIDDLE, 0)


def gland(group, x, y, z, yaw, pitch, thick):
    """A ring where a cable with this radius goes into something. `yaw`, `pitch`: out of the wall"""
    for part in ('', '_Dark'):
        p.add(group, f'SM_Stacks_Gland{part}', x, y, z, yaw=yaw, pitch=pitch, scale=(max(thick / 10, 0.55), thick / 10, thick / 10))


def glands():
    """Every cable of the tree gets one where it meets the first surface: a closed panel, or the back of an open cell. Found with rays, because no two walls are alike"""
    import unreal
    spatial, assets, queries = unreal.GeometryScript_MeshSpatial, unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshQueries
    ready = {}

    def looked_up(name):
        if name not in ready:
            mesh, asset = unreal.new_object(unreal.DynamicMesh), p.mesh(name)
            assets.copy_mesh_from_static_mesh(asset, mesh, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
            found = spatial.build_bvh_for_mesh(mesh)
            box = asset.get_bounding_box()
            ready[name] = mesh, next(v for v in (found if isinstance(found, tuple) else (found,)) if isinstance(v, unreal.GeometryScriptDynamicMeshBVH)), box.min.to_tuple(), box.max.to_tuple()
        return ready[name]

    around = [(name, item) for (group, name, _), items in p.batches.items() if group.startswith('Faces') for item in items
              if abs(item[0] - MIDDLE[0]) < 2200 and abs(item[1] - MIDDLE[1]) < 2200 and -200 < item[2] < 4600]

    def first_hit(a, b):
        long, best = math.dist(a, b), None
        for name, (x, y, z, yaw, pitch, roll, scale) in around:
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            inside = lambda q: (((q[0] - x) * c + (q[1] - y) * s) / scale[0], (-(q[0] - x) * s + (q[1] - y) * c) / scale[1], (q[2] - z) / scale[2])
            u, v = inside(a), inside(b)
            mesh, tree, low, high = looked_up(name)
            if any(max(u[k], v[k]) < low[k] - 2 or min(u[k], v[k]) > high[k] + 2 for k in range(3)):
                continue
            far = math.dist(u, v)
            for hit in spatial.find_nearest_ray_intersection_with_mesh(mesh, tree, unreal.Vector(*u), unreal.Vector(*((v[k] - u[k]) / far for k in range(3))), unreal.GeometryScriptSpatialQueryOptions()):
                if isinstance(hit, unreal.GeometryScriptRayHitResult) and hit.get_editor_property('hit'):
                    t = hit.get_editor_property('ray_parameter') / far
                    if t <= 1 and (best is None or t < best[0]):
                        n = queries.get_triangle_face_normal(mesh, hit.get_editor_property('hit_triangle_id'))
                        n = (n[0] if isinstance(n, tuple) else n).to_tuple()
                        n = (n[0] / scale[0], n[1] / scale[1], n[2] / scale[2])
                        best = t, (n[0] * c - n[1] * s, n[0] * s + n[1] * c, n[2])
        return best and ([a[k] + (b[k] - a[k]) * best[0] for k in range(3)], best[1])

    found = 0
    for points, thick in ENDS:
        way = [(q[0] + MIDDLE[0], q[1] + MIDDLE[1], q[2]) for q in points]
        hit = first_hit(way[0], way[1]) or first_hit(way[1], [w + (w - v) / math.dist(way[1], way[2]) * 40 for v, w in zip(way[1], way[2])])
        if hit:
            (x, y, z), n = hit
            d = [(way[1][k] - way[0][k]) for k in range(3)]
            if sum(d[k] * n[k] for k in range(3)) > 0:
                n = [-v for v in n]
            if abs(n[2]) > 0.8:
                yaw, pitch = 0, math.copysign(90, n[2])
            else:
                yaw, pitch = math.degrees(math.atan2(n[1], n[0])), 0
            gland('Tree/Glands', x, y, z, yaw, pitch, thick)
            found += 1
    print(f'Stratum Stacks: {found} of {len(ENDS)} cables of the tree have a ring at their end')


glands()

# Outside, up along the walls of the hollow
WEST, NORTH = CUT[1] * M, (HOLLOW_Y[0] - 0.5) * M               # 10500 and -4650
ledge('Fork', '+x', WEST, -2700, -2090, 2400, 300, rails=((-2700, -2090),))
ledge('Out_1', '+x', WEST, -3310, -2702, 2400, 200)
stair(WEST + 118, -3300, 2400, -90, 180)
ledge('Out_2', '+x', WEST, NORTH + 200, -3890, 2700, 200, rails=((-4240, -3890),))
ledge('Out_3', '+y', NORTH, WEST, 11400, 2700, 200)
ledge('Out_4', '+y', NORTH, 11680, 12330, 2700, 200, rails=((11900, 12330),))
p.ladder('Stacks_Ladder_1', 12150, NORTH + 22, 2700, 90, 600)
ledge('Out_5', '+y', NORTH, 12590, 13198, 3300, 300, rails=((12590, 12850),))
FALL_2 = math.degrees(math.asin(600 / kit.FALLEN))
p.add('Fallen_Wet', 'SM_Stacks_Fallen', 13200, NORTH + 152, 3300, yaw=0, pitch=FALL_2, collide=True)
p.block('Fallen', 13290, 13420, NORTH + 30, NORTH + 270, 2999, 3032)
p.ladder('Stacks_Ladder_2', 15450, NORTH + 22, 3900, 90, 600)
ledge('Out_6', '+y', NORTH, 15590, 15910, 4500, 200)
stair(15900, NORTH + 118, 4500, 0, -90)
ledge('Out_7', '+y', NORTH, 16490, 16710, 4800, 200)
stair(16700, NORTH + 118, 4800, 0, -90)
ledge('Out_8', '+y', NORTH, 17290, 17410, 5100, 200)
stair(17400, NORTH + 118, 5100, 0, -90)

# The roof: what stands on it leads the eyes to its open side
ROOF_Z = ROOF[4] * M
rx0, rx1, ry0, ry1 = ROOF[0] * M, ROOF[1] * M, (ROOF[2] - 0.5) * M, (ROOF[3] - 0.5) * M
for x0, x1, y0, y1, h in ((19500, 20100, -3900, -3300, 190), (19620, 19980, -3780, -3420, 330), (18900, 19140, -1500, -1080, 150), (18930, 19080, -1410, -1230, 215), (19900, 20340, -1290, -900, 105),
                          (18420, 18540, -3420, -3300, 70), (18270, 18360, -3390, -3330, 46), (19300, 19380, -2500, -2420, 300), (20000, 20060, -2700, -2640, 88)):
    p.block('Roof_Wet', x0, x1, y0, y1, ROOF_Z - 2, ROOF_Z + h)
for x0, x1, y0, y1 in ((rx0, rx0 + 26, -4100, -3300), (rx0, rx0 + 26, -1500, ry1), (rx0 + 26, 18900, ry1 - 26, ry1), (rx1 - 26, rx1, -4900, -2100), (rx1 - 26, rx1, -1500, ry1), (20000, rx1 - 26, ry1 - 26, ry1)):
    p.block('Roof_Wet', x0, x1, y0, y1, ROOF_Z - 2, ROOF_Z + 46)
p.add('Roof', 'SM_Pipe', 19340, -2460, ROOF_Z + 60, yaw=20, scale=(0.4, 0.4, 0.62))

# --- The upper station of the ropeway, loop L7 ------------------------------------------------------------------------

# Behind the roof, on the side away from the trail, a tongue of two by two cells sticks out towards `dawn`. From there one goes back to the roof where all of this was only a dark shape.
# The first pull gives power to everything and sends the cars, every other one only sends them. The cars and ropes are in place_mist.py, where everything goes in build_kit_cable.py
for (group, _, _), items in p.batches.items():          # what the mountain put there stands in the way
    if group.startswith('Things_'):
        items[:] = [q for q in items if not (18900 < q[0] < 19500 and -750 < q[1] < -150 and ROOF_Z - 30 < q[2] < ROOF_Z + 250)]
station = ropeway.Station(p)
x, y, z, yaw = station.build('Cable/Pier_Wet')
SEND = [(L(name), ACT.TOGGLE, ropeway.LEAVES) for name in ropeway.LINES]
p.lever('Lever_Cable', x, y, z, yaw, [*((L(name), ACT.POWER_ON, 0) for name in ropeway.LINES), *((L(name), ACT.POWER_ON, 0.4 + 1.3 * q) for q, name in enumerate(('Stacks_Row_Cable', 'Mist_Row_Cable', 'Dawn_Row_Cable'))),
                                      (L('Dawn_Row_Pier'), ACT.POWER_ON, 3.5), (L('Dawn_Row_Hut'), ACT.POWER_ON, 4.0), (L('Dawn_Hut_Door'), ACT.MOVE_TO_END, 4.4), *SEND], back=SEND)
row = p.light_row('Stacks_Row_Cable', [station.lens()], fix=None, length=396, high=0.94, dead=False)
p.put(row, lamp_mesh=p.mesh('SM_Cable_Signal_Glow'), thud=False, power_sound='Power_Up', max_lights=0)
x, y, z, yaw = station.strip()
p.lamp('Stacks_Cable_Lamp', x, y, z - 25, 13, 1150, yaw=yaw, strip=100)
for o, w, h, turn in ((-318, -218, 0, 0), (-316, -217, 13, 35), (-318, 226, 0, 70)):          # baskets that came up full, and nobody took back
    p.add('Cable/Things', 'SM_Cable_Basket', *station.at(o, w, h), yaw=station.yaw + turn, collide=True)

# --- The hanging stair ----------------------------------------------------------------------------------

ARM_A, ARM_B = 29 * M, 29 * M           # undersides of the arms
DECK = 26


def hung(x0, x1, y0, y1, z, rails=(), ropes=None):
    """A platform on four ropes that go up into the arm."""
    p.block('Hanging_Wet', x0, x1, y0, y1, z - DECK, z)
    for x in (x0 + 10, x1 - 10):
        p.block('Hanging_Wet', x - 9, x + 9, y0 - 12, y1 + 12, z - DECK - 16, z - DECK + 1)
    for x, y in ropes or [(x, y) for x in (x0 + 10, x1 - 10) for y in (y0 - 7, y1 + 7)]:
        rope('Hanging/Ropes', (x, y, z - DECK - 10), (x, y, ARM_A + 40), 1.5)
        p.block('Hanging_Wet', x - 6, x + 6, y - 6, y + 6, z - DECK - 18, z + 14, False)
        p.block('Hanging_Wet', x - 22, x + 22, y - 22, y + 22, ARM_A - 34, ARM_A + 5, False)
    for rail in rails:
        p.rail('Hanging/Rails', *rail, z)


HX, HY = rx1, -1800.0
p.block('Hanging_Wet', HX - 1, HX + 310, HY - 130, HY + 130, ROOF_Z - DECK, ROOF_Z)                # this one still lies on the roof
p.block('Hanging_Wet', HX - 1, HX + 200, HY - 60, HY - 20, ROOF_Z - 90, ROOF_Z - DECK + 1)
p.block('Hanging_Wet', HX - 1, HX + 200, HY + 20, HY + 60, ROOF_Z - 90, ROOF_Z - DECK + 1)
p.rail('Hanging/Rails', HX, HY - 122, HX + 300, HY - 122, ROOF_Z)
p.add('Stairs', 'SM_Stacks_Stair', HX + 900, HY, ROOF_Z - 300, yaw=180, collide=True)
H2 = (HX + 890, HX + 1290, HY - 150, HY + 150)
hung(*H2, ROOF_Z - 300, rails=((H2[0] + 10, H2[2] + 8, H2[1] - 8, H2[2] + 8), (H2[1] - 8, H2[2] + 8, H2[1] - 8, H2[3] - 8)))
X3 = HX + 1130
p.add('Stairs', 'SM_Stacks_Stair', X3, H2[3] + 590, ROOF_Z - 600, yaw=-90, collide=True)
H3 = (X3 - 160, X3 + 240, H2[3] + 580, H2[3] + 940)
hung(*H3, ROOF_Z - 600, rails=((H3[0] + 8, H3[2] + 10, H3[0] + 8, H3[3] - 8), (H3[0] + 8, H3[3] - 8, H3[1] - 8, H3[3] - 8)))
Y4 = H3[3] - 180
p.add('Stairs', 'SM_Stacks_Stair', H3[1] + 590, Y4, ROOF_Z - 900, yaw=180, collide=True)
H4 = (H3[1] + 580, H3[1] + 940, Y4 - 170, Y4 + 170)
hung(*H4, EXIT_Z, rails=((H4[0] + 10, H4[2] + 8, H4[1] - 8, H4[2] + 8),))
# From there plates on ropes, one after another. One of them is gone
FROM, TO = (H4[1] + 6, Y4), (TOWER[0] * M - 24, 0.0)
way_long, way_yaw = math.dist(FROM, TO), math.degrees(math.atan2(TO[1] - FROM[1], TO[0] - FROM[0]))
PLATES = 7
PLATE = way_long / PLATES
GONE = 3
pc, ps = math.cos(math.radians(way_yaw)), math.sin(math.radians(way_yaw))


def plate_at(t, side=0.0):
    return FROM[0] + pc * t - ps * side, FROM[1] + ps * t + pc * side


for q in range(PLATES):
    if q == GONE:
        continue
    x, y = plate_at(PLATE * (q + 0.5))
    p.turned('Hanging_Wet', x, y, EXIT_Z, PLATE - 5, 220, 16, way_yaw)
    for t in (-0.36, 0.36):
        x, y = plate_at(PLATE * (q + 0.5 + t))
        p.turned('Hanging_Wet', x, y, EXIT_Z - 15, 16, 256, 14, way_yaw)
        for s in (-119, 119):
            a = plate_at(PLATE * (q + 0.5 + t), s)
            top = (min(max(a[0], 22530), 24870), min(max(a[1], -1160), 420))                        # below the arm
            rope('Hanging/Ropes', (*a, EXIT_Z - 20), (*top, ARM_B + 40), 1.2)
            p.block('Hanging_Wet', top[0] - 16, top[0] + 16, top[1] - 16, top[1] + 16, ARM_B - 26, ARM_B + 5, False)
for t0, t1 in ((0, GONE), (GONE + 1, PLATES)):
    a, b = plate_at(PLATE * t0 + 10, 103), plate_at(PLATE * t1 - 10, 103)
    p.rail('Hanging/Rails', *a, *b, EXIT_Z)

# --- The door to `chain` ------------------------------------------------------------------------------------

ex = TOWER[1] * M
for s in (-1, 1):
    p.block('Exit', ex - 10, EXIT_X, *sorted((s * 140, s * 330)), EXIT_Z - 60, EXIT_Z + 600)
    for x0, x1 in ((EXIT_X - 75, EXIT_X - 55), (EXIT_X - 13, EXIT_X)):          # the leaf slides up between these two
        p.block('Exit/Slot', x0, x1, *sorted((s * 120, s * 142)), EXIT_Z, EXIT_Z + 262)
p.block('Exit', ex - 10, EXIT_X, -330, 330, EXIT_Z - 90, EXIT_Z)
p.block('Exit', ex - 10, EXIT_X - 75, -141, 141, EXIT_Z + 270, EXIT_Z + 600)
for x0, x1 in ((EXIT_X - 75, EXIT_X - 55), (EXIT_X - 13, EXIT_X)):
    p.block('Exit/Slot', x0, x1, -142, 142, EXIT_Z + 260, EXIT_Z + 600)
p.block('Exit', ex - 12, EXIT_X, -332, 332, EXIT_Z + 598, EXIT_Z + 640)
p.door('Stacks_Door', EXIT_X - 34, 0, EXIT_Z, 0, areas=['stacks', 'chain'], stays=True)

# --- Lever_Column ----------------------------------------------------------------------------------------------

X, Y = COLUMN
column = p.mover('Stacks_Column', 'SM_Stacks_Column', X, Y, COLUMN_Z, (0, 0, COLUMN_UP), COLUMN_SPEED, sounds='cells', acceleration=COLUMN_SOFT)
hx, hy = M / 2 - kit.COLUMN_AIR, M - kit.COLUMN_AIR
ROOMS = ('Table', 'Stove', 'Bed', 'Shelf', 'Bed', 'Table', 'Bed', 'Shelf')
for q, (what, (name, k, u)) in enumerate(zip(ROOMS, kit.COLUMN_LIT)):         # rooms with a lamp, as deep as the column
    s = 1 if name == '+x' else -1
    a = p.single(f'Stacks_Column_Lit_{name[0].replace("+", "p").replace("-", "m")}{k + 20}', f'SM_Stacks_Lit_{what}', X + s * hx, Y + s * (u + 0.5) * hy, COLUMN_Z + k * M - kit.WALL,
                 yaw=0 if s > 0 else 180, scale=(0.73, 0.93, 1.0), data=(37 * q + 12,), folder='Mechanisms')          # behind them is what lights the doorway
    p.attach(a, column)
a = p.lamp('Stacks_Column_Lamp', X - 60, Y, COLUMN_Z + 235, 7, 700, strip=0)
p.attach(a, column)
a = p.single('Stacks_Column_Strip', 'SM_LightStrip_Warm', X + hx - 24, Y + hy / 2, COLUMN_Z + 222, scale=(0.5, 0.3, 0.6), material='M_Stacks_Lamp', folder='Mechanisms')
p.attach(a, column)
for z in (450, 2850, 4350):                             # what holds and leads it
    for s in (-1, 1):
        x = X + s * (hx + 46)
        straight('Guides', (x, LEFT - 30, z), (x, RIGHT + 30, z), 34, 60)
        for y in (LEFT, RIGHT):                         # a plate holds each end at the wall between two cells
            p.block('Guides', *sorted((X + s * 128, X + s * (hx + 70))), y - 28, y + 28, z - 48, z + 48, False)
        for y in (Y - 150, Y + 150):
            p.block('Guides', *sorted((x - s * 17, x - s * 30)), y - 24, y + 24, z - 60, z + 60, False)
for s in (-1, 1):
    for y in (Y - 150, Y + 150):
        x = X + s * (hx + 11)
        straight('Guides', (x, y, -3300), (x, y, 5700), 10, 22)
# So that one sees it move: one small amber lamp, the only one of its color here, and slanted stripes of paint around the doorway that come up from below the ledge. The cells repeat after 3 m,
# which is as far as it moves, so without these it looks the same before and after. Dust falls out of the joints
SIGNAL = COLUMN_Z + 520
for name, mesh, material in (('', 'SM_Stacks_Lamp', 'M_Stacks_Signal'), ('_Case', 'SM_Stacks_Lamp_Case', None)):
    a = p.single(f'Stacks_Column_Signal{name}', mesh, X - hx - 25, Y + hy - 70, SIGNAL, yaw=180, scale=(1, 0.4, 0.9), material=material, folder='Mechanisms')
    p.attach(a, column)
a = p.lamp('Stacks_Column_Light', X - hx - 80, Y + hy - 70, SIGNAL, 1.6, 800, strip=0, color=(255, 160, 84))
p.attach(a, column)
for name, z, high in (('Low', 44, 1.0), ('High', 221, 0.7)):
    a = p.single(f'Stacks_Column_Stripes_{name}', 'SM_Stacks_Stripes', X - hx - 0.4, Y, COLUMN_Z + z, yaw=180, scale=(1, 1, high), folder='Mechanisms')
    p.attach(a, column)
DUST = []
for q, (x, y, z) in enumerate(((X - hx - 30, Y + 160, 2500), (X - hx - 40, Y - 190, 2750), (X + 40, RIGHT - 60, 2300))):
    p.mover(f'Stacks_Dust_{q}', 'SM_Dust', x, y, z, (0, 0, -2600), 330 + 40 * q, sounds=None, scale=(0.35, 0.5, 1.1), acceleration=300.0, hide_at_end=True,
            start_sound='Dust_Fall' if q == 0 else 'None', loop_sound='None', stop_sound='None', sound_radius=3000.0)
    DUST.append((L(f'Stacks_Dust_{q}'), ACT.MOVE_TO_END, 0.8 + 0.9 * q))
STAND = (7438, 7482, RIGHT - 252, RIGHT - 236)          # a plate on a post, at the railing and no larger than needed: behind it is what it moves
p.stand('Lever', (STAND[0] + STAND[1]) / 2, STAND[3], 1500, 90, top=158, cable=(180, 60))
p.lever('Lever_Column', (STAND[0] + STAND[1]) / 2, STAND[3], 1625, 90, [(L('Stacks_Column'), ACT.MOVE_TO_END, 0.7), (L('Stacks_Row_Column'), ACT.POWER_ON, 7.6), *DUST])

# --- Lamps that notice the player ---------------------------------------------------------------------------------


def inside(c, side, high=205):
    """Lamp on a wall of a cell."""
    dx, dy = SIDES[side]
    away = M / 2 - T - 24
    return cx(c[0]) + dx * away, cy(c[1]) + dy * away, c[2] * M + high, OUT[side] + 180


def outside(c, side, high=222):
    """Lamp on the outer side of its wall."""
    dx, dy = SIDES[side]
    away = M / 2 + T + 23
    return cx(c[0]) + dx * away, cy(c[1]) + dy * away, c[2] * M + high, OUT[side]


def box_of(*found, low=-30, high=270):
    """The inside of a few cells."""
    return (min(c[0] for c in found) * M, max(c[0] + 1 for c in found) * M, (min(c[1] for c in found) - 0.5) * M, (max(c[1] for c in found) + 0.5) * M,
            min(c[2] for c in found) * M + low, max(c[2] for c in found) * M + high)


OWN_ROWS = 'Ahead', 'Column', 'Out_', 'In_', 'Roof'            # these run ahead of the player, belong to the lever, or light up once more as the way that was not taken (Stacks_Second_Line)


def trail(name, lamps, light=0, box=None, interval=0.5, delay=0.1, loud=False, also=(), **more):
    """A few lamps beside the way, dark until the player comes, see on_trail(). `light`: how many of them are real lights. OWN_ROWS: off until somebody comes into the box, then one after another."""
    if not name.startswith(OWN_ROWS):
        for i, (x, y, z, yaw) in enumerate(lamps):
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            p.add('Light/Cases', 'SM_Stacks_Lamp_Case', x, y, z, yaw=yaw)
            p.cases.append((x, y, z, yaw))
            p.on_trail(f'{name}_{i + 1}', 'SM_Lamp_Trail', (x - 19 * c, y - 19 * s, z), (x, y, z), TRAIL_LIGHT / 0.45 if i < light else 0, TRAIL_RADIUS, yaw, scale=(0.58, 0.375, 1.25),
                       reach=650 if len(lamps) > 1 and i == 0 or box is None or 'cell' in more else 850)
        return None
    x0, y0, z0 = lamps[0][:3]
    row = p.spawn(unreal.StratumLightRow, f'Stacks_Row_{name}', f'{p.tag}/Light', x0, y0, z0)
    p.put(row, lamp_mesh=p.mesh('SM_Stacks_Lamp'), interval=float(interval), thud=loud, power_sound='None' if loud else 'Crank_Click', max_lights=light,
          light_intensity=TRAIL_LIGHT, light_radius=float(TRAIL_RADIUS), light_color=unreal.Color(r=TRAIL[0], g=TRAIL[1], b=TRAIL[2], a=255), every_lamp_with_rays=0.5)
    placed = []
    for x, y, z, yaw in lamps:
        placed.append(unreal.Transform(location=[x - x0, y - y0, z - z0], rotation=unreal.Rotator(yaw=yaw)))
        p.add('Light/Cases', 'SM_Stacks_Lamp_Case', x, y, z, yaw=yaw)
        p.cases.append((x, y, z, yaw))
    row.set_editor_property('lamps', placed)
    if box:
        p.trigger(f'Stacks_Notice_{name}', *box, [(L(f'Stacks_Row_{name}'), ACT.POWER_ON, delay), *also], **more)
    return f'Stacks_Row_{name}'


LA, LB = (RIGHT - 210, RIGHT), (LEFT, LEFT + 210)           # y of the ledges in the cut
trail('01', [inside((0, 0, 0), '+y')], 1, box_of((0, 0, 0)), loud=True, delay=0.5)
trail('02', [inside((1, 0, 0), '-y')], 0, box_of((1, 0, 0)), loud=True)
trail('03', [inside((2, 0, 0), '+y'), inside((2, -1, 0), '+x')], 1, box_of((2, 0, 0)), loud=True)
trail('04', [outside((4, -1, 0), '-y')], 0, (950, 1300, *LA, -30, 270))
trail('05', [inside((5, -1, 0), '+y'), inside((6, -1, 0), '+y')], 1, (1400, 1800, RIGHT - 210, RIGHT + 300, -30, 270))
trail('06', [inside((7, -1, 0), '-y'), inside((8, -1, 0), '+y')], 0, box_of((7, -1, 0)))
trail('07', [outside((10, -1, 0), '-y')], 0, (2400, 2700, *LA, -30, 270))
trail('08', [inside((10, -6, 1), '-x'), inside((10, -7, 1), '-x')], 1, (3000, 3300, -1650, -1050, 60, 700))
trail('09', [inside((12, -7, 2), '-y', 165), inside((13, -7, 2), '+x')], 0, box_of((11, -7, 1), (10, -7, 1)))
trail('10', [inside((13, -6, 2), '+x'), inside((11, -6, 3), '-y', 165)], 1, box_of((13, -6, 2)))
trail('11', [inside((10, -6, 3), '-y'), outside((9, -6, 3), '+y')], 0, box_of((10, -6, 3), (11, -6, 3)))
trail('12', [outside((6, -6, 3), '+y')], 1, (2400, 2750, *LB, 870, 1170))
trail('13', [inside((6, -1, 3), '+y'), inside((7, -1, 3), '+y')], 0, (1800, 2100, -1050, -450, 870, 1170))
trail('14', [inside((9, -1, 4), '+y', 165), inside((10, -1, 4), '+y')], 0, box_of((8, -1, 3), (7, -1, 3)))
trail('15', [outside((12, -1, 5), '-y'), outside((13, -1, 5), '-y')], 0, (3000, 3600, RIGHT - 210, RIGHT + 200, 1170, 1500), interval=0.8)
trail('16', [inside((14, -1, 5), '+x'), inside((15, -2, 5), '+y')], 1, (4150, 4600, *LA, 1470, 1770), interval=0.9)
trail('17', [inside((15, -4, 5), '-x'), inside((15, -6, 5), '-x')], 1, (4500, 4800, -1250, -760, 1470, 1770), interval=0.8)
trail('17b', [inside((17, -6, 6), '-y', 165), inside((18, -6, 6), '-y')], 0, box_of((15, -6, 5), (16, -6, 5)))
trail('17c', [outside((19, -6, 6), '+y')], 0, (5400, 5800, *LB, 1770, 2070))
trail('18', [outside((21, -1, 5), '-y'), outside((25, -1, 5), '-y')], 1, (6200, 6800, -760, RIGHT, 1470, 1770), interval=0.9)
x = X + hx - 16 - 24
trail('Column', [(x, Y + hy / 2, 1500 + 221, 180), (x, Y - hy / 2, 1500 + 221, 180), inside((26, -5, 5), '+x'), inside((26, -6, 5), '+x')], 0, interval=0.45, loud=True)
trail('19', [inside((26, -7, 5), '+x'), outside((25, -7, 5), '-y')], 0, box_of((26, -6, 5), (26, -7, 5)))
trail('20', [outside((24, -9, 5), '+x'), outside((24, -13, 6), '+x')], 1, (hx0, hx0 + 300, hy1 - 500, hy1, 1470, 1770), interval=0.8)
trail('21', [outside((26, -14, 6), '+y'), outside((30, -14, 7), '+y')], 1, (hx0, hx0 + 300, hy0, hy0 + 500, 1770, 2070), interval=0.8)
trail('22', [outside((31, -13, 7), '-x'), outside((31, -9, 8), '-x')], 0, (hx1 - 500, hx1, hy0, hy0 + 300, 2070, 2370), interval=0.8)
trail('23', [inside((32, -8, 8), '+y'), inside((33, -8, 8), '+y'), inside((34, -8, 8), '+y')], 1, box_of((31, -8, 8)))

lamps = []
for i, k in AHEAD:
    lamps.append((cx(i), LEFT - kit.DEEP + 27, k * M + 215, 90))
trail('Ahead', lamps, 0, (3900, 4350, *LA, 1470, 1770), interval=0.55, delay=1.2, loud=True, look_at='Stacks_Row_Ahead', look_angle=50, look_patience=4)

# The two ways up. Both lines can be seen from the roof
OUTSIDE = [
    trail('Out_1', [outside((34, -10, 8), '+x', 285)], 0, (WEST, WEST + 210, -3300, -2800, 2370, 2670)),
    trail('Out_2', [outside((34, -13, 9), '+x'), outside((34, -15, 9), '+x')], 1, (WEST, WEST + 240, -3900, -3500, 2450, 3000)),
    trail('Out_3', [outside((35, -16, 9), '+y'), outside((38, -16, 9), '+y')], 0, (WEST, WEST + 500, NORTH, NORTH + 300, 2670, 2970)),
    trail('Out_4', [outside((41, -16, 9), '+y'), inside((40, -16, 11), '-x')], 1, (11200, 11900, NORTH, NORTH + 210, 2670, 2970)),
    trail('Out_5', [inside((41, -16, 11), '-y'), inside((42, -16, 11), '+x')], 0, box_of((40, -16, 11), (41, -16, 11))),
    trail('Out_6', [outside((46, -16, 12), '+y'), outside((50, -16, 13), '+y')], 1, (12800, 13500, NORTH, NORTH + 310, 3270, 3600), interval=1.0),
    trail('Out_7', [inside((51, -16, 15), '-y'), inside((52, -16, 15), '-y')], 0, (15300, 15600, NORTH, NORTH + 310, 3870, 4170)),
    trail('Out_8', [outside((56, -16, 16), '+y'), outside((57, -16, 17), '+y'), outside((59, -16, 18), '+y')], 0, (15900, 16500, NORTH, NORTH + 240, 4500, 5100), interval=0.8),
]


def seen(c):
    """The lamp in the window of a cell: it shines along the wall towards the roof."""
    q = WINDOWS[c]
    return inside(q, '-x' if q[1] == -16 else '-y')


INSIDE = [
    trail('In_1', [inside((33, -9, 8), '-x'), seen((33, -10, 8))], 1, box_of((33, -9, 8))),
    trail('In_2', [seen((33, -11, 8)), inside((33, -13, 9), '-x', 165)], 0, box_of((33, -11, 8))),
    trail('In_3', [seen((33, -14, 9)), inside((33, -16, 10), '-x', 165)], 0, box_of((33, -14, 9))),
    trail('In_4', [inside((35, -17, 11), '-y', 165), seen((36, -17, 11)), seen((37, -17, 11))], 1, box_of((33, -17, 10))),
    trail('In_5', [inside((39, -17, 12), '-y', 165), seen((40, -17, 12))], 0, box_of((37, -17, 11))),
    trail('In_6', [inside((43, -17, 13), '-y', 165), seen((44, -17, 13)), seen((45, -17, 13))], 1, box_of((41, -17, 12))),
    trail('In_7', [inside((47, -17, 14), '-y', 165), seen((48, -17, 14)), seen((49, -17, 14))], 0, box_of((45, -17, 13))),
    trail('In_8', [inside((51, -17, 15), '-y', 165), seen((53, -17, 15))], 0, box_of((49, -17, 14))),
    trail('In_9', [inside((55, -17, 16), '-y', 165), inside((56, -17, 16), '-y'), seen((58, -17, 17))], 0, box_of((53, -17, 15), (54, -17, 15))),
    trail('In_10', [inside((59, -17, 17), '+x'), inside((61, -18, 18), '-y', 165), inside((62, -17, 18), '-x')], 0, box_of((59, -17, 17))),
]
rows = []
for line in (OUTSIDE, INSIDE):                          # what is on already does nothing
    rows += [(L(name), ACT.POWER_ON, 1.0 + 2.4 * SECOND_LINE * q) for q, name in enumerate(line)]
p.trigger('Stacks_Second_Line', rx0, 19300, -4000, ry1, ROOF_Z - 30, ROOF_Z + 300, rows, look_at='Stacks_Row_In_4', look_angle=42, look_patience=14)
trail('Roof', [outside((61, -16, 18), '+y'), outside((63, -16, 18), '+y')], 0, (rx0 - 600, rx0 + 400, NORTH - 300, NORTH + 400, ROOF_Z - 330, ROOF_Z + 300))

# --- Lamps that are always on ----------------------------------------------------------------------------------------

p.post_lamp('Roof_Lamp', 18240, -1620, ROOF_Z, 0, 20, 1500)                         # seen from far below: there it goes
p.wall_lamp('Exit_Lamp', TOWER[0] * M - 100, -300, EXIT_Z + 200, 180, 16, 1400)     # and this from the hanging stair
# From the foot of the tree up at the walls: from every ledge it stands black in front of the one across
for name, side in (('S', 1), ('N', -1)):
    y = MIDDLE[1] + side * (HALF - 60)
    p.spot(f'Stacks_Tree_Spot_{name}', MIDDLE[0] + side * 260, y, 420, (MIDDLE[0] - side * 200, MIDDLE[1] - side * HALF, 2700), 1500, 4600, 40, 8, shadows=side > 0, color=COLD)
    p.block('Light', MIDDLE[0] + side * 260 - 130, MIDDLE[0] + side * 260 + 130, *sorted((y - side * 40, y + side * 70)), 330, 385, False)
    p.add('Light', 'SM_LightStrip', MIDDLE[0] + side * 260, y, 396, yaw=90, pitch=90, scale=(1, 0.5, 1))

# --- What is in the cells -----------------------------------------------------------------------------------------------


def upright(c, number, thick=1.0, spread=70, lamp=None):
    """Cables that come through the floor and leave through the ceiling. `lamp`: they stay this far from the middle towards -Y, because a lamp hangs behind them"""
    x, y, z = cx(c[0]), cy(c[1]), c[2] * M
    tight = 0.76                    # the ring is close to these, there is little room between them
    ways = []
    for _ in range(number):
        a, b = r.uniform(-spread, spread), r.uniform(-spread, spread)
        w = r.uniform(0.7, 2.2) * thick
        ways.append([a, b, w, r.uniform(-3, 3), r.uniform(-3, 3)])
    rib = {0: 1, 180: 1, 90: 0, 270: 0}.get(LINED.get(c))           # the axis the ribs of the ceiling do not run along
    wide = lambda w: 2.3 * CABLE * w * tight + 2
    for _ in range(60):             # apart from each other and from the ribs, so that every ring is whole
        for m, one in enumerate(ways):
            for other in ways[:m]:
                dx, dy = one[0] - other[0], one[1] - other[1]
                far = max(math.hypot(dx, dy), 0.1)
                short = wide(one[2]) + wide(other[2]) - far
                if short > 0:
                    for way, sign in ((one, 0.5), (other, -0.5)):
                        way[0] += dx / far * short * sign
                        way[1] += dy / far * short * sign
        for way in ways:
            if rib is not None and abs(way[rib]) < 7 + wide(way[2]):
                way[rib] = math.copysign(7 + wide(way[2]), way[rib])
            for k in (0, 1):
                edge = (82 if k == rib else 96) - wide(way[2])
                way[k] = max(-edge, min(edge, way[k]))
            if lamp is not None:
                way[1] = max(way[1], wide(way[2]) - lamp)
    for m, (a, b, w, da, db) in enumerate(ways):
        a, b, lift = x + a, y + b, 0.15 * m
        rope('Things', (a, b, z - 6), (a + da, b + db, z + kit.CLEAR + 6), w)
        gland('Things/Glands', a, b, z + lift, 0, 90, CABLE * w * tight)
        gland('Things/Glands', a + da, b + db, z + kit.CLEAR - lift, 0, -90, CABLE * w * tight)


def leaning(c, side, u=0.0):
    """A wall that nobody put in."""
    dx, dy = SIDES[side]
    x, y = cx(c[0]) + dx * 78 - dy * u, cy(c[1]) + dy * 78 + dx * u
    p.add('Things', 'SM_Stacks_Shut', x, y, c[2] * M + 4, yaw=OUT[side], pitch=-9, scale=(1, 0.72, 0.9), collide=True)


def boxes(c, side, number=4):
    dx, dy = SIDES[side]
    for q in range(number):
        w, h = r.uniform(34, 62), r.uniform(28, 58)
        u = -95 + q * 62 + r.uniform(-6, 6)
        x, y = cx(c[0]) + dx * (128 - w / 2) - dy * u, cy(c[1]) + dy * (128 - w / 2) + dx * u
        p.turned('Things', x, y, c[2] * M + h, w, w * r.uniform(0.7, 1), h, r.uniform(-12, 12))


p.add('Faces_Wet', 'SM_Stacks_Face_A', 3 * M + T, 0, -1.6, yaw=180, collide=True)                  # the first lit one, behind the parapet of the third cell
p.add('Lit', 'SM_Stacks_Lit_Shelf', 3 * M + T, 0, -1.6, yaw=180, collide=False)
fringe('-x', 3 * M - T - 5, 14, 112, 236, 0.9)
fringe('-x', 0.0, -40, 299, 200, 0.8)
upright((3, -1, 0), 7, 1.6)
boxes((9, -1, 0), '+y')
upright((7, 2, 0), 3)
leaning((7, 3, 0), '+x')
leaning((13, -7, 2), '-y')
upright((8, -6, 3), 5, 1.4)
boxes((8, -1, 0), '+x', 3)
upright((11, -1, 5), 6, 1.5)
boxes((22, -1, 5), '+y', 4)
boxes((20, -6, 6), '-y', 3)
leaning((34, -7, 8), '-y')
upright((36, -16, 9), 4, 1.3)
upright((39, -16, 9), 7, 1.7)
boxes((41, -16, 11), '-y', 4)
upright((55, -16, 16), 6, 1.4)
boxes((82, -1, 15), '-y', 4)
upright((84, -1, 15), 8, 1.8)
# Across from the balcony cables as thick as a leg come out of lit cells and hang down into the dark. Where they go is seen later
for n, (x, z, x1, z1, thick) in enumerate(((4010, 560, 3700, -700, 3.4), (4060, 545, 3820, -1000, 2.2), (4130, 570, 3300, -300, 2.8), (4300, 555, 4500, -900, 4.0), (4350, 540, 4900, -350, 2.4),
                                             (4420, 565, 4620, -1300, 3.0), (4560, 860, 5000, 100, 2.0), (4610, 850, 5400, 250, 3.2))):
    a, b = (x, RIGHT + 150, z), (x1, LEFT - 100, z1)
    line = []
    for q in range(8):
        t = q / 7
        line.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - (900 - 60 * n) * t * (1 - t)))
    for one, two in zip(line, line[1:]):
        rope('Things/Cables', one, two, thick)
for k in range(7, 12):                                      # how deep the chimney is
    p.wall_lamp('', cx(41) + (-5 if k == 7 else 70 if k % 2 else -80), cy(-18) - M / 2 + T + 40, k * M + 236, 90, length=96 if k == 7 else 136, high=0.8, color=COLD)          # the lowest one: something stands in front of the wall at both of its ends
for i, k, bright in ((48, 13, 17), (45, 12, 17), (49, 13, 8)):                           # beside the fallen wall one looks into cells that nobody lives in: a cold lamp at their back, or they are black holes
    p.wall_lamp(f'Empty_{i}', cx(i) + 40, cy(-16) - M / 2 + T + 40, k * M + 214, 90, bright, 760, length=70, high=0.6, color=COLD)
p.lamp('Stacks_Chimney_Lamp', cx(41), cy(-18) - 60, 7 * M + 150, 9, 900, strip=0, color=COLD)
upright((41, -18, 7), 5, 1.4, lamp=70)
p.rows('Things', rp.thing('SM_Armchair', cx(14) - 30, cy(-1) + 62, 1500, -78))                 # somebody sat here and looked at the other side
p.rows('Things', [('SM_Stacks_Model', cx(33) - 12, cy(-8) + 106, 2400, 0.0, 0.0, (1.25, 1.25, 1.25), False)])     # and built the mountain once more

for name, x, y, turn in (('SM_Thermos', 4098, -1652, 200), ('SM_Cup', 4076, -1645, 30)):                       # on the parapet of the balcony: one looks into the warm room across from it
    p.rows('Things', rp.thing(name, x, y, 2 * M + 110, turn))

# Home: what the last ones here put in front of their four cells
bx, by, bz = 7 * M, LEFT, M
for z, x0, x1 in ((bz, bx - 10, bx + 2 * M + 30), (bz + M, bx + 14, bx + M + 60)):
    p.block('Home', x0, x1, by, by + 108, z - 16, z - 3, False)
    for x in (x0 + 30, (x0 + x1) / 2, x1 - 30):
        p.block('Home', x - 5, x + 5, by, by + 112, z - 28, z - 15, False)
    p.rail('Home/Rail', x0 + 6, by + 100, x1 - 6, by + 100, z - 3)
for z, sag, clothes in ((bz + 246, 12, ((56, 0.62, 0.55), (140, 0.5, 0.42), (330, 0.72, 0.5), (548, 0.42, 0.4))), (bz + M + 232, 9, ((90, 0.7, 0.5), (190, 0.55, 0.62)))):
    long = 2 * M if len(clothes) > 3 else M
    line = lambda t: (bx + 12 + (long - 24) * t, by + 92, z - 4 * sag * t * (1 - t))
    for q in range(6):
        rope('Home', line(q / 6), line((q + 1) / 6), 0.5)
    for u, w, h in clothes:
        x, y, top = line((u - 12) / (long - 24))
        p.add('Home', 'SM_Cell_Cloth', x, y, top + 3, yaw=90 + r.uniform(-5, 5), scale=(1, w, h))
    for t in (0, 1):
        x, y, top = line(t)
        p.block('Home', x - 4, x + 4, by, y + 5, top - 4, top + 4, False)
x, y = bx + 2 * M + 46, by + 26                         # the pipe of their stove, up to below the ledge, and what it did to the wall
p.add('Home', 'SM_Pipe', x, y, bz + 170, yaw=-90, scale=(0.17, 0.17, 0.37))
p.block('Home', x - 60, x + 13, by - 8, y + 10, bz + 150, bz + 174, False)
for z in (bz + 260, bz + 470):
    p.block('Home', x - 15, x + 15, by, y + 14, z, z + 5, False)

# Water that never dries. It mirrors the reflection capture that is nearest to it, see place_drain.py for the mover
breath = p.mover('Stacks_Breath', 'SM_Water_Disc', 2600, -1000, 60, (0, 0, 0.05), 10, sounds=None, cycle_pause=1.0, cycle_ramp=0.05, loop_sound='None', start_sound='None', stop_sound='None')
breath.get_editor_property('moving_mesh').set_static_mesh(None)
for n, (x, y, z, long, wide, yaw) in enumerate(((420, 30, 0, 62, 44, 20), (1030, RIGHT - 104, 0, 120, 58, 2), (1570, RIGHT - 92, 0, 74, 40, -8), (2560, RIGHT - 100, 0, 88, 52, 5), (2960, RIGHT - 112, 0, 70, 46, -4),
                                                (3070, LEFT + 96, 900, 84, 50, 3), (4210, RIGHT - 98, 1500, 104, 54, -3), (4640, -1200, 1500, 58, 48, 30), (5640, LEFT + 104, 1800, 96, 52, 4),
                                                (6830, RIGHT - 138, 1500, 134, 72, 6), (7250, RIGHT - 196, 1500, 76, 50, -10), (WEST + 150, -2370, 2400, 58, 80, 0), (18560, -2560, ROOF_Z, 210, 120, 25),
                                                (19420, -1560, ROOF_Z, 150, 96, -30))):
    a = p.single(f'Stacks_Puddle_{n}', 'SM_Drain_Puddle', x, y, z + 1.4 + 0.07 * (n % 6), yaw, scale=((long + 34) / 100, (wide + 26) / 100, 1), data=(long + 34, wide + 26, 0.37 * n), folder='Water')
    p.attach(a, breath)

# Still growing: a crane brings one more cell to the low side of the hollow
CRANE_Z, CRANE_Y = 4500.0, 5400.0
for i in (43, 58):
    for x in (i * M + 40, (i + 1) * M - 40):
        for y in (CRANE_Y - 260, CRANE_Y + 260):
            straight('Crane', (x, y, 300), (x, y, CRANE_Z), 46)
    for z in range(1500, 4500, 900):
        for y in (CRANE_Y - 260, CRANE_Y + 260):
            straight('Crane', (i * M + 40, y, z), ((i + 1) * M - 40, y, z + 700), 18)
        for x in (i * M + 40, (i + 1) * M - 40):
            straight('Crane', (x, CRANE_Y - 260, z), (x, CRANE_Y + 260, z + 700), 18)
for y in (CRANE_Y - 110, CRANE_Y + 110):
    straight('Crane', (42 * M, y, CRANE_Z - 45), (60 * M, y, CRANE_Z - 45), 44, 90)
for x in range(42 * M + 60, 60 * M, 1500):
    p.block('Crane', x - 20, x + 20, CRANE_Y - 280, CRANE_Y + 280, CRANE_Z - 140, CRANE_Z - 88, False)
p.drifter('Stacks_Crane_Load', 'SM_Stacks_Load', 44.5 * M + 300, CRANE_Y, CRANE_Z, travel=(3000, 0, 0), speed=45)

# --- Mist and sound ------------------------------------------------------------------------------------------------------------

PALE = (0.054, 0.069, 0.075)
p.haze('Cut_Low', 4500, -1050, -3500, 5600, 900, 3000, (0.094, 0.120, 0.130), top=0.0)                 # the lower a row, the paler it is
p.haze('Cut_End', 9500, -1050, 1200, 700, 1100, 3600, (0.030, 0.034, 0.038))
p.haze('Hollow_Low', 14000, 300, -4300, 4600, 5200, 2700, PALE)
p.haze('Hollow_Far', 11800, 1500, 2200, 1500, 3600, 2600, (0.018, 0.021, 0.024))
p.haze('Tree', MIDDLE[0], MIDDLE[1], 100, 850, 850, 1500, (0.075, 0.085, 0.094))
p.haze('Burnt', 3300, -2420, 2450, 1150, 520, 980, (0.017, 0.021, 0.023))                                 # behind what is black in the two holes, else nobody sees them
p.haze('Fell', 18740, -3000, 2450, 620, 1500, 1750, (0.012, 0.015, 0.016))
p.haze('Beyond', 23500, 5200, 1200, 3200, 3600, 4200, (0.020, 0.023, 0.026))

p.sound('Stacks_Cut', 'Wind_Loop', 2400, -1050, 1500, 0.35, 5000, 0.8)
p.sound('Stacks_Hall', 'Cavern_Loop', *MIDDLE, 900, 0.4, 2600, 0.75)
p.sound('Stacks_Hollow', 'Wind_Open_Loop', 13500, -1500, 3000, 0.4, 9000, 0.9)
p.sound('Stacks_Hanging', 'Wind_Loop', 22200, -900, 5200, 0.35, 4500, 0.65)
p.sound('Stacks_Crane', 'Works_Loop', 15000, CRANE_Y, CRANE_Z, 0.18, 9000, 0.7)

# --- Spheres, zones ------------------------------------------------------------------------------------------------------------------

p.sphere('Sphere_Cut', 3300, -1936, 900, 90, view=180, stand=110, reach=1250)          # up the stairs of the left side, before the jump back over the cut
p.sphere('Sphere_Stacks', cx(23), RIGHT - T, 1500, -90, view=-22, later=[(L('Lever_Column'), -40)])
p.sphere('Sphere_Facade', 10150, -2263, 2400, -90, view=0, stand=110, reach=1250)      # where the way forks, before one steps out onto the wall
p.sphere('Sphere_Roof', cx(61), NORTH + T, ROOF_Z, 90, view=165, lamps=('Stacks_Row_Roof',))

p.here(-60, 10510, -8900, 8900, -6000, 9000, 'stacks cut')
p.here(10490, 26300, -8900, 8900, -6000, 11000, 'stacks')
# The light comes down over the right side of the cut: the left walls and the floors are bright, the right walls are not. In the hollow it falls on the wall with the own trail and past the others.
# It has no shadows, so the cells beside the cut have their own mood. The glow of the mist is multiplied with this light, so it is lower than usual
# than `dawn`, and wet. The mist gets thicker upwards like there, so nobody can make out what the town above hangs from. Less so, because there is more of it down here
COLDER = dict(ambient_color=(192, 215, 224), fog_color=(0.107, 0.134, 0.144), fog_z=-2000, fog_height_falloff=-0.0220)
FROM_ABOVE = dict(sun_color=(208, 230, 238), **COLDER)
p.mood('All', -100, 26150, -9000, 9000, -6000, 11000, ambient_intensity=0.19, sun_intensity=1.05, sun_pitch=-50.0, sun_yaw=-58.0, fog_glow=(0.055, 0.0685, 0.0725), **FROM_ABOVE)
p.mood('Cut', 610, 10400, -1700, -440, -6000, 9500, priority=1, blend=3.0, ambient_intensity=0.18, sun_intensity=1.4, sun_pitch=-47.0, sun_yaw=-76.0, fog_glow=(0.041, 0.051, 0.0545), **FROM_ABOVE)
p.mood('Cells', 610, 8250, -440, 170, -40, 3000, priority=2, blend=1.5, ambient_intensity=0.13, sun_intensity=0.14, sun_pitch=-47.0, sun_yaw=-76.0, **FROM_ABOVE)
p.mood('Cable', 8900, 18800, 0, 9000, -6000, 11000, priority=1, blend=9.0, ambient_intensity=0.19, sun_intensity=1.05, sun_pitch=-50.0, sun_yaw=-58.0, fog_glow=(0.055, 0.0685, 0.0725),
       second_fog_density=0.060, second_fog_height_falloff=0.50, second_fog_height_offset=-3800.0, **FROM_ABOVE)       # as 'All', but slower, because here the ropeway comes in. And with the sea of mist of `dawn` at the same height: from the car one sees where the far houses end
p.mood('Entry', -50, 900, -440, 160, -40, 400, priority=2, blend=2.0, ambient_intensity=0.08, sun_intensity=0.02, fog_density=0.007, **COLDER)
p.mood('Left', 2950, 4250, -2300, -1660, 200, 1300, priority=2, blend=2.0, ambient_intensity=0.09, sun_intensity=0.05, fog_density=0.007, **COLDER)
p.mood('Balcony', 3850, 4250, -1960, -1640, 560, 900, priority=3, blend=2.0, ambient_intensity=0.18, sun_intensity=0.85, sun_pitch=-44.0, sun_yaw=55.0, fog_glow=(0.041, 0.051, 0.0545), **FROM_ABOVE)     # on the wall across from it
p.mood('Hall', 7450, 10450, -4100, -1660, -3000, 4200, priority=2, blend=3.0, ambient_intensity=0.075, sun_intensity=0.04, **COLDER)
p.mood('Inside', 9850, 18600, -5700, NORTH - 20, 2350, 5800, priority=1, blend=2.5, ambient_intensity=0.17, sun_intensity=0.08, fog_density=0.009, **COLDER)

FALLS = (
    ('Cut_1', 0, 2100, LEFT, RIGHT, -6000, -100, (760, -300, 0), -90), ('Cut_2', 2100, 3700, LEFT, RIGHT, -6000, -100, (2560, -300, 0), -60),
    ('Cut_3', 0, 3700, LEFT, -1050, 100, 900, (3150, -1800, 900), 120), ('Cut_4', 0, 2700, -1050, RIGHT, 100, 1200, (1950, -300, 900), 0),
    ('Cut_5', 2700, 3950, -1050, RIGHT, 100, 1480, (3150, -300, 1200), -60), ('Cut_6', 3950, 6350, -1050, RIGHT, -6000, 1480, (4250, -550, 1500), 0),
    ('Cut_7', 3950, 6620, LEFT, -1050, -6000, 1480, (5550, -1800, 1800), 60), ('Cut_8', 6350, 10400, LEFT, RIGHT, -6000, 1480, (6950, -620, 1500), -20),
    ('Hall_1', hx0, hx1, hy0, hy1, -6000, 1000, (7950, hy1 - 110, 1500), 180), ('Hall_2', hx0, hx1, hy0, hy1, 1000, 2390, (8950, hy0 + 110, 2100), 45),
    ('Out_1', WEST, 14000, -3900, 200, -6000, 2390, (WEST + 120, -2400, 2400), -60), ('Out_2', WEST, 11540, NORTH, -3900, -6000, 2690, (WEST + 130, -4300, 2700), -60),
    ('Out_3', 11540, 12800, NORTH, -3900, -6000, 2690, (11850, NORTH + 100, 2700), 0), ('Out_4', 12800, 15150, NORTH, -3000, -6000, 3890, (12750, NORTH - 150, 3300), 60),
    ('Chimney', cx(41) - 140, cx(41) + 140, cy(-18) - 140, cy(-18) + 140, 7 * M, 11 * M + 100, (cx(41), cy(-17), 12 * M), 180),
    ('Out_5', 15150, 15800, NORTH, -3000, -6000, 3890, (15400, NORTH + 170, 3900), -90), ('Out_6', 15800, 17990, NORTH, -4200, -6000, 5390, (15750, NORTH - 150, 4500), 40),
    ('Roof_1', 16000, 20390, -4200, 2500, -6000, 5390, (18600, -2600, ROOF_Z), 170), ('Roof_2', 20390, 22500, -5000, 2500, -6000, 5390, (HX - 150, HY, ROOF_Z), 0),
    ('Plates', 22500, 24600, -3000, 2500, -6000, 4490, (H4[0] + 180, Y4, EXIT_Z), 25),
)
for name, x0, x1, y0, y1, z0, z1, back, yaw in FALLS:
    p.fall_zone(f'Fall_Stacks_{name}', x0, x1, y0, y1, z0, z1, back, yaw)

p.reflection('Stacks_Cut_1', 2600, -1000, 500, 2600)
p.reflection('Stacks_Cut_2', 6300, -1000, 1700, 2600)
p.reflection('Stacks_Hall', *MIDDLE, 2000, 1800)
p.reflection('Stacks_Hollow', 13800, -2600, 3600, 5000)
p.reflection('Stacks_Roof', 19000, -2800, ROOF_Z + 200, 2600)

# --- Route -----------------------------------------------------------------------------------------------------------------------------------

go = p.go


def walk(*points):
    for q in points:
        go('walk', *q)


walk((60, 0, 0), (450, 0, 0))
go('shot', '01_Entry', 0, 0)
walk((750, 0, 0), (750, -560, 0))
go('shot', '02_Cut', -14, 6)
walk((1400, -600, 0))
go('shot', '02_CutDown', -64, -46)
walk((1650, -560, 0), (1650, -300, 0), (2250, -300, 0))
go('shot', '03_ThroughTheCells', 90, 2)
walk((2550, -300, 0), (2550, -560, 0), (3150, -560, 0))
go('shot', '04_FallenRow', -90, 10)
walk((3150, -1000, 107), (3150, -1640, 297), (3150, -1800, 300), (3150, -2100, 300), (3290, -2100, 300), (3900, -2100, 600), (4050, -2100, 600), (4050, -1800, 600), (4050, -1716, 600))
go('shot', '05_Balcony', 88, -11)
walk((3910, -1800, 600), (3300, -1800, 900), (3150, -1800, 900))
go('expect', 'Sphere_Cut')
walk((3150, -1550, 900))
go('shot', '06_AboveTheTrail', 120, -30)
walk((2150, -1550, 900), (1950, -1500, 900), (1950, -1375, 900))
go('jump', 1950, -1370, 1950, -985, 900)
go('shot', '07_AfterTheJump', -20, 16)
walk((1950, -300, 900), (2250, -300, 900), (2390, -300, 900), (3000, -300, 1200), (3150, -300, 1200), (3150, -568, 1200), (3300, -568, 1200), (3900, -568, 1500), (4080, -560, 1500))
go('sleep', 2.5)
go('shot', '08_LampsAhead', -38, 12)
walk((4350, -560, 1500))
go('shot', '09_Armchair', 62, -4)
walk((4650, -600, 1500), (4650, -900, 1500))
go('shot', '10_Across', 0, 4)
walk((4650, -1800, 1500), (4790, -1800, 1500), (5400, -1800, 1800), (5550, -1800, 1800), (5550, -1545, 1800), (6225, -1545, 1800), (6450, -1545, 1700), (6450, -1080, 1700))
go('shot', '11_SlidOut', 28, -8)
go('jump', 6450, -1066, 6450, -640, 1500)
walk((6750, -620, 1500), (7050, -620, 1500))
go('expect', 'Sphere_Stacks')
go('shot', '12_Column', -25, 8)
walk((7460, -590, 1500))
go('use', 'Lever_Column')
go('sleep', 3.0)
go('shot', '13_ColumnMoves', -52, 6)
go('wait', 'Stacks_Column', 1)
walk((7700, -590, 1500), (7950, -675, 1500))
go('shot', '14_Doorway', -90, 2)
walk((7950, -1050, 1500), (7950, -1500, 1500), (7950, -2100, 1500), (7950, hy1 - 110, 1500))
go('shot', '15_Tree', -60, 10)
walk((hx0 + 118, hy1 - 110, 1500), (hx0 + 118, hy1 - 590, 1500), (hx0 + 118, hy1 - 1200, 1800), (hx0 + 118, hy0 + 118, 1800))
go('shot', '16_TreeFromBelow', 40, 24)
walk((hx0 + 590, hy0 + 118, 1800), (hx0 + 1200, hy0 + 118, 2100), (hx1 - 118, hy0 + 118, 2100), (hx1 - 118, hy0 + 590, 2100), (hx1 - 118, hy0 + 1200, 2400), (hx1 - 118, -2400, 2400))
go('shot', '17_TreeFromAbove', 210, -28)
walk((9750, -2400, 2400), (10350, -2400, 2400), (WEST + 160, -2400, 2400))
go('expect', 'Sphere_Facade')
go('shot', '18_Hollow', -8, 12)
walk((WEST + 118, -2750, 2400), (WEST + 118, -3290, 2400), (WEST + 118, -3900, 2700), (WEST + 118, NORTH + 100, 2700))
go('shot', '19_AcrossTheHollow', 62, 2)
walk((11380, NORTH + 100, 2700))
go('jump', 11385, NORTH + 100, 11740, NORTH + 100, 2700)
walk((12150, NORTH + 120, 2700))
go('climb', 12150, NORTH + 22, 2700, 3300, 90)
walk((12150, NORTH - 150, 3300), (12750, NORTH - 150, 3300), (12750, NORTH + 150, 3300), (13190, NORTH + 150, 3300), (14737, NORTH + 150, 3900), (14900, NORTH + 150, 3900))
go('shot', '20_BackAlongTheWall', 200, -14)
walk((14975, NORTH + 150, 3900))
go('jump', 14980, NORTH + 150, 15365, NORTH + 150, 3900)
walk((15450, NORTH + 150, 3900))
go('climb', 15450, NORTH + 22, 3900, 4500, 90)
walk((15450, NORTH - 150, 4500), (15750, NORTH - 150, 4500), (15750, NORTH + 118, 4500), (15890, NORTH + 118, 4500), (16500, NORTH + 118, 4800), (16700, NORTH + 118, 4800),
     (17300, NORTH + 118, 5100), (17400, NORTH + 118, 5100), (18000, NORTH + 118, ROOF_Z), (18450, NORTH + 190, ROOF_Z))
go('expect', 'Sphere_Roof')
walk((18200, -4000, ROOF_Z), (18160, -2100, ROOF_Z))
go('sleep', 1.0)
go('shot', '21_OwnTrail', 192, -13)
go('sleep', 14.0)
go('shot', '22_SecondLine', 200, -12)
# The other way, from the fork again
go('place', WEST + 160, -2400, 2400)
walk((10050, -2400, 2400), (10050, -3300, 2400))
go('shot', '23_Inside', -90, 4)
walk((10050, -3440, 2400), (10050, -4050, 2700), (10050, -4340, 2700), (10050, -4950, 3000), (10050, -5100, 3000), (10190, -5100, 3000), (10800, -5100, 3300), (11250, -5100, 3300))
go('shot', '24_Window', 75, -8)
walk((11390, -5100, 3300), (12000, -5100, 3600), (12450, -5100, 3600), (12450, -5205, 3600))
go('shot', '25_Chimney', -84, -58)
walk((12450, -5100, 3600))
walk((12590, -5100, 3600), (13200, -5100, 3900), (13650, -5100, 3900), (13790, -5100, 3900), (14400, -5100, 4200), (14850, -5100, 4200), (14990, -5100, 4200), (15600, -5100, 4500),
     (16050, -5100, 4500), (16190, -5100, 4500), (16800, -5100, 4800), (16950, -5100, 4800), (17090, -5100, 4800), (17700, -5100, 5100), (17850, -5100, 5100), (17850, -5400, 5100),
     (17990, -5400, 5100), (18600, -5400, ROOF_Z), (18750, -5400, ROOF_Z), (18750, -5100, ROOF_Z), (18750, -4500, ROOF_Z), (18750, -2100, ROOF_Z), (20300, HY, ROOF_Z))
go('shot', '26_HangingStair', 12, -8)
walk((HX + 290, HY, ROOF_Z), (HX + 900, HY, ROOF_Z - 300), (X3, HY, ROOF_Z - 300), (X3, H2[3] - 10, ROOF_Z - 300), (X3, H2[3] + 590, ROOF_Z - 600), (X3, Y4, ROOF_Z - 600),
     (H3[1] - 10, Y4, ROOF_Z - 600), (H3[1] + 590, Y4, EXIT_Z), (H4[0] + 180, Y4, EXIT_Z))
go('shot', '27_LookingBackUp', 170, 26)
a, b = plate_at(PLATE * GONE - 22), plate_at(PLATE * (GONE + 1) + 60)
walk((*plate_at(20), EXIT_Z), (*a, EXIT_Z))
go('jump', *a, *b, EXIT_Z)
walk((*plate_at(way_long - 60), EXIT_Z))
go('shot', '28_WholeMountain', 176, 9)
walk((24750, 0, EXIT_Z), (25650, 0, EXIT_Z))
go('wait', 'Stacks_Door', 1)
go('shot', '29_Exit', 0, 0)
walk((EXIT_X + 60, 0, EXIT_Z))

# --- The test of loop L7. It is beside the way, so it has a file of its own ------------------------------------------------


def write_loop(name, sphere, lines):
    """Puts these lines into Tools/strata_loops.txt as the block `# loop <name>`. All others stay as they are, see place_drain.py."""
    path = os.path.join(HERE, '..', 'strata_loops.txt')
    text = '# Loops beside the way. Every block is written by its place script:  Tools/run_strata.sh <label> loops [L1+L3]\n'
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            text = f.read()
    blocks = [b.strip('\n') for b in re.split(r'(?m)^(?=# loop )', text)]
    new = '\n'.join([f'# loop {name}', f'# from {sphere}', *lines])
    at = next((i for i, b in enumerate(blocks) if b.split()[:3] == ['#', 'loop', name]), None)
    blocks[at if at is not None else len(blocks):(at + 1) if at is not None else len(blocks)] = [new]
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n\n'.join(b for b in blocks if b) + '\n')


def down(x, y, h=0.0):
    """A point above the last roof of `dawn`, in the coordinates of this place"""
    return ropeway.to_own('stacks', *strata.to_map('dawn', x, y, ropeway.LOWER[2] + h))


def pier(end, o, w=0.0, h=ropeway.FLOOR):
    return ropeway.on_line('stacks', o if end == 'up' else ropeway.LENGTH - o, w if end == 'up' else -w, (ropeway.UPPER[2] if end == 'up' else ropeway.LOW_Z - ropeway.FLOOR) + h)


def ride(end, side, shots):
    """From the control into the car that hangs there, and with it to the other end. `shots`: u, name, yaw, pitch. Always car 1, so `side` changes"""
    walk(pier(end, -255, side * 100), pier(end, -110, side * 100), pier(end, 258, side * 112), pier(end, 258, side * 285))
    go('sleep', ropeway.LEAVES + 0.5)
    for u, *shot in shots:
        go('carrier', 'Cable_Car_1', *ropeway.on_line('stacks', u, -ropeway.SIDE, ropeway.floor(u)), 60)
        if shot:
            go('shot', *shot)
    go('sleep', 2.0)
    other, side = {'up': 'down', 'down': 'up'}[end], -side
    walk(pier(other, 258, side * 285), pier(other, 258, side * 112), pier(other, -110, side * 100), pier(other, -255, side * 100))


UP, DOWN = ropeway.STOP, ropeway.LENGTH - ropeway.STOP
TOWARDS = ropeway.yaw_in('stacks')
main_route, p.route = p.route, []
go('part', 18450, -4500, ROOF_Z)
walk((18700, -3900, ROOF_Z), (18700, -1900, ROOF_Z), (19250, -1900, ROOF_Z))
go('shot', 'L7_01_BehindTheRoof', 100, -2)
walk((19250, -900, ROOF_Z), pier('up', -490, 0, 0), pier('up', -300))
go('shot', 'L7_02_TheOtherEnd', TOWARDS, 1)
go('use', 'Lever_Cable')
ride('up', -1, ((3200, 'L7_03_TheTrailBehind', -112, -9), (12950, 'L7_04_Close', TOWARDS + 34, 2), (13850, 'L7_05_OverTheEdge', TOWARDS + 6, -12), (14200, 'L7_06_TheOtherCar', TOWARDS + 22, -4),
                (26000, 'L7_07_DocksFromAbove', 152, -10), (34500, 'L7_08_TheOldRoof', TOWARDS, -7), (DOWN,)))
walk(pier('down', -300), pier('down', -490, 0, 0))
go('shot', 'L7_09_TheHut', -188, 0)
walk(down(11810, 2350), down(11810, 1760), down(11560, 1760, 2))
go('shot', 'L7_10_SomebodyPacked', 35, -10)
walk(down(11440, 1700, 2), down(11335, 1664, 2))
x, y, z = down(11335, 1720, 2)
go('climb', x, y, z, z + 248, -180)
walk(down(11335, 1810, 250), down(11450, 1810, 250), down(11450, 1650, 250))
go('shot', 'L7_11_ThePlate', -193, -6)
walk(down(11590, 1850, 250))
go('jump', *down(11600, 1850)[:2], *down(11770, 1850)[:2], down(0, 0)[2])
walk(down(11810, 1850), down(11810, 2350), pier('down', -490, 0, 0), pier('down', -300))
go('use', 'Button_Cable')
ride('down', 1, ((33000, 'L7_12_TheMountain', TOWARDS + 180, 8), (14950, 'L7_13_TheOtherCar', TOWARDS + 180 - 16, 0), (13900, 'L7_14_WhereTheyMet', TOWARDS + 180, 0), (6000, 'L7_15_TheHollow', -90, -6), (UP,)))
walk(pier('up', -300), pier('up', -490, 0, 0), (19250, -900, ROOF_Z))
go('done')
write_loop('L7_Cable', 'Sphere_Roof', p.route)
p.route = main_route

p.bench('530_Stacks_Outside', -9000, 3000, 300, -15, 12)
p.bench('531_Stacks_Cut', 750, -560, 165, -12, 14)
p.bench('532_Stacks_Hall', 7950, hy1 - 110, 1665, -60, 10)
p.bench('533_Stacks_Hollow', WEST + 160, -2400, 2565, -8, 12)
p.bench('534_Stacks_Roof', 18160, -2100, ROOF_Z + 165, 195, -12)
p.bench('535_Stacks_Ropeway', *station.at(-560, 60, 165), TOWARDS, -3)

# --- A stream of air, only to look at ---------------------------------------------------------------------

p.stream('Stacks_Stream', 3, ((14300, 1200, -2500), (16000, 2900, 1000), (17000, 1200, 4500), (16000, -500, 8000)), speed=6, color=(0.048, 0.053, 0.057))

RESULT = p.finish()
RESULT['faces'] = COUNT


def paint():
    """Groups that end with a name from TINTS or with Lit_Warm get that material instead of the one of their mesh. surface_lib.py leaves it, because it is none of its own."""
    count = {}
    for a in p.actors.get_all_level_actors():
        if a.get_class().get_name() != 'StratumInstancedMesh' or not a.actor_has_tag(p.tag):
            continue
        label = str(a.get_actor_label())
        name = next((name for name in (*kit.TINTS, 'Lit_Warm') if f'{name}_SM_' in label), None)
        if name and (name == 'Burnt' or 'SM_Bar' not in label):         # thin bars are steel
            part = a.get_editor_property('instances')
            a.modify(True)
            part.modify(True)
            part.set_material(0, kit.existing(f'M_Stacks_{name}'))
            count[name] = count.get(name, 0) + 1
    p.levels.save_current_level()
    unreal.EditorAssetLibrary.save_directory('/Game/Stratum/Maps', only_if_is_dirty=True)
    return count


RESULT['painted'] = paint()
