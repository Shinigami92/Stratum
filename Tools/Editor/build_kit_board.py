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
  SM_Board_Bar        cover that comes down over a lever. Origin at the wall behind it, reaches 66 out, 72 wide, 96 tall
  SM_Board_Cover_Rods what carries it from above, with shoes on the outside of its tracks. SM_Board_Cover_Arm: for the one that comes from the side (-Y). Both have the origin of the cover
  SM_Board_Bob        the plumb bob, 800 tall, radius 170. Origin at its tip
  SM_Board_Scale, _Marks, _Marks_Old, _Gauge, _Pot, _Pot_Paint, _Rule
                      the place where somebody measures how far the hall has leaned over. All with the origin on the floor below the tip, the older marks are at +Y
  SM_Board_Load_Iron, _Lit
                      ribs, pipes and rungs, and the lit windows of the block behind the window. For SM_Mega_A with the scale (0.9, 2.7, 1.5) and the same origin
  SM_Board_Gate       right half (+X) of a round gate, radius 312, cut off 235 below the middle. Origin in the middle of the circle, its plane is X and Z
  SM_Board_Bridge     300 wide, from x -2210 to 0. Origin at its tip, 0 is the walking surface
  SM_Board_Base       340 of the base along the foot of a wall, along X, its front at +Y. Origin on the floor where the wall begins, reaches 62 out, 31 tall. _End_L, _End_R: its ends towards
                      -X and +X, 48 long, the origin is where they touch the last piece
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
from kit_lib import Shape, cross, existing, material, report, static_mesh, sub, unit
from round_lib import Hull, Line, Round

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

# The floor cuts through courses, anchors and beams of these panels in the middle. This stands in front of all of it. Its front leans back, so that it gets the light from above
BASE, BASE_OUT, TOE, BROW, BASE_HIGH, BASE_END = 340.0, 62.0, 8.0, (36.0, 27.0), 31.0, 48.0
OUTLINE = [(-36, -3), (BASE_OUT, -3), (BASE_OUT, TOE), BROW, (-36, BASE_HIGH)]


def solid(shape, points, faces):
    """A body with flat faces out of its corners."""
    middle = [sum(p[k] for p in points) / len(points) for k in range(3)]

    def build(out, error):
        for face in faces:
            corners = [points[i] for i in face]
            n = unit(cross(sub(corners[1], corners[0]), sub(corners[2], corners[0])))
            away = sub(corners[0], middle)
            n = n if sum(a * b for a, b in zip(n, away)) > 0 else tuple(-v for v in n)
            out.face(corners, [n] * len(corners))
    return shape.part(30.0, build)


base, base_hull = Round(), Hull()
for i in range(2):                          # two lengths, with a joint
    base.loft(Line((-BASE / 2 + BASE / 2 * i + 0.5, 0, 0), (BASE / 2 * i - 0.5, 0, 0)).stations(), OUTLINE, bevel=1.4, skip=(0, 4), size=60)
base_hull.loft(Line((-BASE / 2, 0, 0), (BASE / 2, 0, 0)).stations(), OUTLINE)
slope = math.degrees(math.atan2(BROW[1] - TOE, BASE_OUT - BROW[0]))
for x in (-118, -52, 52, 118):              # anchors that hold it down
    with base.at(x, (BASE_OUT + BROW[0]) / 2, (TOE + BROW[1]) / 2, roll=slope):
        base.box(0, 0, 0.8, 17, 17, 2.4, size=9, bevel=0.6).tube(0, 0, 3.2, 3.4, 3, 6, size=5)
