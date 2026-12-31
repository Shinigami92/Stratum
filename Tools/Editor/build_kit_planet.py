"""Builds the planet in front of the place `blinds`, everything around it and all of its materials, in /Game/Stratum/Greybox and Textures. Safe to run again.
Needs a GPU for the two textures. place_blinds.py imports this file for the numbers and puts everything where it belongs.

    Tools/run_scripts.sh build_kit_planet                           everything
    Tools/run_scripts.sh build_kit_planet -Only=materials           textures and materials, for tuning
    Tools/run_scripts.sh build_kit_planet -Only=materials+ground    and the mesh of the planet, but nothing else that stands around it

The planet has its real size: 12,100 km across, its surface 500 km away, so it fills 135 degrees of the view. One can see only a cap of 22 degrees around the
closest point, and a pixel of the headset covers about 400 m there. Points on it are (u, v): km from the middle of the work, to the right and up as seen from the place.

How something so far away can be drawn: the backdrop of the map stands 19 km in front of the place. So every mesh here stands at its true place with its true size, and
the vertex shader pulls it towards the eye (NEAR). Every eye does that for itself, so the picture is exactly that of the true distance, in stereo and when the
player walks, and only the depth is a different one. The order stays the same, so everything hides what it has to hide.
- The box around such a mesh is not where it is drawn. Each actor needs a bounds_scale that takes the camera inside, or it disappears behind walls and other parts.
- `Folded` (custom primitive data 1): 1 folds the mesh away. It becomes 0 when the blinds open. The veil behind the blinds does the opposite.
- Light and mist are worked out in the materials (MIST), so the places that look at the planet need a mood without fog.
"""
import array
import heapq
import importlib
import math
import os
import random
import re
import struct
import sys
import zlib

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import build_kit_giant as giant
import build_textures
importlib.reload(giant)     # an open editor would keep the old version
from build_kit_giant import Buffers, Solid, between, chance, mixed, noise, number, plus, scaled, smooth
from kit_lib import append_buffers, cross, custom, dot, existing, lib, mel, new_material, report, static_mesh, sub, unit

# --- Numbers to tune -------------------------------------------------------------------------------------------------

TEXTURES = '/Game/Stratum/Textures'
KM = 100000.0
RADIUS = 6050.0                         # km from here on. As large as Venus
ALTITUDE = 500.0                        # from the place to the closest point of the old surface
EYE = (6950.0, 2600.0, 665.0)           # cm, in the coordinates of the place: the balcony with Lever_Towers. The picture is composed from here
TOWARDS = (20.0, -48.0)                 # yaw and pitch of the direction to the middle of the planet. The round edge is 67.5 degrees away from it: 19.5 degrees above the horizon,
                                        # so whoever looks straight ahead has it in the upper third of the view
EDGE = math.degrees(math.asin(RADIUS / (RADIUS + ALTITUDE)))

SLIDE = 300.0                           # km by which everything on the ground lies further up than the closest point: the pit reaches from below the feet almost to the edge
LAMP = (-40.0, 26.0, 860.0)            # yaw, pitch and km: the lamp field from which the light on the planet comes

# --- For tuning: only the materials read these. `Tools/run_scripts.sh build_kit_planet -Only=materials` takes them over in about a minute
SUN = (0.335, 0.303, 0.246)             # color and strength of the light on the ground: tired, only a little warm
FILL = (0.020, 0.026, 0.035)            # what the mist gives back to dark places
COUNTER_LIGHT = (0.028, 0.040, 0.058)   # weak cold light from the other side, gives the shadows a shape
RELIEF = 0.46                           # how strongly mountains and craters stand out
DUST, SOIL, SALT = (0.075, 0.056, 0.046), (0.310, 0.246, 0.188), (0.560, 0.505, 0.420)      # the old surface from dark to pale
BENCHES = 0.40                          # how different the depths of the cut are from each other, 0 to 1
CLIFF_CALM = 30                         # how often the pieces of a cliff take over direction and light from their neighbours.
FOOT_LIGHT = 0.10                       # glow of the work at the foot of every cliff
LIGHTS_WARM, LIGHTS_COLD = 1.5, 2.2
MIST_THICK = 0.0076                     # 0.0098: at the closest point 37 % of the ground are mist, 0.0076: 30 %
MIST_DARK = (0.0022, 0.0029, 0.0041)    # color of the mist, which is also the sky behind the round edge
MIST_PALE = (0.0135, 0.0148, 0.0162)    # added in a band around the horizon
MIST_WARM = (0.115, 0.088, 0.054)       # added around the lamp field
HAZE = (0.070, 0.079, 0.088)            # the mist over the ground where the lamp shines on it. It keeps the shadows of the planet far paler than the towers
HAZE_DEEP = 1500.0                      # km below the old surface that take 63 % of the view, on top of the way through the air
AIR = (0.150, 0.154, 0.146)             # the bright line on the round edge

SHRINK = 145.0                          # the planet is drawn this many times closer and smaller
FAR_WALL = 18.5                         # km, where the mist behind everything is drawn


def direction(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)


DOWN = direction(*TOWARDS)                                      # to the middle of the planet
RIGHT = direction(TOWARDS[0] + 90, 0.0)
UP = direction(TOWARDS[0], TOWARDS[1] + 90)
CENTER = scaled(DOWN, RADIUS + ALTITUDE)                        # km, from EYE
LAMP_AT = scaled(direction(*LAMP[:2]), LAMP[2])                 # km, from EYE


_g = SLIDE / RADIUS
ORIGIN = plus(scaled(DOWN, -math.cos(_g)), scaled(UP, math.sin(_g)))        # from the middle of the planet to (u, v) = (0, 0)
FORWARD = plus(scaled(DOWN, math.sin(_g)), scaled(UP, math.cos(_g)))        # where v grows there


def normal(u, v):
    """The direction away from the middle of the planet at a point of its surface."""
    way = math.hypot(u, v)
    if way < 1e-9:
        return ORIGIN
    g = way / RADIUS
    s = math.sin(g) / way
    return plus(scaled(ORIGIN, math.cos(g)), scaled(RIGHT, u * s), scaled(FORWARD, v * s))


def away(u, v):
    """km on the ground from the point that is closest to the place"""
    return math.hypot(u, v + SLIDE)


def ground(u, v, high=0.0):
    """km from EYE. `high`: above the old surface."""
    return plus(CENTER, scaled(normal(u, v), RADIUS + high))


def flat(p):
    """The opposite, `p` in km from the middle of the planet: (u, v, height above the old surface)"""
    x, y, z = dot(p, RIGHT), dot(p, FORWARD), dot(p, ORIGIN)
    way = math.sqrt(x * x + y * y)
    k = math.atan2(way, z) * RADIUS / way if way > 1e-6 else 1.0
    return x * k, y * k, math.sqrt(x * x + y * y + z * z) - RADIUS


def towards(yaw, pitch):
    """(u, v) of what one sees in this direction, None beside the planet."""
    d = direction(yaw, pitch)
    along = dot(d, CENTER)
    root = along * along - (dot(CENTER, CENTER) - RADIUS * RADIUS)
    if root < 0 or along < 0:
        return None
    return flat(sub(scaled(d, along - math.sqrt(root)), CENTER))[:2]


# --- What has been taken away ----------------------------------------------------------------------------------------
# Every pit is a polygon that gets smaller from bench to bench, like an open mine. `level` says how many layers are gone at a point, as a number without steps.

DEPTHS = [0.0, 5.0, 24.0, 62.0, 80.0, 138.0, 170.0, 248.0, 272.0, 345.0]     # km below the old surface, for every layer. Few and uneven: many equal ones look like cut wood
CRUST = 1
LAST = len(DEPTHS) - 1

# Outline (u, v), then how many km the edge moves in from layer to layer (mean), how deep it goes at most (layers below the crust), seed
PITS = (
    (((-168, 128), (-108, 292), (60, 402), (262, 372), (420, 470), (640, 392), (820, 180), (792, -88), (640, -330), (420, -560), (120, -700), (-110, -520), (-196, -236), (-150, -60)), 40.0, 5, 3),
    (((300, 300), (520, 352), (700, 150), (668, -40), (430, -120), (270, 60)), 23.0, 8, 4),                                # its deepest part, off the middle
    (((-90, -420), (60, -330), (230, -420), (250, -640), (30, -760), (-120, -650)), 34.0, 4, 5),
    (((1040, 1420), (1330, 1770), (1750, 1720), (2080, 1330), (2060, 880), (1690, 700), (1290, 880)), 66.0, 6, 6),         # the bite in the round edge, seen in profile
    (((-560, -960), (-300, -820), (-40, -960), (-90, -1300), (-420, -1420), (-640, -1200)), 44.0, 4, 7),
)
# Cuts from the large pit into the old surface: points, half the width where it begins, how deep there (layers), seed. They follow the rock: they bend, branch, get narrower and run out
CANYONS = (
    (((-20, 70), (-150, 110), (-330, 170), (-590, 330)), 17, 3.4, 1),
    (((70, 230), (20, 350), (-20, 560), (-110, 840)), 19, 3.6, 2),
    (((240, 230), (270, 420), (420, 760), (760, 1180), (1180, 1400)), 24, 4.4, 3),
    (((-40, -150), (-150, -135), (-300, -110), (-440, -190)), 12, 2.8, 4),
    (((-30, -270), (-160, -320), (-400, -420), (-720, -470)), 15, 3.2, 5),
    (((660, 30), (800, 80), (1090, 180), (1440, 220), (1600, 700)), 21, 4.0, 6),
)
# What was left standing: middle, half sizes, turned by, the layer of its top. The first two keep the old surface on their heads
ISLANDS = (((58, 168), (46, 26), 24, 0), ((470, 250), (30, 48), -14, 0), ((228, -218), (62, 30), -38, 2), ((610, -160), (34, 52), 12, 3), ((-30, -250), (28, 44), 8, 1), ((370, 24), (22, 17), 40, 4))


def _ready(points):
    """Edges as (point, direction inwards). The outline runs clockwise in (u, v)."""
    out = []
    for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
        dx, dy = x1 - x0, y1 - y0
        k = math.hypot(dx, dy)
        out.append((x0, y0, dx / k, dy / k, k))
    return out


def _area(points):
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))


_pits = []
for _points, _step, _most, _seed in PITS:
    _points = _points if _area(_points) < 0 else _points[::-1]
    _r = random.Random(_seed)
    _widths = [_r.uniform(0.25, 0.7) if _i % 3 == 1 else _r.uniform(0.8, 2.0) for _i in range(LAST - CRUST)]              # wide and narrow benches in turn
    _k = _step / (sum(_widths) / len(_widths))
    _reach = [0.0]
    for _w in _widths:
        _reach.append(_reach[-1] + _w * _k)
    # Every side works at its own speed, and some work in two parts that are not in one line
    _sides = [(_r.uniform(0.62, 1.5), _r.uniform(0.25, 0.75), _r.choice((-26, -12, 0, 12, 22)), _r.uniform(-14, 14)) for _ in _points]
    _pits.append((_ready(list(_points)), _sides, _reach, min(_most, LAST - CRUST), min(p[0] for p in _points) - 60, max(p[0] for p in _points) + 60,
                  min(p[1] for p in _points) - 60, max(p[1] for p in _points) + 60))


def _canyon(points, half, most, seed):
    """Parts (x0, y0, x1, y1, length, half width and depth at both ends) of a cut and its branches, and the middle lines for the roads in it."""
    r, parts, lines = random.Random(seed), [], []

    def grow(line, wide0, deep0, wide1, deep1, branches):
        for _ in range(4 if branches else 3):                               # bends in bends
            new = [line[0]]
            for a, b in zip(line, line[1:]):
                d = math.dist(a, b)
                k = r.gauss(0, 0.12) if d > 14 else 0.0
                new += [((a[0] + b[0]) / 2 - (b[1] - a[1]) * k, (a[1] + b[1]) / 2 + (b[0] - a[0]) * k), b]
            line = new
        total = sum(math.dist(a, b) for a, b in zip(line, line[1:]))
        way, wobble = 0.0, [r.uniform(0.84, 1.18) for _ in range(len(line))]
        size = []
        for i, q in enumerate(line):
            t = way / total
            size.append((wide0 + (wide1 - wide0) * t ** 0.8) * wobble[i])
            size[-1] = size[-1], deep0 + (deep1 - deep0) * t ** 1.3
            way += math.dist(q, line[i + 1]) if i + 1 < len(line) else 0.0
        parts.extend((*a, *b, max(math.dist(a, b), 1e-6), wa, wb, da, db) for a, b, (wa, da), (wb, db) in zip(line, line[1:], size, size[1:]))
        lines.append(line)
        if branches:
            side = r.choice((-1, 1))
            for _ in range(max(2, round(total / 105))):
                i = r.randint(int(len(line) * 0.12), int(len(line) * 0.88))
                a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
                turn = math.atan2(b[1] - a[1], b[0] - a[0]) + side * math.radians(r.uniform(32, 74))
                long = total * r.uniform(0.10, 0.27)
                side = -side if r.random() < 0.7 else side                  # mostly in turn, like a river
                end = line[i][0] + math.cos(turn) * long, line[i][1] + math.sin(turn) * long
                grow([line[i], ((line[i][0] + end[0]) / 2 + r.gauss(0, 0.08) * long, (line[i][1] + end[1]) / 2 + r.gauss(0, 0.08) * long), end], size[i][0] * r.uniform(0.45, 0.75), size[i][1] * r.uniform(0.6, 0.9),
                     3.5, 0.9, branches - 1)

    grow([tuple(map(float, q)) for q in points], half, most, 5.0, 1.0, 2)
    return parts, lines


_canyons, CANYON_LINES = [], []
_cells = {}                                                                 # which parts are close to a place, or it would take forever
for _points, _half, _most, _seed in CANYONS:
    _parts, _lines = _canyon(_points, _half, _most, _seed)
    CANYON_LINES += _lines
    for _part in _parts:
        _canyons.append(_part)
        _x0, _y0, _x1, _y1, _, _wa, _wb, _, _ = _part
        _w = max(_wa, _wb) + 15.0
        for _i in range(math.floor((min(_x0, _x1) - _w) / 30), math.floor((max(_x0, _x1) + _w) / 30) + 1):
            for _j in range(math.floor((min(_y0, _y1) - _w) / 30), math.floor((max(_y0, _y1) + _w) / 30) + 1):
                _cells.setdefault((_i, _j), []).append(_part)


def _layers(reach, inside, most):
    """`inside`: km from the edge. The crust needs 6 km, then the benches of this pit follow."""
    if inside < 6.0:
        return inside / 6.0 * CRUST
    inside -= 6.0
    if inside >= reach[most]:
        return CRUST + most + min(0.95, (inside - reach[most]) / 60)
    low, high = 0, most
    while high - low > 1:
        m = (low + high) // 2
        if reach[m] <= inside:
            low = m
        else:
            high = m
    return CRUST + low + (inside - reach[low]) / (reach[high] - reach[low])


def level(u, v):
    """0 on the old surface, then the number of layers that are gone."""
    return max(0.0, raw_level(u, v))


def raw_level(u, v, fine=0.0):
    """The same, but it goes on below 0 outside of the work. Without that the edges between two points of the grid would be steps.
    `fine`: how much smaller teeth the edges have (km). Everything that is only placed with it needs none."""
    best = -3.0
    rough = None
    for edges, sides, reach, most, u0, u1, v0, v1 in _pits:
        if not (u0 < u < u1 and v0 < v < v1):
            continue
        if rough is None:
            rough = 15.0 * noise(u / 71, v / 71, 3.1) + 7.0 * noise(u / 24, v / 24, 1.7) + 2.0 * noise(u / 9, v / 9, 5.3)
            teeth = fine * noise(u / 4.4, v / 4.4, 6.2) if fine else 0.0
            rough += teeth
        inside = 1e9
        for (x, y, dx, dy, k), (pace, where, offset, shift) in zip(edges, sides):
            along = ((u - x) * dx + (v - y) * dy) / k
            off = (u - x) * dy - (v - y) * dx                    # positive inside
            # The second half of this side is ahead or behind. Its end is a steep slope of three cells, so the benches turn a corner there
            t = (along - where) * k / 9.0
            off += offset * (0.0 if t < 0 else 1.0 if t > 1 else t) - max(0.0, min(offset, 0.0))
            off = off * pace if off > 0 else off
            if off < inside:
                inside = off
                if inside < -30:
                    break
        # The crust breaks where it likes, and further in every bench has an edge of its own: some come together, some fall behind
        inside += rough * smooth(60.0, 0.0, inside)
        if inside > 6.0:
            deep = 0.045 * inside
            inside += smooth(6.0, 50.0, inside) * (17.0 * noise(u / 88, v / 88, deep) + 7.0 * noise(u / 31, v / 31, 1.7 * deep) + 2.2 * noise(u / 11, v / 11, 4.4) + teeth)
        f = _layers(reach, inside, most)
        if f > best:
            best = f
    near = _cells.get((math.floor(u / 30), math.floor(v / 30)))
    if near:
        broken = None
        for x0, y0, x1, y1, k, wa, wb, da, db in near:
            t = ((u - x0) * (x1 - x0) + (v - y0) * (y1 - y0)) / (k * k)
            t = 0.0 if t < 0 else 1.0 if t > 1 else t
            wide = wa + (wb - wa) * t
            inside = wide - math.hypot(u - x0 - (x1 - x0) * t, v - y0 - (y1 - y0) * t)
            if inside > -14.0:
                if broken is None:
                    broken = 3.6 * noise(u / 21, v / 21, 8.8) + 1.3 * noise(u / 9, v / 9, 2.8) + (0.7 * fine * noise(u / 4.1, v / 4.1, 7.6) if fine else 0.0)
                inside = min(1.0, 1.15 * (inside + broken * min(1.0, wide / 11.0)) / wide)
                # Wide shoulders, and a narrow deep part in the middle. It ends where it does not get through the crust any more
                f = (da + (db - da) * t) * (0.62 * inside + 0.38 * inside * inside if inside > 0 else inside)
                if f > best:
                    best = f
    if best > 0:
        for (x, y), (a, b), turned, top in ISLANDS:
            du, dv = u - x, v - y
            if abs(du) + abs(dv) > 190:
                continue
            c, s = math.cos(math.radians(turned)), math.sin(math.radians(turned))
            p, q = abs(du * c + dv * s) - a, abs(-du * s + dv * c) - b
            out = max(p, q, 0.75 * (p + q) + 6.0) + 9.0 * noise(u / 36, v / 36, 4.4) + 3.5 * noise(u / 12, v / 12, 6.1) + (fine * noise(u / 4.7, v / 4.7, 1.4) if fine else 0.0)
            best = min(best, top + 0.3 + max(0.0, out) * 0.105)
    return min(best, LAST + 0.95)


