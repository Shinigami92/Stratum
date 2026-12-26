"""Builds cast, forged and bent parts as plain triangles, for things that are looked at from 30 cm. Used by control_shapes.py. Units are cm.
Plain Python without `unreal`, so that it can be checked outside the editor.

What the Shape of kit_lib.py cannot do and this can:
- Any outline with chamfered edges, bent bars with any section, half domes, springs, welds
- Normals weighted by area: large faces stay flat, chamfers and roundings catch the light
- Per vertex, in UV channels, because those are not rounded and not converted like vertex colors:
  UV0 place on the surface in cm, UV1 (shade baked from the parts around it, kind of surface), UV2 (how much hands touch it, light of the pilot lamp),
  UV3 (random number of the part, grease)
"""
import math
import random

# What a part is made of. The material of a family decides how each one looks
PAINT, IRON, STEEL, BRASS, GRIP, RUBBER, GLASS, SECOND = range(8)

SMOOTH = math.cos(math.radians(50))         # faces that meet at less are shaded as one, so a chamfer of 45 degrees is
X, Y, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)


def add(a, b):
    return a[0] + b[0], a[1] + b[1], a[2] + b[2]


def sub(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def mul(a, k):
    return a[0] * k, a[1] * k, a[2] * k


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def unit(a):
    long = math.sqrt(dot(a, a)) or 1.0
    return a[0] / long, a[1] / long, a[2] / long


def basis(axis, zero=None):
    """Two directions across `axis`. The first one is `zero` or, where that is not given, up."""
    w = unit(axis)
    u = zero or (X if abs(w[2]) > 0.9 else Z)
    u = unit(sub(u, mul(w, dot(u, w))))
    return u, cross(w, u), w


# --- Flat outlines ---------------------------------------------------------------------------------

def area2(p):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))


def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def round_rect(x0, x1, y0, y1, r, n=3):
    """`r`: one radius, or four: from the corner at x1, y1 on, counterclockwise."""
    rs = r if isinstance(r, (tuple, list)) else (r,) * 4
    out = []
    for (cx, cy, a), q in zip(((x1, y1, 0), (x0, y1, 90), (x0, y0, 180), (x1, y0, 270)), rs):
        sx, sy = (1 if cx == x1 else -1), (1 if cy == y1 else -1)
        out += arc(cx - sx * q, cy - sy * q, q, a, a + 90, n) if q > 0.01 else [(cx, cy)]
    return out


def ring_part(r0, r1, a0, a1, n):
    """A piece of a flat ring."""
    return arc(0, 0, r1, a0, a1, n) + arc(0, 0, r0, a1, a0, n)


def inset(p, by):
    """Moves an outline inwards."""
    if not by:
        return list(p)
    side = 1.0 if area2(p) > 0 else -1.0
    out = []
    for i, b in enumerate(p):
        a, c = p[i - 1], p[(i + 1) % len(p)]
        d, e = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        d, e = [v / (math.hypot(*d) or 1.0) for v in d], [v / (math.hypot(*e) or 1.0) for v in e]
        nx, ny = -(d[1] + e[1]) * side, (d[0] + e[0]) * side
        k = max((nx * nx + ny * ny) / 2, 0.35)
        out.append((b[0] + by * nx / k, b[1] + by * ny / k))
    return out


def ears(p):
    """Triangles of an outline without holes."""
    left = list(range(len(p))) if area2(p) > 0 else list(range(len(p) - 1, -1, -1))
    out = []

    def turn(a, b, c):
        return (p[b][0] - p[a][0]) * (p[c][1] - p[a][1]) - (p[b][1] - p[a][1]) * (p[c][0] - p[a][0])

    while len(left) > 3:
        best = None
        for i in range(len(left)):
            a, b, c = left[i - 1], left[i], left[(i + 1) % len(left)]
            t = turn(a, b, c)
            if t <= 1e-9:
                continue
            if any(q not in (a, b, c) and turn(a, b, q) >= -1e-9 and turn(b, c, q) >= -1e-9 and turn(c, a, q) >= -1e-9 for q in left):
                continue
            longest = max(math.dist(p[a], p[b]), math.dist(p[b], p[c]), math.dist(p[c], p[a]))
            if best is None or t / longest ** 2 > best[0]:
                best = t / longest ** 2, i          # the roundest one, thin ones are shaded badly
        if best is None:
            break
        i = best[1]
        out.append((left[i - 1], left[i], left[(i + 1) % len(left)]))
        left.pop(i)
    if len(left) >= 3:
        out += [(left[0], left[i], left[i + 1]) for i in range(1, len(left) - 1)]
    return out