add('SM_Board_Base', base, concrete, base_hull)
for name, way in (('L', -1), ('R', 1)):
    body = [(0, *q) for q in OUTLINE] + [(way * (BASE_END - 26), *q) for q in OUTLINE] + [(way * BASE_END, y, z) for y, z in ((-36, -3), (BASE_OUT, -3), (BASE_OUT, TOE), (-36, TOE))]
    end, end_hull = Round(), Hull()
    solid(end, body, [(1, 6, 7, 2), (2, 7, 8, 3), (3, 8, 9, 4), (6, 11, 12, 7), (7, 12, 8), (8, 12, 13, 9), (11, 12, 13, 10)])
    solid(end_hull, body, [(0, 1, 2, 3, 4), (0, 1, 6, 5), (1, 6, 7, 2), (2, 7, 8, 3), (3, 8, 9, 4), (0, 4, 9, 5), (5, 6, 11, 10), (6, 11, 12, 7), (7, 12, 8), (8, 12, 13, 9), (5, 9, 13, 10), (11, 12, 13, 10)])
    add(f'SM_Board_Base_End_{name}', end, concrete, end_hull)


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

bar = Shape().box(56, 0, 0, 5, 66, 90, size=60)
for y in (-33, 33):
    bar.box(28, y, 0, 55, 5, 91, size=30).box(59, 1.03 * y, 0, 10, 8, 80, size=12, bevel=1)              # side, and the edge in front of it
    for z in (-43.5, 43.5):
        bar.box(28, 1.07 * y, z, 56, 4.4, 9, size=8, bevel=0.8)
    for z in (-15, 15):
        bar.box(28, 1.07 * y, z, 54, 3.2, 6, size=6)
for z in (-43.5, 43.5):
    bar.box(27, 0, z, 53, 60, 5, size=30).box(59.4, 0, z, 11, 76, 9, size=12, bevel=1)
    for y in (-31, -10.5, 10.5, 31):
        bar.tube(65.4, y, z, 1.7, 1.8, 6, pitch=90, size=2)
for turn in (-38.5, 38.5):                              # a cross that stiffens the front
    bar.box(59.2 + 0.01 * turn, 0, 0, 3.4, 5.5, 92, roll=turn, size=5)
bar.box(60, 0, 0, 6, 17, 17, size=8, bevel=1)
bar.path([(61, -12, -4), (70, -12, -4), (72, -10, -4), (72, 10, -4), (70, 12, -4), (61, 12, -4)], 1.5, 8, size=4)      # the handle
for y in (-12, 12):
    bar.box(61, y, -4, 3, 7, 11, size=4)
add('SM_Board_Bar', bar, paint, Shape().box(32, 0, 0, 62, 72, 96), lod_scale=1.0)

rods = Shape()
for y in (-41, 41):
    side = 1 if y > 0 else -1
    rods.tube(21, y, 146, 2.4, 236, 10, size=5).tube(21, y, 262, 4, 5, 6, size=5).box(21, y - side, 34, 10, 9, 13, size=8, bevel=1).tube(21, y, 43, 3.6, 4, 6, size=5)
    for z in (-30, 30):
        rods.box(-7, side * 46.5, z, 26, 4, 14, size=6, bevel=0.8).box(6, side * 42.5, z + 0.7, 8.6, 11, 11, size=6)
add('SM_Board_Cover_Rods', rods, lod_scale=1.0)

arm = Shape().box(7, -50, 57, 8, 142, 9, size=9, bevel=1).box(7.4, 0, 50, 10, 34, 13, size=9, bevel=1)
arm.box(2, -98, 57.5, 6, 40, 25, size=8, bevel=1).box(-4.5, -98, 67.6, 19, 38, 4, size=6)               # it hooks over the rail
for y in (-112, -84):
    arm.tube(5.6, y, 66, 2.2, 2.4, 6, pitch=90, size=3).tube(5.6, y, 49, 2.2, 2.4, 6, pitch=90, size=3).tube(-6, y, 71, 4, 4, 8, size=5)
for y in (-11, 11):
    arm.tube(13, y, 50, 2, 2, 6, pitch=90, size=3)
add('SM_Board_Cover_Arm', arm, lod_scale=1.0)


# --- Below the plumb bob ----------------------------------------------------------------------------------