def _slides(u, v):
    """0 where a step is an upright cliff, 1 where it came down and is only a slope of rubble"""
    return smooth(-0.22, 0.30, noise(u / 47, v / 47, 12.3) + 0.5 * noise(u / 15, v / 15, 3.9))


def _height(u, v, k, t):
    """km below the old surface in the part `t` (0 to 1) of layer `k`: at 0 ends the cliff above it, then comes rubble, then the bench."""
    if k <= 0:
        return 0.0
    top, low = DEPTHS[k - 1], DEPTHS[k]
    slide = _slides(u, v)
    foot = top + (0.72 - 0.66 * slide) * (low - top)
    down = foot + (low - foot) * smooth(0.0, 0.34 + 0.42 * slide, t)
    return down + min(1.0, 0.06 * low) * (2.6 * noise(u / 40, v / 40, 1.1) + 1.3 * noise(u / 13, v / 13, 2.7)) * (0.4 + slide)


def _above(u, v, k):
    """The same at the upper end of the cliff that leads down to layer `k`"""
    return _height(u, v, k - 1, 1.0)


TEETH = 2.0                             # km


def depth(u, v):
    f = max(0.0, raw_level(u, v, TEETH))
    k = min(int(f), LAST)
    return _height(u, v, k, min(f - k, 1.0))


# --- The way of the light -------------------------------------------------------------------------------------------
# Everything that wakes up has a time in seconds after Lever_Towers, which is also when Music_Planet begins. One number (`Wake`) runs from WAKE[0] to WAKE[1] for all of them.

WAKE = (1.5, 84.0)
THREAD_STARTS, FOOT, EDGE_AT, MEET = 12.4, 24.4, 70.4, 82.2     # the first notes, the light arrives on the ground, the largest moment, both fronts have met
FOOT_AT = (92, 40)                      # (u, v) where the thread from the towers touches the ground, on a step inside of the pit
FOOT_COLD = (1020, 1640)                # where the answer comes from: over the round edge, up on the right, where the light of the lamp field ends


def part_of(seconds):
    return (seconds - WAKE[0]) / (WAKE[1] - WAKE[0])


