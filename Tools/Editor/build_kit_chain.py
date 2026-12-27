"""Builds what is special about the place `chain` in /Game/Stratum/Greybox: a cable car, its cable, and the hollow tower it stops in. Safe to run again.
Needs build_kit.py, build_kit_things.py and the file build_kit_stacks.py (for its class Cells only). Units are cm. The sizes at the top are also read by place_chain.py.

The tower is a shell of 24 flat sides around the Z axis, narrowest at z = 0 and wider above and below, open at both ends. All of its parts have their origin in the
axis of the tower and lie at +X, so placing one means: yaw = the direction of its middle.

SM_Chain_Shell_A/B/C   one side, 160 m high, with a rib on its first edge. A is nearly whole, B is torn open above and far below, C is open around z = 0
SM_Chain_Gate          two sides with an opening from 0 to 2500, for the cars
SM_Chain_Ledge         one side of the ledge along the shell, the top at z = 0
SM_Chain_Steps         the same as stairs, 300 up from the first edge to the second one
SM_Chain_Broken        the same as Ledge, with a gap of about 280 in the middle
SM_Chain_Dock          the platform at which the cars stop, between them and the middle. From its -Y end a way leads to the ledge 15 degrees further back. Top at -0.7
SM_Chain_Weight        hangs in the tower and keeps the cable tight. Origin in the middle of its underside
SM_Chain_Weight_Ropes  the ropes that hold it, origin on its top
SM_Chain_Car           open car with its arm and the carriage on the cable. Origin in the middle of the floor. Open in the middle of -X and +X
SM_Chain_Car_Floor     planks and a bench of the car
SM_Chain_Car_Lamp      lamp below its roof
SM_Chain_Cable         two cables and the rope that pulls, for a whole ride, with a bit more at both ends. Origin where the floor of the car is when it begins
SM_Chain_Chimes        pieces of pipe on strings, for the wind. Origin where they hang from
SM_Chain_Portal        what holds the cable at the end of a ride. Origin on the floor, the cars on both sides at y = -SIDE and SIDE
SM_Chain_Front_A/B     a piece of the wall where the line ends, FRONT large, with deep niches. Faces +X, origin at the bottom center in the plane of its face
SM_Chain_Front_Top     the same as its upper end: nothing in it is equally high
SM_Chain_Shelf         the hall at the end is where people left their luggage: 200 wide, 60 deep, 310 high, boards at BOARDS. Origin on the floor in the middle of its back, +X out of the wall
SM_Chain_Bundles       what lies on 190 of a board: sacks, a rolled blanket, a pile. Origin on the board, in the middle of its back edge
SM_Chain_Tags          paper on strings that hangs from the edges of its boards. Origin as the shelf
SM_Chain_Boards        painted boards for the lower part of a wall, 100 wide, 136 high, +X out of the wall
M_Chain_Plaster has no mesh of its own: place_chain.py gives it to the walls of that hall. surface_lib.py leaves it alone.
"""
import importlib
import math
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
import build_kit_stacks
importlib.reload(kit_lib)       # an open editor would keep the old version
importlib.reload(build_kit_stacks)
from build_kit_stacks import Cells
from kit_lib import Shape, existing, material, report, static_mesh

SIDES = 24
STEP = 360 / SIDES                      # degrees of one side
HALF = math.radians(STEP / 2)
WAIST, FLARE = 3400.0, 0.1336           # the shell: half its width at z = 0, and how fast it grows
LOW, HIGH, BAND = -8000, 7500, 500
SHELL = 45                              # how thick
GATE = (0, 2500)

LEDGE_IN, LEDGE_OUT, LEDGE_THICK = 3165.0, 3385.0, 36
UP = 300                                # of one side of stairs

SIDE = 330                              # the two cars pass each other at y = -SIDE and SIDE
CAR = (400, 300)                        # along the way and across
HANG = 430                              # from the floor of the car up to the cable
RIDE, RISE, SAG = 14400.0, 700.0, 620.0         # along x, up, and how far the cable hangs through below a straight line
REST = 500                              # so far behind the place of the car the cable rests on its portal

DOCK_CAR = 2800                         # middle of the car at the dock, from the axis
DOCK = (2000, 2592, 740)                # the platform: x from, x to, half of its width

WEIGHT_R, WEIGHT_H, WEIGHT_ROPE = 480, 2400, 2375

FRONT = (3000, 4200, 900)               # along Y, high, and how deep its niches reach
FRONTS = (('A', 5), ('B', 8), ('Top', 14))              # name and seed
BOARDS = (12.0, 92.0, 172.0, 252.0)     # upper sides of the boards of the shelf
SHELF_TOP = 312.6                       # and of the one on its posts


def shell(z):
    """Half the width of the tower at this height, to the middle of a side."""
    return math.sqrt(WAIST * WAIST + FLARE * z * z)


def cable(x):
    """Height of the car above where it started, x along the ride. Also a bit before 0 and behind RIDE."""
    if x < 0 or x > RIDE:               # straight on from there
        end = 0.0 if x < 0 else RIDE
        slope = (RISE - 4 * SAG * (1 - 2 * end / RIDE)) / RIDE
        return cable(end) + slope * (x - end)
    t = x / RIDE
    return RISE * t - 4 * SAG * t * (1 - t)


# --- The shell --------------------------------------------------------------------------------------------------------


class Side(Cells):
    """Cells, seen from the axis: `turn` is the direction of what is added, in degrees."""
    turn = 0.0

    def add(self, points, normal, shades):
        a = math.radians(self.turn)
        c, k = math.cos(a), math.sin(a)
        self.face([(x * c - y * k, x * k + y * c, z) for x, y, z in points], (normal[0] * c - normal[1] * k, normal[0] * k + normal[1] * c, normal[2]), shades)

    def beam(self, a, b, wide, high, shade, ends=False):
        """A bar from a to b, upright sides."""
        d = [b[k] - a[k] for k in range(3)]
        far = math.sqrt(sum(v * v for v in d))
        d = [v / far for v in d]
        flat = math.hypot(d[0], d[1])
        s = (-d[1] / flat, d[0] / flat, 0.0) if flat > 1e-6 else (0.0, 1.0, 0.0)
        u = (d[1] * s[2] - d[2] * s[1], d[2] * s[0] - d[0] * s[2], d[0] * s[1] - d[1] * s[0])
        w, h = wide / 2, high / 2
        corner = lambda p, i, j: tuple(p[k] + s[k] * w * i + u[k] * h * j for k in range(3))
        for n, (i0, j0), (i1, j1) in ((s, (1, -1), (1, 1)), (tuple(-v for v in s), (-1, -1), (-1, 1)), (u, (-1, 1), (1, 1)), (tuple(-v for v in u), (-1, -1), (1, -1))):
            self.add((corner(a, i0, j0), corner(b, i0, j0), corner(b, i1, j1), corner(a, i1, j1)), n, shade)
        if ends:
            for p, n in ((a, tuple(-v for v in d)), (b, tuple(d))):
                self.add((corner(p, -1, -1), corner(p, 1, -1), corner(p, 1, 1), corner(p, -1, 1)), n, shade)


