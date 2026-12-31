"""Builds the meshes of place 17, `mist`, in /Game/Stratum/Greybox: the hanging platform with its girder and pylons, the far train and its viaduct. Units are cm.
Safe to run again. Needs build_kit.py, build_kit_things.py, build_kit_builders.py (a paint) and build_kit_dawn.py (its material and its helpers for far things).
place_mist.py places them.

The line: z = 0 is the floor of the docks and the deck of the platform. GIRDER above it one walks on the girder, everything between hangs or rolls:
  0            top of its walkway
  -8 .. -250   the girder
  -262 .. -330 the wheels of the platform, on two rails below it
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
import build_kit_dawn as dawn
importlib.reload(kit_lib)               # an open editor would keep the old version
importlib.reload(dawn)
import tube_lib
importlib.reload(tube_lib)
from build_kit_dawn import At, Far
from kit_lib import Shape, custom, existing, lib, mel, new_material, report, static_mesh
from round_lib import Line, Round, Station, rect, rounded, smooth_path

GIRDER = 1000.0
PIECE = 2650.0                          # length of a girder piece
PLATE = (265.0, 170.0)                  # of its walkway, along and across
DECK = (2400.0, 1400.0)                 # the platform, along the line and across
DOOR = 170.0                            # half of each opening in its railing, at both ends and in the middle of +Y
FRAME = 800.0                           # its two frames stand at -FRAME and FRAME
PYLON_Y = (930.0, 1290.0)               # their columns, seen from the line
SPAN = 12000.0                          # length of a piece of the viaduct
LOADS, LOAD_Y = ((-480, 5), (-40, 2), (400, 4)), -470          # stacks of plates on it: x and how many
CARS, CAR = 7, 4000.0                   # the train. Its nose is at x = 0, the rest behind it
REEL = -CAR * CARS - 120 - 2150.0       # the middle of its last wagon, which carries the drum with the new line, see AStratumLaidLine
REEL_Z, REEL_R, WOUND = 1140.0, 930.0, 660.0
LINE_SPAN, LINE_THICK = 6000.0, 55.0    # between two masts, and half as thick as a door is wide
STEP = 300.0                            # floors of the mountain
ALWAYS = 5000.0                          # `size` of parts that stay in every LOD


# --- The line ------------------------------------------------------------------------------------

def girder():
    s = Shape()
    n = 10
    for y in (-155, 155):
        s.box(PIECE / 2, y, -26, PIECE - 2, 34, 34, size=34).box(PIECE / 2, y, -232, PIECE - 2, 34, 36, size=36)
        s.box(PIECE / 2, y - math.copysign(1, y), -46, PIECE - 2, 58, 7, size=8).box(PIECE / 2, y - math.copysign(1, y), -212, PIECE - 2, 58, 7, size=8)
        for i in range(n + 1):
            x = min(max(PIECE * i / n, 13), PIECE - 13)
            s.box(x, y, -129, 22, 20, 172, size=22)
            if i < n:
                a, b = (x, PIECE * (i + 1) / n) if i % 2 else (PIECE * (i + 1) / n, x)
                long = math.hypot(b - a, 168)
                s.box((a + b) / 2, y, -129, long, 13, 13, pitch=math.degrees(math.atan2(168, b - a)), size=14)
            s.box(x, y, -45, 62, 40, 4, size=5)
    for i in range(n + 1):
        x = min(max(PIECE * i / n, 13), PIECE - 13)
        s.box(x, 0, -30, 16, 282, 24, size=24).box(x, 0, -236, 16, 282, 24, size=24)
    for y in (-62, 62):                 # what the wheels run on
        s.box(PIECE / 2, y, -254, PIECE - 2, 26, 12, size=14).box(PIECE / 2, y, -243, PIECE - 2, 8, 20, size=20)
    s.tube(PIECE / 2, 120, -196, 9, PIECE - 4, 8, pitch=90, size=18).tube(PIECE / 2, 98, -200, 6, PIECE - 4, 8, pitch=90, size=12)      # cables in pipes
    return s


def plate():
    """A piece of its walkway: a frame with bars, one can look through"""
    x, y = PLATE
    s = Shape()
    for side in (-1, 1):
        s.box(0, side * (y / 2 - 3), -5, x - 1.5, 6, 10, size=10)
        s.box(side * (x / 2 - 4), 0, -5, 6, y - 12, 9, size=10)
    for i in range(19):
        s.box(0, -y / 2 + 12 + (y - 24) * i / 18, -3, x - 12, 2.2, 5, size=5)
    for i in range(5):
        s.box(-x / 2 + x * (i + 1) / 6, 0, -6, 3, y - 12, 5, size=5)
    return s, Shape().box(0, 0, -5, x, y, 10)


def pylon():
    """Stands beside the line on +Y and holds the girder with an arm above the walkway. Origin on the line at the height of the docks."""
    s = Shape()
    y0, y1 = PYLON_Y
    my, wide = (y0 + y1) / 2, y1 - y0
    top = GIRDER + 560
    z, i = top, 0
    while z > -15500:                   # pieces, for the mist
        high = 1000 if i else 820
        s.box(0, my, z - high / 2, 420 - 22 * (i % 2), wide - 22 * (i % 2), high + 2, size=800, bevel=6 if z > -2000 else 0)
        if i % 3 == 1:
            s.box(0, my, z - high + 20, 520, wide + 100, 60, size=100)
        z -= high
        i += 1
    s.box(0, (y1 - 170) / 2, GIRDER + 380, 210, y1 + 170, 150, size=200, bevel=5).box(0, (y1 - 170) / 2, GIRDER + 462, 270, y1 + 230, 26, size=40, bevel=3)
    a, b = (y0 + 20, GIRDER - 60), (330, GIRDER + 320)                          # the brace below the arm
    long = math.dist(a, b)
    s.box(0, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 120, long, 90, roll=math.degrees(math.atan2(b[1] - a[1], a[0] - b[0])), size=120, bevel=4)
    for side in (-1, 1):
        s.box(side * 222, my, GIRDER + 60, 26, 150, 700, size=60, bevel=3)
    return s, Shape().box(0, my, -2000, 420, wide, 2 * (top + 2000)).box(0, (y1 - 170) / 2, GIRDER + 390, 270, y1 + 230, 170)


def pylon_metal():
    """What the arm holds the girder with, and ladders nobody uses"""
    s = Shape()
    for y in (-155, 155):
        s.box(0, y, GIRDER + 145, 26, 26, 340, size=26, bevel=1.5).box(0, y, GIRDER - 14, 90, 60, 14, size=16, bevel=1).box(0, y, GIRDER + 300, 76, 60, 18, size=18, bevel=1)
        for x in (-34, 34):
            s.tube(x, y, GIRDER + 146, 4, 330, 8, size=9)
    y0 = PYLON_Y[0]
    for x in (-24, 24):
        s.box(x + 90, y0 - 16, -300, 6, 5, 2400, size=7)
    for i in range(48):
        s.box(90, y0 - 16, -1480 + 50 * i, 44, 3, 3, size=3)
    for z in (-1400, -700, 0, 700):
        s.box(90, y0 - 8, z, 60, 18, 5, size=5)
    s.path([(-120, y0 - 14, GIRDER + 300), (-120, y0 - 14, -3000)], 9, 8, size=18).path([(-150, y0 - 10, GIRDER + 280), (-150, y0 - 10, -3400)], 6, 8, size=12)
    s.path([(-120, y0 - 14, GIRDER + 300), (-118, 500, GIRDER + 296), (-100, 175, GIRDER + 290)], 5, 6, size=10)
    return s


def platform():
    """The deck with its railings, two frames, eight wheels and what drives it."""
    lx, ly = DECK
    s, hull = Shape(), Shape()
    for i in range(6):                  # plates, some newer than others
        s.box(-lx / 2 + lx * (i + 0.5) / 6, 0, -4 - 0.6 * (i % 2), lx / 6 - 1.5, ly - 24, 8, size=300)
    for y in (-ly / 2 + 14, ly / 2 - 14):
        s.box(0, y, -36, lx, 28, 72, size=72, bevel=2)
    for x in (-lx / 2 + 14, lx / 2 - 14):
        s.box(x, 0, -36.5, 28, ly - 56, 70, size=72, bevel=2)
    for i in range(9):
        s.box(-lx / 2 + lx * (i + 1) / 10, 0, -44, 18, ly - 56, 66, size=66)
    for y in (-330, 0, 330):
        s.box(0, y, -48, lx - 56, 30, 74, size=74)
    hull.box(0, 0, -40, lx, ly, 80)

    def fence(x0, y0, x1, y1):
        long, along = max(abs(x1 - x0), abs(y1 - y0)), abs(x1 - x0) > abs(y1 - y0)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        for h, t in ((109, 6), (60, 4.5), (12, 5)):
            s.box(mx, my, h, long if along else t, t if along else long, t if h > 20 else 20, size=t + 2, bevel=1 if h > 100 else 0)
        n = max(1, round(long / 190))
        for i in range(n + 1):
            s.box(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, 55, 6, 6, 110, size=7)
        hull.box(mx, my, 56, long if along else 8, 8 if along else long, 112)

    ex, ey = lx / 2 - 12, ly / 2 - 12
    fence(-ex, -ey, ex, -ey)
    fence(-ex, ey, -DOOR, ey)
    fence(DOOR, ey, ex, ey)
    for x in (-ex, ex):
        fence(x, -ey, x, -DOOR)
        fence(x, DOOR, x, ey)
    for x in (-ex + 40, ex - 40):       # yellow would be too much here: worn bars show where one steps over
        for k in range(3):
            s.box(x - math.copysign(16 * k, x), 0, 0.6, 7, 2 * DOOR - 20, 1.4, size=3)
    up = GIRDER - 340.0                 # the frames
    for x in (-FRAME, FRAME):
        for y in (-560, 560):
            s.box(x, y, up / 2 - 40, 34, 34, up + 60, size=34, bevel=2).box(x, y, 16, 80, 80, 32, size=34, bevel=2)
            s.box(x, y * 0.80, up - 96, 22, 30, 300, roll=-math.copysign(45, y), size=30)
            hull.box(x, y, up / 2, 40, 40, up)
        s.box(x, 0, up - 22, 60, 1180, 58, size=58, bevel=2).box(x, 0, up + 9, 100, 300, 12, size=14)
        for y in (-62, 62):             # wheels on the two rails, held from the side
            for dx in (-70, 70):
                s.tube(x + dx, y, GIRDER - 283, 23, 16, 20, roll=90, size=40).tube(x + dx, y, GIRDER - 283, 7, 40, 10, roll=90, size=12)
            s.box(x, y - math.copysign(20, y), GIRDER - 300, 230, 10, 52, size=50, bevel=1).box(x, y - math.copysign(20, y), GIRDER - 325, 90, 36, 26, size=30)
    s.box(0, -150, up - 26, 2 * FRAME, 24, 30, size=30).box(0, 150, up - 26, 2 * FRAME, 24, 30, size=30)
    s.box(-FRAME + 180, 0, up + 26, 170, 150, 74, size=80, bevel=3).tube(-FRAME + 300, 0, up + 30, 30, 80, 16, pitch=90, size=60)          # the motor
    s.path([(-FRAME + 120, 60, up + 10), (-FRAME + 30, 300, up - 60), (-FRAME + 24, 540, up - 40), (-FRAME + 24, 545, 150), (-FRAME + 24, 545, 40)], 3, 6)
    s.box(-FRAME + 30, 548, 150, 24, 44, 60, bevel=2)
    for x, high in LOADS:               # feet below the load, straps over it
        for k in (-1, 1):
            s.box(x + 130 * k, LOAD_Y, 8, 18, 330, 16, size=18).box(x + 112 * k, LOAD_Y, 14 + 39 * high + 0.6, 8, 342, 1.2, size=8).box(x + 112 * k, LOAD_Y, 16.2, 8, 342, 1.2, size=8)
            for side in (-1, 1):            # the strap goes down at both sides, and a loop to lift the upper plate at
                s.box(x + 112 * k, LOAD_Y + side * 170.6, 15.2 + 19.5 * high, 8, 1.2, 39 * high - 0.4, size=8)
                u, v, top = x + 158 * k, LOAD_Y + side * 104, 14 + 39 * high
                s.path(smooth_path([(u - 9, v, top - 1), (u - 8, v + 1, top + 6), (u, v + 2.5, top + 10.5), (u + 8, v + 1, top + 6), (u + 9, v, top - 1)], 3), 0.9, 7, size=5)
    for i in range(10):                     # rings in the deck, a load can be tied to them
        for y in (-218, 232):
            x = -1080 + 240 * i
            if y < 0 and any(abs(x - u) < 250 for u, _ in LOADS):
                continue
            s.box(x, y, 0.3, 15, 15, 1.4, size=8, bevel=0.3).path([(x + 5.4 * math.cos(math.tau * k / 12), y + 5.4 * math.sin(math.tau * k / 12), 1.9) for k in range(13)], 0.8, 6, size=5)
    return s, hull


def load():
    """What it carries: plates and boxes of concrete on three spots, and a windbreak somebody put up. For M_Concrete"""
    r = random.Random(3)
    s, hull = Shape(), Shape()
    y, w, d = LOAD_Y, 416, 330
    for x, n in LOADS:
        for i in range(n):
            hollow(s, x + r.uniform(-5, 5), y + r.uniform(-4, 4), 17 + 39 * i, w, d, 36, r.uniform(-1.2, 1.2))
        hull.box(x, y, 16 + 39 * n / 2, w + 8, d + 6, 39 * n)
    return s, hull


def hollow(s, x, y, z, w, d, h, yaw, holes=6, radius=11.5, cut=1.6):
    """A plate for floors with round channels along X, one can look through them. (x, y, z): the middle of its lower side"""
    c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    wide = d / holes

    def at(u, v, q):
        return x + u * c - v * sn, y + u * sn + v * c, z + q

    def turned(u, v, q):
        return u * c - v * sn, u * sn + v * c, q

    def build(m, error):
        vertices, normals, triangles = [], [], []

        def strip(points, normal_of):
            """A row of quads between pairs of points"""
            for (a, b), (e, f) in zip(points, points[1:]):
                k = len(vertices)
                vertices.extend(at(*q) for q in (a, b, e, f))
                normals.extend(turned(*normal_of(q)) for q in (a, b, e, f))
                triangles.extend(((k, k + 1, k + 3), (k, k + 3, k + 2)))

        rim = [(-d / 2, cut), (-d / 2, h - cut), (-d / 2 + cut, h), (d / 2 - cut, h), (d / 2, h - cut), (d / 2, cut), (d / 2 - cut, 0), (-d / 2 + cut, 0)]
        for (v0, q0), (v1, q1) in zip(rim, rim[1:] + rim[:1]):
            long = math.hypot(v1 - v0, q1 - q0)
            strip([((-w / 2, v0, q0), (-w / 2, v1, q1)), ((w / 2, v0, q0), (w / 2, v1, q1))], lambda p, n=(0, -(q1 - q0) / long, (v1 - v0) / long): n)
        n = 16 if error < 0.8 else 8 if error < 3 else 0
        for k in range(holes):
            middle = -d / 2 + wide * (k + 0.5)
            lo, hi = -wide / 2, wide / 2
            first, last = cut if k == 0 else 0, cut if k == holes - 1 else 0
            corners = [(hi, h / 2 - last), (hi - last, h / 2), (lo + first, h / 2), (lo, h / 2 - first), (lo, -h / 2 + first), (lo + first, -h / 2), (hi - last, -h / 2), (hi, -h / 2 + last)]
            if not n:
                for side in (-1, 1):
                    strip([((side * w / 2, middle + lo, 0), (side * w / 2, middle + lo, h)), ((side * w / 2, middle + hi, 0), (side * w / 2, middle + hi, h))], lambda p, side=side: (side, 0, 0))
                continue
            angles = sorted({round(math.atan2(q, v) % math.tau, 5) for v, q in corners} | {round(math.tau * i / n, 5) for i in range(n)})
            ring = []
            for a in angles + angles[:1]:
                dv, dq = math.cos(a), math.sin(a)
                reach = min(t for t in (_hit(p, q, dv, dq) for p, q in zip(corners, corners[1:] + corners[:1])) if t)
                ring.append(((middle + reach * dv, h / 2 + reach * dq), (middle + radius * dv, h / 2 + radius * dq)))
            for side in (-1, 1):
                strip([((side * w / 2, *outer), (side * w / 2, *inner)) for outer, inner in ring], lambda p, side=side: (side, 0, 0))
            strip([((-w / 2, *inner), (w / 2, *inner)) for _, inner in ring], lambda p, middle=middle: (0, (middle - p[1]) / radius, (h / 2 - p[2]) / radius))
        kit_lib.append_buffers(m, vertices, normals, triangles)

    s.parts.append((60, build))
    return s


def _hit(p, q, dv, dq):
    """How far it is from the origin along (dv, dq) to the line from p to q, None if it misses"""
    ev, eq = q[0] - p[0], q[1] - p[1]
    under = dv * eq - dq * ev
    if abs(under) < 1e-9:
        return None
    t, along = (p[0] * eq - p[1] * ev) / under, (p[0] * dq - p[1] * dv) / under
    return t if t > 0 and -1e-4 <= along <= 1 + 1e-4 else None


# The rest of the load: what the long row of lamps on the outpost is mended with. Two layers of crates on a pallet, the open one is full of insulators in wooden combs
CARGO = (760.0, 330.0)
CRATES = ((0.0, -50.0, 12.5, 240.0, True), (0.0, 50.0, 12.5, 240.0, False), (48.0, 50.0, 77.0, 140.0, False))           # middle, floor, how long, open


def cargo():
    """The crates, and wood between the plates. For M_Wood. Same origin as platform()"""
    r = random.Random(23)
    s, hull = Shape(), Shape()
    cx, cy = CARGO
    for y in (-88, 0, 88):
        s.box(cx, cy + y, 4.6, 250, 11, 9, size=11)
    for i in range(10):
        s.box(cx - 112 + 24.9 * i, cy + r.uniform(-1, 1), 10.7, 20, 200, 2.8, yaw=r.uniform(-0.6, 0.6), size=18)
    wide, high = 92, 60
    for x, y, z, long, is_open in CRATES:
        x, y = cx + x, cy + y
        for side in (-1, 1):
            for k in range(3):                      # boards, and what holds them together
                s.box(x + r.uniform(-0.8, 0.8), y + side * (wide / 2 - 3.6), z + 11 + 19.2 * k, long, 2.4, 17.6, roll=r.uniform(-0.5, 0.5), size=17)
                s.box(x + side * (long / 2 - 3.6), y + r.uniform(-0.4, 0.4), z + 11 + 19.2 * k, 2.4, wide - 10, 17.6, size=17)
            for u in (-long / 2 + 8, 0, long / 2 - 8) if long > 200 else (-long / 2 + 8, long / 2 - 8):
                s.box(x + u, y + side * (wide / 2 - 1.2), z + high / 2, 9, 2.4, high, size=9)
        s.box(x, y, z + 2, long - 6, wide - 6, 3, size=30)
        if is_open:
            for row in (-19, 19):                   # combs
                s.box(x, y + row, z + 24, long - 14, 30, 2.2, size=24)
        else:
            for k in range(5):
                s.box(x + r.uniform(-1, 1), y - wide / 2 + 9.6 + 18.2 * k, z + high + 1.3, long + 1, 17, 2.4, size=17)
            for u in (-long / 2 + 16, long / 2 - 16):
                s.box(x + u, y, z + high + 3.6, 10, wide - 2, 2.2, size=10)
        hull.box(x, y, z + high / 2 - 3, long, wide, high + 12)
    # Its lid leans on it, on the side one walks past
    lean = math.tan(math.radians(17.6))
    for k in range(5):
        z = 9.2 + 16.8 * k
        s.box(cx - 30 + r.uniform(-1, 1), cy - 99.2 - lean * (72.5 - z), z, 238, 2.4, 16.6, roll=17.6, size=17)
    for u in (-100, 100):
        s.box(cx - 30 + u, cy - 101.8 - lean * (72.5 - 42.8), 42.8, 10, 2.2, 86, roll=17.6, size=10)
    hull.box(cx - 30, cy - 107, 42, 238, 22, 84)
    for x, n in LOADS:                              # between the plates
        for i in range(n - 1):
            for k in (-1, 1):
                s.box(x + 132 * k + r.uniform(-6, 6), LOAD_Y + r.uniform(-3, 3), 54.5 + 39 * i, 9, 334, 3, size=9)
    return s, hull


def cargo_clay():
    """Two rows of insulators, one place is empty: it lies on the crate beside it"""
    s = Shape()
    cx, cy = CARGO
    x0, y0, z0, long, _ = CRATES[0]
    rings = [(5.2, 0), (5.2, 4)]
    for i in range(6):
        z = 8 + 7.6 * i
        rings += [(4.6, z), (10.4 - 0.5 * i, z + 1.0), (10.6 - 0.5 * i, z + 2.4), (5.0, z + 5.4)]
    rings += [(4.4, 55), (4.2, 57), (0.1, 57.4)]
    for row in (-19, 19):
        for i in range(8):
            if (row, i) != (19, 5):
                s.lathe(cx + x0 - 98 + 28 * i, cy + y0 + row, z0 + 5, rings, 14, smooth=True, size=14)
    return s


def deck_marks():
    """Two lines that keep the way over the deck free, worn by whoever walked over them. Same origin as platform()"""
    lx = DECK[0]
    s = Shape()

    def noise(x, seed):
        def one(k):
            return math.sin(k * 127.1 + seed * 311.7) * 43758.5453 % 1
        k = math.floor(x)
        t = x - k
        return one(k) + (one(k + 1) - one(k)) * t * t * (3 - 2 * t)

    for side in (-1, 1):
        def build(m, error, side=side):
            vertices, triangles = [], []
            step = 4.0 if error < 0.8 else 12.0
            before = None
            for i in range(int((lx - 150) / step) + 1):
                x = -lx / 2 + 75 + step * i
                plate = min(5, int((x + lx / 2) / (lx / 6)))
                worn = 0.62 * noise(x / 90, 3 + side) + 0.26 * noise(x / 17, 9 + side) + 0.12 * noise(x / 5, 5)
                keep = min(1.0, max(0.0, 3.4 * (0.80 - worn)))
                joint = abs((x + lx / 2 + lx / 12) % (lx / 6) - lx / 12)
                if keep * 11 < 0.6 or joint < 2:
                    before = None
                    continue
                y = side * (DOOR + 6)
                a, b = y - 7 * keep * (0.75 + 0.25 * noise(x / 7, 21)), y + 7 * keep * (0.75 + 0.25 * noise(x / 6, 33))
                k = len(vertices)
                z = 0.35 - 0.6 * (plate % 2)
                vertices += [(x, a, z), (x, b, z)]
                if before == plate:
                    triangles += [(k - 2, k - 1, k + 1), (k - 2, k + 1, k)]
                before = plate
            kit_lib.append_buffers(m, vertices, [(0.0, 0.0, 1.0)] * len(vertices), triangles)
        s.parts.append((60, build))
    return s


def gangway():
    """Slides out of the third dock to the platform. Along -Y, 3 m wide, lies on the dock with its far end at y = 0"""
    s = Shape()
    for x in (-146, 146):
        s.box(x, 165, 4, 8, 330, 12, size=12, bevel=1)
    for i in range(12):
        s.box(-138 + 25.1 * i, 165, 5, 23, 326, 4, size=24)
    for i in range(4):
        s.box(0, 40 + 84 * i, 1.6, 284, 8, 3, size=8)
    s.box(0, 6, 8.2, 280, 5, 2, size=5)
    return s, Shape().box(0, 165, 3.5, 300, 330, 8)


def beacon():
    """A cage on a post, for a lamp of 40 cm in the middle at z = 262"""
    s = Shape().box(0, 0, 5, 30, 30, 10, size=30, bevel=1).tube(0, 0, 118, 4.5, 232, 10, size=12).box(0, 0, 236, 22, 60, 5, size=22, bevel=1).box(0, 0, 288, 24, 62, 5, size=22, bevel=1)
    for y in (-27, 0, 27):
        for x in (-9, 9):
            s.box(x, y, 262, 2, 2, 50, size=3)
    return s.path([(0, 5, 20), (0, 7, 120), (0, 9, 232)], 1.2, 5)


# --- The train and its line ------------------------------------------------------------------------------

def viaduct():
    """120 m of it along +X, its rail is z = 0. Two pillars that go down into the mist."""
    s, r = Far(), random.Random(11)
    for i in range(6):
        x = SPAN * (i + 0.5) / 6
        s.box(x, 0, -190, SPAN / 6 - 30, 560, 260, size=600).box(x, 0, -40, SPAN / 6 - 4, 700, 60, size=600)
        s.box(x - SPAN / 12, 0, -200, 90, 660, 330, size=330)
    for y in (-330, 330):
        s.box(SPAN / 2, y, 34, SPAN, 26, 90, size=110)
        for i in range(24):
            s.box(SPAN * (i + 0.5) / 24, y, 110, 14, 14, 70, size=40)
        s.box(SPAN / 2, y, 146, SPAN, 12, 12, size=30)
    for y in (-140, 140):
        s.box(SPAN / 2, y, 0, SPAN, 22, 22, size=60)
    for x in (SPAN * 0.25, SPAN * 0.75):
        z = -330.0
        for i in range(11):
            s.box(x, 0, z - 500, 420 + 14 * i, 520 + 22 * i, 1010, size=1000)
            z -= 1000
        s.box(x, 0, -420, 720, 900, 220, size=700).box(x, 0, -3400, 560, 1500, 260, size=700).box(x + 300, r.choice((-1, 1)) * 200, -2600, 180, 180, 4400, size=180)
    return s


def train():
    """Seven cars of 40 m. Dark, with lit windows, a bright front and two lamps at its end: the last thing one sees of it"""
    s, r = Far(), random.Random(19)
    for c in range(CARS):
        x = -CAR * (c + 0.5) - 120
        long = CAR - 170
        s.box(x, 0, 330, long, 520, 460, size=900).box(x, 0, 590, long - 120, 440, 90, size=700).box(x, 0, 652, long - 420, 300, 50, size=600)
        s.box(x, 0, 80, long - 300, 420, 90, size=500)
        for k in (-1, 1):
            s.box(x + k * (long / 2 - 620), 0, 40, 900, 460, 100, size=460).box(x + k * long * 0.27, 0, 700, 700, 260, 60, size=260)
        s.box(x - CAR / 2, 0, 330, 180, 380, 420, size=400)
        for side in (-1, 1):
            s.box(x, side * 264, 250, long - 60, 12, 26, size=60).box(x, side * 264, 520, long - 60, 12, 22, size=60)
            for door in (-0.31, 0.31):
                s.box(x + door * long, side * 266, 330, 250, 14, 380, size=250)
            dark = {r.randrange(14) for _ in range(3)}
            for i in range(14):
                u = -0.45 + 0.9 * i / 13
                if abs(abs(u) - 0.31) < 0.045 or i in dark:
                    continue
                s.lamp(x + u * long, side * 263, 392, 150, 10, 92, r.choice((0.05, 0.07, 0.09)))
    s.box(-60, 0, 300, 240, 480, 400, size=460).box(40, 0, 220, 160, 420, 230, size=400)
    s.lamp(62, 0, 420, 14, 260, 60, 0.9).lamp(124, -150, 190, 12, 70, 40, 1.0).lamp(124, 150, 190, 12, 70, 40, 1.0)
    end = -CAR * CARS - 120
    s.box(end + 40, 0, 340, 100, 470, 430, size=460)
    # The last wagon: a flat bed, and on both sides two legs that hold the axle of the drum
    s.box(REEL, 0, 105, 3900, 560, 110, size=700).box(end - 60, 0, 90, 260, 180, 60, size=180)
    for k in (-1, 1):
        s.box(REEL + k * 1350, 0, 40, 900, 460, 100, size=460)
        for side in (-1, 1):
            foot, top = k * 1150, k * 60
            long, lean = math.hypot(foot - top, REEL_Z - 150), math.degrees(math.atan2(REEL_Z - 150, top - foot))
            s.box(REEL + (foot + top) / 2, side * 318, (150 + REEL_Z) / 2, long, 44, 130, pitch=lean, size=500)
    for side in (-1, 1):
        s.box(REEL, side * 318, REEL_Z, 330, 70, 300, size=330).box(REEL, side * 318, 190, 2500, 50, 60, size=300)
    s.box(REEL - 1750, 0, 330, 260, 420, 340, size=420).box(REEL - 1750, 0, 560, 200, 300, 130, size=300)              # the brake cabin at its end
    for y in (-170, 170):
        s.lamp(REEL - 1886, y, 400, 12, 90, 70, 1.0)
    s.lamp(REEL - 1620, -212, 420, 130, 8, 80, 0.09)
    return s


def reel():
    """The drum on the last wagon, as high as a house. Origin in its middle, its axis is Y."""
    s = Far()
    n = 48                                                          # one sees it large and against pale mist

    def rim(m, error, y0, y1, r0, r1):
        vertices, normals, triangles = [], [], []
        for r, y, r_, y_, out, side in ((r1, y0, r1, y1, 1, 0), (r0, y1, r0, y0, -1, 0), (r0, y0, r1, y0, 0, -1), (r1, y1, r0, y1, 0, 1)):
            first = len(vertices)
            for i in range(n):
                c, q = math.cos(math.tau * i / n), math.sin(math.tau * i / n)
                vertices += [(r * c, y, r * q), (r_ * c, y_, r_ * q)]
                normals += [(out * c, side, out * q)] * 2
                a, b = first + 2 * i, first + 2 * ((i + 1) % n)
                triangles += [(a, a + 1, b + 1), (a, b + 1, b)]
        kit_lib.append_buffers(m, vertices, normals, triangles)
    for side in (-1, 1):
        s.parts.append((300, lambda m, error, side=side: rim(m, error, side * 245 - 20, side * 245 + 20, REEL_R - 110, REEL_R)))
        for i in range(8):
            a = 45 * i + 12
            c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
            s.box(REEL_R * 0.5 * c, side * 245, REEL_R * 0.5 * q, REEL_R - 90, 30, 84, pitch=a, size=300)
        s.tube(0, side * 262, 0, 210, 60, 20, roll=90, size=300)
    s.tube(0, 0, 0, WOUND - 34, 450, 40, roll=90, size=900)
    for i in range(4):                                              # what is left of the line on it
        s.tube(0, -168 + 112 * i, 0, WOUND, 98, 40, roll=90, size=900)
    return s


def line_span():
    """From mast to mast along +X, origin where it hangs at the first one."""
    deep = 260.0
    return Far().path([(LINE_SPAN * t / 14, 0, -4 * deep * (t / 14) * (1 - t / 14)) for t in range(15)], LINE_THICK, 8, size=900)


def line_mast():
    """Beside the rails and on to the planet. The line hangs 1400 above the height of the rails."""
    s = Far().box(0, -110, 700, 70, 70, 1820, size=600).box(0, -30, 1590, 60, 260, 46, size=260).box(0, -55, 1500, 26, 150, 26, size=150)
    s.box(0, 0, 1545, 60, 60, 60, size=60).box(0, -60, -60, 160, 260, 80, size=200)
    for z in (300, 760, 1180):
        s.box(0, -110, z, 110, 110, 26, size=110)
    # It goes down into the mist on a leg of its own: the line also runs where there are no rails
    s.box(0, -110, -2600, 170, 170, 5000, size=900).box(0, -110, -7600, 250, 250, 5200, size=900).box(0, -110, -190, 260, 260, 60, size=260)
    # From `stacks` and from the ropeway one looks down on it: it has to go on until nothing can be seen any more, and every piece of it stands on a wider one
    for low, wide in ((-16800, 340), (-23600, 440), (-30600, 560)):
        s.box(0, -110, low + 3450, wide, wide, 7000, size=900)
    for z, wide in ((-5100, 330), (-10200, 430), (-13400, 400), (-16800, 540), (-23600, 680)):
        s.box(0, -110, z, wide, wide, 90, size=400)
    return s


def line_lamp():
    """In the insulator over the line. Larger than it would be: one sees it over a kilometer."""
    return Shape().box(0, 0, 80, 120, 120, 170, size=900, bevel=0).box(0, 0, 180, 70, 70, 36, size=900, bevel=0)


def mountain():
    """`stacks` from outside, for as long as the real one isn't loaded: the same outline, a little smaller, so that both can be seen for a moment.
    Along +X from the entrance of `stacks`, like its own coordinates. The door and everything close to it is left out."""
    r, s = random.Random(41), Far()

    def height(i, j):                   # as in place_stacks.py, in floors
        if i < 35:
            h = min(13 + 1.5 * i, 33) - 0.62 * max(0, abs(j + 3) - 5)
            return min(h, 33 - 2.1 * (i - 23)) if i > 23 else h
        if j <= -16:
            return min(13.5 + 0.34 * (i - 35) + 1.7 * (-16 - j), 30 - 0.25 * max(0, -24 - j)) - 1.4 * max(0, i - 71)
        return 6 - 0.12 * (i - 35) - 0.5 * (j - 16) if j >= 16 else min(18, 15 - 0.8 * (j + 2)) if i >= 60 else None

    columns, i = [], 6
    while i < 73:
        wide, j = r.randint(4, 6), -27
        while j < 27:
            deep = r.randint(5, 8)
            h = height(i + wide // 2, j + deep // 2)
            if h is not None and not (i < 35 and j < 0 and j + deep > -6):
                top, low = (h - 2 + r.choice((-2, -1, 0, 1))) * STEP, -52 * STEP         # deep enough for whoever stands on the roofs of `dawn` and looks down
                columns.append((i, i + wide, j, j + deep, top))
                n, shade = max(1, round((top - low) / 1800)), r.uniform(0.25, 0.75)     # in pieces, because the mist is worked out per vertex
                for k in range(n):
                    s.lamps[len(s.parts)] = (0.0, shade, 0.0, 1.0)
                    s.box((i + wide / 2) * STEP, (j + deep / 2) * STEP, low + (top - low) * (k + 0.5) / n, wide * STEP - 30, deep * STEP - 30, (top - low) / n, size=1500)
            j += deep
        i += wide

    # Its cells: dark openings wherever no other column stands in front of them. One in ten is closed
    r, vertices, normals, triangles = random.Random(42), [], [], []
    for i0, i1, j0, j1, top in columns:
        for side, (count, at) in enumerate(((j1 - j0, lambda q: (i1, j0 + q)), (i1 - i0, lambda q: (i0 + q, j1)), (j1 - j0, lambda q: (i0, j0 + q)), (i1 - i0, lambda q: (i0 + q, j0)))):
            nx, ny = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
            for q in range(count):
                x, y = at(q + 0.5)
                next_to = max((t for a, b, c, d, t in columns if a < x + 0.5 * nx < b and c < y + 0.5 * ny < d), default=-1e9)
                for k in range(-40, round(top / STEP)):
                    z = k * STEP
                    if z < next_to - 60 or r.random() < 0.1:
                        continue
                    px, py, first = x * STEP - 3 * nx, y * STEP - 3 * ny, len(vertices)
                    vertices += [(px - u * ny, py + u * nx, z + h) for u, h in ((-108, 34), (108, 34), (108, 252), (-108, 252))]
                    normals += [(nx, ny, 0)] * 4
                    triangles += [(first, first + 2, first + 1), (first, first + 3, first + 2)]
    s.surface(vertices, normals, triangles, [0.0] * len(vertices))
    s.smooth[len(s.parts) - 1] = [unreal.LinearColor(1.0, 0.0, 0.0, 1.0)] * len(vertices)
    print(f'far mountain: {len(columns)} columns, {len(vertices) // 4} openings')
    return s


# --- Somebody waited here ---------------------------------------------------------------------------------

def suitcase():
    """Stands on its long side, 62 x 19 x 44, its handle up. For M_Leather"""
    s = Shape().box(0, 0, 23, 62, 18, 42, size=60, bevel=3.0).box(0, 0, 23, 63.4, 1.0, 43.4, size=8)
    for x in (-20, 20):
        s.box(x, 0, 23, 4.2, 19.6, 43.8, size=6, bevel=0.6).box(x, -10.4, 32, 6, 1.2, 5, bevel=0.4)
    for x in (-30, 30):
        for z in (4, 42):
            s.box(x, 0, z, 4.5, 19.2, 5.5, size=6, bevel=1.2)
    s.path([(-8, 0, 44), (-7, 0, 49), (0, 0, 50.4), (7, 0, 49), (8, 0, 44)], 1.3, 8)
    for x in (-9, 9):
        s.box(x, 0, 44.8, 4, 5, 2, bevel=0.5)
    s.box(-13, -9.8, 20, 13, 1, 8, yaw=0, size=6)                              # a label, nobody can read it any more
    return s, Shape().box(0, 0, 23, 63, 20, 46)


def umbrella():
    """Closed, leans against the suitcase. For M_Cloth"""
    s = Shape()
    a, b = (0, 0, 0.5), (11, 0, 84)
    at = lambda t, off=0.0: (a[0] + (b[0] - a[0]) * t + off * 0.99, 0, a[2] + (b[2] - a[2]) * t - off * 0.13)
    s.path([at(0.0), at(0.08), at(1.0)], 0.6, 6)
    for k in range(6):
        t = math.radians(60 * k)
        s.path([at(0.10), (at(0.35)[0] + 2.0 * math.cos(t), 2.0 * math.sin(t), at(0.35)[2]), (at(0.7)[0] + 2.7 * math.cos(t), 2.7 * math.sin(t), at(0.7)[2]), at(0.80)], 1.35, 6)
    s.path([at(1.0), (12.0, 0, 91), (9.6, 0, 95), (6.4, 0, 94), (5.6, 0, 90.5)], 1.0, 8)
    return s


# --- Somebody lives and works here -------------------------------------------------------------------------
# What lies on the docks and roofs. A family lived up here: one who looked after the lamps, one who built, one child. All of them left with the train.

LINE = 760.0                            # length of the washing line
GAUGE = 60.0                            # of the narrow rails from dock to dock
HOIST = 220.0                           # side of the platform of the builders' hoist
GANTRY = (284.0, 262.0)                 # the machine that lays plates: half of its span across (its rails), and the underside of its beam
SLAB = (232.0, 152.0, 12.0)             # the plate it carries
LIFTS = 74.0                            # and how high
SHADE = 226.0                           # how low the lamp on a cable hangs
ARM = (96.0, 462.0)                     # where one hangs from its post on the third roof


def drape(s, columns, rows, point, size=60.0):
    """Cloth that hangs, with two faces. `point(u, v)`: u across, v down."""
    def build(m, error):
        nu, nv = (columns, rows) if error < 0.8 else (max(columns // 2, 2), max(rows // 2, 2)) if error < 3 else (max(columns // 4, 1), max(rows // 4, 1))
        grid = [[point(i / nu, j / nv) for j in range(nv + 1)] for i in range(nu + 1)]
        for face in (1, -1):
            vertices, normals, triangles = [], [], []
            for i in range(nu + 1):
                for j in range(nv + 1):
                    n = kit_lib.unit(kit_lib.cross(kit_lib.sub(grid[min(i + 1, nu)][j], grid[max(i - 1, 0)][j]), kit_lib.sub(grid[i][min(j + 1, nv)], grid[i][max(j - 1, 0)])))
                    vertices.append(grid[i][j])
                    normals.append(tuple(face * v for v in n))
                    if i and j:
                        d = i * (nv + 1) + j
                        a, b, c = d - nv - 2, d - nv - 1, d - 1
                        triangles += [(a, b, d), (a, d, c)] if face > 0 else [(a, d, b), (a, c, d)]
            kit_lib.append_buffers(m, vertices, normals, triangles)

    s.parts.append((size, build))
    return s


def track():
    """5 m of rails for a hand cart along +X, 2 cm high: one walks over them"""
    s = Shape()
    for y in (-GAUGE / 2, GAUGE / 2):
        s.box(250, y, 1.1, 498, 4.5, 2.2, size=6)
        s.box(250, y + math.copysign(5, y), 0.35, 498, 5, 0.7, size=4)
    for i in range(5):
        s.box(50 + 100 * i, 0, 0.6, 12, GAUGE + 26, 1.2, size=8)
        for y in (-GAUGE / 2 - 8, GAUGE / 2 + 8):
            s.tube(50 + 100 * i, y, 1.4, 1.6, 1.4, 6, size=2)
    return s


def track_shine():
    """What wheels wore smooth on the rails of track(). It mirrors the pale air, so one sees far away where they lead"""
    s = Shape()
    for y in (-GAUGE / 2, GAUGE / 2):
        s.box(250, y, 2.22, 498, 2.6, 0.12, size=20)
    return s


def turntable():
    """Where the rails go around a corner: a round plate"""
    s = Shape().tube(0, 0, 0.7, 78, 1.4, 28, size=100).lathe(0, 0, 0, [(84, 0.4), (84, 1.8), (80, 1.8), (80, 0.4)], 28, size=8)
    for a in (0, 90):
        for side in (-1, 1):
            c, t = math.cos(math.radians(a)), math.sin(math.radians(a))
            s.box(-side * GAUGE / 2 * t, side * GAUGE / 2 * c, 1.6 + 0.05 * (a > 0), 136, 4.5, 1.6 + 0.1 * (a > 0), yaw=a, size=6)
    return s.tube(0, 0, 1.8, 7, 1.6, 10, size=12)


def wagon():
    """A low cart on four wheels, one pushes it by hand. Its deck is 34 high"""
    s = Shape()
    for y in (-38, 38):
        s.box(0, y, 25, 168, 7, 9, size=10, bevel=0.6)
    for x in (-80, 0, 80):
        s.box(x, 0, 24.5, 7, 70, 8, size=9)
    for x in (-52, 52):
        s.tube(x, 0, 14, 2.2, 74, 8, roll=90, size=5)
        for y in (-GAUGE / 2, GAUGE / 2):
            s.tube(x, y, 13.3, 11, 5, 16, roll=90, size=20).tube(x, y - math.copysign(3.4, y), 13.3, 13, 1.8, 16, roll=90, size=16)
    s.box(0, 0, 32, 176, 92, 4, size=60, bevel=0.6)
    for y in (-36, 36):
        s.path([(-86, y, 28), (-100, y, 34), (-112, y, 92)], 1.8, 8)
    s.path([(-112, -36, 92), (-113, -30, 97), (-113, 30, 97), (-112, 36, 92)], 1.8, 8)
    return s, Shape().box(0, 0, 20, 178, 94, 36)


def drum():
    """What a cable comes on. Lies on its rim, axis along Y. For M_Wood"""
    s, boards = Round(grain=True), 7

    def layer(y, thick, reach, standing=False):
        """Boards side by side, sawn round. `standing`: they run up instead of along X"""
        with s.at(0, 0, 58, pitch=90 if standing else 0):
            for i in range(boards):
                low, high = -reach + 2 * reach * i / boards + 0.25, -reach + 2 * reach * (i + 1) / boards - 0.25
                near = 0.0 if low < 0 < high else min(abs(low), abs(high))
                half = math.sqrt(reach * reach - (near + 0.7) ** 2)             # nearly to a point, so the rim is one round line over all of them
                ways = [half * math.sin(math.pi * (k / 12 - 0.5)) for k in range(13)]          # closer together where the circle is steep

                def section(t, low=low, high=high, ways=ways):
                    a = math.sqrt(reach * reach - ways[round(12 * t)] ** 2)
                    return rect(-thick / 2, thick / 2, max(low, -a), min(high, a))
                s.loft(lambda error, ways=ways: [Station((w, y, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)) for w in ways], section, bevel=0.15, size=100)

    for side in (-1, 1):
        layer(side * 35.6, 2.4, 57.4, True)                 # two layers crosswise, or it would fall apart
        layer(side * 38.6, 2.6, 58.0)
        s.box(0, side * 40.6, 58, 20, 1.6, 20, bevel=0.4, size=12)
    return s.tube(0, 0, 58, 22, 70, 24, roll=90, size=40), Shape().tube(0, 0, 58, 58, 84, 12, roll=90)


def drum_cable():
    """The cable on it turn beside turn: the lower layer comes out of the board at +Y, the upper one lies on it up to the middle, and its end on the floor. Also the bolts of the boards."""
    thick = 2.6

    def layer(reach, y0, y1, steps=24):         # ends in front at the height of the axis, on its way down
        n = round((y1 - y0) / (2 * thick) * steps)
        return [(reach * math.cos(math.tau * (n - i) / steps), y0 + (y1 - y0) * i / n, 58 + reach * math.sin(math.tau * (n - i) / steps)) for i in range(n + 1)]

    def turned(reach, y, angle):
        return reach * math.cos(math.radians(angle)), y, 58 + reach * math.sin(math.radians(angle))

    lower = layer(36.4, 5.0, 31.2)
    lower += [turned(36.4 - 0.4 * k, 31.2 + 5.4 * (k / 6) ** 2, -9 * k) for k in range(1, 7)]           # and into the board
    # It leaves the drum the way it lay on it, and is too stiff for a corner
    knots = [(41.4, 12, 58), (42.0, 12.6, 40), (46.5, 14, 23), (57, 16.5, 9.5), (75, 20, 3.4), (104, 20, 2.6), (142, 4, 2.6), (178, -10, 2.6), (205, -4, 2.6), (216, 16, 2.6), (206, 35, 2.6)]
    loose = []
    for a, b, c, d in zip([knots[0]] + knots, knots, knots[1:], knots[2:] + [knots[-1]]):
        for t in (0.0, 0.17, 0.33, 0.5, 0.67, 0.83):
            loose.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t ** 2 + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in range(3)))
    upper = layer(41.4, -31.4, 12)
    upper = [turned(41.4 - 5.4 * (k / 7) ** 1.5, -31.4 + 4.0 * k / 7, math.degrees(math.atan2(upper[0][2] - 58, upper[0][0])) + 11 * k) for k in range(7, 0, -1)] + upper       # it climbs up from the lower one
    bolts = []
    for side in (-1, 1):
        for i in range(-2, 3):
            for x in (-1, 1):
                at = x * (45 - 7.5 * abs(i) ** 1.6), 58 + 16.57 * i
                bolts.append(tube_lib.laid([(at[0], side * 39.6, at[1]), (at[0], side * 40.9, at[1])], 1.7))
    return tube_lib.Tubes([tube_lib.laid(lower, thick), tube_lib.laid(upper[:-1] + loose + [knots[-1]], thick), *bolts], 10)


def tarp(seed=5):
    """A stack of goods under a tarp, 250 x 170 x 120. Nobody came back for it"""
    r = random.Random(seed)
    tops = (-125, -20, 118 + r.uniform(-4, 4)), (-20, 60, 96 + r.uniform(-4, 4)), (60, 125, 58)

    def high(x, y):
        return next((h for a, b, h in tops if a <= x <= b), 0) if abs(y) < 70 else 0

    def soft(x, y):                     # cloth can't follow an edge
        return sum(high(x + dx, y + dy) for dx in (-16, 0, 16) for dy in (-10, 0, 10)) / 9

    def point(u, v):
        x, y = -152 + 304 * u, -98 + 196 * v
        z = soft(max(-124, min(124, x)), max(-69, min(69, y)))
        side = max(0, (abs(x) - 118) / 34, (abs(y) - 62) / 36)
        fold = 2.2 * math.sin(x * 0.11 + 2 * math.sin(y * 0.05)) + 1.8 * math.sin(y * 0.16 + x * 0.03)
        return (x * (1 - 0.10 * side) + fold * side * 1.6, y * (1 - 0.14 * side) + fold * side * 1.2, max(0.8 + fold * 0.3, z * (1 - min(1, side)) ** 0.8 + fold * 0.7))

    return Shape().sheet(38, 26, point, size=200), Shape().box(-72, 0, 58, 112, 146, 118).box(22, 0, 47, 80, 146, 96).box(94, 0, 28, 64, 146, 58)


def tarp_ropes():
    """Holds the tarp, with two stones at its corners. For M_Rope"""
    s = Shape()
    for x, h in ((-82, 120), (20, 99)):
        s.path([(x - 3, -93, 1.5), (x, -74, h * 0.55), (x + 1, -66, h - 6), (x + 2, -40, h + 2), (x + 2, 40, h + 3), (x + 1, 66, h - 5), (x, 75, h * 0.5), (x + 4, 92, 1.5)], 1.1, 6)
    s.path([(-150, -20, 2), (-131, -21, 60), (-122, -20, 116), (-90, -18, 121), (-24, -16, 120), (-12, -16, 104), (56, -14, 99), (68, -14, 62), (126, -12, 60), (140, -10, 2)], 1.1, 6)
    return s


def pipes():
    """Seven pipes of 4 m on two beams, tied together. For M_Metal"""
    s = Shape()
    for x in (-130, 130):
        s.box(x, 0, 5, 12, 96, 10, size=12)
    for i, (y, z, r, off) in enumerate(((-33, 21, 11, 6), (-11, 21, 11, -9), (11, 21, 11, 3), (33, 21, 11, 14), (-22, 40, 11, -4), (0, 40, 11, 11), (22, 40, 8, -16))):
        s.tube(off, y, z, r, 400, 14, pitch=90, size=22)
        for end in (-1, 1):             # a dark mouth
            s.tube(off + end * 200, y, z, r * 0.8, 1.2, 12, pitch=90, size=10)
    for x in (-96, 92):
        s.path([(x, -46, 12), (x, -45, 28), (x + 2, -30, 50), (x + 2, 28, 51), (x, 44, 32), (x, 46, 12)], 1.1, 6)
    return s, Shape().box(0, 0, 24, 410, 90, 48)


def cable(seed, n, wild):
    """10 m of cables on the floor along +X, both ends at y = 0. For M_Cable"""
    r, s = random.Random(seed), Shape()
    for k in range(n):
        a, b, c = r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0.6, 1.4)
        radius = (2.4, 1.7, 1.3, 1.9)[k % 4]
        s.path([(1000 * i / 26, 13.0 * (k - (n - 1) / 2) + wild * math.sin(math.pi * i / 26) * (a * math.sin(0.55 * i * c + k) + b * math.sin(0.21 * i + 2 * k)), radius + 0.2 + 2.2 * k / n) for i in range(27)], radius, 7)
    return s


def cable_bridge():
    """A ramp of steel, so that a cart gets over the cables. Lies across the way (along Y), 4 cm high"""
    s = Shape().box(0, 0, 3.4, 26, 150, 1.2, size=30)
    for x in (-1, 1):
        s.box(x * 27, 0, 1.75, 30, 150, 1.2, pitch=x * 6.4, size=30)
    for i in range(9):
        s.box(0, -68 + 17 * i, 4.2, 20, 2, 0.8, size=3)
    return s, Shape().box(0, 0, 2, 40, 150, 4)


def patch():
    """A hole somebody closed with two steel plates and a lot of bolts"""
    s = Shape().box(0, 0, 0.6, 210, 150, 1.2, size=100, bevel=0.3).box(74, 46, 1.5, 120, 96, 1.0, yaw=8, size=80, bevel=0.3)
    for i in range(8):
        for y in (-67, 67):
            s.tube(-94 + 27 * i, y, 1.7 if y < 0 or i < 4 else 2.7, 2.4, 1.6, 6, size=4)
    for i in range(1, 5):
        s.tube(-97, -67 + 27 * i, 1.7, 2.4, 1.6, 6, size=4)
    for x, y in ((26, 0), (24, 60), (62, 92), (122, 98), (130, 40), (124, 6), (84, -2)):
        s.tube(x, y, 2.6, 2.4, 1.6, 6, size=4)
    return s


def hopscotch():
    """Drawn on the floor with a piece of brick, along +X. No numbers: whoever played here knew them"""
    r, s = random.Random(8), Shape()

    def line(x0, y0, x1, y1):
        for k in range(2):              # drawn twice, never quite the same
            a, b = (x0 + r.uniform(-1.4, 1.4), y0 + r.uniform(-1.4, 1.4)), (x1 + r.uniform(-1.6, 1.6), y1 + r.uniform(-1.6, 1.6))
            s.box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.25 + 0.02 * r.random(), math.dist(a, b), r.uniform(1.3, 2.0), 0.3, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + 0.01, size=4)

    x, w = 0.0, 42.0
    for row in (1, 1, 2, 1, 2, 1):
        half = w * row / 2
        line(x, -half, x, half)
        line(x, -half, x + w, -half)
        line(x, half, x + w, half)
        if row == 2:
            line(x, 0, x + w, 0)
        x += w
    line(x, -w, x, w)
    for i in range(8):
        a, b = math.pi * (i / 8 - 0.5), math.pi * ((i + 1) / 8 - 0.5)
        line(x + w * math.cos(a), w * math.sin(a), x + w * math.cos(b), w * math.sin(b))
    return s


def home_plan():
    """A flat in its real size, drawn on a bare floor with a piece of brick: a large bed, a small one, a stove, the door and the way it opens. 860 x 420, its corner at 0, 0"""
    r, s = random.Random(23), Shape()

    def line(*points, wide=2.0):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            a, b = (x0 + r.uniform(-1, 1), y0 + r.uniform(-1, 1)), (x1 + r.uniform(-1, 1), y1 + r.uniform(-1, 1))
            s.box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.25 + 0.02 * r.random(), math.dist(a, b) + 1, wide * r.uniform(0.8, 1.2), 0.3, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + 0.01, size=4)

    box = lambda x0, x1, y0, y1: line((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0))
    line((0, 420), (0, 0), (860, 0), (860, 420), (560, 420), wide=3)
    line((470, 420), (0, 420), wide=3)
    line((330, 0), (330, 250), wide=3)                      # the bedroom
    line((330, 340), (330, 420), wide=3)
    line(*[(470 + 88 * math.cos(math.radians(a)), 420 - 88 * math.sin(math.radians(a))) for a in range(0, 91, 15)])          # the door
    line((470, 420), (470, 332))
    line(*[(330 - 86 * math.sin(math.radians(a)), 340 - 86 * math.cos(math.radians(a))) for a in range(0, 91, 18)])
    box(24, 174, 30, 230)                                   # the large bed, with two pillows
    box(34, 94, 40, 80)
    box(104, 164, 40, 80)
    box(228, 308, 30, 170)                                  # the small one
    box(240, 296, 40, 74)
    box(780, 848, 14, 204)                                  # the stove
    for y in (50, 104):
        line(*[(814 + 15 * math.cos(math.radians(a)), y + 15 * math.sin(math.radians(a))) for a in range(0, 361, 45)])
    for k in range(5):                                      # a window, with rays: that is where the light comes from
        line((470 + 40 * k, -12), (455 + 47 * k, -40 - 8 * (k % 2)))
    return s


def toy():
    """A train of wood on a string: the long smooth one from the horizon, 70 cm of it. Along +X, its nose in front"""
    s = Shape()
    for i, x in enumerate((24, 0, -24)):
        s.box(x, 0, 6.2, 21, 8.6, 7.6, size=12, bevel=1.4).box(x, 0, 10.4, 18, 6, 1.6, size=6, bevel=0.6)
        for dx in (-6, 6):
            for y in (-4.4, 4.4):
                s.tube(x + dx, y, 2.4, 2.4, 1.4, 12, roll=90, size=4)
        if i < 2:
            s.box(x - 12, 0, 4.4, 4, 1.2, 1.2, size=2)
    return s.box(37, 0, 5.0, 7, 8, 5.0, size=8, bevel=1.8).box(40.5, 0, 4.2, 4, 6.4, 3.2, size=6, bevel=1.4)


def toy_string():
    """Its string, with a loop for a small hand"""
    return Shape().path([(42, 0, 4), (50, 2, 1), (62, 9, 0.6), (78, 10, 0.6), (92, 1, 0.6), (104, -8, 0.6), (118, -6, 0.6), (126, 3, 0.6), (122, 11, 0.6), (114, 9, 0.6), (113, 0, 0.6), (119, -5, 0.8)], 0.45, 6)


HINGE = (-22.0, -54.5)                  # of the leaf, seen from the frame


def door_frame():
    s, hull = Shape(), Shape().box(-11, 0, 222, 34, 128, 12)
    for y in (-60, 60):
        s.box(-11, y, 112, 34, 8, 224, size=10, bevel=0.8)
        hull.box(-11, y, 112, 34, 8, 224)
    return s.box(-11, 0, 220, 34, 112, 8, size=10, bevel=0.8).box(-10, 0, 2, 38, 112, 4, size=10), hull


def door_leaf():
    """Only what turns. Its hinges are the origin, it lies along +Y and is seen from +X"""
    s, y0 = Shape().box(0, 54.5, 110, 5, 109, 211, size=100), 54.5
    for side in (-1, 1):
        for z, h in ((58, 78), (158, 92)):
            s.box(side * 2.6, y0, z, 1.6, 84, h, size=6, bevel=0.6)
        s.box(side * 3.2, y0 + 44, 104, 2, 6, 18, size=5, bevel=0.4).path([(side * 3, y0 + 44, 107), (side * 9, y0 + 44, 107), (side * 9, y0 + 32, 107)], 1.0, 6)
    for z in (30, 110, 190):
        s.tube(3.4, 0.5, z, 1.8, 14, 8, size=4)
    return s, Shape().box(0, y0, 110, 6, 109, 211)


def door():
    """In a wall whose face is x = 0, open towards +X: a frame of 128 x 226, the leaf 22 deep in it. Origin on the floor"""
    s = Shape()
    for y in (-60, 60):
        s.box(-11, y, 112, 34, 8, 224, size=10, bevel=0.8)
    s.box(-11, 0, 220, 34, 112, 8, size=10, bevel=0.8).box(-10, 0, 2, 38, 112, 4, size=10)
    s.box(-22, 0, 110, 5, 111.5, 211, size=100)
    for z, h in ((58, 78), (158, 92)):
        s.box(-19.4, 0, z, 1.6, 84, h, size=6, bevel=0.6)
    for z in (30, 110, 190):
        s.tube(-18, -54, z, 1.8, 14, 8, size=4)
    s.box(-18.6, 44, 104, 2, 6, 18, size=5, bevel=0.4).path([(-18, 44, 107), (-13, 44, 107), (-13, 32, 107)], 1.0, 6)
    return s, Shape().box(-14, 0, 112, 30, 128, 224)


def window():
    """A frame of 150 x 130 for a wall whose face is x = 0. Origin in its middle. The pane lies 24 deep behind it (a block)"""
    s = Shape()
    for y in (-71, 71):
        s.box(-13, y, 0, 30, 8, 130, size=10, bevel=0.8)
    s.box(-13, 0, 61, 30, 134, 8, size=10, bevel=0.8).box(-8, 0, -62, 46, 158, 7, size=12, bevel=1.0)
    s.box(-21, 0, 0, 5, 5, 118, size=7).box(-21, 0, 22, 4.4, 134, 4.5, size=6)
    return s


def curtain():
    """Behind a pane, drawn to one side"""
    return drape(Shape(), 22, 4, lambda u, v: (-3 + 3.2 * math.sin(u * 34), -66 + 58 * u + 5 * v * math.sin(3 * u), 56 - 112 * v), size=60)


def shutter():
    """A roller shutter for an opening of 300 x 250, two thirds down. Face at x = 0, origin on the floor. What is behind it stays dark"""
    s = Shape()
    for y in (-153, 153):
        s.box(-6, y, 128, 26, 9, 256, size=12, bevel=0.8)
    s.box(-8, 0, 262, 44, 330, 30, size=40, bevel=1.5)
    for i in range(16):
        s.box(-13 + 1.2 * (i % 2), 0, 243 - 9.4 * i, 3, 298, 9.0, size=6)
    return s.box(-13, 0, 91, 6, 299, 6, size=8).box(-9, 0, 97, 3, 26, 3, size=4), Shape().box(-13, 0, 168, 8, 300, 156)


def masonry(courses, seed):
    """A wall of bricks that isn't finished, 200 long, one brick thick. Its last courses have steps and gaps"""
    r, s = random.Random(seed), Shape()
    for j in range(courses):
        first, last = (0, 8) if j < courses - 3 else (0, 4 + courses - j) if j < courses - 1 else (1, r.choice((3, 4)))
        for i in range(first, last):
            half = j % 2
            x0, x1 = 25 * i + 12.5 * half, 25 * (i + 1) + 12.5 * half
            x1 = min(x1, 200) if i < 7 or not half else 200
            if x0 >= 199:
                continue
            s.box((x0 + x1) / 2, r.uniform(-0.5, 0.5), 8.6 * j + 4, x1 - x0 - 1.0, 12, 7.8, size=9)
        if half and first == 0:
            s.box(6, 0, 8.6 * j + 4, 11.4, 12, 7.8, size=8)
    s.box(100 if courses > 4 else 95, 0, 8.6 * (courses - 3) / 2, 197 if courses > 4 else 186, 9.6, 8.6 * (courses - 3) - 1, size=60) if courses > 3 else None       # what holds them together
    return s, Shape().box(100, 0, 4.3 * (courses - 1), 200, 13, 8.6 * (courses - 1))


