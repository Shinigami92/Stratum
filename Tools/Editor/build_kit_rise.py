"""Builds the meshes for the place `rise` in /Game/Stratum/Greybox: a platform with half a town on it, and the towers it goes up along. Units are cm. Safe to run again.
Needs build_textures.py, build_kit.py, build_kit_demo.py (cloth), build_kit_things.py (wood) and build_kit_maglev.py. place_rise.py puts everything into the map and takes the numbers from here.

All parts of the town share one origin: the end of the pier, on the floor. The town lies along +X, the planet is in front of it. It moves as a whole, so every material is one that is
mapped by the mesh and not by the world, and there are few meshes instead of many blocks.

  SM_Rise_Ground        what everything stands on: 37 x 28 m, paving, a kerb, girders below
  SM_Rise_House_Gate    A, the street goes through below it. Two floors, one can walk through both, and a roof at 800
  SM_Rise_House_Row     E and the shed in front of it, only the roofs are open (800 and 600)
  SM_Rise_House_High    C, a room at 800 and the roof at 1200 with the shelter for the lever
  SM_Rise_House_Low     B, one room. Its roof at 400 has a stair down into it
  SM_Rise_House_Back    D, only the roof is open (800)
  SM_Rise_Deck_Iron     every stair, bridge, railing, pipe and lamp post of the town
  SM_Rise_Wood          doors, shutters and furniture
  SM_Rise_Paint_Blue, SM_Rise_Paint_Green     the coat on the walls of the room with the cage and of the one below the ropes
  SM_Rise_Panes         lit windows, with rooms behind them, see window_lib.py
  SM_Rise_Lamps         the glass of the lamps
  SM_Rise_Ropes         four bundles that go up 470 m from the corners
  SM_Rise_Front, SM_Rise_Front_Panes, SM_Rise_Front_Dim    20 x 20 m of the towers along the way, their lit slits and those that are nearly dark. Origin: middle of the lower edge, on the wall. Sticks out along +X
  SM_Rise_Lantern, SM_Rise_Lantern_Glass     a lamp of the town on a post of 250 that stands on its origin, for the quay
  SM_Rise_Cage          a bird cage with an open door, hangs from its origin. The first trace of a person
  SM_Rise_Plant         leaves of a plant, stands on its origin and moves in the wind. Its tin is part of SM_Rise_Deck_Iron. The second one
  SM_Rise_Basin         the basin on the square: edge stones and the foot of the lamp. _Basin_Dirt, _Basin_Water: what has gathered in it. SM_Rise_Leaves_Dry lie around in it
  SM_Rise_Tree          a small tree that grows in that dirt, right below the lamp. All four: origin in the middle of the basin, on the ground
  SM_Rise_Bench         180 (Y) of planks on two iron feet, origin on the floor below its middle
  SM_Rise_Washing       all cloth of the town: what hangs on the lines over the street and on the first roof, a curtain in the window with the cage, the blanket of the bed. Origin as the town
  SM_Rise_Socket        what a wire rope of radius 6 ends in, along +X. Origin: the middle of the pin, which lies along Y. The rope begins at x 40
"""
import importlib
import math
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import build_kit_maglev as kit
importlib.reload(kit)
import window_lib
importlib.reload(window_lib)
from build_kit_maglev import Boxes, existing, material, report, static_mesh
import build_kit_player as soft
importlib.reload(soft)
import round_lib
importlib.reload(round_lib)
import kit_lib
from kit_lib import Shape, custom, lib, mel, new_material
from round_lib import Round, axis

# --- The town ---------------------------------------------------------------------------------------------

X0, X1, HALF = 14, 3744, 1400               # the platform
GATE = 128                                  # half width of its openings
QUAY = 1980                                 # x of the opening at +Y, where one gets off
A = (260, 1060, -760, 640)                  # houses: x0, x1, y0, y1
E = (1330, 1960, -1380, -640)
C = (2060, 2860, -1300, -420)
B = (1150, 1900, 640, 1240)
D = (2060, 2860, 420, 1240)
SHED = (1060, 1330, -1380, -560)
T = 26                                      # walls
RUN = 520                                   # every stair: 400 up over this length
WIDE = 130
LEVER = (2800, -632, 1318)                  # on a post beside the view, looks towards -X
ROPES = ((150, -1300), (150, 1300), (3600, -1300), (3600, 1300))
ROPE_LONG = 47000
CAGE = (1008, 34, 640)                      # it hangs in the window above the street
PLANT = (1163, 838, 104)                    # on the sill beside the chair
MORE_PLANTS = ((935, -92, 486.7), (2616, -912, 1212.2))         # on the table above the street, and below the shelter
BASIN = (1560, -60)                         # its middle, below the lamp of the square
WASHING = (((1062, -505, 566), (2058, -505, 584), 46), ((1050, 556, 1002), (1010, 200, 1004), 7))          # lines: over the street, and on the first roof between its mast and a post
CHAIR = (1262, 915, 0, 188)                 # x, y, floor, yaw
# name, x, y, z of the glass, intensity, radius. Everything on the platform moves, so there are not many
LAMPS = (('Passage', 650, 0, 282, 6.5, 850), ('Upstairs', 700, 60, 712, 3.4, 850), ('Stair', 905, 712, 672, 4.5, 800), ('Row', 1905, -690, 1040, 6.5, 1000), ('Room', 2420, -800, 1112, 2.4, 900),
         ('Shelter', 2705, -760, 1446, 5, 950), ('Bridge', 2205, 470, 1056, 7, 1050), ('Low', 1480, 930, 318, 4.6, 850), ('Square', 1560, -60, 436, 14, 1400), ('Quay', 1912, 1330, 300, 7.5, 1000),
         ('Front', 3120, 560, 356, 8, 1200))

SIDES = {'+x': (0, 1), '-x': (0, -1), '+y': (1, 1), '-y': (1, -1)}


def on(s, side, plane, u0, u1, out0, out1, z0, z1, **more):
    """A box on a wall. `u` runs along the wall, `out` away from its face."""
    axis, way = SIDES[side]
    a, b = plane + way * out0, plane + way * out1
    return s.span(a, b, u0, u1, z0, z1, **more) if axis == 0 else s.span(u0, u1, a, b, z0, z1, **more)


def wall(s, h, side, plane, u0, u1, z0, z1, holes=(), thick=T):
    """`plane`: its outer face. `holes`: (u0, u1, z0, z1)"""
    us = sorted({u0, u1, *(u for q in holes for u in q[:2])})
    for a, b in zip(us, us[1:]):
        at = z0
        for low, high in sorted((q[2], q[3]) for q in holes if q[0] <= a and b <= q[1]) + [(z1, z1)]:
            if low - at > 1:
                for t in (s, h):
                    on(t, side, plane, a, b, -thick, 0, at, low)
            at = max(at, high)


def slab(s, h, x0, x1, y0, y1, z0, z1, hole=None):
    if not hole:
        parts = [(x0, x1, y0, y1)]
    else:
        a, b, c, d = hole
        parts = [q for q in ((x0, a, y0, y1), (b, x1, y0, y1), (a, b, y0, c), (a, b, d, y1)) if q[1] - q[0] > 1 and q[3] - q[2] > 1]
    for q in parts:
        for t in (s, h):
            t.span(*q, z0, z1)


def stair(s, h, x, y, z, way, solid=False, rise=400, wide=WIDE, sides=(1, 1)):
    """From its lower end at the middle of the first step, up along `way`. `sides`: which ones get a railing."""
    axis, sign = SIDES[way]
    n = round(rise / 20)
    go, up = RUN / n, rise / n

    def at(a, b):
        return (x + sign * a, y + b) if axis == 0 else (x + b, y + sign * a)

    def span(t, a0, a1, b0, b1, z0, z1, **more):
        p, q = at(a0, b0), at(a1, b1)
        t.span(p[0], q[0], p[1], q[1], z0, z1, **more)

    def slope(t, b0, b1, low, high, first=0.0, last=RUN):
        rings = []
        for a in (first, last):
            k = z + rise * a / RUN
            p, q = at(a, b0), at(a, b1)
            rings.append([(*p, k + low), (*q, k + low), (*q, k + high), (*p, k + high)])
        t.solid(*rings, size=60)
    for i in range(n):
        e = 0.0 if i % 2 else 1.0
        if solid:
            span(s, go * i, go * (i + 1) + 0.6, -wide / 2 + e, wide / 2 - e, max(z, z + up * i - 34) - 0.5, z + up * (i + 1) - 1.0, size=40)
        else:
            span(s, go * i - 2, go * (i + 1) + 3, -wide / 2 + 3, wide / 2 - 3, z + up * (i + 1) - 5, z + up * (i + 1) - 1, size=14)

    # Solid parts are turned boxes: a hull is made of what hangs together, and the faces of solid() don't
    long, turn = math.hypot(RUN, rise), math.atan2(rise, RUN)

    def ramp(b, broad, low, high):
        q, k = (low + high) / 2, z + rise / 2
        x_, y_ = at(RUN / 2 - q * math.sin(turn), b)
        h.box(x_, y_, k + q * math.cos(turn), long, broad, high - low, pitch=math.degrees(turn), yaw={'+x': 0, '-x': 180, '+y': 90, '-y': -90}[way])
    ramp(0, wide, -24, 0)
    for side in (-1, 1):
        if not solid:
            slope(s, side * (wide / 2 - 3), side * (wide / 2 + 3), -16, 16)
        if sides[side > 0]:
            b = side * (wide / 2 + (0 if solid else 0.5))
            for high in (56, 110):
                p, q = at(0, b), at(RUN, b)
                s.path([(*p, z + high), (*q, z + rise + high)], 2.4, 6, size=8)
            for k in range(4):
                a = 6 + (RUN - 12) * k / 3
                p = at(a, b)
                s.box(*p, z + rise * a / RUN + 55, 4, 4, 110)
            ramp(b, 4, 4, 88)


def around(a, b, hole):
    """What is left of the part from a to b beside `hole` (from, to)"""
    return [q for q in ((a, min(b, hole[0])), (max(a, hole[1]), b)) if q[1] - q[0] > 8] if hole else [(a, b)]


def inside(s, x0, x1, y0, y1, z0, z1, free=(), beams='y', step=118, hole=None):
    """What makes a room out of a box: a foot along the walls, a bar at hand height, posts in the wall, beams. `free`: (side of the room, from, to) for doors, windows and what stands there.
    `hole`: (x0, x1, y0, y1) of a stair that goes up through the ceiling, and where one needs room above the head: beams end there"""
    for side, plane, u0, u1 in (('+x', x0, y0, y1), ('-x', x1, y0, y1), ('+y', y0, x0, x1), ('-y', y1, x0, x1)):
        holes = sorted((max(a, u0), min(b, u1)) for w, a, b in free if w == side)
        at, parts = u0 + 0.5, []
        for a, b in (*holes, (u1 - 0.5, u1)):
            if a - at > 6:
                parts.append((at, a))
            at = max(at, b)
        e = 0.4 if side[1] == 'x' else 0.0
        for a, b in parts:
            on(s, side, plane, a, b, -1, 3.4 + e, z0 - 0.4, z0 + 13 + e, size=8)
            on(s, side, plane, a, b, -1, 4.6 + e, z0 + 104 + e, z0 + 112 + e, size=8)
            on(s, side, plane, a, b, -1, 7 + e, z1 - 15 - e, z1 + 0.5, size=12)
            n = max(1, round((b - a) / step))
            for i in range(n + 1):
                u = min(max(a + (b - a) * i / n, a + 5), b - 5)
                on(s, side, plane, u - 5, u + 5, -1, 6.2, z0 - 0.6, z1 - 14, size=11)
    long, across = (x1 - x0, y1 - y0) if beams == 'y' else (y1 - y0, x1 - x0)
    n = max(1, round(long / 150))
    for i in range(n):
        q = (x0 if beams == 'y' else y0) + long * (i + 0.5) / n
        along, other = (hole[2:], hole[:2]) if hole and beams == 'y' else (hole[:2], hole[2:]) if hole else (None, None)
        for a, b in around(*((y0, y1) if beams == 'y' else (x0, x1)), along if hole and other[0] - 8 < q < other[1] + 8 else None):
            s.span(*((q - 8, q + 8, a, b) if beams == 'y' else (a, b, q - 8, q + 8)), z1 - 24, z1 + 0.7)


def paint(s, x0, x1, y0, y1, z0, z1, holes):
    """A coat on the walls of a room, between what inside() puts on them. `holes`: side of the room -> openings (from, to, low, high)"""
    for side, plane, u0, u1 in (('+x', x0, y0, y1), ('-x', x1, y0, y1), ('+y', y0, x0 + 1.2, x1 - 1.2), ('-y', y1, x0 + 1.2, x1 - 1.2)):
        wall(s, Boxes(), side, plane + SIDES[side][1] * 1.6, u0, u1, z0, z1, [(a - 1, b + 1, c - 1, d + 1) for a, b, c, d in holes.get(side, ())], 2.4)


def roof(t, s, box, z, free=(), hole=None):
    """Plates with raised seams, and small things that nobody took down. `free`: boxes (x0, x1, y0, y1) one walks through, `hole`: of a stair, no seam goes over it"""
    x0, x1, y0, y1 = box
    for axis, a, b in ((0, x0, x1), (1, y0, y1)):
        n = max(2, round((b - a) / 170))
        for i in range(1, n):
            q = a + (b - a) * i / n
            along, other = ((hole[2] - 9, hole[3] + 9), hole[:2]) if hole and axis == 0 else ((hole[0] - 9, hole[1] + 9), hole[2:]) if hole else (None, None)
            for c, d in around(*((y0 + 21, y1 - 21) if axis == 0 else (x0 + 21, x1 - 21)), along if hole and other[0] - 12 < q < other[1] + 12 else None):
                s.span(*((q - 3, q + 3, c, d) if axis == 0 else (c, d, q - 3, q + 3)), z - 1, z + 2.2 + 0.5 * axis, size=5)
    r = t.r
    for _ in range(int((x1 - x0) * (y1 - y0) / 52000)):
        w, d, high, x, y = r.uniform(16, 60), r.uniform(16, 60), r.uniform(8, 44), r.uniform(x0 + 60, x1 - 60), r.uniform(y0 + 60, y1 - 60)
        if all(x + w / 2 <= q[0] or x - w / 2 >= q[1] or y + d / 2 <= q[2] or y - d / 2 >= q[3] for q in free):
            (vent if high > 25 else chest if high > 14 else hatch)(t, s if r.random() < 0.6 else t.iron, (x - w / 2, x + w / 2, y - d / 2, y + d / 2, z - 1, z + high))


