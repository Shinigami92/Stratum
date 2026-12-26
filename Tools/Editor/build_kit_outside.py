"""The one mesh that only the outer wall of stratum 2 uses (place_outside.py). Units are cm. Safe to run again. Run build_kit.py first.

    SM_Outside_Cradle       the platform with which somebody worked on the outer wall: 320 along X, 190 along Y, floor at z 0. It hangs with four wheels on a rail along X
                            whose lower flange is at z RAIL. Open at both ends. At +Y the board for the crank: a crank with yaw -90 fits to (0, BOARD, 110)
"""
import importlib
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)
from kit_lib import Shape, existing, report, static_mesh

# place_outside.py uses the same numbers
LONG, WIDE = 320, 190
RAIL, BOARD = 306, 84
HEAD = 234                                      # lowest beam above the head


def cradle():
    s, hull = Shape(), Shape()
    half, side = LONG / 2, WIDE / 2
    # Floor: a frame of channels with planks across, two of them newer than the rest and a little higher
    s.box(0, 0, -5, LONG - 8, WIDE - 14, 6, size=100)
    for i in range(10):
        x = -half + 16 + i * (LONG - 32) / 9
        s.box(x, 0, -1.4 + (0.9 if i in (3, 7) else 0.0), 27.5, WIDE - 15, 2.8, size=8, bevel=0.6)
    for y in (-1, 1):
        s.box(0, y * (side - 4), -6, LONG, 8, 19, size=30, bevel=1.0)
        s.box(0, y * (side - 1.5), 1.2, LONG - 2, 3, 14, size=10)           # a board at the feet
    for x in (-half + 5, -52, 52, half - 5):
        s.box(x, 0, -13, 9, WIDE - 18, 11, size=20)
    hull.box(0, 0, -9, LONG, WIDE, 18)
    # Railings on both long sides
    for y in (-1, 1):
        for z in (54, 106):
            s.tube(0, y * (side - 5), z, 2.4, LONG - 12, 10, pitch=90, size=7)
        for x in (-half + 8, -56, 56, half - 8):
            s.box(x, y * (side - 5), 53, 5, 5, 106, size=8)
        hull.box(0, y * (side - 3), 55, LONG, 6, 110)
    # Two frames that carry it, each with a trolley of two pairs of wheels
    for x in (-118, 118):
        for y in (-1, 1):
            s.box(x, y * (side - 4), HEAD / 2 - 2, 7, 7, HEAD + 12, size=14, bevel=0.8)
            s.box(x, y * 50, HEAD + 21, 5, 98, 6, roll=y * 24, size=10)     # braces up to the middle
        s.box(x, 0, HEAD + 5, 9, WIDE - 2, 10, size=20, bevel=1.0)
        s.box(x, 0, HEAD + 34, 7, 8, 62, size=14)
        s.box(x, 0, RAIL - 13, 46, 42, 7, size=20, bevel=1.0)
        # The joint: a plate where post and braces meet, and a pin under the trolley. Bolts everywhere, one looks up at it from the edge
        for side_x in (-1, 1):
            s.box(x + side_x * 4.2, 0, HEAD + 33, 1.4, 36, 30, size=10)
            for y in (-13, 13):
                for z in (HEAD + 23, HEAD + 43):
                    s.box(x + side_x * 5.6, y, z, 2.2, 3.2, 3.2, size=3)
            s.box(x + side_x * 8, 0, RAIL - 24, 3, 17, 17, size=8)
            for y in (-16, 16):
                s.box(x + side_x * 17, y, RAIL - 17.6, 4, 4, 3.4, size=4)
        s.tube(x, 0, RAIL - 25, 2.6, 24, 10, pitch=90, size=5)
        for y in (-1, 1):
            s.box(x, y * 19, RAIL + 8, 44, 3.5, 40, size=20)
            for dx in (-13, 13):
                s.tube(x + dx, y * 12.5, RAIL + 15, 8.5, 6, 12, roll=90, size=12)
                s.tube(x + dx, y * 22, RAIL + 15, 3.5, 5, 8, roll=90, size=6)
    s.box(0, 0, HEAD + 40, 236, 5, 5, size=10)                              # keeps the frames apart
    # The board with the crank: its shaft goes up beside the frame to the wheels
    s.box(0, side - 7, 76, 52, 8, 124, size=40, bevel=1.0)
    s.box(0, side + 4, 84, 40, 14, 92, size=30, bevel=1.2)
    s.box(34, side + 3, 108, 30, 7, 7, size=8)
    s.tube(48, side + 3, 198, 2.6, 196, 10, size=8)
    s.box(48, side + 2, HEAD + 60, 12, 16, 16, size=14)
    s.box(48, side / 2 + 6, HEAD + 62, 5, side - 14, 5, size=8)
    hull.box(0, side, 76, 56, 26, 124)
    return s, hull


shape, solid = cradle()
meshes = {'SM_Outside_Cradle': static_mesh('SM_Outside_Cradle', shape, existing('M_Metal'), solid, thin=5.0, lod_scale=1.0)}
RESULT = report(meshes)