def bricks():
    """A stack of them, 104 x 76 x 61, some taken away"""
    r, s = random.Random(31), Shape()
    s.box(0, 0, 20.9, 100, 72, 42, size=60)                 # the inside
    for z in range(7):
        for i in range(4):
            for y in (-1, 1):
                if z == 6 and (i > 1 or y > 0):
                    continue
                s.box(-39 + 26 * i + r.uniform(-0.8, 0.8), y * 31.5, 4 + 8.2 * z, 24.6, 13, 7.9, size=9)
        if z < 6:
            for x in (-1, 1):
                s.box(x * 46 + 0.3 * r.random(), 0, 4 + 8.2 * z, 12.4, 48, 7.9, size=9)
    for i in range(3):
        s.box(-34 + 26 * i, -6, 45.6, 24.6, 22, 7.9, size=9)
    return s, Shape().box(0, 0, 27.5, 104, 78, 55)


def formwork():
    """Boards on edge for a wall that was never poured: 300 long, 250 high, with props behind it (+Y). For M_Wood"""
    s = Shape()
    for i in range(10):
        s.box(1.5 * (i % 3), 0, 13 + 25 * i, 300 - 6 * (i % 2), 3, 24.4, size=20)
    for x in (-130, -44, 44, 130):
        s.box(x, 6.5, 126, 8, 10, 252, size=10)
    for z in (40, 128, 216):
        s.box(0, 15, z, 296, 7, 10, size=10)
    for x in (-88, 88):
        long = math.hypot(120, 196)
        s.box(x, 80, 104, 9, long, 9, roll=math.degrees(math.atan2(196, 120)), size=9).box(x, 74, 4, 9, 142, 8, size=9).box(x, 146, 9, 24, 8, 18, size=9)
    return s, Shape().box(0, 6, 126, 300, 16, 252).box(-88, 84, 30, 10, 130, 60).box(88, 84, 30, 10, 130, 60)


