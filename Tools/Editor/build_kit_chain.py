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
SM_Chain_Weight        hangs in the tower, two of them on one rope. Origin in the middle of its underside, flat on top, where plates can lie
SM_Chain_Weight_Clamp  what the rope is held with on its top
SM_Chain_Plate_1/2/3   a plate that lies on one half of a weight, made of so many slabs. Origin in the axis of the weight, on the underside of its first slab, SLIT above what it lies on. It lies at +Y
SM_Chain_Frame_1/2/3   red iron around it, with the eyes it hangs from at PLATE_EYES. Origin as the plate
SM_Chain_Wheel         the wheel the rope runs over, WHEEL_R from its axis to the rope. Turns around X, origin in its middle. SM_Chain_Wheel_Marks: red pieces on it, so one sees it turn
SM_Chain_Wheel_Rope    the rope on its upper half
SM_Chain_Girder        lattice of GIRDER across the whole tower, along Y, origin in the middle of its underside. Two of them carry the wheel and the hoists
SM_Chain_Hoist         hangs below it, the rope of a plate comes out of it. Origin at the underside of the girder
SM_Chain_Span          a half of the bridge that hangs on a weight: origin in the axis of the tower at the height of its floor, it goes from SPAN[0] to SPAN[1] along X. The weight stands at -Y
SM_Chain_Span_Floor    its planks, SM_Chain_Span_Ropes what holds its far end
SM_Chain_Guide         two posts between which its far end runs, with a tooth for every STEP_UP. Origin as the span
SM_Chain_Drag          chain that hangs from the underside of a weight, DRAG long
SM_Chain_Car           open car with its arm and the carriage on the cable. Origin in the middle of the floor. Open in the middle of -X and +X
SM_Chain_Car_Floor     planks and a bench of the car
SM_Chain_Car_Lamp      lamp below its roof
SM_Chain_Cable         two cables and the rope that pulls, for a whole ride, with a bit more at both ends. Origin where the floor of the car is when it begins
SM_Chain_Chime_Top     what the wind chimes hang from: a disc on a string. Origin where it is tied
SM_Chain_Chime_1..6    a pipe on its string, origin where that begins. SM_Chain_Chime_Heart: what strikes them and what the wind takes hold of
SM_Chain_Portal        what holds the cable at the end of a ride. Origin on the floor, the cars on both sides at y = -SIDE and SIDE
SM_Chain_Front_A/B     a piece of the wall where the line ends, FRONT large, with deep niches. Faces +X, origin at the bottom center in the plane of its face
SM_Chain_Front_Top     the same as its upper end: nothing in it is equally high
SM_Chain_Shelf         the hall at the end is where people left their luggage: 200 wide, 60 deep, 310 high, boards at BOARDS. Origin on the floor in the middle of its back, +X out of the wall
SM_Chain_Bull          wheel at the end of the line, axle Z, with _Marks (painted), _Rope (half around it, open to +X) and _Frame, which carries it. All with the same origin and slope, see BULL
SM_Chain_Wires         pipe, cables and a box along one side of the shell
SM_Chain_Clock         clock of the station, looks to +X, and its _Face
SM_Chain_Bench         260 (Y) of a worn bench of planks on two trestles, origin on the floor in the middle of its back edge, one sits on it looking to +X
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
import build_kit_player as soft
import build_kit_stacks
importlib.reload(kit_lib)       # an open editor would keep the old version
importlib.reload(soft)
importlib.reload(build_kit_stacks)
import rope_look
importlib.reload(rope_look)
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

WEIGHT_R, WEIGHT_H = 480, 2400
WEIGHT_AT = 745.0                       # from the axis of the tower to that of a weight, and so also half as wide as the wheel over them
WHEEL_R = WEIGHT_AT
STEP_UP = 180.0                         # how far the weights move for one slab: as high as a man
SLAB, SLIT = 104, 22                    # a slab of a plate, and the gap between two
PLATE_IN, PLATE_OUT = 54, 438           # it lies beside the rope on one half of a weight
PLATE_EYES = (230, 212)                 # where it hangs from: x = +-, y
GIRDER = (230, 7060, 90, 270)           # x = +-, long, wide, high
SPAN = (276, 3157)                      # the half of the bridge that moves
SPAN_OVER = 1400                        # height of its floor above the underside of the weight it hangs on
TEETH = (-2, 5)                         # so many steps down and up
FINGER = 150                            # above the floor of the bridge: what points at the teeth, so that one sees it over the ledge
STAYS = (1130, 1800, 2470, 3090)        # where the ropes hold it
STAY_Y = 116                            # from the middle of its floor to where they hold it
DRAG = 4200


def plate_high(n):
    return n * SLAB + (n - 1) * SLIT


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
    layers.append((WEIGHT_R - 6, WEIGHT_R - 26, WEIGHT_H - sum(q[2] for q in layers)))         # flat: plates can lie on it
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


ROPES_X = (-54, -18, 18, 54)            # four ropes side by side


def weight_clamp():
    """Four ropes come down side by side and end in a block of iron."""
    s = Shape()
    s.box(0, 0, 22, 190, 84, 44, bevel=4)
    for x in ROPES_X:
        s.tube(x, 0, 74, 17, 62, 12, size=30)
        s.tube(x, 0, 49, 22, 10, 6, size=20)
    for x in (-84, 84):
        for y in (-30, 30):
            s.tube(x, y, 47, 7, 9, 6, size=9)
    return s


# --- The scale: plates, wheel, girders ---------------------------------------------------------------------------------------


def half_round(s, z0, z1, out, inner, shade, edge=9):
    """A slab as wide as one half of a weight: half of its eight sides, with worn edges."""
    t = math.tan(math.pi / 8)

    def line(a):                        # around it, from the cut on one side to the cut on the other
        return ((a, inner), (a, a * t), (a * t, a), (-a * t, a), (-a, a * t), (-a, inner))
    rings = ((z0, out - edge, 0.62), (z0 + edge, out, 1.0), (z1 - edge, out, 1.0), (z1, out - edge, 1.0))
    for (za, oa, sa), (zb, ob, sb) in zip(rings, rings[1:]):
        lower, upper = line(oa), line(ob)
        for i in range(5):
            (x0, y0), (x1, y1) = lower[i], lower[i + 1]
            n = (y1 - y0, x0 - x1)
            far = math.hypot(*n)
            up = (oa - ob) / (zb - za)
            m = math.hypot(1, up)
            s.add(((x0, y0, za), (x1, y1, za), (*upper[i + 1], zb), (*upper[i], zb)), (n[0] / far / m, n[1] / far / m, up / m), (sa * shade, sa * shade, sb * shade, sb * shade))
    q = line(out - edge)
    for z, up, k in ((z1, 1, 0.95), (z0, -1, 0.4)):
        s.add([(*q[i], z) for i in (0, 1, 4, 5)], (0, 0, up), k * shade)
        s.add([(*q[i], z) for i in (1, 2, 3, 4)], (0, 0, up), k * shade)
    s.add(((-out + edge, inner, z0), (out - edge, inner, z0), (out - edge, inner, z1), (-out + edge, inner, z1)), (0, -1, 0), 0.7 * shade)


def plate(n):
    """So many slabs, one can count them from the ledge: dark gaps between them, and none lies quite like the next."""
    s, r = Side(), random.Random(40 + n)
    for i in range(n):
        z, out = i * (SLAB + SLIT), PLATE_OUT - (0, 7, 3)[i]
        s.part(1000, 3 * n + i)
        half_round(s, z, z + SLAB, out, PLATE_IN, r.uniform(0.86, 1.0))
        s.part(1000, 60 + i)            # what lies between them, and below the first one: it always rests SLIT above something
        half_round(s, z - SLIT, z, PLATE_OUT - 74, PLATE_IN + 14, 0.2, 1)
        s.part(26, 80 + i)              # as many strokes as it has slabs, cast into the sides one sees from the ledge
        for x in (-1, 1):
            for k in range(n):
                y = PLATE_IN + 34 + 22 * k
                s.beam((x * (out + 0.5), y, z + 30), (x * (out + 0.5), y, z + SLAB - 30), 9, 5, 0.35, True)
    return s


