"""Builds the meshes of the control hall in front of the planet (place `blinds`) in /Game/Stratum/Greybox. Units are cm. Safe to run again.
Needs build_textures.py, build_kit.py and build_kit_controls.py. place_blinds.py places everything. Consoles, monitors and cabinets come from build_kit_giant.py.

  SM_Center_Rib          spans the hall along Y, origin in the middle of the floor. 3880 wide outside, 2700 high, 144 along X. Legs stand at y 1770 to 1940
  SM_Center_Panel        500 along Y, 1000 high, +X out of the wall: slats like blinds of concrete, and what was built between them
  SM_Center_Slat         one plate of the blinds: 1100 along Y, 100 along Z, 5 thick. AStratumBlinds scales it to its SlatSize
  SM_Center_Bolt         locks the blinds. 60 wide, 1050 high, origin in the middle of its foot, handles at -X
  SM_Center_Gate         low gate of bars, 236 along Y, 110 high, origin in the middle of its foot
  SM_Center_Post         carries a lever at its -X side. Down in the floor it hides under a cover that slides away (place_blinds.py). Origin on the floor, the lever hangs at x -13, z 76.
                         108 high, so that nobody has to look past it. Nothing may stick out above the lever, or it hides it from someone who stands close
  SM_Center_Bar          a cube of 1 m of painted steel to scale, for everything too thin to be concrete
  SM_Center_Screen       the lit side of a monitor, 54 x 34, origin in its middle, faces -X. Custom primitive data 0: 0 a scan of the planet, 1 needles, 2 traces. No two are alike
  SM_Center_Globe        the planet as the people of the hall saw it: a matt crust of 480 with the pit and its steps, from build_kit_planet.py, and a large part that is missing. Origin in its middle, turns around Z
  SM_Center_Globe_Frame  of dark iron: the cage inside of it, lines of latitude and longitude, and the cuts that run out from the pit. Hangs on the crust
  SM_Center_Globe_Hoop   what holds it: a ring of 600 with a scale, a level one around the globe, and a rod upwards to z 960
  SM_Center_Telescope    somebody made it from pipes. Origin on the floor, looks along +X and 4 degrees down
"""
import importlib
import math
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import build_kit_giant as giant
import build_kit_planet as planet
import kit_lib
importlib.reload(kit_lib)   # an open editor would keep the old version
from kit_lib import Shape, append_buffers, custom, dot, existing, material, mel, new_material, report, static_mesh, unit

WIDE, HIGH, POWER = 1940.0, 2700.0, 2.6     # the line of the rib: half its width, height, and how much it is a box instead of an ellipse


# --- The rib ----------------------------------------------------------------------------------------------------------

def line(count):
    """Points (y, z) of the outer side of the rib from one foot to the other, evenly spaced, with the direction inwards."""
    fine = []
    for i in range(1201):
        t = math.pi * i / 1200
        c, s = math.cos(t), math.sin(t)
        fine.append((math.copysign(abs(c) ** (2 / POWER), c) * WIDE, s ** (2 / POWER) * HIGH if s > 0 else 0.0))
    way = [0.0]
    for a, b in zip(fine, fine[1:]):
        way.append(way[-1] + math.dist(a, b))
    points, k = [], 0
    for i in range(count + 1):
        at = way[-1] * i / count
        while k < len(way) - 2 and way[k + 1] < at:
            k += 1
        t = (at - way[k]) / max(way[k + 1] - way[k], 1e-6)
        points.append(tuple(p + (q - p) * t for p, q in zip(fine[k], fine[k + 1])))
    out = []
    for i, p in enumerate(points):
        a, b = points[max(i - 1, 0)], points[min(i + 1, count)]
        _, y, z = unit((0.0, b[0] - a[0], b[1] - a[1]))
        out.append((p, (-z, y) if z * p[0] - y * (p[1] - 900) > 0 else (z, -y)))
    return out


LINE = line(96)


