"""Builds the second set of meshes for stratum 1 in /Game/Stratum/Greybox: what is huge, dark and far away, and the lamps that run up to the ring.
Units are cm. Safe to run again. Needs build_kit.py.

What is only seen from far away has one dark, rough material without texture and no thin parts: thin metal in front of pale mist sparkles.
  SM_Shaft_Hook         block and hook of a crane, 14 m wide, 30 m tall. Origin where its ropes begin, hangs down. Seen from +X or -X
  SM_Shaft_Ropes        20 m of its eight ropes, going up from the origin
  SM_Shaft_Carrier      machine that hangs from two rails along Y at x = +-500, 34 m wide, 78 m tall. Origin between the rails
  SM_Shaft_Gear         spoked wheel of 13 m, turns around its Z axis
The lamps of the shaft: origin at the back of the glowing bars, front +X, 11 m long along Y
  SM_Shaft_Lamp         only what glows, for AStratumLightRow
  SM_Shaft_Lamp_Case    its housing with arms that reach 230 back to the wall. Always there, also while the lamp is dark
  SM_Shaft_Glow         its patch of light on the wall, 34 x 30 m, a soft additive picture. Lies 120 behind the lamp, comes on together with it
For the walls of the shaft, all thick and dark: thin bright ones flicker as a line of single pixels when they are 100 m away
  SM_Shaft_Garland      two hoses along the wall, 20 m along +Y, hangs down 380
  SM_Shaft_Bridge       10 m of a bridge along +X, a closed girder with full sides
  SM_Shaft_Drape        torn cables, hangs down 55 m
  SM_Shaft_Elbow        the upper end of an SM_Pipe: it goes back into the wall at -X. roll=180 for the lower end
  SM_Shaft_Weight       the counterweight in the hall behind the ledge: 600 (X) x 786, 560 high, one walks on its top, the origin is the middle of that
  SM_Shaft_Shutter      an iron shutter, 480 (X) x 710 (up from its origin), ribs on both sides
For the first room, origin on the floor
  SM_Cell_Mattress      210 (X) x 96 on two planks, the pillow at +X
  SM_Cell_Blanket       lies on it, thrown back, one corner hangs down to the floor
  SM_Cell_Cloth         130 (Y) x 170 (down from its origin) on a line, seen from both sides
"""
import importlib
import math
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)   # an open editor would keep the old version
from kit_lib import Shape, custom, existing, lib, material, mel, new_material, report, static_mesh
import far_shapes
importlib.reload(far_shapes)
import round_lib
importlib.reload(round_lib)
from round_lib import Round

iron = material('M_Shaft_Iron', (0.030, 0.031, 0.034), 0.9)
meshes = {}


def add(name, shape, mat=iron, collision=None, **more):
    meshes[name] = static_mesh(name, shape, mat, collision, **more)


def limb(s, a, b, wide, deep, x=0.0, **more):
    """A beam between two points (y, z) in the plane that one looks at. `deep`: along X"""
    dy, dz = b[0] - a[0], b[1] - a[1]
    return s.box(x, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, deep, wide, math.hypot(dy, dz), roll=math.degrees(math.atan2(dy, dz)), **more)


# --- The hook in the depth of the shaft -------------------------------------------------------------------

