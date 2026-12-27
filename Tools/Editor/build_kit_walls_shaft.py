"""Walls of stratum 1, the shaft itself, in /Game/Stratum/Greybox: cast in one go from top to bottom. Ribs that run through the whole height, courses around it, and large
slabs in the fields between them. Hardly anything small, one sees thousands of these at once. Units are cm. Safe to run again. Needs build_kit.py and build_kit_round.py.

  SM_Wall_Shaft_A to _C             as SM_Wall_A: 10 x 10 m, faces +X, origin at the bottom center. Sticks out 46 (the ribs), the slabs 20 to 28
      _A four slabs. _B a slab beside flutes that run through. _C one field was never closed, and pipes beside the rib
  SM_Wall_Out_12_Shaft_A to _C      as SM_Wall_Out_12, the outside of the pillar: 15 degrees, 10 m high. Sticks out 30
  SM_Wall_In_12_Shaft_A to _C       as SM_Wall_In_12
      _A a slab. _B flutes. _C was never closed. Between two of them runs a rib
Ribs, courses and flutes are at the same place in all of them, so any one fits beside and above any other one.
"""
import importlib
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import kit_lib
importlib.reload(kit_lib)   # an open editor would keep the old version
import round_place
importlib.reload(round_place)
import round_lib
importlib.reload(round_lib)
import wall_lib
importlib.reload(wall_lib)
from kit_lib import existing, report, static_mesh
from wall_lib import DOWN, LEFT, RIGHT, UP, Arc, Flat, Wall, hull

concrete = existing('M_Concrete')
GROUND = 8.0                                            # so far the dark ground of the joints stands out
RIB, SECOND = (-470.0, 60.0, 46.0), (0.0, 38.0, 36.0)   # middle, width, how far it stands out
COURSES = (4.0, 46.0, 39.0), (504.0, 528.0, 31.0)       # from, to, how far
LEFT_FIELD, RIGHT_FIELD = (-440.0, -19.0), (19.0, 500.0)
LOW_ROW, HIGH_ROW = (46.0, 504.0), (528.0, 1000.0)
JOINT = 11.0


def slab(s, field, row, lift=None):
    """One cast slab with a joint around it, and the four holes where its formwork was tied."""
    u0, u1, z0, z1 = field[0] + JOINT, field[1] - JOINT, row[0] + JOINT, row[1] - JOINT
    s.monolith(u0, u1, z0, z1, 20, 27, GROUND, batter=3, bevel=3.5, groove=lift, joint=2 * JOINT)
    for u in (u0 + 0.24 * (u1 - u0), u1 - 0.24 * (u1 - u0)):
        for part in (0.22, 0.78):
            s.disc(u, z0 + part * (z1 - z0), 20 + 7 * 0.73 + 3 * (1 - part) + 0.8, 5.5, 6, 0.30, size=4)       # just in front of the slab, see monolith()


def flutes(s, field, n=4):
    """Round-edged strips from the bottom to the top. They go on in the next panel if that has them too."""
    step = (field[1] - field[0]) / n
    for k in range(n):
        u = field[0] + step * (k + 0.5)
        for z0, z1 in (LOW_ROW, HIGH_ROW):
            s.block(u - 0.33 * step, u + 0.33 * step, z0, z1, 25.0, GROUND, bevel=5.0, size=22, tone=0.135, low=0.34, high=0.96, skip=(UP, DOWN))


def open_field(s, field, row):
    """Never closed: dark, with the ribs one would have poured the slab against."""
    s.line(field[0], field[1], row[0], row[1], GROUND + 3.0, 0.13 / s.bright, 200.0)
    wide = field[1] - field[0]
    for k in range(1, 4):
        u = field[0] + wide * k / 4
        s.block(u - 7, u + 7, row[0], row[1], 21.0, GROUND, size=12, tone=0.135, low=0.16, high=0.55, skip=(UP, DOWN))
    for z in (row[0] + 0.3 * (row[1] - row[0]), row[0] + 0.72 * (row[1] - row[0])):
        s.block(field[0], field[1], z - 6, z + 6, 27.0, GROUND, size=10, tone=0.135, low=0.16, high=0.62, skip=(LEFT, RIGHT))


