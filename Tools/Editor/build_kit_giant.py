"""Builds the meshes and materials of the giant room (L_GiantRoom) in /Game/Stratum/Greybox. Units are cm. Safe to run again.
Run build_kit.py and build_kit_demo.py first. build_giant_room.py imports this file for the numbers and places everything.

The planet has its real size: like Venus it was 12,100 km across, and its center is 9,100 km away. So nothing about it moves when the
player walks, and its smallest details are as large as cities. Between it and the window stand towers whose distances grow from 2 km to
2,000 km, down to threads, because a planet alone has nothing to compare it with. The materials are unlit and work out light and mist by
themselves, with the same mist in all of them (MIST). So everything fades exactly into the background and no fog actor is needed.

The planet: `level(...)` says how many layers are gone in every direction. The surface follows it in steps, each layer has its own radius.
The steps are cut into the triangles, so every cliff is exactly vertical with a sharp edge, however coarse the grid is.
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
importlib.reload(kit_lib)   # an open editor would keep the old version
from kit_lib import Shape, append_buffers, cross, custom, dot, existing, lib, material, mel, new_material, report, static_mesh, sub, unit

# --- Numbers to tune ---------------------------------------------------------

KM = 100000.0
RADIUS = 6050 * KM                      # of the old surface, as large as Venus
PLANET = (1.5 * RADIUS, 0.227 * RADIUS, -0.091 * RADIUS)    # center. The window looks along +X, its sill is at the origin. From the balcony only the left edge is in view
EYE = (-250.0, 0.0, 165.0)              # from where the picture is composed

# Light on the planet comes from here: towards the camera (-X), left (-Y), up. Baked into the planet with its shadows.
LIGHT = (-0.27, -0.80, 0.54)
SUN = (0.62, 0.575, 0.49)              # its color and strength, before the mist
FILL = (0.033, 0.045, 0.061)            # what the mist itself gives back to dark places
CORE_LIGHT = (0.20, 0.060, 0.018)      # the remainder of the core on the layers around it. Restrained

# Mist. DARK is the background far from the planet, PALE is added around it.
DARK = (0.0060, 0.0094, 0.0150)
PALE = (0.062, 0.089, 0.122)
PLANET_CLEAR = 0.49                     # how much of the planet gets through the mist, 0 to 1
FADE = 2.6 * KM                         # after this distance 37% of anything else is left

# The cut. Radius of each layer, 1 is the old surface. Level 0 is that surface, the last one is the core.
# Many thin terraces and a few large cuts, both uneven: steps of one size look like a stack of cardboard.
COUNT = 78                              # layers below the crust


def _uneven(first, last, large, seed):
    """COUNT numbers from `first` to `last`. Every few steps one is `large` times as wide."""
    r = random.Random(seed)
    steps = [r.uniform(0.45, 1.15) * (large if i % 7 == 5 or i == COUNT - 2 else 1.0) for i in range(COUNT - 1)]
    found = [first]
    for s in steps:
        found.append(found[-1] + (last - first) * s / sum(steps))
    return found


LAYERS = (1.0, 0.9955, 0.990, 0.982, *_uneven(0.972, 0.385, 4.0, 4))
CUT_AXIS = (-0.62, 0.60, 0.51)          # the harvest works around this axis and goes down along it
CRUST = 3                               # number of thin layers of the crust, with a broken edge. Below them the harvest is regular
FRONTS = _uneven(66.0, 16.5, 2.6, 8)      # angle from the axis up to which each layer below is reached
PARCEL = 1.25                           # width in degrees of one strip that is harvested in one go
STEP = 0.65                             # grid in degrees

WAKE_FROM = (1.0, 0.25, -0.17)           # as seen from EYE: where the lights begin that the last lever brings back, in the dark below the cut
CARRIER = (5200.0, 2400.0)              # the platform that comes up then, 55 m from the balcony
NEIGHBOR = (980.0, -4240.0, 150.0)      # another balcony 42 m away: how far the wall sticks out there, its side, floor height

HARVEST_START = -6.9                    # degrees around the axis of the cut, so that the gap of the ring leaves the view of the core open


# --- Numbers from numbers ----------------------------------------------------

def scaled(a, s):
    return a[0] * s, a[1] * s, a[2] * s


def plus(*vectors):
    return tuple(sum(v[k] for v in vectors) for k in range(3))


def mixed(a, b, t):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def chance(*key):
    """Always the same random number from 0 to 1 for the same whole numbers."""
    h = 2166136261
    for k in key:
        h = ((h ^ (int(k) & 0xffffffff)) * 16777619) & 0xffffffff
        h ^= h >> 13
    h = (h * 0x5bd1e995) & 0xffffffff
    return ((h ^ (h >> 15)) & 0xffffff) / 16777216


_random = random.Random(5)
_lattice = [_random.random() for _ in range(4096)]


def noise(x, y, z):
    """Smooth value noise from -1 to 1, one bump per unit."""
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    a = ix * 1619 + iy * 31337 + iz * 6971
    g = _lattice

    def edge(k):
        p, q = g[(k ^ (k >> 7)) & 4095], g[((k + 1619) ^ ((k + 1619) >> 7)) & 4095]
        return p + (q - p) * fx
    low = edge(a) + (edge(a + 31337) - edge(a)) * fy
    high = edge(a + 6971) + (edge(a + 6971 + 31337) - edge(a + 6971)) * fy
    return 2 * (low + (high - low) * fz) - 1


def ragged(d, scale, octaves=4):
    total, a = 0.0, 0.5
    for _ in range(octaves):
        total += a * noise(d[0] * scale + 7.3, d[1] * scale + 1.9, d[2] * scale + 4.1)
        scale *= 2.03
        a *= 0.55
    return total


class Buffers:
    """Plain lists for a mesh. `a` and `b` are the two UV channels, used as four free numbers per vertex."""

    def __init__(self):
        self.vertices, self.normals, self.triangles, self.a, self.b = [], [], [], [], []

    def vertex(self, p, n, a=(0.0, 0.0), b=(0.0, 0.0)):
        self.vertices.append(p)
        self.normals.append(n)
        self.a.append(a)
        self.b.append(b)
        return len(self.vertices) - 1

    def quad(self, corners, n, a, b=(0.0, 0.0)):
        i = [self.vertex(p, n, a, b) for p in corners]
        self.triangles += [(i[0], i[1], i[2]), (i[0], i[2], i[3])]

    def box(self, center, size, shade, frame=((1, 0, 0), (0, 1, 0), (0, 0, 1)), clear=1.0):
        """`frame`: the directions of its three sides. `shade`: brightness of the material. `clear`: 1 is normal mist, 2 reaches twice as far."""
        h = [s / 2 for s in size]
        for k in range(3):
            u, v = (k + 1) % 3, (k + 2) % 3
            for side in (-1, 1):
                middle = plus(center, scaled(frame[k], side * h[k]))
                corners = [plus(middle, scaled(frame[u], p * h[u]), scaled(frame[v], q * h[v])) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                self.quad(corners, scaled(frame[k], side), (shade, clear))
        return self

    def tube(self, points, radius, shade, sides=6, clear=1.0):
        """A round tube along points. `clear` may be a list with one value per point."""
        up, last, rings = (0.0, 0.0, 1.0), len(points) - 1, []
        for i, p in enumerate(points):
            along = unit(sub(points[min(i + 1, last)], points[max(i - 1, 0)]))
            if i == 0 and abs(along[2]) > 0.9:
                up = (1.0, 0.0, 0.0)
            right = unit(cross(up, along))
            up = unit(cross(along, right))
            see = clear[i] if isinstance(clear, (list, tuple)) else clear
            ring = []
            for j in range(sides):
                c, s = math.cos(math.tau * j / sides), math.sin(math.tau * j / sides)
                n = plus(scaled(right, c), scaled(up, s))
                ring.append(self.vertex(plus(p, scaled(n, radius)), n, (shade, see)))
            rings.append(ring)
        for r0, r1 in zip(rings, rings[1:]):
            for j in range(sides):
                k = (j + 1) % sides
                self.triangles += [(r0[j], r0[k], r1[k]), (r0[j], r1[k], r1[j])]


# --- The planet --------------------------------------------------------------

AXIS = unit(CUT_AXIS)
SIDE_U = unit(cross((0.0, 0.0, 1.0), AXIS))
SIDE_V = cross(AXIS, SIDE_U)
SUNWARDS = unit(LIGHT)
CAMERA = sub(EYE, PLANET)               # seen from the center of the planet
PARCELS = round(360 / PARCEL)
CORE = len(LAYERS) - 1
SPLIT = 0.03                            # half the width of a step between two parcels, in degrees


def direction(theta, phi):
    """`theta`: angle from the axis of the cut, `phi`: around it. Both in degrees."""
    t, p = math.radians(theta), math.radians(phi)
    s = math.sin(t)
    x, y, z = s * math.cos(p), s * math.sin(p), math.cos(t)
    return tuple(SIDE_U[k] * x + SIDE_V[k] * y + AXIS[k] * z for k in range(3))


def angles(p):
    """The opposite: (theta, phi, length)"""
    length = math.sqrt(dot(p, p))
    return (math.degrees(math.acos(max(-1.0, min(1.0, dot(p, AXIS) / length)))),
            math.degrees(math.atan2(dot(p, SIDE_V), dot(p, SIDE_U))) % 360, length)


# Sectors work at different speed: (first parcel, how many degrees further out than FRONTS)
SECTORS = tuple((2 * first, out) for first, out in ((0, -11), (14, -13), (31, 5), (52, -4), (66, 10), (80, 2), (97, -9), (112, 1), (127, -3), (138, -14)))
# Long trenches ahead of the front: parcel -> how far they reach beyond it
TRENCHES = {5: 26, 22: 14, 77: 22, 83: 30, 144: 26, 145: 21, 178: 33, 227: 27, 229: 24, 242: 11, 258: 44, 274: 19, 277: 17}
# What is left of the old surface: (theta, phi, radius) of patches, in degrees
# The large one fills the lower left of the view, with the round edge: without it nobody would see that this was a planet.
OLD = ((116, 333, 47), (72, 2, 33), (86, 12, 9), (92, 288, 10), (103, 34, 13), (120, 300, 12))

# Walls of old layers that still stand in the cut: (parcel, half its width in parcels, angle from the axis where it breaks off, first layer that is left)
# Seen from the window the first two run along the old edge of the planet, so the eye completes the round shape, and show its layers like a cut.
FINS = ((40, 1, 31, 0), (224, 1, 43, 0), (60, 1, 41, 20), (76, 0, 47, 38), (207, 0, 50, 24))


def _add_fins(table):
    for at, half, reach, first in FINS:
        r = random.Random(at)
        for m in range(-half - 4, half + 5):
            beside = max(0, abs(m) - half)              # lower and lower to both sides, like a buttress
            top = first + (beside * r.randint(9, 15) if beside else 0)
            if top >= COUNT - 6:
                continue
            row = table[(at + m) % PARCELS]
            start = min(reach + r.uniform(-2.5, 2.5) + 1.6 * beside, row[top] - 0.1)
            steps = [r.uniform(0.3, 1.0) * (6.0 if i % 9 == 4 else 1.0) for i in range(COUNT - top)]
            gone = 0.0
            for i in range(top, COUNT):
                row[i] = start - (start - 14.0) * gone / sum(steps)
                gone += steps[i - top]


def _fronts():
    """Where each layer below the crust ends, for every parcel, sorted from outside to inside. Neighbors mostly work in one line."""
    r = random.Random(12)
    table = [[] for _ in range(PARCELS)]
    for i, at in enumerate(FRONTS):
        core = i == len(FRONTS) - 1
        left, offset = 0, 0.0
        for parcel in range(PARCELS):
            if left == 0:
                left, offset = r.randint(3, 22), r.choice((-0.7, 0.0, 0.0, 0.0, 0.6, 1.1, 1.9))
            left -= 1
            sector = [o for first, o in SECTORS if parcel >= first][-1]
            front = at if core else at + offset + sector * min(1.0, (at - 12) / 25)
            if parcel in TRENCHES and i < 3:
                front = FRONTS[0] + TRENCHES[parcel] - 1.2 * i
            row = table[parcel]
            row.append(min(front, row[-1] - (2.5 if core else 0.3)) if row else front)
    _add_fins(table)
    return table


FRONT_TABLE = _fronts()
_old_centers = [(direction(t, p), r) for t, p, r in OLD]


def crust(d):
    """0 on the old surface, more than 3 where the crust is gone. Its edge is broken, not cut."""
    rough = 24.0 * ragged(d, 4.0, 3) + 7.0 * ragged(d, 19.0, 3)
    best = 99.0
    for center, radius in _old_centers:
        angle = math.degrees(math.acos(max(-1.0, min(1.0, dot(d, center)))))
        best = min(best, angle - radius + rough)
    if best < 0:
        return 0.0
    return min(best / 1.9, CRUST + 0.6)


def level(theta, parcel, base):
    """How many layers are gone, as a number without steps. `base` is crust() at this place."""
    row = FRONT_TABLE[parcel]
    if theta >= row[0]:
        return max(base, CRUST + 1.0 - (theta - row[0]) / 1.6)
    for i in range(1, len(row)):
        if theta >= row[i]:
            return CRUST + i + (row[i - 1] - theta) / (row[i - 1] - row[i])
    return CORE + 0.5


def planet_grid():
    """Columns (phi, parcel) and rows (theta). Twins between two parcels, so a step there stays a step."""
    columns, rows = [], []
    n = max(1, round(PARCEL / STEP))
    for parcel in range(PARCELS):
        first, wide = parcel * PARCEL + SPLIT, PARCEL - 2 * SPLIT
        columns += [(first + wide * i / n, parcel) for i in range(n + 1)]
    theta = 1.0
    while theta < 179.0:
        rows.append(theta)
        theta += 1.8 if theta < 12 else 0.38 if theta < 92 else 0.8
    return columns, rows


class Heights:
    """The finished steps in a table, to look up what is in the way of the light."""

    def __init__(self, step=0.3):
        self.step, self.across, self.down = step, round(360 / step), round(180 / step)
        self.table = []
        for i in range(self.down):
            theta = (i + 0.5) * step
            for j in range(self.across):
                phi = (j + 0.5) * step
                parcel = int(phi / PARCEL) % PARCELS
                f = level(theta, parcel, 0.0 if theta < FRONT_TABLE[parcel][0] else crust(direction(theta, phi)))
                self.table.append(LAYERS[min(int(f), CORE)])

    def at(self, p, length):
        c = (p[0] * AXIS[0] + p[1] * AXIS[1] + p[2] * AXIS[2]) / length
        i = int(math.acos(max(-1.0, min(1.0, c))) * 57.29578 / self.step)
        j = int(math.atan2(p[0] * SIDE_V[0] + p[1] * SIDE_V[1] + p[2] * SIDE_V[2],
                           p[0] * SIDE_U[0] + p[1] * SIDE_U[1] + p[2] * SIDE_U[2]) * 57.29578 / self.step) % self.across
        return self.table[min(i, self.down - 1) * self.across + j]

    def free(self, p, n, towards):
        """1 if nothing stands between a point (radius 1) and a direction, 0 if something does."""
        t = 0.007
        px, py, pz = p[0] + n[0] * 0.006, p[1] + n[1] * 0.006, p[2] + n[2] * 0.006
        while t < 1.7:
            q = (px + towards[0] * t, py + towards[1] * t, pz + towards[2] * t)
            length = math.sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2])
            if length > 1.0:
                return 1.0
            if length < self.at(q, length) - 0.002:
                return 0.0
            t *= 1.22
        return 1.0


def _around(axis, spread, count):
    """Directions in a narrow cone, for the soft edge of the shadows."""
    u = unit(cross((0.0, 0.0, 1.0), axis))
    v = cross(axis, u)
    return [unit(plus(axis, scaled(u, spread * math.cos(math.tau * i / count)), scaled(v, spread * math.sin(math.tau * i / count)))) for i in range(count)]


def planet():
    """UV 0: light from outside, how open the place is. UV 1: light from the core, 1 on the old surface. The material needs nothing else."""
    out = Buffers()
    columns, rows = planet_grid()
    heights = Heights()
    suns = _around(SUNWARDS, 0.05, 5)
    core_top = scaled(AXIS, LAYERS[CORE] * 1.05)
    shaded, treads = {}, {}

    def shade(p, n):
        """`p` with radius 1"""
        facing = dot(n, SUNWARDS)
        sun = facing * sum(heights.free(p, n, s) for s in suns) / len(suns) if facing > 0 else 0.0
        # Openness: how high the surroundings stand above this place
        t1 = unit(cross((0.3, 0.2, 0.93), n))
        t2 = cross(n, t1)
        closed = 0.0
        for i in range(6):
            c, s = math.cos(math.tau * i / 6), math.sin(math.tau * i / 6)
            side = plus(scaled(t1, c), scaled(t2, s))
            top = 0.0
            for reach in (0.03, 0.08, 0.2):
                q = plus(p, scaled(n, 0.004), scaled(side, reach))
                length = math.sqrt(dot(q, q))
                top = max(top, (heights.at(q, length) - length) / reach)
            closed += min(top / math.sqrt(1 + top * top), 1.0) if top > 0 else 0.0
        away = sub(core_top, p)
        gap = dot(away, away)
        warm = max(0.0, dot(n, unit(away)) + 0.25) / 1.25 / (1.0 + gap / 0.022) if gap < 0.5 else 0.0
        return (sun, 1.0 - closed / 6), warm

    def tread(d, k):
        key = (round(d[0] * 20000), round(d[1] * 20000), round(d[2] * 20000), k)
        if key not in treads:
            p = scaled(d, LAYERS[k])
            a, warm = shade(p, d)
            treads[key] = out.vertex(scaled(p, RADIUS), d, a, (warm, 1.0 if k == 0 else 0.0))
        return treads[key]

    def riser(d0, d1, k, outside):
        """Cliff between layer k - 1 and k along a line. `outside`: a direction on the higher side."""
        mid = mixed(d0, d1, 0.5)
        n = cross(sub(d1, d0), mid)
        size = math.sqrt(dot(n, n))
        if size < 1e-9:
            return
        n = scaled(n, 1 / size)
        if dot(n, sub(outside, mid)) > 0:
            n = scaled(n, -1)
        if dot(n, sub(scaled(CAMERA, 1 / RADIUS), scaled(mid, LAYERS[k]))) <= 0:
            return                                      # faces away from the window
        corner = []
        for d, r in ((d0, LAYERS[k - 1]), (d1, LAYERS[k - 1]), (d1, LAYERS[k]), (d0, LAYERS[k])):
            p = scaled(d, r)
            key = (round(d[0] * 5000), round(d[1] * 5000), round(d[2] * 5000), round(r * 1000), round(n[0] * 6), round(n[1] * 6), round(n[2] * 6))
            if key not in shaded:
                shaded[key] = shade(p, n)
            a, warm = shaded[key]
            corner.append(out.vertex(scaled(p, RADIUS), n, a, (warm, 0.0)))
        out.triangles.extend([(corner[0], corner[1], corner[2]), (corner[0], corner[2], corner[3])])

    def triangle(points, seen):
        """points: three (direction, level). Cut along every whole level. Without `seen` only the cliffs are built."""
        low, high = min(f for _, f in points), max(f for _, f in points)
        for k in range(int(low), min(int(high), CORE) + 1):
            poly = points
            for bound, keep_above in ((k, True), (k + 1, False)):
                if keep_above and low >= bound or not keep_above and (high < bound or k == CORE):
                    continue
                cut, line = [], []
                for (d0, f0), (d1, f1) in zip(poly, poly[1:] + poly[:1]):
                    in0, in1 = (f0 >= bound) == keep_above, (f1 >= bound) == keep_above
                    if in0:
                        cut.append((d0, f0))
                    if in0 != in1:
                        t = (bound - f0) / (f1 - f0)
                        crossing = (unit(mixed(d0, d1, t)), bound if keep_above else bound - 1e-9)
                        cut.append(crossing)
                        line.append(crossing[0])
                poly = cut
                if keep_above and len(line) == 2:
                    riser(line[0], line[1], k, min(points, key=lambda v: v[1])[0])
                if len(poly) < 3:
                    break
            if len(poly) >= 3 and seen:
                ids = [tread(d, k) for d, _ in poly]
                for i in range(1, len(ids) - 1):
                    if len({ids[0], ids[i], ids[i + 1]}) == 3:
                        out.triangles.append((ids[0], ids[i], ids[i + 1]))

    grid = []
    for phi, parcel in columns:
        line = []
        for theta in rows:
            d = direction(theta, phi)
            line.append((d, level(theta, parcel, 0.0 if theta < FRONT_TABLE[parcel][0] else crust(d))))
        grid.append(line)
    camera = scaled(CAMERA, 1 / RADIUS)
    for i, line in enumerate(grid):
        following = grid[(i + 1) % len(grid)]
        for j in range(len(rows) - 1):
            q = [line[j], following[j], following[j + 1], line[j + 1]]
            # Behind the horizon only cliffs can be seen, across the cut
            seen = dot(q[0][0], camera) > LAYERS[min(int(max(f for _, f in q)), CORE)] - 0.12
            if not seen and int(q[0][1]) == int(q[1][1]) == int(q[2][1]) == int(q[3][1]):
                continue
            triangle([q[0], q[1], q[2]], seen)
            triangle([q[0], q[2], q[3]], seen)
    first = len(out.vertices)
    out.vertex(scaled(AXIS, LAYERS[CORE] * RADIUS), AXIS, (0.0, 1.0), (0.0, 0.0))       # closes the middle of the core
    rim = [tread(line[0][0], CORE) for line in grid]
    out.triangles += [(first, a, b) for a, b in zip(rim, rim[1:] + rim[:1]) if a != b]
    return out, heights


# --- Around the planet -------------------------------------------------------
# All of it is dark and flat: shapes against the mist. The first UV channel holds brightness and how far it can be seen (`clear`).

ALONG = 1.1 * PLANET[0] / FADE      # `clear` of everything at the planet, so that it can be seen from here


class Lights:
    """Soft points. Each is one quad that the material turns towards the eye and never lets get smaller than some pixels."""

    def __init__(self):
        self.points = []

    def add(self, p, size, strength, warm=False):
        """`size`: radius in cm"""
        self.points.append((p, size, strength, warm))

    def mesh(self):
        out = Buffers()
        for p, size, strength, warm in self.points:
            out_corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
            i = [out.vertex((p[0], p[1] + 5 * u, p[2] + 5 * v), (-1.0, 0.0, 0.0), (float(u), float(v)), (size, -strength if warm else strength)) for u, v in out_corners]
            out.triangles += [(i[0], i[1], i[2]), (i[0], i[2], i[3])]
        return out


def between(a, b, n):
    return [mixed(a, b, i / n) for i in range(n + 1)]


def anchor(heights, theta, phi):
    """A place on the finished surface, seen from the center of the planet."""
    d = direction(theta, phi)
    return scaled(d, heights.at(d, 1.0) * RADIUS)


def harvester(heights):
    """A broken ring around the cut, 9,700 km across, on legs. Its own Z axis is the axis of the cut, its origin the center of the planet."""
    out, r = Buffers(), random.Random(8)
    R, dark = RADIUS, 0.05

    def at(radius, height, angle):
        a = math.radians(angle + HARVEST_START)
        return radius * R * math.cos(a), radius * R * math.sin(a), height * R

    def ground(radius, angle):
        z = 1.0
        while z > 0.2:
            p = plus(scaled(SIDE_U, radius * math.cos(math.radians(angle + HARVEST_START))), scaled(SIDE_V, radius * math.sin(math.radians(angle + HARVEST_START))), scaled(AXIS, z))
            length = math.sqrt(dot(p, p))
            if length <= heights.at(p, length):
                break
            z -= 0.005
        return z

    height = 0.74
    for start, end in ((8, 98), (112, 204), (222, 330)):            # three pieces, the fourth was never finished
        n = round((end - start) / 1.5)
        steps = [start + (end - start) * i / n for i in range(n + 1)]
        for radius, more, thick in ((0.800, 0.0, 0.0013), (0.8075, 2.2, 0.0007)):
            out.tube([at(radius, height, a) for a in (start - more, *steps, end + 0.6 * more)], thick * R, dark, 5, ALONG)
        for a in steps[1::5]:
            low = ground(0.80, a)
            if low < height - 0.02:
                out.tube([at(0.80, height, a), at(0.80, low - 0.01, a)], 0.0006 * R, dark, 4, ALONG)
            if r.random() < 0.6:
                out.box(at(0.80, height + 0.002, a), (0.0022 * R,) * 3, 1.0 + r.uniform(0.2, 0.5), clear=ALONG)
    return out


def tethers(heights):
    """Threads from the planet into the room, 10 km thick. Everything it was made of leaves along them: (from, to)"""
    found = []
    for theta, phi, to in ((78, 40, (0.1, -0.3, 3.0)), (84, 58, (0.2, 0.1, 3.0)), (92, 47, (0.0, 0.5, 3.0)),        # up
                           (128, 318, (0.1, 0.2, -3.0)), (112, 296, (0.0, -0.2, -3.0)),                             # down
                           (97, 2, (-0.3, -3.0, 0.9)), (118, 352, (-0.2, -3.0, -0.5))):                             # to the left
        a = plus(anchor(heights, theta, phi), PLANET)
        found.append((a, plus(a, scaled(to, RADIUS))))
    return found


def lines(heights):
    out, n = Buffers(), 16
    for a, b in tethers(heights):
        out.tube(between(a, b, n), 0.0009 * RADIUS, 0.045, 5, [ALONG * (1 - 0.5 * i / n) for i in range(n + 1)])
    return out


def _sides(d):
    u = unit(cross((0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0), d))
    return u, cross(d, u)


TOWER_BLOCKS = {}        # (x, y) of a column -> (center, size) of its blocks and what grew on them, for the lamps in build_giant_room.py


def columns(lights):
    """The room around the planet: columns wider than cities, masses that hang from above, and what stands below in the mist."""
    out, r, extra = Buffers(), random.Random(33), random.Random(34)

    def grown(x, y, width, z0, z1, clear, shade=0.03):
        """A column of blocks that were built onto each other. Ends inside z0 to z1 are ragged."""
        clear *= 0.84           # paler than the planet, so they read as farther away
        blocks = TOWER_BLOCKS.setdefault((round(x / KM, 2), round(y / KM, 2)), [])
        z = z0
        while z < z1:
            h = r.uniform(0.45, 1.3) * width
            w, d = width * r.uniform(0.82, 1.12), width * r.uniform(0.82, 1.12)
            ox, oy = r.uniform(-0.08, 0.08) * width, r.uniform(-0.08, 0.08) * width
            out.box((x + ox, y + oy, z + h / 2), (d, w, h * 1.02), shade, clear=clear)
            blocks.append(((x + ox, y + oy, z + h / 2), (d, w, h * 1.02), True))
            if clear > 1.7:                                 # and dark recesses
                for _ in range(extra.randint(1, 3)):
                    bw, bh = extra.uniform(0.08, 0.3) * w, extra.uniform(0.1, 0.5) * h
                    out.box((x + ox - d / 2, y + oy + extra.uniform(-0.3, 0.3) * w, z + extra.uniform(0.3, 0.7) * h), (0.012 * width, bw, bh), shade * 0.45, clear=clear)
            for _ in range(r.randint(2, 4)):            # growths on the sides that can be seen
                side, bw, bh, bd = r.choice((0, 1, 1)), r.uniform(0.12, 0.42) * width, r.uniform(0.15, 0.75) * width, r.uniform(0.06, 0.2) * width
                bz = z + r.uniform(0, h)
                if side:
                    s = -1 if y > 0 else 1              # towards the middle of the room
                    out.box((x + r.uniform(-0.4, 0.4) * d, y + oy + s * (w + bd) / 2, bz), (bw, bd, bh), shade * r.uniform(0.7, 1.2), clear=clear)
                else:
                    middle = x + ox - (d + bd) / 2, y + r.uniform(-0.4, 0.4) * w, bz
                    out.box(middle, (bd, bw, bh), shade * r.uniform(0.7, 1.2), clear=clear)
                    blocks.append((middle, (bd, bw, bh), False))
            if r.random() < 0.75 and abs(z) < 5 * KM:
                row, warm = z + r.uniform(0.1, 0.9) * h, r.random() < 0.3
                gap = r.uniform(0.012, 0.05) * width
                n = min(r.choice((1, 2, 3, 4, 6, 9, 14)), int(0.5 * w / gap))
                start = y + oy + r.uniform(-0.38, 0.38 - n * gap / w) * w
                for i in range(n):
                    if r.random() < 0.8:        # never in regular rows, and always on a wall
                        lights.add((x + ox - d * 0.5 - 0.004 * width, start + i * gap, row), 700, r.uniform(0.3, 1.0), warm)
            z += h

    for x, y, width, z0, z1, clear in (
            (2.65, -3.2, 0.95, -9, 9, 3.4), (4.4, -5.3, 1.25, -9, 9, 2.1), (7.6, -5.9, 1.5, -10, 10, 1.45), (10.5, -7.0, 1.6, -10, 1.6, 1.4),
            (2.9, 5.0, 1.15, -9, 9, 3.4), (6.4, 7.3, 1.5, -10, 10, 1.6), (9.8, 13.6, 1.4, -10, 10, 1.4),      # none in front of the planet: what the mist has swallowed would still hide it
            (3.6, -2.5, 0.55, 3.1, 9, 1.4), (4.9, 3.2, 0.8, 5.5, 9, 1.4), (6.8, -0.9, 1.3, 6.9, 11, 1.4), (2.4, 1.5, 0.6, 2.9, 9, 1.4), (8.5, 2.6, 1.2, 8.4, 12, 1.4),     # from above
            (3.1, -1.6, 0.8, -9, -3.3, 1.2), (4.2, 1.7, 1.0, -9, -4.9, 1.2), (6.4, -2.9, 1.2, -10, -4.2, 1.3), (7.7, 3.1, 1.3, -10, -5.0, 1.3), (2.0, 2.6, 0.5, -9, -2.6, 1.2)):    # below
        if z0 > 0:      # ragged lower end
            for _ in range(5):
                w, h = r.uniform(0.15, 0.45) * width * KM, r.uniform(0.3, 1.3) * width * KM
                out.box((x * KM + r.uniform(-0.3, 0.3) * width * KM, y * KM + r.uniform(-0.3, 0.3) * width * KM, z0 * KM - h / 2 + 100), (w, w * r.uniform(0.6, 1.5), h), 0.05, clear=clear)
        grown(x * KM, y * KM, width * KM, z0 * KM, z1 * KM, clear)
    # The same towers again and again, each row further away, until they are threads in front of the planet
    far = random.Random(35)
    for first, last, start in ((-41.0, -22.0, 0), (63.0, 40.0, 0), (24.0, 29.0, 14)):      # left, right, and two threads in the middle
        for i in range(start, 16):
            away = 16.0 * 1.38 ** i
            turn = math.radians(first + (last - first) * (i - start) / (15 - start) + far.uniform(-1.6, 1.6))
            x, y, width = away * math.cos(turn), away * math.sin(turn), 1.5 * (away / 16.0) ** 0.37 * far.uniform(0.75, 1.2)
            seen = 0.72 * (0.34 / 0.72) ** (i / 15)                  # how much of it gets through the mist
            clear = away * KM / (FADE * -math.log(seen))
            z, top = -1.7 * away, 1.7 * away
            if far.random() < 0.25 and i < 7:                        # some hang from above, but no thread ends in the air
                z = far.uniform(0.1, 0.4) * away
            while z < top:
                h = far.uniform(0.12, 0.5) * away
                w, d = width * far.uniform(0.8, 1.15), width * far.uniform(0.8, 1.15)
                ox, oy = far.uniform(-0.1, 0.1) * width, far.uniform(-0.1, 0.1) * width
                out.box(((x + ox) * KM, (y + oy) * KM, (z + h / 2) * KM), (d * KM, w * KM, h * 1.01 * KM), 0.03, clear=clear)
                if i < 7:
                    side = far.choice((-1, 1))
                    out.box(((x + ox) * KM, (y + oy + side * 0.55 * w) * KM, (z + far.uniform(0.2, 0.8) * h) * KM), (0.6 * d * KM, 0.3 * w * KM, 0.3 * h * KM), 0.025, clear=clear)
                z += h
    # Where the light on the planet comes from: slits as long as continents, in a frame of their own
    lamp = random.Random(36)
    middle, (u, v) = plus(PLANET, scaled(SUNWARDS, 2.4 * RADIUS)), _sides(SUNWARDS)
    clear = 1.6 * 2.25 * RADIUS / FADE
    for i in range(-4, 5):
        length, shift = lamp.uniform(0.25, 0.62), lamp.uniform(-0.1, 0.1)
        if i != 2:                                              # one is dead
            out.box(plus(middle, scaled(u, 0.075 * i * RADIUS), scaled(v, shift * RADIUS)), (0.01 * RADIUS, 0.016 * RADIUS, length * RADIUS), 1.0 + lamp.uniform(0.5, 0.9), (SUNWARDS, u, v), clear)
        out.box(plus(middle, scaled(u, (0.075 * i + 0.037) * RADIUS), scaled(SUNWARDS, -0.02 * RADIUS)), (0.02 * RADIUS, 0.012 * RADIUS, lamp.uniform(0.7, 1.0) * RADIUS), 0.02, (SUNWARDS, u, v), clear)
    # Bridges from column to column, one of them broken off
    for a, b, size, clear in (((2.8, -3.2, -1.05), (4.4, -5.1, -1.05), 0.11, 1.35), ((3.0, 4.8, 1.55), (6.3, 7.0, 1.55), 0.15, 1.35), ((7.6, -5.2, 2.3), (10.4, -4.2, 2.3), 0.2, 1.4),
                              ((2.9, 4.6, -1.3), (2.7, 3.9, -1.3), 0.13, 2.86)):       # as dark as the tower it is part of
        a, b = scaled(a, KM), scaled(b, KM)
        along = unit(sub(b, a))
        out.box(mixed(a, b, 0.5), (math.dist(a, b), size * KM, size * 0.6 * KM), 0.05, (along, *_sides(along)), clear)
    return out


def own_wall(lights):
    """The wall that the window is in. Its parts grow with the distance and stick out further and further, or they would hide each other:
    from the balcony, everything flat in the plane of the wall is only a line."""
    out, r = Buffers(), random.Random(47)

    def pile(x1, y0, y1, z0, z1, shade):
        """A block that sticks out of the wall up to x1, with smaller ones on the sides that can be seen from the window."""
        dy, dz = y1 - y0, z1 - z0
        out.box((x1 / 2 - 1000, (y0 + y1) / 2, (z0 + z1) / 2), (x1 + 2000, dy, dz), shade)
        size = min(dy, dz, x1 * 1.5)
        for i in range(34):
            k = 1.0 if i < 9 else 0.35      # a few large ones, many small ones
            w, h, d = r.uniform(0.12, 0.5) * size * k, r.uniform(0.12, 0.6) * size * k, r.uniform(0.04, 0.16) * size * k
            x, y, z = r.uniform(0.35, 0.95) * x1, r.uniform(y0, y1), r.uniform(z0, z1)
            kind = r.random()
            if kind < 0.4:
                out.box((x1 + d / 2 - 5, y, z), (d, w, h), shade * r.uniform(0.6, 1.3))
            elif abs(y0 + y1) > abs(z0 + z1):       # beside us
                edge = y0 if y0 > 0 else y1
                out.box((x, edge - math.copysign(d / 2 - 5, y0 + y1), z), (w, d, h), shade * r.uniform(0.6, 1.3))
            else:                                   # above or below
                edge = z0 if z0 > 0 else z1
                out.box((x, y, edge - math.copysign(d / 2 - 5, z0 + z1)), (w, h, d), shade * r.uniform(0.6, 1.3))

    # The first one on the left has a balcony of its own, see build_giant_room.py. It has to be there
    x, y, _ = NEIGHBOR
    for x1, y1, wide, z0, z1 in ((x, y, 900, -1500, 1900), (x + 260, y - 60, 640, 560, 2300), (x + 150, y + 90, 700, -1900, -420), (330, y + 60, 300, 520, 1500)):
        out.box((x1 / 2 - 1000, y1 - wide / 2, (z0 + z1) / 2), (x1 + 2000, wide, z1 - z0), 0.13)
    # The wall itself, everywhere but behind the panels of build_giant_room.py
    far = 8 * KM
    for y0, y1, z0, z1 in ((-far, -3900, -far, far), (3900, far, -far, far), (-3900, 3900, -far, -3100), (-3900, 3900, 3700, far)):
        out.box((-3110, (y0 + y1) / 2, (z0 + z1) / 2), (6000, y1 - y0, z1 - z0), 0.13)
    # Beside the window: ribs that run far up and down
    for side in (-1, 1):
        y, k = 4300.0, 0
        while y < 7 * KM:
            width, out_by = y * r.uniform(0.14, 0.24), y * r.uniform(0.13, 0.20) * (0.75 if k % 3 == 1 else 1.0) + 300
            z = -y * r.uniform(2.2, 3.0)
            top = y * r.uniform(2.2, 3.0) if r.random() < 0.7 else y * r.uniform(0.35, 0.8)     # some end, some hang from above
            if r.random() < 0.3:
                z = -y * r.uniform(0.25, 0.6)
            while z < top:
                h = y * r.uniform(0.25, 0.8)
                w = width * r.uniform(0.8, 1.15)
                pile(out_by * r.uniform(0.72, 1.12), min(side * y, side * (y + w)), max(side * y, side * (y + w)), z, z + h * 1.01, 0.13)
                z += h
            for i in range(r.randint(1, 4)):        # rows of lights on the side that faces the window
                lights.add((out_by * (0.3 + r.uniform(0.05, 0.13) * i), side * (y - 0.004 * y), y * 0.11 * (k % 4 - 1.5)), max(9.0, y * 0.0011), 0.9, warm=k % 3 == 0)
            y *= r.uniform(1.36, 1.62)
            k += 1
    # Below: ledges, each sticks out further than the one above. Above: the same, but the masses hang
    for side in (-1, 1):
        z, k = 3400.0 if side > 0 else 2300.0, 0
        while z < 6 * KM:
            high, out_by = z * r.uniform(0.10, 0.20), z * r.uniform(0.13, 0.22) + 250
            y = -z * r.uniform(1.3, 2.0)
            while y < z * 1.6:
                w = z * r.uniform(0.3, 0.9)
                if r.random() < 0.86:
                    drop = z * r.uniform(0.02, 0.14) if side > 0 else 0.0
                    pile(out_by * r.uniform(0.6, 1.1), y, y + w * 1.01, min(side * z, side * (z + high)) - drop, max(side * z, side * (z + high)) - (0 if side > 0 else z * r.uniform(0, 0.05)), 0.13)
                    if r.random() < 0.5:
                        for i in range(r.randint(2, 6)):
                            lights.add((out_by * 0.9, y + w * (0.1 + 0.13 * i), side * z - 0.006 * side * z), max(9.0, z * 0.0011), 0.9, warm=k % 2 == 0)
                y += w
            z *= r.uniform(1.45, 1.8)
            k += 1
    return out


def sag(a, b, depth, n=14):
    return [plus(mixed(a, b, i / n), (0.0, 0.0, -depth * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def wall_hoses():
    """Thick hoses that pass below the balcony, close enough to touch with the eye, and can be followed along the wall until they are threads."""
    out = Buffers()
    for x, z, radius, seed in ((330, -330, 62, 1), (250, -520, 46, 2), (420, -640, 34, 3)):
        r = random.Random(seed)
        path, at = [], (x, 5200.0, z + 900.0)
        for y, dx, dz in ((1500, 0, 60), (-700, 0, -40), (-3600, 850, -160), (-8200, 2000, -700), (-15000, 3500, -1500), (-26000, 5900, -3300), (-44000, 9900, -5600)):
            to = (x + dx + r.uniform(-40, 40), float(y), z + dz + r.uniform(-60, 60))
            path += sag(at, to, 0.035 * math.dist(at, to))[1 if path else 0:]
            at = to
            out.box((to[0] / 2 - 100, to[1], to[2] - 0.55 * radius), (to[0] + 200 + 2.3 * radius, 26 + 0.004 * abs(y), 1.35 * radius), 0.10)
        out.tube(path, radius, 0.045, 12, 1.2)
    return out


def carrier():
    """A platform for whole buildings, 26 m wide, that travels up the wall of the giant room. Origin in the middle of its floor. People stand on none of it."""
    out, r = Buffers(), random.Random(83)
    out.box((0, 0, -60), (2000, 2600, 120), 0.17).box((0, 0, -230), (1500, 2100, 220), 0.10)
    for y in range(-1200, 1300, 400):                                       # ribs below
        out.box((0, y, -190), (1960, 60, 260), 0.14)
    for x, y in ((-900, -1200), (-900, 1200), (900, -1200), (900, 1200)):   # masts with a frame on top
        out.box((x, y, 700), (110, 110, 1400), 0.15)
    for z in (420, 1360):
        for y in (-1200, 1200):
            out.box((0, y, z), (1800, 70, 80), 0.13)
        out.box((900, 0, z), (70, 2400, 80), 0.13)
    out.box((-900, 0, 1360), (70, 2400, 80), 0.13).box((0, 0, 1480), (900, 1500, 160), 0.12)
    for _ in range(16):                                                     # what it carries: blocks for a wall somewhere
        w, d, h = r.uniform(160, 520), r.uniform(200, 620), r.uniform(80, 700)
        out.box((r.uniform(-650, 700), r.uniform(-900, 900), h / 2 + 2), (w, d, h), r.uniform(0.10, 0.21))
    for _ in range(26):                                                     # machines at its sides
        w, h = r.uniform(60, 240), r.uniform(50, 200)
        side = r.choice((-1, 1))
        if r.random() < 0.6:
            out.box((-1000 - 30, r.uniform(-1150, 1150), -r.uniform(40, 330)), (60 + 40 * r.random(), w, h), r.uniform(0.08, 0.18))
        else:
            out.box((r.uniform(-900, 900), side * 1330, -r.uniform(40, 330)), (w, 60 + 40 * r.random(), h), r.uniform(0.08, 0.18))
    for y in (-900, 900):                                                   # it hangs on the guides behind it
        out.box((1100, y, 100), (260, 300, 900), 0.12)
    for k in range(9):                                                      # rows of lamps along the edge and on the frame
        out.box((-1006, -1120 + 280 * k, -26), (14, 170, 18), 2.5, clear=2.0)
    for y in (-1130, 1130):
        for z in (300, 760, 1220):
            out.box((-962, y, z), (14, 30, 150), 2.2, clear=2.0)
    for x in (-600, 0, 600):
        out.box((x, 0, -345), (40, 1300, 14), 2.3, clear=2.0)
    return out


def guides():
    """Two girders from depth to height, on which the carrier travels. Origin like the carrier, at the height of the window."""
    out = Buffers()
    for y in (-900, 900):
        for i in range(24):
            z = -90000 + 7500 * i
            out.box((1290, y, z + 3750), (120, 190, 7500), 0.11)
            out.box((1420, y, z + 3750), (140, 90, 7500), 0.07)
        for z in range(-30000, 30000, 1500):
            out.box((1290, y, z), (150, 260, 90), 0.13)
    for z in range(-30000, 30000, 3000):
        out.box((1400, 0, z + 600), (70, 1700, 110), 0.09)
    return out


def scenery(put, heights):
    """Everything outside. `put(name, material, buffers, offset, frame)` receives each mesh, frame: the directions of its own axes."""
    lights = Lights()
    put('Harvester', 'giant', harvester(heights), PLANET, (SIDE_U, SIDE_V, AXIS))
    put('Lines', 'giant', lines(heights))
    put('Columns', 'giant', columns(lights))
    put('Wall', 'giant', own_wall(lights))
    put('Hoses', 'giant', wall_hoses())
    put('Carrier', 'giant', carrier())
    put('Guides', 'giant', guides())
    put('Lights', 'lights', lights)
    # Lamps that the player switches on, see build_giant_room.py. The far ones shine through more mist.
    for name, size, strength in (('Beacon', 2600, 1.5), ('Beacon_Far', 5200, 8.0)):
        one = Lights()
        one.add((0.0, 0.0, 0.0), size, strength, warm=True)
        put(name, 'lights', one)


# --- Materials ---------------------------------------------------------------

def number(value):
    if isinstance(value, (tuple, list)):
        return f'float3({", ".join(f"{v:.6f}" for v in value)})'
    return f'{value:.6f}'


# Shared by all materials here. The mist only depends on the direction, so everything that fades out ends in exactly this color.
MIST = '''
float GiantHash(int3 c)
{
    uint3 v = uint3(c) * 1664525u + 1013904223u;
    v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
    v ^= v >> 16u;
    v.x += v.y * v.z;
    return float(v.x & 0xffffffu) / 16777216.0;
}
// Smooth, from -1 to 1, one bump per unit
float GiantNoise(float3 p)
{
    float3 whole = floor(p);
    float3 f = p - whole;
    f = f * f * (3.0 - 2.0 * f);
    int3 c = int3(whole);
    float2 x00 = float2(GiantHash(c), GiantHash(c + int3(1, 0, 0)));
    float2 x10 = float2(GiantHash(c + int3(0, 1, 0)), GiantHash(c + int3(1, 1, 0)));
    float2 x01 = float2(GiantHash(c + int3(0, 0, 1)), GiantHash(c + int3(1, 0, 1)));
    float2 x11 = float2(GiantHash(c + int3(0, 1, 1)), GiantHash(c + int3(1, 1, 1)));
    float4 a = lerp(float4(x00.x, x10.x, x01.x, x11.x), float4(x00.y, x10.y, x01.y, x11.y), f.x);
    float2 b = lerp(a.xz, a.yw, f.y);
    return 2.0 * lerp(b.x, b.y, f.z) - 1.0;
}
// Random shade per whole number. The border is `w` wide, the size of a pixel, so it does not flicker.
float GiantCells(float x, float w, int salt)
{
    float i = floor(x);
    return lerp(GiantHash(int3(int(i), salt, 3)), GiantHash(int3(int(i) + 1, salt, 3)), saturate((x - i - 1.0) / max(w, 0.0001) + 1.0));
}
float3 GiantMist(float3 d)
{
    float away = 1.0 - dot(d, PLANET_DIRECTION);
    float h = d.z - 0.03;
    float glow = (0.50 * exp(-away / 0.17) + 0.50 * exp(-away / 0.42)) * lerp(0.45, 1.0, exp(-h * h / 0.32));
    float3 q = d * float3(5.0, 5.0, 9.0);
    glow *= 1.0 + 0.10 * GiantNoise(q) + 0.07 * GiantNoise(q * 2.3 + float3(5.0, 0.0, 0.0));
    glow += 0.75 * exp(-(1.0 - dot(d, LAMP_DIRECTION)) / 0.035);
    return MIST_DARK + MIST_PALE * glow;
}
'''.replace('PLANET_DIRECTION', number(unit(PLANET))).replace('LAMP_DIRECTION', number(unit(plus(PLANET, scaled(unit(LIGHT), 2.4 * RADIUS))))).replace('MIST_DARK', number(DARK)).replace('MIST_PALE', number(PALE))

VIEW = '''
const float3 Away = Parameters.WorldPosition_CamRelative;
const float Dist = length(Away);
const float3 Dir = Away / Dist;
const float Pixel = 2.0 * Dist * ResolvedView.ViewSizeAndInvSize.z / ResolvedView.ViewToClip[0][0];     // size of a pixel over there, in cm
'''

# What is left of the air: a thin bright line along the edge of the old surface, 60 km high. It ends where the surface was taken away.
AIR = '''
float3 GiantAir(float3 d)
{
    float along = dot(d, PLANET_CENTER);
    float3 beside = d * along - PLANET_CENTER;
    float b = length(beside);
    beside /= b;
    float there = step(0.0, along) * (1.0 - smoothstep(0.10, 0.42, dot(beside, CUT_AXIS))) * (0.08 + smoothstep(-0.25, 0.65, dot(beside, SUNWARDS)));
    float h = max(b - 1.0, 0.0);
    return float3(0.17, 0.27, 0.40) * there * (0.75 * exp(-h / 0.006) + 0.25 * exp(-h / 0.022));
}
'''.replace('PLANET_CENTER', number(scaled(PLANET, 1 / RADIUS))).replace('CUT_AXIS', number(AXIS)).replace('SUNWARDS', number(SUNWARDS))
MIST += AIR

BACKGROUND = VIEW + '''
return GiantMist(Dir) + GiantAir(Dir) * PLANET_VISIBLE;
'''.replace('PLANET_VISIBLE', number(PLANET_CLEAR))

# `Data`: brightness and how far it can be seen. From 1 on it is a light.
STRUCTURE = VIEW + '''
float3 N = normalize(Normal);
float3 Color = Data.x * (FILL_COLOR * (0.6 + 0.4 * N.z) + SUN_COLOR * float3(0.55, 0.78, 1.05) * 0.10 * saturate(dot(N, SUNWARDS)));
// Panels in panels, from 1 m to 700 m. Each size fades out before it gets as small as a pixel, so there is always one that can just be seen.
float2 At = abs(N.x) > 0.7 ? Pos.yz : abs(N.y) > 0.7 ? Pos.xz : Pos.xy;
float Panel = 68750.0;
float Shade = 1.0, Busy = 1.0;
for (int k = 4; k >= 0; k--)
{
    float Seen = 1.0 - smoothstep(0.10, 0.30, Pixel / Panel);
    if (Seen > 0.0)
    {
        float2 q = At / Panel;
        float Width = Pixel / Panel;
        q.x += 0.37 * floor(q.y / 1.6);             // rows are shifted
        float2 Cell = float2(floor(q.x), floor(q.y / 1.6));
        float2 Edge = min(frac(float2(q.x, q.y / 1.6)), 1.0 - frac(float2(q.x, q.y / 1.6))) * float2(1.0, 1.6);
        float Seam = 1.0 - saturate((min(Edge.x, Edge.y) - 0.012) / max(Width, 0.02));
        float Tone = GiantHash(int3(int(Cell.x), int(Cell.y), k + 31));
        Shade *= 1.0 + Busy * Seen * (0.55 * (Tone - 0.5) - 0.38 * Seam + (Tone > 0.9 ? -0.6 : 0.0));
        if (GiantHash(int3(int(Cell.x), int(Cell.y), k + 57)) > 0.55) Busy *= 0.12;     // stays one large plate
    }
    Panel /= 5.0;
}
Color *= Shade;
if (Data.x > 1.0) Color = float3(0.62, 0.82, 1.0) * (Data.x - 1.0);
return lerp(GiantMist(Dir), Color, exp(-Dist / (FADE_LENGTH * max(Data.y, 0.05))));
'''.replace('FILL_COLOR', number(FILL)).replace('SUN_COLOR', number(SUN)).replace('SUNWARDS', number(SUNWARDS)).replace('FADE_LENGTH', number(FADE))


def wake_start():
    """The direction from the center of the planet to where WAKE_FROM meets it."""
    d, c = unit(WAKE_FROM), sub(PLANET, EYE)
    along = dot(d, c)
    far = along - math.sqrt(max((0.9 * RADIUS) ** 2 - (dot(c, c) - along * along), 0.0))
    return unit(sub(scaled(d, far), c))


# `Pos`: from the center of the planet. `Light`: from outside, openness. `Inner`: light of the core, 1 on the old surface.
GROUND = VIEW + '''
const float DEGREES = 57.29578;
float3 p = Pos / PLANET_RADIUS;
float r = length(p);
float3 n = p / r;
float px = Pixel / PLANET_RADIUS;
float deep = 1.0 - r;
float isStep = abs(dot(normalize(Normal), n));     // 1 on steps, 0 on cliffs

// Layers, seen in the cliffs
float3 color = lerp(float3(0.31, 0.28, 0.24), float3(0.225, 0.168, 0.135), smoothstep(0.03, 0.10, deep));
color = lerp(color, float3(0.15, 0.115, 0.105), smoothstep(0.12, 0.24, deep));
color = lerp(color, float3(0.115, 0.108, 0.118), smoothstep(0.27, 0.38, deep));
color = lerp(color, float3(0.10, 0.075, 0.066), smoothstep(0.42, 0.52, deep));
float wide = 0.75 + 0.5 * GiantCells(deep * 95.0, px * 95.0, 7);
float thin = lerp(0.80 + 0.4 * GiantCells(deep * 420.0, px * 420.0, 9), 1.0, smoothstep(0.3, 0.9, px * 420.0));
color *= lerp(wide * thin, 1.0, isStep);

// Strips and plots on the steps: what was harvested in one go
float along = dot(n, CUT_AXIS), side = max(sqrt(saturate(1.0 - along * along)), 0.05);
float theta = acos(clamp(along, -1.0, 1.0)) * DEGREES;
float phi = atan2(dot(n, CUT_V), dot(n, CUT_U)) * DEGREES + 360.0;
float wTheta = px * DEGREES / r, wPhi = wTheta / side;
int layer = int(floor(deep * 60.0 + 0.5));
float strip = GiantCells(phi / 6.25, wPhi / 6.25, 11 + layer);
float section = GiantCells(phi / 1.25 + 3.0 * strip, wPhi / 1.25, 13 + layer);
float track = GiantCells(theta / 0.2, wTheta / 0.2, 17);
float plot = GiantCells(phi / 0.36 + 5.0 * GiantCells(theta / 0.4, wTheta / 0.4, 5), wPhi / 0.36, 19 + int(floor(theta / 0.4)));
color *= lerp(1.0, (0.90 + 0.13 * strip + 0.07 * section) * (0.97 + 0.06 * track) * (0.94 + 0.12 * plot), isStep);
// Bare rock on the steps, stained at every size down to a few pixels
float3 rq = p * 11.0;
float stain = GiantNoise(rq);
float rock = 0.45 * stain + 0.30 * GiantNoise(rq * 2.7 + stain) + 0.22 * GiantNoise(rq * 7.3 + 1.7 * stain) + 0.16 * saturate(1.6 - px * 230.0) * GiantNoise(rq * 19.0) + 0.12 * saturate(1.6 - px * 600.0) * GiantNoise(rq * 47.0);
color *= 1.0 + lerp(0.25, 0.85, isStep) * rock;
color = lerp(color, dot(color, float3(0.3, 0.6, 0.1)) * float3(0.98, 1.0, 1.04), saturate(0.35 + 0.8 * GiantNoise(rq * 0.6 + 4.0)));
float line1 = lerp(0.94 + 0.12 * GiantCells(theta / 0.09, wTheta / 0.09, 23), 1.0, smoothstep(0.35, 0.9, wTheta / 0.09));
float line2 = lerp(0.97 + 0.06 * GiantCells(phi / 0.11 + 7.0 * plot, wPhi / 0.11, 29), 1.0, smoothstep(0.35, 0.9, wPhi / 0.11));
color *= lerp(1.0, line1 * line2, isStep);

// The old surface: what fell out of its clouds long ago
BRANCH if (Inner.y > 0.001)
{
    float3 q = n * float3(1.0, 1.0, 2.4);
    float a = GiantNoise(q * 2.3), b = GiantNoise(q * 2.9 + float3(5.1, 1.7, 3.3));
    q = q * 3.1 + float3(0.9 * a, 0.9 * b, 0.55 * (a - b));
    float c = GiantNoise(q * 2.6), e = GiantNoise(q * 6.1 + 0.6 * c);
    float streaks = 0.5 + 0.45 * GiantNoise(q) + 0.26 * c + 0.16 * e;
    float3 crust = lerp(float3(0.27, 0.215, 0.15), float3(0.50, 0.44, 0.345), smoothstep(0.15, 0.85, streaks));
    // Clouds, down to the size of a few pixels
    float3 w = q * 4.0 + 1.3 * float3(c, e, c - e);
    float cloud = 0.5 * GiantNoise(w) + 0.27 * GiantNoise(w * 2.7 + e) + 0.16 * GiantNoise(w * 7.1) + 0.10 * GiantNoise(w * 18.0) + 0.07 * saturate(1.5 - px * 260.0) * GiantNoise(w * 41.0);
    crust = lerp(crust, float3(0.60, 0.59, 0.57), 0.80 * smoothstep(0.02, 0.42, cloud + 0.22 * a));
    // Old mountain chains and broken ground under it, so that it is stone and not milk
    float chain = saturate(1.0 - 5.0 * abs(GiantNoise(q * 3.3 + 2.0 * e + 7.0))) * smoothstep(-0.1, 0.5, GiantNoise(n * 5.0 + 3.0));
    float broken = GiantNoise(p * 70.0) * 0.6 + saturate(1.6 - px * 330.0) * GiantNoise(p * 190.0) * 0.5 + saturate(1.6 - px * 800.0) * GiantNoise(p * 460.0) * 0.4;
    crust *= (0.92 + 0.24 * broken) * (1.0 - 0.42 * chain * (0.7 + 0.6 * broken)) * (0.86 + 0.30 * smoothstep(-0.6, 0.6, GiantNoise(n * 1.7 + 9.0)));
    color = lerp(color, crust, saturate(Inner.y));
}
color *= SUN_COLOR * Light.x + FILL_COLOR * Light.y * Light.y + CORE_COLOR * 7.0 * Inner.x;

// The core: dark plates, a dim glow between them
BRANCH if (r < CORE_RADIUS + 0.012)
{
    float gap = exp(-abs(GiantNoise(p * 9.0) + 0.45 * GiantNoise(p * 23.0)) * 7.0);
    color += float3(0.30, 0.066, 0.013) * (0.06 + 0.8 * gap) * isStep;
}

// `Wake`: 0 before the last lever, 1 after it. The lights spread over the planet from one place, with a bright front.
float way = length(n - WAKE_START) + 0.05 * GiantNoise(n * 14.0);
float front = Wake * 1.6 - way;
float awake = Wake < 0.0005 ? 0.0 : smoothstep(0.0, 0.10, front);
float flash = Wake < 0.0005 || Wake > 0.9995 ? 0.0 : exp(-abs(front - 0.03) / 0.035);
color *= 1.0 + 1.2 * awake * step(r, CORE_RADIUS + 0.012);

// Lights in the dark, like cities seen from space: nets of lines and points, in clusters. The smallest are 12 km apart.
float night = (1.0 - smoothstep(0.01, 0.20, Light.x)) * (1.0 - saturate(Inner.y)) * step(CORE_RADIUS + 0.012, r);
BRANCH if (night > 0.01)
{
    float where = GiantNoise(p * 9.0 + 2.0) + 0.55 * GiantNoise(p * 31.0);
    float cluster = smoothstep(0.0, 0.85, where + 0.10);
    float lines1 = saturate(1.0 - 4.5 * abs(GiantNoise(p * 85.0))), lines2 = saturate(1.0 - 3.6 * abs(GiantNoise(p * 190.0 + 5.0)));
    float3 q = p * 480.0;
    float3 f = frac(q) - 0.5;
    float h = GiantHash(int3(floor(q)));
    float point1 = step(0.80, h) * pow(saturate(1.0 - 3.4 * dot(f, f)), 3.0) * saturate(1.7 - px * 480.0);
    float shine = cluster * (0.16 * lines1 * lines1 * lines1 + 0.11 * lines2 * lines2 * lines2 + 0.9 * point1) + 0.10 * point1 * step(0.95, h);
    color += lerp(float3(1.0, 0.56, 0.22), float3(0.62, 0.80, 1.0), smoothstep(0.30, 0.60, GiantNoise(p * 6.0 + 9.0))) * shine * night * 0.62 * (0.30 + 1.15 * awake + 2.2 * flash);
}

// What wakes up on the harvested ground: a net along the borders of the strips, and something bright that travels on it
BRANCH if (awake + flash > 0.002 && deep > 0.003 && Inner.y < 0.99)
{
    float2 at = float2(phi / 6.25, theta / 3.6);
    float2 off = abs(frac(at + 0.5) - 0.5) * float2(6.25 * side, 3.6) / DEGREES * r;
    float lw = max(1.1 * px, 0.0010);
    float there1 = step(0.30, GiantHash(int3(int(floor(at.x + 0.5)), int(floor(at.y)), 71)));
    float there2 = step(0.55, GiantHash(int3(int(floor(at.x)), int(floor(at.y + 0.5)), 73)));
    float soft = min(1.0, 0.0010 / max(px, 0.00001));
    float h1 = GiantHash(int3(int(floor(at.x + 0.5)), 5, 75));
    float t = ResolvedView.GameTime;
    float run = pow(saturate(1.0 - 9.0 * abs(frac(theta / 26.0 - 0.035 * t * (h1 > 0.5 ? 1.0 : -1.0) + h1) - 0.5)), 2.0);
    float net = there1 * (1.0 - smoothstep(0.25 * lw, lw, off.x)) * (0.30 + 1.9 * run) + there2 * 0.26 * (1.0 - smoothstep(0.25 * lw, lw, off.y));
    float knots = there1 * there2 * saturate(1.0 - dot(off, off) / (9.0 * lw * lw));
    color += float3(1.0, 0.66, 0.32) * (net + 1.1 * knots * knots) * lerp(0.35, 1.0, isStep) * lerp(1.0, soft, 0.6) * (awake + 1.5 * flash) * (1.0 - saturate(Inner.y));
    color += float3(1.0, 0.68, 0.36) * 0.16 * flash;
}

// Mist in front of it: more towards the bottom, in slow thin banks. The outline of the old surface is soft, it still has some air.
float edge = 1.0 - saturate(-dot(n, Dir));
float3 drift = Dir + float3(0.0, 0.0015 * ResolvedView.GameTime, 0.0);
float banks = GiantNoise(drift * float3(3.0, 7.0, 40.0)) + 0.5 * GiantNoise(drift * float3(9.0, 17.0, 95.0));
float edge5 = edge * edge * edge * edge * edge;
float clear = PLANET_VISIBLE * (1.0 - 0.35 * edge5) * lerp(0.06, 1.0, smoothstep(-0.62, -0.02, Dir.z + 0.10))
    * (1.0 - 0.35 * smoothstep(0.0, 1.0, banks + 0.25) * smoothstep(0.0, 1.0, (0.05 - Dir.z) / 0.40));
return lerp(GiantMist(Dir), color, clear) + GiantAir(Dir) * edge5 * edge * edge * saturate(Inner.y * 2.0) * clear;
'''
for _key, _value in (('PLANET_RADIUS', RADIUS), ('CUT_AXIS', AXIS), ('CUT_U', SIDE_U), ('CUT_V', SIDE_V), ('SUN_COLOR', SUN), ('FILL_COLOR', FILL),
                     ('CORE_COLOR', CORE_LIGHT), ('CORE_RADIUS', LAYERS[CORE]), ('PLANET_VISIBLE', PLANET_CLEAR), ('WAKE_START', wake_start())):
    GROUND = GROUND.replace(_key, number(_value))

# Every light is a quad around a point. It turns to the eye and never gets smaller than some pixels, only dimmer. Otherwise it would flicker.
LIGHT_MOVE = '''
float3 View = World - ResolvedView.TranslatedWorldCameraOrigin;
float Dist = max(length(View), 1.0);
View /= Dist;
float Size = max(Data.x, 3.2 * Dist * ResolvedView.ViewSizeAndInvSize.z / ResolvedView.ViewToClip[0][0]);
Fade = Data.x * Data.x / (Size * Size) * exp(-Dist / (1.6 * FADE_LENGTH)) * abs(Data.y);
Warm = Data.y < 0.0 ? 1.0 : 0.0;
float3 Right = cross(float3(0.0, 0.0, 1.0), View);
Right = dot(Right, Right) > 0.000001 ? normalize(Right) : float3(0.0, 1.0, 0.0);
float3 Up = cross(View, Right);
return (Right * Corner.x + Up * Corner.y) * Size;
'''.replace('FADE_LENGTH', number(FADE))
LIGHT_LOOK = '''
float R = saturate(1.0 - dot(Corner, Corner));
return lerp(float3(0.62, 0.82, 1.0), float3(1.0, 0.62, 0.30), Warm) * Fade * R * R;
'''

# A display that still works. Lines of light on the side that faces -X, nothing that could be read. `Kind`: 0 the planet and its harvester, 1 bars, 2 a curve.
DISPLAY = '''
float2 p = Pos.yz / float2(27.0, 17.0);      // half the size of the screen
float2 cm = Pos.yz;
float w = max(0.7 * (fwidth(cm.x) + fwidth(cm.y)), 0.02);
float t = ResolvedView.GameTime;
float glow = 0.0;
if (Kind < 0.5)
{
    float r = length(cm + float2(7.0, 0.0)), a = atan2(cm.y, cm.x + 7.0);
    glow = 0.9 * saturate(1.0 - (abs(r - 10.5) - 0.18) / w) * step(0.9, abs(a - 0.6));
    for (int i = 1; i < 5; i++) glow += 0.5 * saturate(1.0 - (abs(r - 10.5 + 1.7 * i) - 0.1) / w) * step(abs(a - 0.6), 0.9 - 0.1 * i);
    float turn = frac((a - 0.02 * t) / 6.2832) * 6.2832;
    glow += 0.8 * saturate(1.0 - (abs(r - 13.2) - 0.25) / w) * step(turn, 1.7);
    float row = floor((cm.y + 14.0) / 2.6);
    float along = cm.x - 9.0;
    float reach = 3.0 + 11.0 * GiantHash(int3(int(row), 4, 1));
    glow += 0.5 * step(0.0, along) * step(along, reach) * saturate(1.0 - (abs(frac((cm.y + 14.0) / 2.6) - 0.5) * 2.6 - 0.45) / w) * step(abs(cm.y), 13.0);
}
else if (Kind < 1.5)
{
    float column = floor((cm.x + 24.0) / 3.0);
    float high = 4.0 + 20.0 * GiantHash(int3(int(column), int(floor(t * 0.15 + 9.0 * GiantHash(int3(int(column), 2, 2)))), 6));
    glow = 0.6 * step(abs(cm.x), 24.0) * step(cm.y + 13.0, high) * step(0.0, cm.y + 13.0) * saturate(1.0 - (abs(frac((cm.x + 24.0) / 3.0) - 0.5) * 3.0 - 1.0) / w);
    glow += 0.35 * saturate(1.0 - (abs(cm.y + 13.4) - 0.12) / w);
}
else
{
    float x = cm.x * 0.16 - 0.25 * t;
    float curve = 4.0 * sin(x) + 2.6 * sin(2.3 * x + 1.0) + 1.2 * sin(5.1 * x);
    float slope = 0.16 * (4.0 * cos(x) + 6.0 * cos(2.3 * x + 1.0) + 6.1 * cos(5.1 * x));
    glow = 0.9 * saturate(1.0 - (abs(cm.y - curve) / sqrt(1.0 + slope * slope) - 0.16) / w);
    glow += 0.12 * saturate(1.0 - (abs(frac(cm.y / 5.0 + 0.5) - 0.5) * 5.0 - 0.06) / w);
}
float edge = saturate(8.0 * (1.0 - abs(p.x))) * saturate(8.0 * (1.0 - abs(p.y)));
float unsteady = 0.93 + 0.07 * sin(t * 2.1 + 40.0 * Kind) * sin(t * 13.7);
return float3(1.0, 0.56, 0.20) * (0.012 + 0.85 * glow * edge) * unsteady;
'''


def finished(mat, result, name):
    if not mel.connect_material_property(result, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f'{name}: the color was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


def unlit(name, code, uvs=(), normal=False, position=False, kind='', **props):
    """Glows with whatever `code` returns. `uvs`: names for the UV channels. `kind`: name of a number that every actor sets for itself, 0 if it doesn't."""
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, **props)
    inputs = {key: (node(unreal.MaterialExpressionTextureCoordinate, -1000, 100 * i, coordinate_index=i), '') for i, key in enumerate(uvs)}
    if normal:
        inputs['Normal'] = node(unreal.MaterialExpressionVertexNormalWS, -1000, 300), ''
    if position:
        passed = node(unreal.MaterialExpressionVertexInterpolator, -1000, 400)
        if not mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1200, 400), '', passed, ''):
            raise RuntimeError(f'{name}: the position was not connected')
        inputs['Pos'] = passed, ''
    if kind:
        inputs[kind] = node(unreal.MaterialExpressionScalarParameter, -1000, 500, parameter_name=kind, default_value=0.0,
                              use_custom_primitive_data=True, primitive_data_index=0), ''
    return finished(mat, custom(node, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, (), MIST, **inputs), name)