def prop():
    """A steel prop below a floor, for 390 cm"""
    s = Shape().box(0, 0, 0.6, 16, 16, 1.2, size=8).box(0, 0, 389.4, 16, 16, 1.2, size=8).tube(0, 0, 110, 3.2, 219, 10, size=7).tube(0, 0, 300, 2.5, 178, 10, size=6).lathe(0, 0, 212, [(3.2, -9), (5, -9), (5, 9), (2.5, 9)], 10, size=9)
    return s.path([(-9, 0, 205), (9, 0, 205)], 0.8, 6)


def gantry():
    """Goes along X on two rails at y = +-GANTRY[0]: two legs, a beam, its drive, a box with a lamp. The beam is hollow, two rods go through it"""
    half, up = GANTRY
    s, hull = Shape(), Shape()
    for y in (-half, half):
        s.box(0, y, 21, 176, 18, 20, size=20, bevel=1.5)
        for x in (-66, 66):
            s.tube(x, y, 15, 11, 12, 16, roll=90, size=20)
            long = math.hypot(66 - 17, up - 30)
            s.box(math.copysign(41.5, x), y, 30 + (up - 30) / 2, 11, 12, long + 4, pitch=math.degrees(math.atan2(66 - 17, up - 30)) * (1 if x > 0 else -1), size=12)
        s.box(0, y, 124, 86, 9, 9, size=9).box(0, y, up + 11, 62, 26, 22, size=20, bevel=1)
        hull.box(0, y, 130, 150, 24, 262)
    for x in (-15, 15):
        s.box(x, 0, up + 11, 8, 2 * half - 26, 20, size=20, bevel=0.8)
    for k in range(7):
        s.box(0, -half + 2 * half * (k + 1) / 8, up + 21.6, 24, 8, 2.6, size=6)
    s.box(0, 0, up + 26, 62, 96, 12, size=20, bevel=1).box(0, 38, up + 44, 46, 34, 30, size=30, bevel=2).tube(0, 8, up + 46, 13, 30, 14, roll=90, size=26)       # the hoist on top
    s.box(-24, -half + 24, up - 26, 24, 30, 50, size=30, bevel=1.5)
    s.path([(-24, -half + 24, up), (-24, -half + 40, up + 30), (-20, -40, up + 34), (-14, 10, up + 40)], 1.6, 6)
    return s, hull.box(0, 0, up + 22, 62, 2 * half, 60)