MARKS = (690, 622, 545, 455, 350, 226)                  # where the tip was, from old to new. Now it is at 0
SCALE = -400, 770
fresh, faded = material('M_Board_Mark', (0.70, 0.67, 0.58), 0.95), material('M_Board_Mark_Old', (0.40, 0.39, 0.34), 0.95)


def scale():
    """Plates of steel with gaps of 1 cm, through which one sees paint: the lines of a ruler, one every 10 cm and a long one every 50. The pins stand where the tip was."""
    s, (a, b) = Shape(), SCALE
    for y in range(a, b, 10):
        s.box(5.75, y + 5, -0.95, 10.5, 9, 4.1, size=10)
    for y in range(a, b - 20, 50):
        s.box(18.8, y + 25, -0.95, 15.6, 49, 4.1, size=10)
    s.box(18.8, b - 10, -0.95, 15.6, 19, 4.1, size=10)
    for y in range(a, b, 90):
        s.box(-13.6, y + 45, -0.95, 26.2, 89, 4.1, size=10)
    for x in (-28.4, 28.4):
        s.box(x, (a + b) / 2, -0.65, 4, b - a + 8, 4.7, size=10)
    for y in (a - 2, b + 2):
        s.box(0, y, -0.75, 53, 4, 4.5, size=10)
    for i, y in enumerate((*MARKS, 0)):
        profile = [(9.5, -1), (9.5, 1.7), (8.7, 2.3)]
        # The heads of the two oldest are gone
        profile += [(3.4, 2.3), (2.8, 1.7), (0.1, 1.7)] if i < 2 else [(4.6, 2.3), (4.6, 3.0), (3.4, 4.0), (1.4, 4.5), (0.1, 4.6)]
        s.lathe(0, y, 0, profile, 18, size=10)
    return s


def painted(s, r, a, b, wide, wear, top=0.6):
    """A line of paint on the floor from a to b. `wear`: how much of it is gone, 0 to 1."""
    long, yaw = math.dist(a, b), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    n = max(1, round(long / 6.5))
    for i in range(n):
        if r.random() >= wear * 0.75:
            t, piece = (i + 0.5) / n, long / n * r.uniform(1 - 0.45 * wear, 1)
            s.box(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, top / 2 - 1, piece, wide * r.uniform(1 - 0.5 * wear, 1), top + 2, yaw=yaw + 0.01, size=10)      # not straight: no box for separate()