def band(s, first, last, x0, x1, deep0, deep1, size, flat=False, core=False):
    """A part of the rib that follows its line from point `first` to `last`, from `deep0` to `deep1` inside of it. It has the shape of the rib, so there are no gaps between boxes.
    `flat`: a straight piece on top, for plates and joints. `core`: the flanges cover its inner and outer side, so these are left out."""
    def build(m, error):
        step = (2 if flat else 1) if error < 8 else 4 if error < 40 else 8
        use = LINE[first:last + 1:step]
        if use[-1] is not LINE[last]:
            use.append(LINE[last])
        vertices, normals, triangles = [], [], []

        def quad(corners, n, soft=None):
            k = len(vertices)
            vertices.extend(corners)
            normals.extend(soft or [n] * 4)
            triangles.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])

        def at(p, deep, x):
            (y, z), (ny, nz) = p
            return x, y + ny * deep, z + nz * deep
        for a, b in zip(use, use[1:]):
            _, ny, nz = unit((0.0, a[1][0] + b[1][0], a[1][1] + b[1][1]))
            for deep, way in () if core else ((deep1, 1), (deep0, -1)):
                p, q = ((0.0, way * n[0], way * n[1]) for n in (a[1], b[1]))
                quad([at(a, deep, x0), at(b, deep, x0), at(b, deep, x1), at(a, deep, x1)], (0.0, way * ny, way * nz), None if flat else [p, q, q, p])
            for x, way in ((x0, -1.0), (x1, 1.0)):
                quad([at(a, deep0, x), at(b, deep0, x), at(b, deep1, x), at(a, deep1, x)], (way, 0.0, 0.0))
        for end, other in ((use[0], use[1]), (use[-1], use[-2])):
            _, ty, tz = unit((0.0, end[0][0] - other[0][0], end[0][1] - other[0][1]))
            quad([at(end, deep0, x0), at(end, deep1, x0), at(end, deep1, x1), at(end, deep0, x1)], (0.0, ty, tz))
        append_buffers(m, vertices, normals, triangles)

    s.parts.append((size, build))
    return s


def rib():
    s, r = Shape(), random.Random(11)
    last = len(LINE) - 1
    band(s, 0, last, -44, 44, 0, 116, 200, core=True)
    band(s, 0, last, -72, 72, -12, 16, 90)
    band(s, 0, last, -62, 62, 100, 126, 80)
    for x, deep in ((-54, 40), (54, 34), (54, 62)):                                     # pipes along it
        s.path([(x, y + ny * deep, z + nz * deep) for (y, z), (ny, nz) in LINE[::2]], 7.0, 8)
    for i in range(6, last - 2, 12):                                                    # where its parts were put together
        band(s, i, i + 2, -84, 84, -14, 136, 60, flat=True)
        band(s, i, i + 2, -90, 90, 34, 78, 30, flat=True)
    for i in range(10, last - 6, 6):                                                    # plates between the flanges, some are gone
        if r.random() < 0.7:
            band(s, i, i + 2, -56, 56, 22, 94, 24, flat=True)
    for side in (-1, 1):
        s.box(0, side * 1874, 26, 190, 190, 52, bevel=4).box(0, side * 1874, 74, 170, 168, 46, bevel=4)
    hull = Shape()
    for side in (-1, 1):
        hull.box(0, side * 1874, 26, 190, 190, 52)
        hull.box(0, side * 1870, 700, 150, 150, 1400)
        hull.box(0, side * 1800, 1750, 150, 220, 700, roll=0)
    return s, hull


# --- Walls and window ---------------------------------------------------------------------------------------------------

def panel():
    """Parts stick out along +X and get darker towards the wall, like the wall panels of build_kit.py."""
    r = random.Random(23)
    s = Shape(relief=True).box(-20, 0, 500, 44, 500, 1000)
    gaps = {3, 4, 9}                                                                    # rows without a slat: there are boxes and pipes instead
    for i in range(14):
        z = 36 + 71.4 * i
        if i in gaps:
            continue
        s.box(13, 0, z, 9, 470, 62, pitch=-24, bevel=1.5)
        for y in (-150, 150):
            s.box(9, y, z - 4, 22, 16, 40)
    for y in (-242, 242):
        s.box(12, y, 500, 26, 16, 1000, bevel=1.5)
    for y, z, w, h, d in ((-120, 285, 150, 104, 26), (62, 270, 120, 76, 19), (176, 296, 66, 112, 30), (-70, 680, 210, 48, 18), (130, 676, 130, 40, 24)):
        s.box(d / 2, y, z, d, w, h, bevel=1.5)
        for _ in range(3):
            s.box(d + 1, y + r.uniform(-0.3, 0.3) * w, z + r.uniform(-0.3, 0.3) * h, 3, r.uniform(8, 26), r.uniform(5, 14))
    for y in (-226, 224):
        s.tube(18, y, 500, 5, 1000, 8)
    return s, Shape().box(-10, 0, 500, 70, 500, 1000)


