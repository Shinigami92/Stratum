"""Builds the round and angled pieces of the kit in /Game/Stratum/Greybox. Units are cm. Safe to run again.
Needs build_textures.py, build_kit.py and build_kit_demo.py. round_place.py has the table of all pieces and places them.

The materials take their texture from the main direction of each face. On something round that direction changes at 45 degrees, which would be a
hard seam. So the flat pieces of a circle always end at 45 degrees, and a rib, a joint or a strap lies on top. The pieces of 15 degrees never
turn that far.
"""
import importlib
import math
import os
import random
import sys

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)   # an open editor would keep the old version
import round_place as rp
importlib.reload(rp)
import round_lib
importlib.reload(round_lib)
from kit_lib import existing, report, static_mesh
from round_lib import ABOVE, BELOW, LEFT, RIGHT, Curve, Hull, Line, Round, axis, bend, loft_faces, ngon, rect, rounded, upright, wall

HALF = rp.ARC / 2
ALWAYS = 5000.0             # `size` of parts that stay in every LOD


def polar(radius, angle, a=0.0, b=0.0):
    return a + radius * math.cos(math.radians(angle)), b + radius * math.sin(math.radians(angle))


# --- Walls --------------------------------------------------------------------------

class Free:
    """Remembers parts on a wall, so that no two overlap with a face in the same plane. The flat pieces of two parts do not start at the same angle,
    which moves their faces by up to 6 mm, so the depths need more distance."""

    def __init__(self):
        self.parts = []

    def take(self, u0, u1, z0, z1, d, force=False):
        for a0, a1, b0, b1, e in self.parts:
            if u0 < a1 + 1 and u1 > a0 - 1 and z0 < b1 + 1 and z1 > b0 - 1:
                if not force and (abs(d - e) < 1.6 or any(abs(p - q) < 0.8 for p, q in ((u0, a0), (u1, a1), (z0, b0), (z1, b1)))):
                    return False
        self.parts.append((u0, u1, z0, z1, d))
        return True


def wall_panel(radius, inside, seed):
    """Like SM_Wall_*, on a circle. Rings and level pipes sit at the same height on every piece of a radius, so they run around the whole room."""
    r = random.Random(seed)
    way, big, reach = wall(100.0 * radius, inside), 100.0 * radius, rp.RELIEF[radius]
    middle = big if inside else -big
    sign = -1 if inside else 1
    s = Round(relief=True, depth=lambda p: sign * (math.hypot(p[0] - middle, p[1]) - big))
    width = big * math.radians(rp.ARC)
    facet = width / rp.FACETS[radius]
    s.loft(way.stations(-HALF, HALF, rp.FACETS[radius]), rect(-100, 0, 0, rp.PANEL), size=ALWAYS)
    free = Free()

    def piece(u0, u1, z0, z1, d, size=None, bevel=1.5, back=-2.0):
        a, b = math.degrees(u0 / big), math.degrees(u1 / big)
        s.loft(way.stations(a, b, max(1, math.ceil((u1 - u0) / facet - 0.01))), rect(back, d, z0, z1), bevel, {LEFT}, size=size or d)

    scale = reach / 45
    wide = 40 if radius >= 25 else 24
    edge = width / 2 - wide / 2 - 2
    ribs = {6: (-edge,), 12: (-edge,), 25: (-edge, 0, edge), 60: (-edge, -edge / 2, 0, edge / 2, edge)}[radius]
    for u in ribs:
        free.take(u - wide / 2, u + wide / 2, 1, 999, 30 * scale, True)
        piece(u - wide / 2, u + wide / 2, 1, 999, 30 * scale, 30, 2.5)
    for z in (20, 340, 660, 980):
        free.take(-width, width, z - 18, z + 18, 20 * scale, True)
        piece(-width / 2, width / 2, z - 18, z + 18, 20 * scale, 20, 2.5, 0.0)
    around = random.Random(radius)          # the same for all variants
    for z in (185, 500, 822):
        q, d = around.choice([6, 10]) * max(scale, 0.6), around.uniform(0.5, 0.95) * reach
        z += around.uniform(-60, 60)
        free.take(-width, width, z - 0.951 * q, z + 0.951 * q, 1000, True)
        s.loft(way.stations(-HALF, HALF, rp.FACETS[radius]), ngon(d, z, q, 10), smooth=True, size=2 * q)
    placed, wanted = 0, {6: 18, 12: 34, 25: 70, 60: 112}[radius]
    for _ in range(4000):
        if placed == wanted:
            break
        w, h, d = r.choice([20, 40, 60, 120, 200]), r.choice([15, 30, 60, 110]), r.uniform(4, reach)
        if w > 0.6 * width:
            continue
        u, z = r.uniform(-width / 2 + w / 2 + 2, width / 2 - w / 2 - 2), r.uniform(h / 2 + 2, 998 - h / 2)
        if free.take(u - w / 2, u + w / 2, z - h / 2, z + h / 2, d):
            piece(u - w / 2, u + w / 2, z - h / 2, z + h / 2, d)
            placed += 1
    pipes = []
    for i in range(max(1, round(9 * width / 1000))):
        q = r.choice([5, 9, 14]) * max(scale, 0.6)
        u = next((u for u in (r.uniform(-width / 2 + 24, width / 2 - 24) for _ in range(60)) if all(abs(u - v) > q + w + 1 for v, w in pipes)
                  and all(abs(abs(u - v) - wide / 2) > q + 1 for v in ribs)), None)       # not along the chamfer of a rib
        if u is None:
            continue
        pipes.append((u, q))
        x, y, _ = way.at(math.degrees(u / big)).point(r.uniform(0.4, 0.95) * reach, 0)
        s.tube(x, y, 500, q, 994 - 1.4 * i, 12)
    return s, Hull().loft(way.stations(-HALF, HALF, {6: 3, 12: 3, 25: 3, 60: 6}[radius]), rect(-100, reach, 0, rp.PANEL))


def wall_plain(radius, inside):
    """A narrow plain strip, 1 m high. It gets scaled in Z, so only its upright edges have a chamfer. Turns with the texture of SM_Block."""
    way, half = wall(100.0 * radius, inside), rp.ARC / rp.PLAIN[radius] / 2
    corners = [way.at(-half).point(-100, 0), way.at(-half).point(0, 0), way.at(half).point(0, 0), way.at(half).point(-100, 0)]
    back0, p, q, back1 = ((c[0], c[1]) for c in corners)
    cut = 1.2 / math.dist(p, q)
    line = Line((0, 0, 0), (0, 0, 100), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)).stations()
    section = [back0, (p[0] - 1.2, p[1]), (p[0], p[1] + (q[1] - p[1]) * cut), (q[0], q[1] - (q[1] - p[1]) * cut), (q[0] - 1.2, q[1]), back1]
    if not inside:                          # both sides of a wall go through all of it. In one plane their ends flicker, so behind its edge this one is a little narrower
        less = math.copysign(0.6, q[1] - p[1])
        section = [(back0[0], back0[1] + less), (p[0] - 4, p[1] + less), *section[1:5], (q[0] - 4, q[1] - less), (back1[0], back1[1] - less)]
    return Round().loft(line, section, size=ALWAYS), Hull().loft(line, [back0, p, q, back1])


# --- Ledges, ramps and railings --------------------------------------------------------