def hook():
    s = Shape()
    for x in (-265, 265):                               # cheeks of the block, with cut corners
        s.box(x, 0, -560, 60, 1360, 700, size=600)
        s.box(x * 1.004, 0, -560, 56, 980, 1120, size=600)
        for side in (-1, 1):
            limb(s, (side * 655, -240), (side * 480, -30), 90, 50, x, size=200)
            limb(s, (side * 655, -880), (side * 480, -1090), 90, 50, x, size=200)
        s.box(x * 1.12, 0, -430, 70, 330, 330, size=150).box(x * 1.12, 0, -930, 60, 760, 90, size=120)
    for x in (-160, 0, 160):
        s.tube(x, 0, -430, 560, 96, 20, pitch=90, size=500)
    s.box(0, 0, -1190, 660, 620, 240, size=400).box(0, 0, -1330, 420, 420, 130, size=300)
    s.tube(0, 0, -1500, 125, 420, 12, size=250)
    turn = [(600 * math.cos(math.radians(a)), -2330 + 600 * math.sin(math.radians(a))) for a in range(96, -121, -12)]
    s.path([(0, 0, -1640)] + [(0, y, z) for y, z in turn], 175, 12, size=300)
    s.path([(0, *turn[-1])] + [(0, 600 * math.cos(math.radians(a)), -2330 + 600 * math.sin(math.radians(a))) for a in range(-130, -196, -13)], 135, 10, size=250)
    limb(s, (-560, -2160), (-660, -1960), 170, 170, size=150)       # its tip
    limb(s, (-590, -1980), (-110, -1700), 46, 60, size=60)          # the latch
    for x in (-330, 330):                               # somebody has to get to it
        s.box(x, 0, -1130, 130, 1500, 26, size=60)
        for y in (-740, -370, 0, 370, 740):
            s.box(x * 1.15, y, -1070, 14, 14, 120, size=20)
        s.box(x * 1.15, 0, -1010, 14, 1500, 14, size=20)
    return s


add('SM_Shaft_Hook', hook(), collision=None, lod_scale=1.0)
ropes = Shape()
for x in (-120, 120):
    for y in (-545, -500, 500, 545):
        ropes.tube(x, y, 1000, 14, 2000, 6)
add('SM_Shaft_Ropes', ropes, thin=5.0)


# --- What moves in the black space beside the long lift -------------------------------------------------------