def stair_frame(t, s, hole, z0, z1, wall_side, low):
    """Around the hole of a stair in a ceiling (z0 to z1): steel along the three cut edges, with a lip above and below, and a beam under the long edge that carries what was cut off.
    `wall_side`: 1 if the wall is at its upper y, else -1. `low`: x of the end where the stair is still far below"""
    x0, x1, y0, y1 = hole
    edge, way = (y0, -1) if wall_side > 0 else (y1, 1)                  # the long edge, and which way the ceiling goes on
    inner = (y0 + 0.2, y1) if wall_side > 0 else (y0, y1 - 0.2)
    t.iron.span(x0 - 7, x1 + 7, edge - way * 1.8, edge + way * 0.4, z0 - 1.4, z1 + 1.2, size=20)
    t.iron.span(x0 - 7, x1 + 7, edge, edge + way * 8, z1 - 0.5, z1 + 1.3, size=20).span(x0 - 7, x1 + 7, edge, edge + way * 8, z0 - 1.6, z0 + 0.5, size=20)
    for x, out in ((x0, -1), (x1, 1)):
        t.iron.span(x - out * 1.8, x + out * 0.4, *inner, z0 - 1.2, z1 + (1.0 if x == low else -1.4), size=20)
        t.iron.span(x, x + out * 7.2, *inner, z1 - 0.5, z1 + 1.0, size=20).span(x, x + out * 7.2, *inner, z0 - 1.2, z0 + 0.5, size=20)
    s.span(x0 - 40, x1 + 40, edge + way * 8.2, edge + way * 22, z0 - 26, z0 + 0.8, size=20)
    for x in (x0 - 30, x0 + (x1 - x0) / 3, x1 - (x1 - x0) / 3, x1 + 24):              # shoes under it, bolts on the lip
        t.iron.span(x, x + 7, edge + way * 7, edge + way * 23.4, z0 - 28, z0 - 25.4, size=6)
    for k in range(int((x1 - x0) / 46) + 1):
        t.iron.tube(x0 + 6 + 46 * k, edge + way * 4.6, z1 + 1.6, 1.3, 1.4, 6, size=3)


# What stands on roofs: x0, x1, y0, y1, z0, z1 is the space it takes, and that is also its collision where it has one

def hatch(t, s, q):
    """A flat lid in a frame"""
    x0, x1, y0, y1, z0, z1 = q
    s.span(x0, x1, y0, y1, z0, z1 - 3).span(x0 + 3, x1 - 3, y0 + 3, y1 - 3, z1 - 3.5, z1)
    for k in (0.25, 0.75):
        t.iron.span(x0 - 1, x0 + 7, y0 + (y1 - y0) * k - 2, y0 + (y1 - y0) * k + 2, z1 - 3.2, z1 + 0.8, size=5)
    y = (y0 + y1) / 2
    t.iron.path([(x1 - 7, y - 5, z1 - 0.5), (x1 - 7, y - 5, z1 + 3), (x1 - 7, y + 5, z1 + 3), (x1 - 7, y + 5, z1 - 0.5)], 0.8, 5, size=5)


def chest(t, s, q):
    """A box with a lid that is wider, and a pipe that comes out and goes into the roof"""
    x0, x1, y0, y1, z0, z1 = q
    s.span(x0 + 2, x1 - 2, y0 + 2, y1 - 2, z0, z1 - 3).span(x0, x1, y0, y1, z1 - 4, z1).span(x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5, z0, z0 + 4)
    t.iron.span(x0 - 1.5, x0 + 1, (y0 + y1) / 2 - 3, (y0 + y1) / 2 + 3, z1 - 8, z1 + 1, size=6)
    y, h = y0 + (y1 - y0) * 0.3, min(z0 + (z1 - z0) * 0.55, z1 - 6)
    t.iron.path([(x1 - 4, y, h), (x1 + 5, y, h), (x1 + 8, y, h - 3), (x1 + 8, y, z0)], 2.0, 6, size=6).tube(x1 - 1, y, h, 3.4, 2.4, 8, pitch=90, size=6)


def vent(t, s, q):
    """A shaft for air: slats on every side, and a lid that stands above it on short posts"""
    x0, x1, y0, y1, z0, z1 = q
    high, body = z1 - z0, z1 - min(9.0, (z1 - z0) * 0.2)
    s.span(x0 - 1, x1 + 1, y0 - 1, y1 + 1, z0, z0 + min(7.0, high * 0.16)).span(x0 + 3, x1 - 3, y0 + 3, y1 - 3, z0, body)
    s.span(x0 - 2, x1 + 2, y0 - 2, y1 + 2, z1 - 3.5, z1).span(x0 + 6, x1 - 6, y0 + 6, y1 - 6, z1 - 0.5, z1 + 2.5)
    for x in (x0 + 4, x1 - 7):
        for y in (y0 + 4, y1 - 7):
            t.iron.span(x, x + 3, y, y + 3, body - 1, z1 - 3, size=7)
    low, top = z0 + min(12.0, high * 0.3), body - 4
    for side, plane, a, b in (('-x', x0 + 3, y0 + 8, y1 - 8), ('+x', x1 - 3, y0 + 8, y1 - 8), ('-y', y0 + 3, x0 + 8, x1 - 8), ('+y', y1 - 3, x0 + 8, x1 - 8)):
        if b - a < 8 or top - low < 6:
            continue
        on(t.iron, side, plane, a, b, -0.5, 0.7, low, top, size=8)
        n = max(2, int((top - low) / 6.5))
        for k in range(n):
            on(s, side, plane, a - 1, b + 1, 0, 2.6, low + (top - low) * k / n + 0.6, low + (top - low) * k / n + 2.6, size=5)
        for u in (a - 2.5, b):
            on(s, side, plane, u, u + 2.5, -0.5, 3, low - 2, top + 2, size=5)


def tank(t, s, q, down):
    """A round one for water out of boards, with hoops and a lid. `down`: where its pipe goes to"""
    x0, x1, y0, y1, z0, z1 = q
    x, y, radius, n = (x0 + x1) / 2, (y0 + y1) / 2, min(x1 - x0, y1 - y0) / 2, 18
    s.span(x0 + 2, x1 - 2, y0 + 2, y1 - 2, z0, z0 + 7)
    for k in range(n):                                      # upright boards: turned boxes, the grain runs along their X
        a = math.tau * k / n
        t.wood.box(x + (radius - 7) * math.cos(a), y + (radius - 7) * math.sin(a), (z0 + z1) / 2, z1 - z0 - 12 - 2.5 * (k % 3), math.tau * (radius - 4) / n - 0.7, 5, pitch=90, yaw=math.degrees(a) + 0.01)
    t.iron.lathe(x, y, z0, [(radius - 10, 7.4), (radius - 10, z1 - z0 - 9)], n)
    for k in (0.16, 0.42, 0.74):
        z = z0 + (z1 - z0) * k
        t.iron.lathe(x, y, z, [(radius - 5, -2.2), (radius - 2.6, -2.2), (radius - 2.6, 2.2), (radius - 5, 2.2)], n, size=5)
        t.iron.span(x - radius + 0.5, x - radius + 6, y - 5, y + 5, z - 3, z + 3, size=6)
    s.lathe(x, y, z1 - 8, [(0.5, 7.9), (radius * 0.45, 6.6), (radius, 2.4), (radius, 0), (0.5, 0)], n)
    t.iron.span(x - 15, x + 15, y - 15, y + 15, z1 - 4, z1 + 1.5).span(x - 3, x + 3, y - 9, y + 9, z1 + 1, z1 + 4, size=5)
    t.iron.path([(x, y, z0 + 2), (x, y, z0 - 9), (down[0], down[1], z0 - 14), down], 4.5, 8).tube(down[0], down[1], down[2] + 2, 9, 4, 12)


def stand(t, s, x0, x1, y0, y1, z0, z1):
    """What a tank stands on: two long sleepers on the roof, three beams across, and the dark ring that its water has left. On four short legs it seemed to hover"""
    for y in (y0 + 24, y1 - 48):
        s.span(x0 - 14, x1 + 14, y, y + 24, z0, z0 + 17)
    for k in range(3):
        x = x0 + 14 + (x1 - x0 - 48) * k / 2
        t.wood.span(x, x + 20, y0 - 6, y1 + 6, z0 + 16.5, z1 + 0.5)
    for x in (x0 + 6, x1 - 12):                             # straps hold it down
        t.iron.span(x, x + 6, y0 + 30, y0 + 42, z0 + 10, z1 + 2, size=6).span(x, x + 6, y1 - 42, y1 - 30, z0 + 10, z1 + 2, size=6)


def pump(t, s, q):
    """A machine under a hood: a foot of concrete, feet of iron, a hood with a door and slats. A pipe comes out of the middle of its top"""
    x0, x1, y0, y1, z0, z1 = q
    x, y, low = (x0 + x1) / 2, (y0 + y1) / 2, z0 + 11
    s.span(x0, x1, y0, y1, z0, low)
    t.iron.span(x0 + 4, x1 - 4, y0 + 4, y1 - 4, low - 0.5, low + 5)
    s.span(x0 + 6, x1 - 6, y0 + 6, y1 - 6, low + 4, z1 - 5).span(x0 + 3, x1 - 3, y0 + 3, y1 - 3, z1 - 6, z1 - 1)
    t.iron.lathe(x, y, z1 - 2, [(17, 0), (17, 3), (13, 3), (13, 6), (0.5, 6)], 14, size=8)
    top = z1 - 9
    for side, plane, a, b in (('-x', x0 + 6, y0 + 12, y1 - 12), ('+x', x1 - 6, y0 + 12, y1 - 12), ('-y', y0 + 6, x0 + 12, x1 - 12), ('+y', y1 - 6, x0 + 12, x1 - 12)):
        half = a + (b - a) * 0.45
        on(s, side, plane, a, half - 3, -0.5, 1.8, low + 8, top, size=8)                # a door
        on(t.iron, side, plane, half - 11, half - 8, 1, 4.5, (low + top) / 2 - 2, (low + top) / 2 + 9, size=5)
        on(t.iron, side, plane, half + 3, b, -0.5, 0.7, low + 8, top, size=8)
        n = max(2, int((top - low - 8) / 6.5))
        for k in range(n):
            z = low + 8 + (top - low - 8) * k / n
            on(s, side, plane, half + 2, b + 1, 0, 2.4, z + 0.6, z + 2.8, size=5)


def chimney(t, s, q):
    x0, x1, y0, y1, z0, z1 = q
    s.span(x0, x1, y0, y1, z0, z1 - 1).span(x0 - 5, x1 + 5, y0 - 5, y1 + 5, z0, z0 + 12).span(x0 - 4, x1 + 4, y0 - 4, y1 + 4, z1 - 22, z1 - 13).span(x0 - 2.5, x1 + 2.5, y0 - 2.5, y1 + 2.5, z1 - 7, z1)
    for x in (x0 + 3, x1 - 6):
        for y in (y0 + 3, y1 - 6):
            t.iron.span(x, x + 3, y, y + 3, z1 - 1, z1 + 3, size=7)


def rail(s, h, x0, y0, x1, y1, z, post=180.0):
    s.rail(x0, y0, x1, y1, z, post)
    if y0 == y1:
        h.span(x0, x1, y0 - 2.5, y0 + 2.5, z + 2, z + 109.5)
    else:
        h.span(x0 - 2.5, x0 + 2.5, y0, y1, z + 2.6, z + 109)