def ledge(radius, inside, rise=0.0):
    """Slabs with joints, a set back second layer that draws a shadow, brackets below. A ramp rises towards -Y, where the angles in the room grow."""
    way = wall(100.0 * radius, inside)
    slabs = {6: 1, 12: 1, 25: 3, 60: 6}[radius]
    facets = rp.FACETS[radius]
    s = Round()

    def place(t):
        return HALF - rp.ARC * t

    s.blocks(way, HALF, -HALF, slabs, facets // slabs, rect(-12, rp.LEDGE, -24, 0), 1.5, {LEFT}, ALWAYS, rise)
    s.loft(way.stations(HALF, -HALF, facets, rise), rect(-12, rp.LEDGE - 15, -rp.THICK, -23.4), 1.5, {LEFT, ABOVE}, size=60)
    count = {6: 1, 12: 1, 25: 2, 60: 5}[radius]
    for i in range(count):
        t = (i + 0.5) / count
        with s.on(way, place(t), 0, rise * t):
            s.loft(Line((0, -17, 0), (0, 17, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations(), [(-2, -38), (215, -38), (215, -60), (40, -125), (-2, -125)], 2, {0, 4}, size=34)
    s.loft(way.stations(HALF, -HALF, facets, rise), ngon(255, -44.6, 5, 8), smooth=True)
    return s, Hull().loft(way.stations(HALF, -HALF, facets, rise), rect(-12, rp.LEDGE, -rp.THICK, 0))


def rail(radius, inside, share=1, rise=0.0):
    way, half = wall(100.0 * radius, inside), HALF / share
    at = rp.LEDGE - rp.RAIL_INSET
    s = Round()
    for h in (110, 74, 38):
        s.loft(way.stations(half, -half, max(1, rp.FACETS[radius] // share), rise), rect(at - 2.5, at + 2.5, h - 5, h), 0.7)
    return s


def rail_post():
    s = Round().box(0, 0, 54, 4.4, 4.4, 108, bevel=0.6, skip=('-z',)).box(0, 0, 0.8, 13, 13, 1.6, bevel=0.5, skip=('-z',))
    for x in (-4.6, 4.6):
        for y in (-4.6, 4.6):
            s.tube(x, y, 2.1, 1.0, 1.6, 6)
    return s


# --- Domes -----------------------------------------------------------------------------

def dome(radius):
    """15 degrees of a flat dome. It is nowhere steeper than 44 degrees, so the texture never changes its direction."""
    big, high = 100.0 * radius, 100.0 * radius * rp.DOME
    ball = (big * big + high * high) / (2 * high)
    low, steep = high - ball, math.degrees(math.asin(big / ball))
    around = axis(big, x=big)
    bands = {6: 8, 12: 10, 25: 12}[radius]

    def inner(angle, off=0.0):
        return (ball - off) * math.sin(math.radians(angle)), low + (ball - off) * math.cos(math.radians(angle))

    def shell(n):
        edge = math.degrees(math.asin(big / (ball + 60)))
        return ([(big + 100, 0), (big + 100, 40)] + [inner(edge * (1 - i / n), -60) for i in range(n + 1)] + [inner(steep * i / n) for i in range(n + 1)])

    def build(out, error):
        n = bands if error < 4 else max(3, bands // 2) if error < 30 else 3
        points = shell(n)
        loft_faces(out, around.stations(180 - HALF, 180 + HALF, rp.FACETS[radius])(error), lambda t: points, 0, (), range(2 + n + 1, 2 + 2 * n + 1))
    s = Round().part(ALWAYS, build)
    top = math.degrees(math.asin(0.16 * big / ball))
    for side in (-1, 1):                    # half a rib at each side
        with s.at(x=big, yaw=side * HALF):
            line = Curve(ball, (0.0, 0.0, low), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), -1, up=(0.0, 1.0, 0.0))
            s.loft(line.stations(steep, top, bands), rect(-3, 20, *sorted((0, side * 12))), 0, {LEFT, BELOW if side > 0 else ABOVE}, caps=(False, False), size=20)
    for share in (0.16, 0.56):
        r, z = inner(math.degrees(math.asin(share * big / ball)))
        s.loft(around.stations(180 - HALF, 180 + HALF, rp.FACETS[radius]), rect(r - 16, r + 16, z - 27, z + 14), 2, {ABOVE}, caps=('edge', 'edge'), size=26)
    s.loft(around.stations(180 - HALF, 180 + HALF, rp.FACETS[radius]), rect(big - 32, big + 2, 3, 42), 2.5, {RIGHT}, caps=('edge', 'edge'), size=30)
    for first, last in ((0.60, 0.93), (0.21, 0.52)):         # raised fields between the ribs
        angles = [math.degrees(math.asin(share * big / ball)) for share in (first, last)]
        steps = max(2, bands // 3)
        points = [inner(angles[0] + (angles[1] - angles[0]) * i / steps, 5) for i in range(steps + 1)]
        back = [inner(angles[1] + (angles[0] - angles[1]) * i / steps, -3) for i in range(steps + 1)]
        inset = HALF - math.degrees(34 / (first * big))
        if inset > 1:
            s.loft(around.stations(180 - inset, 180 + inset, max(1, rp.FACETS[radius] - 1)), points + back, 1.5, range(steps, 2 * steps + 1), range(1, steps), size=5)
    hull = Hull()
    for i in range(4):
        a, b = steep * i / 4, steep * (i + 1) / 4
        hull.loft(around.stations(180 - HALF, 180 + HALF, 1), [inner(b), inner(b, -60), inner(a, -60), inner(a)])
    return s, hull


# --- Ways --------------------------------------------------------------------------------

class Way:
    """A straight or bent way along +X. `s` is the distance along its middle line."""

    def __init__(self, length=0.0, radius=0.0, angle=0.0, facet=5.0):
        self.radius, self.angle, self.facet = radius, angle, facet
        self.length = length or radius * math.radians(angle)
        self.curve = bend(radius) if radius else None

    def turn(self, s):
        return math.degrees(s / self.radius) if self.radius else 0.0

    def run(self, s0=0.0, s1=None, facet=None):
        s1 = self.length if s1 is None else s1
        if not self.curve:
            return Line((s0, 0, 0), (s1, 0, 0)).stations()
        a, b = self.turn(s0), self.turn(s1)
        return self.curve.stations(a, b, max(1, math.ceil((b - a) / (facet or self.facet) - 0.01)))

    def stretch(self, y):
        """How much longer the way is beside its middle line."""
        return (self.radius - y) / self.radius if self.radius else 1.0

    def on(self, shape, s, x=0.0, y=0.0, z=0.0):
        """The place at `s`. `x` goes straight on from there."""
        a = math.radians(self.turn(s))
        c, d = math.cos(a), math.sin(a)
        px, py = (self.radius * d, self.radius * (1 - c)) if self.radius else (s, 0.0)
        return shape.at(px + c * x - d * y, py + d * x + c * y, z, yaw=math.degrees(a))

    def points(self, s0, s1, y, z, most=30.0):
        n = max(1, math.ceil((s1 - s0) / most))
        found = []
        for i in range(n + 1):
            s = s0 + (s1 - s0) * i / n
            found.append(self.curve.at(self.turn(s)).point(y, z) if self.curve else (s, y, z))
        return found


def wall_conduit(s, way, side, half, z, first, last, radius=4.0, off=9.0):
    """A pipe along a wall at y = side * half. Both ends turn into the wall, with a collar there."""
    y, sunk = side * (half - off), side * (half + 4)
    line = way.points(first, last, y, z)
    ends = [way.points(e, e + 1, sunk, z)[0] for e in (first, last)]
    points = [ends[0], *line, ends[1]]
    corner = rounded([ends[0], line[0], line[1]], 10)[:-1], rounded([line[-2], line[-1], ends[1]], 10)[1:]
    s.path([*corner[0], *points[2:-2], *corner[1]], radius, 10)
    for e in (first, last):
        with way.on(s, e, 0, side * (half - 0.8), z):
            s.tube(0, 0, 0, radius + 3.2, 3, 14, roll=90, bevel=0.6)
    n = max(1, round((last - first) / 110))
    for i in range(n):
        with way.on(s, first + (last - first) * (i + 0.5) / n, 0, side * (half - off / 2), z):
            s.box(0, side * 1.0, 0, 4, off + 2, 3, size=3)
            s.box(0, -side * off / 2, 0, 3.4, 2 * radius + 1.6, 2 * radius + 1.6, size=3, bevel=0.5)


def wall_fields(s, way, side, half, z0, z1, first, last, most=130.0):
    """Raised fields with gaps between them on a wall."""
    long = (last - first) * way.stretch(side * half)
    if long < 26:
        return
    n = max(1, round(long / most))
    gap = 3.0 / way.stretch(side * half)
    for i in range(n):
        a, b = first + (last - first) * i / n + gap / 2, first + (last - first) * (i + 1) / n - gap / 2
        s.loft(way.run(a, b), rect(*sorted((side * (half - 2.4), side * (half + 1))), z0, z1), 1.2, {RIGHT if side > 0 else LEFT}, size=2.4)


def corridor_bend(angle, size):
    width, high, radius = rp.CORRIDOR[size]
    half, way = width / 2, Way(radius=radius, angle=angle)
    s = Round()
    s.loft(way.run(), rect(-half - 40, half + 40, -40, 0), size=ALWAYS)
    s.loft(way.run(), rect(-half - 40, half + 40, high, high + 40), size=ALWAYS)
    for side in (-1, 1):
        s.loft(way.run(), rect(*sorted((side * half, side * (half + 40))), 0, high), 0, {BELOW, ABOVE}, size=ALWAYS)
    for e, ahead in ((0, 1), (way.length, -1)):             # ribs hide the joint with the next piece
        with way.on(s, e):
            x0, x1 = sorted((ahead * 0.6, ahead * 16.6))
            for side in (-1, 1):
                s.span(x0, x1, side * (half - 6), side * (half + 3), -2, high + 2, bevel=1.2, skip=('-z', '+z', '+y' if side > 0 else '-y'), size=6)
            s.span(x0 + 0.7, x1 - 0.7, -half + 4, half - 4, high - 8, high + 2, bevel=1.2, skip=('+z', '-y', '+y'), size=8)
    inner = 8.0
    for side in (-1, 1):
        skip = {BELOW, RIGHT if side > 0 else LEFT}
        s.loft(way.run(inner, way.length - inner), rect(*sorted((side * (half - 3.2), side * (half + 2))), -2, 14), 1, skip, caps=(False, False), size=3.2)
        first = 16.6 / way.stretch(side * half) + 1
        wall_fields(s, way, side, half, 24, high - 58, first, way.length - first)
    s.loft(way.run(inner, way.length - inner), rect(-24, 24, high - 6.6, high + 1), 1.2, {ABOVE}, caps=(False, False), size=6.6)
    if way.length * way.stretch(-half) > 130:
        wall_conduit(s, way, -1, half, high - 32, 32, way.length - 32)
    c = Hull()
    for section in (rect(-half - 40, half + 40, -40, 0), rect(-half - 40, half + 40, high, high + 40), rect(half, half + 40, 0, high), rect(-half - 40, -half, 0, high)):
        c.loft(way.run(), section)
    return s, c


def floor_bend(angle, size):
    width, _, radius = rp.CORRIDOR[size]
    half, way = width / 2, Way(radius=radius, angle=angle)
    s = Round().loft(way.run(), rect(-half, half, -24, 0), 1.5, size=ALWAYS)
    s.loft(way.run(), rect(-half + 15, half - 15, -rp.THICK, -23.4), 1.5, {ABOVE}, size=60)
    return s, Hull().loft(way.run(), rect(-half, half, -rp.THICK, 0))


def rail_bend(angle, size):
    width, _, radius = rp.CORRIDOR[size]
    way, at = Way(radius=radius, angle=angle), width / 2 - rp.RAIL_INSET
    s = Round()
    for h in (110, 74, 38):
        for side in (-1, 1):
            s.loft(way.run(), rect(side * at - 2.5, side * at + 2.5, h - 5, h), 0.7)
    return s


def vault(way):
    """Barrel vault: walls up to 170, half a circle above."""
    half, spring = rp.VAULT_WIDTH / 2, rp.VAULT_HIGH - rp.VAULT_WIDTH / 2
    outside = half + 40

    def build(out, error):
        n = 24 if error < 1 else 12 if error < 8 else 6 if error < 40 else 4
        section = [(half, 0), *(polar(half, 180 * i / n, 0, spring) for i in range(n + 1)), (-half, 0), (-outside, 0), (-outside, rp.VAULT_HIGH + 40), (outside, rp.VAULT_HIGH + 40), (outside, 0)]
        loft_faces(out, way.run()(error), lambda t: section, 0, {n + 2, n + 6}, range(1, n + 2))
    s = Round().part(ALWAYS, build).loft(way.run(), rect(-outside, outside, -40, 0), size=ALWAYS)

    def strip(angle, width, r0=None):
        """Along the vault, at an angle around it."""
        r0, turn = r0 or half - 6, math.degrees(width / 2 / half)
        section = [polar(r, a, 0, spring) for r, a in ((r0, angle - turn), (half + 2, angle - turn), (half + 2, angle + turn), (r0, angle + turn))]
        s.loft(way.run(8, way.length - 8), section, 1.2, {1}, caps=(False, False), size=6)

    for angle in (45, 135):                 # here the texture changes its direction
        strip(angle, 17)
    strip(90, 24, half - 7)
    places = [(0, 9.6), (way.length, -9.6)] + ([(way.length / 2, 0)] if not way.radius else [])
    for e, ahead in places:
        with way.on(s, e, ahead):
            s.loft(upright(half, spring).stations(0, 180, 24), rect(-9, 2, -9, 9), 1.2, {RIGHT}, caps=(False, False), size=9)
            for side in (-1, 1):
                s.span(-9, 9, side * (half - 9), side * (half + 2), -2, spring, bevel=1.2, skip=('-z', '+z', '+y' if side > 0 else '-y'), size=9)
    bays = [(18.6, way.length - 18.6)] if way.radius else [(18.6, way.length / 2 - 9), (way.length / 2 + 9, way.length - 18.6)]
    for side in (-1, 1):
        back = RIGHT if side > 0 else LEFT
        s.loft(way.run(8, way.length - 8), rect(*sorted((side * (half - 4), side * (half + 2))), -2, 15), 1, {BELOW, back}, caps=(False, False), size=4)
        s.loft(way.run(8, way.length - 8), rect(*sorted((side * (half - 5), side * (half + 2))), spring - 7, spring + 5), 1, {back}, caps=(False, False), size=5)
        for first, last in bays:
            margin = 2 / way.stretch(side * half)
            wall_fields(s, way, side, half, 23, spring - 14, first / way.stretch(side * half) + margin if way.radius else first + margin,
                        way.length - first / way.stretch(side * half) - margin if way.radius else last - margin, 100)
    for first, last in bays:
        wall_conduit(s, way, -1, half, spring + 22, first + 14, last - 14, 3.6, 13)
    c = Hull().loft(way.run(), rect(-outside, outside, -40, 0))
    for side in (-1, 1):
        c.loft(way.run(), rect(*sorted((side * half, side * outside)), 0, spring))
    for i in range(8):
        a, b = 22.5 * i, 22.5 * (i + 1)
        c.loft(way.run(), [polar(half, a, 0, spring), polar(outside, a, 0, spring), polar(outside, b, 0, spring), polar(half, b, 0, spring)])
    return s, c


def steel_way(meters):
    return Way(radius=100.0 * meters, angle=rp.WAY_BEND, facet={30: 2.5, 80: 10 / 6}[meters])


def round_bar(s, way, y, z, radius, sides=10):
    """A thin pipe along the way."""
    def build(out, error):
        n = s.fewer(sides, radius, error)
        loft_faces(out, way.run()(error), lambda t: ngon(y, z, radius, n), smooth=True)
    return s.part(2 * radius, build)


def walkway_curve(meters, rails):
    """SM_Walkway on a circle. The slats of M_Deck run across the way, a whole number of them per piece."""
    way = steel_way(meters)
    big = way.radius
    slats = round(way.length / 20) * 20 / way.length

    def flat(p):
        return big * math.atan2(p[0], big - p[1]) * slats, big - math.hypot(p[0], big - p[1])

    s = Round(flat=flat).loft(way.run(), rect(-200, 200, -12, 0), size=ALWAYS)
    for y in (-185, 185):
        s.loft(way.run(), rect(y - 10, y + 10, -58, -12), 1.5, {ABOVE})
    count = round(way.length / 100)
    for i in range(count):
        with way.on(s, way.length * (i + 0.5) / count):
            s.box(0, 0, -25, 14, 366, 26)
            for y in (-194, 194) if rails else ():
                s.box(0, y, 55, 5, 5, 110)
    c = Hull().loft(way.run(), rect(-200, 200, -40, 0))
    for y in (-194, 194) if rails else ():
        for z in (38, 74, 110):
            round_bar(s, way, y, z, 2.6)
        c.loft(way.run(), rect(y - 5, y + 5, 0, 110))
    return s, c


def truss_curve(meters):
    """SM_Truss on a circle. The number of bays is even, so the diagonals go on in the next piece."""
    way = steel_way(meters)
    bays = {30: 2, 80: 6}[meters]
    s = Round()
    for y in (-150, 150):
        for z in (-150, 150):
            s.loft(way.run(), rect(y - 12, y + 12, z - 12, z + 12), size=60)

    def place(k, y, z):
        return way.points(way.length * k / bays, way.length * k / bays + 1, y, z)[0]

    for i in range(bays):
        with way.on(s, way.length * (i + 0.5) / bays):
            for side in (-150, 150):
                s.box(0, side, 0, 14, 14, 300)
                s.box(0, 0, side, 14, 300, 14)
    line = [(0, 0)] + [(i + 0.5, 138 if i % 2 == 0 else -138) for i in range(bays)] + [(bays, 0)]
    for y in (-150, 150):
        for (k0, z0), (k1, z1) in zip(line, line[1:]):
            s.bar(place(k0, y, z0), place(k1, y, z1), 9, 9)
    return s, Hull().loft(way.run(facet=5), rect(-162, 162, -162, 162))


def track(way):
    """Two girders, sleepers one can walk on, two rails and a cable duct."""
    s = Round()
    for y in (-100, 100):
        s.loft(way.run(), rect(y - 15, y + 15, -70, -15), 1.5, size=ALWAYS)
        s.loft(way.run(), rect(y - 24, y + 24, -74, -69.2), 1, size=5)
    count = round(way.length / 63)
    for i in range(count):
        with way.on(s, way.length * (i + 0.5) / count):
            s.box(0, 0, -8, 25, 320, 16, bevel=1.2)
            for y in (-100, 100):
                s.box(0, y, 0.8, 19, 30, 2.8, size=3)
                for x, dy in ((-5, -11.5), (5, 11.5)):
                    s.tube(x, y + dy, 3.2, 1.7, 2.4, 6)
            if i % 4 == 2:
                s.box(0, 0, -42, 12, 172, 22)
    for y in (-100, 100):
        s.loft(way.run(), rect(y - 7.5, y + 7.5, 2, 4.4), 0, {BELOW}, size=5)
        s.loft(way.run(), rect(y - 1.4, y + 1.4, 4, 14), 0, {BELOW, ABOVE}, size=5)
        s.loft(way.run(), rect(y - 3.6, y + 3.6, 13.4, 18), 0.8, size=5)
    s.loft(way.run(), rect(136, 156, -1, 9), 1, {BELOW}, size=9)
    return s, Hull().loft(way.run(), rect(-160, 160, -40, 0))


# --- Arches ------------------------------------------------------------------------------

def joint_plates(s, curve, angles, a0, a1, half, wide, bolt):
    """Steel plates with bolts over the joints of an arch, on both sides. `wide`: in cm along the arch."""
    for angle in angles:
        turn = math.degrees(wide / 2 / (curve.radius + a0))
        for side in (-1, 1):
            s.loft(curve.stations(angle - turn, angle + turn, 1), rect(a0, a1, *sorted((side * (half - 1), side * (half + 3)))), 0.8, {ABOVE if side < 0 else BELOW}, size=3)
            station = curve.at(angle)
            for a in (a0 + (a1 - a0) * 0.2, a0 + (a1 - a0) * 0.8):
                p, q = station.point(a, side * (half + 2.6)), station.point(a, side * (half + 3 + bolt))
                s.path([p, q], bolt, 6)


def arch(span, thick, deep, leg, step, block):
    """Half a circle on two legs, out of blocks with joints. `step`: degrees per flat piece, `block`: per block."""
    inner, half = span / 2, deep / 2
    curve = upright(inner, leg)
    count, scale = round(180 / block), thick / 90
    s = Round()
    s.blocks(curve, 0, 180, count, round(block / step), rect(0, thick, -half, half), 2.5, size=ALWAYS)
    for side in (-1, 1):
        y0, y1 = inner, inner + thick
        s.span(-half, half, side * y0, side * y1, 0, leg, bevel=2.5, skip=('-z',), size=ALWAYS)
        s.span(-0.2 * deep, 0.2 * deep, side * (y0 - 7), side * (y0 + 2), 0, leg, bevel=1.5, skip=('-z', '+z', '+y' if side > 0 else '-y'), size=7)
        s.span(-half - 7, half + 7, side * (y1 - 2), side * (y1 + 10), 0, leg, bevel=1.5, skip=('-z', '+z'), size=9)
        s.span(-half - 14, half + 14, side * (y0 - 13), side * (y1 + 17), 0, 24 + 22 * scale, bevel=2.5, skip=('-z',), size=14)
        s.span(-half - 11, half + 11, side * (y0 - 10), side * (y1 + 14), leg - 13, leg + 9, bevel=2.0, size=11)
    s.loft(curve.stations(0, 180, round(180 / step)), rect(-7, 2, -0.2 * deep, 0.2 * deep), 1.5, {RIGHT}, caps=(False, False), size=7)
    s.loft(curve.stations(0, 180, round(180 / step)), rect(thick - 2, thick + 10, -half - 7, half + 7), 1.5, caps=(False, False), size=9)
    joint_plates(s, curve, [i * block for i in range(1, count)], thick * 0.22, thick * 0.8, half, 14 + 8 * scale, 1.8 + 0.9 * scale)
    c = Hull().loft(curve.stations(0, 180, round(180 / block) * 2), rect(0, thick, -half, half))
    for side in (-1, 1):
        c.span(-half, half, side * inner, side * (inner + thick), 0, leg)
    return s, c


def buttress():
    """Leans from the floor against a wall, one can walk through below it. Origin at the foot of the wall."""
    curve = Curve(900.0, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), up=(0.0, 1.0, 0.0))

    def thick(angle):
        return 220 - 85 * angle / 90

    s = Round().blocks(curve, 0, 90, 6, 4, lambda t: rect(0, thick(90 * t), -80, 80), 3, size=ALWAYS)
    s.loft(curve.stations(0, 90, 24), lambda t: rect(thick(90 * t) - 2, thick(90 * t) + 13, -92, 92), 1.5, size=12)
    s.loft(curve.stations(0, 90, 24), rect(-9, 2, -26, 26), 1.5, {RIGHT}, caps=(False, False), size=9)
    for angle in (15, 30, 45, 60, 75):
        joint_plates(s, curve, [angle], 40, thick(angle) - 40, 80, 26, 3.0)
    s.span(-4, 47, -118, 118, 855, 1078, bevel=3, skip=('-x',), size=40)
    s.span(-4, 60, -60, 60, 820, 900, bevel=3, skip=('-x',), size=40)
    s.span(868, 1158, -112, 112, 0, 46, bevel=3, skip=('-z',), size=30)
    s.span(882, 1146, -99, 99, 0, 92, bevel=3, skip=('-z',), size=18)
    c = Hull().loft(curve.stations(0, 90, 12), lambda t: rect(0, thick(90 * t), -80, 80))
    return s, c.span(868, 1158, -112, 112, 0, 46).span(882, 1146, -99, 99, 0, 92)


def portal():
    """Round frame around a door opening of 240 x 290. It reaches a little into the opening, so it hides the cut edge of the wall."""
    big, z, back, front = rp.PORTAL_RADIUS, rp.PORTAL_HIGH, rp.PORTAL_BACK, 30.0
    y, top = 119.2, 289.2
    low = -math.degrees(math.asin(z / big))
    n = 30
    around = [polar(big, low + (180 - 2 * low) * i / n, 0, z) for i in range(n + 1)]
    section = [*around, (-y, 0), (-y, top), (y, top), (y, 0)]
    line = Line((back, 0, 0), (front, 0, 0)).stations()
    s = Round().loft(line, section, 2.5, {n, n + 4}, range(1, n), caps=(False, True), size=ALWAYS)
    s.loft(upright(big, z).stations(low - 3, 180 - low + 3, 30), rect(-24, 10, 20, rp.PORTAL_FRONT), 2, size=10)
    for side in (-1, 1):
        s.span(26, 36, side * (y + 1), side * (y + 14), 0, top + 13.2, bevel=1.2, skip=('-x', '-z'), size=6)
    s.span(26, 35.2, -y - 0.4, y + 0.4, top + 1, top + 14, bevel=1.2, skip=('-x', '-y', '+y'), size=6)
    for i in range(17):
        p = polar(big - 7, -30 + 15 * i, 0, z)
        s.tube(rp.PORTAL_FRONT + 0.6, *p, 2.8, 2.4, 6, pitch=90, bevel=0.5)
    for side in (-1, 1):                    # hinge blocks in the wide parts of the frame
        for h in (70, 145, 220):
            s.span(28, 34, side * 150, side * 190, h - 12, h + 12, bevel=1.2, skip=('-x',), size=4)
    c = Hull()
    high = math.degrees(math.acos(y / big))
    for side in (-1, 1):
        right = [(y, 0)] + [polar(big, low + (high - low) * i / 5, 0, z) for i in range(6)]
        c.loft(Line((back, 0, 0), (38, 0, 0)).stations(), [(side * a, b) for a, b in right])
    c.loft(Line((back, 0, 0), (38, 0, 0)).stations(), [(y, top)] + [polar(big, high + (180 - 2 * high) * i / 4, 0, z) for i in range(5)] + [(-y, top)])
    return s, c


def round_gate():
    """A ring one walks through along X. The floor is a chord of the circle."""
    inner, thick, half, z = 600.0, 150.0, 110.0, 480.0
    curve = upright(inner, z)
    s = Round().blocks(curve, 0, 360, 18, 4, rect(0, thick, -half, half), 3.5, size=ALWAYS)
    s.loft(curve.stations(0, 360, 72), rect(thick - 3, thick + 14, -half - 14, half + 14), caps=(False, False), size=14)
    s.loft(curve.stations(0, 360, 72), rect(-9, 2, -34, 34), 0, {RIGHT}, caps=(False, False), size=9)
    joint_plates(s, curve, [20 * i for i in range(18)], 34, 122, half, 30, 3.2)
    chord = math.sqrt(inner * inner - z * z)
    first = 180 + math.degrees(math.asin(z / inner))
    n = 12
    below = [polar(inner + 3, first + (540 - 2 * first) * i / n, 0, z) for i in range(1, n)]
    s.loft(Line((-half - 6, 0, 0), (half + 6, 0, 0)).stations(), [(chord + 2, 0), (-chord - 2, 0), *below], 2, range(1, n + 1), range(2, n + 1), size=ALWAYS)
    for x in (-half + 12, half - 12):
        s.span(x - 9, x + 9, -chord + 20, chord - 20, -2, 1.4, size=3)           # worn threshold strips
    c = Hull().loft(curve.stations(0, 360, 36), rect(0, thick, -half, half))
    return s, c.loft(Line((-half - 6, 0, 0), (half + 6, 0, 0)).stations(), [(chord, 0), (-chord, 0), (-240, -72), (240, -72)])


# --- Large round things --------------------------------------------------------------------

def tank():
    """Five courses of plates, ribs, rings, and a ladder that starts out of reach."""
    big, high = 1000.0, 2000.0
    around = axis(big + 12)
    s = Round()

    def plates(out, error):
        count = 5 if error < 3 else 1
        for i in range(count):              # every second course sits a bit further out
            section = rect(big - 60, big + (1.4 if i % 2 else 0.0), high * i / count, high * (i + 1) / count)
            loft_faces(out, around.stations(0, 360, 72)(error), lambda t: section, 0, {LEFT, ABOVE, BELOW}, caps=(False, False))
    s.part(ALWAYS, plates)
    for i in range(1, 5):
        s.loft(around.stations(0, 360, 72), rect(big - 2, big + 10, 400 * i - 8, 400 * i + 8), 0, {LEFT}, caps=(False, False), size=12)
    s.loft(around.stations(0, 360, 72), rect(big - 2, big + 16, -4, 26), 0, {LEFT, BELOW}, caps=(False, False), size=20)
    s.loft(around.stations(0, 360, 72), rect(big - 50, big + 14, high - 6, high + 13), 0, {LEFT}, caps=(False, False), size=20)
    s.loft(around.stations(0, 360, 36), [(0, high - 4), (big - 40, high - 4), (big - 40, high + 4), (0, high + 70)], 0, {0, 1, 3}, caps=(False, False), size=ALWAYS)
    for k in range(8):                      # the ones at 45 degrees also hide where the texture changes its direction
        with s.on(around, 45 * k, big):
            s.span(-2, 17, -11, 11, 20, high - 5, bevel=1.5, skip=('-x', '-z', '+z'), size=17)
    r = random.Random(77)
    for i in range(5):                      # welded seams between the plates, and patches
        for k in range(12):
            angle = 30 * k + (15 if i % 2 else 0) + 6
            if min(abs((angle + 22.5) % 45 - 22.5), 99) < 1.5:
                continue
            with s.on(around, angle, big):
                s.span(-3, 2.6, -4, 4, 400 * i + 9, 400 * i + 391, skip=('-x', '-z', '+z'), size=3)
    for k in range(9):
        angle, z, wide, tall = r.uniform(0, 360), r.uniform(150, 1800), r.uniform(1.6, 3.6), r.uniform(50, 130)
        if abs((angle + 22.5) % 45 - 22.5) > 5:
            s.loft(around.stations(angle - wide, angle + wide, 2), rect(big - 2, big + 3.4 + 0.3 * k, z - tall / 2, z + tall / 2), 0.8, {LEFT}, size=4)
    # Ladder with a cage. It begins at 3.4 m, so nobody takes it for a way on
    with s.on(around, 20, big):
        for y in (-24, 24):
            s.span(24, 27, y - 3, y + 3, 340, 2105, size=6)
            for z in range(400, 2000, 320):
                s.span(-2, 25, y - 1.5, y + 1.5, z - 3, z + 3, size=4)
        for i in range(58):
            s.box(25.5, 0, 355 + 30 * i, 2.6, 42, 2.6, skip=('-y', '+y'), size=3)
        hoops = [540 + 150 * i for i in range(11)]
        for z in hoops:
            s.path([(25, -24, z), (45, -36, z), (75, -36, z), (95, -20, z), (100, 0, z), (95, 20, z), (75, 36, z), (45, 36, z), (25, 24, z)], 1.6, 4, size=4)
        for x, y in ((74, -36), (99, 0), (74, 36)):
            s.span(x - 0.8, x + 0.8, y - 2.4, y + 2.4, 540, 2040, size=4)
    with s.on(around, -24, big):            # manhole
        s.tube(8, 0, 130, 44, 22, 24, pitch=90, closed=True, bevel=1).tube(21, 0, 130, 54, 5, 24, pitch=90, closed=True, bevel=1)
        for i in range(12):
            a, b = polar(48, 30 * i + 15, 0, 130)
            s.tube(25, a, b, 2.4, 4, 6, pitch=90)
        s.path([(23, 0, 146), (31, 0, 144), (31, 0, 116), (23, 0, 114)], 1.5, 6)
    with s.on(around, 160, big):            # a pipe goes in near the bottom
        s.path(rounded([(-5, 0, 95), (85, 0, 95), (85, 0, -6)], 34, 6), 16, 16)
        s.tube(6, 0, 95, 27, 6, 20, pitch=90, closed=True, bevel=0.8).tube(85, 0, 5, 27, 6, 20, closed=True, bevel=0.8).tube(85, 0, 55, 27, 6, 20, closed=True, bevel=0.8)
    c = Hull()
    for i in range(18):
        c.prism([(0, 0), polar(big, 20 * i), polar(big, 20 * i + 10), polar(big, 20 * i + 20)], 0, [high + 70, high + 10, high + 10, high + 10])
    return s, c


PIPE_IN, PIPE_OUT, PIPE_Z = rp.PIPE_RADIUS, rp.PIPE_RADIUS + rp.PIPE_SHELL, rp.PIPE_AXIS


def pipe_shell(s, way):
    def shell(out, error):
        n = 32 if error < 4 else 16 if error < 14 else 8
        for r in (PIPE_OUT, PIPE_IN):
            loft_faces(out, way.run()(error), lambda t: ngon(0, PIPE_Z, r, n), smooth=True, caps=(False, False), inside=r == PIPE_IN)
    s.part(ALWAYS, shell)
    for k in range(4):                      # straps along the pipe, where the texture changes its direction
        angle = 45 + 90 * k
        for r0, r1, back in ((PIPE_OUT - 1, PIPE_OUT + 1.8, 3), (PIPE_IN - 1.6, PIPE_IN + 1, 1)):
            if r0 < PIPE_IN and k > 1:      # below the floor
                continue
            s.loft(way.run(), [polar(r, a, 0, PIPE_Z) for r, a in ((r0, angle - 1.8), (r1, angle - 1.8), (r1, angle + 1.8), (r0, angle + 1.8))], 0, {back}, caps=(False, False), size=3)
    floor = math.sqrt(PIPE_IN ** 2 - PIPE_Z ** 2) - 1
    s.loft(way.run(0.8, way.length - 0.8), rect(-floor, floor, -5, 0), 0, {RIGHT, LEFT}, size=30)
    n = max(1, round(way.length / 200))
    for i in range(1, n):                   # strips over the joints of the floor plates
        with way.on(s, way.length * i / n):
            s.box(0, 0, 0.2, 9, 2 * floor - 12, 2, bevel=0.5, skip=('-z',))
    for side in (-1, 1):
        s.loft(way.run(0.8, way.length - 0.8), rect(*sorted((side * (floor - 5), side * (floor + 2.5))), 0, 4.5), 0.6, {BELOW}, size=4)


def pipe_ring(s, way, where, profile, sides=32, size=10):
    """Turned around the axis of the pipe. The heights of the profile go along +X."""
    with way.on(s, where, 0, 0, PIPE_Z):
        with s.at(pitch=-90):
            s.lathe(0, 0, 0, profile, sides, size=size)


FLANGE = [(PIPE_IN, 0.0), (229, 0.0), (230, 1.0), (230, 6.2), (229, 7.2), (PIPE_OUT - 2, 7.2)]
LIP = [(PIPE_IN + 0.5, 6.0), (PIPE_IN - 3.5, 6.0), (PIPE_IN - 3.5, 0.0), (PIPE_IN, 0.0)]


def pipe_flanges(s, way, ends=(True, True)):
    """Half a flange with bolts at each end, the other half belongs to the next piece."""
    for on, where, back in ((ends[0], 0.0, 1), (ends[1], way.length, -1)):
        if not on:
            continue
        for profile, size in ((FLANGE, 18), (LIP, 3.5)):
            pipe_ring(s, way, where, profile if back > 0 else [(r, -x) for r, x in reversed(profile)], size=size)
        with way.on(s, where):
            for i in range(16):
                y, z = polar(221.5, 22.5 * i + 11.25, 0, PIPE_Z)
                s.tube(back * 8.8, y, z, 3.2, 3.6, 6, pitch=90, size=3.6)


def pipe_collision(way):
    c = Hull().loft(way.run(facet=15), rect(-142, 142, -40, 0))
    for i in range(16):
        a, b = 22.5 * i, 22.5 * (i + 1)
        if i not in (11, 12):               # below the floor
            c.loft(way.run(facet=15), [polar(PIPE_IN, a, 0, PIPE_Z), polar(PIPE_OUT, a, 0, PIPE_Z), polar(PIPE_OUT, b, 0, PIPE_Z), polar(PIPE_IN, b, 0, PIPE_Z)])
    return c


RIB = [(PIPE_OUT - 2, -4.5), (221, -4.5), (221, 4.5), (PIPE_OUT - 2, 4.5)]


def big_pipe(way):
    s = Round()
    pipe_shell(s, way)
    pipe_flanges(s, way)
    for where in ((way.length / 3, way.length * 2 / 3) if not way.radius else (way.length / 4, way.length / 2, way.length * 3 / 4) if way.angle > 45 else (way.length / 2,)):
        pipe_ring(s, way, where, RIB)
        if way.angle > 45 and where == way.length / 2:          # at 45 degrees also inside
            pipe_ring(s, way, where, [(r, x - 3) for r, x in LIP], size=3.5)
    return s, pipe_collision(way)


def pipe_end():
    """The mouth of the pipe, with what is left of its grate."""
    way = Way(length=150.0)
    s = Round()
    pipe_shell(s, way)
    pipe_flanges(s, way, (True, False))
    pipe_ring(s, way, 0, [(PIPE_OUT - 2, 106), (237, 106), (239, 108), (239, 149), (237, 151), (PIPE_IN - 1, 151), (PIPE_IN - 1, 108)], size=20)
    low = math.degrees(math.asin((PIPE_Z + 4) / PIPE_IN))
    below = [polar(PIPE_IN, 180 + low + (180 - 2 * low) * i / 10, 0, PIPE_Z) for i in range(11)]
    s.loft(Line((143, 0, 0), (147, 0, 0)).stations(), below, size=20)
    r = random.Random(5)
    for i, y in enumerate(range(-150, 151, 50)):
        top = PIPE_Z + math.sqrt((PIPE_IN - 1) ** 2 - y * y)
        length = r.uniform(12, 30) if i % 3 else r.uniform(34, 46)
        s.path([(128, y, top + 4), (128, y, top - 0.6 * length), (128 + r.uniform(-7, 9), y + r.uniform(-4, 4), top - length)], 2.3, 8)
    for z, long in ((235, 38), (120, 21)):
        y = math.sqrt((PIPE_IN - 1) ** 2 - (z - PIPE_Z) ** 2)
        s.path([(133, -y - 4, z), (133, -y + long * 0.6, z), (138, -y + long, z - 5)], 2.0, 8)
    return s, pipe_collision(way)


def pipe_saddle():
    """What a pipe lies on. A block with a round bed."""
    n, r = 16, PIPE_OUT + 0.8
    bed = [polar(r, -30 - 120 * i / n, 0, PIPE_Z) for i in range(n + 1)]
    section = [(-230, -170), (230, -170), (230, bed[0][1]), *bed, (-230, bed[0][1])]
    s = Round().loft(Line((-26, 0, 0), (26, 0, 0)).stations(), section, 2.5, (), range(4, n + 3), size=ALWAYS)
    s.box(0, 0, -160, 78, 500, 22, bevel=2.5, skip=('-z',))
    for side in (-1, 1):
        s.box(0, side * 207, -20, 70, 26, 112, bevel=2)
        for x in (-28, 28):
            s.tube(x, side * 240, -147, 3, 5, 6)
    c = Hull().span(-30, 30, -230, 230, -170, -64)
    for side in (-1, 1):
        c.loft(Line((-30, 0, 0), (30, 0, 0)).stations(), [(side * y, z) for y, z in ((100, -64), (230, -64), (230, 44), (184, 44), (100, -38))])
    return s, c


# --- Spiral stairs ---------------------------------------------------------------------------

STEP = rp.SPIRAL_TURN / rp.SPIRAL_STEPS          # height of a step, 16.7 cm
TREAD = 360 / rp.SPIRAL_STEPS


def spiral_stair(turn):
    """The walking surface of the collision runs through the middle of every step, so it is never more than 8 cm off."""
    steps, high = round(turn / TREAD), rp.SPIRAL_TURN * turn / 360
    around, inner, outer = axis(rp.SPIRAL_OUT), rp.SPIRAL_IN, rp.SPIRAL_OUT
    s = Round().tube(0, 0, high / 2, inner, high, 24, closed=True, size=ALWAYS)
    with s.at(z=high * 0.25 / turn):        # ends a bit behind the faces of the first and the last step
        s.loft(around.stations(0.25, turn - 0.25, 2 * steps, high * (1 - 0.5 / turn)), rect(inner - 4, outer - 9, -34, -10), 0, {LEFT}, size=ALWAYS)
    for i in range(steps):
        z = STEP * (i + 0.5)
        s.loft(around.stations(TREAD * i, TREAD * (i + 1) + (0.8 if i < steps - 1 else 0), 2), rect(inner - 4, outer, z - 19.5, z), 1.2, {LEFT}, caps=(True, i == steps - 1), size=19)
    for k in range(4):                      # strips on the column
        with s.at(yaw=45 + 90 * k):
            s.span(inner - 3, inner + 2.6, -5, 5, 0, high, bevel=0.8, skip=('-x', '-z', '+z'), size=3)
    for z in range(100, round(high), 200):
        s.lathe(0, 0, z - 6, [(inner - 2, 0), (inner + 5, 0), (inner + 6, 1), (inner + 6, 11), (inner + 5, 12), (inner - 2, 12)], 24, size=6)
    c = Hull()
    for a, b in ((inner - 8, 150), (150, outer + 3)):
        c.loft(around.stations(0, turn, 2 * steps, high), rect(a, b, -34, 0))
    for shift in (0, 30):
        c.prism([polar(inner + 1, 60 * i + shift) for i in range(6)], 0, high)
    return s, c


def spiral_landing():
    around, half = axis(rp.SPIRAL_OUT), rp.SPIRAL_LANDING / 2
    s = Round()
    s.blocks(around, 0, 2 * half, 2, 4, rect(rp.SPIRAL_IN - 4, rp.SPIRAL_OUT, -22, 0), 1.5, {LEFT}, ALWAYS)
    s.loft(around.stations(0, 2 * half, 8), rect(rp.SPIRAL_IN - 4, rp.SPIRAL_OUT - 9, -34, -21.4), 1.5, {LEFT, ABOVE}, size=12)
    c = Hull()
    for a, b in ((rp.SPIRAL_IN - 8, 150), (150, rp.SPIRAL_OUT + 3)):
        c.loft(around.stations(0, 2 * half, 4), rect(a, b, -34, 0))
    return s, c


def spiral_rail(rise):
    around, at = axis(rp.SPIRAL_OUT), rp.SPIRAL_OUT - rp.RAIL_INSET
    s = Round()
    for h in (110, 74, 38):
        s.loft(around.stations(0, rp.SPIRAL_RAIL, 4, rise), rect(at - 2.5, at + 2.5, h - 5, h), 0.7)
    with s.on(around, TREAD / 2, at, rise * TREAD / 2 / rp.SPIRAL_RAIL):        # in the middle of a step, where its top is as high as the line of the bars
        s.box(0, 0, 54, 4.4, 4.4, 108, bevel=0.6, skip=('-z',)).box(0, 0, 0.8, 13, 13, 1.6, bevel=0.5, skip=('-z',))
    return s, Hull().loft(around.stations(0, rp.SPIRAL_RAIL, 4, rise), rect(at - 5, at + 5, 0, rp.RAIL_HIGH))


# --- Against right angles -------------------------------------------------------------------------

UPWARDS = Line((0, 0, 0), (0, 0, rp.PANEL), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))


def corner_details(s, curve, sign):
    """Rings and a strip at 45 degrees for the round corners. `sign`: 1 if the round side looks away from the middle of the circle."""
    size = 1 if curve.radius < 200 else 2
    for z in (20, 340, 660, 980):
        s.loft(curve.stations(0, 90, 12), rect(*sorted((0, 7 * size * sign)), z - 14, z + 14), 1.5, {LEFT if sign > 0 else RIGHT}, size=9)
    angle = math.degrees(8 * size / curve.radius)
    s.loft(curve.stations(45 - angle, 45 + angle, 2), rect(*sorted((-2 * sign, 5 * size * sign)), 1, 999), 1.5, {LEFT if sign > 0 else RIGHT}, size=8)


def corner_in(radius):
    """Fills an inner corner with a hollow. The corner is at the origin, the room at +X +Y."""
    n = 12
    middle = (radius, radius)
    hollow = [polar(radius, 270 - 90 * i / n, *middle) for i in range(n + 1)]
    s = Round().loft(UPWARDS.stations(), [(-6, -6), (radius, -6), *hollow, (-6, radius)], 0, {0, n + 3}, range(3, n + 2), size=ALWAYS)
    curve = Curve(radius, (*middle, 0.0), (-1.0, 0.0, 0.0), (0.0, -1.0, 0.0))
    corner_details(s, curve, -1)
    c = Hull()
    for i in range(6):
        c.prism([(-6, -6), polar(radius, 270 - 15 * i, *middle), polar(radius, 255 - 15 * i, *middle)], 0, rp.PANEL)
    return s, c


def corner_out(radius):
    """Round outer corner. The tip that it replaces is at the origin, the walls go on at -X and -Y."""
    n = 12
    middle = (-radius, -radius)
    outer = [polar(radius, 90 * i / n, *middle) for i in range(n + 1)]
    s = Round().loft(UPWARDS.stations(), [middle, *outer], 0, {0, n + 1}, range(2, n + 1), size=ALWAYS)
    corner_details(s, Curve(radius, (*middle, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), 1)
    c = Hull()
    for i in range(2):
        c.prism([middle, *(polar(radius, 45 * i + 15 * k, *middle) for k in range(4))], 0, rp.PANEL)
    return s, c


def pilaster():
    """Half a column on a wall."""
    n, r = 24, 60.0
    s = Round().loft(UPWARDS.stations(), [(-4, -r), *(polar(r, -90 + 180 * i / n) for i in range(n + 1)), (-4, r)], 0, {n + 2}, range(2, n + 1), size=ALWAYS)
    half = Curve(0.0, (0.0, 0.0, 0.0), (0.0, -1.0, 0.0), (1.0, 0.0, 0.0), reach=r)
    for z0, z1, out in ((0, 46, 16), (46, 62, 8), (938, 954, 8), (954, 1000, 16), (322, 352, 5), (648, 678, 5)):
        s.loft(half.stations(0, 180, 24), rect(r, r + out, z0, z1), 1.8, {LEFT}, size=out)
    for angle in (45, 135):                 # where the texture changes its direction
        with s.on(half, angle, r):
            s.span(-2, 3, -5, 5, 60, 940, bevel=0.8, skip=('-x', '-z', '+z'), size=4)
    c = Hull().prism([(-4, -r), *(polar(r + 2, -90 + 45 * i) for i in range(5)), (-4, r)], 0, rp.PANEL)
    return s, c


def nose(n=10):
    """Half circle of the rounded edge of a slab: 40 thick, 20 out, top at 0."""
    return [polar(20, -90 + 180 * i / n, 0, -20) for i in range(n + 1)]


def slab_edge():
    n = 12
    line = Line((0, -200, 0), (0, 200, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations()
    s = Round().loft(line, [(-3, -40), *nose(n), (-3, 0)], 0, {n + 2}, range(1, n + 2), size=ALWAYS)
    s.loft(Line((0, -199.5, 0), (0, 199.5, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations(), rect(12, 21.2, -34, -30), 0, {LEFT}, size=2)        # drip edge
    return s, Hull().loft(line, [(-3, -40), (4, -40), (19, -28), (19, -8), (6, 0), (-3, 0)])


def slab_corner():
    big, around = 280.0, axis(300)

    def slab(out, error):
        n = 12 if error < 0.5 else 4 if error < 4 else 2
        section = [(0, -40), *((big + a, b) for a, b in nose(n)), (0, 0)]
        loft_faces(out, around.stations(0, 90, 18)(error), lambda t: section, 0, {n + 2}, range(1, n + 2))
    s = Round().part(ALWAYS, slab)
    s.loft(around.stations(0.1, 89.9, 18), rect(big + 12, big + 21.2, -34, -30), 0, {LEFT}, size=2)
    c = Hull()
    for i in range(9):
        c.prism([(0, 0), polar(300, 10 * i), polar(300, 10 * i + 10)], -40, 0)
    return s, c


# --- Lamps ------------------------------------------------------------------------------------------

def lamp_bracket():
    """Gets scaled in X, so nothing here is round in that direction."""
    s = Round().tube(50.5, 0, 0, 2.2, 99, 12, pitch=90).box(1, 0, 0, 2, 17, 24, bevel=0.5)
    for y in (-6, 6):
        for z in (-9, 9):
            s.tube(2.6, y, z, 1.2, 1.4, 6, pitch=90)
    s.tube(4, 0, 0, 3.8, 5, 14, pitch=90, bevel=0.6)
    s.bar((1.5, 0, -9.5), (46, 0, -1.5), 2.2, 1.4)
    s.path([(1.5, 5, 6), (12, 4.6, 5), (24, 2.2, 3.4), (50, 2.0, 2.9), (76, 2.0, 2.9), (96, 1.4, 3.2)], 0.65, 6)
    for x in (27, 72):
        s.box(x, 0.8, 0.8, 2, 6.4, 6.4, size=1.5)
    return s.box(100, 0, -0.6, 8, 8, 9.2, bevel=1)


def lamp_cage():
    s = Round()
    with s.at(pitch=-90):                   # turned around the axis that points out of the wall
        s.lathe(0, 0, 0, [(0, 0), (15.6, 0), (16, 0.4), (16, 2.6), (15.6, 3), (14.8, 3), (14.8, 6.4), (14.2, 7), (12.7, 7), (12.7, 2)], 32)
        for i in range(3):
            c, d = polar(1, 60 * i)
            s.path([(-14 * c, -14 * d, 5), (-13.6 * c, -13.6 * d, 9.5), (-10.4 * c, -10.4 * d, 13.6), (-5 * c, -5 * d, 15.8 + 0.25 * i), (5 * c, 5 * d, 15.8 + 0.25 * i),
                    (10.4 * c, 10.4 * d, 13.6), (13.6 * c, 13.6 * d, 9.5), (14 * c, 14 * d, 5)], 0.5, 8)
        s.path([(*polar(12.2, 15 * i), 11.9) for i in range(25)], 0.45, 6)
        for i in range(4):
            s.tube(*polar(15.3, 45 + 90 * i), 3.6, 0.8, 1.6, 8)
        s.tube(0, 16.5, 2.4, 1.6, 5, 10, roll=90, bevel=0.3)
    return s


def lamp_glass():
    """Oval, 24 cm wide."""
    profile = [(12.5, 3.5)] + [(12.5 * math.cos(math.radians(a)), 5.5 + 8.6 * math.sin(math.radians(a))) for a in range(0, 91, 10)]
    s = Round()
    with s.at(pitch=-90):
        s.lathe(0, 0, 0, profile, 28, smooth=True)
    return s


# --- Build --------------------------------------------------------------------------------------------

concrete, concrete_block, metal, deck = (existing(n) for n in ('M_Concrete', 'M_Concrete_Block', 'M_Metal', 'M_Deck'))
meshes = {}


def add(name, shape, mat, **options):
    shape, hull = shape if isinstance(shape, tuple) else (shape, None)
    meshes[name] = static_mesh(name, shape, mat, hull, **options)


for side in ('In', 'Out'):
    inside = side == 'In'
    for k, radius in enumerate(rp.RADII):
        for i, kind in enumerate(('_A', '_B') if radius >= 25 else ('',)):
            add(f'SM_Wall_{side}_{radius}{kind}', wall_panel(radius, inside, 100 * k + 10 * i + inside), concrete)
        add(f'SM_Wall_{side}_{radius}_Plain', wall_plain(radius, inside), concrete_block, lods=False)
        add(f'SM_Ledge_{side}_{radius}', ledge(radius, inside), concrete)
        add(f'SM_Rail_{side}_{radius}', rail(radius, inside), metal, thin=5.0)
        add(f'SM_Rail_{side}_{radius}_Short', rail(radius, inside, rp.RAIL_PARTS[radius]), metal, thin=5.0)
add('SM_Rail_Post', rail_post(), metal, thin=4.0)
add('SM_Ramp_In_25', ledge(rp.RAMP_RADIUS, True, rp.RAMP_RISE), concrete)
add('SM_Rail_Ramp_In_25', rail(rp.RAMP_RADIUS, True, 1, rp.RAMP_RISE), metal, thin=5.0)
for radius in (6, 12, 25):
    add(f'SM_Dome_{radius}', dome(radius), concrete)

for size in rp.CORRIDOR:
    for angle in rp.BENDS:
        add(f'SM_Bend_{angle}{size}', corridor_bend(angle, size), concrete)
        add(f'SM_Floor_Bend_{angle}{size}', floor_bend(angle, size), concrete)
        add(f'SM_Rail_Bend_{angle}{size}', rail_bend(angle, size), metal, thin=5.0)
add('SM_Vault_4', vault(Way(length=rp.VAULT_LONG)), concrete)
add(f'SM_Vault_Bend_{rp.VAULT_BEND}', vault(Way(radius=rp.VAULT_RADIUS, angle=rp.VAULT_BEND)), concrete)
for meters in rp.WAY_RADII:
    add(f'SM_Walkway_Curve_{meters}', walkway_curve(meters, True), deck, thin=5.0, meters=True)
    add(f'SM_Walkway_Curve_{meters}_Open', walkway_curve(meters, False), deck, thin=5.0, meters=True)
    add(f'SM_Truss_Curve_{meters}', truss_curve(meters), metal, thin=9.0)
    add(f'SM_Track_Curve_{meters}', track(steel_way(meters)), metal)
add('SM_Track', track(Way(length=1000.0)), metal)

add('SM_Arch_6', arch(600.0, 45.0, 60.0, 150.0, 7.5, 15), concrete)
add('SM_Arch_12', arch(1200.0, 90.0, 110.0, 250.0, 5.0, 20), concrete)
add('SM_Arch_30', arch(3000.0, 200.0, 240.0, 400.0, 4.0, 20), concrete)
add('SM_Buttress', buttress(), concrete)
add('SM_Portal', portal(), metal)
add('SM_Gate_Round', round_gate(), metal)

add('SM_Tank', tank(), metal)
pipe = kit_lib.lib.load_asset(f'{kit_lib.FOLDER}/M_Pipe') if kit_lib.lib.does_asset_exist(f'{kit_lib.FOLDER}/M_Pipe') else metal          # made by build_surfaces.py, which comes later
add('SM_BigPipe_Straight', big_pipe(Way(length=1000.0)), pipe)
for angle in rp.PIPE_BENDS:
    add(f'SM_BigPipe_Bend_{angle}', big_pipe(Way(radius=rp.PIPE_TURN, angle=angle, facet=7.5)), pipe)
add('SM_BigPipe_End', pipe_end(), pipe)
add('SM_BigPipe_Saddle', pipe_saddle(), concrete)
add('SM_Spiral_Stair', spiral_stair(360), concrete)
add('SM_Spiral_Stair_Quarter', spiral_stair(90), concrete)
add('SM_Spiral_Landing', spiral_landing(), concrete)
add('SM_Spiral_Rail', spiral_rail(rp.SPIRAL_TURN * rp.SPIRAL_RAIL / 360), metal, thin=5.0)
add('SM_Spiral_Rail_Flat', spiral_rail(0.0), metal, thin=5.0)

for meters in (1, 3):
    add(f'SM_Corner_In_{meters}', corner_in(100.0 * meters), concrete)
    add(f'SM_Corner_Out_{meters}', corner_out(100.0 * meters), concrete)
add('SM_Pilaster_Round', pilaster(), concrete)
add('SM_Slab_Edge_Round', slab_edge(), concrete)
add('SM_Slab_Corner_Round', slab_corner(), concrete)

add('SM_Lamp_Bracket', lamp_bracket(), metal, thin=2.0)
add('SM_Lamp_Cage', lamp_cage(), metal)
add('SM_Lamp_Cage_Glow', lamp_glass(), existing('M_Light_Warm'))
add('SM_Lamp_Cage_Dead', lamp_glass(), existing('M_Lamp_Dead'))

RESULT = report(meshes)
