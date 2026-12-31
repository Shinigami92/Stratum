"""Round, bent and soft shapes for the kit, on top of kit_lib.Shape. Used by build_kit_round.py and build_kit_things.py. Units are cm.

Nearly everything is a cross-section that follows a line or a circle, see Round.loft(). A cross-section is a list of points (a, b).
What a and b mean depends on what it follows:
    Line            a along `u` (default +Y), b along `v` (default +Z)
    bend(radius)    a way that starts at the origin along +X and turns to the right: a to the right, b up
    wall(radius)    a round wall, the origin on its surface: a out of the wall, b up
    axis(reach)     around the Z axis: a is the distance from it, b up
    upright(...)    an arch that stands across X: a away from the middle, b along +X

z-fighting: separate() of kit_lib only sees straight boxes. Everything else has to stay 6 mm or more apart by itself.
"""
import contextlib
import math
import random

import unreal

import kit_lib
from kit_lib import cross, dot, sub, unit


def moved(p, *steps):
    """p + direction * length + ..."""
    for d, length in steps:
        p = (p[0] + d[0] * length, p[1] + d[1] * length, p[2] + d[2] * length)
    return p


# --- What a cross-section follows --------------------------------------------------

class Station:
    """One place along the way: where a = b = 0 is, the directions of a, b and of the way, and how steep the way is there."""

    def __init__(self, o, u, v, t, slope=None):
        self.o, self.u, self.v, self.t, self.slope = o, u, v, t, slope

    def point(self, a, b, along=0.0):
        return moved(self.o, (self.u, a), (self.v, b), (self.t, along))

    def normal(self, na, nb, a):
        n = moved((0.0, 0.0, 0.0), (self.u, na), (self.v, nb))
        return unit(moved(n, (self.t, -nb * self.slope(a)))) if self.slope else n


class Line:
    """A straight way. `cuts`: how many pieces, for shapes that change along it."""

    def __init__(self, start, end, u=(0.0, 1.0, 0.0), v=(0.0, 0.0, 1.0)):
        self.start, self.end, self.u, self.v = start, end, u, v

    def stations(self, cuts=1):
        t = unit(sub(self.end, self.start))
        return lambda error: [Station(tuple(p + (q - p) * i / cuts for p, q in zip(self.start, self.end)), self.u, self.v, t) for i in range(cuts + 1)]


class Curve:
    """A circle around `middle` in the plane of e1 and e2, angle 0 at e1. `side`: 1 if a counts away from the middle, -1 towards it.
    `reach`: radius that decides how many flat pieces are needed in the distance."""

    def __init__(self, radius, middle, e1, e2, side=1, up=(0.0, 0.0, 1.0), reach=None):
        self.radius, self.middle, self.e1, self.e2, self.side, self.up, self.reach = radius, middle, e1, e2, side, up, reach or radius

    def at(self, angle, lift=0.0, climb=0.0):
        """`climb`: height per radian."""
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        out = moved((0.0, 0.0, 0.0), (self.e1, c), (self.e2, s))
        t = moved((0.0, 0.0, 0.0), (self.e1, -s), (self.e2, c))
        o = moved(self.middle, (out, self.radius), (self.up, lift))
        slope = (lambda a: climb / max(self.radius + self.side * a, 1.0)) if climb else None
        return Station(o, tuple(self.side * v for v in out), self.up, t, slope)

    def back(self, angle, lift=0.0, climb=0.0):
        """The same place on the way back, towards smaller angles."""
        station = self.at(angle, lift, -climb)
        station.t = tuple(-v for v in station.t)
        return station

    def stations(self, first, last, steps, rise=0.0):
        span = math.radians(abs(last - first))

        def build(error):
            n = steps
            if error > 0:
                n = max(1, math.ceil(span / (math.pi / 3) - 1e-6))
                while n < steps and self.reach * (1 - math.cos(span / n / 2)) > 0.4 * error:
                    n += 1
            n, place = min(n, steps), self.at if last > first else self.back
            return [place(first + (last - first) * i / n, rise * i / n, rise / span) for i in range(n + 1)]
        return build


def bend(radius):
    return Curve(radius, (0.0, radius, 0.0), (0.0, -1.0, 0.0), (1.0, 0.0, 0.0), -1)