def plate_frame(n):
    """Red iron that holds the slabs together and hangs from two ropes."""
    s = Shape()
    high = plate_high(n)
    ex, ey = PLATE_EYES
    for y in (ey - 26, ey + 26):                                            # two bars over it, side by side
        s.box(0, y, high + 17, 2 * PLATE_OUT + 34, 15, 34, bevel=2)
    for x in (-1, 1):
        s.box(x * (PLATE_OUT + 9), ey, high / 2 + 14, 14, 74, high + 6, bevel=2)            # down along its sides, to just above what it lies on
        for k in range(n):
            s.tube(x * (PLATE_OUT + 18), ey, k * (SLAB + SLIT) + SLAB / 2, 15, 10, 8, pitch=90, size=16)
        s.box(x * ex, ey, high + 44, 22, 34, 62, bevel=2)                   # the eye
        s.tube(x * ex, ey, high + 66, 12, 62, 10, roll=90, size=20)
        s.box(x * ex, ey, high + 3, 96, 92, 7, bevel=1, size=16)
        for y in (-40, 40):
            for u in (-38, 38):
                s.tube(x * ex + u, ey + y, high + 9, 5, 7, 6, size=6)
    return s


def around_x(s, profile, sides, shade):
    """Turns a line of (radius, x) around the X axis. What lies to the right of the line, seen with the radius up and x to the right, is outside."""
    for (r0, x0), (r1, x1) in zip(profile, profile[1:]):
        n = (x0 - x1, r1 - r0)          # along the radius, along x
        far = math.hypot(*n)
        for i in range(sides):
            a, b = math.tau * i / sides, math.tau * (i + 1) / sides
            m = (a + b) / 2
            p = lambda r, x, t: (x, r * math.cos(t), r * math.sin(t))
            s.face((p(r0, x0, a), p(r0, x0, b), p(r1, x1, b), p(r1, x1, a)), (n[1] / far, n[0] / far * math.cos(m), n[0] / far * math.sin(m)), shade)


def wheel():
    """15 m high: a rim of segments with a groove for four ropes, eight double spokes that run apart towards it, and an axle as thick as a man."""
    s = Side()
    n = 48

    def ring(r0, r1, x0, x1, sides, shade):
        """A closed ring with a square section."""
        around_x(s, [(r0, x1), (r1, x1)], sides, shade)                     # its side at +X
        around_x(s, [(r1, x0), (r0, x0)], sides, shade)
        around_x(s, [(r1, x1), (r1, x0)], sides, shade)                     # outside
        if r0 > 1:
            around_x(s, [(r0, x0), (r0, x1)], sides, 0.7 * shade)           # inside

    s.part(1000, 1)
    ring(660, WHEEL_R - 13, -88, 88, n, 0.8)
    for x in (-80, 80):                 # the two walls of the groove
        ring(WHEEL_R - 14, 800, x - 8, x + 8, n, 0.95)
    s.part(400, 2)                      # hub and axle
    ring(0, 118, -150, 150, 20, 0.8)
    ring(0, 78, -172, 172, 16, 0.7)
    ring(0, 46, -330, 330, 16, 0.8)
    for x in (-91, 91):
        ring(110, 200, x - 13, x + 13, 24, 0.85)
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        at = lambda r, x, turn=0.0: (x, r * math.cos(a + turn), r * math.sin(a + turn))
        for x in (-1, 1):
            s.part(1000, 10 + i)
            for turn in (-0.105, 0.105):
                s.beam(at(150, x * 91, 0.6 * turn), at(664, x * 76, turn), 26, 44, 0.9)
            s.part(60, 30 + i)
            for r in (290, 430, 560):                                       # and what ties them together
                q = (r - 150) / 514
                s.beam(at(r, x * (91 - 15 * q), -0.105 * (0.6 + 0.4 * q)), at(r, x * (91 - 15 * q), 0.105 * (0.6 + 0.4 * q)), 16, 26, 0.75)
        s.part(60, 50 + i)
        for r in (400, 620):
            s.beam(at(r, -70), at(r, 70), 22, 22, 0.6)
    for i in range(n // 2):             # joints of the segments: a plate and four bolts on both sides
        a = math.tau * (i + 0.5) / (n // 2)
        for x in (-1, 1):
            s.part(40, 70 + i % 5)
            s.beam((x * 91, 676 * math.cos(a), 676 * math.sin(a)), (x * 91, 784 * math.cos(a), 784 * math.sin(a)), 9, 62, 0.8, True)
            s.part(9, 80)
            for r in (694, 766):
                for u in (-19, 19):
                    p = (r * math.cos(a) - u * math.sin(a), r * math.sin(a) + u * math.cos(a))
                    s.beam((x * 94, *p), (x * 101, *p), 12, 12, 0.6, True)
    return s


def wheel_marks():
    """Three red clamps over the rim, not evenly spread: nobody sees a round wheel turn."""
    s = Shape()
    for a in (52, 131, 262):
        t = math.radians(a)
        for x in (-99, 99):
            s.box(x, 724 * math.cos(t), 724 * math.sin(t), 12, 172, 118, roll=-a, bevel=2)
        s.box(0, 648 * math.cos(t), 648 * math.sin(t), 208, 18, 96, roll=-a, bevel=2)
    return s


def wheel_rope():
    s = Shape()
    n = 32
    for x in ROPES_X:
        s.path([(x, WHEEL_R * math.cos(math.pi * i / n), WHEEL_R * math.sin(math.pi * i / n)) for i in range(n + 1)], 12, 16, size=40)
    return s


def girder():
    """Four chords and what keeps them apart. In the middle, where the wheel stands on it, its sides are closed."""
    s = Shape()
    _, long, wide, high = GIRDER
    w, n = wide / 2 - 13, 20
    for y in (-1, 1):
        for x in (-1, 1):
            for z in (13, high - 13):
                s.box(x * w, y * long / 4, z, 26, long / 2, 26, bevel=2, size=60)
    bay = long / n
    for i in range(n + 1):
        y = -long / 2 + bay * i
        for x in (-1, 1):
            s.box(x * (w + 1), y, high / 2, 15, 22 if i % 2 else 30, high - 44, bevel=1.5, size=40)
            for z in (24, high - 24):                                       # gussets
                s.box(x * (wide / 2 + 2), y, z, 5, 92, 48, bevel=1, size=22)
        s.box(0, y, high - 12, wide - 40, 20, 14, size=20)
        s.box(0, y, 12, wide - 40, 20, 14, size=20)
        if i < n and not n // 2 - 1 <= i <= n // 2:
            lean = math.degrees(math.atan2(high - 60, bay)) * (1 if i % 2 else -1)
            for x in (-1, 1):
                s.box(x * w, y + bay / 2, high / 2, 13, math.hypot(bay - 30, high - 60), 22, roll=-lean, size=40)
    for x in (-1, 1):
        s.box(x * (w + 3), 0, high / 2, 12, 2 * bay - 24, high - 20, bevel=2, size=60)
        for y in range(-300, 301, 60):
            for z in (30, high - 30):
                s.tube(x * (w + 11), y, z, 5.5, 7, 6, pitch=90, size=8)
    s.box(0, 0, high + 9, wide + 30, 330, 18, bevel=2, size=40)             # the bearing, the axle of the wheel lies 40 above the girder
    for y in (-1, 1):
        s.box(0, y * 104, high + 40, wide - 6, 88, 62, bevel=4, size=40)
        s.tube(0, y * 128, high + 76, 11, 14, 6, size=12)
    s.tube(0, 0, high + 40, 66, wide + 4, 20, pitch=90, size=60)
    s.box(0, 0, high + 100, wide - 6, 190, 40, bevel=8, size=40)
    return s


def hoist():
    """A drum in a frame below the girder."""
    s = Shape()
    s.box(0, 0, -7, 104, 170, 14, bevel=2, size=40)
    for y in (-62, 62):
        s.box(0, y, -52, 74, 12, 78, bevel=2, size=30)
    s.tube(0, 0, -58, 34, 108, 16, roll=90, size=40)
    for y in (-48, 48):
        s.tube(0, y, -58, 43, 8, 16, roll=90, size=20)
    s.box(-58, 0, -44, 36, 60, 46, bevel=3, size=30)
    s.tube(0, 74, -58, 16, 20, 10, roll=90, size=16)
    return s


def drag():
    """Links as long as a man, down into the haze: the lower a side hangs, the more of it lies down there, and so the scale stops somewhere instead of running to its end."""
    s = Shape()
    s.box(0, 0, -12, 210, 210, 24, bevel=3)
    s.box(0, 0, -46, 34, 84, 60, bevel=4, size=50)
    long, wide, thick = 196.0, 112.0, 15.0
    pitch = long - 4 * thick + 3
    r = wide / 2 - thick
    half = long / 2 - thick - r
    for i in range(int(DRAG / pitch)):
        z = -30 - long / 2 - pitch * i
        ring = []
        for k in range(17):             # around once, the last point lies on the first one
            a = math.tau * k / 16
            u, v = r * math.cos(a), r * math.sin(a) + (half if k <= 8 else -half)
            ring.append((u, 0.0, z + v) if i % 2 else (0.0, u, z + v))
        ring[-1] = ring[0]
        s.path(ring, thick, 8, size=60)
    return s


# --- The half of the bridge that hangs on a weight. Seen from the axis of the tower: +X to the ledge, the weight stands at y = -WEIGHT_AT ---------------------------------


def span():
    s, c = Shape(), Shape()
    x0, x1 = SPAN
    W = WEIGHT_AT
    long, mid = x1 - x0, (x0 + x1) / 2
    for y in (-88, 88):                                                     # two beams, each of three plates
        s.box(mid, y, -30, long, 9, 42, size=60)
        s.box(mid, y, -9, long, 26, 5, bevel=1, size=60)
        s.box(mid, y, -54, long, 26, 6, bevel=1, size=60)
    n = 12
    part = (long - 24) / n
    for i in range(n + 1):
        x = x0 + 12 + part * i
        s.box(x, 0, -22, 14, 166, 24, bevel=1.5, size=40)
        s.box(x, -98, 54, 7, 7, 114, bevel=1, size=60)                      # railing, always on the same side as on the other half
        s.box(x, -96, 0, 15, 14, 8, size=8)
        if i < n:
            for t in (-1, 1):
                s.box(x + part / 2, 0, -47 - 3 * t, math.hypot(part, 168), 9, 5, yaw=t * math.degrees(math.atan2(168, part)), size=14)
    for z, h in ((107, 8), (60, 5)):
        s.box(mid, -98, z, long, h, h, bevel=1, size=60)
    s.box(mid, 96, 3, long, 9, 12, bevel=1.5, size=30)
    s.box(x1 - 8, 0, -30, 15, 208, 50, bevel=2, size=60)                    # its end, as wide as what it runs between
    for y in (-1, 1):
        s.box(x1 - 26, y * 104, -20, 40, 8, 76, bevel=2, size=40)
        s.box(x1 - 14, y * 104, 78, 16, 8, 196, bevel=2, size=40)           # and what points at the teeth of the posts: in one line with the thick ones it is level
        s.box(x1 - 7, y * 92, FINGER, 14, 32, 24, bevel=3, size=40)
    for x in STAYS:                                                         # where the ropes hold it: a fork beside the beam, outside of curb and railing
        for y in (-1, 1):
            s.box(x, y * 113, -22, 30, 30, 10, bevel=1, size=30).tube(x, y * STAY_Y, 2, 3.2, 28, 10, roll=90, size=10)
            for q in (-10, 10):
                s.box(x, y * (STAY_Y + q), -3, 24, 3, 32, bevel=0.8, size=20)
    # What it hangs on: a band around the weight above and below, two posts in front of it, and an arm over the bridge
    t = math.tan(math.pi / 8)
    r = WEIGHT_R + 27
    for z in (905, -250):
        for q in range(8):
            a = math.radians(45 * q)
            s.box(r * math.cos(a), -W + r * math.sin(a), z, 2 * r * t + 10, 14, 84, yaw=45 * q + 90, bevel=2, size=60)
            for u in (-150, 150):
                s.tube((r + 9) * math.cos(a) - u * math.sin(a), -W + (r + 9) * math.sin(a) + u * math.cos(a), z, 11, 9, 6, pitch=90, yaw=45 * q, size=14)
    px = WEIGHT_R + 58                                                      # the posts
    for y in (-W - 120, -W + 120):
        s.box(px, y, 340, 42, 46, 1330, bevel=3, size=60)
    for i in range(6):
        z = -200 + 206 * i
        s.box(px, -W, z, 30, 196, 24, bevel=2, size=40)
        s.box(px, -W, z + 103, 16, math.hypot(190, 170), 20, roll=(1 if i % 2 else -1) * math.degrees(math.atan2(170, 190)), size=30)
    top, tip = 930, 26
    for x in (-24, 24):                                                     # the arm: two plates with ribs between them
        s.box(px + x, (-W - 140 + tip) / 2, top, 9, tip + W + 140, 74, bevel=2, size=60)
    for i in range(10):
        s.box(px, -W - 90 + 88 * i, top, 38, 10, 60, size=30)
    a, b = (-W + 143, top - 400), (-90, top - 34)                           # and what holds it up
    s.box(px, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 30, math.dist(a, b), 34, roll=-math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), bevel=2, size=60)
    s.tube(px, 0, top, 30, 72, 14, pitch=90, size=40)                       # the pin from which the ropes go to the bridge
    for x, y0 in ((px, -W + 143), (372, -W + 290)):                         # two beams below its floor, and what stiffens them
        s.box(x, (y0 + 104) / 2, -80, 34, 104 - y0, 44, bevel=3, size=60)
        a, b = (y0 + 6, -250), (-120, -98)
        s.box(x, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 24, math.dist(a, b), 26, roll=-math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), bevel=2, size=50)
    c.box(mid, 0, -30, long, 204, 60)
    c.box(mid, -98, 55, long, 8, 112)
    c.box(px, -W, 340, 60, 300, 1330)
    return s, c


