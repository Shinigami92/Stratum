"""Stratum 3, the spiral: a second tank, 50 m across and empty, that leans by 12 degrees. A ramp winds up its wall for almost three turns. Units are cm, own coordinates.
Needs build_kit_pipes.py.

The whole tank leans, with its floor and its ramp: towards +Y. What hangs or is built in later is plumb: lamps, platforms, ledges, ladders and the line from the dome.
Everything that leans is written in the coordinates of the tank and goes through lean() or T(). `phi` counts along the ramp from its start, `s` is the height along the axis.

     phi    what
      68    broken off. Three ladders and ledges, where the wall leans away
     141    Sphere_Spiral, above the entrance
     211    a gap to jump over
     310    a longer one, somebody laid planks over it. He sat behind it
     504    a platform on a beam goes to and fro, past the window into the lake
     589    a gap where the wall leans over
     674    the second platform
     789    a gap
     862    a level seat in the steepest part, with a toolbox
     951    two gaps with a last piece between them
    1035    the exit at (5600, 0, 3600)
Nobody has to go on from here, it is the loop L3 of docs/spoilers/WORLD_LOOPS.md:
    1110    one more gap
    1262    a gate out of the tank. A stair, and a button for the door that was shut when one stood at the lake for the first time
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
import build_kit_pipes as kit
importlib.reload(place_lib)
importlib.reload(rp)
importlib.reload(kit)
from place_lib import ACT, CLIP, COLD, L

p = place_lib.Place('spiral')
r = p.rng

# --- Numbers to tune ------------------------------------------------------------------------------------------------------

TILT, R = 12.0, 2500                        # degrees, and the radius of the tank
MIDDLE_X = 2800                             # of its floor. That one passes the entrance at height 0
HIGH = 4500                                 # of its wall. The dome is 1000 higher
EXIT_X, EXIT_Z = 5600, 3600
JUMP, PLANKS, CLIMB, RIDE = 5.2, 13.0, 36.0, 45.0       # degrees that are missing. 5.2 are 2.3 m in the middle of the ramp and the rest of its broken edges
SPEED, PAUSE, RAMP = 130, 5.0, 1.5          # of the platforms
WINDOW = 170.0, 190.0                       # directions in the tank
WINDOW_LOW, WINDOW_UP = 30, 430             # above the ramp there
POOL = -305                                 # what is left of the water, on the low side. It also stands a hand high on the lowest part of the ramp, along the wall

# From the bottom to the top. Upwards the ramp is level only near the directions 70 and 290 of the tank, in between it is steep: no jumps there, they only reach 70 cm high. 'run' has pieces of 15 degrees, 'last' and 'first' are the broken ends before and after something, half as long
WAY = [('run', 4), ('last',), ('climb', CLIMB), ('first',), ('run', 6), ('last',), ('gap', JUMP), ('first',), ('run', 5), ('last',), ('planks', PLANKS), ('first',), ('run', 10), ('last',),
       ('ride', RIDE), ('first',), ('run', 3), ('last',), ('gap', JUMP), ('first',), ('run', 3), ('last',), ('ride', RIDE), ('first',), ('run', 5), ('last',), ('gap', JUMP), ('first',),
       ('run', 9), ('last',), ('gap', JUMP), ('last',), ('gap', JUMP), ('first',), ('run', 6)]
EXIT_PIECE = 0.5 + 1                        # the exit is so many pieces before the end of the last run
UP = [('run', 3), ('last',), ('gap', JUMP), ('first',), ('run', 10), ('last',)]         # on past the exit. More doesn't fit below the end of the wall
LAKE_DIRECTION, LAKE_Z = 218.0, 4450        # of the gate up there, and its floor. A stair of 3.5 m leads from it to the first ledge of the lake
LAKE, LAKE_FLOOR = (-6200, 0), 4800         # its middle in the coordinates of this place, and that ledge
LAKE_DOOR = 343.75                          # direction of Door_Lake from there. place_cistern.py: 253.75, turned by 90 degrees

CHALK = (250, 232, 196)                      # a tank that has been dry for a long time: chalk and dust. The pipes before it are green, the lake is blue, the fans after it are turquoise

# --- The tank leans ---------------------------------------------------------------------------------------------------------

CT, ST = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
half_up = EXIT_Z / 2                        # the axis goes through y 0 half way up between entrance and exit
F = MIDDLE_X, -half_up * ST * CT, half_up * ST * ST     # middle of the floor


def tank(x, y, z):
    """From the coordinates of the tank to those of the place."""
    return F[0] + x, F[1] + CT * y + ST * z, F[2] - ST * y + CT * z


def T(angle, reach, s):
    return tank(reach * math.cos(math.radians(angle)), reach * math.sin(math.radians(angle)), s)


def in_tank(x, y, z):
    """The other way: direction, distance from the axis and height."""
    a, b, c = x - F[0], y - F[1], z - F[2]
    v, w = CT * b - ST * c, ST * b + CT * c
    return math.degrees(math.atan2(v, a)) % 360, math.hypot(a, v), w


def lean(rows):
    """Rows of round_place in the coordinates of the tank, as they are needed in the place."""
    out = []
    for mesh, x, y, z, yaw, pitch, scale, collide, *more in rows:
        roll = more[0] if more else 0.0
        q, w, o = (math.radians(v) for v in (pitch, yaw, roll))
        sp, cp, sy, cy, sr, cr = math.sin(q), math.cos(q), math.sin(w), math.cos(w), math.sin(o), math.cos(o)
        axes = ((cp * cy, cp * sy, sp), (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp), (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp))
        a, b, c = ((v[0], CT * v[1] + ST * v[2], -ST * v[1] + CT * v[2]) for v in axes)
        yaw = math.atan2(a[1], a[0])
        side = -math.sin(yaw), math.cos(yaw)
        out.append((mesh, *tank(x, y, z), math.degrees(yaw), math.degrees(math.atan2(a[2], math.hypot(a[0], a[1]))), scale, collide,
                    math.degrees(math.atan2(c[0] * side[0] + c[1] * side[1], b[0] * side[0] + b[1] * side[1]))))
    return out


def plank(group, x0, x1, y0, y1, z0, z1, collide=True):
    """A box in the coordinates of the tank."""
    p.rows(group, lean([rp.box((x0 + x1) / 2, (y0 + y1) / 2, z1, x1 - x0, y1 - y0, z1 - z0, collide=collide)]))


def outwards(angle):
    """The level direction in which the wall lies."""
    return math.degrees(math.atan2(CT * math.sin(math.radians(angle)), math.cos(math.radians(angle))))


def off(at, yaw, reach, side=0.0):
    c, s = rp.direction(yaw)
    return at[0] + c * reach - s * side, at[1] + s * reach + c * side


# --- The way ------------------------------------------------------------------------------------------------------------------

TOP_AT, _, TOP_S = in_tank(EXIT_X - 330, 0, EXIT_Z)     # where the exit goes through the wall


def pieces(way, phi):
    """[(kind, from, to)] and where it ends"""
    out = []
    for kind, *more in way:
        for _ in range(more[0] if kind == 'run' else 1):
            size = 15 if kind == 'run' else more[0] if more else 7.5
            out.append((kind, phi, phi + size))
            phi += size
    return out, phi


parts, phi = pieces(WAY, 0.0)
PHI_EXIT = phi - 15 * EXIT_PIECE
START = (TOP_AT - PHI_EXIT) % 360           # direction where the ramp begins
MAIN = len(parts)
more, PHI_END = pieces(UP, phi)
parts += more
PHI_LAKE = PHI_EXIT + (LAKE_DIRECTION - START - PHI_EXIT) % 360         # the gate towards the lake
CLIMB_AT = next(b for kind, a, b in parts if kind == 'climb')
CLIMB_UP = TOP_S - kit.RAMP_RISE * PHI_EXIT / 15        # what the ramp doesn't do
MID = R - 150                               # the middle of the ramp


def S(phi):
    return kit.RAMP_RISE * phi / 15 + (CLIMB_UP if phi >= CLIMB_AT - 0.01 else 0.0)


def on_ramp(phi, reach=MID, up=0.0):
    return T(START + phi, reach, S(phi) + up)


GAPS = [(kind, a, b) for kind, a, b in parts if kind not in ('run', 'last', 'first')]
own = random.Random(3)                      # for the way on past the exit, so everything below it stays as it was


def has_rail(i, a, b):
    if i < MAIN:
        return r.random() < 0.62 and 0 < i < MAIN - 2
    return own.random() < 0.55 or b > PHI_LAKE - 9          # always across from the gate, where one turns


worn = random.Random(8)                     # which brackets of the ramp are gone
BRACKETS = [worn.choices(('SM_Spiral_Ramp', 'SM_Spiral_Ramp_B', 'SM_Spiral_Ramp_C', 'SM_Spiral_Ramp_Bent'), (45, 27, 18, 10))[0] for _ in parts]
for i, (kind, a, b) in enumerate(parts):
    if kind in ('last', 'first', 'run'):
        mesh = {'run': BRACKETS[i], 'last': 'SM_Spiral_Ramp_Last', 'first': 'SM_Spiral_Ramp_First'}[kind]
        p.rows('Way/Ramp', lean([rp.on_wall(mesh, 25, START + (a + b) / 2, z=S(a))]))
    if kind == 'run' and has_rail(i, a, b):                                             # the rest is open
        p.rows('Way/Rail', lean([rp.on_wall('SM_Spiral_Ramp_Rail', 25, START + (a + b) / 2, z=S(a), collide=False)]))
        for q in (a, a + 7.5):
            x0, y0, x1, y1 = (v for k in (q, q + 7.5) for v in off((0, 0), START + k, R - kit.RAIL_AT))
            p.rows(CLIP, lean([rp.box((x0 + x1) / 2, (y0 + y1) / 2, S(a) + kit.RAMP_RISE * (q - a + 3.75) / 15 + 128, math.dist((x0, y0), (x1, y1)) + 4, 8, 140,
                                      math.degrees(math.atan2(y1 - y0, x1 - x0)), math.degrees(math.atan2(kit.RAMP_RISE / 2, math.dist((x0, y0), (x1, y1)))))]))

# Ropes on some of the brackets, one still holds a bucket. They end at least 3 m above the turn below
ROPES = [(i, long) for i, long in ((next(i for i, q in enumerate(parts) if q[0] == 'run' and q[1] >= phi and 'Bent' not in BRACKETS[i]), long) for phi, long in ((395, 330), (640, 520), (815, 250), (1000, 440)))]
for k, (i, long) in enumerate(ROPES):
    x, y, z = on_ramp(parts[i][1] + 12.5, R - 206, -58)         # the last of its three
    p.turned('Way/Ropes', x, y, z + 4, 40, 7, 7, outwards(START + parts[i][1] + 12.5) + 90, collide=False)
    p.add('Way/Ropes', 'SM_Cable', x, y, z - long, pitch=90, scale=(long / 1000, 0.8, 0.8))
    if k == 1:
        p.rows('Things', rp.thing('SM_Bucket_Dented', x, y, z - long - 34, 50, 6))

# --- 1. Wall, floor, dome --------------------------------------------------------------------------------------------------------

IN_AT, _, IN_S = in_tank(330, 0, 0)
ride_1, ride_2 = [(a, b) for kind, a, b in GAPS if kind == 'ride']
WINDOW_S = S((ride_1[0] + ride_1[1]) / 2)
LOW_W, UP_W = WINDOW_S + WINDOW_LOW, WINDOW_S + WINDOW_UP
walls = rp.round_room(25, HIGH, [(IN_AT - 4.4, IN_AT + 4.4, 0, 335), (TOP_AT - 4.4, TOP_AT + 4.4, TOP_S - 45, TOP_S + 335), (*WINDOW, LOW_W, UP_W)], roof='dome', seed=21, style='water')
# The gate towards the lake cuts one more panel. Only that one is made again: in one call all panels after it would get another face
LAKE_S = (LAKE_Z - F[2] + ST * R * math.sin(math.radians(LAKE_DIRECTION))) / CT
again = rp.round_room(25, HIGH, [(LAKE_DIRECTION - 4.4, LAKE_DIRECTION + 4.4, LAKE_S - 45, LAKE_S + 335)], seed=21, sectors=[int(LAKE_DIRECTION // 15)])
whole = [q for q in again if 'Plain' not in q[0]]
kept = {round(q[3]) for q in whole}
walls = [q for q in walls if math.dist(q[1:3], whole[0][1:3]) > 1 or q[3] > HIGH - 1 or round(q[3]) in kept] + [q for q in again if 'Plain' in q[0]]
p.rows('Tank/Walls', lean([q for q in walls if q[6][2] > 0]))
TILE = 868
GATE = 460                                  # so far the level floor of the entrance reaches into the tank
for i in range(6):                          # many blocks, because the mist is worked out per vertex
    for j in range(6):
        if (i, j) == (0, 3):                # here one comes in, and the leaning floor would rise above the level one
            side = in_tank(GATE, 0, 0)[1] * math.sin(math.radians(IN_AT))
            plank('Tank/Floor', GATE - 2 - MIDDLE_X, TILE * -2, 0, TILE, -100, 0)
            plank('Tank/Floor', TILE * -3, GATE - 2 - MIDDLE_X, side + 340, TILE, -100, 0)
            continue
        plank('Tank/Floor', TILE * (i - 3), TILE * (i - 2), TILE * (j - 3), TILE * (j - 2), -100, 0)
for s0, reach, high in ((HIGH - 40, 70, 70), (26, 80, 26)):         # hoops at the top and at the bottom
    n = 72
    for k in range(n):
        a = 360 / n * (k + 0.5)
        if abs(a - LAKE_DIRECTION) > 6 if s0 > 100 else abs((a - IN_AT + 180) % 360 - 180) > 7 and not -4 < (a - START) % 360 < 20:
            x, y = off((0, 0), a, R - reach / 2 + 20)
            p.rows('Tank/Hoops', lean([rp.box(x, y, s0, reach, 2 * (R + 20) * math.tan(math.pi / n) + 1.5, high, a, collide=False)]))
for k in range(24):                         # seams of the floor, they lead to a grate in the middle that is shut
    a = 15 * k + 7.5
    if abs((a - IN_AT + 180) % 360 - 180) < 7:
        continue
    for r0, r1 in ((420, 1100), (1140, 1780), (1820, 2380)) if k % 2 else ((1140, 1780), (1820, 2380)):
        x, y = off((0, 0), a, (r0 + r1) / 2)
        p.rows('Tank/Seams', lean([rp.box(x, y, 2.2 + 0.3 * (k % 2), r1 - r0, 17, 12, a, collide=False)]))
for reach, n, wide in ((400, 24, 40), (1120, 48, 24), (1800, 72, 24)):
    for k in range(n):
        a = 360 / n * (k + 0.5)
        if reach < 1800 or abs((a - IN_AT + 180) % 360 - 180) > 6:
            x, y = off((0, 0), a, reach)
            p.rows('Tank/Seams', lean([rp.box(x, y, 3.4 + 0.5 * (k % 2), wide, 2 * (reach + wide / 2) * math.tan(math.pi / n) + 1, 14, a, collide=False)]))
for k in range(-6, 7):
    half = math.sqrt(385 ** 2 - (58 * k) ** 2)
    plank('Tank/Seams', 58 * k - 13, 58 * k + 13, -half, half, -6, 4.5 - 0.3 * abs(k), False)
HUB = HIGH + 975                            # below the top of the dome: from here hangs a line that shows how much everything else leans
plank('Tank/Hub', -210, 210, -210, 210, HUB - 40, HUB + 60, False)
plank('Tank/Hub', -150, 150, -150, 150, HUB - 74, HUB - 39, False)
for k in range(8):
    x, y = off((0, 0), 45 * k + 22.5, 330)
    p.rows('Light/Dome', lean([('SM_LightStrip', x, y, HUB - 24, 45 * k + 22.5, 0.0, (1.2, 0.5, 0.6), False)]))
    x, y = off((0, 0), 45 * k, 270)
    p.rows('Tank/Hub', lean([rp.box(x, y, HUB + 14, 260, 26, 30, 45 * k, collide=False)]))
x, y, z = tank(0, 0, HUB - 74)
BOB = F[2] - ST * (y - F[1]) / CT + 150     # one and a half meters above the floor
for k in range(3):
    p.add('Tank/Plumb', 'SM_Cable', x, y, BOB + 100 + (z - BOB - 100) * k / 3, pitch=90, scale=((z - BOB - 100) / 3000, 1.1, 1.1))
p.add('Tank/Plumb', 'SM_Pipe', x, y, BOB, scale=(0.42, 0.42, 0.1), collide=True)
p.block('Tank/Plumb', x - 9, x + 9, y - 9, y + 9, BOB - 24, BOB + 2, False)

# Below the dome hangs what is left of a way for those who built it. It stands black in front of a mist that one only sees when looking up
LOFT, LOFT_AT = 2050, HIGH + 130
STEP = 2 * (LOFT + 30) * math.tan(math.radians(7.5)) + 2
for k in range(24):
    if k in (1, 2, 8, 12, 13, 14, 19, 23):
        continue
    a, drop = 15 * k + 7.5, {20: 21.0, 9: -13.0, 3: 7.0}.get(k, 0.0)        # some pieces only hang on one end. Positive: at the end with the smaller angle, it sinks
    pivot = off(off((0, 0), a, LOFT), a + 90, math.copysign(STEP / 2, drop) if drop else 0.0)
    c, s = rp.direction(drop)

    def loft(u, v, w, long, wide, high):
        """`u` along it, `v` away from the axis, `w` up: the middle of the top of a box"""
        u -= math.copysign(STEP / 2, drop) if drop else 0.0
        return rp.box(*off(pivot, a + 90, u * c - w * s, -v), LOFT_AT + u * s + w * c, long, wide, high, a + 90, drop, collide=False)
    rows = [loft(0, 0, 0, STEP, 62, 8)] + [loft(0, v, 5, STEP, 9, 26) for v in (-32, 32)] + [loft(0, -30, w, STEP, 4, 4) for w in (56, 104)]
    rows += [loft(u, -30, 104, 5, 5, 104) for u in (-STEP / 4, STEP / 4)]
    for u in ((-STEP / 2 + 30, STEP / 2 - 30) if not drop else (-math.copysign(20, drop),)):
        rows.append(rp.box(*off(pivot, a + 90, u, -24), LOFT_AT + 262, 5, 5, 268, a + 90, collide=False))
    p.rows('Tank/Loft', lean(rows))
for a, out in ((292, 6), (311, -40), (338, 0), (20, 0), (100, 10), (205, -20)):        # a few lamps of that way still burn, small and far away
    x, y = off((0, 0), a, LOFT + out)
    p.rows('Light/Loft', lean([('SM_LightStrip', x, y, LOFT_AT - 30, a, 0.0, (0.6, 0.11, 0.5), False)]))

# What broke off lies below, half in the water
for a, reach, turn, tilt, mesh in ((118, 1890, 40, 17, 'SM_Spiral_Ramp_First'), (101, 1560, 200, -14, 'SM_Spiral_Ramp_Last'), (131, 1500, 95, 9, 'SM_Spiral_Ramp_Last')):
    x, y = off((0, 0), a, reach)
    p.rows('Tank/Rubble', lean([(mesh, x, y, 38, turn, tilt, (1, 1, 1), True)]))
for _ in range(26):
    a, reach, size = r.uniform(92, 142), r.uniform(1250, 2200), r.uniform(14, 62)
    x, y = off((0, 0), a, reach)
    p.rows('Tank/Rubble', lean([rp.box(x, y, 0.55 * size, size * r.uniform(1.0, 2.0), size * r.uniform(0.8, 1.4), size, r.uniform(0, 180), r.uniform(-16, 16))]))
p.add('Water/Drops', 'SM_Drops', 2950, 1745, 5250, scale=(0.3, 0.3, 1))
p.add('Water/Rings', 'SM_Drain_Rings', 2950, 1745, POOL + 1.4, scale=(0.3, 0.3, 1))
# The water is a mirror. In Forward it shows the reflection capture next to its middle, but the engine only looks that up again when a thing moves: so it does, by half a millimeter
p.mover('Spiral_Pool', 'SM_Water_Disc', MIDDLE_X, 2300, POOL, (0, 0, 0.05), 10, scale=(2.7, 1.3, 1), sounds=None, cycle_pause=1.0, cycle_ramp=0.05,
        loop_sound='None', start_sound='None', stop_sound='None')
# The end of the pipe that filled the tank. It leans, the line that hangs out of it does not
p.rows('Tank/Pipe', lean([('SM_BigPipe_Straight', -150, 0, HUB - 60, 0.0, -90.0, (0.7, 1, 1), False)]))
for s in (HUB - 260, HUB - 560):
    for k in range(12):
        x, y = off((0, 0), 30 * k, 218)
        p.rows('Tank/Pipe', lean([rp.box(x, y, s + 0.7 * (k % 2), 30, 122 + k % 2, 34, 30 * k, collide=False)]))

# --- 2. In, below the ramp -----------------------------------------------------------------------------------------------------------------

for y0, y1 in ((-200, -130), (130, 200)):
    p.block('Entry', 0, GATE - 1, y0, y1, -90, 430)
p.block('Entry', 0, GATE, -200, 200, -90, 0)
p.block('Entry', 0, GATE - 1, -200, 200, 290, 432)
for s in (-1, 1):
    p.block('Entry/Plate', 300, GATE - 0.5, *sorted((s * 199, s * 350)), -150, 440)
p.block('Entry/Plate', 299, GATE + 6, -362, 362, 438, 474)
for s in (-1, 1):
    p.block('Entry/Frame', GATE - 30, GATE + 12, *sorted((s * 131, s * 163)), -70, 318, False)
    for x in (120, 270):
        p.block('Entry/Frame', x - 12, x + 12, *sorted((s * 116, s * 132)), -1, 292, False)
p.block('Entry/Frame', GATE - 30, GATE + 12.6, -164, 164, 288, 319, False)
for x in (120, 270):
    p.block('Entry/Frame', x - 12.5, x + 12.5, -131, 131, 274, 292, False)

# --- 3. The climb. Three level ledges, let into the wall that leans away --------------------------------------------------------------------

DEEP = 28                                   # so far a ledge goes into the wall
NEAR = 64.4, 76.4, 88.4                     # where they begin. Each one is 15 degrees long and reaches below the next one, with the foot of a ladder on it


def wall_at(angle, z, reach=R):
    """The wall in this direction at a height of the place."""
    s = (z - F[2] + ST * reach * math.sin(math.radians(angle))) / CT
    return T(angle, reach, s)


def height_on_ramp(x, y, phi):
    """The height of the ramp below or above a point of the place, near `phi`."""
    z = on_ramp(phi)[2]
    for _ in range(8):
        a, _, s = in_tank(x, y, z)
        phi += (a - START - phi + 180) % 360 - 180
        z += (S(phi) - s) * CT
    return z


up_to = on_ramp(CLIMB_AT + 0.3)[2] - 2
x, y, _ = on_ramp(NEAR[0])
LEDGES = []
low = height_on_ramp(x, y, NEAR[0])
for i, near in enumerate(NEAR):
    z = low + (up_to - low) * (i + 1) / 3
    middle = START + near + 7.5
    at, face = wall_at(middle, z), outwards(middle)
    c, s = rp.direction(face)
    K = at[0] - c * (R - DEEP), at[1] - s * (R - DEEP)
    LEDGES.append((K, face, z))
    p.rows('Climb/Ledges', rp.ring_ledge(25, z, face - 7.5, face + 7.5, x=K[0], y=K[1], rail=i < 2))
    if i < 2:
        p.rows(CLIP, rp.ring_ledge_clip(25, z, face - 7.5, face + 7.5, x=K[0], y=K[1]))
RUNG = 2272                                 # reach of the ladders on their ledges, near the free edge: the wall leans, so 3 m below that is the middle of the way
LADDERS = []
for i, (K, face, z) in enumerate(LEDGES):
    c, s = rp.direction(face - 7.5)
    x, y = K[0] + c * RUNG + s * 13, K[1] + s * RUNG - c * 13
    turn = face - 97.5
    if i == 0:
        foot = height_on_ramp(x, y, NEAR[0])
        inner = 2200 - in_tank(x, y, foot)[1]
    else:
        foot = LEDGES[i - 1][2]
        inner = 2200 - math.dist(LEDGES[i - 1][0], (x, y))
    LADDERS.append((x, y, foot, z, turn))
    p.ladder(f'Spiral_Ladder_{i + 1}', x, y, foot, turn, z - foot)
    # A wall below the end of the ledge carries it. Nobody can pass beside the ladder and fall off the broken end behind it
    cuts = [inner + 2, 2197 - RUNG, -20, 45, 110, 2455 - RUNG]
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        ends = [height_on_ramp(*off((x, y), turn, -26, v), NEAR[0]) for v in (a, b)] if i == 0 else [foot, foot]
        top = max(ends) + 118 if k == 0 else z - 39 - 0.4 * k
        p.turned('Climb/Walls', *off((x, y), turn, -26 - 0.6 * (k % 2), (a + b) / 2), top, 24, b - a + 0.8, top - min(ends) + 14, turn)
        if k == 0:
            p.turned('Climb/Walls', *off((x, y), turn, -26, (a + b) / 2 - 1), top + 9, 34, b - a + 6, 11, turn, collide=False)
    low_side = height_on_ramp(*off((x, y), turn, -14, 100), NEAR[0]) if i == 0 else foot
    p.turned('Climb/Walls', *off((x, y), turn, -25, -61), z - 41, 32, 30, z - 41 - foot + 12, turn, collide=False)          # a pillar at its free end, and bands beside the ladder
    for up, high in ((26, 40), ((z - low_side) * 0.55, 16), (z - low_side - 62, 24)):
        p.turned('Climb/Walls', *off((x, y), turn, -24, 122), low_side + up, 29, 150, high, turn, collide=False)
    a, b = (off((x, y), turn, -21, v) for v in (48, 186))
    p.rail('Climb/Rail', *a, *b, z)


def on_ledge(i, turn, reach=MID):
    K, face, z = LEDGES[i]
    return (*off(K, face + turn, reach), z)


# --- 4. The gap that somebody closed with planks ---------------------------------------------------------------------------------------------------

planks = next((a, b) for kind, a, b in GAPS if kind == 'planks')
for i, (side, first, last, turn) in enumerate(((-61, 2.6, 2.1, 0.4), (0, 1.9, 3.0, -0.5), (60, 3.1, 1.8, 0.3))):
    a, b = (off((0, 0), START + q, MID + side) for q in (planks[0] - first, planks[1] + last))
    sa, sb = S(planks[0] - first) + 7 + 0.4 * i, S(planks[1] + last) + 7 + 0.4 * i
    long = math.dist(a, b)
    p.rows('Way/Planks', lean([rp.box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (sa + sb) / 2, math.hypot(long, sb - sa), 54, 7, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + turn,
                                      math.degrees(math.atan2(sb - sa, long)))]))
x, y = off((0, 0), START + planks[1] + 9.5, R - 92)
p.rows('Things', lean(rp.thing('SM_Hose_Coil', x, y, S(planks[1] + 9.5), 40)))
SEAT = 862.0                                # higher up, where the ramp is steepest, something level to sit on. He left his tools there
x, y, z = on_ramp(SEAT, R - 62)
face = outwards(START + SEAT)
p.turned('Way/Seat', x, y, z + 46, 56, 210, 12, face)
for side in (-76, 76):
    p.turned('Way/Seat', *off((x, y), face, 4, side), z + 34.5, 44, 22, 110, face)
p.rows('Things', rp.thing('SM_Toolbox', *off((x, y), face, 4, 62), z + 46, face + 164))

# Whoever sat here has washed. The line goes right across the tank, so one sees it from every turn below, always closer, and in the end one stands beside it
ENDS = [on_ramp(phi, R - 288) for phi in (SEAT + 9, 1003)]
for k, (x, y, z) in enumerate(ENDS):
    p.block('Way/Line', x - 3, x + 3, y - 3, y + 3, z - 30, z + 232, collide=False)
(ax, ay, az), (bx, by, bz) = ((x, y, z + 226) for x, y, z in ENDS)


def on_line(t):
    return ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t - 4 * 170 * t * (1 - t)       # it sags by 1.7 m


ALONG, PARTS = math.degrees(math.atan2(by - ay, bx - ax)), 10
for i in range(PARTS):
    a, b = on_line(i / PARTS), on_line((i + 1) / PARTS)
    p.single(f'Spiral_Line_{i}', 'SM_Cable', *a, ALONG, math.degrees(math.atan2(b[2] - a[2], math.dist(a[:2], b[:2]))), scale=(math.dist(a, b) / 1000, 0.3, 0.3), folder='Way')
for i, (t, material, high) in enumerate(((0.10, 'M_Cell_Linen', 0.9), (0.15, None, 0.7), (0.235, 'M_Mist_Cloth_Red', 1.0), (0.42, 'M_Mist_Cloth_Pale', 1.15), (0.475, 'M_Cell_Linen', 0.75), (0.66, None, 1.0),
                                         (0.72, 'M_Mist_Cloth_Red', 0.62), (0.86, 'M_Mist_Cloth_Pale', 0.9))):
    p.single(f'Spiral_Washing_{i}', 'SM_Cell_Cloth', *on_line(t), ALONG + 90, scale=(1.4, 2.1, 1.9 * high), material=material, folder='Way')
for i, t in enumerate((0.19, 0.57)):        # two lamps hang between them, or nobody would see it from down there
    x, y, z = on_line(t)
    p.single(f'Spiral_Lantern_Glass_{i}', 'SM_Cell_Lamp_Glass', x, y, z - 26, 0, -90, scale=(0.8, 0.8, 0.8), material='M_Light_Warm', folder='Way')
    p.single(f'Spiral_Lantern_{i}', 'SM_Lamp_Cage', x, y, z - 26, 0, -90, scale=(0.8, 0.8, 0.8), folder='Way')
    p.lamp(f'Spiral_Lantern_Light_{i}', x, y, z - 58, 38, 1900, strip=0)

# --- 5. The window into the lake that is no more ------------------------------------------------------------------------------------------------------------

WIDE = R * math.sin(math.radians(WINDOW[1] - 180)) - 1.5
OUTER, INNER = -MIDDLE_X - 99, -2436        # from the wall of the lake to a hand in front of this wall, in the coordinates of the tank
plank('Window', OUTER, INNER, -WIDE - 125, -WIDE, LOW_W - 195, UP_W + 195)
plank('Window', OUTER, INNER, WIDE, WIDE + 125, LOW_W - 195, UP_W + 195)
plank('Window', OUTER, INNER + 8, -WIDE - 1, WIDE + 1, LOW_W - 195, LOW_W + 1.5)
plank('Window', OUTER, INNER + 8, -WIDE - 1, WIDE + 1, UP_W - 1.5, UP_W + 195)
for y in (-290, -145, 0, 290):              # one of the bars is gone
    p.rows('Window/Bars', lean([('SM_Pipe', OUTER + 150, y, LOW_W - 5, 0.0, 0.0, (0.07, 0.07, (UP_W - LOW_W + 10) / 1000), True)]))

# --- 6. The platforms ----------------------------------------------------------------------------------------------------------------------------------------------

HALF, DOCK, AIR = kit.PLATFORM / 2, 85, 7


def ride(number, a, b):
    """A platform on a straight beam past a gap, with a level dock at each end. Returns the docks, the two places of the platform and its direction."""
    A, B = on_ramp(a - 0.5), on_ramp(b + 0.5)
    yaw = math.degrees(math.atan2(B[1] - A[1], B[0] - A[0]))
    for q, away in ((A, -1), (B, 1)):
        p.turned('Rides/Docks', q[0], q[1], q[2], 2 * DOCK, 320, 34, yaw)
        for side in (-105, 0, 105):
            x, y = off(q, yaw, away * 60, side)
            p.turned('Rides/Docks', x, y, q[2] - 33, 2 * DOCK + 110, 30, 34, yaw, collide=False)
        x, y = off(q, yaw, -away * (DOCK - 7))
        p.turned('Rides/Docks', x, y, q[2] + 1.2, 13, 318, 5, yaw, collide=False)                  # a worn edge of iron
    start = (*off(A, yaw, DOCK + AIR + HALF), A[2] + 0.5)
    end = (*off(B, yaw, -DOCK - AIR - HALF), B[2] + 0.5)
    way = math.dist(start[:2], end[:2])
    rise = (end[2] - start[2]) / way
    car = p.mover(f'Spiral_Platform_{number}', 'SM_Spiral_Platform', *start, tuple(end[k] - start[k] for k in range(3)), SPEED, yaw, 'weight',
                  cycle_pause=PAUSE, cycle_ramp=RAMP, loop_volume=0.5, sound_radius=3000.0)
    pitch = math.degrees(math.atan(rise))
    steep = 1 / math.cos(math.atan(rise))
    under = kit.TROLLEY - 14 + 17 * steep   # the wheels run along the lower side of the beam

    def line(u, up=0.0, side=0.0):
        """A point of the beam, `u` cm from the middle of the first stop"""
        return (*off(start, yaw, u, side), start[2] + rise * u + under + up)

    u0, u1 = -330, way + 330
    n = 3
    for i in range(n):
        u = u0 + (u1 - u0) * i / n
        p.add('Rides/Beam', 'SM_Beam', *line(u, 40 * steep), yaw=yaw, pitch=pitch, scale=((u1 - u0) / n * steep / 1000, 0.5, 1))
    x, y, z = line((u0 + u1) / 2, 5)
    p.turned('Rides/Beam', x, y, z, (u1 - u0) * steep - 6, 48, 5, yaw, pitch, collide=False)      # its lower flange, the car holds on to it
    for u in (u0 + 40, way * 0.27, way * 0.73, u1 - 40):
        x, y, z = line(u, 40 * steep)
        face = outwards(in_tank(x, y, z)[0])
        reach = next((d for d in range(0, 900, 5) if in_tank(*off((x, y), face, d), z)[1] > R - 5), 0)
        p.turned('Rides/Arms', *off((x, y), face, reach / 2 + 8), z + 29, reach + 60, 26, 30, face, collide=False)
        foot, head = (*off((x, y), face, reach + 10), z + 160), (*off((x, y), face, max(reach * 0.35, 20)), z + 24)       # a tie from above, so it never comes down on a head
        flat = math.dist(foot[:2], head[:2])
        p.turned('Rides/Arms', (foot[0] + head[0]) / 2, (foot[1] + head[1]) / 2, (foot[2] + head[2]) / 2 + 7, math.dist(foot, head), 10, 14, face, math.degrees(math.atan2(foot[2] - head[2], flat)), collide=False)
        p.turned('Rides/Arms', *off((x, y), face, reach - 4), z + 176, 26, 70, 178, face, collide=False)
    for i, side in enumerate((-29, 29)):
        x, y = off(start, yaw, 0, side)
        p.attach(p.single(f'Spiral_Car_{number}_{i}', 'SM_Block', x, y, start[2] + under - 6, yaw, scale=(0.7, 0.05, 0.42), folder='Rides'), car)
        x, y = off(start, yaw, 0, side * 0.86)
        p.attach(p.single(f'Spiral_Car_{number}_{i + 2}', 'SM_Block', x, y, start[2] + under + 11, yaw, pitch, scale=(0.6, 0.13, 0.05), folder='Rides'), car)
    p.attach(p.single(f'Spiral_Car_{number}_4', 'SM_Block', *start[:2], start[2] + kit.TROLLEY - 40, yaw, scale=(0.5, 0.63, 0.06), folder='Rides'), car)
    return A, B, start, end, yaw


RIDES = [ride(1, *ride_1), ride(2, *ride_2)]

# --- 7. Out, and what once went on -----------------------------------------------------------------------------------------------------------------------------------

XE, Z = EXIT_X, EXIT_Z
p.block('Exit', 5150, XE, -230, 230, Z - 60, Z - 0.6)
p.block('Exit', 5290, XE - 75, -230, 230, Z + 291, Z + 390)
for s in (-1, 1):
    p.block('Exit', 5289, XE, *sorted((s * 140, s * 230)), Z - 61, Z + 560)
    p.block('Exit/Plate', 5165, 5292, *sorted((s * 131, s * 350)), Z - 70, Z + 440)
    p.block('Exit/Frame', 5153, 5190, *sorted((s * 130, s * 162)), Z - 1, Z + 306, False)
p.block('Exit/Plate', 5165.5, 5291, -132, 132, Z + 270, Z + 441)
p.block('Exit/Plate', 5158, 5293, -362, 362, Z + 438, Z + 474)
p.block('Exit/Frame', 5152.4, 5190.6, -163, 163, Z + 268, Z + 307, False)
for x0, x1 in ((XE - 75, XE - 55), (XE - 13, XE)):      # the leaf slides up between these two
    for s in (-1, 1):
        p.block('Exit/Slot', x0, x1, *sorted((s * 120, s * 142)), Z, Z + 262)
    p.block('Exit/Slot', x0, x1, -142, 142, Z + 260, Z + 560)
p.block('Exit/Slot', XE - 75, XE, -230, 230, Z + 558, Z + 600)
p.door('Spiral_Door', XE - 34, 0, Z, 0, areas=['spiral', 'fans'], stays=True)

# --- 7b. The loop: up here one is back at the height of the lake one began at ----------------------------------------------------------------------------


class Lane:
    """A straight piece of a passage: `u` along it, `v` to the side with growing directions, z of the place"""

    def __init__(self, x, y, yaw):
        self.x, self.y, self.yaw = x, y, yaw

    def at(self, u, v=0.0):
        return off((self.x, self.y), self.yaw, u, v)

    def box(self, group, u0, u1, v0, v1, z0, z1, collide=True):
        v0, v1 = sorted((v0, v1))
        p.turned(group, *self.at((u0 + u1) / 2, (v0 + v1) / 2), z1, u1 - u0, v1 - v0, z1 - z0, self.yaw, collide=collide)


WIDE_L, HIGH_L = 120, 290                   # half its width, and the height inside
LAKE_WALL = 6100                            # the outer side of the wall of the lake, from its middle
TURN = 200                                  # from there to the bend
KNEE = off(LAKE, LAKE_DOOR, LAKE_WALL + TURN)
gate_at = wall_at(LAKE_DIRECTION, LAKE_Z)
far = math.dist(gate_at[:2], KNEE)
gate_lane = Lane(*gate_at[:2], math.degrees(math.atan2(KNEE[1] - gate_at[1], KNEE[0] - gate_at[0])))        # u from the wall of the tank to the bend
door_lane = Lane(*off(LAKE, LAKE_DOOR, LAKE_WALL), LAKE_DOOR)                                                # u from the wall of the lake to the bend
bend = (door_lane.yaw + 180 - gate_lane.yaw + 180) % 360 - 180
cut = WIDE_L * math.tan(math.radians(abs(bend) / 2))        # so much shorter is the inner side of the bend, and so much longer the outer one
STAIR, STAIR_LONG, STAIR_SCALE = 330, 560, 0.7              # SM_Stair has 5 m over 8 m. Only as a whole it can be scaled, or its ramp doesn't fit its steps any more
Z0, Z1 = LAKE_Z, LAKE_FLOOR

box = gate_lane.box
# The gate, like that of the exit
box('Lake', -150, STAIR + 10, -205, 205, Z0 - 60, Z0 - 0.6)
box('Lake', -9, STAIR + 30, -205, 205, Z0 + HIGH_L + 1, Z0 + HIGH_L + 62)
for s in (-1, 1):
    box('Lake/Plate', -135, -8, s * 131, s * 350, Z0 - 90, Z0 + 400)
    box('Lake/Frame', -147, -110, s * 130, s * 162, Z0 - 1, Z0 + 306, False)
box('Lake/Plate', -134.5, -9, -132, 132, Z0 + 270, Z0 + 401)
box('Lake/Plate', -142, -7, -362, 362, Z0 + 398, Z0 + 434)
box('Lake/Frame', -147.6, -109.4, -163, 163, Z0 + 268, Z0 + 307, False)
# Up to the bend
box('Lake', STAIR + STAIR_LONG - 1, far + cut + 4, -130, 205, Z0 - 61, Z1 - 0.6)
box('Lake', STAIR + STAIR_LONG - 20, far + cut + 4, -130, 205, Z1 + HIGH_L, Z1 + HIGH_L + 60)
box('Lake', -9, far - cut, -200, -WIDE_L, Z0 - 61, Z1 + HIGH_L + 61)
box('Lake', -9, far + cut + 95, WIDE_L, 200, Z0 - 61, Z1 + HIGH_L + 61)
rise = math.degrees(math.atan2(Z1 - Z0, STAIR_LONG))
p.turned('Lake', *gate_lane.at(STAIR + STAIR_LONG / 2), (Z0 + Z1) / 2 + HIGH_L + 50 / math.cos(math.radians(rise)), math.hypot(STAIR_LONG, Z1 - Z0), 410, 50, gate_lane.yaw, rise)
p.add('Lake/Stair', 'SM_Stair', *gate_lane.at(STAIR), Z0, yaw=gate_lane.yaw, scale=(STAIR_SCALE,) * 3, collide=True)
# From the bend to the door. The wall it is in belongs to the lake
LONG = 1 if bend > 0 else -1                # where the longer wall is, across from whoever comes up the stair
door_lane.box('Lake', -1, TURN + cut + 1, -205, 205, Z1 - 61, Z1 - 1.2)
door_lane.box('Lake', -1, TURN + cut + 1, -205, 205, Z1 + HIGH_L + 0.6, Z1 + HIGH_L + 62)
door_lane.box('Lake', -1, TURN - cut, -LONG * WIDE_L, -LONG * 200, Z1 - 61, Z1 + HIGH_L + 62)
door_lane.box('Lake', -1, TURN + cut + 100, LONG * WIDE_L, LONG * 200, Z1 - 61, Z1 + HIGH_L + 62)
for lane, u, z in ((gate_lane, 215, Z0), (gate_lane, STAIR + STAIR_LONG + 90, Z1), (door_lane, 14, Z1)):           # ribs of iron, as in the entrance
    for s in (-1, 1):
        lane.box('Lake/Frame', u - 12, u + 12, s * 116, s * 121, z - 1, z + 292, False)
    lane.box('Lake/Frame', u - 12.5, u + 12.5, -117, 117, z + 276, z + 292, False)
p.button('Button_Lake', *door_lane.at(95, LONG * WIDE_L), Z1 + 125, LAKE_DOOR - LONG * 90,
         [(L('Row_Spiral_Lake'), ACT.POWER_ON, 0.2), (L('Row_Cistern_Lake'), ACT.POWER_ON, 1.4), (L('Glow_Cistern_Lake'), ACT.POWER_ON, 1.4)], once=True)
p.light_row('Row_Spiral_Lake', [(*door_lane.at(95, LONG * 60), Z1 + 232, LAKE_DOOR - LONG * 90), (*door_lane.at(62, -LONG * 60), Z1 + 232, LAKE_DOOR + LONG * 90)], length=110, interval=0.5, max_lights=0)
p.add('Things', 'SM_Paper_Boat', *door_lane.at(34, LONG * 96), Z1 - 1.2, yaw=LAKE_DOOR + 68)          # the fleet lies on the other side of this door

# --- 8. The sphere -------------------------------------------------------------------------------------------------------------------------------------------------------

SPHERE = 141.0
sphere_at, face = START + SPHERE, outwards(START + SPHERE)
x, y, z = on_ramp(SPHERE, R - 52)
base = on_ramp(SPHERE)[2]
p.turned('Sphere', *off((x, y), face, 45), base + 262, 90, 214, 330, face)                       # a level pillar in front of the wall, with a step at its foot
p.turned('Sphere', *off((x, y), face, 12), base + 268, 170, 236, 22, face, collide=False)
p.turned('Sphere', *off((x, y), face, 8), base - 0.4, 120, 232, 74, face)
view = on_ramp(SPHERE + 30)
p.sphere('Sphere_Spiral', x, y, base, face + 180, view=math.degrees(math.atan2(view[1] - y, view[0] - x)), stand=115)

# --- Light -----------------------------------------------------------------------------------------------------------------------------------------------------------------


# 25 real lights are the most a place may have. Four went to the way up to the lake: those of the entrance, of the ramp at 172 and of the first ledge, their lamps still glow.
# And the island between the last two gaps has one lamp above it instead of one on each side
def ramp_lamp(label, phi, intensity=16, radius=1200, light=True, up=288, **more):
    """On the wall above the ramp"""
    x, y, z = on_ramp(phi, R - 40, up)
    p.wall_lamp(label, x, y, z, outwards(START + phi) + 180, intensity, radius, 110, light=light, **more)


p.ceiling_lamp('', 200, 0, 200, 0, length=110, light=False)
p.wall_lamp('Gate', GATE, 0, 390, 0, 17, 1400, 130, glow=140)
# In no even row: some are missing, some dead, some askew, and one hangs on its cable
ON, GLOWS, DEAD = 'on', 'glows', 'dead'
for i, (phi, state, *slope) in enumerate(((8, ON), (22, DEAD), (56, ON), (101, GLOWS), (111, DEAD, 24), (128, ON), (174, GLOWS, -9), (218, ON), (258, ON), (289, DEAD), (321, ON), (362, ON), (370, GLOWS),
                                          (405, ON), (457, DEAD, -31), (474, ON), (532, ON), (581, ON), (588, DEAD), (643, ON), (703, ON), (737, DEAD), (780, ON), (789, GLOWS, 13), (841, DEAD), (866, ON),
                                          (918, GLOWS), (979, DEAD, 38), (1002, GLOWS))):
    ramp_lamp(f'Ramp_{i}' if state == ON else '', phi, light=state == ON, dead=state == DEAD, slope=slope[0] if slope else 0.0)
x, y, z = on_ramp(737, R - 74, 212)
p.add('Light', 'SM_LightStrip_Warm', x, y, z, yaw=outwards(START + 737) + 180, roll=78, scale=(0.8, 0.26, 0.6))
p.add('Light/Holders', 'SM_Cable', x, y, z + 50, pitch=90, scale=(0.04, 0.8, 0.8))
ramp_lamp('Island', next((a + b) / 2 for (_, _, a), (_, b, _) in zip(GAPS, GAPS[1:]) if b - a < 8), 21, 1500)        # the last piece between two gaps
for i, (phi, state) in enumerate(((1064, DEAD), (1092, DEAD), (1120, DEAD), (1180, ON), (1231, GLOWS))):
    ramp_lamp(f'Up_{i}' if state == ON else '', phi, 14, 1500, light=state == ON, dead=state == DEAD, color=COLD)       # cold, so that nobody takes the way back to the lake for the way on
p.wall_lamp('Lake_Gate', *gate_lane.at(-150), LAKE_Z + 352, gate_lane.yaw + 180, 17, 1400, 130, glow=140)
p.ceiling_lamp('', *gate_lane.at(140), LAKE_Z + 200, gate_lane.yaw, length=110, light=False)
p.ceiling_lamp('Lake', *gate_lane.at(far - 270), LAKE_FLOOR + 200, gate_lane.yaw, 12, 1300, 120)             # one sees the stair in its light from the ramp
for i, turn in ((0, -1.0), (2, 1.0)):
    K, face, z = LEDGES[i]
    p.wall_lamp(f'Climb_{i}' if i else '', *off(K, face + turn, R - 50), z + 225, face + turn + 180, 11, 1000, 100, light=i > 0)
K, face, z = LEDGES[1]
p.wall_lamp('', *off(K, face + 1, R - 50), z + 225, face + 181, light=False, length=100)
p.ceiling_lamp('Exit', 5400, 0, Z + 200, 0, 15, 1200, 120)
p.wall_lamp('Exit_Above', 5150, 0, Z + 372, 180, 17, 1400, 130, glow=140)                # like the one over the way in: here it goes on
hub = tank(230, 0, HUB - 40)
p.spot('Spiral_Light_Dome', *hub, (2800, 760, 0), 9500, 8500, 27, 10, True, CHALK)          # the one that lets the ramp throw shadows
p.lamp('Spiral_Light_Window', *tank(OUTER + 60, -60, UP_W - 70), 26, 1500, False, 0, COLD, strip=0)       # what comes in from the lake, and what the lake sees: no turquoise over there
p.haze('Spiral_Pool', 2800, 1500, POOL + 60, 1500, 420, 160, (0.0150, 0.0138, 0.0112), noise=0.3)
p.haze('Spiral_Middle', 2800, 300, 1500, 900, 900, 2400, (0.0058, 0.0053, 0.0042), noise=0.3)
p.haze('Spiral_Dome', *tank(0, 0, HUB - 500), 700, 700, 420, (0.0235, 0.0212, 0.0165))
p.haze('Spiral_Loft', *tank(0, 0, HIGH + 430), 2600, 2600, 560, (0.0195, 0.0176, 0.0138), pitch=-TILT, yaw=90)
p.haze('Spiral_Window', *tank(-2170, 0, (LOW_W + UP_W) / 2 + 40), 230, 400, 190, (0.0045, 0.018, 0.0195), noise=0.3)

# --- Sound --------------------------------------------------------------------------------------------------------------------------------------------------------------------

# The last of the lake seeps out below its window, a thread of water that falls one turn deeper. On the way up one first finds where it lands
x, y, top = tank(-(R - 18), -130, LOW_W - 198)
foot = top
while True:
    angle, _, s = in_tank(x, y, foot)
    if s <= S((angle - START) % 360) or foot < 0:
        break
    foot -= 1.0
to_map = lambda z: p.to_map(0, 0, z)[2]
p.single('Spiral_Leak', 'SM_Cistern_Stream', x, y, foot, 0, scale=(1, 1.0, 1), data=(to_map(top), to_map(foot - 40), 60, 0.4), folder='Window')
p.lamp('Spiral_Leak_Light', x + 190, y, foot + 330, 26, 1100, color=COLD, strip=0)
p.sound('Spiral_Leak_Sound', 'Water_Drain_Loop', x, y, foot + 60, 0.3, 1500, 1.4)
p.sound('Spiral_Tank', 'Cavern_Loop', 2800, 0, 1500, 0.6, 5500, 0.7)
p.sound('Spiral_Pool', 'Water_Drain_Loop', 2950, 1745, POOL + 60, 0.22, 2200, 1.25)
p.sound('Spiral_Line', 'Chains_Loop', *tank(0, 0, HUB - 300), 0.3, 3200, 0.7)
p.sound('Spiral_Window', 'Cistern_Loop', *tank(OUTER + 100, 0, (LOW_W + UP_W) / 2), 0.8, 2800, 0.75)
p.link(p.sound('Spiral_Fans', 'Wind_Strong_Loop', XE + 400, 0, Z + 150, 0.7, 3000, 0.7, closed_volume=0.25), door=L('Spiral_Door'))

# --- Zones ---------------------------------------------------------------------------------------------------------------------------------------------------------------------

p.here(-30, 5620, -3000, 3300, -700, 5900, 'spiral', without=('basin',))
p.here(5621, 6000, -320, 320, Z - 100, Z + 620, 'spiral end', without=('basin',))
p.here(-95, -31, -1950, -1450, LAKE_Z - 100, LAKE_FLOOR + 400, 'spiral lake', without=('basin',))             # from here on it is the box of the lake
p.here(-30, 340, -230, 230, -100, 450, 'spiral door')              # through the open door one still sees the ledge over the water without end (place_basin.py)
p.mood('Tank', -20, XE, -2950, 3250, -600, 5800, fog_z=-300, fog_color=(0.0205, 0.0190, 0.0155), fog_glow=(0.060, 0.054, 0.042), ambient_color=(208, 196, 170), sun_color=(242, 226, 190))

BREAKS = [a for kind, a, b in GAPS]
borders = []
border = (54 - START) % 90 - 90             # so all gaps lie well inside of their quarters. Who falls straight down drifts by up to 5 degrees in the leaning tank
while border < PHI_END + 20:
    borders.append(border)
    border += 90
LAST_UP = S(PHI_END) + 200


def below(border):
    """Where the zone of this quarter begins. The new gap is on the low side: who jumps far inwards there is a meter lower in the leaning tank, and would come back a whole turn below"""
    return S(max(border, 0)) - (930 if border > PHI_EXIT else 830)


for i, border in enumerate(borders):
    # A quarter of one turn of the ramp. It holds the body of whoever fell from there by 3 to 9 m, and leads back to the ramp just before that quarter
    low = below(border) if i else -600
    above = i + 4
    high = below(borders[above]) if above < len(borders) else LAST_UP
    back = max(border - 3, 2.0) if border < PHI_EXIT else PHI_EXIT + 12         # from the way up to the lake always to the exit
    for a in BREAKS:                        # not on a broken end
        if back > a - 4.5 and back < a + 1:
            back = a - 4.5
    row = lean([('', *off((0, 0), START + border, 1300)[:2], 0, START + border, 0.0, (1, 1, 1), False)])[0]
    x, y = off((0, 0), START + border + 45, 1300 * math.sqrt(2))
    x, y, z = tank(x, y, (low + high) / 2)
    a = p.spawn(unreal.StratumFallZone, f'Fall_Spiral_{i}', f'{p.tag}/Zones', x, y, z, rotation=unreal.Rotator(roll=row[8], pitch=row[5], yaw=row[4]))
    q, ahead = on_ramp(back), on_ramp(back + 4)
    p.put(a, extent=unreal.Vector(1300, 1300, (high - low) / 2), return_location=unreal.Vector(*p.to_map(*q)),
          return_yaw=math.degrees(math.atan2(ahead[1] - q[1], ahead[0] - q[0])) + p.yaw)

# --- Route -----------------------------------------------------------------------------------------------------------------------------------------------------------------------


def ahead(phi, turn=0.0):
    """The direction of the ramp there."""
    a, b = on_ramp(phi - 1), on_ramp(phi + 1)
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + turn


def along(a, b, step=7.5, reach=MID):
    n = max(1, math.ceil(abs(b - a) / step - 1e-6))
    for i in range(n + 1):
        p.go('walk', *on_ramp(a + (b - a) * i / n, reach))


def jump(i, back=False):
    a, b = jumps[i]
    if back:
        p.go('jump', *on_ramp(b + 0.95)[:2], *on_ramp(a - 2.2))
    else:
        p.go('jump', *on_ramp(a - 0.95)[:2], *on_ramp(b + 2.2))


jumps = [(a, b) for kind, a, b in GAPS if kind == 'gap']
floor = lambda x, y: F[2] - ST * (y - F[1]) / CT
p.go('walk', 330, 0, 0)
p.go('walk', GATE - 30, 0, 0)
p.go('shot', '01_Tank', 8, 14)
for x, y in ((700, 0), (1500, 150), (2350, 420)):
    p.go('walk', x, y, floor(x, y))
p.go('shot', '02_PlumbLine', 38, 26)
for x, y in ((3100, 480), (3900, 640), (4560, 830)):
    p.go('walk', x, y, floor(x, y))
along(0.6, 45)
p.go('shot', '03_TheClimb', ahead(45), 14)
along(45, 60)
for i, (x, y, foot, z, turn) in enumerate(LADDERS):
    for front in (120, 55):                 # on the axis of the ladder
        q = off((x, y), turn, front)
        p.go('walk', *q, height_on_ramp(*q, NEAR[0]) if i == 0 else foot)
    p.go('climb', x, y, foot, z, turn)
    p.go('walk', *on_ledge(i, -5.0, RUNG))
    if i == 1:
        p.go('shot', '04_LeaningAway', turn + 208, 20)
p.go('walk', *on_ledge(2, 5.0))
along(CLIMB_AT + 1.6, SPHERE)
p.go('expect', 'Sphere_Spiral')
p.go('shot', '05_AboveTheEntrance', -20, -22)
along(SPHERE, jumps[0][0] - 3)
jump(0)
along(jumps[0][1] + 2.2, planks[0] - 6)
p.go('shot', '06_Planks', ahead(planks[0]), -10)
along(planks[0] - 6, planks[0] - 3.6, 3)
for t in (0.0, 0.5, 1.0):
    a = planks[0] + (planks[1] - planks[0]) * t
    qa, qb = on_ramp(planks[0], up=7), on_ramp(planks[1], up=7)
    p.go('walk', *(qa[k] + (qb[k] - qa[k]) * t for k in range(3)))
p.go('walk', *on_ramp(planks[1] + 4))
p.go('shot', '07_Somebody', ahead(planks[1] + 7, -13), -30)
along(planks[1] + 4, ride_1[0] - 4)


def cross(number, name, yaw, pitch):
    A, B, start, end, _ = RIDES[number - 1]
    label = f'Spiral_Platform_{number}'
    p.go('walk', *A)
    p.go('arrive', label, 0)
    p.go('walk', *start)
    p.go('ride', label, 0.5, name, yaw, pitch)
    p.go('arrive', label, 1)
    p.go('walk', *B)


cross(1, '08_Window', 180, -6)
along(ride_1[1] + 4, jumps[1][0] - 6)
p.go('shot', '09_LeaningOver', ahead(jumps[1][0], 8), 16)
along(jumps[1][0] - 6, jumps[1][0] - 3, 4)
jump(1)
along(jumps[1][1] + 2.2, ride_2[0] - 4)
cross(2, '10_AcrossTheTank', 180, -12)
along(ride_2[1] + 4, jumps[2][0] - 3)
p.go('shot', '11_Down', -70, -34)
jump(2)
along(jumps[2][1] + 2.2, SEAT - 4)
p.go('shot', '12_Seat', ahead(SEAT, 24), -4)
along(SEAT - 4, jumps[3][0] - 3)
p.go('shot', '13_Island', ahead(jumps[3][0]), 2)
jump(3)
along(jumps[3][1] + 2.2, jumps[4][0] - 3, 4)
jump(4)
along(jumps[4][1] + 2.2, PHI_EXIT)
p.go('shot', '14_LookingBack', 176, -28)
p.go('walk', 5230, 0, Z)
p.go('walk', 5440, 0, Z)
p.go('wait', 'Spiral_Door', 1)
p.go('walk', XE - 40, 0, Z)

# --- The test of the loop. It is beside the way, so it has a file of its own ----------------------------------------------------------------------------


def write_loop(name, sphere, lines):
    """Puts these lines into Tools/strata_loops.txt as the block `# loop <name>`. All others stay as they are."""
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


def points(rows):
    for q in rows:
        p.go('walk', *q)


def lake(angle, reach):
    """On the first ledge of the lake, `angle` as in place_cistern.py"""
    return *off(LAKE, angle + 90, reach), LAKE_FLOOR


main_route, p.route = p.route, []
NARROW = MID - 45                           # past the plates of a gate
up_in = [(*gate_lane.at(-205), LAKE_Z - 13), (*gate_lane.at(-60), LAKE_Z), (*gate_lane.at(STAIR - 30), LAKE_Z), (*gate_lane.at(STAIR + STAIR_LONG + 25), LAKE_FLOOR), (*gate_lane.at(far), LAKE_FLOOR)]
through = [(*door_lane.at(100, -LONG * 20), LAKE_FLOOR), (*door_lane.at(-20), LAKE_FLOOR), lake(LAKE_DOOR - 90, 5832)]
p.go('part', 5440, 0, Z)
p.go('wait', 'Spiral_Door', 1)
p.go('walk', XE + 250, 0, Z)
p.go('walk', XE + 820, 40, Z)
p.go('sleep', 8.0)                          # in the fans the lake is let go. Now back, as somebody who saw the ramp go on and turned around later
p.go('walk', XE + 250, 0, Z)
p.go('wait', 'Spiral_Door', 1)
points([(5440, 0, Z), (5225, 0, Z)])
along(PHI_EXIT + 0.5, PHI_EXIT + 12, reach=NARROW)
p.go('shot', 'L3_1_GoesOn', ahead(PHI_EXIT + 14), 6)
along(PHI_EXIT + 14, jumps[5][0] - 3)
p.go('fall', *on_ramp(jumps[5][0] - 3, 1700)[:2], more=f' Fall_Spiral_{next(i for i, b in enumerate(borders) if b > PHI_EXIT)}')
along(PHI_EXIT + 14, jumps[5][0] - 3)
jump(5)
along(jumps[5][1] + 2.2, PHI_LAKE - 14)
p.go('shot', 'L3_2_Gate', ahead(PHI_LAKE - 12, 14), 6)
along(PHI_LAKE - 11, PHI_LAKE - 1.5, reach=NARROW)
points(up_in[:1])
p.go('shot', 'L3_3_Stair', gate_lane.yaw, 8)
points(up_in[1:])
at = door_lane.at(95, LONG * WIDE_L)
p.go('shot', 'L3_4_Button', math.degrees(math.atan2(at[1] - KNEE[1], at[0] - KNEE[0])) - LONG * 12, -8)
points(through[:1])
p.go('use', 'Button_Lake')
p.go('wait', 'Door_Lake', 1)
p.go('shot', 'L3_5_Opens', LAKE_DOOR + 180, -4)
points(through[1:])
p.go('shot', 'L3_6_Ledge', LAKE_DOOR + 180, -24)
points([lake(a, 5832) for a in (251, 248, 245)] + [lake(243, 5830)])
p.go('shot', 'EmptyLake', 45 + 90, -30)
points([lake(a, 5832) for a in (240, 235)])
p.go('shot', 'L3_7_LookingBack', LAKE_DOOR + 73, 0)
points([lake(a, 5832) for a in (240, 245, 250)] + through[::-1])
points(up_in[::-1])
p.go('shot', 'L3_8_Down', gate_lane.yaw + 180, -40)
along(PHI_LAKE - 1.5, PHI_LAKE - 11, reach=NARROW)
along(PHI_LAKE - 14, jumps[5][1] + 3)
jump(5, back=True)
along(jumps[5][0] - 3, PHI_EXIT + 14)
along(PHI_EXIT + 12, PHI_EXIT + 0.5, reach=NARROW)
points([(5225, 0, Z), (5440, 0, Z)])
p.go('wait', 'Spiral_Door', 1)
p.go('walk', XE - 40, 0, Z)
p.go('done')
write_loop('L3', 'Sphere_Spiral', p.route)
p.route = main_route

p.reflection('Spiral_Entry', 220, 0, 160, 500)
p.reflection('Spiral_Pool', 2800, 1500, POOL + 230, 1700)
p.reflection('Spiral_Low', 2800, 0, 700, 4200)
p.reflection('Spiral_High', 2800, 300, 3200, 4200)
p.reflection('Spiral_Exit', 5400, 0, Z + 160, 500)
p.reflection('Spiral_Lake', *gate_lane.at(far - 60), LAKE_FLOOR + 160, 600)
p.bench('470_SpiralIn', GATE - 30, 0, 165, 8, 14)
q = on_ramp(planks[0] - 6, up=165)
p.bench('471_SpiralPlanks', *q, ahead(planks[0]), -10)
q = RIDES[0][0]
p.bench('472_SpiralWindow', q[0], q[1], q[2] + 165, 200, 4)
q = on_ramp(jumps[1][0] - 6, up=165)
p.bench('473_SpiralOver', *q, ahead(jumps[1][0], 8), 16)
q = on_ramp(PHI_EXIT, up=165)
p.bench('474_SpiralBack', *q, 176, -28)
q = on_ramp(PHI_LAKE - 14, up=165)
p.bench('475_SpiralLake', *q, ahead(PHI_LAKE - 12, 14), 6)
RESULT = p.finish()