def light_material(name):
    mat, node = new_material(
        name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=True,
        # The only translucency pass that is drawn with MSAA
        translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF, use_translucency_vertex_fog=False, used_with_instanced_static_meshes=True)
    kinds = unreal.CustomMaterialOutputType

    def uv(index, y):
        return node(unreal.MaterialExpressionTextureCoordinate, -1200, y, coordinate_index=index), ''

    outputs = []
    for key in ('Fade', 'Warm'):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', kinds.CMOT_FLOAT1)
        outputs.append(output)
    moved = custom(node, LIGHT_MOVE, kinds.CMOT_FLOAT3, outputs,
                   World=(node(unreal.MaterialExpressionWorldPosition, -1200, 0, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS), ''),
                   Corner=uv(0, 200), Data=uv(1, 300))
    if not mel.connect_material_property(moved, '', unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
        raise RuntimeError(f'{name}: the movement was not connected')
    inputs = {'Corner': uv(0, 600)}
    for i, key in enumerate(('Fade', 'Warm')):
        passed = node(unreal.MaterialExpressionVertexInterpolator, -600, 700 + 100 * i)
        if not mel.connect_material_expressions(moved, key, passed, ''):
            raise RuntimeError(f'{name}: {key} was not connected')
        inputs[key] = passed, ''
    return finished(mat, custom(node, LIGHT_LOOK, kinds.CMOT_FLOAT3, **inputs), name)


# --- The room for people ------------------------------------------------------
# Shapes for the control center. The one who works there stands or sits at -X and looks along +X, out of the window.

def console():
    """Desk, 180 cm wide and 78 cm high, with a sloped panel. Origin on the floor below its front edge."""
    r, s = random.Random(3), Shape()
    s.box(38, 0, 74, 76, 180, 6, bevel=1.0)
    for y in (-84, 84):
        s.box(42, y, 35.5, 60, 6, 71, bevel=0.8)
    s.box(66, 0, 40, 6, 162, 62)
    s.box(63, 0, 83, 30, 172, 5, pitch=28, bevel=0.8)                      # sloped panel
    c, d = math.cos(math.radians(28)), math.sin(math.radians(28))
    for y in range(-76, 80, 8):                                            # switches in groups
        for along in (-9, -2, 5):
            if r.random() < 0.62:
                h = r.choice((1.2, 1.2, 2.4))
                x, z = 63 + along * c - (2.5 + h / 2) * d, 83 + along * d + (2.5 + h / 2) * c
                s.box(x, y + r.uniform(-1, 1), z, r.choice((2.0, 3.2)), r.choice((2.0, 3.2, 5.0)), h, pitch=28, size=1.6)
    for y in (-40, 6, 52):
        s.box(20, y, 77.6, 22, 34, 1.2, bevel=0.4)
    s.path([(70, 30, 60), (76, 34, 40), (74, 40, 14), (84, 44, 3), (120, 52, 2)], 1.6, 7).path([(70, 22, 62), (78, 20, 38), (76, 16, 12), (90, 10, 3), (120, 4, 2)], 2.2, 7)
    return s, Shape().box(40, 0, 38.5, 78, 180, 77)


def monitor():
    """Case for a screen of 54 x 34 cm, which is its own mesh in front of it at x = -1. Origin in the middle of the screen."""
    s = Shape().box(9, 0, 0, 14, 60, 40, bevel=1.2).box(20, 0, 0, 14, 42, 28, bevel=2.0)
    for y in (-28.5, 28.5):
        s.box(0, y, 0, 5, 3, 40, bevel=0.5)
    for z in (-18.5, 18.5):
        s.box(0, 0, z, 5, 54, 3, bevel=0.5)
    return s.box(20, 0, -32, 7, 9, 34)                                     # stands on the desk, behind the sloped panel


def cabinet():
    """90 x 55 x 205 cm, stands with its back to a wall, doors at -X. Origin on the floor below its front."""
    r, s = random.Random(9), Shape()
    s.box(27.5, 0, 104, 55, 90, 202, bevel=1.2).box(29, 0, 2, 50, 84, 4)
    for y in (-22.5, 22.5):
        s.box(-1.2, y, 126, 2.4, 42, 150, bevel=0.6)
        s.box(-3.2, y - math.copysign(16, y), 122, 2.6, 2.2, 16)
        for z in range(60, 92, 5):
            s.box(-3.0, y, z, 1.6, 32, 2.2, pitch=20, size=1.6)
    s.box(-1.2, 0, 29, 2.4, 87, 34, bevel=0.6)
    for _ in range(5):
        s.box(-2.8, r.uniform(-34, 34), r.uniform(170, 192), 1.2, r.uniform(3, 9), 3)
    return s, Shape().box(26, 0, 102.5, 58, 90, 205)


# --- Build --------------------------------------------------------------------

class Solid:
    """Hands finished buffers to static_mesh()."""

    def __init__(self, buffers):
        self.buffers = buffers

    def separate(self):
        return []

    def mesh(self, error=0.0, meters=False):
        m, b = unreal.new_object(unreal.DynamicMesh), self.buffers
        append_buffers(m, b.vertices, b.normals, b.triangles, b.a, b.b)
        return m


def build():
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    materials = {
        'planet': unlit('M_Giant_Planet', GROUND, ('Light', 'Inner'), normal=True, position=True, kind='Wake'),
        'giant': unlit('M_Giant', STRUCTURE, ('Data',), normal=True, position=True),
        'lights': light_material('M_Giant_Lights'),
    }
    unlit('M_Giant_Mist', BACKGROUND, two_sided=True)
    display = unlit('M_Giant_Display', DISPLAY, position=True, kind='Kind', used_with_instanced_static_meshes=True)
    meshes = {}

    def put(name, mat, buffers, offset=None, frame=None):
        if isinstance(buffers, Lights):
            buffers = buffers.mesh()
        mesh = meshes[f'SM_Giant_{name}'] = static_mesh(f'SM_Giant_{name}', Solid(buffers), materials[mat], lods=False)
        # The UV channels hold numbers. They need all their digits and must not be replaced. None of this belongs into the distance map.
        settings = sms.get_lod_build_settings(mesh, 0)
        for key, value in (('distance_field_resolution_scale', 0.0), ('bGenerateLightmapUVs', False), ('bUseFullPrecisionUVs', True)):
            settings.set_editor_property(key, value)
        sms.set_lod_build_settings(mesh, 0, settings)
        lib.save_loaded_asset(mesh)
        if sms.get_num_uv_channels(mesh, 0) < 2:
            raise RuntimeError(f'SM_Giant_{name} lost its numbers')

    ground, heights = planet()
    put('Planet', 'planet', ground)
    scenery(put, heights)

    metal, cable = existing('M_Metal'), existing('M_Cable')
    for name, (shape, hull) in (('SM_Giant_Console', console()), ('SM_Giant_Cabinet', cabinet())):
        meshes[name] = static_mesh(name, shape, metal, hull, lod_scale=1.0)
    meshes['SM_Giant_Monitor'] = static_mesh('SM_Giant_Monitor', monitor(), metal, lod_scale=1.0)
    for name, mat in (('SM_Giant_Screen', display), ('SM_Giant_Screen_Dead', existing('M_Lamp_Dead'))):
        meshes[name] = static_mesh(name, Shape().box(0.5, 0, 0, 1, 54, 34), mat, lods=False)
    return report(meshes)


if __name__ != 'build_kit_giant':       # build_giant_room.py imports this file for its numbers
    RESULT = build()