def span_ropes():
    s = Shape()
    px, top = WEIGHT_R + 58, 930
    for i, x in enumerate(STAYS):
        for y in (-1, 1):
            a, b = (px + 14, y * (5 + 6 * i), top), (x, y * STAY_Y, 2)
            s.path([tuple(a[k] + (b[k] - a[k]) * q / 6 for k in range(3)) for q in range(7)], 3.6, 8, size=40)
            d = [b[k] - a[k] for k in range(3)]
            far = math.sqrt(sum(v * v for v in d))
            s.path([tuple(b[k] - d[k] / far * u for k in range(3)) for u in (4, 62)], 7.5, 8, size=20)
    return s


def span_floor():
    s, r = Shape(), random.Random(12)
    x = SPAN[0] + 1.0
    while x < SPAN[1] - 18:
        w = min(r.uniform(21, 27), SPAN[1] - 17 - x)
        s.box(x + w / 2, r.uniform(-1.5, 1.5), -3.2 + r.uniform(-0.35, 0.25), w - r.uniform(0.8, 1.8), 172 + r.uniform(-4, 3), 6, yaw=r.uniform(-0.35, 0.35), bevel=0.8, size=60)
        for y in (-78, 78):
            s.tube(x + w / 2, y, -0.1, 1.3, 0.8, 6, size=2)
        x += w
    return s


