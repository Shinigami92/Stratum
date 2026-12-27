"""A tower of pipes and stairs that stands free in front of a wall of the shaft, in /Game/Stratum/Greybox (place_shaft.py). Nobody reaches it, one sees it from 50 m and more:
a large dark shape in front of the mist, whose stairs and railings tell how large everything is. Units are cm. Safe to run again. Run build_kit.py first.

  SM_Shaft_Riser        20 m of it: four posts, two floors, four flights of stairs, three pipes. Origin: its middle, at the lower end. +X away from the wall. Pieces fit on top of each other
  SM_Shaft_Riser_Arm    what holds it: two beams and a strut from its back, ARM long, with a gangway on top. Its walking surface is as high as the origin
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
from kit_lib import Shape, existing, report, static_mesh

HIGH, DEEP, WIDE = 2000.0, 190.0, 270.0         # of one piece, and half of its sides
ARM = 1500.0
metal = existing('M_Rim_Iron')
meshes = {}


def railing(s, x0, y0, x1, y1, z):
    """Along X or Y. Thicker than one that somebody stands at, or it would be gone from where one sees it."""
    long, along_x = max(abs(x1 - x0), abs(y1 - y0)), abs(x1 - x0) > abs(y1 - y0)
    for up in (56, 108):
        s.box((x0 + x1) / 2, (y0 + y1) / 2, z + up, long if along_x else 5, 5 if along_x else long, 5, size=60)
    n = max(round(long / 170), 1)
    for i in range(n + 1):
        s.box(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, z + 54, 6, 6, 108, size=50)


def riser():
    s = Shape()
    for x in (-DEEP, DEEP):
        for y in (-WIDE, WIDE):
            s.box(x, y, HIGH / 2, 30, 30, HIGH, size=2000)
    for z in (0.0, 1000.0):
        for x in (-DEEP, DEEP):
            s.box(x, 0, z + 480, 18, 2 * WIDE - 30, 24, size=400)                              # between the floors
        for y in (-WIDE, WIDE):
            s.box(0, y, z + 480, 2 * DEEP - 30, 18, 24, size=400)
        s.box(0, 0, z - 9, 2 * DEEP + 60, 2 * WIDE + 60, 14, size=900)                        # a floor, a little larger than the frame
        for y in (-WIDE, WIDE):                                                                # crossed bars in both sides
            for turn in (-1, 1):
                for low in (0, 500):
                    s.box(0, y + 5 * turn, z + low + 238, math.hypot(2 * DEEP, 460), 9, 14, pitch=turn * math.degrees(math.atan2(460, 2 * DEEP)), size=200)
        # Two flights in front of it, with a landing halfway
        x, run, rise = DEEP + 92, 2 * WIDE - 110, 500.0
        for k in (0, 1):
            way, low = 1 - 2 * k, z + k * rise
            lean = -way * math.degrees(math.atan2(rise, run))
            long = math.hypot(run, rise)
            for off in (-46, 46):
                s.box(x + off, 0, low + rise / 2 - 6, 8, long, 26, roll=lean, size=600)
            for i in range(14):
                q = (i + 0.5) / 14
                s.box(x, way * run * (q - 0.5), low + rise * q - 2, 84, 30, 5, size=45)
            s.box(x + 46, 0, low + rise / 2 + 98, 5, long, 5, roll=lean, size=120)
            for q in (0.08, 0.36, 0.64, 0.92):
                s.box(x + 46, way * run * (q - 0.5), low + rise * q + 48, 5, 5, 100, size=60)
        for y, top in ((-WIDE + 5, z), (WIDE - 5, z + rise)):
            s.box(x, y - 30 if y < 0 else y + 30, top - 8, 112, 118, 13, size=300)
            railing(s, x + 52, y - 85 if y < 0 else y - 25, x + 52, y + 25 if y < 0 else y + 85, top)
            railing(s, x - 50, y - 86 if y < 0 else y + 86, x + 50, y - 86 if y < 0 else y + 86, top)
        for y in (-WIDE - 24, WIDE + 24):
            railing(s, -DEEP - 20, y, DEEP + 20, y, z)
    for x, y, radius in ((-70, -120, 92), (40, 72, 66), (-95, 150, 48)):                       # what it is there for
        s.tube(x, y, HIGH / 2, radius, HIGH, 16, size=2000)
        for z in (240, 760, 1240, 1760):
            s.tube(x, y, z, radius + 13, 15, 16, size=150)
    return s


def arm():
    s = Shape()
    middle = -DEEP - ARM / 2
    for y in (-150, 150):
        s.box(middle, y, -46, ARM, 26, 52, size=1000)
        s.box(middle + 40, y, -46 - 330, math.hypot(ARM - 80, 620), 22, 30, pitch=math.degrees(math.atan2(620, ARM - 80)), size=700)
    for i in range(6):
        s.box(-DEEP - ARM * (i + 0.5) / 6, 0, -40, 18, 274, 20, size=200)
    s.box(middle, 0, -12, ARM, 300, 10, size=700)
    for y in (-140, 140):
        railing(s, -DEEP - ARM, y, -DEEP - 24, y, -6)
    s.tube(middle, -70, -115, 40, ARM, 12, pitch=90, size=600)
    return s


meshes['SM_Shaft_Riser'] = static_mesh('SM_Shaft_Riser', riser(), metal)
meshes['SM_Shaft_Riser_Arm'] = static_mesh('SM_Shaft_Riser_Arm', arm(), metal)
RESULT = report(meshes)
