"""The shapes of the far space once more, with the detail that makes a silhouette: lattices, corbels, buttresses, open floors, broken edges, cranes. Used by build_kit_deep.py
for the looks with `fine`. Same names, origins, sizes and directions as in build_kit_far.py, which has the plain ones. Units are cm.

They stand in mist, so the outline counts and not the relief. Everything is still thick: 320 is about 2 pixels in the headset for the closest tower, thinner parts would glitter.
A strut has 8 triangles and no ends, so its ends have to stick in something.
"""
import math
import random

import unreal

from kit_lib import QUERIES, Shape, append_buffers, cross, dot, sub, unit

TALL = 40000                            # of a segment of a tower, as in build_kit_far.py
CHORD, BRACE, ROPE = 460, 330, 270      # how thick the parts of a lattice are

# What a part is made of, for the material (vertex color B, see `Kind` in build_kit_far.py). HOUSE gets rows of small windows from the material. It needs flat sides, and it must not
# move, because the pattern belongs to the world. GLASS is a window with light behind it, LEAD a dark roof or a window without light, LIGHT a line of light
STONE, HOUSE, GLASS, GLASS_COLD, LEAD, LIGHT = range(6)
FACADE = 2600                           # a box at least this thick is a HOUSE


def mix(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def spun(x, y, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return x * c - y * s, x * s + y * c


class Far(Shape):
    """Every call adds one part, which gets one random shade, see `Part` in build_kit_far.py, and is made of the current `look`."""

    def __init__(self, relief=True, facades=True):
        super().__init__(relief=relief)
        self.since = {0: STONE}         # number of the first part -> what it and the ones after it are made of
        self.facades = facades          # off for everything that moves
        self.least = 0.0                # parts smaller than this are left out everywhere, in cm. 80 is 1.5 pixels in the headset at 640 m
        self.open = None                # (x, y, z) in cm -> 0 deep inside to 1 outside: how much light gets there

    @property
    def look(self):
        return self.since[max(self.since)]

    @look.setter
    def look(self, value):
        self.since[len(self.parts)] = value

    def box(self, x, y, z, sx, sy, sz, pitch=0.0, yaw=0.0, roll=0.0, size=None, bevel=0.0):
        old = self.look
        if self.facades and old == STONE and min(sx, sy, sz) >= FACADE and not pitch and not roll:
            self.look = HOUSE
        super().box(x, y, z, sx, sy, sz, pitch, yaw, roll, size, bevel)
        self.look = old
        return self

    def mesh(self, error=0.0, meters=False):
        """As in kit_lib.py, but the colors are: how much light gets there, random per part, what it is made of"""
        m = unreal.new_object(unreal.DynamicMesh)
        colors, look = [], STONE
        for i, (size, build) in enumerate(self.parts):
            look = self.since.get(i, look)
            if i == 0 or size >= max(error, self.least):
                build(m, error)
                part = random.Random(i).random()        # the same in every LOD
                for v in range(len(colors), QUERIES.get_vertex_count(m)):
                    q = QUERIES.get_vertex_position(m, v)[0] if self.open else None
                    colors.append(unreal.LinearColor(max(0.0, min(1.0, self.open(q.x, q.y, q.z))) if q else 1.0, part, look / 8, 1))
        unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(m, unreal.GeometryScript_List.convert_array_to_color_list(colors))
        return m

    def faces(self, polygons, size=1000.0):
        """`polygons`: (points, normal), flat and convex"""
        def build(m, error):
            vertices, normals, triangles = [], [], []
            for points, normal in polygons:
                first = len(vertices)
                vertices += points
                normals += [normal] * len(points)
                triangles += [(first, first + k, first + k + 1) for k in range(1, len(points) - 1)]
            append_buffers(m, vertices, normals, triangles)

        self.parts.append((size, build))
        return self

    def struts(self, rows, thick=BRACE):
        """`rows`: (from, to) or (from, to, thick). Square, open ends"""
        polygons = []
        for a, b, *own in rows:
            w = (own[0] if own else thick) / 2
            along = unit(sub(b, a))
            side = unit(cross((0.0, 0.0, 1.0) if abs(along[2]) < 0.95 else (1.0, 0.0, 0.0), along))
            up = cross(along, side)
            ring = [tuple(w * (i * side[k] + j * up[k]) for k in range(3)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for k, normal in enumerate((tuple(-c for c in up), side, up, tuple(-c for c in side))):
                p, q = ring[k], ring[(k + 1) % 4]
                polygons.append(([tuple(map(sum, zip(a, p))), tuple(map(sum, zip(a, q))), tuple(map(sum, zip(b, q))), tuple(map(sum, zip(b, p)))], normal))
        return self.faces(polygons, thick)

    def hexa(self, low, high, size=1000.0):
        """A solid between two faces with the same number of corners, for everything that is not a box."""
        points = low + high
        middle = tuple(sum(p[k] for p in points) / len(points) for k in range(3))
        polygons = []
        for corners in [low, high] + [[low[k], low[(k + 1) % len(low)], high[(k + 1) % len(low)], high[k]] for k in range(len(low))]:
            normal = unit(cross(sub(corners[1], corners[0]), sub(corners[2], corners[0])))
            out = sub(corners[0], middle)
            polygons.append((list(corners), normal if dot(normal, out) >= 0 else tuple(-c for c in normal)))
        return self.faces(polygons, size)

    def taper(self, x, y, z0, z1, below, above, yaw=0.0, shift=(0.0, 0.0)):
        """A box that gets wider or thinner: (along X, along Y) at z0 and at z1. `shift`: where its upper end is, compared to the lower one"""
        def ring(size, z, dx=0.0, dy=0.0):
            return [(x + u, y + v, z) for u, v in (spun(i * size[0] / 2 + dx, j * size[1] / 2 + dy, yaw) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)))]
        return self.hexa(ring(below, z0), ring(above, z1, *shift))

    def column(self, outline, z0, z1, x=0.0, y=0.0, yaw=0.0, grow=1.0, caps=True):
        """An outline from above, pulled up. `caps` only for convex ones"""
        low = [(x + u, y + v, z0) for u, v in (spun(*q, yaw) for q in outline)]
        high = [(x + u, y + v, z1) for u, v in (spun(q[0] * grow, q[1] * grow, yaw) for q in outline)]
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(low, low[1:] + low[:1]))
        polygons = []
        for k in range(len(low)):
            n = (k + 1) % len(low)
            normal = unit(cross(sub(low[n], low[k]), sub(high[k], low[k])))
            polygons.append(([low[k], low[n], high[n], high[k]], normal if area > 0 else tuple(-c for c in normal)))
        if caps:
            polygons += [(low, (0.0, 0.0, -1.0)), (high, (0.0, 0.0, 1.0))]
        return self.faces(polygons)

    def broken(self, x, y, z0, long, thick, tops, yaw=0.0):
        """A wall along X whose upper edge is a line through `tops`. A second time the same height makes a step."""
        n = len(tops) - 1
        at = [(-long / 2 + long * k / n) for k in range(n + 1)]

        def point(u, v, z):
            a, b = spun(u, v, yaw)
            return x + a, y + b, z

        front, along = (*spun(0, 1, yaw), 0.0), (*spun(1, 0, yaw), 0.0)
        polygons = []
        for k in range(n):
            a, b, h0, h1 = at[k], at[k + 1], tops[k], tops[k + 1]
            for side in (-1, 1):
                v = side * thick / 2
                polygons.append(([point(a, v, z0), point(b, v, z0), point(b, v, h1), point(a, v, h0)], tuple(side * c for c in front)))
            slope = unit((-(h1 - h0), 0.0, b - a))
            polygons.append(([point(a, -thick / 2, h0), point(b, -thick / 2, h1), point(b, thick / 2, h1), point(a, thick / 2, h0)],
                             (*spun(slope[0], 0, yaw), slope[2])))
        for k, side in ((0, -1), (n, 1)):
            polygons.append(([point(at[k], -thick / 2, z0), point(at[k], thick / 2, z0), point(at[k], thick / 2, tops[k]), point(at[k], -thick / 2, tops[k])], tuple(side * c for c in along)))
        return self.faces(polygons)

    def girder(self, a, b, c, d, n, chord=CHORD, brace=BRACE, ends=True):
        """A flat lattice: one chord from a to b, the other from c to d, `n` diagonals in between."""
        rows = [(a, b, chord), (c, d, chord)]
        for k in range(n):
            p, q = k / n, (k + 1) / n
            rows.append((mix(a, b, p), mix(c, d, q)) if k % 2 == 0 else (mix(c, d, p), mix(a, b, q)))
        if ends:
            rows += [(a, c), (b, d)]
        return self.struts(rows, brace)

    def mast(self, x, y, z0, z1, wide, top, n, yaw=0.0, legs=3, chord=CHORD, brace=BRACE):
        """A lattice tower with three or four legs, `wide` at the bottom and `top` at the top."""
        feet, heads = ([(x + reach * math.cos(math.radians(yaw + 360 * k / legs)), y + reach * math.sin(math.radians(yaw + 360 * k / legs)), z) for k in range(legs)]
                       for reach, z in ((wide / 2, z0), (top / 2, z1)))
        rows = [(a, b, chord) for a, b in zip(feet, heads)]
        for k in range(legs):
            i, j = k, (k + 1) % legs
            for m in range(n):
                p, q = (i, j) if (m + k) % 2 else (j, i)
                rows.append((mix(feet[p], heads[p], m / n), mix(feet[q], heads[q], (m + 1) / n)))
        return self.struts(rows, brace)

    def rope(self, a, b, sag, radius=ROPE / 2, n=6, sides=4):
        return self.path([(*mix(a, b, k / n)[:2], mix(a, b, k / n)[2] - 4 * sag * (k / n) * (1 - k / n)) for k in range(n + 1)], radius, sides)

    def rail(self, a, b, high, n):
        """What reads as a railing or a row of posts. Far too high for people, on purpose"""
        up = lambda p: (p[0], p[1], p[2] + high)
        return self.struts([(up(a), up(b), 380)] + [(mix(a, b, k / n), up(mix(a, b, k / n)), 340) for k in range(n + 1)])

    def console(self, a, out, reach, high, wide=None):
        """A bracket that carries something: from a point on a wall along the direction `out` (x, y)"""
        tip = (a[0] + out[0] * reach, a[1] + out[1] * reach, a[2])
        root = (a[0], a[1], a[2] - high)
        return self.struts([(a, tip, wide or CHORD), (root, tip), (mix(root, a, 0.35), mix(a, tip, 0.5))])

    def shelf(self, x, y, z, w, d, thick, r, yaw=0.0, rails=1):
        """A floor that sticks out: it leans out from below, and has an edge"""
        self.taper(x, y, z - 1.6 * thick, z, (0.72 * w, 0.72 * d), (0.96 * w, 0.96 * d), yaw)
        self.box(x, y, z + 0.2 * thick, w + 500, d + 500, 0.4 * thick + 60, yaw=yaw)
        for side in r.sample(range(4), rails):
            u, v = w / 2, d / 2
            a, b = (((u, -v), (u, v)), ((-u, v), (u, v)), ((-u, -v), (-u, v)), ((-u, -v), (u, -v)))[side]
            (ax, ay), (bx, by) = spun(*a, yaw), spun(*b, yaw)
            self.rail((x + ax, y + ay, z), (x + bx, y + by, z), 1500, r.choice((4, 5, 6)))
        return self


def octagon(w, d, cut=0.25):
    u, v, c = w / 2, d / 2, cut * min(w, d)
    return [(-u + c, -v), (u - c, -v), (u, -v + c), (u, v - c), (u - c, v), (-u + c, v), (-u, v - c), (-u, -v + c)]


# --- Towers ---------------------------------------------------------------------------------------------------------------------------

def trunk_split(seed):
    """240 x 240 x 400 m. Two slabs with a gap, and a lattice in the gap that light falls through. Buttresses, floors that lean out, a lift on the outside."""
    r = random.Random(seed)
    s = Far()
    s.column([(-1900, -9000), (-1900, 9600), (-3200, 10500), (-7600, 10500), (-7600, 9300), (-9300, 8400), (-9300, 3600), (-8200, 3100), (-8200, -900), (-9300, -1400), (-9300, -7800),
              (-7900, -9900), (-3000, -9900)], -450, TALL + 450, caps=False)
    s.column([(1200, 6900), (1200, -8700), (2400, -9700), (6100, -9700), (6100, -8500), (9400, -7300), (9400, -2300), (8200, -1700), (8200, 2600), (9400, 3200), (9400, 6600), (7800, 7900),
              (2600, 7900)], -650, TALL + 650, caps=False)
    s.box(-5300, 300, TALL + 200, 6000, 18000, 420).box(5000, -900, TALL + 400, 6400, 15000, 420)           # seen from above where a tower ends
    for y, flip in ((-7600, 0), (6200, 1)):             # between the slabs
        rows = []
        for k, z in enumerate(range(1500, 38000, 6100)):
            a, b = (-2300, y, z), (1700, y, z + 5000)
            rows += [(a, b) if (k + flip) % 2 else ((a[0], y, b[2]), (b[0], y, a[2])), ((-2300, y, z + 5500), (1700, y, z + 5500), 520)]
        s.struts(rows, 380)
    for z, y, d, h in ((9800, -2500, 6500, 1700), (22600, 2100, 8800, 2900), (33900, -900, 5200, 1500)):
        s.taper(-300, y, z - h, z + h, (4600, d), (4600, 0.6 * d))
    for z, x, y, w, d in ((7300, -600, 500, 21500, 15500), (18200, -5200, 1500, 12500, 22500), (26400, 4600, -700, 14000, 20500), (36300, 300, -300, 19500, 21500)):
        s.shelf(x, y, z, w, d, r.uniform(1000, 1700), r, rails=1)
    for i in range(7):                                  # buttresses, thick at their foot
        side, tall, deep = i % 4, r.uniform(9000, 21000), r.uniform(2600, 4600)
        u, z = r.uniform(-6800, 6800), r.uniform(0, 18000)
        x, y = {0: (9000, u), 1: (u, 9000), 2: (-9000, u), 3: (u, -9000)}[side]
        s.taper(x, y, z, z + tall, (2 * deep, 1500), (900, 1100), yaw=90 * side)
        if i % 2:                                       # something hangs on its shoulder
            s.console((x, y, z + 0.8 * tall), spun(1, 0, 90 * side), 5200, 4200)
    s.girder((-11900, 1200, -300), (-11900, 1200, 40300), (-11900, 4600, -300), (-11900, 4600, 40300), 13, 520, 340, ends=False)          # the shaft of a lift
    s.struts([((-9000, y, z), (-11900, y, z)) for z in (3000, 15300, 27700, 37000) for y in (1200, 4600)])
    s.box(-11900, 2900, 20800, 2400, 3000, 3600)
    for i in range(13):
        side, deep, w, h = r.randrange(4), r.uniform(900, 3200), r.uniform(2000, 6000), r.uniform(1800, 7500)
        u, z = r.uniform(-7000, 7000), r.uniform(h / 2, TALL - h / 2)
        x, y = {0: (9200, u), 1: (u, 9200), 2: (-9200, u), 3: (u, -9200)}[side]
        if i % 3:
            s.box(x, y, z, 2 * deep if side % 2 == 0 else w, w if side % 2 == 0 else 2 * deep, h)
        else:                                           # with a roof that runs off
            s.taper(x, y, z - h / 2, z + h / 2, (2 * deep, w), (0.9 * deep, w), yaw=90 * side)
    for x, y, radius in ((10700, 7000, 1100), (1500, 9400, 850)):       # pipes that go somewhere
        z = r.uniform(24000, 31000)
        s.path([(x, y, -400), (x, y, z), (0.93 * x, 0.93 * y, z + 1800), (0.5 * x, 0.5 * y, z + 2600)], radius, 8)
    s.rope((-9000, -9400, 31000), (9200, -8800, 26500), 5200, 170, 7).rope((9800, -7000, 34500), (9800, 7600, 30200), 3600, 160, 6)
    return s


def trunk_bundle(seed):
    """220 x 220 x 400 m. Huge pipes with flanges around a core, rings with galleries, a pipe that winds around all of it."""
    r = random.Random(seed)
    s = Far().column(octagon(8600, 8600), -750, TALL + 750)
    for i in range(6):
        a, radius = math.tau * (i + r.uniform(-0.18, 0.18)) / 6, r.uniform(2500, 4300)
        profile, z = [(radius, -500)], r.uniform(3000, 9000)
        while z < TALL - 4000:                          # flanges, and now and then it gets thinner
            wide, next_radius = radius + r.uniform(500, 900), radius * r.choice((1.0, 0.86, 1.12))
            profile += [(radius, z), (wide, z + 500), (wide, z + r.uniform(1300, 2300)), (next_radius, z + 2900)]
            radius, z = min(next_radius, 4600), z + r.uniform(17000, 24000)
        profile.append((radius, TALL + 500))
        s.lathe(6600 * math.cos(a), 6600 * math.sin(a), 0, profile, 8)
    s.column(octagon(16500, 15500), TALL - 260, TALL + 120)
    for z, w, high in ((7200, 21500, 2500), (32300, 20000, 2000)):          # galleries
        s.column(octagon(0.78 * w, 0.78 * w), z - high, z, grow=1.26).column(octagon(w, w), z, z + 700)
        ring = [(*q, z + 600) for q in octagon(0.96 * w, 0.96 * w)]
        for a, b in list(zip(ring, ring[1:] + ring[:1]))[::8]:
            s.rail(a, b, 1500, 4)
    s.column(octagon(17500, 17000, 0.32), 18600, 19700, yaw=11)
    s.path([(11300 * math.cos(0.55 * k), 11300 * math.sin(0.55 * k), 9000 + 1640 * k) for k in range(13)], 560, 4)       # it winds up from one ring to the next
    for i in range(3):          # branches that leave the bundle
        a, z, out = math.tau * i / 3 + r.uniform(-0.4, 0.4), r.uniform(9000, 24000), r.uniform(11800, 12800)
        c, k = math.cos(a), math.sin(a)
        s.path([(7000 * c, 7000 * k, z - 6000), (out * c, out * k, z - 4200), (out * c, out * k, z + 9000), (7000 * c, 7000 * k, z + 12500)], r.uniform(900, 1400), 6)
        s.lathe(out * c, out * k, z, [(1300, 0), (2000, 300), (2000, 1300), (1300, 1600)], 6)
        s.struts([((8000 * c, 8000 * k, z + 4000 * j), (out * c, out * k, z + 4000 * j + 900), 420) for j in (0, 1)])
    s.mast(-9600, -7600, -300, 30500, 3000, 3000, 6, yaw=30)
    s.struts([((-9600, -7600, z), (-6000, -4800, z), 420) for z in (6000, 17000, 29000)])
    s.taper(-9600, -7600, 30200, 32600, (4200, 4200), (2400, 2400))
    for i in range(10):
        a, w, h = r.uniform(0, math.tau), r.uniform(2200, 5600), r.uniform(2000, 8000)
        x, y, z, d = 9000 * math.cos(a), 9000 * math.sin(a), r.uniform(0, TALL - h), r.uniform(2000, 4600)
        if i % 5 == 0:
            s.shelf(1.08 * x, 1.08 * y, z + h, w + 1500, d + 2500, 800, r, yaw=math.degrees(a), rails=1)
        s.taper(x, y, z, z + h, (w, d), (w * r.uniform(0.6, 1.0), d * r.uniform(0.7, 1.0)), yaw=math.degrees(a))
    s.rope((9600, 5200, 33000), (-3500, 10300, 30500), 6000, 170, 7)
    return s


def trunk_grown(seed):
    """About 250 x 250 x 400 m. Piled up without a plan: walls that lean, floors that stand open on pillars, edges that broke off."""
    r = random.Random(seed)
    s = Far().column(octagon(9500, 8300, 0.2), -550, TALL + 550, 600, -400)
    z, k = -600.0, 0
    while z < TALL - 1500:
        h, kind = r.uniform(4200, 9500), ('taper', 'open', 'eight', 'taper', 'broken')[k % 5]
        x, y, w, d, yaw = r.uniform(-3200, 3200), r.uniform(-3200, 3200), r.uniform(11500, 20500), r.uniform(11500, 20500), r.choice((0, 0, r.uniform(-14, 14)))
        if kind == 'taper':
            grow = r.choice((0.78, 0.86, 1.14))
            s.taper(x, y, z, z + h, (w, d), (min(w * grow, 21000), min(d * grow, 21000)), yaw)
        elif kind == 'eight':
            s.column(octagon(w, d, r.uniform(0.14, 0.3)), z, z + h, x, y, yaw)
        elif kind == 'open':                            # one sees the mist through it, between two floors
            h = r.uniform(5200, 7000)
            s.box(x, y, z + 450, w + 1200, d + 1200, 900, yaw=yaw).box(x, y, z + h - 300, w + 700, d + 700, 1100, yaw=yaw)
            rows = []
            for i in (-1, -0.33, 0.33, 1):
                for j in (-1, 1):
                    (px, py), (qx, qy) = spun(0.46 * i * w, 0.46 * j * d, yaw), spun(0.46 * j * w, 0.46 * i * d, yaw)
                    rows.append(((x + px, y + py, z), (x + px, y + py, z + h)))
                    if abs(i) < 1:
                        rows.append(((x + qx, y + qy, z), (x + qx, y + qy, z + h)))
            s.struts(rows, 780)
        else:
            s.taper(x, y, z, z + 0.55 * h, (0.86 * w, 0.86 * d), (0.8 * w, 0.8 * d), yaw)
            for side in (-1, 1):                        # what is left of its walls
                tops = [z + h * r.uniform(0.35, 1.0) for _ in range(7)]
                tops[3] = tops[2]
                u, v = spun(0, side * 0.45 * d, yaw)
                s.broken(x + u, y + v, z, w, 1300, tops, yaw)
        z += h * r.uniform(0.86, 0.97)
        k += 1
    for i in range(15):
        a, w, h, d, reach = r.uniform(0, math.tau), r.uniform(1800, 5600), r.uniform(1500, 9000), r.uniform(1800, 5200), r.uniform(7500, 10200)
        x, y, z = reach * math.cos(a), reach * math.sin(a), r.uniform(0, TALL - h)
        if i % 2:
            s.box(x, y, z + h / 2, w, d, h)
        else:
            s.taper(x, y, z, z + h, (0.5 * w, 0.6 * d), (1.2 * w, 1.1 * d), yaw=90 * r.randrange(4))
    for i in range(3):                                  # slanted supports, open ones
        a, tall, low = math.tau * i / 3 + r.uniform(-0.4, 0.4), r.uniform(14000, 21000), r.uniform(1000, 17000)
        c, k = math.cos(a), math.sin(a)
        foot, head, over = (13200 * c, 13200 * k, low), (7600 * c, 7600 * k, low + tall), (-1300 * k, 1300 * c, 0)
        s.girder(tuple(map(sum, zip(foot, over))), tuple(map(sum, zip(head, over))), sub(foot, over), sub(head, over), 6, 620, 400)
        s.taper(0.9 * foot[0], 0.9 * foot[1], low - 1700, low + 300, (3500, 2600), (7200, 4600), math.degrees(a))
    x, y = 9900, -6200                                  # a crane that nobody took down
    s.struts([((x, y, 25500), (x, y, 36000), 900), ((x, y, 35200), (x + 6200, y - 5200, 36200), 620), ((x, y, 35200), (x - 2600, y + 2200, 35000), 700), ((x, y, 38200), (x + 5200, y - 4400, 36100), 300),
              ((x, y, 35000), (x, y, 38400), 520), ((x, y, 38200), (x - 2500, y + 2100, 35100), 300), ((x + 5600, y - 4700, 36000), (x + 5600, y - 4700, 27500), 300)])
    s.box(x + 5600, y - 4700, 27000, 1300, 1300, 1700).box(x - 2500, y + 2100, 34300, 1700, 1700, 2000).box(x - 1500, y + 1000, 25000, 5200, 5200, 1400)
    s.rope((8800, 7900, 30000), (-8200, 8700, 27000), 5600, 170, 7)
    return s


# --- What grows on towers and layers -----------------------------------------------------------------------------------------------

def mass(seed):
    """About 260 m wide and 320 m tall, around the origin. Dense in the middle, open and torn outside, with parts that hang down."""
    r = random.Random(seed)
    s = Far().column(octagon(11000, 10000, 0.22), -7500, 7500)
    for i in range(17):
        a, reach, size = r.uniform(0, math.tau), r.uniform(2500, 9500), r.uniform(0.35, 1.0)
        x, y, z = reach * math.cos(a), reach * math.sin(a), r.uniform(-9500, 8500) * (1.25 - reach / 14000)
        w, d, h, yaw = r.uniform(5000, 11000) * size, r.uniform(5000, 11000) * size, r.uniform(3000, 13000) * size, r.choice((0, 0, r.uniform(-20, 20)))
        if i % 4 == 0:
            s.column(octagon(w, d, r.uniform(0.12, 0.3)), z - h / 2, z + h / 2, x, y, yaw)
        elif i % 4 == 3:
            s.box(x, y, z, w, d, h, yaw=yaw)
        else:                                           # hangs or stands
            thin = r.uniform(0.45, 0.85)
            below, above = ((w * thin, d * thin), (w, d)) if i % 2 else ((w, d), (w * thin, d * thin))
            s.taper(x, y, z - h / 2, z + h / 2, below, above, yaw)
    for i in range(3):                                  # walls that broke off, up
        a, long = r.uniform(0, 360), r.uniform(7000, 13000)
        x, y = spun(r.uniform(3000, 7500), 0, a)
        s.broken(x, y, 2000, long, 1100, [r.uniform(7000, 14500) for _ in range(5)], a + 90 + r.uniform(-20, 20))
    for i in range(4):                                  # and what sticks out: arms with something on them
        a, z = 90 * i + r.uniform(-30, 30), r.uniform(-6000, 7000)
        c, k = spun(1, 0, a)
        reach, high = r.uniform(5200, 8500), r.uniform(2800, 5000)
        s.console((6800 * c, 6800 * k, z), (c, k), reach, high, 640)
        if i % 2:
            tip = (6800 + 0.92 * reach) * c, (6800 + 0.92 * reach) * k
            low = z - r.uniform(5000, 12000)
            s.struts([((*tip, z), (*tip, low))], 420)
            s.taper(*tip, low - 1700, low, (1900, 1900), (1100, 1100), a)
        else:
            s.box((6800 + 0.8 * reach) * c, (6800 + 0.8 * reach) * k, z + 900, 3400, 4600, 1500, yaw=a)
    for i in range(5):                                  # long and thin, down
        a, reach, tall, w = r.uniform(0, math.tau), r.uniform(1000, 9000), r.uniform(6000, 16000), r.uniform(1100, 2500)
        s.taper(reach * math.cos(a), reach * math.sin(a), -5000 - tall, -5000, (0.55 * w, 0.55 * w), (w, w))
    x, y = 5600, -4400
    s.mast(x, y, 5000, 16500, 3000, 900, 3, chord=560, brace=420)
    s.struts([((x, y, 16000), (x, y, 20500), 420), ((x, y, 15800), (-4500, 3500, 6500), 330)])
    for i in range(2):
        a, out = r.uniform(0, math.tau), r.uniform(6500, 9000)
        c, k = math.cos(a), math.sin(a)
        s.path([(5000 * c, 5000 * k, 9500), (out * c, out * k, 6500), (out * c, out * k, -9000), (0.7 * out * c, 0.7 * out * k, -14500)], r.uniform(900, 1400), 7)
    s.rope((9000, 3000, 4500), (-7000, 8000, 2500), 6500, 280, 6, 3)
    return s


def hanging(seed):
    """Hangs 800 m down from the origin. Shafts of different length, thinner towards the lower end, tied together, with rings, open cages and ropes."""
    r = random.Random(seed)
    s = Far().taper(0, 0, -44000, 2000, (4200, 3600), (9000, 7800))
    for i in range(9):
        a = math.tau * i / 9 + r.uniform(-0.3, 0.3)
        reach, w = r.uniform(4500, 9500), r.uniform(2400, 6000)
        tall = r.uniform(18000, 66000) * (1.15 - reach / 16000)
        x, y, d, yaw = reach * math.cos(a), reach * math.sin(a), w * r.uniform(0.6, 1.3), r.choice((0, 0, 30))
        knee = 2000 - tall * r.uniform(0.45, 0.7)
        s.box(x, y, (2000 + knee) / 2, w, d, 2000 - knee, yaw=yaw).taper(x, y, 2000 - tall, knee + 50, (0.3 * w, 0.3 * d), (0.82 * w, 0.82 * d), yaw)
        if i % 3 == 0:                                  # and a lattice below it, down to a weight
            end = 2000 - tall - r.uniform(7000, 12000)
            s.girder((x - 700, y, 2100 - tall), (x - 700, y, end), (x + 700, y, 2100 - tall), (x + 700, y, end), 5, 420, 330)
            s.taper(x, y, end - 2200, end, (1500, 1500), (3000, 3000))
    for i in range(4):          # the lower end
        x, y, tall, w = r.uniform(-3200, 3200), r.uniform(-2800, 2800), r.uniform(14000, 38000), r.uniform(1000, 2400)
        s.taper(x, y, -42000 - tall, -40000, (0.4 * w, 0.4 * w), (w, w))
    for i in range(6):          # collars
        z = -r.uniform(4000, 50000)
        w = 17000 * (1.0 + z / 80000)
        s.column(octagon(w * r.uniform(0.8, 1.1), w * r.uniform(0.8, 1.1)), z, z + r.uniform(900, 2200), r.uniform(-1200, 1200), r.uniform(-1200, 1200))
    for i in range(3):
        a, tall = r.uniform(0, math.tau), r.uniform(30000, 78000)
        s.tube(6000 * math.cos(a), 6000 * math.sin(a), 1000 - tall / 2, r.uniform(800, 1300), tall, 8)
    s.rope((8000, 0, -14000), (-6500, 5200, -22000), 9000, 220, 7).rope((-7600, -3000, -9000), (4800, -7000, -19000), 8000, 220, 7)
    return s


# --- Layers ---------------------------------------------------------------------------------------------------------------------

def layer_body(r, uneven):
    """1000 x 1000 x 450 m with its ragged side at z = 0 and the body above. As in build_kit_far.py, only the pieces along its sides lean and are torn"""
    s = Far().box(0, 0, 24000, 92000, 91000, 40000)
    for x in range(4):
        for y in range(4):
            low = r.uniform(-uneven, uneven)
            out = 1.0 + (0.05 * r.random() if x in (0, 3) or y in (0, 3) else 0.0)
            s.box((x - 1.5) * 25000 * out, (y - 1.5) * 25000 * out, (low + 8500) / 2, r.uniform(25500, 31000), r.uniform(25500, 31000), 8500 - low)
    for z, thick, grow in ((7200, 2500, 6000), (13000, 1400, 11000), (19800, 4300, 3500), (27500, 1700, 10000), (35500, 5200, 4000)):
        s.box(r.uniform(-1500, 1500), r.uniform(-1500, 1500), z, 97000 + r.uniform(0.3, 1) * grow, 97000 + r.uniform(0.3, 1) * grow, thick)
    for i in range(8):
        side, u, w, z = i % 4, r.uniform(-44000, 44000), r.uniform(9000, 30000), r.uniform(4000, 40000)
        depth, tall = r.uniform(5000, 13000), r.uniform(2500, 9000)
        x, y = {0: (47000, u), 1: (u, 47000), 2: (-47000, u), 3: (u, -47000)}[side]
        s.taper(x, y, z - tall / 2, z + tall / 2, (2 * depth * r.uniform(0.3, 1.0), w * r.uniform(0.6, 1.0)), (2 * depth * r.uniform(0.6, 1.0), w), yaw=90 * side)
    for i in range(2):          # beams that once went on
        side, u, z = 2 * i + r.randrange(2), r.uniform(-38000, 38000), r.uniform(9000, 30000)
        (x, y), (ox, oy), (px, py) = spun(46000, u, 90 * side), spun(1, 0, 90 * side), spun(0, 1, 90 * side)
        reach, half = r.uniform(9000, 17000), 1500
        a, b = (x, y, z), (x + ox * reach, y + oy * reach, z - r.uniform(0, 2500))
        s.girder(a, b, (a[0], a[1], z + 4200), (b[0] - 0.2 * ox * reach, b[1] - 0.2 * oy * reach, b[2] + 4000), 5, 1100, 800, ends=False)
    return s


def ceiling(seed):
    """A piece of a layer seen from below: girders that are open, pipes on hangers, blocks that taper, ropes in long bows, a few hooks."""
    r = random.Random(seed)
    s = layer_body(r, 3800)
    for i, y in enumerate((-31000, 4000, 36000)):
        x0, y, low, long = r.uniform(-3000, 3000), y + r.uniform(-4000, 4000), -r.uniform(7000, 10000), r.uniform(88000, 99000)
        if i:
            s.box(x0, y, low / 2, long, r.uniform(2600, 5200), -low + 2000)
        else:
            s.girder((x0 - long / 2, y, 500), (x0 + long / 2, y, 500), (x0 - long / 2 + 3000, y, low), (x0 + long / 2 - 3000, y, low), 10, 1500, 1000, ends=False)
    s.box(r.uniform(-15000, 15000), r.uniform(-15000, 15000), -r.uniform(3000, 5000), r.uniform(60000, 85000), r.uniform(3000, 4500), r.uniform(5000, 9000), yaw=r.uniform(20, 70))
    for i in range(2):
        x, z, radius = r.uniform(-38000, 38000), -r.uniform(5500, 8500), r.uniform(1400, 2400)
        s.tube(x, 0, z, radius, 98000, 8, roll=90)
        s.struts([((x, y, z), (x, y, 3000), 900) for y in (-40000, 0, 40000)])
    for i in range(6):
        w, d, tall = r.uniform(14000, 30000), r.uniform(11000, 26000), r.uniform(5000, 11000)
        s.taper(r.uniform(-36000, 36000), r.uniform(-36000, 36000), -tall, 3000, (w * r.uniform(0.5, 0.8), d * r.uniform(0.5, 0.8)), (w, d), yaw=r.choice((0, 0, r.uniform(-30, 30))))
    for i in range(5):
        w, tall, x, y = r.uniform(3500, 7500), r.uniform(14000, 30000), r.uniform(-40000, 40000), r.uniform(-40000, 40000)
        if i < 3:
            s.taper(x, y, -tall, -0.45 * tall, (0.35 * w, 0.35 * w), (0.8 * w, 0.8 * w)).box(x, y, -0.21 * tall, w, w * r.uniform(0.7, 1.4), 0.5 * tall + 2000)
        else:                   # a hook on its ropes
            s.struts([((x - 900, y, 1000), (x - 900, y, -tall), 700), ((x + 900, y, 1000), (x + 900, y, -tall), 700)])
            s.box(x, y, -tall - 900, 4200, 2400, 2600).struts([((x, y, -tall - 2000), (x, y, -tall - 5200)), ((x, y, -tall - 5000), (x + 2300, y, -tall - 6300)), ((x + 2300, y, -tall - 6500), (x + 2900, y, -tall - 3900))], 1000)
    a, b = ((r.uniform(-42000, 42000), side * r.uniform(20000, 42000), -1000) for side in (-1, 1))
    return s.rope(a, b, r.uniform(9000, 17000), 520, 6, 3)


def ground(seed):
    """A piece of a layer seen from above, so it is placed upside down: terraces with torn edges, walls that broke off, pipes on trestles, pylons with ropes between them."""
    r = random.Random(seed)
    s = layer_body(r, 1700)
    for i in range(8):          # terraces and plates, some tilted
        x, y, w, d, h = r.uniform(-33000, 33000), r.uniform(-33000, 33000), r.uniform(18000, 48000), r.uniform(14000, 34000), r.uniform(2500, 5500)
        yaw = r.choice((0, 90, r.uniform(-40, 40)))
        if i % 3 == 2:
            s.box(x, y, -r.uniform(1500, 5000), w, d, h, yaw=yaw, pitch=r.uniform(3, 11))
        else:                   # with slopes, one side further out
            s.taper(x, y, -h - r.uniform(0, 2000), 1500, (w * r.uniform(0.6, 0.85), d * r.uniform(0.6, 0.85)), (w, d), yaw, (r.uniform(-2000, 2000), r.uniform(-2000, 2000)))
    for i in range(3):          # walls that broke off. `broken` goes up, so it is turned over
        x, y, yaw, long = r.uniform(-34000, 34000), r.uniform(-36000, 36000), r.choice((0, 90, r.uniform(-60, 60))), r.uniform(18000, 46000)
        tops, step = [], r.uniform(5000, 9000)
        for k in range(7):
            step = min(max(step + r.uniform(-4200, 4200), 1200), 14500)
            tops.append(step if k % 3 else tops[-1] if tops else step)
        s.broken(x, y, 1500, long, r.uniform(1600, 2800), [-t for t in tops], yaw)
    for i in range(2):          # pipes on trestles
        y, z, radius = r.uniform(-40000, 40000), -r.uniform(6500, 9500), r.uniform(1500, 2600)
        s.tube(0, y, z, radius, 98500, 8, pitch=90)
        s.struts([((x, y + side * 3400, 1500), (x, y + side * 700, z)) for x in (-38000, -13000, 13000, 38000) for side in (-1, 1)], 1100)
    heads = []
    for i in range(2):          # pylons
        x, y, tall = -23000 + 44000 * i + r.uniform(-5000, 5000), r.uniform(-30000, 30000), r.uniform(13000, 21000)
        s.mast(x, y, 1500, -tall, 8500, 1900, 3, yaw=r.uniform(0, 90), chord=1150, brace=800)
        s.struts([((x - 4200, y, -tall + 1500), (x + 4200, y, -tall + 1500), 1000), ((x, y, -tall + 200), (x, y, -tall - 3800), 800)])
        heads.append((x, y, -tall + 1500))
    for (a, b) in zip(heads, heads[1:]):
        for side in (-3800, 3800):
            s.rope((a[0] + side, a[1], a[2]), (b[0] + side, b[1], b[2]), r.uniform(-6000, -3500), 460, 6, 3)
    for i in range(3):
        w, d, tall = r.uniform(4000, 11000), r.uniform(5000, 16000), r.uniform(7000, 14000)
        s.taper(r.uniform(-40000, 40000), r.uniform(-40000, 40000), -tall, 1000, (w * r.uniform(0.4, 0.9), d * r.uniform(0.5, 0.9)), (w, d), yaw=r.uniform(-25, 25))
    tall = r.uniform(17000, 24000)      # one that leans
    s.taper(r.uniform(-30000, 30000), r.uniform(-30000, 30000), -tall, 1500, (2600, 7000), (4600, 9800), r.uniform(0, 360), (r.uniform(4000, 9000), 0))
    return s


# --- Ways ------------------------------------------------------------------------------------------------------------------------------

def far_bridge(seed):
    """1000 m along +X, about 60 m wide: two lattices with a deck between them, deeper where it is carried. In one place it is broken, and it still holds."""
    r = random.Random(seed)
    s = Far().box(50000, 0, 0, 100800, 5200, 1100)
    n, gap = 12, 7
    deep = [-(5200 + 5200 * abs(2 * k / n - 1) ** 2.2) for k in range(n + 1)]
    for y in (-2500, 2500):
        rows = []
        for k in range(n):
            x0, x1 = 100000 * k / n, 100000 * (k + 1) / n
            rows.append(((x0, y, -300), (x1, y, -300), 700))
            if k == gap and y < 0:                      # what is left hangs down
                rows += [((x0, y, deep[k]), (x0 + 2600, y, deep[k] - 2600), 520), ((x1, y, -300), (x1 - 1500, y, -6900))]
                continue
            rows.append(((x0, y, deep[k]), (x1, y, deep[k + 1]), 620))
            rows += [((x0, y, -300), (x1, y, deep[k + 1])) if k < n / 2 else ((x0, y, deep[k]), (x1, y, -300)), ((x1, y, -300), (x1, y, deep[k + 1]))]
        s.struts(rows, 420)
    s.struts([((100000 * k / n, -2500, deep[k]), (100000 * k / n, 2500, deep[k])) for k in range(0, n + 1, 2) if k != gap], 420)
    s.tube(50000, 3700, -1500, 900, 99500, 8, pitch=90)
    s.rail((4000, -2500, 400), (40000, -2500, 400), 1700, 3)
    for i in range(5):                                  # what was built on it
        x, w, h = 9000 + 19000 * i + r.uniform(-4000, 4000), r.uniform(4500, 11000), r.uniform(2500, 5500)
        s.taper(x, r.uniform(-700, 700), 300, h, (w, r.uniform(5200, 8000)), (w * r.uniform(0.6, 0.95), r.uniform(3200, 5200)))
        if i % 2:
            s.struts([((x - 0.2 * w, 0, h - 300), (x - 0.2 * w, 0, h + 4600), 420), ((x + 0.25 * w, 900, h - 300), (x + 0.25 * w, 900, h + 2600), 900)])
        else:
            s.box(x + 0.1 * w, 0, -3300, 0.6 * w, 6400, 2600)
    for i in range(3):
        x, y, tall = r.uniform(8000, 92000), r.choice((-2300, 2300)), r.uniform(6000, 19000)
        s.struts([((x, y, -4000), (x, y, -8000 - tall), 480)]).taper(x, y, -9800 - tall, -7800 - tall, (1300, 1300), (2100, 2100))
    s.rope((62000, -2500, -5200), (78000, -2500, -5600), 6500, 250, 6, 3)
    return s


def frame(seed):
    """A skeleton of 200 x 200 x 200 m, origin at the bottom. Not finished: beams are missing, only a few fields are filled, and a crane still stands on it."""
    r = random.Random(seed)
    s = Far().box(-9000, -9000, 10000, 1500, 1500, 20500)
    rows = []
    for x in (-9000, 0, 9000):
        for y in (-9000, 0, 9000):
            if (x, y) != (-9000, -9000):
                rows.append(((x, y, 0), (x, y, r.choice((20300, 20300, 20300, 14500, 25500))), 1300))
    for z in (6200, 13000, 19700):
        for u in (-9000, 0, 9000):
            for along_x in (True, False):
                if r.random() < 0.2:
                    continue
                w = r.uniform(9000, 11200)
                rows.append(((-w, u, z), (w, u, z), 950) if along_x else ((u, -w, z + 120), (u, w, z + 120), 950))
    for x, y0, z0, turn in ((-9000, -9000, 6200, 0), (9000, 0, 13000, 0), (9000, -9000, 0, 0), (0, 0, 13000, 1), (-9000, 0, 0, 1), (9000, 9000, 6200, 1)):       # crossed ties
        for low, high in ((z0, z0 + 6800), (z0 + 6800, z0)):
            a, b = (x, y0, low), ((x, y0 + 9000, high) if not turn else (x + (9000 if x < 9000 else -9000), y0, high))
            rows.append((a, b, 480))
    s.struts(rows, 480)
    for i in range(4):
        x, y, z = r.choice((-4500, 4500)), r.choice((-4500, 4500)), r.choice((2800, 9600, 16300))
        s.box(x + r.uniform(-300, 300), y + r.uniform(-300, 300), z, r.uniform(6500, 9500), r.uniform(6500, 9500), r.uniform(4500, 7200))
    s.box(4500, -4500, 13800, 9800, 9800, 500).box(-4500, 4500, 7000, 9800, 9800, 500)
    s.broken(0, 9300, 0, 17000, 700, [4000, 5600, 5600, 2600, 3900, 1500, 1500], 0)
    s.mast(-4500, -4500, 13000, 33000, 2200, 2200, 6, yaw=45)
    s.girder((-11500, -4500, 32500), (9500, -4500, 32800), (-11500, -4500, 34300), (9500, -4500, 33500), 9, 480)
    s.struts([((-4500, -4500, 33000), (-4500, -4500, 38000), 520), ((-4500, -4500, 37700), (4500, -4500, 33700), 330), ((-4500, -4500, 37700), (-11000, -4500, 34200), 330), ((6500, -4500, 32600), (6500, -4500, 23000), 330)])
    s.box(-10800, -4500, 31600, 1900, 2200, 2600).box(6500, -4500, 22400, 2600, 1900, 1200)
    return s


# --- The machines that build -----------------------------------------------------------------------------------------------------------

def brick():
    """What a machine places: 80 x 80 x 50 m, origin at the middle of the bottom. Two floors on pillars with ties between them, and a core that steps back."""
    s = Far(facades=False).taper(0, 0, 60, 4900, (5900, 5700), (5100, 5000))
    s.box(0, 0, 430, 8000, 8000, 700).box(0, 0, 4560, 7700, 7600, 780)
    corners = [(-3500, -3450), (3500, -3450), (3500, 3450), (-3500, 3450)]
    rows = [((x, y, 100), (x, y, 4900), 980) for x, y in corners]
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        rows.append(((ax, ay, 700), (bx, by, 4300), 420))
    s.struts(rows)
    s.box(-1700, 0, 2700, 2300, 7300, 1300).box(700, -300, 2300, 7400, 2100, 1700)
    return s.box(3820, 900, 2600, 520, 2300, 1900)


def climber():
    """Rides on a post along Z, origin in its axis. 80 m wide, 130 m tall."""
    s = Far(facades=False).column(octagon(5600, 5300), 9400, 13600)
    for z, w, high, grow in ((700, 5200, 1500, 1.24), (6000, 4300, 1400, 1.0), (16300, 5400, 1300, 1.28)):
        s.column(octagon(w, 0.92 * w), z, z + high, grow=grow)
    s.box(0, 0, 17900, 7100, 6700, 650).box(0, 0, 2400, 6700, 6300, 420)
    legs = [(-2300, -2200), (2300, -2200), (2300, 2200), (-2300, 2200)]
    rows = [((x, y, 600), (x, y, 17800), 760) for x, y in legs]
    for k, ((ax, ay), (bx, by)) in enumerate(zip(legs, legs[1:] + legs[:1])):
        for z0, z1 in ((2500, 6200), (7300, 9600), (13400, 16600)):
            rows.append(((ax, ay, z0), (bx, by, z1), 400) if k % 2 else ((bx, by, z0), (ax, ay, z1), 400))
    s.struts(rows)
    s.box(-4300, 300, 12700, 4600, 3400, 3300)                          # the lamp shines out of its front
    for z, w, d in ((14700, 7300, 6900), (7000, 6200, 5800)):           # a walk around it with a railing, and a row of windows below
        for (ax, ay), (bx, by) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            s.rail((ax * w / 2, ay * d / 2, z), (bx * w / 2, by * d / 2, z), 900, 5)
    s.look = GLASS
    for x in (-1700, 0, 1700):
        s.box(x, 0, 11900, 900, 10700, 800)
    s.look = GLASS_COLD
    s.box(-4300, 300, 13100, 4700, 2300, 700).box(0, 0, 17300, 7200, 4600, 330)
    s.look = STONE
    s.struts([((2500, k * 2100, 17800), (900, k * 500, 23500), 330) for k in (-1, 1)] + [((-2500, k * 2100, 17800), (-300, k * 500, 23500), 330) for k in (-1, 1)])
    return s.taper(3900, -400, 13400, 15300, (2700, 3000), (1500, 2200))


def arm():
    """Origin where the machine holds the block: the middle of its bottom. A crane that reaches back along -X, with a lattice, a mast, stays, a cab and a weight."""
    s = Far(facades=False)
    n = 8
    low = [[(-25000 + 28200 * k / n, side * (1900 - 700 * k / n), 11800) for k in range(n + 1)] for side in (-1, 1)]
    top = [(-24200 + 27600 * k / n, 0, 17400 - 4000 * (k / n) ** 1.3) for k in range(n + 1)]
    rows = [(low[0][0], low[0][n], 560), (low[1][0], low[1][n], 560)] + [(top[k], top[k + 1], 600) for k in range(0, n, 1)]
    for k in range(n):
        for side in (0, 1):
            rows.append((low[side][k], top[k + 1]) if k % 2 else (top[k], low[side][k + 1]))
        if k % 2:
            rows.append((low[0][k], low[1][k + 1]))
    head = (-23200, 0, 26300)
    rows += [((-23900, side * 1700, 11800), head, 560) for side in (-1, 1)] + [((-28500, 0, 12600), head, 460), ((-23600, -950, 19000), (-23600, 950, 19000))]
    rows += [(head, top[4], 300), (head, top[7], 300), ((-25000, -1900, 11800), (-29000, -1700, 12100), 560), ((-25000, 1900, 11800), (-29000, 1700, 12100), 560)]
    s.struts(rows, 350)
    for x, h in ((-28600, 5200), (-27300, 4600)):                       # weights on the other side
        s.taper(x, 0, 12400 - 0.55 * h, 12400 + 0.4 * h, (1000, 4600), (1100, 5600))
    s.taper(-19800, 2500, 8900, 11700, (2000, 1700), (3000, 2500))      # the cab
    s.look = GLASS
    s.box(-19800, 2500, 10300, 2720, 1500, 700)
    s.look = GLASS_COLD
    for x in (-15000, -8000, -1500):                                    # lamps under the boom
        s.box(x, 0, 11450, 700, 700, 350)
    s.look = STONE
    s.rail((-24000, 1950, 12000), (-4000, 1450, 12000), 800, 9).rail((-24000, -1950, 12000), (-4000, -1450, 12000), 800, 9)
    s.box(-24300, 0, 12700, 3000, 3000, 2300)
    s.box(0, 0, 11300, 5200, 4600, 900)                                 # what runs along it, four ropes and the claw
    s.box(0, 0, 8300, 6000, 1100, 900).box(0, 0, 8310, 1100, 5700, 880)
    claw = [((x, y, 11200), (0.7 * x, 0.7 * y, 8400), 300) for x, y in ((-2000, -1800), (2000, -1800), (2000, 1800), (-2000, 1800))]
    for x, y in ((-2900, 0), (2900, 0), (0, -2750), (0, 2750)):
        claw += [((x, y, 8600), (1.42 * x, 1.42 * y, 6300), 620), ((1.42 * x, 1.42 * y, 6500), (1.3 * x, 1.3 * y, 3900), 520)]
    s.struts(claw)
    return s


SHAPES = {'Trunk_A': (trunk_split, 3), 'Trunk_B': (trunk_bundle, 5), 'Trunk_C': (trunk_grown, 8), 'Mass_A': (mass, 11), 'Mass_B': (mass, 12), 'Hanging': (hanging, 21),
          'Ceiling_A': (ceiling, 31), 'Ceiling_B': (ceiling, 32), 'Ground_A': (ground, 33), 'Ground_B': (ground, 34), 'Bridge': (far_bridge, 41), 'Frame': (frame, 42),
          'Brick': (brick,), 'Climber': (climber,), 'Arm': (arm,)}


def fine(name):
    """The shape for SM_<Look>_Far_<name>, or None if only the plain one exists."""
    build, *seed = SHAPES.get(name, (None,))
    return build(*seed) if build else None


def plain(shape):
    """A shape of build_kit_far.py with the vertex colors of this file. All of it is STONE"""
    s = Far()
    s.parts, s.boxes = shape.parts, shape.boxes
    return s
