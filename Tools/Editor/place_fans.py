"""Stratum 3, the fans: a lying hexagonal shaft, 26 m wide, with three fans whose blades are bridges. Units are cm, own coordinates.
Needs build_kit_fans.py, and build_kit_deep.py for what one sees through the window behind fan 3.

       0   x 0      out of the spiral, through a short tunnel onto a balcony. One looks along the whole shaft
           x 980    broken ledge on the right wall, stairs down to the trough (-1430) with Lever_Fan_1. Ladder and five jumps back up on the left wall
           x 5200   fan 1. A blade lies flat from the left wall to the hub
           x 6020   on the casing of the drive shaft, broken once, to the ledge at the right wall: Sphere_Fans, Lever_Fan_2A
           x 10400  fan 2. 2A calls a blade to the right wall, 2B behind the hub calls it to the left one. There a doorway through the bulkhead
     500   x 12000  up along the left wall, over a broken crossing to the right one, down again: Sphere_Axle
       0   x 14600  the platform in the middle with Lever_Wind
           x 17000  fan 3. One walks through its hollow axle while the blades pass outside
     400   x 20400  the louvers, through them the exit

The way back opens with the wind: it presses a grate open, long stairs from the platform into the trough, and the flaps at the feet of the bulkheads 1 and 2 stand open.
A row of lamps shows it. Loop L5 of docs/spoilers/WORLD_LOOPS.md: on through the lake and the drain to the train.

View V5: in the left wall behind fan 3 the wind turns six shutters. Behind them is no rock but the space in which everything stands, and a wall that machines still build.

Nobody ever stands on something that turns. A blade is a bridge only while the bolt from below holds it. Its gates open after that, and they are shut before it moves.
The levers stand out of reach of every blade. Fan 1 and 2 exist twice: one with a collision that turns by one step, and one that runs. Lever_Wind swaps them, far behind the player.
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
import country
import place_lib
import round_place as rp
import strata
import build_kit_fans as kit
importlib.reload(country)
importlib.reload(place_lib)
importlib.reload(rp)
importlib.reload(kit)
from place_lib import ACT, CLIP, COLD, L, lib, quiet

p = place_lib.Place('fans')
r = p.rng
r_own = random.Random(5077)                 # for what came later, so that the rest stays as it was
ROPES = []                                  # every railing: x0, y0, x1, y1, z
BARS = []                                   # the upper bar of every railing that goes down with its deck: both ends


def rail(group, x0, y0, x1, y1, z, post=200):
    ROPES.append((x0, y0, x1, y1, z))
    place_lib.Place.rail(p, group, x0, y0, x1, y1, z, post)


p.rail = rail                               # ledge() uses it as well


def rope(x, y, z):
    """The closest place on the upper rope of a railing, which way the rope goes and how large the knot has to be. As in Place.rail()"""
    best = None
    for a, b in BARS:
        t = min(max(((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / math.dist(a[:2], b[:2]) ** 2, 0.02), 0.98)
        at = [a[k] + (b[k] - a[k]) * t for k in range(3)]
        if not best or math.dist(at, (x, y, z)) < math.dist(best[:3], (x, y, z)):
            best = *at, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), 1.65         # a square bar of 5 cm, the knot is made for a rope
    for x0, y0, x1, y1, floor in ROPES:
        long = math.dist((x0, y0), (x1, y1))
        along = min(max(((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / long, 12.0), long - 12.0)
        bay = long / max(1, round(long / 250))
        at = x0 + (x1 - x0) * along / long, y0 + (y1 - y0) * along / long, floor + 101 - 3.5 * (1 - abs(2 * (along / bay % 1.0) - 1))
        if not best or math.dist(at, (x, y, z)) < math.dist(best[:3], (x, y, z)):
            best = *at, math.degrees(math.atan2(y1 - y0, x1 - x0)), 1.0
    if math.dist(best[:3], (x, y, z)) > 30:
        raise RuntimeError(f'No rope at {x} {y} {z}, the next one is at {best}')
    return best

# --- Numbers to tune ----------------------------------------------------------------------------------------------------

AXIS = -30                                  # height of the axis of the shaft and of all fans: a blade that lies flat is level with the piers
W = kit.WALL
START, END, LOUVERS = 600, 20900, 20400     # the shaft, and where the slats begin
F1, F2, F3 = 5200, 10400, 17000             # the fans
PIER = 178                                  # so far before a fan the piers end and behind it the platforms begin. The blades reach to 168
TROUGH = -1430

TURN = 42.0                                 # degrees per second when they run, less than one blade per second
PITCH = 32.0                                # the blades in the wind
FLAT_1, FLAT_2 = 24, 36                     # degrees by which fan 1 and fan 2 turn for a bridge
BOLT = 480                                  # way of the bolt below a blade
WIND_FLAP = 24.0                            # seconds until the wind reaches the drain
GRATE = 12.6                                # until it presses the grate at the stairs open. Then the player has seen fan 3 start and flap 3 swing up
SHUTTERS = 11.0, 0.8                        # until the first shutter turns, and the time between two of them

TOP = 500                                   # the high ledges
LOW = -180                                  # floor of the axle and of the platform behind it
EXIT_Z = 400

TEAL = (150, 235, 228)                      # only from the last fan on, and what shines through it. The tank of `spiral` before this place is turquoise too
ASH = (206, 224, 204)                       # everywhere else: pale and dusty
STALE = dict(fog_color=(0.0150, 0.0187, 0.0150), fog_glow=(0.044, 0.055, 0.044), ambient_color=(180, 196, 180), sun_color=(212, 224, 208))
PANEL = 1015                                # length of a field of wall. There are ribs in between
RIBS = [START + PANEL * k for k in range(1, 20) if min(abs(START + PANEL * k - f) for f in (F1, F2, F3)) > 300]


def slope(y):
    """Height of the lower faces of the shaft."""
    return AXIS - kit.CORNER + abs(y) * math.tan(math.radians(30))


def roof(y):
    return 2 * AXIS - slope(y)


def frame(x, z):
    """The rotation with these directions of X and Z."""
    y = (z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0])
    flat = math.hypot(x[0], x[1])
    yaw = math.atan2(x[1], x[0]) if flat > 1e-6 else 0.0
    side = -math.sin(yaw), math.cos(yaw)
    return unreal.Rotator(pitch=math.degrees(math.atan2(x[2], flat)), yaw=math.degrees(yaw),
                          roll=math.degrees(math.atan2(z[0] * side[0] + z[1] * side[1], y[0] * side[0] + y[1] * side[1])))


def placed(group, mesh, at, rotation, scale=(1, 1, 1), collide=True):
    p.add(group, mesh, *at, yaw=rotation.yaw, pitch=rotation.pitch, roll=rotation.roll, scale=scale, collide=collide)


def spoke(group, x, angle, first, last, wide, thick, collide=True):
    """A beam away from the axis, `angle` from +Y upwards."""
    a, m = math.radians(angle), (first + last) / 2
    p.add(group, 'SM_Block', x, m * math.cos(a), AXIS + m * math.sin(a), roll=-angle, scale=(wide / 100, (last - first) / 100, thick / 100), collide=collide)


def ledge(group, side, plane, u0, u1, z, wide=360, rails=(), thick=40):
    """As p.ledge(), but held by iron brackets, as one would build it in here. A slab to jump on also has two beams that come out of the wall below it."""
    out = 1 if side[0] == '+' else -1
    across = side[1] == 'y'

    def box(a0, a1, d0, d1, low, high, collide=True):
        d = sorted((plane + out * d0, plane + out * d1))
        p.block(group, *((a0, a1, *d) if across else (*d, a0, a1)), low, high, collide)

    box(u0, u1, -20, wide, z - thick, z)
    box(u0 + 6, u1 - 6, wide - 46, wide - 14, z - thick - 26, z - thick + 1)        # a beam below the edge
    short = u1 - u0 < 300
    n = 1 if short else max(1, round((u1 - u0 - 100) / 560))
    for i in range(n + 1):
        u = u0 + 50 + (u1 - u0 - 100) * i / n
        p.add(group, 'SM_Works_Bracket', *((u, plane - 2 * out) if across else (plane - 2 * out, u)), z - thick + 1, yaw=(90 if across else 0) * out + (0 if across or out > 0 else 180),
              scale=((wide - 40) / 400, 1, 0.42 if short else 0.55))
        if short:
            box(u - 9, u + 9, -20, wide + 24, z - thick - 22, z - thick + 2, False)
    for a, b in rails:
        d = plane + out * (wide - 9)
        p.rail(f'{group}/Rail', *((a, d, b, d) if across else (d, a, d, b)), z)


def on_face(group, angle, x, u, v, long, wide, thick, yaw=0.0, pitch=0.0, collide=False):
    """A box at one of the upper faces of the shaft. `u`: along the face, up is towards the corner of the roof, `v`: how far it lies behind the wall. `long` along the shaft."""
    a, up = math.radians(angle), 1 if angle < 90 else -1
    c, q = math.cos(a), math.sin(a)
    p.add(group, 'SM_Block', x, (W + v) * c - up * u * q, AXIS + (W + v) * q + up * u * c, yaw=yaw, pitch=pitch, roll=-angle, scale=(long / 100, thick / 100, wide / 100), collide=collide)


def slanted_rail(group, x0, z0, x1, z1, y):
    """A railing on a deck that goes down along X."""
    long, pitch = math.dist((x0, z0), (x1, z1)), math.degrees(math.atan2(z1 - z0, x1 - x0))
    BARS.append(((x0, y, z0 + 110), (x1, y, z1 + 110)))
    for h in (38, 74, 110):
        p.turned(group, (x0 + x1) / 2, y, (z0 + z1) / 2 + h, long, 5, 5, 0, pitch, collide=False)
    n = round(long / 200)
    for i in range(n + 1):
        x, z = x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n
        p.block(group, x - 2, x + 2, y - 2, y + 2, z - 4, z + 107, collide=False)
    p.turned(CLIP, (x0 + x1) / 2, y, (z0 + z1) / 2 + 110, long, 10, 110, 0, pitch)


def deck(group, x0, x1, y=0, z=0, wide=200, along='x'):
    """A walkway without a railing, along X or, from x0 to x1, along Y at x = `y`."""
    n = max(1, round((x1 - x0) / 800))
    for i in range(n):
        a = x0 + (x1 - x0) * i / n
        at = (a, y, z) if along == 'x' else (y, a, z)
        p.add(group, 'SM_Walkway_Open', *at, yaw=0 if along == 'x' else 90, scale=((x1 - x0) / n / 1000, wide / 400, 1), collide=True)


def pylon(group, x0, x1, half, z, foot=60):
    """A pillar in the trough, with a wider head and foot. The water runs around it."""
    p.block(group, x0, x1, -half, half, TROUGH - 60, z - 39)
    p.block(group, x0 - 14, x1 + 14, -half - 14, half + 14, z - 130, z - 41, collide=False)
    p.block(group, x0 - 22, x1 + 22, -half - 22, half + 22, TROUGH - 60, TROUGH + foot)
    for x in (x0 + 0.25 * (x1 - x0), x0 + 0.75 * (x1 - x0)):
        p.block(group, x - 9, x + 9, -half - 6, half + 6, TROUGH + foot - 2, z - 128, collide=False)


def legs(group, x0, x1, inner, outer, z):
    """Two pillars astride of the trough, so that the way out of the pipe is free."""
    for s in (-1, 1):
        p.block(group, x0, x1, *sorted((s * inner, s * outer)), slope(inner) - 60, z - 39)
        p.block(group, x0 - 22, x1 + 22, *sorted((s * (inner - 14), s * (outer + 14))), slope(inner) - 60, slope(outer) + 44)
        for x in (x0 + 0.25 * (x1 - x0), x0 + 0.75 * (x1 - x0)):
            p.block(group, x - 9, x + 9, *sorted((s * (inner - 6), s * (outer + 6))), slope(outer) + 40, z - 128, collide=False)
    p.block(group, x0 - 14, x1 + 14, -outer - 14, outer + 14, z - 130, z - 41, collide=False)
    for deep in (430, 800):
        p.block(group, (x0 + x1) / 2 - 16, (x0 + x1) / 2 + 16, -inner - 2, inner + 2, z - deep - 34, z - deep, collide=False)


# --- 1. The shaft ---------------------------------------------------------------------------------------------------------

NICHE, WINDOW = 7, 18                       # these fields of the left wall are open
TORN = ((8, 60), (14, 120))                 # and these of the roof, as (field, angle). Nobody closed them again
for k in range(20):
    x = START + PANEL * k
    for angle in range(0, 360, 60):
        if k in (NICHE, WINDOW) and angle == 180 or (k, angle) in TORN:
            continue
        a = math.radians(angle)
        out = (0.0, math.cos(a), math.sin(a))
        low = angle in (240, 300)
        placed('Shaft/Walls', 'SM_Fans_Slope' if low else 'SM_Fans_Panel', (x, W * out[1], AXIS + W * out[2]), frame((0.0, -out[1], -out[2]), (1.0, 0.0, 0.0)), (1, 1, PANEL / 1000))
for x in RIBS:
    for angle in range(0, 360, 60):
        a = math.radians(angle)
        out = (0.0, math.cos(a), math.sin(a))
        placed('Shaft/Ribs', 'SM_Fans_Rib', (x, W * out[1], AXIS + W * out[2]), frame((0.0, -out[1], -out[2]), (1.0, 0.0, 0.0)), (0.12 if angle in (240, 300) else 1, 1, 1))

for k in range(20):                         # thinner ones in between, or the fields look like planks of a barn
    x = START + PANEL * (k + 0.5)
    for angle in (0, 60, 120, 180):
        if min(abs(x - f) for f in (F1, F2, F3)) > 330 and not (k in (NICHE, WINDOW) and angle == 180) and (k, angle) not in TORN:
            a = math.radians(angle)
            placed('Shaft/Hoops', 'SM_Fans_Rib', (x, W * math.cos(a), AXIS + W * math.sin(a)), frame((0.0, -math.cos(a), -math.sin(a)), (1.0, 0.0, 0.0)), (0.5, 1, 0.55), angle in (0, 180))

for x, wanted in ((START - 40, ()), (F1, ('Foot',)), (F2, ('Foot', 'Door')), (F3, ())):
    for corner in (30, 90, 150, 210, 270, 330):
        kind = '_Foot' if corner == 270 and 'Foot' in wanted else '_Door' if corner == 150 and 'Door' in wanted else ''
        p.add('Shaft/Bulkheads', f'SM_Fans_Bulkhead{kind}', x, 0, AXIS, roll=150 - corner, collide=True)

# The first bulkhead is walled up, and the way in was cut through it later
WALLED = 600
for y0, y1, z0, z1 in ((-1060, -120, -1090, 1030), (120, 1060, -1090, 1030), (-120, 120, 260, 1030), (-120, 120, -1090, 0)):
    p.block('Entry/Wall', 470, WALLED, y0, y1, z0, z1)
for i in range(46):
    wide, high = r.choice((120, 180, 240, 320)), r.choice((60, 90, 120, 160))
    y, z = r.uniform(-880, 880), r.uniform(-880, 830)
    if math.hypot(abs(y) + wide / 2, abs(z - AXIS) + high / 2) > 985 or (abs(y) < 170 + wide / 2 and -60 - high / 2 < z < 300 + high / 2) or -60 - high / 2 < z < 20 + high / 2:
        continue
    p.block('Entry/Stones', 590, WALLED + r.uniform(4, 22), y - wide / 2, y + wide / 2, z - high / 2, z + high / 2, collide=False)

# The trough at the bottom, between the bulkheads. A narrow channel in it still has some water
PIPE = 300                                  # half the length of the pipes through the feet of bulkhead 1 and 2
for x0, x1 in ((START - 10, F1 - PIPE), (F1 + PIPE, F2 - PIPE), (F2 + PIPE, F3 - 90), (F3 + 90, END)):
    for y0, y1 in ((-186, -25), (25, 186)):
        p.block('Trough/Floor', x0, x1, y0, y1, TROUGH - 130, TROUGH)
    p.block('Trough/Floor', x0, x1, -26, 26, TROUGH - 131, TROUGH - 35)
    n, x1 = max(1, round((x1 - x0) / 2200)), min(x1, END - 130)
    for i in range(n):                      # their ends lie below each other, 2 mm apart
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        p.add('Trough/Water', 'SM_Water_Disc', (a + b) / 2, 0, TROUGH - 14 - 0.4 * (i % 2), scale=((b - a) / 2000 * 1.12, 0.062, 1))
for f in (F1, F2):
    p.block('Trough/Floor', f - PIPE - 10, f + PIPE + 10, -160, 160, TROUGH - 129, TROUGH - 44)
    p.add('Trough/Pipes', 'SM_BigPipe_Straight', f - PIPE, 0, TROUGH, scale=(2 * PIPE / 1000, 0.7, 0.7), collide=True)

# What runs along the walls, from bulkhead to bulkhead
runs = [(START + 60, F1 - 99), (F1 + 99, F2 - 99), (F2 + 99, F3 - 99), (F3 + 99, LOUVERS)]
for i, (x0, x1) in enumerate(runs):
    n = round((x1 - x0) / 1000)
    for k in range(n):
        x, long = x0 + (x1 - x0) * k / n, (x1 - x0) / n
        p.add('Shaft/Pipes', 'SM_Pipe', x, 0, AXIS + kit.PORT_AT - 5, pitch=-90, scale=(1.2, 1.2, long / 1000))          # below the upper corner, into the shut ports
        for side, z in ((1, -560), (1, -590), (1, -640), (-1, -610), (-1, -636)):
            if side < 0 and (i == 1 or i == 3 and k > 0):
                continue                    # there the wall is open
            p.add('Shaft/Cables', 'SM_Cable', x, side * (W - 14), z, scale=(long / 1000, 1.5, 1.5))
for x in RIBS:
    spoke('Shaft/Hangers', x, 90, kit.PORT_AT + 60, kit.CORNER - 20, 26, 20, False)
    for y in (-80, 80):
        p.block('Shaft/Hangers', x - 8, x + 8, y - 5, y + 5, AXIS + kit.PORT_AT - 90, roof(80) + 14, collide=False)
    p.block('Shaft/Hangers', x - 13, x + 13, -88, 88, AXIS + kit.PORT_AT - 96, AXIS + kit.PORT_AT - 78, collide=False)
    for side, z0, z1 in ((1, -665, -535), (-1, -665, -590)):
        if not (side < 0 and (F1 < x < F2 or x > 18300)):
            p.block('Shaft/Hangers', x + 60, x + 68, *sorted((side * (W - 30), side * (W + 10))), z0, z1, collide=False)

p.block('Shaft/Cables', 18168, 18236, -W - 10, -W + 34, -652, -594)         # before the window the cables go into the wall

# A bundle of hoses hangs along an upper edge, from hoop to hoop. Where ledges come too high it changes to the roof
for (x0, x1), (y, z) in zip(runs, ((-1175, 664), (-1175, 664), (-820, 905), (1175, 664))):
    n = round((x1 - x0) / 1015)
    for k in range(n):
        x, long = x0 + (x1 - x0) * k / n, (x1 - x0) / n
        size = (long / 1015, 1, r_own.uniform(0.75, 1.15))
        p.add('Shaft/Hoses', 'SM_Fans_Hoses', x, y, z, scale=size)
        for end, there in (('A', k == 0), ('B', k == n - 1)):          # a plate with sleeves on the lid or the wall, instead of hoses that just stick in it
            if there:
                p.add('Shaft/Hose_Ends', f'SM_Fans_Hose_End_{end}', x, y, z, scale=size)
        if k:
            p.block('Shaft/Hangers', x - 3, x + 3, y - 3, y + 3, z + 36, roof(abs(y) - 3) + 12, collide=False)

torn = random.Random(812)                   # of its own, so that everything else stays as it is
for k, angle in TORN:                       # openings in the roof. What is behind them is not the end either
    x0, x1 = START + PANEL * k, START + PANEL * (k + 1)
    for end, inward in ((x0, 1), (x1, -1)):                     # what is left of the field, no two pieces end at the same place
        u = -750
        while u < 750:
            wide, deep = torn.uniform(90, 260), torn.uniform(40, 250)
            wide = 750 - u if 750 - u - wide < 60 else wide
            on_face('Torn/Edge', angle, end + inward * (deep / 2 - 30), u + wide / 2, 26 + torn.uniform(-6, 8), deep + 60, wide - 1, 44 + torn.uniform(0, 10))
            if torn.random() < 0.6:                              # iron that still sticks out of it
                on_face('Torn/Iron', angle, end + inward * (deep + 40), u + wide * torn.uniform(0.2, 0.8), 20, 130, 3, 3, pitch=torn.uniform(-16, 16))
            u += wide
    for low in (True, False):
        x = x0
        while x < x1:
            long, deep = torn.uniform(120, 300), torn.uniform(110, 330)
            long = x1 - x if x1 - x - long < 70 else long
            on_face('Torn/Edge', angle, x + long / 2, (deep / 2 - 760) * (1 if low else -1), 32 + torn.uniform(-6, 8), long - 1, deep, 48 + torn.uniform(0, 10))
            x += long
    for x in (x0 - 75, x1 + 75):                                # walls of the space behind, so that one cannot see along the outside of the shaft
        on_face('Torn/Behind', angle, x, 60, 600, 90, 2000, 1120)
    on_face('Torn/Behind', angle, (x0 + x1) / 2, -800, 520, 1200, 90, 960)
    for u, v, turn in ((-330, 330, 5), (210, 470, -7), (420, 760, 3)):
        on_face('Torn/Beams', angle, (x0 + x1) / 2, u, v, 1100, 46, 60, yaw=turn)
    a = math.radians(angle)
    side = 1 if angle < 90 else -1
    for u, v, high in ((-120, 620, 0.9), (330, 700, 1.3)):      # masses that hang down behind it
        p.add('Torn/Masses', 'SM_Hanging_C', x0 + 380 + u, (W + v) * math.cos(a) - side * u * math.sin(a), AXIS + (W + v) * math.sin(a) + side * u * math.cos(a) + 420, yaw=torn.uniform(0, 360), scale=(0.16, 0.16, 0.14 * high))
    p.add('Torn/Cables', 'SM_Drape_B', x0 + 610, (W + 330) * math.cos(a), AXIS + (W + 330) * math.sin(a), yaw=40 * side, scale=(0.32, 0.32, 0.21))
    p.haze(f'Fans_Torn_{k}', (x0 + x1) / 2, (W + 980) * math.cos(a), AXIS + (W + 980) * math.sin(a), 620, 560, 520, (0.068, 0.086, 0.067), noise=0.45)

# Newer walls over the old one, each time somebody had something else to mend. They stay away from the way
for mesh, angle, x, u, size in (('B', 60, 3010, -300, 0.20), ('A', 120, 2230, -420, 0.21), ('C', 180, 6330, -560, 0.23), ('D', 0, 6700, -520, 0.24), ('A', 60, 11900, -380, 0.22), ('D', 180, 16280, -330, 0.22),
                                ('C', 0, 16330, -610, 0.21), ('B', 120, 18000, -420, 0.23), ('A', 0, 19050, -560, 0.22), ('C', 60, 15900, -300, 0.20)):
    a, up = math.radians(angle), 1 if angle < 90 else -1
    c, q = math.cos(a), math.sin(a)
    placed('Shaft/Layers', f'SM_Layer_{mesh}', (x, (W + 6) * c - up * u * q, AXIS + (W + 6) * q + up * u * c), frame((0.0, -c, -q), (0.0, -up * q, up * c)), (size, size, size), False)
for x, y, size, long in ((3890, 430, 0.15, 0.13), (8260, -520, 0.17, 0.16), (12330, 560, 0.14, 0.15), (16350, 420, 0.15, 0.12), (18250, -560, 0.16, 0.17)):
    p.add('Shaft/Masses', 'SM_Hanging_C', x, y, roof(abs(y)) + 80, yaw=r_own.uniform(0, 360), scale=(size, size, long))

# Rungs and hatches: they tell how large the shaft is
for x, side, z, n in ((1690, -1, -700, 17), (3960, 1, 260, 13), (6150, 1, -640, 19), (9080, -1, 40, 17), (12890, 1, -690, 16), (16560, -1, -560, 18), (18560, 1, -610, 20)):
    for i in range(n):
        p.block('Shaft/Rungs', x - 21, x + 21, *sorted((side * (W - 15), side * (W - 12))), z + 32 * i, z + 32 * i + 3, collide=False)
        for u in (-20, 20):
            p.block('Shaft/Rungs', x + u - 1.5, x + u + 1.5, *sorted((side * (W - 13), side * (W + 4))), z + 32 * i + 0.2, z + 32 * i + 2.8, collide=False)
for x, side, z in ((1840, -1, -240), (6330, 1, -110), (8900, -1, 590), (12730, 1, -250), (16390, -1, 60)):
    p.block('Shaft/Hatches', x - 58, x + 58, *sorted((side * (W - 7), side * (W + 10))), z - 68, z + 68, collide=False)
    p.block('Shaft/Hatches', x - 46, x + 46, *sorted((side * (W - 12), side * (W + 10))), z - 56, z + 56, collide=False)
    p.block('Shaft/Hatches', x - 4, x + 4, *sorted((side * (W - 19), side * (W - 11))), z - 30, z + 30, collide=False)
    p.block('Shaft/Hatches', x + 45, x + 53, *sorted((side * (W - 14), side * (W + 4))), z - 40, z + 40, collide=False)

# --- 2. The entrance ------------------------------------------------------------------------------------------------------

for z0, z1 in ((-80, 0), (280, 360)):       # exactly from x 0 on, there the place before ends
    p.block('Entry', 0, 480, -220, 220, z0, z1)
for s in (-1, 1):
    p.block('Entry', 0, 480, *sorted((s * 140, s * 219)), -2, 282)
for x in (40, 190, 340):
    for s in (-1, 1):
        p.block('Entry/Ribs', x, x + 26, *sorted((s * 120, s * 142)), -0.6, 262)
    p.block('Entry/Ribs', x + 0.6, x + 25.4, -141, 141, 260, 282)
for s in (-1, 1):
    p.add('Entry/Pipes', 'SM_Cable', 2, s * 128, 226, scale=(0.61, 1.6, 1.6))

ledge('Balcony', '+x', WALLED, -220, 1300, 0, wide=380, rails=[(-210, 930)])
p.rail('Balcony/Rail', WALLED + 10, -211, WALLED + 371, -211, 0)

# --- 3. Fan 1: down to its lever and up on the other side ---------------------------------------------------------------------

ledge('Right_A', '-y', W, 975, 1560, 0, rails=[(985, 1420)])
ledge('Right_A', '-y', W, 1830, 2506, 0, rails=[(1990, 2496)])
FLIGHT = 1100, 787                          # y of the two flights of stairs
p.add('Down', 'SM_Stair', 3300, FLIGHT[0], -500.5, yaw=180, collide=True)
ledge('Down', '-y', W, 3296, 3645, -500, wide=663, rails=[(3306, 3635)])
p.rail('Down/Rail', 3636, 648, 3636, 1290, -500)
p.add('Down', 'SM_Stair', 2500, FLIGHT[1], -1000.5, yaw=0, collide=True)
p.block('Down', 2130, 2504, 632, 955, -1230, -1000)                 # its foot stands on the slope
p.block('Down', 2110, 2504, 615, 640, -1260, -1040)
p.rail('Down/Rail', 2140, 641, 2494, 641, -1000)
p.block('Down', 3340, 3400, 700, 760, slope(700) - 30, -539)        # a strut below the landing
p.turned('Down', 3370, 730, slope(700) + 34, 110, 110, 60, 0)

FIRST = 3400                                # the console with the first lever, far enough away to see the whole fan


def console(group, x, y, floor, out=-1):
    """What a lever stands on, its front at x. `out`: the direction in which it looks. One sees the fan past it and through it."""
    p.stand(group, x, y, floor, 0 if out > 0 else 180, sunk=40, cable=(180, 150))


console('Console_1', FIRST, -67, TROUGH)
for y in (-96, -48):
    p.add('Console_1/Cables', 'SM_Cable', FIRST + 60, y, TROUGH + 7, scale=(1.44, 1.4, 1.4))         # to the bulkhead

UP_X = 2700
ledge('Steps', '+y', -W, 2380, 2960, -400, wide=300, rails=[(2390, 2630)])
LADDER = UP_X, -W + 300 + 14
p.ladder('Fans_Ladder_Up', *LADDER, slope(930) + 4, 90, -400 - slope(930) - 4)
p.block('Steps', 2780, 2962, -W - 10, -W + 298, -420, -362)
p.block('Steps', 2870, 2958, -W - 10, -W + 296, -400, -324)
for x, z in ((3110, -270), (3450, -216), (3790, -162), (4130, -108)):
    ledge('Steps', '+y', -W, x, x + 190, z, wide=280 + r.randrange(0, 30, 10))
ledge('Steps', '+y', -W, 4470, 4648, -54, wide=300)
p.block('Steps', 4560, 4644, -W - 10, -W + 298, -70, -27)
ledge('Pier_1', '+y', -W, 4640, F1 - PIER, 0, wide=550, rails=[(4650, F1 - PIER - 14)])
p.rail('Pier_1/Rail', F1 - PIER - 9, -1290, F1 - PIER - 9, -992, 0)
p.rail('Pier_1/Rail', 4649, -992, 4649, -760, 0)

# --- 4. The fans ------------------------------------------------------------------------------------------------------------------

RAW = dict(loop_sound='None', start_sound='None', stop_sound='None')


def turner(label, mesh, at, rotation, stops, speed, ramp, solid=True, scale=None, **more):
    """A turntable whose axis may lie. `mesh` None: it only carries something."""
    a = p.spawn(unreal.StratumTurntable, label, f'{p.tag}/Fans', *at, rotation=rotation)
    c = a.get_editor_property('moving_mesh')
    c.set_static_mesh(p.mesh(mesh) if mesh else None)
    if scale:
        c.set_relative_scale3d(unreal.Vector(scale, scale, scale))
    if not solid:
        c.set_collision_profile_name('NoCollision')
    for key in ('affect_distance_field_lighting', 'affect_dynamic_indirect_lighting'):       # the distance map of the scene would be made anew all the time
        c.set_editor_property(key, False)
    p.put(a, stops=[float(s) for s in stops], speed=float(speed), ramp_time=float(ramp), **{**RAW, **more})
    return a


def switch(label, at, offset, gone=False):
    """Moves what hangs on it in a single frame. `gone`: then it is hidden and has no collision."""
    a = p.spawn(unreal.StratumMover, label, f'{p.tag}/Mechanisms', *at)
    p.put(a, end_offset=unreal.Vector(*offset), speed=1.0e6, hide_at_end=gone, **RAW)
    return a


def lies(angle):
    """The axis of a fan along +X, its first blade at `angle`, counted from below towards +Y. A growing yaw turns it on that way."""
    a = math.radians(angle)
    return frame((0.0, math.sin(a), -math.cos(a)), (1.0, 0.0, 0.0))


def stands(angle):
    """A blade that lies flat when it points to a side."""
    return unreal.Rotator(roll=180.0 - angle, pitch=0.0, yaw=0.0)


BLADE_ACTORS = []


def blades(name, x, z, first, count, hub, part, pitches, solid, shadow=False, groan=None):
    """Every blade can turn around its own length. `groan`: heard when the first of them begins, before the fan itself turns."""
    found = []
    for i in range(count):
        a = turner(p.name_of(f'{name}_Blade_{i}'), 'SM_Fans_Blade', (x, 0, z), stands(first + 360 / count * i), pitches, 5, 1.5, solid,
                   **(dict(start_sound=groan, loop_sound='Weight_Loop', stop_sound='Block_Set', sound_radius=9000.0) if groan and not i else {}))
        a.get_editor_property('moving_mesh').set_editor_property('cast_shadow', shadow)
        p.attach(a, hub, part)
        found.append(a.get_actor_label())
        BLADE_ACTORS.append(a)
    return found


def pitch(names, action, start, step=0.2):
    return [(L(name), action, start + step * i) for i, name in enumerate(names)]


PARKED = 2600                               # above the shaft, inside of the rock
GROAN = dict(start_sound='Structure_Groan_5', loop_sound='Weight_Loop', loop_volume=1.3, stop_sound='Block_Set', sound_radius=9000.0)


def step_fan(n, x, first, turn, moving_blades):
    """The one that is a bridge: a turntable with a collision, on a switch that takes it away."""
    away = switch(f'Fans_Away_{n}', (x, 0, AXIS), (0, 0, 1), gone=True)
    hub = turner(f'Fans_Step_{n}', 'SM_Fans_Hub', (x, 0, AXIS), lies(first), (0, turn), 5.0 if moving_blades else 8.0, 2.0 if moving_blades else 2.5, **GROAN)
    p.attach(hub, away)
    return blades(f'Step_{n}', x, AXIS, first, 5, hub, 'moving_mesh', (PITCH, 0) if moving_blades else (0,), True)


def running_fan(n, x, first):
    """The one that runs. It waits above the shaft."""
    here = switch(f'Fans_Run_{n}', (x, 0, AXIS + PARKED), (0, 0, -PARKED))
    hub = p.drifter(f'Fans_Runs_{n}', 'SM_Fans_Hub', x, 0, AXIS + PARKED, turn=TURN, rotation=lies(first))
    p.put(hub, powered=False, start_time=13.0, loop_sound='Fan_Loop', loop_volume=1.2, loop_radius=7000.0)
    p.attach(hub, here)
    return blades(f'Run_{n}', x, AXIS + PARKED, first, 5, hub, 'mesh', (0, PITCH), False, groan=f'Structure_Groan_{n}')


def worn(blade, angle, x, first=0):
    """Pale paint on a blade that becomes a bridge, so that one sees from below what one is going to walk on. `first`: how the blade stands when it is placed."""
    p.attach(turner(f'{blade}_Strip', 'SM_Fans_Blade_Strip', (x, 0, AXIS), stands(angle), (first,), 5, 1, False), next(a for a in BLADE_ACTORS if a.get_actor_label() == blade))


STEP_1 = step_fan(1, F1, 270 - FLAT_1, FLAT_1, True)                # angles from below: 90 is the right wall, 270 the left one
RUN_1 = running_fan(1, F1, 270)
STEP_2 = step_fan(2, F2, 270, FLAT_2, False)                        # a blade lies at the left. One step on, the next one lies at the right
RUN_2 = running_fan(2, F2, 270)
worn(STEP_1[0], 270 - FLAT_1, F1, PITCH)
worn(STEP_2[0], 270, F2)
worn(STEP_2[2], 270 + 144, F2)
fan_3 = p.drifter('Fans_Runs_3', 'SM_Fans_Hub_Ring', F3, 0, AXIS, turn=TURN, rotation=lies(180 + 11))
p.scenery.remove(fan_3)
p.put(fan_3, powered=False, start_time=14.0, start_sound='Structure_Groan_3', speaker=unreal.Vector(0, 0, -900), loop_sound='Fan_Loop', loop_volume=1.6, loop_radius=9000.0)
RUN_3 = blades('Run_3', F3, AXIS, 180 + 11, 7, fan_3, 'mesh', (0, PITCH), False, shadow=True, groan='Structure_Groan_2')

# The bolts that hold a blade from below. They come out of the rim of the bulkhead
UNDER = -61                                 # the lower side of a flat blade there


def bolt(label, x, side):
    return p.mover(label, 'SM_Pipe', x, side * 900, UNDER - BOLT - 600, (0, 0, BOLT), 400, sounds=None, scale=(0.42, 0.42, 0.6), acceleration=700.0,
                   start_sound='Weight_Start', loop_sound='None', stop_sound='Bolt_Stop', sound_radius=3000.0)


bolt('Fans_Bolt_1', F1, -1)
bolt('Fans_Bolt_2_Right', F2, 1)
bolt('Fans_Bolt_2_Left', F2, -1)
for name, x, side in (('1', F1, -1), ('2_Right', F2, 1), ('2_Left', F2, -1)):
    p.jet(f'Fans_Jet_{name}', x - 30, side * 880, UNDER - 25, -side * 90 + side * 35, 28, reach=420, burst=1.8, radius=5000)


def gate(label, x, y):
    """A piece of railing that sinks out of the way. It begins shut."""
    p.mover(label, 'SM_Fans_Gate', x, y, 0, (0, 0, -114), 260, sounds=None, start_sound='Crank_Latch', loop_sound='None', stop_sound='None', sound_radius=2000.0)
    for s in (-1, 1):
        p.block('Gates', x - 5, x + 5, *sorted((y + s * 108.5, y + s * 117)), -118, 116)


def open_after(names, start):
    return [(L(name), ACT.MOVE_TO_END, start) for name in names]


def shut(names):
    return [(L(name), ACT.MOVE_TO_START, 0) for name in names]


ON_PIER, ON_HUB = 877, 435                  # where the gates are, from the axis
gate('Fans_Gate_1_Pier', F1 - PIER + 5, -ON_PIER)
gate('Fans_Gate_1_Hub', F1 + PIER - 5, -ON_HUB)
for side, name in ((1, 'Right'), (-1, 'Left')):
    gate(f'Fans_Gate_2_{name}_Pier', F2 - PIER + 5, side * ON_PIER)
    gate(f'Fans_Gate_2_{name}_Hub', F2 + PIER - 5, side * ON_HUB)
GATES_1 = ('Fans_Gate_1_Pier', 'Fans_Gate_1_Hub')
RIGHT = ('Fans_Gate_2_Right_Pier', 'Fans_Gate_2_Right_Hub')
LEFT = ('Fans_Gate_2_Left_Pier', 'Fans_Gate_2_Left_Hub')


def hub_platform(group, f, long, gates):
    """Behind a fan, around the bearing of its hub. `gates`: the sides where a blade can lie, -1 and 1."""
    p.block(group, f + 206, f + long, -540, 540, -40, 0)
    for s in (-1, 1):
        p.block(group, f + PIER, f + 208, *sorted((s * 322, s * 540)), -38, 0)
        p.block(group, f + 230, f + long - 20, *sorted((s * 486, s * 524)), -76, -39, collide=False)
        p.add(group, 'SM_Beam', f + long - 60, s * 520, -43, yaw=90 * s, scale=(0.79, 1, 1))
        p.add(group, 'SM_Beam', f + 300, s * 520, -43, yaw=90 * s, scale=(0.79, 1, 1))
        p.rail(f'{group}/Rail', f + 200, s * 531, f + long, s * 531, 0)
        p.rail(f'{group}/Rail', f + 214, s * 110, f + 214, s * 326, 0)
        if s not in gates:
            p.rail(f'{group}/Rail', f + PIER + 9, s * 326, f + PIER + 9, s * 531, 0)
    # The bearing. The shaft of the hub ends in it
    p.block(f'{group}/Bearing', f + 217, f + 420, -105, 105, -60, 58)
    p.block(f'{group}/Bearing', f + 240, f + 396, -118, 118, -41, 30)
    p.block(f'{group}/Bearing', f + 224, f + 412, -78, 78, 50, 92)              # its lid, one looks over it at the fan
    for x in (f + 262, f + 374):
        p.block(f'{group}/Bearing', x - 11, x + 11, -92, 92, 40, 100, collide=False)
    p.add(f'{group}/Bearing', 'SM_Pipe', f + 214, 0, AXIS, pitch=-90, scale=(2.0, 2.0, 0.21), collide=False)
    legs(f'{group}/Legs', f + 330, f + 540, 224, 316, 0)


hub_platform('Hub_1', F1, 820, (-1,))
hub_platform('Hub_2', F2, 640, (-1, 1))
p.rail('Hub_2/Rail', F2 + 631, -531, F2 + 631, 531, 0)
for s in (-1, 1):
    p.rail('Hub_1/Rail', F1 + 811, s * 112, F1 + 811, s * 531, 0)

# --- 5. Over the drive shaft to the ledge on the right ------------------------------------------------------------------------------

GAP = 7300, 7570
CROSS = 9150                                # x of the bridge to the ledge
deck('Casing', F1 + 820, GAP[0])
deck('Casing', GAP[1], 9000)
p.rail('Casing/Rail', F1 + 830, 92, 7140, 92, 0)
p.rail('Casing/Rail', 7730, -92, 8990, -92, 0)
for i in range(3):                          # the shaft itself goes on across the gap. Who jumps too short lands on it
    p.add('Casing', 'SM_Pipe', F1 + 420 + 1120 * i, 0, -118, pitch=-90, scale=(1, 1, 1.12), collide=True)
p.block('Casing', 8976, 9040, -90, 90, -190, -41)
for x in (6560, 8250):
    p.block('Casing/Pylons', x - 36, x + 36, -46, 46, TROUGH - 60, -174)
    p.block('Casing/Pylons', x - 50, x + 50, -78, 78, -215, -172, collide=False)
    p.block('Casing/Pylons', x - 58, x + 58, -70, 70, TROUGH - 60, TROUGH + 44)
    for s in (-1, 1):
        p.block('Casing/Pylons', x - 20, x + 20, *sorted((s * 64, s * 78)), -200, -40, collide=False)
for x, turn in ((GAP[0], 0), (GAP[1], 180)):         # both ends are torn off
    p.add('Casing/Broken', 'SM_Fans_Torn', x, 0, 0, yaw=turn, scale=(1, 1.08, 1))

p.block('Junction', 9000, 9300, -250, 250, -40, 0)
p.block('Junction', 9020, 9280, -230, 230, -74, -39, collide=False)
p.rail('Junction/Rail', 9291, -241, 9291, 241, 0)
p.rail('Junction/Rail', 9010, -241, 9282, -241, 0)
p.rail('Junction/Rail', 9009, 104, 9009, 241, 0)
pylon('Junction/Pylon', 9080, 9230, 70, 0)
deck('Junction', 250, 945, CROSS, 0, 220, 'y')
p.rail('Junction/Rail', CROSS + 101, 250, CROSS + 101, 936, 0)
LOFT = 9710                                 # two ladders down into the trough: with the wind the bridges are gone, but nobody shall miss the sphere up here
HALFWAY = -596
ledge('Right_B', '-y', W, 8690, 9806, 0, rails=[(8700, 9030), (9262, LOFT - 60), (LOFT + 60, 9796)])
p.rail('Right_B/Rail', 8699, 952, 8699, 1290, 0)
ledge('Pier_2_Right', '-y', W, 9800, F2 - PIER, 0, wide=550, rails=[(9812, F2 - PIER - 14)])
p.rail('Pier_2_Right/Rail', F2 - PIER - 9, 992, F2 - PIER - 9, 1290, 0)
p.rail('Pier_2_Right/Rail', 9809, 760, 9809, 940, 0)
ledge('Loft', '-y', W, 9480, 9780, HALFWAY, wide=620, rails=[(9490, LOFT - 60 - 130), (LOFT - 130 + 60, 9770)])        # not longer: from 4 m one could jump onto the rim of the bulkhead
p.rail('Loft/Rail', 9771, 690, 9771, 1290, HALFWAY)
LADDER_UP, LADDER_LOW = (LOFT, W - 360 - 14), (LOFT - 130, W - 620 - 14)
p.ladder('Fans_Ladder_Loft', *LADDER_UP, HALFWAY + 4, -90, -HALFWAY - 4)
p.ladder('Fans_Ladder_Trough', *LADDER_LOW, slope(626) + 4, -90, HALFWAY - slope(626) - 4)
p.block('Right_B/Console', 9500, 9640, W - 65, W + 12, -1, 210)
p.block('Right_B/Console', 9490, 9650, W - 74, W + 12, -1, 24)
p.block('Right_B/Console', 9494, 9646, W - 70, W + 12, 206, 218, collide=False)

# Behind the open field of the left wall hangs a blade that nobody ever built in
N0, N1 = START + PANEL * NICHE, START + PANEL * (NICHE + 1)
BACK = -1890
p.block('Niche', N0 - 60, N1 + 60, -W - 110, -W - 2, -860, -350)
p.block('Niche', N0 - 60, N1 + 60, -W - 110, -W - 2, 480, 830)
p.block('Niche', N0 - 100, N1 + 100, BACK - 40, -W - 100, -450, -352)
p.block('Niche', N0 - 100, N1 + 100, BACK - 40, -W - 100, 500, 600)
for x0, x1 in ((N0 - 100, N0), (N1, N1 + 100)):
    p.block('Niche', x0, x1, BACK - 40, -W - 1, -450, 600)
p.add('Niche', 'SM_Wall_Water_Low_A', (N0 + N1) / 2, BACK, -400, yaw=90, scale=(1, 1.02, 1), collide=True)
for x in (N0 + 14, N1 - 14):
    p.block('Niche/Frame', x - 15, x + 15, -W - 60, -W + 16, -352, 482)
p.block('Niche/Frame', N0, N1, -W - 58, -W + 14, 452, 484)
p.block('Niche/Frame', N0, N1, -W - 58, -W + 14, -372, -340)
SPARE = (N0 + N1) / 2 - 653, -1630, 40
placed('Niche/Blade', 'SM_Fans_Blade', SPARE, frame((0.0, 0.42, -0.907), (1.0, 0.0, 0.0)))
for u in (470, 860):
    x = SPARE[0] + u
    p.block('Niche/Blade', x - 6, x + 6, -1668, -1592, SPARE[2] + 128, SPARE[2] + 142, collide=False)
    p.block('Niche/Blade', x - 9, x + 9, -1690, -1674, SPARE[2] - 160, SPARE[2] + 150, collide=False)
    p.block('Niche/Blade', x - 8, x + 8, -1586, -1570, SPARE[2] - 160, SPARE[2] + 150, collide=False)
    p.block('Niche/Blade', x - 10, x + 10, -1691, -1569, SPARE[2] + 146, SPARE[2] + 164, collide=False)
    p.block('Niche/Blade', x - 10, x + 10, -1691, -1569, SPARE[2] - 176, SPARE[2] - 158, collide=False)
    n = 4
    for i in range(n):
        p.add('Niche/Blade', 'SM_Chain', x, -1630, SPARE[2] + 160 + (500 - SPARE[2] - 160) / n * i, yaw=20 * i, scale=(1.4, 1.4, (500 - SPARE[2] - 160) / n / 100))
    p.block('Niche/Blade', x - 40, x + 40, -1700, -1560, 470, 502, collide=False)

# --- 6. Behind fan 2: through its bulkhead, up, across, down --------------------------------------------------------------------------

ledge('Pier_2_Left', '+y', -W, 9790, F2 - PIER, 0, wide=550, rails=[(9800, F2 - PIER - 14)])
p.rail('Pier_2_Left/Rail', 9799, -1290, 9799, -759, 0)
p.rail('Pier_2_Left/Rail', F2 - PIER - 9, -1086, F2 - PIER - 9, -992, 0)
p.block('Left_C', F2 - PIER, 10590, -W - 10, -1092, -40, 0)
p.block('Left_C', F2 - PIER + 4, 10586, -1240, -1130, -84, -39, collide=False)
p.rail('Left_C/Rail', F2 - PIER, -1097, F2 - 116, -1097, 0)
p.rail('Left_C/Rail', F2 + 116, -1097, 10586, -1097, 0)
ledge('Left_C', '+y', -W, 10586, 11206, 0, rails=[(10596, 11196)])
UP_Y = 1105                                 # both stairs keep clear of the ribs
p.add('Left_C', 'SM_Stair', 11200, -UP_Y, -0.5, yaw=0, collide=True)
ledge('High_Left', '+y', -W, 11994, 13420, TOP, rails=[(12004, 13090), (13310, 13410)])
p.rail('High_Left/Rail', 13411, -1290, 13411, -950, TOP)
for x in (11993, ):
    p.rail('High_Left/Rail', x + 8, -950, x + 8, -946, TOP)

OVER, HOP = 13200, 130                      # the crossing, and half its gap
deck('Crossing', -945, -HOP, OVER, TOP, 200, 'y')
deck('Crossing', HOP, 945, OVER, TOP, 200, 'y')
p.rail('Crossing/Rail', OVER + 92, -936, OVER + 92, -300, TOP)
p.rail('Crossing/Rail', OVER - 92, 300, OVER - 92, 936, TOP)
for y in (-720, -200, 200, 720):            # it hangs from the roof
    for x in (OVER - 97, OVER + 97):
        p.block('Crossing/Rods', x - 4, x + 4, y - 4, y + 4, TOP - 60, roof(y + 4) + 12, collide=False)
    p.block('Crossing/Rods', OVER - 102, OVER + 102, y - 9, y + 9, TOP - 76, TOP - 57, collide=False)
for y, turn in ((-HOP, 90), (HOP, -90)):
    p.add('Crossing/Broken', 'SM_Fans_Torn', OVER, y, TOP, yaw=turn, scale=(0.9, 1.08, 0.9))

# Somebody laid a plate over it. It goes before one gets there, so one has to jump after all
p.loose('Fans_Plate', OVER - 4, -14, TOP + 6, 90, -HOP + 14, before=True, length=330, width=150, askew=5, lean=0.1, tremble=0.35)

ledge('High_Right', '-y', W, 13000, 13906, TOP, rails=[(13010, 13090), (13310, 13896)])
p.rail('High_Right/Rail', 13009, 950, 13009, 1290, TOP)
p.add('Right_C', 'SM_Stair', 14700, UP_Y, -0.5, yaw=180, collide=True)
ledge('Right_C', '-y', W, 14694, 15320, 0, rails=[(14704, 14840), (15062, 15310)])
p.rail('Right_C/Rail', 15311, 950, 15311, 1290, 0)

# --- 7. The platform in the middle -----------------------------------------------------------------------------------------------------

MX0, MX1, HALF, OUT = 14600, 15300, 260, 14950
p.block('Middle', MX0, MX1, -HALF, HALF, -40, 0)
p.block('Middle', MX0 + 30, MX1 - 30, -HALF + 24, HALF - 24, -78, -39, collide=False)
deck('Middle', HALF, 945, OUT, 0, 200, 'y')
p.rail('Middle/Rail', OUT - 92, 270, OUT - 92, 936, 0)
p.rail('Middle/Rail', MX0 + 170, HALF - 9, OUT - 104, HALF - 9, 0)
p.rail('Middle/Rail', OUT + 104, HALF - 9, MX1 - 9, HALF - 9, 0)
BAY = 15060, -430                           # beside the platform, so that the lever does not stand in front of the way on
p.block('Middle', BAY[0], MX1, BAY[1], -HALF + 1, -40, 0)
p.block('Middle', BAY[0] + 24, MX1 - 24, BAY[1] + 24, -HALF + 30, -76, -39, collide=False)
for x in (BAY[0] + 40, MX1 - 40):           # struts back to the platform
    p.add('Middle', 'SM_Block', x, -330, -104, roll=38, scale=(0.16, 2.1, 0.16))
p.rail('Middle/Rail', MX0 + 9, -HALF + 9, BAY[0] + 9, -HALF + 9, 0)
p.rail('Middle/Rail', BAY[0] + 9, -HALF + 9, BAY[0] + 9, BAY[1] + 9, 0)
p.rail('Middle/Rail', BAY[0] + 9, BAY[1] + 9, MX1 - 9, BAY[1] + 9, 0)
p.rail('Middle/Rail', MX1 - 9, BAY[1] + 9, MX1 - 9, -HALF + 9, 0)
for s in (-1, 1):
    p.rail('Middle/Rail', MX0 + 9, s * 156, MX0 + 9, s * (HALF - 9), 0)
p.rail('Middle/Rail', MX1 - 9, 106, MX1 - 9, HALF - 9, 0)
pylon('Middle/Pylon', 14870, 15080, 85, 0)
SWITCH = MX1 - 74, -335                     # the last lever
console('Middle/Console', *SWITCH, 0)

# In front of the stairs down two leaves of a grate. The wind from below throws them onto the platform
for s in (-1, 1):
    p.block('Middle/Grate', MX0 + 1, MX0 + 17, *sorted((s * 157, s * 171)), -39, 236)
    p.turntable(f'Fans_Grate_{"Left" if s < 0 else "Right"}', 'SM_Fans_Grate', MX0 + 9, s * 154, 5, (0, s * 86), yaw=-90 * s, speed=150, **{
        **RAW, 'ramp_time': 0.35, 'start_sound': 'Crank_Latch' if s < 0 else 'None', 'stop_sound': 'Block_Set' if s < 0 else 'Door_Stop', 'sound_radius': 7000.0})
p.block('Middle/Grate', MX0 + 0.5, MX0 + 17.5, -172, 172, 226, 242)

# Down into the trough: shut off until the wind opens the flaps, then the way back
for x, z, k in ((13800, -500, 1.0), (12684, -1000, 1.0), (11676, TROUGH, 0.86)):
    p.add('Back', 'SM_Stair', x, 0, z - 0.5, yaw=0, scale=(k, 1, k), collide=True)
for x0, x1, z in ((13478, 13804, -500), (12358, 12688, -1000)):
    p.block('Back', x0, x1, -170, 170, z - 36, z)
    p.block('Back', x0 + 20, x1 - 20, -150, 150, z - 66, z - 35, collide=False)
    for s in (-1, 1):
        p.rail('Back/Rail', x0 + 6, s * 161, x1 - 6, s * 161, z)
        p.block('Back', (x0 + x1) / 2 - 24, (x0 + x1) / 2 + 24, s * 118 - 24, s * 118 + 24, TROUGH - 40, z - 64)
        p.block('Back', (x0 + x1) / 2 - 34, (x0 + x1) / 2 + 34, s * 118 - 34, s * 118 + 34, TROUGH - 40, TROUGH + 30)
    for z1 in range(TROUGH + 260, z - 120, 300):
        p.block('Back', (x0 + x1) / 2 - 10, (x0 + x1) / 2 + 10, -118, 118, z1, z1 + 20, collide=False)

# Lamps along it, from the platform to where one came down first. They come on one after another, away from the lever
AWAY = []
for x, side, floor in ((13641, 1, -500), (12523, -1, -1000), (11560, 1, TROUGH), (10890, -1, TROUGH), (9930, 1, TROUGH), (8840, -1, TROUGH), (7720, 1, TROUGH), (6930, -1, TROUGH), (5720, 1, TROUGH), (4720, -1, TROUGH),
                       (3680, 1, TROUGH), (2660, 1, TROUGH)):
    y = side * (150 if floor > TROUGH else 212)
    p.block('Trough/Posts', x - 9, x + 9, *sorted((y, y + side * 9)), floor - 34 if floor > TROUGH else slope(abs(y)) - 20, floor + 152, collide=False)
    p.block('Trough/Posts', x - 40, x + 40, *sorted((y - side * 3, y + side * 5)), floor + 118, floor + 142, collide=False)
    AWAY.append((x, y - side * 3, floor + 130, -90 * side))
# Cold: a gate that opens after a lever looks like the way on, and this one leads back
p.light_row('Row_Fans_Back', AWAY, fix=None, length=70, high=0.7, interval=0.9, thud=True, cold=True, light_color=unreal.Color(r=COLD[0], g=COLD[1], b=COLD[2], a=255))

# --- 8. Through fan 3 --------------------------------------------------------------------------------------------------------------------

MOUTH, FAR = F3 - kit.AXLE, F3 + kit.AXLE
long, tilt = math.dist((MX1, 0), (MOUTH, LOW)), math.degrees(math.atan2(LOW, MOUTH - MX1))
p.add('Inlet', 'SM_Walkway_Open', MX1, 0, 0, pitch=tilt, scale=(long / 1000, 0.5, 1), collide=True)
for s in (-1, 1):
    slanted_rail('Inlet/Rail', MX1 + 4, 0, MOUTH - 4, LOW, s * 92)
p.block('Inlet/Pylon', 15840, 15910, -46, 46, TROUGH - 60, -146)
p.block('Inlet/Pylon', 15820, 15930, -88, 88, -190, -144, collide=False)
p.block('Inlet/Pylon', 15818, 15932, -70, 70, TROUGH - 60, TROUGH + 44)
p.add('Axle', 'SM_Fans_Axle', F3, 0, AXIS, collide=True)
for x in (F3 - 500, F3 + 500):              # it stands still, on three vanes at both ends
    for angle in (90, 210, 330):
        spoke('Axle/Vanes', x, angle, 292, kit.CORNER - 6, 84, 24)
        spoke('Axle/Vanes', x + 1, angle, 330, kit.CORNER - 60, 130, 9, False)
        spoke('Axle/Vanes', x, angle, 290, 372, 126, 60, False)

p.block('Far', FAR, 18806, -220, 220, LOW - 40, LOW)
p.block('Far', FAR + 30, 18780, -196, 196, LOW - 78, LOW - 39, collide=False)
for s in (-1, 1):                           # wider at first, there the flap swings
    p.block('Far', FAR + 1, FAR + 230, *sorted((s * 218, s * 262)), LOW - 39, LOW)
    p.rail('Far/Rail', FAR + 30, s * 253, FAR + 221, s * 253, LOW)
    p.rail('Far/Rail', FAR + 221, s * 211, FAR + 221, s * 253, LOW)
    p.rail('Far/Rail', FAR + 221, s * 211, 18796, s * 211, LOW)
pylon('Far/Pylon', 18100, 18330, 85, LOW)
p.add('Far', 'SM_Stair', 18800, 0, LOW - 0.5, yaw=0, scale=(1.16, 1, 1.16), collide=True)
p.block('Far', 19720, LOUVERS + 40, -330, 330, EXIT_Z - 40, EXIT_Z)
p.block('Far', 19740, LOUVERS, -306, 306, EXIT_Z - 80, EXIT_Z - 39, collide=False)
for s in (-1, 1):
    p.rail('Far/Rail', 19730, s * 321, LOUVERS, s * 321, EXIT_Z)
    p.rail('Far/Rail', 19729, s * 156, 19729, s * 312, EXIT_Z)
    p.add('Far', 'SM_Beam', 20040, s * 300, EXIT_Z - 43, yaw=90 * s, scale=(1.01, 1, 1))
p.block('Far', 19900, 19990, -60, 60, slope(60) - 40, EXIT_Z - 79)
p.block('Far', 19880, 20010, -78, 78, slope(60) - 40, TROUGH + 60)

# The window beside the stairs, view V5. Six shutters that the wind turns. It tears the three in the middle out, they fly off into the depth. A thick reveal, and then nothing solid for 600 m
V0, V1 = START + PANEL * WINDOW, START + PANEL * (WINDOW + 1)
SILL, HEAD = AXIS - kit.CORNER / 2, AXIS + kit.CORNER / 2
p.block('Window', V0 - 130, V0 - 6, -W - 1000, -W - 4, SILL - 160, HEAD + 160, collide=False)         # so long that one cannot look back along the shaft, there are other places
p.block('Window', V1 + 6, V1 + 130, -W - 340, -W - 4, SILL - 160, HEAD + 160, collide=False)
p.block('Window', V0 - 20, V1 + 20, -W - 300, -W - 4, HEAD + 6, HEAD + 130, collide=False)
p.block('Window', V0 - 20, V1 + 20, -W - 420, -W - 4, SILL - 130, SILL - 6, collide=False)
for i in range(9):                          # its outer edges are broken
    u, d = r_own.uniform(60, 240), r_own.uniform(20, 170)
    p.block('Window/Edge', V0 + 113 * i, V0 + 113 * i + 112, -W - 300 - d, -W - 290, HEAD + 14 + 3 * (i % 2), HEAD + u, collide=False)
    p.block('Window/Edge', V0 + 113 * i, V0 + 113 * i + 112, -W - 420 - 1.3 * d, -W - 410, SILL - 60 - u, SILL - 12 - 3 * (i % 2), collide=False)
    z = SILL + 166 * i
    p.block('Window/Edge', V1 + 10 + 3 * (i % 2), V1 + 100, -W - 340 - 1.6 * d, -W - 330, z, z + 165, collide=False)
for x0, x1 in ((V0 + 31, V0 + 41), (V1 - 41, V1 - 31)):                              # what the axes of the shutters lie in
    p.block('Window/Frame', x0, x1, -W - 60, -W + 2, SILL + 2, HEAD - 2, collide=False)
rattle = p.spawn(unreal.StratumMover, 'Fans_Rattle', f'{p.tag}/Mechanisms', V0, -W, 0)                # in the wind they tremble a little
p.put(rattle, end_offset=unreal.Vector(0.6, -1.7, 0.7), speed=45.0, cycle_pause=0.03, cycle_ramp=0.04, powered=False, **RAW)
SLATS, TORN_OUT = [], []
for i, angle in enumerate((68, 88, 800, 800, 800, 91)):     # one of them got stuck. Those that fly turn over and over
    a = turner(f'Fans_Shutter_{i}', 'SM_Fans_Shutter', (V0 + 42.5, -W - 30, SILL + (HEAD - SILL) * (i + 0.5) / 6), frame((0.0, 0.0, 1.0), (1.0, 0.0, 0.0)), (0, angle), 38, 1.1, False,
               start_sound='Structure_Groan_5' if i == 0 else 'Creak_2' if i == 3 else 'None', stop_sound='Blinds_Clack', sound_radius=9000.0)
    if angle < 360:
        p.attach(a, rattle)
    else:                                   # steep enough that the sill hides where it ends, and flat enough to clear the shutters below
        m = p.spawn(unreal.StratumMover, f'Fans_Shutter_Flies_{i}', f'{p.tag}/Mechanisms', V0 + 42.5, -W - 30, SILL + (HEAD - SILL) * (i + 0.5) / 6)
        p.put(m, end_offset=unreal.Vector(-1500 + 900 * i, -46000, -35000), speed=2600.0, acceleration=800.0, hide_at_end=True, **{**RAW, 'start_sound': 'Creak_3' if i == 3 else 'Creak_1', 'sound_radius': 9000.0})
        p.attach(a, m)
        TORN_OUT.append(m.get_actor_label())
    SLATS.append(a.get_actor_label())

M = 100.0                                   # meters from here on. The player looks along -Y
FAR_FOOT = -620


def far(group, name, x, y, z, yaw=0.0, pitch=0.0, roll=0.0, scale=(1, 1, 1)):
    p.add(f'Far/{group}', f'SM_Fans_Far_{name}', x * M, y * M, z * M, yaw=yaw, pitch=pitch, roll=roll, scale=scale)


def from_map(x, y, z):
    """From meters of the map to those of this place."""
    o = strata.PLACES['fans']['at']
    return o[1] - y, x - o[0], z - o[2]


# The wall that grows, 600 m away: courses of blocks, 40 m long each. What is there at the start ends a little below the eyes, so that one sees past it into the depth
WALL_AT, PLACED, CYCLE = from_map(*country.GROWING), 32, 33.0


def brick(x, y, z, sx, sy, sz):
    return x * M, y * M, z * M, sx / 80, sy / 80, sz / 50                        # SM_*_Far_Brick is 80 x 80 x 50 m


fresh, old = country.courses()
courses = [brick(-u, v, *rest) for u, v, *rest in fresh]          # the plan runs along +Y of the map, this place looks the other way
wall = p.spawn(unreal.StratumBuilder, 'Fans_Far_Wall', f'{p.tag}/Far', *(v * M for v in WALL_AT))
POSTS = ((-152, 92), (6, 104), (150, 88))
p.put(wall, block_mesh=p.mesh('SM_Fans_Far_Brick'), climber_mesh=p.mesh('SM_Fans_Far_Climber'), arm_mesh=p.mesh('SM_Fans_Far_Arm'), lamp_mesh=p.mesh('SM_LightStrip'),
      lamp=unreal.Transform(location=[-6700, 300, 12700], rotation=unreal.Rotator(), scale=[40, 5, 40]),
      blocks=[unreal.Transform(location=list(q[:3]), rotation=unreal.Rotator(), scale=list(q[3:])) for q in courses], posts=[unreal.Vector(x * M, y * M, -400 * M) for x, y in POSTS],
      cycle=CYCLE, placed_at_start=PLACED, clearance=3600.0, rest_reach=9500.0, machine_scale=0.45)
for x, y in POSTS:
    far('Posts', 'Block', WALL_AT[0] + x, WALL_AT[1] + y, 0, scale=(8, 8, 1300))
for u, v, z, *size in old:
    x, y, z, sx, sy, sz = brick(WALL_AT[0] - u, WALL_AT[1] + v, WALL_AT[2] + z, *size)
    p.add('Far/Wall', 'SM_Fans_Far_Brick', x, y, z, scale=(sx, sy, sz))

# What stands behind it is what is truly there: the horizon of `dawn` from below, and the two towers the first train passed. Straight ahead, over the wall, the one with the line of lamps.
# Until 2026-12-25 towers stood here that nobody saw from anywhere else
EYE = (V0 + V1) / 2 / M, 0.0
SEEN = 50, 3300                                             # degrees to both sides, and how far


def seen(x, y):
    return y < -330 and abs(math.degrees(math.atan2(x - EYE[0], -(y - EYE[1])))) < SEEN[0] and math.dist((x, y), EYE) < SEEN[1]


found, lights = country.shapes('lamps', 'lit')
for kind, *at, yaw, nod, roll, scale in [*country.load('dawn', 'far'), *found]:
    x, y, z = from_map(*at)
    if seen(x, y):
        far('Towers' if kind.startswith('Trunk') else 'Masses', kind, x, y, z, yaw + 90, nod, roll, scale)
for mesh, *at, yaw, scale in country.load('dawn', 'near'):         # the blocks whose roofs one walks past later, from their foot on
    x, y, z = from_map(*at)
    if seen(x, y) and mesh.startswith('SM_Dawn_Tower'):
        p.single(f'Fans_Far_Old_{mesh[-1]}_{round(x)}', mesh, x * M, y * M, z * M, yaw=yaw + 90, scale=(scale,) * 3, material='M_Fans_Far', folder='Far')        # in the light of this place
        for k in range(2):                                  # what it stands on: from the window one sees far below its foot
            far('Blocks', 'Trunk_B', x, y, FAR_FOOT - 60 + (z + 6 - FAR_FOOT + 60) * k / 2, yaw + 90 * k, scale=(0.36 * scale + 0.04 * k, 0.36 * scale + 0.04 * k, (z + 6 - FAR_FOOT + 60) / 800))
    elif seen(x, y) and mesh.startswith('SM_Dawn_Isle'):
        box = p.mesh(mesh).get_bounding_box()
        wide, deep, top = ((box.max.x - box.min.x) / M * scale, (box.max.y - box.min.y) / M * scale, box.max.z / M * scale)
        n = max(1, round((z + top - FAR_FOOT) / 44))
        for k in range(n):                                  # floor on floor, each a little further in or out
            in_, up = r_own.choice((0, 0, 3, 7)), (z + top - FAR_FOOT) / n
            far('Blocks', 'Brick', x, y, FAR_FOOT + up * k, yaw + 90, scale=((wide - in_) / 80, (deep - in_) / 80, up / 50))
for *at, yaw, wide, high, warm in lights:
    x, y, z = from_map(*at)
    if seen(x, y):
        p.add('Far/Lights', 'SM_LightStrip_Warm' if warm else 'SM_LightStrip', x * M, y * M, z * M, yaw=yaw + 90, scale=(20, wide / 4, high / 0.24))
a, b = (from_map(*q) for q in country.BRIDGE)                   # the first train went over it
for k in range(8):
    far('Lines', 'Block', a[0], a[1] + (b[1] - a[1]) * (k + 0.5) / 8, a[2] - 5, scale=(9, abs(b[1] - a[1]) / 8, 7))
# What moves out there, all of it in front of the bright gap above the wall: a block of 30 m on its way up, right behind the wall, and a lamp on the tower with the line of lamps
HOIST = WALL_AT[0] - 52, WALL_AT[1] - 44
far('Lines', 'Block', *HOIST, 120, scale=(1.3, 1.3, 760))
p.drifter('Fans_Far_Load', 'SM_Fans_Far_Brick', HOIST[0] * M, HOIST[1] * M, -20 * M, yaw=12, travel=(0, 0, 190 * M), speed=750.0, phase=0.15, scale=(0.36, 0.36, 0.34))
x, y, z = from_map(*country.LANDMARKS['lamps']['at'], -500)
p.drifter('Fans_Far_Lift', 'SM_LightStrip', (x - 60) * M, (y + 150) * M, z * M, 90, travel=(0, 0, 420 * M), speed=1900.0, phase=0.4, scale=(20, 2.4, 16))
for label, at, size, color, more in (
        ('Glow', (210, -2050, 40), (1200, 420, 560), (0.080, 0.182, 0.178), {}),
        ('Above', (330, -1300, 560), (520, 420, 190), (0.070, 0.165, 0.160), {}),
        ('Veil', (150, -1230, 60), (620, 190, 480), (0.044, 0.108, 0.106), {}),
        ('Air', (170, -790, 90), (560, 110, 400), (0.021, 0.053, 0.052), {}),          # behind the wall that grows: from tower to tower everything gets paler
        ('Depth', (260, -900, -590), (620, 420, 170), (0.050, 0.125, 0.125), {}),
        ('Mist', (150, -760, -330), (520, 260, 70), (0.026, 0.064, 0.064), dict(noise=0.45, size=3.0))):
    p.haze(f'Fans_Far_{label}', *(v * M for v in at), *(v * M for v in size), color, **more)
# What comes in from out there. It rises with the shutters, the lowest one turns first
glow = p.spot('Fans_Light_Window', (V0 + V1) / 2, -W - 2100, 1500 - 2400, ((V0 + V1) / 2 - 40, 0, 60 - 2400), 6500, 5600, 14, 5, False, TEAL)
m = p.spawn(unreal.StratumMover, 'Fans_Dawn', f'{p.tag}/Mechanisms', (V0 + V1) / 2, -W - 2100, 1500 - 2400)
p.put(m, end_offset=unreal.Vector(0, 0, 2400), speed=420.0, acceleration=160.0, **RAW)
p.attach(glow, m)

# --- 9. The louvers and the exit ------------------------------------------------------------------------------------------------------------

BOX = 20860                                 # the wall behind the slats
for i, z in enumerate(range(-1380, 1400, 116)):
    half = min(W, (kit.CORNER - abs(z - AXIS)) / math.tan(math.radians(30))) + 14
    if half < 60:
        continue
    parts = [(-half, half)] if z < EXIT_Z - 130 or z > EXIT_Z + 420 else [(-half, -226), (226, half)]
    for y0, y1 in parts:
        p.add('Louvers', 'SM_Block', LOUVERS + 66, (y0 + y1) / 2, z, pitch=36, scale=(1.3, (y1 - y0) / 100, 0.07), collide=True)
for y in (-1000, -520, 520, 1000):
    h = (kit.CORNER - abs(y) * math.tan(math.radians(30)))
    p.block('Louvers/Posts', LOUVERS + 8, LOUVERS + 122, y - 11, y + 11, AXIS - h, AXIS + h)
for y0, y1, z0, z1 in ((-1400, -140, -1560, 1500), (140, 1400, -1560, 1500), (-140, 140, -1560, EXIT_Z), (-140, 140, EXIT_Z + 280, 1500)):
    p.block('Exit/Back', BOX, BOX + 60, y0, y1, z0, z1)
for y in (-1130, -760, -380, 380, 760, 1130):           # what glows behind them
    for z in range(-900, 1000, 460):
        if abs(y) / math.sqrt(3) + abs(z - AXIS + 100) < 1330:
            p.add('Light/Louvers', 'SM_LightStrip', BOX - 8, y, z, yaw=180, roll=90, scale=(1, 0.95, 1.6))

p.block('Exit', LOUVERS + 20, BOX, -230, 230, EXIT_Z - 60, EXIT_Z)
p.block('Exit', BOX + 60, 21000, -230, 230, EXIT_Z - 60, EXIT_Z)
for s in (-1, 1):
    p.block('Exit', LOUVERS + 20, 21000, *sorted((s * 140, s * 224)), EXIT_Z - 0.6, EXIT_Z + 560)
    for x in (LOUVERS + 40, 20590, 20740):
        p.block('Exit/Ribs', x, x + 26, *sorted((s * 120, s * 142)), EXIT_Z - 0.8, EXIT_Z + 262)
p.block('Exit', LOUVERS + 20, 20925, -224, 224, EXIT_Z + 280, EXIT_Z + 370)
for x in (LOUVERS + 40, 20590, 20740):
    p.block('Exit/Ribs', x + 0.6, x + 25.4, -141, 141, EXIT_Z + 260, EXIT_Z + 282)
DOOR = 20962
for x0, x1 in ((DOOR - 41, DOOR - 19), (DOOR + 19, DOOR + 38)):                     # the door goes up between these
    for s in (-1, 1):
        p.block('Exit/Slot', x0, x1, *sorted((s * 120, s * 142)), EXIT_Z, EXIT_Z + 262)
    p.block('Exit/Slot', x0, x1, -142, 142, EXIT_Z + 260, EXIT_Z + 560)
p.block('Exit/Slot', DOOR - 41, DOOR + 38, -224, 224, EXIT_Z + 558, EXIT_Z + 600)
p.add('Exit/Sill', 'SM_Bar', 21010, 0, EXIT_Z + 0.2, scale=(0.5, 2.38, 0.012))       # over the line where the floor of `seam` begins
p.door('Fans_Door', DOOR, 0, EXIT_Z, 0, areas=['fans', 'seam'], stays=True)

# --- 10. What the wind moves ---------------------------------------------------------------------------------------------------------------------

# Flaps: closed they hang behind what they close, the wind lifts them. X of the mesh hangs down, a growing yaw swings it along +X
HANGS = frame((0.0, 0.0, -1.0), (0.0, -1.0, 0.0))
SMALL = 0.583
turner('Fans_Flap_3', 'SM_Fans_Flap', (FAR + 16, 0, AXIS + kit.FLAP_HINGE), HANGS, (0, 88), 34, 1.6, start_sound='Structure_Groan_4', stop_sound='Door_Stop', sound_radius=5000.0)
for n, f in ((1, F1), (2, F2)):
    turner(f'Fans_Flap_{n}', 'SM_Fans_Flap', (f + PIPE + 11, 0, TROUGH + 105 + kit.FLAP_HINGE * SMALL), HANGS, (0, 88), 34, 1.6, scale=SMALL,
           start_sound='Structure_Groan_2', stop_sound='Door_Stop', sound_radius=4000.0)
    p.block('Trough/Hinges', f + PIPE - 24, f + PIPE + 21, -70, 70, TROUGH + 105 + kit.FLAP_HINGE * SMALL + 9, TROUGH + 105 + kit.FLAP_HINGE * SMALL + 26, collide=False)
p.block('Far/Hinge', FAR - 14, FAR + 26, -104, 104, AXIS + kit.FLAP_HINGE + 14, AXIS + kit.FLAP_HINGE + 34, collide=False)


ARMS = []


def swings(label, x, y, z, angle, speed=30, ramp=2.5):
    """Something that hangs from here and is blown along +X."""
    a = turner(label, None, (x, y, z), HANGS, (0, angle), speed, ramp, False)
    ARMS.append(a)
    return a


# Somebody tied strips of cloth to the railings and waited for them to move
CLOTH = []
for i, (x, y, z, angle) in enumerate(((MX1 - 9, 158, 108, 82), (MX1 - 9, 236, 108, 78), (MX1 - 110, BAY[1] + 9, 108, 80), (15702, 92, -69 + 108, 84), (MOUTH - 60, -92, LOW + 10 + 107, 85),
                                      (18250, 211, LOW + 109, 84), (F2 + 631, -300, 108, 80))):
    x, y, z, along, size = rope(x, y, z)
    p.add('Things/Knots', 'SM_Fans_Knot', x, y, z, yaw=along, scale=(size, size, size))
    z -= kit.KNOT * size
    arm = swings(f'Fans_Cloth_{i}', x, y, z, angle)
    strip = p.drifter(f'Fans_Strip_{i}', 'SM_Fans_Streamer', x, y, z, turn=r.uniform(330, 470) * (-1) ** i, rotation=frame((1.0, 0.0, 0.0), (0.0, 0.0, -1.0)), scale=(0.9, 0.9, 0.8 * r.uniform(0.5, 0.6)))
    p.put(strip, powered=False, start_time=5.0)
    p.attach(strip, arm)
    CLOTH.append((i, 7.5 + 0.4 * i if x > 12000 else 12.0))

# A mast with two chains, right beside the way to the fan
p.block('Mast', 15232, 15250, 233, 251, -1, 372, collide=False)
p.block('Mast', 15226, 15470, 236, 248, 356, 370, collide=False)
p.turned('Mast', 15296, 242, 334, 128, 8, 8, 0, 38, collide=False)
CHAINS = []
for i, (x, links, angle) in enumerate(((15372, 2, 15), (15452, 3, 18))):
    arm = swings(f'Fans_Chain_{i}', x, 242, 356, angle, 7, 2.0)
    for k in range(links):
        a = p.single(f'Fans_Chain_{i}_{k}', 'SM_Chain', x, 242, 356 - 100 * (k + 1), yaw=30 * i)
        p.attach(a, arm)
    CHAINS.append((L(f'Fans_Chain_{i}'), ACT.MOVE_TO_END, 7.0 + 0.8 * i))

# Dust that lay on the blades, on the ceiling and in the joints for a long time. It comes down in front of the fan in the first seconds
DUST = []
for i, (x, y, z) in enumerate(((16560, 340, -500), (16600, -430, -700), (16480, -60, -350), (17350, 420, -600))):
    m = p.mover(f'Fans_Dust_{i}', 'SM_Dust', x, y, 1500, (0, 0, z - 1500), 480 + 45 * i, sounds=None, scale=(1.6, 1.8, 3.0), acceleration=430.0, hide_at_end=True,
                start_sound='Dust_Fall' if i in (0, 3) else 'None', loop_sound='None', stop_sound='None', sound_radius=8000.0)
    p.attach(p.single(f'Fans_Dust_{i}_0', 'SM_Steam', x + 40, y - 60, 1400, scale=(1.8, 1.8, 2.4)), m)
    DUST.append((L(f'Fans_Dust_{i}'), ACT.MOVE_TO_END, 1.0 + 0.6 * i))
for i, (x, y, rx, ry, rz, start) in enumerate(((16330, -260, 150, 560, 380, 0.7), (16480, 420, 170, 480, 460, 1.2), (16240, 60, 130, 700, 300, 2.0))):         # whole sheets of it, lit from behind
    m = p.spawn(unreal.StratumMover, f'Fans_Sheet_{i}', f'{p.tag}/Mechanisms', x, y, 2050)
    p.put(m, end_offset=unreal.Vector(0, 0, -3900), speed=820.0, acceleration=560.0, hide_at_end=True, **RAW)
    p.attach(p.haze(f'Fans_Sheet_{i}', x, y, 2050, rx, ry, rz, (0.050, 0.098, 0.092), top=0.5, noise=0.6, size=5.0), m)            # it waits above the roof, out of sight
    DUST.append((L(f'Fans_Sheet_{i}'), ACT.MOVE_TO_END, start))
# What the first blade shakes off when it arrives at the ledge. It waits below the shaft, is there in a single frame, falls and is gone
here = switch('Fans_Dust_Ledge', (F1 - PIER - 20, -760, -3300), (0, 0, 3000))
m = p.mover('Fans_Dust_Ledge_Falls', 'SM_Steam', F1 - PIER - 20, -760, -3300, (0, 0, -520), 170, sounds=None, scale=(1.3, 2.6, 1.2), acceleration=110.0, hide_at_end=True,
            start_sound='Dust_Fall', loop_sound='None', stop_sound='None', sound_radius=6000.0)
p.attach(m, here)
ARRIVES = 7.7                               # when it is there, after the lever

# A tarpaulin on a pole that hangs from the roof. In the wind it lies flat and shakes
TARP = 15850, -440, 338
for y in (TARP[1] - 118, TARP[1] + 118):
    p.block('Tarp', TARP[0] - 2, TARP[0] + 2, y - 2, y + 2, TARP[2], roof(abs(y)) + 14, collide=False)
swings('Fans_Tarp', *TARP, 79, 38, 1.6)
sheet = p.drifter('Fans_Tarp_Cloth', 'SM_Fans_Tarp', *TARP, travel=(7, 0, 0), speed=95)
p.put(sheet, powered=False, start_time=3.0)
p.attach(sheet, next(a for a in ARMS if a.get_actor_label() == 'Fans_Tarp'))

# The lamp above the platform hangs on a long cable. With the wind it begins to swing, and its light with it
HANGS_AT = 15090, -150, 322
sway = p.mover('Fans_Lamp_Sway', 'SM_Block', *HANGS_AT, (88, 21, 5), 105, sounds=None, scale=(1.7, 0.30, 0.07), cycle_pause=0.05, cycle_ramp=0.75, powered=False,
               start_sound='None', loop_sound='None', stop_sound='None')
leaf = sway.get_editor_property('moving_mesh')
leaf.set_collision_profile_name('NoCollision')
leaf.set_editor_property('cast_shadow', False)
p.attach(p.single('Fans_Lamp_Cable', 'SM_Cable', HANGS_AT[0], HANGS_AT[1], HANGS_AT[2], pitch=90, scale=((roof(150) - HANGS_AT[2] + 20) / 1000, 0.7, 0.7)), sway)
p.attach(p.single('Fans_Lamp_Strip', 'SM_LightStrip_Warm', HANGS_AT[0], HANGS_AT[1], HANGS_AT[2] - 7, yaw=90, pitch=90, scale=(0.7, 0.38, 0.9)), sway)
p.attach(p.lamp('Fans_Light_Middle', HANGS_AT[0], HANGS_AT[1], HANGS_AT[2] - 28, 21, 1900, strip=0, glow=170), sway)

# Motes in the moving air. They wait far below and are there from one frame to the next, they are too small to notice that
air = switch('Fans_Motes', (15000, 0, -3000), (0, 0, 3000))
for i, (x, y, z, k) in enumerate(((14900, 0, 120, 1.0), (15900, 0, 60, 1.0), (17000, 0, -20, 0.7), (18200, 0, 0, 1.0), (19700, 0, 480, 1.0), (13000, 0, -700, 1.2), (8000, 0, -1100, 1.2))):
    p.attach(p.single(f'Fans_Motes_{i}', 'SM_Dust', x, y, z - 3000, scale=(1.5 * k, 1.1 * k, 0.9 * k), data=(460, 0, 0, 0.35)), air)

for i, (x, y, z) in enumerate(((13300, 0, 60), (14700, 120, -140))):              # and streaks: drops that fall along the shaft, through the ring
    p.attach(p.single(f'Fans_Streaks_{i}', 'SM_Drops', x, y, z - 3000, pitch=90, scale=(3.0, 3.4, 1.0), data=(0, 0, 0, 1.2)), air)

# Without a body: how strong the wind is. The sounds follow it
breath = p.spawn(unreal.StratumMover, 'Fans_Air', f'{p.tag}/Mechanisms', 15000, 0, 300)
p.put(breath, end_offset=unreal.Vector(0, 0, 160), speed=10.0, **RAW)

p.light_row('Row_Fans', [(START + PANEL * (k + 0.34), s * (W - 10), 500, -90 * s) for s, k in ((1, 15), (-1, 14), (-1, 13), (1, 11), (1, 10), (1, 8), (1, 7), (1, 6), (1, 5), (-1, 3), (-1, 2), (1, 1), (1, 0))],
            cold=True, length=190, high=1.0, interval=1.5, thud=True)

# --- 11. Levers ------------------------------------------------------------------------------------------------------------------------------------

# Whoever pulls it stands down in the trough, no blade reaches there
p.lever('Lever_Fan_1', FIRST, -67, TROUGH + 125, 180, [
    *pitch(STEP_1, ACT.MOVE_TO_END, 0.8, 0.15), (L('Fans_Step_1'), ACT.MOVE_TO_END, 1.0), (L('Fans_Bolt_1'), ACT.MOVE_TO_END, 9.0), (L('Fans_Jet_1'), ACT.POWER_ON, 9.1), (L('Fans_Dust_Ledge'), ACT.MOVE_TO_END, ARRIVES), (L('Fans_Dust_Ledge_Falls'), ACT.MOVE_TO_END, ARRIVES), *open_after(GATES_1, 11.4)])
# First the gates shut, then the bolts let go, then a blade turns to the right or to the left. 2B can call it back


def calls(side):
    end, gates = ('Right', RIGHT) if side > 0 else ('Left', LEFT)
    return [*shut((*LEFT, *RIGHT)), (L('Fans_Jet_2_Left'), ACT.POWER_ON, 0.4), (L('Fans_Jet_2_Right'), ACT.POWER_ON, 0.4), (L('Fans_Bolt_2_Left'), ACT.MOVE_TO_START, 0.3), (L('Fans_Bolt_2_Right'), ACT.MOVE_TO_START, 0.3),
            (L('Fans_Step_2'), ACT.MOVE_TO_END if side > 0 else ACT.MOVE_TO_START, 2.4), (L(f'Fans_Bolt_2_{end}'), ACT.MOVE_TO_END, 9.8), *open_after(gates, 12.0)]


p.lever('Lever_Fan_2A', 9570, W - 65, 125, -90, calls(1), once=False)
HUB_LEVER = F2 + 430, 185                   # beside the bearing
console('Hub_2/Console', *HUB_LEVER, 0, out=1)
p.lever('Lever_Fan_2B', *HUB_LEVER, 125, 0, calls(-1), back=calls(1))
SWAP = 2.4                                  # by then all bolts are down
p.lever('Lever_Wind', SWITCH[0], SWITCH[1], 125, 180, [
    *shut((*GATES_1, *LEFT, *RIGHT)), *((L(f'Fans_Bolt_{n}'), ACT.MOVE_TO_START, 0.2) for n in ('1', '2_Right', '2_Left')),
    *((L(f'Fans_Jet_{n}'), ACT.POWER_ON, 0.3) for n in ('2_Right', '2_Left')),
    *pitch(RUN_3, ACT.MOVE_TO_END, 0.8, 0.25), (L('Fans_Runs_3'), ACT.POWER_ON, 4.5), *DUST, *CHAINS,
    *((L(f'Fans_{what}_{n}'), ACT.MOVE_TO_END, SWAP) for n in (1, 2) for what in ('Run', 'Away')),
    *((L(name), ACT.POWER_OFF, SWAP) for name in (*LEFT, *RIGHT, 'Fans_Bolt_2_Right', 'Fans_Bolt_2_Left', 'Fans_Step_2')),      # so 2A and 2B are dead now, or their gates would open to a running fan
    (L('Fans_Air'), ACT.MOVE_TO_END, 5.0), (L('Fans_Motes'), ACT.MOVE_TO_END, 6.5), (L('Fans_Lamp_Sway'), ACT.POWER_ON, 5.5), (L('Fans_Tarp'), ACT.MOVE_TO_END, 5.8), (L('Fans_Tarp_Cloth'), ACT.POWER_ON, 6.0),
    *((L(f'Fans_Cloth_{i}'), ACT.MOVE_TO_END, t) for i, t in CLOTH), *((L(f'Fans_Strip_{i}'), ACT.POWER_ON, t - 0.5) for i, t in CLOTH),
    (L('Fans_Flap_3'), ACT.MOVE_TO_END, 11.0), (L('Row_Fans'), ACT.POWER_ON, 9.0), (L('Row_Thread_Fans'), ACT.POWER_ON, 7.5),
    *((L(name), ACT.MOVE_TO_END, SHUTTERS[0] + SHUTTERS[1] * i) for i, name in enumerate(SLATS)), (L('Fans_Rattle'), ACT.POWER_ON, SHUTTERS[0] + 8.0),
    *((L(name), ACT.MOVE_TO_END, SHUTTERS[0] + 4.4 + 0.9 * i) for i, name in enumerate(TORN_OUT[::-1])), (L('Fans_Dawn'), ACT.MOVE_TO_END, SHUTTERS[0]),
    (L('Fans_Grate_Left'), ACT.MOVE_TO_END, GRATE), (L('Fans_Grate_Right'), ACT.MOVE_TO_END, GRATE + 0.25), (L('Row_Fans_Back'), ACT.POWER_ON, GRATE + 1.0),
    *pitch(RUN_2, ACT.MOVE_TO_END, 9.5), (L('Fans_Runs_2'), ACT.POWER_ON, 12.5), (L('Fans_Flap_2'), ACT.MOVE_TO_END, 17.0),
    *pitch(RUN_1, ACT.MOVE_TO_END, 14.0), (L('Fans_Runs_1'), ACT.POWER_ON, 17.0), (L('Fans_Flap_1'), ACT.MOVE_TO_END, 21.0),
    (L('Flap_Drain'), ACT.MOVE_TO_END, WIND_FLAP), (L('Row_Drain_Back'), ACT.POWER_ON, WIND_FLAP + 1.5)])

# --- 12. Spheres, traces, light, sound ------------------------------------------------------------------------------------------------------------------

p.thread('Fans', 'Row_Thread_Fans', start=(F3, 1205, 480), interval=0.7)          # what the last fan is for: from here to the layer the line is live
for name, x in (('Sphere_Fans', 8850), ('Sphere_Axle', 15180)):
    p.block('Sockets/Back', x - 95, x + 95, W - 24, W + 20, -1, 262)
    p.block('Sockets/Back', x - 82, x + 82, W - 28, W + 20, 200, 274, collide=False)
for x, z in ((4860, 0), (12180, TOP)):
    p.block('Sockets/Back', x - 95, x + 95, -W - 20, -W + 24, z - 1, z + 262)
    p.block('Sockets/Back', x - 82, x + 82, -W - 20, -W + 28, z + 200, z + 274, collide=False)
p.block('Sockets/Back', WALLED - 20, WALLED + 24, 445, 635, -1, 262)
p.block('Sockets/Back', WALLED - 20, WALLED + 28, 458, 622, 200, 274, collide=False)
p.sphere('Sphere_Shaft', WALLED + 24, 540, 0, 0, view=50, reach=1250)          # right behind the door, before the first gap
p.sphere('Sphere_Blade', 4860, -W + 24, 0, 90, view=32, reach=1250)            # after the broken steps, before the first blade
p.sphere('Sphere_Fans', 8850, W - 24, 0, -90, view=-28, later=[(L('Lever_Fan_2A'), 0)])
p.sphere('Sphere_Hood', 12180, -W + 24, TOP, 90, view=0, reach=1250)           # behind the second wheel and up the stair, before the crossing
p.sphere('Sphere_Axle', 15180, W - 28, 0, -90, view=-100)

p.rows('Things', rp.thing('SM_Cart', 4560, -112, TROUGH, 6))                    # its shafts point at the flap

p.ceiling_lamp('Tunnel', 128, 0, 200, 0, 7, 900, 130, trail=True, reach=600)
p.post_lamp('Balcony', 905, -150, 0, 0, 13, 1500, 235, trail=True, reach=900)
p.wall_lamp('Right_A', 2150, W - 5, 290, -90, 14, 1700, 170, trail=True, reach=1100)
p.wall_lamp('Landing', 3480, W - 5, -250, -90, 12, 1500, 150, trail=True, reach=1100)
p.post_lamp('Foot', 2170, 690, -1000, 0, 13, 1500, 230, trail=True, reach=1100)
p.post_lamp('Lever_1', FIRST + 100, -150, TROUGH, 0, 9.9, 2100, 250, glow=160, color=COLD)
p.wall_lamp('Ladder', 2480, -W + 5, -70, 90, 14, 1700, 160, trail=True, reach=1100)
p.wall_lamp('Left_B', 4860, -W + 5, 290, 90, light=False, length=150, trail=True, reach=1200)
p.block('Pier_1/Lamp', F1 - PIER - 34, F1 - PIER - 14, -1030, -930, -76, -39, collide=False)         # below the end of the ledge, it shines along the blade that is the bridge
p.add('Light', 'SM_LightStrip', F1 - PIER - 11, -980, -62, scale=(1, 0.22, 0.8))
p.spot('Fans_Light_Blade', F1 - PIER - 6, -1030, -92, (F1 + 40, -520, -30), 260, 1500, 62, 12, False, COLD)
p.post_lamp('Hub_1', F1 + 770, 480, 0, 0, 13, 1500, 230, trail=True, reach=1100)
p.wall_lamp('Niche', N1 - 40, -1500, 330, 180, 26, 1350, 90, color=COLD)            # beside the blade, so that its edges and its curve show
p.haze('Fans_Niche', (N0 + N1) / 2 + 160, BACK + 130, 60, 420, 100, 330, (0.027, 0.034, 0.027), noise=0.3)
p.post_lamp('Junction', 9266, -205, 0, 0, 13, 1500, 230, trail=True, reach=1100)
p.wall_lamp('Lever_2A', 9570, W - 5, 300, -90, 9.9, 2000, 180, glow=170, color=COLD)
p.post_lamp('Hub_2', F2 + 596, 200, 0, 0, 18, 1700, 235, glow=130, trail=True, reach=1100)
p.wall_lamp('Pier_2', 9960, -W + 5, 290, 90, 14, 1700, 160, trail=True, reach=1300)
p.wall_lamp('Blades_2', 9300, -W + 5, 560, 90, 38, 2700, 190, color=COLD)                       # along the second fan: without it its blades were black in front of black
p.wall_lamp('Left_C', 11130, -W + 5, 290, 90, 13, 1600, 160, trail=True, reach=1300)
p.wall_lamp('High_Left', 12420, -W + 5, 640, 90, 12, 1600, 160, trail=True, reach=1300)
p.wall_lamp('High_Right', 13420, W - 5, 640, -90, 14, 1700, 160, trail=True, reach=1300)
p.wall_lamp('Right_C', 14950, W - 5, 300, -90, 14, 1700, 160, trail=True, reach=1300)
p.ceiling_lamp('Axle', F3 + 75, 0, AXIS + 130, 90, 6.8, 1400, 100, gap=16, color=COLD)               # warm in the middle of the third fan: there it goes on
p.turned('Light/Posts', 18740, -186, LOW + 275, 9, 9, 275, 0, collide=False)          # only its glow, the light comes through the window
p.on_trail('Way_Down', 'SM_Lamp_Trail', (18740, -186, LOW + 260), (18770, -186, LOW + 260), 0, 900, scale=(1, 0.35, 0.6), reach=1300)
p.ceiling_lamp('Exit', 20680, 0, EXIT_Z + 200, 0, 7, 900, 130, trail=True, reach=800)
for x, y, z, out, dead in ((1100, -W + 5, -480 + 90, 90, True), (3130, -W + 5, 270, 90, True), (4100, W - 5, 270, -90, True), (6170, W - 5, -330, -90, False), (7200, W - 5, 270, -90, True),
                           (6760, -W + 5, 270, 90, True), (9200, -W + 5, -330, 90, True), (12260, W - 5, -330, -90, False), (13290, -W + 5, -330, 90, True), (15310, -W + 5, 270, 90, True),
                           (16300, W - 5, 270, -90, True), (18360, -W + 5, -330, 90, True), (19380, W - 5, 270, -90, True)):
    p.wall_lamp('', x, y, z, out, light=False, dead=dead, length=170, color=COLD)

# Cold light from above behind the first two fans, so that they stand black before it, and the one light with shadows: it shines through the third one
for name, x, target in (('B', 6700, (8700, 500, -900)), ('C', 11900, (13900, -300, -900))):
    p.block('Light/Tops', x - 130, x + 130, -120, 120, 1168, 1186, collide=False)
    for y in (-96, 96):
        p.block('Light/Tops', x - 6, x + 6, y - 6, y + 6, 1180, roof(y) + 14, collide=False)
    p.add('Light', 'SM_LightStrip', x, 0, 1160, pitch=90, scale=(1, 0.5, 5))
    p.spot(p.name_of(f'Light_{name}'), x, 0, 1130, target, 1500, 5200, 52, 10, False, ASH)
GLARE = 20270, 0, 965
p.block('Glare', GLARE[0] + 24, LOUVERS + 90, -40, 40, GLARE[2] - 16, GLARE[2] + 16, collide=False)
p.block('Glare', GLARE[0] + 14, GLARE[0] + 40, -150, 150, GLARE[2] - 70, GLARE[2] + 70, collide=False)
for y in (-100, 0, 100):
    p.add('Light', 'SM_LightStrip', GLARE[0] + 7, y, GLARE[2], yaw=180, roll=90, scale=(1, 0.3, 3.2))
p.spot('Fans_Light_Shadows', *GLARE, (15000, 0, -250), 5600, 9500, 25, 8, True, TEAL)
p.haze('Fans_Louvers_Right', 20660, 790, -40, 170, 520, 980, (0.045, 0.150, 0.150), noise=0.3)
p.haze('Fans_Louvers_Left', 20660, -790, -40, 170, 520, 980, (0.045, 0.150, 0.150), noise=0.3)
p.haze('Fans_Louvers_Low', 20660, 0, -650, 170, 760, 640, (0.040, 0.135, 0.135), noise=0.3)
p.haze('Fans_Air_B', 7300, 0, 720, 1300, 950, 440, (0.044, 0.056, 0.043), noise=0.6, size=5.0)          # dust that hangs in the light
p.haze('Fans_Air_B_Low', 7600, 0, -850, 1500, 700, 420, (0.035, 0.045, 0.035), noise=0.5)
p.haze('Fans_Air_C', 12300, 200, -560, 1400, 700, 420, (0.037, 0.047, 0.036), noise=0.6, size=5.0)
p.haze('Fans_Air_D', 18500, 0, 760, 900, 850, 420, (0.026, 0.080, 0.080), noise=0.35)
p.haze('Fans_Air_D_Low', 18500, 0, -760, 900, 750, 400, (0.024, 0.072, 0.072), noise=0.35)

for i, (x, y, z, k) in enumerate(((7650, 260, 60, 1.0), (8750, 420, 20, 1.0), (12600, -120, 40, 1.1))):         # and single grains of it, where the two cold lights are
    p.single(f'Fans_Still_Dust_{i}', 'SM_Dust', x, y, z, yaw=70 * i, scale=(1.7 * k, 1.7 * k, 1.3 * k), folder='Effects')

p.sound('Fans_Still_A', 'Cavern_Loop', 2600, 0, -500, 0.4, 5000, 0.75)
p.sound('Fans_Still_C', 'Cavern_Loop', 13000, 0, -300, 0.4, 5000, 0.7)
p.sound('Fans_Outside', 'Wind_Open_Loop', 20500, 0, 200, 0.45, 5500, 0.7)
p.link(p.sound('Fans_Through_Axle', 'Wind_Loop', FAR + 60, 0, -100, 0.6, 3000, 0.8, closed_volume=0.25), door=L('Fans_Air'))
p.link(p.sound('Fans_Wind_C', 'Wind_Strong_Loop', 15200, 0, 400, 0.95, 6500, 0.9, closed_volume=0.0), door=L('Fans_Air'))
p.link(p.sound('Fans_Wind_D', 'Wind_Strong_Loop', 18700, 0, 300, 0.9, 5000, 1.05, closed_volume=0.0), door=L('Fans_Air'))
p.link(p.sound('Fans_Wind_B', 'Wind_Strong_Loop', 7800, 0, -700, 0.7, 6000, 0.8, closed_volume=0.0), door=L('Fans_Air'))
p.link(p.sound('Fans_Wind_A', 'Wind_Open_Loop', 3000, 0, -600, 0.7, 5500, 0.9, closed_volume=0.0), door=L('Fans_Air'))

# --- 13. Zones ---------------------------------------------------------------------------------------------------------------------------------------------

p.here(-60, 5099, -1400, 1400, -1700, 1560, 'fans first')
p.here(5100, 10299, -2000, 1400, -1700, 1560, 'fans second')
p.here(10300, 14500, -1400, 1400, -1700, 1560, 'fans crossing')
p.here(14501, 17640, -1400, 1400, -1700, 1560, 'fans wind')
p.here(17641, 21400, -1400, 1400, -1700, 1560, 'fans exit')
p.mood('Shaft', 480, F3, -2000, 1400, -1700, 1560, fog_z=-900, **STALE)
p.mood('Last', F3 + 1, 20910, -2000, 1400, -1700, 1560, fog_z=-900)
p.mood('Entry', -60, 479, -240, 240, -100, 400, priority=1, blend=2.0, fog_density=0.003, **{**STALE, 'fog_glow': (0.019, 0.024, 0.019)})
p.mood('Exit', 20440, 21060, -240, 240, EXIT_Z - 80, EXIT_Z + 420, priority=1, blend=2.0, fog_density=0.003)


def fall(name, x0, x1, y0, y1, z0, z1, back, yaw):
    return p.fall_zone(f'Fall_Fans_{name}', x0, x1, y0, y1, z0, z1, back, yaw)


DEEP = -1650
fall('Balcony', 600, 1100, -1300, 1300, DEEP, -20, (820, 60, 0), 40)
fall('Gap', 1101, 2620, -300, 1300, DEEP, -20, (1330, 1110, 0), 0)
fall('Stairs', 2621, 4700, -300, 1300, DEEP, -20, (3470, 960, -500), 200)
fall('Steps', 1101, 4700, -1300, -301, DEEP, -20, (2450, -1140, -400), 0)
fall('Blade_1', 4701, 5420, -1300, 1300, DEEP, -20, (4830, -1010, 0), 40)
fall('Hub_1', 5421, 6060, -1300, 1300, DEEP, -20, (5880, 250, 0), -30)
fall('Casing', 6061, 7560, -1300, 1300, DEEP, -20, (7060, 0, 0), 0)
fall('Casing_Far', 7561, 8980, -1300, 1300, DEEP, -20, (7760, 0, 0), 0)
fall('Right_B', 8981, 10110, -690, 1300, DEEP, -20, (9450, 1110, 0), -30)
fall('Left_Pier', 9700, 10110, -1300, -691, DEEP, -20, (9980, -1010, 0), 60)
fall('Blade_2_Right', 10111, 10640, 0, 1300, DEEP, -20, (9960, 1010, 0), -60)
fall('Blade_2_Left', 10111, 10640, -1300, -1, DEEP, -20, (10900, -330, 0), 180)
fall('Hub_2', 10641, 11060, -690, 1300, DEEP, -20, (10930, 250, 0), 180)
fall('Left_C', 10641, 12050, -1300, -691, DEEP, -20, (10900, -1110, 0), 0)
fall('Crossing_Left', 12051, 13990, -1300, HOP - 1, -450, TOP - 20, (12900, -1110, TOP), 45)
fall('Crossing_Right', 12700, 13990, HOP, 1300, -450, TOP - 20, (13450, 1110, TOP), 0)
fall('Stair_Right', 13991, 14690, 700, 1300, DEEP, TOP - 20, (13800, 1110, TOP), 0)
fall('Middle', 13991, 15340, -1300, 699, DEEP, -20, (14860, 60, 0), 0)
fall('Right_C', 14691, 15340, 700, 1300, DEEP, -20, (14860, 1110, 0), -60)
fall('Back', 11600, 13990, -690, 690, DEEP, -451, (14700, 0, 0), 180)
fall('Inlet', 15341, 17640, -1300, 1300, DEEP, -20, (15080, 0, 0), 0)
fall('Far', 17641, 20420, -1300, 1300, DEEP, EXIT_Z - 20, (17900, 0, LOW), 0)
p.ending('Ending_3', 19800, 20900, -330, 330, EXIT_Z - 40, EXIT_Z + 400, 'The air has begun to move.')

p.reflection('Fans_A', 2900, 0, -300, 3000)
p.reflection('Fans_B', 7700, 0, -200, 3000)
p.reflection('Fans_C', 13400, 0, -100, 3500)
p.reflection('Fans_Axle', F3, 0, -40, 800)
p.reflection('Fans_D', 19000, 0, 100, 2200)

# --- 14. The way, for the automatic player -------------------------------------------------------------------------------------------------------------------

RY = 1110                                   # where one walks on the ledges
p.go('walk', 250, 0, 0)
p.go('walk', 820, 40, 0)
p.go('shot', '01_Shaft', 0, -4)
p.go('walk', 800, 1060, 0)
p.go('expect', 'Sphere_Shaft')
p.go('walk', 1050, RY, 0)
p.go('jump', 1530, RY, 1880, RY, 0)
p.go('walk', 2460, FLIGHT[0], 0)
p.go('walk', 3340, FLIGHT[0], -500)
p.go('walk', 3440, 960, -500)
p.go('shot', '02_FanFromTheStairs', -30, 6)
p.go('walk', 3360, FLIGHT[1], -500)
p.go('walk', 2420, FLIGHT[1], -1000)
p.go('walk', 2200, 890, -1000)
p.go('walk', 2050, 900, slope(900))
p.go('walk', 2050, 500, slope(500))
p.go('walk', 2700, 110, TROUGH)
p.go('walk', 3300, -90, TROUGH)
p.go('use', 'Lever_Fan_1')
p.go('walk', 3300, 120, TROUGH)
p.go('sleep', 2.5)
p.go('shot', '03_FirstFanTurns', -4, 30)
p.go('turn', 'Fans_Step_1', 1)
p.go('wait', 'Fans_Gate_1_Pier', 1)
p.go('shot', '04_FirstBridge', -12, 32)
p.go('walk', 2900, -110, TROUGH)
p.go('walk', UP_X, -500, slope(500))
p.go('walk', UP_X, -880, slope(880))
p.go('climb', *LADDER, slope(930), -400, 90)
p.go('walk', UP_X + 30, -1150, -400)
p.go('walk', 2830, -1150, -362)
for a, b, z in ((2935, 3150, -270), (3270, 3490, -216), (3610, 3830, -162), (3950, 4170, -108), (4290, 4510, -54)):
    p.go('jump', a, -1150, b, -1150, z)
p.go('walk', 4605, -1150, -27)
p.go('walk', 4760, -1100, 0)
p.go('walk', 4920, -ON_PIER, 0)
p.go('expect', 'Sphere_Blade')
p.go('shot', '05_BladeAsBridge', 28, -16)
p.go('walk', F1 - 20, -ON_PIER, -8)
p.go('walk', F1 - 10, -ON_HUB - 20, 4)
p.go('walk', F1 + 260, -ON_HUB, 0)
p.go('walk', F1 + 640, -300, 0)
p.go('walk', F1 + 760, 0, 0)
p.go('shot', '06_Casing', 0, -6)
p.go('jump', GAP[0] - 30, 0, GAP[1] + 50, 0, 0)
p.go('walk', 8150, 0, 0)
p.go('shot', '07_SpareBlade', -86, 2)
p.go('walk', CROSS - 10, 0, 0)
p.go('walk', CROSS - 10, 1040, 0)
p.go('walk', 9030, RY, 0)
p.go('expect', 'Sphere_Fans')
p.go('walk', 9540, RY, 0)
p.go('use', 'Lever_Fan_2A')
p.go('sleep', 5.0)
p.go('shot', '08_SecondFanTurns', -52, 4)
p.go('turn', 'Fans_Step_2', 1)
p.go('wait', 'Fans_Gate_2_Right_Pier', 1)
p.go('walk', 9900, 1040, 0)
p.go('walk', 10120, ON_PIER, 0)
p.go('walk', F2 - 20, ON_PIER, -8)
p.go('walk', F2 - 10, ON_HUB + 20, 4)
p.go('walk', F2 + 260, ON_HUB, 0)
p.go('walk', F2 + 545, 320, 0)
p.go('walk', F2 + 535, HUB_LEVER[1], 0)
p.go('use', 'Lever_Fan_2B')
p.go('sleep', 5.0)
p.go('shot', '09_FromTheHub', 180, 10)
p.go('turn', 'Fans_Step_2', 0)
p.go('wait', 'Fans_Gate_2_Left_Pier', 1)
p.go('walk', F2 + 535, 0, 0)
p.go('walk', F2 + 520, -300, 0)
p.go('walk', F2 + 260, -ON_HUB, 0)
p.go('walk', F2 - 10, -ON_HUB - 20, 4)
p.go('walk', F2 - 20, -ON_PIER, -8)
p.go('walk', 10110, -ON_PIER, 0)
p.go('walk', 10080, -1190, 0)
p.go('shot', '10_Doorway', 0, 0)
p.go('walk', 10560, -1190, 0)
p.go('walk', 10900, -UP_Y, 0)
p.go('walk', 11160, -UP_Y, 0)
p.go('walk', 12060, -UP_Y, TOP)
p.go('walk', 12400, -UP_Y, TOP)
p.go('expect', 'Sphere_Hood')
p.go('walk', 13140, -UP_Y, TOP)
p.go('walk', OVER, -900, TOP)
p.go('walk', OVER, -300, TOP)
p.go('shot', '11_ThirdFan', 4, -12)
p.go('gone', 'Fans_Plate')
p.go('sleep', 1.5)
p.go('jump', OVER, -HOP - 30, OVER, HOP + 60, TOP)
p.go('walk', OVER, 1000, TOP)
p.go('walk', 13400, UP_Y, TOP)
p.go('walk', 13850, UP_Y, TOP)
p.go('walk', 14760, UP_Y, 0)
p.go('walk', OUT, RY, 0)
p.go('expect', 'Sphere_Axle')
p.go('walk', OUT, 200, 0)
p.go('walk', 15000, -40, 0)
p.go('walk', 15150, -200, 0)
p.go('walk', SWITCH[0] - 105, SWITCH[1], 0)
p.go('shot', '12_StillAir', 12, 4)
p.go('use', 'Lever_Wind')
p.go('sleep', 1.2)
p.go('shot', '13_DustFalls', 11, 6)
p.go('walk', 15140, -200, 0)
p.go('walk', 15060, -40, 0)
p.go('sleep', 8.0)
p.go('shot', '14_Wind', 0, 4)
p.go('turn', 'Fans_Grate_Left', 1)
p.go('sleep', 5.0)
p.go('shot', '14_GrateOpen', 180, -14)
p.go('turn', 'Fans_Flap_1', 1)
p.go('wait', 'Fans_Air', 1)
# The way back, down in the trough
def way_back(shots=()):
    """From the platform through the open grate, along the trough and up to the first landing."""
    p.go('walk', 14660, 0, 0)
    p.go('shot', shots[0] if shots else '15_LookingBack', 180, -10)
    for i, q in enumerate(((13700, 0, -500), (12560, 0, -1000), (11600, 60, TROUGH), (11250, 160, TROUGH), (10900, 60, TROUGH), (10000, 40, TROUGH), (9330, 160, TROUGH), (8950, 160, TROUGH), (8350, 130, TROUGH), (6450, 130, TROUGH),
                           (5830, 170, TROUGH), (5620, 40, TROUGH), (4860, 40, TROUGH), (4500, 90, TROUGH), (3250, 110, TROUGH), (2050, 500, slope(500)), (2050, 900, slope(900)), (2200, 890, -1000))):
        p.go('walk', *q)
        if shots and i == 2:
            p.go('shot', shots[1], 180, 2)


way_back()
p.go('place', 14800, 0, 0)
p.go('walk', 15240, 0, 0)
p.go('walk', 16300, 0, LOW + 9)
p.go('walk', F3 - 40, 0, LOW)
p.go('shot', '16_InTheAxle', 62, 4)
p.go('walk', FAR - 60, 0, LOW)
p.go('walk', 18300, 0, LOW)
p.go('shot', '17_FanFromBehind', 180, 6)
p.go('walk', 18760, 0, LOW)
p.go('walk', 19250, -60, LOW + 283)
p.go('shot', '17_WallThatGrows', -88, 1)
p.go('walk', 19790, 0, EXIT_Z)
p.go('shot', '18_Louvers', 180, -14)
p.go('shot', '18_WindowFromAbove', -128, -10)
p.go('walk', 20600, 0, EXIT_Z)
p.go('wait', 'Fans_Door', 1)
p.go('walk', 20990, 0, EXIT_Z)

# --- The test of the loop. It is beside the way, so it has a file of its own ----------------------------------------------------------------------------


def write_loop(name, sphere, lines):
    """Puts these lines into Tools/strata_loops.txt as the block `# loop <name>`. All others stay as they are, see place_spiral.py."""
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


main_route, p.route = p.route, []
p.go('part', OUT, 200, 0)
p.go('walk', 15000, -40, 0)
p.go('walk', 15150, -200, 0)
p.go('walk', SWITCH[0] - 105, SWITCH[1], 0)
p.go('use', 'Lever_Wind')
p.go('walk', 15150, -200, 0)
p.go('walk', 15060, -40, 0)
p.go('sleep', GRATE - 3)
p.go('turn', 'Fans_Grate_Left', 1)
p.go('turn', 'Fans_Grate_Right', 1)
way_back(('L5_1_LampsGoBack', 'L5_2_Trough'))
p.go('wait', 'Flap_Drain', 1)               # 200 m away. The rest of the loop is in place_drain.py
p.go('walk', 2420, FLIGHT[1], -1000)
p.go('walk', 3360, FLIGHT[1], -500)
p.go('walk', 3440, 960, -500)
p.go('walk', 3340, FLIGHT[0], -500)
p.go('walk', 2460, FLIGHT[0], 0)
p.go('walk', 2200, RY, 0)
p.go('jump', 1860, RY, 1510, RY, 0)
p.go('walk', 1050, RY, 0)
p.go('walk', 800, 1060, 0)
p.go('walk', 820, 40, 0)
p.go('shot', 'L5_3_Entrance', 0, -8)
p.go('walk', 100, 0, 0)
p.go('done')
write_loop('L5', 'Sphere_Axle', p.route)
p.route = main_route

p.bench('450_FansShaft', 820, 40, 165, 0, -4)
p.bench('451_FansCasing', F1 + 760, 0, 165, 0, -6)
p.bench('452_FansSecond', 9540, RY, 165, -52, 4)
p.bench('453_FansWind', 15060, -40, 165, 0, 4)
p.bench('454_FansBack', 14660, 0, 165, 180, -10)
p.bench('455_FansFar', 18300, 0, LOW + 165, 180, 6)
p.bench('456_FansWindow', 19250, -60, LOW + 283 + 165, -88, 1)
p.bench('457_FansTorn', OVER, -300, TOP + 165, 4, 14)
# --- A stream of air, only to look at ---------------------------------------------------------------------

p.stream('Fans_Stream', 2.7, ((16700, 0, 800), (12000, -350, 760), (7000, -450, 420), (900, 0, 500)), power=0.7, speed=6, color=(0.021, 0.028, 0.027))

RESULT = p.finish()