def gantry_glow():
    return Shape().box(-24, -GANTRY[0] + 41, GANTRY[1] - 26, 10, 5, 16, size=8)


def gripper():
    """The yoke that holds the plate, with two rods that slide up through the beam. z = 0 is the top of the plate"""
    s = Shape()
    for y in (-26, 26):
        s.tube(0, y, 164, 3.4, 316, 10, size=7).tube(0, y, 325, 5, 6, 10, size=8)
    s.box(0, 0, 11, 16, 128, 10, size=12, bevel=0.8)
    for y in (-58, 58):
        s.box(0, y, 8, 190, 9, 8, size=9, bevel=0.6)
        for x in (-90, 90):
            s.box(x, y, 3, 14, 14, 6, size=8)
            s.box(x + math.copysign(28.5, x), y, 1, 4, 14, 22, size=8).box(x + math.copysign(17, x), y, 10, 30, 6, 5, size=6)
    return s


def slab(seed=2):
    """The plate that doesn't fit, its top at z = 0. Its corners broke off from all the trying"""
    x, y, z = SLAB
    s = Shape().box(0, 0, -z / 2, x, y - 26, z, size=100, bevel=0.8)
    for side in (-1, 1):
        s.box(-5 * side, side * (y / 2 - 6.6), -z / 2 - 0.05, x - 22, 13.2, z - 0.1, size=13, bevel=0.8)
    return s, Shape().box(0, 0, -z / 2, x, y, z)


def hoist():
    """A platform for two and a sack of cement: 2.2 x 2.2 m, open towards -X and +X, its deck is z = 0. At -Y it holds on to its mast"""
    h, s, hull = HOIST / 2, Shape(), Shape()
    for i in range(8):
        s.box(0, -h + 13.75 + 27.5 * i, -2 - 0.4 * (i % 2), HOIST - 8, 26.6, 4, size=26)
    for y in (-h + 4, h - 4):
        s.box(0, y, -10, HOIST, 8, 13, size=14, bevel=0.8)
    for x in (-h + 4, 0, h - 4):
        s.box(x, 0, -9.5, 8, HOIST - 18, 11, size=12)
    hull.box(0, 0, -8, HOIST, HOIST, 16)
    for y in (-h + 5, h - 5):
        for z, t in ((109, 5), (58, 4), (12, 3)):
            s.box(0, y, z, HOIST - 6, t, t if z > 20 else 18, size=t + 1, bevel=0.6 if z > 100 else 0)
        for x in (-h + 6, 0, h - 6):
            s.box(x, y, 54, 5, 5, 108, size=6)
        hull.box(0, y, 55, HOIST, 8, 112)
    for x in (-30, 30):                 # around the mast
        s.box(x, -h - 14, 60, 7, 34, 7, size=8).box(x, -h - 14, -9, 7, 34, 10, size=8).box(x, -h - 30, 26, 6, 5, 76, size=7)
        for z in (-4, 56):
            s.tube(x * 0.86, -h - 26, z, 4, 8, 10, roll=90, size=8)
    s.box(0, -h - 1, 82, 44, 12, 40, size=30, bevel=1.5).tube(0, -h - 10, 82, 8, 14, 12, roll=90, size=14)            # its motor
    for x in (46, 58):                  # what the button sits on
        s.box(x, -h + 9.5, 110, 4, 4, 14, size=5)
    s.box(52, -h + 12.5, 122, 18, 4, 34, size=16, bevel=0.6)
    return s, hull


def hoist_mast():
    """5 m of its mast, 40 x 24, with a toothed rail in the middle. Origin at the foot, the platform is on +Y"""
    s = Shape()
    for x in (-18, 18):
        for y in (-11, 11):
            s.box(x, y, 250, 4.5, 4.5, 499, size=5)
    for i in range(5):                  # crossed bars, with a level one only where two pieces are bolted together. With one every 50 cm it looked like a ladder
        z = 50 + 100 * i
        for y in (-11, 11):
            for pitch in (-20.5, 20.5):
                s.box(0, y + math.copysign(1.2, pitch * y), z, 2.8, 2.2, 104, pitch=pitch, size=4)
        for x in (-18, 18):
            s.box(x, 0, z, 2.4, 2.4, 102, roll=12.5 if i % 2 else -12.5, size=4)
    for z in (4, 496):
        s.box(0, 11, z, 40, 5, 7, size=6).box(0, -11, z, 40, 5, 7, size=6)
        for x in (-18, 18):
            s.box(x, 0, z, 5, 22, 7, size=6)
    s.box(0, 14, 250, 6, 5, 498, size=7)
    for i in range(50):
        s.box(0, 17.4, 5 + 10 * i, 5.4, 2.4, 4.6, size=2.4)
    return s


def pendant():
    """A lamp on its cable, hangs from z = 0. The shade ends at -SHADE"""
    return Shape().path([(0, 0, 0), (0, 0, -SHADE / 2), (0, 0, 24 - SHADE)], 0.7, 6).lathe(0, 0, -SHADE, [(23, 0), (21, 5), (7, 17), (4, 26), (0.1, 26)], 20, size=30).lathe(0, 0, -SHADE, [(0.1, 24), (3.4, 24), (6.4, 16), (20.4, 4.6), (22.6, 0)], 20, size=30)


def pendant_glow():
    return Shape().lathe(0, 0, 4 - SHADE, [(0.1, -7), (4.4, -4), (5.6, 1), (4, 6), (2.6, 11)], 12, True, size=12)


def rope_at(x):
    """How low the washing line hangs, x cm from its first end"""
    u = x / LINE
    return -4 * 26 * u * (1 - u)


def washing_line():
    s = Shape().path([(LINE * i / 16, 0, rope_at(LINE * i / 16)) for i in range(17)], 0.6, 6)
    for x in (65, 154, 245, 299, 337, 435, 455, 523, 557, 640, 650):            # its pegs
        s.box(x, 0, rope_at(x) - 1.5, 1.4, 2.6, 8, size=4)
    return s


def bed_sheet():
    return drape(Shape(), 20, 12, lambda u, v: (182 * u, 1.6 * math.sin(11 * u) * (0.3 + v) + 1.2 * math.sin(23 * u + 2 * v), -146 * v - 3 * math.sin(math.pi * u)), size=140)


def shirt(k=1.0):
    """Hung by its shoulders, `k`: 0.55 is that of a child. Middle at x = 0"""
    s = Shape()
    drape(s, 10, 8, lambda u, v: (k * (u - 0.5) * (47 + 5 * v), k * (1.5 * math.sin(9 * u + 2 * v)), k * (-70 * v - 7 * (1 - v) * max(0, 1 - abs(u - 0.5) * 7))), size=40 * k)
    for side in (-1, 1):
        drape(s, 4, 6, lambda u, v, side=side: (side * k * (23 + 5 * v + (15 - 4 * v) * (u if side > 0 else 1 - u)), k * (2.5 + 1.2 * math.sin(6 * u + 5 * v)),
                                                k * (-3 - 52 * v - 7 * (u if side > 0 else 1 - u))), size=16 * k)
    return s


def trousers():
    s = Shape()
    drape(s, 8, 3, lambda u, v: ((u - 0.5) * 42, 1.4 * math.sin(8 * u), -24 * v), size=40)
    for side in (-1, 1):
        drape(s, 5, 8, lambda u, v, side=side: (side * (11 + 2.5 * v) + (u - 0.5) * (20.5 - 3 * v), 1.6 * math.sin(7 * u + 3 * v + side), -22.5 - 75.5 * v), size=20)
    return s


def hanging(w, h):
    """A piece of cloth in a window without glass, or a towel. Its upper edge is z = 0, from x = 0 to w"""
    return drape(Shape(), 16, 10, lambda u, v: (w * u, 3.0 * math.sin(26 * u) * (0.6 + 0.4 * v), -h * v), size=80)


def flag():
    """92 x 56, held at x = 0"""
    return drape(Shape(), 14, 6, lambda u, v: (92 * u, 1.5 * math.sin(6 * u) * u, -56 * v), size=56)


def flag_pole():
    """4.6 m, with a wheel at the top and its rope. It leans a little"""
    s = Shape().tube(0, 0, 3, 13, 6, 12, size=20).tube(0, 0, 230, 3.4, 460, 10, size=7).tube(0, 0, 462, 5, 4, 10, size=8).box(4, 0, 452, 8, 2, 5, size=5)
    s.path([(5, 0, 452), (5.5, 2, 380), (5, 1, 240), (4.6, 0, 106)], 0.5, 6).path([(5.5, 0, 452), (8, -2, 300), (5, -1, 106), (4, 2, 100)], 0.5, 6)
    return s.box(4, 0, 104, 2, 3, 14, size=4)