def shaft(kind, seed):
    s = Wall(Flat(), seed, iron=True)
    s.bright = 0.94
    s.fields(-500, 500, [(0.0, 1000.0, 0.0)], tone=0.135)
    s.line(-500, 500, 0.0, 1000.0, GROUND, 0.27 / s.bright, 0.8 * JOINT)                       # what one sees in the joints. Far away the slabs close them
    for (u, wide, deep), low in ((RIB, 0.50), (SECOND, 0.46)):
        s.block(u - wide / 2, u + wide / 2, 0.4, 999.6, deep, GROUND, bevel=4.0, size=0.9 * deep, tone=0.135, low=low, high=1.0, skip=(UP, DOWN))
    for z0, z1, deep in COURSES:
        for u0, u1 in (LEFT_FIELD, RIGHT_FIELD):
            s.block(u0, u1, z0, z1, deep, GROUND, bevel=3.0, size=0.8 * deep, tone=0.135, low=0.46, high=0.98, skip=(LEFT, RIGHT))
    if kind == 'A':
        for field in (LEFT_FIELD, RIGHT_FIELD):
            slab(s, field, LOW_ROW, 300.0)
            slab(s, field, HIGH_ROW, 790.0)
    if kind == 'B':
        slab(s, LEFT_FIELD, LOW_ROW, 300.0)
        slab(s, LEFT_FIELD, HIGH_ROW)
        flutes(s, RIGHT_FIELD)
    if kind == 'C':
        open_field(s, LEFT_FIELD, LOW_ROW)
        slab(s, LEFT_FIELD, HIGH_ROW, 790.0)
        inner = RIGHT_FIELD[0] + 92.0, RIGHT_FIELD[1]
        slab(s, inner, LOW_ROW)
        slab(s, inner, HIGH_ROW, 790.0)
        for k, radius in enumerate((13.0, 8.0, 13.0)):  # they go through the courses
            s.pipe(RIGHT_FIELD[0] + 18 + 28 * k, 40.0 - radius + 8, 0.6 + 0.3 * k, 999.4 - 0.3 * k, radius, 10, size=0.9 * radius)
    s.slab(light=True)
    return s, hull(s.face, [(-500, 500, 0, 1000, -100, 45)])


def around(face, kind, seed):
    """One field between two half ribs, for walls that are round. Everything is a little flatter and slimmer than on the flat ones."""
    s, half = Wall(face, seed, iron=True), face.half
    s.bright = 0.94
    field = -half + 21.0, half - 21.0
    s.fields(-half, half, [(0.0, 1000.0, 0.0)], tone=0.135)
    s.line(-half, half, 0.0, 1000.0, GROUND, 0.27 / s.bright, 0.8 * JOINT)
    for u0, u1, hidden in ((-half, field[0], LEFT), (field[1], half, RIGHT)):
        s.block(u0, u1, 0.4, 999.6, 30.0, GROUND, size=26.0, tone=0.135, low=0.50, high=1.0, skip=(UP, DOWN, hidden))
    for z0, z1 in ((4.0, 46.0), (504.0, 528.0)):
        s.block(*field, z0, z1, 25.0, GROUND, bevel=3.0, size=22.0, tone=0.135, low=0.46, high=0.98, skip=(LEFT, RIGHT))
    for row, lift in ((LOW_ROW, 300.0), (HIGH_ROW, 790.0)):
        if kind == 'B':
            step = (field[1] - field[0]) / 4
            for k in range(4):
                u = field[0] + step * (k + 0.5)
                s.block(u - 0.33 * step, u + 0.33 * step, *row, 20.0, GROUND, bevel=5.0, size=18.0, tone=0.135, low=0.34, high=0.96, skip=(UP, DOWN))
        elif kind == 'C' and row == LOW_ROW:
            s.line(*field, *row, GROUND + 3.0, 0.13 / s.bright, 200.0)
            for u in (-46.0, 46.0):
                s.block(u - 7, u + 7, *row, 17.0, GROUND, size=10.0, tone=0.135, low=0.16, high=0.55, skip=(UP, DOWN))
            for z in (row[0] + 140.0, row[0] + 330.0):
                s.block(*field, z - 6, z + 6, 21.0, GROUND, size=9.0, tone=0.135, low=0.16, high=0.62, skip=(LEFT, RIGHT))
        else:
            u0, u1, z0, z1 = field[0] + 9.0, field[1] - 9.0, row[0] + JOINT, row[1] - JOINT
            s.monolith(u0, u1, z0, z1, 17, 19, GROUND, batter=2, bevel=3.0, groove=lift, joint=18.0)
            for u in (0.55 * u0, 0.55 * u1):
                for part in (0.22, 0.78):
                    s.disc(u, z0 + part * (z1 - z0), 17 + 2 * 0.70 + 2 * (1 - part) + 0.8, 5.0, 6, 0.30, size=4)
    s.slab(light=True, end=0.0 if face.inside else 0.6)       # both sides of a wall go through all of it, in one plane their ends flicker
    return s, hull(s.face, [(-half, half, 0, 1000, -100, 29)])


meshes = {}
for side in ('In', 'Out'):
    for i, letter in enumerate('ABC'):
        shape, bodies = around(Arc(12, side == 'In'), letter, 71 + i)
        meshes[f'SM_Wall_{side}_12_Shaft_{letter}'] = static_mesh(f'SM_Wall_{side}_12_Shaft_{letter}', shape, concrete, bodies)
for i, letter in enumerate('ABC'):
    shape, bodies = shaft(letter, 61 + i)
    meshes[f'SM_Wall_Shaft_{letter}'] = static_mesh(f'SM_Wall_Shaft_{letter}', shape, concrete, bodies)
RESULT = report(meshes)