def outside(p, x, y):
    """Distance to an outline, negative inside."""
    best, within = 1e18, False
    ax, ay = p[-1]
    for bx, by in p:
        ex, ey, wx, wy = bx - ax, by - ay, x - ax, y - ay
        t = (wx * ex + wy * ey) / ((ex * ex + ey * ey) or 1.0)
        t = 0.0 if t < 0 else 1.0 if t > 1 else t
        dx, dy = wx - ex * t, wy - ey * t
        d = dx * dx + dy * dy
        if d < best:
            best = d
        if (ay > y) != (by > y) and x < ex * (y - ay) / ey + ax:
            within = not within
        ax, ay = bx, by
    return -math.sqrt(best) if within else math.sqrt(best)


# --- Solids, only to find out what is close to a point ------------------------------------------------

class Slab:
    """An outline between two heights."""

    def __init__(self, at, u, v, w, outline, w0, w1):
        self.frame, self.outline = (at, u, v, w), outline
        self.mid, self.half = (w0 + w1) / 2, abs(w1 - w0) / 2

    def distance(self, p):
        at, u, v, w = self.frame
        q = sub(p, at)
        a, b = outside(self.outline, dot(q, u), dot(q, v)), abs(dot(q, w) - self.mid) - self.half
        return max(a, b) if a <= 0 or b <= 0 else math.hypot(a, b)


class Turned:
    """An outline (radius, height) turned around an axis."""

    def __init__(self, at, w, outline):
        self.at, self.w, self.outline = at, w, outline

    def distance(self, p):
        q = sub(p, self.at)
        h = dot(q, self.w)
        return outside(self.outline, math.sqrt(max(dot(q, q) - h * h, 0.0)), h)


class Rod:
    """A row of round pieces."""

    def __init__(self, points, radii):
        self.pieces = [(a, sub(b, a), dot(sub(b, a), sub(b, a)) or 1.0, ra, rb) for a, b, ra, rb in zip(points, points[1:], radii, radii[1:])]

    def distance(self, p):
        best = 1e18
        for a, d, long, ra, rb in self.pieces:
            q = p[0] - a[0], p[1] - a[1], p[2] - a[2]
            t = (q[0] * d[0] + q[1] * d[1] + q[2] * d[2]) / long
            t = 0.0 if t < 0 else 1.0 if t > 1 else t
            e = q[0] - d[0] * t, q[1] - d[1] * t, q[2] - d[2] * t
            best = min(best, math.sqrt(e[0] * e[0] + e[1] * e[1] + e[2] * e[2]) - ra - (rb - ra) * t)
        return best


class Part:
    def __init__(self, points, faces, uvs, kind, touch, grease, solid, seed, fine):
        self.points, self.faces, self.uvs = points, faces, uvs      # `uvs`: per face and corner, or None: seen along the main axis of the face
        self.kind, self.touch, self.grease, self.solid, self.seed, self.fine = kind, touch, grease, solid, seed, fine
        low, high = [min(p[k] for p in points) for k in range(3)], [max(p[k] for p in points) for k in range(3)]
        self.middle, self.reach = tuple((a + b) / 2 for a, b in zip(low, high)), math.dist(low, high) / 2


# Per LOD: share of the sides of round parts, and what is smaller than this in cm is left out
DETAIL = ((1.0, 0.0), (0.62, 0.55), (0.40, 1.5), (0.26, 3.0))