def lamp_post():
    """Three feet, a post and an arm along +X. The lamp hangs from ARM"""
    x, z = ARM
    s = Shape().tube(0, 0, z / 2 + 4, 3.6, z - 4, 10, size=8).tube(0, 0, 150, 4.6, 12, 10, size=10)
    s.box(x / 2 + 3, 0, z + 3, x + 14, 5, 5, size=6).path([(4, 0, z - 74), (x * 0.62, 0, z)], 1.6, 8)
    for a in (60, 180, 300):
        c, t = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.path([(58 * c, 58 * t, 2), (3 * c, 3 * t, 72)], 1.8, 8).tube(58 * c, 58 * t, 1.2, 6, 2.4, 10, size=8)
    return s.path([(x, 0, z + 1), (x - 20, 2, z - 6), (8, 4, z - 3), (5, 1, z - 60), (5, 0, 120), (6, 3, 8), (30, 16, 1.4), (80, 60, 1.4), (120, 150, 1.4)], 1.0, 6), Shape().box(0, 0, 100, 16, 16, 200)


def marks():
    """On a wall that looks along +X: how high somebody was, again and again, scratched with a piece of brick"""
    r, s = random.Random(17), Shape()
    for i, z in enumerate((71, 78, 84.5, 91, 95.5, 101, 107, 111.5, 113)):
        s.box(0.2, 1.5 * r.uniform(-1, 1), z, 0.4, 13 if i < 8 else 20, 1.2, roll=r.uniform(-5, 5), size=4)
    return s.box(0.2, 26, 96, 0.4, 1.1, 38, roll=2, size=4).box(0.2, 21, 172, 0.4, 24, 1.3, roll=-3, size=4)


def cabinet():
    """Feeds the masts. 120 x 48 x 156, its door is on -Y"""
    r, s = random.Random(12), Shape()
    s.box(0, 0, 84, 120, 46, 144, size=100, bevel=1.5).box(0, -1, 160, 130, 54, 7, size=20, bevel=1).box(0, 0, 6, 110, 40, 12, size=20)
    for x in (-30, 30):
        s.box(x, -24, 86, 56, 2.4, 132, size=20, bevel=0.6)
        for i in range(7):
            s.box(x, -25.6, 120 + 4 * i, 36, 1.8, 2, size=2.5)
        s.box(x + math.copysign(21, -x), -26, 84, 3, 2.4, 14, size=4)
    s.box(68, 4, 120, 16, 24, 40, size=20, bevel=1)
    for k in range(4):                  # what goes in at its side
        s.path([(-61, -12 + 8 * k, 34 + 6 * k), (-70 - 3 * k, -12 + 8 * k, 30 + 5 * k), (-78 - 5 * k, -11 + 9 * k, 6), (-90 - 6 * k, -10 + 10 * k, 2.2), (-122, -9 + 10 * k + r.uniform(-3, 3), 2.2)], 1.9, 7)
    return s, Shape().box(0, 0, 82, 130, 54, 164)


def cabinet_glow():
    return Shape().tube(-14, -25.6, 138, 1.6, 1.6, 8, roll=90, size=3).tube(-8, -25.6, 138, 1.6, 1.6, 8, roll=90, size=3)


def louver():
    """An opening for air, 200 x 100, on a wall whose face is x = 0. Origin in its middle"""
    s = Shape().box(-1, 0, 0, 3, 188, 88, size=60)
    for y in (-97, 97):
        s.box(4, y, 0, 14, 7, 100, size=9, bevel=0.6)
    for z in (-47, 47):
        s.box(4, 0, z, 14, 187, 7, size=9, bevel=0.6)
    for i in range(8):
        s.box(4.5, 0, -36 + 10.4 * i, 1.2, 187, 11, pitch=-38, size=8)
    return s.box(4, 0, 0, 9, 3, 86, size=5)


def skylight():
    """The frame of one, 310 x 560. z = 0 is the top of the pane"""
    s = Shape()
    for x in (-151, 151):
        s.box(x, 0, 3, 9, 560, 14, size=14, bevel=0.8)
    for y in (-275, 275):
        s.box(0, y, 3, 293, 9, 14, size=14, bevel=0.8)
    for x in (-50, 50):
        s.box(x, 0, 2, 4.5, 541, 8, size=8)
    for y in (-138, 0, 138):
        s.box(0, y, 1.6, 293, 4.5, 7, size=8)
    return s


def drain():
    """A grating in the floor, 64 x 64"""
    s = Shape()
    for k in (-30, 30):
        s.box(k, 0, 0.5, 5, 65, 1.4, size=6).box(0, k, 0.5, 55, 5, 1.4, size=6)
    for i in range(8):
        s.box(-24 + 6.86 * i, 0, 0.3, 2.4, 55, 1.0, size=3)
    return s


def trench(lids=False):
    """A channel in the floor along X, 500 x 64, with a grating over it or, where somebody lost patience with it, plates of steel. It lies on the deck and is 1.7 cm high, so nobody trips"""
    s = Shape()
    if lids:
        s.box(0, 0, 0.2, 499.6, 58, 0.4, size=100)
    for y in (-30.5, 30.5):
        s.box(0, y, 0.75, 499.6, 5, 1.5, size=60, bevel=0.3)
    r = random.Random(17)
    if lids:
        x = -250.0
        for wide in (118, 124, 121, 129):
            s.box(x + wide / 2, r.uniform(-0.6, 0.6), 1.05 + r.uniform(0, 0.25), wide, 55, 0.9, yaw=r.uniform(-0.5, 0.5), size=80, bevel=0.3)
            for side in (-1, 1):                    # holes to lift it
                s.box(x + wide / 2 + 0.38 * side * wide, 0, 1.75, 9, 2.6, 0.3, size=5)
            x += wide + 2.4
        return s
    for i in range(5):
        s.box(-247.5 + 123.75 * i, 0, 0.75, 4, 56, 1.5, size=50)
    for k in range(4):
        for i in range(1, 12):
            if (k, i) not in ((1, 7), (2, 3), (2, 4)):          # a few are gone
                s.box(-247.5 + 123.75 * k + 10.3 * i, 0, 1.0, 2.2, 56, 1.0, size=24)
        s.box(-185.6 + 123.75 * k, 0, 1.55, 119, 2.0, 0.3, size=30)
    return s


def trench_pit():
    """What one sees between the bars: nothing"""
    return Shape().box(0, 0, 0.2, 499.6, 58, 0.4, size=100)


def trench_glow():
    """A lamp down in it, seen as a row of thin lines between the bars"""
    s = Shape()
    for k in (0, 2):
        for y in (-15, -11):
            s.box(-185.6 + 123.75 * k, y, 0.5, 112, 1.6, 0.3, size=20)
    return s


def covers():
    """Three plates of steel over a hole of 190 x 130, in a frame, one a little askew"""
    s = Shape()
    for y in (-68, 68):
        s.box(0, y, 0.8, 204, 6, 1.6, size=60, bevel=0.3)
    for x in (-99, 99):
        s.box(x, 0, 0.8, 6, 130, 1.6, size=60, bevel=0.3)
    for x, up, yaw in ((-64, 1.0, 0.2), (0.5, 1.25, -1.4), (64.5, 0.95, 0.3)):
        s.box(x, 0, up, 62.5, 128, 1.1, yaw=yaw, size=62, bevel=0.3)
        for y in (-48, 48):
            s.box(x, y, up + 0.65, 12, 2.6, 0.3, size=6)
        for y in (-22, 0, 22):                      # ribs against slipping
            s.box(x, y, up + 0.62, 50, 1.4, 0.3, size=5)
    return s


def steps():
    """A pair of steps of wood, 180 high, for whoever changes lamps. Opens along X"""
    s = Shape()
    for side, foot in ((-1, -52), (1, 48)):
        for y in (-24, 24):
            long = math.hypot(foot, 176)
            s.box(foot / 2, y * (1.12 if side < 0 else 1.0), 89, 3.6 if side > 0 else 9, 3, long, pitch=math.degrees(math.atan2(foot, 176)), size=6)
    for i in range(6):
        z = 25 + 27 * i
        s.box(-52 * (1 - z / 176) - 1, 0, z, 13, 52, 2.6, size=8)
    return s.box(1, 0, 178, 24, 52, 3, size=12, bevel=0.5).path([(-24, 25, 90), (0, 26, 86), (22, 25, 90)], 0.5, 6), Shape().box(-2, 0, 88, 70, 56, 176)


# --- Rain on the decks -------------------------------------------------------------------------------------
# M_Drain_Puddle of build_kit_drain.py with another outline: slow noise pushes it around, so out of the same ellipse no two come out alike. Data: half its size along X and Y, a number of its
# own, 1 for a streak: what stays in a joint, long and broken up, and 1 under the open mist
PUDDLE = '''
const float2 size = max(Data.xy, 1.0);
const float2 q = Local.xy / 100.0 * size;
const float low = min(size.x, size.y);
const float2 at = World.xy + 173.0 * Data.z;
const float n1 = Texture2DSample(Clouds, CloudsSampler, at / 420.0).r - 0.5;
const float n2 = Texture2DSample(Clouds, CloudsSampler, at.yx / 130.0 + 0.37).g - 0.5;
const float2 push = Texture2DSample(Clouds, CloudsSampler, at / (5.0 * low) + 0.61).rg - 0.5;
const float2 half1 = 0.8 * size;
const float2 p = q + 2.6 * low * push;
const float f = max(length(p / half1), 0.02);
const float pond = f * (1.0 - f) / max(length(p / (half1 * half1)), 0.0001);
const float streak = min(low * (0.36 + 1.7 * n1) - abs(q.y + 8.0 * n2), 0.2 * (size.x - abs(q.x)));
const float rim = (1.0 - length(Local.xy) / 100.0) * low;
const float shore = min(Streak > 0.5 ? streak : pond, rim) - 4.0 + 16.0 * n2;
const float wide = Streak > 0.5 ? max(5.0, 6.0 + 26.0 * n1 + 12.0 * n2) : max(12.0, 16.0 + 26.0 * n1 + 12.0 * n2);        // of what is only wet
const float wet = smoothstep(0.0, 9.0, shore);
const float pool = smoothstep(0.0, 2.5, shore - wide);
const float dist = length(Parameters.WorldPosition_CamRelative);
const float2 wave1 = World.xy / 170.0 + float2(0.0060, 0.0035) * Time;
const float2 wave2 = float2(0.8 * World.x - 0.6 * World.y, 0.6 * World.x + 0.8 * World.y) / 260.0 - float2(0.0030, 0.0052) * Time;
const float2 slope = (Texture2DSample(Ripples, RipplesSampler, wave1).rg + Texture2DSample(Ripples, RipplesSampler, wave2).rg - 1.0) * 0.035 * pool * saturate(1.2 - dist / 2500.0);
Normal = normalize(float3(slope, 1.0));
Rough = lerp(0.52 + 0.3 * n2, 0.06, pool);
const float along = pow(1.0 - saturate(Parameters.CameraVector.z), 3.0);         // who looks along the water sees a mirror, who looks down sees the floor
Opacity = lerp(wet * (0.50 + 0.25 * n2), lerp(0.55, 0.97, along), pool);
// Height fog is only there while the game runs, so the captures that water mirrors do not know it, and under a pale sky puddles were black. This is its color
const float facing = saturate(dot(normalize(float3(1.6 * slope, 1.0)), Parameters.CameraVector));
Sky = saturate(Mist) * float3(0.038, 0.047, 0.057) * lerp(0.2, 1.0, smoothstep(-2.0, 20.0, shore - wide)) * (0.02 + 0.98 * pow(1.0 - facing, 5.0));
return lerp(float3(0.0110, 0.0105, 0.0095), float3(0.0045, 0.0060, 0.0052), pool);
'''


def puddle_material(name):
    kinds = unreal.CustomMaterialOutputType
    mat, node = new_material(name, tangent_space_normal=False, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF,
                             translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, used_with_instanced_static_meshes=True)

    def through(kind, source, y):
        n = node(kind, -900, y)
        if not mel.connect_material_expressions(node(source, -1200, y), '', n, ''):
            raise RuntimeError(f'{name}: {kind} was not connected')
        return n, ''

    def texture(which, y):
        path = f'/Game/Stratum/Textures/T_{which}'
        found = lib.load_asset(path) if lib.does_asset_exist(path) else None
        if not found:
            raise RuntimeError(f'{path} is missing. Run build_textures.py and build_surfaces.py first.')
        return node(unreal.MaterialExpressionTextureObject, -900, y, texture=found, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''

    more = []
    for key, kind in (('Normal', kinds.CMOT_FLOAT3), ('Rough', kinds.CMOT_FLOAT1), ('Opacity', kinds.CMOT_FLOAT1), ('Sky', kinds.CMOT_FLOAT3)):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', kind)
        more.append(output)
    look = custom(node, PUDDLE, kinds.CMOT_FLOAT3, more,
                  World=through(unreal.MaterialExpressionTruncateLWC, unreal.MaterialExpressionWorldPosition, 0),
                  Local=through(unreal.MaterialExpressionVertexInterpolator, unreal.MaterialExpressionLocalPosition, 150),
                  Time=(node(unreal.MaterialExpressionTime, -900, 300), ''), Clouds=texture('Noise', 450), Ripples=texture('Ripples', 650),
                  Data=(node(unreal.MaterialExpressionVectorParameter, -900, 850, parameter_name='Data', use_custom_primitive_data=True, primitive_data_index=0), ''),
                  Streak=(node(unreal.MaterialExpressionScalarParameter, -900, 1050, parameter_name='Streak', use_custom_primitive_data=True, primitive_data_index=3), ''),
                  Mist=(node(unreal.MaterialExpressionScalarParameter, -900, 1200, parameter_name='Mist', use_custom_primitive_data=True, primitive_data_index=4), ''))
    for key, target in (('', 'BASE_COLOR'), ('Normal', 'NORMAL'), ('Rough', 'ROUGHNESS'), ('Opacity', 'OPACITY'), ('Sky', 'EMISSIVE_COLOR')):
        if not mel.connect_material_property(look, key, getattr(unreal.MaterialProperty, f'MP_{target}')):
            raise RuntimeError(f'{name}: {key or "the result"} was not connected to {target}')
    mel.connect_material_property(node(unreal.MaterialExpressionConstant, -200, 300, r=0.5), '', unreal.MaterialProperty.MP_SPECULAR)
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:900])
    return mat


# --- Materials that move -----------------------------------------------------------------------------------
# Only vertices move, so it costs nothing that could be measured. L: place in the mesh, X, Y, Z: its axes in the world, Phase: another one for every actor
# --- Where the line is looked after: the desk on the outpost ------------------------------------------------

DESK = (236.0, 58.0)                    # across, and how deep. The lever sits in its middle, 125 above the floor
PORTAL, REACH = 430.0, 170.0            # the frame beside it: the height of its beam, and half of its width
GLAZED = 100.0                          # from one insulator to the next
CLAMP = 62.0                            # how high a cable lies above the foot of an insulator
OVERHEAD = (506.0, -925.0, 150.0)       # a cable from the roof of the small house to the portal
BULBS = [(-23.0, side * (30 + 8.6 * i), 94.6) for side in (-1, 1) for i in (range(9, -1, -1) if side < 0 else range(10))]       # one for every lamp on the girder, from the outpost to the first dock