def guide():
    """Two posts at the edge of the ledge. A tooth for every step, FINGER higher. The two for a level bridge are thick, and have a shoe on both sides."""
    s = Shape()
    x = SPAN[1] - 2
    low, high = TEETH[0] * STEP_UP - 160, TEETH[1] * STEP_UP + FINGER + 90
    for y in (-1, 1):
        s.box(x, y * 129, (low + high) / 2, 30, 32, high - low, bevel=3, size=60)
        s.box(x - 12, y * 111, (low + high) / 2, 6, 5, high - low - 8, size=30)           # the rail it runs along
        for i in range(TEETH[0], TEETH[1] + 1):
            z = i * STEP_UP + FINGER
            if i:
                s.box(x + 17, y * 137, z, 10, 58, 9, bevel=1.5, size=40)
            else:
                s.box(x + 20, y * 150, z, 16, 84, 24, bevel=3, size=60)
                for up in (-1, 1):
                    s.box(x + 17, y * 129, z + up * 27, 10, 44, 9, bevel=1.5, size=40)
        for z in (420, 980):                                                # to the wall behind the ledge
            s.box(x + 122, y * 129, z, 246, 14, 22, bevel=2, size=40)
            s.box(x + 70, y * 129, z - 55, 12, 12, 156, pitch=-47, size=30)
            s.box(x + 243, y * 129, z, 10, 54, 66, bevel=2, size=30)
        s.box(x + 40, y * 129, -60, 90, 26, 34, bevel=2, size=40)
    s.box(x, 0, high - 24, 26, 286, 40, bevel=3, size=60)
    s.box(x, 0, high + 4, 44, 330, 12, bevel=2, size=40)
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
    for y, z, lean in ((-hy + 24, 45.4, -3), (-hy + 40, 45, 0), (-hy + 56, 45.4, 3)):        # a bench along one side: three planks on two frames
        s.box(20, y, z, 210, 14, 3.6, roll=lean, bevel=1.1, size=10)
    for z, wide in ((66, 11), (84, 11)):                                    # and two to lean against
        s.box(20, -hy + 13.5 - (z - 66) * 0.1, z, 210, 2.8, wide, roll=-6, bevel=0.9, size=10)
    for x in (-70, 20, 110):
        for y in (-hy + 22, -hy + 58):
            s.box(x, y, 20.5, 7, 7, 43, bevel=0.6, size=10)
        s.box(x, -hy + 40, 40, 6, 44, 6, bevel=0.6, size=10).box(x, -hy + 40, 12, 5, 36, 5, bevel=0.6, size=10)
        s.box(x, -hy + 16.2, 66, 7, 3.2, 54, roll=-6, bevel=0.6, size=10)
    s.box(20, -hy + 58, 32, 173, 3, 8, bevel=0.6, size=10)                  # a board between the legs in front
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
        for x in (-17, 17):                                                 # posts of two flanges and a web
            s.box(x, y * 700, (top - 24) / 2, 6, 46, top - 24, bevel=1.2, size=40)
        s.box(0, y * 700, (top - 24) / 2, 30, 9, top - 24, size=40)
        for z in (90, 178, 266):
            s.box(0, y * 700, z, 32, 43, 5, size=14)
        s.box(0, y * 700, 4, 92, 98, 8, bevel=1.5, size=20)                 # on a plate with four bolts and two ribs
        for i in (-1, 1):
            s.box(i * 31, y * 700, 24, 22, 7, 34, size=14)
            for k in (-1, 1):
                s.tube(i * 36, y * 700 + k * 38, 11, 4, 7, 6, size=6)
        for x in (-11, 11):                                                 # the brace in the corner between post and beam: two flat bars, bolted to a plate at both ends
            s.box(x, y * 607, top - 116, 6, 226, 17, roll=y * 45, bevel=1, size=20)
        s.box(0, y * 607, top - 116, 24, 24, 17, roll=y * 45, size=12)
        for u, v in ((675, top - 184), (539, top - 48)):
            s.box(0, y * u, v, 13, 62, 62, bevel=2, size=18)
            for k in (-15, 15):
                s.tube(0, y * (u - 0.7 * k), v + 0.7 * k, 5, 34, 6, pitch=90, size=8)
        s.box(0, y * 700, top - 2, 50, 74, 8, bevel=1.5, size=16)
        c.box(0, y * 700, 110, 40, 46, 220)
    for z in (top - 21, top + 21):                                          # the beam: the same section, lying
        s.box(0, 0, z, 46, 1440, 6, bevel=1.2, size=40)
    s.box(0, 0, top, 9, 1436, 38, size=40)
    for i in range(15):
        s.box(0, -690 + 98.6 * i, top, 42, 5, 37, size=14)
    s.box(0, 0, top + 34, 30, 1300, 10, size=14)
    for y in (-SIDE, SIDE):                                                 # the shoes on which the cable lies
        for i in range(5):
            x = -56 + 28 * i
            s.box(x, y, top + 42 - (x / 20) ** 2, 29, 74, 26, pitch=-x * 0.29, size=16)
        for i in (-1, 1):
            s.box(0, y + i * 40, top + 52, 100, 5, 40, size=12)
            for x in (-34, 0, 34):
                s.tube(x, y + i * 44, top + 56, 5, 6, 6, roll=90, size=7)
    for y in (-520, -140, 140, 520):
        s.box(0, y, top + 30, 10, 10, 26, size=8)
    return s, c


BULL = (330, 19.5)                      # the wheel at the end of the line: to the rope, as far as the cars are from the middle, and how steeply it lies
BULL_ARM = 560                          # from its axle to the lintel, along the slope


def bull():
    """The rope that pulls the cars turns back around this one. It lies flat, its axle is Z."""
    r = BULL[0]
    s = Shape()
    s.lathe(0, 0, 0, [(r - 34, -19), (r + 17, -19), (r + 17, -13), (r - 2, -6), (r - 2, 6), (r + 17, 13), (r + 17, 19), (r - 34, 19), (r - 34, -19)], 40, size=60)
    s.lathe(0, 0, 0, [(0, -74), (44, -74), (44, -30), (86, -24), (86, 24), (44, 30), (44, 64), (0, 64)], 20, size=40)
    for i in range(6):
        a = 60 * i
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        for z in (-15, 15):                                                 # a spoke of two flat bars, and what keeps them apart
            s.box(c * 190, q * 190, z, 226, 34, 8, yaw=a, bevel=1.5, size=40)
        for far in (130, 200, 270):
            s.box(c * far, q * far, 0, 9, 30, 24, yaw=a, size=20)
        for z in (-21, 21):
            for far in (94, 285):
                s.box(c * far, q * far, z, 30, 62, 5, yaw=a, bevel=1, size=20)
                for k in (-18, 18):
                    s.tube(c * far - q * k, q * far + c * k, z * 1.2, 5, 5, 6, size=7)
    return s


def bull_marks():
    """Painted clamps, so that one sees it turn."""
    r = BULL[0]
    s = Shape()
    for a in (20, 95, 215):
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.box(c * (r - 12), q * (r - 12), 0, 64, 44, 46, yaw=a, bevel=2, size=30)
    return s


def bull_frame():
    """What carries it: two beams that lie on the lintel and reach back over it, the bearing, and a mast that holds their free end. Origin and slope are those of the wheel."""
    r, slope = BULL[0], math.radians(BULL[1])
    s = Shape()
    x0, x1 = -120, BULL_ARM + 60
    for y in (-62, 62):                                                     # channels: a web and two flanges
        s.box((x0 + x1) / 2, y, 92, x1 - x0, 7, 50, bevel=1, size=60)
        for z in (68, 116):
            s.box((x0 + x1) / 2, y * 1.12, z, x1 - x0, 24, 6, bevel=1, size=60)
        for i in range(7):
            s.box(x0 + 50 + i * 100, y * 1.12, 92, 5, 20, 44, size=20)
    for x in (x0 + 8, 88, 250, 420, x1 - 10):
        s.box(x, 0, 92, 12, 120, 40, bevel=1, size=40)
    for x, yaw in ((169, 37), (335, -36)):
        s.box(x, 0, 114, 190, 12, 6, yaw=yaw, size=40)
    s.box(0, 0, 76, 150, 116, 18, bevel=2, size=40)                         # the bearing
    s.tube(0, 0, 88, 58, 40, 16, size=30)
    s.tube(0, 0, 112, 30, 26, 12, size=20)
    # Straight up from the lintel: two legs that lean against each other over each beam, and from their head bars down to both ends of it
    up = (-math.sin(slope), math.cos(slope))                                # x and z of what is vertical on the ground
    foot, head = (BULL_ARM - 10, 118), (BULL_ARM - 10 + 330 * up[0], 118 + 330 * up[1])

    def bar(a, b, wide, high):
        m = [(p + q) / 2 for p, q in zip(a, b)]
        far = math.dist(a, b)
        s.box(*m, far, wide, high, pitch=math.degrees(math.atan2(b[2] - a[2], math.hypot(b[0] - a[0], b[1] - a[1]))), yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), bevel=1.2, size=40)
    for y in (-1, 1):
        bar((foot[0], y * 150, foot[1]), (head[0], y * 26, head[1]), 20, 26)
        bar((x0 + 24, y * 70, 118), (head[0] - 8, y * 22, head[1] - 12), 7, 14)                     # back to the free end
        bar((x1 - 14, y * 70, 118), (head[0] + 4, y * 22, head[1] - 12), 7, 14)
        s.box(foot[0], y * 150, foot[1] - 6, 76, 60, 12, bevel=1.5, size=30)
    s.box(foot[0], 0, foot[1] - 8, 44, 330, 16, bevel=1.5, size=40)
    s.box(head[0], 0, head[1], 40, 92, 34, bevel=3, size=30)
    bar((foot[0] + 130 * up[0], -102, foot[1] + 130 * up[1]), (foot[0] + 130 * up[0], 102, foot[1] + 130 * up[1]), 10, 16)
    return s


def bull_rope():
    r, n = BULL[0], 48
    s = Shape()
    s.path([(-r * math.sin(math.pi * i / n), -r * math.cos(math.pi * i / n), 0) for i in range(n + 1)], 4.2, 12, size=20)
    return s