class Net:
    """Lines from one place to every point that needs light, over the shortest hops from point to point. That grows like roots. They rather go along a bench than across.
    `nodes`: [u, v, the node before, way in km]"""
    CELL = 40.0

    def __init__(self, root, points, hop):
        points = [root, *points]
        self.table = {}
        for i, (u, v) in enumerate(points):
            self.table.setdefault((int(u // self.CELL), int(v // self.CELL)), []).append(i)
        self.points = points
        levels = [level(*q) for q in points]
        best, before, way, done, order = {0: 0.0}, {0: -1}, {0: 0.0}, set(), []
        queue = [(0.0, 0)]
        while queue:
            cost, i = heapq.heappop(queue)
            if i in done:
                continue
            done.add(i)
            order.append(i)
            u, v = points[i]
            for j, d in self._around(u, v, hop * (1.0 + away(u, v) / 900.0)):
                if j not in done:
                    total = cost + d ** 1.6 * (1.0 + 0.55 * min(abs(int(levels[i]) - int(levels[j])), 3))
                    if total < best.get(j, 1e30):
                        best[j], before[j], way[j] = total, i, way[i] + d
                        heapq.heappush(queue, (total, j))
        self.nodes, self.load = {}, dict.fromkeys(order, 1)          # load: how many nodes hang on each one
        for i in order:
            self.nodes[i] = [*points[i], before[i], way[i]]
        for i in reversed(order):
            if before[i] >= 0:
                self.load[before[i]] += self.load[i]
        self.longest = max(way[i] for i in order)
        self.lost = len(points) - len(order)

    def _around(self, u, v, most):
        n = int(most // self.CELL) + 1
        cu, cv = int(u // self.CELL), int(v // self.CELL)
        for i in range(cu - n, cu + n + 1):
            for j in range(cv - n, cv + n + 1):
                for k in self.table.get((i, j), ()):
                    p = self.points[k]
                    d = math.hypot(p[0] - u, p[1] - v)
                    if 0 < d < most:
                        yield k, d

    def near(self, u, v, most=90.0):
        """(node, distance), -1 if there is none"""
        found = min(((d, k) for k, d in self._around(u, v, most) if k in self.nodes), default=(most, -1))
        return found[1], found[0]


def _targets(seed, count, box, wanted):
    r, found = random.Random(seed), []
    for _ in range(count):
        u, v = r.uniform(box[0], box[1]), r.uniform(box[2], box[3])
        if wanted(u, v, r):
            found.append((u, v))
    return found


def warm_net():
    def wanted(u, v, r):
        f = level(u, v)
        where = noise(u / 120, v / 120, 9.2) + 0.5 * noise(u / 45, v / 45, 2.2)      # it does not go everywhere alike
        return f > 1.3 and r.random() < (0.75 if away(u, v) < 1100 else 0.45) and where > -0.33
    points = _targets(31, 6000, (-200, 860, -740, 480), wanted)
    for line in CANYON_LINES:                               # along the cuts, that is how it gets out of the pit
        for a, b in zip(line[::2], line[2::2]):
            points.append(a)
    points += _targets(32, 5000, (-720, 2100, -540, 1800), lambda u, v, r: (u < -200 or v > 480 or u > 860) and level(u, v) > 1.3 and r.random() < 0.7)
    return Net(FOOT_AT, points, 34.0)


def cold_net():
    """Where the light of the lamp field ends. It is not in the pits: it comes over the old surface, from beyond the edge."""
    def wanted(u, v, r):
        return level(u, v) < 1 and away(u, v) < 2330 and u + 0.6 * v > 1080 and noise(u / 230, v / 230, 6.6) > -0.25 and r.random() < 0.6
    return Net(FOOT_COLD, _targets(33, 9000, (100, 2300, -900, 1800), wanted), 95.0)


def warm_time(way, longest):
    """Slow at the foot, then faster and faster, until it races along the cuts to the edge."""
    return FOOT + (EDGE_AT - FOOT) * (1 - math.exp(-way / 520.0)) / (1 - math.exp(-longest / 520.0))


def cold_time(way, longest):
    return EDGE_AT + 0.6 + (MEET - EDGE_AT) * (way / longest) ** 0.8


# --- The ground ------------------------------------------------------------------------------------------------------

class Relief:
    """The finished steps in a table, for shadows."""
    CELL = 4.0

    def __init__(self):
        self.u0, self.v0, self.nu, self.nv = -760.0, -1460.0, 730, 830
        self.table = [depth(self.u0 + (i + 0.5) * self.CELL, self.v0 + (j + 0.5) * self.CELL) for j in range(self.nv) for i in range(self.nu)]

    def at(self, u, v):
        i, j = int((u - self.u0) / self.CELL), int((v - self.v0) / self.CELL)
        return self.table[j * self.nu + i] if 0 <= i < self.nu and 0 <= j < self.nv else 0.0

    def free(self, p, n, towards_, most=900.0, off=1.6):
        """How much of the light from this direction gets to a point (km from the middle of the planet): 0 to 1, with a soft edge."""
        t, open_ = 3.0, 1.0
        x, y, z = p[0] + n[0] * off, p[1] + n[1] * off, p[2] + n[2] * off
        while t < most:
            u, v, h = flat((x + towards_[0] * t, y + towards_[1] * t, z + towards_[2] * t))
            if h > 1.0:
                return open_
            over = h + self.at(u, v)
            if over < 0:
                return 0.0
            open_ = min(open_, 0.25 + over / (0.045 * t + 0.5))
            t *= 1.28
        return open_


COUNTER = unit(plus(scaled(DOWN, -0.75), scaled(RIGHT, 0.72), scaled(UP, 0.42)))     # a weak cold light from the other side, or the shadows would have no shape


def planet_mesh(warm, cold, cell=0.72):
    """UV 0: (u, v) in 1000 km. 1: sun, openness. 2: light from the other side, km below the old surface. 3: when the warm lights get here, how many there are. 4: the same, cold.
    On everything but cliffs that is the light on a planet without holes. What the holes change is in a texture, see LIT: no triangle is as small as the edge of a shadow."""
    relief = Relief()
    out = Buffers()
    out.more = [[], [], []]
    lamp = sub(LAMP_AT, CENTER)

    def shade(p, n, off=1.6):
        to = sub(lamp, p)
        far = math.sqrt(dot(to, to))
        to = scaled(to, 1 / far)
        facing = dot(n, to)
        sun = 0.0
        if facing > 0:
            sun = facing * relief.free(p, n, to, off=off) * min(1.6, (900.0 / far) ** 1.1)
        side = max(0.0, 0.25 + 0.75 * dot(n, COUNTER))
        if dot(p, p) > (RADIUS - 2) ** 2:
            return sun, 1.0, side
        # What changes slowly is worked out once for every 7 km
        key = round(p[0] / 7), round(p[1] / 7), round(p[2] / 7), round(n[0] * 2.4), round(n[1] * 2.4), round(n[2] * 2.4)
        if key not in around:
            t1 = unit(cross(RIGHT, n))
            t2 = cross(n, t1)
            free = sum(relief.free(p, n, unit(plus(scaled(t1, math.cos(math.tau * i / 5)), scaled(t2, math.sin(math.tau * i / 5)), scaled(n, 0.55))), 260.0, off) for i in range(5)) / 5
            around[key] = free, 0.35 + 0.65 * relief.free(p, n, COUNTER, 400.0, off)
        free, behind = around[key]
        return sun, free, side * behind

    lit, around = {}, {}

    def lights(u, v):
        key = round(u / 3), round(v / 3)
        if key not in lit:
            found = []
            for net, time, most in ((warm, warm_time, 60.0), (cold, cold_time, 130.0)):
                k, d = net.near(u, v, most)
                if k < 0:
                    found.append((9.0, 0.0))
                else:
                    many = math.exp(-(d / (0.30 * most)) ** 1.3) * min(1.0, 0.45 + 0.16 * math.log2(net.load[k] + 1))
                    found.append((part_of(time(net.nodes[k][3], net.longest) + 0.045 * d), many))
            lit[key] = found
        return lit[key]

    def vertex(p, n, u, v, below, light):
        (at0, many0), (at1, many1) = lights(u, v)
        i = out.vertex(plus(CENTER, p), n, (u / 1000, v / 1000), light[:2])                # km, Layers makes cm out of it
        for channel, value in zip(out.more, ((light[2], below), (at0, many0), (at1, many1))):
            channel.append(value)
        return i

    treads, cliffs, beside, walls = {}, {}, {}, []

    def tread(q, f, k):
        key = round(q[0] * 50), round(q[1] * 50), k
        if key not in treads:
            n = normal(*q)
            below = _height(*q, k, min(f - k, 1.0))
            p = scaled(n, RADIUS - below)
            to = sub(lamp, p)
            far = math.sqrt(dot(to, to))
            sun = max(0.0, dot(n, to) / far) * min(1.6, (900.0 / far) ** 1.1)
            treads[key] = vertex(p, n, *q, below, (sun, 1.0, max(0.0, 0.25 + 0.75 * dot(n, COUNTER))))
        return treads[key]

    def riser(q0, q1, k, outside):
        """The cliff between layer k - 1 and k. `outside`: a point on its higher side."""
        d0, d1 = normal(*q0), normal(*q1)
        top0, top1, low0, low1 = _above(*q0, k), _above(*q1, k), _height(*q0, k, 0.0), _height(*q1, k, 0.0)
        n = cross(sub(d1, d0), mixed(d0, d1, 0.5))
        size = math.sqrt(dot(n, n))
        if size < 1e-9:
            return
        n = scaled(n, 1 / size)
        if dot(n, sub(normal(*outside), d0)) > 0:
            n = scaled(n, -1)
        if dot(n, plus(CENTER, scaled(d0, RADIUS - low0))) >= 0:
            return                                          # faces away from the place
        ends = [(round(q[0] * 50), round(q[1] * 50), k) for q in (q0, q1)]
        if ends[0] != ends[1]:
            beside.setdefault(ends[0], set()).add(ends[1])
            beside.setdefault(ends[1], set()).add(ends[0])
        corner = []
        for q, d, below, upper in ((q0, d0, top0, True), (q1, d1, top1, True), (q1, d1, low1, False), (q0, d0, low0, False)):
            p = scaled(d, RADIUS - below)
            corner.append(vertex(p, n, *q, below, (0.0, 0.0, 0.0)))
            key = round(q[0] * 50), round(q[1] * 50), k
            cliffs[key] = plus(cliffs.get(key, (0.0, 0.0, 0.0)), scaled(n, size))
            walls.append((corner[-1], p, below, key, upper))
        out.triangles.extend([(corner[0], corner[1], corner[2]), (corner[0], corner[2], corner[3])])

    known = {}

    def steps(a, b):
        """Where the edge from one point of the grid to another goes over a whole level. A straight line between the two is not enough: narrow benches lie next to wide ones."""
        (qa, fa), (qb, fb) = a, b
        first, last = max(math.floor(min(fa, fb)) + 1, 1), min(math.ceil(max(fa, fb)) - 1, LAST)
        if first > last:
            return ()
        turned = qa > qb                                    # the same result from both sides, or there would be a gap
        if turned:
            qa, fa, qb, fb = qb, fb, qa, fa
        if (qa, qb) not in known:
            found = []
            for k in range(first, last + 1):
                t0, f0, t1, f1 = 0.0, fa, 1.0, fb
                for _ in range(4):
                    t = t0 + (t1 - t0) * min(0.9, max(0.1, (k - f0) / (f1 - f0)))
                    f = raw_level(qa[0] + (qb[0] - qa[0]) * t, qa[1] + (qb[1] - qa[1]) * t, TEETH)
                    if (f < k) == (f0 < k):
                        t0, f0 = t, f
                    else:
                        t1, f1 = t, f
                t = t0 + (t1 - t0) * (k - f0) / (f1 - f0)
                found.append((t, ((qa[0] + (qb[0] - qa[0]) * t, qa[1] + (qb[1] - qa[1]) * t), float(k))))
            found.sort(key=lambda p: p[1][1], reverse=fa > fb)
            for i in range(1, len(found)):                  # never two in the wrong order
                if found[i][0] < found[i - 1][0]:
                    found[i] = found[i - 1][0], (found[i - 1][1][0], found[i][1][1])
            known[qa, qb] = [p for _, p in found]
        return known[qa, qb][::-1] if turned else known[qa, qb]

    def triangle(points):
        """Three ((u, v), level). Cut along every whole level, so every cliff is upright and sharp however coarse the grid is."""
        points = [p for a, b in zip(points, points[1:] + points[:1]) for p in (a, *steps(a, b))]
        low, high = min(f for _, f in points), max(f for _, f in points)
        for k in range(max(int(low), 0), min(max(int(high), 0), LAST) + 1):
            poly = points
            for bound, above in ((k, True), (k + 1, False)):
                if above and (k == 0 or low >= bound) or not above and (high < bound or k == LAST):
                    continue
                cut, line = [], []
                for (q0, f0), (q1, f1) in zip(poly, poly[1:] + poly[:1]):
                    in0, in1 = (f0 >= bound) == above, (f1 >= bound) == above
                    if in0:
                        cut.append((q0, f0))
                    if in0 != in1:
                        t = (bound - f0) / (f1 - f0)
                        at = q0[0] + (q1[0] - q0[0]) * t, q0[1] + (q1[1] - q0[1]) * t
                        cut.append((at, bound if above else bound - 1e-9))
                        line.append(at)
                poly = cut
                if above and len(line) == 2:
                    riser(line[0], line[1], k, min(points, key=lambda p: p[1])[0])
                if len(poly) < 3:
                    break
            if len(poly) >= 3:
                ids = [tread(q, f, k) for q, f in poly]
                for i in range(1, len(ids) - 1):
                    if len({ids[0], ids[i], ids[i + 1]}) == 3:
                        out.triangles.append((ids[0], ids[i], ids[i + 1]))

    # The grid has cells of the same size in the view, not on the ground. Behind the round edge it goes on for a bit
    turn, ends = 65.0, 73.5

    def ground_angle(view):
        """Angle around the middle of the planet of what one sees `view` degrees beside its middle."""
        def exact(a):
            a = math.radians(a)
            return math.degrees(math.asin((RADIUS + ALTITUDE) * math.sin(a) / RADIUS)) - math.degrees(a)
        return exact(view) if view <= turn else exact(turn) + (view - turn) * (exact(turn) - exact(turn - 0.5)) * 2 * 1.35

    n, PARTS = int(ends / cell), 16
    grid = {}

    def at(x, y):
        """A point of the grid, counted in the smallest parts of a cell"""
        if (x, y) not in grid:
            p, q = x / PARTS * cell, y / PARTS * cell
            view = math.hypot(p, q)
            if view <= ends:
                a = math.radians(ground_angle(view))
                k = math.sin(a) / view if view else 0.0
                q = flat(scaled(plus(scaled(DOWN, -math.cos(a)), scaled(RIGHT, p * k), scaled(UP, q * k)), RADIUS))[:2]
                grid[x, y] = q, raw_level(*q, TEETH)
            else:
                grid[x, y] = None
        return grid[x, y]

    # Nobody may be able to count the corners of an edge. So where a cliff begins or ends the cells are cut into quarters until they are 0.09 degrees wide, two pixels of the headset, and close
    # to the round edge, where a cell covers a lot of ground, half of that. The benches between them stay coarse
    worked = set()
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            q = at(i * PARTS, j * PARTS)
            if q and (q[1] > 0 or any(level(q[0][0] + x, q[0][1] + y) > 0 for x, y in ((6, 6), (-6, 6), (6, -6), (-6, -6)))):
                worked.update((i + x, j + y) for x in (-2, -1, 0, 1) for y in (-2, -1, 0, 1))
    leaves, corners = [], set()
    todo = [(i * PARTS, j * PARTS, PARTS, (i, j) in worked) for i in range(-n, n) for j in range(-n, n)]
    while todo:
        x, y, size, cut = todo.pop()
        half = size // 2
        if cut and size <= PARTS // 2:
            least = 1 if 62.0 < math.hypot(x, y) / PARTS * cell < 68.0 else 2
            cut = size > least
            if cut:
                seen = [at(x + p, y + q) for p in (0, half, size) for q in (0, half, size)]
                steps_ = {min(max(math.floor(q[1]), 0), LAST) for q in seen if q}
                cut = len(steps_) > 1
        if cut:
            todo += [(x + p, y + q, half, True) for p in (0, half) for q in (0, half)]
        else:
            leaves.append((x, y, size))
            corners.update(((x, y), (x + size, y), (x + size, y + size), (x, y + size)))

    def border(a, b):
        """The points on one side of a cell, with those of smaller neighbours, or there would be gaps"""
        x, y = a[0] + b[0], a[1] + b[1]
        if x % 2 == 0 and y % 2 == 0 and (x // 2, y // 2) in corners:
            m = x // 2, y // 2
            return border(a, m) + border(m, b)
        return [a]

    for x, y, size in leaves:
        a, b, c, d = (x, y), (x + size, y), (x + size, y + size), (x, y + size)
        if not all(at(*q) for q in (a, b, c, d)):
            continue
        around_it = border(a, b) + border(b, c) + border(c, d) + border(d, a)
        if len(around_it) > 4:
            middle = at(x + size // 2, y + size // 2)
            for p, q in zip(around_it, around_it[1:] + around_it[:1]):
                triangle([middle, at(*p), at(*q)])
        elif (x + y) // size % 2:                           # the diagonals take turns, or slopes would all have the same grain
            triangle([at(*a), at(*b), at(*c)])
            triangle([at(*a), at(*c), at(*d)])
        else:
            triangle([at(*a), at(*b), at(*d)])
            triangle([at(*b), at(*c), at(*d)])
    # Neighbours share their direction and their light, or a cliff would hang there in folds like a curtain, one piece pale and the next one dark
    cliffs = {key: scaled(n, 1.0 / max(math.sqrt(dot(n, n)), 1e-12)) for key, n in cliffs.items()}
    for _ in range(CLIFF_CALM):
        blended = {}
        for key, n in cliffs.items():
            for other in beside.get(key, ()):
                n = plus(n, scaled(cliffs[other], 0.5))
            long = math.sqrt(dot(n, n))
            blended[key] = scaled(n, 1.0 / long) if long > 0.1 else cliffs[key]
        cliffs = blended
    lit_walls = {}
    for _, p, _, key, upper in walls:
        if (key, upper) not in lit_walls:
            lit_walls[key, upper] = shade(p, cliffs[key], 6.0)        # further out, or the wall shades itself in stripes: a cell of the table is 4 km
    for _ in range(CLIFF_CALM):
        blended = {}
        for (key, upper), light in lit_walls.items():
            around_it = [lit_walls[other, upper] for other in beside.get(key, ()) if (other, upper) in lit_walls]
            total = 1.0 + 0.5 * len(around_it)
            blended[key, upper] = tuple((own + 0.5 * sum(o[i] for o in around_it)) / total for i, own in enumerate(light))
        lit_walls = blended
    for i, p, below, key, upper in walls:
        sun, open_, side = lit_walls[key, upper]
        out.normals[i], out.b[i], out.more[0][i] = cliffs[key], (sun, open_), (side, below)
    return out


# --- Lights ----------------------------------------------------------------------------------------------------------
# Quads that the material turns towards the eye. They never get smaller than some pixels, only dimmer. Otherwise they would flicker.

AMBER, WHITE, COLD, RED = 0.0, 1.0, 2.0, 3.0


class Sparks(Buffers):
    """Soft points and lines of light. UV 0: corner, or side and km along the line. 1: size and strength. 2: time as in part_of(), color. Points are in km from EYE."""

    def __init__(self):
        super().__init__()
        self.more = [[]]

    def point(self, p, size, strength, seconds, color=AMBER):
        """`size`: radius in km"""
        i = []
        for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            # The corners stand a little apart, or the mesh would have triangles without a size, which are thrown away
            i.append(self.vertex(plus(p, scaled((0.0, u, v), size * 0.01)), (-1.0, 0.0, 0.0), (float(u), float(v)), (size, strength)))
            self.more[0].append((part_of(seconds), color))
        self.triangles += [(i[0], i[1], i[2]), (i[0], i[2], i[3])]

    def line(self, points, size, strength, seconds, color=AMBER, along=0.0):
        """`seconds`: one per point"""
        for (p, q), (s, t) in zip(zip(points, points[1:]), zip(seconds, seconds[1:])):
            long = math.dist(p, q)
            if long < 1e-6:
                continue
            way = scaled(sub(q, p), 1 / long)
            side = scaled(unit(cross(way, unit(p))), size * 0.3)
            i = []
            for at, when, k, off in ((p, s, along, -1), (q, t, along + long, -1), (q, t, along + long, 1), (p, s, along, 1)):
                i.append(self.vertex(plus(at, scaled(side, off)), way, (float(off), k), (size, strength)))
                self.more[0].append((part_of(when), color))
            self.triangles += [(i[0], i[1], i[2]), (i[0], i[2], i[3])]
            along += long


def roads(net, time, color, seed, weakest=3):
    """The lines of a net on the ground, thicker where more hangs on them."""
    out, r = Sparks(), random.Random(seed)
    for i, (u, v, before, way) in net.nodes.items():
        if before < 0 or net.load[i] < weakest:
            continue
        a = net.nodes[before]
        long = math.hypot(u - a[0], v - a[1])
        n = max(1, round(long / (5.0 if away(u, v) < 1100 else 25.0)))
        bend = r.uniform(-0.10, 0.10) * long
        points, seconds = [], []
        for k in range(n + 1):
            t = k / n
            b = bend * 4 * t * (1 - t)
            x, y = a[0] + (u - a[0]) * t - (v - a[1]) / long * b, a[1] + (v - a[1]) * t + (u - a[0]) / long * b
            points.append(ground(x, y, 1.2 - depth(x, y)))
            seconds.append(time(a[3] + (way - a[3]) * t, net.longest))
        much = math.log2(net.load[i])
        out.line(points, 0.26 + 0.115 * much, min(0.16 + 0.072 * much, 0.95), seconds, color, a[3])
    return out


def towns(net, time, colors, seed, most, far=1.0):
    """Clusters of lamps around the nodes: a few large ones, many small ones, and most places have none."""
    out, r = Sparks(), random.Random(seed)
    for i, (u, v, before, way) in net.nodes.items():
        busy = noise(u / 62, v / 62, 7.7) + 0.6 * noise(u / 21, v / 21, 3.1)
        n = int(min(most, 0.8 + 1.5 * math.log2(net.load[i] + 1)) * max(0.0, busy + 0.32) * r.uniform(0.6, 2.2))
        own = r.choice(colors)
        spread = r.uniform(3.0, 11.0) * far * (1.0 + away(u, v) / 1400)
        for k in range(n):
            x, y = u + r.gauss(0, spread), v + r.gauss(0, spread)
            size = 0.34 * r.paretovariate(1.8)
            color = own if r.random() < 0.8 else r.choice(colors)
            if r.random() < 0.015:
                color, size = RED, 1.5
            out.point(ground(x, y, 0.8 - depth(x, y)), min(size, 1.5) * (1.0 + away(x, y) / 1800), r.uniform(0.35, 1.0), time(way, net.longest) + 0.05 * spread + r.uniform(0.0, 1.1), color)
    return out


# --- Machines on the planet ------------------------------------------------------------------------------------------------
# Arms on masts, 10 to 18 km long: a finger's width of the view. Large ones with clear shapes made everything around them small. One finds them by their lamps and by the dust.
# All in km. Their own Z axis is what they turn around. UV 0 of everything that is built: brightness, and when its lamps come on. From 1 on it is a lamp

ALWAYS = -1.0


def frame_at(u, v, lean=0.0, turned=0.0):
    """Directions of X, Y, Z for something that stands on the ground, Z points up from it. `lean`: degrees by which Z leans over, towards `turned` (0 is right, 90 is up in the view)."""
    n = normal(u, v)
    x = unit(sub(RIGHT, scaled(n, dot(RIGHT, n))))
    y = cross(n, x)
    if dot(y, UP) < 0:
        y = scaled(y, -1)
    c, s = math.cos(math.radians(turned)), math.sin(math.radians(turned))
    out, side = plus(scaled(x, c), scaled(y, s)), plus(scaled(x, -s), scaled(y, c))
    a, b = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    z = plus(scaled(n, a), scaled(out, b))
    return cross(side, z), side, z


def arm(reach, broken=False):
    """An arm that turns around a mast. Z is the mast, the arm points along +X. Few and thick parts: what is thinner than 400 m would only flicker."""
    out = Buffers()
    high = reach * 0.34
    out.box((0, 0, high * 0.55), (reach * 0.070, reach * 0.070, high * 1.3), 0.32, clear=ALWAYS)
    out.box((0, 0, high * 0.05), (reach * 0.26, reach * 0.22, high * 0.24), 0.26, clear=ALWAYS)
    if broken:                                                      # it came down in the middle, and nobody took it away
        c, s = math.cos(0.62), math.sin(0.62)
        out.box((reach * 0.18, 0, high * 0.82), (reach * 0.42, reach * 0.055, reach * 0.050), 0.28, clear=ALWAYS)
        out.box((reach * 0.60, reach * 0.05, high * 0.42), (reach * 0.52, reach * 0.055, reach * 0.045), 0.22, ((c, 0.0, -s), (0.0, 1.0, 0.0), (s, 0.0, c)), ALWAYS)
        return out
    out.box((reach * 0.34, 0, high * 0.92), (reach * 1.32, reach * 0.050, reach * 0.050), 0.32, clear=ALWAYS)
    out.box((-reach * 0.29, 0, high * 0.84), (reach * 0.11, reach * 0.12, reach * 0.12), 0.24, clear=ALWAYS)
    for x in (0.92, 0.50, -0.30):
        out.tube([(0, 0, high * 1.20), (x * reach, 0, high * 0.96)], reach * 0.010, 0.22, 4, ALWAYS)
    out.box((reach * 0.90, 0, high * 0.48), (reach * 0.030, reach * 0.030, high * 0.80), 0.24, clear=ALWAYS)      # what digs
    out.box((reach * 0.90, 0, high * 0.12), (reach * 0.13, reach * 0.10, high * 0.18), 0.30, clear=ALWAYS)
    return out


def arm_lamps(reach, seconds, seed):
    """They turn with it. Points stay one pixel wide, boxes this small would come and go."""
    out, r = Sparks(), random.Random(seed)
    high = reach * 0.34
    out.point((0.0, 0.0, high * 1.24), 0.34, 1.0, seconds, RED)
    for i, x in enumerate((0.20, 0.42, 0.58, 0.95, -0.30)):
        out.point((x * reach, 0.0, high * 0.92 - 0.045 * reach), r.uniform(0.28, 0.5), r.uniform(0.6, 1.0), seconds + 0.25 * i, WHITE)
    out.point((0.90 * reach, 0.0, high * 0.20), 0.75, 1.0, seconds + 1.6, AMBER)
    return out


def _sites():
    """(u, v, reach, turned by) on the wide benches of the pit, away from each other. The first ones turn, the last one is broken."""
    r, found = random.Random(91), []
    tries = 0
    while len(found) < MOVING + STANDING and tries < 6000:
        tries += 1
        # Most of them where one looks first, then some further away
        u, v = (r.uniform(-160, 560), r.uniform(-300, 420)) if len(found) < 11 else (r.uniform(-150, 820), r.uniform(-640, 460))
        f = level(u, v)
        if 1.45 < f and 0.5 < f % 1 < 0.92 and all(math.dist((u, v), q[:2]) > (105 if len(found) < 11 else 80) for q in found) and math.dist((u, v), FOOT_AT) > 45:
            if all(abs(level(u + x, v + y) - f) < 0.7 for x, y in ((9, 0), (-9, 0), (0, 9), (0, -9))):
                found.append((u, v, r.uniform(10.0, 18.0), r.uniform(0, 360)))
    return found


MOVING, STANDING = 6, 9
SITES = _sites()


def on_site(i):
    """Where the machine stands, in km from EYE, and the directions of its X, Y and Z."""
    u, v, reach, turned = SITES[i]
    return ground(u, v, -depth(u, v) - 0.3), frame_at(u, v, 0.0, turned)


def standing():
    """The machines that don't move, in one mesh, and the lamps and the dust of all."""
    out, lights, r = Buffers(), Sparks(), random.Random(92)
    for i, (u, v, reach, _) in enumerate(SITES):
        at, (x, y, z) = on_site(i)
        def turned(p):
            return plus(scaled(x, p[0]), scaled(y, p[1]), scaled(z, p[2]))
        begin = EDGE_AT - 2.4 + 0.35 * i
        if i >= MOVING:
            last = i == len(SITES) - 1
            one, first = bright(arm(reach, last)), len(out.vertices)
            for p, n, a, b in zip(one.vertices, one.normals, one.a, one.b):
                out.vertex(plus(at, turned(p)), turned(n), a, b)
            out.triangles += [tuple(first + j for j in t) for t in one.triangles]
            if not last:
                for j, (px, size, strength) in enumerate(((0.20, 0.35, 0.8), (0.50, 0.30, 0.7), (0.95, 0.45, 1.0))):
                    lights.point(plus(at, turned((px * reach, 0.0, reach * 0.27))), size, strength, begin + 0.2 * j, WHITE)
        for _ in range(0 if i == len(SITES) - 1 else 5):        # dust in the light of the lamps
            du, dv = r.gauss(0, 0.45) * reach, r.gauss(0, 0.45) * reach
            lights.point(ground(u + du, v + dv, r.uniform(1.0, 4.0) - depth(u + du, v + dv)), r.uniform(3.5, 8.0), r.uniform(0.035, 0.075), begin + 1.0 + r.uniform(0, 2.5), WHITE)
        lights.point(ground(u, v, 1.2 - depth(u, v)), 1.1, 0.8 if i < len(SITES) - 1 else 0.3, begin, AMBER if i % 3 else COLD)
    return out, lights


def bright(buffers, times=2.1):
    """They are bare metal in the light of the lamps, or nobody would find them against the ground."""
    buffers.a = [(shade if shade >= 1 else min(shade * times, 0.95), when) for shade, when in buffers.a]
    return buffers


# --- Between the place and the planet -----------------------------------------------------------------------------------

TOP = (0.62, 0.80, 0.55)                # km from EYE: where the thread with the light ends at the tower next to the place
THREADS = ((FOOT_AT, TOP), ((300, -60), (34.0, 26.0, 60.0)), ((640, 300), (120.0, 190.0, 210.0)), ((-330, -520), (60.0, -52.0, 30.0)), ((820, -420), (150.0, 260.0, 60.0)))      # foot (u, v), top


def thread(foot, top):
    """Points from the top to the ground, in equal parts of the view and not of the way: close ones in between are short."""
    a, b = top, ground(*foot, 0.5 - depth(*foot))
    near, far = math.sqrt(dot(a, a)), math.sqrt(dot(b, b))
    n = 44
    out = []
    for i in range(n + 1):
        d = near * (far / near) ** (i / n)
        out.append(mixed(a, b, (d - near) / (far - near)))
    return out


def threads():
    """What was taken goes up along them. They get wider towards the ground, like roots, or one would see only the first part."""
    out, lights = Built(), Sparks()
    r = random.Random(61)
    for k, (foot, top) in enumerate(THREADS):
        points = thread(foot, top)
        for side in ((0.0, 0.0, 0.0), (0.0016, 0.0009, 0.0)) if k == 0 else ((0.0, 0.0, 0.0),):
            line = [plus(p, scaled(side, math.sqrt(dot(p, p)))) for p in points]
            out.tube_wide(line, [0.00075 * math.sqrt(dot(p, p)) for p in line], 0.16)
        if k == 0:                      # the light runs down here
            way = [math.log(math.sqrt(dot(p, p))) for p in points]
            seconds = [THREAD_STARTS + (FOOT - THREAD_STARTS) * (w - way[0]) / (way[-1] - way[0]) for w in way]
            lights.line(points, 0.0, 0.9, seconds, AMBER)
            for i in range(170):        # lamps on it, closer to each other where it is far away
                j = r.uniform(0, len(points) - 1.001)
                p = mixed(points[int(j)], points[int(j) + 1], j % 1)
                far = math.sqrt(dot(p, p))
                lights.point(p, 0.0006 * far * r.uniform(0.6, 1.9), r.uniform(0.3, 1.0), THREAD_STARTS + (FOOT - THREAD_STARTS) * (math.log(far) - way[0]) / (way[-1] - way[0]), r.choice((AMBER, WHITE)))
    return out, lights


class Built(Buffers):
    """Boxes and tubes that are lit by the lamp field and the planet, see STRUCTURE. `clear` is the time when a lamp comes on, and for everything else one of the four kinds below."""

    def tube_wide(self, points, radii, shade, sides=5, clear=ALWAYS):
        """A tube with one radius per point"""
        up, last, rings = (0.0, 0.0, 1.0), len(points) - 1, []
        for i, p in enumerate(points):
            along = unit(sub(points[min(i + 1, last)], points[max(i - 1, 0)]))
            if i == 0 and abs(along[2]) > 0.9:
                up = (1.0, 0.0, 0.0)
            right = unit(cross(up, along))
            up = unit(cross(along, right))
            ring = []
            for j in range(sides):
                n = plus(scaled(right, math.cos(math.tau * j / sides)), scaled(up, math.sin(math.tau * j / sides)))
                ring.append(self.vertex(plus(p, scaled(n, radii[i])), n, (shade, clear)))
            rings.append(ring)
        for r0, r1 in zip(rings, rings[1:]):
            for j in range(sides):
                k = (j + 1) % sides
                self.triangles += [(r0[j], r0[k], r1[k]), (r0[j], r1[k], r1[j])]


# What a surface looks like. ALWAYS: only plates, for everything further away. The others are close enough for dirt: stains that run down, less light and softer shadows
FACADE, PLAIN, TOWER = -2.0, -3.0, -4.0     # with floors and windows, without them, and the same for something that is kilometers away
TOWN = -5.0                                 # kilometers away, with openings in rows, some with light behind them
RIBBED = -6.0                               # around the planet. Its plates are as large as a town and always the same ones. UV 1: km along and across it


# Towers between 1 and 400 km away: yaw, distance, width, lowest and highest point as parts of the distance. Each group gets paler, that is what shows how far it goes.
# Those in front of the planet are thin, the wide ones stand at the sides.
TOWERS = (
    (-52, 2.6, 0.42, -2.4, 2.6), (-39, 7.5, 0.78, -2.2, 2.4), (-47, 21, 1.9, -2.0, 2.3), (-31.5, 58, 3.4, -1.9, 2.2), (-37, 150, 7.5, -1.8, 2.1), (-61, 40, 4.6, -1.9, 2.2),
    (75, 2.9, 0.28, -2.4, 2.6), (82, 9.5, 1.2, -2.2, 2.4), (67.5, 17, 0.42, -2.1, 2.3), (86, 44, 3.4, -1.9, 2.2), (61.5, 95, 1.5, -1.9, 2.1), (79, 130, 5.0, -1.8, 2.1),
    (-25.5, 260, 4.2, -1.8, 2.1), (33, 390, 6.0, -1.7, 2.0),
)


def around(yaw, pitch=0.0):
    """Directions of a box that stands upright and faces the place: away from it, to the right, up"""
    return direction(yaw, 0), direction(yaw + 90, 0), (0.0, 0.0, 1.0)


def grown(out, lights, low, size, k):
    """What sticks to one block of the tower with the thread, on the two sides that can be seen from the place. `low`: middle of its lower side"""
    d = random.Random(f'grown {k}')
    (x, y, z), (wx, wy, h) = low, size
    out.box((x, y, z), (wx * 1.09, wy * 1.09, d.uniform(0.004, 0.009)), 0.29, clear=TOWER)
    for face in (0, 1):
        wide = wy if face == 0 else wx

        def put(across, up, w, high, deep, shade):
            at = (x - wx / 2 - deep / 2 + 0.0005, y + across * wy, z + up * h) if face == 0 else (x + across * wx, y - wy / 2 - deep / 2 + 0.0005, z + up * h)
            out.box(at, (deep, w, high) if face == 0 else (w, deep, high), shade, clear=TOWER)
        for i in range(d.randint(3, 5)):                                # ribs
            put(d.uniform(-0.45, 0.45), 0.5, d.uniform(0.0025, 0.007), h * d.uniform(0.6, 0.96), d.uniform(0.003, 0.007), 0.28)
        for _ in range(d.randint(5, 9)):
            put(d.uniform(-0.40, 0.40), d.uniform(0.12, 0.88), wide * d.uniform(0.06, 0.26), h * d.uniform(0.06, 0.24), d.uniform(0.003, 0.014), d.uniform(0.18, 0.32))
        for _ in range(2):                                              # a row of windows
            across, up = d.uniform(-0.4, 0.1), d.uniform(0.15, 0.85)
            for i in range(d.choice((2, 3, 5, 8))):
                if d.random() < 0.7:
                    q = across + 0.035 * i
                    lights.point((x - wx / 2 - 0.002, y + q * wy, z + up * h) if face == 0 else (x + q * wx, y - wy / 2 - 0.002, z + up * h), 0.0009, d.uniform(0.35, 0.8), 8.4 + 0.45 * k + d.uniform(0, 0.8), AMBER)


def towers():
    """Stacks of blocks that were built onto each other, with ribs, ledges and what grew on them. The lamps belong to the part of the tower that they sit on."""
    out, lights, r = Built(), Sparks(), random.Random(33)
    for yaw, far, wide, low, high in TOWERS:
        x, y, _ = scaled(direction(yaw, 0), far)
        frame = around(yaw)
        ax, ay, az = frame
        z, top, thin = low * far, high * far, far > 200
        when = 3.0 + 2.3 * math.log(far) / math.log(2.6) * 0.62      # the light goes from tower to tower, outwards

        def put(across, away, middle, size, shade, kind=TOWER):
            out.box(plus((x, y, middle), scaled(ay, across), scaled(ax, away)), size, shade, frame, kind if far < 25 else ALWAYS)

        while z < top:
            h = r.uniform(0.7, 2.6) * wide * (2.2 if thin else 1.0)
            w, d = (wide * r.uniform(0.80, 1.10) * (r.choice((0.45, 0.8, 1.0, 1.7)) if thin else 1.0) for _ in range(2))
            o = r.uniform(-0.07, 0.07) * wide
            put(o, 0, z + h / 2, (d, w, h * 1.01), 0.27, TOWN)
            put(o, 0, z, (d * 1.09, w * r.uniform(1.05, 1.16), wide * r.uniform(0.03, 0.09)), 0.31)          # a ledge between two parts
            if not thin:
                n = r.randint(2, 5)
                for i in range(n):                                      # ribs in groups
                    put(o + w * (-0.42 + 0.84 * (i + r.uniform(0.2, 0.8)) / n), -d / 2, z + h * r.uniform(0.4, 0.6), (wide * r.uniform(0.03, 0.07), wide * r.uniform(0.03, 0.09), h * r.uniform(0.6, 0.98)), 0.30)
                for _ in range(r.randint(3, 7)):                         # what grew on it
                    bw, bh, bd = r.uniform(0.05, 0.38) * wide, r.uniform(0.08, 0.6) * wide, r.uniform(0.05, 0.22) * wide
                    if r.random() < 0.5:
                        put(o + r.uniform(-0.4, 0.4) * w, -(d + bd) / 2, z + r.uniform(0, h), (bd, bw, bh), r.uniform(0.18, 0.36))
                    else:
                        put(o + r.choice((-1, 1)) * (w + bd) / 2, r.uniform(-0.4, 0.3) * d, z + r.uniform(0, h), (bw, bd, bh), r.uniform(0.18, 0.36))
            if abs(z) < 0.9 * far and r.random() < (0.9 if not thin else 0.6):
                n = r.choice((1, 2, 3, 4, 7, 11))
                gap, start, row = r.uniform(0.012, 0.045) * wide * (1.0 if not thin else 3.0), r.uniform(-0.4, 0.25) * w, z + r.uniform(0.1, 0.9) * h
                upright = r.random() < 0.45
                kind = r.choice((AMBER, AMBER, WHITE, COLD))
                for i in range(n):
                    if r.random() < 0.75:
                        at = plus((x, y, row + (i * gap if upright else 0)), scaled(ay, o + start + (0 if upright else i * gap)), scaled(ax, -d * 0.5 - 0.012 * wide))
                        lights.point(at, 0.00125 * far * r.uniform(0.6, 1.5), r.uniform(0.35, 1.0), when + 0.6 * abs(row) / far + r.uniform(0, 0.8), kind)
            z += h
    # Ropes between the closest ones. They hang through, and the last one leads to the tower with the thread
    def rope(a, b, deep, thick):
        points = [plus(mixed(a, b, i / 18), (0, 0, -deep * 4 * (i / 18) * (1 - i / 18))) for i in range(19)]
        out.tube_wide(points, [thick * math.sqrt(dot(p, p)) for p in points], 0.12, 4)
    ends = [scaled(direction(yaw, 0), far) for yaw, far, *_ in TOWERS]
    for i, j, z0, z1, deep in ((0, 1, 1.1, 2.0, 0.6), (1, 2, 2.9, 5.2, 1.6), (0, 1, -0.7, -1.6, 0.5), (6, 8, 1.6, 4.4, 1.2), (8, 9, 6.0, 13.0, 4.0), (6, 7, -1.2, -2.8, 0.9), (2, 3, -6.0, -11.0, 5.0), (9, 10, 21.0, 40.0, 9.0)):
        rope((*ends[i][:2], z0), (*ends[j][:2], z1), deep, 0.0011)
    # The tower that the thread ends at, 900 m away, up on the right and out of the way
    x, y, z = TOP
    for k in range(9):
        h = 0.115
        size = 0.10 * r.uniform(0.8, 1.1), 0.12 * r.uniform(0.8, 1.1)
        out.box((x + 0.030, y + 0.034, z - 0.05 + h * (k + 0.5)), (*size, h * 1.01), 0.26, clear=TOWER)
        grown(out, lights, (x + 0.030, y + 0.034, z - 0.05 + h * k), (*size, h), k)
    out.box((x, y, z - 0.012), (0.034, 0.034, 0.05), 0.34, clear=TOWER).box((x + 0.05, y + 0.20, z + 0.09), (0.05, 0.42, 0.05), 0.28, clear=TOWER)
    for k, (wide, high) in enumerate(((0.84, 0.010), (0.66, 0.012), (0.44, 0.012))):      # its foot gets smaller in steps, with the wheel of the thread below
        out.box((x + 0.030, y + 0.034, z - 0.05 - 0.011 * k - high / 2), (0.094 * wide, 0.112 * wide, high), 0.24, clear=TOWER)
    for side in (-1, 1):
        out.box((x + 0.009 * side, y, z - 0.052), (0.0030, 0.020, 0.040), 0.22, clear=TOWER)
    out.tube_wide([(x - 0.004, y, z - 0.062), (x + 0.004, y, z - 0.062)], [0.0105] * 2, 0.20, 14, TOWER)
    for i in range(9):                                                  # ribs and holes in the arm beside it
        out.box((x + 0.05, y + 0.018 + 0.047 * i, z + 0.09), (0.055, 0.005, 0.056), 0.30, clear=TOWER)
        if i < 8:
            out.box((x + 0.0245, y + 0.041 + 0.047 * i, z + 0.09), (0.0022, 0.031, 0.026), 0.10, clear=TOWER)
    for i in range(5):
        lights.point((x - 0.012, y - 0.02 + 0.012 * i, z - 0.02 + 0.03 * i), 0.0022, 0.9, 8.0 + 0.8 * i, WHITE)
    return out, lights


# The ribs stand on a ball around the planet: how many km above the ground, how many degrees around the planet from the closest point to where all of them meet (behind the round edge, which
# ends at 22), how far to the right, how many ribs, degrees from ring to ring
SHELL, MEET_AT, MEET_SIDE, RIBS, RING = 1700.0, 66.0, 9.0, 26, 13.0


def cage():
    """A ball of ribs and rings around the planet. The ribs come up behind the round edge, bend around it like it does and go over the place. Far away they are hardly there, until the lights
    of the planet run up on them. Everything is as large as it is, so what is far away is thin and pale."""
    out, lights, r = Built(), Sparks(), random.Random(55)
    a, s = math.radians(MEET_AT), math.radians(MEET_SIDE)
    pole = plus(scaled(DOWN, -math.cos(a)), scaled(plus(scaled(UP, math.cos(s)), scaled(RIGHT, math.sin(s))), math.sin(a)))
    e1 = unit(cross(pole, DOWN))
    e2 = cross(pole, e1)

    def frame(turn, theta):
        """Directions at a point of the ball: outwards, away from where the ribs meet, around"""
        t, c, s_ = math.radians(theta), math.cos(math.radians(turn)), math.sin(math.radians(turn))
        beside = plus(scaled(e1, c), scaled(e2, s_))
        return plus(scaled(pole, math.cos(t)), scaled(beside, math.sin(t))), plus(scaled(pole, -math.sin(t)), scaled(beside, math.cos(t))), plus(scaled(e1, -s_), scaled(e2, c))

    def at(turn, theta, across=0.0, inwards=0.0):
        n, _, side = frame(turn, theta)
        return plus(CENTER, scaled(n, RADIUS + SHELL - inwards), scaled(side, across))

    def far_of(p):
        return math.sqrt(dot(p, p))

    def seen(p):
        far = far_of(p)
        along = dot(CENTER, p) / far
        return not (0 < along < far and dot(CENTER, CENTER) - along * along < (RADIUS - 60.0) ** 2)

    def bar(rows, shade):
        """A beam with four sides along `rows`: point, out, across, width, depth, km along it"""
        for k in range(4):
            ids = []
            for p, n, side, wide, deep, way in rows:
                normal_, edge, half, reach = ((scaled(n, -1), side, wide / 2, deep / 2), (n, side, wide / 2, deep / 2), (side, n, deep / 2, wide / 2), (scaled(side, -1), n, deep / 2, wide / 2))[k]
                middle = plus(p, scaled(normal_, reach))
                ids.append([out.vertex(plus(middle, scaled(edge, q * half)), normal_, (shade, RIBBED), (way, q * half + 100.0 * k)) for q in (-1, 1)])
            for (i0, i1), (j0, j1) in zip(ids, ids[1:]):
                out.triangles += [(i0, i1, j1), (i0, j1, j0)]

    def runs(points):
        """Parts of a line that are not hidden by the planet"""
        part = []
        for p in points:
            if seen(p[0]):
                part.append(p)
            elif part:
                if len(part) > 1:
                    yield part
                part = []
        if len(part) > 1:
            yield part

    def wide_at(p, wide):
        return max(wide, 0.0021 * far_of(p))                # never less than a pixel and a half, or it would flicker

    DEGREE = math.radians(1.0) * (RADIUS + SHELL)
    turns = [360.0 * (i + r.uniform(-0.12, 0.12)) / RIBS for i in range(RIBS)]
    starts = {}
    for i, turn in enumerate(turns):
        gap = r.uniform(30, 75) if i % 7 == 3 else 1e9                      # some are broken
        thetas = [2.2 + 1.4 * k for k in range(int(172 / 1.4))]
        shown = [t for t in thetas if seen(at(turn, t))]
        if not shown:
            continue
        first = starts[i] = shown[0]
        begin = EDGE_AT + 0.3 + 2.2 * abs((turn - 270 + 180) % 360 - 180) / 180

        def when(theta):
            return begin + 10.2 * min(1.0, max(0.0, theta - first) / 52.0)
        for across in (-24.0, 24.0):
            line = []
            for t in thetas:
                if gap < t < gap + 7.0 + across / 12:
                    line.append((scaled(CENTER, 1.2), None, None, 0, 0, 0))                 # inside of the planet: ends this part
                    continue
                p = at(turn, t, across)
                n, _, side = frame(turn, t)
                line.append((p, n, side, wide_at(p, 13.0), 20.0, t * DEGREE))
            for part in runs(line):
                bar(part, 0.34)
        t = first
        while t < 172:                                                      # what holds both beams together, as long as it is not thinner than a pixel
            p = at(turn, t)
            if seen(p) and far_of(p) < 4600 and not gap - 0.5 < t < gap + 9:
                n, along, side = frame(turn, t)
                out.box(p, (12.0, 38.0, wide_at(p, 6.0)), 0.27, (n, side, along), RIBBED)
            t += 0.46
        points = [(at(turn, t, 0.0, 15.0), when(t)) for t in thetas if not gap < t < gap + 8]
        for part in runs(points):
            lights.line([p for p, _ in part], 2.4, 0.50, [w for _, w in part], (WHITE, AMBER, AMBER)[i % 3])
        t = first
        while t < 150:
            for across in (-31.0, 31.0):
                if r.random() < 0.5 and not gap < t < gap + 8:
                    p = at(turn, t + r.uniform(0, 0.5), across, 11.0)
                    if seen(p) and far_of(p) < 7600:
                        lights.point(p, max(2.0, 0.00085 * far_of(p)) * r.uniform(0.7, 1.7), r.uniform(0.35, 0.95), when(t) + r.uniform(0, 0.4), r.choice((AMBER, WHITE, WHITE) if i % 3 == 0 else (AMBER, AMBER, WHITE)))
            t += r.uniform(0.35, 1.1)
    for k in range(1, int(150 / RING)):
        theta = k * RING * r.uniform(0.97, 1.03)
        for i, turn in enumerate(turns):
            until = turns[(i + 1) % RIBS] + (360 if i == RIBS - 1 else 0)
            gone = r.random() < 0.10
            line, n = [], max(4, round((until - turn) * math.sin(math.radians(theta)) / 1.6))
            for j in range(n + 1):
                q = turn + (until - turn) * j / n
                p = at(q, theta)
                out_, along, side = frame(q, theta)
                line.append((p, out_, along, wide_at(p, 15.0), 17.0, math.radians(q) * math.sin(math.radians(theta)) * (RADIUS + SHELL)))
            if gone:                                                        # only stumps are left
                line = line[:max(2, n // 4)]
            for part in runs(line):
                bar(part, 0.31)
            p = at(turn, theta)
            if seen(p):
                n_, along, side = frame(turn, theta)
                out.box(p, (27.0, max(66.0, 0.007 * far_of(p)), wide_at(p, 30.0)), 0.36, (n_, side, along), RIBBED)          # where they cross
            if gone or i not in starts:
                continue
            begin = EDGE_AT + 0.6 + 2.2 * abs((turn - 270 + 180) % 360 - 180) / 180 + 10.2 * min(1.0, max(0.0, theta - starts[i]) / 52.0)
            for j in range(round((until - turn) * math.sin(math.radians(theta)) / 0.6)):
                if r.random() < 0.42:
                    q = turn + 0.6 * j / math.sin(math.radians(theta))
                    p = at(q, theta, 0.0, 10.0)
                    if seen(p) and far_of(p) < 7000:
                        lights.point(p, max(1.8, 0.00075 * far_of(p)) * r.uniform(0.7, 1.4), r.uniform(0.25, 0.7), min(begin + 0.04 * j, WAKE[1] - 0.5), AMBER)
    return out, lights


def lamp_field():
    """Where the light on the planet comes from: panels in a frame as large as a country, that hang on ropes. Two rows are dead."""
    out, r = Built(), random.Random(36)
    facing = unit(sub(ground(60, 60), LAMP_AT))
    along = unit(cross(facing, (0.0, 0.0, 1.0)))
    up_ = cross(along, facing)
    if up_[2] < 0:
        up_ = scaled(up_, -1)
    turn = math.radians(16)                                             # it does not hang level
    along, up_ = plus(scaled(along, math.cos(turn)), scaled(up_, math.sin(turn))), plus(scaled(up_, math.cos(turn)), scaled(along, -math.sin(turn)))
    frame = facing, along, up_

    def at(x, y, z=0.0):
        """A little bent, like a bowl"""
        return plus(LAMP_AT, scaled(along, x), scaled(up_, y), scaled(facing, z + 0.0011 * x * x))
    rows, columns, w, h = 5, 15, 25.0, 21.0
    for i in range(columns):
        for j in range(rows):
            x, y = (i - (columns - 1) / 2) * (w + 4.0), (j - (rows - 1) / 2) * (h + 5.0)
            dead = (i, j) in ((3, 0), (4, 0), (11, 4), (12, 4), (12, 3), (7, 2)) or r.random() < 0.05
            out.box(at(x, y, -5.0), (6.0, w * 1.04, h * 1.04), 0.20, frame, ALWAYS)
            if dead:
                continue
            for k in range(3):                                          # three tubes in each panel
                out.box(at(x, y + (k - 1) * h * 0.31), (3.0, w * 0.90, h * 0.21), 1.0 + r.uniform(0.62, 1.0), frame, ALWAYS)
    for j in range(rows + 1):
        y = (j - rows / 2) * (h + 5.0)
        for i in range(columns):
            out.box(at((i - (columns - 1) / 2) * (w + 4.0), y, -9.0), (9.0, w + 4.4, 2.6), 0.24, frame, ALWAYS)
    for i in range(0, columns + 1, 3):
        x = (i - columns / 2) * (w + 4.0)
        out.box(at(x, 0, -16.0), (10.0, 4.6, rows * (h + 5.0) + 16.0), 0.26, frame, ALWAYS)
        out.tube_wide(between(at(x, rows * 13.0, -16.0), plus(at(x * 0.7, 1200.0, 60.0), (0.0, 0.0, 420.0)), 12), [1.5] * 13, 0.18, 4)        # up into the mist
    return out


# --- The wall of the place ------------------------------------------------------------------------------------------------
# In cm and in the coordinates of the place, whose front fills the hole. Unlit like the rest, only the parts next to it are lit by lamps.

FRONT = 5890.0                          # x of the wall
HOLE = (-3900.0, 3900.0, -1950.0, 3350.0)       # y0, y1, z0, z1


def own_wall():
    """Ribs beside the place and ledges above and below it, that get larger and stick out further with the distance. From outside, everything flat in the wall would only be a line."""
    out, lights, r = Built(), Sparks(), random.Random(47)

    def lamp(x, y, z, size, seconds, color=AMBER):
        lights.point(tuple((v - e) / KM for v, e in zip((x, y, z), EYE)), size / KM, r.uniform(0.5, 1.0), seconds, color)

    def pile(x1, y0, y1, z0, z1, shade):
        """A block that sticks out by x1, with smaller ones on the sides that can be seen from the place."""
        dy, dz = y1 - y0, z1 - z0
        out.box((FRONT + x1 / 2 - 1000, (y0 + y1) / 2, (z0 + z1) / 2), (x1 + 2000, dy, dz), shade, clear=FACADE)
        size = min(dy, dz, x1 * 1.5)
        for i in range(26):
            k = 1.0 if i < 8 else 0.34
            w, h, d = r.uniform(0.12, 0.5) * size * k, r.uniform(0.12, 0.7) * size * k, r.uniform(0.04, 0.16) * size * k
            x, y, z, kind = FRONT + r.uniform(0.25, 0.95) * x1, r.uniform(y0, y1), r.uniform(z0, z1), r.random()
            tone, look = shade * r.uniform(0.7, 1.3), FACADE if min(w, h) > 420 else PLAIN
            if kind < 0.35:
                out.box((FRONT + x1 + d / 2 - 5, y, z), (d, w, h), tone, clear=look)
            elif abs(y0 + y1) > abs(z0 + z1):
                edge = y0 if y0 > 0 else y1
                out.box((x, edge - math.copysign(d / 2 - 5, y0 + y1), z), (w, d, h), tone, clear=look)
            else:
                edge = z0 if z0 > 0 else z1
                out.box((x, y, edge - math.copysign(d / 2 - 5, z0 + z1)), (w, h, d), tone, clear=PLAIN)

    # What tells how large they are: ledges with rails, brackets below them, pipes. Only where a rail is still a line and not less than a pixel
    e = random.Random('ledges')
    RAIL = 0.10

    def bar(x0, x1, y0, y1, z0, z1, shade):
        out.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), shade, clear=PLAIN)

    def rail(x0, y0, x1, y1, z):
        """Along X or Y, with posts. Here and there a part of it is gone"""
        long, along = abs(x1 - x0) + abs(y1 - y0), y0 == y1
        n = max(1, round(long / 230))
        gone = {e.randrange(n)} if n > 4 and e.random() < 0.4 else set()

        def at(k):
            return x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
        first = 0
        for k in range(n + 1):
            x, y = at(k)
            bar(x - 3.5, x + 3.5, y - 3.5, y + 3.5, z, z + 112, RAIL)
            if k == n or k in gone:                         # bars from the last gap to here
                if k > first:
                    (xa, ya), (xb, yb) = at(first), at(k)
                    for h in (56, 109):
                        bar(xa, xb, ya - 3, ya + 3, z + h - 3, z + h + 3, RAIL) if along else bar(xa - 3, xa + 3, ya, yb, z + h - 3, z + h + 3, RAIL)
                first = k + 1

    def dress(side, edge, y0, y1, z0, z1, x1):
        """One block beside the place: `edge` is its corner towards the place, `side` the direction away from there"""
        near = side * edge < 4500 and -1600 < z0 < 2700     # here somebody walks close by
        front = FRONT + x1
        if not near:
            wide = e.uniform(70, 130)
            inner = edge - side * wide
            bar(FRONT + 5, front + wide, inner, edge + side * 5, z0 - 22, z0, 0.20)
            bar(front - 5, front + wide, edge, y1 if side > 0 else y0, z0 - 22.5, z0 - 0.5, 0.20)
            rail(FRONT + 40, inner + side * 8, front + wide - 8, inner + side * 8, z0)
            rail(front + wide - 8, inner + side * 8, front + wide - 8, (y1 if side > 0 else y0), z0)
            for k in range(int(x1 / 420) + 1):              # brackets
                x = FRONT + 120 + 420 * k
                if x < front:
                    bar(x - 9, x + 9, inner + side * 14, edge + side * 5, z0 - 48, z0 - 21, 0.14)
                    bar(x - 8, x + 8, edge - side * 26, edge + side * 5, z0 - 110, z0 - 47, 0.14)
        for _ in range(e.randint(2, 5)):                    # pipes from ledge to ledge, in groups
            x, thick = FRONT + e.uniform(0.15, 0.85) * x1, e.uniform(7, 20)
            for i in range(e.randint(1, 4)):
                q = x + i * thick * 2.7
                if q < front - 40:
                    out.tube_wide([(q, edge - side * thick * 1.3, z0 - 5), (q, edge - side * thick * 1.3, z1 - 18)], [thick] * 2, e.uniform(0.12, 0.24), 6, PLAIN)
        for _ in range(e.randint(1, 4)):
            y, thick = e.uniform(y0 + 60, y1 - 60), e.uniform(8, 24)
            out.tube_wide([(front + thick * 1.3, y, z0 - 5), (front + thick * 1.3, y, z1 - 18)], [thick] * 2, e.uniform(0.12, 0.24), 6, PLAIN)

    # From behind it hides everything from the place before. The squares get larger with the distance, because NEAR moves only their corners
    y0, y1, z0, z1 = HOLE
    steps = [1.0]
    while steps[-1] < 230:
        steps.append(steps[-1] * 1.45)
    ys = [y0 * k for k in reversed(steps)] + [y1 * k for k in steps]
    zs = [z0 - 3000 * (k - 1) for k in reversed(steps)] + [z1 + 3000 * (k - 1) for k in steps]
    for a, b in zip(ys, ys[1:]):
        for c, d in zip(zs, zs[1:]):
            if not (a >= y0 - 1 and b <= y1 + 1 and c >= z0 - 1 and d <= z1 + 1):
                for x, way in ((FRONT - 10, 1.0), (FRONT - 60, -1.0)):
                    out.quad([(x, a, c), (x, b, c), (x, b, d), (x, a, d)], (way, 0.0, 0.0), (0.20, FACADE))
    for side in (-1, 1):                                    # beside the place
        y, k = 3960.0, 0
        while y < 8 * KM:
            wide, out_by = y * r.uniform(0.13, 0.22), y * r.uniform(0.10, 0.17) * (0.7 if k % 3 == 1 else 1.0) * (0.6 if side > 0 else 1.0) + 240
            z, top = -y * r.uniform(2.4, 3.2), y * (r.uniform(2.4, 3.2) if r.random() < 0.75 or k == 0 else r.uniform(0.6, 1.0))
            while z < top:
                h, w = y * r.uniform(0.25, 0.8), wide * r.uniform(0.85, 1.15)
                x1, ya, yb = out_by * r.uniform(0.75, 1.1), min(side * y, side * (y + w)), max(side * y, side * (y + w))
                pile(x1, ya, yb, z, z + h * 1.01, 0.22)
                if y < 10500 and z > -13000:
                    dress(side, side * y, ya, yb, z, z + h, x1)
                z += h
            for i in range(r.randint(1, 4)):
                lamp(FRONT + out_by * r.uniform(0.3, 0.7), side * (y - 0.004 * y), y * 0.13 * (k % 4 - 1.5) + 0.02 * y * i, max(8.0, y * 0.0012), 2.2 + 0.7 * k + 0.3 * i, AMBER if k % 3 else WHITE)
            y *= r.uniform(1.38, 1.65)
            k += 1
    for side in (-1, 1):                                    # above and below it
        z, k = 3420.0 if side > 0 else 2050.0, 0
        while z < 7 * KM:
            high, out_by = z * r.uniform(0.10, 0.18), z * r.uniform(0.09, 0.15) + 160
            y = -z * r.uniform(1.4, 2.0) - 2000
            while y < z * 1.7 + 2000:
                w = z * r.uniform(0.3, 0.9)
                # In front of the exit the way up and down stays free for what the next place sends there
                free = y > 1500 or y + w < -1500 or out_by < 900
                if r.random() < 0.86 and free:
                    x1, za, zb = out_by * r.uniform(0.6, 1.1), min(side * z, side * (z + high)), max(side * z, side * (z + high))
                    pile(x1, y, y + w * 1.01, za, zb, 0.22)
                    if z < 9000:                            # a ledge along its upper edge, so what the town goes past is no plain wall
                        front = FRONT + x1
                        bar(front - 6, front + 90, y + 10, y + w - 10, zb - 24, zb - 2, 0.20)
                        rail(front + 82, y + 14, front + 82, y + w - 14, zb - 2)
                        for q in range(int(w / 420)):
                            bar(front - 6, front + 78, y + 150 + 420 * q, y + 168 + 420 * q, zb - 50, zb - 23, 0.14)
                    if r.random() < 0.45:
                        for i in range(r.randint(2, 6)):
                            lamp(FRONT + out_by * 0.9, y + w * (0.1 + 0.13 * i), side * z - 0.006 * side * z, max(8.0, z * 0.0012), 2.6 + 0.6 * k + 0.12 * i, AMBER if k % 2 else COLD)
                y += w
            z *= r.uniform(1.5, 1.85)
            k += 1
    # Beams that stick out into the open, 110 to 420 m from the balcony, with ropes from one to the other. They are what moves when one walks
    ends = []
    for y, z, reach, size in ((-9200, 2600, 9000, 620), (-7400, -4300, 6200, 480), (10400, 8200, 9500, 760), (8300, -6200, 7000, 520), (-19000, 9500, 21000, 1500), (26000, -15000, 22000, 1700)):
        n = 7
        for i in range(n):
            x0 = FRONT + reach * i / n
            wide, high = size * r.uniform(0.86, 1.0), size * r.uniform(0.86, 1.0)
            out.box((x0 + reach / n / 2, y, z), (reach / n * 1.01, wide, high), 0.24, clear=PLAIN)
            out.box((x0 + reach / n, y, z), (size * 0.12, size * 1.18, size * 1.2), 0.28, clear=PLAIN)
            if reach < 12000:                               # the close ones: ribs, a rail on top, boxes and a cable below. Otherwise only bare blocks hang there
                x2 = x0 + reach / n - size * 0.06
                for q in range(1, 5):
                    x = x0 + size * 0.06 + (x2 - x0 - size * 0.06) * q / 5
                    bar(x - 11, x + 11, y - wide / 2 - 9, y + wide / 2 + 9, z - high / 2 - 9, z + high / 2 + 9, 0.20)
                for side in (-1, 1):
                    rail(x0 + size * 0.07, y + side * (wide / 2 - 20), x2, y + side * (wide / 2 - 20), z + high / 2 + 9)
                    bar(x0, x2, y + side * wide * 0.5 - 4, y + side * wide * 0.5 + 4 + side * 12, z - high * 0.16, z - high * 0.10, 0.12)
                    if e.random() < 0.6:
                        x, w = e.uniform(x0 + 160, x2 - 260), e.uniform(90, 220)
                        bar(x, x + w, y + side * wide / 2 - side * 5, y + side * (wide / 2 + e.uniform(24, 60)), z + high * 0.02, z + high * e.uniform(0.18, 0.40), 0.16)
                if e.random() < 0.7:
                    x = e.uniform(x0 + 120, x2 - 200)
                    bar(x, x + 130, y - wide * 0.25, y + wide * 0.2, z - high / 2 - 70, z - high / 2 + 5, 0.16)
        out.tube_wide([(FRONT + reach * 0.93, y, z + size * 0.5), (FRONT + 40, y, z + reach * 0.55)], [size * 0.055] * 2, 0.16)
        out.tube_wide([(FRONT + reach * 0.50, y, z + size * 0.5), (FRONT + 40, y, z + reach * 0.30)], [size * 0.045] * 2, 0.16)
        ends.append((FRONT + reach * 0.96, y, z))
        for i in range(4):
            lamp(FRONT + reach * (0.36 + 0.2 * i), y - math.copysign(size * 0.52, y), z - size * 0.1, max(8.0, size * 0.016), 2.0 + 0.4 * i, (AMBER, WHITE)[size > 700])
    for i, j, deep, thick in ((0, 4, 1700, 34), (1, 0, 900, 22), (2, 5, 2600, 40), (3, 2, 1200, 24), (0, 1, 1500, 18)):
        points = [plus(mixed(ends[i], ends[j], k / 16), (0, 0, -deep * 4 * (k / 16) * (1 - k / 16))) for k in range(17)]
        out.tube_wide(points, [thick] * 17, 0.12, 6)
    return out, lights


# --- Textures --------------------------------------------------------------------------------------------------------
# Painted by the GPU with the functions of build_textures.py, and they tile. So the material of the planet needs only a few samples, and the mip levels keep the lights from flickering.

ROCK_TILE, WORKS_TILE = 900.0, 380.0    # km
LIGHT_UV = unit((*flat(sub(LAMP_AT, CENTER))[:2], 0.0))[:2]     # from where the light comes on the ground

PAINT = '''
float Ridges(float2 uv, int period, int octaves, int seed)
{
    float sum = 0.0, a = 0.5, last = 1.0;
    for (int o = 0; o < octaves; o++)
    {
        float n = 1.0 - abs(Noise(uv, period, seed + o));
        n *= n;
        sum += a * n * last;
        last = saturate(1.6 * n);
        period *= 2;
        a *= 0.5;
    }
    return sum;
}

// Round holes with a raised edge, each with its own size and age
float Craters(float2 uv, int period, float share, int seed)
{
    float2 p = uv * period;
    int2 i = int2(floor(p));
    float h = 0.0;
    for (int y = -1; y <= 1; y++)
    for (int x = -1; x <= 1; x++)
    {
        int2 c = i + int2(x, y);
        float3 r = Rand(c, period, seed);
        float3 s = Rand(c, period, seed + 7);
        if (r.z > share) continue;
        float radius = lerp(0.10, 0.46, s.x * s.x * s.x);
        float d = length(p - (c + 0.3 + 0.4 * r.xy)) / radius;
        if (d > 2.4) continue;
        float bowl = d < 1.0 ? 0.9 * (d * d * d - 1.0) + 0.35 * d * d : 0.35 * exp(-3.0 * (d - 1.0)) - 0.0052;
        h += radius * bowl * (0.25 + 0.75 * s.y);
    }
    return h / period;
}
'''

# Height of the old surface in tiles. Its light and shadow is baked for the one lamp there is
ROCK = PAINT + '''
float Chains(float2 uv)
{
    return smoothstep(-0.16, 0.30, Fbm(uv, 4, 3, 21));
}
float High(float2 uv)
{
    float2 w = uv + 0.030 * float2(Fbm(uv, 5, 4, 1), Fbm(uv, 5, 4, 5));
    float chains = Chains(uv);
    float h = 0.034 * chains * Ridges(w, 7, 8, 31);
    h += 0.010 * Fbm(w, 9, 7, 41) + 0.0065 * (1.0 - chains) * Fbm(w * 1.0 + 0.4, int2(46, 17), 4, 51);
    h += 0.55 * (Craters(uv, 7, 0.45, 61) + Craters(uv + 0.31, 19, 0.5, 71) + 0.9 * Craters(uv + 0.57, 47, 0.45, 81) + 0.8 * Craters(uv + 0.13, 131, 0.35, 91));
    // Old rivers, cut into everything
    float bed = abs(Fbm(w + 0.2, 6, 5, 101));
    h -= 0.0065 * exp(-bed / 0.012) * (1.0 - 0.6 * chains);
    return h;
}
'''
ROCK_OUT = '''
float e = 0.7 / Size;
float2 to = float2(LIGHT_U, LIGHT_V);
float slope = (High(UV - to * e) - High(UV + to * e)) / (2.0 * e);      // rises away from the light: it faces the light
float2 w = UV + 0.040 * float2(Fbm(UV, 4, 5, 111), Fbm(UV, 4, 5, 115));
float pale = 0.5 + 0.75 * Fbm(w, 5, 8, 121) + 0.20 * (Chains(UV) - 0.5);
float bed = abs(Fbm(UV + 0.030 * float2(Fbm(UV, 5, 4, 1), Fbm(UV, 5, 4, 5)) + 0.2, 6, 5, 101));
pale += 0.22 * exp(-bed / 0.03);
float stain = 0.5 + 0.9 * Fbm(w + 0.6, int2(11, 7), 7, 131);
return float3(0.5 + 0.55 * slope / (0.35 + abs(slope)), saturate(pale), saturate(stain));
'''

# R: what the work left behind on a bench, light and dark. G: roads. B: lamps
WORKS = PAINT + '''
struct Plots { float Tone; float Edge; float Id; };
// Fields of any shape: cells, and each belongs to the closest point
Plots Fields(float2 uv, int period, int seed)
{
    float2 p = uv * period;
    int2 i = int2(floor(p));
    float a = 9.0, b = 9.0;
    Plots s;
    s.Tone = 0.0;
    s.Id = 0.0;
    for (int y = -1; y <= 1; y++)
    for (int x = -1; x <= 1; x++)
    {
        int2 c = i + int2(x, y);
        float3 r = Rand(c, period, seed);
        float2 o = abs(p - (c + 0.1 + 0.8 * r.xy));
        float d = lerp(max(o.x, o.y), o.x + o.y, 0.35);         // corners instead of round ends
        if (d < a) { b = a; a = d; s.Tone = r.z; s.Id = Rand(c, period, seed + 3).x; } else if (d < b) { b = d; }
    }
    s.Edge = b - a;
    return s;
}
float Lamps(float2 uv, int period, float share, float size, int seed)
{
    float2 p = uv * period;
    int2 i = int2(floor(p));
    float3 r = Rand(i, period, seed);
    float3 s = Rand(i, period, seed + 5);
    float d = length(p - i - 0.25 - 0.5 * r.xy) / (size * (0.5 + s.x));
    return r.z < share ? exp(-d * d * 2.5) * (0.25 + 0.75 * s.y * s.y) : 0.0;
}
'''
WORKS_OUT = '''
float2 w = UV + 0.008 * float2(Fbm(UV, 9, 4, 1), Fbm(UV, 9, 4, 5));
Plots large = Fields(w, 11, 11);
Plots mid = Fields(w + 0.13, 37, 21);
Plots small = Fields(UV + 0.37, 113, 31);
float heaps = Ridges(w, 60, 4, 41);
float tone = 0.5 + 0.30 * (large.Tone - 0.5) + 0.26 * (mid.Tone - 0.5) * step(0.35, large.Id) + 0.20 * (small.Tone - 0.5) * step(0.5, mid.Id) + 0.30 * (heaps - 0.45) * step(mid.Id, 0.45) + 0.12 * Fbm(UV, 90, 4, 51);
tone -= 0.12 * (1.0 - smoothstep(0.0, 0.05, large.Edge)) + 0.08 * (1.0 - smoothstep(0.0, 0.07, mid.Edge));

// Where many work there are many lamps
float busy = smoothstep(-0.10, 0.34, Fbm(UV + 0.7, 7, 4, 61));
float dense = smoothstep(0.05, 0.40, Fbm(UV + 0.2, 17, 3, 65));
float road = 0.85 * (1.0 - smoothstep(0.0, 0.020, large.Edge)) * step(0.25, large.Id) + 0.50 * (1.0 - smoothstep(0.0, 0.040, mid.Edge)) * step(0.45, mid.Id) * (0.3 + 0.7 * busy)
    + 0.34 * (1.0 - smoothstep(0.0, 0.085, small.Edge)) * step(0.4, small.Id) * dense;
road *= 0.35 + 0.65 * saturate(1.7 * Noise(UV, 210, 71) + 0.55);        // beads, not lines
float lamps = Lamps(UV, 90, 0.16 + 0.3 * busy, 0.16, 81) + 0.75 * Lamps(UV + 0.5, 240, 0.08 + 0.55 * dense, 0.24, 83) + 0.55 * Lamps(UV + 0.21, 520, 0.05 + 0.6 * dense * busy, 0.34, 87);
return float3(saturate(tone), saturate(road), saturate(lamps));
'''


# --- What the holes do to the light -----------------------------------------------------------------------------------
# Shadows, rubble and heaps in 0.7 km, which no mesh could have. Painted by the GPU as well: Python only writes down how many layers are gone every 2 km, in a file of its own (FIELD), and the
# shader makes steps and rubble out of it as _height() does, and follows the way to the lamp. R: root of the sun / 3 compared to the smooth planet. G: openness. B: light from the other side / 2

LIT_AT, LIT_SIZE, FIELD_CELL = (-760.0, -1460.0), (2920.0, 3320.0), 2.0     # km

LIT = PAINT + '''
static const float Cuts[] = {CUTS};
static const float2 From = float2(FROM_U, FROM_V), Wide = float2(WIDE_U, WIDE_V);
static const float3 AtZero = ORIGIN_IS, ToRight = RIGHT_IS, ToFront = FORWARD_IS;

float3 Up(float2 q)
{
    const float way = max(length(q), 0.0001), g = way / PLANET;
    return AtZero * cos(g) + (ToRight * q.x + ToFront * q.y) * sin(g) / way;
}
float2 Ground(float3 p)
{
    const float2 q = float2(dot(p, ToRight), dot(p, ToFront));
    const float way = max(length(q), 0.0001);
    return q * atan2(way, dot(p, AtZero)) * PLANET / way;
}
// x: layers that are gone, y: how much came down as rubble, z: bumps
float3 Raw(float3 t) { return float3(t.x * 13.0 - 3.0, t.y, t.z * 8.0 - 4.0); }
float3 Around(Texture2D T, SamplerState S, float2 q)
{
    return Raw(Texture2DSampleLevel(T, S, (q - From) / Wide, 0).rgb);
}
// The same without corners between its points
float3 Smooth(Texture2D T, SamplerState S, float2 q)
{
    const float2 at = (q - From) / FIELD_KM - 0.5, whole = floor(at), f = at - whole;
    float4 wx, wy;
    wx = float4(f.x * (-0.5 + f.x * (1.0 - 0.5 * f.x)), 1.0 + f.x * f.x * (-2.5 + 1.5 * f.x), f.x * (0.5 + f.x * (2.0 - 1.5 * f.x)), f.x * f.x * (-0.5 + 0.5 * f.x));
    wy = float4(f.y * (-0.5 + f.y * (1.0 - 0.5 * f.y)), 1.0 + f.y * f.y * (-2.5 + 1.5 * f.y), f.y * (0.5 + f.y * (2.0 - 1.5 * f.y)), f.y * f.y * (-0.5 + 0.5 * f.y));
    float3 sum = 0.0;
    for (int y = 0; y < 4; y++)
    for (int x = 0; x < 4; x++)
        sum += wx[x] * wy[y] * Texture2DSampleLevel(T, S, (whole + float2(x, y) - 0.5) * FIELD_KM / Wide, 0).rgb;
    return Raw(sum);
}
// km below the old surface. `k`: the layer it belongs to, so that the slope beside a cliff is not that of the cliff. y: 1 on rubble, 0 on the bench
float2 Cut(float3 f, int k)
{
    if (k <= 0) return 0.0;
    const float t = clamp(f.x - k, 0.0, 1.0), top = Cuts[k - 1], low = Cuts[k];
    const float foot = top + (0.72 - 0.66 * f.y) * (low - top), ends = 0.34 + 0.42 * f.y;
    const float s = smoothstep(0.0, ends, t);
    return float2(foot + (low - foot) * s + min(1.0, 0.06 * low) * f.z * (0.4 + f.y), (1.0 - smoothstep(0.45 * ends, 1.15 * ends, t)) * smoothstep(0.0, 0.1, t));
}
int Layer(float x) { return clamp(int(floor(x)), 0, LAST_ONE); }
float Deep(Texture2D T, SamplerState S, float2 q)
{
    const float3 f = Around(T, S, q);
    return Cut(f, Layer(f.x)).x;
}
// With what came down: cones and gullies in the rubble, heaps on the benches
float Shaped(Texture2D T, SamplerState S, float2 q, int k)
{
    const float2 d = Cut(Smooth(T, S, q), k);
    if (k <= 0) return 0.0;
    const float2 uv = (q - From) / Wide;
    const float high = min(1.0, (Cuts[k] - Cuts[k - 1]) / 45.0);
    return d.x - 2.6 * high * d.y * (Ridges(uv, 190, 5, 301) - 0.35) - 0.55 * (1.0 - d.y) * (Ridges(uv + 0.37, 330, 3, 311) - 0.35) - 0.35 * Fbm(uv, 520, 3, 321);
}
// How much of the light from this direction gets to a point: 0 to 1
float Free(Texture2D T, SamplerState S, float3 p, float3 to, float most, int steps, float soft)
{
    float t = 0.9, clear = 1.0;
    const float grow = pow(most / t, 1.0 / steps);
    for (int i = 0; i < steps; i++)
    {
        const float3 q = p + to * t;
        const float h = length(q) - PLANET;
        if (h > 1.0) break;
        const float wide = soft * t + 0.35;
        clear = min(clear, saturate(0.5 + 0.5 * (h + Deep(T, S, Ground(q))) / wide));
        if (clear <= 0.0) break;
        t = max(t * grow, t + 0.4);
    }
    return clear * clear * (3.0 - 2.0 * clear);
}
'''
LIT_OUT = '''
const float2 q = From + UV * Wide;
const int k = Layer(Smooth(Field, FieldSampler, q).x);
if (k <= 0) return float3(0.57735, 1.0, 0.5);
const float3 up = Up(q);
const float3 e1 = normalize(ToRight - up * dot(ToRight, up)), e2 = normalize(ToFront - up * dot(ToFront, up));
const float e = 0.45, deep = Shaped(Field, FieldSampler, q, k);
const float du = (Shaped(Field, FieldSampler, q + float2(e, 0.0), k) - Shaped(Field, FieldSampler, q - float2(e, 0.0), k)) / (2.0 * e);
const float dv = (Shaped(Field, FieldSampler, q + float2(0.0, e), k) - Shaped(Field, FieldSampler, q - float2(0.0, e), k)) / (2.0 * e);
const float3 n = normalize(up + du * e1 + dv * e2);         // deeper on this side: it leans over to it
const float3 p = up * (PLANET - deep) + n * 0.7;
const float3 to = normalize(LAMP_IS - p);
const float sun = max(dot(n, to), 0.0) / max(dot(up, to), 0.05) * Free(Field, FieldSampler, p, to, 900.0, 130, 0.035);
float open_ = 0.0;
for (int i = 0; i < 40; i++)
{
    const float a = 6.2831853 * (i + 0.5) / 40.0;
    open_ += 0.025 * Free(Field, FieldSampler, p, normalize(e1 * cos(a) + e2 * sin(a) + (i % 2 ? 0.35 : 0.80) * n), 260.0, 26, 0.20);
}
const float side = max(0.25 + 0.75 * dot(n, COUNTER_IS), 0.0) / max(0.25 + 0.75 * dot(up, COUNTER_IS), 0.05) * (0.35 + 0.65 * Free(Field, FieldSampler, p, COUNTER_IS, 400.0, 40, 0.08));
return float3(sqrt(saturate(sun / 3.0)), open_, saturate(side * 0.5));
'''


def field_texture():
    """What raw_level() says, every 2 km, as a picture with 16 bits. Only LIT needs it."""
    nu, nv = round(LIT_SIZE[0] / FIELD_CELL), round(LIT_SIZE[1] / FIELD_CELL)
    rows = []
    for j in range(nv):
        v, row = LIT_AT[1] + (j + 0.5) * FIELD_CELL, [0]
        words = array.array('H')
        for i in range(nu):
            u = LIT_AT[0] + (i + 0.5) * FIELD_CELL
            f = raw_level(u, v, TEETH)
            slide, bumps = (_slides(u, v), 2.6 * noise(u / 40, v / 40, 1.1) + 1.3 * noise(u / 13, v / 13, 2.7)) if f > -1.0 else (0.0, 0.0)
            words.extend((round(65535 * min(1.0, max(0.0, (f + 3) / 13))), round(65535 * slide), round(65535 * min(1.0, max(0.0, (bumps + 4) / 8)))))
        words.byteswap()                                                    # PNG wants the large half first
        rows.append(b'\0' + words.tobytes())

    def part(kind, content):
        return struct.pack('>I', len(content)) + kind + content + struct.pack('>I', zlib.crc32(kind + content))
    folder = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'Textures/'
    os.makedirs(folder, exist_ok=True)
    file = folder + 'Planet2_Field.png'
    with open(file, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', nu, nv, 16, 2, 0, 0, 0)) + part(b'IDAT', zlib.compress(b''.join(rows), 4)) + part(b'IEND', b''))
    task = unreal.AssetImportTask()
    task.filename, task.destination_path, task.destination_name = file, TEXTURES, 'T_Temp_Planet2_Field'
    task.automated = task.replace_existing = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = lib.load_asset(f'{TEXTURES}/T_Temp_Planet2_Field')
    for key, value in (('compression_settings', unreal.TextureCompressionSettings.TC_HDR_F32), ('srgb', False), ('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS), ('never_stream', True),
                       ('address_x', unreal.TextureAddress.TA_CLAMP), ('address_y', unreal.TextureAddress.TA_CLAMP)):
        texture.set_editor_property(key, value)
    unreal.SystemLibrary.execute_console_command(build_textures.world, 'Editor.AsyncTextureCompilationFinishAll')       # or a grey square would be drawn
    if (texture.blueprint_get_size_x(), texture.blueprint_get_size_y()) != (nu, nv):
        raise RuntimeError('the field has the wrong size')
    return texture


def paint_light():
    field = field_texture()
    where = dict(FROM_U=LIT_AT[0], FROM_V=LIT_AT[1], WIDE_U=LIT_SIZE[0], WIDE_V=LIT_SIZE[1], ORIGIN_IS=ORIGIN, RIGHT_IS=RIGHT, FORWARD_IS=FORWARD, PLANET=RADIUS, FIELD_KM=FIELD_CELL,
                 LAMP_IS=sub(LAMP_AT, CENTER), COUNTER_IS=COUNTER)
    functions = shader(LIT.replace('CUTS', ', '.join(map(str, DEPTHS))).replace('LAST_ONE', str(LAST)), **where)
    build_textures.build('T_Planet2_Lit', 4096, '\nstatic const float Size = 4096.0;\n' + functions, shader(LIT_OUT, **where), textures={'Field': field})
    texture = lib.load_asset(f'{TEXTURES}/T_Planet2_Lit')
    for key in ('address_x', 'address_y'):                                  # beyond it nothing changes
        texture.set_editor_property(key, unreal.TextureAddress.TA_CLAMP)
    lib.save_loaded_asset(texture)
    lib.delete_asset(f'{TEXTURES}/T_Temp_Planet2_Field')


# --- Materials -------------------------------------------------------------------------------------------------------

def shader(text, **values):
    for key, value in sorted(values.items(), key=lambda v: -len(v[0])):
        text = text.replace(key, number(value))
    return text


# How much of something gets through the mist, and what one sees instead. Everything out there uses the same, so it all fades into the same background
MIST = shader(giant.MIST[:giant.MIST.index('// Random shade')] + '''
// A share of the noise repeats nowhere near, so two octaves are enough for something this soft
float3 PlanetMist(float3 d)
{
    float lamp = 1.0 - dot(d, LAMP_WAY);
    float high = d.z + 0.30;
    float level = exp(-high * high / 0.55);
    float bank = GiantNoise(d * float3(3.0, 3.0, 11.0)) + 0.5 * GiantNoise(d * float3(7.0, 7.0, 31.0) + 5.0);
    float3 c = MIST_DARK + MIST_PALE * level * (1.0 + 0.16 * bank);
    c += MIST_WARM * (0.55 * exp(-lamp / 0.010) + 0.42 * exp(-lamp / 0.075) + 0.13 * exp(-lamp / 0.42));
    return c;
}
// `way` in km
float PlanetClear(float way, float3 d)
{
    float low = smoothstep(-0.45, -0.98, d.z);                          // down there it is thicker
    return exp(-MIST_THICK * pow(max(way, 0.001), 0.62) * (1.0 + 1.6 * low));
}
// Light in the mist between here and the ground, `at` in km from the eye. Only on the day side, and nothing close has it: that is what separates the towers from the planet
float3 PlanetHaze(float3 at)
{
    float3 to = LAMP_PLACE - at;
    float far = length(to);
    float day = smoothstep(-0.05, 0.42, dot(normalize(at - PLANET_AT), to) / far) * min(1.0, 1500.0 / far);
    return HAZE_COLOR * day * smoothstep(120.0, 480.0, length(at));
}
// What is left of the air: a thin bright line over the round edge, on the side of the lamp
float3 PlanetAir(float3 d)
{
    float along = dot(d, PLANET_MIDDLE);
    float3 beside = d * along - PLANET_MIDDLE;
    float b = length(beside);
    float side = 0.10 + 0.90 * smoothstep(-0.55, 0.75, dot(beside / max(b, 0.001), LAMP_BESIDE));
    float h = max(b - 1.0, 0.0);
    return AIR_COLOR * side * step(0.0, along) * (0.85 * exp(-h / 0.0036) + 0.30 * exp(-h / 0.016));
}
// How far this direction passes over the round edge, 1 is as much as the planet is thick to its middle
float PlanetOver(float3 d)
{
    return max(length(d * dot(d, PLANET_MIDDLE) - PLANET_MIDDLE) - 1.0, 0.0);
}
''', LAMP_WAY=unit(LAMP_AT), LAMP_PLACE=LAMP_AT, PLANET_AT=CENTER, HAZE_COLOR=HAZE, MIST_DARK=MIST_DARK, MIST_PALE=MIST_PALE, MIST_WARM=MIST_WARM, MIST_THICK=MIST_THICK,
    PLANET_MIDDLE=scaled(CENTER, 1 / RADIUS), LAMP_BESIDE=unit(sub(LAMP_AT, scaled(DOWN, dot(LAMP_AT, DOWN)))), AIR_COLOR=AIR)

# `True`: from the eye to the real place, in km. `At`: 1000 km on the ground. `Light`: sun, openness. `More`: light from the other side, km below the old surface.
# `Warm`, `Cold`: when the lights get here, how many there are. `Wake`: how far the light has come.
GROUND = shader('''
const float Dist = length(True);
const float3 Dir = True / Dist;
const float Pixel = 2.0 * Dist * ResolvedView.ViewSizeAndInvSize.z / ResolvedView.ViewToClip[0][0];     // km
const float Deep = More.y;
const float3 N = normalize(Normal);
const float3 Middle = normalize(True - PLANET_AT);      // straight up from the ground
const float Flat = smoothstep(0.55, 0.8, abs(dot(N, Middle)));     // 1 on steps, 0 on cliffs
const float Old = 1.0 - smoothstep(0.2, 0.9, Deep);
// Seen from above a cliff is only a line, and what is painted from there would hang down it in streaks. So its paint goes on outwards with the depth, as if the cliff were folded flat
const float2 On = At + step(Flat, 0.5) * 0.001 * Deep * float2(dot(N, TO_RIGHT), dot(N, TO_FRONT));

float2 q1 = On * ROCK_SCALE;
float2 q2 = float2(On.x * 0.281 - On.y * 0.173, On.x * 0.173 + On.y * 0.281) + 0.37;
float3 rock = SAMPLE(Rock, q1, ROCK_SCALE).rgb;
float3 broad = SAMPLE(Rock, q2, 0.33).rgb;
float3 fine = SAMPLE(Rock, float2(On.x * 2.71 + On.y * 3.13, On.x * 3.13 - On.y * 2.71) + 0.11, 4.14).rgb;
float3 mid = SAMPLE(Rock, float2(On.x * 1.31 - On.y * 1.87, On.x * 1.87 + On.y * 1.31) + 0.63, 2.28).rgb;
// The small ones come in patches, or one would see that they repeat
const float Patch = 0.55 + 0.9 * broad.b;
float slope = 1.5 * (rock.r - 0.5) + 0.5 * (broad.r - 0.5) + Patch * (1.1 * (mid.r - 0.5) + 1.7 * (fine.r - 0.5));

// The old surface: pale dust in the plains, dark rock where it was blown away
// Only what is small on the screen: the large spots of these two would repeat all over the planet
const float2 mid_at = float2(On.x * 1.31 - On.y * 1.87, On.x * 1.87 + On.y * 1.31) + 0.63, fine_at = float2(On.x * 2.71 + On.y * 3.13, On.x * 3.13 - On.y * 2.71) + 0.11;
// The level is not left to the graphics card: where it shades coarser, at the edge of one eye, it would take away other spots than in the other eye
const float small = 4.0 + log2(4096.0 * 0.001 * Pixel);
const float crisp = Patch * (1.0 * (mid.g - Texture2DSampleLevel(Rock, RockSampler, mid_at, small + log2(2.28)).g) + 1.3 * (fine.g - Texture2DSampleLevel(Rock, RockSampler, fine_at, small + log2(4.14)).g));
float pale = saturate(0.5 + 1.10 * (broad.g - 0.5) + 0.85 * (rock.g - 0.5) + crisp);
float3 color = lerp(DUST_COLOR, SOIL_COLOR, smoothstep(0.05, 0.50, pale));
color = lerp(color, SALT_COLOR, smoothstep(0.42, 0.85, pale));
color = lerp(color, float3(0.700, 0.660, 0.580), 0.8 * smoothstep(0.62, 0.95, broad.b + 0.4 * (rock.b - 0.5)) * smoothstep(0.4, 0.8, pale));

float4 plot = SAMPLE(Works, On * WORKS_SCALE, WORKS_SCALE);
float4 spot = SAMPLE(Works, float2(On.x * 5.9 - On.y * 4.3, On.x * 4.3 + On.y * 5.9) + 0.29, 7.3);
float2 seam_at = On * 5.1;
float2 thin_at = float2(On.x - On.y, On.x + On.y) * 12.0 + 0.4;
GRADIENTS
BRANCH if (Old < 0.999)
{
    // Every depth has its own rock. In the cliffs it is broken in every direction: fine level lines would look like cut wood, and flicker
    float3 cut = lerp(float3(0.42, 0.345, 0.262), float3(0.355, 0.235, 0.155), smoothstep(5.0, 24.0, Deep));
    cut = lerp(cut, float3(0.262, 0.152, 0.106), smoothstep(45.0, 105.0, Deep));
    cut = lerp(cut, float3(0.172, 0.118, 0.102), smoothstep(125.0, 205.0, Deep));
    cut = lerp(cut, float3(0.122, 0.112, 0.122), smoothstep(230.0, 320.0, Deep));
    float3 seams = SAMPLE_IN(Rock, seam_at, 6.0).rgb;
    float3 thin = SAMPLE_IN(Rock, thin_at, 20.0).rgb;
    float cliff = 0.45 + 1.1 * seams.g + 0.8 * (thin.b - 0.5);
    float step_ = 0.42 + 0.72 * plot.r + 0.55 * (spot.r - 0.5) + 0.5 * (rock.g - 0.5);
    cut *= lerp(max(cliff, 0.15), max(step_, 0.15), Flat);
    cut *= 1.0 + BENCH_TONES * sin(Deep * 0.058 + 1.6 * broad.g + 0.9);     // slowly, so that neighbouring benches differ and no slope gets stripes
    cut = lerp(cut, dot(cut, float3(0.33, 0.33, 0.33)), 0.35 * rock.b);
    color = lerp(cut, color, Old);
}
// What the holes change, see LIT. A cliff has its light from the mesh
float3 lit = SAMPLE(Lit, (At * 1000.0 - LIT_FROM) / LIT_WIDE, 1.0).rgb;
lit = lerp(float3(1.0, 1.0, 1.0), float3(3.0 * lit.r * lit.r, lit.g, 2.0 * lit.b), Flat);
float sun = Light.x * lit.r;
float sunlit = saturate(sun + slope * lerp(0.16, RELIEF_DEPTH, Old) * smoothstep(0.0, 0.34, sun) * Flat);
float openness = Light.y * lit.g;
float open_ = openness * openness;
float3 light = SUN_COLOR * sunlit + FILL_COLOR * (0.35 + 0.65 * open_) + COUNTER_COLOR * More.x * lit.b * (1.0 + 1.4 * slope * Flat);
color *= light;

// Lights of the work. A few keep watch before the lever, and then they come on in the order in which the line gets there
float t0 = Wake - Warm.x, t1 = Wake - Cold.x;
float on0 = smoothstep(0.0, 0.010, t0), on1 = smoothstep(0.0, 0.010, t1);
float flash0 = on0 * exp(-max(t0, 0.0) / 0.012), flash1 = on1 * exp(-max(t1, 0.0) / 0.014);
float net = plot.g * 0.55 + spot.g * 0.38;
float lamps = plot.b * 1.25 + spot.b * 0.85;
net *= lerp(0.25, 1.0, Flat);
lamps *= lerp(0.25, 1.0, Flat);
float many0 = Warm.y * Warm.y, many1 = Cold.y * Cold.y;
float kind = smoothstep(0.42, 0.60, broad.b + 0.5 * (rock.b - 0.5));
float3 tint = lerp(float3(1.0, 0.52, 0.18), float3(1.0, 0.80, 0.52), kind);
float watch = 0.10 * smoothstep(0.25, 0.8, Warm.y) * lamps;
color += tint * (watch + (on0 * (0.55 + 0.45 * lamps) + 1.3 * flash0) * many0 * (net + lamps)) * WARM_LIGHTS;
color += float3(0.60, 0.84, 1.0) * (on1 * (0.55 + 0.45 * lamps) + 1.3 * flash1) * many1 * (net + 1.2 * lamps) * COLD_LIGHTS;
// Along the foot of the cliffs, where the machines work. There the sky is half hidden, that is how one finds it
float foot = Flat * (1.0 - Old) * smoothstep(0.50, 0.10, openness) * (0.25 + 0.75 * plot.r * plot.r) * FOOT_GLOW;
color += tint * foot * (0.10 * smoothstep(0.1, 0.6, Warm.y) + (on0 + flash0) * smoothstep(0.02, 0.60, Warm.y)) + float3(0.60, 0.84, 1.0) * foot * on1 * smoothstep(0.05, 0.70, Cold.y);
// and what they shine on
color += (0.05 + color) * (tint * many0 * (0.10 * on0 + 0.55 * flash0) + float3(0.5, 0.75, 1.0) * many1 * (0.08 * on1 + 0.45 * flash1));

float away = 1.0 - saturate(-dot(Middle, Dir));
float rim = away * away * away * away * away * away * away * away;
return lerp(PlanetMist(Dir) + PlanetHaze(True), color, PlanetClear(Dist, Dir) * exp(-Deep / DEEP_MIST)) + PlanetAir(Dir) * rim * rim * lerp(0.6, 1.0, Old);     // the air is in front of the holes too
'''.replace('LIT_FROM', f'float2({LIT_AT[0]}, {LIT_AT[1]})').replace('LIT_WIDE', f'float2({LIT_SIZE[0]}, {LIT_SIZE[1]})'), TO_RIGHT=RIGHT, TO_FRONT=FORWARD, PLANET_AT=CENTER, ROCK_SCALE=1000 / ROCK_TILE, WORKS_SCALE=1000 / WORKS_TILE, SUN_COLOR=SUN, FILL_COLOR=FILL, COUNTER_COLOR=COUNTER_LIGHT, WARM_LIGHTS=LIGHTS_WARM, COLD_LIGHTS=LIGHTS_COLD,
    DUST_COLOR=DUST, SOIL_COLOR=SOIL, SALT_COLOR=SALT, RELIEF_DEPTH=RELIEF, DEEP_MIST=HAZE_DEEP, BENCH_TONES=BENCHES, FOOT_GLOW=FOOT_LIGHT)

SKY = '''
const float3 Dir = normalize(True);
return PlanetMist(Dir) + PlanetAir(Dir);
'''


# How everything gets onto the screen. `way` and the result in cm. Up to 1 km it stays where it is, then the way is pressed together: towers up to 3.3 km, the planet from there to
# 17.9 km with the same factor everywhere, so that it keeps its shape, and what stands behind it just in front of the mist
NEAR = shader('''
float PlanetNear(float way)
{
    float km = way / 100000.0;
    float shown = km < 1.0 ? km : km < 480.0 ? 1.0 + LOG_PART * log(km) : km < 2600.0 ? km / SHRINK_BY : 2600.0 / SHRINK_BY + 0.45 * (1.0 - 2600.0 / km);
    return shown * 100000.0;
}
''', LOG_PART=(480 / SHRINK - 1) / math.log(480), SHRINK_BY=SHRINK)

# Vertex shader of everything solid. `World`: relative to the camera
MOVE = '''
float3 Away = World - ResolvedView.TranslatedWorldCameraOrigin;
float Far = max(length(Away), 1.0);
Real = Away / 100000.0;
return Folded > 0.5 ? -Away : Away * (PlanetNear(Far) / Far - 1.0);
'''
MOVE_SKY = MOVE.replace('PlanetNear(Far)', number(FAR_WALL * KM))

# `Data`: brightness of the surface, and when its lamps come on. From 1 on it is a lamp
STRUCTURE = shader('''
const float Dist = length(True);
const float3 Dir = True / Dist;
const float Pixel = 200000.0 * Dist * ResolvedView.ViewSizeAndInvSize.z / ResolvedView.ViewToClip[0][0];     // cm
const float3 N = normalize(Normal);
const float3 Sunwards = normalize(LAMP_PLACE - True);
// What stands close is dirty and gets less of the light, and its dark sides are not as dark. It is lost with the distance, or the far ones would not get paler one after the other
const float Close = Data.y < -1.5 && Data.x < 1.0 ? 1.0 - smoothstep(3.0, 30.0, Dist) : 0.0;
float3 Color = Data.x * (SUN_COLOR * lerp(0.42, 0.20, Close) * saturate(dot(N, Sunwards)) + SHINE_COLOR * saturate(0.25 + 0.75 * dot(N, TO_PLANET))
    + FILL_COLOR * lerp(float3(1.0, 1.0, 1.0), float3(1.7, 1.4, 1.1), Close) * (0.75 + 0.35 * N.z));
// Panels in panels, at every distance the three sizes that can just be seen. A size fades in before the last one is gone
float2 At = abs(N.x) > 0.7 ? Pos.yz : abs(N.y) > 0.7 ? Pos.xz : Pos.xy;
float Size = log(max(Pixel, 0.02) * 4.0) / 1.6094379;
float First = floor(Size);
float Shade = 1.0, Busy = 1.0;
// From 12 km on there are no large plates any more: a plate as wide as a tower makes the tower as small as a box
const float Tall = smoothstep(12.0, 25.0, Dist);
for (int k = Data.y < -5.5 ? -1 : 3; k >= 0; k--)
{
    float Panel = pow(5.0, First + k);
    float Seen = (k == 0 ? 1.0 - (Size - First) : 1.0) * lerp(1.0, k == 3 ? 0.0 : k == 2 ? 0.15 : k == 1 ? 0.60 : 1.0, Tall);
    float2 q = At / Panel;
    q.x += 0.37 * floor(q.y / 1.6);                 // rows are shifted
    float2 Cell = float2(floor(q.x), floor(q.y / 1.6));
    float2 In = float2(q.x - Cell.x, q.y / 1.6 - Cell.y);
    float2 Edge = min(In, 1.0 - In) * float2(1.0, 1.6);
    float Seam = 1.0 - saturate((min(Edge.x, Edge.y) - 0.012) / max(Pixel / Panel, 0.02));
    int Salt = int(First) + k + 40;
    float Tone = GiantHash(int3(int(Cell.x), int(Cell.y), Salt));
    Shade *= 1.0 + Busy * Seen * (lerp(0.38, 0.26, Close) * (Tone - 0.5) - 0.30 * Seam + (Tone > 0.94 ? -0.55 : 0.0));
    if (GiantHash(int3(int(Cell.x), int(Cell.y), Salt + 57)) > lerp(0.42, 0.30, Close)) Busy *= lerp(0.12, 1.0, k > 0 ? Tall : 0.0);     // stays one large plate
}
if (Data.y < -5.5)
{
    const float Km = Pixel / 100000.0 / max(abs(dot(N, Dir)), 0.15);
    for (int i = 0; i < 3; i++)
    {
        const float2 Plate = (i == 0 ? float2(64.0, 13.0) : i == 1 ? float2(17.0, 6.5) : float2(4.6, 3.1));
        const float Fine = smoothstep(1.2, 4.0, Plate.x / Km);                  // gone before it is as small as a pixel
        const float2 q = Grid / Plate, c = floor(q), e = min(q - c, 1.0 - q + c) * Plate / max(Km, 0.35);
        const float Tone = GiantHash(int3(int(c.x), int(c.y), 90 + i));
        Shade *= 1.0 + Fine * (0.34 * (Tone - 0.5) - 0.26 * (1.0 - saturate(e.x)) - (Tone > 0.93 ? 0.30 : 0.0));
    }
}
Color *= Shade;
if (Close > 0.0)
{
    float Much = Data.y < -3.5 ? 14.0 : 1.0;        // a tower far away has wider stains
    float3 Spot = Pos / Much;
    const float Skim = Pixel / Much / max(abs(dot(N, Dir)), 0.12);      // along a wall one looks past, a pixel covers more of it. Stains smaller than that are only noise
    // Soft clouds of 60 m looked like a picture out of focus, so far away every plate of 27 x 17 m has one tone. Not along the normal: a wall right between two cells would flicker
    if (Much > 1.0) Spot = lerp((floor(Spot / float3(190.0, 190.0, 120.0)) + 0.5) * float3(190.0, 190.0, 120.0), Spot, step(0.7, abs(N)));
    const float Cloud = GiantNoise(Spot * float3(0.00050, 0.00050, 0.00028) + float3(3.0, 0.0, 0.0)) * saturate(1.6 - Skim / 700.0);
    const float Grime = GiantNoise(Spot * float3(0.0023, 0.0023, 0.0012) + float3(0.0, 0.0, 9.0)) * saturate(1.6 - Skim / 140.0);
    float Dirt = 0.80 + 0.42 * Cloud + 0.20 * Grime;
    const float Crisp = Much > 1.0 ? 0.0 : saturate((Pixel - 8.0) / 22.0);
    if (Crisp > 0.0)                                // from about 100 m on the same clouds alone are a picture out of focus. There they have a border, and the border has detail
    {
        const float Torn = Cloud + 0.60 * Grime + 0.35 * GiantNoise(Spot * float3(0.0078, 0.0078, 0.0036) + float3(5.0, 0.0, 2.0)) * saturate(1.6 - Skim / 45.0);
        Dirt = lerp(Dirt, 0.80 + 0.26 * (smoothstep(-0.07, 0.11, Torn) - 0.5) * saturate(1.6 - Skim / 700.0) + 0.10 * Grime, Crisp);
    }
    float3 Glow = 0.0;
    if (abs(N.z) < 0.5)
    {
        // On a tower far away they are short, or it looks like a picture that was pulled over it
        const float2 Drawn = Much > 1.0 ? float2(48.0, 230.0) : float2(34.0, 1300.0);
        float Fine = GiantNoise(float3(At / Much / Drawn, 7.5)) * saturate(1.4 - Pixel / Much / 22.0);
        float Wide = GiantNoise(float3(At / Much / (Much > 1.0 ? float2(260.0, 420.0) : float2(230.0, 2100.0)), 11.5)) * saturate(1.6 - Pixel / Much / 110.0);
        // Far away a soft streak looks like a picture that was moved, so there what ran down has an edge
        const float Ran = Much > 1.0 ? smoothstep(0.02, 0.14, Fine) * smoothstep(-0.10, 0.10, Wide) : saturate(0.35 + Fine) * saturate(0.35 + 1.5 * Wide);
        Dirt *= 1.0 - (Much > 1.0 ? 0.24 : 0.52) * Ran;
        if (Data.y < -4.5 && Pixel < 900.0)
        {
            // Openings of 7 x 6 m in bays of 13 x 11 m, a belt every sixth floor, a pier every fifth bay. Whole parts of a wall stay closed
            const float2 Bay = float2(1300.0, 1100.0);
            const float2 q = At / Bay, Soft = Pixel / Bay;
            const float2 Cell = floor(q), In = q - Cell;
            const float2 Block = floor(Cell / float2(5.0, 6.0)), Of = Cell - Block * float2(5.0, 6.0);
            const float Kind = GiantHash(int3(int(Block.x), int(Block.y), 81)), One = GiantHash(int3(int(Cell.x), int(Cell.y), 83));
            const float Sharp = saturate(2.0 - Pixel / 450.0);
            float Pane = saturate((0.27 - abs(In.x - 0.5)) / Soft.x + 0.5) * saturate((0.27 - abs(In.y - 0.5)) / Soft.y + 0.5) * Sharp;
            Pane *= Kind > 0.30 && One > 0.12 && Of.x > 0.5 && Of.y > 0.5 ? 1.0 : 0.0;
            const float Belt = Of.y < 0.5 ? saturate((0.24 - abs(In.y - 0.5)) / Soft.y + 0.5) * Sharp : 0.0, Pier = Of.x < 0.5 ? saturate((0.20 - abs(In.x - 0.5)) / Soft.x + 0.5) * Sharp : 0.0;
            Dirt *= (1.0 - 0.62 * Pane) * (1.0 + 0.24 * max(Belt, Pier));
            if (Kind > 0.80 && One > 0.45) Glow = float3(1.0, 0.80, 0.55) * 0.20 * Pane * (0.5 + One) * smoothstep(0.0, 0.004, Wake - 0.07 - 0.04 * GiantHash(int3(int(Block.x), int(Block.y), 84)));
        }
        if (Data.y > -2.5 && Pixel < 48.0)
        {
            const float2 Window = float2(105.0, 390.0);             // of the way from one to the next
            float2 q = At / Window;
            float2 Cell = floor(q);
            float2 In = q - Cell;
            float2 Soft = Pixel / Window;
            int Part = int(floor(Cell.x / 5.0));
            float Kind = GiantHash(int3(Part, int(Cell.y), 71));
            float One = GiantHash(int3(int(Cell.x), int(Cell.y), 73));
            float Lived = GiantHash(int3(int(floor(Cell.x / 20.0)), int(floor(Cell.y / 3.0)), 72));
            float Pane = saturate((0.17 - abs(In.x - 0.5)) / Soft.x + 0.5) * saturate((0.20 - abs(In.y - 0.52)) / Soft.y + 0.5) * saturate(2.2 - Pixel / 22.0);
            Pane *= Lived > 0.45 && Kind > 0.45 && One > 0.35 ? 1.0 : 0.0;
            Dirt *= (1.0 - 0.72 * Pane) * (1.0 - 0.30 * saturate((0.018 - abs(In.y - 0.06)) / Soft.y + 0.5) * saturate(2.2 - Pixel / 16.0));     // and a line per floor
            if (Kind > 0.90)                                        // they come on with the lamps on the same wall, the close ones first
            {
                float From = 0.010 + 0.009 * log2(max(Dist, 0.03) / 0.03) + 0.03 * GiantHash(int3(Part, int(Cell.y), 74));
                Glow = float3(1.0, 0.56, 0.20) * 0.34 * Pane * (0.6 + 0.8 * One) * smoothstep(0.0, 0.004, Wake - From);
            }
        }
    }
    Color = lerp(Color, Color * max(Dirt, 0.08) * float3(1.0, 0.93, 0.84), Close) + Glow * Close;
}
if (Data.x >= 1.0) Color = lerp(float3(0.020, 0.018, 0.016), float3(1.0, 0.86, 0.62) * (Data.x - 1.0), smoothstep(0.0, 0.006, Wake - Data.y));
// What stands beyond the round edge stands behind the air over it: there it fades into the sky, and the bright line goes on in front of it. Without this it seems cut off there
const float Beyond = smoothstep(2440.0, 2560.0, Dist);
const float Veil = Beyond * exp(-PlanetOver(Dir) / 0.045);
return lerp(PlanetMist(Dir) + PlanetHaze(True) * (1.0 - Veil), Color, PlanetClear(Dist, Dir) * (1.0 - Veil)) + PlanetAir(Dir) * Beyond;
''', LAMP_PLACE=LAMP_AT, SUN_COLOR=SUN, SHINE_COLOR=(0.115, 0.086, 0.056), FILL_COLOR=FILL, TO_PLANET=DOWN)

# Points and lines of light. `Corner`: corner of a point, or side and km along a line. `Data`: size in km, strength. `When`: time, color. `Way`: direction of a line
SPARK_MOVE = '''
float3 Away = World - ResolvedView.TranslatedWorldCameraOrigin;
float Far = max(length(Away), 1.0);
float3 Dir = Away / Far;
float Pixel = 2.0 * Far * ResolvedView.ViewSizeAndInvSize.z / ResolvedView.ViewToClip[0][0];
float Real = Data.x * 100000.0;
float Size = max(Real, LEAST * Pixel);
float On = smoothstep(0.0, 0.004, Wake - When.x);
float Flash = On * exp(-max(Wake - When.x, 0.0) / 0.010);
Bright = Data.y * pow(max(Real, 0.25 * Pixel) / Size, POWER) * PlanetClear(Far / 100000.0, Dir) * (On + 2.6 * Flash);
Tint = When.y < 0.5 ? float3(1.0, 0.53, 0.19) : When.y < 1.5 ? float3(1.0, 0.83, 0.58) : When.y < 2.5 ? float3(0.55, 0.80, 1.0) : float3(1.0, 0.16, 0.06);
AROUND
float Near = PlanetNear(Far) * 0.994;            // a little in front of the ground it lies on
return Folded > 0.5 || Wake < When.x ? -Away : Dir * Near + Aside * Size * PlanetNear(Far) / Far - Away;
'''
POINT_AROUND = '''
float3 Right = cross(float3(0.0, 0.0, 1.0), Dir);
Right = dot(Right, Right) > 0.000001 ? normalize(Right) : float3(0.0, 1.0, 0.0);
float3 Aside = Right * Corner.x + cross(Dir, Right) * Corner.y;
'''
LINE_AROUND = '''
float3 Aside = cross(Dir, normalize(Way));
Aside = Aside / max(length(Aside), 0.001) * Corner.x;
'''
POINT_LOOK = '''
float R = saturate(1.0 - dot(Corner, Corner));
return Tint * Bright * R * R;
'''
# Something always travels on the lines
LINE_LOOK = '''
float R = 1.0 - abs(Corner.x);
float run = frac(Corner.y / 210.0 - 0.055 * ResolvedView.GameTime);
float second = frac(Corner.y / 137.0 - 0.083 * ResolvedView.GameTime);
float beads = 0.55 + 1.5 * exp(-run * 9.0) + 0.9 * exp(-second * 14.0);
return Tint * Bright * R * R * beads;
'''

# Behind the closed blinds: only light, nothing to see. It hides everything until they open
VEIL = '''
float2 p = At * 2.0 - 1.0;
return float3(1.0, 0.80, 0.52) * (0.55 + 0.35 * (1.0 - At.x) + 0.25 * At.y) * 0.8;
'''


def once(key, text):
    """The engine writes a node with a movement down twice, for this picture and the last one, and what stands in front of it as well."""
    return f'#ifndef STRATUM_{key}\n#define STRATUM_{key}\n{text}\n#endif\n'


def finished(mat, result, name, moved=None):
    if not mel.connect_material_property(result, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f'{name}: the color was not connected')
    if moved and not mel.connect_material_property(moved, '', unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
        raise RuntimeError(f'{name}: the movement was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


F1, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3


def extra_outputs(**kinds):
    found = []
    for key, kind in kinds.items():
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', key)
        o.set_editor_property('output_type', kind)
        found.append(o)
    return found


def data(node, name, index, y):
    """A number that every actor sets for itself. 0 where nobody does."""
    return node(unreal.MaterialExpressionScalarParameter, -1400, y, parameter_name=name, default_value=0.0, use_custom_primitive_data=True, primitive_data_index=index), ''


def world(node):
    return node(unreal.MaterialExpressionWorldPosition, -1400, 0, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS), ''


def passed_on(node, name, source, pin, y):
    """From the vertex shader to the pixel shader"""
    n = node(unreal.MaterialExpressionVertexInterpolator, -700, y)
    if not mel.connect_material_expressions(source, pin, n, ''):
        raise RuntimeError(f'{name}: {pin or "a number"} was not passed on')
    return n, ''


def solid(name, code, uvs, position=False, textures=(), sky=False, **props):
    """Unlit, drawn where NEAR says. `uvs`: names of the UV channels."""
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, **props)
    moved = custom(node, MOVE_SKY if sky else MOVE, F3, extra_outputs(Real=F3), once('PLANET_NEAR', NEAR), World=world(node), Folded=data(node, 'Folded', 1, 200))
    inputs = {key: (node(unreal.MaterialExpressionTextureCoordinate, -1000, 300 + 80 * i, coordinate_index=i), '') for i, key in enumerate(uvs)}
    inputs['True'] = passed_on(node, name, moved, 'Real', 100)
    if not sky:
        inputs['Normal'] = node(unreal.MaterialExpressionVertexNormalWS, -1000, 800), ''
        inputs['Wake'] = data(node, 'Wake', 0, 900)
    if position:
        inputs['Pos'] = passed_on(node, name, node(unreal.MaterialExpressionLocalPosition, -1000, 1000), '', 1000)
    for i, key in enumerate(textures):
        asset = lib.load_asset(f'{TEXTURES}/T_Planet2_{key}')
        inputs[key] = node(unreal.MaterialExpressionTextureObject, -1000, 1100 + 200 * i, texture=asset, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''
        code = re.sub(rf'SAMPLE\({key}, (.+), [\d.]+\)', rf'Texture2DSample({key}, {key}Sampler, \1)', code)
        # Inside of a branch the graphics card can't find out by itself how small the texture is on the screen
        for at in re.findall(rf'SAMPLE_IN\({key}, (\w+),', code):
            code = code.replace('GRADIENTS', f'float2 {at}_x = ddx({at}), {at}_y = ddy({at});\nGRADIENTS')
        code = re.sub(rf'SAMPLE_IN\({key}, (\w+), [\d.]+\)', rf'Texture2DSampleGrad({key}, {key}Sampler, \1, \1_x, \1_y)', code)
    code = code.replace('GRADIENTS\n', '')
    if 'SAMPLE(' in code or 'SAMPLE_IN(' in code:
        raise RuntimeError(f'{name}: a texture is not connected')
    return finished(mat, custom(node, code, F3, (), once('PLANET_MIST', MIST), **inputs), name, moved)


def spark(name, line):
    # The only translucency pass that is drawn with MSAA
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=True,
                             translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF, use_translucency_vertex_fog=False)
    code = SPARK_MOVE.replace('AROUND', LINE_AROUND if line else POINT_AROUND).replace('LEAST', '1.1' if line else '1.7').replace('POWER', '1.0' if line else '1.6')
    inputs = {key: (node(unreal.MaterialExpressionTextureCoordinate, -1400, 100 + 80 * i, coordinate_index=i), '') for i, key in enumerate(('Corner', 'Data', 'When'))}
    if line:
        inputs['Way'] = node(unreal.MaterialExpressionVertexNormalWS, -1400, 500), ''
    moved = custom(node, code, F3, extra_outputs(Bright=F1, Tint=F3), once('PLANET_MIST', MIST) + once('PLANET_NEAR', NEAR), World=world(node), Folded=data(node, 'Folded', 1, 600), Wake=data(node, 'Wake', 0, 700), **inputs)
    look = custom(node, LINE_LOOK if line else POINT_LOOK, F3, Corner=(node(unreal.MaterialExpressionTextureCoordinate, -700, 700, coordinate_index=0), ''),
                  Bright=passed_on(node, name, moved, 'Bright', 500), Tint=passed_on(node, name, moved, 'Tint', 600))
    return finished(mat, look, name, moved)


# --- Build -------------------------------------------------------------------------------------------------------------------

class Layers(Solid):
    """Hands finished buffers with more than two UV channels to static_mesh(), in cm in the coordinates of the place."""

    def __init__(self, buffers, scale=KM, offset=EYE):
        super().__init__(buffers)
        self.scale, self.offset = scale, offset

    def mesh(self, error=0.0, meters=False):
        m, b = unreal.new_object(unreal.DynamicMesh), self.buffers
        vertices = b.vertices if self.scale == 1 and not any(self.offset) else [plus(scaled(v, self.scale), self.offset) for v in b.vertices]
        unreal.GeometryScript_UVs.set_num_uv_sets(m, 2 + len(getattr(b, 'more', ())))
        append_buffers(m, vertices, b.normals, b.triangles, b.a, b.b, *getattr(b, 'more', ()))
        return m


def sky_mesh():
    """Half a ball around the place, open towards the back: nobody who looks back from the place before can see it."""
    out, n, m = Buffers(), 48, 32
    rows = []
    for j in range(m + 1):
        away = math.radians(97.0 * j / m)
        rows.append([out.vertex(scaled((math.cos(away), math.sin(away) * math.cos(math.tau * i / n), math.sin(away) * math.sin(math.tau * i / n)), 10.0), (-1.0, 0.0, 0.0)) for i in range(n)])
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            k = (i + 1) % n
            out.triangles += [(a[i], a[k], b[k]), (a[i], b[k], b[i])]
    return out


def paint():
    """The three textures, see PAINT and LIT"""
    importlib.reload(build_textures)
    place = dict(LIGHT_U=LIGHT_UV[0], LIGHT_V=LIGHT_UV[1])
    for key, functions, out in (('Rock', ROCK, ROCK_OUT), ('Works', WORKS, WORKS_OUT)):
        build_textures.build(f'T_Planet2_{key}', 4096, '\nstatic const float Size = 4096.0;\n' + functions, shader(out, **place))
    paint_light()


def parts(put):
    """Every mesh but the planet: put(name, material, buffers, in km from EYE or in cm of the place)"""
    warm, cold = warm_net(), cold_net()
    put('Far_Roads', 'lines', roads(warm, warm_time, AMBER, 1))
    put('Far_Towns', 'points', towns(warm, warm_time, (AMBER, AMBER, AMBER, WHITE), 2, 15))
    put('Far_Roads_Cold', 'lines', roads(cold, cold_time, COLD, 3, 2))
    put('Far_Towns_Cold', 'points', towns(cold, cold_time, (COLD, COLD, COLD, WHITE), 4, 12, 2.2))
    lines, line_lights = threads()
    built, lights = towers()
    put('Far_Towers', 'built', built)
    put('Far_Threads', 'built', lines)
    put('Far_Lamps', 'built', lamp_field())
    pillars, pillar_lights = cage()
    put('Far_Cage', 'built', pillars)
    wall, wall_lights = own_wall()
    machines, machine_lights = standing()
    put('Far_Wall', 'built', wall, False)
    # Points of the towers, the wall and the thread go together, lines are a mesh of their own
    points, running = Sparks(), Sparks()
    for source in (lights, pillar_lights, wall_lights, line_lights, machine_lights):
        for i in range(0, len(source.vertices), 4):
            into = running if source.normals[i] != (-1.0, 0.0, 0.0) else points
            k = len(into.vertices)
            for j in range(i, i + 4):
                into.vertex(source.vertices[j], source.normals[j], source.a[j], source.b[j])
                into.more[0].append(source.more[0][j])
            into.triangles += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    put('Far_Lights', 'points', points)
    put('Far_Runs', 'lines', running)
    put('Far_Machines', 'built', machines)
    put('Far_Arm', 'built', bright(arm(1.0)), None)             # 1 km, every one that turns has its own scale
    for i in range(MOVING):
        put(f'Far_Arm_Lamps_{i}', 'points', arm_lamps(SITES[i][2], EDGE_AT - 2.0 + 0.4 * i, 70 + i), None)


def build_materials():
    paint()
    materials = {
        'ground': solid('M_Planet2_Ground', GROUND, ('At', 'Light', 'More', 'Warm', 'Cold'), textures=('Rock', 'Works', 'Lit')),
        'built': solid('M_Planet2_Built', STRUCTURE, ('Data', 'Grid'), position=True),
        'sky': solid('M_Planet2_Sky', SKY, (), sky=True, two_sided=True),
        'points': spark('M_Planet2_Points', False),
        'lines': spark('M_Planet2_Lines', True),
    }
    mat, node = new_material('M_Planet2_Veil', shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    fold = custom(node, 'return Folded > 0.5 ? ResolvedView.TranslatedWorldCameraOrigin - World : float3(0.0, 0.0, 0.0);', F3, World=world(node), Folded=data(node, 'Folded', 1, 200))
    materials['veil'] = finished(mat, custom(node, VEIL, F3, At=(node(unreal.MaterialExpressionTextureCoordinate, -1000, 0), '')), 'M_Planet2_Veil', fold)
    return materials


def build():
    wanted = re.search(r'-Only=([\w+]+)', unreal.SystemLibrary.get_command_line())
    only = set(wanted.group(1).split('+')) if wanted else {'materials', 'ground', 'rest'}
    if only - {'materials', 'ground', 'rest'}:
        raise RuntimeError(f'-Only knows materials, ground and rest, not {sorted(only)}')
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    materials = build_materials() if 'materials' in only else {key: existing(f'M_Planet2_{key.capitalize()}') for key in ('ground', 'built', 'sky', 'points', 'lines', 'veil')}
    meshes = {}

    def put(name, material, buffers, km=True):
        """`km`: False if it is in cm of the place, None if it has an origin of its own"""
        name = f'SM_Planet2_{name}'
        shape = Layers(buffers) if km else Layers(buffers, 1.0, (0.0, 0.0, 0.0)) if km is False else Layers(buffers, KM, (0.0, 0.0, 0.0))
        mesh = meshes[name] = static_mesh(name, shape, materials[material], lods=False)
        # The UV channels hold numbers. They need all their digits and must not be replaced. None of this belongs into the distance map.
        settings = sms.get_lod_build_settings(mesh, 0)
        for key, value in (('distance_field_resolution_scale', 0.0), ('bGenerateLightmapUVs', False), ('bUseFullPrecisionUVs', True), ('bUseHighPrecisionTangentBasis', True)):
            settings.set_editor_property(key, value)
        sms.set_lod_build_settings(mesh, 0, settings)
        lib.save_loaded_asset(mesh)
        if sms.get_num_uv_channels(mesh, 0) < 2 + len(getattr(buffers, 'more', ())):
            raise RuntimeError(f'{name} lost its numbers')
        far = mesh.get_bounds().sphere_radius / KM
        if far > 20000:                 # once everything was km twice: too far away, the planet is one grey surface without a sign of an error
            raise RuntimeError(f'{name} reaches over {far:.0f} km')

    if 'ground' in only:
        put('Far_Ground', 'ground', planet_mesh(warm_net(), cold_net()))
    if 'rest' not in only:
        return report(meshes) if meshes else sorted(materials)
    parts(put)
    put('Far_Sky', 'sky', sky_mesh())
    card = Buffers()                    # 1 x 1 m, faces the room at -X
    card.quad([(0, -50, -50), (0, 50, -50), (0, 50, 50), (0, -50, 50)], (-1.0, 0.0, 0.0), (0.0, 0.0))
    card.a = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    put('Far_Veil', 'veil', card, None)
    return report(meshes)


if __name__ != 'build_kit_planet':      # place_blinds.py imports this file for its numbers
    RESULT = build()
