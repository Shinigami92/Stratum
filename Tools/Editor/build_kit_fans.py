"""Meshes for the place `fans`, a lying hexagonal shaft with three fans. Units are cm. Safe to run again. Needs build_kit.py and build_kit_demo.py (M_Cloth).

The shaft: a hexagon, 1300 from its axis to every wall, with upright walls at the sides and a corner above and below.
Faces of the shaft: origin in the middle of the face on its surface, +X out of the wall, Y across, Z along the shaft, downstream
    SM_Fans_Panel           1000 along Z, 1500 wide. Plates that overlap like scales, each one open downstream. Behind the surface, only its ribs stick out by 3
    SM_Fans_Slope           the same for the two lower faces, which one can walk on: joints and drains, nothing that sticks out
    SM_Fans_Rib             60 along Z, 41 high. Its ends are cut so that six of them make a frame. Scale it flat (X) where somebody walks
Bulkheads: origin on the axis, X along the shaft, 200 thick. Each is a sixth around the upper left corner (150 degrees from +Y to +Z), roll = 150 - angle for the others
    SM_Fans_Bulkhead        from the round hole of HOLE to the walls, with a rim of RIM and a shut port in its corner
    SM_Fans_Bulkhead_Foot   with an open port of PORT at PORT_AT from the axis, for SM_BigPipe_Straight at 0.7
    SM_Fans_Bulkhead_Door   with a doorway: DOOR_Y and DOOR_Z from the axis. As it is, it belongs to the wall at -Y
Fans: the axis is Z, downstream
    SM_Fans_Hub             drum of HUB with a nose at -Z, sockets for 5 blades, the first one at +X
    SM_Fans_Hub_Ring        an open ring for 7 blades around SM_Fans_Axle
    SM_Fans_Blade           along +Z from its root, origin on the axis of the fan. X is the direction of the air, so it lies flat as a bridge. A yaw of 32 turns it into the wind
    SM_Fans_Axle            hollow, hexagonal like the shaft, along X, from -AXLE to AXLE, windows at both sides. Its floor lies AXLE_FLOOR below its axis
    SM_Fans_Flap            hangs from its hinge along +X, the hinge lies along Z, thin along Y. Radius 235, cut off where the floor of the axle is
    SM_Fans_Gate            railing of 214 along Y and 112 high, stands on z 0
    SM_Fans_Streamer        a strip of cloth, 170 along +Z. It looks as if it flutters when it turns around Z
    SM_Fans_Blade_Strip     where people walked on a blade: a pale strip and its edges on both flat sides. Same origin as the blade
    SM_Fans_Grate           a leaf of 150 along +X, 215 high, hinge at the origin, stands on z 0
    SM_Fans_Shutter         a slat of SHUTTER: long along Z from 0, wide along X, thin along Y. It turns around Z
    SM_Fans_Tarp            a sheet of 250 along Y that hangs 330 down from the origin, thin along X
    SM_Fans_Knot            how a streamer is tied to a rope along X, which runs through the origin
    SM_Fans_Torn            the broken end of a walkway: edge at x = 0, 180 wide, top at z = 0, bent pieces up to 35 along +X
    SM_Fans_Hose_End_A, _B  what the hoses go into at a bulkhead, for the end at x = 0 and the one at 1015. Same origin and scale as the bundle
    SM_Fans_Hoses           a bundle of hoses, 1015 along +X, that hangs through by 75 in the middle. Both ends lie on the X axis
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
importlib.reload(kit_lib)       # an open editor would keep the old version
import round_lib
importlib.reload(round_lib)
from kit_lib import existing, report, static_mesh, sub, unit
from round_lib import Curve, Hull, Line, Round, ngon

# --- Numbers place_fans.py uses as well -------------------------------------------------------------------------------

WALL = 1300.0                               # from the axis to the walls
CORNER = WALL / math.cos(math.radians(30))
HOLE, RIM = 1010.0, 1085.0                  # the hole of a bulkhead, and how far its rim reaches. The rim is 340 long
TIP = 985.0                                 # the blades
HUB = 250.0
PORT, PORT_AT = 152.0, 1295.0               # the port at the foot of a bulkhead
DOOR_Y, DOOR_Z = (1095.0, 1285.0), (30.0, 260.0)
AXLE, AXLE_FLOOR, AXLE_IN = 650.0, 150.0, 240.0
WINDOWS = tuple(range(-525, 526, 150))
FLAP_HINGE = 215.0                          # above the middle of what it closes
SHUTTER = 930.0, 246.0                      # length and width of a slat of the window behind fan 3

ALWAYS = 5000.0             # `size` of parts that stay in every LOD


def hexagon(angle):
    """From the axis to the wall in this direction, degrees from +Y."""
    return WALL / math.cos(math.radians((angle + 30) % 60 - 30))


def ray(polygon_sides, angle):
    """How far it is from the origin to the border of a convex shape, given as (direction of a side in degrees, its distance)."""
    found = [distance / math.cos(math.radians(angle - turn)) for turn, distance in polygon_sides if math.cos(math.radians(angle - turn)) > 1e-6]
    return min(found)


# --- Faces of the shaft ---------------------------------------------------------------------------------------------------

HALF = CORNER / 2           # half the width of a face
OVER = 25.0                 # behind the face of the neighbour, or the corner would be open


def plate(s, y0, y1, z0, z1, x0, x1, bevel=1.2, size=14):
    """A plate whose surface rises from x0 to x1 along the shaft."""
    s.loft(Line((0, y0, 0), (0, y1, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations(), [(-24, z0), (x0, z0), (x1, z1), (-24, z1)], bevel=bevel, skip=(3,), size=size)


def panel():
    r = random.Random(5)
    s = Round(relief=True).span(-70, -17, -HALF - OVER, HALF + OVER, 0, 1000, size=ALWAYS)
    columns, long = 5, 250.0
    wide = 2 * HALF / columns
    for c in range(columns):
        shift = 0.5 * (c % 2)
        y0, y1 = -HALF + wide * c, -HALF + wide * (c + 1)
        for i in range(-1, 4):
            z0, z1 = max((i + shift) * long, 0.0), min((i + 1 + shift) * long, 1000.0)
            if z1 - z0 < 1:
                continue
            low, high = (-14.0 + 12.0 * ((z / long - shift) - i) for z in (z0, z1))
            gone = r.random() < 0.06                # one of them fell off long ago
            if not gone:
                plate(s, y0 + 5, y1 - 5, z0 + 0.4, z1 - (0.9 if z1 < 1000 else 0.4), low, high)
                for k in range(3):                  # rivets at the upstream end, the other end is free
                    y = y0 + wide * (k + 0.5) / 3
                    if i + shift >= 0:
                        s.box(low + 1.0, y, z0 + 14, 4, 5, 5, bevel=0.8, size=4)
        if c:
            s.span(-20, 3, y0 - 4, y0 + 4, 0.3, 999.7, bevel=1.0, size=9)
    return s, Round().span(-70, -5, -HALF - OVER, HALF + OVER, 0, 1000)


def slope():
    s = Round(relief=True).span(-70, -4, -HALF - OVER, HALF + OVER, 0, 1000, size=ALWAYS)
    for c in range(4):
        y0, y1 = -HALF + 2 * HALF * c / 4, -HALF + 2 * HALF * (c + 1) / 4
        cuts = (0, 330, 1000) if c % 2 else (0, 660, 1000)
        for z0, z1 in zip(cuts, cuts[1:]):
            s.span(-20, -0.3 * (c % 3), y0 + 2.5, y1 - 2.5, z0 + (2 if z0 else 0.3), z1 - 0.3, bevel=1.0, skip=('-x',), size=4)
    return s, Round().span(-70, 0, -HALF - OVER, HALF + OVER, 0, 1000)


def rib():
    def frame(s, z0, z1, x0, x1, **more):
        """Between two heights above the wall, cut at the ends like the corner of a frame."""
        s.loft(Line((0, 0, z0), (0, 0, z1), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)).stations(),
               [(-HALF + x0 * TAN, x0), (HALF - x0 * TAN, x0), (HALF - x1 * TAN, x1), (-HALF + x1 * TAN, x1)], **more)

    TAN = math.tan(math.radians(30))
    s = Round(relief=True)
    frame(s, -30, 30, -20, 9, bevel=1.5, skip=(0,), size=ALWAYS)
    frame(s, -10, 10, 8, 36, size=20)
    frame(s, -21, 21, 35, 41, bevel=1.2, size=ALWAYS)
    for i in range(12):
        y = -HALF + 2 * HALF * (i + 0.5) / 12
        for side in (-1, 1):
            s.box(20, y, side * 14, 28, 5, 13, size=10)
            s.box(10, y + 40, side * 21, 5, 6, 6, bevel=0.8, size=4)
    c = Hull()
    frame(c, -30, 30, -20, 9)
    frame(c, -21, 21, 9, 41)
    return s, c


# --- Bulkheads ------------------------------------------------------------------------------------------------------------

ROUND = Curve(HOLE, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), 1, up=(1.0, 0.0, 0.0))       # around the axis: a away from the hole, b along X
C30, S30 = math.cos(math.radians(150)), math.sin(math.radians(150))


def rim(s, first, last, steps, simple=False):
    profile = [(-10, -165), (72, -165), (72, 165), (-10, 165)] if simple else \
        [(-10, -120), (-5, -146), (8, -163), (28, -170), (75, -170), (75, -112), (66, -104), (66, 104), (75, 112), (75, 170), (28, 170), (8, 163), (-5, 146), (-10, 120)]
    s.loft(ROUND.stations(first, last, steps), profile, smooth=() if simple else (0, 1, 2, 3, 10, 11, 12, 13), caps=(simple, simple), size=ALWAYS)


def web(s, first, last, steps, half):
    """The plate from the hole to the walls."""
    s.loft(ROUND.stations(first, last, steps), lambda t: (lambda out: [(20, -half), (out, -half), (out, half), (20, half)])(hexagon(first + (last - first) * t) - HOLE + OVER),
           caps=(False, False) if not isinstance(s, Hull) else (True, True), size=ALWAYS)


def on_plate(s, angle):
    """Y points away from the axis then."""
    return s.at(roll=-angle)


def fins(s, angles, port):
    for angle in angles:
        out = hexagon(angle) + 5
        with on_plate(s, angle):
            for side in (-1, 1):
                s.span(*sorted((side * 98, side * 136)), RIM - 14, out, -5, 5, bevel=1.0, size=24)
                s.span(*sorted((side * 135, side * 141)), RIM - 14, out, -14, 14, bevel=1.0, size=20)
    for side in (-1, 1):                        # a ring halfway, it stops before the port
        for first, last in port:
            steps = max(1, round(abs(last - first) / 5))
            s.loft(ROUND.stations(first, last, steps), [(140, side * 98), (152, side * 98), (152, side * 116), (140, side * 116)], size=16)


def rivets(s, angles, first, last, gap=()):
    """It is made of plates: a strap over every joint, a foot on both sides of every fin, and a ring around the hole, all with rivets. `gap`: directions between which the plate is open."""
    open_at = lambda angle: any(a < angle < b for a, b in gap)
    for angle in angles:
        out = hexagon(angle) - 12
        rows = max(2, round((out - RIM - 24) / 42))
        with on_plate(s, angle):
            for side in (-1, 1):
                for turn in (-1, 1):
                    s.span(*sorted((side * 98, side * 105)), RIM - 14, out, *sorted((turn * 4, turn * 30)), bevel=0.8, size=20)
                    for i in range(rows):
                        s.box(side * 106, RIM + 24 + (out - RIM - 24) * i / (rows - 1), turn * 19, 5, 7, 7, bevel=1.5, size=5)
    joints = [(a + b) / 2 for a, b in zip(angles, angles[1:]) if not open_at((a + b) / 2)]
    for angle in joints:
        out = hexagon(angle) + 5
        rows = max(2, round((out - RIM - 24) / 42))
        with on_plate(s, angle):
            for side in (-1, 1):
                s.span(*sorted((side * 98, side * 103)), RIM - 14, out, -34, 34, bevel=0.8, size=20)
                for i in range(rows):
                    for z in (-22, 22):
                        s.box(side * 104, RIM + 24 + (out - RIM - 24) * i / (rows - 1), z, 5, 7, 7, bevel=1.5, size=5)
    steps = round((last - first) / 2)
    for i in range(steps):
        angle = first + (last - first) * (i + 0.5) / steps
        if not open_at(angle):
            with on_plate(s, angle):
                for side in (-1, 1):
                    s.box(side * 101, RIM + 9, 0, 8, 9, 9, bevel=2.0, size=6)


def port_place(s):
    return s.at(0, PORT_AT * C30, PORT_AT * S30, pitch=90)


def bulkhead(kind=''):
    s, c = Round(relief=True, depth=lambda p: abs(p[0]) - 100, plain=True), Hull()
    first, last = 120.0, 180.0
    rim(s, first, last, 12)
    rim(c, first, last, 6, simple=True)
    if kind == 'foot':
        wide = 9.0
        for a, b in ((first, 150 - wide), (150 + wide, last)):
            for shape, steps in ((s, 5), (c, 3)):
                web(shape, a, b, steps, 100)
        # The part around the port, a little thinner and wider than its gap, so that nothing flickers and nothing is open
        around = Curve(PORT, (0.0, PORT_AT * C30, PORT_AT * S30), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), 1, up=(1.0, 0.0, 0.0))
        across = PORT_AT * math.sin(math.radians(wide)) + 30
        sides = [(150 + 90 - wide, across), (150 - 90 + wide, across), (150 + 180, PORT_AT - HOLE - 30)]
        sides += [(turn, WALL - PORT_AT * math.cos(math.radians(30)) + OVER + 20) for turn in (120, 180)]
        for shape, steps in ((s, 64), (c, 12)):
            shape.loft(around.stations(0, 360, steps), lambda t: [(0, -96), (ray(sides, 360 * t) - PORT, -96), (ray(sides, 360 * t) - PORT, 96), (0, 96)],
                       caps=(shape is c, shape is c), size=ALWAYS)
        with port_place(s):
            for side in (-1, 1):
                s.lathe(0, 0, side * 104, [(PORT, -9), (PORT + 26, -9), (PORT + 26, 9), (PORT, 9), (PORT, -9)], 32, size=26)
                for i in range(12):
                    a = math.tau * (i + 0.5) / 12
                    s.tube((PORT + 14) * math.cos(a), (PORT + 14) * math.sin(a), side * 114, 4, 5, 6, size=4)
        fins(s, (127.5, 135, 165, 172.5), ((120, 137), (163, 180)))
        rivets(s, (127.5, 135, 165, 172.5), first, last, ((139, 161), ))
    elif kind == 'door':
        (y0, y1), (z0, z1) = DOOR_Y, DOOR_Z
        for shape, steps in ((s, 9), (c, 5)):
            web(shape, first, 166, steps, 100)
            shape.span(-96, 96, -WALL - OVER, -1040, 0, z0, size=ALWAYS)
            shape.span(-96, 96, -y0, -1040, z0 - 1, z1 + 2, size=ALWAYS)
            shape.span(-96, 96, -WALL - OVER, -y1, z0 - 1, z1 + 2, size=ALWAYS)
            shape.loft(Line((-96, 0, 0), (96, 0, 0)).stations(), [(-WALL - OVER, z1), (-1040, z1), (-1040, z1 + 15), (-WALL - OVER, z1 + 86)], size=ALWAYS)
        for side in (-1, 1):                    # the frame of the doorway
            x = sorted((side * 90, side * 113))
            s.span(*x, -y0 - 0.5, -y0 + 11, z0, z1 + 11, bevel=1.5, size=12)
            s.span(*x, -y1 - 11, -y1 + 0.5, z0, z1 + 11, bevel=1.5, size=12)
            s.span(*x, -y1 - 0.5, -y0 + 0.5, z1 - 0.5, z1 + 10, bevel=1.5, size=12)
        fins(s, (127.5, 135, 163), ((120, 136), ))
        rivets(s, (127.5, 135), first, 160)
    else:
        web(s, first, last, 12, 100)
        web(c, first, last, 6, 100)
        with port_place(s):
            for side in (-1, 1):                # shut for good
                s.lathe(0, 0, side * 100, [(p, side * h) for p, h in ((0.5, 26), (60, 24), (118, 14), (150, 12), (150, 2), (PORT + 24, 2), (PORT + 24, -2))][::-side], 32, size=20)
                for i in range(16):
                    a = math.tau * (i + 0.5) / 16
                    s.tube((PORT + 12) * math.cos(a), (PORT + 12) * math.sin(a), side * 105, 4.5, 9, 6, size=4)
                s.box(0, 0, side * 127, 170, 16, 14, yaw=30, bevel=1.5, size=14)
        fins(s, (127.5, 135, 165, 172.5), ((120, 141), (159, 180)))
        rivets(s, (127.5, 135, 165, 172.5), first, last, ((142, 158), ))
    return s, c


# --- Fans -------------------------------------------------------------------------------------------------------------------

BLADES = 5
CHORD = ((322, 48, 42), (352, 62, 42), (392, 128, 40), (440, 160, 38), (650, 168, 33), (850, 160, 27), (TIP, 142, 22))        # from the axis: half the depth, half the thickness
TWIST = -7.0                # so much less turned at its tip than at its root
DECK = 0.45                 # part of its depth that is flat
EDGE = 0.22                 # thickness of its edges


def blade_section(t, part=0):
    """`part`: 1 and -1 for the upper and the lower half, for the collision."""
    z = CHORD[0][0] + (TIP - CHORD[0][0]) * t
    for (z0, a0, b0), (z1, a1, b1) in zip(CHORD, CHORD[1:]):
        if z <= z1 + 0.001:
            k = (z - z0) / (z1 - z0)
            a, b = a0 + (a1 - a0) * k, b0 + (b1 - b0) * k
            break
    e = EDGE * b
    points = {0: [(-a, -e), (-DECK * a, -b), (DECK * a, -b), (a, -e), (a, e), (DECK * a, b), (-DECK * a, b), (-a, e)],
              1: [(-a, 0), (a, 0), (a, e), (DECK * a, b), (-DECK * a, b), (-a, e)], -1: [(-a, -e), (-DECK * a, -b), (DECK * a, -b), (a, -e), (a, 0), (-a, 0)]}[part]
    q = math.radians(TWIST * max(z - 440, 0) / (TIP - 440))
    return [(x * math.cos(q) - y * math.sin(q), x * math.sin(q) + y * math.cos(q)) for x, y in points]


def on(z, x, side, lift=0.0):
    """A place on the flat side of a blade, and how far it is twisted there."""
    t = (z - CHORD[0][0]) / (TIP - CHORD[0][0])
    q = math.radians(TWIST * max(z - 440, 0) / (TIP - 440))
    deep = max(y * math.cos(q) - x_ * math.sin(q) for x_, y in blade_section(t))
    return x * math.cos(q) - side * (deep + lift) * math.sin(q), x * math.sin(q) + side * (deep + lift) * math.cos(q), z, math.degrees(q)


def blade():
    s, c = Round(), Hull()
    marks = [(z - CHORD[0][0]) / (TIP - CHORD[0][0]) for z, _, _ in CHORD]
    way = Line((0, 0, CHORD[0][0]), (0, 0, TIP), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))

    def stations(marks):
        def build(error):
            whole = way.stations(1)(0.0)[0]
            return [round_lib.Station((0.0, 0.0, CHORD[0][0] + (TIP - CHORD[0][0]) * t), whole.u, whole.v, whole.t) for t in marks]
        return build

    for i, (a, b) in enumerate(zip(marks, marks[1:])):              # pieces, because their lengths differ
        n = max(1, round((b - a) * (TIP - CHORD[0][0]) / 18))       # short ones: a long twisted face bends along its diagonal, and what lies on it sinks in
        s.loft(stations([a + (b - a) * k / n for k in range(n + 1)]), lambda t, a=a, b=b: blade_section(a + (b - a) * t), caps=(i == 0, i == len(marks) - 2), size=ALWAYS)
        for part in (1, -1):
            c.loft(stations((a, b)), lambda t, a=a, b=b, part=part: blade_section(a + (b - a) * t, part))

    for side in (-1, 1):
        for z in range(420, 976, 37):                               # bars to step on
            x, y, _, q = on(z, 0, side, 0.3)
            s.box(x, y, z, 118, 3.0, 5, yaw=q, bevel=0.8, size=5)
        for z in (470, 640, 810, 950):                              # bands around the blade, where its skin is riveted to the spars
            half = next(a0 + (a1 - a0) * (z - z0) / (z1 - z0) for (z0, a0, _), (z1, a1, _) in zip(CHORD, CHORD[1:]) if z <= z1)
            x, y, _, q = on(z, 0, side, 0.1)
            s.box(x, y, z + 9, 2 * DECK * half, 2.4, 13, yaw=q, bevel=0.6, size=8)
            for k in range(-3, 4):
                x, y, _, q = on(z, 0.29 * k * DECK * half, side, 1.6)
                s.tube(x, y, z + 9, 1.7, 1.6, 6, yaw=q, roll=90, size=2.5)
    s.tube(0, 0, 343, 58, 16, 20, bevel=1.5, size=16)               # the root
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        s.tube(51 * math.cos(a), 51 * math.sin(a), 353, 3.6, 6, 6, size=4)
    return s, c


def hub():
    s = Round().lathe(0, 0, 0, [(0.5, -432), (34, -428), (92, -398), (160, -330), (214, -252), (243, -196), (HUB, -178), (HUB, 178), (240, 186), (150, 186), (150, 194), (92, 194),
                                (92, 214), (0.5, 214)], 40, smooth=True, size=ALWAYS)
    for z in (-150, 150):
        s.lathe(0, 0, z, [(HUB - 2, -14), (HUB + 8, -12), (HUB + 8, 12), (HUB - 2, 14)], 40, size=10)
    for i in range(20):
        a = math.tau * (i + 0.5) / 20
        s.tube(218 * math.cos(a), 218 * math.sin(a), 188, 7, 8, 6, size=8)
    for i in range(BLADES):
        with s.at(yaw=360 / BLADES * i):
            s.tube(286, 0, 0, 92, 78, 24, pitch=90, end=74, bevel=2.0, closed=True, size=60)
            s.tube(328, 0, 0, 82, 12, 24, pitch=90, bevel=1.5, closed=True, size=12)
            for k in range(10):
                b = math.tau * (k + 0.5) / 10
                s.tube(336, 70 * math.cos(b), 70 * math.sin(b), 4, 6, 6, pitch=90, size=4)
            for y in (-1, 1):
                s.span(222, 282, *sorted((y * 92, y * 100)), -110, 110, bevel=1.5, size=14)
    c = Hull()
    for i in range(3):                      # a drum of 12 sides out of three boxes, and its nose
        c.box(0, 0, 0, 2 * HUB * math.cos(math.radians(30)), 2 * HUB * math.sin(math.radians(30)), 370, yaw=60 * i)
    c.tube(0, 0, -270, 215, 190, 6, end=215)
    return s, c


def hub_ring():
    s = Round()
    for side in (-1, 1):
        s.lathe(0, 0, side * 167, [(318, -17), (360, -17), (372, -8), (372, 8), (360, 17), (318, 17), (318, -17)], 48, size=ALWAYS)
        for i in range(28):
            a = math.tau * (i + 0.5) / 28
            s.tube(344 * math.cos(a), 344 * math.sin(a), side * 186, 5, 5, 6, size=5)
    for i in range(7):
        with s.at(yaw=360 / 7 * i):
            s.span(319, 330, -96, 96, -152, 152, bevel=2.0, size=60)
            for y in (-1, 1):
                s.span(320, 366, *sorted((y * 84, y * 96)), -152, 152, bevel=1.5, size=20)
            s.tube(340, 0, 0, 74, 26, 24, pitch=90, bevel=1.5, closed=True, size=26)
        with s.at(yaw=360 / 7 * (i + 0.5)):
            for side in (-1, 1):            # bars across, between the sockets one sees through
                s.bar((345, side * 46, -152), (345, -side * 46, 152), 10, 10, bevel=1.0, size=10)
    return s, None                          # nobody gets there


def axle():
    """Six sides like the shaft, corner above and below."""
    s, c = Round(), Hull()
    side, thick = AXLE_IN * math.tan(math.radians(30)), 25.0
    out = (AXLE_IN + thick) * math.tan(math.radians(30))
    for turn in (60, 120, 240, 300):                                # the four slanted sides, Y points away from the axis
        for shape in (s, c):
            with shape.at(roll=-turn):
                shape.loft(Line((-AXLE, 0, 0), (AXLE, 0, 0)).stations(), [(AXLE_IN, -side), (AXLE_IN + thick, -out), (AXLE_IN + thick, out), (AXLE_IN, side)], size=ALWAYS)
        with s.at(roll=-turn):
            for x in range(-600, 601, 150):
                s.span(x - 6, x + 6, AXLE_IN - 7, AXLE_IN + 1, -side + 8, side - 8, bevel=1.0, size=8)
    half = 62.0                                                     # half the width of a window
    for y in (-1, 1):
        low, high = AXLE_IN, AXLE_IN + thick
        c.span(-AXLE, AXLE, *sorted((y * low, y * high)), -out, out)
        for z0, z1 in ((-out, -62), (102, out)):
            s.span(-AXLE, AXLE, *sorted((y * low, y * high)), z0, z1, bevel=1.5, size=ALWAYS)
        for x0, x1 in zip((-AXLE, *(x + half for x in WINDOWS)), (*(x - half for x in WINDOWS), AXLE)):
            s.span(x0, x1, *sorted((y * (low + 1), y * (high - 1))), -63, 103, bevel=1.0, size=26)
        for z in (-10, 48):                                         # two bars in front of every window
            s.tube(0, y * (low + 12), z, 2.6, 2 * AXLE - 40, 8, pitch=90, size=5)
    floor = (AXLE_IN / math.cos(math.radians(30)) - AXLE_FLOOR) / math.tan(math.radians(30)) - 1
    for shape in (s, c):
        shape.span(-AXLE, AXLE, -floor, floor, -AXLE_FLOOR - 8, -AXLE_FLOOR, size=ALWAYS)
    for x in range(-630, 640, 30):
        s.span(x - 1.5, x + 1.5, -floor + 30, floor - 30, -AXLE_FLOOR - 1, -AXLE_FLOOR + 1.2, skip=('-z',), size=2)
    for x in (-AXLE + 14, -207, 207, AXLE - 14):                    # collars. The two in the middle hold the ring with the blades
        reach = 346 if abs(x) < 300 else 336
        s.loft(Curve(0.0, (x, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), 1, up=(1.0, 0.0, 0.0), reach=reach).stations(0, 360, 48),
               lambda t: [(hexagon(360 * t) / WALL * (AXLE_IN + 8), -13), (reach, -13), (reach, 13), (hexagon(360 * t) / WALL * (AXLE_IN + 8), 13)], caps=(False, False), size=ALWAYS)
    return s, c


def flap():
    r, low, high = 235.0, -14.0, FLAP_HINGE + AXLE_FLOOR - 4.0
    outline = [(FLAP_HINGE + r * math.cos(a), r * math.sin(a)) for a in (math.tau * (i + 10) / 40 for i in range(40))]
    cut = [(min(max(x, low), high), z) for x, z in outline]
    points = []
    for p in cut:                           # several points of the circle end on the same straight edge
        while len(points) > 1 and abs(points[-1][0] - p[0]) < 0.01 and abs(points[-2][0] - p[0]) < 0.01:
            points.pop()
        points.append(p)

    def slab(s, y0, y1, grow=0.0, **more):
        s.loft(Line((0, y0, 0), (0, y1, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations(),
               [(FLAP_HINGE + (x - FLAP_HINGE) * (1 + grow), z * (1 + grow)) for x, z in points], **more)

    s, c = Round(), Hull()
    slab(s, -3, 3, bevel=1.0, size=ALWAYS)
    for side in (-1, 1):
        for z in (-110, 0, 110):
            s.span(low + 12, min(high, FLAP_HINGE + math.sqrt(r * r - z * z)) - 12, *sorted((side * 2.6, side * 9)), z - 5, z + 5, bevel=1.0, size=9)
        for x in (110, 250):
            s.span(x - 6, x + 6, *sorted((side * 2.4, side * 11)), -math.sqrt(r * r - (x - FLAP_HINGE) ** 2) + 12, math.sqrt(r * r - (x - FLAP_HINGE) ** 2) - 12, bevel=1.0, size=11)
        for i in range(24):
            a = math.tau * (i + 0.5) / 24
            x = FLAP_HINGE + (r - 11) * math.cos(a)
            if low + 10 < x < high - 10:
                s.tube(x, side * 4, (r - 11) * math.sin(a), 3.4, 3, 6, roll=90, size=3)
    s.tube(0, 0, 0, 9, 190, 14, bevel=1.0, size=ALWAYS)
    for z in (-70, 0, 70):
        s.tube(0, 0, z, 13, 26, 14, bevel=1.0, size=20)
    c.span(low, high, -5, 5, -150, 150)
    c.span(70, high - 10, -4, 4, -225, 225)
    return s, c


def gate():
    s = Round()
    for z in (110, 74, 38):
        s.span(-2.5, 2.5, -105, 105, z - 5, z, bevel=0.8, size=5)
    for y in (-104, -35, 35, 104):
        s.span(-3, 3, y - 3, y + 3, 0, 111, bevel=0.8, size=6)
    s.span(-3.6, 3.6, -107, 107, 0, 18, bevel=1.0, size=ALWAYS)
    for y0, y1 in ((-104, -35), (-35, 35), (35, 104)):          # crossed bars: this part of the railing is not like the others
        s.bar((0, y0, 20), (0, y1, 104), 2.4, 2.4, size=3)
        s.bar((0.6, y0, 104), (0.6, y1, 20), 2.2, 2.2, size=3)
    return s, Hull().span(-4, 4, -107, 107, 0, 112)


ROPE = 1.7                  # radius of the ropes of the railings, with some room


def knot():
    """A strip of cloth, tied around a rope of a railing that goes along X. The origin is the middle of the rope, the long end hangs from KNOT below it."""
    s = Round()
    for x, turn in ((-2.6, 9), (1.4, -7), (4.6, 5)):            # twice around it, the second time over the first
        with s.at(x, 0, 0, yaw=turn):
            s.path([(0.25 * math.sin(3 * a), (ROPE + 0.5) * math.cos(a), (ROPE + 0.5) * math.sin(a)) for a in (math.tau * i / 14 - 1.4 for i in range(15))], 0.95, 6, size=ALWAYS, closed=False)
    s.pad(1.0, -0.8, -3.2, 5.2, 4.4, 4.2, puff=0.8, columns=6, wrinkle=lambda x, y, z: 0.35 * math.sin(2.4 * x + 1.3 * z) + 0.25 * math.sin(3.1 * y), size=ALWAYS)

    def tail(u, v):                                             # the short end
        w = (u - 0.5) * (3.0 + 6.0 * v)
        return 2.6 + 7.5 * v + 0.35 * w, -1.0 - 2.4 * math.sin(1.4 * v) + 0.9 * math.cos(2.2 * w) * v, -3.4 - 13.0 * v ** 1.3 + 0.5 * w * (1 - v)
    s.sheet(4, 8, tail, size=ALWAYS, thick=0.35, up=(0.0, 1.0, 0.0))
    return s, None


KNOT = 3.5


def streamer():
    """Hangs along +Z of the mesh. Only a little swing in it: this is also how it looks before there is any wind"""
    def point(u, v):
        swing = 4.6 * v ** 1.3
        q = 1.7 * math.pi * v
        turn = 0.55 * math.sin(2.3 * math.pi * v) + 0.5 * v
        w = (u - 0.5) * (4.0 + 11.0 * min(v / 0.22, 1.0) ** 0.7 - 1.5 * v)          # gathered where it is tied
        fold = (1.9 - 1.1 * v) * math.cos(2.5 * math.pi * (u - 0.5) + 0.8 * v) * min(1.0, 0.35 + 2.0 * v) + 0.8 * v * math.sin(9.0 * v + 4.0 * u)
        end = 1.0 + (0.028 * math.sin(9.4 * u) + 0.018 * math.sin(23.0 * u)) * v ** 6    # its lower edge is torn
        x, y = w, fold
        return (swing * math.sin(q) + x * math.cos(turn) - y * math.sin(turn), swing * 0.6 * math.cos(1.6 * q) - swing * 0.6 + x * math.sin(turn) + y * math.cos(turn), 170 * v * end)

    return Round().sheet(8, 30, point, size=ALWAYS, thick=0.35, up=(0.0, 1.0, 0.0)), None


def cloudy(seed):
    """Soft random numbers from 0 to 1 over a plane, about one hill every `size` cm"""
    known = {}

    def corner(i, j, salt):
        key = i, j, salt
        if key not in known:
            known[key] = random.Random(f'{seed} {i} {j} {salt}').random()
        return known[key]

    def value(x, z, size, salt=0):
        i, j = math.floor(x / size), math.floor(z / size)
        u, v = x / size - i, z / size - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        return (corner(i, j, salt) * (1 - u) + corner(i + 1, j, salt) * u) * (1 - v) + (corner(i, j + 1, salt) * (1 - u) + corner(i + 1, j + 1, salt) * u) * v
    return value


BANDS = 470, 640, 810, 950      # around the blade, where its skin is riveted to the spars


def half_flat(z):
    """Half the width of the flat side of a blade, so far from the axis"""
    return DECK * next(a0 + (a1 - a0) * (z - z0) / (z1 - z0) for (z0, a0, _), (z1, a1, _) in zip(CHORD, CHORD[1:]) if z <= z1 + 0.001)


def blade_strip():
    """Where people walked: a line along both edges of the flat side and slanted stripes between them. The paint is a skin that follows the twist of the blade.
    It has flaked off everywhere, and most in the middle, where people walked. The bars stick out of it"""
    s = Round()
    first, last = 424.0, TIP - 7.0
    for side in (-1, 1):
        noise = cloudy(f'paint {side}')

        def left(x, z, side=side, noise=noise):
            """How many cm it is to the edge of the paint, above 0 where there is some"""
            u, half = abs(x), 0.95 * half_flat(z)
            line = 4.5 - abs(u - half + 4.5)
            across = (z + side * 0.8 * x) / 1.28
            stripe = min(10.5 - abs(across % 37.0 - 18.5), half - 17.0 - u)
            paint = min(max(line, stripe), z - first, last - z)
            if paint < -6:
                return paint
            rough = 0.44 * noise(x, z, 31, 0) + 0.30 * noise(x, z, 12, 1) + 0.26 * noise(x, z, 6.5, 2)
            walked = 0.17 * math.exp(-(x / 26) ** 2) if u < half - 14 else 0.0
            return min(paint + 1.4 * (noise(x, z, 7, 3) - 0.5), 40.0 * (rough - 0.36 - walked))

        def build(out, error, side=side, left=left):
            step = 3.0 if error < 0.3 else 8.0 if error < 1.5 else 16.0
            columns, rows = math.ceil(156 / step), math.ceil((last - first) / step)
            x_of, z_of = [step * (i - columns / 2) for i in range(columns + 1)], [first + (last - first) * j / rows for j in range(rows + 1)]
            field = [[left(x, z) for z in z_of] for x in x_of]

            def place(x, z):
                band = any(abs(z - at - 9) < 8 for at in BANDS)
                px, py, pz, q = on(z, x, side, 1.75 if band else 0.5)
                return (px, py, pz), (-side * math.sin(math.radians(q)), side * math.cos(math.radians(q)), 0.0)

            for i in range(columns):
                for j in range(rows):
                    corners = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                    outline = []
                    for (a, b), (c, d) in zip(corners, corners[1:] + corners[:1]):
                        p, q = field[a][b], field[c][d]
                        if p > 0:
                            outline.append((x_of[a], z_of[b]))
                        if (p > 0) != (q > 0):
                            t = p / (p - q)
                            outline.append((x_of[a] + (x_of[c] - x_of[a]) * t, z_of[b] + (z_of[d] - z_of[b]) * t))
                    if len(outline) > 2:
                        out.face(*zip(*(place(*at) for at in outline)))
        s.part(ALWAYS, build)
    return s, None


def torn():
    """The end of a walkway that broke off: 180 wide, its broken edge at x = 0, the piece that is gone was at +X. The top of the walkway is z = 0. Nothing of it can be stood on"""
    r = random.Random(41)
    s = Round()
    for side, long, down in ((-1, 34, 13), (1, 21, 6)):         # the two beams, bent down before they broke
        way = [(-30, side * 82, -20), (0, side * 82, -20.5), (0.55 * long, side * 82, -22 - 0.3 * down), (long, side * (82 - 0.1 * down), -22 - down)]
        for a, b in zip(way, way[1:]):
            s.bar(a, b, 7, 17, size=ALWAYS, bevel=0.8)
    for i in range(17):                                         # bars of the grating, each one broken somewhere else
        y = -72 + 9 * i + r.uniform(-1, 1)
        long, down, aside = r.uniform(4, 26), r.uniform(1, 11), r.uniform(-3, 3)
        if 3 <= i <= 8:
            continue
        s.bar((-14, y, -5), (0.4 * long, y, -5.6 - 0.2 * down), 1.4, 5, size=5)
        s.bar((0.4 * long - 0.3, y, -5.6 - 0.2 * down), (long, y + aside, -6 - down), 1.3, 4.6, size=5)

    # A piece of it did not fall: its bars are bent down and two flat ones still hold them together
    c, sn = math.cos(math.radians(64)), math.sin(math.radians(64))
    for i in range(6):
        y = -45 + 9 * i
        long = (39, 47, 58, 55, 61, 42)[i]
        s.bar((-14, y, -5), (3, y, -5.4), 1.4, 5, size=ALWAYS).bar((2.6, y, -5.2), (7, y, -8.5), 1.4, 5, size=ALWAYS)
        s.bar((6.8, y, -8), (6.8 + long * c, y + 0.06 * long, -8 - long * sn), 1.4, 5, size=ALWAYS)
    for d, a, b in ((13, -50, 5), (34, -49, 4)):
        s.bar((6.8 + d * c, a + 0.06 * d, -8 - d * sn), (6.8 + d * c, b + 0.06 * d, -8.6 - d * sn), 0.9, 3.6, size=ALWAYS)
    for y, x, z in ((46, 17, -41), (57, -6, -30)):               # and two rods that held it from below
        s.path([(-6, y, -12), (0.35 * x - 3, y + 1, 0.4 * z - 6), (x, y - 3, z)], 1.5, 8, size=ALWAYS)
    return s, None


def grate():
    s = Round()
    for z0, z1 in ((0, 9), (103, 110), (206, 215)):
        s.span(3, 150, -3.5, 3.5, z0, z1, bevel=1.0, size=ALWAYS)
    for x0, x1 in ((0, 9), (141, 150)):
        s.span(x0, x1, -4, 4, 0, 215.5, bevel=1.0, size=ALWAYS)
    for i in range(1, 11):
        s.tube(4.5 + 141 * i / 11, 0, 107.5, 1.4, 208, 8, size=5)
    s.bar((12, 0, 12), (138, 0, 100), 2.4, 5, size=6)
    for z in (22, 190):                                         # hinges
        s.tube(0, 0, z, 6, 20, 12, bevel=0.8, size=10)
    return s, Hull().span(0, 150, -4, 4, 0, 215)


def shutter():
    long, wide = SHUTTER
    s = Round(relief=True)
    s.loft(Line((0, 0, 0), (0, 0, long), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)).stations(),
           [(-wide / 2, -2), (-wide / 2 + 26, -7), (wide / 2 - 26, -7), (wide / 2, -2), (wide / 2, 2), (wide / 2 - 26, 7), (-wide / 2 + 26, 7), (-wide / 2, 2)], bevel=1.0, size=ALWAYS)
    for z in (18, 160, 325, 465, 605, 770, 912):
        for side in (-1, 1):
            s.box(0, side * 9, z, wide - 56, 6, 9, bevel=1.0, size=9)
    for x in (-70, 70):
        s.box(x, -10, long / 2, 8, 7, long - 40, bevel=1.0, size=12)
    s.tube(0, 0, long / 2, 9, long + 26, 14, bevel=1.0, size=ALWAYS)        # its axis
    return s, None


def tarp():
    def point(u, v):
        hang = 330 * v * (1 - 0.05 * math.sin(math.pi * u) * v)
        fold = 9 * math.sin(3.4 * math.pi * u + 1.8 * v) * (0.35 + v) + 14 * v * v * math.sin(1.3 * math.pi * u)
        return fold, 250 * (u - 0.5) * (1 - 0.07 * v), -4 - hang

    s = Round().sheet(16, 14, point, size=ALWAYS, thick=0.6, up=(1.0, 0.0, 0.0))
    s.tube(0, 0, 0, 3, 262, 10, roll=90, size=ALWAYS)           # the pole it is tied to
    for i in range(6):
        s.box(0, 250 * (i / 5 - 0.5) * 0.97, -3, 8, 3.5, 13, size=6)
    return s, None


LID = 25.0                  # so far in front of the end of the bundle lies the face of the lids of the bulkheads


def hose_ways():
    """Radius and points of every hose of the bundle"""
    r = random.Random(23)
    for i, (radius, y, z) in enumerate(((15, -6, 0), (11, 22, 5), (11, -33, 3), (7.5, 9, 25), (7.5, -18, 23), (5, 41, -4))):
        sag = 62 + 6 * i + r.uniform(-5, 5)
        yield radius, [(1015 * k / 14, y + 7 * math.sin(math.pi * k / 14) * math.sin(0.9 * k + i), z - sag * (1 - (2 * k / 14 - 1) ** 2)) for k in range(15)]


def hose_end(first):
    """What the bundle goes into at a bulkhead: a plate on its wall or on its lid, with a sleeve for every hose. Same origin and same scale as the bundle, whose end lies 1 cm inside
    of the wall. `first`: the end at x = 0, otherwise the one at 1015"""
    s = Round()
    end, way_in = (0.0, 1.0) if first else (1015.0, -1.0)

    def cross_at(points, x):
        """Where a hose is at x, and its direction away from the wall"""
        for p, q in zip(points, points[1:]):
            if p[0] <= x <= q[0]:
                t = (x - p[0]) / (q[0] - p[0])
                d = unit(sub(q, p))
                return tuple(a + (b - a) * t for a, b in zip(p, q)), tuple(way_in * v for v in d)

    plate = end + way_in * (LID + 7)
    found = [(radius, *cross_at(points, plate)) for radius, points in hose_ways()]
    dots = [(p[1] + (radius + 9) * math.cos(a), p[2] + (radius + 9) * math.sin(a)) for radius, p, _ in found for a in (math.tau * i / 12 for i in range(12))]
    outline = hull_of(dots)
    s.loft(Line((end - way_in * 4, 0, 0), (plate, 0, 0)).stations(), outline, bevel=1.0, size=ALWAYS)
    middle = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)
    for i in range(10):                                         # its bolts
        a = math.tau * (i + 0.5) / 10
        reach = next(t for t in (0.5 * k for k in range(400)) if not within(outline, (middle[0] + (t + 5.5) * math.cos(a), middle[1] + (t + 5.5) * math.sin(a))))
        s.tube(plate + way_in * 1.2, middle[0] + reach * math.cos(a), middle[1] + reach * math.sin(a), 2.4, 3.4, 6, pitch=90, size=4)
    for radius, p, d in found:
        for far, more in ((13 + 0.25 * radius, 2.4), (5, 4.6)):         # a sleeve, and the ring it sits in
            s.path([tuple(a - 4 * b for a, b in zip(p, d)), tuple(a + far * b for a, b in zip(p, d))], radius + more, 14, size=ALWAYS if radius > 8 else 12)
    return s, None


def hull_of(points):
    """The convex outline around points of a plane"""
    points = sorted(set(points))

    def half(points):
        found = []
        for p in points:
            while len(found) > 1 and (found[-1][0] - found[-2][0]) * (p[1] - found[-2][1]) - (found[-1][1] - found[-2][1]) * (p[0] - found[-2][0]) <= 0:
                found.pop()
            found.append(p)
        return found[:-1]
    return half(points) + half(points[::-1])


def within(outline, p):
    return all((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) > 0 for a, b in zip(outline, outline[1:] + outline[:1]))


def hoses():
    s = Round()
    for radius, way in hose_ways():
        s.path(way, radius, 12 if radius > 8 else 8, size=ALWAYS if radius > 8 else 2 * radius, closed=False)
    for x in (0, 1015):                                         # what it hangs in, shared with the next one
        s.box(x, 3, 36, 9, 92, 7, bevel=1.0, size=10)
        for y in (-46, 52):
            s.box(x, y, 8, 9, 6, 62, bevel=1.0, size=10)
        s.box(x, 3, -19, 9, 92, 7, bevel=1.0, size=10)
    return s, None


# --- Build --------------------------------------------------------------------------------------------------------------------

meshes = {}


def add(name, shape, material=None, **more):
    shape, hull = shape
    meshes[name] = static_mesh(name, shape, material or existing('M_Metal'), hull, **more)


if __name__ != 'build_kit_fans':                    # place_fans.py imports it for its numbers
    concrete = existing('M_Concrete')
    iron = existing('M_Bar')
    add('SM_Fans_Panel', panel(), concrete)
    add('SM_Fans_Slope', slope(), concrete)
    add('SM_Fans_Rib', rib(), concrete)
    add('SM_Fans_Bulkhead', bulkhead(), iron)
    add('SM_Fans_Bulkhead_Foot', bulkhead('foot'), iron)
    add('SM_Fans_Bulkhead_Door', bulkhead('door'), iron)
    add('SM_Fans_Hub', hub(), lod_scale=1.0)
    add('SM_Fans_Hub_Ring', hub_ring(), lod_scale=1.0)
    add('SM_Fans_Blade', blade(), lod_scale=1.0)
    add('SM_Fans_Axle', axle())
    add('SM_Fans_Flap', flap(), lod_scale=1.0)
    add('SM_Fans_Gate', gate(), thin=5.0, lod_scale=1.0)
    add('SM_Fans_Streamer', streamer(), existing('M_Cloth'), lods=False)
    add('SM_Fans_Knot', knot(), existing('M_Cloth'), lod_scale=1.0)
    add('SM_Fans_Torn', torn(), lod_scale=1.0)
    add('SM_Fans_Blade_Strip', blade_strip(), existing('M_Enamel'), lod_scale=1.0)
    add('SM_Fans_Grate', grate(), thin=2.0, lod_scale=1.0)
    add('SM_Fans_Shutter', shutter(), lod_scale=1.0)
    add('SM_Fans_Tarp', tarp(), existing('M_Cloth_Worn'), lods=False)
    add('SM_Fans_Hoses', hoses(), existing('M_Hose'))
    add('SM_Fans_Hose_End_A', hose_end(True), iron, lod_scale=1.0)
    add('SM_Fans_Hose_End_B', hose_end(False), iron, lod_scale=1.0)
    RESULT = report(meshes)