def side(s, r, state):
    """One side in the direction s.turn. `state(band, half)`: is there a panel. The rib stands on its first edge."""
    T = math.tan(HALF)
    bands = (HIGH - LOW) // BAND
    there = [[state(b, h) for h in (0, 1)] for b in range(bands)]
    lean = lambda z: FLARE * z / shell(z)               # how much wider per cm
    for b in range(bands):
        z0, z1 = LOW + b * BAND, LOW + (b + 1) * BAND
        r0, r1 = shell(z0), shell(z1)
        k = lean((z0 + z1) / 2)
        n = math.hypot(1, k)
        for h in (0, 1):
            if not there[b][h]:
                continue
            f0, f1 = h - 1, h
            at = lambda q, f, d: ((r0, r1)[q] + d, f * (r0, r1)[q] * T, (z0, z1)[q])
            tone = r.uniform(0.74, 1.0)
            s.part(1000, r.randrange(1 << 20))
            s.add((at(0, f0, 0), at(0, f1, 0), at(1, f1, 0), at(1, f0, 0)), (-1 / n, 0, k / n), tone)
            s.add((at(0, f0, SHELL), at(0, f1, SHELL), at(1, f1, SHELL), at(1, f0, SHELL)), (1 / n, 0, -k / n), tone)
            for gone, normal, q in ((b + 1 == bands or not there[b + 1][h], (0, 0, 1), ((1, f0), (1, f1))), (b == 0 or not there[b - 1][h], (0, 0, -1), ((0, f0), (0, f1))),
                                    (h == 0 or not there[b][0], (0, -1, 0), ((0, f0), (1, f0))), (h == 1 or not there[b][1], (0, 1, 0), ((0, f1), (1, f1)))):
                if gone:                                # the broken edge
                    s.add((at(*q[0], 0), at(*q[1], 0), at(*q[1], SHELL), at(*q[0], SHELL)), normal, 0.5 * tone)
            s.part(16, r.randrange(1 << 20))
            for f, wide in ((f0 + 0.33, 9), (f0 + 0.67, 9)):            # fins
                for d, out in ((0, -1), (SHELL, 1)):
                    a0, a1 = at(0, f, d), at(1, f, d)
                    p = lambda a, i, e: (a[0] + out * e, a[1] + i * wide, a[2])
                    s.add((p(a0, -1, 15), p(a0, 1, 15), p(a1, 1, 15), p(a1, -1, 15)), (out, 0, 0), tone)
                    for i in (-1, 1):
                        s.add((p(a0, i, 0), p(a0, i, 15), p(a1, i, 15), p(a1, i, 0)), (0, i, 0), 0.7 * tone)
            s.part(12, r.randrange(1 << 20))
            for d, out in ((0, -1), (SHELL, 1)):                        # a lip along the joint
                a, c = at(0, f0, d), at(0, f1, d)
                s.add(((a[0] + out * 9, a[1], z0 + 6), (c[0] + out * 9, c[1], z0 + 6), (c[0] + out * 9, c[1], z0 + 30), (a[0] + out * 9, a[1], z0 + 30)), (out, 0, 0), 0.62 * tone)
                for z, up in ((z0 + 6, -1), (z0 + 30, 1)):
                    s.add(((a[0], a[1], z), (c[0], c[1], z), (c[0] + out * 9, c[1], z), (a[0] + out * 9, a[1], z)), (0, 0, up), 0.5 * tone)