def desk():
    """A desk of steel with the lever on a column in its middle. Origin on the floor below the front of that column, +X points to who stands there. One sees over it"""
    s, hull = Round(), Shape()
    w, d = DESK
    s.span(-d + 6, -16, -w / 2 + 8, w / 2 - 8, 0, 11, size=30)
    side = [(-d, 10), (-9, 10), (-9, 79), (1, 81.5), (1, 86.5), (-46, 99.6), (-46, 126), (-49, 129), (-d, 129)]
    s.loft(Line((0, -w / 2 + 3, 0), (0, w / 2 - 3, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations(), side, bevel=0.6, size=60)
    wide = [(-d - 2, 0), (-5, 0), (-5, 77), (3.5, 80), (3.5, 89), (-43.5, 102), (-43.5, 128), (-48, 132), (-d - 2, 132)]
    for y in (-w / 2, w / 2 - 4):
        s.loft(Line((0, y, 0), (0, y + 4, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations(), wide, bevel=0.7, size=60)
    for i in range(4):                                                  # its doors. Two let the warm air out
        y = (i - 1.5) * 56.5
        s.box(-8, y, 45, 2.6, 53, 62, size=20, bevel=0.7)
        if i in (0, 3):
            for k in range(8):
                s.box(-6.4, y, 27 + 5 * k, 2, 36, 1.6, pitch=-28, size=2.5)
        else:
            s.box(-6, y + math.copysign(20, -y), 48, 2.4, 3, 13, size=4, bevel=0.4)
        for k in (18, 72):
            s.tube(-7.4, y - math.copysign(25, -y or 1), k, 1.5, 9, 8, size=3)
    s.box(-8, 0, 121, 16, 46, 76, size=30, bevel=2.0).box(-8, 0, 160.5, 21, 52, 4, size=20, bevel=1.0)                    # the column
    for y in (-19, 19):
        for z in (90, 152):
            s.tube(0.6, y, z, 1.7, 1.4, 8, pitch=90, size=2)
    with s.at(-23, 0, 93.0, pitch=-15.6):                               # the line, drawn with two bars, and a ring around every bulb
        for y in (-69, 69):
            s.box(0, y, 0.5, 21, 88, 1.0, size=14, bevel=0.3)
            for x in (-5.2, 5.2):
                s.box(x, y, 1.3, 0.9, 84, 1.2, size=2.5)
    for x, y, z in BULBS:
        s.tube(x, y, z - 0.2, 2.5, 2.0, 10, pitch=-15.6, size=2)
    for i, y in enumerate((-94, -62, 62, 94)):                          # four dials on the board behind
        s.tube(-45.6, y, 114, 9.6, 2.6, 18, pitch=90, size=12)
    for y in (-78, -46, 46, 78):
        s.tube(-44.8, y, 110, 1.7, 3.6, 10, pitch=90, size=3).box(-43.6, y, 110, 1.6, 1.4, 4.4, size=2)
    for y in (-36, 0, 36):                                              # what goes down into the roof behind it
        s.path([(-d + 2, y, 58), (-d - 6, y, 54), (-d - 9, y, 40), (-d - 9, y, 1)], 3.4, 10, size=6)
    hull.box((-d + 1) / 2, 0, 50, d + 2, w, 100).box(-51, 0, 114, 14, w, 34).box(-8, 0, 121, 18, 48, 82)
    return s, hull


def desk_dials():
    """The four pale faces and what points on them"""
    s = Shape()
    for y in (-94, -62, 62, 94):
        s.tube(-44.6, y, 114, 8.2, 1.2, 18, pitch=90, size=9)
    return s


def desk_hands():
    s = Shape()
    for y, a in ((-94, 38), (-62, -52), (62, -50), (94, -8)):
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.box(-43.8, y + 2.6 * q, 114 + 2.6 * c, 0.5, 0.9, 9.4, roll=a, size=1.5).tube(-43.7, y, 114, 1.1, 0.8, 8, pitch=90, size=1.5)
        for k in range(-3, 4):
            b = math.radians(36 * k)
            s.box(-43.9, y + 6.9 * math.sin(b), 114 + 6.9 * math.cos(b), 0.4, 0.5, 1.6, roll=36 * k, size=1)
    return s


def desk_bulb():
    return Shape().lathe(0, 0, 0, [(1.7, -0.6), (1.7, 0.5), (1.35, 1.3), (0.7, 1.8), (0.05, 2.0)], 10, size=3)


SHED = (296.0, 262.0, 150.0)            # the roof over it: across, how high at its low edge behind, and how far it reaches over who stands there


def desk_roof():
    """Two posts behind the desk carry a roof of corrugated steel over the desk and whoever stands at it, and a wall of boards against the wind at +Y. Same origin"""
    s, hull = Round(), Shape()
    w, z0, out = SHED
    back, z1 = -DESK[1] - 22, z0 + 34
    slope = (z1 - z0) / (out - back)
    for y in (-w / 2 + 14, w / 2 - 14):
        s.box(back + 12, y, z0 / 2 - 2, 10, 10, z0 - 4, size=14, bevel=0.7).box(back + 12, y, 1.5, 26, 24, 3, size=16)
        for dx, dy in ((-9, -8), (9, -8), (-9, 8), (9, 8)):
            s.tube(back + 12 + dx, y + dy, 4, 1.5, 3, 6, size=2)
        s.bar((back - 2, y, z0 - 8), (out - 6, y, z1 - 9), 7, 13, size=16, bevel=0.6)
        s.bar((back + 14, y, z0 - 88), (back + 92, y, z0 + 92 * slope - 13), 6, 7, size=9)
        hull.box(back + 12, y, z0 / 2, 12, 12, z0)
    for k in range(5):
        x = back + 6 + (out - back - 20) * k / 4
        s.box(x, 0, z0 + (x - back) * slope - 0.5, 6, w - 8, 5, size=7)
    waves, first = 21, -w / 2

    def tin(u, v):
        x = back - 6 + (out + 12 - back) * v
        bent = 7 * max(0.0, (v - 0.72) / 0.28) ** 2 * max(0.0, (u - 0.62) / 0.38) ** 2          # one corner was pulled up by the wind
        return x, first + w * u, z0 + (x - back) * slope + 4.6 + 1.9 * math.sin(math.tau * waves * u) + bent * 2
    s.sheet(waves * 6, 6, tin, size=1000, thick=0.5)
    for side in (-1, 1):          # short ones in the corners: long ones would cross the view of what leaves over there
        s.bar((back + 12, side * (w / 2 - 17), z0 - 58), (back + 12, side * (w / 2 - 60), z0 - 14), 5, 6, size=8)
    s.bar((back + 12, -w / 2 + 14, z0 - 12), (back + 12, w / 2 - 14, z0 - 12), 6, 8, size=9)
    # What carries the boards, and hooks with nothing on them any more
    y = w / 2 - 14
    s.box(74, y, 82, 8, 8, 164, size=10, bevel=0.6).box(74, y, 1.5, 22, 22, 3, size=16)
    for z in (22, 90, 158):
        s.bar((back + 16, y, z), (72, y, z), 5, 5, size=7)
    for x in (-40, -14, 12, 38):
        s.path([(x, y - 3, 151), (x, y - 10, 150), (x, y - 13, 154), (x, y - 12.5, 158)], 0.8, 6, size=2)
    hull.box((back + 78) / 2, y, 82, 78 - back, 12, 164)
    # The trough of its lamp
    s.box(46, 0, z0 + (46 - back) * slope - 9, 17, 152, 4, size=17, bevel=0.6)
    for k in (-52, 52):
        s.box(46, k, z0 + (46 - back) * slope - 5, 4, 4, 9, size=5)
    return s, hull


def desk_boards():
    """The boards of that wall"""
    s, r = Round(grain=True), random.Random(33)
    back, y = -DESK[1] - 22, SHED[0] / 2 - 9.5
    for i in range(9):
        if i != 6:
            a, b = back + 8 + r.uniform(-3, 4), 82 + r.uniform(-7, 9)
            s.box((a + b) / 2, y + r.uniform(-0.3, 0.3), 16 + 17.2 * i, b - a, 2.2, 15.8, pitch=r.uniform(-0.5, 0.5), size=16, bevel=0.3)
    return s


def portal():
    """A frame of steel for three insulators, along X, its beam at PORTAL. The edge of the roof is at -Y"""
    s, hull = Round(), Shape()
    for x in (-REACH, REACH):
        for dx in (-13, 13):
            for dy in (-13, 13):
                s.box(x + dx, dy, PORTAL / 2, 5, 5, PORTAL, size=6)
        for i in range(7):
            z, up = 14 + 58 * i, 58
            for side in (-13, 13):
                a, b = (-13, 13) if i % 2 else (13, -13)
                s.bar((x + a, side, z), (x + b, side, z + up), 2.4, 3.4, size=4).bar((x + side, a, z), (x + side, b, z + up), 2.4, 3.4, size=4)
        s.box(x, 0, 2.5, 52, 52, 5, size=30, bevel=0.8).box(x, 0, PORTAL + 1, 38, 38, 4, size=20)
        for dx in (-20, 20):
            for dy in (-20, 20):
                s.tube(x + dx, dy, 7, 2.2, 5, 6, size=3)
        hull.box(x, 0, PORTAL / 2, 32, 32, PORTAL)
    for z in (PORTAL - 34, PORTAL):
        for y in (-11, 11):
            s.bar((-REACH - 40, y, z), (REACH + 40, y, z), 5, 6, size=7)
    for i in range(8):
        a, b = -REACH + 42.5 * i, -REACH + 42.5 * (i + 1)
        for y in (-11, 11):
            s.bar((a, y, PORTAL - 34 if i % 2 else PORTAL), (b, y, PORTAL if i % 2 else PORTAL - 34), 2.4, 3.4, size=4)
    for i in (-1, 0, 1):
        s.box(GLAZED * i, 0, PORTAL + 4, 20, 30, 3, size=16)
    # A box at one foot, what comes down ends in it
    s.box(-REACH + 44, 4, 78, 46, 26, 92, size=40, bevel=1.4).box(-REACH + 44, 18, 78, 40, 2.4, 84, size=20, bevel=0.6).box(-REACH + 44, 20, 80, 3, 2.4, 12, size=4)
    for x in (-16, 16):
        s.box(-REACH + 44 + x, 0, 16, 4, 4, 34, size=5)
    hull.box(-REACH + 44, 4, 62, 48, 30, 124)
    return s, hull


def insulator():
    """Glazed clay, ribbed. Its foot is z = 0, a cable lies on it at CLAMP"""
    rings = [(5.2, 4)]
    for i in range(6):
        z = 8 + 7.6 * i
        rings += [(4.6, z), (10.4 - 0.5 * i, z + 1.0), (10.6 - 0.5 * i, z + 2.4), (5.0, z + 5.4)]
    return Shape().lathe(0, 0, 0, rings + [(4.4, 55), (4.2, 57), (0.1, 57.4)], 18, smooth=True, size=14)


def insulator_iron():
    s = Shape().tube(0, 0, 2.4, 8.5, 4.8, 12, size=10).tube(0, 0, 57.5, 5.4, 4, 12, size=8)
    for x in (-4.6, 4.6):
        s.box(x, 0, 62, 1.6, 9, 9, size=4)
    return s.box(0, 0, 67, 12, 8, 2, size=5)


def overhead():
    """One cable from an insulator on the small house to its partner on the portal"""
    x, y, z = OVERHEAD
    s, n = Shape(), 22
    tail = smooth_path([(-9, 26, -64), (-8, 24, -40), (-5, 17, -8), (0, 0, 0)], 4)[:-1]             # it comes out of the roof there
    s.path(tail + [(x * i / n, y * i / n, z * i / n - 260 * (i / n) * (1 - i / n)) for i in range(n + 1)], 3.0, 8, size=60)
    return s


def dive():
    """The three cables from the portal over the edge and down the front, into a box on it. Same origin as portal(), the face of the front is y = -75"""
    s = Shape()
    for i in (-1, 0, 1):
        x, z = GLAZED * i, PORTAL + 5 + CLAMP
        knots = [(x, 24, z - 5), (x, 0, z), (x, -46, z - 2), (0.96 * x, -92, z - 48), (0.85 * x, -118, z - 150), (0.62 * x, -128 - 3 * i, 220), (0.42 * x, -127 + 4 * i, 40), (0.30 * x, -116, -140), (0.26 * x, -104, -290), (0.26 * x, -104, -392)]
        s.path(smooth_path(knots, 4), 3.0, 8, size=60)
        # and one down the leg into the box at its foot
        s.path(smooth_path([(x, 6, z - 2), (x - 10, 16, z - 30), (-REACH + 60 + 8 * i, 18, PORTAL - 60), (-REACH + 46 + 8 * i, 17, 260), (-REACH + 44 + 9 * i, 12, 170), (-REACH + 44 + 9 * i, 6, 118)], 4), 2.0, 7, size=30)
    s.box(0, -94, -430, 92, 30, 84, size=60, bevel=1.5)
    # From that box to the desk, on the roof
    for i in range(3):
        s.path(smooth_path([(-REACH + 67, -4 + 7 * i, 44), (-REACH + 82, -5 + 7 * i, 24), (-REACH + 104, -8 + 7 * i, 2.8), (0, -26 + 7.4 * i, 2.8), (150, -22 + 7.2 * i, 2.8), (300, -8 + 7 * i, 2.8), (372, 2 + 7 * i, 2.8)], 4), 2.6, 7, size=14)
    return s


# --- Water out of the mist --------------------------------------------------------------------------------
# It never rains here, but the air is full of water. Cloth on tall frames catches it, a gutter takes it to a barrel, and the tank on its legs stood above their house

SAIL = (470.0, 760.0, 950.0)            # its cloth: across, how long, and where it begins


def sail_at(u, v):
    """The cloth of the catcher, seen from its upper corner. The wind stands in it, and it is tied at both sides"""
    w, h, _ = SAIL
    belly = math.sin(math.pi * u) ** 0.8 * math.sin(math.pi * min(1.0, 0.06 + 0.97 * v)) ** 0.7
    tied = 4.0 * abs(math.sin(11 * math.pi * v)) * (2 * u - 1) ** 6             # pulled in between two ties
    folds = 2.6 * math.sin(math.pi * u) * math.sin(2 * math.pi * (3.1 * u + 1.7 * v)) + 1.6 * math.sin(2 * math.pi * (6.7 * u - 2.6 * v)) * math.sin(math.pi * v)
    return (w * u + (tied if u < 0.5 else -tied), 34 * belly + folds, -h * v - 5 * math.sin(math.pi * u) * v)


def sail():
    """The cloth, its upper corner at -X is the origin"""
    s = drape(Shape(), 34, 44, sail_at, size=400)
    for k in range(1, 6):                       # sewn together out of six pieces
        def seam(u, v, k=k):
            x, y, z = sail_at(u, k / 6 + 0.004 - 0.008 * v)
            return x, y + 0.9 * (1 - abs(2 * v - 1)), z
        drape(s, 34, 2, seam, size=6)
    for u0, v0, wide, high in ((0.16, 0.30, 0.13, 0.07), (0.62, 0.55, 0.17, 0.09), (0.40, 0.80, 0.10, 0.06)):        # and mended
        for side in (-1, 1):
            def piece(u, v, side=side, u0=u0, v0=v0, wide=wide, high=high):
                x, y, z = sail_at(u0 + wide * u + 0.012 * v, v0 + high * v)
                return x, y + side * 0.9, z
            drape(s, 6, 4, piece, size=12)
    return s


def sail_frame():
    """Two posts, a beam, ropes to the floor and the gutter below. The middle between the posts is the origin, the cloth hangs in the plane of X"""
    s, hull = Round(), Shape()
    w, h, z = SAIL
    for side in (-1, 1):
        x = side * (w / 2 + 26)
        s.tube(x, 0, (z + 60) / 2, 6.5, z + 60, 12, size=16).tube(x, 0, 5, 17, 10, 14, size=22).tube(x, 0, 16, 9.5, 14, 12, size=12)
        s.tube(x, 0, z + 62, 9, 5, 12, size=10)
        hull.tube(x, 0, z / 2, 9, z, 8)
        for i in range(12):                     # what ties the cloth to the post
            v = i / 11
            cx, cy, cz = sail_at(0.0 if side < 0 else 1.0, v)
            s.path([(cx - w / 2, cy, cz + z), (x - side * 6, 1.5, cz + z + 5), (x + side * 5, 3, cz + z + 7), (x + side * 5, -4, cz + z + 5), (cx - w / 2, cy, cz + z)], 0.7, 5, size=3)
        for y in (-1, 1):                       # held from both sides
            s.path([(x, 0, z + 30), (x + side * 96, y * 330, 16)], 1.1, 6, size=ALWAYS).box(x + side * 98, y * 337, 7, 34, 34, 14, size=30, bevel=1.5)
            s.tube(x + side * 97, y * 334, 17, 3, 7, 8, pitch=20, size=5)
            hull.box(x + side * 98, y * 337, 8, 34, 34, 16)
    s.bar((-w / 2 - 34, 0, z + 34), (w / 2 + 34, 0, z + 34), 10, 12, size=14, bevel=0.6)
    for i in range(9):
        u = i / 8
        cx, cy, cz = sail_at(u, 0.0)
        s.path([(cx - w / 2, cy, z), (cx - w / 2 + 2, 6, z + 26), (cx - w / 2 + 2, 6, z + 41), (cx - w / 2 + 2, -6, z + 41), (cx - w / 2 + 2, -6, z + 27), (cx - w / 2, cy, z)], 0.7, 5, size=3)
    low = z - h - 34                            # the gutter, it falls a little towards -X
    section = [(15 * math.cos(math.radians(a)), 15 * math.sin(math.radians(a))) for a in range(180, 361, 20)]
    section += [(13.4 * math.cos(math.radians(a)), 13.4 * math.sin(math.radians(a))) for a in range(360, 179, -20)]
    s.loft(Line((-w / 2 - 14, 4, low - 5), (w / 2 + 14, 4, low + 5), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)).stations(), section, size=40)
    for x in (-w / 2 - 22, 0, w / 2 + 22):
        s.box(x, 4, low - 20, 5, 40, 5, size=7)
        if x:
            s.bar((x, 0, low - 20), (x + math.copysign(4, x), 0, low - 20), 6, 6, size=7)
        else:
            s.box(0, 4, (low - 22) / 2, 5, 5, low - 22, size=7).box(0, 4, 1.5, 22, 22, 3, size=14)
    s.path(rounded([(-w / 2 - 10, 4, low - 16), (-w / 2 - 10, 4, low - 34), (-w / 2 - 76, 4, low - 48), (-w / 2 - 76, 4, low - 70)], 8), 4.2, 10, size=8)
    s.path([(-w / 2 + 40, 26, z - h + 14), (-w / 2 + 130, 34, z - h - 6), (w / 2 - 80, 34, z - h - 4), (w / 2 - 20, 18, z - h + 12)], 0.7, 5, size=3)
    return s, hull


def barrel():
    """Where the gutter ends. Boards and an open top, 62 wide and 84 high"""
    s = Round(grain=True)
    n = 18
    for i in range(n):
        a = 360 * i / n
        with s.at(0, 0, 0, yaw=a):
            s.loft(lambda error: [Station((28 + 4.5 * math.sin(math.pi * t), 0.0, 2 + 82 * t), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)) for t in ((0, 0.17, 0.34, 0.5, 0.66, 0.83, 1) if not error else (0, 0.5, 1))],
                   lambda t: rect(-(4.75 + 0.75 * math.sin(math.pi * t)), 4.75 + 0.75 * math.sin(math.pi * t), -1.2, 1.2), bevel=0.25, size=60)
    s.tube(0, 0, 8, 28, 3, 18, size=30)
    return s, Shape().tube(0, 0, 42, 32, 84, 12)


def barrel_iron():
    s = Shape()
    for z in (12, 28, 58, 74):
        t = (z - 2) / 82
        out = 28 + 4.5 * math.sin(math.pi * t) + 1.3
        s.lathe(0, 0, z, [(out, -2.2), (out + 0.7, -2.2), (out + 0.7, 2.2), (out, 2.2)], 24, size=8)
    return s


TANK = (182.0, 300.0, 470.0)            # radius, height, and how high it stands


def tank():
    """Boards around a tank. Origin on the floor in its middle"""
    s, r = Round(grain=True), random.Random(17)
    radius, high, foot = TANK
    n = 44
    wide = math.pi * radius / n - 0.35
    for i in range(n):
        with s.at(0, 0, foot, yaw=360 * i / n):
            low, top = r.uniform(-4, 0), high + r.uniform(-2, 3)
            s.box(radius - 2.5, 0, (low + top) / 2, 5, 2 * wide, top - low, size=2 * radius, bevel=0.5)
    for i in range(12):                         # the floor under it
        s.box(-radius + 15 + 30 * i, 0, foot - 5, 28.6, 2 * math.sqrt(max(radius ** 2 - (max(0, abs(-radius + 15 + 30 * i) - 14)) ** 2, 900)), 8, size=28, bevel=0.4)
    s.tube(0, 0, foot + high * 0.4, radius - 8, high * 0.7, 32, size=radius)           # dark inside
    with s.at(0, 0, foot + high):               # a flat cone of boards, one is missing
        for i in range(16):
            if i != 11:
                with s.at(0, 0, 0, yaw=22.5 * i):
                    s.loft(lambda error: [Station((radius + 12, 0.0, 1.0), (0.0, 1.0, 0.0), (0.26, 0.0, 0.965), (-0.965, 0.0, 0.26)), Station((4.0, 0.0, 56.0), (0.0, 1.0, 0.0), (0.26, 0.0, 0.965), (-0.965, 0.0, 0.26))],
                           lambda t: rect(-(38.0 * (1 - t) + 0.8 * t), 38.0 * (1 - t) + 0.8 * t, 0.0, 2.4), size=60)
    return s


def tank_iron():
    """Its legs, hoops, ladder and pipes"""
    s, hull = Round(), Shape()
    radius, high, foot = TANK
    leg, top = 158.0, 118.0                     # half of the square they make, on the floor and below the tank
    corner = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    at = lambda c, z: (c[0] * (leg + (top - leg) * z / (foot - 26)), c[1] * (leg + (top - leg) * z / (foot - 26)), z)
    for c in corner:
        s.bar(at(c, 0), at(c, foot - 26), 13, 13, size=ALWAYS, bevel=0.8)
        s.box(c[0] * leg, c[1] * leg, 5, 44, 44, 10, size=40, bevel=1.5)
        hull.box(c[0] * (leg - 8), c[1] * (leg - 8), 120, 26, 26, 240)
    for a, b in zip(corner, corner[1:] + corner[:1]):
        for z in (150, 330):
            s.bar(at(a, z), at(b, z), 6, 9, size=ALWAYS)
        for low, up in ((12, 150), (150, 330), (330, foot - 26)):
            s.bar(at(a, low), at(b, up), 2.6, 5, size=6).bar(at(b, low), at(a, up), 2.6, 5, size=6)
    for v in (-top, top):
        s.bar((-radius + 20, v, foot - 19), (radius - 20, v, foot - 19), 11, 18, size=18)
    for u in range(-2, 3):
        s.bar((62 * u, -radius + 12 + 18 * abs(u), foot - 12), (62 * u, radius - 12 - 18 * abs(u), foot - 12), 8, 8, size=12)
    for i, z in enumerate((16, 52, 96, 146, 200, 262)):          # hoops, closer together where the water presses more
        s.lathe(0, 0, foot + z, [(radius, -2.6), (radius + 1.3, -2.6), (radius + 1.3, 2.6), (radius, 2.6)], 44, size=14)
        s.box(radius + 2.4, (-1) ** i * 5, foot + z, 4, 9, 7, size=6)
    x = -radius - 16                            # the ladder, on the side of -X
    for y in (-19, 19):
        s.bar((x, y, 40), (x, y, foot + high + 26), 3, 4, size=6)
        for z in (foot + 20, foot + high - 20):
            s.bar((x, y, z), (x + 17, y, z), 3, 3, size=4)
        s.bar((x, y, 150), (-leg + 12, y, 150), 3, 3, size=4)
    for i in range(24):
        s.tube(x, 0, 60 + 30 * i, 1.3, 38, 8, roll=90, size=3)
    s.path(rounded([(40, 0, foot - 6), (40, 0, 60), (40, 150, 60), (40, 150, 6)], 14), 7, 12, size=12)              # the pipe down, with a wheel on it
    s.tube(40, 0, 180, 10, 10, 12, size=10).tube(40, 14, 180, 1.4, 20, 8, roll=90, size=3)
    with s.at(40, 25, 180, roll=90):
        s.path([(13 * math.cos(math.tau * i / 20), 13 * math.sin(math.tau * i / 20), 0) for i in range(21)], 1.4, 7, size=4)
        for a in (0, 60, 120):
            s.box(0, 0, 0, 26, 1.8, 1.8, yaw=a, size=3)
    s.path(rounded([(radius - 4, 50, foot + high - 24), (radius + 16, 50, foot + high - 24), (radius + 16, 50, foot - 60), (leg - 20, 50, foot - 100), (leg - 8, 50, 30)], 12), 3.6, 10, size=8)
    s.tube(0, 0, foot + high + 58, 9, 8, 12, size=14)
    return s, hull


# --- A cloth in the bare house ------------------------------------------------------------------------------

SHEET = (352.0, 236.0)


def cover():
    """Hung up against the wind: held at five places, heavy folds below each of them, one corner is torn off. Its upper edge is z = 0, from x = 0 on"""
    w, h = SHEET

    def point(u, v):
        ties = 4
        near = abs(math.sin(ties * math.pi * u))
        torn = max(0.0, (u - 0.70) / 0.30) ** 1.6
        long = h * (1 - 0.46 * torn) + 7 * math.sin(9.4 * u) + 3 * math.sin(41 * u)
        hang = 15 * near ** 1.4 * (1 - 0.75 * v)
        folds = (5 + 9 * v) * math.sin(2 * math.pi * (ties * u + 0.10 * math.sin(5 * v))) * (0.35 + 0.65 * min(1.0, 3 * v)) + 3.4 * v * math.sin(2 * math.pi * (9.3 * u + 0.6 * v))
        return w * u + 3.2 * math.sin(2 * math.pi * ties * u) * v, folds + 10 * v * v, -hang - long * v
    s = drape(Shape(), 72, 18, point, size=300)
    return s


def cover_rope():
    w, _ = SHEET
    s = Shape()
    s.path([(-26, 0, 9), (0, 0, 5)] + [(w * i / 4, 0, 4.5) if k == 0 else (w * (i + 0.5) / 4, 0, 2.8) for i in range(4) for k in (0, 1)][1:] + [(w, 0, 4.5), (w + 26, 0, 9)], 0.9, 7, size=4)
    for i in range(5):
        s.tube(w * i / 4, 0, 1.6, 2.6, 1.0, 10, roll=90, size=4)
        s.path([(w * i / 4, 0.8, 0.8), (w * i / 4 - 1, 0, 5.6), (w * i / 4, -0.8, 0.8)], 0.5, 5, size=2)
    return s


# --- A walkway plate that broke off --------------------------------------------------------------------------

def torn():
    """What is left of a plate at the edge of the next one. That edge is x = 0, the gap is at +X, z = 0 is the top. Lies on the beams of girder(). Nothing of it can be stood on"""
    r, s = random.Random(29), Round()
    y = PLATE[1] / 2
    for side, long, down in ((-1, 58, 7), (1, 26, 3)):          # the sides of its frame, bent before they broke
        way = [(-1, side * (y - 3), -5), (0.5 * long, side * (y - 3), -5.4), (0.8 * long, side * (y - 4), -5 - 0.4 * down), (long, side * (y - 7), -5 - down)]
        for a, b in zip(way, way[1:]):
            s.bar(a, b, 5.6, 9, size=ALWAYS, bevel=0.5)
    for i in range(19):                                         # its bars, each one broken somewhere else, most of them bent down
        v = -y + 12 + (2 * y - 24) * i / 18
        long = 10 + 26 * abs(math.sin(1.3 * i + 0.6)) * r.uniform(0.6, 1.15) + (18 if 3 < i < 8 else 0)
        down, aside = r.uniform(1, 5) + 0.012 * long ** 1.7, r.uniform(-4, 4)
        knee = 0.45 * long
        s.bar((-1, v, -3), (knee, v, -3.4 - 0.1 * down), 2.1, 5, size=5)
        s.bar((knee - 0.4, v, -3.4 - 0.1 * down), (long, v + aside, -3.6 - down), 2.0, 4.8, size=5)
    s.bar((23, -y + 9, -6.6), (27, -14, -7.4), 2.6, 5, size=5).bar((27, -14, -7.4), (39, 14, -14), 2.6, 5, size=5)              # one of the bars across, still on half of them
    for side in (-1, 1):                                        # what held it to the girder is still there
        s.box(9, side * (y - 1), -10.4, 16, 10, 1.8, size=10).tube(9, side * (y - 1), -11.8, 1.8, 2, 6, size=3)
    return s


# --- A room behind a closed door ------------------------------------------------------------------------------
# See docs/spoilers/WORLD_ROUTE.md, `mist`

RING, MASTS = 112.0, 134.0              # the way of the small train, and that of the line beside it
MAST_AT = [360 * i / 14 for i in range(14)]


def toy_track():
    s = Round(grain=True)
    for side in (-1, 1):
        n = 40
        s.path([((RING + side * 4.6) * math.cos(math.tau * i / n), (RING + side * 4.6) * math.sin(math.tau * i / n), 2.0) for i in range(n + 1)], 0.7, 5, size=5)
    for i in range(56):
        with s.at(0, 0, 0, yaw=360 * i / 56):
            s.box(RING, 0, 0.6, 15, 2.6, 1.2, size=4)
    return s


def toy_train():
    """The wooden one from the first dock grew: an engine, two wagons and one with a spool. It goes round its origin, against the clock"""
    s = Round(grain=True)
    for k in range(4):
        with s.at(0, 0, 0, yaw=-14.5 * k):
            with s.at(RING, 0, 2.6, yaw=90):                # +X is the way it goes
                if k < 3:
                    s.box(0, 0, 6.4, 23, 8.8, 7.8, size=12, bevel=1.4).box(0, 0, 10.8, 19, 6, 1.6, size=6, bevel=0.6)
                else:
                    s.box(0, 0, 3.8, 23, 8.8, 2.4, size=12, bevel=0.6)
                    for y in (-3.6, 3.6):
                        s.tube(0, y, 11.4, 6.6, 1.2, 18, roll=90, size=8).box(0, y * 1.22, 7.6, 2.6, 1.0, 7, size=4)
                    s.tube(0, 0, 11.4, 4.6, 6, 16, roll=90, size=8)
                if not k:
                    s.box(14, 0, 5.2, 7, 8.2, 5.2, size=8, bevel=1.8)
                for dx in (-7, 7):
                    for y in (-4.6, 4.6):
                        s.tube(dx, y, 2.4, 2.4, 1.4, 12, roll=90, size=4)
                if k < 3:
                    s.box(-14, 0, 3.4, 6, 1.2, 1.2, size=2)
    return s


def toy_masts():
    s = Round(grain=True)
    for a in MAST_AT:
        with s.at(0, 0, 0, yaw=a):
            s.box(MASTS, 0, 1, 7, 7, 2, size=5, bevel=0.3).box(MASTS, 0, 13, 1.6, 1.6, 24, size=4).box(MASTS - 2, 0, 23.4, 9, 1.4, 1.4, size=4)
    return s


def toy_line():
    s = Shape()
    knots = []
    for a, b in zip(MAST_AT, MAST_AT[1:] + [360.0]):
        for t in (0, 0.2, 0.4, 0.6, 0.8):
            c = math.radians(a + (b - a) * t)
            knots.append(((MASTS - 5) * math.cos(c), (MASTS - 5) * math.sin(c), 22.6 - 9 * 4 * t * (1 - t) / 2))
    return s.path(knots + knots[:1], 0.35, 5, size=3)


def toy_bulb():
    """Below the arm of a mast. +X points out of the ring"""
    return Shape().lathe(0, 0, 0, [(0.05, -1.7), (0.8, -1.2), (1.1, -0.3), (0.7, 0.7), (0.05, 1.0)], 8, size=2)


def toy_town():
    """What the ring goes round: towers of left-over blocks, nothing is nailed"""
    s, r = Round(grain=True), random.Random(77)
    for x, y, wide, floors in ((0, 0, 17, 9), (24, 11, 13, 6), (-22, 16, 14, 7), (10, -27, 12, 5), (-20, -18, 15, 4), (38, -12, 11, 3), (-46, -4, 11, 3), (6, 38, 13, 3), (-38, 36, 9, 2), (44, 30, 9, 2)):
        z = 0.0
        for k in range(floors):
            high = r.uniform(5.5, 11)
            k_wide = wide * (1 - 0.055 * k) * r.uniform(0.86, 1.06)
            s.box(x + r.uniform(-1, 1), y + r.uniform(-1, 1), z + high / 2, k_wide, k_wide * r.uniform(0.8, 1.1), high - 0.05, yaw=r.uniform(-9, 9), size=10, bevel=0.5)
            z += high
        if floors > 4:
            s.tube(x, y, z + 6, 0.7, 12, 8, size=4)
    s.box(12, 6, 62, 40, 5, 1.6, yaw=24.6, size=6, bevel=0.2)            # a bridge from one to the next
    for x, y, a in ((70, 28, 20), (66, 38, 74), (-66, -44, 130), (-74, 20, 15)):
        s.box(x, y, 2.6, 9, 5.2, 5.2, yaw=a, size=6, bevel=0.5)
    return s


def drawing():
    """On a wall whose face is x = 0: the train with its long line, drawn with a piece of brick by somebody one meter tall"""
    s, r = Shape(), random.Random(5)

    def stroke(*points, wide=1.1):
        for (a, b), (c, d) in zip(points, points[1:]):
            long, turn = math.dist((a, b), (c, d)), math.degrees(math.atan2(d - b, c - a))
            s.box(0.12, (a + c) / 2, (b + d) / 2, 0.24, long + 0.6, wide * r.uniform(0.7, 1.2), roll=-turn, size=4)
    for k in range(4):
        x = -8 - 33 * k
        stroke((x, 70 + r.uniform(-1, 1)), (x + 28, 71), (x + 27, 85 + r.uniform(-2, 2)), (x + 1, 84), (x, 70))
        for w in (6, 21):
            stroke(*[(x + w + 3.6 * math.cos(math.tau * i / 7), 67 + 3.6 * math.sin(math.tau * i / 7)) for i in range(8)])
        if k < 3:
            for w in (5, 13, 21):
                stroke((x + w, 76), (x + w + 4, 76.4), (x + w + 4, 80), (x + w, 79.6), (x + w, 76), wide=0.8)
    stroke(*[(-107 + 9 * math.cos(math.tau * i / 9), 94 + 9 * math.sin(math.tau * i / 9)) for i in range(10)])
    stroke((-150, 63), (-60, 62), (30, 63.5))
    for k in range(5):                          # the masts it leaves behind, and lines around every lamp
        x = -128 - 19 * k
        stroke((x, 62), (x + 1, 101 - 2 * k))
        for a in range(0, 360, 60):
            c, q = math.cos(math.radians(a + 10 * k)), math.sin(math.radians(a + 10 * k))
            stroke((x + 1 + 2.6 * c, 105 - 2 * k + 2.6 * q), (x + 1 + 5.6 * c, 105 - 2 * k + 5.6 * q), wide=0.8)
    stroke((-116, 94), (-122, 97), (-127, 101), (-137, 96), (-146, 99), (-156, 94), (-165, 97), (-175, 92), (-184, 95), (-194, 90), (-203, 93))
    for x, high in ((44, 58), (58, 84), (70, 66)):                      # towers in front of it
        stroke((x, 62), (x, 62 + high), (x + 9, 62 + high), (x + 9, 62))
        for i in range(int(high / 14)):
            stroke((x + 3, 70 + 14 * i), (x + 6, 70 + 14 * i), wide=1.6)
    return s


HANGS = '''
const float down = saturate(-L.z / 100.0);          // held at z = 0
const float gust = 0.6 + 0.4 * sin(0.31 * Time + Phase) * sin(0.19 * Time + 2.0 * Phase);
const float wave = sin(1.05 * Time + 0.016 * L.x + Phase) + 0.4 * sin(2.2 * Time - 0.034 * L.x + 0.03 * L.z + 2.0 * Phase);
const float away = down * (11.0 * gust + 7.5 * gust * wave);
return Y * away + Z * (away * away / 160.0);
'''
FLIES = '''
const float out1 = saturate(L.x / 92.0);            // held at x = 0
const float gust = 0.6 + 0.4 * sin(0.31 * Time + Phase) * sin(0.17 * Time + 2.0 * Phase);
const float wave = sin(2.1 * Time - 0.062 * L.x + 0.02 * L.z + Phase) + 0.35 * sin(3.7 * Time - 0.105 * L.x + 2.0 * Phase);
return Y * (out1 * 11.0 * wave * gust) + X * (-9.0 * out1 * out1 * (1.0 - gust)) + Z * (-out1 * out1 * (30.0 - 24.0 * gust) + 2.0 * out1 * wave);
'''
BILLOWS = '''
const float2 at = float2(saturate(L.x / 470.0), saturate(-L.z / 760.0));            // tied all around, see SAIL
const float held = sin(3.14159 * at.x) * sin(3.14159 * at.y);
const float gust = 0.6 + 0.4 * sin(0.31 * Time + Phase) * sin(0.19 * Time + 2.0 * Phase);
const float wave = sin(0.9 * Time - 0.011 * L.x + Phase) + 0.35 * sin(1.9 * Time + 0.021 * L.x + 0.017 * L.z + 2.0 * Phase);
return Y * held * (16.0 * (gust - 0.6) + 7.0 * gust * wave);
'''
SWINGS = '''
const float a = 0.062 * (0.75 + 0.25 * sin(0.17 * Time + Phase)) * sin(2.1 * Time + Phase);        // hangs from z = 0
const float b = 0.026 * sin(2.1 * Time + Phase + 1.3);
return X * (-L.z * a) + Y * (-L.z * b) + Z * (-0.5 * L.z * (a * a + b * b) + L.x * a + L.y * b);
'''


# Cloth that hangs outside for years, `L`: its own place, across and down. Threads that go over and under each other, thicker ones between them, water that ran down and dried.
# What is bright behind it shines through, less where it is double. A thread smaller than a pixel turns into its average
WOVEN = '''
const float2 q = float2(L.x, -L.z);
const float T = THREAD;
const float3 far1 = Texture2DSample(Clouds, CloudsSampler, q / 310.0 + 0.17).rgb;
const float2 slub = float2(Texture2DSample(Clouds, CloudsSampler, float2(q.x / (15.0 * T), q.y / (500.0 * T))).r, Texture2DSample(Clouds, CloudsSampler, float2(q.y / (13.0 * T) + 0.4, q.x / (440.0 * T))).g);
const float2 thread = q / T;
const float2 middle = 2.0 * frac(thread) - 1.0;
const float bend = frac(0.5 * (floor(thread.x) + floor(thread.y))) > 0.25 ? middle.y : middle.x;
const float2 pixel = fwidth(thread);
const float weave = lerp(0.84, lerp(1.12, 0.45, bend * bend), saturate(1.6 - 2.0 * max(pixel.x, pixel.y)));
float3 color = COLOR;
float isDouble = 0.0;
PIECES
// Water runs down along the folds, takes the dirt with it and leaves lime where it dries
const float run = Texture2DSample(Clouds, CloudsSampler, float2(q.x / 74.0, q.y / 1300.0 + 0.6)).r;
const float drop = Texture2DSample(Clouds, CloudsSampler, float2(q.x / 23.0 + 0.3, q.y / 620.0)).g;
const float low = saturate(q.y / LONG);
const float dirt = saturate(2.6 * (0.6 * run + 0.4 * drop - 0.54 + 0.22 * low)) * SOAKED;
const float lime = saturate(1.0 - abs(run - 0.47 - 0.10 * far1.g) / 0.018) * low * SOAKED;
color = lerp(color, dot(color, 0.33) * float3(1.04, 0.98, 0.88), 0.45 * far1.g);
color *= weave * (1.0 + 0.5 * (slub.x - 0.5) + 0.45 * (slub.y - 0.5)) * lerp(1.12, 0.42, dirt);
color = lerp(color, float3(0.34, 0.335, 0.31) * weave, 0.40 * lime);
Through = color * lerp(0.85, 0.30, isDouble) * float3(1.0, 0.96, 0.86);
return color;
'''
# The catcher is sewn together out of six pieces that were something else before, see sail()
SEWN = '''
const float piece = min(floor(q.y / 126.7), 5.0);
const float3 cloths[6] = {float3(0.215, 0.205, 0.165), float3(0.105, 0.130, 0.140), float3(0.235, 0.222, 0.180), float3(0.200, 0.150, 0.085), float3(0.185, 0.185, 0.160), float3(0.120, 0.128, 0.105)};
color = cloths[(int)piece];
const float seam = abs(q.y - 126.7 * clamp(round(q.y / 126.7), 1.0, 5.0));
const float hem = min(min(q.x, 470.0 - q.x), min(q.y, abs(760.0 - q.y)));
isDouble = saturate(max(1.0 - smoothstep(3.0, 3.6, seam), 1.0 - smoothstep(5.0, 5.8, hem)));
const float stitch = step(0.35, frac(q.x / 3.4)) * (1.0 - smoothstep(0.22, 0.45, abs(seam - 2.2)));
color *= 1.0 - 0.45 * stitch;
'''


def woven(name, color, thread=0.42, long=150.0, soaked=0.6, pieces=''):
    """Cloth, see WOVEN. `thread`: cm from one to the next, `long`: how far down it hangs, `soaked`: how much water has gone through it"""
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, two_sided=False, used_with_instanced_static_meshes=True)
    local = node(unreal.MaterialExpressionVertexInterpolator, -900, 0)          # where it hung before the wind moved it
    out = unreal.CustomOutput()
    out.set_editor_property('output_name', 'Through')
    out.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    code = WOVEN.replace('PIECES', pieces).replace('THREAD', f'{thread}').replace('COLOR', 'float3({}, {}, {})'.format(*color)).replace('LONG', f'{long}').replace('SOAKED', f'{soaked}')
    clouds = lib.load_asset(f'{kit_lib.TEXTURES}/T_Noise')
    painted = custom(node, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, [out], L=(local, ''),
                     Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 250, texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
    links = (mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1100, 0), '', local, ''),
             mel.connect_material_property(painted, '', unreal.MaterialProperty.MP_BASE_COLOR), mel.connect_material_property(painted, 'Through', unreal.MaterialProperty.MP_SUBSURFACE_COLOR),
             mel.connect_material_property(node(unreal.MaterialExpressionConstant, -400, 500, r=0.95), '', unreal.MaterialProperty.MP_ROUGHNESS),
             mel.connect_material_property(node(unreal.MaterialExpressionConstant, -400, 600, r=0.15), '', unreal.MaterialProperty.MP_SPECULAR))
    if not all(links):
        raise RuntimeError(f'{name}: something was not connected')
    return mat