def carrier():
    """The lift passes it 50 m away: 8 cm are 2 pixels there. Everything that is turned to the lift is at -X."""
    s = far_shapes.Far(relief=False)

    def plate(x0, x1, outline, size=400):
        """An outline in the plane that one looks at, (y, z)"""
        s.hexa([(x0, y, z) for y, z in outline], [(x1, y, z) for y, z in outline], size)

    for x in (-500, 500):                               # runs on two rails
        s.box(x, 0, 60, 260, 2300, 150, size=200)
        for y in (-735, 735):                           # with four wheels on each, in pairs
            plate(x - 150, x + 150, [(y - 440, 60), (y + 440, 60), (y + 300, -90), (y - 300, -90)], 200)
            for side in (-215, 215):
                s.tube(x, y + side, 150, 150, 120, 12, pitch=90, size=150)
    s.box(0, -700, 40, 900, 200, 150, size=150).box(0, 700, 42, 900, 200, 150, size=150)
    for x in (-440, 440):                               # neck
        limb(s, (-820, 0), (-560, -2500), 170, 150, x, size=170)
        limb(s, (820, 0), (760, -2300), 150, 150, x, size=170)
        left, right = [(x, -820 + 260 * t, -2500 * t) for t in (0.1, 0.32, 0.54, 0.76, 0.97)], [(x, 820 - 60 * t, -2300 * t) for t in (0.1, 0.35, 0.6, 0.85, 1.0)]
        s.struts([(a, b, 80) for a, b in zip(left, right[1:])] + [(b, a, 60) for a, b in zip(left[1:], right[1:])], 80)
    s.struts([((-440, y, z), (440, y, z)) for y, z in ((-740, -760), (-650, -1650), (800, -760), (780, -1650))], 90)
    # The body. Nothing about it is symmetrical
    plate(-750, 750, [(-1190, -2920), (-960, -2700), (1170, -2700), (1310, -2840), (1310, -3420), (1110, -3600), (-1010, -3600), (-1190, -3440)], 800)
    plate(-550, 550, [(400, -2840), (400, -2400), (560, -2280), (1290, -2280), (1400, -2420), (1400, -2840)], 500)
    s.box(0, 1180, -2180, 700, 420, 300, size=300)
    s.tube(0, -1080, -2660, 260, 860, 12, pitch=90, size=300).box(0, -1080, -2830, 900, 620, 200, size=200)
    plate(-625, 625, [(-1050, -3560), (450, -3560), (330, -3900), (150, -4040), (-800, -4040), (-1050, -3860)], 500)
    s.box(0, 720, -3690, 1000, 620, 340, size=300)
    for side, outline in ((-1, [(-1100, -2760), (-1320, -2690), (-1880, -3290), (-1930, -3520), (-1700, -3740), (-1460, -3640), (-1100, -3330)]),      # shoulders: two cheeks, open between them
                          (1, [(1240, -2790), (1420, -2760), (1790, -3330), (1770, -3490), (1590, -3500), (1240, -3260)])):
        for x in (-400, 400):
            plate(x - 45, x + 45, outline, 300)
            s.struts([((x * 1.14, *a), (x * 1.14, *b)) for a, b in zip(outline, outline[1:])], 46)
        s.struts([((-400, side * y, z), (400, side * y, z)) for y, z in (((1240, -2850), (1560, -3130), (1340, -3420)) if side < 0 else ((1420, -2900), (1650, -3380)))], 120)
    for i, y in enumerate((-980, -640, -300, 40, 380, 720, 1060)):
        s.box(0, y, -3120 - 12 * (i % 3), 1620, 90, 860 - 60 * (i % 2), size=90)
    for i, (y, z, w, h) in enumerate(((-810, -2990, 200, 300), (-470, -3260, 210, 380), (210, -3040, 200, 420), (890, -3240, 210, 300))):       # hatches between its ribs
        s.box(-756, y, z, 44, w, h, size=60)
    s.tube(-770, -130, -3300, 105, 90, 10, pitch=90, size=120)
    for y, top, wide in ((-420, -2350, 260), (-60, -2480, 340), (330, -2260, 180)):
        s.box(0, y, (top - 2720) / 2, 520, wide, top + 2720, size=160)
        s.box(0, y, top - 30, 600, wide + 90, 44, size=60)
    for z, y0, y1 in ((-2690, -960, 60), (-3610, -1180, 200)):          # walkways, the one thing that has the size of people. The wheel of place_descent.py turns beside them
        s.box(-890, (y0 + y1) / 2, z, 180, y1 - y0, 14, size=60)
        n = round((y1 - y0) / 230)
        s.struts([((-972, y0, z + 110), (-972, y1, z + 110)), ((-972, y0, z + 58), (-972, y1, z + 58))] + [((-972, y0 + (y1 - y0) * k / n, z), (-972, y0 + (y1 - y0) * k / n, z + 112)) for k in range(n + 1)], 8)
        s.struts([((-972, y0 + (y1 - y0) * k / 4, z - 6), (-752, y0 + (y1 - y0) * k / 4, z - 170)) for k in range(5)], 22)
    s.hexa([(-850, -1500, -3680), (-430, -1500, -3680), (-430, -1160, -3680), (-850, -1160, -3680)], [(-800, -1500, -3330), (-430, -1500, -3280), (-430, -1160, -3280), (-800, -1160, -3330)], 200)      # the cab
    s.box(-630, -1330, -3275, 480, 400, 26, size=60)
    s.box(0, -1560, -3560, 760, 620, 240, size=200)
    # Arms. The long one is folded, the second carries a block, the third hangs loose
    for x in (-210, 210):
        limb(s, (-1680, -3480), (-2020, -5000), 190, 120, x, size=190)
        limb(s, (-2020, -4900), (-1240, -6500), 150, 110, x, size=150)
    s.struts([((-210 if k % 2 else 210, -1700 - 75 * k, -3600 - 330 * k), (210 if k % 2 else -210, -1700 - 75 * (k + 1), -3600 - 330 * (k + 1))) for k in range(4)], 60)
    s.struts([((-210 if k % 2 else 210, -1960 + 158 * k, -5050 - 325 * k), (210 if k % 2 else -210, -1960 + 158 * (k + 1), -5050 - 325 * (k + 1))) for k in range(4)], 56)
    for y, z, radius, long in ((-2020, -4960, 210, 620), (-1700, -3480, 230, 960), (-1240, -6500, 170, 560)):           # its joints
        s.tube(0, y, z, radius, long, 14, pitch=90, size=300).tube(0, y, z, 0.55 * radius, long + 90, 10, pitch=90, size=200)
        for x in (-0.36, 0.36):
            s.tube(x * long, y, z, 1.22 * radius, 44, 14, pitch=90, size=200)
    for x in (-105, 105):                               # what moves them: cylinder and rod
        s.path([(x, -1180, -3700), (x, -1560, -4270)], 62, 8, size=120).path([(x, -1500, -4180), (x, -1880, -4750)], 34, 6, size=68)
        s.path([(x, -2230, -5080), (x, -1960, -5650)], 54, 8, size=100).path([(x, -1990, -5590), (x, -1620, -5760)], 30, 6, size=60)
    s.path([(-290, -1720, -3420), (-300, -2060, -3900), (-300, -2300, -4700), (-300, -2290, -5180), (-290, -1990, -5560), (-280, -1560, -6200), (-260, -1330, -6480)], 26, 6, size=52)
    s.path([(-320, -1560, -3560), (-330, -1800, -4100), (-330, -2180, -4600), (-320, -2060, -4900)], 20, 6, size=40)
    for y0, y1, y2 in ((-1240, -1620, -1420), (-1240, -1200, -1130), (-1240, -830, -960)):      # its claw
        limb(s, (y0, -6480), (y1, -7060), 100, 110, size=100)
        s.tube(0, y1, -7040, 74, 170, 8, pitch=90, size=120)
        plate(-45, 45, [(y1 - 52, -7020), (y1 + 52, -7020), (y2 + 16, -7620), (y2 - 16, -7620)], 84)
    limb(s, (420, -3850), (520, -5150), 230, 260, size=230)
    s.box(0, 432, -4080, 340, 320, 90, size=90).box(0, 508, -5060, 360, 330, 90, size=90)
    s.struts([((x, 512, -5120), (1.75 * x, y, -5400)) for x in (-190, 190) for y in (180, 880)], 46)                     # it is a motor, on slings
    plate(-380, 380, [(80, -5480), (220, -5370), (840, -5370), (980, -5480), (980, -5680), (860, -5770), (200, -5770), (80, -5680)], 400)
    for y in (250, 440, 630, 820):
        s.box(0, y, -5570, 800, 46, 440, size=60)
    s.box(0, 760, -5900, 520, 300, 300, size=250).tube(0, 300, -5860, 130, 420, 10, pitch=90, size=200)
    limb(s, (1040, -3700), (1290, -4600), 130, 130, size=130)
    limb(s, (1290, -4560), (1120, -5200), 100, 100, size=100)
    s.tube(0, 1290, -4580, 105, 210, 10, pitch=90, size=150).box(0, 1110, -5230, 150, 260, 60, size=60)
    for y, z in ((-560, -6900), (-140, -5700), (900, -6700), (1500, -5300)):        # what still hangs from it
        s.tube(0, y, (z - 3600) / 2, 20, -3600 - z, 6, size=40)
        s.taper(0, y, z - 190, z + 10, (170, 170), (90, 90))
    s.box(0, 1500, -3570, 160, 520, 90, size=90)
    s.rope((-300, 150, -4000), (-300, -740, -4020), 420, 20, 9, 6).rope((-420, 470, -3700), (-420, 1030, -3830), 380, 20, 8, 6).rope((-560, -980, -3560), (-300, -1690, -3560), 330, 24, 7, 6)
    s.struts([((-250, -500, -2420), (-815, -500, -2420)), ((-540, 1010, -2300), (-815, 1010, -2300)), ((-370, 420, -5450), (-815, 420, -5450)), ((-370, 640, -5450), (-815, 420, -5450))], 24)      # they hold its lamps
    return s


