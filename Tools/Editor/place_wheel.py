"""Stratum 2, the hall of the wheel: round, 60 m across, 80 m high, and in it a wheel of 46 m that stands still. The way leads down to its foundation, up again and through
its hollow axle. On the other side the player pushes it, and then the whole hall moves. Units are cm, own coordinates. The axis of the wheel runs along X.

  0       entrance (-X) and near ledge. A pier ends in front of the axle, the bridge between them lies far below. On the far side: Sphere_Hub, Crank_Wheel, first cabin
  -2500   foundation. Stairs down along -Y and up along +Y. The clamp that Lever_Weights pulls off, and Crank_Bridge
  1900    second ledge, once around the hall and past the opening of the long lift. There stands Lever_Wheel_Gate, and there somebody slept. Back through Wheel_Shortcut.
          Between 70 and 100 degrees it broke off. The way leads out through the wall at 60, along the outer side (place_outside.py), and back in at 143 through Door_Outside
  3800    top ledge and exit (+X), behind Wheel_Gate. This and 1900 are stops of the paternoster in the wall at -60 degrees

The paternoster is three lines with the same way and the same timetable: twelve cabins, and a chair and a lamp that ride in one of them. They get their power in the same moment
and keep their distance from then on, also in a loaded game.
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
importlib.reload(place_lib)
importlib.reload(rp)
from place_lib import ACT, CLIP, COLD, L, quiet

p = place_lib.Place('wheel', {'SM_Wall_In_25_Plain': [((-100, -27.2, 0), (0, 27.2, 100))]})        # so that no block ends in one plane with a cut edge of the wall
r = p.rng

# --- Numbers --------------------------------------------------------------------------------------------------------

MX, R, K = 3700, 3000, 1.2                  # middle and radius of the hall. The pieces are made for 25 m
LOW, TOP = -3600, 4400                      # floor of the hall, and where the dome begins
BASE, SECOND, HIGH = -2500, 1900, 3800      # foundation, second and top ledge. The other floors lie at 0
WALK = 2790                                 # radius on which one walks along the wall
AXIS = 150                                  # height of the middle of the wheel

TURN = 15.0                                 # degrees per second. The sound Wheel_Loop has the same 24 s per turn
GEAR = 96 / 8                               # pins of the rim to teeth of the pinion
PINION = 2437.5                             # y of its axis
STARTS = 7.0                                # s until the wheel is at full speed

BRIDGE0, BRIDGE1 = 1460, 3045               # x of both ends of the bridge
RISE = 2150                                 # how far it is raised

SPEED, PAUSE, RAMP = 120.0, 4.5, 1.4        # paternoster: 86 cm/s2, 9.3 s from stop to stop
SPACING, CABINS = 950, 12
OUT, COLUMN = 300, 250                      # its middle beyond the wall of the hall, and how far beside it the cabins go up and down
UP, DOWN = 4500, -700                       # corners of its way
LIFTED, GATE_SPEED = 284, 42.0              # the gate in front of the exit
FRONT = 466                                 # where the landings begin, 6 cm in front of the cabins

AMBER = (255, 150, 62)
GONE = 70, 100                              # this part of the second ledge is missing
OUTSIDE, BACK, EDGE = 4200, 5500, 500          # outer wall, and x of the ways out to it and back in. As in place_outside.py


def d(angle, reach=1.0, x=MX, y=0.0):
    return x + reach * math.cos(math.radians(angle)), y + reach * math.sin(math.radians(angle))


def big(rows):
    """Pieces of round_place.py for 25 m around 0, for this hall."""
    return [(n, MX + x * K, y * K, z, yaw, pitch, (s[0] * K, s[1] * K, s[2]), c) for n, x, y, z, yaw, pitch, s, c in rows]


def cable(group, a, b, thick=1.0):
    flat, n = math.dist(a[:2], b[:2]), max(1, math.ceil(math.dist(a, b) / 1500))        # short pieces, the mist is worked out per vertex
    for i in range(n):
        q = [a[k] + (b[k] - a[k]) * i / n for k in range(3)]
        p.add(group, 'SM_Cable', *q, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.atan2(b[2] - a[2], flat)), scale=(math.dist(a, b) / n / 1000, thick, thick))


def part(label, mesh, at, rotation, mover, scale=None, shadow=False):
    """Something that turns or drives with a mover."""
    a = p.spawn(unreal.StaticMeshActor, p.name_of(label), f'{p.tag}/Moving', *at, rotation=rotation, scale=scale)
    c = a.static_mesh_component
    c.set_static_mesh(p.mesh(mesh))
    quiet(c)
    if shadow:
        c.set_editor_property('cast_shadow', True)
    return p.attach(a, mover, 'mesh')


# --- 1. The hall ----------------------------------------------------------------------------------------------------

enter, frame_in = rp.door(25, 180, z=-LOW, base=LOW, width=200)
leave, frame_out = rp.door(25, 0, z=HIGH - LOW, base=LOW, width=200)
openings, frames = [enter, leave], frame_in + frame_out
for z in (0, SECOND, HIGH):                 # to the landings of the paternoster
    hole, frame = rp.door(25, -45, z=z - LOW, base=LOW, width=200)
    openings.append(hole)
    frames += frame
hole, frame = rp.door(25, 275, z=SECOND - LOW, base=LOW, width=200)         # the end of the second ledge, back to the landing
openings.append(hole)
frames += frame
openings += [(168.75, 175, 2450, 3470),                 # the rope
             (166.25, 226.25, 4100, 7600),              # the funnel of the long lift
             (-68.75, -51.25, 3540, 8000)]              # the cabins
openings.append((68.75, 75, -1504 - LOW, -1252 - LOW))                               # the niche at the stairs up
openings.append((-6.25, 6.25, 72 - LOW, 732 - LOW))                                 # the round window behind the hub, its lining fills the corners
ways = []                                   # angles of the doors to the outer wall and back
for a in (60, 143.5):
    hole, frame = rp.door(25, a, z=SECOND - LOW, base=LOW, width=200)
    openings.append(hole)
    frames += frame
    ways.append((hole[0] + hole[1]) / 2)
# One floor for every spot: the wall ends 5 cm below each door, and a sill of its own lies on it, see sill()
DOORS = {round(z - LOW, 1) for z in (0, SECOND, HIGH)}
openings = [(a, b, z0 - 5 if round(z0, 1) in DOORS else z0, z1) for a, b, z0, z1 in openings]
walls = rp.round_room(25, TOP - LOW, openings, z=LOW, floor=True, roof='dome', seed=7, style='iron')
p.rows('Hall/Walls', big(q for q in walls if q[6][2] > 0))      # with three doors above each other it also returns pieces turned upside down, which would close the middle one
p.rows('Hall/Frames', big(frames))


def sill(angle, z, out=3096):
    """The floor in a door of the round wall: a slab as deep as the wall between two iron edges, 1.2 cm above the ledge that ends at it. The corridor begins below its outer edge."""
    for a, b, wide, thick in ((3003, 3013, 272, 10), (3013, out - 10, 270, 46), (out - 10, out, 272, 10)):
        p.turned('Hall/Sills', *d(angle, (a + b) / 2), z + 1.2, b - a, wide, thick, angle)


for a, z in ((180, 0), (0, HIGH), (-45, 0), (-45, SECOND), (-45, HIGH), *((q, SECOND) for q in ways)):
    sill(a, z)
sill(275, SECOND, 3150)                     # there the corridor leaves at an angle


def funnel(a):
    return 160 < a % 360 < 232


def shaft(a):
    return 285 < a % 360 < 315


for i in range(8):                          # frame of the funnel
    a = 166.25 + 7.5 * (i + 0.5)
    e = 0.7 * (i % 2)
    p.turned('Hall/Funnel', *d(a, 3035), 505 + e, 230 + 2 * e, 414, 67 + e, a)     # 5 cm above the cut edge of the wall
    p.turned('Hall/Funnel', *d(a, 3035), 4062 + e, 230 + 2 * e, 414, 62 + e, a)
for a in (165.4, 227.1):
    p.turned('Hall/Funnel', *d(a, 3035), 4080, 240, 92, 3660, a)
LENS = 196.3                                # direction of the funnel. It ends straight, 3092 from the middle, and this closes the gap to the round wall


def collar(a0, a1, b0, b1, z0, z1, collide=True, group='Hall/Funnel'):
    """A block outside of the wall: `a` along the funnel from the middle of the hall, `b` across it."""
    ox, oy = rp.direction(LENS)
    a, b = (a0 + a1) / 2, (b0 + b1) / 2
    p.turned(group, MX + ox * a - oy * b, oy * a + ox * b, z1, a1 - a0, b1 - b0, z1 - z0, LENS, collide=collide)


for s in (-1, 1):
    collar(2640, 3125, *sorted((s * 1504, s * 1576)), 432, 4068)
for i in range(16):
    b0, b1 = -1576 + 197 * i, -1576 + 197 * (i + 1)
    inner = math.sqrt(3050 ** 2 - ((abs(b0) + abs(b1)) / 2) ** 2)
    for z0, z1 in ((431, 494), (4003, 4069)):
        collar(inner, 3125 + 0.7 * (i % 2), b0, b1, z0 + 0.7 * (i % 2), z1 + 0.7 * (i % 2))
for a in (-69.4, -50.75):                   # and of the opening with the cabins
    p.turned('Hall/Shaft', *d(a, 2972), 4430, 90, 44, 4530, a, collide=False)
p.turned('Hall/Shaft', *d(-60, 2965), 4452, 90, 1010, 50, -60, collide=False)
p.turned('Hall/Shaft', *d(-60, 2965), -56, 90, 1010, 50, -60, collide=False)
for z, skip in ((-3040, None), (1240, lambda a: funnel(a) or shaft(a)), (2980, lambda a: funnel(a) or shaft(a)), (4392, lambda a: shaft(a) or not 12 < a % 360 < 348)):
    p.ring_of_blocks('Hall/Hoops', MX, 0, z, 2945, 110, 64, 48, skip)
for a in (45, 135, 225, 315):
    p.add('Hall/Buttresses', 'SM_Buttress', *d(a, 2950), LOW, yaw=a + 180, collide=True)
for a, size, z0, z1 in ((98, 0.5, 700, 4300), (101, 0.3, 700, 4300), (152, 0.5, 700, 4300), (155.5, 0.35, 700, 4300), (262, 0.6, 700, 4300), (265.5, 0.3, 700, 4300), (32, 0.4, 700, 4300)):
    n = 4
    for i in range(n):
        p.add('Hall/Pipes', 'SM_Pipe', *d(a, 2950 - 40 * size), z0 + (z1 - z0) * i / n, yaw=a, scale=(size, size, (z1 - z0) / n / 1000), collide=True)
    for z in (z0 + 30, (z0 + z1) / 2, z1 - 20):
        p.turned('Hall/Pipes', *d(a, 2945), z, 150, 150 * size, 34, a, collide=False)
for i, a in enumerate((143, 188, 258)):     # dead cables from one wall to the other, high above everything
    cable('Hall/Cables', (*d(a, 3015), 4300 - 60 * i), (*d(a + 128, 3015), 4250 - 50 * i), 1.6 - 0.3 * i)

# Entrance. Beside it the channel with the rope
p.block('Entrance', 0, 3700 - 3090, -230, 230, -60, -0.6)
p.block('Entrance', 0, 640, -230, 230, 290, 390)
p.block('Entrance', 0, 640, -230, -130, -0.6, 290)
p.block('Entrance', 0, 640, 130, 300, -1210, 290)
p.block('Entrance/Rope', 0, 690, 600, 680, -1210, 290)
p.block('Entrance/Rope', 0, 690, 300, 600, -1210, -1150)
p.block('Entrance/Rope', 0, 690, 300, 600, 110, 200)
for x in (60, 330, 600):
    for y in (-118, 118):
        p.block('Entrance/Ribs', x - 14, x + 14, y - 13, y + 13, -0.6, 268, collide=False)
    p.block('Entrance/Ribs', x - 14.5, x + 14.5, -131, 131, 262, 291, collide=False)

# --- 2. Ledges and stairs along the wall ----------------------------------------------------------------------------


def ledge(z, first, last, gaps=()):
    p.rows('Ledges', big(rp.ring_ledge(25, z, first, last, gaps)))
    p.rows(CLIP, big(rp.ring_ledge_clip(25, z, first, last, gaps)))


def end(angle, z, inwards):
    """Railing at the end of a ledge. `inwards`: 1 if the ledge lies at larger angles."""
    p.rail('Ledges/Rail', *d(angle + 0.2 * inwards, 2646), *d(angle + 0.2 * inwards, 2950), z)


ledge(0, 135, 225, [(175, 185)])
ledge(0, -50, 85, [(-5, 5), (75, 80)])
ledge(SECOND, -50, GONE[0])
ledge(SECOND, GONE[1], 280)
ledge(HIGH, -50, 10)
for a, z, way in ((-50, 0, 1), (85, 0, -1), (-50, SECOND, 1), (280, SECOND, -1), (-50, HIGH, 1), (10, HIGH, -1)):
    end(a, z, way)

torn = random.Random(31)                    # the two ends where it broke off
for a, s in ((GONE[0], 1), (GONE[1], -1)):
    for i in range(7):                      # pieces that still hang on it
        q, long = 2632 + 53 * i, torn.uniform(50, 190) * (1.3 if i > 4 else 0.8)
        p.turned('Ledges/Torn', *d(a + s * math.degrees((long / 2 - 24) / q), q), SECOND - torn.uniform(1.5, 9) - long * 0.04, long, 51, torn.uniform(16, 34), a + 90, -s * torn.uniform(1, 9))
        for k in range(2):                  # iron out of them
            bar = torn.uniform(60, 150)
            p.turned('Ledges/Iron', *d(a + s * math.degrees((long + bar / 2 - 40) / q), q + torn.uniform(-20, 20)), SECOND - 16 - torn.uniform(0, 12), bar, 2.4, 2.4, a + 90 + torn.uniform(-14, 14),
                     -s * torn.uniform(-6, 34), collide=False)
    for h, long, down in ((110, 230, 34), (74, 170, 49), (38, 120, 61)):                # and its rail
        p.turned('Ledges/Iron', *d(a + s * math.degrees(long * 0.5 * math.cos(math.radians(down)) / 2646), 2640), SECOND + h - long * 0.5 * math.sin(math.radians(down)), long, 5, 5, a + 90, -s * down, collide=False)
for a in (75.5, 80, 84.5, 89, 94):          # corbels in the wall that carry nothing any more
    long = torn.uniform(40, 130)
    p.turned('Ledges/Torn', *d(a, 2995 - long / 2), SECOND - 44 - torn.uniform(0, 10), long, 44, 52, a + torn.uniform(-3, 3), torn.uniform(-3, 8), collide=False)

for i in range(8):                          # the second ledge goes on in front of the funnel. There it lies on a beam, and has a railing on both sides
    a, e = 170 + 7.5 * i, 0.7 * (i % 2)
    p.rail('Ledges/Rail', *d(a - 3.75, 2986), *d(a + 3.75, 2986), SECOND)
    p.turned('Ledges/Beam', *d(a, 3040), SECOND - 42 + e, 86 + e, 414, 66 + e, a)
for a in (181.3, 196.3, 211.3):
    p.turned('Ledges/Beam', *d(a, 3040), SECOND - 100, 62, 62, SECOND - 100 - 440, a)
    p.turned('Ledges/Beam', *d(a, 3040), SECOND - 106, 100, 180, 46, a, collide=False)

FLIGHT = math.degrees(2 * math.asin(400 / 2780))        # a flight of 8 m is the chord of a circle in the middle of the stairs
REST = 5.5                                              # degrees between two flights
FIRST = 224.5
BX0, BX1, BY = 1250, 6150, 1000                         # the foundation, see 3.
stairs = []                                 # points in the middle of the way down, for the automatic player
for side in (1, -1):                        # down along -Y, up along +Y
    def at(angle, reach):
        x, y = d(angle, reach)
        return x, side * y

    points = [(*at(FIRST - 0.4, 2780), 0)]
    for k in range(5):
        a0 = FIRST + k * (FLIGHT + REST)
        a1, z = a0 + FLIGHT, -500 * (k + 1)
        x, y = at(a1, 2780)
        heading = side * (a0 + FLIGHT / 2 + 90)                                         # the way down
        hx, hy = rp.direction(heading)
        nx, ny = -hy * side, hx * side                                                  # towards the middle of the hall
        p.add('Stairs', 'SM_Stair', x, y, z - 0.5, yaw=heading + 180, collide=True)
        points.append((x, y, z))
        if k == 4:
            p.turned('Stairs/Landings', x + hx * 163 - nx * 8, y + hy * 163 - ny * 8, z, 330, 336, 30, heading)
            break
        x2, y2 = at(a1 + REST, 2780)
        heading2 = heading + side * (FLIGHT + REST)
        ax, ay = rp.direction(heading2)
        mx, my = -ay * side, ax * side
        m = side * (a1 + REST / 2)
        p.add('Stairs/Landings', 'SM_Stair_Landing', *at(a1 + REST / 2, 2780), z, yaw=m, collide=True)       # one plate up to the wall
        for q, v, w in (((x, y), (nx, ny), (hx, hy)), ((x2, y2), (mx, my), (-ax, -ay))):                     # and the railing of the stairs goes on to it
            p.rail('Stairs/Rail', *(q[i] - v[i] * 152 + w[i] * 6 for i in (0, 1)), *(q[i] - v[i] * 206 + w[i] * 6 for i in (0, 1)), z)
        p.rail('Stairs/Rail', x + nx * 150, y + ny * 150, x2 + mx * 150, y2 + my * 150, z)
        points.append((*at(a1 + REST / 2, 2785), z))
        points.append((x2, y2, z))
        p.turned('Stairs/Brackets', *at(a1 + REST / 2, 2810), z - 29, 330, 40, 44, m, collide=False)
        p.turned('Stairs/Brackets', *at(a1 + REST / 2, 2842), z - 190, 380, 26, 30, m, pitch=-46, collide=False)
    # From the last landing a bridge goes over to the foundation, square to the stairs and as wide as the landing is long. It ends at the edge of the foundation, which lies 0.7 above it

    def deck(u, v):                         # `u` along the landing from the foot of the stairs, `v` from its middle towards the foundation
        return x + hx * u + nx * v, y + hy * u + ny * v

    def until(u, out=0.0):                  # `v` where it reaches the edge of the foundation, or `out` in front of it
        return (-side * (BY + out) - y - hy * u) / ny

    p.turned('Stairs/Landings', *deck(163, 405), BASE - 0.7, 326, 570, 32, heading)
    p.turned('Stairs/Sills', *deck(163, 160), BASE + 1.2, 322, 18, 4, heading)          # steel over both joints
    p.block('Stairs/Sills', deck(0, until(0, 7))[0], deck(326, until(326))[0], *sorted((-side * (BY + 7), -side * (BY - 12))), BASE - 4, BASE + 1.2)
    for u, v in ((8, 150), (318, -152)):    # from the railing of the stairs and from the wall to the corner posts on the foundation. There `Base/Rail` goes on
        p.rail('Stairs/Rail', *deck(u, v), *deck(u, until(u, -9)), BASE - 0.8)
    gate = [deck(u, until(u, -9))[0] for u in (8, 318)]
    a = 331.85                              # the landing is straight and the wall is round: an iron along the wall carries it and closes the gap, and a kerb lies on it
    p.turned('Stairs/Landings', *at(a, 2970), BASE - 1.4, 70, 326, 26, side * a)
    p.turned('Stairs/Sills', *at(a, 2992), BASE + 12, 18, 322, 13, side * a, collide=False)
    for u, wall in ((40, -222), (286, -176)):                                           # two girders from the wall to the foundation. There each one ends in a shoe on a corbel
        v = until(u)
        p.turned('Stairs/Brackets', *deck(u, (wall + v + 18) / 2), BASE - 29, v + 18 - wall, 26, 60, heading + 90, collide=False)
        p.turned('Stairs/Brackets', *deck(u, wall + 121), BASE - 233, 430, 20, 30, heading - 90 * side, pitch=-46, collide=False)
        x0 = deck(u, v)[0] + 21             # they arrive at an angle
        for half, out, z0, z1 in ((52, 36, -91, -34), (66, 84, -150, -90.5), (46, 52, -205, -149.5)):
            p.block('Stairs/Brackets', x0 - half, x0 + half, *sorted((-side * (BY - 10), -side * (BY + out))), BASE + z0, BASE + z1, collide=False)
    for v in (60, 200):
        p.turned('Stairs/Brackets', *deck(163, v), BASE - 38, 246, 14, 36, heading, collide=False)
    points.append((*deck(163, 20), BASE))
    points.append((*deck(163, until(163) + 60), BASE))
    stairs.append(points)
down, up = stairs[0], stairs[1][::-1]

# A niche in the wall at the middle landing of the stairs up. Behind a hole in it a small lift for goods still runs: crates on two ropes, up on one side and down on the other, all of them empty.
# Somebody lived beside it, as long as something came. The stairs up look like those down, so there has to be something new on them
NICHE = -1500


def niche(out, side):
    a = math.radians(71.875)
    return MX + out * math.cos(a) - side * math.sin(a), out * math.sin(a) + side * math.cos(a)


def in_niche(group, out0, out1, side0, side1, z0, z1, collide=True):
    p.turned(group, *niche((out0 + out1) / 2, (side0 + side1) / 2), z1, out1 - out0, side1 - side0, z1 - z0, 71.875, collide=collide)


in_niche('Niche', 2994, 3310, -200, 200, NICHE - 40, NICHE - 0.7)
in_niche('Niche/Sill', 2944, 2998, -200, 200, NICHE - 40, NICHE + 1.2)                  # over the joint to the landing
in_niche('Niche', 2992, 3310, -200, 200, NICHE + 240, NICHE + 290)
for s in (-1, 1):
    in_niche('Niche', 2990, 3310, *sorted((s * 146, s * 200)), NICHE - 1, NICHE + 241)
    in_niche('Niche', 3300, 3620, *sorted((s * 146, s * 200)), -2300, -700)             # the shaft
HOLE = -26, 104, NICHE + 34, NICHE + 196
in_niche('Niche', 3300, 3340, -147, 147, -2300, HOLE[2])
in_niche('Niche', 3300, 3340, -147, 147, HOLE[3], -700)
in_niche('Niche', 3300, 3340, -147, HOLE[0], HOLE[2] - 1, HOLE[3] + 1)
in_niche('Niche', 3300, 3340, HOLE[1], 147, HOLE[2] - 1, HOLE[3] + 1)
in_niche('Niche', 3580, 3620, -147, 147, -2300, -700)
in_niche('Niche', 3300, 3620, -200, 200, -2340, -2299)
in_niche('Niche', 3300, 3620, -200, 200, -701, -660)
in_niche('Niche/Frame', 3292, 3300, HOLE[0] - 9, HOLE[1] + 9, HOLE[2] - 9, HOLE[2], False)
in_niche('Niche/Frame', 3292, 3300, HOLE[0] - 9, HOLE[1] + 9, HOLE[3], HOLE[3] + 9, False)
for side in (HOLE[0] - 9, HOLE[1]):
    in_niche('Niche/Frame', 3292, 3300, side, side + 9, HOLE[2], HOLE[3], False)
in_niche(CLIP, 3305, 3335, HOLE[0], HOLE[1], HOLE[2], HOLE[3])                          # an arm fits through, nobody climbs in
GOODS = (3420, 0), (3420, 78)                # where the crates go up and down
for out, side in GOODS:
    for s in (-1, 1):
        q = niche(out, side + s * 28.5)
        cable('Niche/Ropes', (*q, -2300), (*q, -700), 0.30)
goods = p.spawn(unreal.StratumCarrierLine, 'Wheel_Goods_Lift', f'{p.tag}/Mechanisms', *niche(*GOODS[0]), -2240, 71.875)       # turned like the niche, and with it the crates
p.put(goods, carrier_mesh=p.mesh('SM_Crate_Hung'), path=[unreal.Vector(0, y, z) for y, z in ((0, 0), (0, 1440), (GOODS[1][1], 1440), (GOODS[1][1], 0))], num_carriers=12, speed=34.0, corner_radius=36.0,
      loop_sound='Chains_Loop', loop_volume=0.7, sound_radius=2200.0)
p.rows('Things', [q for name, out, side, high, yaw, pitch in (
    ('SM_Crate_Plastic', 3262, 116, 0, 72, 0), ('SM_Crate_Plastic', 3264, 114, 28.4, 76, 0),
    ('SM_Crate_Plastic', 3261, 117, 56.8, 70, 0), ('SM_Crate_Plastic', 3204, 118, 0, 70, 0), ('SM_Crate_Plastic', 3206, 115, 56.4, 74, 180), ('SM_Crate_Plastic', 3120, 84, 14, 118, 90),
    ('SM_Cup', 3205, 112, 56.4, 20, 0)) for q in rp.thing(name, *niche(out, side), NICHE + high, yaw, pitch)])
for name, solid in (('SM_Bed_Pallets', True), ('SM_Bed', True), ('SM_Bed_Blanket', False)):          # the head lies at the back wall. The body steps onto it, the blanket only stops hands
    p.add('Things/Bed', name, *niche(3160, -90), NICHE - 0.7, yaw=72.4, collide=solid)

# --- 3. The foundation ----------------------------------------------------------------------------------------------

p.block('Base', BX0, BX1, -BY, BY, LOW, BASE)
p.block('Base/Edge', BX0 - 24, BX1 + 24, -BY - 24, BY + 24, BASE - 130, BASE - 62, collide=False)
for i in range(8):
    for s in (-1, 1):
        p.add('Base/Pilasters', 'SM_Pilaster_Round', BX0 + 280 + 620 * i, s * BY, LOW, yaw=90 * s, scale=(1, 1, 0.97), collide=False)
for s in (-1, 1):
    p.rail('Base/Rail', BX0 + 420, s * (BY - 9), 3130, s * (BY - 9), BASE)
    p.rail('Base/Rail', 4300, s * (BY - 9), gate[0], s * (BY - 9), BASE)                # between these two lies the bridge from the stairs, on both sides at the same x
    p.rail('Base/Rail', gate[1], s * (BY - 9), BX1 - 9, s * (BY - 9), BASE)
p.rail('Base/Rail', BX1 - 9, -BY + 9, BX1 - 9, BY - 9, BASE)
p.rail('Base/Rail', BX0 + 9, -620, BX0 + 9, 620, BASE)
for x0, x1, y0, y1 in ((3240, 4160, -640, 640), (1560, 2960, -330, 330)):               # plates under the wheel and the bridge
    p.block('Base/Plates', x0, x1, y0, y1, BASE - 5, BASE + 1.2, collide=False)

# --- 4. The wheel ---------------------------------------------------------------------------------------------------

p.add('Axle', 'SM_Wheel_Axle', MX, 0, AXIS, collide=True)
for s in (-1, 1):
    p.add('Axle/Pylons', 'SM_Wheel_Pylon', MX + 360 * s, 0, BASE, collide=True)

LIES = dict(roll=0.0, pitch=-90.0, yaw=0.0)             # its axis (Z of the mesh) along +X, X of the mesh down. With a growing yaw the side at +Y goes up
wheel = p.drifter('Wheel_Main', 'SM_Wheel_Hub', MX, 0, AXIS, turn=TURN, rotation=unreal.Rotator(**LIES))
p.scenery.remove(wheel)                     # the paternoster shows that it runs, so it has to be there whenever that one is
p.put(wheel, powered=False, start_time=STARTS, start_sound='Structure_Groan_1', speaker=unreal.Vector(0, 1900, 0), loop_sound='Wheel_Loop', loop_volume=1.3, loop_radius=12000.0)


def on_wheel(angle, reach, x=0.0):
    """A place on the wheel, `angle` from below towards +Y."""
    return MX + x, reach * math.sin(math.radians(angle)), AXIS - reach * math.cos(math.radians(angle))


for i in range(8):
    part(f'Spoke_{i}', 'SM_Wheel_Spoke', (MX, 0, AXIS), unreal.Rotator(roll=-90, pitch=45 * i - 90, yaw=90), wheel, shadow=True)
for i in range(16):
    part(f'Rim_{i}', 'SM_Wheel_Rim', (MX, 0, AXIS), unreal.Rotator(roll=-90, pitch=22.5 * i - 90, yaw=90), wheel, shadow=True)
for i in range(4):                          # its own cold lamps, two on each side. Without them one hardly sees in the dark that it turns
    a = 90 * i + 11.25
    s = 1 if i % 2 else -1
    part(f'Lamp_{i}', 'SM_LightStrip', on_wheel(a, 2196, s * 171), unreal.Rotator(roll=-s * a, pitch=0, yaw=0 if s > 0 else 180), wheel, (1, 0.62, 1.2))
a = 157.5                                   # a weight between two spokes, so that no turn looks like the last one
part('Weight', 'SM_Block', on_wheel(a, 1965), unreal.Rotator(roll=-a, pitch=0, yaw=0), wheel, (2.5, 7.2, 2.4), shadow=True)
part('Weight_Mark', 'SM_LightStrip_Warm', on_wheel(a, 1965, -131), unreal.Rotator(roll=a, pitch=0, yaw=180), wheel, (1, 0.5, 1.0))

pinion = p.drifter('Wheel_Pinion', 'SM_Wheel_Pinion', MX, PINION, AXIS, turn=-TURN * GEAR, rotation=unreal.Rotator(**LIES))
p.scenery.remove(pinion)
p.put(pinion, powered=False, start_time=STARTS)
for x0, x1 in ((3576, 3594), (3806, 3824)):             # what holds it
    p.block('Pinion', x0, x1, 2398, 2960, 92, 208, collide=False)
    p.turned('Pinion', (x0 + x1) / 2, 2795, -40, 18, 30, 380, 0, collide=False)
    p.block('Pinion', x0, x1, 2780, 2960, -440, -400, collide=False)
p.block('Pinion', 3560, 3840, 2880, 2970, -460, 260, collide=False)

# --- 5. The clamp ---------------------------------------------------------------------------------------------------

FACE = MX - 176 - 5                         # the brake lies against the rim
clamp = p.mover('Clamp_Wheel', 'SM_Wheel_Clamp', FACE, 0, BASE, (-140, 0, 0), 48, sounds='weight', acceleration=60.0, sound_radius=9000.0)
for y in (-150, 150):                       # it slides on rails
    p.block('Clamp', 3040, 3560, y - 21, y + 21, BASE, BASE + 18.5)
p.block('Clamp', 3040, 3064, -240, 240, BASE, BASE + 70)
p.block('Clamp/Far', 3888, 3950, -240, 240, BASE + 350, BASE + 570)                     # what it pressed the rim against
for y in (-190, 190):
    p.block('Clamp/Far', 3900, 3960, y - 28, y + 28, BASE, BASE + 352)
    p.turned('Clamp/Far', 3990, y, BASE + 330, 34, 30, 370, 0, pitch=22, collide=False)
    for x, half in ((3930, 52), (4122, 40)):                                            # the plates they stand on, with their bolts
        p.block('Clamp/Far', x - half, x + half, y - 46, y + 46, BASE - 0.5, BASE + 3.5, collide=False)
        for a in (-1, 1):
            for b in (-1, 1):
                p.block('Clamp/Far', x + a * (half - 9) - 3, x + a * (half - 9) + 3, y + b * 38 - 3, y + b * 38 + 3, BASE + 3, BASE + 7, collide=False)

# The rope: from the hall of the counterweights through the slot, around a pulley, to the clamp
ROPE_Y, ROPE_Z = 450, BASE + 447
bend = 110, 328, -780
rope0 = 0, 338.2, -736.6                    # here it comes in, see place_weights.py
pulley = 3000, ROPE_Y, ROPE_Z + 100
turn = 0.4
for _ in range(6):
    touch = pulley[0] - 100 * math.sin(turn), ROPE_Y, pulley[2] - 100 * math.cos(turn)
    turn = math.atan2(bend[2] - touch[2], math.dist(bend[:2], touch[:2]))
cable('Rope', (-4, 338.6, -735.0), bend, 3.4)
cable('Rope', bend, touch, 3.4)
cable('Rope', touch, (3010, ROPE_Y, ROPE_Z), 3.4)
x, y, z = bend
for y0, y1, z0, z1 in ((302, y - 22, z - 60, z + 60), (y + 22, y + 60, z - 60, z + 60), (y - 23, y + 23, z - 61, z - 23), (y - 23, y + 23, z + 23, z + 61)):      # a guide where it bends
    p.block('Rope/Guide', x - 16, x + 16, y0, y1, z0, z1, collide=False)
p.add('Rope/Pulley', 'SM_Crane_Sheave', *pulley)
for s in (-1, 1):
    p.block('Rope/Pulley', 2872, 3128, *sorted((ROPE_Y + s * 27, ROPE_Y + s * 37)), ROPE_Z - 50, ROPE_Z + 210)
    p.block('Rope/Pulley', 2950, 3050, *sorted((ROPE_Y + s * 26, ROPE_Y + s * 58)), BASE, ROPE_Z - 49)
p.block('Rope/Pulley', 2940, 3060, ROPE_Y - 70, ROPE_Y + 70, BASE, BASE + 24)
p.attach(p.single('Clamp_Wheel_Rope', 'SM_Cable', 3062, ROPE_Y, ROPE_Z, scale=((FACE - 172 - 3062) / 1000, 3.0, 3.0)), clamp)       # its end stays between the plates of the pulley

# --- 6. Pier, bridge, far side --------------------------------------------------------------------------------------

p.block('Pier', 1064, 1455, -200, 200, -40, -0.6)
p.block('Pier/Sill', 1054, 1072, -186, 186, -12, 1.2)                    # over the joint to the ledge
for y in (-191, 191):
    p.rail('Pier/Rail', 1066, y, 1451, y, 0)
for y in (-231, 231):
    s = 1 if y > 0 else -1
    p.rail('Pier/Rail', 1062, y, 1062, s * 188, 0)
for y in (-160, 160):                       # it rests on two columns of its own
    p.block('Pier', 1386, 1430, y - 22, y + 22, BASE, -84)
    p.block('Pier', 1050, 1452, y - 15, y + 15, -86, -38, collide=False)
for z in (-110, -900, -1700):
    p.block('Pier', 1392, 1424, -182, 182, z - 40, z, collide=False)

bridge = p.mover('Bridge_Wheel', 'SM_Wheel_Bridge', BRIDGE0, 0, -RISE, (0, 0, RISE), 260, sounds='weight', acceleration=80.0, sound_radius=6000.0, slow_parts=[(RISE - 230, RISE, 95)])
for name, x in (('Near', BRIDGE0 + 14), ('Far', BRIDGE1 - 14)):         # a line of light along both ends: from the pier one sees that something is lying down there, and then sees it come
    p.attach(p.single(f'Bridge_Wheel_{name}', 'SM_LightStrip_Warm', x, 0, -RISE + 0.2, scale=(0.3, 0.88, 0.08), folder='Light'), bridge)
for x in (1500, 3010):                      # it runs between four columns
    for y in (-260, 260):
        p.block('Bridge', x - 22, x + 22, y - 22, y + 22, BASE, -10)
        p.block('Bridge', x - 34, x + 34, y - 34, y + 34, BASE, BASE + 26, collide=False)
        # A rope at every corner pulls it, into a box on top of the column. M_Hoist_Rope is not drawn above the height it gets as data
        in_y = math.copysign(226, y)
        p.attach(p.single(f'Bridge_Wheel_Rope_{x}_{"N" if y > 0 else "S"}', 'SM_Cable', x, in_y, -RISE - 40, pitch=90, scale=((RISE + 40) / 1000, 0.4, 0.4), data=(p.to_map(0, 0, -6)[2],),
                          material='M_Hoist_Rope', folder='Mechanisms'), bridge)
        p.block('Bridge/Heads', x - 19, x + 19, *sorted((in_y - math.copysign(9, y), y + math.copysign(20, y))), -11, 19)
for y in (-260, 260):
    for z in (-60, -860, -1660):
        p.block('Bridge', 1500, 3010, y - 12, y + 12, z - 44, z, collide=False)
    for z in (-900, -1700):                 # crossed rods
        for way in (-1, 1):
            p.turned('Bridge', 2255, y + 7 * way, z - 378, 1660, 5, 9, 0, pitch=way * math.degrees(math.atan2(740, 1470)), collide=False)
for x in (1730, 2780):                      # and lies on these, so that nobody can be below it
    p.block('Bridge/Rests', x - 30, x + 30, -180, 180, BASE + 150, BASE + 205)
    for y in (-150, 150):
        p.block('Bridge/Rests', x - 24, x + 24, y - 24, y + 24, BASE, BASE + 151)
    p.block('Bridge/Rests', x - 12, x + 12, -130, 130, BASE + 60, BASE + 84, collide=False)

FX0, FX1, FY = 4352, 5050, 320              # platform behind the axle
p.block('Far', FX0, FX1, -FY, FY, -36, 0)
for y in (-FY + 40, FY - 40):
    p.block('Far', FX0 + 6, FX1 + 200, y - 16, y + 16, -92, -35, collide=False)
    for x in (4430, 4980):
        p.block('Far', x - 26, x + 26, y - 26, y + 26, BASE, -91)
    for z in (-900, -1700):
        p.block('Far', 4430, 4980, y - 14, y + 14, z - 40, z, collide=False)
for x in (4430, 4980):
    for z in (-120, -930, -1730):
        p.block('Far', x - 14, x + 14, -280, 280, z - 40, z, collide=False)
for y in (-FY + 9, FY - 9):
    p.rail('Far/Rail', FX0 + 3, y, FX1, y, 0)
for x, s in ((FX0 + 9, 1), (FX0 + 9, -1), (FX1 - 9, 1), (FX1 - 9, -1)):
    p.rail('Far/Rail', x, s * 200, x, s * (FY - 9), 0)
p.add('Far', 'SM_Walkway', FX1, 0, -0.5, scale=(1.288, 1, 1), collide=True)
p.block('Far/Sill', 6327, 6345, -190, 190, -12, 1.2)                    # over the joint to the ledge
p.add('Far', 'SM_Truss', FX1 + 10, 0, -221, scale=(1.13, 1, 1))
for y in (-231, 231):
    s = 1 if y > 0 else -1
    p.rail('Far/Rail', 6338, y, 6338, s * 196, 0)

# --- 7. Cranks and spheres ------------------------------------------------------------------------------------------

p.turned('Ledges/Plate', *d(191, 2946), 218, 100, 132, 218, 191)
p.sphere('Sphere_Wheel', *d(191, 2896), 0, 11, view=-35, later=[(L('Crank_Bridge'), 5)], stand=130)

p.add('Machines', 'SM_Wheel_Gearbox', 2255, -350, BASE, yaw=-90, collide=True)
p.block('Machines', 2170, 2340, -440, -262, BASE, BASE + 3, collide=False)
p.crank('Crank_Bridge', 2255, -420, BASE + 110, -90, driven=L('Bridge_Wheel'), turns=5)

p.block('Far/Plate', 4640, 4772, 300, 326, -20, 218)
p.sphere('Sphere_Hub', 4706, 300, 0, -90, view=0, later=[(L('Crank_Wheel'), -25)])

CX, CY = 4300, 2612                         # the machine that pushes the wheel, in a gap of the railing
p.add('Machines', 'SM_Wheel_Gearbox', CX, CY, 0, yaw=90, collide=True)
p.block('Machines/Shaft', CX - 46, CX + 52, 2380, 2545, 96, 204)                        # the shaft of the pinion ends here
p.block('Machines/Shaft', CX - 36, CX + 40, 2394, 2620, -58, 97, collide=False)
x0, y0 = d(80, 2649)
p.rail('Machines/Rail', x0, y0, CX - 72, CY - 20, 0)
x0, y0 = d(75, 2649)
p.rail('Machines/Rail', x0, y0, CX + 72, CY - 20, 0)

HX, HY = d(73, 2570)                        # a chain beside it. It hangs loose until the crank has gone round
chain = p.mover('Wheel_Chain', 'SM_Wheel_Chain', HX, HY, -390, (0, 0, 46), 70, sounds=None, acceleration=200.0, start_sound='Chain_Tighten', sound_radius=3500.0)
p.turned('Machines/Chain', *d(73, 2760), 800, 460, 70, 200, 73, collide=False)
p.turned('Machines/Chain', *d(73, 2760), -290, 460, 70, 160, 73, collide=False)
p.turned('Machines/Chain', *d(73, 2790), 610, 420, 40, 44, 73, pitch=36, collide=False)

# --- 8. Bucket chains on the walls ----------------------------------------------------------------------------------

DRIVES = {'North': 119, 'South': 245}       # North runs with the wheel, South when the lever is pulled. They pass right in front of the second ledge
REACH = 2540
LONG, HALF, GO = 2900, 170, 110.0           # length of a chain, half the distance between its two sides, speed
for name, a in DRIVES.items():
    x, y = d(a, REACH)
    line = p.spawn(unreal.StratumCarrierLine, p.name_of(f'Buckets_{name}'), f'{p.tag}/Mechanisms', x, y, 720, a + 180)
    p.put(line, carrier_mesh=p.mesh('SM_Wheel_Bucket'), path=[unreal.Vector(0, HALF, 200), unreal.Vector(0, HALF, LONG), unreal.Vector(0, -HALF, LONG), unreal.Vector(0, -HALF, 0),
                                                               unreal.Vector(0, HALF, 0)],
          num_carriers=10, speed=GO, corner_radius=float(HALF), start_time=6.0, powered=False, loop_sound='Chains_Loop', sound_radius=4500.0)
    tx, ty = rp.direction(a + 90)
    for i, z in enumerate((720 + HALF, 720 + LONG - HALF)):
        s = p.drifter(p.name_of(f'Sheave_{name}_{i}'), 'SM_Crane_Sheave', x, y, z, yaw=a - 90, scale=(1.7, 1.0, 1.7))
        p.scenery.remove(s)
        p.put(s, turn_rate=unreal.Rotator(pitch=math.degrees(GO / HALF)), powered=False, start_time=6.0, start_sound='Structure_Groan_4' if name == 'South' and i else 'None')
        p.turned('Drives', *d(a, (REACH + 20 + 2990) / 2), z + 26, 2990 - REACH - 20, 52, 52, a, collide=False)
        p.turned('Drives', *d(a, 2945), z + 130, 70, 240, 260, a, collide=False)
    for s in (-1, 1):
        cable('Drives/Chains', (x + tx * s * 150, y + ty * s * 150, 720 + HALF), (x + tx * s * 150, y + ty * s * 150, 720 + LONG - HALF), 2.2)
        for z in (1600, 2700):
            p.turned('Drives', *d(a + s * math.degrees(168 / REACH), 2765), z, 460, 16, 30, a, collide=False)

# --- 9. The paternoster ---------------------------------------------------------------------------------------------

E, T = rp.direction(-60), rp.direction(30)              # out of the hall, and along its wall
YAW = -60


def pat(u, v):
    """`u` beyond the wall of the hall, `v` along it. The cabins go up at +v and down at -v."""
    return MX + (R + u) * E[0] + v * T[0], (R + u) * E[1] + v * T[1]


def tub(group, u0, u1, v0, v1, z0, z1, collide=True):
    p.turned(group, *pat((u0 + u1) / 2, (v0 + v1) / 2), z1, u1 - u0, v1 - v0, z1 - z0, YAW, collide=collide)


PIT, ROOF = -1100, 5150
SIDE = 440                                  # inner side of its walls
for s in (-1, 1):
    a, b = sorted((s * SIDE, s * (SIDE + 60)))
    tub('Shaft', 40, 500, a, b, PIT, ROOF)
    a, b = sorted((s * (SIDE - 18), s * (SIDE + 1)))
    tub('Shaft/Rails', 290, 310, a, b, -500, 4300, False)
    a, b = sorted((s * 59, s * 78))
    tub('Shaft/Rails', 290, 310, a, b, -194, 4250, False)
tub('Shaft', 38, 502, -502, 502, PIT - 60, PIT)
tub('Shaft', 38, 502, -502, 502, ROOF, ROOF + 80)
tub('Shaft', 116, 131, -SIDE - 2, SIDE + 2, PIT, -50)
tub('Shaft', 90, 131, -SIDE - 2, SIDE + 2, 4396, ROOF)
tub('Shaft/Pillar', 150, 440, -60, 60, -198, 4280)
for z in range(420, 4200, 475):             # it is held at the front wall between the cabins
    tub('Shaft/Pillar', 438, 480, -40, 40, z - 22, z + 22, False)
    tub('Shaft/Pillar', 144, 151, -66, 66, z - 20, z + 20, False)

FLOORS = (0, SECOND, HIGH)
DOOR, TALL = 135, 255                       # half width and height of the openings at the landings
OLD, WINDOW = 950, 2850                     # stops with nothing behind them: one bricked up, one with bars
face = FRONT + 12
stops = {**{z: (0, TALL) for z in FLOORS}, OLD: (0, TALL), WINDOW: (92, 222)}
for s in (-1, 1):
    a, b = sorted((s * (COLUMN - DOOR), s * (COLUMN + DOOR)))
    z0 = PIT
    for floor in sorted(stops):
        low, high = stops[floor]
        tub('Shaft/Front', face, 500, a, b, z0, floor + low - (4 if floor in FLOORS else 0))        # there the floor of the landing lies on it
        z0 = floor + high
    tub('Shaft/Front', face, 500, a, b, z0, ROOF)
    for z in range(-900, 5100, 158):        # beams, so that one sees how fast it goes
        if all(not (f + low - 40 < z < f + high + 40) for f, (low, high) in stops.items()):
            tub('Shaft/Beams', FRONT, face + 2, a - 8, b + 8, z - 13, z + 13, False)
    for floor, (low, high) in stops.items():        # frames
        for q in (a, b):
            m = -1 if q == a else 1
            q0, q1 = sorted((q, q + m * 22))
            tub('Shaft/Frames', FRONT, 503, q0, q1, floor + low, floor + high, floor in FLOORS)
        tub('Shaft/Frames', FRONT, 503, a - 22, b + 22, floor + high, floor + high + 24, floor in FLOORS)
        if floor not in FLOORS:
            tub('Shaft/Frames', FRONT, 503, a - 22, b + 22, floor + low - 24, floor + low, False)
    for i in range(6):                      # rough blocks
        for k in range(3):
            shift = 30 if i % 2 else 0
            k0, k1 = max(a, a + 90 * k - shift), min(b, a + 90 * k + 90 - shift + (60 if k == 2 else 0))
            tub('Shaft/Old', 486 + r.uniform(-4, 4), 512, k0 + 0.5, k1 - 0.5, OLD + 42.5 * i, OLD + 42.5 * i + 41.5, False)
    for i in range(7):
        q = a + 270 * (i + 0.5) / 7
        tub('Shaft/Bars', 487, 490, q - 1.5, q + 1.5, WINDOW + 88, WINDOW + 226, False)
tub('Shaft/Front', FRONT + 6, 500, -COLUMN + DOOR, COLUMN - DOOR, PIT, ROOF)
for s in (-1, 1):
    a, b = sorted((s * (COLUMN + DOOR), s * (SIDE + 1)))
    tub('Shaft/Front', FRONT + 6, 500, a, b, PIT, ROOF)
tub('Shaft/Closet', 500, 760, -470, 470, WINDOW - 60, WINDOW)                           # behind the bars: where somebody kept their things
tub('Shaft/Closet', 500, 760, -470, 470, WINDOW + 300, WINDOW + 340)
tub('Shaft/Closet', 760, 800, -470, 470, WINDOW - 60, WINDOW + 340)
for s in (-1, 1):
    a, b = sorted((s * 470, s * 510))
    tub('Shaft/Closet', 500, 800, a, b, WINDOW - 60, WINDOW + 340)
p.rows('Shaft/Things', rp.thing('SM_Coat', *pat(760, 292), WINDOW + 180, 120))
p.rows('Shaft/Things', rp.thing('SM_Broom', *pat(760, 206), WINDOW, 120))

for name, z in zip(('First', 'Second', 'Top'), FLOORS):             # landings: from the ledge through the wall, then to the cabins
    g = f'Landings/{name}'
    tub(g, FRONT, 930, -500, 970, z - 50, z - 0.6)
    tub(g, -53, FRONT, 640, 940, z - 38, z - 0.7)                   # begins below the sill in the door
    tub(g, FRONT, 990, -560, 1030, z + 330, z + 380)
    tub(g, -60, FRONT, 600, 980, z + 330, z + 379)
    tub(g, 930, 990, -560, 1030, z - 50, z + 330)
    if z != SECOND:
        tub(g, 498, 931, -560, -500, z - 50, z + 330)
    tub(g, 498, 931, 970, 1030, z - 50, z + 330)
    tub(g, 0, 500, 600, 640, z - 50, z + 330)
    tub(g, -86, 500, 940, 980, z - 50, z + 330)
    tub(g, 470, 499, 500, 602, z - 50, z + 330)
    tub(g, 470, 499, 978, 1030, z - 50, z + 330)
    for v in (-240, 480):
        tub(g, 910, 931, v - 26, v + 26, z - 1, z + 331, False)
        tub(g, 500, 931, v - 20, v + 20, z + 304, z + 331, False)

# From the end of the second ledge back to its landing. The door only opens after the lever, so one goes around the hall once
g, z = 'Landings/Back', SECOND
tub(g, 740, 931, -560, -500, z - 50, z + 330)
tub(g, 498, 741, -560, -500, z + 260, z + 330)
tub(g, -208, 742, -1450, -1140, z - 38, z - 0.7)
tub(g, 440, 742, -1141, -499, z - 38, z - 1.0)
tub(g, -320, 790, -1510, -1450, z - 50, z + 350)
tub(g, -150, 500, -1140, -1080, z - 50, z + 350)
tub(g, 440, 500, -1081, -500, z - 50, z + 350)
tub(g, 740, 790, -1510, -560, z - 50, z + 350)
tub(g, -270, 790, -1510, -1290, z + 300, z + 350)
tub(g, -215, 790, -1291, -1080, z + 300.6, z + 351)
tub(g, 440, 790, -1081, -560, z + 300, z + 350)
for u in (120, 430):
    for v in (-1441, -1149):
        tub(g, u - 14, u + 14, v - 12, v + 12, z - 1, z + 278, False)
    tub(g, u - 15, u + 15, -1451, -1139, z + 272, z + 301, False)
for v in (-1010, -720):
    tub(g, 499, 741, v - 14, v + 14, z + 272, z + 301, False)
    tub(g, 716, 741, v - 13, v + 13, z - 1, z + 280, False)
p.door('Wheel_Shortcut', *pat(620, -530), SECOND, 30, slide='left', needs=L('Lever_Wheel_Gate'), stays=True)

ready = [(0, 0, 0), (0, 0, UP), (0, -2 * COLUMN, UP), (0, -2 * COLUMN, DOWN), (0, 0, DOWN)]         # the way of a cabin from the first stop on, seen from there
GOES = dict(speed=SPEED, pause_time=PAUSE, pause_ramp=RAMP, start_time=3.0, corner_radius=float(COLUMN), powered=False)
cabins = p.spawn(unreal.StratumCarrierLine, 'Paternoster_Wheel', f'{p.tag}/Mechanisms', *pat(OUT, COLUMN), 0, YAW)
p.put(cabins, carrier_mesh=p.mesh('SM_Wheel_Cabin'), path=[unreal.Vector(*q) for q in ready], num_carriers=CABINS, pause_at=[0.0], loop_sound='Lift_Loop', start_sound='Lift_Start',
      stop_sound='Lift_Stop', sound_radius=3500.0, **GOES)


def rider(label, mesh, u, v, z, yaw, begin, **more):
    """Something that rides in the cabin which stands at height `begin` in the column that goes down. (u, v, z): where in the cabin."""
    x, y = pat(OUT + u, -COLUMN + v)
    c, s = rp.direction(-yaw)
    path = []
    for v_, z_ in ((-COLUMN, begin), (-COLUMN, DOWN), (COLUMN, DOWN), (COLUMN, UP), (-COLUMN, UP)):
        gx, gy = (v_ + COLUMN) * T[0], (v_ + COLUMN) * T[1]
        path.append(unreal.Vector(gx * c - gy * s, gx * s + gy * c, z_ - begin))
    a = p.spawn(unreal.StratumCarrierLine, label, f'{p.tag}/Mechanisms', x, y, begin + z, yaw)
    p.put(a, carrier_mesh=p.mesh(mesh), path=path, num_carriers=1, pause_at=[float(SPACING * i) for i in range(CABINS)], **GOES, **more)


rider('Paternoster_Chair', 'SM_Chair_Wood', -46, 34, 0.8, 128, WINDOW)
rider('Paternoster_Lamp', 'SM_Lamp_Cage', -40, 152, 172, YAW - 90, WINDOW, lamp_mesh=p.mesh('SM_Lamp_Cage_Glow'))

# --- 10. What the crank starts ----------------------------------------------------------------------------------------

dust = []
for i, (a, reach, z) in enumerate(((78, 1700, -900), (62, 2150, -1500), (95, 1150, -2100), (40, 1300, -1900), (110, 1900, -1300))):
    x, y = d(a, reach)
    m = p.mover(f'Wheel_Dust_{i}', 'SM_Dust', x, y, 5600, (0, 0, z - 5600), 520 + 40 * i, sounds=None, scale=(2.6, 2.6, 4.0), acceleration=420.0, hide_at_end=True,
                start_sound='Dust_Fall' if i in (0, 3) else 'None', sound_radius=9000.0)
    for k in range(2):
        p.attach(p.single(f'Wheel_Dust_{i}_{k}', 'SM_Steam', x + 130 * (k - 0.5), y + 90 * (0.5 - k), 5450 + 260 * k, scale=(2.2, 2.2, 2.6)), m)
    dust.append((L(f'Wheel_Dust_{i}'), ACT.MOVE_TO_END, 0.4 + 0.35 * i))
p.light_row('Row_Wheel_Shaft', [(*pat(150, 0), z, 120, 12) for z in range(180, 4200, 950)], fix=None, length=96, high=1.4, interval=0.55, thud=True, max_lights=1, light_intensity=34, light_radius=2600.0)
p.light_row('Row_Wheel_Top', [(*d(a, 2940), HIGH + 330, a + 180) for a in (-38, -25, -11.5)], length=170, high=0.9, interval=0.4, thud=True, max_lights=1, light_intensity=20, light_radius=1900.0)
p.light_row('Row_Wheel_Second', [(*d(a, 2940), SECOND + 290, a + 180) for a in (-28, 11, 41, 108, 254)], length=170, high=0.9, interval=0.6, thud=True,
            max_lights=2, light_intensity=22, light_radius=2200.0)       # none between 60 and 100 degrees: there the ledge is gone, and lamps would lead over its edge
p.crank('Crank_Wheel', CX, CY + 70, 110, 90, driven=L('Wheel_Chain'), turns=3, rows=[
    *dust,
    (L('Wheel_Main'), ACT.POWER_ON, 2.4), (L('Wheel_Pinion'), ACT.POWER_ON, 2.4),       # together, or the teeth don't fit
    (L('Wheel_Buckets_North'), ACT.POWER_ON, 4.6), (L('Wheel_Sheave_North_0'), ACT.POWER_ON, 4.6), (L('Wheel_Sheave_North_1'), ACT.POWER_ON, 4.6),
    (L('Paternoster_Wheel'), ACT.POWER_ON, 7.0), (L('Paternoster_Chair'), ACT.POWER_ON, 7.0), (L('Paternoster_Lamp'), ACT.POWER_ON, 7.0),
    (L('Outside_Weight_2'), ACT.POWER_ON, 5.0), (L('Outside_Weight_3'), ACT.POWER_ON, 5.0),    # and what hangs on the other side of the wall
    (L('Row_Wheel_Shaft'), ACT.POWER_ON, 7.4), (L('Row_Wheel_Second'), ACT.POWER_ON, 9.0)])

# On the second ledge, opposite of the exit: the lever couples the second bucket chain, and that one pulls the gate up. The top ledge hides the gate from here, so one sees
# its two counterweights sink above the wheel, each with a lamp
LX, LY = d(LENS, 2706)
c, s = rp.direction(LENS)
p.turned('Lever/Post', LX - 13 * c, LY - 13 * s, SECOND + 172, 26, 62, 172, LENS)
p.turned('Lever/Post', LX - 13 * c, LY - 13 * s, SECOND + 12, 50, 84, 12, LENS, collide=False)
p.lever('Lever_Wheel_Gate', LX, LY, SECOND + 125, LENS, [
    (L('Wheel_Buckets_South'), ACT.POWER_ON, 0.6), (L('Wheel_Sheave_South_0'), ACT.POWER_ON, 0.6), (L('Wheel_Sheave_South_1'), ACT.POWER_ON, 0.6),
    (L('Row_Wheel_Top'), ACT.POWER_ON, 2.2), (L('Wheel_Gate'), ACT.MOVE_TO_END, 3.6), (L('Wheel_Gate_Weight_0'), ACT.MOVE_TO_END, 3.6), (L('Wheel_Gate_Weight_1'), ACT.MOVE_TO_END, 3.6),
    # The way back down into the hall of counterweights. Not with Lever_Outside: in the first playthrough it was taken for the way on, and that meant five minutes through this hall again
    (L('Weights_Hoist'), ACT.POWER_ON, 0.6), (L('Row_Weights_Hoist'), ACT.POWER_ON, 0.6), (L('Weights_Hoist_Gate'), ACT.MOVE_TO_END, 0.6),
    *((L(f'Weights_Hoist_Cover_{i}'), ACT.MOVE_TO_END, 0.6) for i in range(3))])                    # the hoods over its buttons
for i, a in enumerate((-7.6, 7.6)):
    q = p.mover(f'Wheel_Gate_Weight_{i}', 'SM_Block', *d(a, 2898), HIGH + 540, (0, 0, -LIFTED), GATE_SPEED, a, sounds=None, scale=(0.48, 0.6, 0.9), acceleration=40.0)
    p.attach(p.single(f'Wheel_Gate_Mark_{i}', 'SM_LightStrip_Warm', *d(a, 2867), HIGH + 540, yaw=a + 180, scale=(1, 0.12, 1.8)), q)
    p.turned('Lever/Weights', *d(a, 2932), HIGH + 634, 140, 76, 40, a, collide=False)
    p.add('Lever/Weights', 'SM_Cable', *d(a, 2898), HIGH + 192, pitch=90, scale=(0.408, 0.4, 0.4))
    for s in (-1, 1):
        p.turned('Lever/Weights', *d(a + s * 0.42, 2940), HIGH + 596, 26, 9, 440, a, collide=False)
# A line of pipe leads from the lever along the wall and up to the gate, for whoever stands in front of the gate first
def over(a):
    """Where the line goes over a door."""
    return 50 < a < 70 or 135 < a < 150


p.ring_of_blocks('Lever/Line', MX, 0, SECOND + 34, 2946, 14, 14, 72, lambda a: not 5 < a < 196 or over(a))
p.ring_of_blocks('Lever/Line', MX, 0, SECOND + 410, 2946, 14, 14, 72, lambda a: not over(a))
for a in (50, 70, 135, 150):
    p.turned('Lever/Line', *d(a, 2945), SECOND + 411, 13, 13, 392, a, collide=False)
p.turned('Lever/Line', *d(LENS - 1.2, 2822), SECOND + 5, 250, 16, 6, LENS - 1.2, collide=False)
for a in range(170, 196, 5):
    p.turned('Lever/Line', *d(a, 2946), SECOND + 21, 10, 10, 22, a, collide=False)
p.turned('Lever/Line', *d(6.3, 2944), HIGH + 330, 14, 14, HIGH - SECOND + 312, 6.3, collide=False)
p.turned('Lever/Line', *d(3.4, 2948), HIGH + 424, 14, 330, 14, 3.4, collide=False)
p.turned('Lever/Line', *d(6.3, 2944), HIGH + 424, 13, 13, 100, 6.3, collide=False)
for reach in (2765, 2835, 2905):            # small lamps where it crosses the floor to the lever: there one stands with the back to it and looks into the other shaft
    p.add('Light', 'SM_LightStrip_Warm', *d(LENS - 1.2, reach), SECOND + 5.4, yaw=LENS - 1.2, scale=(1.2, 0.015, 0.1))
# A thin one with small lamps leads from the lever along the railing and through the corridor to `Wheel_Shortcut`: whoever missed the lever stands in front of that door
PIPE = SECOND + 92                          # between the two upper bars of the railing


def pipe(*points):
    for a, b in zip(points, points[1:]):
        p.add('Lever/Line', 'SM_Conduit', *a, PIPE, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), scale=((math.dist(a, b) + 2.6) / 100, 1.6, 1.6))


def pilot(x, y, out):
    """A clamp around the pipe with a small lamp that looks towards `out`, away from what carries it."""
    c, s = rp.direction(out)
    p.turned('Lever/Line', x - 1.5 * c, y - 1.5 * s, PIPE + 7, 17, 16, 14, out, collide=False)
    p.add('Light', 'SM_LightStrip_Warm', x + 8 * c, y + 8 * s, PIPE, yaw=out, scale=(0.25, 0.028, 0.25))


holds = [197.7 + 5.138 * i for i in range(16)]                      # the posts of the railing behind the lever
pipe(d(LENS + 0.3, 2686), d(LENS + 0.3, 2661), *(d(a, 2661) for a in holds), d(279.55, 2661), d(279.55, 2974))      # at the end of the ledge into the frame of the door, and out of it on the other side
pipe(pat(-160, -1147), pat(507, -1147), pat(507, -590))
for a in holds[2::2]:
    pilot(*d(a, 2661), a)
pilot(*d(279.55, 2800), 189.55)
for u in (20, 300):
    pilot(*pat(u, -1147), YAW - 90)
pilot(*pat(507, -850), YAW)
p.turned('Lever/Line', *pat(508, -590), PIPE + 9.5, 18, 40, 19, YAW, collide=False)          # the box at the door, below its lamp

# --- 11. The exit -----------------------------------------------------------------------------------------------------

p.block('Exit', 3700 + 3090, 7400, -230, 230, HIGH - 60, HIGH - 0.6)
p.block('Exit', 6760, 6826, -230, 230, HIGH + 290, HIGH + 390)
p.block('Exit', 6866, 7325, -230, 230, HIGH + 290, HIGH + 390)
p.block('Exit', 6866, 6890, -142, 142, HIGH + 389, HIGH + 600)              # the gate goes up behind the wall
p.block('Exit', 6790, 6890, -160, 160, HIGH + 598, HIGH + 630)
p.block('Exit', 6790, 6824, -142, 142, HIGH + 389, HIGH + 600)
for s in (-1, 1):
    p.block('Exit', 6790, 6890, *sorted((s * 140, s * 162)), HIGH + 559, HIGH + 600)
p.mover('Wheel_Gate', 'SM_Door', 6845, 0, HIGH, (0, 0, LIFTED), GATE_SPEED, 0, 'door', (1, 274 / 300, 290 / 350), acceleration=40.0, start_sound='Chain_Tighten', sound_radius=9000.0)
for s in (-1, 1):
    p.block('Exit', 6760, 7400, *sorted((s * 140, s * 230)), HIGH - 0.6, HIGH + 560)
for x0, x1 in ((7325, 7345), (7387, 7400)):             # the leaf slides between these two
    for s in (-1, 1):
        p.block('Exit/Slot', x0, x1, *sorted((s * 120, s * 142)), HIGH, HIGH + 262)
    p.block('Exit/Slot', x0, x1, -142, 142, HIGH + 260, HIGH + 560)
p.block('Exit/Slot', 7325, 7400, -230, 230, HIGH + 558, HIGH + 600)
for x in (6950, 7110):
    for y in (-128, 128):
        p.block('Exit/Ribs', x - 14, x + 14, y - 13, y + 13, HIGH - 0.6, HIGH + 268, collide=False)
    p.block('Exit/Ribs', x - 14.5, x + 14.5, -141, 141, HIGH + 262, HIGH + 291, collide=False)
p.door('Wheel_Door', 7366, 0, HIGH, 0, areas=['wheel', 'board'], stays=True)

# --- 12. Out through the wall, and back in ------------------------------------------------------------------------------
# What lies out there is the place `outside`. Both ways bend once, so that one sees nothing of it from the ledge but its light

TW, TH = 140, 300                           # half width and height of the round part, the straight one is as wide as the doors


def leg(group, a, to, axis):
    """A corridor from the hall along the radius at angle `a`, up to the wall x = `to` or y = `to`."""
    c, s = rp.direction(a)

    def until(side):                        # along the radius, `side` cm beside it
        return (to - MX + side * s) / c if axis == 'x' else (to - side * c) / s

    def piece(t0, t1, side, wide, z1, thick):
        t = (t0 + t1) / 2
        p.turned(group, MX + c * t - s * side, s * t + c * side, z1, t1 - t0, wide, thick, a)

    far = max(until(-TW), until(TW))
    piece(3090, far, 0, 2 * TW + 80, SECOND - 0.7, 44)
    piece(3004, far, 0, 2 * TW + 80, SECOND + TH + 44, 44)
    for side in (-TW - 20, TW + 20):
        piece(3004, until(side), side, 40, SECOND + TH + 1, TH + 3)
    for t in (3130, 3330):
        for side in (-TW + 7, TW - 7):
            t0 = t + side * 0.02
            p.turned(group + '/Ribs', MX + c * t0 - s * side, s * t0 + c * side, SECOND + TH - 20, 24, 16, TH - 21, a, collide=False)
        p.turned(group + '/Ribs', MX + c * t, s * t, SECOND + TH, 25, 2 * TW, 21, a, collide=False)
    return MX + c * until(0), s * until(0)


def chamber(group, x0, x1, y0, y1, hole, side, x):
    """A small room where the corridor bends. `hole`: (from, to) in its wall `side`, '-y' or '+x'. On its +Y side goes the straight part to the outer wall, around `x`."""
    z0, z1 = SECOND - 1.3, SECOND + TH - 0.6
    p.block(group, x0 - 40, x1 + 40, y0 - 40, y1 + 40, z0 - 48, z0)
    p.block(group, x0 - 40, x1 + 40, y0 - 40, y1 + 40, z1, z1 + 52)
    p.block(group, x0 - 40, x0, y0 - 40, y1 + 40, z0, z1)
    if side == '-y':
        p.block(group, x1, x1 + 40, y0 - 40, y1 + 40, z0, z1)
        p.block(group, x0, hole[0], y0 - 40, y0, z0, z1)
        p.block(group, hole[1], x1, y0 - 40, y0, z0, z1)
    else:
        p.block(group, x0, x1 + 40, y0 - 40, y0, z0, z1)
        p.block(group, x1, x1 + 40, y0, hole[0], z0, z1)
        p.block(group, x1, x1 + 40, hole[1], y1 + 40, z0, z1)
    p.block(group, x0, x - 120, y1, y1 + 40, z0, z1)
    p.block(group, x + 120, x1, y1, y1 + 40, z0, z1)
    p.block(group, x - 121, x + 121, y1, y1 + 40, SECOND + 262, z1)
    end = OUTSIDE - 99
    p.block(group, x - 160, x + 160, y1 + 39, end, SECOND - 44, SECOND - 0.7)
    p.block(group, x - 160, x + 160, y1 + 39, end, SECOND + 262, SECOND + 306)
    for s in (-1, 1):
        p.block(group, *sorted((x + s * 120, x + s * 160)), y1 + 39, end, SECOND - 1, SECOND + 263)
    n = max(1, round((end - y1) / 330))
    for i in range(n):
        y = y1 + 40 + (end - y1 - 40) * (i + 0.5) / n
        for s in (-1, 1):
            p.block(group + '/Ribs', *sorted((x + s * 121, x + s * 108)), y - 13, y + 13, SECOND - 0.8, SECOND + 246, collide=False)
        p.block(group + '/Ribs', x - 121, x + 121, y - 14, y + 14, SECOND + 245, SECOND + 263, collide=False)


wide = (TW + 2) / math.sin(math.radians(ways[0]))
mx, _ = leg('Ways/Out', ways[0], 3070, 'y')
chamber('Ways/Out', 5230, 5770, 3090, 3560, (mx - wide, mx + wide), '-y', BACK)
wide = (TW + 2) / abs(math.cos(math.radians(ways[1])))
_, my = leg('Ways/Back', ways[1], 780, 'x')
chamber('Ways/Back', 240, 760, 1930, 2480, (my - wide, my + wide), '+x', EDGE)
p.put(p.door('Door_Outside', EDGE, OUTSIDE - 50, SECOND, 90, height=262, opens='control'), speed=60.0, loop_sound='Weight_Loop', start_sound='Weight_Start', stop_sound='Weight_Stop', sound_radius=4500.0)       # Lever_Outside opens it, slow and heavy, so that one hears where it is
for i, y in enumerate((3180, 3262, 3426)):  # whoever worked out there left the coat here
    p.rows('Ways/Things', rp.thing('SM_Coat_Hook' if i == 2 else 'SM_Coat', 5230, y, SECOND + 180, 0))
p.rows('Ways/Things', rp.thing('SM_Crate_Plastic', 5290, 3500, SECOND, 78))

# --- 13. Somebody was here ----------------------------------------------------------------------------------------------

p.rows('Things', rp.thing('SM_Blankets', *d(209, 2905), SECOND, 209 + 90))
p.rows('Things', rp.thing('SM_Books', *d(212.5, 2925), SECOND, 150))
p.rows('Things', rp.thing('SM_Candle', *d(212.2, 2880), SECOND, 20))
p.thing_to_take('Loose_Wheel_Kettle', 'SM_Loose_Kettle', *d(213.6, 2895), SECOND, 75)
p.thing_to_take('Loose_Wheel_Mug', 'SM_Loose_Mug', *d(213.0, 2862), SECOND, 190)
for i, (a, reach, turn) in enumerate(((153.2, 2842, 30), (151.2, 2838, 170))):
    p.thing_to_take(f'Loose_Wheel_Stone_{i + 1}', f'SM_Loose_Stone_{i + 1}', *d(a, reach), 0, turn)
p.thing_to_take('Loose_Wheel_Bucket', 'SM_Loose_Bucket', 4850, 940, BASE, 110)
p.rows('Things', rp.thing('SM_Stones', *d(152, 2890), 0, 40))
p.rows('Things', rp.thing('SM_Stones', 4900, 850, BASE, 200))

# --- 14. What one sees around it: dust that falls, a hall behind the far wall, and the levels the long lift comes through (build_kit_wheel_views.py) --------------

FALLS, MOUTH = d(54.8, 2081), 2300          # where the dust comes down, free of the stairs, the foundation and the wheel, and the height of the hopper
p.single('Wheel_Fall', 'SM_Stream_Sand', *FALLS, MOUTH, data=(1.0, 0.37, 1.0, 1.0, 0.145, 0.086, 0.040, 260.0, 1.0))          # brightness, seed, speed, how much it sways, color, how close it may come in cm, all of it there
p.add('Dust', 'SM_Wheel_Hopper', *FALLS, MOUTH, yaw=54.8)
p.add('Dust', 'SM_Wheel_Heap', *FALLS, LOW, yaw=40, collide=True)
x, y = d(54.8, 2240)                        # the pipe that fills the hopper, from the wall
across, climb = 2990 - 2240, 640
p.add('Dust', 'SM_Pipe', x, y, MOUTH + 560, yaw=54.8, pitch=-math.degrees(math.atan2(across, climb)), scale=(1.3, 1.3, math.hypot(across, climb) / 1000))
p.turned('Dust', *d(54.8, 2962), MOUTH + 560 + climb + 130, 40, 330, 300, 54.8, collide=False)

p.single('Wheel_Port', 'SM_Wheel_Port', 6650, 0, 402, yaw=180)                          # at the end of the way through the hub
p.block(CLIP, 6690, 6720, -335, 335, 60, 745)                                            # nobody climbs through it
for a in (-9.9, 9.9):                       # the wall around it is a plain one because of the opening, so it got plates
    for i in range(4):
        p.add('Hall/Window', 'SM_Wheel_Plate_B' if (i + (a > 0)) % 3 == 1 else 'SM_Wheel_Plate_A', *d(a, 2999), 122 + 242 * i, yaw=a + 180)
    p.turned('Hall/Window', *d(1.42 * a, 2976), 1170, 52, 56, 1168, 1.42 * a, collide=False)
for i, a in enumerate((-11.3, -5.65, 0, 5.65, 11.3)):
    p.add('Hall/Window', f'SM_Wheel_Plate_{"AB"[i % 2]}', *d(a, 2999), 1071, yaw=a + 180, scale=(1, 1, 0.82))


def behind_the_port():
    """A second hall, 17 m deep, between this one and `board`, whose lower wall leans into it on the right. Close behind the window a cog of 13 m turns past, lit from the left, and its shaft
    leads to the back. There a smaller one turns the other way, buckets go up and down, and ledges with small lamps run along the walls. Nobody gets in, so nothing is solid.
    `board` begins at x = 7400. Its end wall has steps of 10 m, and further back its wall is at y = 79 - z tan 30,
    see Walls in place_board.py. Its stairs inside of that wall begin at x = 8690. So nearly everything lies at -Y, and the back wall ends at 8660."""
    G, slope = 'View_Port', math.tan(math.radians(30))
    low, high, left, back = -650, 2350, -2400, 8560

    def lean(z):
        """y of the leaning wall."""
        return -60 - slope * z

    def panel(kind, x, y, z, yaw, wide, tall=1000.0, pitch=0.0):
        p.add(f'{G}/Walls', kind, x, y, z, yaw=yaw, pitch=pitch, scale=(1, wide / 1000, tall / 1000))

    works = 'SM_Wall_Works_A', 'SM_Wall_Works_B'
    # The shell. The wall close to the window ends where the end wall of `board` does, row by row
    for z0, z1, y0, n in ((low, -250, -245, 1), (-250, 750, -245, 1), (750, 1750, -830, 2), (1750, high, -1400, 2)):
        wide = (545 - y0) / n
        for i in range(n):
            panel(works[(i + n) % 2], 7290, y0 + wide * (i + 0.5), z0, 180, wide, z1 - z0)
        p.block(f'{G}/Edge', 7252, 7396, y0 - 34, y0 + 12, z0 + 1, z1 + (22 if z1 < high else 0), collide=False)
    for k in range(4):
        z = low + 864 * k
        panel('SM_Board_Panel', (7497 + back) / 2, lean(z), z, -90, back - 7497, 998, -30)
    m, c, q = (low + high) / 2, math.cos(math.radians(30)), math.sin(math.radians(30))
    p.add(f'{G}/Shell', 'SM_Block', (7388 + 7498) / 2, lean(m) + 109.5 * c, m + 109.5 * q, yaw=-90, pitch=-30, scale=(2.15, 1.1, (high - low) / c / 100))        # from the wall close by to the leaning one
    for k in range(3):
        for i in range(3 if k < 2 else 2):
            panel(works[(i + k) % 2], back, left + 905 * (i + 0.5), low + 1000 * k, 180, 905)
        for i in range(2):
            panel(works[(i + k + 1) % 2], 6830 + 865 * (i + 0.5), left, low + 1000 * k, 90, 865)
    p.block(f'{G}/Shell', 6700, back + 100, left - 100, 560, low - 60, low, collide=False)
    p.block(f'{G}/Shell', 6700, back + 100, left - 100, 560, high, high + 60, collide=False)
    p.block(f'{G}/Shell', 6780, 7392, 545, 600, low, high, collide=False)

    # The cogs. Both turn all the time, they belong to another machine
    wx, wy, wz = 7085, -400, 110
    p.drifter('Wheel_Second', 'SM_Wheel_Second', wx, wy, wz, turn=6.0, rotation=unreal.Rotator(roll=0.0, pitch=-90.0, yaw=0.0))
    p.add(f'{G}/Shaft', 'SM_Pipe', wx + 100, wy, wz, pitch=-90, scale=(0.62, 0.62, (back - wx - 100) / 1000))
    for x in (7560, 8240):                  # its bearings
        p.block(f'{G}/Shaft', x - 38, x + 38, wy - 66, wy + 66, wz - 70, wz + 62, collide=False)
        p.block(f'{G}/Shaft', x - 52, x + 52, wy - 96, wy + 96, wz - 100, wz - 69, collide=False)
        p.block(f'{G}/Shaft', x - 30, x + 30, wy - 60, wy + 60, low, wz - 99, collide=False)
        p.block(f'{G}/Shaft', x - 24, x + 24, wy - 24, wy + 24, wz + 61, wz + 84, collide=False)
    p.block(f'{G}/Shaft', 6856, 6966, wy - 58, wy + 58, wz - 62, wz + 58, collide=False)                   # and in front of the hub
    p.block(f'{G}/Shaft', 6868, 6950, wy - 44, wy + 44, low, wz - 61, collide=False)
    fx, fy, fz = 7960, -1050, 420
    p.drifter('Wheel_Third', 'SM_Wheel_Second', fx, fy, fz, turn=-9.0, scale=(0.78, 0.78, 0.78), rotation=unreal.Rotator(roll=0.0, pitch=-90.0, yaw=0.0))
    p.add(f'{G}/Shaft', 'SM_Pipe', fx - 190, fy, fz, pitch=-90, scale=(0.5, 0.5, 0.38))
    for x in (fx - 150, fx + 150):
        p.block(f'{G}/Shaft', x - 34, x + 34, fy - 52, fy + 52, fz - 56, fz + 50, collide=False)
        p.block(f'{G}/Shaft', x - 26, x + 26, fy - 38, fy + 38, low, fz - 55, collide=False)

    # Buckets: one line right behind the window on the right, one far back on the left
    for name, x, y, half, n, speed in (('Port_Near', 7085, 418, 80, 12, 70.0), ('Port_Far', 8290, left + 330, 120, 8, 55.0)):
        line = p.spawn(unreal.StratumCarrierLine, p.name_of(f'Buckets_{name}'), f'{p.tag}/Mechanisms', x, y, 0, 90)
        p.put(line, carrier_mesh=p.mesh('SM_Wheel_Bucket'), path=[unreal.Vector(0, s * half, z) for s, z in ((1, low + 40), (1, high - 60), (-1, high - 60), (-1, low + 40))],
              num_carriers=n, speed=speed, corner_radius=float(half))
        for s in (-1, 1):
            cable(f'{G}/Chains', (x + s * half, y, low), (x + s * half, y, high), 2.0)
    for y in (150, 206):                    # pipes on the wall behind the first cog
        for k in range(3):
            p.add(f'{G}/Pipes', 'SM_Pipe', 7224, y, low + 1000 * k, yaw=180, scale=(0.32, 0.32, 1))
            p.block(f'{G}/Pipes', 7200, 7292, y - 24, y + 24, low + 1000 * k + 486, low + 1000 * k + 502, collide=False)

    # Ledges along the left wall and the back, with rails, doors and small lamps
    def ledge_at(x0, x1, y0, y1, z, side):
        """`side`: where it is open, '+y' or '-x'."""
        p.block(f'{G}/Ledges', x0, x1, y0, y1, z - 26, z, collide=False)
        long, at = (x1 - x0, y1 - 8) if side == '+y' else (y1 - y0, x0 + 8)
        for h, thick in ((110, 7), (60, 4), (14, 14)):
            box = (x0, x1, at - 3, at + 3) if side == '+y' else (at - 3, at + 3, y0, y1)
            p.block(f'{G}/Rails', *box, z + h - thick, z + h, collide=False)
        n = round(long / 210)
        for i in range(n + 1):
            u = (x0 if side == '+y' else y0) + 6 + (long - 12) * i / n
            box = (u - 3, u + 3, at - 2.6, at + 2.6) if side == '+y' else (at - 2.6, at + 2.6, u - 3, u + 3)
            p.block(f'{G}/Rails', *box, z, z + 104, collide=False)
            if i % 2:                       # what carries it
                box = (u - 14, u + 14, y0, y1 - 40) if side == '+y' else (x0 + 40, x1, u - 14, u + 14)
                p.block(f'{G}/Ledges', *box, z - 66, z - 25.4, collide=False)

    for z in (300, 1200):
        ledge_at(6830, back, left, left + 250, z, '+y')
        ledge_at(back - 230, back, left + 251, lean(z + 120) - 70, z - 0.7, '-x')
    for x, y, z, yaw in ((7330, left + 78, 540, 90), (8060, left + 78, 540, 90), (7700, left + 78, 1440, 90), (8420, left + 78, 1440, 90),
                         (back - 78, -1840, 540, 180), (back - 78, -760, 540, 180), (back - 78, -1320, 1440, 180)):
        p.add('Light', 'SM_LightStrip_Warm', x, y, z, yaw=yaw, scale=(1, 0.13, 0.9))
        c, s = rp.direction(yaw)
        p.turned(f'{G}/Lamps', x - 26 * c, y - 26 * s, z + 30, 62, 74, 10, yaw, collide=False)
    p.add('Light', 'SM_Door_Glow', back - 66, -1330, 300, yaw=180, scale=(1, 0.40, 0.62))                    # a door with light behind it
    for y in (-1330 - 74, -1330 + 74):
        p.block(f'{G}/Doors', back - 82, back, y - 10, y + 10, 300, 560, collide=False)
    p.block(f'{G}/Doors', back - 86, back, -1330 - 86, -1330 + 86, 556, 582, collide=False)
    end = lean(900) + 30                    # a bridge across, between the two cogs
    for i in range(2):
        for mesh, z, tall in (('SM_Walkway', 900, 1), ('SM_Truss', 776, 0.6)):
            p.add(f'{G}/Bridge', mesh, 7640, left + 20 + (end - left - 20) * i / 2, z, yaw=90, scale=((end - left - 20) / 2000, 0.5, tall))
    cable(f'{G}/Cables', (6900, -1700, 2150), (back - 40, -1450, 1750), 0.9)
    cable(f'{G}/Cables', (6900, -1560, 2190), (back - 40, -1250, 1840), 0.6)
    cable(f'{G}/Cables', (7300, -900, 1420), (8500, left + 80, 1700), 0.8)

    # Light from the side, no lamp with shadows. The first one ends before the platform in front of the window
    seen_from = ['Here_wheel_1']
    warm = 255, 192, 132
    p.add('Light', 'SM_LightStrip_Warm', 6866, -1285, 1062, yaw=68, scale=(1, 0.4, 1))
    p.light_area(p.spot('Wheel_Port_Side', 6885, -1250, 1050, (7250, -250, 0), 320, 1680, 56, 15, shadows=False, color=warm), seen_from)
    p.add('Light', 'SM_LightStrip_Warm', 7212, 345, 905, yaw=180, scale=(1, 0.32, 0.8))
    p.light_area(p.lamp('Wheel_Port_Wall', 7150, 345, 880, 24, 1000, strip=0), seen_from)
    p.light_area(p.lamp('Wheel_Port_Third', 7720, -1750, 330, 44, 1500, strip=0), seen_from)
    p.light_area(p.spot('Wheel_Port_Back', 7250, -2230, 2200, (8500, -800, 100), 380, 3300, 60, 15, shadows=False, color=COLD), seen_from)
    p.light_area(p.haze('Wheel_Port_Deep', 7900, -1350, -480, 720, 950, 400, (0.055, 0.032, 0.014), noise=0.3, size=3.0), seen_from)
    p.light_area(p.haze('Wheel_Port_Far', 8260, -1500, 700, 280, 850, 1100, (0.030, 0.018, 0.009), noise=0.3, size=3.0), seen_from)


behind_the_port()

ox, oy = rp.direction(LENS)
BACKWARDS = LENS - 90                       # what hangs on the right wall of the funnel looks this way


def seen(a, b):
    """In the funnel, seen from the hall: `a` cm from the middle of the hall, `b` to the right of its axis. Eight steps of 894 begin at 3092, their right walls are at
    b = 1500, 1343, 1186, 1029, 871, 714, 557, 400, their floors at 500, 777, 1054, 1331, 1609, 1886, 2163, 2440. See View_3 in place_descent.py."""
    return MX + ox * a - oy * b, oy * a + ox * b


def behind(a, b, z):
    """What belongs to an opening in the right wall is given from its middle: `x` out of the wall, `y` along it and away from the hall, `up`. With yaw=BACKWARDS it looks out."""
    return lambda x, y, up=0.0: (*seen(a + y, b - x), z + up)


def behind_the_window():
    """Somebody's room, 4.6 m deep, and a piece of a second one behind its door. Everybody looks in from the right, so the back wall and the left one count, and from far below the ceiling.
    The wall is 9 cm further back than seen() says and 80 thick, HOLES in place_descent.py has the hole in it."""
    G, at = 'View_Room', behind(3560, 1499.2, 2120)
    p.single('Wheel_Room', 'SM_Wheel_Room', *at(0, 0), yaw=BACKWARDS)
    for part in ('In', 'Wood', 'Iron'):
        p.add(G, f'SM_Wheel_Room_{part}', *at(0, 0), yaw=BACKWARDS)
    floor, table, board, sill = -150, -76, 90, -147.6       # what things stand on. The board is the long shelf on the left wall
    for name, x, y, up, turn, size in (
            ('SM_Table_Folding', -255, 40, floor, 0, 1), ('SM_Chair_Wood', -248, -62, floor, 74, 1), ('SM_Stool', -205, 158, floor, 20, 1), ('SM_Books', -266, 74, table, 205, 1), ('SM_Cup', -240, 6, table, 40, 1),
            ('SM_Kettle', -332, 322, -74, 200, 1), ('SM_Coat', -553.4, 345, 18, 0, 1), ('SM_Crate_Wood', -262, 400, board, 94, 1), ('SM_Books', -196, 404, board, 70, 1),
            ('SM_Bucket', -146, 404, board, 0, 1), ('SM_Crate_Plastic', -522, 166, floor, 3, 1), ('SM_Toolbox', -64, -158, sill, 84, 1), ('SM_Bucket', -66, 132, sill, 0, 0.8), ('SM_Rise_Plant', -66, 132, sill + 19, 60, 1)):
        for part, *place, _ in rp.thing(name, *at(x, y, up), BACKWARDS + turn, scale=(size, size, size)):
            p.add(f'{G}/Things', part, *place)
    p.add(f'{G}/Things', 'SM_Cell_Stove', *at(-330, 318, floor), yaw=BACKWARDS - 90, scale=(1, 1, 0.93))
    p.single('Wheel_Room_Embers', 'SM_Cell_Stove_Glow', *at(-330, 318, floor), yaw=BACKWARDS - 90, scale=(1, 1, 0.93))
    for part in ('SM_Cell_Shelf', 'SM_Cell_Tins'):          # on the sideboard
        p.add(f'{G}/Things', part, *at(-549, 45, -60), yaw=BACKWARDS)
    for y, turn, wide in ((-192, 0, 1), (226, 180, 0.5)):   # curtains, drawn to both sides. The second one hangs in front of what everybody looks at, so it is a narrow one
        p.add(f'{G}/Things', 'SM_Mist_Curtain', *at(-112, y), yaw=BACKWARDS + turn, scale=(1, wide, 2.62))
    # What moves a little in the draft: the lamp above the table, a cloth in half of the door, and one over the railing outside
    for part in ('', '_Glow'):
        p.single(f'Wheel_Room_Pendant{part}', f'SM_Mist_Pendant{part}', *at(-255, 40, 190), yaw=BACKWARDS, scale=(1, 1, 0.9))
    p.single('Wheel_Room_Door', 'SM_Mist_Hanging', *at(-567, 297.5, 53), yaw=BACKWARDS - 90, scale=(0.38, 1, 1.55), material='M_Mist_Cloth_Red')
    p.single('Wheel_Room_Cloth', 'SM_Mist_Hanging', *at(58.6, -40, -95), yaw=BACKWARDS - 90, scale=(0.5, 0.6, 0.5))
    p.add('Light', 'SM_LightStrip_Warm', *at(-873, 346, 44), yaw=BACKWARDS, scale=(1, 0.10, 0.6))           # in the second room, one sees it through the open half of the door
    p.light_area(p.lamp('Wheel_Room_Light', *at(-185, -10, 0), 22, 700, strip=0), ['Here_wheel_1'])


def behind_the_hole():
    """Another shaft, 15 m across and 42 m high, with cold light. Its axis stands 9 m behind the wall and 4 m to the left, because everybody looks in from the right: so one never sees that the
    side towards the opening is missing. From below one sees up to its top, from the top ledge down to its foot."""
    G, at, cold, warm = 'View_Shaft', behind(4430, 1349.1, 2230), 'SM_LightStrip', 'SM_LightStrip_Warm'

    def on(angle, reach):
        """`angle` around the axis: 0 straight away from the opening, 90 to the left."""
        c, s = rp.direction(angle)
        return -906 - reach * c, 400 + reach * s

    p.single('Wheel_Hole', 'SM_Wheel_Hole', *at(0, 0), yaw=BACKWARDS)
    for k, turn in enumerate((0, 15, -15, 0, 15)):          # two floors each, turned by one of their flat pieces, or all of them would be the same
        for part in ('SM_Wheel_Shaft', 'SM_Wheel_Shaft_Iron'):
            p.add(G, part, *at(-906, 400, 840 * k - 1014), yaw=BACKWARDS + 180 + turn)
    p.add(G, 'SM_Wheel_Shaft_Foot', *at(-906, 400, -1010), yaw=BACKWARDS + 180)
    for a, b, up, truss in ((-45, 135, -121.5, True), (-60, 100, 718.5, False), (-60, 130, -961.5, False)):         # bridges from ledge to ledge. The first one is right in front of the opening
        (x0, y0), (x1, y1) = on(a, 612), on(b, 612)
        long, yaw = math.hypot(x1 - x0, y1 - y0), BACKWARDS + math.degrees(math.atan2(y1 - y0, x1 - x0))
        p.add(f'{G}/Bridges', 'SM_Walkway', *at(x0, y0, up), yaw=yaw, scale=(long / 1000, 0.35, 1))
        if truss:
            p.add(f'{G}/Bridges', 'SM_Truss', *at(x0, y0, up - 128), yaw=yaw, scale=(long / 1105, 0.42, 0.42))
    x, y = on(45, 470)                      # a cage that goes up and down between two ropes
    for name, mesh, up, scale in (('', 'SM_Wheel_Trolley', 0, None), ('_Lamp', warm, -152, (0.8, 0.13, 0.4))):              # the same numbers, so they stay together
        p.drifter(f'Wheel_Shaft_Cage{name}', mesh, *at(x, y, -480 + up), yaw=BACKWARDS + 45, travel=(0, 0, 3200), speed=130.0, phase=0.15, scale=scale)
    for s in (-1, 1):
        p.add(f'{G}/Ropes', 'SM_Cable', *at(x + 74 * s, y + 74 * s, -1060), pitch=90, scale=(4.24, 0.4, 0.4))
    for a, up, mesh, long, high in ((47.5, 118, cold, 0.30, 0.9), (77.5, 118, cold, 0.30, 0.9), (32.5, -20, warm, 0.10, 1.6), (77.5, 958, cold, 0.30, 0.9), (47.5, 958, cold, 0.30, 0.9),
                                    (107.5, 1798, cold, 0.30, 0.9), (62.5, 2638, cold, 0.30, 0.9), (62.5, -722, cold, 0.30, 0.9)):
        p.add('Light', mesh, *at(*on(a, 743), up), yaw=BACKWARDS - a, scale=(1, long, high))
    zones = ['Here_wheel_1']                # the light has no shadows, so it ends before it reaches the room behind the window
    p.light_area(p.lamp('Wheel_Shaft_Light', *at(-1071, 620, 300), 75, 1100, color=COLD, strip=0), zones)
    p.light_area(p.haze('Wheel_Shaft_Deep', *at(-1153, 647, 500), 420, 420, 1700, (0.021, 0.029, 0.037), noise=0.3, size=3.0), zones)          # the further away, the paler
    p.light_area(p.haze('Wheel_Shaft_Top', *at(-1000, 500, 2300), 700, 700, 950, (0.018, 0.025, 0.032), noise=0.3, size=3.0), zones)


behind_the_window()
behind_the_hole()
# Without anything on them the walls of the funnel look empty: the fine grain of the concrete ends 60 m from the camera. So they carry plates, bands and dark streaks, which one also sees from the
# other end of the hall. Free stay the window (3560), the round opening with its gutter (4430) and the door (5313)
clad = random.Random(77)
FREE = (3560, 330, 1880, 2350), (4430, 400, 1850, 2640), (4430, 230, 900, 1851), (4594, 40, 1500, 1851), (5313, 190, 1800, 2400), (6330, 330, 1331, 2000)          # middle, half width, from, to
for i, (b, floor) in enumerate(zip((1500, 1343, 1186, 1029, 871), (500, 777, 1054, 1331, 1609))):
    a0, top = 3092 + 893.75 * i, 3960 - 34 * i
    for side in (1, -1):
        for k in range(3):
            a = a0 + 152 + 295 * k
            for m in range(int((top - floor - 60) / 244)):
                z = floor + 182 + 244 * m
                if clad.random() < 0.52 and not (side > 0 and any(abs(a - q) < half + 145 and z0 - 120 < z < z1 + 120 for q, half, z0, z1 in FREE)):
                    p.add('Levels/Plates', 'SM_Wheel_Plate_B' if clad.random() < 0.3 else 'SM_Wheel_Plate_A', *seen(a, side * b), z, yaw=LENS - 90 * side)
        for z in (2790, 3420):              # and two bands around all of them
            collar(a0 + 2, a0 + 890, *sorted((side * (b - 17), side * (b + 1))), z - 34, z, False, 'Levels/Bands')
        for q, z, tall in ((a0 + clad.uniform(230, 360), top, clad.uniform(0.9, 1.5)), (a0 + clad.uniform(560, 680), 2756, clad.uniform(0.6, 0.9))):
            if side < 0 or not any(abs(q - f) < half + 200 and z0 < z and z - 900 * tall < z1 for f, half, z0, z1 in FREE):
                p.add('Levels/Streaks', 'SM_Wheel_Streaks', *seen(q, side * b), z, yaw=LENS - 90 * side, scale=(1, 1, tall))
for a, b, z, tall in ((3560, 1500, 1955, 1.2), (4430, 1343, 1848, 1.0), (5313, 1186, 1900, 0.85)):          # what ran down below the openings
    p.add('Levels/Streaks', 'SM_Wheel_Streaks', *seen(a, b), z, yaw=BACKWARDS, scale=(1, 1, tall))
x, y = seen(5313, 1186)                     # a door under the lamp that hangs there, with a balcony in front of it
p.add('Levels', 'SM_Balcony', x, y, 1990, yaw=BACKWARDS, scale=(0.5, 0.62, 0.92))
collar(5313 - 66, 5313 + 66, 1186 - 9, 1187, 1990, 2236, False, 'Levels')
p.add('Light', 'SM_Door_Glow', *seen(5313, 1186 - 9.5), 1990, yaw=BACKWARDS, scale=(1, 0.40, 0.62))
for q in (5313 - 72, 5313 + 72):
    collar(q - 9, q + 9, 1186 - 18, 1187, 1990, 2250, False, 'Levels')
collar(5313 - 84, 5313 + 84, 1186 - 24, 1187, 2246, 2268, False, 'Levels')
x, y = seen(6330, 760)                      # an old wheel for ropes leans on the wall one level higher
p.add('Levels', 'SM_Weight_Wheel', x, y, 1331 + 158, yaw=LENS + 74, pitch=0, roll=16, scale=(0.36, 0.36, 0.36))
own = random.Random(63)                     # its own numbers, nothing else moves
for k, (low, high) in enumerate(((500, 777), (777, 1054), (1054, 1331), (1331, 1609), (1609, 1886), (1886, 2163))):         # the front of every step is another one
    a, half = 3986 + 893.75 * k, (1343, 1186, 1029, 871, 714, 557)[k]
    if k in (1, 4):                         # openings for air, some still have light behind them
        for i in range(7):
            b = -half + 2 * half * (i + 0.5) / 7
            collar(a - 9, a + 2, b - half / 9, b + half / 9, low + 90, low + 106, False, 'Levels')
            collar(a - 9, a + 2, b - half / 9, b + half / 9, low + 180, low + 196, False, 'Levels')
            collar(a - 7, a + 2, b - half / 9 + 2, b + half / 9 - 2, low + 106, low + 180, False, 'Levels/Dark')
            if i in (2, 5) if k == 1 else i == 1:
                p.add('Light', 'SM_LightStrip_Warm', *seen(a - 7.5, b), low + 143, yaw=LENS + 180, scale=(0.4, 2 * half / 9 / 400 * 0.9, 1.6))
    elif k in (0, 3):                       # pipes that end here
        for i in range(6):
            b, size = -half * 0.8 + 1.6 * half * i / 5 + own.uniform(-40, 40), own.choice((0.35, 0.5, 0.5, 0.8))
            x, y = seen(a + 40, b)
            p.add('Levels', 'SM_Pipe', x, y, low + 130, yaw=LENS + 180, pitch=-90, scale=(size, size, 0.07 + own.uniform(0.02, 0.10)))
    else:                                   # broken off, with its iron
        for i in range(9):
            b, long = -half + 2 * half * (i + 0.5) / 9, own.uniform(30, 120)
            collar(a - long, a + 3, b - half / 9 - 3, b + half / 9 - 4, high - 26 - own.uniform(0, 9), high - 1 - own.uniform(0, 3), False, 'Levels')
            p.turned('Levels', *seen(a - long - 24, b + own.uniform(-20, 20)), high - 12, 70, 2.6, 2.6, LENS, own.uniform(-34, 12), collide=False)
SIDE_PIPES = ((0, 28), (74, 17))            # and two pipes climb all of them on the right
for i, z in enumerate((500, 777, 1054, 1331, 1609, 1886)):
    a = 3092 + 893.75 * i
    b = (1500, 1343, 1186, 1029, 871, 714)[i + 1 if i < 5 else 5] - 120
    for shift, wide in SIDE_PIPES:
        q = b - shift
        collar(a if i else 3200, a + 893.75 - 30, q - wide, q + wide, z + 34, z + 34 + 2 * wide, False, 'Levels')
        if i < 5:
            collar(a + 893.75 - 34, a + 893.75 - 34 + 2 * wide, q - wide - 0.6, q + wide + 0.6, z + 33.4, z + 277 + 34 + 2 * wide, False, 'Levels')
RAIL_B, RAIL_Z = 520, 3060                  # a rail below the ceiling, on which a little cage drives in and out: people work here, or did
collar(3300, 8300, RAIL_B - 5, RAIL_B + 5, RAIL_Z - 22, RAIL_Z - 4, False, 'Levels')
collar(3300, 8300, RAIL_B - 15, RAIL_B + 15, RAIL_Z - 4, RAIL_Z, False, 'Levels')
for k in range(6):
    collar(3540 + 893.75 * k - 6, 3540 + 893.75 * k + 6, RAIL_B - 34, RAIL_B - 22, RAIL_Z - 14, 4010 - 34 * k, False, 'Levels')
    collar(3540 + 893.75 * k - 7, 3540 + 893.75 * k + 7, RAIL_B - 34, RAIL_B + 4, RAIL_Z - 20, RAIL_Z - 8, False, 'Levels')
x, y = seen(3560, RAIL_B)
for name, mesh, z, scale in (('', 'SM_Wheel_Trolley', 0, None), ('_Lamp', 'SM_LightStrip_Warm', -152, (0.8, 0.13, 0.4))):         # the same numbers, so they stay together
    p.drifter(f'Wheel_Trolley{name}', mesh, x, y, RAIL_Z + z, yaw=LENS, travel=(4500, 0, 0), speed=150.0, phase=0.32, scale=scale)

# --- Light ----------------------------------------------------------------------------------------------------------------
# Few on purpose: the hall is dark enough to need the own lamp (user, 2026-12-28). A lamp stands where the way goes on or where a control is, the glow behind the wheel shows its shape

p.ceiling_lamp('Entrance', 190, 0, 200, 0, 7, 1000, 130, trail=True, reach=600)
p.wall_lamp('Near', *d(201.5, 2940), 290, 201.5 - 180, 13, 1900, 170, glow=240, trail=True, reach=1100)
for name, side, k in (('Down_1', 1, 1), ('Down_2', 1, 3), ('Up_1', -1, 3), ('Up_2', -1, 1)):
    a = FIRST + (k + 1) * (FLIGHT + REST) - REST / 2
    x, y = d(a, 2940)
    down_here = name.startswith('Down')                         # these stairs come first, from the entrance one has to see where they go
    p.wall_lamp(name, x, side * y, -500 * (k + 1) + 280, side * a + 180, 10 if down_here else 9, 2100 if down_here else 1300, 230 if down_here else 150, **(dict(color=COLD) if down_here else dict(trail=True, reach=1000)))
for side, k in ((1, 0), (1, 2)):
    a = FIRST + (k + 1) * (FLIGHT + REST) - REST / 2
    x, y = d(a, 2940)
    p.wall_lamp(f'Down_Side_{k}', x, side * y, -500 * (k + 1) + 280, side * a + 180, light=False, length=110, high=0.7, trail=True, reach=900)
for x, y, z in down[1::3][:4]:                              # a line of light at the end of each flight
    a = math.degrees(math.atan2(y, x - MX))
    p.add('Light', 'SM_LightStrip', *d(a, 2636), z - 12, yaw=a + 180, scale=(0.5, 0.62, 0.25))
p.post_lamp('Base', 5480, -330, BASE, 90, 11, 1700, 250, trail=True, reach=1100)
p.post_lamp('Clamp', 2990, -330, BASE, 90, 16, 1900, 260, trail=True, reach=1200)
clamp.get_editor_property('moving_mesh').set_material(0, unreal.EditorAssetLibrary.load_asset(f'{place_lib.KIT}/M_Crane_Red'))        # what can be let go is red, as the drum in `crane`
p.lamp('Wheel_Clamp_Behind', 3760, 620, BASE + 330, 12, 1500, color=COLD, strip=0)       # it stands out against this from the crank and from the stairs
p.attach(p.lamp('Bridge_Wheel_Light', BRIDGE0 + 800, 0, -RISE + 170, 9, 1300, color=COLD, strip=0), bridge)        # from above one sees that a bridge lies down there
p.post_lamp('Crank_Bridge', 2010, -430, BASE, 0, 13, 1500, 240, trail=True, reach=1100)
p.post_lamp('Far', 4960, -262, 0, 0, 10, 1400, 240, trail=True, reach=1100)
p.wall_lamp('Goods', *niche(3345, 39), HOLE[3] + 70, 71.875, 11, 620, 90, color=COLD)          # above the hole, inside: the crates pass in front of a bright wall
p.wall_lamp('Crank_Wheel', *d(71, 2940), 300, 71 - 180, 14, 1800, 170, glow=240, trail=True, reach=1100)
p.ceiling_lamp('Landing_First', *pat(720, 250), 200, YAW, 7, 1100, 150, trail=True)
p.ceiling_lamp('Landing_Second', *pat(720, 250), SECOND + 200, YAW, 6, 1100, 150, trail=True)
p.ceiling_lamp('Landing_Top', *pat(720, 250), HIGH + 200, YAW, 7, 1100, 150, trail=True)
p.post_lamp('Lever', *d(201.5, 2690), SECOND, 201.5, 8.1, 2200, 240, glow=120, color=COLD)             # seen from everywhere across the hall
c, s = rp.direction(LENS)                   # but along the ledge one sees it from its narrow end, and the lever in front of it is dark. So the post of the lever has an upright lamp on both sides
for k in (-1, 1):
    p.wall_lamp('', LX - 13 * c - 31 * k * s, LY - 13 * s + 31 * k * c, SECOND + 118, LENS + 90 * k, light=False, length=90, high=0.5, slope=90, color=COLD)
p.lamp('Wheel_Lever_Side', LX + 30 * c + 62 * s, LY + 30 * s - 62 * c, SECOND + 150, 3.6, 620, strip=0, color=COLD)            # on the side one comes from, it reaches the front of the lever
p.wall_lamp('', *pat(500, -590), SECOND + 158, YAW, light=False, length=90, high=0.5, slope=90, color=COLD)          # the same one beside the door that waits for the lever, see `pipe`
p.wall_lamp('Second_Side', *pat(620, -1440), SECOND + 230, 30, light=False, length=120, trail=True, reach=900)
p.wall_lamp('Second_Way', *d(157.4, 2940), SECOND + 230, 157.4 - 180, 9, 1400, 140, trail=True, reach=1000)
p.ceiling_lamp('Exit', 7205, 0, HIGH + 200, 0, 7, 1000, 130, trail=True, reach=800)
p.wall_lamp('Way_Out', 5770, 3330, SECOND + 230, 180, 7, 1000, 120, trail=True, reach=800)
p.wall_lamp('Way_Out_Door', *d(ways[0] + 7.6, 2940), SECOND + 262, ways[0] + 187.6, 5.4, 1500, 120, color=COLD)       # so that one sees from the landing that there is a door before the ledge ends
p.wall_lamp('Way_Back', 240, 2210, SECOND + 230, 0, 7, 1000, 120, trail=True, reach=800)
p.wall_lamp('Way_Back_2', EDGE + 120, 3300, SECOND + 200, 180, light=False, length=110, high=0.7, trail=True, reach=800)
for a in (73.5, 86):                    # these two hung over the part that broke off
    p.wall_lamp('', *d(a, 2940), SECOND + 290, a + 180, light=False, length=170, high=0.9, color=COLD)
p.lamp('Wheel_Way_Out_Cold', *d(ways[0], 3330), SECOND + 190, 30, 1150, color=COLD, strip=0)         # the only cold light up here falls out of the door, onto the ledge in front of it
p.haze('Wheel_Way_Out', BACK, 3860, SECOND + 130, 105, 330, 120, (0.050, 0.075, 0.100), size=4.0)
p.ceiling_lamp('Lookout', *pat(640, 0), WINDOW + 200, YAW, light=False, length=140, trail=True)
below = p.spot('Wheel_Below', 5350, -2350, LOW + 70, (3300, 700, 1900), 4200, 9500, 40, 12, True, AMBER)            # big shadows of the spokes on wall and dome
p.light_area(below, ['Here_wheel_0', 'Here_wheel_1', 'Here_wheel_2', 'Here_wheel_3', 'Here_wheel_4', 'Here_wheel_5', 'Here_weights_0', 'Here_descent_0'])    # the long lift looks into this hall, too
p.spot('Wheel_Below_Near', 2450, 1450, LOW + 870, (4300, -1300, 2300), 1700, 7600, 38, 8, False, AMBER)          # weaker than the lamps on the stairs to the clamp
p.haze('Wheel_Air_Low', MX, 0, LOW + 330, 2700, 2700, 900, (0.095, 0.046, 0.016), noise=-0.8)
# The glow behind the wheel. From the far side one stands in it, then it isn't drawn at all: big hazes in front of the whole picture are what this place pays for
p.haze('Wheel_Air_Behind', 5600, 200, 1700, 1300, 2100, 2200, (0.098, 0.058, 0.026), noise=-0.7)
p.haze('Wheel_Dust_Foot', *FALLS, LOW + 260, 1000, 900, 420, (0.060, 0.035, 0.016), noise=-0.5)
p.lamp('Wheel_Hole_Light', *seen(4480, 1343 - 460), 2160, 17, 2000, color=COLD, strip=0)       # what comes through the hole into the other shaft, it also reaches the steps

# --- Sound ----------------------------------------------------------------------------------------------------------------

p.sound('Wheel_Hall', 'Cavern_Loop', MX, -700, 900, 0.55, 7000, 0.8)
p.sound('Wheel_Pit', 'Rumble_Loop', MX, 0, LOW + 250, 0.4, 4500, 0.8)
p.sound('Wheel_Slot', 'Wind_Loop', 740, 455, -640, 0.4, 2000, 0.8)
p.sound('Wheel_Funnel', 'Wind_Open_Loop', *d(196, 2900), 1500, 0.4, 3800, 0.85)

# --- Zones ----------------------------------------------------------------------------------------------------------------

p.here(-30, 700, -240, 700, -1300, 500, 'wheel entry')
p.here(650, 6760, -3050, 3050, LOW - 50, 5450, 'wheel hall')
p.here(3600, 6800, -4300, -2300, PIT - 50, ROOF + 100, 'wheel paternoster')
p.here(6700, 7750, -400, 400, HIGH - 200, HIGH + 650, 'wheel exit')
p.here(5150, 5850, 2950, 4000, SECOND - 100, SECOND + 400, 'wheel way out')             # with these four `outside` and `deep` are loaded, see `keep` in strata.py
p.here(150, 850, 1700, 4000, SECOND - 100, SECOND + 400, 'wheel way back')
p.here(-2400, 7400, 3950, 7000, -6000, SECOND + 1500, 'wheel outside')
p.here(-2000, -60, 3700, 4000, SECOND - 100, SECOND + 700, 'wheel window')
p.here(4300, 5000, 2800, 3330, NICHE - 40, NICHE + 260, 'wheel niche')                 # at the end: other scripts name these by their number
p.mood('Hall', 640, 6760, -4300, 3060, LOW - 60, 5450, ambient_intensity=0.05)
p.mood('Entry', -40, 600, -240, 700, -1250, 420, priority=1, blend=2.0, fog_density=0.004)          # the first look at the wheel is from here
for name, x0, x1, y0, y1, z0, z1 in (('Outside', -9000, 7450, OUTSIDE - 130, 9000, -6100, 14000), ('Way_Out', 5150, 5850, 3010, OUTSIDE - 131, SECOND - 60, SECOND + 360),
                                     ('Way_Back', 190, 810, 1900, OUTSIDE - 131, SECOND - 60, SECOND + 360), ('Window', -1960, -60, 3790, OUTSIDE - 131, SECOND - 60, SECOND + 700)):
    p.mood(name, x0, x1, y0, y1, z0, z1, like='deep', priority=2, blend=3.5, fog_z=3800)
p.mood('Exit', 6800, 7400, -240, 240, HIGH - 60, HIGH + 420, priority=1, blend=2.0, fog_density=0.004)
# A fall never leads to the other side of the wheel, only the bridge does
p.fall_zone('Fall_Wheel_Low', 640, 6760, -3050, 3050, LOW - 50, -1760, (5500, -640 + 200, BASE), 175)
p.fall_zone('Fall_Wheel_Near', 640, 3650, -3050, 3050, -1759, -100, (*d(204, WALK), 0), 5)
p.fall_zone('Fall_Wheel_Far', 3651, 6760, -4300, 3050, -1759, -100, (4800, -60, 0), 0)
p.fall_zone('Fall_Wheel_Around', 640, 3650, -3050, 3050, -99, 1750, (*d(148, WALK), SECOND), -125)
p.fall_zone('Fall_Wheel_Second', 3651, 6760, -4300, 1100, -99, 1750, (*d(-30, WALK), SECOND), 60)
p.fall_zone('Fall_Wheel_Gap', 3651, 6760, 1101, 3050, -99, 1750, (*d(50, WALK), SECOND), 140)
p.fall_zone('Fall_Outside_Out', 2011, 7400, 3700, 9000, -6100, SECOND - 300, (5560, 4330, SECOND), 160)         # from the cradle always back to the balcony, Trigger_Cradle_Back brings it there too
p.fall_zone('Fall_Outside_Back', -8000, 2010, 3860, 9000, -6100, SECOND - 300, (1060, 4330, SECOND), 176)
p.fall_zone('Fall_Wheel_Top', 3651, 6760, -4300, 3050, 1751, 3700, (*d(-38, WALK), HIGH), 52)

# --- Route ----------------------------------------------------------------------------------------------------------------


def along(first, last, z, step=13):
    n = max(1, math.ceil(abs(last - first) / step))
    for i in range(n + 1):
        p.go('walk', *d(first + (last - first) * i / n, WALK), z)


p.go('walk', 300, 0, 0)
p.go('walk', 940, 0, 0)
p.go('shot', '01_Hall', 0, 8)
p.go('walk', 1330, 0, 0)
p.go('shot', '02_BridgeMissing', 0, -38)
along(184, 191, 0)
p.go('expect', 'Sphere_Wheel')
along(196, 222, 0)
p.go('shot', '03_ToTheClamp', 12, -32)
for q in down:
    p.go('walk', *q)
p.go('walk', 5200, -560, BASE)
p.go('shot', '04_Below', 172, 16)
p.go('walk', 3700, -450, BASE)
p.go('walk', 3060, -640, BASE)
p.go('shot', '05_Clamp', 52, 10)
p.go('walk', 2255, -560, BASE)
p.go('crank', 'Crank_Bridge')
p.go('wait', 'Bridge_Wheel', 1)
p.go('shot', '06_BridgeUp', 40, 56)
p.go('walk', 2490, -560, BASE)
p.go('walk', 2490, 585, BASE)
p.go('walk', 4060, 585, BASE)
p.go('walk', 5000, 640, BASE)
middle = [q for q in up if q[2] == NICHE]            # both ends of the middle landing, and the point between them
for q in up:
    p.go('walk', *q)
    if q is middle[1]:
        p.go('walk', *niche(3060, 30), NICHE)
        p.go('shot', '06b_GoodsLift', 66, 2)
        p.go('walk', *q)
along(138, 177, 0)
p.go('walk', 960, 0, 0)
p.go('walk', 1380, 0, 0)
p.go('shot', '07_Bridge', 0, 4)
p.go('walk', 3000, 0, 0)
p.go('walk', 3560, 0, 0)
p.go('shot', '08_InTheHub', 0, 0)
p.go('walk', 4420, 0, 0)
p.go('walk', 4706, 110, 0)
p.go('expect', 'Sphere_Hub')
p.go('walk', 5000, 0, 0)
p.go('walk', 6420, 0, 0)
p.go('shot', '09_Funnel', 194, 20)
along(4, 70, 0)
p.go('walk', 4330, 2812, 0)
p.go('crank', 'Crank_Wheel')
p.go('wait', 'Wheel_Chain', 1)
p.go('sleep', 1.2)
p.go('shot', '10_Dust', -98, 14)
p.go('sleep', 6.0)
p.go('shot', '11_WheelTurns', -100, 10)
p.go('walk', *d(70, WALK), 0)
along(57, -20, 0)
p.go('shot', '12_Paternoster', -118, 14)
along(-32, -45, 0)
STEP_IN, STAND = pat(720, COLUMN), pat(OUT + 10, COLUMN)
p.go('walk', *pat(250, 790), 0)
p.go('walk', *pat(700, 790), 0)
p.go('walk', *STEP_IN, 0)
p.go('carrier', 'Paternoster_Wheel', *pat(OUT, COLUMN), 0)
p.go('walk', *STAND)
p.go('carrier', 'Paternoster_Wheel', *pat(OUT, COLUMN), OLD)
p.go('sleep', 3.0)
p.go('shot', '13_FromTheCabin', 120, -4)
p.go('carrier', 'Paternoster_Wheel', *pat(OUT, COLUMN), SECOND)
p.go('walk', *STEP_IN, SECOND)
p.go('walk', *pat(700, 790), SECOND)
p.go('walk', *pat(250, 790), SECOND)
along(-45, 55, SECOND)
p.go('shot', '14_LedgeGone', 150, -8)
p.go('walk', *d(ways[0], WALK), SECOND)
p.go('walk', *d(ways[0], 3400), SECOND)
p.go('walk', BACK, 3440, SECOND)
p.go('walk', BACK, 4300, SECOND)
p.go('shot', '15_Outside', 92, 4)
p.go('walk', 5200, 4440, SECOND)
p.go('shot', '16_TheCradle', 172, 4)
p.go('walk', 5085, 4545, SECOND)
p.go('walk', 4850, 4540, SECOND)
p.go('crank', 'Crank_Outside')
p.go('wait', 'Outside_Cradle', 1)
p.go('shot', '17_Across', 14, 4)
p.go('walk', 1900, 4545, SECOND)
p.go('walk', 900, 4440, SECOND)
p.go('shot', '18_AnotherWall', 160, 2)
p.go('walk', -330, 4250, SECOND)
p.go('expect', 'Sphere_Lookout')
p.go('walk', -966, 4175, SECOND)
p.go('shot', '19_Model', 90, -14)
p.go('walk', -1400, 4150, SECOND)
p.go('walk', -1400, 3880, SECOND)
p.go('shot', '20_WeightsBelow', -104, -36)
p.go('walk', -1790, 4030, SECOND)
p.go('use', 'Lever_Outside')
p.go('wait', 'Door_Outside', 1)
p.go('walk', -1400, 4150, SECOND)
p.go('walk', -966, 4175, SECOND)
p.go('walk', -330, 4320, SECOND)
p.go('walk', EDGE, 4330, SECOND)
p.go('walk', EDGE, 2300, SECOND)
p.go('walk', *d(ways[1], 3300), SECOND)
p.go('walk', *d(ways[1], WALK), SECOND)
p.go('shot', '21_SecondLedge', 30, 4)
along(148, 190, SECOND)
p.go('shot', '22_LongLift', 214, -4)
p.go('walk', *d(LENS, 2812), SECOND)
p.go('use', 'Lever_Wheel_Gate')
p.go('sleep', 5.0)
p.go('shot', '23_GateOpens', 14, 15)
along(201, 262, SECOND)
p.go('walk', *d(275, WALK), SECOND)
p.go('walk', *pat(-60, -1300), SECOND)
p.go('walk', *pat(620, -1300), SECOND)
p.go('walk', *pat(620, -800), SECOND)
p.go('wait', 'Wheel_Shortcut', 1)
p.go('walk', *pat(620, -400), SECOND)
p.go('walk', *STEP_IN, SECOND)
p.go('carrier', 'Paternoster_Wheel', *pat(OUT, COLUMN), SECOND)
p.go('walk', *STAND)
for z in (WINDOW, HIGH):
    p.go('carrier', 'Paternoster_Wheel', *pat(OUT, COLUMN), z)
p.go('walk', *STEP_IN, HIGH)
p.go('walk', *pat(700, 790), HIGH)
p.go('walk', *pat(250, 790), HIGH)
along(-45, -26, HIGH)
p.go('shot', '24_LookingBack', 172, -30)
along(-20, 0, HIGH)
p.go('wait', 'Wheel_Gate', 1)
p.go('walk', 6800, 0, HIGH)
p.go('walk', 7240, 0, HIGH)

# --- Loop L6: from the window down into the hall of counterweights, and once more around ------------------------------------------------------------------------------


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
HX0, HX1, HY0, HY1 = -595, -595, 3580, 1625         # the hoist of place_weights.py at the window and at the top platform, in these coordinates
WTOP = 0                                    # that platform is level with the entrance of this hall
p.go('part', -330, 4100, SECOND)
p.go('walk', -966, 4175, SECOND)
p.go('walk', -1400, 4150, SECOND)
p.go('walk', -1790, 4030, SECOND)
p.go('use', 'Lever_Outside')
p.go('wait', 'Door_Outside', 1)
p.go('walk', -1400, 4150, SECOND)
p.go('walk', -966, 4175, SECOND)
p.go('walk', -330, 4320, SECOND)
p.go('walk', EDGE, 4330, SECOND)
p.go('walk', EDGE, 2300, SECOND)
p.go('walk', *d(ways[1], 3300), SECOND)
p.go('walk', *d(ways[1], WALK), SECOND)
along(148, 190, SECOND)
p.go('walk', *d(LENS, 2812), SECOND)
p.go('use', 'Lever_Wheel_Gate')             # gives the hoist its power
p.go('wait', 'Weights_Hoist_Gate', 1)
along(190, 148, SECOND)
p.go('walk', *d(ways[1], WALK), SECOND)
p.go('walk', *d(ways[1], 3300), SECOND)
p.go('walk', EDGE, 2300, SECOND)
p.go('walk', EDGE, 4330, SECOND)
p.go('walk', -330, 4320, SECOND)
p.go('walk', -966, 4175, SECOND)
p.go('walk', HX0, 4000, SECOND)
p.go('walk', HX0, HY0, SECOND)
p.go('shot', 'L6_1_TheHoist', -92, -24)
p.go('use', 'Button_Weights_Hoist')
p.go('ride', 'Weights_Hoist', 0.5, 'L6_2_BackInside', -150, -22)
p.go('wait', 'Weights_Hoist', 1)
p.go('walk', HX1, 1300, WTOP)
p.go('shot', 'L6_3_WhereICameFrom', 86, 36)
p.go('walk', -670, 740, WTOP)               # over to the door, as the first time
p.go('walk', -670, 0, WTOP)
p.go('walk', -240, 0, WTOP)
p.go('walk', 300, 0, WTOP)
p.go('shot', 'L6_4_TheWheelAgain', 0, 6)
p.go('walk', -240, 0, WTOP)
p.go('walk', -670, 0, WTOP)
p.go('walk', -670, 740, WTOP)
p.go('walk', HX1, 1300, WTOP)
p.go('walk', HX1, HY1, WTOP)
p.go('use', 'Button_Weights_Hoist')
p.go('wait', 'Weights_Hoist', 0)
p.go('walk', HX0, 4000, SECOND)
p.go('walk', -330, 4320, SECOND)
p.go('walk', EDGE, 4330, SECOND)
p.go('walk', EDGE, 2300, SECOND)
p.go('walk', *d(ways[1], 3300), SECOND)
p.go('walk', *d(ways[1], WALK), SECOND)
p.go('shot', 'L6_5_Hall', 30, 4)
p.go('done')
write_loop('L6', 'Sphere_Lookout', p.route)
p.route = main_route

p.reflection('Wheel_Entry', 330, 0, 180, 450)
p.reflection('Wheel_Hall', 5500, -900, 700, 5200)
p.reflection('Wheel_Base', 4700, -900, BASE + 260, 2600)
p.reflection('Wheel_Hub', MX, 0, 60, 700)
for name, z in zip(('First', 'Second', 'Top'), FLOORS):
    p.reflection(f'Wheel_Landing_{name}', *pat(700, 250), z + 180, 700)
p.bench('423_Wheel', 960, 0, 165, 0, 8)
p.bench('467_LedgeGone', *d(55, WALK), SECOND + 165, 150, -8)
p.bench('424_Clamp', 5200, -560, BASE + 165, 172, 16)
p.bench('425_FarSide', *d(20, WALK), 165, 200, 8)
p.bench('426_Lever', *d(LENS, 2812), SECOND + 165, 14, 12)
p.bench('427_Top', *d(-26, WALK), HIGH + 165, 172, -30)
RESULT = p.finish()
