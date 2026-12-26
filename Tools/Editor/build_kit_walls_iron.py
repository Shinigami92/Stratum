"""Walls of stratum 2, the works, in /Game/Stratum/Greybox: iron. Rows of riveted sheets that hang over each other like those of a ship, girders in front of them, every
other field braced crosswise, here and there sheets missing with the dark frame behind. Units are cm. Safe to run again. Needs build_kit.py and build_kit_round.py.

  SM_Wall_Iron_A to _D              as SM_Wall_Works_A: 10 x 10 m, faces +X, origin at the bottom center. Sticks out 40 (the girder at one side), the sheets are at 0 to 3
  SM_Wall_In_25_Iron_A to _D        as SM_Wall_In_25_A
      _A sheets, _B braced, for whole columns from top to bottom, _C sheets missing, _D brackets of stairs that are gone, not for where the player gets to
  SM_Wall_Iron_E to _G              for where the player stands right in front of it: their rivets are round. 7000 triangles instead of 1100 to 1600, so only flat ones, and
                                    only for these places. _E sticks out 8 and has no girder and no beams, for stairs that touch the wall. _F and _G are like _A, side by side
round_room(..., style='iron') and wall_name('iron', ...) of round_place.py know which one belongs where.
The material is M_Concrete, like that of the walls they replace: surface_lib.py and works_look.py turn it into rusty plates, bare steel or green paint.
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
importlib.reload(kit_lib)   # an open editor would keep the old version
import round_place
importlib.reload(round_place)
import round_lib
importlib.reload(round_lib)
import wall_lib
importlib.reload(wall_lib)
from kit_lib import existing, report, static_mesh
from wall_lib import DOWN, LEFT, OUT, RIGHT, UP, Arc, Flat, Wall, hull

concrete = existing('M_Concrete')
GIRDER = 46, 40.0                                       # width of its flanges and depth
ROWS = [0, 196, 398, 596, 801, 1000]                    # edges of the sheets
GIRTS = 500, 988                                        # beams across, from girder to girder
FRAME = 58.0                                            # how deep one sees where a sheet is missing


class Near(Wall):
    """Its rivets are caps of 24 triangles instead of three flat ones: those look like cones from an arm's length."""

    def rivets(self, points, radius=2.7, size=2.6):
        def build(out, error):
            n, high = 8, 0.58 * radius
            for u, z, d in points:
                rings = []
                for r, h, side, front, shade in ((1.0, 0.0, 0.90, 0.44, 0.74), (0.70, 0.72, 0.62, 0.78, 0.92)):
                    around = [(math.cos(math.tau * (i + 0.5) / n), math.sin(math.tau * (i + 0.5) / n)) for i in range(n)]
                    rings.append([out.vertex(u, z, d + h * high, (side * c, side * e, front), (shade, 0.135, 0.02, 0.0), (r * radius * c, r * radius * e, 0.0)) for c, e in around])
                top = out.vertex(u, z, d + high, OUT, (0.97, 0.135, 0.02, 0.0))
                for i in range(n):
                    j = (i + 1) % n
                    out.quad(rings[0][i], rings[0][j], rings[1][j], rings[1][i])
                    out.triangles.append((top, rings[1][i], rings[1][j]))
        return self.part(size, build)