def marks(which):
    s, r, (a, b) = Shape(), random.Random(61), SCALE
    old, places = which == 'old', (*MARKS, 0)
    middle = 400                                        # up to here the paint in the lines of the scale is fresh
    s.box(0, (middle + b) / 2 if old else (a + middle) / 2, -1.25, 53, b - middle if old else middle - a, 3.5, size=100)
    for i, y in enumerate(places):
        wear = max(0.0, 0.62 - 0.125 * i)
        if (i < 4) != old:
            continue
        for k in range(12):                             # a ring around the pin, on the plates
            p, q = math.tau * k / 12, math.tau * (k + 0.86) / 12
            painted(s, r, (15 * math.cos(p), y + 15 * math.sin(p)), (15 * math.cos(q), y + 15 * math.sin(q)), 2.4, wear, 1.7)
        right = 72 if y == 0 else 38
        painted(s, r, (right, y), (right + 13, y + 8), 2.6, wear)                                      # a tip that points at it, and one stroke more every time
        painted(s, r, (right, y - 1), (right + 13, y - 8), 2.6, wear)
        for k in range(i + 1):
            x = right + 25 + 9 * k + 7 * (k // 3) + r.uniform(-0.8, 0.8)
            painted(s, r, (x + r.uniform(-1.5, 1.5), y - r.uniform(9, 12)), (x + r.uniform(-1.5, 1.5), y + r.uniform(9, 12)), 3.4, wear)
        if i + 1 < len(places):                         # how far it went until the next time: a line with two ends, and a dot for every 22 cm
            c, d = y - 5, places[i + 1] + 5
            painted(s, r, (-46, c), (-46, d), 2.0, wear)
            for end in (c, d):
                painted(s, r, (-53, end), (-39, end), 2.0, wear)
            n = round((c - d) / 22)
            for k in range(n):
                s.box(-60, (c + d) / 2 + 9 * (k - (n - 1) / 2), -0.7, 4.2, 4.2, 2.6, yaw=20 + 31 * k, size=10)
    return s


def gauge():
    """A frame that one can walk under. Four bars slide on it until they are around the bob, and a pin on each of them almost touches it."""
    s, c = Shape(), Shape()
    for x in (-165, 165):
        for y in (-165, 165):
            s.box(x, y, 106, 9, 9, 214, size=9, bevel=1).box(x, y, 0.4, 28, 28, 4, size=9, bevel=1)
            c.box(x, y, 106, 9, 9, 214)
            for i in (-9.5, 9.5):
                s.tube(x + i, y + i, 3, 1.8, 2.2, 6, size=3)
        s.box(x, 0, 205.8, 7.6, 330, 8, size=8, bevel=0.8).box(0, x, 206.2, 330, 7.2, 7.4, size=8, bevel=0.8)
        for k in range(-7, 8):                          # a scale on each of the two long ones
            s.box(x * 0.972, 20 * k, 207 if k % 5 else 205, 1.2, 0.9, 5 if k % 5 else 8.6, size=6)
        side = 1 if x > 0 else -1
        s.box(0, side * 44, 213.4, 346, 5, 5.6, size=8, bevel=0.6).box(side * 44, 0, 219.6, 5, 346, 5.8, size=8, bevel=0.6)
        for q in (-165, 165):
            s.box(q, side * 44, 212, 13, 11, 10.8, size=8, bevel=0.8).box(side * 44, q, 214.6, 11.4, 13.4, 17, size=8, bevel=0.8)
        # The pins, with a knurled head outside
        s.tube(0, side * 41, 213.4, 0.8, 21, 8, roll=90, size=4).tube(0, side * 53, 213.4, 2.6, 5, 8, roll=90, size=4)
        s.tube(side * 43.5, 0, 219.6, 0.8, 17, 8, pitch=90, size=4).tube(side * 54, 0, 219.6, 2.6, 5, 8, pitch=90, size=4)
        c.box(x, 0, 206, 8, 330, 8).box(0, x, 206, 330, 8, 8)
    return s, c


POT = -268, 262                                         # beside the stool
add('SM_Board_Scale', scale(), lods=False)
add('SM_Board_Marks', marks('new'), fresh, lods=False)
add('SM_Board_Marks_Old', marks('old'), faded, lods=False)
shape, hull = gauge()
add('SM_Board_Gauge', shape, collision=hull, lod_scale=1.0)

x, y = POT
pot = Shape().lathe(x, y, 0, [(7.9, 0), (8.3, 0.5), (8.3, 14), (8.9, 14.4), (8.9, 15), (7.8, 15), (7.8, 5)], 20, size=10)
pot.path([(x + 8.6 * math.cos(math.pi * k / 10), y - 9 - 4 * math.sin(math.pi * k / 10), 12.5 - 11 * math.sin(math.pi * k / 10)) for k in range(11)], 0.3, 6, size=10)       # its handle hangs down
pot.tube(x + 2.5, y, 15.9, 0.8, 26, 8, pitch=90, yaw=24, size=10).box(x + 14.6, y + 5.4, 15.9, 5, 3.6, 1.5, yaw=24, size=10)                                     # a brush across it
add('SM_Board_Pot', pot, lods=False)
drops, own = Shape().tube(x, y, 6, 7.7, 2, 20, size=10).box(x + 19, y + 7.3, 15.9, 5, 3.2, 1.2, yaw=24, size=10), random.Random(5)
drops.box(x - 8.5, y + 1, 9.5, 0.7, 3.4, 9, size=10).box(x - 8.6, y + 3.4, 11.4, 0.7, 1.5, 5.5, size=10)
for k in range(9):                                      # drops on the way to the last mark
    t = (k + own.uniform(0.3, 0.9)) / 10
    wide = own.uniform(0.9, 2.4)
    drops.tube(x * (1 - t) + own.uniform(-5, 5), y * (1 - t) + own.uniform(-5, 5), -0.2, wide, 1.6, 8, size=10)
for k, (dx, dy, turn) in enumerate(((30, 20, 15), (37, 14, 70), (24, 33, -40))):                        # sticks of chalk
    drops.tube(x + dx, y + dy, 0.8, 0.8, 7.5 - 2 * k, 8, pitch=90, yaw=turn, size=10)
add('SM_Board_Pot_Paint', drops, fresh, lods=False)

rule, at = Shape(), (-228, 300)                         # a folding rule, half open
for k in range(6):
    turn = (24, -31, 27, -22, 58, -12)[k]
    end = at[0] + 19 * math.cos(math.radians(turn)), at[1] + 19 * math.sin(math.radians(turn))
    rule.box((at[0] + end[0]) / 2, (at[1] + end[1]) / 2, 0.35 + 0.6 * (k % 2), 21, 1.8, 0.5, yaw=turn, size=10).tube(*end, 0.8, 0.5, 1.7, 8, size=10)
    at = end
add('SM_Board_Rule', rule, existing('M_Wood'), lods=False)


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


# --- The block behind the window ----------------------------------------------------------------------------

LOAD_HIGH, LOAD_WIDE = 7500, 13300
LOAD_FACE, LOAD_BAY = 1620, 950                         # its own relief sticks out up to 1800. Nothing here goes beyond 1900, or it would cut into the floor of the hall on its way down
LOAD_FLOORS = [620 + 1250 * k for k in range(6)]
LOAD_LAMPS = ((950, 2450), (-400, 4480), (350, 7000))   # y and height, their light is in place_board.py


def load():
    """Three scales, so that the speed can be read: beams that pass every 5 s, windows and pipes, rungs and small lamps. Returns iron and light."""
    s, lit, r = Shape(), Shape(), random.Random(23)
    for i in range(-7, 8):
        s.box(1750, LOAD_BAY * i, LOAD_HIGH / 2 + 60, 262, 90, LOAD_HIGH + 124, size=100).box(1888, LOAD_BAY * i, LOAD_HIGH / 2 + 63, 12, 180, LOAD_HIGH + 130, size=100)
        lit.box(1890, LOAD_BAY * i, LOAD_HIGH + 146, 16, 16, 24, size=60)                              # along the upper edge, the last thing that passes
    s.box(1880, 0, LOAD_HIGH + 88, 10, LOAD_WIDE, 9, size=30)
    for k, z in enumerate(LOAD_FLOORS):
        s.box(1740, 0, z, 256, LOAD_WIDE, 96, size=100).box(1743, 0, z - 54, 262, LOAD_WIDE + 6, 13, size=60).box(1743.5, 0, z + 54, 263, LOAD_WIDE + 8, 13, size=60)
        for i in range(-10, 11):
            if (i + k) % 3 == 0:
                lit.box(1870, 475 * i + 237, z, 6, 120, 9, size=60)
    for i in range(-5, 5):                              # what is in the bays
        for k, z in enumerate(LOAD_FLOORS[:-1]):
            y, low, near = LOAD_BAY * (i + 0.5), z + 62, abs(i + 0.5) < 3
            kind = 'rungs' if i == -1 else r.choice(('cabin', 'cabin', 'pipes', 'duct', 'slats', 'brace') if near else ('cabin', 'pipes', 'brace', 'slats'))
            if kind == 'rungs':                         # up along the whole block, on its left a cabin on every second floor
                for side in (-26, 26):
                    s.box(1842, y - 250 + side, low + 565, 9, 7, 1130, size=30)
                for q in range(25):
                    s.box(1842, y - 250, low + 22 + 45 * q, 5, 50, 5, size=20)
                for q in range(4):
                    s.box(1745, y - 250, low + 150 + 280 * q, 190, 60, 8, size=20)
                kind = 'cabin' if k % 2 else 'pipes'
                y, wide = y + 130, 420
            else:
                wide = 700
            if kind == 'cabin':
                n = r.choice((3, 4, 5)) if wide > 500 else 3
                w, h, up = 100 * n + 40, r.uniform(210, 300), low + r.uniform(180, 640)
                s.box(1725, y, up + h / 2, 210, w, h, size=100).box(1738, y, up + h + 9, 272, w + 50, 16, size=40).box(1738, y, up - 9, 268, w + 40, 17, size=40)
                for q in range(n):
                    a = y + 100 * (q - (n - 1) / 2)
                    s.box(1832, a, up + 0.55 * h - 33, 12, 66, 7, size=20).box(1832, a, up + 0.55 * h + 33, 12, 66, 7, size=20)
                    if r.random() < 0.62:
                        lit.box(1829, a, up + 0.55 * h, 5, 44, 56, size=60)
                    else:
                        s.box(1829.5, a, up + 0.55 * h, 5, 46, 58, size=20)
                for q in range(int(w / 60) + 1):        # a railing in front of it
                    s.box(1866, y - w / 2 + 60 * q, up + 24, 5, 5, 54, size=20)
                s.box(1866.5, y, up + 52, 6, w + 30, 6, size=20)
            elif kind == 'pipes':
                for q in range(r.choice((2, 3, 4)) if wide > 500 else 2):
                    a, thick = y - wide * 0.38 + wide * 0.24 * q + r.uniform(-20, 20), r.choice((14, 20, 32))
                    s.tube(1822 - thick, a, low + 565, thick, 1134, 12, size=2 * thick)
                    for m in range(4):
                        s.box(1814 - thick, a, low + 130 + 280 * m + 17 * q, 2 * thick + 24, 2 * thick + 16, 16, size=20)
                if r.random() < 0.5:
                    lit.box(1836, y + wide * 0.4, low + r.uniform(200, 900), 8, 12, 60, size=60)
            elif kind == 'duct':
                up = low + r.uniform(250, 800)
                s.tube(1790, y, up, 66, 862, 16, roll=90, size=130)
                for q in range(5):
                    s.tube(1790, y - 340 + 170 * q, up, 74, 14, 16, roll=90, size=40)
                s.box(1728, y + 180, up - 210, 190, 130, 280, size=60)
            elif kind == 'slats':
                up, h = low + r.uniform(200, 420), 460
                s.box(1712, y, up + h / 2, 180, 560, h + 40, size=100)
                for q in range(9):
                    s.box(1812, y, up + 26 + 51 * q, 34, 520, 7, pitch=-32, size=30)
            else:
                turn = math.degrees(math.atan2(850, 1130))
                for side in (-1, 1):
                    s.box(1822 + 9 * side, y, low + 565, 16, 34, 1380, roll=side * turn, size=30)
                s.box(1828, y, low + 565, 40, 130, 130, size=60)
    for y, z in LOAD_LAMPS:                             # three lamps on arms, two tubes each
        s.box(1760, y, z + 34, 262, 26, 22, size=30).box(1880, y, z + 26, 30, 250, 16, size=30)
        for side in (-1, 1):
            lit.box(1880, y + 62 * side, z + 9, 22, 108, 16, size=100)
    return s, lit


shape, lamps = load()
add('SM_Board_Load_Iron', shape, thin=20.0, lod_scale=1.0)
add('SM_Board_Load_Lit', lamps, glow, thin=20.0, lod_scale=1.0)
RESULT = report(meshes)
