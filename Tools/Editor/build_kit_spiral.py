"""The way up the leaning tank of `spiral`, and what is made for one place of it only. Units are cm. Safe to run again.
Needs build_kit_pipes.py (the ramp itself) and build_kit_mist.py (how cloth moves).

The numbers and functions of the way are here and not in place_spiral.py, because the ends of the ramp are shaped for the places where they stand. Whoever changes WAY runs this kit again.
    SM_Spiral_Dock_0 ... _5         the ramp in front of the float and of the two platforms, before and after each: it gets level and ends in a straight edge. World directions, origin on_ramp()
                                    0.5 degrees before the gap (DOCKS). _Iron_<i>: its edge
    SM_Spiral_Landing_0, _1         the ramp in front of the exit and of the gate to the lake, level there (LANDINGS). _Rail_<i>: railing, with collision
    SM_Spiral_Seat, _Tub, _Tub_Wood on the slope of their own place, X to the wall
    SM_Spiral_Lamp_Cable            from the dead lamp at LAMP_PHI to what hangs from it
    SM_Spiral_Line, _Pegs           the washing line, X along it, origin at its first end. SM_Spiral_Washing_0 ... _7: WASHING, each has the slope of the line
    SM_Spiral_Bob                   a plumb bob of 13 m, origin at its ring. _Belt, _Scale: the painted belt around it and the marks on that. _Cable: 1000 of what holds it, downwards
    SM_Spiral_Target                on the floor: where it pointed once
    SM_Spiral_Grate, _Staples      small things on the ramp, placed as SM_Spiral_Ramp with rp.on_wall()
Materials: M_Spiral_Lead, _Mark, _Cloth_Linen, _Cloth_Dark, _Cloth_Red, _Cloth_Pale.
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
importlib.reload(kit_lib)       # an open editor would keep the old version
import round_place as rp
importlib.reload(rp)
import round_lib
importlib.reload(round_lib)
import build_kit_pipes as kit
importlib.reload(kit)
from build_kit_mist import HANGS, moves
from build_kit_pipes import ALWAYS, KERB, RAIL_AT, RAMP_RISE, RAMP_WIDE, THICK
from kit_lib import cross, dot, existing, material, report, static_mesh, sub, unit
from round_lib import ABOVE, BELOW, LEFT, Hull, Round, Station, moved, ngon, rect, smooth_path

# --- Numbers to tune ------------------------------------------------------------------------------------------------------

TILT, R = 12.0, 2500                        # degrees, and the radius of the tank
MIDDLE_X = 2800                             # of its floor. That one passes the entrance at height 0
HIGH = 4500                                 # of its wall. The dome is 1000 higher
EXIT_X, EXIT_Z = 5600, 3600
JUMP, PLANKS, FLOAT, RIDE = 5.2, 13.0, 36.0, 45.0       # degrees that are missing. 5.2 are 2.3 m in the middle of the ramp and the rest of its broken edges

# From the bottom to the top. Upwards the ramp is level only near the directions 70 and 290 of the tank, in between it is steep: no jumps there, they only reach 70 cm high. 'run' has pieces of 15 degrees, 'last' and 'first' are the broken ends before and after something, half as long
WAY = [('run', 4), ('last',), ('float', FLOAT), ('first',), ('run', 6), ('last',), ('gap', JUMP), ('first',), ('run', 5), ('last',), ('planks', PLANKS), ('first',), ('run', 10), ('last',),
       ('ride', RIDE), ('first',), ('run', 3), ('last',), ('gap', JUMP), ('first',), ('run', 3), ('last',), ('ride', RIDE), ('first',), ('run', 5), ('last',), ('gap', JUMP), ('first',),
       ('run', 9), ('last',), ('gap', JUMP), ('last',), ('gap', JUMP), ('first',), ('run', 6)]
EXIT_PIECE = 0.5 + 1                        # the exit is so many pieces before the end of the last run
UP = [('run', 3), ('last',), ('gap', JUMP), ('first',), ('run', 10), ('last',)]         # on past the exit. More doesn't fit below the end of the wall
LAKE_DIRECTION, LAKE_Z = 218.0, 4450        # of the gate up there, and its floor. A stair of 3.5 m leads from it to the first ledge of the lake

# --- The tank leans ---------------------------------------------------------------------------------------------------------

CT, ST = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
half_up = EXIT_Z / 2                        # the axis goes through y 0 half way up between entrance and exit
F = MIDDLE_X, -half_up * ST * CT, half_up * ST * ST     # middle of the floor


def tank(x, y, z):
    """From the coordinates of the tank to those of the place."""
    return F[0] + x, F[1] + CT * y + ST * z, F[2] - ST * y + CT * z


def T(angle, reach, s):
    return tank(reach * math.cos(math.radians(angle)), reach * math.sin(math.radians(angle)), s)


def in_tank(x, y, z):
    """The other way: direction, distance from the axis and height."""
    a, b, c = x - F[0], y - F[1], z - F[2]
    v, w = CT * b - ST * c, ST * b + CT * c
    return math.degrees(math.atan2(v, a)) % 360, math.hypot(a, v), w


def outwards(angle):
    """The level direction in which the wall lies."""
    return math.degrees(math.atan2(CT * math.sin(math.radians(angle)), math.cos(math.radians(angle))))


def off(at, yaw, reach, side=0.0):
    c, s = rp.direction(yaw)
    return at[0] + c * reach - s * side, at[1] + s * reach + c * side


# --- The way ------------------------------------------------------------------------------------------------------------------

TOP_AT, _, TOP_S = in_tank(EXIT_X - 330, 0, EXIT_Z)     # where the exit goes through the wall


def pieces(way, phi):
    """[(kind, from, to)] and where it ends"""
    out = []
    for kind, *more in way:
        for _ in range(more[0] if kind == 'run' else 1):
            size = 15 if kind == 'run' else more[0] if more else 7.5
            out.append((kind, phi, phi + size))
            phi += size
    return out, phi


parts, phi = pieces(WAY, 0.0)
PHI_EXIT = phi - 15 * EXIT_PIECE
START = (TOP_AT - PHI_EXIT) % 360           # direction where the ramp begins
MAIN = len(parts)
more, PHI_END = pieces(UP, phi)
parts += more
PHI_LAKE = PHI_EXIT + (LAKE_DIRECTION - START - PHI_EXIT) % 360         # the gate towards the lake
FLOAT_FROM, FLOAT_TO = next((a, b) for kind, a, b in parts if kind == 'float')
FLOAT_UP = TOP_S - kit.RAMP_RISE * PHI_EXIT / 15        # what the ramp doesn't do
MID = R - 150                               # the middle of the ramp


def S(phi):
    return kit.RAMP_RISE * phi / 15 + (FLOAT_UP if phi >= FLOAT_TO - 0.01 else 0.0)


def on_ramp(phi, reach=MID, up=0.0):
    return T(START + phi, reach, S(phi) + up)


HALF, DOCK, AIR = kit.PLATFORM / 2, 85, 7


def docked(a, b, side=(0.0, 0.0)):
    """Something of the size of a platform that goes straight from one end of the ramp to the next: the two ends, where its middle is at both, and its direction.
    `side`: so far it lies towards the middle of the tank there."""
    A, B = on_ramp(a - 0.5), on_ramp(b + 0.5)
    yaw = math.degrees(math.atan2(B[1] - A[1], B[0] - A[0]))
    return A, B, (*off(A, yaw, DOCK + AIR + HALF, side[0]), A[2] + 0.5), (*off(B, yaw, -DOCK - AIR - HALF, side[1]), B[2] + 0.5), yaw


ASHORE, ABOARD, FLOAT_0, FLOAT_1, FLOAT_YAW = docked(FLOAT_FROM, FLOAT_TO, (62.0, 45.0))       # the wall leans, so it keeps away from it
SEAT = 862.0                                # the bench, where the ramp is steepest
LINE_FROM, LINE_TO, LINE_HIGH, LINE_SAG = SEAT + 9, 1003, 226, 170.0     # the washing line between two posts, and how far it hangs down in its middle
# How far along the line, width, how far it hangs down in front and behind (0: held by pegs), color
WASHING = ((0.085, 150, 172, 118, 'Linen'), (0.135, 72, 104, 0, 'Dark'), (0.235, 122, 148, 0, 'Red'), (0.410, 196, 205, 150, 'Pale'), (0.475, 96, 118, 0, 'Linen'), (0.655, 118, 160, 0, 'Dark'),
           (0.715, 64, 92, 0, 'Red'), (0.850, 168, 188, 96, 'Pale'))
BOB_AT, BOB_TOP, BOB_LONG = 450.0, 2550.0, 1300.0       # the big plumb bob: how far from the axis it is fixed below the dome (+X), the height of its ring, and from there to its tip


def slope_of(line, x, h=1.0):
    return (line(x + h) - line(x - h)) / (2 * h)


LINE_ENDS = [on_ramp(phi, R - 288) for phi in (LINE_FROM, LINE_TO)]
LINE_ENDS = [(x, y, z + LINE_HIGH) for x, y, z in LINE_ENDS]
LINE_LONG = math.dist(LINE_ENDS[0][:2], LINE_ENDS[1][:2])
LINE_YAW = math.degrees(math.atan2(LINE_ENDS[1][1] - LINE_ENDS[0][1], LINE_ENDS[1][0] - LINE_ENDS[0][0]))


def on_line(t):
    a, b = LINE_ENDS
    return *(a[k] + (b[k] - a[k]) * t for k in (0, 1)), a[2] + (b[2] - a[2]) * t - 4 * LINE_SAG * t * (1 - t)


# --- Pieces of the ramp that get level ---------------------------------------------------------------------------------------

def mix(p, q, t):
    return tuple(a + (b - a) * t for a, b in zip(p, q))


class Step(Station):
    """Like a Station, but neither its directions nor its length have to fit to each other: the surface is twisted."""

    def __init__(self, o, u, v, t, ways):
        super().__init__(o, u, v, t)
        self.ways = ways                    # where it goes at the wall and at its inner edge

    def normal(self, na, nb, a):
        t = unit(mix(*self.ways, a / RAMP_WIDE))
        out, up = unit(cross(self.v, t)), unit(cross(t, self.u))
        out = out if dot(out, self.u) > 0 else tuple(-v for v in out)
        up = up if dot(up, self.v) > 0 else tuple(-v for v in up)
        return unit(tuple(na * p + nb * q for p, q in zip(out, up)))


class Warp:
    """A piece of the ramp through several cross-sections (knots): (share of its length, point at the wall, point at the inner edge, direction there and there, how level it is).
    In between it is as smooth as the ramp itself. The numbers of a cross-section mean the same as in ramp(): a from the wall, b up."""

    def __init__(self, knots, origin):
        self.knots, self.origin = knots, origin

    def at(self, u, upright=True):
        """`upright`: b stands more and more plumb where the piece gets level. Without it stays along the wall, which leans."""
        i = next((i for i in range(len(self.knots) - 2) if u < self.knots[i + 1][0]), len(self.knots) - 2)
        (u0, *ends0, way0, in0, level0), (u1, *ends1, way1, in1, level1) = self.knots[i], self.knots[i + 1]
        s = (u - u0) / (u1 - u0)
        points, ways = [], []
        for p, q, d, e in zip(ends0, ends1, (way0, in0), (way1, in1)):
            long = math.dist(p, q)
            h = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, 3 * s ** 2 - 2 * s ** 3, s ** 3 - s ** 2
            g = 6 * s ** 2 - 6 * s, 3 * s ** 2 - 4 * s + 1, 6 * s - 6 * s ** 2, 3 * s ** 2 - 2 * s
            points.append(tuple(h[0] * p[k] + h[1] * long * d[k] + h[2] * q[k] + h[3] * long * e[k] - self.origin[k] for k in range(3)))
            ways.append(unit(tuple(g[0] * p[k] + g[1] * long * d[k] + g[2] * q[k] + g[3] * long * e[k] for k in range(3))))
        across = tuple((q - p) / RAMP_WIDE for p, q in zip(*points))
        level = level0 + (level1 - level0) * s if upright else 0.0
        return Step(points[0], across, unit((0.0, ST * (1 - level), CT * (1 - level) + level)), unit(mix(*ways, 0.5)), ways)

    def stations(self, first, last, steps, rise=0.0, upright=True):
        def build(error):
            n = steps if error <= 0 else max(1, min(steps, math.ceil(steps / (2 if error < 6 else 4))))
            return [self.at(first + (last - first) * i / n, upright) for i in range(n + 1)]
        return build


def ramp_knot(u, phi):
    ends = [on_ramp(phi, R - a) for a in (0, RAMP_WIDE)]
    ways = [unit(sub(on_ramp(phi + 0.1, R - a), on_ramp(phi - 0.1, R - a))) for a in (0, RAMP_WIDE)]
    return u, *ends, *ways, 0.0


def dock_warp(at, yaw, away, phi):
    """From the ramp at `phi` to a level edge that lies square to `yaw`, 85 beyond `at`. `away`: 1 if the ramp comes up to it, -1 if it goes on from there."""
    c, s = rp.direction(yaw)
    edge = at[0] + away * DOCK * c, at[1] + away * DOCK * s, at[2]
    inner = math.atan2(F[1] + ST / CT * (at[2] - F[2]) - edge[1], F[0] - edge[0])       # towards the axis of the tank at this height
    side = 1 if math.cos(inner) * -s + math.sin(inner) * c > 0 else -1
    along = lambda d: (edge[0] - s * side * d, edge[1] + c * side * d, edge[2])
    out = next(d / 2 for d in range(200, 900) if in_tank(*along(-d / 2))[1] >= R)
    level = along(-out), along(163.0), (c, s, 0.0), (c, s, 0.0), 1.0
    knots = [ramp_knot(0.0, phi), (1.0, *level)] if away > 0 else [(0.0, *level), ramp_knot(1.0, phi)]
    return Warp(knots, at)


def landing_warp(phi0, phi1, middle, z, half):
    """The ramp from phi0 to phi1, level at the height z for `half` cm to both sides of `middle`."""
    knots = [ramp_knot(0.0, phi0)]
    for side in (-1, 1):
        phi = middle + side * math.degrees(half / R)
        ends = [(*on_ramp(phi, R - a)[:2], z) for a in (0, RAMP_WIDE)]
        way = on_ramp(phi + 0.1), on_ramp(phi - 0.1)
        way = unit((way[0][0] - way[1][0], way[0][1] - way[1][1], 0.0))
        knots.append(((phi - phi0) / (phi1 - phi0), *ends, way, way, 1.0))
    return Warp([*knots, ramp_knot(1.0, phi1)], on_ramp(middle))


RIDES = [(a, b) for kind, a, b in parts if kind == 'ride']
DOCKS = []                                  # SM_Spiral_Dock_<i>: where it stands, and its shape
for a, b, side in ((FLOAT_FROM, FLOAT_TO, (62.0, 45.0)), *((a, b, (0.0, 0.0)) for a, b in RIDES)):
    A, B, _, _, yaw = docked(a, b, side)
    DOCKS += [(A, 1, dock_warp(A, yaw, 1, a - 7.5)), (B, -1, dock_warp(B, yaw, -1, b + 7.5))]
# In front of the two gates in the wall: which part of the ramp is replaced, and where it has a railing (shares of its length)
EXIT_FLOOR, LAKE_GATE_FLOOR = EXIT_Z - 0.4, LAKE_Z - 0.4
LANDINGS = [(PHI_EXIT - 22.5, PHI_EXIT + 22.5, landing_warp(PHI_EXIT - 22.5, PHI_EXIT + 22.5, PHI_EXIT, EXIT_FLOOR, 135.0), (0.0, 0.31))]
piece = next(b for kind, a, b in parts if kind == 'run' and a <= PHI_LAKE <= b)
LANDINGS.append((piece - 30, piece, landing_warp(piece - 30, piece, PHI_LAKE, LAKE_GATE_FLOOR, 125.0), (0.0, 1.0)))


def on_way(phi, reach=MID, up=0.0):
    """As on_ramp(), but also right where the ramp gets level."""
    for phi0, phi1, warp, _ in LANDINGS:
        if phi0 < phi < phi1:
            return moved(warp.at((phi - phi0) / (phi1 - phi0)).point(R - reach, up), *zip(((1, 0, 0), (0, 1, 0), (0, 0, 1)), warp.origin))
    for i, (kind, a, b) in enumerate((k, a, b) for k, a, b in parts if k in ('float', 'ride')):
        for at, away, warp, share in ((*DOCKS[2 * i], (phi - a + 7.5) / 9.6), (*DOCKS[2 * i + 1], 1 - (b + 7.5 - phi) / 9.6)):        # the level edge lies about 2 degrees further out
            if 0 < share < 1 and (a - 7.5 < phi <= a if away > 0 else b <= phi < b + 7.5):
                return moved(warp.at(share).point(R - reach, up), *zip(((1, 0, 0), (0, 1, 0), (0, 0, 1)), warp.origin))
    return on_ramp(phi, reach, up)


def slabs(warp, count, first=0.0, last=1.0, brackets=(), pipe=(0.0, 1.0), kerb=(0.0, 1.0), kerbs=6):
    """What ramp() is made of, along a Warp"""
    steps = max(3, round(9 / count))
    s = Round()
    s.blocks(warp, first, last, count, steps, rect(-12, RAMP_WIDE, -26, 0), 1.5, {LEFT}, ALWAYS)
    s.loft(warp.stations(first + (0.05 if kerb[0] > 0 else 0), last - (0.05 if kerb[1] < 1 else 0), count * steps), rect(-12, RAMP_WIDE - 16, -THICK, -25.4), 1.5, {LEFT, ABOVE}, size=60)
    s.blocks(warp, *kerb, kerbs, max(2, round(8 / kerbs)), rect(RAMP_WIDE - 17, RAMP_WIDE + 3, -9, KERB), 2.0, {BELOW}, ALWAYS)
    s.loft(warp.stations(*pipe, count * steps), rect(40, 58, -1, 1.2), 0.6, {BELOW}, size=4)
    s.loft(warp.stations(*pipe, count * steps), ngon(262, -THICK - 7, 6, 8), smooth=True)
    long = math.dist(warp.at(0.0).point(150, 0), warp.at(0.5).point(150, 0)) + math.dist(warp.at(0.5).point(150, 0), warp.at(1.0).point(150, 0))
    for u in brackets:
        top = 2 - THICK
        s.loft(warp.stations(u - 15 / long, u + 15 / long, 1, upright=False), [(-2, top), (232, top), (232, top - 22), (60, top - 107), (-2, top - 167)], 2, {0, 4}, size=30)
    return s, long


def body(warp, steps, kerb):
    """Collision: flat pieces between two cross-sections, half as wide as the ramp"""
    c = Hull()
    for i in range(steps):
        p, q = warp.at(i / steps), warp.at((i + 1) / steps)
        for a0, a1 in ((-12, 144), (144, RAMP_WIDE)):
            top = [p.point(a0, 0), p.point(a1, 0), q.point(a1, 0), q.point(a0, 0)]
            c.prism([v[:2] for v in top], min(v[2] for v in top) - THICK, [v[2] for v in top])
    n = max(2, round(steps * (kerb[1] - kerb[0])))
    for i in range(n):
        p, q = (warp.at(kerb[0] + (kerb[1] - kerb[0]) * k / n) for k in (i, i + 1))
        top = [p.point(RAMP_WIDE - 17, KERB), p.point(RAMP_WIDE + 3, KERB), q.point(RAMP_WIDE + 3, KERB), q.point(RAMP_WIDE - 17, KERB)]
        c.prism([v[:2] for v in top], min(v[2] for v in top) - KERB - 9, [v[2] for v in top])
    return c


def dock(away, warp):
    """An end of the ramp in front of something that floats or rides: it gets level, turns towards the platform and ends in a straight edge. The kerb ends before it, in a stone of its own."""
    way = (lambda u: u) if away > 0 else lambda u: 1 - u
    kerb, pipe = tuple(sorted((way(0.0), way(0.70)))), tuple(sorted((way(0.0), way(0.9))))
    s, _ = slabs(warp, 3, brackets=[way(u) for u in (0.17, 0.5, 0.82)], pipe=pipe, kerb=kerb, kerbs=3)
    s.loft(warp.stations(*sorted((way(0.697), way(0.775))), 1), rect(RAMP_WIDE - 21, RAMP_WIDE + 5, -9, 29), 3.0, {BELOW}, size=ALWAYS)
    c = body(warp, 8, kerb)
    p, q = (warp.at(u) for u in sorted((way(0.697), way(0.775))))
    top = [p.point(RAMP_WIDE - 21, 29), p.point(RAMP_WIDE + 5, 29), q.point(RAMP_WIDE + 5, 29), q.point(RAMP_WIDE - 21, 29)]
    return s, c.prism([v[:2] for v in top], min(v[2] for v in top) - 38, [v[2] for v in top])


def dock_iron(away, warp):
    """The edge one steps over: an angle of iron, held by bolts, worn"""
    edge = warp.at(1.0 if away > 0 else 0.0)
    way = tuple(away * v for v in edge.t)
    at = lambda a, b, along: moved(edge.point(a, b), (way, along))
    s = Round().bar(at(-6, -1.3, -6.6), at(RAMP_WIDE - 1, -1.3, -6.6), 13, 5, bevel=0.8).bar(at(-6, -11.4, 0.7), at(RAMP_WIDE - 1, -11.4, 0.7), 1.6, 24, size=8, bevel=0.5)
    for i in range(8):
        x, y, z = at(22 + 36.5 * i, 1.5, -8)
        s.tube(x, y, z, 1.7, 1.2, 6, size=3)
    for i in range(5):
        a = at(40 + 55 * i, -14, 1.7)
        s.tube(*a, 1.8, 1.4, 6, pitch=90, yaw=math.degrees(math.atan2(way[1], way[0])), size=3)
    return s


def landing(phi0, phi1, warp):
    pieces15 = round((phi1 - phi0) / 15)
    return slabs(warp, 3 * pieces15, brackets=[(i + 0.5) / (3 * pieces15) for i in range(3 * pieces15)], kerbs=6 * pieces15)[0], body(warp, 6 * pieces15, (0.0, 1.0))


def landing_rail(phi0, phi1, warp, first, last):
    """As ramp_rail(). The body of whoever leans on it is held by a wall that nobody sees."""
    s, c = Round(), Hull()
    n = max(2, round((phi1 - phi0) * (last - first) / 3.75))
    share = lambda i: first + (last - first) * i / n
    for h in (110, 76, 44):
        s.loft(warp.stations(first, last, 2 * n), rect(RAIL_AT - 2.5, RAIL_AT + 2.5, h - 5, h), 0.7, size=5)
    for i in range(n):
        at = warp.at(share(i + 0.5))
        s.bar(at.point(RAIL_AT, KERB - 3), at.point(RAIL_AT, 108), 4.4, 4.4, bevel=0.6, size=5).bar(at.point(RAIL_AT, KERB - 0.1), at.point(RAIL_AT, KERB + 1.7), 13, 13, size=3)
        p, q = warp.at(share(i)), warp.at(share(i + 1))
        top = [p.point(RAIL_AT - 4, 128), p.point(RAIL_AT + 4, 128), q.point(RAIL_AT + 4, 128), q.point(RAIL_AT - 4, 128)]
        c.prism([v[:2] for v in top], min(v[2] for v in top) - 140, [v[2] for v in top])
    return s, c


# --- What somebody left -------------------------------------------------------------------------------------------------------

def ground(phi, reach, face):
    """Height of the ramp around a place on it, relative to that place. x points to `face`, y to the left of it."""
    at = on_ramp(phi, reach)
    c, s = rp.direction(face)

    def height(x, y):
        angle, out, _ = in_tank(at[0] + c * x - s * y, at[1] + s * x + c * y, at[2])
        for _ in range(3):                  # the ramp isn't plumb, so where one is on it depends on how high it is there
            z = on_ramp(phi + (angle - START - phi + 180) % 360 - 180, out)[2]
            angle, out, _ = in_tank(at[0] + c * x - s * y, at[1] + s * x + c * y, z)
        return z - at[2]
    return height


SEAT_AT, SEAT_HALF, SEAT_HIGH = R - 60, 60.0, 45.0


def block_on(s, high, x, y, sx, sy, top, turn=0.0):
    """A block that stands on the slope: its lower side is cut to it, its upper side is level."""
    c, k = rp.direction(turn)
    corners = [(x + c * a - k * b, y + k * a + c * b) for a, b in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))]
    points = [(px, py, high(px, py) - 0.6) for px, py in corners] + [(px, py, top) for px, py in corners]
    middle = tuple(sum(p[i] for p in points) / 8 for i in range(3))

    def build(out, error):
        for face in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (0, 1, 2, 3)):
            p = [points[i] for i in face]
            n = unit(cross(sub(p[1], p[0]), sub(p[2], p[0])))
            n = n if dot(n, sub(p[0], middle)) > 0 else tuple(-v for v in n)
            out.face(p, [n] * 4)
    s.part(min(sx, sy), build)
    return s


def seat():
    """Somebody wanted to sit level here: two boards on two stacks of blocks, one of them higher. The lowest block of both is cut to the slope."""
    high = ground(SEAT, SEAT_AT, outwards(START + SEAT))
    s = Round()
    for k, y in enumerate((-SEAT_HALF + 19, SEAT_HALF - 19)):
        rest = SEAT_HIGH - 5.2
        low = max(high(x, y + b) for x in (-20, 20) for b in (-13, 13))
        n = max(1, int((rest - low - 7) // 11.4))
        for i in range(n):                  # beams of the same kind from above down to the one that fills the rest
            top = rest - 11.4 * i
            s.box(1.4 * (-1) ** i, y + 0.9 * (-1) ** (i + k), top - 5.6, 38 - 1.5 * (i % 2), 24 - 2 * (i % 2), 11.2, yaw=(2.2, -3.1, 1.4, -1.7)[(i + k) % 4], bevel=0.7)
        block_on(s, high, 0, y, 42, 27, rest - 11.4 * n - 0.1, 1.5 - 3 * k)
    s.box(-10.6, -1, SEAT_HIGH - 2.5, 19.4, 2 * SEAT_HALF, 5, yaw=0.7, bevel=0.6).box(10.4, 1.5, SEAT_HIGH - 2.3, 20, 2 * SEAT_HALF - 5, 5, yaw=-0.5, bevel=0.6)
    for x in (-10, 10):
        for y in (-SEAT_HALF + 19, SEAT_HALF - 19):
            s.tube(x - 3, y - 4, SEAT_HIGH + 0.3, 0.8, 0.5, 6, size=1).tube(x + 4, y + 5, SEAT_HIGH + 0.3, 0.8, 0.5, 6, size=1)
    return s, Hull().span(-21, 21, -SEAT_HALF, SEAT_HALF, min(high(0, -SEAT_HALF), high(0, SEAT_HALF)) - 2, SEAT_HIGH)


TUB_PHI, TUB_AT = SEAT + 5.2, R - 74


def tub():
    """Where the washing was done: a tub of zinc on two pieces of wood that make up for the slope, and a board with ribs in it"""
    high = ground(TUB_PHI, TUB_AT, outwards(START + TUB_PHI))
    wood, zinc = Round(), Round()
    rest = max(high(x, y) for x in (-24, 24) for y in (-26, 26)) + 4.0
    for y in (-19, 19):
        block_on(wood, high, 0, y, 62, 13, rest, 2 if y > 0 else -3)
    zinc.lathe(0, 0, rest, [(0.5, 1.2), (27, 1.2), (28.5, 0.2), (30, 1.2), (35.5, 27), (37.4, 28.2), (37.4, 30.2), (35.6, 30.8), (34.4, 29.4), (29.6, 3.4), (0.5, 3.0)][1:], 28, smooth=True)
    zinc.lathe(0, 0, rest, [(0.5, 3.0), (29.6, 3.4)][::-1], 28)
    zinc.lathe(0, 0, rest + 11, [(32.1, -0.8), (33.3, 0), (32.6, 0.8)], 28, size=2)
    for side in (-1, 1):
        zinc.path([(side * 36, -8, rest + 22), (side * 40.5, -6, rest + 26), (side * 40.5, 6, rest + 26), (side * 36, 8, rest + 22)], 0.8, 6, size=2)
    with wood.at(9, -7, rest + 5, pitch=62, yaw=24):           # the board leans on its rim
        wood.span(0, 58, -14, 14, -1, 1, bevel=0.3)
        for i in range(13):
            wood.span(10 + 3.1 * i, 11.6 + 3.1 * i, -11.5, 11.5, 0.6, 1.9, size=2)
    return wood, zinc, Hull().tube(0, 0, rest + 15, 36, 30, 6), rest


LAMP_PHI = 737.0                            # a dead lamp on the wall above the ramp. What was in it hangs beside it on its cable


def lamp_cable():
    """From the end of the dead lamp in a loop down to the housing that hangs from it. Origin where that one is held, X points to the wall."""
    at, face = hung_lamp()
    c, s = rp.direction(face)
    start = on_ramp(LAMP_PHI, R - 9, 289)
    side = unit(sub(on_ramp(LAMP_PHI + 1, R), on_ramp(LAMP_PHI - 1, R)))
    start = moved(start, (side, 46.0))
    d = sub(start, at)
    p = (d[0] * c + d[1] * s, -d[0] * s + d[1] * c, d[2])
    knots = [p, moved(p, ((-1, 0, 0), 9), ((0, 0, -1), 7)), (0.55 * p[0] - 16, 0.75 * p[1], 0.42 * p[2]), (0.2 * p[0] - 9, 0.3 * p[1], 0.30 * p[2]), (-1, 0.05 * p[1], 13), (0, 0, 0)]
    return Round().path(smooth_path(knots, 5), 1.3, 8, size=ALWAYS).tube(0, 0, 3, 2.4, 8, 10, size=4)


def hung_lamp():
    """Where the housing is held, and the direction to the wall"""
    side = unit(sub(on_ramp(LAMP_PHI + 1, R), on_ramp(LAMP_PHI - 1, R)))
    x, y, z = moved(on_ramp(LAMP_PHI, R - 58, 238), (side, 68.0))
    return (x, y, z), outwards(START + LAMP_PHI)


# --- The washing ---------------------------------------------------------------------------------------------------------------

def washing(i):
    """One piece on the line, as it hangs there: X along the line, origin at the lower end of its upper edge, so M_Spiral_Cloth_* only lets it move below the line."""
    t, wide, front, behind, _ = WASHING[i]
    r = random.Random(40 + i)
    line = lambda x: on_line(t + x / LINE_LONG)[2]
    base = min(line(-wide / 2), line(wide / 2)) if front else 0.0
    top = lambda x: line(x) - base
    turn = [r.uniform(0, math.tau) for _ in range(5)]
    pins = [0.03, 0.97] if wide < 80 else [0.02, r.uniform(0.44, 0.58), 0.98]

    def folds(u, down):
        """Out of the plane: they begin at the line as small ones and come together to a few large ones further down"""
        deep = min(max(down, 0.0) / front, 1.0)
        many = math.sin(0.23 * wide * u + turn[0] + 1.3 * math.sin(4.0 * u + turn[1])) * (0.7 + 1.5 * deep) * (1 - 0.6 * deep)
        few = math.sin(0.075 * wide * u + turn[2] + 0.9 * math.sin(3.0 * u + turn[3]) + 0.5 * deep) * 5.2 * deep ** 0.8
        return many + few

    def pegged(u, v):
        x = (u - 0.5) * wide
        i = next(i for i in range(len(pins) - 1) if u <= pins[i + 1] or i == len(pins) - 2)
        q = min(max((u - pins[i]) / (pins[i + 1] - pins[i]), -0.1), 1.1)
        sag = max(4 * q * (1 - q), -0.4) * 0.055 * wide * (1 if len(pins) > 2 else 0.8)
        down = v * front
        hem = 1 + 0.018 * math.sin(7 * u + turn[4]) + 0.03 * math.cos(math.tau * u)
        near = max(0.0, 1 - down / 26)
        return x * (1 - 0.05 * v), folds(u, down) + 2.2 * near * sag / 5 * math.sin(9 * u + turn[1]), top(x) - 1.2 - sag * (1 - v) ** 1.5 - down * hem

    def draped(u, v):
        x, whole = (u - 0.5) * wide, front + behind
        down = v * whole - behind               # below 0 on the side behind the line
        side = 1 if down > 0 else -1
        far = abs(down)
        away = 1.5 * min(far / 3, 1.0) ** 0.5 + 2.4 * min(far / 60, 1.0)
        return x * (1 - 0.03 * far / front), side * away + folds(u, far), top(x) + 1.4 - max(far - 1.5, 0) * (1 + 0.02 * math.sin(6 * u + turn[4]))
    s = Round()
    if behind:
        return s.sheet(max(14, round(wide / 7)), 30, draped, size=60, thick=0.7, up=(0.0, 1.0, 0.0)), []
    s.sheet(max(12, round(wide / 6)), 16, pegged, size=60, thick=0.6, up=(0.0, 1.0, 0.0))
    return s, [((u - 0.5) * wide, top((u - 0.5) * wide)) for u in pins]


def washing_base(i):
    t, wide, *_ = WASHING[i]
    return *on_line(t)[:2], min(on_line(t + s * wide / 2 / LINE_LONG)[2] for s in (-1, 1))


def pegs():
    """All of them, and the line. Origin at its first end, X along it."""
    line, wood = Round(), Round()
    points = [(LINE_LONG * k / 40, 0.0, on_line(k / 40)[2] - LINE_ENDS[0][2]) for k in range(41)]
    line.path(points, 0.9, 7, size=ALWAYS)
    for x, z in ((0, 0), (LINE_LONG, points[-1][2])):          # wound around the posts
        for k in range(3):
            line.lathe(x, 0, z - 2 + 2 * k, [(3.6, -1), (4.8, 0), (3.6, 1)], 10, size=3)
    for i, (t, *_) in enumerate(WASHING):
        x0, base = t * LINE_LONG, washing_base(i)[2] - LINE_ENDS[0][2]
        for x, z in washing(i)[1]:
            for side in (-1, 1):
                wood.box(x0 + x, side * 1.1, base + z - 1.5, 1.6, 1.0, 9.5, roll=side * 5, size=5)
    return line, wood


# --- The big plumb bob --------------------------------------------------------------------------------------------------------

def bob():
    """Thirteen meters of iron that show where down is. Those who built the tank hung it up, everything else has leaned since then. Origin at its ring, the tip lies BOB_LONG below.
    Returns the body, what is painted on its belt, the marks on that, and the collision."""
    whole, paint, marks, c = Round(), Round(), Round(), Hull()
    large = BOB_LONG / 1000                                 # all numbers are for one of 10 m, only what is made for people keeps its size
    with whole.at(scale=large), paint.at(scale=large), marks.at(scale=large), c.at(scale=large):
        bob_parts(whole, paint, marks, c)
    floor, shoulder = -BOB_LONG + 666 * large, [(large * q, large * h) for q, h in SHOULDER]
    for i in range(20):
        a, b = (math.tau * (i + k) / 20 for k in (0, 1))
        p, q = ((262 * large * math.cos(v), 262 * large * math.sin(v)) for v in (a, b))
        whole.span(p[0] - 1.9, p[0] + 1.9, p[1] - 1.9, p[1] + 1.9, floor - 4, floor + 110, size=4)
        if i != 6:                                          # there one gets on it, and nobody hung the chain back
            for h in (56, 108):
                whole.path([(*p, floor + h), (*q, floor + h)], 1.8, 6, size=4)
    for k in range(10):                                     # steps up its shoulder to the ring
        h = shoulder[0][1] + 16 + 23 * k
        q = next((a[0] + (b[0] - a[0]) * (h - a[1]) / (b[1] - a[1]) for a, b in zip(shoulder, shoulder[1:]) if h <= b[1]), shoulder[-1][0])
        whole.path([(q - 4, -22, h - BOB_LONG), (q + 13, -22, h + 3 - BOB_LONG), (q + 13, 22, h + 3 - BOB_LONG), (q - 4, 22, h - BOB_LONG)], 1.6, 6, size=4)
    return whole, paint, marks, c


SHOULDER = [(226, 664), (221, 700), (202, 744), (168, 786), (124, 818), (72, 838)]


def bob_parts(s, paint, marks, solid):
    z0, sides = -1000.0, 32
    cone = [(44, 112), (100, 232), (152, 352), (199, 470), (232, 566)]
    s.lathe(0, 0, z0, [(1.2, 0), (8, 16), (17, 44), (27, 78), (31, 96)], 20, smooth=True, size=ALWAYS)
    s.lathe(0, 0, z0, [(31, 92), (52, 92), (52, 112), (44, 116)], 24, size=40)
    s.lathe(0, 0, z0, cone, sides, smooth=True, size=ALWAYS)
    s.lathe(0, 0, z0, [(232, 560), (262, 560), (262, 574), (247, 576)], sides, size=ALWAYS).lathe(0, 0, z0, [(247, 650), (270, 652), (270, 666), (226, 666)], sides, size=ALWAYS)
    paint.lathe(0, 0, z0, [(247, 572), (247, 656)], sides, smooth=True, size=ALWAYS)
    s.lathe(0, 0, z0, SHOULDER, sides, smooth=True, size=ALWAYS)
    s.lathe(0, 0, z0, [(84, 832), (84, 848), (60, 850), (56, 900), (60, 906), (66, 906), (66, 918), (12, 924)], 24, size=ALWAYS)
    radius = lambda h: next(a[0] + (b[0] - a[0]) * (h - a[1]) / (b[1] - a[1]) for a, b in zip(cone, cone[1:]) if h <= b[1])
    for h in (232, 352, 470):                               # hoops over the seams of its plates, with rivets above and below
        q = radius(h)
        s.lathe(0, 0, z0 + h, [(q - 7.0, -9), (q - 0.6, -9), (q + 6.4, 9), (q, 9)], sides, size=14)
    for i in range(12):
        a = math.tau * (i + 0.5) / 12
        c, d = math.cos(a), math.sin(a)
        for low, high in ((118, 222), (242, 342), (362, 460), (480, 560)):
            p, q = radius(low), radius(high)
            s.bar((c * (p + 0.6), d * (p + 0.6), z0 + low), (c * (q + 0.6), d * (q + 0.6), z0 + high), 15 if low > 200 else 10, 2.4, size=12)
    for h0, h1, n in ((242, 342, 24), (362, 460, 36), (480, 556, 48)):
        for h in (h0 + 8, h1 - 6):
            q = radius(h)
            for i in range(n):
                a = math.tau * (i + 0.25) / n
                s.tube((q + 0.9) * math.cos(a), (q + 0.9) * math.sin(a), z0 + h, 2.3, 3.0, 6, pitch=66, yaw=math.degrees(a), size=5)
    for i in range(24):                                     # what holds the belt, and the walkway on it
        a = math.tau * (i + 0.5) / 24
        with s.at(0, 0, 0, yaw=math.degrees(a)):
            s.span(246, 266, -2, 2, z0 + 573, z0 + 653, size=10)
    with s.at(0, 0, z0 + 742, yaw=68):                      # a hatch
        with s.at(203, 0, 0, pitch=-37):
            s.tube(0, 0, 0, 38, 9, 20, pitch=90, bevel=1.5).tube(7, 0, 0, 17, 3, 16, pitch=90, size=6).box(4, 41, 0, 8, 10, 22)
            for i in range(8):
                s.tube(5, 31 * math.cos(math.tau * i / 8), 31 * math.sin(math.tau * i / 8), 2.2, 3, 6, pitch=90, size=4)
    for side in (-1, 1):                                    # two plates and a bolt hold the ring
        s.span(-26, 26, side * 24 - 5, side * 24 + 5, z0 + 916, z0 + 984, bevel=2, size=20)
    s.tube(0, 0, z0 + 962, 9, 74, 14, roll=90, size=16).tube(0, -40, z0 + 962, 15, 6, 6, roll=90, size=8).tube(0, 40, z0 + 962, 15, 6, 6, roll=90, size=8)
    s.path([(26 * math.cos(math.tau * i / 24), 0, z0 + 978 + 24 * math.sin(math.tau * i / 24)) for i in range(25)], 7, 12, size=20)
    for i in range(72):                                     # its scale: every 5 degrees a line, every 30 a long one
        a = 5 * i
        with marks.at(0, 0, z0 + 614, yaw=a):
            if i % 6:
                marks.span(246, 247.9, -1.3, 1.3, -30, -8 if i % 3 else 2, size=2.5)
            else:
                marks.span(246, 247.9, -2.8, 2.8, -34, 33, size=5)
    for low, high, p, q in ((0, 112, 6, 40), (112, 352, 46, 150), (352, 566, 152, 232), (566, 664, 262, 262), (664, 786, 226, 168), (786, 920, 150, 60)):
        solid.tube(0, 0, z0 + (low + high) / 2, p, high - low, 6, end=q)


def bob_cable():
    """1000 of three ropes side by side, thick enough for it. Hangs down from its origin. Every 5 m something holds them together."""
    s = Round()
    for i in range(3):
        a = math.tau * i / 3 + 0.4
        s.tube(6.4 * math.cos(a), 6.4 * math.sin(a), -500, 5.2, 1000, 10, size=ALWAYS)
    for z in (-250, -750):
        s.tube(0, 0, z, 14.5, 16, 14, bevel=1.5, size=20)
    return s


def target():
    """In the floor, where the tip pointed when the tank stood upright: nobody has corrected it since."""
    s = Round().lathe(0, 0, 0, [(74, -3), (74, 5), (68, 7.2), (60, 7.2), (59, 6.2), (30, 6.2), (29, 7.2), (22, 7.2), (21, 6.2), (0.5, 6.2)], 40, size=ALWAYS)
    for i in range(4):
        with s.at(yaw=90 * i):
            s.span(6, 100, -2.5, 2.5, 1, 7.8, bevel=0.6, size=5)
    for i in range(24):
        if i % 6:
            with s.at(yaw=15 * i):
                s.span(48, 59, -0.9, 0.9, 5, 7.0, size=2)
    return s.lathe(0, 0, 0, [(7, 6), (6.4, 8.4), (3.6, 9.6), (0.5, 10)], 14, size=5)


# --- Close by, on the ramp. Origin as SM_Spiral_Ramp: on the wall, z 0 is the ramp in the middle of the piece ------------------------

ALONG_RAMP = math.degrees(math.atan(RAMP_RISE / (math.radians(15) * MID)))


def grate():
    """In the lid of the gutter"""
    s = Round()
    with s.at(x=49, roll=ALONG_RAMP):
        for side in (-1, 1):
            s.span(side * 13.6 - 2, side * 13.6 + 2, -38, 38, -2, 2.4, bevel=0.4).span(-15.6, 15.6, side * 36 - 2, side * 36 + 2, -2, 2.4, bevel=0.4)
        for i in range(12):
            s.span(-12, 12, -31.6 + 5.6 * i, -29.2 + 5.6 * i, -2, 1.9, size=3)
        s.span(-12, 12, -34, 34, -1.4, 0.2 + 0.7, size=20)
    return s


def staples():
    """Iron over a joint that has opened"""
    s = Round()
    for a, turn, y in ((92, 3, 2), (171, -4, -3), (246, 2, 1)):
        with s.at(x=a, y=y, roll=ALONG_RAMP):
            with s.at(yaw=turn):
                s.span(-5.5, 5.5, -27, 27, -0.6, 1.3, bevel=0.4)
                for b in (-22, -12, 12, 22):
                    s.tube(0, b, 1.6, 1.9, 1.2, 6, size=3)
    return s


# --- Build ---------------------------------------------------------------------------------------------------------------------

meshes = {}


def add(name, shape, material, **more):
    shape, hull = shape if isinstance(shape, tuple) else (shape, None)
    meshes[name] = static_mesh(name, shape, material, hull, **more)


if __name__ != 'build_kit_spiral':                      # place_spiral.py imports it for the way
    concrete, metal, wood, wire = (existing(n) for n in ('M_Concrete', 'M_Metal', 'M_Wood', 'M_Cable'))
    lead = material('M_Spiral_Lead', (0.150, 0.030, 0.015), 0.66, texture='Paint', tile=240.0, rust=True, world=False)       # the red paint against rust
    chalk = material('M_Spiral_Mark', (0.36, 0.345, 0.30), 0.80)
    cloths = {name: moves(material(f'M_Spiral_Cloth_{name}', color, 0.95), HANGS)
              for name, color in (('Linen', (0.205, 0.128, 0.060)), ('Dark', (0.050, 0.060, 0.078)), ('Red', (0.270, 0.066, 0.040)), ('Pale', (0.400, 0.390, 0.350)))}
    for i, (_, away, warp) in enumerate(DOCKS):
        add(f'SM_Spiral_Dock_{i}', dock(away, warp), concrete, lod_scale=1.0)
        add(f'SM_Spiral_Dock_Iron_{i}', dock_iron(away, warp), metal, lod_scale=1.0)
    for i, (phi0, phi1, warp, rail) in enumerate(LANDINGS):
        add(f'SM_Spiral_Landing_{i}', landing(phi0, phi1, warp), concrete, lod_scale=1.0)
        add(f'SM_Spiral_Landing_Rail_{i}', landing_rail(phi0, phi1, warp, *rail), metal, thin=5.0, lod_scale=1.0)
    add('SM_Spiral_Seat', seat(), wood, lod_scale=1.0)
    boards, zinc, hull, _ = tub()
    add('SM_Spiral_Tub', (zinc, hull), metal, lod_scale=1.0)
    add('SM_Spiral_Tub_Wood', boards, wood, lod_scale=1.0)
    add('SM_Spiral_Lamp_Cable', lamp_cable(), wire, lod_scale=1.0)
    for i, (*_, color) in enumerate(WASHING):
        add(f'SM_Spiral_Washing_{i}', washing(i)[0], cloths[color], lod_scale=1.0)
    line, clips = pegs()
    add('SM_Spiral_Line', line, wire, thin=2.0, lod_scale=1.0)
    add('SM_Spiral_Pegs', clips, wood, lod_scale=1.0)
    iron, belt, scale, hull = bob()
    add('SM_Spiral_Bob', (iron, hull), metal, thin=4.0, lod_scale=1.0)
    add('SM_Spiral_Bob_Belt', belt, lead, lod_scale=1.0)
    add('SM_Spiral_Bob_Scale', scale, chalk, thin=5.0, lod_scale=1.0)
    add('SM_Spiral_Bob_Cable', bob_cable(), wire, lod_scale=1.0)
    add('SM_Spiral_Target', target(), metal)
    add('SM_Spiral_Grate', grate(), metal)
    add('SM_Spiral_Staples', staples(), metal)
    RESULT = report(meshes)
