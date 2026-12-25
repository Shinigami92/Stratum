"""Meshes that only the station in the pillar uses (place_power.py). Units are cm. Safe to run again. Run build_kit.py and build_kit_shaft_look.py first.

  SM_Power_Bundle       10 m of the thick bundle in the middle: cables wound around each other. Origin at its lower end, pieces fit on top of each other
  SM_Power_Rack         a frame with four big glass bulbs that turn the current, 300 wide and 262 high. Back at x = 0, +X to the room, origin on the floor.
  SM_Power_Bulbs        their glass, SM_Power_Arc the arc that burns in one of them. Origin of the arc: the foot of its bulb (see BULBS)
  SM_Power_Glow         a thin ring of light around an insulator, only there while it carries current. Origin at the foot of the insulator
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
importlib.reload(kit_lib)
from kit_lib import Shape, existing, report, static_mesh

concrete, metal, deck = existing('M_Concrete'), existing('M_Metal'), existing('M_Deck')
WELL, FLOOR = 506, 1185         # radius of the hole in the floor of the station, and of the floor
meshes = {}


def station_floor():
    """A round floor with a hole. Origin: middle of the circle, on the walking surface."""
    s = Shape()
    s.lathe(0, 0, 0, [(FLOOR, 0), (1010, 0), (1008, -2), (992, -2), (990, 0), (760, 0), (758, -2), (742, -2), (740, 0), (560, 0), (556, 3), (WELL, 3), (WELL, -40), (FLOOR, -40)], 72, size=100)
    hull = Shape()
    wide = 2 * FLOOR * math.tan(math.radians(7.5)) + 2
    for i in range(24):
        a = math.radians(15 * i + 7.5)
        r = (WELL + FLOOR) / 2 + 2
        hull.box(r * math.cos(a), r * math.sin(a), -20, FLOOR - WELL - 4, wide, 40, yaw=15 * i + 7.5)
    return s, hull


def lid():
    """One half of the lid over the hole, x from 0 to its rim. It slides along +X below the floor. Origin: middle of the circle, on top of the floor."""
    s, hull = Shape(), Shape()
    n = 10
    for i in range(n):
        y0, y1 = -WELL + 2 * WELL * i / n, -WELL + 2 * WELL * (i + 1) / n
        near = 0.0 if y0 <= 0 <= y1 else min(abs(y0), abs(y1))
        reach = math.sqrt(WELL ** 2 - near ** 2)
        s.box(reach / 2 + 1, (y0 + y1) / 2, -48.5, reach, (y1 - y0) - 1.6, 9, bevel=1.0, size=60)
        hull.box(reach / 2 + 1, (y0 + y1) / 2, -49, reach, y1 - y0, 14)
    s.box(6, 0, -46, 9, 2 * WELL - 30, 9, bevel=1.0, size=30)          # the edge where the halves meet
    for x in (120, 270):
        s.box(x, 0, -56, 14, 2 * math.sqrt(WELL ** 2 - x ** 2) - 20, 7, size=14)
    return s, hull


def board(seed, alive):
    """A tall switch board of 240 x 330, back at x = 0, +X to the room. Origin on the floor. Nothing on it can be read."""
    r = random.Random(seed)
    s = Shape().box(22, 0, 165, 44, 240, 330, size=200)
    s.box(27, 0, 12, 56, 246, 24, bevel=1.5).box(27, 0, 324, 56, 246, 18, bevel=1.5)
    for y in (-120, -40, 40, 120):
        s.box(47, y, 168, 8, 7, 292, bevel=0.8)
    for i in range(3):
        y = -80 + 80 * i
        z = 40
        while z < 290:
            high = r.choice((34, 46, 62))
            high = min(high, 304 - z)
            if high < 20:
                break
            kind = r.random()
            s.box(45.5, y, z + high / 2, 5, 66, high - 5, bevel=0.8)
            if kind < 0.35:                     # a row of knife switches
                for k in range(3):
                    s.box(54, y - 20 + 20 * k, z + high / 2, 12, 3, min(high - 14, 26), pitch=r.choice((-24, 24)), bevel=0.4)
            elif kind < 0.65:                   # round windows of gauges without a scale
                for k in range(2):
                    s.tube(49, y - 16 + 32 * k, z + high / 2, min(11, high / 2 - 5), 5, 18, pitch=90)
                    s.tube(51.8, y - 16 + 32 * k, z + high / 2, 1.6, 1.4, 8, pitch=90)
            elif kind < 0.85:                   # slots for air
                for k in range(int((high - 12) // 6)):
                    s.box(48.6, y, z + 9 + 6 * k, 2.4, 52, 2.2, size=2.2)
            else:
                s.box(50, y + 20, z + high / 2, 6, 5, 14, bevel=0.6)
            z += high
    for y in (-70, -10, 55):                    # cables out of the top
        s.path([(20, y, 326), (18, y + 2, 370), (10, y + 5, 420), (4, y + 6, 520)], r.uniform(3.5, 6), 8)
    return s


def insulator():
    """Stack of discs that carries a cable. Origin at its foot, 95 high."""
    profile = [(14, 0), (14, 6), (7, 8)]
    for i in range(5):
        z = 12 + 14 * i
        profile += [(6, z), (15 - i, z + 3), (15 - i, z + 5), (6, z + 9)]
    profile += [(5, 84), (8, 86), (8, 95), (0.3, 95.1)]
    return Shape().lathe(0, 0, 0, profile, 16, smooth=False)


def bundle():
    """Cables that wind around each other. After 10 m each one is where another one began, so the pieces fit."""
    s = Shape()
    n, high = 9, 1000
    for i in range(n):
        line = []
        for k in range(17):
            t = math.tau * (i / n + 5 / n * k / 16)
            line.append((43 * math.cos(t), 43 * math.sin(t), high * k / 16))
        s.path(line, 14.5 if i % 3 else 11.5, 9, size=26)
    s.tube(0, 0, high / 2, 33, high, 12)
    for i, z in enumerate((120, 470, 830)):                                     # straps
        s.tube(0, 0, z, 60, 13, 20, size=30)
        s.box(61 * math.cos(2.1 * i), 61 * math.sin(2.1 * i), z, 12, 20, 19, yaw=math.degrees(2.1 * i), bevel=1.0, size=16)
    return s


BULBS = [(34, y, 92) for y in (-105, -35, 35, 105)]             # foot of the glass in the rack


def rack():
    s = Shape()
    for y in (-146, 146):
        for x in (6, 60):
            s.box(x, y, 131, 7, 7, 262, bevel=0.6, size=9)
    for z, thick in ((8, 9), (84, 7), (256, 7)):
        for x in (6, 60):
            s.box(x, 0, z, 6, 288, thick, bevel=0.6, size=9)
        for y in (-146, 146):
            s.box(33, y, z, 50, 6, thick, bevel=0.6, size=9)
    s.box(33, 0, 46, 46, 276, 60, bevel=1.5, size=60)                           # the transformers below
    for i in range(9):
        s.box(57.5, -120 + 30 * i, 46, 3, 4, 50, size=4)
    s.box(5, 0, 170, 3, 286, 160, size=100)
    for x, y, z in BULBS:
        s.tube(x, y, z - 1, 12, 8, 14, size=16)
        for t in (-1, 1):                                                       # its arms are fed from the back and from above
            s.path([(x, y + 15 * t, z + 74), (x - 5, y + 19 * t, z + 98), (x - 15, y + 19 * t, z + 128), (x - 25, y + 17 * t, z + 164)], 1.5, 6, size=6)
        s.tube(x, y, 246, 4, 20, 8, size=8)
        s.tube(x, y, 214, 1.6, 50, 6, size=6)
    return s


def bulb(s, x, y, z):
    """A glass like a pear that stands on its head, with two short arms."""
    s.lathe(x, y, z, [(8, 0), (9, 5), (17, 14), (25, 28), (29, 44), (27, 60), (20, 75), (11, 88), (6, 98), (0.3, 101)], 14, smooth=True, size=40)
    for t in (-1, 1):
        s.path([(x, y + 17 * t, z + 40), (x, y + 24 * t, z + 50), (x, y + 24 * t, z + 63), (x, y + 17 * t, z + 74)], 4.5, 7, size=9)


def arc():
    """What burns in a bulb: a bright pool below, and arms of light that run to the arms of the glass. It lies on the glass, because one can't look through that one."""
    s = Shape()
    s.lathe(0, 0, 0, [(17.6, 13.5), (25.8, 27.5), (26.6, 30), (18.4, 13.0)], 14, size=30)
    for i in range(7):
        t = math.tau * i / 7 + 0.3
        c, d = math.cos(t), math.sin(t)
        s.path([(26.2 * c, 26.2 * d, 27), (29.8 * math.cos(t + 0.12), 29.8 * math.sin(t + 0.12), 43), (27.8 * math.cos(t + 0.02), 27.8 * math.sin(t + 0.02), 59), (20.6 * math.cos(t + 0.16), 20.6 * math.sin(t + 0.16), 75)],
               0.9 if i % 2 else 1.4, 5, size=14)
    for z, r in ((87, 11.8), (43, 29.7)):
        s.lathe(0, 0, 0, [(r, z), (r + 0.5, z + 1.6), (r - 0.4, z + 3.2)], 14, size=20)
    return s