# --- The winch in the house at the start --------------------------------------------------------------------------------------
# Its drum, the rope on it and what is painted red are made with their axle along Z and stand in the place with roll 90. So mesh (x, y, z) is (x, z, WINCH_Z - y) there

WINCH_Z = 177.0                         # height of the axle
WINCH_R = 88.0                          # of the drum, without rope
WINCH_ROPE = 3.6                        # thick, half of it
WINCH_MOTOR = (180.0, 133.0)            # x and height of the axle of the motor


def winch_drum():
    """The drum with its flanges, the rim for the brake at one end and the great gear at the other."""
    s = Shape()
    r = WINCH_R
    s.lathe(0, 0, 0, [(r, -101), (r, 101)], 36, size=100)
    for z, side in ((-104, -1), (104, 1)):
        s.lathe(0, 0, z, [(0, -4), (118, -4), (122, -2.5), (122, 2.5), (118, 4), (0, 4)], 40, size=100)
        for i in range(12):                                                 # bolts, and ribs that hold the flange
            a = math.tau * i / 12
            s.tube(103 * math.cos(a), 103 * math.sin(a), z + side * 5, 2.4, 3, 6, size=5)
    s.lathe(0, 0, 0, [(101, -128), (110, -128), (110, -108), (101, -108), (101, -128)], 40, size=60)                 # what the brake holds
    s.lathe(0, 0, 0, [(0, -172), (15, -172), (15, -108)], 16, size=30).lathe(0, 0, 0, [(15, 108), (15, 172), (0, 172)], 16, size=30)
    s.lathe(0, 0, 0, [(15, 109), (36, 109), (36, 131), (15, 131)], 20, size=40)
    s.lathe(0, 0, 0, [(124, 110), (147, 110), (147, 126), (124, 126), (124, 110)], 48, size=80)
    for i in range(6):
        a = 60 * i + 12
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.box(80 * c, 80 * q, 118, 96, 17, 7, yaw=a, bevel=1, size=40).box(80 * c, 80 * q, 118, 96, 5, 15, yaw=a, bevel=1, size=20)
    n = 46
    for i in range(n):
        a = math.tau * i / n
        s.box(150.5 * math.cos(a), 150.5 * math.sin(a), 118, 8.5, 9.6, 15.6, yaw=math.degrees(a), bevel=1.2, size=9)
    return s


def winch_rope():
    """Turn beside turn over the drum, and a second layer that has only begun."""
    s, points = Shape(), []
    n, step = 48, 2 * WINCH_ROPE + 0.25
    turns = int(190 / step)
    for i in range(turns * n + 1):
        a = math.tau * i / n
        points.append(((WINCH_R + WINCH_ROPE) * math.cos(a), (WINCH_R + WINCH_ROPE) * math.sin(a), -96 + step * i / n))
    top = points[-1][2]
    for i in range(9 * n + 1):
        a = math.tau * i / n
        points.append(((WINCH_R + 2.75 * WINCH_ROPE) * math.cos(a), (WINCH_R + 2.75 * WINCH_ROPE) * math.sin(a), top - step * i / n))
    s.path(points, WINCH_ROPE, 12, size=30)
    return s


def winch_red():
    """The band of the brake around its rim, and the bar somebody leaned on to stop all of it."""
    s = Shape()
    s.lathe(0, 0, 0, [(111, -125.5), (114.5, -125.5), (114.5, -110.5), (111, -110.5)], 40, size=60)
    s.path([(-112, 40, -118), (-142, 60, -118), (-168, -58, -118)], 3.0, 8, size=30).path([(-168, -58, -118), (-172, -78, -118)], 4.2, 10, size=20)
    s.box(-118, 30, -118, 16, 30, 15, bevel=1.5, size=20)
    return s


def winch():
    """What it stands in, not turned: bearings on both sides, the small gear, and what catches the oil."""
    s, c = Shape(), Shape()
    z, (mx, mz) = WINCH_Z, WINCH_MOTOR
    for y in (-150, 150):
        s.box(0, y, 49, 210, 40, 6, bevel=1, size=60)
        for x in (-1, 1):                                                   # two legs lean against each other
            s.box(x * 48, y, 99, 15, 26, 118, pitch=x * 20, bevel=1.2, size=60)
            for k in (-12, 12):
                s.tube(x * 92, y + k, 53.5, 2.6, 5, 6, size=6)
        s.box(0, y, 88, 92, 12, 12, bevel=1, size=30)
        s.box(0, y, z - 14, 66, 34, 24, bevel=2, size=60)                   # the bearing, its lid and four bolts, and a cup for the grease
        s.tube(0, y, z, 25, 33, 18, roll=90, size=40).box(0, y, z + 13, 60, 30, 9, bevel=1.5, size=40)
        for x in (-24, 24):
            for k in (-9, 9):
                s.tube(x, y + k, z + 20, 2.3, 7, 6, size=6)
        s.tube(0, y, z + 30, 2, 12, 8, size=8).tube(0, y, z + 38, 5, 8, 12, size=10)
    s.box(mx, 150, 90, 34, 26, 88, bevel=1.5, size=40).tube(mx, 150, mz, 15, 28, 14, roll=90, size=30)
    s.tube(mx, 80, mz, 7.5, 160, 12, roll=90, size=30)
    s.tube(mx, 118, mz, 24, 21, 18, roll=90, size=30)
    for i in range(9):
        a = math.tau * (i + 0.5) / 9
        s.box(mx + 27.5 * math.cos(a), 118, mz + 27.5 * math.sin(a), 9, 20.5, 9.4, pitch=math.degrees(a), bevel=1.2, size=9)
    s.tube(mx, 34, mz, 26, 7, 18, roll=90, size=30).tube(mx, 43, mz, 26, 7, 18, roll=90, size=30)                    # the coupling
    for i in range(6):
        a = math.tau * i / 6
        s.tube(mx + 19 * math.cos(a), 48, mz + 19 * math.sin(a), 2.2, 5, 6, roll=90, size=5)
    s.box(mx, -70, 79, 108, 150, 12, bevel=1, size=60)                      # the motor stands on this
    s.box(-6, 118, 10, 230, 22, 4, bevel=1, size=40)                        # and this catches what drips, the great gear dips into it
    for y in (106.5, 129):
        s.box(-6, y, 17, 230, 1.6, 18, size=30)
    for x in (-121, 109):
        s.box(x, 118, 17, 1.6, 22, 18, size=30)
    c.box(0, 0, 150, 246, 340, 300).box(-137, 118, 160, 40, 34, 240).box(mx, -10, 95, 110, 330, 190)
    return s, c


def winch_motor():
    """A body with fins, round lids at both ends, and a box where the cable goes in."""
    s = Shape()
    mx, mz = WINCH_MOTOR
    s.tube(mx, -70, mz, 41, 150, 24, roll=90, size=80)
    for i in range(15):
        s.tube(mx, -132 + 8.8 * i, mz, 46, 2.6, 24, roll=90, size=20)
    for y, r in ((-150, 34), (-157, 22), (9, 34), (16, 20)):
        s.tube(mx, y, mz, r, 12, 20, roll=90, size=30)
    for y in (-122, -18):
        s.box(mx, y, 91, 96, 20, 14, bevel=1.5, size=40)
    s.box(mx + 6, -70, mz + 52, 40, 54, 20, bevel=2, size=40).box(mx + 6, -70, mz + 63, 44, 58, 4, bevel=1, size=30)
    s.path([(mx, -12, mz + 38), (mx, -12, mz + 50), (mx, -6, mz + 57), (mx, 0, mz + 50), (mx, 0, mz + 36)], 1.8, 8, size=10)         # to lift it by
    s.path([(mx + 28, -86, mz + 52), (mx + 52, -88, mz + 50), (mx + 62, -92, mz + 30), (mx + 64, -100, 40), (mx + 64, -110, 4)], 2.6, 8, size=20)
    return s