def rib(s, top, skip=None):
    """In the direction s.turn, from below up to `top`."""
    s.part(1000, 7)
    for b in range((HIGH - LOW) // BAND):
        z0, z1 = LOW + b * BAND, LOW + (b + 1) * BAND
        if z0 >= top:
            break
        if skip and skip[0] <= z0 < skip[1]:
            continue
        r0, r1 = shell(z0) / math.cos(HALF), shell(z1) / math.cos(HALF)
        p = lambda q, d, y: ((r0, r1)[q] + d, y, (z0, z1)[q])
        for d, n, shade in ((-26, (-1, 0, 0), 0.8), (150, (1, 0, 0), 0.8)):
            s.add((p(0, d, -34), p(0, d, 34), p(1, d, 34), p(1, d, -34)), n, shade)
        for y in (-34, 34):
            s.add((p(0, -26, y), p(0, 150, y), p(1, 150, y), p(1, -26, y)), (0, y / 34, 0), 0.66)
        if z1 >= top or skip and z1 == skip[0]:
            s.add((p(1, -26, -34), p(1, 150, -34), p(1, 150, 34), p(1, -26, 34)), (0, 0, 1), 0.8)
        if skip and z0 == skip[1]:
            s.add((p(0, -26, -34), p(0, 150, -34), p(0, 150, 34), p(0, -26, 34)), (0, 0, -1), 0.4)


def rings(s, levels, high=70, inside=11, out=105):
    T = math.tan(HALF)
    s.part(1000, 9)
    for z in levels:
        r0 = shell(z)
        a, b = r0 - inside, r0 + out
        w = lambda x: x * T
        for x, n in ((a, (-1, 0, 0)), (b, (1, 0, 0))):
            s.add(((x, -w(x), z), (x, w(x), z), (x, w(x), z + high), (x, -w(x), z + high)), n, 0.78)
        for q, n, shade in ((z, (0, 0, -1), 0.4), (z + high, (0, 0, 1), 0.85)):
            s.add(((a, -w(a), q), (a, w(a), q), (b, w(b), q), (b, -w(b), q)), n, shade)


RINGS = (-6000, -4000, -2070, 0, 2500, 4500, 6500)


def shell_side(letter):
    r = random.Random({'A': 3, 'B': 11, 'C': 23}[letter])
    top = {'A': 7500, 'B': 6500, 'C': 7000}[letter]
    holes = {'A': ((5600, 700, 0.5),), 'B': ((3300, 950, 0.95), (-3300, 800, 0.9), (5600, 900, 0.4)), 'C': ((0, 480, 1.0), (4900, 1500, 0.72), (-5200, 700, 0.6))}[letter]
    ragged = [r.choice((0, 1, 2, 3)) for _ in (0, 1)]

    def state(b, h):
        z = LOW + (b + 0.5) * BAND
        if z > top - ragged[h] * BAND:
            return False
        for middle, reach, chance in holes:
            if abs(z - middle) < reach and r.random() < chance:
                return False
        return r.random() > (0.05 if abs(z) < 2500 else 0.12)

    s = Side()
    side(s, r, state)
    s.turn = -STEP / 2
    rib(s, top)
    s.turn = 0.0
    rings(s, [z for z in RINGS if z < top and not (letter == 'C' and z == 0)])      # C is open there
    return s


def gate():
    r = random.Random(41)
    s = Side()
    for turn in (-STEP / 2, STEP / 2):
        s.turn = turn
        side(s, r, lambda b, h: not GATE[0] <= LOW + b * BAND < GATE[1] and (LOW + b * BAND < 5500 or r.random() < 0.6))
        rings(s, [z for z in RINGS if not GATE[0] < z < GATE[1] and z != 0])
        rings(s, (GATE[0] - 90, GATE[1] - 1), 90, 70, 190)              # sill and head are heavier
    s.turn = 0.0
    rib(s, 7000, GATE)
    s.turn = -STEP
    rib(s, 7500)
    for y in (-1, 1):                   # the frame at both sides
        s.turn = 0.0
        s.part(1000, 12)
        for z in range(GATE[0], GATE[1], BAND):
            w = shell(z) * math.sin(2 * HALF) - 60
            x = shell(z) * math.cos(2 * HALF) + 172                 # outside, the way to the ledge goes past it
            s.beam((x, y * w, z), (x, y * w, z + BAND), 60, 260, 0.7)
    return s


# --- The ledge ----------------------------------------------------------------------------------------------------------


def corner(r, a, z):
    """Point at the distance r of the middle of a side, `a` from -1 to 1 along it."""
    return r, r * math.tan(HALF) * a, z


def deck(s, a0, a1, z0=0.0, z1=0.0, thick=LEDGE_THICK, shade=1.0, inner=LEDGE_IN, outer=LEDGE_OUT):
    """A piece of the ledge from a0 to a1, from height z0 to z1."""
    p = lambda r, q, d: corner(r, (a0, a1)[q], (z0, z1)[q] - d)
    w = math.tan(HALF) * inner * (a1 - a0)
    n = math.hypot(w, z1 - z0)
    up = (0, -(z1 - z0) / n, w / n)
    s.add((p(inner, 0, 0), p(inner, 1, 0), p(outer, 1, 0), p(outer, 0, 0)), up, shade)
    s.add((p(inner, 0, thick), p(inner, 1, thick), p(outer, 1, thick), p(outer, 0, thick)), tuple(-v for v in up), 0.4 * shade)
    for r, nx in ((inner, -1), (outer, 1)):
        s.add((p(r, 0, 0), p(r, 1, 0), p(r, 1, thick), p(r, 0, thick)), (nx, 0, 0), 0.75 * shade)
    for q, ny in ((0, -1), (1, 1)):
        s.add((p(inner, q, 0), p(outer, q, 0), p(outer, q, thick), p(inner, q, thick)), (0, ny, 0), 0.6 * shade)


def brackets(s, places, top):
    """Slanted, from the shell out to below the inner edge."""
    s.part(1000, 3)
    for a, z in places:
        x0, y, _ = corner(LEDGE_IN + 30, a, 0)
        x1 = LEDGE_OUT + 26
        for i in (-1, 1):
            s.add(((x0, y + i * 14, z - top), (x1, y + i * 14, z - top), (x1, y + i * 14, z - top - 210), (x0, y + i * 14, z - top - 26)), (0, i, 0), 0.6)
        n = math.hypot(184, x1 - x0)
        s.add(((x0, y - 14, z - top - 26), (x0, y + 14, z - top - 26), (x1, y + 14, z - top - 210), (x1, y - 14, z - top - 210)), (-184 / n, 0, -(x1 - x0) / n), 0.45)
        s.add(((x0, y - 14, z - top), (x0, y + 14, z - top), (x0, y + 14, z - top - 26), (x0, y - 14, z - top - 26)), (-1, 0, 0), 0.7)


LONG = 2 * LEDGE_OUT * math.tan(HALF)


def flat_hull(c, a0=-1.0, a1=1.0):
    y0, y1 = (LEDGE_OUT * math.tan(HALF) * a for a in (a0, a1))
    c.box((LEDGE_IN + LEDGE_OUT) / 2, (y0 + y1) / 2, -LEDGE_THICK / 2, LEDGE_OUT - LEDGE_IN, y1 - y0, LEDGE_THICK)


def ledge():
    s, c = Side(), Shape()
    s.part(1000, 1)
    deck(s, -1, 1)
    brackets(s, ((-0.62, 0), (0.62, 0)), LEDGE_THICK)
    s.part(8, 2)
    deck(s, -0.995, -0.97, 1.4, 1.4, 2, 0.6)                # a joint in the floor
    flat_hull(c)
    return s, c


def steps():
    s, c = Side(), Shape()
    n = 15
    rise = UP / n
    s.part(1000, 1)
    deck(s, -1, 1, -4, UP - 24, 44, 0.8)                    # what the steps lie on, also what is left of them far away
    s.part(14, 2)
    for i in range(n):
        a0, a1, z = -1 + 2 * i / n, -1 + 2 * (i + 1) / n, rise * (i + 1)
        q = lambda r, a, h: corner(r, a, h)
        IN, OUT = LEDGE_IN - 3, LEDGE_OUT - 18
        s.add((q(IN, a0 - 0.012, z), q(IN, a1, z), q(OUT, a1, z), q(OUT, a0 - 0.012, z)), (0, 0, 1), 1.0)
        s.add((q(IN, a0, z - rise - 5), q(OUT, a0, z - rise - 5), q(OUT, a0, z - 5), q(IN, a0, z - 5)), (0, -1, 0), 0.55)
        s.add((q(IN, a0 - 0.012, z - 5), q(OUT, a0 - 0.012, z - 5), q(OUT, a0 - 0.012, z), q(IN, a0 - 0.012, z)), (0, -1, 0), 0.95)
        s.add((q(IN, a0 - 0.012, z), q(IN, a1, z), q(IN, a1, z - 30), q(IN, a0 - 0.012, z - 30)), (-1, 0, 0), 0.7)
    brackets(s, ((-0.62, 0.19 * UP - 26), (0.62, 0.81 * UP - 26)), 44)
    slope = lambda a, up: corner(LEDGE_IN + 9, a, UP * (a + 1) / 2 + up)
    s.part(1000, 4)
    s.beam(slope(-1, 108), slope(1, 108), 7, 9, 0.5)        # railing towards the middle
    s.part(1000, 5)
    wall = lambda a, up: corner(LEDGE_OUT - 9, a, UP * (a + 1) / 2 + up)
    s.beam(wall(-1, 42), wall(1, 42), 18, 132, 0.85, True)  # and a parapet at the shell
    s.part(9, 6)
    s.beam(slope(-1, 62), slope(1, 62), 5, 5, 0.45)
    for i in range(6):
        a = -0.94 + 1.88 * i / 5
        s.beam(slope(a, 4), slope(a, 106), 6, 6, 0.45)
    y = LEDGE_IN * math.tan(HALF)
    long, lean = math.hypot(2 * y, UP), math.degrees(math.atan2(UP, 2 * y))
    c.box((LEDGE_IN + LEDGE_OUT) / 2, 0, UP / 2 + 10 - 15 / math.cos(math.radians(lean)), long, LEDGE_OUT - LEDGE_IN, 30, pitch=lean, yaw=90)
    c.box(LEDGE_IN + 9, 0, UP / 2 + 56, long, 8, 118, pitch=lean, yaw=90)
    c.box(LEDGE_OUT - 9, 0, UP / 2 + 56, long, 18, 118, pitch=lean, yaw=90)
    return s, c


GAP = (-0.325, 0.345)                   # of the broken ledge, as parts of half a side


def broken():
    s, c = Side(), Shape()
    s.part(1000, 1)
    deck(s, -1, GAP[0])
    deck(s, GAP[1], 1)
    s.part(16, 2)                       # what is left at the edges, each piece a bit lower
    deck(s, GAP[0], GAP[0] + 0.07, -16, -20, 20, 0.6, LEDGE_IN + 90, LEDGE_OUT - 30)
    deck(s, GAP[1] - 0.05, GAP[1], -18, -14, 18, 0.6, LEDGE_IN + 20, LEDGE_OUT - 110)
    s.part(6, 3)
    for a, way, x in ((GAP[0], 1, 3210), (GAP[0], 1, 3248), (GAP[0], 1, 3345), (GAP[1], -1, 3190), (GAP[1], -1, 3302), (GAP[1], -1, 3331)):       # iron that was in it
        s.beam(corner(x, a - way * 0.01, -22), corner(x + 4, a + way * 0.075, -34), 3, 3, 0.2, True)
    brackets(s, ((-0.72, 0), (0.72, 0)), LEDGE_THICK)
    flat_hull(c, -1, GAP[0])
    flat_hull(c, GAP[1], 1)
    return s, c


def dock():
    s, c = Side(), Shape()
    x0, x1, w = DOCK
    outer = [(x1, -540.0), (x1, -w), (3270.0, -876.0), (3262.0, -540.0)]            # the way to the ledge
    top = -0.7

    def slab(points, z0, z1, shade=1.0):
        s.add([(*q, z1) for q in points], (0, 0, 1), shade)
        s.add([(*q, z0) for q in points], (0, 0, -1), 0.4 * shade)
        middle = [sum(q[k] for q in points) / len(points) for k in (0, 1)]
        for a, b in zip(points, points[1:] + points[:1]):
            n = (b[1] - a[1], a[0] - b[0])
            far = math.hypot(*n)
            n = (n[0] / far, n[1] / far)
            if (a[0] - middle[0]) * n[0] + (a[1] - middle[1]) * n[1] < 0:
                n = (-n[0], -n[1])
            s.add(((*a, z0), (*b, z0), (*b, z1), (*a, z1)), (*n, 0), 0.75 * shade)

    s.part(1000, 1)
    slab([(x0, -w), (x1, -w), (x1, w), (x0, w)], top - 40, top)
    slab(outer, top - 40, top)
    s.part(1000, 2)                     # long beams below, from the shell to the inner edge, on both sides of the cars
    for y in (-690, 0, 690):
        deep = 3410 if y else x1 + 20
        s.beam((x0 + 40, y, top - 40 - 45), (deep, y, top - 40 - 45), 60, 90, 0.65, True)
    for y in (-690, 690):
        s.beam((x0 + 330, y, top - 150), (3404, y, top - 640), 40, 56, 0.6)
    s.part(1000, 3)
    for x in (x0 + 90, x1 - 90):
        s.beam((x, -w + 20, top - 70), (x, w - 20, top - 70), 40, 60, 0.6, True)
    s.part(6, 4)
    s.beam((x1 - 7, -w + 230, top - 5), (x1 - 7, w - 20, top - 5), 15, 16, 0.55)            # edge towards the cars
    c.box((x0 + x1) / 2, 0, top - 20, x1 - x0, 2 * w, 40)
    c.box((x1 + 3266) / 2, -(540 + 740) / 2, top - 20, 3266 - x1, 200, 40)
    c.box(3080, -775, top - 20, 370, 150, 40, yaw=-11.3)
    return s, c


# --- The weight ------------------------------------------------------------------------------------------------------------


def weight():
    """A stack of heavy plates, eight sides."""
    r = random.Random(8)
    s = Side()
    n = 8
    t = math.tan(math.pi / n)
    z = 0.0
    layers = [(300, 330, 90), (330, WEIGHT_R - 20, 170)]
    while sum(q[2] for q in layers) < WEIGHT_H - 260:
        layers.append((WEIGHT_R - r.choice((0, 0, 8, 26)),) * 2 + (r.choice((130, 170, 170, 210)),))
        layers.append((WEIGHT_R - 74,) * 2 + (17,))             # a gap one could put a hand in
    layers.append((WEIGHT_R - 40, 330, WEIGHT_H - sum(q[2] for q in layers)))
    joints = []
    for i, (r0, r1, high) in enumerate(layers):
        s.part(1000, i)
        shade = 0.22 if high < 20 else r.uniform(0.72, 1.0)
        joints.append((z, high, r0, r1))
        last = layers[i - 1][1] if i else 0
        after = layers[i + 1][0] if i + 1 < len(layers) else 0
        for q in range(n):
            s.turn = 360 / n * (q + 0.5)
            k = (r1 - r0) / high
            m = math.hypot(1, k)
            s.add(((r0, -r0 * t, z), (r0, r0 * t, z), (r1, r1 * t, z + high), (r1, -r1 * t, z + high)), (1 / m, 0, -k / m), shade)
            if last < r0:
                s.add(((last, -last * t, z), (last, last * t, z), (r0, r0 * t, z), (r0, -r0 * t, z)) if last else ((0, 0, z), (r0, r0 * t, z), (r0, -r0 * t, z)), (0, 0, -1), 0.35)
            if after < r1:
                e = z + high
                s.add(((after, -after * t, e), (after, after * t, e), (r1, r1 * t, e), (r1, -r1 * t, e)) if after else ((0, 0, e), (r1, r1 * t, e), (r1, -r1 * t, e)), (0, 0, 1), 0.85)
        z += high
    s.turn = 0.0
    s.part(1000, 50)                    # straps that hold the plates together
    for q in range(4):
        s.turn = 45 + 90 * q
        s.beam((WEIGHT_R + 8, 0, 300), (WEIGHT_R + 8, 0, WEIGHT_H - 200), 60, 18, 0.35, True)
    s.part(500, 51)                     # shoes under the straps at every gap, with a bolt on both sides, and lugs on the other four sides, by which every plate was lifted
    for i, (z, high, r0, r1) in enumerate(joints):
        if 300 < z < WEIGHT_H - 220 and high < 20:
            for q in range(4):
                s.turn = 45 + 90 * q
                s.beam((WEIGHT_R + 9, 0, z + high / 2 - 26), (WEIGHT_R + 9, 0, z + high / 2 + 26), 118, 12, 0.42, True)
                for y in (-44, 44):
                    s.beam((WEIGHT_R + 14, y, z + high / 2), (WEIGHT_R + 22, y, z + high / 2), 15, 15, 0.55, True)
        elif 120 < high and z > 200 and r0 == r1:
            for q in range(4):
                s.turn = 90 * q
                for y in (-118, 118):
                    s.beam((r0 + 1.5, y, z + high - 84), (r0 + 1.5, y, z + high - 20), 58, 5, 0.42, True)           # a plate, two ears on it and the pin between them
                    for e in (-11, 11):
                        s.beam((r0 + 13, y + e, z + high - 74), (r0 + 13, y + e, z + high - 32), 6, 24, 0.5, True)
                    s.beam((r0 + 17, y - 19, z + high - 52), (r0 + 17, y + 19, z + high - 52), 8, 8, 0.62, True)
                    for e, f in ((-23, -78), (23, -78), (-23, -26), (23, -26)):
                        s.beam((r0 + 3, y + e, z + high + f), (r0 + 7, y + e, z + high + f), 7, 7, 0.55, True)
    hull = Shape()
    for a in (0, 45):
        hull.box(0, 0, WEIGHT_H / 2, 2 * WEIGHT_R, 2 * WEIGHT_R * t, WEIGHT_H, yaw=a)
        hull.box(0, 0, WEIGHT_H / 2, 2 * WEIGHT_R * t, 2 * WEIGHT_R, WEIGHT_H, yaw=a)
    return s, hull


def weight_ropes():
    s = Shape()
    for x in (-1, 1):
        for y in (-1, 1):
            s.path([(x * 62, y * 62, -30 + (WEIGHT_ROPE + 30) * i / 8) for i in range(9)], 8.5, 8)
    s.box(0, 0, 20, 260, 260, 60)
    for x in (-1, 1):
        s.box(x * 62, 0, 66, 70, 190, 36, size=20)
    return s


# --- The car ----------------------------------------------------------------------------------------------------------------


def car():
    s, c = Shape(), Shape()
    hx, hy = CAR[0] / 2, CAR[1] / 2
    ROOF = 268
    s.box(0, 0, -17, CAR[0], CAR[1], 22, bevel=2)
    for x in (-hx + 4, hx - 4):
        for y in (-hy + 4, hy - 4):
            s.box(x, y, ROOF / 2 - 6, 8, 8, ROOF, bevel=1)
    for y in (-1, 1):
        s.box(0, y * (hy - 4), ROOF, CAR[0], 9, 12, bevel=1)
        s.box(0, y * (hy - 4), 110, CAR[0], 7, 7, bevel=1.5)
        s.box(0, y * (hy - 4), 60, CAR[0], 5, 5, size=8)
        s.box(0, y * (hy - 4), 12, CAR[0], 4, 22, size=16)
        for x in (-100, 0, 100):
            s.box(x, y * (hy - 4), 54, 5, 5, 112, size=8)
        c.box(0, y * (hy - 4), 60, CAR[0], 9, 132)
    for x in (-1, 1):
        s.box(x * (hx - 4), 0, ROOF, 9, CAR[1], 12, bevel=1)
        for y in (-1, 1):                                   # both ends are open in the middle
            s.box(x * (hx - 4), y * (hy + 75) / 2, 110, 7, hy - 75, 7, bevel=1.5)
            s.box(x * (hx - 4), y * (hy + 75) / 2, 60, 5, hy - 75, 5, size=8)
            s.box(x * (hx - 4), y * 75, 55, 7, 7, 118, bevel=1)
            c.box(x * (hx - 4), y * (hy + 75) / 2, 60, 9, hy - 75, 132)
    s.box(0, 0, ROOF + 9, CAR[0] + 30, CAR[1] + 30, 5, bevel=1)             # roof
    s.box(-30, -28, ROOF + 13, 190, 170, 4, yaw=4, size=8)                  # and a plate somebody put on it later
    for x in (-120, 120):
        s.box(x, 0, ROOF + 18, 12, CAR[1], 14)
    s.box(0, 0, ROOF + 26, 300, 24, 20, bevel=2)
    c.box(0, 0, -17, CAR[0], CAR[1], 34)
    c.box(0, 0, ROOF + 8, CAR[0], CAR[1], 16)
    # The arm, and the carriage on both cables
    s.box(0, 0, (ROOF + HANG) / 2 + 12, 34, 14, HANG - ROOF, bevel=2)
    for x in (-1, 1):
        s.box(x * 60, 0, ROOF + 66, 12, 10, 150, pitch=x * 42, size=14)
    s.box(0, 0, HANG + 26, 150, 14, 24, bevel=2)
    s.box(0, 0, HANG - 30, 46, 22, 16, size=10)                             # clamp on the rope that pulls
    for x in (-52, 0, 52):
        s.tube(x, 0, HANG + 22, 5, 76, 8, roll=90, size=8)
        for y in (-22, 22):
            s.tube(x, y, HANG + 22, 17.5, 9, 12, roll=90, size=12)
            s.tube(x, y, HANG + 22, 21, 3, 12, roll=90, size=12)
    for y in (-36, 36):
        s.box(0, y, HANG + 24, 140, 4, 22, size=10)
    return s, c


def car_floor():
    s, c = Shape(), Shape()
    hx, hy = CAR[0] / 2, CAR[1] / 2
    n = 20
    w = CAR[0] / n
    for i in range(n):
        s.box(-hx + w * (i + 0.5), 0, -3, w - 2.2, CAR[1] - 18, 6, bevel=0.6)
    for y in (-hy + 24, -hy + 40, -hy + 56):                                # a bench along one side
        s.box(20, y, 45, 210, 13, 4, bevel=0.8, size=10)
    for x in (-70, 110):
        s.box(x, -hy + 40, 21, 6, 40, 43, size=10)
    c.box(20, -hy + 40, 23, 210, 45, 47)
    return s, c


def car_lamp():
    return Shape().box(0, 0, 258, 90, 12, 5, bevel=1)


def cable_mesh():
    """The rope that pulls is thicker than it would have to be: it is what is left of all three far away."""
    s = Shape()
    n = 34
    xs = [-REST + (RIDE + 2 * REST) * i / n for i in range(n + 1)]
    s.path([(x, 0, cable(x) + HANG - 30) for x in xs], 4.0, 8)
    for y in (-22, 22):
        s.path([(x, y, cable(x) + HANG) for x in xs], 4.0, 8, size=30)
    return s


def portal():
    s, c = Shape(), Shape()
    top = HANG - 62
    for y in (-1, 1):
        s.box(0, y * 700, (top + 40) / 2, 40, 46, top + 40, bevel=3)
        s.box(0, y * 700, 8, 84, 90, 16, bevel=2, size=20)
        s.box(0, y * 600, top - 92, 24, 20, 280, roll=y * 45, size=20)
        c.box(0, y * 700, 110, 40, 46, 220)
    s.box(0, 0, top, 46, 1446, 48, bevel=3)
    s.box(0, 0, top + 34, 30, 1300, 10, size=14)
    for y in (-SIDE, SIDE):                                                 # the shoes on which the cable lies
        for i in range(5):
            x = -56 + 28 * i
            s.box(x, y, top + 42 - (x / 20) ** 2, 29, 74, 26, pitch=-x * 0.29, size=16)
        for i in (-1, 1):
            s.box(0, y + i * 40, top + 52, 100, 5, 40, size=12)
    for y in (-520, -140, 140, 520):
        s.box(0, y, top + 30, 10, 10, 26, size=8)
    return s, c


CHIMES = 118                            # so far the longest pipe hangs below what they hang from


def chimes():
    """Pieces of pipe on strings, somebody cut them until they sounded right. It hangs from z = 0."""
    s = Shape().path([(0, 0, 0), (0, 0, -22)], 0.5, 6)
    s.tube(0, 0, -23, 13, 1.6, 16, size=10)
    s.path([(0, 0, -23), (0, 0, -58)], 0.35, 6)
    s.tube(0, 0, -59, 4.6, 1.4, 12, size=8)                                 # what strikes them
    s.path([(0, 0, -59), (0, 0, -92)], 0.35, 6)
    s.box(0, 0, -100, 0.6, 11, 17, yaw=20, size=8)                          # and what the wind takes hold of
    for i, long in enumerate((78, 70, 61, 55, 47, 40)):
        t = math.tau * i / 6
        x, y = 10.5 * math.cos(t), 10.5 * math.sin(t)
        s.path([(x, y, -23), (x, y, -34)], 0.35, 6)
        s.path([(x, y, -33), (x, y, -33 - long)], 1.7, 10, size=8)
    return s


# --- Where the line ends ----------------------------------------------------------------------------------------------------


def front(seed, top=False):
    """Five columns of different width that were built on by different people: some stand out, and what is in them has every depth from a panel to a hall without a light.
    Its `lamps` say where one could hang, below the ceiling of a hall: x, y, z."""
    r, rough = random.Random(seed), random.Random(f'rough {seed}')
    wide, high, deep = FRONT
    s = Cells().part(3000, seed)
    s.lamps = []
    widths = [1000, 760, 560, 420, 260]
    r.shuffle(widths)
    lifts = [0.98, 0.66, 0.45, 0.30, 0.14]            # how high the columns of a top are
    r.shuffle(lifts)
    y, columns = -wide / 2, []
    for w, lift in zip(widths, lifts):
        columns.append((y, y + w, r.choice((0, 0, -260, -120, 140, 320)), high * lift if top else high))
        y += w
    for n, (a, b, out, up) in enumerate(columns):
        s.part(3000, r.randrange(1 << 20)).box(-deep - 40, out, a, b, 0, up, 0.62, '-x+x-z', 0.12)
        z = 0.0
        while z < up - 1:
            h = r.choice((300, 480, 700, 1000, 1500))
            if up - z - h < 240:
                h = up - z
            shade, t = r.uniform(0.55, 1.0), r.choice((22, 34, 34, 60))
            kind = r.choices(('hall', 'niche', 'panel', 'slats', 'box'), (34, 18, 32, 6, 10))[0]
            y0, y1, z0, z1 = a + t, b - t, z + t, z + h - t
            s.part(1500, r.randrange(1 << 20)).ring(out, (a, b, z, z + h), (y0, y1, z0, z1), shade)
            d = {'hall': r.uniform(560, deep), 'niche': r.uniform(280, 620), 'slats': 150}.get(kind, r.choice((14, 30, 46)))
            s.inside(out - d, out, y0, y1, z0, z1, 0.5 * shade, 0.02 if kind == 'hall' else 0.07 if kind == 'niche' else 0.2 if d > 60 else 0.62 * shade)
            if kind == 'hall':                              # floors in it, and what stands at its front
                s.lamps.append((out - 0.6 * d, (y0 + y1) / 2, z1 - 30))
                s.part(120, n)
                for q in range(int(z0) + 250, int(z1) - 120, 250):
                    s.box(out - d, out - r.uniform(60, 260), y0, y1, q, q + 22, 0.42 * shade, '-x-y+y', 0.03)
                if r.random() < 0.6:
                    q = r.uniform(y0 + 10, y1 - 60)
                    s.box(out - 90, out - 40, q, q + 46, z0, z1, 0.5 * shade, '-x-z+z')
            elif kind == 'niche':
                s.part(90, n)
                q = r.uniform(y0, y1 - 90)
                s.box(out - d, out - 0.3 * d, q, min(q + r.uniform(60, 200), y1), z0, z0 + (z1 - z0) * r.uniform(0.3, 0.9), 0.5 * shade, '-x-z', 0.14)
            elif kind == 'slats':
                s.part(40, n)
                for q in range(int(z0) + 26, int(z1) - 20, 62):
                    s.box(out - 60, out - 22, y0, y1, q, q + 20, 0.55 * shade, '-x-y+y')
            elif kind == 'panel':
                s.part(60, n)
                for _ in range(3):
                    p, q = r.uniform(y0, y1 - 80), r.uniform(z0, z1 - 80)
                    s.box(out - d, out - d + r.uniform(8, 40), p, min(p + r.uniform(60, 260), y1), q, min(q + r.uniform(60, 240), z1), r.uniform(0.5, 0.9) * shade, '-x')
            else:                                           # something that hangs out over everything below
                s.part(300, r.randrange(1 << 20))
                x = out + r.uniform(160, 420)
                s.box(out - d, x, y0 + 12, y1 - 12, z0 + 0.25 * (z1 - z0), z1, shade, '-x', 0.6 * shade)
                s.box(x - 1, x + 12, y0 + 34, y1 - 34, z0 + 0.45 * (z1 - z0), z0 + 0.62 * (z1 - z0), 0.05, '-x')
            z += h
        if top:                                             # what somebody began above it
            s.part(60, 3)
            for q in (a + 16, b - 16, (a + b) / 2):
                for x in (out - 40, -deep + 60):
                    if r.random() < 0.7:
                        s.box(x - 15, x + 15, q - 15, q + 15, up, up + r.uniform(140, 760), 0.5, '-z')
            if r.random() < 0.7:
                s.box(out - 60, out - 24, a - 60, b + 30, up + 150, up + 190, 0.55, '')
            for _ in range(round((b - a) / 90)):                # and what broke off or was never finished: no edge up here is straight
                w, h, q = rough.uniform(40, 230), rough.uniform(30, 520) * rough.random(), rough.uniform(a, b)
                x = out - rough.choice((0, 0, 90, 260)) - rough.uniform(0, 30)
                s.part(60, rough.randrange(1 << 20)).box(x - rough.uniform(90, 300), x + rough.choice((0, 0, 30)), max(q - w / 2, a + 3), min(q + w / 2, b - 3), up - rough.uniform(30, 150), up + h, rough.uniform(0.5, 1.0), '-x-z')
            q, h = rough.uniform(a + 20, b - 20), rough.uniform(500, 1500)      # one long bar, and what hangs over the edge
            s.part(24, 9).box(out - 130, out - 108, q - 11, q + 11, up, up + h, 0.45, '-z').box(out - 128, out - 112, q - rough.uniform(90, 220), q + rough.uniform(40, 120), up + 0.8 * h, up + 0.8 * h + 14, 0.45, '')
            for _ in range(2):
                q = rough.uniform(a + 20, b - 20)
                s.part(14, _).rod([(out - 60, q, up + 8), (out + 26, q, up + 4), (out + 34, q + rough.uniform(-60, 60), up - rough.uniform(200, 900))], 9, 0.25, 5)
    for i in range(4):                                      # fins between the columns
        q, x = columns[i + 1][0], max(columns[i][2], columns[i + 1][2])
        roof = min(columns[i][3], columns[i + 1][3]) + (r.uniform(100, 500) if top else 0)
        z0 = 0 if top else r.uniform(0, 0.4) * high
        s.part(1200, r.randrange(1 << 20)).box(x - 200, x + r.uniform(70, 190), q - 24, q + 24, z0, roof if top or r.random() < 0.6 else z0 + r.uniform(900, 2000), 0.9, '-x', 0.4)
    for _ in range(2 if top else 4):                        # floors that run through
        a, b = sorted(r.sample(range(6), 2))
        a, b = (columns[a][0], columns[b][0] if b < 5 else wide / 2)
        q, x = r.uniform(200, (0.3 if top else 0.95) * high), max(c[2] for c in columns if c[0] < b and c[1] > a)
        s.part(1200, r.randrange(1 << 20)).box(x - 100, x + r.uniform(50, 230), a - 20, b + 20, q, q + r.choice((22, 34, 80)), 0.95, '-x')
    for _ in range(4):                                      # pipes, held at every second floor
        q, w = r.uniform(-0.48, 0.48) * wide, r.choice((14, 22, 30, 52))
        x = max(c[2] for c in columns if c[0] - w < q < c[1] + w) + w + 90
        roof = min(high, max(c[3] for c in columns if c[0] - w < q < c[1] + w)) * r.uniform(0.6, 1.0)
        z0 = 0 if r.random() < 0.6 else 0.3 * roof
        s.part(2 * w, r.randrange(1 << 20)).rod([(x, q, z0), (x, q, roof - 2 * w), (x - 0.6 * w, q, roof - 0.6 * w), (x - 3 * w - 90, q, roof)], w, 0.55, 8)
        s.part(30, 5)
        for z in range(int(z0) + 200, int(roof) - 100, 620):
            s.box(x - w - 120, x + w + 8, q - w - 8, q + w + 8, z, z + 26, 0.45, '-x')
    return s


def shelf():
    s = Shape()
    for y in (-97.5, 97.5):
        for x in (3, 55):
            s.box(x, y, 155, 5, 5, 310, bevel=0.6, size=40)
        for z in BOARDS:
            s.box(29, y, z - 5.6, 50, 3.4, 6, size=8)
    r = random.Random(3)
    for i, z in enumerate(BOARDS):
        for k in range(3):                                  # three planks, not quite in line
            s.box(10 + 19.6 * k, r.uniform(-1.5, 1.5), z - 1.3 + 0.05 * k, 18.9, 198 + r.uniform(-2, 3), 2.6, yaw=r.uniform(-0.3, 0.3), bevel=0.5, size=40)
    for k in range(3):                                      # and the top, on the posts
        s.box(10 + 19.6 * k, r.uniform(-1.5, 1.5), SHELF_TOP - 1.3 + 0.05 * k, 18.9, 198 + r.uniform(-2, 3), 2.6, yaw=r.uniform(-0.3, 0.3), bevel=0.5, size=40)
    s.box(1.2, 0, 155, 1.6, 9, 330, roll=31, size=12).box(59, 0, 303, 2.4, 200, 11, bevel=0.5, size=30)       # a brace behind, and a board where a number was
    return s, Shape().box(29, 0, 156.3, 58, 200, 312.6)


def bundles():
    s, r = Shape(), random.Random(12)

    def sack(x, y, wide, high, lean):
        """Round and slack, its neck is tied."""
        k, h = wide / 2, high
        s.lathe(x, y, 0, [(0.0, 0.0), (0.72 * k, 0.4), (0.97 * k, 0.16 * h), (k, 0.34 * h), (0.86 * k, 0.56 * h), (0.52 * k, 0.72 * h), (0.17 * k, 0.80 * h), (0.15 * k, 0.83 * h), (0.36 * k, 0.94 * h), (0.27 * k, h), (0.0, 0.96 * h)],
                16, smooth=True, size=40)
        s.box(x + 0.7 * k, y + 0.2 * k, 0.12 * h, 0.7 * k, 0.9 * k, 0.22 * h, yaw=lean, bevel=3.0, size=14)      # a corner of what is in it
        s.tube(x, y, 0.815 * h, 0.19 * k, 1.8, 10, size=6)

    sack(27, -70, 44, 56, 20)
    sack(24, -29, 34, 42, -30)
    s.tube(28, 12, 14, 14, 49, 14, pitch=90, yaw=8, size=26).tube(28, 12, 14, 14.6, 4, 14, pitch=90, yaw=8, size=8).tube(44, 14, 14, 9.5, 18, 12, pitch=90, yaw=8, size=10)      # a blanket, rolled
    sack(30, 50, 40, 46, 50)
    for i in range(5):                                      # and folded ones
        s.box(28 + r.uniform(-2, 2), 81 + r.uniform(-1, 1), 3.1 + 6.0 * i, 42 - i, 26 - 1.2 * i, 5.8, yaw=r.uniform(-4, 4), bevel=2.0, size=30 if i in (0, 4) else 10)
    return s


def tags():
    s, r = Shape(), random.Random(20)
    for z in BOARDS[1:]:
        for y in (-78, -46, -17, 14, 43, 76):
            if r.random() < 0.7:
                y += r.uniform(-11, 11)
                down, turn = r.uniform(3, 19), r.uniform(-35, 35)
                s.box(59.2, y, z - down / 2, 0.25, 0.25, down, size=2).box(59.5, y, z - down - 5.2, 0.3, 6.4, 10.5, yaw=turn, roll=r.uniform(-9, 9), size=10)
    return s


def boards():
    s, r = Shape(), random.Random(6)
    for i in range(8):
        s.box(1.1 + r.uniform(-0.15, 0.15), -43.75 + 12.5 * i, 68, 2.0, 12.1, 128, bevel=0.7, size=40)
    return s.box(0.2, 0, 66, 0.5, 100, 130, size=60).box(2.0, 0, 133, 4.4, 100, 5.4, bevel=0.8, size=40).box(1.8, 0, 7, 3.4, 100, 14, bevel=0.6, size=40)


RESULT = None
if __name__ != 'build_kit_chain':           # place_chain.py only wants the sizes
    concrete, metal, wood, rope, warm = existing('M_Concrete'), existing('M_Metal'), existing('M_Wood'), existing('M_Cable'), existing('M_Light_Warm')
    meshes = {}

    def add(name, shape, mat, collision=None, **options):
        meshes[name] = static_mesh(name, shape, mat, collision, **options)

    for letter in 'ABC':
        add(f'SM_Chain_Shell_{letter}', shell_side(letter), concrete, lod_scale=1.6)
    add('SM_Chain_Gate', gate(), concrete, lod_scale=1.6)
    for name, build in (('Ledge', ledge), ('Steps', steps), ('Broken', broken), ('Dock', dock)):
        shape, hull = build()
        add(f'SM_Chain_{name}', shape, concrete, hull)
    shape, hull = weight()
    add('SM_Chain_Weight', shape, concrete, hull, lods=False)
    add('SM_Chain_Weight_Ropes', weight_ropes(), rope, lod_scale=1.0, thin=12.0)
    shape, hull = car()
    add('SM_Chain_Car', shape, metal, hull, lod_scale=1.5, thin=5.0)
    shape, hull = car_floor()
    add('SM_Chain_Car_Floor', shape, wood, hull, lod_scale=1.5)
    add('SM_Chain_Car_Lamp', car_lamp(), warm, lods=False)
    add('SM_Chain_Cable', cable_mesh(), rope, lod_scale=0.35)
    shape, hull = portal()
    add('SM_Chain_Portal', shape, metal, hull, thin=10.0)
    add('SM_Chain_Chimes', chimes(), metal, lod_scale=1.5)
    for name, seed in FRONTS:
        add(f'SM_Chain_Front_{name}', front(seed, name == 'Top'), concrete, lod_scale=1.4)
    shape, hull = shelf()
    add('SM_Chain_Shelf', shape, wood, hull, lod_scale=1.0)
    add('SM_Chain_Bundles', bundles(), existing('M_Cloth'), lod_scale=1.0)
    add('SM_Chain_Tags', tags(), existing('M_Paper'), lod_scale=1.0)
    add('SM_Chain_Boards', boards(), material('M_Chain_Paint', (0.050, 0.098, 0.084), 0.55, texture='Plaster', tile=200.0), lod_scale=1.0)
    material('M_Chain_Plaster', (0.255, 0.290, 0.270), 0.75, texture='Plaster', tile=400.0, world=True)
    RESULT = report(meshes)