class Cast:
    """Collects parts. Every function returns the Cast, so they can be written in a row. Common arguments:

    `kind`     what it is made of
    `touch`    0 to 1: how much hands wore it. A number or a function of the point
    `grease`   0 to 1, the same
    `size`     what LODs judge it by, its thickness if left out
    `fine`     longest edge of a triangle, for large faces that should show the shade of what stands on them
    """

    def __init__(self, detail=0, seed=1):
        self.detail, self.sides, self.least = detail, DETAIL[detail][0], DETAIL[detail][1]
        self.parts, self.lamps = [], []
        self.rng = random.Random(seed)

    def n(self, sides, least=5):
        """Sides of something round in this LOD."""
        return sides if self.detail == 0 else max(least, round(sides * self.sides))

    # --- Everything ends up here ---

    def loft(self, loops, kind=PAINT, touch=0.0, grease=0.0, size=None, closed=True, caps=(True, True), uvs=None, solid=None, fine=0.0, wrap=False):
        """Connects rows of points of the same length. `closed`: the last point of a row is connected to the first. `wrap`: the last row to the first one.
        `uvs(row, point)`: place on the surface in cm, `caps`: whether the ends are closed."""
        seed = self.rng.random()
        if size is not None and size < self.least and self.parts:
            return self
        n, points, faces, places = len(loops[0]), [p for loop in loops for p in loop], [], []
        rows = len(loops)
        for i in range(rows if wrap else rows - 1):
            for j in range(n if closed else n - 1):
                k = (j + 1) % n
                a, b = i * n, (i + 1) % rows * n
                faces.append((a + j, a + k, b + k, b + j))
                if uvs:
                    places.append((uvs(i, j), uvs(i, j + 1), uvs(i + 1, j + 1), uvs(i + 1, j)))
        if not wrap:
            for end, cap in zip((0, rows - 1), caps):
                if not cap:
                    continue
                loop = loops[end]
                normal = (0.0, 0.0, 0.0)
                for p, q in zip(loop, loop[1:] + loop[:1]):
                    normal = add(normal, cross(sub(p, loop[0]), sub(q, loop[0])))
                if dot(normal, normal) < 1e-12:
                    continue
                u, v, _ = basis(normal)
                flat = [(dot(p, u), dot(p, v)) for p in loop]
                for t in ears(flat):
                    faces.append(tuple(end * n + i for i in (t if end else t[::-1])))
                    if uvs:
                        places.append(tuple(flat[i - end * n] for i in faces[-1]))
        # All faces outwards
        volume = 0.0
        for f in faces:
            for i in range(1, len(f) - 1):
                volume += dot(points[f[0]], cross(points[f[i]], points[f[i + 1]]))
        if volume < 0:
            faces = [f[::-1] for f in faces]
            places = [p[::-1] for p in places]
        self.parts.append(Part(points, faces, places if uvs else None, kind, touch, grease, solid, seed, fine if self.detail < 2 else 0.0))
        return self

    def prism(self, outline, w0, w1, at=(0, 0, 0), u=Y, v=Z, chamfer=0.25, back=True, taper=0.0, **more):
        """An outline in the directions u and v, from w0 to w1 across them. The chamfer is at w1, and with `back` at w0 as well. `taper`: how much narrower it is at w1."""
        w = unit(cross(u, v))
        c = min(chamfer, 0.45 * abs(w1 - w0)) if self.detail < 2 else 0.0
        s = 1 if w1 > w0 else -1
        rows = [(inset(outline, c), w0), (outline, w0 + s * c)] if back and c else [(outline, w0)]
        rows += [(inset(outline, taper), w1 - s * c), (inset(outline, taper + c), w1)] if c else [(inset(outline, taper), w1)]
        more.setdefault('size', min(abs(w1 - w0), 2 * abs(area2(outline)) / sum(math.dist(a, b) for a, b in zip(outline, outline[1:] + outline[:1]))))
        loops = [[tuple(at[k] + a * u[k] + b * v[k] + h * w[k] for k in range(3)) for a, b in row] for row, h in rows]
        return self.loft(loops, solid=Slab(at, u, v, w, outline, w0, w1), **more)

    def plate(self, y0, y1, z0, z1, x0, x1, r=1.0, corner=3, **more):
        """Lies on the wall, from x0 to x1, with round corners."""
        more.setdefault('back', False)
        return self.prism(round_rect(y0, y1, z0, z1, r, max(1, round(corner * self.sides))), x0, x1, **more)

    def side(self, outline, y0, y1, **more):
        """An outline of (x, z), seen from the side, from y0 to y1."""
        return self.prism(outline, -y1, -y0, u=X, v=Z, **more)

    def box(self, x0, x1, y0, y1, z0, z1, chamfer=0.25, **more):
        return self.prism([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1, chamfer=chamfer, **more)

    def bar(self, a, b, wide, high, up=Z, chamfer=0.2, **more):
        """A straight bar from a to b, `high` towards `up`."""
        w = unit(sub(b, a))
        v = unit(sub(up, mul(w, dot(up, w))))
        u = cross(v, w)
        return self.prism([(-wide / 2, -high / 2), (wide / 2, -high / 2), (wide / 2, high / 2), (-wide / 2, high / 2)], 0, math.dist(a, b), at=a, u=u, v=v, chamfer=chamfer, **more)

    def lathe(self, at, axis, profile, sides=16, zero=None, turn=0.0, disc=False, **more):
        """Turns a list of (radius, height) around an axis. `sides`: 6 and less stay as they are, for nuts.
        `disc`: for caps that end in the middle. Their surface is laid out from there, so that no seam runs over the front."""
        u, v, w = basis(axis, zero)
        n = sides if sides <= 6 else self.n(sides, 6)
        widest = max(r for r, _ in profile)
        way = [0.0]
        for a, b in zip(profile, profile[1:]):
            way.append(way[-1] + math.dist(a, b))
        loops = []
        for r, h in profile:
            loops.append([tuple(at[k] + r * math.cos(t) * u[k] + r * math.sin(t) * v[k] + h * w[k] for k in range(3)) for t in (math.tau * (j + turn) / n for j in range(n))])
        solid = Turned(at, w, [(0.0, profile[0][1]), *profile, (0.0, profile[-1][1])])
        more.setdefault('size', min(2 * widest, max(h for _, h in profile) - min(h for _, h in profile)))
        flat = lambda i, j: tuple((way[-1] - way[i]) * f(math.tau * j / n) for f in (math.cos, math.sin))
        return self.loft(loops, uvs=flat if disc else lambda i, j: (math.tau * widest * j / n, way[i]), solid=solid, **more)

    def path(self, points, radius, sides=10, section=None, closed=False, up=None, caps=(True, True), squash=1.0, **more):
        """A tube along points. `radius`: a number or one per point. `section`: another outline (across, up) instead of a circle, scaled by the radius."""
        if self.detail >= 2 and len(points) > 8 and not section and not closed:
            points, radius = points[::2] + ([] if closed or len(points) % 2 else points[-1:]), radius if not isinstance(radius, (list, tuple)) else radius[::2] + ([] if closed or len(points) % 2 else radius[-1:])
        count = len(points)
        radii = list(radius) if isinstance(radius, (list, tuple)) else [radius] * count
        if section is None:
            n = self.n(sides, 4)
            section = [(math.cos(math.tau * j / n), squash * math.sin(math.tau * j / n)) for j in range(n)]
        n = len(section)
        around = [0.0]
        for a, b in zip(section, section[1:] + section[:1]):
            around.append(around[-1] + math.dist(a, b))
        loops, way = [], [0.0]
        side = None
        for i, p in enumerate(points):
            before, after = points[i - 1] if i or closed else p, points[(i + 1) % count] if i < count - 1 or closed else p
            d, e = unit(sub(p, before)) if before != p else None, unit(sub(after, p)) if after != p else None
            along = unit(add(d or e, e or d))
            if side is None:
                side = basis(along, up)[1]
            side = unit(sub(side, mul(along, dot(side, along))))         # carried along, so the tube does not twist
            top = cross(side, along)
            wide = 1.0 / max(dot(along, e or d), 0.5)                    # keeps its thickness in a bend
            bend = unit(sub(e, d)) if d and e and dot(d, e) < 0.9999 else (0.0, 0.0, 0.0)
            loop = []
            for a, b in section:
                q = add(mul(side, a * radii[i]), mul(top, b * radii[i]))
                q = add(q, mul(bend, dot(q, bend) * (wide - 1.0)))
                loop.append(add(p, q))
            loops.append(loop)
            if i:
                way.append(way[-1] + math.dist(points[i - 1], p))
        if closed:
            way.append(way[-1] + math.dist(points[-1], points[0]))
        thick = sum(radii) / count
        half = max(math.hypot(*q) for q in section)
        more.setdefault('size', 2 * thick * min(half, 1.0))
        rods = Rod(points + points[:1], [r * min(half, 1.1) for r in radii + radii[:1]]) if closed else Rod(points, [r * min(half, 1.1) for r in radii])
        return self.loft(loops, uvs=lambda i, j: (around[j] * thick, way[i]), wrap=closed, caps=caps, solid=rods, **more)

    # --- Small things that are needed often ---

    def bolt(self, at, axis=X, r=0.85, kind=STEEL, turn=None, washer=True, long=0.0, **more):
        """A bolt with a hexagonal head on a washer. `long`: how far its thread comes through a nut."""
        turn = self.rng.random() if turn is None else turn
        if 2 * r < self.least:
            return self
        high = 0.0
        if washer:
            self.lathe(at, axis, [(1.45 * r, 0), (1.45 * r, 0.16), (1.3 * r, 0.24)], 12, kind=kind, size=2 * r, **more)
            high = 0.22
        if self.detail >= 2:
            return self
        c = 0.18 * r
        self.lathe(at, axis, [(r, high), (r, high + 0.85 * r), (r - c, high + 0.85 * r + 0.6 * c)], 6, turn=turn, kind=kind, size=2 * r, **more)
        if long:
            self.lathe(at, axis, [(0.55 * r, high), (0.55 * r, high + long), (0.42 * r, high + long + 0.12)], 8, kind=kind, size=r, **more)
        return self

    def rivet(self, at, axis=X, r=0.7, kind=IRON, **more):
        return self.lathe(at, axis, [(r, 0), (0.93 * r, 0.3 * r), (0.7 * r, 0.62 * r), (0.32 * r, 0.8 * r)], 10, kind=kind, size=1.2 * r, **more)

    def screw(self, at, axis=X, r=0.6, kind=STEEL, **more):
        """A round head with a hole for a key."""
        return self.lathe(at, axis, [(r, 0), (r, 0.32), (0.86 * r, 0.45), (0.5 * r, 0.45), (0.42 * r, 0.2)], 10, kind=kind, size=r, **more)

    def weld(self, points, r=0.38, kind=IRON, step=0.55, **more):
        """A seam from hand to hand, never even."""
        if self.detail >= 1:
            return self
        row, radii = [], []
        for a, b in zip(points, points[1:]):
            n = max(2, round(math.dist(a, b) / step))
            for i in range(n):
                row.append(tuple(a[k] + (b[k] - a[k]) * i / n + self.rng.uniform(-0.05, 0.05) for k in range(3)))
        row.append(points[-1])
        radii = [r * (1.12 if i % 2 else 0.86) * self.rng.uniform(0.92, 1.1) for i in range(len(row))]
        radii[0] = radii[-1] = 0.55 * r
        return self.path(row, radii, 6, kind=kind, size=0.5, **more)

    def spring(self, at, axis, r, h0, h1, turns, wire=0.28, sides=6, kind=STEEL, **more):
        u, v, w = basis(axis)
        n = max(4, round(9 * self.sides)) * turns
        points = [tuple(at[k] + r * (math.cos(math.tau * turns * i / n) * u[k] + math.sin(math.tau * turns * i / n) * v[k]) + (h0 + (h1 - h0) * i / n) * w[k] for k in range(3))
                  for i in range(n + 1)]
        return self.path(points, wire, sides, kind=kind, **more)

    def conduit(self, points, r, bend=2.0, sides=10, kind=RUBBER, **more):
        """A pipe or cable with round bends at the points between."""
        out = [points[0]]
        for a, b, c in zip(points, points[1:], points[2:]):
            d, e = min(bend, 0.48 * math.dist(a, b)), min(bend, 0.48 * math.dist(b, c))
            p, q = add(b, mul(unit(sub(a, b)), d)), add(b, mul(unit(sub(c, b)), e))
            n = 4 if self.detail == 0 else 2
            out += [tuple((1 - t) ** 2 * p[k] + 2 * t * (1 - t) * b[k] + t * t * q[k] for k in range(3)) for t in (i / n for i in range(n + 1))]
        return self.path(out + [points[-1]], r, sides, kind=kind, **more)

    def eye(self, at, axis=X, up=Z, kind=BRASS, high=0.0, r=1.75, hood=True):
        """The pilot lamp, the same on every control of the world: thick round glass in a collar with a lid over it, like an eye. `high`: length of the neck below the collar."""
        u, v, w = basis(axis, up)
        self.lathe(at, axis, [(r + 1.05, 0), (r + 1.05, high + 0.5), (r + 0.75, high + 0.85), (r + 0.35, high + 0.85), (r + 0.1, high + 0.45)], 18, kind=kind, size=3.0)
        glass = [(r + 0.12, high + 0.40), (r, high + 0.95), (0.88 * r, high + 1.45), (0.62 * r, high + 1.85), (0.3 * r, high + 2.08), (0.02, high + 2.14)]
        self.lathe(at, axis, glass, 16, kind=GLASS, size=99.0)
        if hood and self.detail < 3:
            # Longest above the middle, gone at the sides
            n, inner, outer = self.n(14, 6), [], []
            for i in range(n + 1):
                t = math.radians(-104 + 208 * i / n)
                long = high + 0.85 + 1.43 * r * max(math.cos(t * 0.86), 0.0) ** 0.7
                for ring, q in ((inner, r + 0.42), (outer, r + 0.74)):
                    ring.append([tuple(at[k] + q * (math.cos(t) * u[k] + math.sin(t) * v[k]) + h * w[k] for k in range(3)) for h in (high + 0.6, long)])
            loops = [[i_[0], i_[1], o[1], o[0]] for i_, o in zip(inner, outer)]
            self.loft(loops, kind=kind, size=2.0, solid=Rod([tuple(at[k] + (r + 0.58) * (math.cos(t) * u[k] + math.sin(t) * v[k]) + (high + 1.9) * w[k] for k in range(3))
                                                             for t in (math.radians(-90 + 180 * i / 8) for i in range(9))], [1.1] * 9))
        middle = add(at, mul(w, high + 1.3))
        self.lamps.append((middle, w, r, u if hood else None))
        return self

    # --- Result ---

    def triangles(self):
        return sum(len(f) - 2 for p in self.parts for f in p.faces)

    def surface(self, lamps=None, wall=True, poses=None, open_back=None):
        """Lists of (point, normal, uv0, uv1, uv2, uv3) and triangles.
        `lamps`: those that shine on it, its own if left out. `poses`: turns a point into the places where it may be while a lamp shines on it, with their weights.
        `wall`: there is a wall at x = 0, for everything in front of it. `open_back`: faces that look into the wall and lie on it, up to this x, are left out."""
        lamps = self.lamps if lamps is None else lamps
        vertices, triangles = [], []
        near = [(p.solid, p.middle, p.reach) for p in self.parts if p.solid]
        for part in self.parts:
            faces = part.faces
            points, faces, places = refine(part.points, faces, part.uvs, part.fine) if part.fine else (part.points, faces, part.uvs)
            keys = {}
            weld = [keys.setdefault((round(p[0], 3), round(p[1], 3), round(p[2], 3)), len(keys)) for p in points]
            normals, planes, around = [], {}, [[] for _ in keys]
            for i, f in enumerate(faces):
                n = (0.0, 0.0, 0.0)
                for k in range(1, len(f) - 1):
                    n = add(n, cross(sub(points[f[k]], points[f[0]]), sub(points[f[k + 1]], points[f[0]])))
                size = math.sqrt(dot(n, n))
                n = (n[0] / size, n[1] / size, n[2] / size) if size > 1e-9 else None
                key = (round(n[0], 2), round(n[1], 2), round(n[2], 2), round(dot(n, points[f[0]]), 1)) if n else None
                planes[key] = planes.get(key, 0.0) + size
                normals.append((n, key))
                if n:
                    for c in f:
                        around[weld[c]].append(i)
            index = {}
            for i, f in enumerate(faces):
                n, key = normals[i]
                if not n or (open_back is not None and n[0] < -0.99 and all(-0.05 <= points[c][0] <= open_back + 0.01 for c in f)):
                    continue
                row = []
                for k, c in enumerate(f):
                    total = (0.0, 0.0, 0.0)
                    for other in around[weld[c]]:
                        m, plane = normals[other]
                        if dot(m, n) > SMOOTH:
                            total = add(total, mul(m, planes[plane]))
                    m = unit(total)
                    if places:
                        uv = places[i][k]
                    else:
                        p, main = points[c], max(range(3), key=lambda a: abs(n[a]) * (1.03, 1.0, 1.06)[a])
                        uv = (p[1], -p[2]) if main == 0 else (p[0], -p[2]) if main == 1 else (p[0], p[1])
                    name = weld[c], round(m[0], 2), round(m[1], 2), round(m[2], 2), round(uv[0], 2), round(uv[1], 2)
                    if name not in index:
                        index[name] = len(vertices)
                        vertices.append((points[c], m, uv, part))
                    row.append(index[name])
                triangles += [(row[0], row[k], row[k + 1]) for k in range(1, len(row) - 1)]
        out, known = [], {}
        for p, n, uv, part in vertices:
            key = round(p[0], 1), round(p[1], 1), round(p[2], 1), round(n[0], 1), round(n[1], 1), round(n[2], 1)
            if key not in known:
                known[key] = shade(p, n, near, wall and p[0] > -0.05), spill(p, n, near, lamps, poses)
            dark, lit = known[key]
            touch = part.touch(p) if callable(part.touch) else part.touch
            grease = part.grease(p) if callable(part.grease) else part.grease
            if part.kind == GLASS:
                dark, lit = 1.0, 0.0
            out.append((p, n, uv, (dark, float(part.kind)), (touch, lit), (part.seed, grease)))
        return out, triangles


def refine(points, faces, uvs, longest):
    """Splits every edge that is longer. The rule only looks at the edge, so neighbours always fit."""
    points = list(points)
    rows = []
    for i, f in enumerate(faces):
        for k in range(1, len(f) - 1):
            rows.append(((f[0], f[k], f[k + 1]), (uvs[i][0], uvs[i][k], uvs[i][k + 1]) if uvs else None))
    middle = {}

    def half(a, b):
        key = tuple(sorted((points[a], points[b])))
        if key not in middle:
            middle[key] = len(points)
            points.append(tuple((x + y) / 2 for x, y in zip(points[a], points[b])))
        return middle[key]

    for _ in range(6):
        out, split = [], False
        for t, uv in rows:
            edges = [(math.dist(points[t[k]], points[t[(k + 1) % 3]]), k) for k in range(3)]
            long, k = max(edges, key=lambda e: (round(e[0], 4), e[1]))
            if long <= longest:
                out.append((t, uv))
                continue
            split = True
            # All edges that are too long at once, so that this triangle and its neighbour split the same ones
            cut = [half(t[e], t[(e + 1) % 3]) if d > longest else None for d, e in edges]
            ring, places = [], []
            for e in range(3):
                ring.append(t[e])
                places.append(uv[e] if uv else None)
                if cut[e] is not None:
                    ring.append(cut[e])
                    places.append(tuple((a + b) / 2 for a, b in zip(uv[e], uv[(e + 1) % 3])) if uv else None)
            # From a cut on the longest edge, which keeps the triangles round
            at = ring.index(cut[k])
            ring, places = ring[at:] + ring[:at], places[at:] + places[:at]
            for j in range(1, len(ring) - 1):
                out.append(((ring[0], ring[j], ring[j + 1]), (places[0], places[j], places[j + 1]) if uv else None))
        rows = out
        if not split:
            break
    return points, [t for t, _ in rows], [uv for _, uv in rows] if uvs else None


def shade(p, n, near, wall):
    """How open the space in front of a point is, 1: nothing there."""
    far = 7.0
    close = [s for s, m, r in near if (p[0] - m[0]) ** 2 + (p[1] - m[1]) ** 2 + (p[2] - m[2]) ** 2 < (r + 2 * far) ** 2]
    dark = 0.0
    for h, weight in ((0.7, 0.30), (2.4, 0.34), (far, 0.30)):
        q = p[0] + n[0] * h, p[1] + n[1] * h, p[2] + n[2] * h
        d = min(h, q[0]) if wall else h
        for s in close:
            if d <= 0:
                break
            d = min(d, s.distance(q))
        dark += weight * (h - max(d, 0.0)) / h
    return max(1.0 - 1.15 * dark, 0.05)


def spill(p, n, near, lamps, poses):
    """Light of the pilot lamp that falls on a point, about 1 right beside the glass."""
    total = 0.0
    for at, w, r, lid in lamps:
        for q, m, share in (poses(p, n) if poses else ((p, n, 1.0),)):
            d = sub(at, q)
            far = math.sqrt(dot(d, d))
            if far > 40 or far < 0.01:
                continue
            d = (d[0] / far, d[1] / far, d[2] / far)
            facing = dot(m, d)
            if facing <= 0:
                continue
            light = facing * (0.45 + 0.55 * max(-dot(d, w), 0.0)) * 30.0 / (far * far + 30.0)
            if lid:
                light *= min(max(1.0 - 2.6 * (-dot(d, lid) - 0.3), 0.0), 1.0)
            if light < 0.004:
                continue
            if not poses:
                for t in (0.12, 0.25, 0.4, 0.55, 0.7):
                    if t * far > far - r - 1.6:
                        break
                    s = add(q, mul(d, t * far + 0.3))
                    gap = min((o.distance(s) for o, mid, reach in near if math.dist(mid, s) < reach + 1.5), default=9.0)
                    light *= min(max((gap + 0.15) / 0.6, 0.0), 1.0)
                    if light <= 0:
                        break
            total += share * light
    return min(total, 1.5)