add('SM_Shaft_Carrier', carrier(), lod_scale=1.0)


def gear():
    s = Shape()
    n = 24
    for i in range(n):                                  # rim of straight pieces with teeth
        a = 360 / n * i
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.box(590 * c, 590 * q, 0, 90, 172, 170, yaw=a, size=90)
        s.box(655 * c, 655 * q, 0, 70, 70, 150, yaw=a, size=70)
    for i in range(6):
        a = 60 * i + 10
        s.box(330 * math.cos(math.radians(a)), 330 * math.sin(math.radians(a)), 0, 480, 80, 90, yaw=a, size=80)
    return s.tube(0, 0, 0, 130, 260, 16, size=200)


add('SM_Shaft_Gear', gear(), lod_scale=1.0)


# --- Lamps that one sees from 200 m ---------------------------------------------------------------------------------

GLOW = (0.150, 0.089, 0.042)        # light of the lamps on the wall, also in build_wall_lights.py
lamp = Shape().box(11, 0, 0, 22, 1090, 60, size=60).box(9, 0, -62, 16, 1000, 12, size=12)
case = Shape().box(-14, 0, 0, 26, 1160, 170, size=170)
case.box(40, 0, 78, 110, 1170, 12, size=60).box(34, -578, 10, 90, 12, 148, size=60).box(34, 578, 10, 90, 12, 148, size=60)
case.box(6, 0, -44, 12, 1120, 10, size=20).box(6, 0, 44, 12, 1120, 10, size=20)
for y in (-400, 0, 400):
    case.box(-130, y, 40, 210, 34, 34, size=60).box(-130, y, -10, 246, 22, 22, pitch=-28, size=40).box(-222, y, 0, 16, 90, 200, size=60)