class Town:
    def __init__(self):
        self.r = random.Random(21)
        self.iron, self.wood, self.pane, self.glow = Boxes(), Boxes(), Boxes(), Boxes()        # `pane`: windows, `glow`: the glass of the lamps
        self.iron_hull, self.wood_hull = Boxes(), Boxes()
        self.blue, self.green = Boxes(), Boxes()        # painted walls. The other rooms are bare plaster

    def window(self, s, side, plane, u, z, w, h, kind):
        """Sits on the wall: a frame with depth, in it glass that is lit or not. `kind`: 'lit', 'dark', 'shut' or 'open' (there is a real hole behind it)"""
        for a, b, c, d, deep in ((u - w / 2 - 8, u + w / 2 + 8, z - 9, z, 15), (u - w / 2 - 8, u + w / 2 + 8, z + h, z + h + 9, 12), (u - w / 2 - 8, u - w / 2, z - 0.5, z + h + 0.5, 9), (u + w / 2, u + w / 2 + 8, z - 0.5, z + h + 0.5, 9)):
            on(s, side, plane, a, b, -1, deep, c, d, size=16)
        if kind == 'open':
            return
        if kind == 'shut':
            for k in (-1, 1):
                on(self.wood, side, plane, u + k * w / 4 - w / 4 + 1, u + k * w / 4 + w / 4 - 1, 0, 4, z + 0.5, z + h - 0.5, size=14)
                for q in (0.2, 0.8):
                    on(self.wood, side, plane, u + k * w / 4 - w / 4 + 3, u + k * w / 4 + w / 4 - 3, 3.5, 6, z + h * q - 4, z + h * q + 4, size=5)
            return
        on(self.pane if kind == 'lit' else self.iron, side, plane, u - w / 2, u + w / 2, -0.5, 1.6, z, z + h, size=40)
        on(s, side, plane, u - 2, u + 2, 0.5, 5, z, z + h, size=7)
        on(s, side, plane, u - w / 2, u + w / 2, 0.5, 4.4, z + h * 0.62 - 2, z + h * 0.62 + 2, size=7)
        if self.r.random() < 0.35:                      # its shutters are open
            for k in (-1, 1):
                on(self.wood, side, plane, u + k * (w * 0.75 + 9) - w / 4, u + k * (w * 0.75 + 9) + w / 4, 1, 4.5, z, z + h, size=14)

    def facade(self, s, side, plane, u0, u1, floors, free=(), lit=0.3, step=170, relief=True):
        """What makes a wall one of a house: bands, windows, boxes, pipes. `free`: (u0, u1, z0, z1) stay empty. `floors`: heights"""
        r = self.r

        def empty(a, b, c, d):
            return all(b <= q[0] or a >= q[1] or d <= q[2] or c >= q[3] for q in free)
        taken = []
        for low, high in zip(floors, floors[1:]):
            edges = sorted({u0 - 5, u1 + 5, *(v for q in free if q[2] < high + 6 and q[3] > high - 18 for v in q[:2] if u0 < v < u1)})
            for a, b in zip(edges, edges[1:]):
                if empty(a + 0.5, b - 0.5, high - 18, high + 6):
                    on(s, side, plane, a, b, -1, 7, high - 18, high + 4, size=14)
            n = max(1, int((u1 - u0 - 40) // step))
            for i in range(n):
                u = u0 + (u1 - u0) * (i + 0.5) / n + r.uniform(-14, 14)
                w, h, z = r.choice((56, 64, 84)), r.choice((92, 112, 126)), low + r.choice((92, 98, 104))
                if z + h > high - 30 or not empty(u - w - 14, u + w + 14, z - 12, z + h + 12):
                    continue
                k = r.random()
                self.window(s, side, plane, u, z, w, h, 'lit' if k < lit else 'dark' if k < lit + 0.38 else 'shut')
                taken.append((u - w - 14, u + w + 14, z - 14, z + h + 14))
        if not relief:
            return
        for _ in range(int((u1 - u0) * (floors[-1] - floors[0]) / 26000)):      # boxes, vents and plates
            w, h, u, z = r.uniform(18, 70), r.uniform(20, 90), r.uniform(u0 + 44, u1 - 44), r.uniform(floors[0] + 20, floors[-1] - 110)
            q = (u - w / 2 - 4, u + w / 2 + 4, z - 4, z + h + 4)
            if empty(*q) and all(q[1] <= t[0] or q[0] >= t[1] or q[3] <= t[2] or q[2] >= t[3] for t in taken):
                taken.append(q)
                deep = r.uniform(4, 24)
                self.fitting(s if r.random() < 0.6 else self.iron, side, plane, u - w / 2, u + w / 2, z, z + h, deep,
                             lambda *p: p[2] > floors[0] + 8 and empty(*p) and all(p[1] <= t[0] or p[0] >= t[1] or p[3] <= t[2] or p[2] >= t[3] for t in taken if t != q))
        for _ in range(max(1, int((u1 - u0) / 420))):                           # pipes
            u, radius = r.uniform(u0 + 16, u1 - 16), r.choice((3.2, 4.5, 7))
            axis, way = SIDES[side]
            if empty(u - 10, u + 10, floors[0], floors[-1]) and all(u + 9 <= t[0] or u - 9 >= t[1] for t in taken):
                v = plane + way * (radius + 5)
                self.iron.path([((v, u) if axis == 0 else (u, v)) + (z,) for z in (floors[0] + 2, floors[-1] - 24)], radius, 8, size=2 * radius)
                for z in range(int(floors[0]) + 90, int(floors[-1]) - 60, 230):
                    on(self.iron, side, plane, u - radius - 3, u + radius + 3, -1, radius * 2 + 7, z, z + 6, size=8)

    def fitting(self, s, side, plane, u0, u1, z0, z1, deep, clear):
        """Something that somebody put on a wall: a hatch, a cabinet with its cable, slats for air or a small tank. `clear`(u0, u1, z0, z1): nothing else is there.
        It has its own dice, so that the windows stay where they are"""
        d, (axis, way), w, h, u, iron = random.Random(f'{side} {plane:.0f} {u0:.0f} {z0:.0f}'), SIDES[side], u1 - u0, z1 - z0, (u0 + u1) / 2, self.iron

        def at(u, out, z):
            return (plane + way * out, u, z) if axis == 0 else (u, plane + way * out, z)

        def part(to, a, b, low, high, c, e, size=5.0):
            on(to, side, plane, a, b, low, high, c, e, size=size)
        if deep < 9:                                        # a hatch in its frame
            for a, b, c, e in ((u0, u1, z0, z0 + 4), (u0, u1, z1 - 4, z1), (u0, u0 + 4, z0 + 3.8, z1 - 3.8), (u1 - 4, u1, z0 + 3.8, z1 - 3.8)):
                part(s, a, b, -1, deep, c, e, 6)
            part(s, u0 + 3.6, u1 - 3.6, -1, deep - 2.2, z0 + 3.6, z1 - 3.6, 12)
            for k in (0.25, 0.75):
                part(iron, u0 - 1, u0 + 6, deep - 1.5, deep + 1.2, z0 + h * k - 3, z0 + h * k + 3)
            part(iron, u1 - 9, u1 - 6.5, deep - 2.5, deep + 2.5, z0 + h * 0.42, z0 + h * 0.58)
            return
        if deep > 15 and w > 32 and d.random() < 0.6:       # a small tank that lies on two brackets
            radius = min(h / 2, 15.0, deep * 0.7)
            z = z0 + radius + 3
            s.path([at(u0, radius + 3, z), at(u1, radius + 3, z)], radius, 12, size=2 * radius)
            for q in (u0 + w * 0.2, u1 - w * 0.2):
                part(iron, q - 2, q + 2, -1, radius * 2 + 5, z - radius - 3.5, z - radius + 1, 6)
                part(iron, q - 2, q + 2, radius * 2 + 1.5, radius * 2 + 4, z - radius, z + radius * 0.4)
            part(iron, u - 2.5, u + 2.5, radius, radius + 6, z + radius - 1, z + radius + 5)
            if clear(u - 4, u + 4, z + radius + 6, z + radius + 60):
                iron.path([at(u, radius + 3, z + radius), at(u, radius + 3, z + radius + 48), at(u, radius - 1, z + radius + 54), at(u, -3, z + radius + 54)], 1.8, 6, size=6)
            return
        if h < 1.15 * w:                                    # slats for air, with a small roof
            for a, b, c, e in ((u0, u1, z0, z0 + 3.5), (u0, u0 + 3.5, z0 + 3.2, z1 - 1), (u1 - 3.5, u1, z0 + 3.2, z1 - 1)):
                part(s, a, b, -1, deep, c, e, 6)
            part(iron, u0 + 3, u1 - 3, -1, deep - 6, z0 + 3, z1 - 1, 14)
            n = max(2, int(h / 8))
            for k in range(n):
                z = z0 + 4.5 + (h - 7) * k / n
                part(s, u0 + 3, u1 - 3, deep - 7, deep - 0.8 + 0.4 * (k % 2), z, z + 2.4)
            part(s, u0 - 2.5, u1 + 2.5, -1, deep + 5, z1 - 1.5, z1 + 2, 8)
            return
        part(s, u0 + 1, u1 - 1, -1, deep, z0, z1 - 2, max(6, deep))      # a cabinet: door, lid, handle and the cable below it
        part(s, u0 - 2, u1 + 2, -1, deep + 4, z1 - 3, z1 + 1, 8)
        part(s, u0 + 4, u1 - 4, deep - 0.5, deep + 1.5, z0 + 4, z1 - 7, 8)
        part(iron, u1 - 9, u1 - 6.5, deep + 1, deep + 4, z0 + h * 0.40, z0 + h * 0.56)
        for k in (0.2, 0.8):
            part(iron, u0 + 1.5, u0 + 5, deep + 0.6, deep + 2.6, z0 + h * k - 2.5, z0 + h * k + 2.5)
        for i, q in enumerate((u - w * 0.16, u + w * 0.16)[:1 + (w > 34)]):
            long = d.uniform(38, 90) + 14 * i
            if clear(q - 3, q + 3, z0 - long - 8, z0 - 2):
                iron.path([at(q, 4.5, z0 + 2), at(q, 4.5, z0 - long), at(q, 2, z0 - long - 5), at(q, -3, z0 - long - 5)], 1.7, 6, size=6)
                part(iron, q - 3.5, q + 3.5, -1, 7, z0 - long * 0.6, z0 - long * 0.6 + 2.5)

    def legs(self, xs, ys, z0, z1, thick=6.0):
        """Turned boxes: the grain of the wood runs along their X"""
        for x in xs:
            for y in ys:
                self.wood.box(x + thick / 2, y + thick / 2, (z0 + z1) / 2, z1 - z0, thick, thick, pitch=90)

    def parapet(self, s, h, box, z, gaps=(), high=46, thick=22):
        """`gaps`: (side, from, to)"""
        x0, x1, y0, y1 = box
        for side, plane, u0, u1 in (('-x', x0, y0, y1), ('+x', x1, y0, y1), ('-y', y0, x0 + thick, x1 - thick), ('+y', y1, x0 + thick, x1 - thick)):
            holes = [(max(a, u0), min(b, u1), z - 1, z + high) for g, a, b in gaps if g == side]
            wall(s, h, side, plane, u0, u1, z - 0.5, z + high, holes, thick)

    def lamp(self, name, hangs=None):
        """Glass in an iron cage. `hangs`: height of what it hangs from, else something holds it from the side"""
        _, x, y, z, *_ = next(q for q in LAMPS if q[0] == name)
        self.glow.span(x - 7, x + 7, y - 7, y + 7, z - 10, z + 10, size=20)
        self.iron.span(x - 11, x + 11, y - 11, y + 11, z + 10, z + 15).span(x - 9, x + 9, y - 9, y + 9, z - 13, z - 10)
        for a in (-1, 1):
            for b in (-1, 1):
                self.iron.box(x + a * 8.5, y + b * 8.5, z, 1.6, 1.6, 21)
        if hangs:
            self.iron.span(x - 1.2, x + 1.2, y - 1.2, y + 1.2, z + 14, hangs)


def lantern():
    """The same as Town.lamp(), on a post"""
    iron, glass, z = Boxes(), Boxes(), 226.0
    iron.tube(0, 0, 105, 4.2, 210, 10).box(0, 0, 3, 26, 26, 6).box(0, 0, 9, 14, 14, 8).lathe(0, 0, 150, [(4.0, -4), (6.4, -4), (6.4, 4), (4.0, 4)], 10, size=6)
    for a in (-1, 1):
        iron.box(a * 9.5, 9.5, 5.5, 4, 4, 3).box(a * 9.5, -9.5, 5.5, 4, 4, 3)
        for b in (-1, 1):
            iron.box(a * 8.5, b * 8.5, z, 1.6, 1.6, 21)
    iron.span(-9, 9, -9, 9, z - 13, z - 10).span(-11, 11, -11, 11, z + 10, z + 14).span(-6, 6, -6, 6, z + 13.5, z + 19).span(-1.5, 1.5, -1.5, 1.5, z + 18.5, z + 24)
    glass.span(-7, 7, -7, 7, z - 10, z + 10, size=20)
    return iron, glass, Boxes().span(-6, 6, -6, 6, 0, 240)


def ground(t):
    s, h, r = Boxes(), Boxes(), t.r
    s.span(X0, X1, -HALF, HALF, -60, -5)
    h.span(X0, X1, -HALF, HALF, -60, 0)
    inside = [(q[0], q[1], q[2], q[3]) for q in (A, B, C, D, E, SHED)]
    x = X0 + 1.0
    while x < X1 - 2:                                                       # paving
        b = min(x + r.choice((150, 190, 230)), X1 - 1)
        if X1 - b < 90:
            b = X1 - 1
        y = -HALF + 1.0
        while y < HALF - 2:
            d = min(y + r.choice((130, 210, 260, 340)), HALF - 1)
            if HALF - d < 90:
                d = HALF - 1
            if not any(q[0] < x and b < q[1] and q[2] < y and d < q[3] for q in inside):
                s.span(x + 0.7, b - 0.7, y + 0.7, d - 0.7, -6, -0.9 * r.random(), size=5)
            y = d
        x = b
    for box, floor in ((A, 0.3), (B, 0.4)):                                 # floors inside
        s.span(box[0] + 10, box[1] - 10, box[2] + 10, box[3] - 10, -7, floor)
    for y in (-1230, -640, 0, 640, 1230):                                   # girders
        s.span(X0 + 40, X1 - 40, y - 34, y + 34, -172, -59)
    for i in range(10):
        x = X0 + 90 + 395 * i
        s.span(x - 22, x + 22, -HALF + 30, HALF - 30, -138, -58.5)
    for side in (-1, 1):                                                    # the edge, lower at the openings
        for x0, x1 in ((X0, X1),) if side < 0 else ((X0, QUAY - GATE - 6), (QUAY + GATE + 6, X1)):
            for t_ in (s, h):
                t_.span(x0, x1, side * (HALF - 22), side * (HALF + 0.5), -150 if t_ is s else -60.5, 13)
    s.span(QUAY - GATE - 7, QUAY + GATE + 7, HALF - 22, HALF + 0.3, -150, -1)
    for x0, x1 in ((X0 - 0.5, X0 + 21), (X1 - 21, X1 + 0.5)):
        for y0, y1 in ((-HALF + 21, -GATE - 6), (GATE + 6, HALF - 21)):
            for t_ in (s, h):
                t_.span(x0, x1, y0, y1, -150.6 if t_ is s else -61, 12.4)
        s.span(x0 + 0.4, x1 - 0.4, -GATE - 7, GATE + 7, -150, -1)
    for x, y in ROPES:                                                      # what the ropes hold
        for t_ in (s, h):
            t_.span(x - 62, x + 62, y - 62, y + 62, -176, 74)
        s.span(x - 74, x + 74, y - 74, y + 74, -1, 20).span(x - 48, x + 48, y - 48, y + 48, 73, 96)
    # The square: a round basin that has been dry for long, the lamp stands in it. What one sees of it is SM_Rise_Basin
    x, y = BASIN
    s.lathe(x, y, 0, [(147, -2), (147, 31), (126, 31), (122, 10), (38, 6)], 48, size=60)
    for k in range(10):
        a = math.tau * k / 10
        h.box(x + 138 * math.cos(a), y + 138 * math.sin(a), 19, 26, 92, 42, yaw=math.degrees(a) + 0.01)
    h.span(x - 18, x + 18, y - 18, y + 18, 0, 200)
    for box, high in (((3060, 3330, -1360, -1040), 268), ((3120, 3400, 1000, 1360), 300)):       # two small houses at the front, both closed
        x0, x1, y0, y1 = box
        for t_ in (s, h):
            t_.span(x0, x1, y0, y1, -1, high)
        s.span(x0 - 16, x1 + 16, y0 - 14, y1 + 14, high - 1, high + 16)
        side = '+y' if y0 < 0 else '-y'
        t.facade(s, side, y1 if y0 < 0 else y0, x0, x1, (0, high), lit=0.0, step=130)
        t.facade(s, '-x', x0, y0, y1, (0, high), lit=0.4, step=150)
        t.facade(s, '+x', x1, y0, y1, (0, high), lit=0.4, step=150)
    for i, (x, y, w, d, high) in enumerate(((2950, -1200, 60, 90, 62), (2946, -1100, 46, 58, 40), (3450, 1230, 80, 60, 70), (1120, 420, 60, 80, 58), (1110, 330, 44, 60, 36), (3000, 1160, 70, 70, 64))):
        for t_ in (t.wood, t.wood_hull):
            t_.span(x - w / 2, x + w / 2, y - d / 2, y + d / 2, 0.6 + 0.1 * i, high)
        for q in (0.12, 0.88):
            t.wood.span(x - w / 2 - 2, x + w / 2 + 2, y - d / 2 - 2, y + d / 2 + 2, high * q - 4, high * q + 4)
    return s, h


def house_gate(t):
    s, h = Boxes(), Boxes()
    x0, x1, y0, y1 = A
    i0, i1, j0, j1 = x0 + T, x1 - T, y0 + T, y1 - T
    street = (-150, 150, -1, 300)
    look, back = (-90, 90, 484, 664), (-70, 70, 492, 640)
    up = (900, 1030, 400, 632)
    wall(s, h, '-x', x0, y0, y1, -1, 760, [street, back])
    wall(s, h, '+x', x1, y0, y1, -1, 760, [street, look])
    wall(s, h, '-y', y0, i0, i1, -1, 760)
    wall(s, h, '+y', y1, i0, i1, -1, 760, [up])
    slab(s, h, i0, i1, j0, j1, 360, 400, (410, 760, j0 - 0.0, j0 + WIDE))
    slab(s, h, x0, x1, y0, y1, 760, 800)
    wall(s, h, '+y', -150, i0, i1, -1, 361, [(560, 700, -1, 230)])                      # beside the street
    wall(s, h, '-y', 150, i0, i1, -1, 361)
    s.span(x0 + 6, x1 - 6, -151, 151, 300, 361)                                         # its ceiling, with beams
    h.span(x0 + 6, x1 - 6, -151, 151, 300, 361)
    for x in (330, 500, 800, 970):
        s.span(x - 13, x + 13, -151, 151, 280, 301)
        for side in (-1, 1):
            s.span(x - 12, x + 12, side * 136, side * 151, -1, 281)
    wall(s, h, '+y', -150, i0, i1, 399, 761, [(480, 640, 399, 632)])                    # rooms upstairs
    wall(s, h, '-y', 150, i0, i1, 399, 761, [(720, 880, 399, 632)])
    stair(s, h, 930, j0 + WIDE / 2 + 0.5, 0, '-x', solid=True, sides=(0, 0))
    rail(t.iron, t.iron_hull, 410, j0 + WIDE + 6, 764, j0 + WIDE + 6, 400)
    rail(t.iron, t.iron_hull, 764, j0 + 4, 764, j0 + WIDE + 6, 400, 90)
    for q, side, plane in ((street, '-x', x0), (street, '+x', x1)):                     # a heavy frame around the street
        for a, b, c, d in ((-178, -149, 0, 330), (149, 178, 0, 330), (-190, 190, 299, 338)):
            on(s, side, plane, a, b, -1, 15 if c else 12, c, d)
    for q, side, plane in ((look, '+x', x1), (back, '-x', x0)):
        t.window(s, side, plane, 0, q[2], q[1] - q[0], q[3] - q[2], 'open')
    on(s, '+y', y1, up[0] - 14, up[0], -1, 8, 400, 646)
    on(s, '+y', y1, up[1], up[1] + 14, -1, 8, 400, 646)
    on(s, '+y', y1, up[0] - 14, up[1] + 14, -1, 9, 632, 648)
    t.parapet(s, h, A, 800, [('+x', -775, -590), ('+y', 262, 362)])
    floors = (0, 400, 800)
    t.facade(s, '-x', x0, y0, y1, floors, [(-200, 200, 0, 345), (-110, 110, 470, 660)], lit=0.45)
    t.facade(s, '+x', x1, y0, y1, floors, [(-200, 200, 0, 345), (-130, 130, 460, 690), (-770, -555, 0, 640)], lit=0.45)
    t.facade(s, '-y', y0, x0, x1, floors, lit=0.3)
    t.facade(s, '+y', y1, x0, x1, floors, [(240, 1050, 370, 800)], lit=0.4)
    for side, plane, u in (('-y', 150, 420), ('-y', 150, 860), ('+y', -150, 860)):      # doors and windows of the others along the street
        on(s, side, plane, u - 62, u + 62, -1, 7, -1, 226)
        on(t.wood, side, plane, u - 50, u + 50, 5, 11, 1, 212)
        on(t.iron, side, plane, u + 34, u + 40, 10, 16, 96, 112)
    t.window(s, '-y', 150, 640, 104, 70, 104, 'lit')
    # Upstairs: a table at the window, shelves, a bed behind the wall
    for a, b in ((t.wood, 1), (t.wood_hull, 0)):
        a.span(900, 1024, -128, -60, 470, 474.5)
        a.span(304, 344, 200, 392, 400.5, 444)
    t.legs((905, 1015), (-124, -68), 400.5, 470.5)
    t.wood.span(908, 1018, -121, -118, 460, 470.3).span(908, 1018, -71, -68, 460, 470.3)
    t.wood.span(352, 380, 214, 380, 400.5, 402.5)
    for z in (470, 520, 570):
        t.wood.span(520, 690, 126, 149, z, z + 3.5).span(400, 560, 596, 614, z + 30, z + 33.5)
    t.wood_hull.span(520, 690, 128, 151, 468, 600)
    r = t.r
    for z in (473.5, 523.5, 573.5):                                                     # jars and boxes on them
        x = 528
        while x < 676:
            w, high = r.uniform(7, 15), r.uniform(9, 26)
            if r.random() < 0.7:
                (t.wood if r.random() < 0.5 else t.iron).span(x, x + w, 141 - w * 0.8, 146 - r.uniform(0, 4), z - 0.2, z + high)
            x += w + r.uniform(2, 9)
    inside(s, i0, i1, -150 + 0, 150 + 0, 400, 760, [('+x', -92, 92), ('-x', -110, 110), ('+y', 478, 642), ('-y', 512, 700), ('-y', 718, 882)])
    paint(t.blue, i0, i1, -150, 150, 400.5, 746, {'+x': [(-70, 70, 492, 640)], '-x': [(-90, 90, 484, 664)], '+y': [(480, 640, 399, 632)], '-y': [(720, 880, 399, 632)]})
    inside(s, i0, i1, 150 + T, j1, 400, 760, [('+y', 718, 882), ('-y', 896, 1034), ('-y', 396, 564)])
    inside(s, i0, i1, j0, -150 - T, 400, 760, [('-y', 478, 642), ('+y', i0, 770)])
    inside(s, i0, i1, j0 + WIDE + 4, -150 - T, 0, 360, [('-y', 558, 702), ('+x', j0, -600), ('-x', j0, -590), ('+y', i0, i1)])
    roof(t, s, A, 800, [(250, 380, 380, 640), (380, 640, -120, 560), (560, 1060, -480, 180), (780, 1060, -760, -440), (410, 660, -570, -330), (740, 870, 370, 530), (680, 720, -270, -130)])
    x, y, z = CAGE                                                                      # an arm for the cage
    t.iron.span(x - 1, x1 - T + 1, y - 1, y + 1, z + 14, z + 16).span(x - 0.8, x + 0.8, y - 0.8, y + 0.8, z - 0.5, z + 15).span(x1 - T - 1.5, x1 - T + 1, y - 4, y + 4, z + 5, z + 25)
    # On the roof: a tank on legs, vents, a mast
    for q in ((420, 640, -560, -340, 830, 985), (760, 850, 380, 520, 799, 872), (930, 990, -300, -220, 799, 856)):
        h.span(*q)
        tank(t, s, q, (560, -400, 799)) if q[4] > 800 else vent(t, s, q)
    stand(t, s, 420, 640, -560, -340, 799, 831)
    t.iron.path([(700, -200, 799), (700, -200, 1190)], 5, 8).path([(700, -260, 1120), (700, -140, 1120)], 2, 6, size=6).path([(700, -240, 1160), (700, -160, 1160)], 2, 6, size=6)
    t.iron_hull.span(694, 706, -206, -194, 799, 1000)
    t.lamp('Passage', 301)
    t.lamp('Upstairs', 761)
    # Outside, up to the roof
    k = (t.iron, t.iron_hull)
    x, y = (878, 1052), (y1 + 2, y1 + 10 + WIDE)
    for a in k:
        a.span(*x, *y, 390, 399.6)
    for q in (890, 1030):
        t.iron.span(q, q + 10, y1 - 4, y[1] - 4, 372, 391).solid([(q, y1 + 1, 270), (q + 10, y1 + 1, 270), (q + 10, y1 + 1, 290), (q, y1 + 1, 290)],
                                                               [(q, y[1] - 16, 366), (q + 10, y[1] - 16, 366), (q + 10, y[1] - 16, 386), (q, y[1] - 16, 386)], size=20)
    rail(*k, x[0] + 6, y[1] - 4, x[1] - 3, y[1] - 4, 400, 90)
    rail(*k, x[1] - 3, y[0] + 4, x[1] - 3, y[1] - 4, 400, 90)
    stair(*k, 878, y1 + 8 + WIDE / 2, 400, '-x', sides=(0, 1))
    for a in k:
        a.span(236, 360, *y, 790, 799.6)
    rail(*k, 240, y[0] + 4, 240, y[1] - 4, 800, 90)
    rail(*k, 240, y[1] - 4, 358, y[1] - 4, 800, 90)
    for q in (250, 336):
        t.iron.span(q, q + 10, y1 - 4, y[1] - 4, 772, 791).span(q, q + 10, y[1] - 14, y[1] - 4, 1 if q < 300 else 640, 773)
    x, y, z = LAMPS[2][1:4]
    t.lamp('Stair')
    t.iron.span(x - 2, x + 2, y1 - 1, y + 2, z + 15, z + 19)
    return s, h


def house_row(t):
    s, h = Boxes(), Boxes()
    x0, x1, y0, y1 = E
    for t_ in (s, h):
        t_.span(x0, x1, y0, y1, -1, 800)
        t_.span(SHED[0] - 1, SHED[1] + 1, SHED[2] + 4, SHED[3], -1, 600)
        for i in range(3):                                                  # back up, for whoever fell short
            t_.span(1228, x0 + 1, -1010 - 104 * (i + 1), -1010 - 104 * i, 599, 650 + 50 * i - (0 if t_ is h else 0.4))
    roof(t, s, E, 800, [(1330, 1640, -830, -640), (1330, 1480, -1240, -1090), (1420, 1960, -980, -780), (1480, 1860, -1330, -1130), (1640, 1710, -770, -640)])
    t.parapet(s, h, E, 800, [('-x', -815, -630), ('-x', -1224, -1110), ('+x', -968, -812)])
    floors = (0, 270, 535, 800)
    t.facade(s, '+y', y1, x0, x1, floors, lit=0.45)
    t.facade(s, '+x', x1, y0, y1, floors, [(-980, -800, 740, 800)], lit=0.35)
    t.facade(s, '-y', y0, x0, x1, floors, lit=0.3)
    t.facade(s, '-x', x0, -790, y1, (600, 800), [(-830, -600, 770, 800)], lit=0.0, relief=False)
    t.facade(s, '+y', SHED[3], SHED[0], SHED[1], (0, 300, 600), lit=0.5, step=130)
    for make, q in ((pump, (1500, 1610, -1290, -1150, 799, 880)), (pump, (1720, 1840, -1310, -1230, 799, 850)), (chimney, (1650, 1700, -760, -710, 799, 900)), (vent, (1100, 1160, -700, -640, 599, 640))):
        h.span(*q)
        make(t, s, q)
    t.iron.path([(1555, -1220, 880), (1555, -1220, 960), (1600, -1220, 990), (1700, -1220, 990), (1780, -1262, 960), (1780, -1262, 848)], 11, 10)
    s.box(1675, -735, 906, 66, 66, 10)
    k = (t.iron, t.iron_hull)                                               # over to C
    for a in k:
        a.span(x1 - 24, C[0] + 24, -958, -822, 791, 800.6)
    for y in (-951, -835):
        t.iron.span(x1 - 40, C[0] + 1, y, y + 6, 772, 792)
    for y in (-955, -825):
        rail(*k, x1 + 2, y, C[0] - 2, y, 800, 90)
    t.lamp('Row')
    x, y, z = LAMPS[3][1:4]
    t.iron.path([(x + 26, y, 799), (x + 26, y, z + 30), (x, y, z + 30), (x, y, z + 14)], 2.6, 6)
    return s, h


def house_high(t):
    s, h = Boxes(), Boxes()
    x0, x1, y0, y1 = C
    i0, i1, j0, j1 = x0 + T, x1 - T, y0 + T, y1 - T
    door, look = (-960, -820, 799, 1032), (-1000, -600, 880, 1076)
    for t_ in (s, h):
        t_.span(x0, x1, y0, y1, -1, 800)
    wall(s, h, '-x', x0, y0, y1, 799.5, 1160, [door])
    wall(s, h, '+x', x1, y0, y1, 799.5, 1160, [look])
    wall(s, h, '-y', y0, i0, i1, 799.5, 1160)
    wall(s, h, '+y', y1, i0, i1, 799.5, 1160)
    slab(s, h, i0, i1, j0, j1, 1160, 1200, (2360, 2710, j0, j0 + WIDE))
    for side, plane, a, b in (('-x', x0, y0, y1), ('+x', x1, y0, y1), ('-y', y0, i0, i1), ('+y', y1, i0, i1)):
        wall(s, h, side, plane, a, b, 1159.5, 1200.5, (), T + 1)
    stair(s, h, 2190, j0 + WIDE / 2 + 0.5, 800, '+x', solid=True, sides=(0, 0))
    rail(t.iron, t.iron_hull, 2356, j0 + WIDE + 6, 2706, j0 + WIDE + 6, 1200)
    rail(t.iron, t.iron_hull, 2356, j0 + 4, 2356, j0 + WIDE + 6, 1200, 90)
    on(s, '-x', x0, door[0] - 16, door[0], -1, 10, 802, 1046)
    on(s, '-x', x0, door[1], door[1] + 16, -1, 10, 802, 1046)
    on(s, '-x', x0, door[0] - 18, door[1] + 18, -1, 12, 1032, 1050)
    t.window(s, '+x', x1, -800, look[2], look[1] - look[0], look[3] - look[2], 'open')
    for u in (-900, -800, -700):
        on(s, '+x', x1, u - 4, u + 4, -T + 6, -8, look[2] - 1, look[3] + 1)
    t.parapet(s, h, C, 1200, [('+y', 2738, 2850)])
    floors = (0, 270, 535, 800)
    t.facade(s, '-x', x0, y0, y1, (*floors, 1200), [(-990, -790, 740, 1070)], lit=0.4)
    t.facade(s, '+y', y1, x0, x1, (*floors, 1200), [(2050, 2870, 760, 1200)], lit=0.45)
    t.facade(s, '+x', x1, y0, y1, (*floors, 1200), [(-1030, -570, 850, 1110)], lit=0.35)
    t.facade(s, '-y', y0, x0, x1, (*floors, 1200), lit=0.3)
    hole = (2360, 2710, j0, j0 + WIDE)
    stair_frame(t, s, hole, 1160, 1200, -1, 2360)
    for x in (2230, 2420, 2610):                                            # beams below the ceiling
        s.span(x - 11, x + 11, j0 + WIDE + 21 if x > 2350 else j0, j1, 1134, 1161)
    inside(s, i0, i1, j0, j1, 800, 1160, [('+x', -962, -818), ('-x', -1002, -598), ('+y', 2100, i1), ('-y', 2270, 2360), ('+x', -646, -440), ('+x', j0, -1130), ('-x', j0, -1130)], step=132, hole=(2290, 2726, j0, j0 + WIDE + 21))
    roof(t, s, C, 1200, [(2340, 2860, -1300, -1120), (2520, 2860, -1130, -420), (2060, 2860, -680, -420)], hole)
    # The room: this is where the ropes are looked after
    for t_ in (t.wood, t.wood_hull):
        t_.span(2520, 2700, -520, -450, 870, 875)
        t_.span(2100, 2150, -640, -470, 800.5, 960)
    t.legs((2526, 2688), (-514, -462), 800.4, 870.5)
    t.wood.span(2529, 2691, -512, -509, 860, 870.3).span(2529, 2691, -459, -456.5, 860, 870.3)
    for i in range(4):
        t.wood.span(2150, 2153, -634 + 42 * i, -598 + 42 * i, 812, 950)
    t.iron.path([(2300, -462, 801), (2300, -462, 1159)], 9, 10).path([(2340, -460, 801), (2340, -460, 1159)], 5, 8)
    for z, radius in ((960, 24), (1030, 15)):
        t.iron.path([(2300 + radius * math.cos(a), -484, z + radius * math.sin(a)) for a in (math.tau * i / 12 for i in range(13))], 2, 6, size=8).tube(2300, -476, z, 2.5, 18, 8, roll=90)
    for t_ in (t.wood, t.wood_hull):                                                    # a bench below the window, a spool in the corner, a chest
        t_.span(2790, 2831, -950, -650, 843, 848)
        t_.span(2380, 2476, -492, -448, 800.4, 846)
    for y in (-930, -805, -682):
        t.wood.span(2794, 2826, y, y + 12, 800.4, 843.5)
    t.wood.span(2378, 2478, -494, -447, 838, 841).span(2424, 2432, -496, -490, 826, 842, size=4)
    t.wood.lathe(2768, -508, 800.4, [(0.4, 0), (44, 0), (44, 6), (17, 6), (17, 62), (44, 62), (44, 68), (0.4, 68)], 14)
    t.wood_hull.span(2732, 2804, -544, -472, 800.4, 868)
    for i in range(6):                                                                  # rope on it, and coils on the wall above the table
        t.iron.path([(2768 + 25 * math.cos(a), -508 + 25 * math.sin(a), 812 + 8.6 * i) for a in (math.tau * k / 12 for k in range(13))], 4.2, 5, size=8)
    t.wood.span(2500, 2730, -453, -447.5, 1010, 1024)
    for i, (x, radius) in enumerate(((2526, 21), (2584, 26), (2640, 17), (2694, 23))):
        t.iron.tube(x, -461, 1017, 1.6, 16, 6, roll=90)
        for k in range(2):
            t.iron.path([(x + (radius - 3 * k) * math.cos(a) * 0.8, -458 - 4 * k, 1016 - radius + (radius - 3 * k) * math.sin(a)) for a in (math.tau * j / 12 for j in range(13))], 1.9, 5, size=8)
    paint(t.green, i0, i1, j0, j1, 800.5, 1010, {'+x': [door], '-x': [look]})
    x, y, z = LAMPS[4][1:4]                                                             # a cold tube below the middle beam, place_rise.py adds the light
    t.iron.span(x - 8, x + 8, y - 76, y + 76, z + 9, z + 13)
    for k in (-1, 1):
        t.iron.span(x - 1.5, x + 1.5, y + 55 * k - 1.5, y + 55 * k + 1.5, z + 12.5, 1134.5)
    # The shelter on the roof, and the console
    for x in (2552, 2838):
        for y in (-944, -576):
            t.iron.span(x - 5, x + 5, y - 5, y + 5, 1199, 1476)
            t.iron_hull.span(x - 5, x + 5, y - 5, y + 5, 1199, 1476)
    for t_ in (s, h):
        t_.span(2530, 2870, -966, -554, 1475, 1489)
    for x in (2560, 2695, 2830):
        t.iron.span(x - 5, x + 5, -950, -570, 1462, 1476)
    for t_ in (s, h):
        t_.span(LEVER[0], 2830, LEVER[1] - 30, LEVER[1] + 30, 1199, 1352)
    s.span(LEVER[0] - 5, 2834, LEVER[1] - 35, LEVER[1] + 35, 1351, 1358).span(LEVER[0] - 12, 2834, LEVER[1] - 38, LEVER[1] + 38, 1199, 1211)
    t.iron.path([(2824, LEVER[1] + 36, 1206), (2824, LEVER[1] + 44, 1290), (2824, LEVER[1] + 44, 1470)], 3, 8)
    t.lamp('Shelter', 1476)
    # Outside: down to the bridge
    k = (t.iron, t.iron_hull)
    y = (y1 + 2, y1 + 10 + WIDE)
    for a in k:
        a.span(2738, 2862, *y, 1190, 1199.6)
        a.span(2058, 2220, *y, 790, 799.6)
    rail(*k, 2858, y[0] + 4, 2858, y[1] - 4, 1200, 90)
    rail(*k, 2742, y[1] - 4, 2858, y[1] - 4, 1200, 90)
    rail(*k, 2062, y[0] + 4, 2062, y[1] - 4, 800, 90)
    stair(*k, 2220, y1 + 8 + WIDE / 2, 800, '+x', sides=(0, 1))
    for x, z in ((2752, 1191), (2840, 1191), (2072, 791), (2196, 791)):
        t.iron.span(x, x + 10, y1 - 4, y[1] - 4, z - 20, z).solid([(x, y1 + 1, z - 130), (x + 10, y1 + 1, z - 130), (x + 10, y1 + 1, z - 108), (x, y1 + 1, z - 108)],
                                                                  [(x, y[1] - 16, z - 30), (x + 10, y[1] - 16, z - 30), (x + 10, y[1] - 16, z - 10), (x, y[1] - 16, z - 10)], size=20)
    y0_, y1_ = y[1], D[2]                                                   # over the street
    for a in k:
        a.span(2068, 2204, y0_ - 1, y1_ + 24, 790.6, 800.2)
    for x in (2066, 2200):
        t.iron.span(x, x + 8, y0_ - 4, y1_ + 1, 762, 791)
        rail(*k, x + 4, y0_ + 2, x + 4, y1_ - 3, 800)
        t.iron.path([(x + 4, y0_ + (y1_ - y0_) * i / 6, 762 - 52 * math.sin(math.pi * i / 6)) for i in range(7)], 3, 6)
        for i in (1, 2, 3, 4, 5):
            q = y0_ + (y1_ - y0_) * i / 6
            t.iron.span(x + 2, x + 6, q - 2, q + 2, 762 - 52 * math.sin(math.pi * i / 6), 763)
    for i in range(8):
        q = y0_ + 20 + (y1_ - y0_ - 40) * i / 7
        t.iron.span(2070, 2202, q - 3, q + 3, 780, 791)
    return s, h


def house_low(t):
    s, h = Boxes(), Boxes()
    x0, x1, y0, y1 = B
    i0, i1, j0, j1 = x0 + T, x1 - T, y0 + T, y1 - T
    door, look, side = (1300, 1436, -1, 226), (800, 1000, 92, 222), (1580, 1760, 100, 214)
    wall(s, h, '-x', x0, y0, y1, -1, 360, [look])
    wall(s, h, '+x', x1, y0, y1, -1, 360)
    wall(s, h, '-y', y0, i0, i1, -1, 360, [door, side])
    wall(s, h, '+y', y1, i0, i1, -1, 360)
    slab(s, h, i0, i1, j0, j1, 360, 400, (1270, 1620, j1 - WIDE, j1))
    for w_, plane, a, b in (('-x', x0, y0, y1), ('+x', x1, y0, y1), ('-y', y0, i0, i1), ('+y', y1, i0, i1)):
        wall(s, h, w_, plane, a, b, 359.5, 400.5, (), T + 1)
    stair(s, h, 1790, j1 - WIDE / 2 - 0.5, 0, '-x', solid=True, sides=(0, 0))
    rail(t.iron, t.iron_hull, 1274, j1 - WIDE - 6, 1624, j1 - WIDE - 6, 400)
    rail(t.iron, t.iron_hull, 1624, j1 - WIDE - 6, 1624, j1 - 4, 400, 90)
    t.window(s, '-x', x0, 900, look[2], look[1] - look[0], look[3] - look[2], 'open')
    t.window(s, '-y', y0, 1670, side[2], side[1] - side[0], side[3] - side[2], 'open')
    on(s, '-x', x0, look[0] - 6, look[1] + 6, -T - 6, 14, look[2] - 6, look[2])       # a deep sill, things stand on it
    for u in (door[0] - 16, door[1]):
        on(s, '-y', y0, u, u + 16, -1, 10, 1, 240)
    on(s, '-y', y0, door[0] - 18, door[1] + 18, -1, 13, 226, 246)
    on(t.wood, '-y', y0, door[1] + 14, door[1] + 134, 1, 7, 2, 218)                    # its door stands open against the wall
    for z in (40, 170):
        on(t.wood, '-y', y0, door[1] + 20, door[1] + 128, 6.5, 9.5, z, z + 12)
    t.parapet(s, h, B, 400, [('+x', 1086, 1232)], 40)
    t.facade(s, '-x', x0, y0, y1, (0, 400), [(770, 1030, 70, 250)], lit=0.0)
    t.facade(s, '-y', y0, x0, x1, (0, 400), [(1270, 1590, 0, 260), (1560, 1790, 80, 240)], lit=0.0)
    t.facade(s, '+y', y1, x0, x1, (0, 400), lit=0.35)
    t.facade(s, '+x', x1, y0, y1, (0, 400), [(1040, 1240, 330, 400)], lit=0.4)
    inside(s, i0, i1, j0, j1, 0, 360, [('+x', 790, 1010), ('+x', 1020, 1100), ('+y', 1296, 1440), ('+y', 1576, 1764), ('-y', 1250, i1), ('-x', 836, 1014), ('-x', j0, 780), ('-x', 1080, j1)], beams='x', hole=(1244, 1700, j1 - WIDE - 21, j1))
    hole = (1270, 1620, j1 - WIDE, j1)
    stair_frame(t, s, hole, 360, 400, 1, 1620)
    roof(t, s, B, 400, [(1150, 1300, 860, 1240), (1150, 1900, 860, 1240), (1750, 1850, 690, 810), (1190, 1260, 710, 780)], hole)
    # Somebody lives here: a table, a stove with its pipe, a bed, shelves
    for t_ in (t.wood, t.wood_hull):
        t_.span(1480, 1600, 690, 762, 70, 75)
        t_.span(1700, 1868, 690, 772, 24, 46)
    t.legs((1486, 1588), (696, 750), 0.8, 70.5)
    t.wood.span(1489, 1591, 698, 701, 60, 70.3).span(1489, 1591, 751, 754, 60, 70.3)
    for x in (1702, 1860):
        t.wood.span(x, x + 7, 692, 770, 0.8, 78 if x > 1800 else 60)
    s.span(1706, 1858, 696, 768, 45, 56)
    for t_ in (t.iron, t.iron_hull):
        t_.span(1186, 1246, 1030, 1090, 14, 84)
    for x in (1188, 1238):
        for y in (1032, 1082):
            t.iron.span(x, x + 6, y, y + 6, 0.8, 15)
    t.iron.span(1182, 1250, 1026, 1094, 83, 88).path([(1206, 1060, 86), (1206, 1060, 520)], 7, 10).lathe(1206, 1060, 516, [(7, 0), (17, 2), (3, 16)], 10)
    t.iron.span(1245.5, 1249, 1044, 1076, 34, 62)
    for z in (150, 196, 242):
        t.wood.span(1842, 1873, 840, 1010, z, z + 3.5)
    r = t.r
    for z in (153.4, 199.4):
        y = 846
        while y < 1000:
            w, high = r.uniform(7, 14), r.uniform(8, 24)
            if r.random() < 0.65:
                (t.wood if r.random() < 0.5 else t.iron).span(1846, 1849 + w, y, y + w, z - 0.2, z + high)
            y += w + r.uniform(3, 10)
    for x in (1400, 1700):
        s.span(x - 11, x + 11, j0, j1 - WIDE - 21 if x < 1720 else j1, 336, 361)
    t.lamp('Low', 361)
    for x, y, z in (PLANT, *MORE_PLANTS):                                              # the tins of the plants
        t.iron.lathe(x, y, z - 12.2, [(5.4, 0), (5.6, 0.7), (5.5, 1.0), (6.5, 11.4), (6.8, 11.6), (6.8, 12.2), (6.2, 12.2), (5.7, 9), (0.4, 9.4)], 20)
    for make, q in ((vent, (1760, 1840, 700, 800, 399, 450)), (chimney, (1200, 1250, 720, 770, 399, 470))):
        h.span(*q)
        make(t, s, q)
    return s, h


def house_back(t):
    s, h = Boxes(), Boxes()
    x0, x1, y0, y1 = D
    for t_ in (s, h):
        t_.span(x0, x1, y0, y1, -1, 800)
    t.parapet(s, h, D, 800, [('-y', 2084, 2196), ('-x', 446, 556)])
    floors = (0, 270, 535, 800)
    t.facade(s, '-y', y0, x0, x1, floors, [(2050, 2220, 740, 800)], lit=0.5)
    t.facade(s, '-x', x0, y0, y1, floors, [(430, 1240, 330, 800)], lit=0.4)
    t.facade(s, '+x', x1, y0, y1, floors, lit=0.35)
    t.facade(s, '+y', y1, x0, x1, floors, lit=0.3)
    roof(t, s, D, 800, [(2060, 2300, 420, 640), (2540, 2800, 880, 1140), (2290, 2410, 1070, 1190), (2630, 2710, 510, 590), (2160, 2240, 420, 520)])
    for q in ((2560, 2780, 900, 1120, 828, 1010), (2300, 2400, 1080, 1180, 799, 868), (2640, 2700, 520, 580, 799, 930)):
        h.span(*q)
        tank(t, s, q, (2620, 1080, 799)) if q[4] > 800 else pump(t, s, q) if q[0] < 2400 else chimney(t, s, q)
    stand(t, s, 2560, 2780, 900, 1120, 799, 829)
    s.box(2670, 550, 936, 78, 78, 10)
    t.iron.path([(2670, 1010, 1008), (2670, 1010, 1050), (2520, 1010, 1050), (2350, 1130, 1050), (2350, 1130, 866)], 7, 10)
    k = (t.iron, t.iron_hull)                                               # down to B
    for a in k:
        a.span(1926, x0 - 2, 430, 562, 790, 799.6)
        a.span(1898, x0 - 2, 1080, 1238, 390, 400.4)
    rail(*k, 1930, 434, 1930, 562, 800, 90)
    rail(*k, 1930, 434, x0 - 4, 434, 800, 90)
    rail(*k, 1902, 1234, x0 - 4, 1234, 400, 90)
    stair(*k, 1993, 1080, 400, '-y', sides=(1, 0))
    for y, z in ((440, 791), (548, 791), (1090, 391), (1220, 391)):
        t.iron.span(1930, x0 + 4, y, y + 10, z - 20, z).solid([(x0 - 1, y, z - 130), (x0 - 1, y + 10, z - 130), (x0 - 1, y + 10, z - 108), (x0 - 1, y, z - 108)],
                                                              [(1940, y, z - 30), (1940, y + 10, z - 30), (1940, y + 10, z - 10), (1940, y, z - 10)], size=20)
    t.lamp('Bridge')
    x, y, z = LAMPS[6][1:4]
    t.iron.path([(x + 30, y, 799), (x + 30, y, z + 30), (x, y, z + 30), (x, y, z + 14)], 2.6, 6)
    t.lamp('Quay')
    x, y, z = LAMPS[9][1:4]
    t.iron.path([(x, y1 - 2, z + 60), (x, y, z + 60), (x, y, z + 14)], 2.6, 6) if x > x0 else t.iron.path([(x, y, 0), (x, y, z - 12)], 3.4, 8).box(x, y, 3, 24, 24, 7)
    return s, h


def ironwork(t):
    """What belongs to no house: railings around the platform, lamp posts, cables."""
    s, h = t.iron, t.iron_hull
    e = HALF - 8
    rail(s, h, X0 + 8, -e, X1 - 8, -e, 0, 230)
    rail(s, h, X0 + 8, e, QUAY - GATE, e, 0, 230)
    rail(s, h, QUAY + GATE, e, X1 - 8, e, 0, 230)
    for a, b in ((-e, -GATE), (GATE, e)):
        rail(s, h, X0 + 8, a, X0 + 8, b, 0, 230)
    for a, b in ((-e, -230), (230, e)):                                     # nothing in the middle of the front, only the depth
        rail(s, h, X1 - 8, a, X1 - 8, b, 0, 230)
    for x, y in ((X0 + 8, -GATE), (X0 + 8, GATE), (QUAY - GATE, e), (QUAY + GATE, e), (X1 - 8, -230), (X1 - 8, 230)):
        s.box(x, y, 60, 9, 9, 122)
    for x, y in ROPES:                                                      # clamps of the ropes
        for z in (112, 150, 188):
            s.box(x, y, z, 78, 78, 14)
        for a in (-22, 22):
            for b in (-22, 22):
                s.tube(x + a, y + b, 122, 11, 60, 10)
        h.span(x - 40, x + 40, y - 40, y + 40, 73, 240)
    x, y, z = LAMPS[8][1:4]                                                 # the lamp of the square
    s.path([(x, y, 38), (x, y, z - 12)], 6, 10).box(x, y, 60, 22, 22, 44).box(x, y, z + 20, 60, 60, 4)
    t.lamp('Square')
    x, y, z = LAMPS[10][1:4]
    s.path([(x, y, 0), (x, y, z - 12)], 4.5, 8).box(x, y, 4, 34, 34, 9)
    h.span(x - 5, x + 5, y - 5, y + 5, 0, 220)
    t.lamp('Front')
    for a, b, sag in (((1050, 560, 1010), (2070, -430, 1290), 60), ((700, -200, 1180), (1675, -735, 960), 70), ((700, -200, 1180), (2670, 550, 1000), 170), ((2850, -440, 1300), (3594, -1270, 236), 40),
                      ((2850, 1230, 860), (3594, 1270, 236), 30), ((1890, -650, 1090), (1560, -60, 455), 30), ((2070, 440, 860), (1560, -60, 455), 40)):
        s.cable(a, b, sag, 1.5, 10, 5)
    s.path([(1050, 560, 799), (1050, 560, 1014)], 3, 6).path([(2070, -430, 1199), (2070, -430, 1294)], 3, 6).path([(2850, -440, 1199), (2850, -440, 1304)], 3, 6)
    for a, b, sag in WASHING:
        s.cable(a, b, sag, 0.7, 14, 5)
    for (x, y, z), way in ((WASHING[0][0], -1), (WASHING[0][1], 1)):        # what they are tied to
        s.box(x + way * 1.5, y, z, 2, 16, 16).path([(x + way * 3, y, z), (x - way * 5, y, z)], 1.4, 6)
    x, y, z = WASHING[1][1]
    s.path([(x, y, 799), (x, y, z + 3)], 3, 8).box(x, y, 801, 22, 22, 4)
    h.span(x - 4, x + 4, y - 4, y + 4, 799, 980)
    s.path([(2850, 1230, 799), (2850, 1230, 864)], 3, 6).path([(1890, -650, 799), (1890, -650, 1094)], 3, 6).path([(2070, 440, 799), (2070, 440, 864)], 3, 6)
    for x0, x1, y in ((3000, 3260, -420), (3000, 3260, 380)):                # benches that look at the planet
        for t_ in (t.wood, t.wood_hull):
            t_.span(x1 - 40, x1, y - 90, y + 90, 40, 46)
        for q in (-76, 64):
            t.wood.span(x1 - 36, x1 - 4, y + q, y + q + 12, 0.6, 40.5)
    t.wood_hull.span(BASIN[0] - 244, BASIN[0] - 206, -150, 30, 2, 46)                              # the bench at the basin, SM_Rise_Bench


def ropes():
    s = Boxes()
    n = 24
    for x, y in ROPES:
        for a in (-22, 22):
            for b in (-22, 22):
                s.path([(x + a, y + b, 90 + (ROPE_LONG - 90) * i / n) for i in range(n + 1)], 6.5, 6, size=200)
    return s


# --- The towers -----------------------------------------------------------------------------------------------

def front():
    """Not a wall but what has been built on it: layers, ledges, stairs and rooms. The next one fits above it and beside it."""
    s, panes, dim, r = Boxes(), Boxes(), Boxes(), random.Random(77)
    s.span(-60, 0, -1000, 1000, 0, 2000)
    taken = []

    def slits(y, z, deep, high):
        """No windows of a house: slits in a deep frame. Some give light, some nearly none, and some are half covered."""
        kind = r.random()
        if kind < 0.35:
            holes = [(y - 11, y + 11, z, z + min(high, 170))]
        elif kind < 0.6:
            holes = [(y - 52, y + 52, z + 30, z + 47)]
        else:
            holes = [(y + 34 * k - 7, y + 34 * k + 7, z, z + min(high, 104)) for k in (-1, 0, 1)]
        a, b, c, d = holes[0][0], holes[-1][1], holes[0][2], holes[0][3]
        for q in ((a - 9, b + 9, c - 9, c), (a - 9, b + 9, d, d + 9), *((y0, y1, c - 0.5, d + 0.5) for y0, y1 in zip((a - 9, *(h[1] for h in holes)), (*(h[0] for h in holes), b + 9)))):
            s.span(deep - 1, deep + 21 - 0.3 * (q[3] - q[2] > 10), *q)
        light = r.random()
        for hole in holes:
            if light < 0.80 and r.random() < 0.85:
                cover = r.choice((0, 0, 0, 0.4, 0.65)) * (hole[3] - hole[2])
                (panes if light < 0.46 else dim).span(deep - 0.5, deep + 2, hole[0], hole[1], hole[2], hole[3] - cover, size=60)
                if cover:
                    s.span(deep - 0.5, deep + 9, hole[0] - 0.3, hole[1] + 0.3, hole[3] - cover - 3, hole[3] + 0.3)

    def free(y0, y1, z0, z1):
        return all(y1 <= q[0] or y0 >= q[1] or z1 <= q[2] or z0 >= q[3] for q in taken)
    for y0, y1, z0, z1, deep in ((-1000, -560, 0, 760, 150), (-1000, -640, 760, 1290, 95), (-420, 240, 230, 1010, 210), (330, 1000, 0, 420, 120), (520, 1000, 560, 1440, 175), (-380, 330, 1240, 1760, 130),
                                 (-1000, -520, 1500, 2000, 185), (430, 1000, 1600, 2000, 90)):
        s.span(-1, deep, y0, y1, z0 + 0.4, z1 - 0.4)
        s.span(-1, deep + 14, y0 + 0.6, y1 - 0.6, z1 - 34, z1 - 4).span(-1, deep + 9, y0 + 0.6, y1 - 0.6, z0 + 6, z0 + 26)
        taken.append((y0, y1, z0, z1))
        n, m = max(2, round((y1 - y0) / 150)), max(1, round((z1 - z0) / 260))
        for i in range(n):
            for k in range(m):
                y, z, w, h = y0 + (y1 - y0) * (i + 0.5) / n, z0 + 36 + (z1 - z0 - 72) * k / m, (y1 - y0) / n * r.uniform(0.45, 0.8), (z1 - z0 - 72) / m * r.uniform(0.4, 0.86)
                q = r.random()
                if q < 0.42:
                    s.span(deep - 1, deep + r.uniform(8, 46), y - w / 2, y + w / 2, z + 8, z + 8 + h)
                elif q < 0.80:
                    slits(y, z + 30, deep, (z1 - z0 - 72) / m - 44)
    for i, (y0, y1, z, wide) in enumerate(((-560, -400, 520, 130), (240, 520, 640, 150), (-640, -380, 1300, 140), (330, 1000, 1450, 160), (-1000, 1000, 1905, 70))):       # ledges with railings
        s.span(-1, wide, y0, y1, z, z + 16 + i)
        if wide > 100:
            for high in (56, 104):
                s.span(wide - 7, wide - 2, y0, y1, z + 16 + i + high, z + 22 + i + high, size=9)
            for k in range(max(2, round((y1 - y0) / 130)) + 1):
                y = y0 + 3 + (y1 - y0 - 6) * k / max(2, round((y1 - y0) / 130))
                s.span(wide - 7.5, wide - 1.5, y - 3, y + 3, z + 16, z + 122 + i, size=9)
        for k in range(max(2, round((y1 - y0) / 190))):
            y = y0 + (y1 - y0) * (k + 0.5) / max(2, round((y1 - y0) / 190))
            s.solid([(0, y - 9, z - 92), (0, y + 9, z - 92), (0, y + 9, z + 1), (0, y - 9, z + 1)], [(wide - 20, y - 9, z - 14), (wide - 20, y + 9, z - 14), (wide - 20, y + 9, z + 1), (wide - 20, y - 9, z + 1)], size=40)
    for y, radius, z0, z1 in ((-480, 17, 0, 2000), (-440, 9, 0, 2000), (285, 22, 0, 2000), (440, 10, 420, 1600), (478, 10, 420, 1600), (960, 13, 1440, 1600), (-590, 8, 760, 1500)):
        s.path([(radius + 26, y, z0), (radius + 26, y, z1)], radius, 10)
        for z in range(int(z0) + 130, int(z1), 410):
            s.span(-1, radius * 2 + 32, y - radius - 5, y + radius + 5, z, z + 12)
    for _ in range(120):                                                    # and small things everywhere
        w, h = r.uniform(16, 110), r.uniform(14, 120)
        y, z = r.uniform(-980 + w / 2, 980 - w / 2), r.uniform(10, 1980 - h)
        if free(y - w / 2, y + w / 2, z, z + h):
            s.span(-1, r.uniform(10, 74), y - w / 2, y + w / 2, z, z + h)
    return s, panes, dim


# --- Traces of a person ------------------------------------------------------------------------------------------

def cage():
    """Hangs from its origin. Empty, and its door is open."""
    s = Boxes()
    low, wide, top = -62.0, 17.0, -20.0
    s.path([(0, 0, 0), (0, 0, -5)], 0.7, 6, size=3).path([(3.2 * math.cos(a), 0, -8.2 + 3.2 * math.sin(a)) for a in (math.tau * i / 10 for i in range(11))], 0.5, 5, size=3)
    n = 18
    for i in range(n):
        a = math.tau * (i + 0.5) / n
        c, d = math.cos(a), math.sin(a)
        points = [(wide * c * math.cos(q), wide * d * math.cos(q), top + 9 * math.sin(q)) for q in (0.0, 0.5, 1.0, 1.45)]
        if 3 <= i <= 5:                                                     # the opening
            s.path([(wide * c, wide * d, top - 13), *points], 0.32, 4, size=3).path([(wide * c, wide * d, low), (wide * c, wide * d, low + 9)], 0.32, 4, size=3)
        else:
            s.path([(wide * c, wide * d, low), *points], 0.32, 4, size=3)
    for z in (low, low + 9, top - 13, top):
        s.path([(wide * math.cos(a), wide * math.sin(a), z) for a in (math.tau * i / 18 for i in range(19))], 0.5, 5, size=4)
    s.tube(0, 0, low - 0.8, wide + 1.2, 2.4, 18, size=20)
    s.path([(-wide + 0.5, 0, -44), (wide - 0.5, 0, -44)], 0.6, 6, size=3)                          # its perch
    hinge = math.tau * 6.0 / n                                              # the door, turned outwards
    x, y = wide * math.cos(hinge), wide * math.sin(hinge)
    for i in range(5):
        k = 3.6 * i
        s.path([(x - 0.35 * k, y + 0.94 * k, low + 9.5), (x - 0.35 * k, y + 0.94 * k, top - 13.5)], 0.32, 4, size=3)
    for z in (low + 9.5, top - 13.5):
        s.path([(x, y, z), (x - 0.35 * 14.4, y + 0.94 * 14.4, z)], 0.4, 5, size=3)
    return s


class Green(soft.Parts):
    """What grows. The vertex colors are its colors, alpha is how much the wind moves it."""

    def tone(self, color, sway):
        """`sway(x, y, z)`: 0 to 1"""
        self.looks.append((len(self.parts), color, sway))
        return self

    def mesh(self, error=0.0, meters=False):
        m, colors = unreal.new_object(unreal.DynamicMesh), []
        queries = unreal.GeometryScript_MeshQueries
        for i, (size, build) in enumerate(self.parts):
            if i and size < error:
                continue
            build(m, error)
            _, color, sway = [look for look in self.looks if look[0] <= i][-1]
            for v in range(len(colors), queries.get_vertex_count(m)):
                p = queries.get_vertex_position(m, v)[0]
                colors.append(unreal.LinearColor(*color, min(max(sway(p.x, p.y, p.z), 0.0), 1.0)))
        unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(m, unreal.GeometryScript_List.convert_array_to_color_list(colors))
        return m

    def leaf(self, at, way, wide, long, droop, fold=0.35, cuts=6, twist=0.0, size=None):
        """Begins at the end of its stalk, bends down along its length and is folded along its middle. It has one side, the material shows both."""
        way = kit.unit(way)
        side = kit.unit((-way[1] * math.cos(twist), way[0] * math.cos(twist), math.sin(twist)))
        up = kit.unit(kit.cross(way, side))
        up = up if up[2] > 0 else tuple(-v for v in up)

        def build(m, error):
            n = cuts if error < 0.4 else max(cuts // 2, 2)
            across = (-1.0, -0.5, 0.0, 0.5, 1.0) if error < 0.4 else (-1.0, 0.0, 1.0)
            grid = []
            for i in range(n + 1):
                k = i / n
                half = wide * max(math.sin(math.pi * min(k, 0.999) ** 0.72), 0.0) ** 0.75 + 0.02
                down = droop * long * k * k
                grid.append([tuple(at[q] + way[q] * long * k * (1 - 0.18 * droop * k) + side[q] * half * v + up[q] * (fold * half * abs(v) ** 1.3 + 0.05 * wide * math.sin(9 * k + 3 * v)) - (0, 0, down)[q]
                                   for q in range(3)) for v in across])
            vertices, normals, triangles, c = [], [], [], len(across)
            for i in range(n + 1):
                for j in range(c):
                    normal = kit.unit(kit.cross(kit.sub(grid[min(i + 1, n)][j], grid[max(i - 1, 0)][j]), kit.sub(grid[i][min(j + 1, c - 1)], grid[i][max(j - 1, 0)])))
                    vertices.append(grid[i][j])
                    normals.append(normal if kit.dot(normal, up) > 0 else tuple(-v for v in normal))
                    if i and j:
                        d = i * c + j
                        triangles += [(d - c - 1, d - c, d), (d - c - 1, d, d - 1)]
            self.add(vertices, normals, triangles, m)
        self.parts.append((size or wide * 2, build))
        return self


    def sheet(self, point, columns, rows, size=20):
        """A piece of cloth, `point(u, v)` with both from 0 to 1."""
        def build(m, error):
            n, k = (columns, rows) if error < 0.4 else (max(columns // 2, 3), max(rows // 2, 3))
            grid = [[point(j / n, i / k) for j in range(n + 1)] for i in range(k + 1)]
            vertices, normals, triangles = [], [], []
            for i in range(k + 1):
                for j in range(n + 1):
                    vertices.append(grid[i][j])
                    normals.append(kit.unit(kit.cross(kit.sub(grid[min(i + 1, k)][j], grid[max(i - 1, 0)][j]), kit.sub(grid[i][min(j + 1, n)], grid[i][max(j - 1, 0)]))))
                    if i and j:
                        d = i * (n + 1) + j
                        triangles += [(d - n - 2, d - n - 1, d), (d - n - 2, d, d - 1)]
            self.add(vertices, normals, triangles, m)
        self.parts.append((size, build))
        return self


LINEN, RUST, SLATE, OCHRE = (0.300, 0.275, 0.225), (0.150, 0.044, 0.026), (0.062, 0.082, 0.092), (0.190, 0.125, 0.042)


def washing():
    """Whoever hung it up has never come back for it. The wind of the ride moves it."""
    s, r = Green(), random.Random(31)

    def hang(line, at, wide, long, color, over=0.0):
        """`at`: from its beginning in cm. Folded over the line, `over` hangs down behind it."""
        (a, b, sag), whole = line, math.dist(*line[:2])
        phase, corner = [r.uniform(0, math.tau) for _ in range(4)], r.uniform(-2.5, 2.5)
        along = kit.unit((b[0] - a[0], b[1] - a[1], 0.0))
        aside = (-along[1], along[0])

        def top(u):
            q = (at + wide * u) / whole
            return tuple(a[k] + (b[k] - a[k]) * q for k in range(2)) + (a[2] + (b[2] - a[2]) * q - 4 * sag * q * (1 - q) + 0.9,)

        def point(u, v, back=1.0, deep=long):
            x, y, z = top(u)
            z -= 1.6 * abs(math.sin(math.pi * 3 * u)) * (1 - v)                    # it hangs from four pegs
            fold = (1.2 + 5.2 * v) * (math.sin(2.2 * math.tau * u + phase[0] + 0.7 * v) + 0.45 * math.sin(5.1 * math.tau * u + phase[1] - 1.1 * v))
            out = back * 0.9 + fold * 0.62
            down = deep * v * (1 - 0.018 * math.sin(math.tau * u + phase[2])) + corner * v * (u - 0.5) * 3
            pull = 1 - 0.06 * v * abs(2 * u - 1)
            q = (u - 0.5) * wide * (pull - 1)
            return x + along[0] * q + aside[0] * out, y + along[1] * q + aside[1] * out, z - down

        def sway(x, y, z):
            q = ((x - a[0]) * along[0] + (y - a[1]) * along[1]) / whole
            return ((a[2] + (b[2] - a[2]) * q - 4 * sag * q * (1 - q) - z) / 110.0) ** 1.3 if z < a[2] + (b[2] - a[2]) * q - 4 * sag * q * (1 - q) else 0.0
        s.tone(color, sway).sheet(point, 18, 12)
        if over:
            s.tone(tuple(0.9 * c for c in color), sway).sheet(lambda u, v: point(u, v, -1.0, over), 18, 5)
        for u in (0.02, 0.34, 0.66, 0.98):                          # pegs
            x, y, z = top(u)
            s.tone((0.14, 0.095, 0.055), lambda *p: 0.0).cord([(x, y, z + 2.6), (x, y, z - 4.6)], 0.75, 5)
    street, roof_line = WASHING
    for at, wide, long, color, over in ((120, 96, 118, LINEN, 22), (228, 44, 62, RUST, 0), (284, 52, 70, SLATE, 0), (392, 128, 124, LINEN, 30), (540, 40, 84, OCHRE, 0), (590, 40, 80, OCHRE, 0), (700, 88, 104, SLATE, 16), (806, 46, 58, LINEN, 0)):
        hang(street, at, wide, long, color, over)
    for at, wide, long, color, over in ((34, 112, 98, LINEN, 20), (156, 44, 64, RUST, 0), (210, 104, 96, LINEN, 26)):
        hang(roof_line, at, wide, long, color, over)
    # The curtain: two halves, pushed aside. Its rod lies above the window
    x, rod = A[1] - T - 12, 690.0
    for side in (-1, 1):
        wide, phase = 40.0, 1.3 * side

        def point(u, v):
            narrow = 1 - 0.34 * math.sin(math.pi * min(v / 0.62, 1.0) ** 1.4) if v < 0.62 else 1 - 0.10 * (v - 0.62)          # tied back at a third of its height
            y = side * (124 - wide * narrow * u)
            return x + 3.6 * math.sin(4.6 * math.tau * u + phase) * (0.75 + 0.35 * v) + 1.2 * math.sin(9 * u - 3 * v), y, rod - 236 * v - 2.0 * math.sin(math.tau * u)
        s.tone(RUST, lambda px, py, pz: max((rod - pz) / 236.0, 0.0) ** 1.5 * 0.35).sheet(point, 34, 16)
    s.tone((0.09, 0.062, 0.040), lambda *p: 0.0).cord([(x, -132, rod + 1.5), (x, 0, rod + 1.1), (x, 132, rod + 1.5)], 1.3, 8)
    for y in (-126, 126):
        s.cord([(x, y, rod + 1), (A[1] - T + 1, y, rod + 1)], 0.9, 6)

    # The blanket of the bed, pulled over it in a hurry
    def cover(u, v):
        px = 1716 + 126 * u + 3 * math.sin(5 * v + 1.0)
        if v < 0.68:
            py, pz = 700 + 71 * v / 0.68, 57.2 + 1.5 * math.sin(2.1 * math.tau * u + 5 * v) * math.sin(math.pi * v / 0.68) + 1.3 * math.sin(9 * v + 4 * u) + 1.2
        else:
            q = (v - 0.68) / 0.32
            py, pz = 772.5 + 2.8 * math.sin(3.4 * math.tau * u + 0.6) * q + 1.0, 58.0 - 5 * q * q - 26 * q + 2.5 * math.sin(math.tau * u)
        return px, py, pz
    s.tone(SLATE, lambda *p: 0.0).sheet(cover, 26, 18)
    return s


LEAVES = ((0.040, 0.094, 0.022), (0.055, 0.118, 0.028), (0.032, 0.076, 0.024), (0.078, 0.128, 0.026))


def plant():
    """Round leaves on long stalks. All of them lean towards -X, there was the light. One has turned yellow."""
    s, r = Green(), random.Random(5)

    def sway(x, y, z):
        return max(z + 2.0, 0.0) ** 1.4 / 120.0
    s.tone((0.030, 0.020, 0.012), lambda *p: 0.0).pad((0, 0, -3.9), (5.8, 0, 0), (0, 5.8, 0), (0, 0, 1.3), 2.4, 14)          # earth
    for i in range(17):
        a, long = math.tau * i / 17 + r.uniform(-0.2, 0.2), r.uniform(13, 31)
        lean = r.uniform(0.25, 0.85)
        end = (math.cos(a) * long * lean - 0.24 * long, math.sin(a) * long * lean, long * r.uniform(0.62, 1.0))
        knots = [(1.0 * math.cos(a), 1.0 * math.sin(a), -3.2), (end[0] * 0.18, end[1] * 0.18, end[2] * 0.40), (end[0] * 0.50, end[1] * 0.50, end[2] * 0.78), end]
        line = round_lib.smooth_path(knots, 4)
        color = (0.150, 0.125, 0.020) if i == 6 else r.choice(LEAVES)
        s.tone(tuple(c * f for c, f in zip(color, (1.5, 1.25, 1.2))), sway).cord(line, 0.26, 5)
        way = kit.sub(line[-1], line[-3])
        w = r.uniform(2.6, 4.4)
        s.tone(color, sway).leaf(line[-1], (way[0], way[1], way[2] * 0.35 + r.uniform(-0.4, 0.2)), w, w * r.uniform(2.1, 2.6), r.uniform(0.12, 0.45), 0.30, 7, r.uniform(-0.35, 0.35))
    return s


def tree():
    """Nobody planted it. It grows out of what the wind has carried into the basin, crooked and thin, towards the lamp."""
    s, r = Green(), random.Random(18)
    bark = (0.062, 0.046, 0.032)

    def sway(x, y, z):
        return max((z - 40.0) / 230.0, 0.0) ** 1.6
    foot = (66.0, -30.0)
    trunk = round_lib.smooth_path([(*foot, 2), (foot[0] + 5, foot[1] + 3, 40), (foot[0] - 7, foot[1] + 12, 92), (foot[0] - 2, foot[1] + 6, 140), (foot[0] - 20, foot[1] + 16, 190), (foot[0] - 26, foot[1] + 12, 236)], 5)
    s.tone(bark, sway)
    s.sweep([(p, (max(5.2 * (1 - i / (len(trunk) - 1)) ** 0.8, 0.9), 0.0, 0.0), (0.0, max(4.8 * (1 - i / (len(trunk) - 1)) ** 0.8, 0.9), 0.0)) for i, p in enumerate(trunk)], 14, 2.0, size=60)
    for k in range(13):                                         # its bark: ridges that wind up around it, break off and start again, darker and paler ones
        a, i = math.tau * k / 13 + r.uniform(-0.15, 0.15), 0
        while i < len(trunk) - 6:
            n, ridge = r.randint(4, 7), []
            for j in range(i, min(i + n, len(trunk) - 4)):
                thick, turn = max(5.0 * (1 - j / (len(trunk) - 1)) ** 0.8, 0.9), a + 0.07 * j + r.uniform(-0.06, 0.06)
                ridge.append((trunk[j][0] + math.cos(turn) * thick, trunk[j][1] + math.sin(turn) * thick, trunk[j][2]))
            if len(ridge) > 2:
                dark = r.uniform(0.55, 1.35)
                s.tone(tuple(q * dark for q in bark), sway).cord(ridge, r.uniform(0.5, 0.95) * (1 - 0.6 * i / len(trunk)), 5)
            i += n + r.randint(0, 1)
    for part, a in ((0.22, 0.9), (0.47, 4.0), (0.63, 2.6)):     # where branches have been
        o = trunk[round(part * (len(trunk) - 1))]
        thick = 5.0 * (1 - part) ** 0.8
        s.tone(tuple(q * 0.7 for q in bark), sway).cord([(o[0] + math.cos(a) * thick * q, o[1] + math.sin(a) * thick * q, o[2] + 2.0 * q) for q in (0.5, 1.0, 1.45)], 1.5 * (1 - 0.4 * part), 8)
    s.tone(bark, sway)
    for a in (0.4, 1.9, 3.3, 4.6):                              # roots
        s.sweep([((foot[0] + math.cos(a) * d, foot[1] + math.sin(a) * d, h), (w * math.sin(a), -w * math.cos(a), 0.0), (0.0, 0.0, w)) for d, h, w in ((2, 9, 2.6), (6, 5.0, 2.2), (12, 5.8, 1.5), (20, 6.4, 0.9))], 6, 2.0, size=20)
    twigs = []
    for i, (part, a, long, rise) in enumerate(((0.40, 2.4, 52, 40), (0.50, -0.6, 64, 46), (0.58, 4.4, 58, 34), (0.66, 1.2, 66, 42), (0.74, 3.2, 54, 40), (0.82, -1.0, 50, 34), (0.90, 2.1, 42, 30), (1.0, 0.6, 26, 34))):
        o = trunk[min(round(part * (len(trunk) - 1)), len(trunk) - 1)]
        tip = (o[0] + math.cos(a) * long, o[1] + math.sin(a) * long, o[2] + rise)
        line = round_lib.smooth_path([o, (o[0] + math.cos(a + 0.3) * long * 0.4, o[1] + math.sin(a + 0.3) * long * 0.4, o[2] + rise * 0.55), tip], 5)
        s.tone(bark, sway).sweep([(p, (max(1.9 * (1 - k / (len(line) - 1)), 0.35), 0, 0), (0, max(1.9 * (1 - k / (len(line) - 1)), 0.35), 0)) for k, p in enumerate(line)], 9, 2.0, size=30)
        for k in range(3, len(line)):
            for q in range(3):
                b = a + r.uniform(-1.7, 1.7)
                end = (line[k][0] + math.cos(b) * r.uniform(12, 24), line[k][1] + math.sin(b) * r.uniform(12, 24), line[k][2] + r.uniform(-4, 14))
                s.cord([line[k], tuple((u + v) / 2 + (0, 0, 2.5)[j] for j, (u, v) in enumerate(zip(line[k], end))), end], 0.42, 4)
                twigs.append((line[k], end))
    for o, end in twigs:
        for k in range(7):
            q = 0.2 + 0.8 * k / 6
            at = tuple(u + (v - u) * q + (0, 0, 2.5 * math.sin(math.pi * q))[j] for j, (u, v) in enumerate(zip(o, end)))
            a = math.atan2(end[1] - o[1], end[0] - o[0]) + (r.uniform(-1.3, 1.3) if k < 6 else 0.0)
            w = r.uniform(1.7, 3.4)
            s.tone(r.choice(LEAVES), sway).leaf(at, (math.cos(a), math.sin(a), r.uniform(-0.45, 0.25)), w, w * r.uniform(2.3, 3.0), r.uniform(0.1, 0.5), 0.35, 4, r.uniform(-0.7, 0.7), size=9)
    return s


def dry_leaves():
    """What fell from it: most of it lies in the basin, against its wall, and some on the square."""
    s, r = Green(), random.Random(9)
    for i in range(110):
        a = r.uniform(0, math.tau)
        d = 40 + 84 * r.random() ** 0.5 if i < 80 else 152 + 70 * r.random() ** 2
        z = 9.6 + 0.045 * (d - 40) + r.uniform(0, 1.6) if d < 130 else 0.9
        b, w = r.uniform(0, math.tau), r.uniform(1.8, 3.2)
        s.tone(r.choice(((0.105, 0.052, 0.018), (0.075, 0.036, 0.016), (0.140, 0.080, 0.022), (0.060, 0.034, 0.020))), lambda *p: 0.0)
        s.leaf((d * math.cos(a), d * math.sin(a), z), (math.cos(b), math.sin(b), r.uniform(-0.05, 0.22)), w, w * r.uniform(2.2, 2.8), r.uniform(-0.25, 0.1), r.uniform(0.3, 0.7), 4, r.uniform(-0.4, 0.4), size=7)
    return s


# Threads, and what the years have left on it. `P` is where a point is in its mesh
WEAVE = """
const float3 px = max(abs(ddx(P)), abs(ddy(P)));
const float near = saturate(1.4 - 3.0 * max(px.x, max(px.y, px.z)));
const float a = sin((P.x + P.y) * 11.0), b = sin(P.z * 11.0);
const float3 broad = Texture2DSample(Clouds, CloudsSampler, float2(P.x + P.y, P.z) / 190.0).rgb;
const float3 fine = Texture2DSample(Clouds, CloudsSampler, float2(P.x - 0.6 * P.y, P.z) / 23.0).rgb;
const float worn = smoothstep(0.42, 0.70, broad.r + 0.3 * (fine.g - 0.5));
return lerp(1.0, 0.86 + 0.14 * a * b, near) * lerp(0.62, 1.12, saturate(broad.g + 0.35 * (fine.r - 0.5))) * lerp(1.0, 0.72, worn);
"""


def leaf_material(name, amount, cloth=False):
    """`amount`: how many cm the wind moves what has 1 as its alpha. Both sides are shown. The colors come from the mesh."""
    mat, node = new_material(name, two_sided=True)
    kinds, wanted = unreal.CustomMaterialOutputType, unreal.MaterialProperty
    vertex = node(unreal.MaterialExpressionVertexColor, -700, 0)
    moved = custom(node, """
const float ph = dot(Pos, float3(0.021, 0.027, 0.013));
const float gust = 0.55 + 0.45 * sin(T * 0.43 + 0.4 * ph) * sin(T * 0.171 + 1.3);
const float3 far = float3(sin(T * 1.27 + ph) + 0.4, 0.7 * sin(T * 0.97 + 1.4 * ph + 1.0), 0.0);
const float3 fine = float3(sin(T * 4.3 + 9.0 * ph), sin(T * 3.7 + 11.0 * ph + 2.0), 0.8 * sin(T * 5.1 + 7.0 * ph)) * 0.22;
return (far + fine) * gust * Sway * AMOUNT;""".replace('AMOUNT', f'{amount:.2f}'), kinds.CMOT_FLOAT3,
                   Pos=(node(unreal.MaterialExpressionLocalPosition, -900, 300), ''), T=(node(unreal.MaterialExpressionTime, -900, 400), ''), Sway=(vertex, 'A'))
    room = custom(node, kit_lib.OCCLUSION, kinds.CMOT_FLOAT1, Unused=(near_surface(node), ''))
    shade = node(unreal.MaterialExpressionMultiply, -200, 0)
    mel.connect_material_expressions(vertex, '', shade, 'A')
    mel.connect_material_expressions(room, '', shade, 'B')
    if cloth:
        weave = custom(node, WEAVE, kinds.CMOT_FLOAT1, P=(node(unreal.MaterialExpressionLocalPosition, -900, 700), ''),
                       Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 800, texture=lib.load_asset(f'{kit_lib.TEXTURES}/T_Noise'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
        plain, shade = shade, node(unreal.MaterialExpressionMultiply, -100, 0)
        mel.connect_material_expressions(plain, '', shade, 'A')
        mel.connect_material_expressions(weave, '', shade, 'B')
    rough = node(unreal.MaterialExpressionConstant, -200, 200, r=0.94 if cloth else 0.55)
    for source, prop in ((shade, wanted.MP_BASE_COLOR), (rough, wanted.MP_ROUGHNESS), (moved, wanted.MP_WORLD_POSITION_OFFSET)):
        if not mel.connect_material_property(source, '', prop):
            raise RuntimeError(f'{name}: {prop} was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


def near_surface(node):
    near = node(unreal.MaterialExpressionDistanceToNearestSurface, -800, 1200)
    mel.connect_material_expressions(node(unreal.MaterialExpressionWorldPosition, -1000, 1200), '', near, '')
    return near


def basin():
    """16 edge stones with joints on a low wall, none of them quite like the next one, and in the middle the foot of the lamp."""
    s, r = Round(), random.Random(3)
    for i in range(16):
        a, high, out = 360 / 16 * i, r.uniform(-0.7, 0.9), r.uniform(-1.0, 0.8)
        if i == 11:                                             # this one has sunk and lost its corner
            high, out = -2.6, 1.8
        s.loft(axis(154).stations(a + 0.35, a + 360 / 16 - 0.35, 4), [(121.5 + out, 29), (153.5 + out, 29), (155 + out, 32), (155 + out, 40 + high), (151.5 + out, 43 + high), (125 + out, 42.4 + high), (121.5 + out, 39 + high)],
               0.7, size=60)
    s.lathe(0, 0, 0, [(151, -1), (151, 5), (148.4, 7.5)], 48, size=8)
    s.lathe(0, 0, 0, [(43, 3), (43, 17), (40.5, 19.5), (36, 20.5), (34, 23), (32.5, 33), (34.5, 35), (34.5, 38.5), (32, 40.5), (17, 41.2)], 32, size=30)
    for i in range(4):
        a = math.tau * (i + 0.5) / 4
        s.tube(25 * math.cos(a), 25 * math.sin(a), 41.5, 2.2, 2.4, 6, size=4)
    return s


def basin_floor(a, d):
    """Height of the dirt in it: `a` around, `d` from the middle"""
    low = 7.4 + 0.045 * (d - 40)
    high = 1.5 * math.sin(3 * a + 0.8) * math.sin(d / 21 + a) + 1.1 * math.sin(5 * a - d / 13) + 0.7 * math.sin(11 * a + d / 7)
    wall = 3.6 * max((d - 100) / 24, 0.0) ** 2 * (1.0 + 0.5 * math.sin(4 * a + 1.0))
    root = 5.5 * math.exp(-((d * math.cos(a) - 66) ** 2 + (d * math.sin(a) + 30) ** 2) / 700)
    return low + high + wall + root


def basin_dirt():
    s = Round()
    return s.sheet(60, 12, lambda u, v: (*((38 + 87 * v) * f(math.tau * u) for f in (math.cos, math.sin)), basin_floor(math.tau * u, 38 + 87 * v)), size=100.0)


def basin_water():
    """What is left of the last rain, or of what leaks from above. The dirt stands out of it, so that its edge is ragged"""
    return Round().sheet(32, 2, lambda u, v: (*((38 + 78 * v) * f(math.tau * u) for f in (math.cos, math.sin)), 8.3), size=100.0)


def bench():
    s, iron = Boxes(), Boxes()
    for i, x in enumerate((-14.2, -4.8, 4.7, 14.2)):
        s.box(x, 0.6 * (i % 2), 44.4 - 0.5 * (i == 2), 8.6, 180 - 1.4 * (i % 3), 3.2, yaw=0.12 * (i - 1), bevel=0.6, size=40)
    for y in (-66, 66):
        iron.span(-19, 19, y - 2.6, y + 2.6, 40.4, 42.7).span(-17, 17, y - 1.4, y + 1.4, 12, 15.4)
        for x, lean in ((-15, -8), (15, 8)):
            iron.box(x, y, 21, 3.2, 4.4, 41, pitch=lean, bevel=0.5, size=20).box(x * 1.2, y, 1.0, 9, 9, 2.0, bevel=0.4, size=20)
        for x in (-14.2, -4.8, 4.7, 14.2):
            iron.tube(x, y, 46.1, 0.8, 0.7, 8, size=3)
    return s, iron


def socket():
    """A fork with a pin, a cone of steel that was poured around the end of the rope, and a collar where the rope comes out."""
    s = Round()
    s.tube(0, 0, 0, 2.9, 20, 16, roll=90, bevel=0.3, size=20)
    for y in (-10.6, 10.6):
        s.tube(0, y, 0, 4.4, 1.7, 6, roll=90, size=8)
    with s.at(roll=90):
        s.lathe(0, 0, 0, [(2.6, -4.6), (7.6, -4.6), (8.4, -3.8), (8.4, 3.8), (7.6, 4.6), (2.6, 4.6)], 20, size=20)                 # the eye around the pin
    s.box(11.5, 0, 0, 13, 9.0, 12.5, bevel=1.0, size=20)
    with s.at(pitch=-90):
        s.lathe(0, 0, 0, [(3, 14), (9.4, 14.6), (10.6, 16.5), (10.6, 19), (9.8, 20.2), (7.7, 36.5), (8.5, 37.2), (8.5, 41.0), (7.8, 41.8), (5.8, 41.8)], 20, size=20)
    return s


def build():
    concrete, metal, deck, wood = (existing(name) for name in ('M_Concrete', 'M_Metal', 'M_Deck', 'M_Wood'))
    glass = material('M_Rise_Pane', (0.0, 0.0, 0.0), 1.0, emissive=(1.25, 0.56, 0.17))
    window, weak = window_lib.window_material('M_Rise_Window', (1.25, 0.56, 0.17)), window_lib.window_material('M_Rise_Window_Dim', (0.20, 0.085, 0.026))
    leaves, still = leaf_material('M_Rise_Leaves', 1.6), leaf_material('M_Rise_Leaves_Dry', 0.0)
    dirt = material('M_Rise_Dirt', (0.052, 0.040, 0.028), 0.95, texture='Concrete', tile=300.0)
    puddle = material('M_Rise_Puddle', (0.010, 0.011, 0.010), 0.06)
    blue = material('M_Rise_Paint_Blue', (0.130, 0.270, 0.400), 0.62, texture='Plaster', tile=320.0)           # not 'Paint': its chips are those of steel
    green = material('M_Rise_Paint_Green', (0.170, 0.300, 0.235), 0.55, texture='Plaster', tile=320.0)
    town, meshes = Town(), {}

    def add(name, shape, mat, collision=None, **more):
        meshes[name] = static_mesh(name, shape, mat, collision=collision, **more)

    for name, make in (('Ground', ground), ('House_Gate', house_gate), ('House_Row', house_row), ('House_High', house_high), ('House_Low', house_low), ('House_Back', house_back)):
        shape, hull = make(town)
        add(f'SM_Rise_{name}', shape, concrete, hull, thin=6.0, lod_scale=1.0)
    ironwork(town)
    add('SM_Rise_Deck_Iron', town.iron, deck, town.iron_hull, thin=4.0, lod_scale=1.0)
    add('SM_Rise_Wood', town.wood, wood, town.wood_hull, lod_scale=1.0)
    add('SM_Rise_Panes', town.pane, window, lods=False)
    add('SM_Rise_Lamps', town.glow, glass, lods=False)
    add('SM_Rise_Paint_Blue', town.blue, blue, lods=False)
    add('SM_Rise_Paint_Green', town.green, green, lods=False)
    add('SM_Rise_Ropes', ropes(), metal, lods=False)
    shape, panes, dim = front()
    add('SM_Rise_Front', shape, concrete)
    add('SM_Rise_Front_Panes', panes, window, lods=False)
    add('SM_Rise_Front_Dim', dim, weak, lods=False)
    iron, pane, hull = lantern()
    add('SM_Rise_Lantern', iron, deck, hull, thin=3.0, lod_scale=1.0)
    add('SM_Rise_Lantern_Glass', pane, glass, lods=False)
    add('SM_Rise_Cage', cage(), metal, lod_scale=1.0)
    add('SM_Rise_Plant', plant(), leaves, lod_scale=1.0)
    add('SM_Rise_Washing', washing(), leaf_material('M_Rise_Washing', 9.0, True), lod_scale=1.0)
    add('SM_Rise_Tree', tree(), leaf_material('M_Rise_Tree', 5.0), lod_scale=1.0)
    add('SM_Rise_Leaves_Dry', dry_leaves(), still, lod_scale=1.0)
    add('SM_Rise_Basin', basin(), concrete, lod_scale=1.0)
    add('SM_Rise_Basin_Dirt', basin_dirt(), dirt, lod_scale=1.0)
    add('SM_Rise_Basin_Water', basin_water(), puddle, lods=False)
    seat, feet = bench()
    add('SM_Rise_Bench', seat, wood, lod_scale=1.0)
    add('SM_Rise_Bench_Iron', feet, metal, lod_scale=1.0)
    add('SM_Rise_Socket', socket(), metal, lod_scale=1.0)
    return report(meshes)


if __name__ != 'build_kit_rise':        # place_rise.py only wants the numbers
    RESULT = build()
