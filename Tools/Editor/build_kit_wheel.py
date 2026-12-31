"""Meshes that only the hall of the wheel uses (place_wheel.py). Units are cm. Safe to run again. Run build_kit.py first.

    SM_Wheel_Hub, _Spoke, _Rim      the wheel of 46 m, axis along Z. 1 hub, 8 spokes (every 45 degrees), 16 rims (every 22.5), all with the same origin in the middle.
                                    A spoke and a rim lie around +X. 96 pins between the two plates of the rim, 150 from pin to pin
    SM_Wheel_Pinion                 8 teeth that fit between these pins, axis along Z, with its shaft towards +Z. Teeth at 0, 45, 90 ... degrees
    SM_Wheel_Axle                   the hollow axle one walks through, along X, 1300 long, origin on the axis, floor 150 below it. Slits show the hub that turns around it
    SM_Wheel_Pylon                  carries the axle, spans Y, origin at its foot, axis 2650 above it
    SM_Wheel_Clamp                  brake shoe, its face at x 0 looks along +X. Ring for the rope at (-135, 450, 447), origin on the floor
    SM_Wheel_Bridge                 1585 along +X, walking surface at z 0
    SM_Wheel_Gearbox                stands on the floor, a crank fits to (70, 0, 110) with the same yaw
    SM_Wheel_Chain                  10 m of heavy chain along +Z
    SM_Wheel_Bucket                 hangs on the chains at the walls, origin at the chain, the wall is at -X
    SM_Wheel_Cabin                  of the paternoster, floor at z 0, open at +X, 320 x 320. A plate above and one below close the shaft between two cabins that are 950 apart
"""
import importlib
import math
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)
from kit_lib import Shape, append_buffers, existing, report, static_mesh

# place_wheel.py uses the same numbers
RIM, RIM_IN, PIN = 2300, 2096, 2250             # radii of the wheel: outside, inside, middle of the pins
PINS, TEETH = 96, 8
AXLE_IN, AXLE_OUT, AXLE, DOWN = 264, 300, 1300, 150         # the hollow axle: radii, length, how far its floor lies below the axis
PYLON = 2650
BRIDGE = 1585
CABIN, PLATE, SPACING = 160, 335, 950           # half its width and depth, height of the plates, distance of two cabins
ROOF = 262

metal, deck = existing('M_Metal'), existing('M_Deck')
meshes = {}


def arc(s, r0, r1, w0, w1, first, last, n, axis='z', size=None, up=0.0):
    """A bent beam: a part of a ring from radius r0 to r1 and from w0 to w1 along the axis, from angle `first` to `last`. Around X the angles go from +Y to +Z,
    and `up` is the height of the axis."""
    whole = abs(last - first - 360) < 1e-6

    def at(r, a, w):
        c, d = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
        return (c, d, w) if axis == 'z' else (w, c, d)

    def point(r, a, w):
        x, y, z = at(r, a, w)
        return x, y, z + up

    def build(m, error):
        steps = n
        while steps > 1 and r1 * (1 - math.cos(math.radians((last - first) / steps))) < error:
            steps = (steps + 1) // 2
        vertices, normals, triangles = [], [], []

        def quad(corners, directions):
            k = len(vertices)
            vertices.extend(corners)
            normals.extend(directions)
            triangles.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])

        for i in range(steps):
            a, b = first + (last - first) * i / steps, first + (last - first) * (i + 1) / steps
            for r, way in ((r1, 1), (r0, -1)):
                p, q = at(way, a, 0), at(way, b, 0)
                quad([point(r, a, w0), point(r, b, w0), point(r, b, w1), point(r, a, w1)], [p, q, q, p])
            for w, way in ((w1, 1), (w0, -1)):
                quad([point(r0, a, w), point(r1, a, w), point(r1, b, w), point(r0, b, w)], [at(0, 0, way)] * 4)
        if not whole:
            for a, way in ((first, -90), (last, 90)):
                quad([point(r0, a, w0), point(r1, a, w0), point(r1, a, w1), point(r0, a, w1)], [at(1, a + way, 0)] * 4)
        append_buffers(m, vertices, normals, triangles)

    s.parts.append((size or min(r1 - r0, w1 - w0), build))
    return s