def girder(s, u):
    """An H on its side: one flange at the wall, one in front, a thin web between them."""
    wide, deep = GIRDER
    tone = s.tone(0.02)
    s.block(u - wide / 2, u + wide / 2, 0.4, 999.6, deep, deep - 5, bevel=1.2, size=0.9 * deep, tone=tone, low=0.80, high=1.0, skip=(UP, DOWN))
    s.block(u - 4, u + 4, 0.4, 999.6, deep - 4, 0.0, size=24, tone=tone, low=0.40, high=0.55, skip=(UP, DOWN))
    s.block(u - wide / 2 - 5, u + wide / 2 + 5, 0.4, 999.6, 5.5, 0.0, size=9, tone=tone, low=0.7, high=0.72, skip=(UP, DOWN))
    for z in (100, 300, 500, 700, 900):                 # stiffeners
        s.block(u - wide / 2 + 2, u + wide / 2 - 2, z - 1.5, z + 1.5, deep - 5, 5.0, size=7, tone=tone, low=0.45, high=0.85)
    s.rivets([(u + side * 0.31 * wide, 25 + 50 * k, deep) for k in range(20) for side in (-1, 1)], 3.2, 3.0)
    s.corner(u + wide / 2 + 5, 1, 40, 0.42).corner(u - wide / 2 - 5, -1, 40, 0.42)


def strap(s, u):
    """A flat iron over the joint, where there is no room for a girder."""
    s.block(u - 28, u + 28, 0.4, 999.6, 5.5, 0.0, bevel=0.8, size=9, tone=s.tone(0.02), low=0.72, high=0.95, skip=(UP, DOWN))
    s.rivets([(u + side * 19, 25 + 50 * k, 5.5) for k in range(20) for side in (-1, 1)], 3.2, 3.0)
    s.corner(u + 28, 1, 14, 0.2)


def girt(s, a, b, z, deep=22.0, high=22.0):
    """A beam across, like a U that lies on its side."""
    tone = s.tone(0.04)
    s.block(a, b, z - high / 2, z + high / 2, deep, 0.0, bevel=1.2, size=20, tone=tone, low=0.62, high=0.97, skip=(LEFT, RIGHT))
    s.line(a + 1, b - 1, z - high / 2 + 4, z + high / 2 - 4, deep + 0.4, 0.62, 9.0)                       # the hollow between its flanges


def braced(s, a, b, z0, z1, d=22.0):
    """Two flat bars crosswise, with plates where they are riveted together."""
    for k, (p, q) in enumerate((((a + 5, z0), (b - 5, z1)), ((a + 5, z1), (b - 5, z0)))):
        s.bar(p, q, 17, 2.0, d + 1.6 * k, size=18, high=1.0 if k else 0.94)
    u, z = (a + b) / 2, (z0 + z1) / 2
    s.disc(u, z, d + 3.4, 33, 8, 0.90, size=14, turn=0.5)
    s.rivets([(u + 23 * c, z + 23 * e, d + 3.4) for c, e in ((1, 0.5), (0.5, 1), (-0.5, 1), (-1, 0.5), (-1, -0.5), (-0.5, -1), (0.5, -1), (1, -0.5))], 3.0, 2.8)
    for u, side in ((a, 1), (b, -1)):                   # and in the corners
        for z, up in ((z0, 1), (z1, -1)):
            s.block(*sorted((u, u + side * 52)), *sorted((z, z + up * 40)), d + 0.6, 0.0, size=12, low=0.6, high=0.93)
            s.rivets([(u + side * x, z + up * h, d + 0.6) for x, h in ((12, 28), (28, 28), (44, 20), (44, 8))], 3.0, 2.8)


def frame(s, a, b, z0, z1):
    """What is behind missing sheets: the ribs they were riveted to, deep and dark."""
    s.recess(a, b, z0, z1, FRAME, 0.0, 0.16)
    dark = dict(low=0.25, high=0.50, tone=0.135)
    for z in ROWS[1:-1]:
        if z0 - 1 < z < z1 + 1:
            s.block(a, b, max(z - 6, z0), min(z + 6, z1), -4.0, -18.0, size=10, skip=(LEFT, RIGHT), **dark)
    n = max(1, round((b - a) / 150))
    for k in range(n):
        u = a + (b - a) * (k + 0.5) / n
        s.block(u - 7, u + 7, z0, z1, -14.0, -34.0, size=12, skip=(UP, DOWN), low=0.2, high=0.42, tone=0.135)
    s.bar((a + 4, z0 + 6), (b - 4, z1 - 6), 11, -44.0, -38.0, size=10, low=0.2, high=0.34, tone=0.135)