def slat():
    """A closed plate. Everything that stood out of it by more than some millimeters caught the light of the next gap, and that drew dotted lines between the lines of light."""
    s = Shape().box(0, 0, 0, 4.3, 1100, 100, bevel=0.5)
    for i in range(5):
        s.box(0, -440 + 220 * i, 0, 5.0, 206, 82, size=6, bevel=0.3)
    return s


def bolt():
    s = Shape().box(0, 0, 525, 16, 40, 1050, bevel=2)
    for y in (-24, 24):
        s.box(0, y, 525, 24, 12, 1050, bevel=2)
    for i in range(11):
        z = 48 + 95 * i
        s.box(0, 0, z, 22, 52, 14, bevel=1.5)
        for y in (-24, 24):
            s.tube(-13, y, z, 4, 5, 8, pitch=90)
    for z in (210, 840):                                                                # by hand it needed many people
        for y in (-13, 13):
            s.box(-19, y, z, 24, 5, 5)
        s.tube(-31, 0, z, 3.2, 40, 10, roll=90)
    s.box(0, 0, 8, 24.5, 60, 16, bevel=2)
    return s, Shape().box(0, 0, 525, 24, 60, 1050)


def gate():
    s = Shape()
    for z in (6, 60, 106):
        s.box(0, 0, z, 7, 236, 8, bevel=1.2)
    for i in range(13):
        s.box(0, -114 + 19 * i, 55, 4, 4, 108)
    for y in (-115, 115):
        s.box(0, y, 55, 9, 9, 110, bevel=1.2)
    s.box(0, 0, 82, 5, 60, 34, bevel=1)
    return s, Shape().box(0, 0, 55, 10, 236, 110)


def post():
    """The lever swings from z 45 to 107 and is used from above, so the top ends right behind it."""
    s = Shape().box(0, 0, 54, 20, 50, 108, bevel=2)
    for y in (-24, 24):
        s.box(0, y, 54, 27, 9, 108, bevel=1.5)
    s.box(-10, 0, -2.5, 74, 86, 5)                                                      # closes the hole when it is up
    s.box(-11, 0, 76, 2, 42, 58, bevel=0.6)                                             # plate behind the lever
    s.box(11, 0, 50, 6, 26, 70, bevel=1)
    for y in (-8, 0, 8):
        s.tube(15, y, 45, 2.4, 90, 8)
    hull = Shape().box(0, 0, 54, 27, 57, 108)
    return s, hull.box(-10, 0, -2.5, 74, 86, 5)


def bracket():
    """What holds a ledge, 100 out of the wall along +X and 100 down: scaled by the place. A plate on the wall, an arm and a strut with a bend in it."""
    s = Shape().box(2, 0, -52, 4, 26, 104, bevel=0.6)
    for y in (-7, 7):
        s.box(50, y, -5, 100, 3, 10, bevel=0.4)
        s.path([(3, y, -88), (34, y, -52), (88, y, -9)], 2.2, 6)
    s.box(34, 0, -52, 5, 18, 7, bevel=0.5).box(90, 0, -6, 9, 20, 14, bevel=0.6)
    for z in (-20, -84):
        for y in (-10, 10):
            s.tube(5, y, z, 1.7, 3, 6, pitch=90)
    return s


# --- Things ---------------------------------------------------------------------------------------------------------------

BALL = 240.0


# The model shows the same planet that lies outside, so whoever sees both knows what the other one is. `PIT`: where on it the pit is, it looks at the desks while the globe stands still.
# Everything is wider than it really is, as on every model, and as deep as it is wide
PIT, WIDER = (30.0, -6.0), 3.4          # longitude and latitude
PER_KM = BALL / planet.RADIUS * WIDER
MISSING = (100.0, 32.0), 31.0            # the middle of the part that nobody has built yet, and how far it reaches, in degrees
CELL = 15                               # degrees, the plates it is made of


def on_ball(lat, lon, radius=1.0):
    a, b = math.radians(lat), math.radians(lon)
    return radius * math.cos(a) * math.cos(b), radius * math.cos(a) * math.sin(b), radius * math.sin(a)


_middle = on_ball(PIT[1], PIT[0])
_right = unit((-_middle[1], _middle[0], 0.0))
_up = (_middle[1] * _right[2] - _middle[2] * _right[1], _middle[2] * _right[0] - _middle[0] * _right[2], _middle[0] * _right[1] - _middle[1] * _right[0])


