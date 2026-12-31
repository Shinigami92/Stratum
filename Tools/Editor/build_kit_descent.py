"""Meshes for the long lift (place_descent.py). Units are cm. Safe to run again. Run build_kit.py, build_kit_shaft2.py and build_surfaces.py first.

  SM_Descent_Axle      the drive shaft that turns in the funnel to the hall of the wheel: AXLE long along +Z from its near end, radius 62, with a clutch at both ends and a collar with
                       bolts at every bearing. Three keys run along it, so that one sees it turn
  SM_Descent_Bearing   what it lies in: a split housing with a cap and four bolts. Origin on the axis of the shaft, which runs along X. 118 from there down to its foot
  SM_Descent_Hatch     a door in the wall of the shaft that nobody opens any more, passed in a second: slab, frame, leaf, step and a hood. Back at x = 0, faces +X, sticks out 66. Origin in the middle of
                       its foot, 150 wide and 262 high
"""
import importlib
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import kit_lib
importlib.reload(kit_lib)
import round_lib
importlib.reload(round_lib)
import fine_lib
importlib.reload(fine_lib)
from fine_lib import ALWAYS, Fine
from kit_lib import Shape, existing, report, static_mesh

AXLE, FIRST, APART, BEARINGS = 7000.0, 560.0, 1300.0, 5          # as in place_descent.py: length, the first bearing, from one to the next
BORE = 62.0


def axle():
    s = Fine()
    collars = [FIRST + APART * i for i in range(BEARINGS)]
    profile = [(0.0, 0.0), (BORE + 16, 0.0), (BORE + 20, 4.0), (BORE + 20, 30.0), (BORE + 2, 36.0), (BORE, 40.0)]
    for z in collars:                       # polished where it runs, with a ring on both sides of the bearing
        for side in (-1, 1):
            a, b = sorted((z + side * 62, z + side * 80))
            profile += [(BORE, a - 3), (BORE + 13, a), (BORE + 13, b), (BORE, b + 3)]
        if z != collars[-1]:                # half way to the next one two pieces meet
            m = z + APART / 2
            profile += [(BORE, m - 34), (BORE + 24, m - 31), (BORE + 26, m - 28), (BORE + 26, m - 3), (BORE + 22, m), (BORE + 26, m + 3), (BORE + 26, m + 28), (BORE + 24, m + 31), (BORE, m + 34)]
    profile += [(BORE, AXLE - 40), (BORE + 2, AXLE - 36), (BORE + 20, AXLE - 30), (BORE + 20, AXLE - 4), (BORE + 16, AXLE), (0.0, AXLE)]
    s.lathe(0, 0, 0, profile, 32, size=ALWAYS)
    s.nuts(8, 48, 0.0, 9, -7, size=20)
    s.nuts(8, 48, AXLE, 9, 7, size=20)
    for i, z in enumerate(collars[:-1]):
        m = z + APART / 2
        for side in (-1, 1):
            s.nuts(10, BORE + 13, m + side * 31, 7, side * 6, size=14)
        for k in range(3):                  # keys
            a = math.tau * k / 3
            for z0, z1 in ((z + 96, m - 46), (m + 46, z + APART - 96)):
                s.box((BORE + 3) * math.cos(a), (BORE + 3) * math.sin(a), (z0 + z1) / 2, 12, 17, z1 - z0, yaw=math.degrees(a), bevel=1.0, size=300)
    return s


def bearing():
    s = Shape()
    s.box(0, 0, -98, 118, 250, 40, bevel=2.5, size=80)
    s.box(0, 0, -48, 96, 178, 70, bevel=3.0, size=80)
    for y in (-1, 1):
        s.box(0, y * 92, -4, 90, 44, 22, bevel=2.0, size=50).box(0, y * 92, 20, 90, 44, 22, bevel=2.0, size=50)
        for x in (-28, 28):
            s.tube(x, y * 97, 36, 6.5, 14, 6, size=14).tube(x, y * 97, 47, 3.6, 12, 8, size=8)
        s.box(0, y * 112, -98, 90, 12, 62, bevel=1.5, size=30)
        for x in (-44, 44):
            s.tube(x, y * 108, -74, 5.5, 10, 6, size=12)
    # The cap: half a ring over the shaft, in five pieces
    for i in range(5):
        a = math.radians(18 + 36 * i)
        s.box(0, 78 * math.cos(a), 78 * math.sin(a), 92, 54, 26, roll=-(90 - math.degrees(a)), bevel=2.0, size=60)
    return s.tube(0, 0, 100, 7, 26, 10, size=14).box(0, 0, 114, 18, 18, 8, bevel=1.5, size=14)          # and where the oil went in


def hatch():
    s = Shape()
    s.box(26, 0, 131, 54, 150, 262, bevel=2.5, size=ALWAYS)
    for y in (-61, 61):
        s.box(57, y, 118, 12, 18, 236, bevel=1.5, size=60)
    s.box(57, 0, 230, 12, 140, 14, bevel=1.5, size=60)
    s.box(50, 0, 116, 8, 100, 212, bevel=1.0, size=80)
    for z in (40, 116, 192):
        s.box(55, 0, z, 4, 98, 9, bevel=0.8, size=20)
    for z in (62, 170):
        s.tube(60, -50, z, 3.4, 26, 10, size=12)
    s.box(60, 36, 112, 5, 5, 34, bevel=0.8, size=10).box(56, 36, 98, 8, 4, 4, size=8).box(56, 36, 126, 8, 4, 4, size=8)
    s.box(58, 0, 252, 16, 150, 5, pitch=-14, bevel=0.8, size=40)
    return s.box(56, 0, 5, 20, 130, 10, bevel=1.5, size=40)


meshes = {}


def add(name, shape, mat, collision=None, **more):
    meshes[name] = static_mesh(name, shape, mat, collision, **more)


metal = existing('M_Metal')
add('SM_Descent_Axle', axle(), metal, lod_scale=1.0)
add('SM_Descent_Bearing', bearing(), metal)
add('SM_Descent_Hatch', hatch(), metal, thin=6.0)
RESULT = report(meshes)