def radial(s, r0, r1, wide, z0, z1, angle=0.0, **more):
    """A straight box along a radius around Z."""
    c, d = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return s.box((r0 + r1) / 2 * c, (r0 + r1) / 2 * d, (z0 + z1) / 2, r1 - r0, wide, z1 - z0, yaw=angle, **more)


# --- The wheel ------------------------------------------------------------------------

def hub():
    s = Shape()
    for z in (-1, 1):
        a, b = sorted((z * 205, z * 262))
        s.lathe(0, 0, 0, [(520, a), (520, b), (330, b), (330, a), (520, a)], 64, size=200)
        a, b = sorted((z * 262, z * 270))
        s.lathe(0, 0, 0, [(480, a), (480, b), (440, b), (440, a), (480, a)], 64, size=12)
    s.lathe(0, 0, 0, [(392, -13), (392, 13), (336, 13), (336, -13), (392, -13)], 64, size=60)
    for i in range(16):                             # these pass behind the slits of the axle
        radial(s, 334, 384, 30, -207, 207, 22.5 * i + 11.25, size=60)
    for i in range(8):
        radial(s, 440, 604, 118, -240, 240, 45 * i, size=120)
        for z in (-1, 1):
            radial(s, 470, 590, 150, *sorted((z * 236, z * 277)), 45 * i, size=60)
    return s


def spoke():
    """Two beams that come closer together towards the rim, with a lattice in between, and a part of the ring that joins all spokes."""
    s = Shape()
    near, far, r0, r1 = 222, 141, 560, RIM_IN + 26

    def half(r):
        return near + (far - near) * (r - r0) / (r1 - r0)

    slope = math.degrees(math.atan2(far - near, r1 - r0))
    long = math.hypot(r1 - r0, far - near)
    for z in (-1, 1):
        middle = (r0 + r1) / 2
        s.box(middle, 0, z * half(middle), long, 12, 40, pitch=z * slope, size=200)
        for y in (-24, 24):
            s.box(middle, y, z * half(middle), long - 4, 36, 9, pitch=z * slope, size=60)
        radial(s, RIM_IN - 190, RIM_IN + 40, 190, *sorted((z * 154, z * 163)), size=60)
        arc(s, 1240, 1266, *sorted((z * 176, z * 190)), -22.5, 22.5, 6, size=60)
    stops = [720, 980, 1240, 1500, 1760, 2000]
    for i, r in enumerate(stops):
        s.box(r, 0, 0, 16, 56, 2 * half(r) - 30, size=60)
        if i:
            a, b = stops[i - 1], r
            for way in (-1, 1):
                low, high = -way * (half(a) - 22), way * (half(b) - 22)
                s.box((a + b) / 2, way * 7, (low + high) / 2, math.hypot(b - a, high - low), 8, 12, pitch=math.degrees(math.atan2(high - low, b - a)), size=26)
    return s