add('SM_Shaft_Lamp', lamp, existing('M_Light_Warm'), lod_scale=1.0)
add('SM_Shaft_Lamp_Case', case)
add('SM_Shaft_Glow', Shape().sheet(4, 4, lambda u, v: (0, (u - 0.5) * 3400, -1900 + 3000 * v)), kit_lib.wall_light_material('M_Shaft_Glow', GLOW), lods=False)


# --- Dark things on the far walls -------------------------------------------------------------------------------------------

def garland():
    s = Shape()
    for x, deep, r, k in ((44, 300, 15, 0), (78, 210, 11, 1)):
        s.path([(x + 5 * math.sin(3 * i / 16 * math.pi + k), 2000 * i / 16, -deep * 4 * (i / 16) * (1 - i / 16) - 14 * k) for i in range(17)], r, sides=8, size=400)
    return s.box(45, 0, 2, 120, 34, 90, size=300).box(45, 2000, 1, 119, 33, 88, size=300)


def bridge():
    s = Shape().box(500, 0, -28, 1000, 330, 52, size=2000)
    for y in (-150, 150):
        s.box(500, y, -120, 999, 44, 180, size=2000).box(500, y * 1.02, 52, 998, 20, 108, size=2000).box(500, y * 1.02, 112, 1000, 34, 16, size=600)
        for x in (125, 375, 625, 875):
            s.box(x, y * 1.1, -60, 40, 30, 330, size=400)
    for x in (250, 750):
        s.box(x, 0, -170, 60, 280, 60, size=400)
    return s


def drape():
    s = Shape()
    for i, (x, y, long, r) in enumerate(((-60, -90, 3300, 17), (40, -20, 5500, 21), (90, 80, 2100, 14), (-90, 70, 4300, 15), (0, 150, 1300, 24))):
        s.path([(x * (1 - 0.4 * t) + 26 * math.sin(5 * t + i), y * (1 - 0.4 * t) + 30 * math.sin(4 * t + 2 * i), 40 - (long + 40) * t) for t in (k / 9 for k in range(10))], r, sides=8, size=500)
    return s.box(0, 20, 20, 300, 420, 70, size=500)


def elbow():
    s = Shape().path([(0, 0, -10)] + [(-110 + 110 * math.cos(a), 0, 60 + 110 * math.sin(a)) for a in (k * math.pi / 12 for k in range(7))] + [(-240, 0, 170)], 60, sides=12, size=500)
    return s.tube(0, 0, 18, 78, 40, 14, size=300).tube(-150, 0, 170, 92, 46, 14, pitch=90, size=300)


for name, shape in (('Garland', garland), ('Bridge', bridge), ('Drape', drape), ('Elbow', elbow)):
    add(f'SM_Shaft_{name}', shape(), thin=30)


