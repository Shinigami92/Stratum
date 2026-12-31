"""The space without end beside the first two strata: two layers 850 m apart, what stands and hangs between them, and what is still being built. Units are cm, most numbers
below are meters (M). Own +X looks to -X of the map, away from everything that can be reached.

It has no way and no zones. It is loaded with `descent`, `wheel` and `board` (`keep` in strata.py) and seen from the outer wall of place_outside.py (V8) and from two places here, in own meters:
- V1, the long lift, second opening:       (-85, 100, 59), 34 degrees to every side of (1, 0, 0). One looks down on the tower that grows
- V2, the window in the wall of `board`:   (-45, -119, -112), up to 70 degrees to the sides and straight up. There the blocks are set at the height of the eyes
So both see the same tower, and the second time one stands 170 m deeper.

- The tower that grows stands at 1 km in front of the light, out of a canyon in the lower layer. A second one grows down from the upper layer, on its left.
- Nothing has a top or a foot that can be seen, and behind the farthest thing there is always one more.
- What gives the shapes is the mist (mood `deep` in strata.py) and the haze behind them. The meshes come from build_kit_deep.py, which holds the light on their edges.
"""
import importlib
import math
import os
import random
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import place_lib
importlib.reload(place_lib)

p = place_lib.Place('deep', seed=5150)
r = p.rng

# --- Numbers ----------------------------------------------------------------------------------------------------------

M = 100.0
K = 0.5                                     # everything is half as large as in the big space of the old map, because it is half as far away
UPPER, LOWER, NEXT = 420, -430, 900         # underside of the upper layer, surface of the lower one, underside of the layer after the next
FOOT = -900                                 # nothing deeper than this can be seen through the mist
FAR_END, SIDE = 3060, 1500                  # the layers end here, that far to both sides
TOWER = 1000, 20, -290                      # what grows upwards. Its four posts stand 145 m around it
HANGING = 1350, -280, 400                   # what grows downwards, its three posts 195 m around it

# Openings of the layers as outlines from above. Nothing may read as a floor or a lid
CANYON = [(780, -100), (800, 90), (900, 230), (1100, 270), (1300, 200), (1450, 290), (1750, 380), (2050, 260), (2000, 30), (1650, 10), (1450, -120), (1230, -210), (1000, -230), (850, -190)]
LOWER_HOLES = [CANYON, [(1500, 520), (1800, 560), (1900, 780), (1600, 860), (1420, 700)], [(450, -520), (700, -600), (780, -820), (520, -900), (380, -700)]]
HOLE = [(1190, 120), (1200, 280), (1330, 360), (1480, 480), (1750, 490), (1900, 380), (1910, 150), (1780, -20), (1540, -80), (1320, -40)]
UPPER_HOLES = [HOLE, [(420, -80), (640, -120), (760, 60), (600, 180), (430, 120)]]

# Glow in the middle of each volume, linear color
HORIZON, ABOVE, VEIL, BEAM = (0.14, 0.20, 0.27), (0.17, 0.235, 0.30), (0.05, 0.072, 0.097), (0.13, 0.185, 0.24)
DEPTH, MIST, BESIDE, SECOND = (0.085, 0.125, 0.16), (0.05, 0.072, 0.098), (0.055, 0.079, 0.108), (0.25, 0.24, 0.205)

# Machines: seconds one of them needs for a block and back, and blocks that are there at the start. Below 40 s they look like toys
GROW_UP, GROW_DOWN = (48.0, 24), (60.0, 12)

TRUNKS, MASSES, CEILINGS, GROUNDS = ('Trunk_A', 'Trunk_B', 'Trunk_C'), ('Mass_A', 'Mass_B'), ('Ceiling_A', 'Ceiling_B'), ('Ground_A', 'Ground_B')
TALL = 400                                  # of a segment of a tower


# --- Helpers, all in meters -----------------------------------------------------------------------------------------------