def wall(radius, inside):
    """Growing angles go to +Y."""
    if inside:
        return Curve(radius, (radius, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), -1)
    return Curve(radius, (-radius, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), 1)


def axis(reach, x=0.0, y=0.0):
    return Curve(0.0, (x, y, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), 1, reach=reach)


def upright(radius, z, x=0.0, y=0.0):
    """Angle 0 is at +Y, 90 at the top."""
    return Curve(radius, (x, y, z), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), 1, up=(1.0, 0.0, 0.0))


# --- Cross-sections -------------------------------------------------------------------

def rect(a0, a1, b0, b1):
    """Edges: 0 at b0, 1 at a1, 2 at b1, 3 at a0. For Line: 0 below, 1 right, 2 above, 3 left."""
    return [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]


BELOW, RIGHT, ABOVE, LEFT = 0, 1, 2, 3


def ngon(a, b, radius, sides, turn=0.0):
    return [(a + radius * math.cos(math.tau * (i + turn) / sides), b + radius * math.sin(math.tau * (i + turn) / sides)) for i in range(sides)]


def rounded(points, radius, steps=4):
    """A list of 3D points with its corners cut round, for pipes. `radius`: how far from a corner the bend starts."""
    found = [points[0]]
    for a, corner, b in zip(points, points[1:], points[2:]):
        p, q = (moved(corner, (unit(sub(end, corner)), min(radius, 0.49 * math.dist(end, corner)))) for end in (a, b))
        found += [tuple((1 - t) ** 2 * p[k] + 2 * t * (1 - t) * corner[k] + t * t * q[k] for k in range(3)) for t in (i / steps for i in range(steps + 1))]
    return [*found, points[-1]]


def smooth_path(knots, steps=6):
    """Catmull-Rom through the points."""
    points = []
    for i in range(len(knots) - 1):
        p0, p1, p2, p3 = knots[max(i - 1, 0)], knots[i], knots[i + 1], knots[min(i + 2, len(knots) - 1)]
        for t in (k / steps for k in range(steps)):
            points.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return [*points, knots[-1]]


def fewer_points(line, error):
    """A line of 2D points without those that are closer than `error` to the rest of it."""
    if error <= 0 or len(line) < 3:
        return line
    (x0, y0), (x1, y1) = line[0], line[-1]
    long = math.dist(line[0], line[-1])
    away = [abs((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)) / long if long > 0.01 else math.dist((x, y), line[0]) for x, y in line[1:-1]]
    if max(away) < error:
        return [line[0], line[-1]]
    i = away.index(max(away)) + 1
    return fewer_points(line[:i + 1], error)[:-1] + fewer_points(line[i:], error)


def area(polygon):
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(polygon, polygon[1:] + polygon[:1])) / 2


