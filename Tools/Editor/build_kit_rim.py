"""Meshes that only the ledge of the shaft uses (place_rim.py). Units are cm. Safe to run again. Run build_kit.py and build_kit_shaft_look.py first.

  SM_Rim_Agitator           what once stirred the tank: an axle with two wheels of paddles, half in the water. Origin on its axis, at the surface of the water
  SM_Rim_Patch_A, _B, _C    plates that somebody bolted over a hole, 1 to 2.5 m. Origin on the surface behind them, +X out of it
  SM_Rim_Torn, _Copper      a supply cable that is torn: one end lies on the floor, the other one hangs out of a post at x = 0, 45 up. The floor is at z 0, it comes from -Y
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

RAMP = (1840, 500, 170)         # length on the ground, rise, width
RODS = 1500                     # how far the rods go up


def tank_ramp():
    """A walkway that hangs on four rods, along +X and up. Origin: middle of the lower end, on the walking surface."""
    length, rise, width = RAMP
    pitch = math.degrees(math.atan2(rise, length))
    c, d = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    whole = math.hypot(length, rise)

    def at(t, z):
        """Point at `t` cm along the slope, `z` above the deck."""
        return t * c - z * d, t * d + z * c

    s, hull = Shape(), Shape()
    x, z = at(whole / 2, -4)
    s.box(x, 0, z, whole, width, 8, pitch=pitch)
    hull.box(*(lambda q: (q[0], 0, q[1]))(at(whole / 2, -10)), whole, width, 20, pitch=pitch)
    for y in (-width / 2 + 6, width / 2 - 6):
        x, z = at(whole / 2, -20)
        s.box(x, y, z, whole, 12, 34, pitch=pitch, bevel=1.2)
        for h in (38, 74, 110):
            x, z = at(whole / 2, h)
            s.tube(x, y, z, 2.4, whole, 8, pitch=pitch + 90)
        for i in range(11):
            x, z = at(6 + (whole - 12) * i / 10, 55)
            s.box(x, y, z, 5, 5, 112, pitch=0)
        x, z = at(whole / 2, 55)
        hull.box(x, y, z, whole, 8, 112, pitch=pitch)
    for i in range(46):         # bars across, for the feet
        x, z = at(20 + (whole - 40) * i / 45, 1.2)
        s.box(x, 0, z, 5, width - 26, 2.4, pitch=pitch, size=4)
    for i in range(10):
        x, z = at(60 + (whole - 120) * i / 9, -18)
        s.box(x, 0, z, 10, width - 20, 20, pitch=pitch)
    for t in (260, whole - 260):
        for y in (-width / 2 - 6, width / 2 + 6):
            x, z = at(t, -20)
            s.tube(x, y, z + RODS / 2, 2.2, RODS, 8)
            s.box(x, y, z, 26, 12, 30, bevel=1.5)
            for k in range(1, 5):
                s.tube(x, y, z + RODS * k / 5, 4.2, 14, 8)
    return s, hull


AXLE = 860                      # how far the axle of the agitator comes out of the water. There the beam across the tank holds it


def agitator():
    """Seen from the ledge it is a black shape in front of the lamp in the depth. It turns slowly, nobody knows for what."""
    s = Shape()
    s.tube(0, 0, AXLE / 2 - 60, 24, AXLE + 120, 20)
    for z in (96, 330, 560, 780):
        s.tube(0, 0, z, 36, 26, 20, size=40)
        for i in range(6):
            a = math.tau * i / 6
            s.box(37 * math.cos(a), 37 * math.sin(a), z, 7, 9, 34, yaw=math.degrees(a), size=9)
    for z, reach, n, shift in ((40, 640, 4, 0.0), (430, 430, 3, 0.4)):
        for i in range(n):
            a = math.tau * i / n + shift
            c, d = math.cos(a), math.sin(a)
            yaw = math.degrees(a)
            s.box(reach / 2 * c, reach / 2 * d, z, reach - 40, 26, 40, yaw=yaw, bevel=3.0, size=60)
            up = math.hypot(reach * 0.62, 150)                                  # the rod that holds the arm from above
            s.tube(reach * 0.31 * c, reach * 0.31 * d, z + 85, 4.0, up, 8, pitch=90 - math.degrees(math.atan2(150, reach * 0.62)), yaw=yaw, size=14)
            if (n, i) == (4, 2):
                continue                                                        # its paddle is gone
            for t in (0.60, 0.80, 0.965):
                s.box(reach * t * c, reach * t * d, z - 66, 10, 84, 180, yaw=yaw + 114, bevel=1.0, size=80)
                s.box(reach * t * c, reach * t * d, z + 4, 34, 30, 46, yaw=yaw, size=30)
        s.tube(0, 0, z, 46, 44, 20, size=60)
    s.box(0, 0, AXLE + 10, 96, 96, 70, bevel=4.0, size=90).tube(0, 0, AXLE - 34, 44, 18, 20, size=40)
    return s


def patch(plates, seed):
    """Plates (y, z, wide, high, turned) that lie over each other, with a bolt every 20 cm."""
    r = random.Random(seed)
    s = Shape()
    for i, (y, z, wide, high, turn) in enumerate(plates):
        x = 1.0 + 1.6 * i
        s.box(x, y, z, 2.0, wide, high, roll=turn, bevel=0.5, size=min(wide, high))
        c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        for along, across, k in ((wide, high, 0), (high, wide, 1)):
            n = max(2, round((along - 12) / 24))
            for j in range(n + 1 - k):
                u = -along / 2 + 6 + (along - 12) * (j + 0.5 * k) / n
                for side in (-1, 1):
                    if r.random() < 0.12:                                       # some are missing
                        continue
                    a, b = (u, side * (across / 2 - 5)) if not k else (side * (across / 2 - 5), u)
                    s.tube(x + 1.3, y + a * c + b * d, z - a * d + b * c, 1.5, 1.6, 6, pitch=90, size=3)
    return s


def torn():
    """The cable and the bare wires in it."""
    s, copper = Shape(), Shape()
    r = random.Random(4)
    lying = [(16, -330, 4), (20, -240, 4), (9, -170, 4), (24, -112, 4), (40, -74, 4.4), (45, -50, 7), (42, -34, 13)]
    hanging = [(-12, 0, 47), (4, 1, 46), (14, 2, 41), (21, 3, 31), (23, 5, 20), (21, 8, 12)]
    for line in (lying, hanging):
        s.path(line, 3.6, 10, size=9)
        a, b = line[-2], line[-1]
        long = math.dist(a, b)
        way = [(b[k] - a[k]) / long for k in range(3)]
        for i in range(9):                                                      # the wires fan out where it tore
            t = math.tau * i / 9
            q = [b[k] - way[k] * 1.5 for k in range(3)]
            bend = [way[k] * r.uniform(5, 9) + (math.cos(t), math.sin(t), 0.35 * math.sin(2 * t))[k] * r.uniform(2, 5) for k in range(3)]
            copper.path([tuple(q), tuple(q[k] + 0.5 * bend[k] * (1.15 if k < 2 else 1) for k in range(3)), tuple(q[k] + bend[k] * (1.5 if k < 2 else 1) for k in range(3))], 0.42, 5, size=3)
    s.box(-4, 0, 47, 14, 13, 13, bevel=0.8, size=12)                            # where it came out of the post, or out of the conduit between its pipes
    return s, copper


metal, rust, patches = existing('M_Metal'), existing('M_Rim_Iron'), existing('M_Rim_Patch')
shape, collision = tank_ramp()
meshes = {'SM_Tank_Ramp': static_mesh('SM_Tank_Ramp', shape, metal, collision, thin=4.0),
          'SM_Rim_Agitator': static_mesh('SM_Rim_Agitator', agitator(), rust, thin=8.0, lod_scale=1.0)}
for name, plates in (('A', ((0, 0, 150, 110, 0), (44, 38, 90, 74, 4))), ('B', ((0, 0, 96, 210, 0), (-20, -66, 120, 60, -3), (12, 78, 74, 48, 7))),
                     ('C', ((-50, 0, 120, 84, 1), (52, 12, 116, 96, -2), (4, -30, 64, 40, 9)))):
    meshes[f'SM_Rim_Patch_{name}'] = static_mesh(f'SM_Rim_Patch_{name}', patch(plates, len(plates)), patches)
shape, copper = torn()
meshes['SM_Rim_Torn'] = static_mesh('SM_Rim_Torn', shape, existing('M_Cable'), lod_scale=1.0)
meshes['SM_Rim_Torn_Copper'] = static_mesh('SM_Rim_Torn_Copper', copper, existing('M_Power_Copper'), lod_scale=1.0)
RESULT = report(meshes)
