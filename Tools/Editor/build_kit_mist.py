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
from build_kit_dawn import At, Far
from kit_lib import Shape, custom, existing, lib, mel, new_material, report, static_mesh
from round_lib import Round, Station, rect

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
            s.box(x + 130 * k, LOAD_Y, 8, 18, 330, 16, size=18).box(x + 118 * k, LOAD_Y, 17 + 39 * high + 1.5, 8, 338, 3, size=8)
    return s, hull


def load():
    """What it carries: plates and boxes of concrete on three spots, and a windbreak somebody put up. For M_Concrete"""
    r = random.Random(3)
    s, hull = Shape(), Shape()
    y, w, d = LOAD_Y, 416, 330
    for x, n in LOADS:
        for i in range(n):
            s.box(x + r.uniform(-5, 5), y + r.uniform(-4, 4), 35 + 39 * i, w, d, 36, yaw=r.uniform(-1.2, 1.2), size=60, bevel=2)
        hull.box(x, y, 16 + 39 * n / 2, w + 8, d + 6, 39 * n)
    s.box(760, 330, 62, 250, 200, 124, size=120, bevel=3).box(760, 330, 128, 262, 212, 12, size=20, bevel=2).box(905, 400, 40, 110, 96, 80, yaw=12, size=80, bevel=3)
    hull.box(760, 330, 66, 262, 212, 134).box(905, 400, 40, 118, 104, 80)
    return s, hull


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
    """The cable on it turn beside turn, the upper layer used up to the middle, and its end on the floor. Also the bolts of the boards. For M_Cable"""
    s, thick = Shape(), 2.6

    def layer(reach, y0, y1, steps=24):         # ends in front at the height of the axis, on its way down
        n = round((y1 - y0) / (2 * thick) * steps)
        return [(reach * math.cos(math.tau * (n - i) / steps), y0 + (y1 - y0) * i / n, 58 + reach * math.sin(math.tau * (n - i) / steps)) for i in range(n + 1)]

    s.tube(0, 0, 58, 36, 68, 24, roll=90, size=40)
    s.path(layer(36.4, 9, 31.4), thick, 7, size=5)
    # It leaves the drum the way it lay on it, and is too stiff for a corner
    knots = [(41.4, 12, 58), (42.0, 12.6, 40), (46.5, 14, 23), (57, 16.5, 9.5), (75, 20, 3.4), (104, 20, 2.6), (142, 4, 2.6), (178, -10, 2.6), (205, -4, 2.6), (216, 16, 2.6), (206, 35, 2.6)]
    loose = []
    for a, b, c, d in zip([knots[0]] + knots, knots, knots[1:], knots[2:] + [knots[-1]]):
        for t in (0.0, 0.25, 0.5, 0.75):
            loose.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t ** 2 + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in range(3)))
    s.path(layer(41.4, -31.4, 12)[:-1] + loose + [knots[-1]], thick, 7, size=5)
    for side in (-1, 1):
        for i in range(-2, 3):
            for x in (-1, 1):
                s.tube(x * (45 - 7.5 * abs(i) ** 1.6), side * 40.2, 58 + 16.57 * i, 1.7, 1.4, 12, roll=90, size=2)
    return s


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
    for z in (78, 113):                 # what the button sits on
        s.box(52, -h + 11, z, 5, 6, 5, size=5)
    s.box(52, -h + 12.5, 122, 18, 4, 34, size=16, bevel=0.6)
    return s, hull