def to_plane(d):
    """(u, v) in km as in build_kit_planet.py, for a direction from the middle of the globe"""
    x, y, z = dot(d, _right), dot(d, _up), dot(d, _middle)
    way = math.hypot(x, y)
    k = math.atan2(way, z) * planet.RADIUS / WIDER / way if way > 1e-6 else 0.0
    return x * k, y * k


def from_plane(u, v, radius):
    way = math.hypot(u, v)
    g = way * WIDER / planet.RADIUS
    k = math.sin(g) / way if way > 1e-6 else 0.0
    return tuple(radius * (_middle[i] * math.cos(g) + (_right[i] * u + _up[i] * v) * k) for i in range(3))


def inside_of(points, u, v):
    """km from the edge of a pit to a point in it, 0 outside"""
    found, least = False, 1e9
    for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
        if (y0 > v) != (y1 > v) and u < x0 + (v - y0) / (y1 - y0) * (x1 - x0):
            found = not found
        dx, dy = x1 - x0, y1 - y0
        t = max(0.0, min(1.0, ((u - x0) * dx + (v - y0) * dy) / (dx * dx + dy * dy)))
        least = min(least, math.hypot(u - x0 - dx * t, v - y0 - dy * t))
    return least if found else 0.0


def dug(u, v):
    """cm below the crust: the pits with fewer steps than outside, or they would be too small to see from the desks"""
    deep = 0.0
    if abs(u) < 2300 and abs(v) < 2000 and abs(u) + abs(v) < 3600:
        for points, step, most, _ in planet.PITS:
            way = inside_of(points, u, v)
            if way > 0:
                deep = max(deep, planet.DEPTHS[min(most + 1, 2 * (1 + int(way / (step * 1.9))))])
    return deep * PER_KM * 0.85


def missing(lat, lon):
    """Is there no plate around this point?"""
    lat, lon = (math.floor(lat / CELL) + 0.5) * CELL, (math.floor((lon % 360) / CELL) + 0.5) * CELL
    away = math.degrees(math.acos(max(-1.0, min(1.0, dot(on_ball(lat, lon), on_ball(MISSING[0][1], MISSING[0][0]))))))
    return away < MISSING[1] + 9.0 * (random.Random(f'{lat} {lon}').random() - 0.5)


def globe():
    """How far the harvest had come when they built it. In the part that is missing one sees the cage and the inner side of the crust."""
    s = Shape()

    def build(m, error):
        vertices, normals, triangles = [], [], []

        def add(grid, inwards=False):
            k, w = len(vertices), len(grid[0])
            for i, row in enumerate(grid):
                for j, p in enumerate(row):
                    a, b = grid[max(i - 1, 0)][j], grid[min(i + 1, len(grid) - 1)][j]
                    c, d = row[max(j - 1, 0)], row[min(j + 1, w - 1)]
                    x, y = [b[q] - a[q] for q in range(3)], [d[q] - c[q] for q in range(3)]
                    n = (y[1] * x[2] - y[2] * x[1], y[2] * x[0] - y[0] * x[2], y[0] * x[1] - y[1] * x[0])
                    if dot(n, p) * (-1 if inwards else 1) < 0:
                        n = tuple(-q for q in n)
                    vertices.append(p)
                    normals.append(unit(n) if dot(n, n) > 1e-12 else unit(p))
            for i in range(len(grid) - 1):
                for j in range(w - 1):
                    a = k + i * w + j
                    triangles.extend([(a, a + 1, a + w + 1), (a, a + w + 1, a + w)])

        for lat in range(-90, 90, CELL):
            for lon in range(0, 360, CELL):
                if missing(lat + 1, lon + 1):
                    continue
                deep = max(dug(*to_plane(on_ball(lat + CELL * a / 6, lon + CELL * b / 6))) for a in range(7) for b in range(7))
                near = deep > 0
                n = max(2, int((15 if near else 4) / (1 if error < 3 else 2 if error < 8 else 4)))
                grid = []
                for i in range(n + 1):
                    row = []
                    for j in range(n + 1):
                        d = on_ball(lat + CELL * i / n, lon + CELL * j / n)
                        radius = BALL - (dug(*to_plane(d)) if near else 0.0)
                        row.append(tuple(radius * q for q in d))
                    grid.append(row)
                add(grid)
                thick = deep + 7.0
                k = max(1, n // 4)
                add([[on_ball(lat + CELL * i / k, lon + CELL * j / k, BALL - thick) for j in range(k + 1)] for i in range(k + 1)], True)
                for a, b, c, d in ((lat, lat, lon, lon + CELL), (lat + CELL, lat + CELL, lon, lon + CELL), (lat, lat + CELL, lon, lon), (lat, lat + CELL, lon + CELL, lon + CELL)):
                    out = (lat - 1 if a == b == lat else lat + CELL + 1 if a == b else lat + 1), (lon - 1 if c == d == lon else lon + CELL + 1 if c == d else lon + 1)
                    if -90 < out[0] < 90 and missing(*out):         # the edge of the crust
                        p, q = [on_ball(a + (b - a) * i / 4, c + (d - c) * i / 4) for i in range(5)], on_ball(*out)
                        w = len(vertices)
                        way = unit([q[i] - on_ball(lat + CELL / 2, lon + CELL / 2)[i] for i in range(3)])
                        for r_ in (BALL - thick, BALL):
                            vertices += [tuple(r_ * v for v in e) for e in p]
                            normals += [way] * 5
                        for i in range(4):
                            triangles.extend([(w + i, w + i + 1, w + i + 6), (w + i, w + i + 6, w + i + 5)])
        # The winding follows the normals
        for i, (a, b, c) in enumerate(triangles):
            p, q, r = vertices[a], vertices[b], vertices[c]
            x, y = [q[k] - p[k] for k in range(3)], [r[k] - p[k] for k in range(3)]
            n = (x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0])
            if dot(n, normals[a]) > 0:
                triangles[i] = (a, c, b)
        append_buffers(m, vertices, normals, triangles)

    s.parts.append((BALL, build))
    return s


