"""Builds small things that can be picked up, carried and thrown, in /Game/Stratum/Greybox. Units are cm. Safe to run again.
Needs build_textures.py, build_kit.py, build_kit_demo.py (enamel) and build_kit_things.py (wood and stone). Where a hand holds them, and how heavy they are: loose_lib.py.

One holds them 30 cm in front of the eyes and turns them around, so they are finished on all sides. They are bodies of the physics: each lies or stands on z = 0 the way it
stays by itself, and the collision follows the shape, because it lands and rolls on that. What is of another material is a mesh of its own at the same place, without collision.
Only materials that stick to the mesh, not to the world (`world` in kit_lib.py): those would swim over a thing that moves. No letters and no numbers anywhere.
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
import round_lib
importlib.reload(round_lib)
import loose_lib
importlib.reload(loose_lib)
from kit_lib import cross, dot, existing, lib, mel, new_material, report, static_mesh, sub, unit
from round_lib import Hull, Line, Round, axis, moved, rect, rounded, smooth_path

ALWAYS = 5000.0             # `size` of parts that stay in every LOD


def polar(radius, angle, a=0.0, b=0.0):
    return a + radius * math.cos(math.radians(angle)), b + radius * math.sin(math.radians(angle))


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


# --- Shapes that only these things need -----------------------------------------------------------

class Loose(Round):
    """Like Thing in build_kit_things.py: small parts keep their exact place, and the ends of tubes stay closed."""

    def separate(self):
        return []

    def tube(self, *place, closed=True, **more):
        return super().tube(*place, closed=closed, **more)

    def chamfer(self, bevel, error):
        """Longer than in the kit. At the end of an arm one would see the edges of a tool get sharp."""
        return bevel if kit_lib.BEVELS and error < 0.7 * bevel else 0.0

    def skin(self, rings, size=ALWAYS, first=True, last=True):
        """A closed smooth surface through rings of points. `first`, `last`: lids there. As in build_kit_things.py, and wood has its grain along it."""
        def build(out, error):
            around, along = (1, 1) if error < 0.12 else (2, 1) if error < 0.6 else (3, 2)
            used = rings[::along] + ([rings[-1]] if (len(rings) - 1) % along else [])
            used = [ring[::around] for ring in used]
            n, m = len(used[0]), len(used) - 1
            vertices, normals, triangles = [], [], []
            for i, ring in enumerate(used):
                for j, p in enumerate(ring):
                    normals.append(unit(cross(sub(ring[(j + 1) % n], ring[j - 1]), sub(used[min(i + 1, m)][j], used[max(i - 1, 0)][j]))))
                    vertices.append(p)
                    if i:
                        a, b = (i - 1) * n + j, (i - 1) * n + (j + 1) % n
                        triangles += [(a, b, b + n), (a, b + n, a + n)]
            if sum(dot(vertices[a], cross(vertices[b], vertices[c])) for a, b, c in triangles) < 0:
                normals = [tuple(-v for v in d) for d in normals]
            out.add(vertices, normals, triangles)
            for lid, ring, other in ((first, used[0], used[1]), (last, used[-1], used[-2])):
                if lid:
                    middle, before = (tuple(sum(p[k] for p in points) / n for k in range(3)) for points in (ring, other))
                    n_lid = unit(sub(middle, before))
                    out.add([middle, *ring], [n_lid] * (n + 1), [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)])
        middle = [tuple(sum(p[k] for p in ring) / len(ring) for k in range(3)) for ring in rings]
        return self.part(size, build, unit(sub(middle[len(middle) // 2], middle[0])))

    def blocks_of(self, rings, size=ALWAYS):
        """A solid with flat faces and sharp edges through rings of points, closed at both ends."""
        middle = tuple(sum(p[k] for ring in rings for p in ring) / sum(map(len, rings)) for k in range(3))

        def build(out, error):
            n = len(rings[0])
            faces = [[a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]] for a, b in zip(rings, rings[1:]) for j in range(n)]
            for i, face in enumerate([*faces, rings[0], rings[-1]]):
                d = unit(cross(sub(face[2], face[0]), sub(face[3], face[1])))
                # A ring that is narrower in the middle still looks away from the line through the rings
                center = tuple(sum(p[k] for p in face) / len(face) for k in range(3))
                inner = middle if i >= len(faces) else tuple(sum(p[k] for ring in rings[i // n:i // n + 2] for p in ring) / (2 * n) for k in range(3))
                out.face(face, [d if dot(d, sub(center, inner)) > 0 else tuple(-v for v in d)] * len(face))
        return self.part(size, build)

    def drum(self, x, y, z0, z1, outer, hole, bevel, steps=48):
        """A round disc with a hole of any shape, `hole` is a list of points around its middle. Chamfers on all four rims."""
        def reach(angle):
            c, s = math.cos(angle), math.sin(angle)
            for (ax, ay), (bx, by) in zip(hole, hole[1:] + hole[:1]):
                det = c * (ay - by) - s * (ax - bx)
                if abs(det) > 1e-9:
                    far, share = (ax * (ay - by) - ay * (ax - bx)) / det, (c * ay - s * ax) / det
                    if far > 0 and -1e-6 <= share <= 1 + 1e-6:
                        return far
            raise RuntimeError('The hole does not go around the middle')

        def build(out, error):
            n, b = steps if error < 0.1 else steps // 2, self.chamfer(bevel, error)
            rows = []
            for i in range(n + 1):
                angle = math.tau * (i % n) / n
                c, s, r = math.cos(angle), math.sin(angle), reach(angle)
                rows.append(((c, s), [(x + c * q, y + s * q, z) for q, z in ((outer, z0 + b), (outer, z1 - b), (outer - b, z1), (r + b, z1), (r, z1 - b), (r, z0 + b), (r + b, z0), (outer - b, z0))]))
            k = math.sqrt(0.5)
            for (d, p), (e, q) in zip(rows, rows[1:]):
                inwards = unit(cross(sub(q[4], p[4]), (0.0, 0.0, 1.0)))
                if inwards[0] * d[0] + inwards[1] * d[1] > 0:
                    inwards = tuple(-v for v in inwards)
                for j, (side, up, flat) in enumerate(((1, 0, 0), (k, k, 0), (0, 1, 1), (k, k, 2), (1, 0, 2), (k, -k, 2), (0, -1, 1), (k, -k, 0))):
                    if b == 0.0 and j % 2:
                        continue
                    if flat == 2:
                        normals = [(inwards[0] * side, inwards[1] * side, up)] * 4
                    else:
                        normals = [(v[0] * side, v[1] * side, up) for v in (d, d, e, e)]
                    m = (j + 1) % 8
                    out.face([p[j], p[m], q[m], q[j]], normals)
        return self.part(ALWAYS, build)

    def thread(self, x0, x1, radius, pitch, depth, sides=18, bore=0.0):
        """A screw thread along X. The end at x0 is closed and has a chamfer, at x1 it runs into something. `bore`: radius of a hole in its end."""
        def height(x, turn):
            f = ((x - x0) / pitch - turn) % 1.0
            return min(radius - depth * (1 - abs(1 - 2 * f)), radius - depth + max(x - x0, 0.0) * 0.8)

        def build(out, error):
            if error > 0.45 * depth:            # only its average is left
                ring = [[(x, *polar(radius - 0.4 * depth, 360 * j / 12)) for j in range(12)] for x in (x0, x1)]
                out.add(ring[0] + ring[1], [(0.0, *polar(1, 360 * j / 12)) for j in range(12)] * 2, [t for j in range(12) for t in ((j, (j + 1) % 12, 12 + (j + 1) % 12), (j, 12 + (j + 1) % 12, 12 + j))])
                if not bore:
                    out.face(ring[0], [(-1.0, 0.0, 0.0)] * 12)
                return
            slope = 2 * depth / pitch
            for k in range(-2, int(2 * (x1 - x0) / pitch) + 1):
                lean = slope if k % 2 == 0 else -slope          # from a crest down to the next groove, or up again
                vertices, normals, triangles = [], [], []
                for j in range(sides + 1):
                    turn = j / sides
                    for step in (k, k + 1):
                        # Even steps are crests, odd ones grooves
                        x = min(max(x0 + pitch * (step / 2 + turn), x0), x1)
                        vertices.append((x, *polar(height(x, turn), 360 * turn)))
                        normals.append(unit((lean, *polar(1, 360 * turn))))
                    if j:
                        a = 2 * j - 2
                        triangles += [(a, a + 1, a + 3), (a, a + 3, a + 2)]
                out.add(vertices, normals, triangles)
            rim, inner = ([(x0, *polar(far(j / sides), 360 * j / sides)) for j in range(sides + 1)] for far in (lambda turn: height(x0, turn), lambda turn: bore))
            for j in range(sides):
                out.face([rim[j], rim[j + 1], inner[j + 1], inner[j]], [(-1.0, 0.0, 0.0)] * 4)
        return self.part(ALWAYS, build)

    def hexagon(self, x0, x1, flat, steps=36, ends=(True, True)):
        """A nut or the head of a bolt, along X with a flat side below. `flat`: half of its width. Its corners are cut by a cone, at the `ends` that say so."""
        def build(out, error):
            n = steps if error < 0.1 else 12
            rows = []
            for i in range(n + 1):
                angle = 360 * i / n
                off = angle % 60 - 30           # flat sides at 30, 90, 150 ...
                r = flat / math.cos(math.radians(off))
                rows.append((angle, r, (r - 0.985 * flat) * 0.6))
            for (a, ra, ca), (b, rb, cb) in zip(rows, rows[1:]):
                side = 60 * math.floor((a + b) / 2 / 60) + 30
                low, high = [(x0 + (c if ends[0] else 0.0), *polar(r, t)) for t, r, c in ((a, ra, ca), (b, rb, cb))], [(x1 - (c if ends[1] else 0.0), *polar(r, t)) for t, r, c in ((a, ra, ca), (b, rb, cb))]
                out.face([low[0], low[1], high[1], high[0]], [(0.0, *polar(1, side))] * 4)
                for x, rim, d, cut in ((x0, low, -1.0, ends[0]), (x1, high, 1.0, ends[1])):
                    if cut:
                        top = [(x, *polar(0.985 * flat, t)) for t in (a, b)]
                        out.face([rim[0], rim[1], top[1], top[0]], [unit((d, *polar(0.6, t))) for t in (a, b, b, a)])
                    else:
                        top = rim
                    out.face([(x, 0.0, 0.0), top[0], top[1]], [(d, 0.0, 0.0)] * 3)
        return self.part(ALWAYS, build)


def oval(center, u, v, a, b, sides=16):
    """A ring for skin()."""
    return [moved(center, (u, a * math.cos(math.tau * i / sides)), (v, b * math.sin(math.tau * i / sides))) for i in range(sides)]


def tipped(x_end, r_end, x_head, r_head):
    """Something long along X whose head is thicker than its shaft lies on the end of the shaft and the edge of the head. Returns the place that lays it on the floor."""
    lean = math.atan((r_head - r_end) / (x_head - x_end))
    return dict(z=r_head * math.cos(lean) - x_head * math.sin(lean), pitch=math.degrees(lean))


def rolls(c, radius, z0, z1, end=None):
    """Two bodies with six sides, one turned by 30 degrees: together they roll like something with twelve. Lies on the edge between two corners."""
    k = 1 / math.cos(math.radians(15))
    for turn in (15, 45):
        with c.at(yaw=turn):
            c.tube(0, 0, (z0 + z1) / 2, radius * k, z1 - z0, end=end * k if end else None)
    return c


# --- Lumps of concrete -------------------------------------------------------------------------------

# Per plane that broke it off: where it looks to (yaw, how far up) and how far it is from the middle. At most nine, then the body for the physics has 24 triangles at most, and
# the engine keeps up to 25 (see Hull). The first one is the floor. `cast`: planes that were a face of the wall it came from, they are smooth
STONES = {
    # a piece of a slab, two faces of it are smooth
    'SM_Loose_Stone_1': (5, (0, 1), ((0, -90, 2.9), (30, 86, 2.9), (12, 10, 4.9), (70, -16, 3.4), (128, 14, 4.0), (190, -8, 4.7), (246, 22, 3.5), (310, -12, 3.9), (38, 46, 4.5))),
    # as thick as it is wide
    'SM_Loose_Stone_2': (11, (), ((0, -90, 3.6), (8, 24, 3.7), (68, -20, 3.5), (125, 30, 3.6), (183, 2, 3.8), (236, -20, 3.7), (296, 28, 3.6), (80, 72, 3.9), (228, 60, 3.8))),
    # a long shard with one smooth side
    'SM_Loose_Stone_3': (23, (2,), ((0, -90, 2.4), (4, 32, 5.0), (86, 12, 2.7), (152, 40, 4.0), (196, -10, 5.3), (268, 38, 2.4), (322, -8, 3.9), (100, 74, 2.5), (40, -24, 4.3))),
}


def solid(planes):
    """The body between planes (normal, distance from the origin). Returns the corners and per plane which of them go around it."""
    corners = []
    for i in range(len(planes)):
        for j in range(i):
            for k in range(j):
                (a, da), (b, db), (c, dc) = planes[i], planes[j], planes[k]
                bc, ca, ab = cross(b, c), cross(c, a), cross(a, b)
                det = dot(a, bc)
                if abs(det) < 1e-6:
                    continue
                p = tuple((da * bc[m] + db * ca[m] + dc * ab[m]) / det for m in range(3))
                if all(dot(n, p) <= d + 1e-6 for n, d in planes) and all(math.dist(p, q) > 1e-4 for q in corners):
                    corners.append(p)
    faces = []
    for n, d in planes:
        on = [i for i, p in enumerate(corners) if dot(n, p) > d - 2e-4]
        if len(on) > 2:
            middle = tuple(sum(corners[i][k] for i in on) / len(on) for k in range(3))
            u = unit(sub(corners[on[0]], middle))
            v = cross(n, u)
            on.sort(key=lambda i: math.atan2(dot(sub(corners[i], middle), v), dot(sub(corners[i], middle), u)))
        faces.append(on if len(on) > 2 else [])
    return corners, faces


def grain_of(r):
    """Smooth random numbers from 0 to 1 in space."""
    table = {}

    def at(p, size):
        cell = [math.floor(v / size) for v in p]
        f = [smooth(v / size - c) for v, c in zip(p, cell)]
        total = 0.0
        for i in range(8):
            corner, share = [], 1.0
            for k in range(3):
                bit = i >> k & 1
                corner.append(cell[k] + bit)
                share *= f[k] if bit else 1 - f[k]
            key = (size, *corner)
            if key not in table:
                table[key] = random.Random(f'{r} {key}').random()
            total += share * table[key]
        return total
    return at


def stone(name):
    seed, cast, rows = STONES[name]
    r = random.Random(seed)
    planes = []
    for yaw, up, away in rows:
        flat, high = polar(1.0, up)
        planes.append(((*polar(flat, yaw), high), away))
    corners, faces = solid(planes)
    high = -rows[0][2]                      # of the floor below the middle
    # Every edge is worn, each a bit differently
    worn = list(planes)
    for i, a in enumerate(faces):
        for j in range(i):
            shared = set(a) & set(faces[j])
            if len(shared) == 2:
                n = unit(tuple(p + q for p, q in zip(planes[i][0], planes[j][0])))
                worn.append((n, dot(n, corners[shared.pop()]) - r.uniform(0.05, 0.22)))
    noise = grain_of(seed)

    def rough(p):
        """How far the surface lies further in: broken faces are uneven, those that were cast are not."""
        away = min([d - dot(n, p) for n, d in (planes[i] for i in cast)] or [9.0])
        much = 0.12 + 0.88 * smooth(away / 0.6)
        if p[2] < high + 0.3:               # it lies on this one
            much = min(much, 0.3)
        return much * (0.30 * noise(p, 2.6) + 0.42 * abs(2 * noise(p, 1.5) - 1) + 0.20 * noise(p, 0.8))

    def build(out, error):
        points, rims = solid(worn if error < 0.25 else planes)
        triangles = [(rim[0], rim[i], rim[i + 1]) for rim in rims for i in range(1, len(rim) - 1)]
        longest = 1.26 if error < 0.06 else 2.2 if error < 0.13 else 0.0
        while longest:                      # cuts long edges in half, on both sides of each edge in the same way
            middles, cut = {}, []

            def middle(a, b):
                key = (min(a, b), max(a, b))
                if math.dist(points[a], points[b]) <= longest:
                    return None
                if key not in middles:
                    middles[key] = len(points)
                    points.append(tuple((p + q) / 2 for p, q in zip(points[a], points[b])))
                return middles[key]
            for t in triangles:
                m = [middle(t[k], t[(k + 1) % 3]) for k in range(3)]
                known = [k for k in range(3) if m[k] is not None]
                if len(known) == 3:
                    cut += [(t[0], m[0], m[2]), (m[0], t[1], m[1]), (m[2], m[1], t[2]), (m[0], m[1], m[2])]
                elif len(known) == 2:       # a corner between two cut edges, and the rest
                    k = next(k for k in range(3) if m[k] is None)
                    a, b, c, ab, bc = t[(k + 1) % 3], t[(k + 2) % 3], t[k], m[(k + 1) % 3], m[(k + 2) % 3]
                    cut += [(ab, b, bc), (a, ab, bc), (a, bc, c)]
                elif known:
                    k = known[0]
                    cut += [(t[k], m[k], t[(k + 2) % 3]), (m[k], t[(k + 1) % 3], t[(k + 2) % 3])]
                else:
                    cut.append(t)
            triangles = cut
            if not middles:
                break
        if longest:
            points = [moved(p, (unit(p), -rough(p))) for p in points]
        points = [(p[0], p[1], p[2] - high) for p in points]
        center = (0.0, 0.0, -high)
        flat, around = [], {}
        for i, (a, b, c) in enumerate(triangles):
            n = cross(sub(points[b], points[a]), sub(points[c], points[a]))     # as long as the triangle is large
            flat.append(n if dot(n, sub(points[a], center)) > 0 else tuple(-v for v in n))
            for k in (a, b, c):
                around.setdefault(k, []).append(i)
        # Soft over small bumps, sharp over edges
        limit = math.cos(math.radians(24)) if longest else 0.999
        index, vertices, normals, found = {}, [], [], []
        for i, t in enumerate(triangles):
            own, corner = unit(flat[i]), []
            if dot(own, own) < 0.5:
                continue
            for k in t:
                near = [flat[o] for o in around[k] if dot(unit(flat[o]), own) > limit]
                n = unit(tuple(sum(v[m] for v in near) for m in range(3)))
                key = (k, *(round(v, 3) for v in n))
                if key not in index:
                    index[key] = len(vertices)
                    vertices.append(points[k])
                    normals.append(n)
                corner.append(index[key])
            found.append(tuple(corner))
        out.add(vertices, normals, found)

    def body(out, error):
        points = [(p[0], p[1], p[2] - high) for p in corners]
        for (n, _), rim in zip(planes, faces):
            if rim:
                out.face([points[i] for i in rim], [n] * len(rim))
    return Loose().part(ALWAYS, build), Hull().part(1.0, body)


# --- Tools --------------------------------------------------------------------------------------------

def spanner():
    """36 long, flat on the floor. The jaw at +X, a ring at the other end. The heads are thicker than the handle, so there is room for fingers below it."""
    s, c = Loose(), Hull()
    jaw, ring, thick = 14.7, -15.0, 2.0
    with s.at(jaw, 0, 0, yaw=15):
        outer = [polar(3.55, 40 + 280 * i / 20) for i in range(21)]
        shape = [*outer, (3.05, -1.4), (-0.55, -1.4), (-1.15, -0.8), (-1.15, 0.8), (-0.55, 1.4), (3.05, 1.4)]
        s.loft(Line((0, 0, 0), (0, 0, thick), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)).stations(), shape, bevel=0.16, smooth=range(1, 20), size=ALWAYS)
    star = [polar(1.95 if i % 2 else 1.68, 15 * i) for i in range(24)]
    s.drum(ring, 0, 0, thick, 3.0, star, 0.16)

    def section(t):
        x = 2 * t - 1
        end = smooth((abs(x) - 0.72) / 0.28)
        w, h = 1.3 + 0.55 * end, 0.7 + 0.12 * end
        deep = 0.02 + 0.2 * (1 - smooth((abs(x) - 0.62) / 0.14))        # forged with a flat hollow on both sides
        upper = [(w, 0.3), (w - 0.1, h - 0.18), (w - 0.32, h), (0.78, h), (0.62, h - deep)]
        half = upper + [(-a, b) for a, b in reversed(upper)]
        return [(a, b + thick / 2) for a, b in half + [(-a, -b) for a, b in half]]
    # The corners around both edges are round, the hollow has sharp ones
    soft = [i for i in range(20) if i % 10 in (0, 1, 8, 9)]
    s.loft(Line((ring + 2.2, 0, 0), (jaw - 2.6, 0, 0)).stations(18), section, smooth=soft, caps=(False, False), size=ALWAYS)
    c.span(ring + 2.4, jaw - 2.4, -1.3, 1.3, thick / 2 - 0.7, thick / 2 + 0.7)
    with c.at(ring, 0, 0):
        rolls(c, 2.95, 0, thick)
    with c.at(jaw, 0, 0, yaw=15):
        c.prism([polar(3.55, a) for a in (113, 146, 180, 214, 247)] + [(-1.1, -1.4), (-1.1, 1.4)], 0, thick)
        for side in (-1, 1):
            c.prism([(-1.38, side * 3.27), (-1.1, side * 1.4), (3.05, side * 1.4), (2.72, side * 2.28), (1.5, side * 3.22), (0.0, side * 3.55)], 0, thick)
    return s, c


HAMMER = 13.2                               # middle of the head
HAMMER_LIES = tipped(-15.0, 1.48, HAMMER - 1.95, 1.95)


def hammer():
    """The head, along Y: a square face at -Y, the thin end at +Y. It lies on its side, on the end of the handle and one edge of the head."""
    s, c = Loose(), Hull()

    def ring(y, x, z, cut):
        return [(HAMMER + a, y, b) for a, b in ((x, -z + cut), (x, z - cut), (x - cut, z), (-x + cut, z), (-x, z - cut), (-x, -z + cut), (-x + cut, -z), (x - cut, -z))]
    with s.at(**HAMMER_LIES):
        s.blocks_of([ring(-5.7, 1.45, 1.45, 0.35), ring(-5.4, 1.75, 1.75, 0.45), ring(-3.9, 1.75, 1.75, 0.45), ring(-3.3, 1.5, 1.5, 0.45), ring(-2.6, 1.5, 1.5, 0.45), ring(-2.1, 1.95, 1.95, 0.3),
                     ring(2.0, 1.95, 1.95, 0.3), ring(5.3, 0.62, 1.8, 0.25), ring(5.7, 0.34, 1.62, 0.18)])
        s.box(HAMMER + 2.28, 0, 0, 0.7, 0.32, 1.7, bevel=0.06, size=1.0)               # wedge in the end of the handle
    with c.at(**HAMMER_LIES):
        c.span(HAMMER - 1.95, HAMMER + 1.95, -2.1, 2.0, -1.95, 1.95).span(HAMMER - 1.75, HAMMER + 1.75, -5.7, -2.1, -1.75, 1.75)
        c.loft(Line((HAMMER, 2.0, 0), (HAMMER, 5.7, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations(), lambda t: rect(-1.95 + 1.5 * t, 1.95 - 1.5 * t, -1.95 + 0.25 * t, 1.95 - 0.25 * t))
        # Flat below, where it touches the floor
        for x0, x1, a, b in ((-15.6, -5.0, (1.68, 1.47), (1.5, 1.4)), (-5.0, HAMMER - 1.9, (1.5, 1.4), (1.2, 1.05))):
            c.loft(Line((x0, 0, 0), (x1, 0, 0)).stations(), lambda t, a=a, b=b: [(k * (a[0] + (b[0] - a[0]) * t), m * (a[1] + (b[1] - a[1]) * t)) for k, m in ((1, 0), (0.4, 1), (-0.4, 1), (-1, 0), (-0.4, -1), (0.4, -1))])
    return s, c


def hammer_handle():
    """Oval, thicker at its end, so it does not slip out of a hand."""
    s = Loose(grain=True)
    # x, half of its width along the head, half of its height
    knots = ((-16.0, 0.95, 0.75), (-15.92, 1.3, 1.08), (-15.6, 1.62, 1.4), (-15.0, 1.72, 1.48), (-13.5, 1.68, 1.46), (-11, 1.56, 1.42), (-7.5, 1.55, 1.42), (-3, 1.52, 1.4), (1.5, 1.38, 1.24), (6, 1.24, 1.06),
             (10.5, 1.2, 1.02), (11.6, 1.3, 1.1), (15.3, 1.22, 1.05), (15.65, 1.14, 0.97))
    with s.at(**HAMMER_LIES):
        s.skin([oval((x, 0, 0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), a, b, 20) for x, a, b in knots])
    return s


def bolt():
    """Along X, the head at +X. Head and nut are equally wide and lie on a flat side."""
    s, c, flat = Loose(), Hull(), 2.75
    with s.at(z=flat):
        s.hexagon(6.6, 9.0, flat, ends=(False, True)).hexagon(-7.3, -4.7, flat)
        with s.at(pitch=-90):
            s.lathe(0, 0, 0, [(1.3, -0.7), (1.42, -0.7), (1.5, -0.55), (1.5, 6.35), (1.62, 6.5), (2.5, 6.5), (2.5, 6.7)], 24, size=ALWAYS)
        s.thread(-9.0, -7.0, 1.5, 0.35, 0.19).thread(-5.0, -0.65, 1.5, 0.35, 0.19)
    with c.at(z=flat, pitch=-90):
        for z0, z1 in ((6.6, 9.0), (-7.3, -4.7)):
            c.tube(0, 0, (z0 + z1) / 2, flat / math.cos(math.pi / 6), z1 - z0, yaw=30)
        c.tube(0, 0, -1.2, 1.55, 15.6, yaw=30)
    return s, c


PIPE_LIES = tipped(-24.0, 1.5, 18.6, 2.2)


def pipe():
    """48 long along X, with a sleeve at +X that the next piece would go into. Open at both ends."""
    s, c = Loose(), Hull()
    with s.at(**PIPE_LIES):
        with s.at(pitch=-90):
            s.lathe(0, 0, 0, [(1.18, -23.9), (1.24, -24), (1.29, -24), (1.32, -23.9), (1.36, -21.8), (1.5, -21.65), (1.5, 18.55), (1.9, 18.5), (2.12, 18.55), (2.2, 18.7), (2.2, 19.35), (2.06, 19.55), (2.06, 22.95),
                              (2.2, 23.15), (2.2, 23.8), (2.12, 23.95), (1.9, 24), (1.66, 24), (1.52, 23.8), (1.5, 21.0), (1.18, 20.95), (1.18, -23.9)], 24, smooth=True, size=ALWAYS)
        s.thread(-23.95, -21.7, 1.5, 0.24, 0.13, bore=1.28)
    with c.at(**PIPE_LIES):
        with c.at(pitch=-90):
            rolls(c, 1.5, -24, 18.6)
            rolls(c, 2.2, 18.6, 24)
    return s, c


# --- Vessels -------------------------------------------------------------------------------------------

def mug():
    """9 high, the handle at +X is large enough for a fist in a glove."""
    s, c = Loose(), Hull()
    s.lathe(0, 0, 0, [(0, 0.32), (3.3, 0.32), (3.45, 0.04), (3.6, 0), (3.78, 0.06), (4.02, 0.4), (4.12, 1.0), (4.24, 5), (4.3, 8.45), (4.42, 8.55), (4.52, 8.75), (4.46, 8.94), (4.32, 9.0), (4.18, 8.92), (4.12, 8.7),
                      (4.08, 5), (3.96, 1.1), (3.75, 0.7), (3.3, 0.56), (0, 0.52)], 36, smooth=True, size=ALWAYS)
    # Its ends lie inside of the wall
    way = [(4.19, 0, 8.5), (4.6, 0, 8.5), *rounded([(5.2, 0, 8.5), (9.25, 0, 8.5), (9.25, 0, 0.72), (5.0, 0, 0.72)], 2.0, 6), (4.4, 0, 0.72), (3.8, 0, 0.72)]
    rings = []
    for i, p in enumerate(way):
        along = unit(sub(way[min(i + 1, len(way) - 1)], way[max(i - 1, 0)]))
        down = abs(along[2])                # flat and wider where it leaves the wall, round where the fingers are
        wide = 0.3 * smooth((5.2 - p[0]) / 0.9)
        rings.append(oval(p, (0.0, 1.0, 0.0), unit(cross(along, (0.0, 1.0, 0.0))), 0.80 - 0.10 * down + wide, 0.38 + 0.27 * down, 16))
    s.skin(rings)
    rolls(c, 4.4, 0, 9.0)
    c.span(4.0, 9.4, -0.75, 0.75, 8.12, 8.88).span(4.0, 9.4, -0.75, 0.75, 0.34, 1.1).span(8.6, 9.9, -0.7, 0.7, 1.1, 8.12)
    return s, c


KETTLE_GRIP = [(0, 9.6 * math.sin(math.radians(a)), 20.2 + 8.6 * math.cos(math.radians(a))) for a in range(-104, 105, 13)]


def kettle():
    """SM_Kettle once more, spout towards +X, but with an open spout and for the physics. 7 cm between the lid and the grip."""
    s, c = Loose(), Hull()
    s.lathe(0, 0, 0, [(0, 0.3), (9.2, 0.3), (9.4, 0), (10.0, 0), (10.9, 0.8), (11.3, 2.4), (11.2, 5), (10.6, 8.5), (9.4, 11.6), (7.6, 14.0), (6.9, 14.5), (6.9, 15.1), (6.3, 15.2), (6.2, 14.6)], 36, smooth=True, size=ALWAYS)
    s.lathe(0, 0, 14.6, [(6.6, 0), (6.6, 0.5), (6.1, 0.9), (4.2, 1.7), (1.6, 2.2), (0.8, 2.4), (0.7, 3.0), (1.3, 3.5), (1.6, 4.2), (1.2, 4.9), (0, 5.1)], 20, smooth=True, size=ALWAYS)
    line = smooth_path([(8.6, 0, 5.0), (12.6, 0, 6.6), (15.0, 0, 10.4), (16.6, 0, 14.0), (18.8, 0, 15.6)], 3)
    s.path(line, lambda t: 2.5 - 1.25 * t ** 0.7, 14, size=ALWAYS, closed=False)
    d = unit(sub(line[-1], line[-2]))
    with s.at(*line[-1], pitch=math.degrees(math.atan2(d[2], d[0])) - 90):
        s.lathe(0, 0, 0, [(1.1, -0.55), (1.36, -0.5), (1.46, -0.3), (1.46, 0.0), (1.36, 0.16), (1.16, 0.16), (1.02, 0.0), (0.98, -1.6), (0, -1.6)], 20, smooth=True, size=ALWAYS)
    for side in (-1, 1):
        s.box(0, side * 9.2, 14.2, 2.2, 0.8, 5.6, roll=side * 18, bevel=0.2, size=ALWAYS)
        s.tube(0, side * 9.85, 16.1, 0.5, 1.5, sides=10, roll=90 + side * 18, bevel=0.1)
    s.path([(0, -9.8, 16.1), *KETTLE_GRIP, (0, 9.8, 16.1)], 0.33, 8, size=ALWAYS)

    for turn in (0, 30):
        with c.at(yaw=turn):
            c.tube(0, 0, 4.2, 11.3, 8.4, end=10.7).tube(0, 0, 11.75, 10.7, 6.7, end=7.0)
    c.tube(0, 0, 17.4, 5.2, 4.6, end=1.8)
    for p, q, wide in (((9.4, 0, 5.4), (14.8, 0, 10.4), 4.0), ((14.6, 0, 10.0), (19.0, 0, 15.8), 2.8)):
        c.bar(p, q, wide, wide)
    for i, j in ((0, 3), (3, 6), (6, 10), (10, 13), (13, 16)):
        c.bar(KETTLE_GRIP[i], KETTLE_GRIP[j], *((2.2, 2.2) if i == 6 else (0.9, 0.9)))
    return s, c


def kettle_grip():
    return Loose(grain=True).path(KETTLE_GRIP[5:12], lambda t: 0.95 + 0.25 * math.sin(math.pi * t), 14, size=ALWAYS)


# The wire of the bucket from one ear up to the grip: across, height
BAIL = (12.85, 21.0), (12.85, 23.8), (12.1, 27.2), (10.3, 30.4), (7.9, 32.4), (5.9, 33.0), (4.6, 33.0)


def bucket():
    """24 high, 25 wide, its handle stands up."""
    s, c = Loose(), Hull()
    s.lathe(0, 0, 0, [(7.7, 0.75), (7.95, 0.7), (8.05, 0), (8.55, 0), (8.75, 1.2), (9.75, 8.2), (10.1, 8.45), (10.18, 9.05), (9.92, 9.4), (11.1, 18.5), (11.55, 22.7), (12.1, 22.85), (12.4, 23.3), (12.3, 23.8), (11.85, 24.0), (11.35, 23.7),
                      (10.8, 18.5), (8.35, 1.7), (0, 1.4)], 36, smooth=True, size=ALWAYS)
    s.lathe(0, 0, 0.75, [(0, 0), (7.7, 0)], 36, size=ALWAYS)
    for side in (-1, 1):                    # ears, riveted to the wall
        s.box(0, side * 11.55, 20.6, 4.2, 0.7, 3.6, roll=side * 6.1, bevel=0.2, size=ALWAYS)
        s.tube(0, side * 12.2, 21.0, 0.75, 1.8, sides=12, roll=90, bevel=0.12)
        for x in (-1.45, 1.45):
            s.tube(x, side * 11.85, 19.7, 0.32, 0.5, sides=8, roll=90, bevel=0.08)
    line = smooth_path([(0, a, z) for a, z in BAIL], 3)
    s.path([*line, *((0, -y, z) for _, y, z in reversed(line))], 0.27, 8, size=ALWAYS)

    # The wall out of twelve pieces, so that things can lie in it
    c.loft(axis(12).stations(0, 360, 12), [(7.7, 0), (8.6, 0), (12.4, 24), (11.3, 24)])
    c.tube(0, 0, 0.75, 8.2, 1.5)
    ends = [(0, *BAIL[0]), (0, *BAIL[2]), (0, 5.4, 33.0)]
    for side in (-1, 1):
        for p, q in zip(ends, ends[1:]):
            c.bar((0, side * p[1], p[2]), (0, side * q[1], q[2]), 0.8, 0.8)
    return s, c.tube(0, 0, 33.0, 1.45, 11.0, roll=90, yaw=0)


def bucket_grip():
    """Turned out of wood, a wire goes through it."""
    s = Loose(grain=True)
    knots = ((-5.5, 0.75), (-5.42, 0.98), (-5.15, 1.16), (-4.6, 1.24), (-4.45, 1.14), (-4.3, 1.14), (-4.1, 1.28), (-2.4, 1.38), (0, 1.4))
    knots += tuple((-y, r) for y, r in reversed(knots[:-1]))
    return s.skin([oval((0, y, 33.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), r, r, 20) for y, r in knots])


# --- What the small tower is built of --------------------------------------------------------------------

def tin(radius, high, lid=True):
    """A tin of something to eat: a rim above and below, grooves around it, one side of its lid is bent up where somebody has looked into it."""
    s, c = Loose(), Hull()
    line = [(0, 0.35), (radius - 0.5, 0.35), (radius - 0.35, 0.02), (radius - 0.05, 0), (radius, 0.25), (radius - 0.12, 0.55)]
    n = 3 if high > 9 else 2
    for i in range(n):
        z = high * (i + 1) / (n + 1)
        line += [(radius - 0.12, z - 0.5), (radius - 0.3, z), (radius - 0.12, z + 0.5)]
    line += [(radius - 0.12, high - 0.55), (radius, high - 0.25), (radius - 0.05, high), (radius - 0.35, high - 0.02), (radius - 0.5, high - 0.4)]
    line += [(radius * 0.72, high - 0.4), (radius * 0.68, high - 0.3), (0, high - 0.3)] if lid else [(radius - 0.55, 0.7), (0, 0.7)]
    s.lathe(0, 0, 0, line, 28, smooth=True, size=ALWAYS)
    rolls(c, radius, 0, high)
    return s, c


def tin_box():
    """13 x 9, 10 high, with a lid that reaches over it, a hinge behind and a catch in front."""
    s, c = Loose(), Hull()
    s.box(0, 0, 3.9, 12.6, 8.6, 7.8, bevel=0.5, size=ALWAYS).box(0, 0, 8.6, 13, 9, 2.8, bevel=0.6, size=ALWAYS)
    s.box(0, 4.5, 7.6, 1.8, 0.5, 2.6, bevel=0.15, size=6)
    for x in (-4, 4):
        s.tube(x, -4.55, 7.2, 0.35, 2.2, 8, pitch=90, size=5)
    c.span(-6.5, 6.5, -4.5, 4.5, 0, 10)
    return s, c


def battery():
    """26 x 14, 9 high without its poles: a case with ribs, a cover with six plugs, and two poles."""
    s, c = Loose(), Hull()
    s.box(0, 0, 3.7, 25.4, 13.4, 7.4, bevel=0.4, size=ALWAYS).box(0, 0, 8.1, 26, 14, 1.6, bevel=0.4, size=ALWAYS)
    for side in (-1, 1):
        for i in range(8):
            s.box(-10.5 + 3 * i, side * 6.8, 3.7, 0.8, 0.5, 6.2, bevel=0.12, size=6)
    for i in range(6):
        s.tube(-9 + 3.6 * i, 1.6, 9.2, 1.1, 0.8, 12, bevel=0.15, size=6)
    for side in (-1, 1):
        s.tube(side * 9.6, -4.2, 9.5, 1.0, 1.4, 12, bevel=0.15, size=8)
    c.span(-13, 13, -7, 7, 0, 9)
    return s, c


def sawn(size, seed, slant=0.0):
    """A piece of a wooden bar, cut by hand: its long edges were planed, its ends come from the saw. `slant`: how far one end is out of true. The body for the physics is exact, so it stands."""
    w, d, h = size
    r = random.Random(seed)
    s, c = Loose(grain=True), Hull()
    s.box(0, 0, h / 2, w - 0.02, d - 0.02, h, bevel=0.14 + 0.05 * r.random(), size=ALWAYS)
    c.span(-w / 2, w / 2, -d / 2, d / 2, 0, h)
    return s, c


def cut_plate(size, seed):
    """A floor: a piece of sheet, cut with shears and hammered flat. Its corners are off, two of them are cut away."""
    w, d, h = size
    r = random.Random(seed)
    s, c = Loose(), Hull()
    off = lambda: r.uniform(0.0, 0.35)
    a, b = w / 2, d / 2
    cut = r.uniform(1.0, 1.7)
    shape = [(-a + off(), -b + off()), (a - cut, -b + off()), (a - off(), -b + cut), (a - off(), b - off()), (-a + 0.7 * cut, b - off()), (-a + off(), b - 0.7 * cut)]
    s.loft(Line((0, 0, 0), (0, 0, h), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)).stations(), shape, bevel=0.1, size=ALWAYS)
    c.span(-a, a, -b, b, 0, h)
    return s, c


# --- Build ----------------------------------------------------------------------------------------------

metal, enamel, planks, rubble = (existing(n) for n in ('M_Metal', 'M_Enamel', 'M_Wood', 'M_Stone'))
meshes = {}


def add(name, shape, mat):
    """`lod_scale` 1: placed one by one, see static_mesh()."""
    shape, hull = shape if isinstance(shape, tuple) else (shape, None)
    meshes[name] = static_mesh(name, shape, mat, hull, lod_scale=1.0)


for stone_name in STONES:
    add(stone_name, stone(stone_name), rubble)
add('SM_Loose_Spanner', spanner(), metal)
add('SM_Loose_Hammer', hammer(), metal)
add('SM_Loose_Hammer_Handle', hammer_handle(), planks)
add('SM_Loose_Bolt', bolt(), metal)
add('SM_Loose_Pipe', pipe(), metal)
add('SM_Loose_Mug', mug(), enamel)
add('SM_Loose_Kettle', kettle(), enamel)
add('SM_Loose_Kettle_Grip', kettle_grip(), planks)
add('SM_Loose_Bucket', bucket(), metal)
add('SM_Loose_Bucket_Grip', bucket_grip(), planks)
add('SM_Loose_Tin', tin(5.2, 11), metal)
add('SM_Loose_Tin_Low', tin(5.2, 8), metal)
add('SM_Loose_Tin_Open', tin(4.2, 9, lid=False), metal)
add('SM_Loose_Tin_Box', tin_box(), metal)
add('SM_Loose_Battery', battery(), metal)
for number, (block_name, row) in enumerate(loose_lib.BLOCKS.items()):
    plate = '_Floor_' in block_name
    add(block_name, (cut_plate if plate else sawn)(row['size'], 40 + number), metal if plate else planks)


missing = [n for name, row in loose_lib.LOOSE.items() if name.startswith('SM_Loose_') for n in (name, *row['parts']) if n not in meshes] + [n for n in loose_lib.BLOCKS if n not in meshes]
if missing:
    raise RuntimeError(f'loose_lib.py knows {", ".join(missing)}, nobody builds it')

RESULT = report(meshes)