def clock():
    """The clock of the station, 190 across, it looks to +X. Its face, and what is on it. It stopped at ten to four."""
    face, rest = Shape(), Shape()
    face.tube(6, 0, 0, 88, 8, 32, pitch=90, size=60)
    face.tube(6.4, 0, 0, 80, 8, 32, pitch=90, size=60)                      # its rim is not under the case: how much light a face gets is measured at its corners
    turned = lambda a, r: (-r * math.sin(math.radians(a)), r * math.cos(math.radians(a)))          # y and z, clockwise from above as one sees it
    for i in range(32):                                                     # the case
        y, z = turned(11.25 * (i + 0.5), 91)
        rest.box(8, y, z, 24, 19, 9, roll=-11.25 * (i + 0.5), bevel=1, size=20)
    for i in range(12):
        y, z = turned(30 * i, 73)
        rest.box(11.5, y, z, 3, 7 if i % 3 else 11, 17 if i % 3 else 24, roll=-30 * i, size=8)
    for a, long, wide, x in ((115, 46, 8, 13), (300, 68, 5, 16)):
        y, z = turned(a, long / 2 - 8)
        rest.box(x, y, z, 2, wide, long + 16, roll=-a, size=10)
    rest.tube(15, 0, 0, 7, 8, 10, pitch=90, size=10)
    rest.box(-6, 0, 0, 24, 60, 60, size=30)
    return face, rest


def wires():
    """What feeds the lamps, along one side of the shell: a pipe on brackets, cables that hang through between them, a box where one of them ends. Y along the wall, X = 0 is its inside."""
    r = random.Random(77)
    s = Shape()
    half = LEDGE_OUT * math.tan(HALF)
    at = (-0.86, -0.43, 0.0, 0.43, 0.86)
    for a in at:
        y = a * half
        s.box(-3, y, 0, 6, 14, 74, bevel=1, size=20)
        for z in (24, 2, -22):
            s.box(-18, y, z - 4, 30, 9, 4, bevel=1, size=10)
        s.box(-32, y, 26, 3, 9, 14, size=8)
        for z in (-31, 32):
            s.tube(-7, y, z, 3, 4, 6, pitch=90, size=5)
    s.path([(-22, -half, 31), (-22, half, 31)], 6.5, 10, size=30)            # the pipe
    for a in (-0.64, 0.21, 0.64):
        s.tube(-22, a * half, 31, 8.5, 10, 10, roll=90, size=12)
    for z, x, sag, wide in ((6, -26, 13, 2.6), (6, -15, 19, 2.0), (-19, -24, 9, 3.2), (-19, -13, 24, 1.8)):
        ys = [-half] + [a * half for a in at] + [half]
        points = []
        for u, v in zip(ys, ys[1:]):
            deep = sag * r.uniform(0.5, 1.3) * min(1.0, (v - u) / 180) ** 2
            for k in range(6):
                q = k / 6
                points.append((x, u + (v - u) * q, z + wide - 4 * deep * q * (1 - q)))
        s.path([*points, (x, half, z + wide)], wide, 6, size=5 * wide)
    y = 0.22 * half                                                         # the box
    s.box(-13, y, -78, 26, 54, 66, bevel=2.5, size=30)
    s.box(-27, y, -78, 4, 46, 58, bevel=1.5, size=20)
    s.box(-30, y + 17, -80, 4, 5, 12, bevel=1, size=6)
    for k, x in ((-14, -22), (0, -22), (12, -14)):
        s.path([(x, y + k, -46), (x, y + k, 28 if k else -14)], 2.6, 6, size=10)
    return s


CHIMES = 118                            # so far the longest pipe hangs below what they hang from
CHIME_PIPES = (78, 70, 61, 55, 47, 40)  # somebody cut them until they sounded right, see PIPES in make_sounds_strata.py
CHIME_DROP, CHIME_STRING = 23, 10       # to the disc they are tied to, and how long their strings are


def chime_top():
    s = Shape().path([(0, 0, 0), (0, 0, -CHIME_DROP + 1)], 0.5, 6)
    s.tube(0, 0, -CHIME_DROP, 13, 1.6, 16, size=10)
    for i in range(6):                  # the knots
        t = math.tau * i / 6
        s.box(10.5 * math.cos(t), 10.5 * math.sin(t), -CHIME_DROP + 1.2, 1.4, 1.4, 1.2, yaw=60 * i, size=1.4)
    return s


def chime_heart():
    """What strikes them, and below it what the wind takes hold of."""
    s = Shape().path([(0, 0, 0), (0, 0, -35)], 0.35, 6)
    s.tube(0, 0, -36, 4.6, 1.6, 12, size=8)
    s.path([(0, 0, -36), (0, 0, -69)], 0.35, 6)
    return s.box(0, 0, -77, 0.6, 11, 17, yaw=20, size=8)


def chime_pipe(long):
    s = Shape().path([(0, 0, -CHIME_STRING), (0, 0, -CHIME_STRING - long)], 1.7, 12, size=8)
    for y in (-0.8, 0.8):
        s.path([(0, 0, 0), (0, y * 2, -CHIME_STRING - 2.2)], 0.22, 5, size=3)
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


# --- The window over the arrival --------------------------------------------------------------------------------------------------

ROSE = 1300.0                           # its radius. The second ride goes towards it for 48 s


def ring_x(s, r0, r1, x0, x1, sides, shade):
    """A closed ring around X with a square section."""
    around_x(s, [(r0, x1), (r1, x1)], sides, shade)
    around_x(s, [(r1, x1), (r1, x0)], sides, 0.9 * shade)
    around_x(s, [(r0, x0), (r0, x1)], sides, 0.7 * shade)


def rose():
    """A round window as wide as a house, it looks to +X: twelve spokes that branch like ribs, a ring half way, and in the middle a wheel that once let the air through."""
    s, n = Side(), 60
    at = lambda r, a, x=0.0: (x, r * math.sin(math.radians(a)), r * math.cos(math.radians(a)))
    s.part(4000, 1)
    ring_x(s, 1175, ROSE, -640, 170, n, 0.95)                               # so deep that it reaches back to the wall, whatever stands out there
    ring_x(s, 1110, 1176, -60, 105, n, 0.8)
    s.part(1500, 2)
    ring_x(s, 1286, ROSE + 60, -120, 90, n, 0.85)
    ring_x(s, 676, 724, -60, 92, 48, 0.9)
    ring_x(s, 252, 330, -60, 130, 32, 0.95)
    ring_x(s, 80, 122, -60, 96, 20, 0.9)
    for i in range(12):
        a = 30 * i
        s.part(1500, 10 + i)
        s.beam(at(322, a, 20), at(690, a, 20), 46, 118, 0.9)
        s.beam(at(712, a, 26), at(1130, a, 26), 58, 130, 0.92)
        s.part(700, 30 + i)
        for q in (-1, 1):                                                   # the ribs run apart and meet those of the next one
            s.beam(at(716, a + 1.6 * q, 10), at(960, a + 8.6 * q, 10), 32, 92, 0.86)
            s.beam(at(955, a + 8.4 * q, 10), at(1128, a + 14.9 * q, 10), 32, 92, 0.86)
            s.beam(at(330, a + 15 + 3.0 * q, 6), at(520, a + 15 + 7.0 * q, 6), 24, 76, 0.84)
            s.beam(at(516, a + 15 + 6.9 * q, 6), at(684, a + 15 + 0.6 * q, 6), 24, 76, 0.84)
        s.part(260, 50 + i)
        s.beam(at(1200, a, 176), at(1275, a, 176), 130, 26, 1.0, True)      # a stone over every spoke
        s.beam(at(1200, a + 15, 172), at(1275, a + 15, 172), 60, 16, 0.95, True)
        if i % 2:
            s.beam(at(112, a, 14), at(262, a, 14), 26, 60, 0.85)
    return s


def rose_glass():
    """What is left of its panes. Something pale is behind them."""
    s, r = Side(), random.Random(44)
    for r0, r1, k in ((122, 252, 6), (330, 690, 12), (716, 940, 24), (944, 1120, 24)):
        for i in range(k):
            if r.random() < (0.34 if r0 > 700 else 0.2):
                continue
            s.part(900, 1 + i % 6)
            a0, a1 = math.tau * (i + 0.04) / k, math.tau * (i + 0.96) / k
            steps = 2 if k > 12 else 3
            for j in range(steps):
                b0, b1 = a0 + (a1 - a0) * j / steps, a0 + (a1 - a0) * (j + 1) / steps
                q = lambda far, t: (-38.0, far * math.sin(t), far * math.cos(t))
                top = r1 if r.random() < 0.8 else r0 + (r1 - r0) * r.uniform(0.35, 0.8)                         # broken off
                s.face((q(r0, b0), q(r0, b1), q(top, b1), q(top, b0)), (1, 0, 0), r.uniform(0.7, 1.0))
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