def globe_frame():
    s = Shape()

    def ring(points, radius, sides=5, size=None):
        s.path(points, radius, sides, size=size)
    for i in range(12):                                                                 # the cage: circles through the poles and around it
        ring([on_ball(-86 + 172 * k / 16, 30 * i, BALL * 0.955) for k in range(17)], 2.4)
    for lat in (-60, -45, -30, -15, 0, 15, 30, 45, 60):
        ring([on_ball(lat, 360 * k / 32, BALL * 0.955) for k in range(33)], 1.9)
    for z in (-1, 1):
        s.tube(0, 0, z * BALL, 16, 26, 14)
    s.tube(0, 0, 0, 7, 2 * BALL, 10).lathe(0, 0, 0, [(0.5, -52), (30, -43), (52, 0), (30, 43), (0.5, 52)], 16, True)      # axis and core
    for i in range(6):                                                                  # spokes from the core to the cage
        a = math.radians(60 * i + 12)
        s.path([(40 * math.cos(a), 40 * math.sin(a), 10), (BALL * 0.95 * math.cos(a), BALL * 0.95 * math.sin(a), 0)], 2.4, 6)

    def lines(at, count, radius):
        """On the crust, but not over the pit and not where there is none. `at`(k): latitude and longitude"""
        now = []
        for k in range(count + 1):
            lat, lon = at(k)
            free = not missing(max(-89.9, min(89.9, lat)) + 0.01, lon + 0.01) and dug(*to_plane(on_ball(lat, lon))) < 0.1
            if free:
                now.append(on_ball(lat, lon, BALL + 0.3))
            if (not free or k == count) and now:
                if len(now) > 1:
                    s.path(now, radius, 4, size=5)
                now = []
    for i in range(12):
        lines(lambda k: (-80 + 160 * k / 24, 30 * i), 24, 0.75)
    for lat in (-60, -30, 0, 30, 60):
        lines(lambda k: (lat, 360 * k / 48), 48, 0.75)
    for points, half, _, _ in planet.CANYONS:                                           # the cuts, and the way they branch. They get thinner outwards
        r = random.Random(half * 7 + len(points))

        def cut(line, thick, branches):
            for _ in range(3 if branches > 1 else 2):
                new = [line[0]]
                for a, b in zip(line, line[1:]):
                    k = r.gauss(0, 0.13)
                    new += [((a[0] + b[0]) / 2 - (b[1] - a[1]) * k, (a[1] + b[1]) / 2 + (b[0] - a[0]) * k), b]
                line = new
            free = [q for q in line if dug(*q) < 0.1]
            for part in range(3):                                                       # in three parts, each thinner than the last
                i, j = len(free) * part // 3, len(free) * (part + 1) // 3 + 1
                if len(free[i:j]) > 1:
                    s.path([from_plane(*q, BALL + 0.2) for q in free[i:j]], thick * (1.0, 0.72, 0.45)[part], 5, size=8)
            for _ in range(branches):
                k = r.randint(int(len(line) * 0.2), int(len(line) * 0.85))
                a, b = line[max(k - 1, 0)], line[min(k + 1, len(line) - 1)]
                turn, long = math.atan2(b[1] - a[1], b[0] - a[0]) + r.choice((-1, 1)) * math.radians(r.uniform(32, 70)), sum(math.dist(p, q) for p, q in zip(line, line[1:])) * r.uniform(0.18, 0.34)
                cut([line[k], (line[k][0] + math.cos(turn) * long, line[k][1] + math.sin(turn) * long)], thick * 0.6, branches // 2)
        cut([tuple(map(float, q)) for q in points], 0.095 * half, 4)
    return s


def globe_hoop():
    s = Shape()
    n = 72
    for k in range(n):                                                                  # two flat rings with a scale: one through the poles, one level around it
        a = math.tau * (k + 0.5) / n
        long = math.tau * 300 / n + 0.8
        s.box(0, 300 * math.sin(a), 300 * math.cos(a), 15, long, 3.2, roll=math.degrees(a) + 0.01, size=20)
        s.box(312 * math.cos(a), 312 * math.sin(a), -3, 14, math.tau * 312 / n + 0.8, 3.0, yaw=math.degrees(a) + 0.01, size=20)
        b = math.tau * k / n
        mark = 11.0 if k % 6 == 0 else 7.0 if k % 2 == 0 else 4.5
        s.box(0, (301.6 + mark / 2) * math.sin(b), (301.6 + mark / 2) * math.cos(b), 15 if k % 6 == 0 else 9, 1.4, mark, roll=math.degrees(b) + 0.01, size=5)
        s.box((319 + mark / 2 - 1) * math.cos(b), (319 + mark / 2 - 1) * math.sin(b), -3, mark, 1.4, 6 if k % 6 == 0 else 3.6, yaw=math.degrees(b) + 0.01, size=5)
    for y in (-1, 1):                                                                   # where the level one sits on the other
        s.box(0, y * 306, -3, 26, 18, 12, size=10)
    s.path([(0, 300, 30), (0, 262, 24)], 2.0, 6, size=8).lathe(0, 0, -262, [(0.4, 0), (7, 4), (7, 14), (0.4, 14)], 10, size=8)        # pointer
    for z in (-1, 1):
        s.tube(0, 0, z * 275, 9, 50, 12)
    s.tube(0, 0, 630, 8, 660, 12).tube(0, 0, 948, 34, 24, 16).box(0, 0, 330, 40, 40, 30, bevel=2)
    return s


def telescope():
    s = Shape()
    up = -4.0
    c, d = math.cos(math.radians(up)), math.sin(math.radians(up))

    def along(x, radius, long, sides=16):                                               # a part of the tube, `x` from the point it turns around
        s.tube(x * c, 0, 138 + x * d, radius, long, sides, pitch=up - 90)
    along(18, 7.0, 92)
    along(-40, 5.2, 34)
    along(-60, 3.6, 12)
    along(62, 8.4, 10)
    along(-24, 7.8, 4)
    along(8, 7.9, 5)
    s.box(6 * c, 0, 126, 9, 12, 14, bevel=1).tube(0, 0, 112, 3.0, 26, 10)
    for a in (20, 140, 260):                                                            # three legs, each from two pieces tied together
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.path([(4 * x, 4 * y, 116), (24 * x, 24 * y, 58)], 1.9, 8).path([(20 * x + 1.5, 20 * y, 70), (43 * x, 43 * y, 0.5)], 1.6, 8)
        for k in range(4):
            q = 0.44 + 0.03 * k
            s.tube(4 * x + 40 * x * (1 - q), 4 * y + 40 * y * (1 - q), 116 * q + 9, 3.3, 1.6, 8)
    s.path([(-46 * c, 5, 138 - 46 * d), (-40 * c, 7, 121), (-32, 6, 112), (-30, 4, 96)], 0.5, 5)        # a string with the cap of the lens
    s.tube(-30, 4, 92, 4.4, 1.6, 12, pitch=80)
    return s, Shape().tube(0, 0, 60, 22, 120, 8)


# --- Screens --------------------------------------------------------------------------------------------------------------

# `Own`: a number of each screen. `Pos`: cm from its middle. Nothing of it can be read, and none of it is a letter by accident: no arc next to bars.
STROKE = """
float CenterStroke(float d, float half_, float w)
{
    return saturate(1.0 - (abs(d) - half_) / w);
}
"""
DISPLAY = """
float2 cm = float2(-Pos.y, Pos.z);
float w = max(0.7 * (fwidth(cm.x) + fwidth(cm.y)), 0.02);
float t = ResolvedView.GameTime + 60.0 * Own;
int Salt = int(Own * 977.0) + 3;
float glow = 0.0;
if (Kind < 0.5)
{
    // The round edge of the planet, wide as the screen, with what a beam finds on it
    float2 c = float2(lerp(-9.0, 9.0, frac(Own * 7.3)), lerp(-46.0, -30.0, frac(Own * 3.7)));
    float edge = lerp(9.0, 3.0, frac(Own * 5.1)) - c.y;
    float2 q = cm - c;
    float r = length(q), a = atan2(q.x, q.y);
    float inside = step(r, edge);
    glow = 0.9 * CenterStroke(r - edge, 0.16, w) + 0.25 * CenterStroke(r - edge - 1.3, 0.05, w);
    float beam = frac(t * 0.05) * 1.7 - 0.85;
    float behind = beam - a;
    glow += inside * (behind > 0.0 ? 0.30 * exp(-behind * 7.0) : 0.0) + 0.5 * inside * CenterStroke((a - beam) * r, 0.07, w);
    float2 cell = floor(cm / 1.5);
    float found = GiantHash(int3(int(cell.x), int(cell.y), Salt));
    float2 patch = floor(cm / 7.0);
    float many = GiantHash(int3(int(patch.x), int(patch.y), Salt + 9));
    float dot_ = saturate(1.0 - (length(cm - (cell + 0.5) * 1.5) - 0.34) / w);
    glow += inside * dot_ * step(1.0 - 0.75 * many * many, found) * (0.25 + 0.9 * exp(-frac(max(behind, -0.2) / 1.7 + 1.0) * 3.0));
    glow += 0.5 * step(r, edge + 3.4) * step(edge + 2.4, r) * step(abs(frac(a * 28.65 + 0.5) - 0.5), 0.06);
}
else if (Kind < 1.5)
{
    // Half dials with needles. One has reached its end and trembles there
    float columns = 2.0 + floor(frac(Own * 5.7) * 2.0);
    float2 size = float2(50.0 / columns, 15.0);
    float2 id = floor((cm + float2(25.0, 15.0)) / size);
    float2 q = cm + float2(25.0, 15.0) - (id + float2(0.5, 0.22)) * size;
    float radius = min(size.x * 0.42, 9.6);
    float r = length(q), a = atan2(q.x, q.y);
    float h = GiantHash(int3(int(id.x), int(id.y), Salt));
    float value = 0.85 * sin(6.28 * h + t * (0.05 + 0.10 * h)) + 0.06 * sin(t * 1.7 + 9.0 * h);
    if (h > 0.80) value = 1.18 + 0.02 * sin(t * 31.0) * sin(t * 2.3);
    float on = step(abs(id.x - 0.5 * (columns - 1.0)), 0.5 * columns) * step(id.y, 1.5) * step(0.0, id.y);
    float ticks = step(abs(a), 1.25) * step(r, radius) * step(radius - (frac(a * 1.6 + 0.5) > 0.9 || frac(a * 1.6 + 0.5) < 0.1 ? 1.9 : 1.0), r) * step(abs(frac(a * 8.0 + 0.5) - 0.5), 0.10);
    glow = 0.7 * ticks + 0.45 * CenterStroke(r - radius, 0.07, w) * step(abs(a), 1.30);
    glow += 0.35 * CenterStroke(r - radius + 1.2, 0.5, w) * step(0.75, a) * step(a, 1.25);
    float2 way = float2(sin(value), cos(value));
    glow += 1.1 * CenterStroke(q.x * way.y - q.y * way.x, 0.11, w) * step(-1.2, dot(q, way)) * step(dot(q, way), radius - 1.6) + 0.8 * saturate(1.0 - (r - 0.5) / w);
    glow *= on;
}
else
{
    // A recorder: three to five traces that run out to the left, each with its own temper
    float rows = 3.0 + floor(frac(Own * 11.3) * 3.0);
    float high = 30.0 / rows;
    float id = clamp(floor((cm.y + 15.0) / high), 0.0, rows - 1.0);
    float h = GiantHash(int3(int(id), 7, Salt));
    float y = cm.y + 15.0 - (id + 0.5) * high;
    float x = cm.x * (0.18 + 0.30 * h) + t * (0.35 + 0.4 * h);
    float beat = frac(x * 0.11 + h);
    float shape = h < 0.4 ? 0.55 * sin(x) + 0.30 * sin(2.7 * x + 2.0) : h < 0.75 ? exp(-beat * 26.0) * sin(x * 9.0) * 1.7 : 0.8 * (GiantHash(int3(int(floor(x * 0.6)), int(id), Salt)) - 0.5) * 2.0;
    float at_ = shape * high * 0.30;
    glow = 0.95 * saturate(1.0 - (abs(y - at_) / (1.0 + 0.7 * fwidth(at_) / max(w, 0.001)) - 0.13) / w);
    glow += 0.13 * CenterStroke(y - 0.5 * high, 0.05, w) + 0.10 * CenterStroke((frac(cm.x / 6.0) - 0.5) * 6.0, 0.04, w);
    glow *= 0.25 + 0.75 * smoothstep(-26.0, 4.0, cm.x);
}
float2 p = Pos.yz / float2(27.0, 17.0);
float edge_ = saturate(8.0 * (1.0 - abs(p.x))) * saturate(8.0 * (1.0 - abs(p.y)));
float unsteady = 0.93 + 0.07 * sin(t * 2.1) * sin(t * 13.7);
float3 tint = lerp(float3(1.0, 0.56, 0.20), float3(1.0, 0.76, 0.48), step(0.62, frac(Own * 17.9)));       // some tubes are newer
return tint * (0.014 + 0.85 * glow * edge_) * unsteady * lerp(0.65, 1.0, frac(Own * 23.0));
"""


def display():
    name = 'M_Center_Display'
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_instanced_static_meshes=True)
    place = node(unreal.MaterialExpressionVertexInterpolator, -1000, 200)
    if not mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1200, 200), '', place, ''):
        raise RuntimeError(f'{name}: the position was not connected')
    own = node(unreal.MaterialExpressionPerInstanceRandom, -1000, 400)
    kind = node(unreal.MaterialExpressionScalarParameter, -1000, 600, parameter_name='Kind', default_value=0.0, use_custom_primitive_data=True, primitive_data_index=0)
    return giant.finished(mat, custom(node, DISPLAY, unreal.CustomMaterialOutputType.CMOT_FLOAT3, (), giant.MIST + STROKE, Pos=(place, ''), Own=(own, ''), Kind=(kind, '')), name)