def ladder(s, a, b):
    """Brackets of stairs along the wall. Most of the steps are gone."""
    n = max(5, round((b - a) / 78))
    for k in range(n):
        u, z = a + (b - a) * (k + 0.5) / n, 76 + 880 * (k + 0.5) / n
        s.block(u - 7, u + 7, z - 62, z + 6, 3.4, 0.0, size=5, low=0.8, high=0.9)
        s.console(u, z, 5.0, 34.0, 50.0, 3.0)
        s.rivets([(u + x, h, 3.4) for x in (-4.6, 4.6) for h in (z - 57, z + 1)], 2.4, 2.4)
        if k % 5 in (1, 2) or k == n - 1:
            s.block(u - 0.47 * (b - a) / n, u + 0.47 * (b - a) / n, z, z + 3.5, 38, 3.5, size=7, low=0.6, high=0.98)
            s.corner(u, 1, 30, 0.25, z - 40, z).corner(u, -1, 30, 0.25, z - 40, z)


def iron(face, kind, seed):
    """One panel of 10 m height. Returns the shape and its collision."""
    s = (Near if kind in 'EFG' else Wall)(face, seed, iron=True)
    half, (wide, deep), flat = face.half, GIRDER, kind == 'E'
    s.bright, s.closes = 0.92, 0.30
    u = -half + 5.5 + wide / 2
    (strap if flat else girder)(s, u)
    s.corner(half, -1, 40, 0.10 if flat else 0.30)
    a, b = u + wide / 2, half
    # Long sheets, the seams are never above each other
    seams = ((0.40, 0.78), (0.20, 0.62)) if half > 400 else ((0.58,), (0.34,))
    if (seed + (kind == 'B')) % 2:
        seams = seams[::-1]
    gone = {'C': ((1, 1), (2, 1), (3, 0)) if half > 400 else ((1, 1), (2, 0))}.get(kind, ())
    for hole in s.strakes(-half, half, ROWS, [[(a + t * (b - a) + half) / (2 * half) for t in row] for row in seams], gone):
        frame(s, max(hole[0], a), *hole[1:])
        s.block(max(hole[0], a) - 0.5, hole[1] + 0.5, hole[2] - 1.2, hole[2] + 0.4, 0.4, -5.0, size=1.7, low=0.4, high=0.6, tone=0.135)
    s.slab()
    for z in () if flat else GIRTS:
        girt(s, a, b, z)
    if kind == 'B':
        braced(s, a, b, 13, 489)
        braced(s, a, b, 511, 977)
    if kind == 'C':                                     # one of them still hangs on its last rivet
        x0, x1, z0, z1 = max(hole[0], a), hole[1], hole[2], hole[3]
        x1 = min(x1, x0 + 210)
        s.loose([(x0 + 14, z1 - 9, 3.5), (x1 + 8, z1 - 66, 8.0), (x1 - 40, z1 - 262, 19.0), (x0 - 34 if x0 - 34 > a else a + 3, z1 - 204, 15.0)], size=16)
    if kind == 'D':
        ladder(s, a + 8, b - 8)
    if flat:
        return s, hull(face, [(-half, half, 0, 1000, -100, 8)])
    return s, hull(face, [(-half, half, 0, 1000, -100, 8), (u - wide / 2, u + wide / 2, 0, 1000, 0, deep), *((a, b, z - 11, z + 11, 0, 22) for z in GIRTS)])


meshes = {}
for i, letter in enumerate('ABCDEFG'):
    for name, face in ((f'SM_Wall_Iron_{letter}', Flat()), (f'SM_Wall_In_25_Iron_{letter}', Arc(25)))[:2 if letter in 'ABCD' else 1]:
        shape, bodies = iron(face, letter, 71 + i)
        meshes[name] = static_mesh(name, shape, concrete, bodies)
RESULT = report(meshes)
