"""Builds the meshes of stratum 2, the works, in /Game/Stratum/Greybox: walls and iron for all of its places, and the moving things of place_weights.py.
Units are cm. Safe to run again. Needs build_textures.py and build_kit.py.

For every place of the works
  SM_Wall_Works_A, _B   panel of 10 x 10 m, faces +X, origin at the bottom center like SM_Wall_A. A: plates between beams. B: two deep fields with slats
  SM_Works_Rib          10 m of a wall beam. Origin at the wall, goes up, sticks out 162 along +X, 100 wide
  SM_Works_Rail         10 m of a toothed rail for something heavy. Origin at its foot plate, goes up, sticks out 40 along +X, 110 wide
  SM_Works_Lattice      10 m of a lattice mast, 140 x 140. Origin at the bottom center
  SM_Works_Bracket      holds a ledge: origin at the wall below the slab, 400 along +X, 440 down
  SM_Works_Ropes        10 m of six ropes, going up from the origin. Scale them along Z, but not beyond 15 m a piece, or the mist looks wrong on them
  SM_Works_Sheave       box with two rope wheels, hangs from a ceiling. Origin at its top, 260 tall. The ropes go through its middle

For the hall of counterweights. The origin of what carries the player is the middle of its deck
  SM_Works_Weight       deck 500 (X, the way one walks) x 800, posts of the gate at the sides, shoes for rails at y = +-440 to 470, body down to -580, ropes begin at z = 400
  SM_Works_Weight_Slant the same with a body that leans like a wall of 25 degrees behind +X, walked along Y. That wall is at x = 362 at the height of the deck,
                        the ropes begin at (190, 0, 110) and run parallel to it
  SM_Works_Cage         deck 960 x 960, walked along Y. Below it a frame with a sole at -2400, on which SM_Works_Load strikes. Ropes begin at z = 500, shoes at x = +-540
  SM_Works_Load         8 m wide, 9.5 m tall, origin in the middle below. Its own ropes end 850 above it, in the box below the deck of the cage
  SM_Works_Ring         hangs loosely around the cage and its masts: inside 1490 x 1010, beams 80 x 180. Origin in its middle
  SM_Works_Claw         jaw that holds the load, moves along +X. Origin at its teeth, 190 behind it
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
importlib.reload(kit_lib)   # an open editor would keep the old version
from kit_lib import Shape, existing, report, static_mesh

LEAN = 25.0                         # of the slanted wall, from upright
SIN, COS = math.sin(math.radians(LEAN)), math.cos(math.radians(LEAN))
concrete, metal = existing('M_Concrete'), existing('M_Metal')
meshes = {}


def add(name, shape, material=metal, collision=None, **more):
    meshes[name] = static_mesh(name, shape, material, collision, **more)


# --- Walls ------------------------------------------------------------------------------------------------

def wall_plates(seed):
    """Riveted plates between beams, every field a little different."""
    r = random.Random(seed)
    s = Shape(relief=True).box(-50, 0, 500, 100, 1000, 1000)
    for i, y in enumerate((-481, -243, 0, 243, 481)):
        s.box(17, y, 500, 34, 34 if i % 2 else 26, 998 - i, size=34, bevel=2.5)
        s.box(36, y, 500, 5, 58 if i % 2 else 36, 996 - i, size=20, bevel=1.5)
    for i, z in enumerate((19, 335, 662, 981)):
        s.box(12, 0, z, 24, 992 - 2 * i, 34, size=24, bevel=2.5)
    for i, y in enumerate((-362, -121, 121, 362)):
        for j, z in enumerate((177, 498, 822)):
            wide, tall = 196, 268
            for k in range(r.choice((1, 2, 2, 3))):         # plates riveted on top of each other
                w, h = r.uniform(0.45, 0.96) * wide, r.uniform(0.35, 0.96) * tall
                d = 3.5 + 2.6 * k + 0.17 * (3 * i + j)
                s.box(d / 2, y + r.uniform(-1, 1) * (wide - w) / 2, z + r.uniform(-1, 1) * (tall - h) / 2, d, w, h, size=d * 1.4, bevel=0.8)
            if (i + 2 * j + seed) % 4 == 0:                 # a cross that keeps the field stiff
                for side in (-1, 1):
                    s.box(12 + side, y, z, 9, 15, 318, roll=side * 36, size=15, bevel=1)
                s.box(17, y, z, 8, 46, 46, size=15, bevel=1)
            elif r.random() < 0.4:                          # a hatch, or a stub of a pipe
                a = y + r.uniform(-40, 40)
                s.box(10, a, z - 30, 20, 74, 96, size=20, bevel=2).box(21, a + 24, z - 30, 6, 6, 40, size=6)
    for z in (60, 296, 372, 624, 700, 944):                 # rivets along the beams
        for y in range(-450, 460, 60):
            s.box(1.5, y, z, 3.4, 5, 5, size=2.6)
    for i, y in enumerate((-300, 300, 322)):
        s.tube(30 + 3 * i, y, 500, 9 if i < 2 else 5, 994 - i, 12, size=16)
    return s


def wall_slats(seed):
    """Two deep fields with slats that hang at an angle, some are missing."""
    r = random.Random(seed)
    s = Shape(relief=True).box(-50, 0, 500, 100, 1000, 1000)
    for i, y in enumerate((-448, 0, 448)):
        s.box(20.5 + i * 0.4, y, 500, 41 + i * 0.8, 100 if i % 2 else 98, 998 - i, size=41, bevel=3)
        s.box(43, y, 500, 7, 52, 992 - i, size=20, bevel=1.5)
    for i, z in enumerate((44, 512, 962)):
        s.box(18 + i * 0.4, 0, z, 36 + i * 0.8, 994 - 2 * i, (84, 58, 70)[i], size=36, bevel=3)
    for side in (-1, 1):
        for low, high in ((92, 478), (546, 922)):
            gone = r.randrange(9) if r.random() < 0.75 else -1
            n = 9
            for k in range(n):
                z = low + (high - low) * (k + 0.5) / n
                if k == gone:
                    continue
                crooked = r.choice((0, 0, 0, 0, 1.6, -2.4))
                s.box(13, side * 224, z, 3, 340, 40, pitch=-38, size=14).box(6, side * (224 + 150), z - 4 + crooked, 12, 12, 26, size=8)
            s.box(27, side * 224 + r.uniform(-120, 120), (low + high) / 2, 8, 16, high - low + 6, size=14, bevel=1)
    for y in range(-440, 450, 80):
        for z in (30, 60, 512, 950, 974):
            s.box(38, y, z, 3.6, 6, 6, size=2.6)
    return s


wall_hull = Shape().box(-28, 0, 500, 146, 1000, 1000)
add('SM_Wall_Works_A', wall_plates(3), concrete, wall_hull)
add('SM_Wall_Works_B', wall_slats(5), concrete, wall_hull)


def rib():
    s = Shape().box(76, 0, 500, 152, 24, 999, size=60, bevel=1.5)
    s.box(155, 0, 500, 14, 92, 998, size=60, bevel=2).box(5, 0, 500, 10, 100, 997, size=20, bevel=1.5)
    for i in range(4):
        z = 125 + 250 * i
        s.box(78, 0, z, 142, 78, 12, bevel=1.5)
        for y in (-34, 34):
            if i < 3:
                s.box(140, y, z + 125, 26, 7, 236)
            s.box(163.5, y, z + 60, 3.5, 7, 7).box(163.5, y, z - 60, 3.5, 7, 7)
        s.box(11.5, 41, z, 4, 8, 8).box(11.5, -41, z, 4, 8, 8)
    return s, Shape().box(81, 0, 500, 162, 96, 1000)


shape, hull = rib()
add('SM_Works_Rib', shape, collision=hull)


def rail():
    s = Shape().box(3, 0, 500, 6, 110, 999, size=20).box(16, 0, 500, 22, 12, 998, size=20)
    s.box(33, 0, 500, 14, 34, 999, size=20, bevel=1.5)
    for i in range(20):                                     # teeth on both sides, the shoes hold on to them
        for y in (-23, 23):
            s.box(30, y, 25 + 50 * i, 12, 14, 24, size=9, bevel=1)
    for i in range(5):
        z = 100 + 200 * i
        s.box(13, 0, z, 16, 84, 9).box(8, -44, z + 60, 5, 9, 9).box(8, 44, z + 60, 5, 9, 9)
    return s


add('SM_Works_Rail', rail(), collision=Shape().box(20, 0, 500, 40, 110, 1000))


def lattice():
    s = Shape()
    for i, (x, y) in enumerate(((-61, -61), (61, -61), (61, 61), (-61, 61))):
        s.box(x, y, 500, 18, 18, 999 - i * 0.6, size=60, bevel=1.5)
    for i in range(5):
        z = 6 + 200 * i
        for side in (-1, 1):
            s.box(0, side * 61, z, 112, 10, 12, size=12)
            s.box(side * 61, 0, z, 10, 112, 12, size=12)
            up = 1 if i % 2 else -1
            s.box(0, side * 58, z + 100, 8, 5, 226, pitch=up * 31, size=12)
            s.box(side * 58, 0, z + 100, 5, 8, 226, roll=up * 31, size=12)
    return s


add('SM_Works_Lattice', lattice(), collision=Shape().box(0, 0, 500, 140, 140, 1000))


def bracket():
    s = Shape().box(200, 0, -17, 400, 40, 34, size=34, bevel=2)
    s.box(4, 0, -222, 14, 74, 436, size=20, bevel=1.5)
    long = math.hypot(350, 380)
    s.box(190, 0, -222, 26, 30, long, pitch=-math.degrees(math.atan2(350, 380)), size=30, bevel=2)
    s.box(392, 0, -18, 18, 62, 40, bevel=1.5)
    for x, z, w, h in ((48, -62, 78, 60), (330, -60, 90, 56), (34, -372, 48, 76)):       # plates in the corners
        s.box(x, 0, z, w, 9, h, bevel=1)
    for y in (-27, 27):
        for z in (-30, -90, -350, -410):
            s.box(13, y, z, 6, 9, 9)
    return s


add('SM_Works_Bracket', bracket())


def ropes():
    s = Shape()
    for i in range(6):
        x, y = -60 + 24 * i, 16 if i % 2 else -16
        s.path([(x, y, 250.0 * k) for k in range(5)], 3.4, 7, size=60)      # points in between, for the mist
    return s


add('SM_Works_Ropes', ropes())


def sheave():
    s = Shape().box(0, 0, -11, 330, 210, 22, bevel=2)
    for y in (-88, 88):
        s.box(0, y, -140, 300, 12, 238, bevel=2)
        s.box(0, y * 1.09, -148, 90, 10, 90, bevel=2)
        for x in (-128, 128):
            s.box(x, y * 1.08, -140, 18, 12, 236, bevel=1.5)
    for x in (-86, 86):                                     # two wheels that lead the ropes down between them
        s.tube(x, 0, -166, 82, 96, 24, roll=90)
        for y in (-52, 52):
            s.tube(x, y, -166, 96, 8, 24, roll=90)
        s.tube(x, 0, -166, 17, 206, 10, roll=90)
    for y in (-100, 100):
        for x in (-150, 150):
            s.box(x, y * 0.96, -28, 20, 8, 8)
    return s


add('SM_Works_Sheave', sheave())


# --- Weights ------------------------------------------------------------------------------------------------

def gate(s, hull, half, tall, top_z, rail_x):
    """Posts at y = +-half with a beam that carries the ropes, and the railings beside the way, which goes along X."""
    for i, y in enumerate((-half + 14, half - 14)):
        s.box(0, y, tall / 2, 62, 26, tall, size=60, bevel=2.5)
        hull.box(0, y, tall / 2, 62, 26, tall)
        for side in (-1, 1):
            s.box(side * 62, y, 66, 9, 12, 168, pitch=side * 30)
            out = math.copysign(half - 6, y)
            for k, z in enumerate((38, 74, 110)):
                s.box(side * (31 + rail_x) / 2, out, z, rail_x - 31, 5, 5, size=20)
            s.box(side * (rail_x - 4), out, 55, 6, 6.4, 110, size=20)
            hull.box(side * (31 + rail_x) / 2, out, 55, rail_x - 31, 10, 110)
    s.box(0, 0, tall + 24, 76, 2 * half, 48, size=60, bevel=3)
    hull.box(0, 0, tall + 24, 76, 2 * half, 48)
    s.box(0, 0, top_z - 14, 214, 104, 40, size=40, bevel=3)
    for i in range(6):
        s.tube(-60 + 24 * i, 16 if i % 2 else -16, top_z + 18, 8, 44, 8)


def weight(seed):
    r = random.Random(seed)
    s, hull = Shape(), Shape().box(0, 0, -290, 500, 800, 580)
    s.box(0, 0, -10, 500, 800, 20, size=60, bevel=2.5)
    for y in range(-360, 361, 40):                          # ridges, across the way
        s.box(0, y, 0.6, 470, 4, 1.4, size=1.4)
    z = -26
    while z > -560:                                         # cast slabs, none exactly like the next
        inset = r.choice((0, 0, 5, 12))
        s.box(r.uniform(-3, 3), r.uniform(-4, 4), z - 43, 480 - 2 * inset, 776 - 2 * inset, 86, size=60, bevel=3)
        z -= 92
    s.box(0, 0, -300, 430, 720, 540)
    for x in (-1, 1):
        for y in (-1, 0, 1):                                # straps around them, with rivets
            s.box(x * 243, y * 250, -297, 13, 46, 566 - 4 * abs(y), size=20, bevel=1.5)
            for k in (-90, -290, -490):
                s.box(x * 251, y * 250, k, 6, 20, 20)
            for k in range(9):
                for side in (-14, 14):
                    s.box(x * 250.5, y * 250 + side, -60 - 58 * k, 5, 7, 7, size=5, bevel=1.2)
        for k in range(16):                                 # and along the edge of the deck
            s.box(x * 251, -360 + 48 * k, -11, 5, 7, 7, size=5, bevel=1.2)
    for y in (-1, 1):
        for z in (-110, -470):                              # shoes around the rail, whose head is at 455 to 470
            s.box(0, y * 418, z, 120, 46, 120, size=60, bevel=2.5)
            for x in (-44, 44):
                s.box(x, y * 454, z, 22, 40, 90, size=40, bevel=1.5)
    gate(s, hull, 400, 330, 400, 250)
    return s, hull


shape, hull = weight(4)
add('SM_Works_Weight', shape, collision=hull, lod_scale=1)


def slant():
    """In the frame of the wall: `up` along it, `out` away from it. The back of the body is 97 in front of the wall."""
    s, hull = Shape(), Shape()
    s.box(0, 0, -14, 500, 800, 28, size=60, bevel=2.5)
    hull.box(0, 0, -30, 500, 800, 60)
    for x in range(-220, 221, 40):
        s.box(x, 0, 0.6, 4, 770, 1.4, size=1.4)
    s.box(-5, 0, -72, 330, 740, 92, size=60, bevel=2).box(80, 0, -150, 160, 740, 120, size=60, bevel=2)     # wedge between deck and body

    def at(up, out):
        return 255 + up * SIN - out * COS, up * COS + out * SIN

    r = random.Random(9)
    for k in range(7):
        inset = r.choice((0, 0, 6, 12))
        x, z = at(-250 - 96 * k, 190)
        s.box(x, r.uniform(-4, 4), z, 376 - 2 * inset, 776 - 2 * inset, 90, pitch=-LEAN, size=60, bevel=3)
    x, z = at(-540, 190)
    s.box(x, 0, z, 320, 720, 640, pitch=-LEAN)
    hull.box(x, 0, z, 380, 780, 680, pitch=-LEAN)
    for y in (-250, 250):
        x, z = at(-540, 382)
        s.box(x, y, z, 13, 46, 676, pitch=-LEAN, size=20, bevel=1.5)
        for up in (-300, -790):                             # shoes on the rails below
            x, z = at(up, -10)
            for side in (-44, 44):
                s.box(x, y + side, z, 28, 22, 100, pitch=-LEAN, size=40, bevel=1.5)
    # The way goes along Y: a railing on the open side, the yoke for the ropes at the back
    for z in (38, 74, 110):
        s.box(-244, 0, z, 5, 560, 5, size=20)
    for y in (-278, -93, 93, 278):
        s.box(-244, y, 55, 6, 6, 110, size=20)
    hull.box(-244, 0, 55, 10, 560, 110)
    s.box(188, 0, 50, 128, 220, 100, size=60, bevel=3).box(186, 0, 6, 124, 330, 12, bevel=2)
    hull.box(188, 0, 50, 128, 220, 100)
    s.box(181, 0, 104, 146, 232, 14, size=60, bevel=2)          # the sleeves lean and the block does not: all of them end in this plate
    for i in range(6):
        across = -60 + 24 * i
        s.tube(190 + across * COS, 16 if i % 2 else -16, 110 - across * SIN, 8, 70, 8, pitch=-LEAN)
    return s, hull


shape, hull = slant()
add('SM_Works_Weight_Slant', shape, collision=hull, lod_scale=1)


# --- What covers a button without power -------------------------------------------------------------------------

def cover_box():
    """A hood over a button, origin and direction as SM_Button_Works. Closed on five sides, so that no finger gets behind it. It slides down along SM_Works_Cover_Rails"""
    s = Shape().box(16.2, 0, 2, 2.4, 36, 46, size=30, bevel=0.8)
    for y in (-16.9, 16.9):
        s.box(8.4, y, 2, 14.4, 2.2, 45.4, size=14, bevel=0.5)
    for z in (-20, 24):
        s.box(8.4, 0, z, 14.4, 32, 2.0, size=14, bevel=0.5)
    s.box(18, 0, 17, 1.6, 24, 3, size=6, bevel=0.5).box(18, 0, -13, 1.6, 24, 3, size=6, bevel=0.5)              # two ribs. No grip, or one would pull at it
    for y in (-14.6, 14.6):
        for z in (-16, 2, 20):
            s.tube(17.8, y, z, 1.1, 1.0, 6, pitch=90, size=2)
    return s, Shape().box(8.6, 0, 2, 17.6, 36, 46)


def cover_rails():
    s = Shape().box(-0.6, 0, -21, 2.2, 45, 98, size=30, bevel=0.6)
    for y in (-20.4, 20.4):
        s.box(3.6, y, -21, 7, 2.4, 97, size=8, bevel=0.5).box(6.2, y * 0.955, -21, 1.8, 4.2, 96.4, size=5)
    for z in (-68.5, 27):
        s.box(3.4, 0, z, 6.6, 42, 2.4, size=8, bevel=0.5)
    return s, Shape().box(1.5, 0, -21, 6, 45, 98)


for name, (shape, hull) in (('SM_Works_Cover', cover_box()), ('SM_Works_Cover_Rails', cover_rails())):
    add(name, shape, collision=hull, lod_scale=1)


# --- The one that strikes ----------------------------------------------------------------------------------------

def cage():
    s, hull = Shape(), Shape()
    s.box(0, 0, -12, 960, 960, 24, size=60, bevel=3)
    hull.box(0, 0, -30, 960, 960, 60)
    for y in range(-440, 441, 40):
        s.box(0, y, 0.6, 900, 4, 1.4, size=1.4)
    for y in (-400, 0, 400):
        s.box(0, y, -41, 940, 40, 40, size=40, bevel=2)
    for i, (x, y) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):       # the frame down to the sole
        s.box(x * 455, y * 455, -1212, 48, 48, 2376 - i, size=60, bevel=3)
        hull.box(x * 455, y * 455, -1212, 48, 48, 2376)
        s.box(x * 455, y * 425, -2330, 40, 46, 130, bevel=2)
    for i, z in enumerate((-760, -1560)):
        for side in (-1, 1):
            s.box(0, side * 458, z, 870, 30, 56 + 4 * i, size=56, bevel=2.5)
            s.box(side * 458, 0, z, 30, 870, 60 + 4 * i, size=56, bevel=2.5)
    for side in (-1, 1):                                                    # crosses at the closed sides
        for z0, z1 in ((-60, -760), (-760, -1560), (-1560, -2380)):
            tall = z0 - z1
            for turn in (-1, 1):
                s.box(side * (456 + 4 * turn), 0, (z0 + z1) / 2, 7, 22, math.hypot(870, tall) - 30, roll=turn * math.degrees(math.atan2(870, tall)), size=22)
    # The sole: what the load strikes. Thick plates, worn at the edge
    s.box(0, 0, -2430, 960, 960, 60, size=60, bevel=5).box(0, 0, -2604, 940, 940, 56, size=60, bevel=5)
    for x in (-390, -195, 0, 195, 390):                                     # it stands on coils, one looks through between them
        for y in (-390, -195, 0, 195, 390):
            if abs(x) == 390 or abs(y) == 390:
                s.tube(x, y, -2518, 24, 118, 12, size=60)
                for k in range(4):
                    s.tube(x, y, -2470 - 32 * k, 52, 15, 14, size=15, pitch=7)
    s.box(0, 0, -2518, 560, 560, 118, size=60, bevel=3)
    for x in range(-440, 441, 80):                                          # bolts around the edge
        for side in (-1, 1):
            s.box(x, side * 482, -2430, 10, 26, 26, yaw=90, size=9, bevel=3).box(side * 482, x, -2430, 10, 26, 26, size=9, bevel=3)
    hull.box(0, 0, -2516, 960, 960, 232)
    for x in (-300, 0, 300):
        s.box(x, 0, -2640, 60, 860, 24, bevel=2)
    # Winch box below the deck, it swallows the ropes of the load
    s.box(0, 0, -380, 420, 300, 640, size=60, bevel=3)
    hull.box(0, 0, -380, 420, 300, 640)
    for z in (-200, -420, -640):
        s.box(0, 0, z, 440, 316, 18, size=18, bevel=2)
    s.box(0, 0, -706, 200, 120, 20, bevel=2)
    for side in (-1, 1):
        s.tube(side * 226, 0, -330, 90, 34, 20, pitch=90)
        for z in (-340, -1300, -2300):                                      # shoes around the rail, whose head is at 535 to 570
            s.box(side * 496, 0, z, 60, 150, 150, size=60, bevel=3)
            for y in (-46, 46):
                s.box(side * 545, y, z, 46, 24, 120, size=40, bevel=2)
        # The gate on the deck
        s.box(side * 455, 0, 210, 46, 70, 420, size=60, bevel=3)
        hull.box(side * 455, 0, 210, 46, 70, 420)
        for turn in (-1, 1):
            s.box(side * 455, turn * 78, 78, 14, 12, 196, roll=-turn * 30)
            for z in (38, 74, 110):
                s.box(side * 473, turn * 255, z, 5, 440, 5, size=20)
            for y in (180, 325, 470):
                s.box(side * 473, turn * y, 55, 6, 6, 110, size=20)
            hull.box(side * 473, turn * 255, 55, 10, 440, 110)
    s.box(0, 0, 446, 956, 86, 56, size=60, bevel=3)
    hull.box(0, 0, 446, 956, 86, 56)
    s.box(0, 0, 486, 240, 120, 40, size=40, bevel=3)
    for i in range(6):
        s.tube(-60 + 24 * i, 16 if i % 2 else -16, 516, 9, 44, 8)
    return s, hull


shape, hull = cage()
add('SM_Works_Cage', shape, collision=hull, lod_scale=1)


def load():
    r = random.Random(12)
    s = Shape().box(0, 0, 42, 800, 700, 84, size=60, bevel=6)
    s.box(0, 0, 510, 720, 620, 860)
    z = 90
    while z < 850:
        inset = r.choice((0, 4, 4, 14, 22))
        s.box(r.uniform(-4, 4), r.uniform(-4, 4), z + 52, 780 - 2 * inset, 676 - 2 * inset, 104, size=60, bevel=5)
        z += 111
    s.box(0, 0, 915, 640, 540, 60, size=60, bevel=4)
    for y in (-1, 1):
        for x in (-250, 250):
            s.box(x, y * 339, 470, 60, 16, 860, size=20, bevel=2)           # toothed bars, the claws bite into them
            for k in range(16):
                s.box(x, y * 346, 80 + 52 * k, 44, 8, 22, size=9)
        for x in range(-330, 331, 60):                      # rivets, two rows below and one above
            for k in (24, 62, 884):
                s.box(x, y * (351 if k < 80 else 312), k, 6, 10, 10, size=6, bevel=1.6)
    for x in (-1, 1):
        s.box(x * 392, 0, 470, 14, 90, 858, size=20, bevel=2)
        for y in (-215, 215):                               # a strap on both sides of it, riveted as well: this side is seen from the window of the gallery
            s.box(x * 389, y, 470, 16, 64, 852, size=20, bevel=2)
            for k in range(14):
                for side in (-20, 20):
                    s.box(x * 398, y + side, 80 + 60 * k, 6, 10, 10, size=6, bevel=1.6)
        for y in range(-300, 301, 60):
            s.box(x * 401, y, 42, 6, 11, 11, size=6, bevel=1.6)
    s.box(0, 0, 930, 200, 120, 40, bevel=3)
    for i in range(6):
        s.tube(-60 + 24 * i, 16 if i % 2 else -16, 1370, 3.6, 860, 7, size=20)
    return s


add('SM_Works_Load', load(), collision=Shape().box(0, 0, 475, 790, 690, 950), lod_scale=1)


def ring():
    s, hull = Shape(), Shape()
    for y in (-1, 1):
        s.box(0, y * 545, 0, 1650, 80, 180, size=60, bevel=3)
        hull.box(0, y * 545, 0, 1650, 80, 180)
        for z in (-82, 82):
            s.box(0, y * 545, z, 1656, 94, 14, size=14, bevel=1.5)
        for x in range(-720, 721, 180):
            s.box(x, y * 545, 0, 16, 92, 150, size=12, bevel=1.5)
        for x in range(-630, 631, 180):                                     # links that hang down and rattle
            for k in range(4):
                turned = k % 2
                s.box(x, y * 545, -106 - 26 * k, 3 if turned else 15, 15 if turned else 3, 32, size=9)
    for x in (-1, 1):
        s.box(x * 785, 0, 0, 80, 1010, 178, size=60, bevel=3)
        hull.box(x * 785, 0, 0, 80, 1010, 178)
        for z in (-81, 81):
            s.box(x * 785, 0, z, 94, 1006, 14, size=14, bevel=1.5)
    for x in (-752, 752):
        for y in (-545, 545):
            s.box(x, y, 104, 60, 24, 40, bevel=2)                           # eyes for the rods
    return s, hull


shape, hull = ring()
add('SM_Works_Ring', shape, collision=hull, lod_scale=1)


def claw():
    s = Shape().box(-34, 0, 0, 40, 180, 170, size=60, bevel=3)
    for i in range(3):
        s.box(-9, 0, -56 + 56 * i, 18, 150, 26, size=18, bevel=3)
    for y in (-52, 52):
        s.box(-120, y, 0, 140, 40, 60, size=40, bevel=2.5)
    s.tube(-120, 0, 0, 24, 140, 14, pitch=90)
    return s


add('SM_Works_Claw', claw(), lod_scale=1)
RESULT = report(meshes)