def weight():
    s = Shape()
    for i in range(6):                                  # slabs of iron, not quite above each other
        s.box(4 * math.sin(2.1 * i), 5 * math.cos(1.7 * i), -54 - 86 * i - 40, 560 - 14 * (i % 2), 740 - 16 * (i % 3), 78, size=900, bevel=2)
    s.box(0, 0, -7, 600, 786, 14, size=900).box(0, 0, -546, 590, 770, 28, size=900)
    for x in (-262, 262):
        for y in (-330, 0, 330):
            s.box(x * 1.06, y, -280, 34, 60, 530, size=400)
        s.box(x, 0, 22, 44, 90, 44, size=200, bevel=3).tube(x, 0, 52, 24, 20, 12, roll=90, size=100)
    for y in (-372, 372):
        for x in (-150, 150):
            s.box(x, y * 1.03, -280, 60, 24, 530, size=400)
    for y in range(-330, 331, 110):                     # strips that keep a foot from slipping
        s.box(0, y, 1, 420, 10, 3, size=60)
    return s


add('SM_Shaft_Weight', weight(), existing('M_Deck'), Shape().box(0, 0, -280, 600, 786, 560))      # not of the dark iron: one has to see where to step


def shutter():
    s = Shape().box(0, 0, 355, 480, 10, 710, size=900)
    for z in (14, 180, 355, 530, 696):
        s.box(0, 0, z, 478, 26, 26, size=300)
    for x in (-232, -78, 78, 232):
        s.box(x, 0, 355, 16, 20, 706, size=300)
    return s


add('SM_Shaft_Shutter', shutter(), collision=Shape().box(0, 0, 355, 480, 22, 710))

# --- The bed in the first room ------------------------------------------------------------------------------------------

wool = material('M_Cell_Wool', (0.052, 0.066, 0.080), 0.95)
cloth = existing('M_Cloth')
material('M_Cell_Linen', (0.205, 0.128, 0.060), 0.95)        # washing, faded yellow


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def blanket(u, v):
    """u along the bed from the feet, v across it. Folds run over it at an angle, at the head it is thrown back."""
    x, y = -112 + 150 * u + 9 * math.sin(7 * v), -64 + 134 * v + 10 * math.sin(4 * u + 1)
    over = smooth((52 - abs(y - 4)) / 12)                               # on the mattress, or beside it on the floor
    z = 2.5 + 24 * over + 2.6 * over * math.sin(0.085 * x + 0.05 * y) * math.sin(0.03 * x - 0.075 * y + 1.0) + 1.5 * math.sin(0.19 * x + 0.12 * y) + 0.8 * math.sin(0.41 * x - 0.23 * y)
    roll = smooth((u - 0.80) / 0.14)                                    # the roll of cloth at the open end
    return x - 26 * roll * roll, y, z + 7 * math.sin(math.pi * smooth((u - 0.76) / 0.24)) * over


def hanging(u, v):
    """v from the lower edge up to the line. It is held in three places: between them the upper edge sags, and the folds start there and get deeper further down."""
    a = u - 0.5
    held = min(abs(a - pin) for pin in (-0.47, 0.06, 0.47))
    sag = 5.5 * smooth(held / 0.24)
    low = 1 - v
    wave = (1.6 + 6.0 * low ** 0.8) * math.sin(17 * a + 1.5 * math.sin(5 * a) + 0.9 * v) + (0.6 + 2.2 * low) * math.sin(37 * a + 2.0 * v) - 0.5 * sag * v
    return wave, 130 * a * (1 - 0.05 * low - 0.03 * math.sin(3 * v)), -170 + 170 * v - sag * v * v - (5 * math.sin(8 * a + 2) + 12 * a + 2.0 * math.sin(23 * a)) * low


bed = Shape().box(0, -30, 4, 214, 14, 8, bevel=1).box(4, 32, 4, 206, 15, 8, yaw=2, bevel=1)
bed.box(-52, 0, 15, 104, 94, 14, size=40, bevel=4).box(50, 1, 15.4, 102, 96, 14.6, size=40, bevel=4)
bed.box(78, -4, 28, 40, 66, 13, yaw=9, pitch=5, size=30, bevel=5)
add('SM_Cell_Mattress', bed, cloth)
add('SM_Cell_Blanket', Round().sheet(44, 36, blanket, size=60, thick=1.4), wool)
add('SM_Cell_Cloth', Round().sheet(56, 14, hanging, size=60, thick=0.8, up=(1.0, 0.0, 0.0)), wool)

RESULT = report(meshes)