def board():
    """Where the train goes: a plate of enamel, 240 x 84, in front of a wall at y = 0. It looks to -Y, its middle is the origin"""
    s = Shape().box(0, -1.6, 0, 236, 1.2, 80, size=80, bevel=0.4)
    s.tube(BOARD_STOPS[HERE][0], -3.3, BOARD_STOPS[HERE][1], 3.6, 1.0, 20, roll=90, size=7)            # the middle of the ring
    return s


def board_frame():
    s = Shape()
    for z in (-41, 41):
        s.box(0, -1.9, z, 242, 3.8, 4.4, size=5, bevel=0.5)
    for x in (-119, 119):
        s.box(x, -1.9, 0, 4.4, 3.8, 78, size=5, bevel=0.5)
    for x in (-108, 108):
        for z in (-33, 33):
            s.tube(x, -2.4, z, 1.5, 1.4, 8, roll=90, size=2)
    return s


# The way of the train on the board. It is the one from here: a long straight line, a bend up and down again, and at its end the row of lamps
BOARD_LINE = [(-98, -16), (-58, -16), (-40, 2), (-32, 8), (34, 8), (42, 2), (60, -16), (98, -16)]
BOARD_STOPS = [(-98, -16), (-72, -16), (-22, 8), (2, 8), (26, 8), (66, -16), (98, -16)]
HERE = 5