def hoist_mast():
    """5 m of its mast, 40 x 24, with a toothed rail in the middle. Origin at the foot, the platform is on +Y"""
    s = Shape()
    for x in (-18, 18):
        for y in (-11, 11):
            s.box(x, y, 250, 4.5, 4.5, 499, size=5)
    for i in range(10):
        z = 25 + 50 * i
        s.box(0, 11, z + 23, 34, 3, 3, size=4).box(0, -11, z + 23, 34, 3, 3, size=4)
        s.box(0, -11, z, 2.6, 2.6, 56, roll=0, pitch=38 if i % 2 else -38, size=4)
        for x in (-18, 18):
            s.box(x, 0, z + 23, 3, 20, 3, size=4)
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
SWINGS = '''
const float a = 0.062 * (0.75 + 0.25 * sin(0.17 * Time + Phase)) * sin(2.1 * Time + Phase);        // hangs from z = 0
const float b = 0.026 * sin(2.1 * Time + Phase + 1.3);
return X * (-L.z * a) + Y * (-L.z * b) + Z * (-0.5 * L.z * (a * a + b * b) + L.x * a + L.y * b);
'''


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
    sail = kit_lib.material('M_Mist_Tarp', (0.070, 0.092, 0.090), 0.52, texture='Plaster', tile=160.0, bump=0.5)
    slabs = kit_lib.material('M_Mist_Slab', (0.300, 0.296, 0.280), 0.85, texture='Plaster', tile=240.0, bump=0.7)
    kit_lib.material('M_Mist_Glass', (0.012, 0.015, 0.017), 0.10)                               # a dark pane: it mirrors the pale air
    kit_lib.material('M_Mist_Pane', (0.0, 0.0, 0.0), 1.0, emissive=(0.95, 0.56, 0.25))          # one with a lamp behind it
    pale, blue, small = (moves(kit_lib.material(f'M_Mist_Cloth_{n}', c, 0.95), HANGS) for n, c in (('Pale', (0.400, 0.390, 0.350)), ('Blue', (0.085, 0.120, 0.165)), ('Red', (0.270, 0.066, 0.040))))
    flies = moves(kit_lib.material('M_Mist_Flag', (0.290, 0.062, 0.034), 0.95), FLIES)
    swings = moves(kit_lib.material('M_Mist_Swing', (0.055, 0.075, 0.070), 0.45), SWINGS)
    pit = kit_lib.material('M_Mist_Trench_Pit', (0.004, 0.004, 0.005), 0.95)
    below = kit_lib.material('M_Mist_Trench_Glow', (0.0, 0.0, 0.0), 1.0, emissive=(3.2, 1.9, 0.85))             # a lamp down in a channel, seen between the bars
    bulb = moves(kit_lib.material('M_Mist_Swing_Glow', (0.0, 0.0, 0.0), 1.0, emissive=(17.0, 9.6, 4.2)), SWINGS)

    for name, shape, look, more in (
            ('Track', track(), metal, {}), ('Track_Shine', track_shine(), kit_lib.material('M_Mist_Rail', (0.36, 0.365, 0.37), 0.38, 1.0), {}), ('Turntable', turntable(), metal, {}), ('Wagon', wagon(), paint, {}), ('Drum', drum(), wood, {}), ('Drum_Cable', drum_cable(), cables, {}),
            ('Tarp', tarp(), sail, {}), ('Tarp_Ropes', tarp_ropes(), rope, {}), ('Pipes', pipes(), metal, {}), ('Cable_A', cable(3, 3, 30), cables, {}), ('Cable_B', cable(7, 4, 19), cables, {}),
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
            ('Trench', trench(), metal, {}), ('Trench_Pit', trench_pit(), pit, {}), ('Trench_Lids', trench(True), metal, {}), ('Trench_Glow', trench_glow(), below, {}), ('Covers', covers(), metal, {})):
        add(f'SM_Mist_{name}', shape, look, lod_scale=1.0, **more)
    add('SM_Mist_Puddle', Shape().lathe(0, 0, 0, [(100, 0), (66, 0), (33, 0), (0.1, 0)], 28, size=2000), puddle_material('M_Mist_Puddle'), lods=False)
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    settings = sms.get_lod_build_settings(meshes['SM_Mist_Puddle'], 0)
    settings.set_editor_property('distance_field_resolution_scale', 0.0)         # not part of the distance map that darkens edges
    settings.set_editor_property('bGenerateLightmapUVs', False)
    sms.set_lod_build_settings(meshes['SM_Mist_Puddle'], 0, settings)
    lib.save_loaded_asset(meshes['SM_Mist_Puddle'])
    RESULT = report(meshes)
