"""Meshes that only the crane and its engine hall use (place_crane.py). Units are cm. Safe to run again. Run build_kit.py, build_kit_demo.py, build_kit_growth.py and build_kit_shaft_look.py first.

Everything that belongs to the drive of the long lift and moves is painted red (M_Door): rims and gears of the winch, brake, wheels of the rope, and the signs for it. So one can
follow it from the brake over the drum and the rope to the lift without a word. The drive of the gantry is red as well (SM_Crane_Gantry_Red, hangs on SM_Crane_Gantry).

  SM_Crane_Wreck, _Red  a gantry that fell off its rails: without rope and lever, the plates of one corner have come off
  SM_Crane_Door_Frame   a door 240 wide and 280 high between angle irons. Origin on the floor in the middle, the wall is at y = 0, +Y out of it
  SM_Crane_Door_Leaf    the rail over it, which runs on to +X, and the red leaf that hangs there, pushed aside to x 135 to 385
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
from kit_lib import Shape, existing, material, report, static_mesh

concrete, metal, deck, red = existing('M_Concrete'), existing('M_Metal'), existing('M_Deck'), existing('M_Door')
material('M_Crane_Rope', (0.17, 0.155, 0.135), 0.55, 0.15)       # greasy steel wire, light enough to be seen in a dark hall
HX, HY, RAIL_Y, RAIL_Z = 400, 700, 1000, 890        # half size of the deck, and where the rails are
WHEELS_X = (-HX - 4, -HX + 70, HX - 70, HX + 4)     # also in place_crane.py
GATE = 115                                          # half width of the openings at both ends of Y
meshes = {}


def gantry(wreck=False):
    """A deck of 8 x 14 m under two rails that run along X. Origin: middle of the deck, on the walking surface. Open at y = -700 and 700, x -115 to 115.
    `wreck`: a second one that fell off the rails. Its plates have come off in one corner, and it has neither a rope nor a lever."""
    s, hull = Shape(), Shape()
    if wreck:
        third, half = 2 * HX / 3, HY / 2
        for i, x in enumerate((-third, 0, third)):
            for k, y in enumerate((-1.5 * half, -0.5 * half, 0.5 * half, 1.5 * half)):
                if (i, k) not in ((2, 0), (2, 1), (1, 0)):
                    s.box(x, y, -5, third - 1, half - 1, 10, bevel=1.0, size=200)
        for x, y, z, roll, pitch, yaw in ((third + 20, -0.4 * half, -46, 34, 12, 8), (20, -1.62 * half, -70, -48, 6, -5)):        # two of them still hang in the frame
            s.box(x, y, z, third - 6, half - 4, 8, roll=roll, pitch=pitch, yaw=yaw, bevel=1.0, size=200)
    else:
        s.box(0, 0, -5, 2 * HX, 2 * HY, 10, bevel=1.0, size=200)
    hull.box(0, 0, -20, 2 * HX, 2 * HY, 40)
    for x in range(-360, 361, 60):                  # planks one can see and hear
        low = -HY + 15 if not wreck or x < -HX / 3 else 5 if x > HX / 3 else -HY / 2 + 8
        s.box(x, (low + HY - 15) / 2, 1.0, 4, HY - 15 - low, 2.0, size=4)
    for x in (-HX + 12, -140, 140, HX - 12):
        s.box(x, 0, -34, 22, 2 * HY - 4, 50, bevel=1.5)
    for y in (-HY + 14, 0, HY - 14):
        s.box(0, y, -26, 2 * HX - 6, 20, 34, bevel=1.2)
    # Railings: both long sides, and the ends beside the openings
    sides = [((x, -HY + 8), (x, HY - 8)) for x in (-HX + 8, HX - 8)] + [((a, y), (b, y)) for y in (-HY + 8, HY - 8) for a, b in ((-HX + 8, -GATE), (GATE, HX - 8))]
    for (x0, y0), (x1, y1) in sides:
        along = abs(x1 - x0) > 1
        length = abs(x1 - x0) if along else abs(y1 - y0)
        for h in (38, 74, 110):
            s.box((x0 + x1) / 2, (y0 + y1) / 2, h, length if along else 5, 5 if along else length, 5)
        n = max(1, round(length / 175))
        for i in range(n + 1):
            s.box(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, 54, 5, 5, 108)
        hull.box((x0 + x1) / 2, (y0 + y1) / 2, 55, length if along else 10, 10 if along else length, 110)
    # The frame that carries it
    for x in (-HX + 26, HX - 26):
        for y in (-HY + 26, HY - 26):
            s.box(x, y, 390, 24, 24, 860, bevel=2.0)
            hull.box(x, y, 390, 26, 26, 860)
        s.box(x, 0, 800, 34, 2 * RAIL_Y + 120, 60, bevel=3.0)
        for side in (-1, 1):
            s.box(x, side * 545, 660, 16, 380, 18, roll=side * 48)
    s.box(0, -HY + 26, 770, 2 * HX - 70, 26, 34, bevel=2.0).box(0, HY - 26, 770, 2 * HX - 70, 26, 34, bevel=2.0)
    for y in (-34, 34):                             # what the motor stands on, and the two plates that hold the wheel of the hook
        s.box(0, y, 791, 2 * HX - 70, 16, 30, bevel=1.5)
        s.box(HX - 98, 250 + y * 1.12, 822, 120, 6, 44, bevel=1.0)
    if wreck:
        s.box(HX - 120, -HY + 60, 300, 16, 18, 560, roll=-16, pitch=9, bevel=2.0)                      # a piece of another post, stuck between the braces
        return s, hull
    # The rope of the hook runs down through the deck beside the way and carries a hook that hangs far below
    for y in (-16, 16):
        s.tube(300, 250 + y, -590, 2.0, 2850, 8)
    s.box(300, 250, 846, 260, 30, 20)
    s.box(300, 250, 26, 74, 104, 52, bevel=2.0)     # a box over the hole in the deck
    hull.box(300, 250, 26, 76, 106, 52)
    # The post with the lever, its face points to -X: a plate on two pipes, like SM_Post_Pipes. The conduit runs over the deck and up the frame to the motor
    s.box(318.5, -330, 124, 3, 40, 58, bevel=0.6, size=40).box(327.5, -330, 120, 15, 23, 32, bevel=1.0, size=20)
    for y in (-344, -316):
        s.tube(324.5, y, 83, 3.6, 166, 10, size=12).box(324.5, y, 3.4, 17, 17, 2.8, bevel=0.5, size=10)
    for z in (34, 88, 160):
        s.box(324.5, -330, z, 9, 36, 5, bevel=0.7, size=9)
    s.path([(327, -330, 106), (327, -330, 30), (332, -332, 12), (345, -340, 6), (372, -360, 6), (374, -400, 6), (374, -620, 6), (374, -646, 12), (374, -654, 34), (374, -654, 780), (366, -640, 806), (330, -560, 822), (330, -40, 840), (250, -30, 850), (-70, -30, 850)],
           2.4, 8, size=8)
    for z in range(120, 780, 160):
        s.box(374, -656, z, 14, 9, 4, size=9)
    hull.box(330, -330, 85, 28, 62, 170)
    return s, hull


def gantry_red(wreck=False):
    """What moves it and what it lifts with: carriages on the rails, the motor, the drum and the hook. And the edges that nobody should walk into."""
    s = Shape()
    for y in (-RAIL_Y, RAIL_Y):                     # wheels on the lower flange of the rail
        s.box(0, y, 846, 2 * HX + 60, 30, 40, bevel=2.0)
        for x in WHEELS_X:                          # what holds the wheels. They turn, so they are SM_Crane_Wheels of build_kit_fine.py
            for w in (-22, 22):
                s.box(x, y + w * 1.45, 872, 14, 5, 56)
    # Motor, and the drum of the hook, above head height
    s.box(-150, 0, 850, 170, 90, 90, bevel=4.0).tube(40, 0, 850, 44, 260, 20, pitch=90).tube(-90, 0, 850, 58, 10, 20, pitch=90).tube(170, 0, 850, 58, 10, 20, pitch=90)
    s.tube(300, 250, 832, 26, 60, 16, roll=90)
    if wreck:
        for x in (-HX + 26, HX - 26):
            for y in (-HY + 26, HY - 26):
                s.box(x, y, 190, 25.4, 25.4, 96, bevel=2.0)
        return s
    s.box(300, 250, -2040, 46, 60, 90, bevel=4.0).tube(300, 250, -2040, 34, 34, 18, roll=90)
    s.path([(300, 250, -2085), (300, 250, -2130), (300, 262, -2160), (300, 262, -2200), (300, 236, -2222), (300, 208, -2206), (300, 202, -2176)], 7, 10)
    for x in (-HX + 26, HX - 26):                   # sleeves around the feet of the frame
        for y in (-HY + 26, HY - 26):
            s.box(x, y, 190, 25.4, 25.4, 96, bevel=2.0)
    for y in (-HY + 1, HY - 1):                     # the edges of both openings
        s.box(0, y, -5, 2 * GATE + 20, 3, 14, bevel=0.6, size=14)
        for x in (-GATE + 2, GATE - 2):
            s.box(x, y * 0.989, 56, 5.8, 5.8, 109, bevel=0.6, size=10)
    s.box(300, 250, 54, 66, 96, 5, bevel=1.5)       # the lid of the box over the hole
    return s


def door_frame():
    """Angle irons, bolts and gussets instead of two posts with a beam."""
    s, hull = Shape(), Shape()
    for q in (-1, 1):
        x = q * 120
        s.box(x + q * 1.5, -28, 140, 3, 74, 280, bevel=0.6, size=30)                                    # in the opening
        s.box(x + q * 12, 10, 146, 24, 3, 292, bevel=0.6, size=24)                                     # and on the wall
        s.box(x + q * 23, 20, 146, 3, 20, 292, bevel=0.6, size=20)
        s.box(x + q * 13, 22, 4, 40, 34, 8, bevel=1.0, size=30)
        for z in range(24, 281, 32):
            s.tube(x + q * 12, 12.6, z, 2.2, 2.6, 6, roll=90, size=4)
        s.box(x - q * 16, -10, 264, 32, 3, 32, bevel=0.6, size=30)
        hull.box(x + q * 12, -10, 146, 24, 90, 292)
    s.box(0, -28, 281.5, 246, 74, 3, bevel=0.6, size=30).box(0, 10, 292, 290, 3, 24, bevel=0.6, size=24)
    s.box(0, -14, 0.7, 240, 92, 1.4, size=60)                                                           # a sheet of steel on the threshold
    hull.box(0, -10, 294, 288, 90, 28)
    return s, hull


def door_leaf():
    s = Shape()
    x, wide, y, high = 260, 250, 48, 288
    s.box(130, 42, 322, 540, 5, 15, bevel=0.6, size=15).box(130, 38, 330, 540, 13, 3, size=13)           # the rail of the door
    for v in (-128, -20, 90, 200, 310, 388):
        s.box(v, 24, 334, 9, 44, 9, bevel=0.8, size=9).box(v, 4, 330, 12, 4, 34, bevel=0.6, size=12)
    s.box(398, 42, 318, 6, 16, 30, bevel=1.0, size=16)
    s.box(x, y, 10 + high / 2, wide, 4, high, bevel=0.6, size=100)
    for q in (-1, 1):
        s.box(x + q * (wide / 2 - 6), y + 4, 10 + high / 2, 12, 5, high, bevel=0.6, size=12)
        s.box(x, y + 4, 10 + high / 2 + q * (high / 2 - 6), wide - 24, 5, 12, bevel=0.6, size=12)
        s.box(x + q * 62, y + 1, 312, 9, 5, 42, bevel=0.6, size=9).tube(x + q * 62, y, 334, 9, 6, 14, roll=90, size=18)       # it hangs on two rollers
    s.box(x, y + 4, 154, wide - 24, 5, 10, bevel=0.6, size=10)
    for q in (-1, 1):
        for z in (82, 226):
            s.box(x, y + 3.6, z, math.hypot(wide - 26, 134), 3, 7, pitch=q * math.degrees(math.atan2(134, wide - 26)), size=7)
    s.path([(x - 100, y + 6, 140), (x - 100, y + 15, 146), (x - 100, y + 15, 186), (x - 100, y + 6, 192)], 1.8, 8, size=8)
    return s


red_paint = existing('M_Crane_Red')


DRUM, BAND = 338.0, 296.0                           # radius of its teeth and of the smooth part the brake holds
GEAR, GEAR_TEETH, DRUM_TEETH = 236.6, 42, 60        # the gears that drive it
MESH_AT = 216.0                                     # degrees: where a gear touches the drum, seen from the gear


def drum():
    """The winch of the long lift, 10 m wide. Turns around its Z axis, origin in the middle. From 190 to 450 it is smooth, there the brake holds it."""
    s = Shape()
    turns = [(r, 39.4 * i + z) for i in range(-11, 5) for r, z in ((262, -19), (258.5, -11), (257, 0), (258.5, 11))]       # a groove for every turn, see winch() in rope_lib.py
    s.lathe(0, 0, 0, [(60, -500), (324, -500), (324, -468), (262, -462), (262, -455), *turns, (262, 178), (318, 186), (318, 196), (BAND, 200), (BAND, 440), (318, 444), (318, 454), (262, 458), (262, 462), (324, 468), (324, 500), (60, 500)], 40, size=300)
    s.tube(0, 0, 0, 46, 1330, 20)
    for side in (-1, 1):
        for i in range(8):
            a = math.tau * i / 8
            s.box(195 * math.cos(a), 195 * math.sin(a), side * 506, 230, 26, 16, yaw=math.degrees(a), bevel=2.0)
    for i in range(12):                             # bolts along the smooth part, so that one sees it turn
        a = math.tau * i / 12
        for z in (191, 449):
            s.box(318 * math.cos(a), 318 * math.sin(a), z, 10, 16, 16, yaw=math.degrees(a), size=12, bevel=2.0)
    return s


def arm():
    """Carries the rails of the gantry. Origin on the wall at the lower edge of the girder, which goes 2810 out along +X. The rails hang below it at 700 and 2700."""
    s = Shape()
    # What it stands on: a column on the wall, thick enough for the pipes and ribs there, with its bolts
    s.box(36, 0, 560, 72, 44, 1240, bevel=2.0, size=300).box(75, 0, 560, 6, 84, 1240, bevel=1.0, size=200)
    for z in (-52, 1172):
        s.box(39, 0, z, 90, 104, 16, bevel=1.5, size=100)
    for z in range(120, 1140, 140):
        for y in (-34, 34):
            s.tube(79.5, y, z, 3.4, 4, 6, pitch=90, size=7)
    # The girder: two flanges, a web, stiffeners, and a plate that closes its end
    for z, thick in ((3, 6), (66, 6)):
        s.box(1440, 0, z, 2730, 48, thick, bevel=0.8, size=300)
    s.box(1440, 0, 34.5, 2728, 6, 58, size=300)
    for x in range(200, 2760, 250):
        s.box(x, 0, 34.5, 3, 42, 57, size=34)
    s.box(2808, 0, 34, 6, 60, 82, bevel=0.8, size=70)
    for y in (-21, 21):
        for z in (6, 62):
            s.tube(2812.5, y, z, 3.0, 4, 6, pitch=90, size=6)
    # The tie from the end of the girder up to the column, in plates that are bolted to both, and what holds the girder to it in between
    a, b = (2600.0, 88.0), (110.0, 1100.0)
    long, lean = math.dist(a, b), math.degrees(math.atan2(b[1] - a[1], a[0] - b[0]))
    s.box((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2, long, 22, 34, pitch=-lean, bevel=2.0, size=300)
    for q, high in ((-1, 40), (1, 40)):
        s.box(2560, q * 13, 108, 240, 3, 84, bevel=0.6, size=80).box(150, q * 13, 1078, 170, 3, 130, bevel=0.6, size=90)
        for x, z in ((2470, 88), (2510, 88), (2610, 88), (2650, 88), (2520, 128), (2480, 142)):
            s.tube(x, q * 16, z, 3.0, 3.5, 6, roll=90, size=6)
        for x, z in ((106, 1120), (106, 1040), (170, 1082), (206, 1066)):
            s.tube(x, q * 16, z, 3.0, 3.5, 6, roll=90, size=6)
    for x, back in ((880, 0), (1740, 0)):
        top = a[1] + (a[0] - x) / (a[0] - b[0]) * (b[1] - a[1])
        s.box(x, 0, (69 + top) / 2, 15, 12, top - 69, size=60)
        s.box(x, 0, 76, 60, 30, 14, bevel=0.8, size=40)
        for q in (-1, 1):
            s.box(x, q * 13, top - 4, 70, 3, 52, bevel=0.6, size=40)
    s.box((880 + 1740) / 2, 0, 69 + 330 / 2, math.hypot(830, 310), 10, 13, pitch=math.degrees(math.atan2(310, 830)), size=60)
    # Clamps that hold the rails
    for x in (700, 2700):
        for q in (-1, 1):
            for y in (-15, 15):
                s.box(x + q * 34, y, -5, 14, 15, 24, bevel=0.8, size=14).box(x + q * 25, y, -15.5, 20, 13, 5, size=10)
                s.tube(x + q * 35, y, 8.2, 2.8, 4, 6, size=6)
    return s


def drum_rims():
    """The red rims with the teeth."""
    s = Shape()
    for side in (-1, 1):
        s.lathe(0, 0, side * 484, [(300, -22), (330, -22), (330, 22), (300, 22)], 40, size=300)
        for i in range(DRUM_TEETH):
            a = math.tau * i / DRUM_TEETH
            s.box(338 * math.cos(a), 338 * math.sin(a), side * 484, 20, 15, 34, yaw=math.degrees(a), bevel=1.5)
    return s


def gears():
    """Two gears on one axle that turn the drum, 968 apart. Turns around its Z axis, origin in the middle. The motor sits at the lower end of the axle."""
    s = Shape()
    for side in (-1, 1):
        z = side * 484
        s.lathe(0, 0, z, [(196, -20), (228, -20), (228, 20), (196, 20)], 40, size=300)
        s.lathe(0, 0, z, [(20, -34), (46, -34), (46, 34), (20, 34)], 20, size=60)
        for i in range(6):
            a = math.tau * i / 6
            s.box(122 * math.cos(a), 122 * math.sin(a), z, 164, 30, 16, yaw=math.degrees(a), size=30, bevel=2.0)
        for i in range(GEAR_TEETH):
            a = math.radians(MESH_AT) + math.tau * (i + 0.5) / GEAR_TEETH
            s.box(GEAR * math.cos(a), GEAR * math.sin(a), z, 20, 15, 34, yaw=math.degrees(a), bevel=1.5)
    s.tube(0, 0, -90, 15, 1240, 16, size=60)
    for z in (-690, -664):                          # where the motor holds it
        s.tube(0, 0, z, 44, 20, 20, size=60)
    for i in range(6):
        a = math.tau * i / 6
        s.tube(33 * math.cos(a), 33 * math.sin(a), -677, 5, 56, 8, size=10)
    return s


def hanger():
    """Carries the axle of the gears from above. Origin on the axle, which runs along X. 330 high."""
    s = Shape()
    s.box(0, 0, 0, 46, 74, 74, bevel=5.0).tube(0, 0, 0, 30, 66, 18, pitch=90)
    for side in (-1, 1):
        s.box(0, side * 58, 178, 24, 22, 330, roll=side * 11, bevel=2.0)
        s.box(0, side * 40, 6, 30, 26, 90, bevel=2.0)
    s.box(0, 0, 326, 60, 240, 14, bevel=1.5).box(0, 0, 150, 16, 96, 16, bevel=1.5)
    return s


def motor():
    """Hangs from the ceiling. Its axle runs along X and comes out at -X, 330 below the plate it hangs from. Origin on the axle, in the middle."""
    s = Shape()
    s.tube(0, 0, 0, 92, 250, 28, pitch=90)
    for i in range(24):                             # ribs against the heat
        a = math.tau * i / 24
        s.box(0, 96 * math.cos(a), 96 * math.sin(a), 210, 4, 16, roll=-math.degrees(a) + 90, size=9)
    for x, q, wide in ((-122, 104, 22), (122, 104, 22), (-142, 78, 24), (146, 84, 34), (170, 60, 20)):
        s.tube(x, 0, 0, q, wide, 28, pitch=90, size=60)
    s.tube(-178, 0, 0, 20, 60, 16, pitch=90, size=40).tube(-200, 0, 0, 44, 20, 20, pitch=90, size=60)
    s.box(20, 98, 40, 110, 56, 70, size=40, bevel=3.0)                                             # where its cables go in
    for x in (0, 26, 52):
        s.path([(x, 118, 72), (x, 122, 130), (x + 4, 108, 220), (x + 6, 100, 326)], 5, 8, size=12)
    for x in (-96, 96):
        for side in (-1, 1):
            s.box(x, side * 92, 160, 18, 12, 340, size=20, bevel=1.5)
            s.box(x, side * 80, -30, 20, 40, 14, size=20, bevel=1.5)
        s.tube(x, 0, 0, 99, 18, 28, pitch=90, size=60)
        s.box(x, 0, 326, 40, 250, 14, size=30, bevel=1.5)
    return s


ARMS = (-92, 92)                                    # the arms of the brake, across its width


def shoe():
    """One half of the brake. +X points to the drum, origin in the middle of its face. It stands on the floor, 600 below, and reaches over the drum."""
    s = Shape()
    n = 9
    for i in range(n):
        a = math.radians(-38 + 76 * (i + 0.5) / n)
        s.box(BAND - 324 * math.cos(a), 0, 324 * math.sin(a), 38, 216, 2 * 344 * math.tan(math.radians(38 / n)) + 1, pitch=-math.degrees(a), bevel=2.0, size=60)
        for y in ARMS:
            s.box(BAND - 352 * math.cos(a), y, 352 * math.sin(a), 26, 16, 2 * 366 * math.tan(math.radians(38 / n)) + 1, pitch=-math.degrees(a), size=30)
    for y in ARMS:
        s.box(-92, y, -86, 52, 30, 1010, bevel=3.0, size=120)                                       # from the floor to over the drum
        s.box(-92, y * 1.02, -592, 120, 44, 16, bevel=2.0)
        for z in (-190, 190):
            s.box(-36, y, z * 1.0, 100, 22, 34, pitch=-14 if z > 0 else 14, bevel=2.0)
        s.tube(-92, y, 0, 30, 46, 18, roll=90, size=40).tube(-92, y, 392, 26, 46, 18, roll=90, size=40)
    s.tube(-92, 0, 0, 13, 230, 14, roll=90, size=40).tube(-92, 0, 392, 13, 230, 14, roll=90, size=40)
    s.box(-92, 0, -330, 36, 160, 40, bevel=2.0, size=60).box(-92, 0, 250, 36, 160, 40, bevel=2.0, size=60)
    s.tube(4, 0, 392, 13, 200, 14, pitch=90, size=40)                                                # half of the rod over the drum, it ends in what pulls both halves together
    s.tube(-58, 0, 392, 24, 40, 14, pitch=90, size=40)
    return s


def shoe_lining():
    """What it grips with, black."""
    s = Shape()
    n = 9
    for i in range(n):
        a = math.radians(-36 + 72 * (i + 0.5) / n)
        s.box(BAND - 302 * math.cos(a), 0, 302 * math.sin(a), 9, 204, 2 * 307 * math.tan(math.radians(36 / n)) - 1.5, pitch=-math.degrees(a), size=30)
    return s


def brake_rod():
    """From the wall with the lever to the brake: 560 long along +X, origin where it goes into the wall. The first 90 slide into it."""
    s = Shape().tube(280, 0, 0, 11, 560, 16, pitch=90, size=40)
    for x in (60, 545):
        s.tube(x, 0, 0, 19, 34, 16, pitch=90, size=40)
    s.box(556, 0, 0, 40, 34, 46, bevel=3.0)
    return s


def brake_spring():
    """Over the drum: the box with the spring that holds both halves of the brake together. The rods run into it along X. Origin in its middle."""
    s = Shape().box(0, 0, 0, 170, 60, 60, bevel=4.0)
    for x in (-88, 88):
        s.tube(x, 0, 0, 26, 22, 18, pitch=90, size=40)
    for y in (-34, 34):
        s.box(0, y, 0, 190, 8, 30, bevel=1.0)
    return s


def engine():
    """A generator that nobody will start again: 340 long along X, 180 wide, 210 high. Origin on the floor, in the middle."""
    s, hull = Shape(), Shape().box(0, 0, 100, 340, 180, 200)
    s.box(0, 0, 14, 340, 170, 28, bevel=3.0, size=100).box(0, 0, 36, 320, 130, 18, bevel=2.0, size=60)
    s.tube(-40, 0, 116, 74, 170, 28, pitch=90, size=120)
    for i in range(20):
        a = math.tau * i / 20
        s.box(-40, 77 * math.cos(a), 116 + 77 * math.sin(a), 150, 3.4, 14, roll=-math.degrees(a) + 90, size=8)
    for x, q, wide in ((-134, 82, 18), (54, 82, 18), (74, 50, 24), (-150, 56, 16)):
        s.tube(x, 0, 116, q, wide, 28, pitch=90, size=60)
    s.tube(112, 0, 116, 92, 26, 32, pitch=90, size=120).tube(112, 0, 116, 30, 60, 18, pitch=90, size=40)          # its flywheel
    s.tube(0, 0, 116, 12, 330, 14, pitch=90, size=40)
    for y in (-1, 1):
        s.box(150, y * 26, 66, 26, 22, 80, bevel=2.0, size=40)
        s.box(-40, y * 70, 52, 170, 30, 24, bevel=2.0, size=40)
    s.box(-40, 0, 204, 90, 60, 26, bevel=3.0, size=40)
    for y in (-18, 0, 18):
        s.path([(-60, y, 214), (-70, y, 236), (-100, y * 1.4, 226), (-150, y * 2.6, 120), (-166, y * 3, 6)], 3.6, 8, size=8)
    s.tube(-10, 0, 228, 3, 30, 8, size=8).tube(-10, 0, 244, 9, 4, 14, size=10)
    return s, hull


# The signs and the plan. Red relief on a dark plate, they face +X
def frame(s, wide, high, edge=8.0):
    s.box(2, 0, 0, 4, wide, high, bevel=1.0, size=200)
    for q in (-1, 1):
        s.box(4, 0, q * (high / 2 - edge / 2), 8, wide, edge, bevel=1.0, size=30).box(4.2, q * (wide / 2 - edge / 2), 0, 8, edge, high - 2 * edge, bevel=1.0, size=30)
        for y in (-1, 1):
            s.tube(9, y * (wide / 2 - edge / 2), q * (high / 2 - edge / 2), 2.4, 3, 8, pitch=90, size=5)
    return s


def ring(s, y, z, radius, wide, sides=28, x=6.0):
    m = math.tan(math.pi / sides)
    for i in range(sides):
        a = math.tau * (i + 0.5) / sides
        s.box(x + 0.2 * (i % 2), y + radius * math.cos(a), z + radius * math.sin(a), 5, 2 * (radius + wide / 2) * m + 0.4, wide, roll=-math.degrees(a) + 90, size=20)


def stroke(s, p, q, wide=6.0, x=6.0):
    s.box(x, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 5, math.dist(p, q), wide, roll=-math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), size=20)


def winch_sign(s, y, z, k, x=6.0):
    """The drum between the two halves of its brake. `k`: size, 1 is 120 wide"""
    ring(s, y, z, 30 * k, 9 * k, x=x)
    s.tube(x, y, z, 6 * k, 5, 14, pitch=90, size=20)
    for side in (-1, 1):
        for i in range(5):
            a = math.radians(-44 + 22 * i)
            s.box(x + 0.3, y + side * 45 * k * math.cos(a), z + 45 * k * math.sin(a), 5, 11 * k, 18.5 * k, roll=-side * math.degrees(a), size=20)
        stroke(s, (y + side * 50 * k, z), (y + side * 66 * k, z), 8 * k, x - 0.4)


def lift_sign(s, y, z, k, x=6.0, rope=40.0):
    """The cage on its rope. `k`: size, 1 is 60 wide"""
    for q in (-1, 1):
        stroke(s, (y + q * 28 * k, z - 40 * k), (y + q * 28 * k, z + 36 * k), 7 * k, x)
        stroke(s, (y - 31 * k, z + q * 38 * k - 2 * k), (y + 31 * k, z + q * 38 * k - 2 * k), 8 * k, x + 0.3)
        stroke(s, (y + q * 26 * k, z + 40 * k), (y, z + 62 * k), 5 * k, x - 0.3)
    stroke(s, (y, z + 60 * k), (y, z + (62 + rope) * k), 5 * k, x + 0.2)
    s.tube(x, y, z + 12 * k, 7 * k, 5, 14, pitch=90, size=20)                                     # and somebody in it
    s.box(x, y, z - 13 * k, 5, 16 * k, 32 * k, size=20, bevel=1.5)


# The plan beside the upper lever, 560 x 300: from the winch at the right over two wheels to the cage at the left. y runs to the left when one looks at it
PLAN_WINCH, PLAN_CAGE = (-190, -62), (206, -80)
PLAN_ROPE = [(-190, 4), (-190, 92), (-150, 118), (170, 118), (206, 92), (206, 20)]


def plan_shaft():
    """Behind the plan, thin and dark like the plate: the walls and floors that the rope passes. The cage hangs in the shaft in the middle of them."""
    s = Shape()
    for y in (146, 266):
        stroke(s, (y, -138), (y, 60), 3, 4.6)
    for z in (-110, -80, -50, -20, 10, 40):
        stroke(s, (120, z), (146, z), 2.5, 4.4)
    for y in (-262, -118):
        stroke(s, (y, -138), (y, 60), 3, 4.6)
    stroke(s, (-262, -128), (-118, -128), 3, 4.4)
    for i in range(9):                                                                             # the shaft between both
        stroke(s, (-100 + 26 * i, -138), (-100 + 26 * i, -96 + 23 * (i * 5 % 4)), 2.5, 4.4)
    stroke(s, (-112, -128), (140, -128), 3, 4.8)
    return s


def plan():
    s = Shape()
    winch_sign(s, *PLAN_WINCH, 1.0)
    lift_sign(s, *PLAN_CAGE, 1.35, rope=6)
    for p, q in zip(PLAN_ROPE, PLAN_ROPE[1:]):
        stroke(s, p, q, 5)
    for y, z in ((-168, 96), (188, 96)):
        ring(s, y, z, 20, 6, 18, x=6.6)
    return s


def bearing():
    """Holds the axle of the drum. Origin at its foot, the axle runs along X, 600 above it."""
    s = Shape().box(0, 0, 20, 150, 520, 40, bevel=4.0)
    for side in (-1, 1):
        s.box(0, side * 130, 300, 90, 60, 590, roll=side * 14, bevel=4.0)
    s.box(0, 0, 330, 70, 210, 36, bevel=3.0)
    s.tube(0, 0, 600, 96, 130, 24, pitch=90).tube(0, 0, 600, 66, 160, 20, pitch=90)
    return s


def sheave():
    """A wheel that turns a rope. It turns around Y, origin in its middle, radius 90."""
    s = Shape().lathe(0, 0, 0, [(20, -16), (96, -16), (96, -11), (84, -4), (84, 4), (96, 11), (96, 16), (20, 16)], 28, size=90)
    m = Shape()
    m.path([(90 * math.cos(math.tau * i / 28), y, 90 * math.sin(math.tau * i / 28)) for y in (0,) for i in range(29)], 10, 10, size=90)
    for i in range(5):
        a = math.tau * i / 5
        m.box(45 * math.cos(a), 0, 45 * math.sin(a), 84, 12, 14, pitch=math.degrees(a), size=40)
    return m.tube(0, 0, 0, 16, 60, 14, roll=90)


def add(name, shape, material, collision=None, **more):
    meshes[name] = static_mesh(name, shape, material, collision, **more)


shape, hull = gantry()
add('SM_Crane_Gantry', shape, deck, hull, meters=True, thin=5.0)
add('SM_Crane_Gantry_Red', gantry_red(), red_paint, meters=True, thin=5.0)
shape, hull = gantry(True)
add('SM_Crane_Wreck', shape, deck, hull, meters=True, thin=5.0)
add('SM_Crane_Wreck_Red', gantry_red(True), red_paint, meters=True, thin=5.0)
shape, hull = door_frame()
add('SM_Crane_Door_Frame', shape, metal, hull, thin=3.0)
add('SM_Crane_Door_Leaf', door_leaf(), red_paint, Shape().box(260, 50, 154, 250, 14, 288), thin=3.0)
add('SM_Crane_Drum', drum(), metal, Shape().tube(0, 0, 0, 335, 1000, 16), thin=8.0)
add('SM_Crane_Arm', arm(), metal, thin=8.0)
add('SM_Crane_Bolt', Shape().tube(1.4, 0, 0, 6.5, 2.8, 12, pitch=90, size=12).tube(4.4, 0, 0, 4.2, 5, 6, pitch=90, size=8), metal)       # on a wall that looks to +X
# build_kit_fine.py makes SM_Crane_Drum_Rope and SM_Crane_Drum_Rims, SM_Crane_Gears and SM_Crane_Sheave, drum_rims(), gears() and sheave() are their first versions
add('SM_Crane_Hanger', hanger(), metal)
add('SM_Crane_Motor', motor(), metal)
add('SM_Crane_Shoe', shoe(), red, thin=8.0)
add('SM_Crane_Shoe_Lining', shoe_lining(), existing('M_Cable'))
add('SM_Crane_Brake_Rod', brake_rod(), red, thin=6.0)
add('SM_Crane_Brake_Spring', brake_spring(), metal)
shape, hull = engine()
add('SM_Crane_Engine', shape, metal, hull)
plates = {'Brake': (200, 150, lambda s: winch_sign(s, 0, 0, 1.25)), 'Lift': (130, 190, lambda s: lift_sign(s, 0, -22, 1.2, rope=16))}
for name, (wide, high, draw) in plates.items():      # signs: the plate, and what is on it
    parts = Shape()
    draw(parts)
    add(f'SM_Crane_Sign_{name}', frame(Shape(), wide, high), metal)
    add(f'SM_Crane_Sign_{name}_Red', parts, red)
add('SM_Crane_Plan', frame(Shape(), 560, 300, 12.0), metal)
add('SM_Crane_Plan_Red', plan(), red)
add('SM_Crane_Plan_Shaft', plan_shaft(), metal)
add('SM_Crane_Bearing', bearing(), metal, Shape().box(0, 0, 330, 110, 400, 660))
RESULT = report(meshes)