JUTE, WOOL, STRIPE, LINEN, CORD, HIDE = range(6)          # what M_Chain_Soft knows
SOFT = [        # color, roughness, metallic, the same three where it is worn, and (depth of threads, grain, creases, scratches)
    ((0.150, 0.112, 0.066), 0.96, 0.0, (0.215, 0.170, 0.110), 0.95, 0.0, (0.105, 0.04, 0.0, 0.0)),       # sacks
    ((0.046, 0.060, 0.052), 0.97, 0.0, (0.085, 0.098, 0.084), 0.97, 0.0, (0.040, 0.08, 0.0, 0.0)),       # blankets
    ((0.115, 0.042, 0.026), 0.97, 0.0, (0.165, 0.082, 0.056), 0.97, 0.0, (0.040, 0.08, 0.0, 0.0)),
    ((0.225, 0.200, 0.155), 0.95, 0.0, (0.270, 0.245, 0.200), 0.95, 0.0, (0.055, 0.05, 0.0, 0.0)),
    ((0.095, 0.072, 0.044), 0.95, 0.0, (0.150, 0.120, 0.080), 0.95, 0.0, (0.065, 0.05, 0.0, 0.0)),
    ((0.060, 0.034, 0.019), 0.68, 0.0, (0.115, 0.074, 0.046), 0.60, 0.0, (0.0, 0.08, 0.04, 0.0)),
]


