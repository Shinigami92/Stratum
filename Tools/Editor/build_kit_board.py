"""Meshes that only the hall of the leaning walls uses (place_board.py). Units are cm. Safe to run again. Run build_kit.py first.

  SM_Board_Panel      10 x 10 m of a leaning wall, faces +X, origin at the bottom center like SM_Wall_A. Sticks out 45
  SM_Board_Prop       buttress from wall to wall and a way across, 2252 long. Origin where its walking line meets the lower wall, runs along +X, 0 is the
                      walking surface. The deck, 300 wide, goes from x 200 to 1960. Beyond it only the girder goes on, 130 wide
  SM_Board_Cable      10 m of a cable as thick as a person, along +X, radius 60. Between its sleeves are dark slits
  SM_Board_Glow       the light in these slits, the same origin. Lies 1 cm above the dark ones
  SM_Board_Clamp      drum that holds the cable or hides a bend. Origin at the middle of the cable, upright, radius 92, 220 tall
  SM_Board_Insulator  stack of discs, origin at its foot, 160 tall
  SM_Board_Plate      the switch frame, 830 wide and 430 tall. Origin on the floor, front at +X. Tracks at y -280 (bridge), 0 (lift) and 280 (gate, no handle)
  SM_Board_Slide      carriage in a track with room for a lever. Origin in the middle of its front, 60 x 84, wheels behind it
  SM_Board_Bar        cover that comes down over a lever. Origin at the wall behind it, reaches 62 out, 72 wide, 96 tall
  SM_Board_Bob        the plumb bob, 800 tall, radius 170. Origin at its tip
  SM_Board_Gate       right half (+X) of a round gate, radius 312, cut off 235 below the middle. Origin in the middle of the circle, its plane is X and Z
  SM_Board_Bridge     300 wide, from x -2210 to 0. Origin at its tip, 0 is the walking surface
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

concrete, metal, deck, paint, glow = existing('M_Concrete'), existing('M_Metal'), existing('M_Deck'), existing('M_Door'), existing('M_Light_Warm')
PROP = 2252.0                       # from wall to wall
DECK_FROM, DECK_TO = 200.0, 1960.0  # what one walks on
SLEEVE = 125.0                      # sleeves and gaps of the cable
BRIDGE = 2210.0
TRACKS = (-280, 0, 280)
GATE_R, GATE_CUT = 312.0, -235.0
meshes = {}


def add(name, shape, material=metal, collision=None, **more):
    meshes[name] = static_mesh(name, shape, material, collision, **more)


# --- The hall ---------------------------------------------------------------------------------------------

def panel(seed):
    """Heavy courses, held by anchor plates: something pulls at this wall."""
    r = random.Random(seed)
    s = Shape(relief=True).box(-50, 0, 500, 100, 1000, 1000)
    for i, z in enumerate((31, 344, 661, 972)):         # courses, the lower edge sticks out most
        s.box(16 + 0.4 * i, 0, z, 32 + 0.8 * i, 998 - 2 * i, 56 if i % 2 else 48, size=32, bevel=3.5)
        s.box(24, 0, z - 34, 48, 990 - i, 12, size=16, bevel=2)
    for i, y in enumerate((-470, -157, 157, 470)):
        s.box(13, y, 500, 26, 52, 992 - 2 * i, size=26, bevel=3)
    for i, y in enumerate((-313, 0, 313)):
        for j, z in enumerate((186, 502, 816)):
            for k in range(r.choice((1, 1, 2))):        # slabs cast one after another, none like the other
                w, h, d = r.uniform(0.5, 0.95) * 250, r.uniform(0.5, 0.95) * 240, 4.5 + 3.1 * k + 0.3 * (3 * i + j)
                s.box(d / 2, y + r.uniform(-1, 1) * (250 - w) / 2, z + r.uniform(-1, 1) * (240 - h) / 2, d, w, h, size=d * 1.5, bevel=1)
            if (i + j) % 2 == 0:                        # head of an anchor that goes deep into the wall
                a, b = y + r.uniform(-30, 30), z + r.uniform(-20, 20)
                s.box(14, a, b, 28, 96, 96, size=28, bevel=3).tube(33, a, b, 24, 14, 12, pitch=90, size=20).tube(39, a, b, 9, 11, 8, pitch=90, size=8)
            elif r.random() < 0.5:                      # a slot where water comes out, and the trail of it
                s.box(8, y, z + 60, 16, 130, 14, size=14, bevel=1).box(2.4, y + 20, z - 30, 4.8, 34, 160, size=4)
    for y in (-392, 236):
        s.tube(24, y, 500, 7, 990, 10, size=14)
    return s


wall_hull = Shape().box(-28, 0, 500, 146, 1000, 1000)
add('SM_Board_Panel', panel(11), concrete, wall_hull)


def prop():
    s, c = Shape(), Shape()
    # The deck first, it always stays
    middle, length = (DECK_FROM + DECK_TO) / 2, DECK_TO - DECK_FROM
    s.box(middle, 0, -6, length, 300, 12, size=300)
    s.box(PROP / 2, 0, -14, PROP + 60, 130, 24, size=130, bevel=2).box(PROP / 2, 0, -70, PROP + 60, 44, 92, size=130)
    s.box(PROP / 2, 0, -122, PROP + 60, 150, 16, size=130, bevel=2)
    c.box(middle, 0, -15, length, 300, 30).box(PROP / 2, 0, -66, PROP + 60, 130, 128)
    n = 21
    for i in range(n):                                  # stiffeners, and cleats for the feet
        x = 40 + (PROP - 80) * i / (n - 1)
        s.box(x, 0, -70, 9, 120, 90, size=30)
    for i in range(44):
        s.box(DECK_FROM + 22 + (length - 44) * i / 43, 0, 0.6, 7, 246, 1.8, size=5)
    for y in (-141, 141):                               # low kerbs, one can still fall
        s.box(1085, y, 8, 1500, 16, 22, size=16, bevel=2).box(middle, y, -20, length - 4, 12, 26, size=16)
        c.box(1085, y, 8, 1500, 16, 24)
        for i in range(9):
            x = 260 + 205 * i
            s.box(x, y * 0.76, -36, 12, 70, 12, roll=-34 if y > 0 else 34, size=12)
    for x, side in ((14, 1), (PROP - 14, -1)):          # the feet against the walls
        s.box(x, 0, -66, 28, 262, 262, size=130, bevel=4).box(x + side * 21, 0, -66, 14, 196, 196, size=20, bevel=2)
        c.box(x, 0, -66, 28, 262, 262)
        for y in (-108, 108):
            for z in (-174, 42):
                s.tube(x + side * 17, y, z, 12, 12, 8, pitch=90, size=10)
    return s, c


shape, hull = prop()
add('SM_Board_Prop', shape, collision=hull)

# The only thing in the hall that hangs straight
bob = Shape().lathe(0, 0, 0, [(1.5, 0), (9, 16), (34, 88), (37, 90), (37, 104), (40, 106), (96, 268), (100, 270), (100, 292), (104, 296), (146, 452), (164, 548), (170, 610)], 40, size=340)
bob.lathe(0, 0, 0, [(162, 610), (170, 610), (176, 616), (176, 636), (166, 642), (166, 700), (150, 722), (74, 742), (62, 752), (62, 776), (30, 792), (4, 796)], 40, size=340)
for k in range(12):
    a = math.tau * k / 12
    bob.box(171 * math.cos(a), 171 * math.sin(a), 671, 16, 26, 40, yaw=math.degrees(a), size=16, bevel=2)
bob.path([(24 * math.cos(math.pi * k / 8), 0, 790 + 26 * math.sin(math.pi * k / 8)) for k in range(9)], 5, 8, size=20)
add('SM_Board_Bob', bob, paint, Shape().lathe(0, 0, 0, [(1.5, 0), (40, 106), (104, 296), (170, 610), (170, 700), (62, 776), (2, 790)], 14))


# --- The cable --------------------------------------------------------------------------------------------

def around(s, length, high, out, size):
    """Six strips in every gap between the sleeves."""
    for i in range(4):
        for k in range(6):
            a = math.tau * (k + 0.5) / 6
            s.box(SLEEVE * (1.5 + 2 * i), out * math.cos(a), out * math.sin(a), length, high, 8, roll=90 - math.degrees(a), size=size)
    return s


cable = Shape().tube(500, 0, 0, 47, 1000, 20, pitch=90, size=120)
for i in range(4):
    x = SLEEVE * (0.5 + 2 * i)
    cable.tube(x, 0, 0, 60, SLEEVE - 14, 20, pitch=90, size=26)
    for side in (-1, 1):
        cable.tube(x + side * (SLEEVE / 2 - 5), 0, 0, 57, 10, 20, pitch=90, size=16)
    cable.box(x, 0, 62, 34, 20, 9, size=9, bevel=1)
around(cable, 116, 15, 46.5, 7)
add('SM_Board_Cable', cable, collision=Shape().tube(500, 0, 0, 60, 1000, 12, pitch=90))
add('SM_Board_Glow', around(Shape(), 108, 8, 48.2, 60), glow)

clamp = Shape().lathe(0, 0, 0, [(20, -84), (92, -84), (92, -66), (84, -62), (84, 62), (92, 66), (92, 84), (20, 84)], 24, size=120)
clamp.box(0, 0, 0, 44, 190, 118, size=20, bevel=3).tube(0, 0, 97, 26, 26, 12, size=26).tube(0, 0, -97, 26, 26, 12, size=26)
for k in range(8):
    a = math.tau * (k + 0.5) / 8
    for z in (-86, 86):
        clamp.tube(76 * math.cos(a), 76 * math.sin(a), z, 7, 7, 6, size=7)
add('SM_Board_Clamp', clamp, collision=Shape().tube(0, 0, 0, 90, 200, 12))

stack = [(22, 0), (30, 0), (30, 12), (20, 16)]
for i in range(5):
    z = 16 + 26 * i
    stack += [(18, z + 4), (45 - 2 * i, z + 8), (45 - 2 * i, z + 12), (20, z + 24)]
insulator = Shape().lathe(0, 0, 0, stack + [(16, 148), (16, 160), (1, 160)], 22, size=90)
add('SM_Board_Insulator', insulator, paint, Shape().tube(0, 0, 80, 34, 160, 10))


# --- The switch plate -------------------------------------------------------------------------------------

def plate():
    """An open frame, so that one sees through it what the handles do. Little pictures above the tracks: a bridge, a lift, a gate."""
    s, c = Shape(), Shape()
    s.box(-6, 0, 388, 66, 830, 84, size=80, bevel=4)                                    # the box with the wheels of the chain
    c.box(-6, 0, 388, 66, 830, 84)
    s.box(-6, 0, 11, 60, 824, 22, size=22, bevel=2)
    c.box(-6, 0, 11, 60, 824, 22)
    for y in (-400, 400):
        s.box(-6, y, 190, 44, 30, 360, size=40, bevel=3).box(-34, y, 120, 26, 18, 240, size=20, bevel=2)
        c.box(-6, y, 190, 44, 30, 360)
    for y in TRACKS:
        for side in (-1, 1):
            s.box(-14, y + side * 39, 184, 16, 9, 330, size=16, bevel=1).box(-24, y + side * 31, 184, 4, 9, 326, size=12)
            c.box(-14, y + side * 39, 184, 16, 10, 330)
        for z in (62, 212, 322):
            s.box(-27, y, z, 8, 96, 14, size=12)
        s.box(30, y, 388, 8, 112, 66, size=12, bevel=2)
    for z in (62, 322):                                                                 # what ties the tracks to the frame
        s.box(-30, 0, z + 0.4, 9, 800, 10, size=12)
    # The third track has a plate with an empty socket instead of a handle
    s.box(-10, 280, 125, 10, 62, 84, size=20, bevel=1.5).tube(-4, 280, 125, 17, 6, 16, pitch=90, size=8).tube(-2.5, 280, 125, 10, 5, 12, pitch=90, size=5)
    c.box(-12, 280, 125, 14, 62, 84)
    x = 37                                                                              # the pictures
    s.box(x, -318, 380, 6, 20, 30, size=6).box(x, -242, 380, 6, 20, 30, size=6).box(x, -280, 397, 6, 100, 5, size=5)
    s.box(x, -17, 388, 6, 4, 52, size=5).box(x, 17, 388, 6, 4, 52, size=5).box(x, 0, 377, 6, 22, 16, size=6).box(x, 0, 408, 6, 11, 4, size=5)
    s.path([(x, 280 + 22 * math.cos(math.tau * k / 20), 388 + 22 * math.sin(math.tau * k / 20)) for k in range(21)], 3, 6, size=6).box(x, 280, 388, 5, 4, 40, size=5)
    for y in TRACKS:                                                                    # sockets on the back, where the cables go in
        s.tube(-52, y, 388, 40, 40, 20, pitch=90, size=40)
    return s, c


shape, hull = plate()
add('SM_Board_Plate', shape, collision=hull, lod_scale=1.0)

slide = Shape().box(-4, 0, 0, 8, 58, 84, size=30, bevel=1.5).box(-13, 0, 0, 10, 46, 60, size=12)
for y in (-26, 26):
    for z in (-30, 30):
        slide.tube(-13, y, z, 6, 8, 12, roll=90, size=8)
slide.box(-4, 0, 47, 7, 16, 14, size=8, bevel=1).tube(-4, 0, 54, 6, 7, 10, pitch=90, size=8)
for y in (-21, 21):
    for z in (-34, 34):
        slide.tube(0.6, y, z, 3, 2, 6, pitch=90, size=2.5)
add('SM_Board_Slide', slide, collision=Shape().box(-7, 0, 0, 14, 58, 84), lod_scale=1.0)

bar = Shape().box(59, 0, 0, 6, 72, 96, size=60, bevel=1.5)
for y in (-33, 33):
    bar.box(29, y, 0, 58, 6, 95, size=30, bevel=1)
bar.box(29, 0, 45.5, 57, 62, 5, size=30).box(29, 0, -45.5, 57, 62, 5, size=30)
for z in (-28, 28):                                     # two heavy bands, and a wedge that holds it down
    bar.box(63.5, 0, z, 4, 76, 12, size=8, bevel=1)
    for y in (-37, 37):
        bar.box(30, y, z, 62, 3, 12, size=5)
bar.box(66, 0, 0, 7, 13, 36, size=8, bevel=1.5)
add('SM_Board_Bar', bar, paint, Shape().box(32, 0, 0, 62, 72, 96), lod_scale=1.0)


# --- What moves -------------------------------------------------------------------------------------------

def gate():
    """Upright staves, a rim along the circle, and one spoke of the wheel in its middle."""
    s = Shape()
    n = 10
    for i in range(n):
        a, b = GATE_R * i / n, GATE_R * (i + 1) / n
        high = math.sqrt(GATE_R * GATE_R - a * a)
        low = max(-high, GATE_CUT + 0.4 * (i % 2))
        s.box((a + b) / 2, 0, (high + low) / 2, b - a - 0.8, 26 + 2 * (i % 2), high - low, size=60, bevel=1.5)
    for side in (-1, 1):
        points = [(262 * math.cos(t), side * 15, 262 * math.sin(t)) for t in (math.radians(-60 + 7.5 * k) for k in range(21))]
        s.path(points, 7, 8, size=14)
        for z in (-190, -92, 92, 190):                  # bands
            reach = math.sqrt(GATE_R * GATE_R - z * z) - 8
            s.box(reach / 2 + 2, side * 15, z, reach - 4, 8, 22, size=10, bevel=1)
        for k in range(-2, 3):                          # rays, they meet those of the other half
            t = math.radians(36 * k)
            if abs(k) < 2:
                s.box(118 * math.cos(t) + 6, side * 14.5, 118 * math.sin(t), 190, 8, 18, pitch=36 * k, size=10, bevel=1)
        s.box(26, side * 17, 0, 48, 12, 96, size=20, bevel=2)
    for i in range(7):                                  # teeth in the seam
        s.box(0, 0, -200 + 74 * i, 10, 22, 34, size=8, bevel=1)
    return s


add('SM_Board_Gate', gate(), collision=Shape().box(156, 0, (GATE_R + GATE_CUT) / 2, GATE_R, 34, GATE_R - GATE_CUT))


def bridge():
    s, c = Shape(), Shape()
    s.box(-BRIDGE / 2, 0, -6, BRIDGE, 300, 12, size=300)
    c.box(-BRIDGE / 2, 0, -20, BRIDGE, 300, 40)
    for y in (-128, 128):
        s.box(-BRIDGE / 2, y, -34, BRIDGE - 6, 18, 48, size=40, bevel=1.5).box(-BRIDGE / 2, y, -60, BRIDGE - 8, 34, 6, size=16)
        s.box(-BRIDGE / 2, y, -13, BRIDGE - 10, 7, 9, size=7)
    s.box(-BRIDGE / 2, 0, -28, BRIDGE - 12, 10, 34, size=20)
    n = 22
    for i in range(n):
        x = -30 - (BRIDGE - 60) * i / (n - 1)
        s.box(x, 0, -30, 12, 262, 36, size=20)
        s.box(x - 50, 0, 0.5, 6, 270, 1.6, size=4)
        for side in (-1, 1):
            s.box(x - 25, side * 141, 0.4, 26, 12, 1.4, size=5)
    s.box(-7, 0, -14, 14, 296, 26, size=20, bevel=2)    # the lip that comes to rest on the other side
    for y in (-96, 96):
        s.box(-30, y, -30, 60, 20, 34, size=20, bevel=3)
    return s, c


shape, hull = bridge()
add('SM_Board_Bridge', shape, deck, hull, meters=True, lod_scale=1.0)
RESULT = report(meshes)