def far(group, name, x, y, z, yaw=0.0, pitch=0.0, roll=0.0, scale=(1, 1, 1)):
    p.add(f'Far/{group}', f'SM_Deep_Far_{name}', x * M, y * M, z * M, yaw=yaw, pitch=pitch, roll=roll, scale=scale)


def inside(shape, x, y):
    """Whether a point lies in an outline."""
    found = False
    for (x0, y0), (x1, y1) in zip(shape, shape[1:] + shape[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
            found = not found
    return found


def layer(group, z, holes, up, size=500, across=(60, FAR_END), along=(-SIDE, SIDE), r=r):
    """A layer of large pieces, smaller ones around the openings. `up`: whether its ragged side points up. `across`, `along`: from and to in x and in y"""
    def cell(x, y, a):
        hits = [any(inside(h, x + a * i / 4, y + a * k / 4) for h in holes) for i in range(5) for k in range(5)]
        if all(hits):
            return
        if any(hits) and a > 200:
            for i in (0, 1):
                for k in (0, 1):
                    cell(x + i * a / 2, y + k * a / 2, a / 2)
            return
        if sum(hits) > 12:
            return
        s, loose, shift = a / 1000 * r.uniform(1.0, 1.05), 0.06 * a if any(hits) else 0.0, r.uniform(-9, 9)
        if up:              # terraces, or it reads as one floor
            shift -= r.choice((0, 0, 30, 65, 120))
        # Around an opening every piece ends at another place and height
        far(group, r.choice(GROUNDS if up else CEILINGS), x + a / 2 + r.uniform(-loose, loose), y + a / 2 + r.uniform(-loose, loose), z + shift * (2.0 if loose else 1.0),
            yaw=90 * r.randrange(4) + (r.uniform(-5, 5) if loose else r.uniform(-1, 1)), roll=180 if up else 0, scale=(s, s, K * r.uniform(0.92, 1.08) * (0.8 if a < size else 1.0)))

    for i in range(math.ceil((across[1] - across[0]) / size)):
        for k in range(round((along[1] - along[0]) / size)):
            cell(across[0] + i * size, along[0] + k * size, size)


def tower(group, x, y, z0, z1, s, kinds=(0, 1, 2), masses=3, far=far):
    """Segments on top of each other from z0 to z1, never quite in line, with masses that grew on it. `s` 1 is about 240 m wide."""
    n = max(1, round((z1 - z0) / (TALL * s)))
    parts = [r.uniform(0.85, 1.15) for _ in range(n)]
    z = z0
    for part in parts:
        tall, wide = (z1 - z0) * part / sum(parts), s * r.uniform(0.86, 1.12)
        far(group, TRUNKS[r.choice(kinds)], x + 9 * s * r.uniform(-1, 1), y + 9 * s * r.uniform(-1, 1), z, yaw=90 * r.randrange(4) + r.uniform(-4, 4), scale=(wide, wide, tall / TALL))
        z += tall
    for i in range(masses):
        a, m = r.uniform(0, math.tau), s * r.uniform(0.55, 1.0)
        far('Masses', r.choice(MASSES), x + 90 * s * math.cos(a), y + 90 * s * math.sin(a), z0 + (z1 - z0) * (i + r.random()) / masses, yaw=r.uniform(0, 360), scale=(m, m, m * r.uniform(0.8, 1.6)))


def root(x, y, z, s, n):
    """Where a tower meets a layer it gets wider."""
    for i in range(n):
        a, m = math.radians(360 / n * i + r.uniform(-30, 30)), s * r.uniform(0.7, 1.15)
        far('Masses', r.choice(MASSES), x + 95 * s * math.cos(a), y + 95 * s * math.sin(a), z + r.uniform(-20, 30), yaw=r.uniform(0, 360), scale=(m, m, m * r.uniform(0.7, 1.3)))


def line(group, name, a, b, wide=K, high=K):
    """A mesh of 1000 m along +X, stretched from one point to another."""
    d = [b[k] - a[k] for k in range(3)]
    far(group, name, *a, yaw=math.degrees(math.atan2(d[1], d[0])), pitch=math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), scale=(math.dist(a, b) / 1000, wide, high))


def post(x, y, z0, z1, wide):
    far('Posts', 'Block', x, y, (z0 + z1) / 2, scale=(wide, wide, z1 - z0))


def block(x, y, z, sx, sy, sz):
    """A place for a block and its scale, from the sizes of the old map in cm. x and y are its middle, z its bottom."""
    return x * K, y * K, z * K, sx * K / 8000, sy * K / 8000, sz * K / 5000       # size of Bay


def builder(label, x, y, z, rotation, radius, angles, below, steps, timing, machine, clearance, reach):
    """`steps`: blocks from bottom to top, in the actor's own directions. `radius`, `angles`: its posts, `below`: where the blocks come from, out of sight. Lengths of the old map."""
    posts = [(radius * K * math.cos(math.radians(a)), radius * K * math.sin(math.radians(a)), below * K) for a in angles]
    order = []
    for step in steps:      # inside a step, every machine takes what is closest to it
        rest = list(step)
        while rest:
            px, py, _ = posts[len(order) % len(posts)]
            order.append(min(rest, key=lambda q: math.hypot(q[0] - px, q[1] - py)))
            rest.remove(order[-1])
    b = p.spawn(unreal.StratumBuilder, label, f'{p.tag}/Far', x * M, y * M, z * M, rotation=rotation)
    p.put(b, block_mesh=p.mesh('SM_Deep_Far_Bay'), climber_mesh=p.mesh('SM_Deep_Far_Climber'), arm_mesh=p.mesh('SM_Deep_Far_Arm'), lamp_mesh=p.mesh('SM_LightStrip'),
          lamp=unreal.Transform(location=[-6700, 300, 12700], rotation=unreal.Rotator(), scale=[40, 5, 40]),
          blocks=[unreal.Transform(location=list(q[:3]), rotation=unreal.Rotator(), scale=list(q[3:])) for q in order], posts=[unreal.Vector(*q) for q in posts],
          cycle=timing[0], placed_at_start=timing[1], clearance=clearance * K, rest_reach=reach * K, machine_scale=machine * K)
    return [(q[0] / M, q[1] / M) for q in posts]


# --- The layers ---------------------------------------------------------------------------------------------------------------

layer('Upper', UPPER, UPPER_HOLES, False)
layer('Lower', LOWER, LOWER_HOLES, True)
for i, (x, y, z) in enumerate(((1450, -420, 0), (1700, 760, 30), (2550, 120, 60))):       # the next one, seen only through the hole
    far('Next', CEILINGS[i % 2], x, y, NEXT + z, yaw=90 * i + 3, scale=(0.9, 0.9, 0.4))
tower('Next', 2250, 330, 480, NEXT + 20, 0.55, masses=2)
far('Upper', 'Ceiling_B', 1235, -70, UPPER - 45, yaw=24, pitch=-13, roll=9, scale=(0.2, 0.24, 0.3))      # a plate that broke at the edge of the hole and hangs down

KEEPS = {(640, -330): (0.92, 0), (760, 560): (1.02, 1)}         # in front stand two towers like those of a cathedral instead: width, first piece

# --- Towers ----------------------------------------------------------------------------------------------------------------------

for x, y, s, kinds, masses in (
        (640, -330, 0.45, (0, 2), 5), (760, 560, 0.5, (0, 2), 6),               # the two dark ones in front, see KEEPS
        (380, -820, 0.6, (1, 2), 4), (500, 880, 0.6, (2, 0), 4), (1000, -1050, 0.6, (0,), 3), (1900, -1200, 0.8, (1, 2), 3), (1100, 1350, 0.7, (0, 1), 3), (2200, 1250, 0.8, (2,), 3),   # only seen from the window
        (1250, 470, 0.5, (1,), 4), (1900, -620, 0.6, (0, 2), 3), (2300, 480, 0.7, (2, 0), 3), (2700, -480, 0.7, (1, 0), 2)):
    tower('Towers', x, y, FOOT, UPPER + 25, s, kinds, masses, far=(lambda *a, **k: None) if (x, y) in KEEPS else far)      # the numbers of the generator are used up all the same
    root(x, y, UPPER - 8, s, 2)
    root(x, y, LOWER + 10, s * 0.9, 3)
    far('Masses', 'Roots', x, y, UPPER, yaw=r.uniform(0, 360), scale=(s, s, s * r.uniform(0.9, 1.3)))
for x, y, top, s in ((1370, -10, -500, 0.26), (1720, 200, -470, 0.35), (1640, 690, -400, 0.3)):      # never got as high as the player
    tower('Towers', x, y, FOOT, top, s, masses=1)
for x, y, s, long in ((830, -150, 0.35, 0.35), (1000, 420, 0.5, 0.45), (2150, -200, 0.8, 0.55), (560, 330, 0.3, 0.3), (330, -300, 0.35, 0.4), (1750, 800, 0.7, 0.6)):
    far('Hanging', 'Hanging', x, y, UPPER + 10, yaw=r.uniform(0, 360), scale=(s, s, long))

# --- Bridges and hoses --------------------------------------------------------------------------------------------------------------

BRIDGES = (((765, 520, -30), (1010, 190, -42), 0.5), ((1250, 450, 165), (1900, -600, 150), 0.6), ((2300, 460, -110), (2700, -460, -95), 0.8))     # the first one ends in the open, in front of the tower
for a, b, wide in BRIDGES:
    line('Bridges', 'Bridge', a, b, wide, wide)
line('Bridges', 'Bridge', (1230, -260, -590), (1310, 250, -600), 0.4, 0.4)          # deep in the canyon
far('Bridges', 'Frame', 1330, 240, LOWER - 10, yaw=70, scale=(0.4, 0.4, 0.45))
for a, b, wide, sag in (((640, -330, 260), (1900, -620, 235), 0.6, 0.65), ((760, 560, 245), (1250, 470, 240), 0.6, 0.6)):
    line('Hoses', 'Hoses', a, b, wide, sag)

# --- What is still being built ---------------------------------------------------------------------------------------------------------

u, steps = r.uniform, []
for i in range(12):                                                     # columns, something between them, a plate on top. 600 m in the end
    up, wide, deep = i * 10000, u(7000, 12500), u(7000, 11500)
    columns = [(-wide, -deep), (wide, -deep), (wide, deep), (-wide, deep), (u(-3000, 3000), u(-3000, 3000))]
    steps.append([block(*q, up, u(2200, 4200), 2600, 10050) for q in columns if r.random() < 0.85])
    steps.append([block(u(-6000, 6000), u(-6000, 6000), up + 50, *r.choice(((9500, 7000, 7600), (15000, 2000, 9000), (2200, 13500, 9300), (12000, 9000, 4000)))) for _ in range(r.choice((1, 1, 2)))])
    steps.append([block(u(-6500, 6500), u(-5000, 5000), up + 10000, u(16000, 33000), u(16000, 28000), u(1500, 3400))])
x, y, z = TOWER
for px, py in builder('Deep_Tower', x, y, z, unreal.Rotator(), 29000, (38, 130, 222, 310), -68000, steps, GROW_UP, 1.2, 9000, 23000):
    post(x + px, y + py, FOOT, UPPER + 25, 10.5)
tower('Towers', x, y, FOOT, z - 2, 0.5, masses=0)                       # what it stands on

steps = []
for i in range(12):                                                     # it gets thinner on its way down
    on, w = i * 10000, 17000 * (1.0 - 0.045 * i)
    steps.append([block(u(-3000, 3000), u(-3000, 3000), on, w * u(0.7, 1.3), w * u(0.7, 1.3), 10050)])
    steps.append([block(cx * w * 0.8, cy * w * 0.8, on + u(0, 2500), w * u(0.3, 0.7), w * u(0.3, 0.7), u(6000, 19000)) for cx, cy in ((-1, 0), (0, 1), (1, 0), (0, -1)) if r.random() < 0.7])
x, y, z = HANGING
for px, py in builder('Deep_Hanging', x, y, z, unreal.Rotator(roll=180), 39000, (70, 190, 310), -15000, steps, GROW_DOWN, 1.5, 15000, 27000):
    post(x + px, y - py, LOWER - 80, UPPER + 60, 13)                    # it stands on its head, so its y is turned around

# --- Cathedrals -----------------------------------------------------------------------------------------------------------------------------
# See far_gothic.py. An own generator again. The large one hangs from the upper layer with its spires down, between the left tower in front and the one that grows

g = random.Random(51)


def keep(x, y, z0, z1, s, first):
    """A tower of pieces that are 190 m high, each a little thinner than the one below"""
    n = round((z1 - z0) / (190 * s))
    for i in range(n):
        wide = s * (1.12 - 0.2 * i / n)
        far('Gothic', ('Keep_A', 'Keep_B')[(first + i) % 2], x, y, z0 + (z1 - z0) * i / n, yaw=90 * g.randrange(4) + 3, scale=(wide, wide, (z1 - z0) / n / 190))
        if i:                               # where two pieces meet, what grew out of the lower one
            far('Gothic', ('Crown_A', 'Crown_B')[(first + i) % 2], x, y, z0 + (z1 - z0) * i / n - 12, yaw=90 * g.randrange(4) + 3, scale=(wide, wide, wide * g.uniform(0.85, 1.25)))


for (x, y), (s, first) in KEEPS.items():
    keep(x, y, LOWER - 70, UPPER + 20, s, first)
far('Gothic', 'Minster', 690, -195, UPPER + 14, yaw=205, roll=180, scale=(1.3, 1.3, 1.3))
for x, y, s, high, hangs, kind in ((545, -20, 0.8, 0.9, False, 'A'), (900, -470, 1.0, 1.25, False, 'B'), (930, 330, 0.9, 1.1, False, 'A'), (1330, 640, 1.3, 1.6, False, 'B'),
                                   (980, 330, 1.0, 1.15, True, 'B'), (420, 250, 0.55, 0.7, True, 'A'), (1120, -560, 1.2, 1.3, True, 'A'), (1750, -350, 1.6, 1.7, True, 'B')):
    far('Gothic', f'Spires_{kind}', x, y, UPPER + 6 if hangs else LOWER - 25, yaw=g.uniform(0, 360), roll=180 if hangs else 0, scale=(s, s, s * high))
for a, b, n, wide in (((640, -330, -72), (760, 560, -66), 2, 1.1), ((760, 560, 150), (1250, 470, 158), 1, 1.2), ((640, -330, 118), (380, -820, 122), 1, 1.2)):
    for i in range(n):
        q, e = ([a[k] + (b[k] - a[k]) * t for k in range(3)] for t in (i / n, (i + 1) / n))
        far('Gothic', 'Viaduct', *q, yaw=math.degrees(math.atan2(e[1] - q[1], e[0] - q[0])), scale=(math.dist(q, e) / 400, wide, wide))

p.haze('Deep_Minster', 1130 * M, -330 * M, 250 * M, 230 * M, 330 * M, 270 * M, [0.8 * v for v in VEIL], top=0.5)          # light behind the one that hangs, or it is lost in front of the layer

# --- Lamps --------------------------------------------------------------------------------------------------------------------------------
# Many small cold ones show how large the towers are, smaller than two pixels they would glitter. A few warm ones only where somebody could stand

for x, y, z, size, rows, columns, gap in ((580, -356, 62, 0.45, 6, 4, 11), (582, -330, -128, 0.45, 4, 5, 11), (696, 545, 128, 0.5, 7, 3, 13), (698, 572, -62, 0.5, 3, 5, 13), (1186, 452, 42, 0.65, 6, 4, 15),
                                          (1826, -650, 92, 0.95, 5, 4, 22), (2216, 455, 60, 1.2, 4, 4, 26)):
    for i in range(rows):
        for k in range(columns):
            if r.random() < 0.5:
                wide = r.choice((1, 1, 1.8))
                if x > 700:                 # the two in front have windows
                    p.add('Far/Lights', 'SM_LightStrip', x * M, (y + k * gap) * M, (z + i * gap * 1.4) * M, scale=(120 * size, 1.4 * size * wide, 5.5 * size))
warm = [(1178, 480, 21)]
for (a, b, wide), parts in zip(BRIDGES, ((0.22, 0.5, 0.93), (0.3, 0.72), (0.4,))):
    warm += [tuple(a[k] + (b[k] - a[k]) * t + (30 * wide if k == 2 else 0) for k in range(3)) for t in parts]
for x, y, z in warm:
    s = max(0.5, x / 1500)                  # the same size to the eye
    p.add('Far/Lights', 'SM_LightStrip_Warm', x * M, y * M, z * M, scale=(30 * s, 1.8 * s, 14 * s))

# --- Haze: what all of it stands in front of ------------------------------------------------------------------------------------------------

for label, at, size, color, more in (
        ('Glow', (2800, 60, -40), (700, 1700, 460), HORIZON, {}),
        ('Above', (2350, 230, 690), (560, 900, 260), ABOVE, {}),
        ('Beam', (1530, 220, 90), (190, 210, 560), BEAM, dict(top=1.0, pitch=14)),              # falls through the hole, behind the tower
        ('Veil', (1500, 150, 0), (430, 560, 520), VEIL, dict(top=0.6, pitch=8)),
        ('Depth', (1350, 20, -640), (760, 420, 200), DEPTH, {}),
        ('Depth_Side', (1650, 690, -640), (330, 330, 190), [0.9 * v for v in DEPTH], {}),
        ('Mist', (1250, 60, LOWER + 5), (850, 950, 75), MIST, dict(noise=0.45, size=3.0)),
        ('Side', (2250, -1560, -10), (760, 1150, 640), [0.6 * v for v in BESIDE], dict(noise=0.35, size=2.5)),      # wide and with wisps, or it is a round spot from the wheel
        ('Second', (2520, 745, -15), (300, 215, 175), SECOND, {})):                             # another shade on purpose. Hidden behind a tower in the first view
    p.haze(f'Deep_{label}', *(v * M for v in at), *(v * M for v in size), color, **more)
tower('Second', 2440, 770, FOOT, 20, 0.22, masses=1)                    # a faint shape in it, or it looks like a lamp on a last wall

# --- High above both windows ---------------------------------------------------------------------------------------------------------------------
# From the ledge of place_outside.py, (-10, 14, -117), and from the window of `board`, (-43, -113, -112), one looks straight up, and there the space went on without anything in it.
# V1 sees nothing of this: it is all beside its 34 degrees or above them. Keep out of the shaft (x -306 to -98, y -44 to 164, all the way up) and of the cell (y 40 to 93, z 320 to 350).
# With `board` the walls of the shaft are not loaded, but its machines and rows of lamps always are, and they hung in the sky. So the outside of the shaft has to stand in front of them.
# An own generator, so that everything above stays as it is.

n = random.Random(616)
GAP = [(-215, -430), (-150, -560), (-20, -600), (40, -470), (15, -350), (-90, -300), (-190, -330)]          # through here one sees the next layer
layer('Back', UPPER, [GAP], False, 250, (-440, 60), (-1810, -60), n)
layer('Back', UPPER, [], False, 250, (-190, 60), (210, 1460), n)
for y in (0, 130):                          # between them, beside the shaft: thin, nothing may hang down to the cell
    far('Back', CEILINGS[y > 0], -8, y + 5, UPPER + 6, yaw=n.choice((90, 270)), scale=(0.14, 0.125, 0.16))
for k, (x, y) in enumerate(((-80, -470), (330, -520), (-420, -900))):
    far('Next', CEILINGS[k % 2], x, y, NEXT + 25 * k, yaw=90 * k + 5, scale=(0.42, 0.42, 0.3))

# The shaft from outside: a wall that goes up into the layer. Its ragged side looks away from the shaft
for x, z, s, turn in ((-42, 82, 0.19, 0), (-60, 262, 0.2, 180), (-211, 55, 0.248, 180), (-225, 290, 0.24, 0), (-150, 400, 0.2, 0), (-99, -7, 0.112, 180)):
    far('Shaft', n.choice(CEILINGS), x, -66 + n.uniform(-3, 3), z, yaw=turn, roll=90 if turn == 0 else -90, scale=(s, s, 0.045))
# Its back is what one sees from V1 to the left, past the wall of place_descent.py, from 170 m away: flat, with one grid of windows from edge to edge. Piers stand in front of it. They
# end at its lower edge: longer ones hang into the view from the window of `board`
for x, y, s, z0, z1, joint in ((58, -52, 0.36, -4, 214, 0.52), (33, -42, 0.17, 10, 176, 0.36), (10, -40, 0.28, -14, 236, 0.60), (-13, -43, 0.16, 4, 150, 0.45), (-36, -40, 0.24, -10, 190, 0.40)):
    half = z0 + (z1 - z0) * joint
    for k, (low, high) in enumerate(((z0, half), (half, z1))):
        far('Shaft_Piers', ('Keep_A', 'Keep_B')[(round(x) + k) % 2], x, y, low, yaw=(90, 180, 270, 0)[(round(x) + k) % 4] + 2, scale=(s * (1.06 - 0.14 * k), s * (1.06 - 0.14 * k), (high - low) / 190))
    far('Shaft_Piers', 'Crown_A', x, y, half - 4, yaw=7, scale=(s, s, 1.1 * s))
    far('Shaft_Piers', 'Crown_B', x, y, z0 + 4, yaw=94, roll=180, scale=(0.94 * s, 0.94 * s, 0.6 * s))


def rising(x, y, z0, z1, s, first):
    """As tower(), with the own generator and without masses"""
    count = max(1, round((z1 - z0) / (TALL * s)))
    for i in range(count):
        far('Near', TRUNKS[(first + i) % 3], x + 8 * s * n.uniform(-1, 1), y + 8 * s * n.uniform(-1, 1), z0 + (z1 - z0) * i / count, yaw=90 * n.randrange(4) + n.uniform(-4, 4),
            scale=(s * n.uniform(0.88, 1.1), s * n.uniform(0.88, 1.1), (z1 - z0) / count / TALL))


rising(-41, -216, -40, UPPER + 25, 0.19, 0)             # goes on where the corner of the slot for the load ends
rising(-120, -455, FOOT, NEXT + 20, 0.36, 1)            # through the gap into the next layer
rising(-300, -330, -200, UPPER + 25, 0.42, 2)
for x, y, z, s, high in ((-41, -216, 96, 0.17, 0.14), (-46, -222, 330, 0.24, 0.22), (-120, -455, 205, 0.42, 0.3), (-126, -452, 408, 0.5, 0.3), (-150, -84, 236, 0.17, 0.22), (-250, -86, 120, 0.2, 0.26),
                         (-10, -118, UPPER + 12, 0.42, 0.24), (60, -300, UPPER + 5, 0.4, 0.3)):          # the last but one holds the ropes of the load in `board`: (-5 to -14, -78 to -158), their ends are at 416 to 556
    far('Near', MASSES[n.randrange(2)], x, y, z, yaw=n.uniform(0, 360), scale=(s, s, high))
for x, y, s, long in ((22, -205, 0.24, 0.42), (-95, -330, 0.3, 0.3), (30, -70, 0.16, 0.26), (110, -560, 0.45, 0.4), (250, -332, 0.5, 0.52), (20, 300, 0.3, 0.34), (-60, 520, 0.42, 0.46)):       # shafts that hang down
    far('Near', 'Hanging', x, y, UPPER + 8, yaw=n.uniform(0, 360), scale=(s, s, long))
SPANS = (((-52, -70, 178), (-128, -440, 196), 0.3), ((-30, -216, 262), (238, -330, 274), 0.32), ((-120, -455, 60), (380, -820, 74), 0.42), ((-32, 330, 212), (500, 880, 238), 0.5))
for a, b, wide in SPANS:
    line('Near', 'Bridge', a, b, wide, wide)
line('Near', 'Hoses', (-120, -455, 330), (380, -820, 318), 0.45, 0.5)
line('Near', 'Hoses', (-60, -62, 330), (-41, -216, 318), 0.5, 0.14)

# Their lamps: in rows below the edge of a gallery or along the deck of a bridge, so that each one hangs on something. Size and distance for 100 to 500 m


def gallery(x, y, z, sx, sy, every, size, warm=()):
    """A floor around something, with lamps on its edges. `warm`: numbers of the warm ones"""
    far('Galleries', 'Block', x, y, z, scale=(sx, sy, 5 * size))
    far('Galleries', 'Block', x, y, z + 6 * size, scale=(sx - 3, sy - 3, 8 * size))
    k = 0
    for yaw, out, long in ((0, sx, sy), (90, sy, sx), (180, sx, sy), (270, sy, sx)):
        c, s = round(math.cos(math.radians(yaw))), round(math.sin(math.radians(yaw)))
        spots = max(1, round(long / every))
        for i in range(spots):
            u = long * ((i + 0.5) / spots - 0.5)
            if n.random() < 0.72:
                p.add('Far/Lights', 'SM_LightStrip_Warm' if k in warm else 'SM_LightStrip', (x + c * out / 2 - s * u) * M, (y + s * out / 2 + c * u) * M, (z - 0.6 * size) * M, yaw=yaw,
                      scale=(9 * size, 1.5 * size, 5 * size))
            k += 1


for spot in ((-41, -216, 58, 58, 56, 13, 0.55, (3,)), (-41, -216, 214, 60, 60, 13, 0.8, (9, 10)), (-120, -455, 118, 108, 104, 22, 1.0, (2,)), (-120, -455, 296, 112, 106, 22, 1.3, ()),
             (-300, -330, 170, 122, 118, 26, 1.1, ()), (-96, -72, 92, 150, 26, 19, 0.7, (5,)), (-148, -71, 18, 84, 23, 13, 0.5, (2,)), (-196, -70, 196, 120, 25, 21, 0.9, ()), (-190, -70, 300, 210, 24, 24, 1.1, ()), (-10, -118, 372, 74, 100, 17, 1.1, (6,))):
    gallery(*spot)
for a, b, wide in SPANS:
    d, flat = [b[k] - a[k] for k in range(3)], math.dist(a[:2], b[:2])
    yaw, size = math.degrees(math.atan2(d[1], d[0])), 2.2 * wide
    for i in range(round(flat / 34)):
        if n.random() < 0.6:
            t, side = (i + 0.5) / round(flat / 34), n.choice((-1, 1))
            p.add('Far/Lights', 'SM_LightStrip', *((a[k] + d[k] * t + (side * 26.4 * wide * (-d[1], d[0])[k] / flat if k < 2 else 0)) * M for k in range(3)), yaw=yaw + 90, scale=(9 * size, 1.5 * size, 5 * size))
p.haze('Deep_Above_Back', -80 * M, -450 * M, 665 * M, 200 * M, 220 * M, 150 * M, [0.6 * v for v in ABOVE])          # behind the gap, so that what goes through it stands in front of something

# --- A stream of air, only to look at ---------------------------------------------------------------------

p.stream('Deep_Stream', 11, [[M * v for v in q] for q in ((94, -212, -160), (194, -172, -120), (324, -152, -60), (484, -202, 20))], power=1.3, speed=14)

RESULT = p.finish()