def triangulate(polygon):
    """Triangles of a polygon without holes that goes around counterclockwise."""
    def turn(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    left, found = list(range(len(polygon))), []
    while len(left) > 3:
        best = None
        for i in range(len(left)):
            a, b, c = left[i - 1], left[i], left[(i + 1) % len(left)]
            pa, pb, pc = polygon[a], polygon[b], polygon[c]
            if turn(pa, pb, pc) <= 1e-9:
                continue
            if any(turn(pa, pb, polygon[k]) >= -1e-9 and turn(pb, pc, polygon[k]) >= -1e-9 and turn(pc, pa, polygon[k]) >= -1e-9
                   for k in left if k not in (a, b, c) and polygon[k] not in (pa, pb, pc)):
                continue
            quality = turn(pa, pb, pc) / max(math.dist(pa, pb), math.dist(pb, pc), math.dist(pc, pa)) ** 2        # no slivers if there is a choice
            if best is None or quality > best[0]:
                best = quality, i, (a, b, c)
        if best is None:                # only corners on a straight line are left
            break
        found.append(best[2])
        del left[best[1]]
    return found + ([tuple(left)] if len(left) == 3 else [])


# --- Collecting faces --------------------------------------------------------------------

class Place:
    """Where a part stands, turned like an unreal.Rotator."""

    def __init__(self, x=0.0, y=0.0, z=0.0, pitch=0.0, yaw=0.0, roll=0.0, scale=1.0):
        (cp, sp), (cy, sy), (cr, sr) = ((math.cos(math.radians(v)), math.sin(math.radians(v))) for v in (pitch, yaw, roll))
        self.o = (x, y, z)
        self.axes = ((cp * cy, cp * sy, sp), (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp), (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp))
        self.scale = scale
        self.plain = not (x or y or z or pitch or yaw or roll) and scale == 1.0

    def turned(self, d):
        return moved((0.0, 0.0, 0.0), *zip(self.axes, d))

    def point(self, p):
        return moved(self.o, *zip(self.axes, (v * self.scale for v in p)))

    def within(self, outer):
        """The same place inside of another one."""
        result = Place()
        result.o, result.axes = outer.point(self.o), tuple(outer.turned(a) for a in self.axes)
        result.scale, result.plain = self.scale * outer.scale, self.plain and outer.plain
        return result


class Faces:
    """Plain lists for append_buffers()."""

    def __init__(self):
        self.vertices, self.normals, self.triangles, self.place = [], [], [], Place()

    def add(self, points, normals, triangles):
        """Leaves out triangles without area and points that nothing uses."""
        kept = [t for t in triangles if dot(n := cross(sub(points[t[1]], points[t[0]]), sub(points[t[2]], points[t[0]])), n) > 1e-8]
        index = {}
        for t in kept:
            for i in t:
                if i not in index:
                    index[i] = len(self.vertices)
                    self.vertices.append(self.place.point(points[i]))
                    self.normals.append(unit(self.place.turned(normals[i])))
        self.triangles += [tuple(index[i] for i in t) for t in kept]

    def face(self, points, normals):
        self.add(points, normals, [(0, i, i + 1) for i in range(1, len(points) - 1)])


def loft_faces(out, stations, section, bevel=0.0, skip=(), smooth=(), caps=(True, True), inside=False):
    """See Round.loft(). `section(t)` gives the cross-section for t from 0 to 1."""
    last = len(stations) - 1
    polygons = [section(i / last) for i in range(last + 1)]
    count = len(polygons[0])
    skip, smooth = set(skip), set(range(count)) if smooth is True else set(smooth)
    if area(polygons[0]) < 0:           # the other way around
        polygons = [p[::-1] for p in polygons]
        skip, smooth = {(count - 2 - i) % count for i in skip}, {count - 1 - i for i in smooth}
    sign = -1.0 if inside else 1.0
    shapes = []                         # per station: ends of every edge, normals there, corners of the cap
    for polygon in polygons:
        along = [(q[0] - p[0], q[1] - p[1]) for p, q in zip(polygon, polygon[1:] + polygon[:1])]
        length = [math.hypot(*d) or 1.0 for d in along]
        along = [(d[0] / n, d[1] / n) for d, n in zip(along, length)]
        normal = [(d[1], -d[0]) for d in along]
        b = min([bevel] + [0.3 * n for i, n in enumerate(length) if i not in skip and not (i in smooth and (i + 1) % count in smooth)]) if bevel else 0.0
        starts, ends, inner = [], [], []
        for j, corner in enumerate(polygon):
            before = (j - 1) % count
            cut = b if j not in smooth and j not in skip and before not in skip else 0.0
            soft = unit((normal[before][0] + normal[j][0], normal[before][1] + normal[j][1], 0.0))[:2] if j in smooth else None
            ends.append(((corner[0] - along[before][0] * cut, corner[1] - along[before][1] * cut), soft or normal[before]))
            starts.append(((corner[0] + along[j][0] * cut, corner[1] + along[j][1] * cut), soft or normal[j]))
            in1, in2 = (0.0 if before in skip else b), (0.0 if j in skip else b)
            det = normal[before][0] * normal[j][1] - normal[before][1] * normal[j][0]
            if abs(det) < 0.05:
                inner.append((corner[0] - normal[j][0] * in2, corner[1] - normal[j][1] * in2))
            else:
                inner.append((corner[0] + (-in1 * normal[j][1] + in2 * normal[before][1]) / det, corner[1] + (-in2 * normal[before][0] + in1 * normal[j][0]) / det))
        shapes.append((starts, ends, inner, b))

    def vertex(i, item, shift):
        (a, b), (na, nb) = item
        n = stations[i].normal(na, nb, a)
        return stations[i].point(a, b, shift), (n[0] * sign, n[1] * sign, n[2] * sign)

    def shift(i):
        b = shapes[i][3]
        return b if i == 0 and caps[0] else -b if i == last and caps[1] else 0.0

    for i in range(last):
        for j in range(count):
            following = (j + 1) % count
            pairs = [] if j in skip else [(shapes[i][0][j], shapes[i][1][following], shapes[i + 1][1][following], shapes[i + 1][0][j])]
            if shapes[i][0][j][0] != shapes[i][1][j][0]:
                pairs.append((shapes[i][1][j], shapes[i][0][j], shapes[i + 1][0][j], shapes[i + 1][1][j]))
            for p, q, r, s in pairs:
                corners = [vertex(i, p, shift(i)), vertex(i, q, shift(i)), vertex(i + 1, r, shift(i + 1)), vertex(i + 1, s, shift(i + 1))]
                out.face([c[0] for c in corners], [c[1] for c in corners])
    for i, kind, direction in ((0, caps[0], -1.0), (last, caps[1], 1.0)):
        if not kind:
            continue
        starts, ends, inner, b = shapes[i]
        station = stations[i]
        n = tuple(direction * v for v in station.t)
        if kind != 'edge':
            out.add([station.point(*p) for p in inner], [n] * count, triangulate(inner))
        if b:
            for j in range(count):
                following = (j + 1) % count
                if j not in skip:
                    p, q = vertex(i, starts[j], shift(i)), vertex(i, ends[following], shift(i))
                    out.face([p[0], q[0], station.point(*inner[following]), station.point(*inner[j])], [p[1], q[1], n, n])
                if starts[j][0] != ends[j][0]:
                    p, q = vertex(i, ends[j], shift(i)), vertex(i, starts[j], shift(i))
                    out.face([p[0], q[0], station.point(*inner[j])], [p[1], q[1], n])


class Round(kit_lib.Shape):
    """`depth`: for relief=True, how far a point sticks out of the wall. Default is x.
    `plain`: for relief=True, a part that is flat is a wall itself and as light as the first part. Without it such a part counts as the foot of something, in the dark.
    `flat`: gives (along, across) in cm for a point, for the slats of M_Deck on a bend.
    `grain`: for wood. The UVs run along the longest side of each part, in meters, and start somewhere else on every part."""

    def __init__(self, relief=False, depth=None, flat=None, grain=False, plain=False):
        super().__init__(relief)
        self.depth, self.flat, self.grain, self.plain = depth or (lambda p: p[0]), flat, grain, plain
        self.place, self.grains = Place(), []

    @contextlib.contextmanager
    def at(self, x=0.0, y=0.0, z=0.0, pitch=0.0, yaw=0.0, roll=0.0, scale=1.0):
        """All parts inside of the `with` are given relative to this place."""
        before = self.place
        self.place = Place(x, y, z, pitch, yaw, roll, scale).within(before)
        try:
            yield self
        finally:
            self.place = before

    def on(self, curve, angle, a=0.0, b=0.0):
        """A place on a bend (+X forward, +Y right) or on a round wall (+X out of it)."""
        station = curve.at(angle)
        forward = station.t if curve.radius and curve.side < 0 and curve.e2 == (1.0, 0.0, 0.0) else station.u
        return self.at(*station.point(a, b), yaw=math.degrees(math.atan2(forward[1], forward[0])))

    def part(self, size, build, grain=(1.0, 0.0, 0.0)):
        """`build(faces, error)` adds triangles."""
        place = self.place
        self.grains.append(place.turned(grain))

        def placed(out, error):
            out.place = place
            build(out, error)
        self.parts.append((size, placed))
        return self

    def loft(self, stations, section, bevel=0.0, skip=(), smooth=(), caps=(True, True), inside=False, size=None):
        """A cross-section along a way. `stations`: from Line or Curve. `section`: a list of points (a, b) or a function that gives one for 0 to 1.
        `skip`: edges that nobody sees. Edge i goes from point i to the next one. `smooth`: corners that are shaded round, True for all of them.
        `caps`: for the start and the end: True closes it, False leaves it open, 'edge' only has the chamfer, for ends that touch the next piece.
        `inside`: the faces look inwards."""
        at = section if callable(section) else lambda t: section
        if size is None:
            points = at(0.0)
            size = min(max(p[k] for p in points) - min(p[k] for p in points) for k in (0, 1))

        def build(out, error):
            chamfer = self.chamfer(bevel, error)
            loft_faces(out, stations(error), at, chamfer, skip, smooth, caps if chamfer else [c and c != 'edge' for c in caps], inside)
        return self.part(size, build)

    def chamfer(self, bevel, error):
        return bevel if kit_lib.BEVELS and error < 0.3 * bevel else 0.0

    def blocks(self, way, first, last, count, steps, section, bevel=0.0, skip=(), size=None, rise=0.0):
        """A loft out of `count` pieces with a joint between them, `steps` flat pieces each. In the distance it is one piece.
        `way`: a Curve. `section`: as for loft(), 0 to 1 over the whole length."""
        at = section if callable(section) else lambda t: section

        def build(out, error):
            if error or not (bevel and kit_lib.BEVELS):
                loft_faces(out, way.stations(first, last, count * steps, rise)(error), at, 0.0, skip)
                return
            whole = way.stations(first, last, count * steps, rise)(0.0)
            for i in range(count):
                caps = True if i == 0 else 'edge', True if i == count - 1 else 'edge'
                loft_faces(out, whole[i * steps:(i + 1) * steps + 1], lambda t: at((i + t) / count), bevel, skip, (), caps)
        return self.part(size or bevel, build)

    def box(self, x, y, z, sx, sy, sz, pitch=0.0, yaw=0.0, roll=0.0, size=None, bevel=0.0, skip=()):
        """As in Shape. `skip`: sides nobody sees, for example ('-x', '-z')."""
        straight = self.place.plain and not pitch and not roll and yaw % 90 == 0
        turned = yaw % 180 != 0
        place, sides = [x, y, z], [sy, sx, sz] if turned else [sx, sy, sz]
        if straight:
            self.boxes.append((place, sides))       # separate() changes them
        edges = [i for i, side in enumerate(('-z', '+y', '+z', '-y')) if side in skip]
        caps = ('-x' not in skip, '+x' not in skip)
        outer = self.place

        def build(out, error):
            a, b, c = (sides[1], sides[0], sides[2]) if turned else sides
            out.place = Place(*place, pitch, yaw, roll).within(outer)
            chamfer = self.chamfer(bevel, error)
            loft_faces(out, Line((-a / 2, 0, 0), (a / 2, 0, 0)).stations()(error), lambda t: rect(-b / 2, b / 2, -c / 2, c / 2), chamfer, edges, (), caps)
        self.parts.append((size or min(sx, sy, sz), build))
        longest = max(range(3), key=(sx, sy, sz).__getitem__)
        self.grains.append(Place(0, 0, 0, pitch, yaw, roll).within(outer).turned([float(k == longest) for k in range(3)]))
        return self

    def span(self, x0, x1, y0, y1, z0, z1, **more):
        """A box between two corners."""
        return self.box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), **more)

    def bar(self, p, q, wide, high, size=None, bevel=0.0):
        """A box from one point to another. `wide` lies level, `high` stands across it."""
        d = sub(q, p)
        flat = math.hypot(d[0], d[1])
        return self.box(*((a + b) / 2 for a, b in zip(p, q)), math.dist(p, q), wide, high, pitch=math.degrees(math.atan2(d[2], flat)),
                        yaw=math.degrees(math.atan2(d[1], d[0])) if flat > 1e-6 else 0.0, size=size or min(wide, high), bevel=bevel)

    def fewer(self, sides, radius, error):
        """Sides of a round part, as in Shape.tube()."""
        return next((n for n in (4, 6, 8, 12, 16) if n < sides and radius * (1 - math.cos(math.pi / n)) < error), sides) if error else sides

    def tube(self, x, y, z, radius, length, sides=16, pitch=0.0, yaw=0.0, roll=0.0, size=None, closed=None, bevel=0.0, end=None):
        """`closed`: whether the ends are drawn, default as long as one could see into them. `end`: radius at the upper end."""
        with self.at(x, y, z, pitch, yaw, roll):
            def build(out, error):
                n = self.fewer(sides, radius, error)
                caps = radius > 4 * error if closed is None else closed          # an error is a pixel: 8 pixels wide it is a hole
                loft_faces(out, Line((0, 0, -length / 2), (0, 0, length / 2), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)).stations()(error),
                           lambda t: ngon(0, 0, radius + ((end if end is not None else radius) - radius) * t, n), self.chamfer(bevel, error), (), True,
                           (caps, caps))
            return self.part(size or radius * 2, build, (0.0, 0.0, 1.0))

    def path(self, points, radius, sides=10, size=None, closed=True):
        """As in Shape. `radius` may be a function of 0 to 1."""
        wide = radius if callable(radius) else lambda t: radius
        most = max(wide(i / 8) for i in range(9))

        def build(out, error):
            n = self.fewer(sides, most, error)
            used = points
            if error and len(points) > 3:           # leaves out points that lie nearly on a line
                kept = [0]
                for i in range(1, len(points) - 1):
                    a = points[kept[-1]]
                    d = unit(sub(points[i + 1], a))
                    if any(math.dist(p, moved(a, (d, dot(sub(p, a), d)))) > 0.35 * error for p in points[kept[-1] + 1:i + 1]):
                        kept.append(i)
                used = [points[i] for i in (*kept, -1)]
            last = len(used) - 1
            vertices, normals, triangles = [], [], []
            up = (0.0, 0.0, 1.0)
            for i, p in enumerate(used):
                along = unit(sub(used[min(i + 1, last)], used[max(i - 1, 0)]))
                if i == 0 and abs(along[2]) > 0.9:
                    up = (1.0, 0.0, 0.0)
                right = unit(cross(up, along))
                up = unit(cross(along, right))      # carried along, so the tube does not twist
                ring = [moved((0.0, 0.0, 0.0), (right, math.cos(math.tau * j / n)), (up, math.sin(math.tau * j / n))) for j in range(n)]
                r = wide(i / last)
                vertices += [moved(p, (d, r)) for d in ring]
                normals += ring
                if i:
                    for j in range(n):
                        a, b = (i - 1) * n + j, (i - 1) * n + (j + 1) % n
                        triangles += [(a, b, b + n), (a, b + n, a + n)]
                if closed and i in (0, last):
                    out.face([moved(p, (d, r)) for d in ring], [along if i else tuple(-v for v in along)] * n)
            out.add(vertices, normals, triangles)
        return self.part(size or most * 2, build, unit(sub(points[len(points) // 2], points[0])))

    def lathe(self, x, y, z, profile, sides=16, smooth=False, size=None, squash=1.0, dent=None):
        """As in Shape: a list of (radius, height) turned around the Z axis, going up means facing outwards. `squash`: its size along Y.
        `dent(angle, height)` is added to the radius."""
        place = (x, y, z)

        def build(out, error):
            n = next((n for n in (6, 8, 12) if n < sides and max(r for r, _ in profile) * (1 - math.cos(math.pi / n)) < error), sides) if error else sides
            line = fewer_points(profile, 0.5 * error)
            slopes = [unit((b[1] - a[1], a[0] - b[0], 0.0))[:2] for a, b in zip(line, line[1:])]
            for i, (a, b) in enumerate(zip(line, line[1:])):
                ends = [slopes[i], slopes[i]]
                if smooth:
                    for k, other in ((0, i - 1), (1, i + 1)):
                        if 0 <= other < len(slopes) and dot((*slopes[i], 0), (*slopes[other], 0)) > 0.3:       # sharp edges stay sharp
                            ends[k] = unit((slopes[i][0] + slopes[other][0], slopes[i][1] + slopes[other][1], 0.0))[:2]
                vertices, normals, triangles = [], [], []
                for j in range(n + 1):
                    angle = math.tau * (j % n) / n
                    c, s = math.cos(angle), math.sin(angle)
                    for (r, h), (outward, up) in zip((a, b), ends):
                        r += dent(angle, h) if dent and r > 0 else 0.0
                        vertices.append(moved(place, ((c, 0, 0), r), ((0, s * squash, 0), r), ((0, 0, 1), h)))
                        normals.append(unit((outward * c, outward * s / squash, up)))
                    if j:
                        p = 2 * j - 2
                        triangles += [(p, p + 2, p + 3), (p, p + 3, p + 1)]
                out.add(vertices, normals, triangles)
        return self.part(size or 2 * max(r for r, _ in profile), build)

    def sheet(self, columns, rows, point, size=1000.0, thick=0.0, up=(0.0, 0.0, 1.0)):
        """A surface facing `up`. `point(u, v)` returns (x, y, z) for u and v from 0 to 1. `thick`: also has a back, that far behind, and edges."""
        def build(out, error):
            share = 1 if error < 0.25 else 2 if error < 0.6 else 3
            nu, nv = max(columns // share, 2), max(rows // share, 2)
            grid = [[point(i / nu, j / nv) for j in range(nv + 1)] for i in range(nu + 1)]
            vertices, normals, triangles = [], [], []
            for i in range(nu + 1):
                for j in range(nv + 1):
                    n = unit(cross(sub(grid[min(i + 1, nu)][j], grid[max(i - 1, 0)][j]), sub(grid[i][min(j + 1, nv)], grid[i][max(j - 1, 0)])))
                    vertices.append(grid[i][j])
                    normals.append(n)
                    if i and j:
                        d = i * (nv + 1) + j
                        triangles += [(d - nv - 2, d - nv - 1, d), (d - nv - 2, d, d - 1)]
            if sum(dot(n, up) for n in normals) < 0:
                normals = [tuple(-v for v in n) for n in normals]
            out.add(vertices, normals, triangles)
            if thick:
                back = [moved(p, (n, -thick)) for p, n in zip(vertices, normals)]
                out.add(back, [tuple(-v for v in n) for n in normals], triangles)
                rim = [i * (nv + 1) for i in range(nu + 1)] + [nu * (nv + 1) + j for j in range(1, nv + 1)]
                rim += [i * (nv + 1) + nv for i in range(nu - 1, -1, -1)] + list(range(nv - 1, 0, -1))
                middle = vertices[(nu // 2) * (nv + 1) + nv // 2]
                for a, b in zip(rim, rim[1:] + rim[:1]):
                    n = unit(cross(sub(vertices[b], vertices[a]), normals[a]))
                    if dot(n, sub(vertices[a], middle)) < 0:
                        n = tuple(-v for v in n)
                    out.face([vertices[a], vertices[b], back[b], back[a]], [n] * 4)
        return self.part(size, build)

    def pad(self, x, y, z, sx, sy, sz, puff=0.35, columns=10, power=4.0, wrinkle=None, size=None):
        """A cushion or a stone: a box with soft corners. `puff`: how round it is, 0 to 1. `power`: 2 is an egg, larger is closer to a box.
        `wrinkle(x, y, z)` moves the surface out, in cm."""
        def build(out, error):
            n, p = columns, power
            if error:                       # as many as its roundness needs
                n = next((n for n in range(2, columns) if max(sx, sy, sz) / 2 * puff * (1 - math.cos(math.pi / 4 / n)) < error), columns)
            for k in range(3):
                u, v = (k + 1) % 3, (k + 2) % 3
                for side in (-1, 1):
                    vertices, normals, triangles = [], [], []
                    for i in range(n + 1):
                        for j in range(n + 1):
                            d = [0.0] * 3
                            d[k], d[u], d[v] = side, 2 * i / n - 1, 2 * j / n - 1
                            r = sum(abs(c) ** p for c in d) ** (1 / p)
                            soft = [c * (1 - puff) + c / r * puff for c in d]
                            at = [c * s / 2 for c, s in zip(soft, (sx, sy, sz))]
                            normal = unit([math.copysign(abs(c / r) ** (p - 1), c) / s for c, s in zip(d, (sx, sy, sz))])
                            if wrinkle:
                                at = moved(at, (normal, wrinkle(*at)))
                            vertices.append((x + at[0], y + at[1], z + at[2]))
                            normals.append(normal)
                            if i and j:
                                e = i * (n + 1) + j
                                triangles += [(e - n - 2, e - n - 1, e), (e - n - 2, e, e - 1)]
                    if wrinkle and n > 2:           # shading that follows the folds
                        for i in range(1, n):
                            for j in range(1, n):
                                e = i * (n + 1) + j
                                m = unit(cross(sub(vertices[e + n + 1], vertices[e - n - 1]), sub(vertices[e + 1], vertices[e - 1])))
                                normals[e] = m if dot(m, normals[e]) > 0 else tuple(-c for c in m)
                    out.add(vertices, normals, triangles)
        return self.part(size or min(sx, sy, sz), build)

    def mesh(self, error=0.0, meters=False):
        """As in Shape, but in one go."""
        out, colors, along = Faces(), [], []
        for i, (size, build) in enumerate(self.parts):
            if i and size < error:
                continue
            first = len(out.vertices)
            build(out, error)
            if self.grain:
                g, start = self.grains[i], random.Random(i).uniform(0, 300)
                h = unit(cross(g, (0.0, 0.0, 1.0) if abs(g[2]) < 0.9 else (1.0, 0.0, 0.0)))
                k = cross(g, h)
                along += [((dot(p, g) + start) / 100, (dot(p, h) + 0.7 * dot(p, k) + 1.7 * start) / 100) for p in out.vertices[first:]]
            if self.relief:
                x = [self.depth(p) for p in out.vertices[first:]]
                low, high = max(min(x), 0.0) if i else min(x), max(x)
                part, reach = random.Random(i).random(), max(high - low, 0.1)
                deep = min(reach / 200, 0.5)
                wall = i == 0 or self.plain and reach < 1
                colors += [(0.8 if wall else 0.4 + 0.6 * min(max((v - low) / reach, 0.0), 1.0) ** 0.7, part, deep) for v in x]
        m = unreal.new_object(unreal.DynamicMesh)
        uvs = [[(a / 100, b / 100) for a, b in map(self.flat, out.vertices)]] if self.flat else [along] if self.grain else []
        kit_lib.append_buffers(m, out.vertices, out.normals, out.triangles, *uvs)
        if self.relief:
            unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(
                m, unreal.GeometryScript_List.convert_array_to_color_list([unreal.LinearColor(*c, 1) for c in colors]))
        if meters and not self.flat:
            unreal.GeometryScript_UVs.set_mesh_u_vs_from_planar_projection(m, 0, unreal.Transform(scale=[100, 100, 100]), unreal.GeometryScriptMeshSelection())
        return m


class Hull(Round):
    """Collision. Every part becomes one convex body, every flat piece of a bend its own one. The engine makes a body out of everything that hangs
    together, so the corners of a part are shared here, and it simplifies bodies with more than 25 triangles, which would break their shape."""

    def loft(self, stations, section, bevel=0.0, skip=(), smooth=(), caps=(True, True), inside=False, size=None):
        at = section if callable(section) else lambda t: section
        found = stations(0.0)
        last = len(found) - 1
        for i in range(last):
            pair = [found[i], found[i + 1]]
            self.part(1.0, lambda out, error, pair=pair, i=i: loft_faces(out, pair, lambda t: at((i + t) / last)))
        return self

    def tube(self, x, y, z, radius, length, sides=6, **more):
        more.pop('closed', None)
        more.pop('bevel', None)
        return super().tube(x, y, z, radius, length, min(sides, 6), closed=True, **more)

    def prism(self, polygon, z0, z1):
        """A convex outline between two heights. z1 may be a list, one height per corner."""
        tops = z1 if isinstance(z1, (list, tuple)) else [z1] * len(polygon)
        points = [(x, y, z0) for x, y in polygon] + [(x, y, z) for (x, y), z in zip(polygon, tops)]
        n = len(polygon)
        faces = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n)), list(range(n, 2 * n))]
        middle = [sum(p[k] for p in points) / len(points) for k in range(3)]

        def build(out, error):
            for face in faces:
                corners = [points[i] for i in face]
                out.face(corners, [sub(p, middle) for p in corners])
        return self.part(1.0, build)

    def mesh(self, error=0.0, meters=False):
        vertices, normals, triangles = [], [], []
        for _, build in self.parts:
            out, index = Faces(), {}
            build(out, 0.0)
            middle = [sum(p[k] for p in out.vertices) / len(out.vertices) for k in range(3)]
            shared, first = [], len(vertices)
            for p in out.vertices:
                key = tuple(round(v, 2) for v in p)
                if key not in index:
                    index[key] = len(vertices)
                    vertices.append(p)
                    normals.append(unit(sub(p, middle)))
                shared.append(index[key])
            found = [t for t in (tuple(shared[i] for i in t) for t in out.triangles) if len(set(t)) == 3]
            if len(found) > 25:
                raise RuntimeError(f'A collision body has {len(found)} triangles, the engine would simplify it')
            if len(vertices) == first or not found:
                raise RuntimeError('An empty collision body')
            triangles += found
        m = unreal.new_object(unreal.DynamicMesh)
        kit_lib.append_buffers(m, vertices, normals, triangles)
        return m