# --- Build ------------------------------------------------------------------------------------------------------------------

concrete, metal = existing('M_Concrete'), existing('M_Metal')
paint = material('M_Center_Paint', (0.105, 0.118, 0.120), 0.48, 0.35, texture='Paint', tile=160.0, rust=True, world=True)
crust = material('M_Center_Globe', (0.235, 0.190, 0.142), 0.94, 0.0, texture='Plaster', tile=260.0, bump=0.5)     # matt: with plates of bare metal it was a disco ball
meshes = {}
for name, shape, mat, options in (
        ('Rib', rib(), concrete, {'lod_scale': 3.0}), ('Panel', panel(), concrete, {}), ('Slat', (slat(), None), metal, {'thin': 2.0, 'lod_scale': 1.0}), ('Bolt', bolt(), metal, {'lod_scale': 1.0}),
        ('Gate', gate(), metal, {'lods': False}), ('Post', post(), metal, {'lods': False}), ('Globe', (globe(), None), crust, {'lod_scale': 1.0}),
        ('Globe_Frame', (globe_frame(), None), metal, {'lod_scale': 1.0, 'thin': 3.0}),
        ('Globe_Hoop', (globe_hoop(), None), metal, {'lod_scale': 1.0, 'thin': 8.0}), ('Telescope', telescope(), metal, {'lod_scale': 1.0}),
        ('Bar', (Shape().box(0, 0, 0, 100, 100, 100), Shape().box(0, 0, 0, 100, 100, 100)), paint, {'lods': False}), ('Bracket', (bracket(), None), paint, {'thin': 3.0, 'lod_scale': 1.0}),
        ('Screen', (Shape().box(0.5, 0, 0, 1, 54, 34), None), display(), {'lods': False})):
    meshes[f'SM_Center_{name}'] = static_mesh(f'SM_Center_{name}', shape[0], mat, shape[1], **options)
RESULT = report(meshes)