def board_line():
    s = Shape()
    s.path([(x, -2.0, z) for x, z in BOARD_LINE], 1.7, 8, size=4)
    for i, (x, z) in enumerate(BOARD_STOPS):
        s.tube(x, -2.7, z, 6.6 if i == HERE else 4.2, 1.4, 20, roll=90, size=8)
    for i in range(6):                      # its lamps
        s.tube(71 + 4.6 * i, -2.3, 2, 1.0, 0.6, 10, roll=90, size=2).box(71 + 4.6 * i, -2.2, -5, 0.6, 0.4, 13, size=2)
    return s


def moves(mat, code):
    """Lets the vertices of a finished material move"""
    from unreal import MaterialEditingLibrary as mel

    def node(cls, x, y, **values):
        n = mel.create_material_expression(mat, cls, x, y)
        for key, value in values.items():
            n.set_editor_property(key, value)
        return n

    def axis(vector, y):
        turn = node(unreal.MaterialExpressionTransform, -1500, y, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                    transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        if not mel.connect_material_expressions(node(unreal.MaterialExpressionConstant3Vector, -1700, y, constant=unreal.LinearColor(*vector, 0)), '', turn, ''):
            raise RuntimeError('An axis was not connected')
        return turn, ''

    place = node(unreal.MaterialExpressionTruncateLWC, -1500, 2400)
    mel.connect_material_expressions(node(unreal.MaterialExpressionObjectPositionWS, -1700, 2400), '', place, '')
    phase = kit_lib.custom(node, 'return 6.2832 * frac(dot(Place, float3(0.00137, 0.00071, 0.00193)));', unreal.CustomMaterialOutputType.CMOT_FLOAT1, Place=(place, ''))
    moved = kit_lib.custom(node, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, L=(node(unreal.MaterialExpressionLocalPosition, -1500, 2000), ''),
                           X=axis((1, 0, 0), 2100), Y=axis((0, 1, 0), 2200), Z=axis((0, 0, 1), 2300), Phase=(phase, ''), Time=(node(unreal.MaterialExpressionTime, -1500, 2500), ''))
    if not mel.connect_material_property(moved, '', unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
        raise RuntimeError(f'{mat.get_name()}: the movement was not connected')
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    return mat


# --- Build --------------------------------------------------------------------------------------------------

if __name__ != 'build_kit_mist':          # place_mist.py only wants the sizes
    metal, deck, concrete, far = (existing(n) for n in ('M_Metal', 'M_Deck', 'M_Concrete', 'M_Dawn_Far'))
    meshes = {}

    def add(name, shape, material=metal, **more):
        shape, hull = shape if isinstance(shape, tuple) else (shape, None)
        meshes[name] = static_mesh(name, shape, material, hull, **more)

    add('SM_Mist_Girder', girder(), lod_scale=1.6)
    add('SM_Mist_Plate', plate(), deck, thin=3.0)
    add('SM_Mist_Pylon', pylon(), concrete, lod_scale=1.0)
    add('SM_Mist_Pylon_Metal', pylon_metal(), lod_scale=1.0)
    add('SM_Mist_Platform', platform(), lod_scale=1.0)
    add('SM_Mist_Load', load(), concrete, lod_scale=1.0)
    add('SM_Mist_Cargo', cargo(), existing('M_Wood'), lod_scale=1.0)
    add('SM_Mist_Cargo_Clay', cargo_clay(), kit_lib.material('M_Mist_Glaze', (0.105, 0.042, 0.022), 0.18), lod_scale=1.0)
    add('SM_Mist_Deck_Marks', deck_marks(), kit_lib.material('M_Mist_Deck_Paint', (0.235, 0.215, 0.165), 0.85), lod_scale=1.0)
    add('SM_Mist_Gangway', gangway(), deck, lod_scale=1.0)
    add('SM_Mist_Beacon', beacon(), thin=4.0)
    add('SM_Mist_Viaduct', viaduct(), far, lod_scale=1.0)
    add('SM_Mist_Train', train(), far, lods=False)                              # leaves the player, so LODs would pop one after another
    add('SM_Mist_Reel', reel(), far, lods=False)
    add('SM_Mist_Line', line_span(), far, lods=False)
    add('SM_Mist_Line_Loose', Far().tube(500, 0, 0, LINE_THICK, 1000, 8, pitch=90, size=900), far, lods=False)
    add('SM_Mist_Line_Mast', line_mast(), far, lods=False)
    add('SM_Mist_Line_Lamp', line_lamp(), existing('M_Light'), lods=False)
    add('SM_Mist_Mountain', mountain(), far, lods=False)
    add('SM_Mist_Suitcase', suitcase(), existing('M_Leather'), lod_scale=1.0)
    add('SM_Mist_Umbrella', umbrella(), existing('M_Cloth'), lod_scale=1.0)
    # What lies on the docks and roofs
    wood, rope, cables, paint, cloth, plate_metal = (existing(n) for n in ('M_Wood', 'M_Rope', 'M_Cable', 'M_Paint_Olive', 'M_Cloth', 'M_Builders_Primer'))
    kit_lib.material('M_Mist_Tar', (0.090, 0.092, 0.094), 0.78, texture='Plaster', tile=180.0, bump=1.4, world=True)            # for SM_Block: the sheets on the first roof
    red = kit_lib.material('M_Mist_Chalk', (0.250, 0.082, 0.050), 0.95)                      # a piece of brick on a pale floor
    brick = kit_lib.material('M_Mist_Brick', (0.235, 0.145, 0.108), 0.90, texture='Plaster', tile=90.0, bump=0.6)
    tarp_cloth = kit_lib.material('M_Mist_Tarp', (0.070, 0.092, 0.090), 0.52, texture='Plaster', tile=160.0, bump=0.5)
    slabs = kit_lib.material('M_Mist_Slab', (0.300, 0.296, 0.280), 0.85, texture='Plaster', tile=240.0, bump=0.7)
    kit_lib.material('M_Mist_Glass', (0.012, 0.015, 0.017), 0.10)                               # a dark pane: it mirrors the pale air
    kit_lib.material('M_Mist_Pane', (0.0, 0.0, 0.0), 1.0, emissive=(0.95, 0.56, 0.25))          # one with a lamp behind it
    pale, blue, small = (moves(woven(f'M_Mist_Cloth_{n}', c), HANGS) for n, c in (('Pale', (0.400, 0.390, 0.350)), ('Blue', (0.085, 0.120, 0.165)), ('Red', (0.270, 0.066, 0.040))))
    flies = moves(woven('M_Mist_Flag', (0.290, 0.062, 0.034), 0.5, 56.0, 0.7), FLIES)
    swings = moves(kit_lib.material('M_Mist_Swing', (0.055, 0.075, 0.070), 0.45), SWINGS)
    pit = kit_lib.material('M_Mist_Trench_Pit', (0.004, 0.004, 0.005), 0.95)
    below = kit_lib.material('M_Mist_Trench_Glow', (0.0, 0.0, 0.0), 1.0, emissive=(3.2, 1.9, 0.85))             # a lamp down in a channel, seen between the bars
    sails = moves(woven('M_Mist_Sail', (0.2, 0.2, 0.17), 1.15, 760.0, 1.0, SEWN), BILLOWS)
    heavy = moves(woven('M_Mist_Cloth_Heavy', (0.085, 0.120, 0.165), 0.7, 240.0, 0.9), HANGS)           # against the wind, up in the house
    clay = kit_lib.material('M_Mist_Glaze', (0.105, 0.042, 0.022), 0.18)                         # insulators
    dial = kit_lib.material('M_Mist_Dial', (0.300, 0.290, 0.245), 0.55)
    bulb = moves(kit_lib.material('M_Mist_Swing_Glow', (0.0, 0.0, 0.0), 1.0, emissive=(17.0, 9.6, 4.2)), SWINGS)

    for name, shape, look, more in (
            ('Track', track(), metal, {}), ('Track_Shine', track_shine(), kit_lib.material('M_Mist_Rail', (0.36, 0.365, 0.37), 0.38, 1.0), {}), ('Turntable', turntable(), metal, {}), ('Wagon', wagon(), paint, {}), ('Drum', drum(), wood, {}), ('Drum_Cable', drum_cable(), tube_lib.rubber('M_Drum_Cable', 2.6, lobes=3, turn=13.0, step=0.42, groove=0.75, threads=11, weave=0.16), {}),
            ('Tarp', tarp(), tarp_cloth, {}), ('Tarp_Ropes', tarp_ropes(), rope, {}), ('Pipes', pipes(), metal, {}), ('Cable_A', cable(3, 3, 30), cables, {}), ('Cable_B', cable(7, 4, 19), cables, {}),
            ('Cable_Bridge', cable_bridge(), deck, {}), ('Patch', patch(), metal, {}), ('Hopscotch', hopscotch(), red, {}), ('Home_Plan', home_plan(), red, {}),
            ('Lamp_Post', lamp_post(), metal, dict(thin=4.0)), ('Marks', marks(), red, {}), ('Brick', Shape().box(0, 0, 3.9, 24, 12, 7.8, bevel=0.4), brick, {}),
            ('Toy', toy(), wood, {}), ('Toy_String', toy_string(), rope, {}), ('Door', door(), paint, {}), ('Window', window(), metal, {}), ('Curtain', curtain(), cloth, {}),
            ('Shutter', shutter(), metal, {}), ('Masonry_A', masonry(9, 4), brick, {}), ('Masonry_B', masonry(4, 6), brick, {}), ('Masonry_C', masonry(16, 9), brick, {}), ('Bricks', bricks(), brick, {}),
            ('Formwork', formwork(), wood, {}), ('Prop', prop(), metal, {}), ('Gantry', gantry(), plate_metal, {}), ('Gantry_Glow', gantry_glow(), existing('M_Light_Warm'), {}),
            ('Gripper', gripper(), metal, {}), ('Slab', slab(), slabs, {}), ('Hoist', hoist(), plate_metal, {}), ('Hoist_Mast', hoist_mast(), metal, {}),
            ('Pendant', pendant(), swings, {}), ('Pendant_Glow', pendant_glow(), bulb, {}), ('Washing_Line', washing_line(), rope, {}), ('Bed_Sheet', bed_sheet(), pale, {}),
            ('Shirt', shirt(), blue, {}), ('Shirt_Small', shirt(0.55), small, {}), ('Trousers', trousers(), blue, {}), ('Hanging', hanging(150, 128), pale, {}),
            ('Flag', flag(), flies, {}), ('Flag_Pole', flag_pole(), metal, dict(thin=4.0)), ('Cabinet', cabinet(), paint, {}), ('Cabinet_Glow', cabinet_glow(), existing('M_Light_Warm'), {}),
            ('Louver', louver(), metal, {}), ('Skylight', skylight(), metal, {}), ('Drain', drain(), metal, {}), ('Steps', steps(), wood, {}),
            ('Torn', torn(), metal, {}), ('Desk', desk(), paint, {}), ('Desk_Dials', desk_dials(), dial, {}), ('Desk_Hands', desk_hands(), red, {}), ('Desk_Bulb', desk_bulb(), existing('M_Light'), {}),
            ('Desk_Roof', desk_roof(), metal, {}), ('Desk_Boards', desk_boards(), wood, {}), ('Portal', portal(), metal, {}), ('Insulator', insulator(), clay, {}), ('Insulator_Iron', insulator_iron(), metal, {}),
            ('Overhead', overhead(), cables, dict(thin=3.0)), ('Dive', dive(), cables, dict(thin=3.0)),
            ('Sail', sail(), sails, {}), ('Sail_Frame', sail_frame(), metal, dict(thin=4.0)), ('Barrel', barrel(), wood, {}), ('Barrel_Iron', barrel_iron(), metal, {}), ('Tank', tank(), wood, {}),
            ('Tank_Iron', tank_iron(), metal, dict(thin=4.0)), ('Cover', cover(), heavy, {}), ('Cover_Rope', cover_rope(), rope, {}), ('Door_Frame', door_frame(), paint, {}), ('Door_Leaf', door_leaf(), paint, {}),
            ('Toy_Track', toy_track(), wood, {}), ('Toy_Train', toy_train(), wood, {}), ('Toy_Masts', toy_masts(), wood, {}), ('Toy_Line', toy_line(), rope, {}), ('Toy_Bulb', toy_bulb(), existing('M_Light'), {}),
            ('Toy_Town', toy_town(), wood, {}), ('Drawing', drawing(), red, {}),
            ('Board', board(), dial, {}), ('Board_Frame', board_frame(), metal, {}), ('Board_Line', board_line(), red, {}),
            ('Trench', trench(), metal, {}), ('Trench_Pit', trench_pit(), pit, {}), ('Trench_Lids', trench(True), metal, {}), ('Trench_Glow', trench_glow(), below, {}), ('Covers', covers(), metal, {})):
        add(f'SM_Mist_{name}', shape, look, lod_scale=1.0, **more)
    tube_lib.exact(meshes['SM_Mist_Drum_Cable'])
    add('SM_Mist_Puddle', Shape().lathe(0, 0, 0, [(100, 0), (66, 0), (33, 0), (0.1, 0)], 28, size=2000), puddle_material('M_Mist_Puddle'), lods=False)
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    settings = sms.get_lod_build_settings(meshes['SM_Mist_Puddle'], 0)
    settings.set_editor_property('distance_field_resolution_scale', 0.0)         # not part of the distance map that darkens edges
    settings.set_editor_property('bGenerateLightmapUVs', False)
    sms.set_lod_build_settings(meshes['SM_Mist_Puddle'], 0, settings)
    lib.save_loaded_asset(meshes['SM_Mist_Puddle'])
    RESULT = report(meshes)