def cloth_skin(s, point, rows, sides, size):
    """A closed skin. `point(t, a)`: t from 0 below to 1 above, a around it. Further away it is made of fewer pieces."""
    builds = []
    for share in (1, 2, 4):
        n, m = max(rows // share, 4), max(sides // share, 6)
        grid = [[point(i / n, math.tau * j / m) for j in range(m)] for i in range(n + 1)]
        part = soft.Parts().rings(grid, [tuple(sum(p[k] for p in ring) / m for k in range(3)) for ring in grid], size)
        builds.append(part.parts[-1][1])
    s.parts.append((size, lambda m, error: builds[0 if error < 0.25 else 1 if error < 1.0 else 2](m, error)))


def sack(s, x, y, wide, high, seed):
    """Full, slack and tied. Its weight pushes it out below, and towards the cord the cloth lies in pleats."""
    r = random.Random(seed)
    k, phase, pleats, lean = wide / 2, [r.uniform(0, math.tau) for _ in range(6)], r.randint(9, 12), (r.uniform(-0.07, 0.07), r.uniform(-0.07, 0.07))
    profile = [(0.0, 0.50, 0.0), (0.05, 0.84, 0.008), (0.12, 0.98, 0.05), (0.24, 1.04, 0.17), (0.38, 0.99, 0.32), (0.52, 0.86, 0.46), (0.64, 0.66, 0.58), (0.74, 0.42, 0.685), (0.80, 0.23, 0.745), (0.83, 0.17, 0.78),
               (0.86, 0.21, 0.82), (0.92, 0.36, 0.90), (0.97, 0.43, 0.965), (1.0, 0.36, 0.95)]

    def point(t, a):
        i = next(i for i in range(len(profile) - 1) if t <= profile[i + 1][0] + 1e-9)
        (t0, r0, h0), (t1, r1, h1) = profile[i], profile[i + 1]
        q = (t - t0) / (t1 - t0)
        q = q * q * (3 - 2 * q)
        radius, up = r0 + (r1 - r0) * q, h0 + (h1 - h0) * q
        full = math.exp(-((up - 0.25) / 0.30) ** 2)
        shape = 1 + full * (0.055 * math.sin(2 * a + phase[0] + 2.5 * up) + 0.045 * math.sin(3 * a + phase[1] - 4 * up) + 0.03 * math.sin(5 * a + phase[2] + 7 * up))
        tight = min(max((up - 0.34) / 0.34, 0.0), 1.0)          # pleats
        wave = math.sin(pleats * a + phase[3] + 0.5 * math.sin(2 * a + phase[4]) + 1.2 * up)
        shape += (0.17 if up < 0.80 else 0.24) * tight ** 1.4 * (abs(wave) ** 0.7 * math.copysign(1, wave) - 0.2)
        shape += 0.022 * math.sin(34 * up + 2.2 * math.sin(a + phase[5]) + 1.4 * math.sin(3 * a)) * full    # it sags in soft rings
        z = up * high + 0.36 * math.sin(3 * a + phase[1]) * min(up * 4, 1.0)
        return x + radius * shape * k * math.cos(a) + lean[0] * high * up ** 2, y + radius * shape * k * math.sin(a) + lean[1] * high * up ** 2, max(z, 0.0)

    def shade(px, py, pz):          # darker in the pleats and near the board
        a, up = math.atan2(py - y - lean[1] * high * (pz / high) ** 2, px - x - lean[0] * high * (pz / high) ** 2), pz / high
        tight = min(max((up - 0.34) / 0.34, 0.0), 1.0)
        wave = math.sin(pleats * a + phase[3] + 0.5 * math.sin(2 * a + phase[4]) + 1.2 * up)
        return (0.55 + 0.45 * min(up / 0.10, 1.0)) * (1 - 0.45 * tight * (0.5 - 0.5 * wave))
    s.look(JUTE if r.random() < 0.75 else LINEN, shade, 0.35, lambda px, py, pz: 0.62 - 0.5 * min(pz / (0.35 * high), 1.0))
    cloth_skin(s, point, 26, 40, wide)
    neck = 0.78 * high
    s.look(CORD, 0.9, 0.3, 0.2)
    for i in range(3):              # the cord goes around it three times and hangs down
        turn = [(x + lean[0] * high * 0.61 + 0.205 * k * math.cos(a), y + lean[1] * high * 0.61 + 0.205 * k * math.sin(a), neck - 1.0 + 0.95 * i + 0.4 * math.sin(a + i)) for a in (math.tau * j / 14 for j in range(14))]
        s.cord(turn, 0.55, 5, closed=True)
    a = r.uniform(-0.5, 0.5)
    for side in (-1, 1):
        s.cord([(x + lean[0] * high * 0.6 + (0.21 + q * 0.32) * k * math.cos(a + side * 0.5 * q), y + (0.21 + q * 0.32) * k * math.sin(a + side * 0.5 * q), neck - (6.5 + side) * q ** 1.4) for q in (0.0, 0.3, 0.65, 1.0)], 0.42, 5)


def folded(s, x, y, z, long, wide, high, kind, seed):
    """A blanket folded three times: at the front one sees the round edges of its layers."""
    r, layers = random.Random(seed), 3
    s.look(kind, lambda px, py, pz: 0.62 + 0.38 * min(max((px - x) / (0.5 * long) + 0.9, 0.0), 1.0), 0.3, 0.12)
    for i in range(layers):
        h, l, w = high / layers, long * r.uniform(0.955, 1.0), wide * r.uniform(0.95, 1.0)
        c = (x + r.uniform(-0.6, 0.6), y + r.uniform(-0.5, 0.5), z + h * (i + 0.5))
        frames = []
        for t in (-1.0, -0.985, -0.95, -0.6, -0.15, 0.3, 0.7, 0.95, 0.985, 1.0):             # along Y
            soft_end = max((1 - abs(t) ** 14) ** (1 / 5), 0.35)
            sag = 0.28 * math.sin(3.1 * t + seed + i)
            frames.append(((c[0] + 0.4 * math.sin(2.3 * t + i), c[1] + t * w / 2, c[2] + (sag * 0.35 if i else 0.0)), (l / 2 * (0.985 + 0.015 * soft_end), 0.0, 0.0), (0.0, 0.0, h / 2 * 1.06 * soft_end)))
        s.sweep(frames, 14, 3.4, size=h * 3)


def rolled(s, x, y, long, radius, kind, yaw, seed):
    """A blanket, rolled up and tied twice. Its ends show how it was rolled."""
    r, c, q = random.Random(seed), math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    phase = [r.uniform(0, math.tau) for _ in range(3)]
    ties = (0.26, 0.74)

    def place(t, a, out):
        u = (t - 0.5) * long
        v, w = out * math.cos(a), out * math.sin(a)
        return x + u * c - v * q, y + u * q + v * c, max(radius * 0.94 + w, 0.0)

    def point(t, a):
        soft_end = max(1 - abs(2 * t - 1) ** 18 * 0.10, 0.5)
        squeeze = sum(0.13 * math.exp(-((t - at) / 0.045) ** 2) for at in ties)
        out = radius * soft_end * (1 - squeeze) * (1 + 0.025 * math.sin(2 * a + phase[0] + 4 * t) + 0.02 * math.sin(3 * a + phase[1] - 9 * t))
        out += 0.10 * radius * max(0.0, 1 - ((a - 0.9) % math.tau) / 0.55)             # the edge where it ends
        return place(t, a, out)
    s.look(kind, 1.0, 0.35, 0.1)
    cloth_skin(s, point, 24, 32, 2 * radius)
    s.look(kind, 0.34, 0.1, 0.2)
    for t, out in ((0.0, -0.10), (1.0, 0.10)):
        line = []
        for i in range(52):
            a = 0.9 + math.tau * 3.6 * i / 51
            p = place(t, a, radius * (0.88 - 0.76 * i / 51))
            line.append((p[0] + out * c, p[1] + out * q, p[2]))
        s.cord(line, 0.34, 4)
    s.look(HIDE, 0.95, 0.5, 0.1)
    for at in ties:
        s.rings([[place(at + e * 1.5 / long, math.tau * j / 20, radius * 0.875 + h) for j in range(20)] for e, h in ((-1, -0.3), (-0.8, 0.35), (0.8, 0.35), (1, -0.3))], [place(at + e * 1.5 / long, 0, 0) for e in (-1, -0.8, 0.8, 1)], 3.0)


def bundles():
    s = soft.Parts()
    sack(s, 27, -70, 44, 58, 3)
    sack(s, 25, -28, 35, 44, 8)
    rolled(s, 29, 12, 46, 12.5, WOOL, 8, 4)
    sack(s, 30, 50, 40, 48, 15)
    z = 0.0
    for i, kind in enumerate((STRIPE, WOOL, LINEN, WOOL, STRIPE)):
        high = 6.4 - 0.25 * i
        folded(s, 28, 81.5, z, 42 - 0.8 * i, 26 - 0.8 * i, high, kind, 20 + i)
        z += high - 0.15
    return s


def bench():
    """Four planks on two trestles, and a board to lean on. One plank has given way, one corner is gone."""
    s = Shape()
    for i, (x, y0, y1, down, tilt) in enumerate(((11.5, -130, 130, 0.0, 0.0), (22.6, -128, 131, 0.3, 0.0), (33.8, -131, 129, 1.6, 0.6), (44.8, -130, 112, 0.1, 0.0))):
        s.box(x, (y0 + y1) / 2, 44.3 - down, 10.2, y1 - y0, 3.8, roll=tilt, yaw=0.15 * (i % 2), bevel=0.7, size=60)
    s.box(3.2, 0.5, 78, 2.6, 262, 15, pitch=-4, bevel=0.7, size=60).box(2.6, -1, 60, 2.4, 256, 6.5, pitch=-4, bevel=0.6, size=20)
    for y in (-98, 96):
        s.box(27, y, 39.6, 46, 7, 5.6, bevel=0.6, size=40).box(27, y, 12, 40, 4.6, 6.5, bevel=0.5, size=20)
        for x, lean in ((9, 5), (45, -5)):
            s.box(x, y, 19.4, 6.2, 7.6, 40, pitch=lean, bevel=0.6, size=40)
        s.box(3.6, y, 60, 3.6, 7, 52, pitch=-4, bevel=0.5, size=40)
        for x in (11.5, 22.6, 33.8, 44.8):
            for q in (-2, 2):
                s.tube(x, y + q, 46.2 if x != 33.8 else 44.7, 0.55, 0.5, 6, size=2)
    s.box(27, 0, 14.5, 4, 190, 5, bevel=0.5, size=20)
    return s, Shape().box(27, 0, 23, 50, 260, 46).box(3, 0, 66, 5, 260, 40)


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
    concrete, metal, wood, rope, warm = existing('M_Concrete'), existing('M_Metal'), existing('M_Wood'), rope_look.rope_material('M_Rope_Wire'), existing('M_Light_Warm')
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
    primer = existing('M_Builders_Primer')
    add('SM_Chain_Weight_Clamp', weight_clamp(), metal, lod_scale=1.0)
    for n in (1, 2, 3):
        add(f'SM_Chain_Plate_{n}', plate(n), concrete, lods=False)
        add(f'SM_Chain_Frame_{n}', plate_frame(n), primer, lod_scale=1.0)
    add('SM_Chain_Wheel', wheel(), metal, lod_scale=1.0, thin=30.0)
    add('SM_Chain_Wheel_Marks', wheel_marks(), primer, lods=False)
    add('SM_Chain_Wheel_Rope', wheel_rope(), rope, lod_scale=1.0)
    add('SM_Chain_Girder', girder(), metal, lod_scale=0.5, thin=18.0)
    add('SM_Chain_Hoist', hoist(), metal, lod_scale=1.5)
    add('SM_Chain_Drag', drag(), metal, lod_scale=0.7, thin=50.0)
    shape, hull = span()
    add('SM_Chain_Span', shape, primer, hull, lod_scale=0.8, thin=8.0)
    add('SM_Chain_Span_Floor', span_floor(), wood, lod_scale=0.8)
    add('SM_Chain_Span_Ropes', span_ropes(), rope, lod_scale=0.8, thin=30.0)
    add('SM_Chain_Guide', guide(), metal, lod_scale=1.0, thin=12.0)
    shape, hull = car()
    add('SM_Chain_Car', shape, metal, hull, lod_scale=1.5, thin=5.0)
    shape, hull = car_floor()
    add('SM_Chain_Car_Floor', shape, wood, hull, lod_scale=1.5)
    add('SM_Chain_Car_Lamp', car_lamp(), warm, lods=False)
    add('SM_Chain_Cable', cable_mesh(), rope, lod_scale=0.35)
    shape, hull = portal()
    add('SM_Chain_Portal', shape, metal, hull, thin=10.0)
    add('SM_Chain_Bull', bull(), metal, lod_scale=1.0, thin=8.0)
    add('SM_Chain_Bull_Marks', bull_marks(), primer, lods=False)
    add('SM_Chain_Bull_Frame', bull_frame(), metal, lod_scale=1.0, thin=8.0)
    add('SM_Chain_Bull_Rope', bull_rope(), rope, lod_scale=1.0)
    shape, hull = winch()
    add('SM_Chain_Winch', shape, metal, hull, lod_scale=1.5)
    add('SM_Chain_Winch_Drum', winch_drum(), metal, lod_scale=1.5)
    add('SM_Chain_Winch_Rope', winch_rope(), rope, lod_scale=1.0)
    add('SM_Chain_Winch_Red', winch_red(), primer, lod_scale=1.5)
    add('SM_Chain_Winch_Motor', winch_motor(), existing('M_Paint_Olive'), lod_scale=1.5)
    shape, rest = clock()
    add('SM_Chain_Clock', rest, metal, lod_scale=1.5)
    add('SM_Chain_Clock_Face', shape, material('M_Chain_Enamel', (0.30, 0.29, 0.26), 0.4, texture='Plaster', tile=300.0), lod_scale=1.5)
    add('SM_Chain_Wires', wires(), metal, lod_scale=1.2)
    add('SM_Chain_Chime_Top', chime_top(), wood, lod_scale=2.0)
    add('SM_Chain_Chime_Heart', chime_heart(), wood, lod_scale=2.0)
    for i, long in enumerate(CHIME_PIPES):
        add(f'SM_Chain_Chime_{i + 1}', chime_pipe(long), metal, lod_scale=2.0)
    for name, seed in FRONTS:
        add(f'SM_Chain_Front_{name}', front(seed, name == 'Top'), concrete, lod_scale=1.4)
    add('SM_Chain_Rose', rose(), concrete, lod_scale=1.4)
    add('SM_Chain_Rose_Glass', rose_glass(), material('M_Chain_Pane', (0.0, 0.0, 0.0), 1.0, emissive=(0.30, 0.33, 0.35)), lods=False)
    shape, hull = shelf()
    add('SM_Chain_Shelf', shape, wood, hull, lod_scale=1.0)
    add('SM_Chain_Bundles', bundles(), soft.player_material('M_Chain_Soft', SOFT, 0.0, 0.7, used_with_instanced_static_meshes=True), lod_scale=1.0)
    shape, hull = bench()
    add('SM_Chain_Bench', shape, wood, hull, lod_scale=1.0)
    add('SM_Chain_Tags', tags(), existing('M_Paper'), lod_scale=1.0)
    add('SM_Chain_Boards', boards(), material('M_Chain_Paint', (0.050, 0.098, 0.084), 0.55, texture='Plaster', tile=200.0), lod_scale=1.0)
    material('M_Chain_Plaster', (0.255, 0.290, 0.270), 0.75, texture='Plaster', tile=400.0, world=True)
    RESULT = report(meshes)