def glow():
    s = Shape()
    for k in range(3):
        z = 12 + 14 * (k + 1)
        s.lathe(0, 0, 0, [(15.4 - k - 1, z + 1.8), (16.4 - k - 1, z + 4), (15.4 - k - 1, z + 6.2)], 12, size=30)
    return s


def add(name, shape, material, collision=None, **more):
    meshes[name] = static_mesh(name, shape, material, collision, **more)


shape, hull = station_floor()
add('SM_Power_Floor', shape, concrete, hull, lods=False)
shape, hull = lid()
add('SM_Power_Lid', shape, metal, hull, thin=4.0)
add('SM_Power_Board_A', board(3, True), metal, Shape().box(25, 0, 165, 50, 244, 330), thin=2.0)
add('SM_Power_Board_B', board(8, False), metal, Shape().box(25, 0, 165, 50, 244, 330), thin=2.0)
add('SM_Power_Insulator', insulator(), existing('M_Power_Ceramic'), thin=3.0)
add('SM_Power_Bundle', bundle(), existing('M_Cable'), Shape().tube(0, 0, 500, 60, 1000, 8))
add('SM_Power_Rack', rack(), metal, Shape().box(33, 0, 131, 66, 300, 262), thin=5.0)
glass = Shape()
for spot in BULBS:
    bulb(glass, *spot)
add('SM_Power_Bulbs', glass, existing('M_Power_Glass'))
add('SM_Power_Arc', arc(), existing('M_Power_Arc'))
add('SM_Power_Glow', glow(), existing('M_Power_Arc'))
RESULT = report(meshes)
