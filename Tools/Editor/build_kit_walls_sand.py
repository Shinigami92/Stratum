"""Walls of stratum 6, at the planet, in /Game/Stratum/Greybox: made for people who stood and looked. Slabs as tall as a house, slightly round, with deep dark joints
between them and hardly anything on them. Units are cm. Safe to run again. Needs build_kit.py and build_kit_round.py.

  SM_Wall_Sand_A to _C              as SM_Wall_A: 10 x 10 m, faces +X, origin at the bottom center. Sticks out 45, the joints 5: often a plain block stands right behind it
      _A two slabs, round towards the room. _B a wide one, hollow like the wall of an apse. _C a narrow and a wide one, and upright blades between them
  SM_Wall_Sand_Narrow_A, _B         as SM_Center_Panel: 5 m wide and 10 m high. Sticks out 32. _A one slab, _B upright blades from side to side
wall_name('sand', ...) of round_place.py knows which one belongs where. A column has the same one from top to bottom, so that the joints run through.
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
from wall_lib import Flat, Wall, hull

concrete = existing('M_Concrete')
JOINT, FLOOR = 24.0, 5.0                                # width of the joints, and how far their dark ground stands out
FOOT = 15.0                                             # height of the joint below
GROOVE = 806.0


def ground(s, u0, u1, z0=0.0, z1=1000.0, shade=0.13):
    s.line(u0, u1, z0, z1, FLOOR, shade / s.bright, 0.8 * min(u1 - u0, z1 - z0))


def joints(s, edges):
    """Upright ones around these heights of u, and one below everything."""
    half = s.face.half
    for u in edges:
        ground(s, max(u - JOINT / 2 - 1, -half), min(u + JOINT / 2 + 1, half), FOOT - 1)
    ground(s, -half, half, 0.0, FOOT + 1)


def blades(s, u0, u1, n, d1, far=0.30):
    """Upright plates on edge with darkness between them, like blinds that stand open."""
    ground(s, u0, u1, FOOT - 1, 1000.0, 0.10)
    step = (u1 - u0) / n
    for k in range(n):
        u = u0 + step * (k + 0.5)
        s.block(u - 0.19 * step, u + 0.19 * step, FOOT, 998.0, d1, FLOOR, bevel=1.5, size=16, tone=0.135, low=0.22, high=0.95)
    for z in (300, 640):                                # bars that hold them
        s.block(u0, u1, z - 5, z + 5, d1 - 9, FLOOR, size=6, tone=0.135, low=0.15, high=0.45)

    def middle(out, error):                             # in the distance the blades are gone, and this is as bright as they were together
        if 14 < error < 50:
            q = [out.vertex(u, z, FLOOR + 1.0, (0, 0, 1), (far, 0.135, 0.3, 0.0)) for u, z in ((u0, FOOT), (u1, FOOT), (u1, 1000.0), (u0, 1000.0))]
            out.quad(*q)
    s.part(0.8 * (u1 - u0), middle)


def sand(kind, seed):
    s = Wall(Flat(), seed, iron=True)
    s.bright = 0.94
    j, top = JOINT / 2, 999.0
    if kind == 'A':
        joints(s, (-500, 0, 500))
        for a, b in ((-500, 0), (0, 500)):
            s.monolith(a + j, b - j, FOOT, top, 21, 39, FLOOR, batter=6, groove=GROOVE, joint=JOINT)
    if kind == 'B':
        joints(s, (-500, 500))
        s.monolith(-500 + j, 500 - j, FOOT, top, 37, 15, FLOOR, batter=6, groove=GROOVE, joint=JOINT)
    if kind == 'C':
        joints(s, (-500, 500))
        s.monolith(-500 + j, -222, FOOT, top, 24, 34, FLOOR, batter=6, groove=GROOVE, joint=JOINT)
        blades(s, -222, -62, 5, 29)
        s.monolith(-62, 500 - j, FOOT, top, 21, 39, FLOOR, batter=6, groove=GROOVE, joint=JOINT)
    s.slab(light=True)
    return s, hull(s.face, [(-500, 500, 0, 1000, -100, 36)])


def narrow(kind, seed):
    s = Wall(Flat(500.0), seed, iron=True)
    s.bright = 0.94
    j = JOINT / 2
    joints(s, (-250, 250))
    if kind == 'A':
        s.monolith(-250 + j, 250 - j, FOOT, 999.0, 13, 27, FLOOR, batter=5, groove=GROOVE, joint=JOINT)
    else:
        blades(s, -250 + j, 250 - j, 11, 25)
    s.slab(42.0, light=True)
    return s, hull(s.face, [(-250, 250, 0, 1000, -45, 25)])


meshes = {}
for i, letter in enumerate('ABC'):
    shape, bodies = sand(letter, 81 + i)
    meshes[f'SM_Wall_Sand_{letter}'] = static_mesh(f'SM_Wall_Sand_{letter}', shape, concrete, bodies)
for i, letter in enumerate('AB'):
    shape, bodies = narrow(letter, 91 + i)
    meshes[f'SM_Wall_Sand_Narrow_{letter}'] = static_mesh(f'SM_Wall_Sand_Narrow_{letter}', shape, concrete, bodies)
RESULT = report(meshes)