def rim():
    s = Shape()
    for z in (-1, 1):
        arc(s, RIM_IN, RIM, *sorted((z * 130, z * 152)), -11.25, 11.25, 3, size=200)
        arc(s, RIM - 24, RIM + 2, *sorted((z * 151, z * 176)), -11.25, 11.25, 3, size=60)
        arc(s, RIM_IN - 2, RIM_IN + 20, *sorted((z * 151, z * 172)), -11.25, 11.25, 3, size=40)
        for a in (-7.5, 0, 7.5):
            radial(s, RIM_IN + 18, RIM - 22, 9, *sorted((z * 150, z * 168)), a, size=12)
        radial(s, RIM_IN + 30, RIM - 36, 46, *sorted((z * 150, z * 164)), 11.25, size=20)
    arc(s, RIM_IN + 6, RIM_IN + 14, -131, 131, -11.25, 11.25, 3, size=200)
    for i in range(PINS // 16):
        a = math.radians(-9.375 + 3.75 * i)
        s.tube(PIN * math.cos(a), PIN * math.sin(a), 0, 8.5, 268, 10, size=40)
    for a in (-7.5, 0, 7.5):                        # buckets, left from a time when it was driven by what fell into them. The pinion reaches down to 2212
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.box(2148 * c - 10 * d, 2148 * d + 10 * c, 0, 92, 7, 258, yaw=a + 24, size=60)
    return s


def pinion():
    s = Shape().lathe(0, 0, 0, [(26, -96), (124, -96), (132, -84), (132, 84), (124, 96), (26, 96)], 24, size=120)
    for i in range(TEETH):
        a = 360 / TEETH * i
        for r0, r1, wide in ((118, 168, 104), (164, 196, 86), (192, 224, 56)):
            radial(s, r0, r1, wide, -90 + wide * 0.02, 90 - wide * 0.02, a, size=40)
    for z, r in ((124, 46), (420, 34), (560, 58)):          # collars with keys, so that one sees the shaft turn
        s.tube(0, 0, z, r, 24, 16)
        radial(s, r - 4, r + 9, 18, z - 9, z + 9)
        radial(s, r - 4, r + 9, 18, z - 9, z + 9, 180)
    return s.tube(0, 0, 260, 21, 780, 14, size=60)


# --- What carries it ----------------------------------------------------------------------

def axle():
    s, hull = Shape(), Shape()
    half = AXLE / 2
    for side in (-1, 1):
        arc(s, AXLE_IN, AXLE_OUT, *sorted((side * 198, side * half)), 0, 360, 56, 'x', size=300)
        for x, r in ((half - 34, 344), (330, 322)):
            arc(s, AXLE_OUT - 2, r, *sorted((side * (x - 14), side * (x + 14))), 0, 360, 56, 'x', size=40)
        for x in (204, 420, half - 12):
            arc(s, AXLE_IN - 11, AXLE_IN + 2, *sorted((side * (x - 7), side * (x + 7))), 0, 360, 56, 'x', size=12)
    for i in range(12):                             # between these staves one sees the hub
        arc(s, AXLE_IN, AXLE_OUT, -200, 200, 30 * i - 8, 30 * i + 8, 3, 'x', size=100)
    s.box(0, 0, -DOWN - 8, AXLE - 2, 400, 16, size=200)
    for x in range(-600, 601, 75):
        s.box(x, 0, -DOWN + 0.5, 5, 396, 1, size=5)
    for y in (-1, 1):                               # rails for the hands, on posts
        s.tube(0, y * 196, -DOWN + 104, 2.6, AXLE - 30, 10, pitch=90, size=12)
        for x in range(-600, 601, 200):
            s.box(x, y * 196, -DOWN + 52, 5, 5, 104, size=8)
        hull.box(0, y * 216, 0, AXLE, 22, 2 * DOWN)
        hull.box(0, y * 190, 200, AXLE, 24, 110, roll=y * 42)
    hull.box(0, 0, -DOWN - 12, AXLE, 440, 24)
    hull.box(0, 0, AXLE_IN + 14, AXLE, 330, 28)
    return s, hull


def pylon():
    s, hull = Shape(), Shape()
    foot, top, high = 820, 285, 2560
    lean = math.degrees(math.atan2(foot - top, high))
    long = math.hypot(foot - top, high)

    def leg(z):
        return foot + (top - foot) * z / high

    arc(s, AXLE_OUT + 3, 430, -48, 48, 0, 360, 24, 'x', size=200, up=PYLON)
    for y in (-1, 1):
        for x in (-34, 34):
            s.box(x, y * leg(high / 2), high / 2, 20, 88, long, roll=-y * lean, size=88, bevel=2.0)
        s.box(0, y * leg(high / 2), high / 2, 50, 30, long - 20, roll=-y * lean, size=60)
        s.box(0, y * foot, 24, 170, 280, 48, size=100, bevel=4.0)
        s.box(0, y * (foot - 8), 80, 120, 170, 70, size=60, bevel=3.0)
        for x in (-62, 62):
            for v in (-105, 105):
                s.tube(x, y * foot + v, 54, 7, 16, 6, size=12)
        s.box(0, y * (leg(2310) + 12), 2310, 84, 130, 250, roll=-y * lean, size=100, bevel=3.0)          # ends below the axle: higher up it would come through its wall
        hull.box(0, y * leg(high / 2), high / 2, 90, 92, long, roll=-y * lean)
        hull.box(0, y * foot, 24, 170, 280, 48)
    levels = (900, 1650, 2200)
    for z in levels:
        s.box(0, 0, z, 56, 2 * leg(z), 74, size=74, bevel=2.0)
    for low, high_ in zip(levels, levels[1:]):
        a, b = leg(low) - 20, leg(high_) - 20
        for way in (-1, 1):
            s.box(way * 15, 0, (low + high_) / 2, 14, math.hypot(a + b, high_ - low), 26, roll=-way * math.degrees(math.atan2(high_ - low, a + b)), size=26)
    s.box(0, 0, 2262, 70, 380, 60, size=60)
    return s, hull


def clamp():
    s, hull = Shape(), Shape()
    for y, high in ((-160, 566), (0, 574), (160, 566)):             # brake blocks, the rim is bent
        s.box(-17, y, (356 + high) / 2, 34, 150, high - 356, bevel=2.5)
    s.box(-62, 0, 466, 58, 470, 250, bevel=4.0)
    for y in (-150, 150):
        s.box(-112, y, 330, 46, 44, 560, bevel=2.5)
        s.box(-190, y, 300, 26, 30, 480, pitch=16, bevel=1.5)
        s.box(-150, y, 36, 250, 60, 34, bevel=2.5)                  # skids, they lie on the rails
    for z in (90, 250, 560):
        s.box(-114, 0, z, 34, 262, 40, bevel=2.0)
    s.box(-146, 0, 466, 112, 120, 160, bevel=4.0)
    s.tube(-215, 0, 466, 30, 40, 18, pitch=90)
    s.box(-135, 320, 447, 34, 300, 46, bevel=2.0)                   # arm for the rope
    s.box(-135, 210, 380, 24, 26, 200, roll=-48)
    s.path([(-135 - 24 * math.cos(math.tau * i / 14) - 34, 450, 447 + 24 * math.sin(math.tau * i / 14)) for i in range(15)], 5, 8, size=30)
    s.box(-157, 450, 447, 14, 40, 30)
    hull.box(-100, 0, 300, 196, 470, 600)
    hull.box(-135, 350, 447, 36, 250, 48)
    return s, hull


def bridge():
    s, hull = Shape(), Shape()
    s.box(BRIDGE / 2, 0, -6, BRIDGE, 400, 12, size=200)
    hull.box(BRIDGE / 2, 0, -20, BRIDGE, 400, 40)
    n = 16
    step = (BRIDGE - 90) / n
    for y in (-1, 1):
        s.box(BRIDGE / 2, y * 185, -35, BRIDGE - 1, 20, 46, size=46, bevel=1.5)
        s.box(BRIDGE / 2, y * 150, -132, BRIDGE - 60, 20, 24, size=40, bevel=1.5)
        for h in (38, 74, 110):
            s.tube(BRIDGE / 2, y * 194, h, 2.6, BRIDGE - 4, 10, pitch=90)
        hull.box(BRIDGE / 2, y * 194, 55, BRIDGE, 10, 110)
        for i in range(n + 1):
            x = 45 + step * i
            s.box(x, y * 194, 55, 5, 5, 110)
            if i % 2 == 0:
                s.box(x, y * 166, -88, 12, 12, 100, roll=y * 14, size=12)
            if i < n:
                way = 1 if i % 2 else -1
                s.box(x + step / 2, y * 167, -88, math.hypot(step, 86), 9, 9, pitch=way * math.degrees(math.atan2(86, step)), roll=0, size=9)
        for x in (40, BRIDGE - 35):                 # these run along the columns
            s.box(x, y * 214, -44, 60, 34, 34, bevel=2.0)
            s.box(x, y * 214, -120, 44, 30, 26, bevel=2.0)
            s.box(x, y * 208, -82, 26, 20, 70)
    for i in range(n + 1):
        x = 45 + step * i
        s.box(x, 0, -26, 14, 370, 27)
        if i % 4 == 0:
            s.box(x, 0, -131, 14, 300, 18)
    return s, hull


# --- Machines --------------------------------------------------------------------------------

def gearbox():
    s = Shape().box(6, 0, 80, 118, 104, 150, size=100, bevel=5.0)
    s.box(4, 0, 6, 150, 136, 14, bevel=2.0).box(6, 0, 157, 126, 112, 8, bevel=2.0)
    s.box(66, 0, 104, 6, 70, 84, bevel=1.5)
    for y in (-1, 1):
        s.tube(-8, y * 55, 92, 34, 12, 20, roll=90).tube(-8, y * 60, 92, 13, 14, 12, roll=90)
        for i in range(6):
            a = math.tau * i / 6
            s.tube(-8 + 26 * math.cos(a), y * 62, 92 + 26 * math.sin(a), 2.2, 3, 6, roll=90)
        for x in (-38, 50):
            s.box(x, y * 54, 72, 10, 6, 128, bevel=1.0)
            s.tube(x + (8 if x < 0 else 0), y * 60, 15, 3.4, 5, 6)
    s.tube(-30, 26, 166, 9, 14, 12).tube(-30, 26, 174, 12, 5, 12)
    s.path([(-54, -30, 120), (-74, -30, 118), (-80, -32, 100), (-80, -34, 30), (-80, -36, 2)], 4, 8)
    return s, Shape().box(6, 0, 81, 120, 110, 162)


def chain():
    s = Shape()
    wide, wire, high, n = 34, 5.2, 50.0, 25
    for i in range(n):
        half, r = high / 2 - wide / 2, wide / 2 - wire
        z = 1000 / n * (i + 0.5)
        points = [(r * math.cos(a), half + r * math.sin(a)) for a in (math.pi * k / 5 for k in range(6))]
        points += [(-r * math.cos(a), -half - r * math.sin(a)) for a in (math.pi * k / 5 for k in range(6))]
        points.append(points[0])
        s.path([(0, u, z + v) if i % 2 else (u, 0, z + v) for u, v in points], wire, 7, size=wide)
    return s


def bucket():
    s = Shape()
    s.box(-24, 0, 0, 5, 120, 84, size=60, bevel=1.0)
    s.box(4, 0, -39, 56, 116, 5, size=40)
    s.box(36, 0, -6, 5, 116, 74, pitch=-14, size=60)
    for y in (-1, 1):
        s.box(6, y * 57, -6, 58, 5, 68, size=50)
        s.box(-34, y * 30, 10, 18, 14, 30, bevel=1.5)
    s.box(45, 0, 30, 7, 124, 7, size=8)
    return s.box(-38, 0, 10, 12, 90, 12, size=12)


def cabin():
    """The plates lie in two planes, so those of two cabins slide past each other where the line turns around."""
    s, hull = Shape(), Shape()
    c = CABIN
    s.box(1, 0, -7, 2 * c - 2, 2 * c, 14, size=100, bevel=1.0)
    hull.box(0, 0, -7, 2 * c, 2 * c, 14)
    for x in range(-140, 150, 28):
        s.box(x, 0, 0.4, 5, 2 * c - 24, 0.8, size=4)
    s.box(-5, 0, ROOF - 6, 2 * c - 14, 2 * c, 12, size=100, bevel=1.0)
    hull.box(-5, 0, ROOF - 6, 2 * c - 14, 2 * c, 12)
    for y in (-1, 1):
        s.box(-5, y * (c - 4), ROOF / 2, 2 * c - 16, 7, ROOF - 14, size=100)
        hull.box(-5, y * (c - 4), ROOF / 2 - 4, 2 * c - 14, 8, ROOF - 12)
        for x in (-c + 12, -52, 48, c - 24):
            s.box(x, y * (c + 1.5), ROOF / 2, 9, 5, ROOF - 20, size=9)
        for z in (30, 150, 240):
            s.box(-5, y * (c + 0.7), z, 2 * c - 40, 3.6, 7, size=7)
        for z in (24, 228):                         # they hold on to the rail
            s.box(0, y * (c + 2.6), z, 46, 6.8, 26, size=20)
        s.box(c - 16, y * (c - 9), ROOF / 2, 9, 10, ROOF - 16, size=12, bevel=1.0)          # frame around the open side
        s.tube(-5, y * (c - 15), 96, 2.3, 2 * c - 60, 10, pitch=90, size=6)
        for x in (-110, 100):
            s.box(x, y * (c - 11), 96, 4, 9, 4, size=4)
        s.box(-c + 7, y * (c - 9), ROOF / 2, 9, 10, ROOF - 16, size=12, bevel=1.0)
    s.box(c - 16, 0, ROOF - 17, 9, 2 * c - 20, 10, size=10)
    # The side towards the wheel: closed up to the hip, then a railing, then nothing
    s.box(-c + 6, 0, 36, 5, 2 * c - 22, 70, size=70)
    for z in (74, 110):
        s.tube(-c + 7, 0, z, 2.8, 2 * c - 20, 10, roll=90, size=6)
    for y in (-52, 52):
        s.box(-c + 7, y, 55, 5, 5, 108, size=6)
    hull.box(-c + 5, 0, 55, 10, 2 * c, 110)
    # Below and above
    s.box(c - 2, 0, -PLATE / 2 - 6, 4, 2 * c - 3, PLATE - 12, size=100)
    s.box(c - 9.5, 0, ROOF + PLATE / 2 - 2, 4, 2 * c - 3, PLATE + 2, size=100)
    hull.box(c - 5, 0, -PLATE / 2 - 5, 10, 2 * c, PLATE - 10)
    hull.box(c - 13, 0, ROOF + PLATE / 2 - 1, 10, 2 * c, PLATE)
    for y in (-110, 110):
        s.box(c - 74, y, -76, 180, 8, 8, pitch=44, size=8)
        s.box(c - 78, y, ROOF + 76, 200, 8, 8, pitch=50, size=8)
        s.box(c - 13.5, y, ROOF + PLATE / 2, 5, 14, PLATE - 8, size=10)
    s.tube(-20, 0, ROOF + 10, 26, 22, 16, size=30).box(-20, 0, ROOF + 26, 60, 22, 16, size=20)
    return s, hull


def add(name, shape, material=metal, **more):
    shape, hull = shape if isinstance(shape, tuple) else (shape, None)
    meshes[name] = static_mesh(name, shape, material, more.pop('collision', hull), **more)


# What turns, rides or drives is placed one by one, so its LODs begin closer to the camera
add('SM_Wheel_Hub', hub(), lod_scale=1.0)
add('SM_Wheel_Spoke', spoke(), lod_scale=1.0, thin=9.0)
add('SM_Wheel_Rim', rim(), lod_scale=1.0, thin=9.0)
# build_kit_fine.py makes SM_Wheel_Pinion, pinion() is its first version
add('SM_Wheel_Axle', axle(), thin=5.0)
add('SM_Wheel_Pylon', pylon())
add('SM_Wheel_Clamp', clamp(), lod_scale=1.0)
add('SM_Wheel_Bridge', bridge(), deck, meters=True, thin=5.0, lod_scale=1.0)
add('SM_Wheel_Gearbox', gearbox())
add('SM_Wheel_Chain', chain(), lod_scale=1.0)
add('SM_Wheel_Bucket', bucket(), lod_scale=1.0)
add('SM_Wheel_Cabin', cabin(), lod_scale=1.0, thin=5.0)
RESULT = report(meshes)
