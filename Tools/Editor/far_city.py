"""The town on the horizon of stage 5: slim towers with curved plans, sky bridges, terraces, landing decks, stepped crowns, masts, lines of light. It stands on the lower layer and hangs from the upper one.
Used by build_kit_deep.py (look 'Horizon', see LOOKS there) and build_kit_dawn.py. Same names, origins and sizes as the shapes they replace, so no place has to know about it.

Written in meters, the class turns them into cm. A shaft is a convex plan that is pulled up through a list of levels: at every level it can be wider, thinner, turned or shifted. The mist is worked
out per vertex, so no level is higher than 26 m. Its sides are HOUSE, so floors and windows come from the material. What makes the outline: setbacks, fins, decks, bridges, crowns, masts.
Everything stands on z = 0 of its frame and goes up. frame(flip=True) turns it upside down, for the part of the town that hangs.
"""
import math
import random

from far_gothic import Gothic
from far_shapes import GLASS, GLASS_COLD, HOUSE, LEAD, LIGHT, STONE, mix, spun
from kit_lib import cross, sub, unit

LEVEL = 26.0


# --- Plans: outlines from above, about 1 x 1, going around once -------------------------------------------------------------------

def cut(corner=0.2):
    """A square without its corners"""
    h, c = 0.5, 0.5 - corner
    return [(h, -c), (h, c), (c, h), (-c, h), (-h, c), (-h, -c), (-c, -h), (c, -h)]


def lens(n=5, thick=0.62):
    """Two arcs that meet in two sharp edges"""
    up = [(-0.5 + k / n, thick / 2 * math.sin(math.pi * k / n) ** 0.8) for k in range(n + 1)]
    return [(x, -y) for x, y in up[:-1]] + [(x, y) for x, y in reversed(up)][:-1]


def three(corner=0.16):
    """A triangle with blunt corners"""
    out = []
    for k in range(3):
        a = math.radians(120 * k)
        for side in (-1, 1):
            b = a + side * math.radians(60 * corner * 2)
            out.append((0.6 * math.cos(b), 0.6 * math.sin(b)))
    return out


def ring(n=12):
    return [(0.5 * math.cos(math.tau * k / n), 0.5 * math.sin(math.tau * k / n)) for k in range(n)]


PLANS = {'cut': cut(), 'round': cut(0.29), 'lens': lens(), 'three': three(), 'ring': ring(), 'six': ring(6), 'square': cut(0.06)}


class City(Gothic):
    def __init__(self, seed):
        super().__init__(seed)
        self.at = (0.0, 0.0, 0.0, 0.0, False)
        self.least = 90.0

    def frame(self, x=0.0, y=0.0, z=0.0, yaw=0.0, flip=False):
        """Everything after this is built there, with `flip` upside down: up becomes down"""
        self.at = (x, y, z, yaw, flip)
        return self

    def faces(self, polygons, size=1000.0):
        x, y, z, yaw, flip = self.at
        if self.at != (0.0, 0.0, 0.0, 0.0, False):
            c, s, k = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), -1.0 if flip else 1.0
            polygons = [([(100 * x + p[0] * c - p[1] * s, 100 * y + p[0] * s + p[1] * c, 100 * z + k * p[2]) for p in points], (n[0] * c - n[1] * s, n[0] * s + n[1] * c, k * n[2])) for points, n in polygons]
        return super().faces(polygons, size)

    # --- A shaft and what follows its outline ---

    def loft(self, plan, levels, look=HOUSE, size=None, caps=True):
        """`levels`: (z, width, depth, turn, dx, dy), from the bottom to the top"""
        rings = [self.outline(plan, q) for q in levels]
        rows, n = [], len(rings[0])
        for low, high in zip(rings, rings[1:]):
            mid = [sum(p[k] for p in low + high) / (2 * n) for k in range(3)]
            for k in range(n):
                a, b, c, d = low[k], low[(k + 1) % n], high[(k + 1) % n], high[k]
                rows.append(([a, b, c, d], self.out(a, b, d, mid)))
        if caps:
            rows += [(rings[0], (0.0, 0.0, -1.0)), (rings[-1], (0.0, 0.0, 1.0))]
        return self.solid(rows, size or min(levels[0][1], levels[0][2]), look)

    @staticmethod
    def outline(plan, level, more=0.0):
        z, w, d, turn, dx, dy = level
        return [(x + dx, y + dy, z) for x, y in (spun(p[0] * (w + 2 * more), p[1] * (d + 2 * more), turn) for p in PLANS[plan] if True)]

    @staticmethod
    def levels(z0, z1, shape, step=LEVEL):
        """`shape(t)`, t from 0 to 1: width, depth, turn, dx, dy"""
        n = max(1, math.ceil((z1 - z0) / step))
        return [(z0 + (z1 - z0) * k / n, *shape(k / n)) for k in range(n + 1)]

    def band(self, plan, level, high, more, look=STONE, size=None):
        """A ledge around a shaft"""
        z, *rest = level
        return self.loft(plan, [(z, rest[0] + 2 * more, rest[1] + 2 * more, *rest[2:]), (z + high, rest[0] + 2 * more, rest[1] + 2 * more, *rest[2:])], look, size or max(high, more), look != LIGHT)

    def edge(self, plan, levels, corner, wide=1.1, more=0.7, look=LIGHT):
        """A line up along one corner of a shaft, a fin when `more` is large"""
        rows = [self.outline(plan, q) for q in levels]
        lows = [r[corner % len(r)] for r in rows]
        mids = [(q[4], q[5]) for q in levels]
        faces = []
        for (p, m), (q, o) in zip(zip(lows, mids), zip(lows[1:], mids[1:])):
            e = unit((p[0] - m[0], p[1] - m[1], 0.0))
            t = (-e[1], e[0], 0.0)

            def at(v, side, out):
                return v[0] + t[0] * side * wide / 2 + e[0] * out, v[1] + t[1] * side * wide / 2 + e[1] * out, v[2]
            faces.append(([at(p, -1, more), at(p, 1, more), at(q, 1, more), at(q, -1, more)], e))
            for s in (-1, 1):
                faces.append(([at(p, s, more), at(p, s, -1.5), at(q, s, -1.5), at(q, s, more)], tuple(s * v for v in t)))
        return self.solid(faces, wide if look != LIGHT else 1.6, look)

    # --- Things on it ---

    def spike(self, x, y, z, tall, r=0.9, rings=1):
        """A mast with a light on it"""
        self.drum(x, y, z - 1, z + 0.55 * tall, r, 6, size=2 * r).drum(x, y, z + 0.5 * tall, z + tall, 0.55 * r, 6, size=1.4 * r)
        for k in range(rings):
            q = z + tall * (0.34 + 0.3 * k)
            self.drum(x, y, q, q + 0.8, 1.9 * r, 8, size=1.0)
        self.look, old = LIGHT, self.look
        self.bar(x, y, z + tall, z + tall + 2.2, 1.6, 1.6, 0, LIGHT, size=3)
        self.look = old
        return self

    def deck(self, x, y, z, yaw, reach, r):
        """A round landing deck on an arm, with a rim of light"""
        cx, cy = spun(reach, 0, yaw)
        self.drum(x + cx, y + cy, z - 1.4, z, 0.86 * r, 14, 0, top=r, size=3).drum(x + cx, y + cy, z, z + 0.9, r, 14, 0, size=2)
        self.drum(x + cx, y + cy, z + 0.25, z + 0.75, 1.012 * r, 14, 0, LIGHT, size=1.3, caps=False)
        ax, ay = spun(reach / 2, 0, yaw)
        self.bar(x + ax, y + ay, z - 2.6, z - 0.4, reach, 3.4, yaw, size=2.4)
        a, b = spun(0.95 * reach, 0, yaw), spun(0, 0, yaw)
        return self.flyer((x + a[0], y + a[1], z - 1.2), (x + b[0], y + b[1], z - 0.8 * reach), 2.0, -0.05, 3)

    def bridge(self, a, b, high=6.0, wide=6.5, truss=True):
        """A closed way with a row of windows from one point to another, what carries it below"""
        d = sub(b, a)
        flat = math.hypot(d[0], d[1])
        yaw, n = math.degrees(math.atan2(d[1], d[0])), max(1, math.ceil(flat / 40))
        side, along = spun(0, 1, yaw), spun(1, 0, yaw)

        def box(w, low, up, look, size, end=0.0):
            q = [[(p[0] + side[0] * s * w / 2, p[1] + side[1] * s * w / 2, p[2] + h) for s, h in ((-1, low), (1, low), (1, up), (-1, up))] for p in (mix(a, b, k / n) for k in range(n + 1))]
            rows = []
            for u, v in zip(q, q[1:]):
                for k, normal in enumerate(((0.0, 0.0, -1.0), (*side, 0.0), (0.0, 0.0, 1.0), (-side[0], -side[1], 0.0))):
                    rows.append(([u[k], u[(k + 1) % 4], v[(k + 1) % 4], v[k]], normal))
            self.solid(rows, size, look)
        box(wide, 0.0, high, STONE, high)
        box(wide + 0.5, 0.36 * high, 0.7 * high, GLASS if self.r.random() < 0.6 else GLASS_COLD, 2.0)
        box(wide + 1.6, high, high + 0.8, STONE, 1.2)
        if truss:
            m = max(2, round(flat / 15))
            low = [(p[0], p[1], p[2] - 0.05 * flat * math.sin(math.pi * k / m) - 3.0) for k, p in ((k, mix(a, b, k / m)) for k in range(m + 1))]
            rows = [(p, q, 1.3) for p, q in zip(low, low[1:])] + [(low[k], mix(a, b, (k + (1 if k % 2 else 0)) / m), 1.0) for k in range(m)] + [(low[k + 1], mix(a, b, (k + (1 if k % 2 else 0)) / m), 1.0) for k in range(m)]
            self.struts([(tuple(100 * v for v in p), tuple(100 * v for v in q), 100 * w) for p, q, w in rows])
        return self

    def garden(self, plan, level, more, thick=2.2):
        """A terrace that stands out all around, trees on it, a line of light under its edge"""
        self.band(plan, level, thick, more, size=3)
        if self.r.random() < 0.5:
            self.band(plan, (level[0] - 0.7, *level[1:]), 0.7, more - 1.0, LIGHT, size=1.4)
        edge = self.outline(plan, level, more - 2.6)
        for p, q in zip(edge, edge[1:] + edge[:1]):
            for k in range(max(1, round(math.dist(p, q) / 7))):
                if self.r.random() < 0.7:
                    u = mix(p, q, self.r.random())
                    self.tree(u[0], u[1], level[0] + thick, self.r.uniform(1.6, 2.9))
        return self

    def tree(self, x, y, z, r):
        """A round crown, or on a terrace a row of them would look like the pinnacles of a church"""
        yaw = self.r.uniform(0, 60)
        return self.drum(x, y, z - 0.2, z + 0.9 * r, 0.55 * r, 6, yaw, LEAD, 1.3 * r, r, False).drum(x, y, z + 0.9 * r, z + 1.7 * r, r, 6, yaw, LEAD, 1.3 * r, 0.45 * r)

    def pods(self, plan, levels, n):
        """Small boxes that were plugged into a side, in rows"""
        for _ in range(n):
            k = self.r.randrange(len(levels) - 1)
            z, w, d, turn, dx, dy = levels[k]
            edge = self.outline(plan, levels[k])
            i = self.r.randrange(len(edge))
            a, b = edge[i], edge[(i + 1) % len(edge)]
            if math.dist(a, b) < 9:
                continue
            m, yaw = mix(a, b, self.r.uniform(0.3, 0.7)), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) - 90
            wide, high, deep = min(0.45 * math.dist(a, b), self.r.uniform(6, 13)), self.r.uniform(7, 22), self.r.uniform(3, 6)
            u = spun(deep / 2 - 1, 0, yaw)
            self.bar(m[0] + u[0], m[1] + u[1], z + 1, z + 1 + high, deep, wide, yaw, HOUSE, size=5)
            if self.r.random() < 0.6:
                v = spun(deep - 0.9, 0, yaw)
                self.bar(m[0] + v[0], m[1] + v[1], z + 1 + 0.35 * high, z + 1 + 0.65 * high, 0.4, 0.8 * wide, yaw, GLASS if self.r.random() < 0.6 else GLASS_COLD, size=3)
        return self

    # --- A whole tower ---

    def tower(self, w, d, high, plan='cut', crown='steps', foot=0.0, turn=0.0, thin=0.72, lean=0.0, lines=1, gardens=1, pods=5, decks=1, parts=3, fins=True):
        """From -foot to `high`, in the frame. In `parts` pieces that each step back a little"""
        r = self.r
        cuts = [0.0] + sorted(r.uniform(0.25, 0.85) for _ in range(parts - 1)) + [1.0]
        tone = r.random()

        def shape(t, k):
            s = 1 - (1 - thin) * (0.55 * t + 0.45 * k / max(1, parts - 1) if parts > 1 else t)
            return w * s, d * s, turn * t, lean * t * t, 0.0
        whole = []
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
            z0, z1 = (-foot if k == 0 else a * high), b * high
            q = self.levels(z0, z1, lambda t: shape(a + (b - a) * t, k))
            self.loft(plan, q)
            whole += q
            top = q[-1]
            if k < parts - 1:
                kind = r.random()
                if kind < 0.35 + 0.3 * gardens:
                    self.garden(plan, top, r.uniform(2.6, 5.5))
                else:                                   # a dark floor that stands back, with light in it
                    self.band(plan, (top[0] - 6, *top[1:]), 1.2, 1.4, size=2).band(plan, (top[0] - 4.8, *top[1:]), 3.6, 0.25, GLASS_COLD if kind < 0.8 else GLASS, size=3).band(plan, (top[0] - 1.2, *top[1:]), 1.4, 1.8, size=2)
            if fins:
                n = len(PLANS[plan])
                for c in range(0, n, 1 if n < 9 else 3):
                    if r.random() < 0.55:
                        i, j = sorted((r.randrange(len(q)), r.randrange(len(q))))
                        if j > i:
                            self.edge(plan, q[i:j + 1], c, r.uniform(1.4, 2.4), r.uniform(1.6, 3.6), STONE)
            for c in range(lines):                      # the same corners in every piece, so the line goes on
                n = len(PLANS[plan])
                self.edge(plan, q, round(n * (c + 0.5 * tone) / lines), 1.1, 0.9 if fins else 0.5)
        self.pods(plan, whole, pods)
        for _ in range(decks):
            q = r.choice(whole[len(whole) // 3:])
            self.deck(q[4], q[5], q[0], r.uniform(0, 360), 0.5 * max(w, d) + r.uniform(9, 14), r.uniform(7, 11))
        self.crown(plan, whole[-1], crown)
        return whole

    def crown(self, plan, level, kind):
        z, w, d, turn, dx, dy = level
        r, m = self.r, min(w, d)
        if kind == 'steps':
            for k, s in enumerate((0.78, 0.56, 0.32)):
                h = r.uniform(0.22, 0.42) * m
                self.loft(plan, self.levels(z, z + h, lambda t: (w * s, d * s, turn, dx, dy))).band(plan, (z + h - 1, w * s, d * s, turn, dx, dy), 1.4, 0.8, LIGHT if k == 0 else STONE, size=1.8)
                z += h
            self.spike(dx, dy, z, r.uniform(0.5, 1.5) * m, 0.022 * m + 0.4)
        elif kind == 'cut':                             # a roof that rises to one side, its edge is a line of light
            low, h = self.outline(plan, level), r.uniform(0.7, 1.3) * m
            c, s = math.cos(math.radians(turn + 30)), math.sin(math.radians(turn + 30))
            high = [(p[0], p[1], z + 1 + h * (0.5 + ((p[0] - dx) * c + (p[1] - dy) * s) / max(w, d))) for p in low]
            n, mid = len(low), (dx, dy, z)
            rows = [([low[k], low[(k + 1) % n], high[(k + 1) % n], high[k]], self.out(low[k], low[(k + 1) % n], high[k], mid)) for k in range(n)]
            up = unit(cross(sub(high[1], high[0]), sub(high[2], high[0])))
            self.solid(rows, m, HOUSE).solid([(high, up if up[2] > 0 else tuple(-v for v in up))], m, LEAD)
            self.struts([(tuple(100 * v for v in high[k]), tuple(100 * v for v in high[(k + 1) % n]), 130) for k in range(n)])
            tip = max(high, key=lambda p: p[2])
            self.spike(0.8 * tip[0] + 0.2 * dx, 0.8 * tip[1] + 0.2 * dy, tip[2] - 2, r.uniform(0.8, 1.4) * m, 0.8)
        elif kind == 'halo':                            # a ring on thin legs, light on its inside
            R, h, n = 0.52 * max(w, d), r.uniform(0.5, 0.8) * m, 16
            self.loft(plan, self.levels(z, z + 0.4 * h, lambda t: (0.7 * w, 0.7 * d, turn, dx, dy)))
            for k in range(6):
                a = math.tau * k / 6
                self.struts([(tuple(100 * v for v in (dx + 0.34 * w * math.cos(a), dy + 0.34 * d * math.sin(a), z)), tuple(100 * v for v in (dx + R * math.cos(a), dy + R * math.sin(a), z + h)), 120)])
            for q, zz, hh, look in ((R + 2.4, z + h, 4.2, STONE), (R + 2.7, z + h + 1.4, 1.2, LIGHT)):
                self.drum(dx, dy, zz, zz + hh, q, n, 0, look, size=2.4, caps=look == STONE)
            self.spike(dx, dy, z + 0.4 * h, 1.3 * m, 0.9)
        elif kind == 'horns':                           # two blades of different height
            for side, h in ((-1, r.uniform(0.9, 1.4) * m), (1, r.uniform(1.6, 2.4) * m)):
                u = spun(side * 0.33 * w, 0, turn)
                self.bar(dx + u[0], dy + u[1], z - 1, z + h, 0.16 * w, 0.7 * d, turn, HOUSE, size=5, top=(0.08 * w, 0.3 * d))
                v = spun(side * 0.42 * w, 0, turn)
                self.bar(dx + v[0], dy + v[1], z, z + 0.96 * h, 0.8, 1.2, turn, LIGHT, size=1.6)
            self.bar(dx, dy, z + 0.5 * m, z + 0.5 * m + 3, 0.6 * w, 0.4 * d, turn, size=3)
        else:                                           # needle
            self.loft(plan, self.levels(z, z + 1.1 * m, lambda t: (w * (0.8 - 0.66 * t), d * (0.8 - 0.66 * t), turn, dx, dy)))
            for k in range(3):
                q = 1.1 * m * (0.25 + 0.25 * k)
                self.band(plan, (z + q, *(v * (0.8 - 0.66 * (0.25 + 0.25 * k)) for v in (w, d)), turn, dx, dy), 1.1, 1.5, LIGHT if k == 1 else STONE, size=1.7)
            self.spike(dx, dy, z + 1.1 * m, 1.2 * m, 0.9)
        return self


FOOT = 180.0            # so far the towers of `dawn` go down into the mist
KINDS = ('steps', 'cut', 'halo', 'horns', 'needle')


# --- Towers of `dawn`, 240 to 430 m, origin on the ground at the height of the roofs ------------------------------------------------------

def tower_a():
    s = City(5)
    s.tower(36, 31, 236, 'round', 'steps', FOOT, turn=38, thin=0.66, gardens=2, pods=7, decks=2, parts=4)
    return s


def tower_b():
    """Two lenses side by side with ways between them"""
    s = City(12)
    for side, high, crown in ((-1, 312, 'horns'), (1, 268, 'cut')):
        s.frame(side * 19, 0, 0, 90 + 8 * side)
        s.tower(42, 24, high, 'lens', crown, FOOT, thin=0.74, lines=1, gardens=1, pods=3, decks=1, parts=3)
    s.frame()
    for k, z in enumerate((36, 83, 129, 188, 232)):
        s.bridge((-13, (-9, 7, 1, -5, 4)[k], z), (13, (-6, 4, 3, -6, 5)[k], z + (0, 5, 0, -6, 0)[k]), 5.5, 7, truss=k % 2 == 0)
    s.band('round', (160, 66, 34, 0, 0, 0), 2.6, 0, size=3).band('round', (159, 63, 31, 0, 0, 0), 1.0, 0, LIGHT, size=1.4)
    for k in range(9):
        a = math.tau * k / 9
        s.tree(28 * math.cos(a), 13 * math.sin(a), 162.6, 2.4)
    return s


def tower_c():
    """The needle, with glass capsules on it like pearls. Three legs, and ropes into the mist"""
    s = City(23)
    s.loft('three', s.levels(-FOOT, 392, lambda t: (17 * (1 - 0.7 * t ** 0.7), 17 * (1 - 0.7 * t ** 0.7), 60 * t, 0, 0)))
    for k in range(3):
        s.edge('three', s.levels(-FOOT, 392, lambda t: (17 * (1 - 0.7 * t ** 0.7), 17 * (1 - 0.7 * t ** 0.7), 60 * t, 0, 0)), 2 * k, 0.9, 0.5)
    for z, r, h in ((62, 13, 9), (139, 19, 14), (228, 13, 9), (304, 16, 13), (352, 8, 7)):
        s.drum(0, 0, z - 0.7 * h, z, 0.34 * r, 16, 0, top=r, size=5).drum(0, 0, z, z + 0.32 * h, 1.02 * r, 16, 0, GLASS_COLD if z != 139 else GLASS, size=3)
        s.drum(0, 0, z + 0.32 * h, z + 0.5 * h, 1.12 * r, 16, 0, size=3).drum(0, 0, z + 0.5 * h, z + h, 0.9 * r, 16, 0, HOUSE, top=0.42 * r, size=5)
        for k in range(4):
            a = math.radians(90 * k + z)
            s.bar(1.04 * r * math.cos(a), 1.04 * r * math.sin(a), z + 0.5 * h, z + 1.2 * h, 0.7, 0.7, size=1.2)
    s.spike(0, 0, 392, 44, 1.1, 2)
    for k in range(3):
        t = math.radians(120 * k + 20)
        s.path([(100 * v * math.cos(t), 100 * v * math.sin(t), 100 * z) for v, z in ((5, 290), (46, 110), (90, -60), (115, -170))], 60, 6, size=120)
    return s


def tower_d():
    """A slab with a hole one can see the mist through, a garden on its lower edge"""
    s = City(41)
    for x, w, z0, z1 in ((0, 70, -FOOT, 132), (-27, 16, 130, 226), (26, 19, 130, 226), (0, 72, 224, 270)):
        q = s.levels(z0, z1, lambda t: (w, 19, 0, x, 0))
        s.loft('square', q)
        for c in (0, 4):
            s.edge('square', q, c, 1.1, 0.8)
        s.pods('square', q, 3 if w > 60 else 1)
    s.garden('square', (132, 70, 19, 0, 0, 0), 4)
    s.garden('square', (223, 70, 19, 0, 0, 0), 2.6)
    for x, top, low, w in ((-9, 224, 186, 9), (4, 224, 158, 13), (12, 224, 201, 6)):
        s.bar(x - 0.3 * w, 0, low, top, 0.9, 0.9, size=1).bar(x + 0.3 * w, 0, low, top, 0.9, 0.9, size=1)
        s.drum(x, 0, low - 9, low, 0.55 * w, 10, 0, HOUSE, size=5).drum(x, 0, low - 5.5, low - 3, 0.57 * w, 10, 0, GLASS, size=2.5).peak(x, 0, low - 9, low - 17, 0.5 * w, 10, 0, STONE, size=4)
    s.bridge((-20, 0, 172), (18, 0, 172), 5, 6)
    s.frame(-14, 0, 270)
    s.tower(27, 15, 46, 'cut', 'horns', 1, thin=0.8, lines=2, pods=1, decks=0, parts=2)
    s.frame()
    s.deck(24, 0, 271, 0, 6, 9)
    return s


def tower_e():
    """A stem that opens into a cup, five gardens deep: nothing of it is wide below and most of it is above"""
    s = City(52)
    q = s.levels(-FOOT, 150, lambda t: (19 + 6 * (2 * t - 1) ** 2, 19 + 6 * (2 * t - 1) ** 2, 40 * t, 0, 0))
    s.loft('six', q)
    for c in range(6):
        s.edge('six', q, c, 1.6 if c % 2 else 1.1, 2.4 if c % 2 else 1.0, STONE if c % 2 else LIGHT)
    z, turn = 146.0, 40.0
    for k, (w, h) in enumerate(((34, 14), (48, 17), (60, 15), (68, 19), (55, 15), (40, 18))):
        s.loft('six', [(z, 0.82 * w, 0.82 * w, turn, 0, 0), (z + 0.45 * h, w, w, turn, 0, 0), (z + h, w, w, turn, 0, 0)])
        s.garden('six', (z + h - 1.5, w, w, turn, 0, 0), 3.2)
        s.pods('six', [(z + 0.4 * h, w, w, turn, 0, 0), (z + h, w, w, turn, 0, 0)], 2)
        z, turn = z + h, turn + 9
    s.crown('six', (z, 34, 34, turn, 0, 0), 'halo')
    for k in range(6):
        t = math.radians(60 * k + 40)
        s.flyer((29 * math.cos(t), 29 * math.sin(t), 190), (9 * math.cos(t), 9 * math.sin(t), 128), 2.4, -0.12, 5)
    s.deck(0, 0, 205, 200, 44, 11)
    return s


def tower_f():
    """Six round ones that lean on each other, every one ends at another height"""
    s = City(63)
    for k, (x, y, w, top) in enumerate(((-9, -3, 17, 278), (6, -8, 14, 332), (8, 7, 15, 221), (-5, 10, 12, 301), (19, -1, 10, 174), (-20, 5, 9.5, 127))):
        s.frame(x, y, 0, 23 * k)
        s.tower(w, w, top, 'ring', KINDS[(k + 4) % 5], FOOT, thin=0.8, lines=1 if k in (0, 3) else 0, gardens=0, pods=0, decks=1 if k in (0, 3) else 0, parts=3, fins=False)
    s.frame()
    for z in (58, 116, 169, 214):
        s.band('round', (z, 46 - 0.06 * z, 32, 0, -1, 1), 3.2, 0, size=3).band('round', (z - 1, 44 - 0.06 * z, 30, 0, -1, 1), 1, 0, LIGHT, size=1.4)
    return s


def tower_g():
    """A frame with cabins plugged into it, more than half of its places are still free"""
    s = City(74)
    s.loft('square', s.levels(-FOOT, 262, lambda t: (11, 11, 0, 0, 0)))
    for z in range(-10, 250, 21):
        for x, y in ((-13, -13), (13, -13), (13, 13), (-13, 13)):
            s.bar(x, y, z, z + 21.2, 1.7, 1.7, size=1.7)
        s.bar(0, 0, z, z + 1.3, 27.5, 27.5, size=1.3)
        for side in range(4):
            a, b = spun(13, -13, 90 * side), spun(13, 13, 90 * side)
            s.struts([(tuple(100 * v for v in (*a, z)), tuple(100 * v for v in (*b, z + 21)), 105)])
            for k in (-1, 0, 1):
                if s.r.random() < 0.5 - 0.0009 * z:
                    x, y = spun(12.5 + s.r.uniform(0, 3), 8.2 * k, 90 * side)
                    s.bar(x, y, z + 1.6, z + 19, 9, 7.4, 90 * side, HOUSE, size=6)
                    x, y = spun(17.2 + s.r.uniform(0, 1), 8.2 * k, 90 * side)
                    if s.r.random() < 0.7:
                        s.bar(x, y, z + 8, z + 13, 0.7, 5.6, 90 * side, GLASS if s.r.random() < 0.6 else GLASS_COLD, size=4)
    s.crown('square', (261, 20, 20, 0, 0, 0), 'halo')
    s.bar(14, 0, 268, 270.4, 46, 2.4, 20, size=2.4).bar(-9, -8, 262, 268, 6, 5, 20, HOUSE, size=5)
    return s


def tower_h():
    """Terraces, each one smaller than the one below, a mountain with gardens"""
    s = City(85)
    z, turn = -FOOT, 0.0
    for k, (w, h) in enumerate(((112, 190), (100, 34), (86, 40), (70, 44), (55, 48), (41, 50), (28, 46))):
        q = s.levels(z, z + h, lambda t: (w * (1 - 0.05 * t), w * (1 - 0.05 * t), turn, 0, 0))
        s.loft('three' if k > 3 else 'cut', q)
        if k:
            s.pods('three' if k > 3 else 'cut', q, 4)
            s.garden('three' if k > 3 else 'cut', q[-1], 3.4)
            for c in range(2):
                s.edge('three' if k > 3 else 'cut', q, 3 * c + 1, 1.1, 1.0)
        z, turn = z + h, turn + 7
    s.crown('three', (z, 22, 22, turn, 0, 0), 'needle')
    s.deck(0, 0, 96, 250, 50, 12)
    return s


def tower_i():
    """A sail: flat, bent to one side, thin at its top"""
    s = City(96)
    shape = lambda t: (58 * (1 - 0.72 * t ** 2.2), 20 * (1 - 0.35 * t), 0, 26 * t ** 2.4, 0)
    q = s.levels(-FOOT, 336, shape)
    s.loft('lens', q)
    for c in (0, 5):
        s.edge('lens', q, c, 1.6, 2.2 if c else 1.2, STONE if c else LIGHT)
    for k in range(3, len(q) - 2, 3):
        s.band('lens', (q[k][0], *q[k][1:]), 1.6, 2.0, size=2).band('lens', (q[k][0] + 1.6, *q[k][1:]), 3.2, 0.3, GLASS if k % 2 else GLASS_COLD, size=3)
    s.pods('lens', q[5:], 6)
    s.crown('lens', q[-1], 'cut')
    s.deck(8, 0, 214, 90, 19, 9)
    return s


def tower_j():
    """A gate: two shafts with a building across them, something they pull up in the middle"""
    s = City(107)
    for x, high, crown in ((-37, 208, 'steps'), (35, 256, 'needle')):
        s.frame(x, 0, 0, 0)
        s.tower(18, 21, high, 'cut', crown, FOOT, thin=0.86, lines=2, gardens=1, pods=3, decks=1, parts=3)
    s.frame()
    q = [(156, 88, 15, 0, -1, 0), (161, 92, 19, 0, -1, 0), (188, 92, 19, 0, -1, 0)]
    s.loft('square', q)
    s.garden('square', (188, 92, 19, 0, -1, 0), 3).band('square', (155, 86, 13, 0, -1, 0), 1.0, 0, LIGHT, size=1.4)
    s.pods('square', q[1:], 6)
    s.bridge((-30, 0, 62), (28, 0, 66), 5.5, 6).bridge((-30, 3, 108), (28, 3, 104), 5, 6)
    for y in (-3, 3):
        s.bar(-3, y, 92, 157, 0.9, 0.9, size=1)
    s.drum(-3, 0, 76, 92, 9, 12, 0, HOUSE, size=8).drum(-3, 0, 82, 86, 9.2, 12, 0, GLASS_COLD, size=4).peak(-3, 0, 76, 66, 8, 12, 0, STONE, size=5)
    return s


def isle():
    """200 x 130 m, up to 70 m high: a quarter on a plate, the size of one that stands on the ground of `dawn`. Low towers on terraces, gardens, decks at its edge"""
    s = City(31)
    r, top = s.r, []
    for x, y, w, d, z0, z1 in ((0, 0, 200, 130, -FOOT, 0), (-34, 8, 122, 98, 0, 19), (-54, 14, 68, 68, 19, 41), (62, -26, 52, 56, 0, 15), (48, 33, 74, 46, 0, 27), (-63, 23, 33, 36, 41, 69)):
        q = s.levels(z0, z1, lambda t: (w, d, 0, x, y), 13)
        s.loft('cut' if w < 150 else 'square', q)
        for c in range(0, 8, 2):
            s.edge('cut' if w < 150 else 'square', q, c, 1.6, 1.8, STONE)
        s.garden('cut' if w < 150 else 'square', (z1 - 0.8, w, d, 0, x, y), 2.4, 1.9)
        s.pods('cut' if w < 150 else 'square', q, 9 if w > 150 else 4)
        top.append((x, y, w, d, z1 + 1))
    for i, (x, y, w, d, z) in enumerate(top):
        spots = [(-0.36, -0.36), (0.36, -0.36), (0.36, 0.34), (-0.36, 0.36), (0.02, -0.38), (0.02, 0.36)]
        r.shuffle(spots)
        for k, (u, v) in enumerate(spots[:5 if i == 0 else 3]):
            s.frame(x + u * w, y + v * d, z, r.choice((0, 20, 45, 90)))
            a = r.uniform(9, 15)
            s.tower(a, r.uniform(0.7, 1.1) * a, r.uniform(9, 26) * (1.3 if i else 1), r.choice(('cut', 'lens', 'six', 'round')), ('cut', 'steps', 'cut', 'horns', 'halo')[(k + i) % 5], 1, thin=0.76, lines=0, gardens=0, pods=1, decks=0, parts=2, fins=False)
    s.frame()
    for yaw, reach, z in ((8, 108, -6), (188, 107, -14), (262, 74, -4), (96, 73, -9)):
        s.deck(0, 0, z, yaw, reach, 11)
    return s


TOWERS = dict(zip('ABCDEFGHIJ', (tower_a, tower_b, tower_c, tower_d, tower_e, tower_f, tower_g, tower_h, tower_i, tower_j)))


# --- What hangs ----------------------------------------------------------------------------------------------------------------------------

def drop(seed, spots, long, detail=True):
    """A quarter that hangs from the next layer, towers with their crowns down. `spots` as in DROPS of build_kit_dawn.py: x and y in units of 60 m, how high its end is over the lowest one, how wide.
    Origin at the lowest end, `long` in m up into the haze"""
    s = City(seed)
    r, s.least = s.r, 90.0 if detail else 160.0
    tips = []
    for n, (x, y, low, wide) in enumerate(spots):
        x, y, low = 60 * x + r.uniform(-5, 5), 60 * y + r.uniform(-5, 5), low + 50.0
        w, d = 46 * wide * r.uniform(0.85, 1.1), 46 * wide * r.uniform(0.75, 1.1)
        high = min(430, long - low - 30) * r.uniform(0.75, 1.0)
        plan, yaw = r.choice(('cut', 'round', 'lens', 'three', 'six', 'cut')), r.uniform(0, 360)
        s.frame(x, y, low + high, yaw, True)
        s.tower(w, d, high, plan, KINDS[(n + seed) % 5], 0, turn=r.choice((0, 0, 25, -40)), thin=r.uniform(0.42, 0.66), lines=(1 if n % 2 == 0 else 0) if detail else 0, gardens=2 if detail else 1, pods=5 if detail else 2,
                decks=(2 if n % 3 == 0 else 1) if detail else 0, parts=4 if detail else 3, fins=detail)
        s.loft(plan, s.levels(low + high - long, 1, lambda t: (w * (1.35 - 0.34 * t), d * (1.35 - 0.34 * t), 0, 0, 0), 60))          # it goes on up from there
        tips.append((x, y, low, w))
    s.frame()
    near = [(p, q) for i, p in enumerate(tips) for q in tips[i + 1:] if math.dist(p[:2], q[:2]) < 150]
    r.shuffle(near)
    for p, q in near[:9 if detail else 3]:                      # ways between them
        z = max(p[2], q[2]) + r.uniform(60, 230)
        s.bridge((*p[:2], z), (*q[:2], z + r.uniform(-8, 8)), 6, 7, detail)
    return s


def hanging(seed, long=780):
    """Hangs that far down from the origin, in m: one long tower and eight around it"""
    s = City(seed)
    r, s.least, k_ = s.r, 160.0, long / 780
    s.frame(0, 0, 20, 0, True)
    s.tower(78, 66, 620 * k_, 'round', 'needle', 0, thin=0.4, lines=2, gardens=2, pods=9, decks=3, parts=5)
    ends = []
    for i in range(8):
        a, reach, w = math.tau * i / 8 + r.uniform(-0.25, 0.25), r.uniform(58, 98), r.uniform(26, 46)
        long = k_ * r.uniform(180, 560) * (1.2 - reach / 160)
        x, y = reach * math.cos(a), reach * math.sin(a)
        s.frame(x, y, 20, math.degrees(a), True)
        s.tower(w, 0.8 * w, long, r.choice(('cut', 'lens', 'three', 'six')), KINDS[i % 5], 0, thin=0.6, lines=0, gardens=1, pods=3, decks=1, parts=3)
        ends.append((x, y, -long))
    s.frame()
    for i in range(6):
        x, y, z = ends[i]
        q = -r.uniform(60, 0.8 * -z)
        s.bridge((x, y, q), (0.2 * x, 0.2 * y, q), 7, 8)
    for z in (-120, -290) if long < 1000 else (-120, -290, -510, -700):
        s.band('round', (z, 150 + 0.14 * z, 140 + 0.14 * z, 0, 0, 0), 5, 0, size=5).band('round', (z - 1.4, 146 + 0.14 * z, 136 + 0.14 * z, 0, 0, 0), 1.4, 0, LIGHT, size=2)
    return s


# --- Pieces of the great towers ------------------------------------------------------------------------------------------------------------

def trunk(seed, shafts, core, plan):
    """400 m of a tower without an end, about 220 m across, to be stacked: a core, shafts that stand around it, terraces between them, and towers of its own that grow on its shoulders and hang below"""
    s = City(seed)
    r, s.least = s.r, 170.0
    s.loft(plan, s.levels(-5, 405, lambda t: (core, core, 0, 0, 0)))
    for c in range(0, len(PLANS[plan]), 2):
        s.edge(plan, s.levels(0, 400, lambda t: (core, core, 0, 0, 0)), c, 2.0, 1.2)
    spots = []
    for i in range(shafts):
        a, reach, w = math.tau * i / shafts + r.uniform(-0.2, 0.2), 0.5 * core + r.uniform(8, 26), r.uniform(26, 48)
        x, y = reach * math.cos(a), reach * math.sin(a)
        kind = r.choice(('cut', 'round', 'six', 'three'))
        q = s.levels(-5, 405, lambda t: (w, w, 0, 0, 0))
        s.frame(x, y, 0, math.degrees(a))
        s.loft(kind, q)
        s.edge(kind, q[1:-1], 0, 1.8, 1.4)
        s.edge(kind, q[2:-4], 2, 3.4, 5.0, STONE)
        s.pods(kind, q, 7)
        spots.append((x, y, w, a))
    s.frame()
    for z, more in ((r.uniform(34, 70), 1.0), (r.uniform(120, 170), 1.12), (r.uniform(230, 280), 0.95), (r.uniform(330, 370), 1.06)):      # terraces around all of it
        w = (core + 92) * more
        s.band('round', (z, w, w, 11 * more, 0, 0), 5, 0, size=5)
        if more > 1.05:
            s.band('round', (z - 1.8, w - 3, w - 3, 11 * more, 0, 0), 1.8, 0, LIGHT, size=2)
        s.band('round', (z - 22, 0.8 * w, 0.8 * w, 11 * more, 0, 0), 22, 0, HOUSE, size=9)
        for k in range(9):
            a = math.tau * (k + r.uniform(-0.3, 0.3)) / 9
            t = r.uniform(0.40, 0.47) * w
            s.frame(t * math.cos(a), t * math.sin(a), z + 5, math.degrees(a))
            high = r.uniform(18, 74)
            s.tower(r.uniform(10, 20), r.uniform(10, 18), high, r.choice(('cut', 'lens', 'six')), KINDS[k % 5], 1, thin=0.7, lines=0, gardens=0, pods=1, decks=0, parts=2, fins=False)
            if k % 2:
                s.frame(t * math.cos(a), t * math.sin(a), z, math.degrees(a), True)
                s.tower(r.uniform(9, 16), r.uniform(9, 16), r.uniform(16, 60), 'cut', 'needle', 1, thin=0.5, lines=0, gardens=0, pods=0, decks=0, parts=2, fins=False)
        s.frame()
    for k in range(5):
        a, z = r.uniform(0, math.tau), r.uniform(40, 360)
        s.deck(0, 0, z, math.degrees(a), 0.5 * core + r.uniform(60, 82), r.uniform(12, 19))
    return s


def mass(seed):
    """About 240 m wide and 320 m tall around the origin: a quarter that grew on a tower, on two plates, with towers up and down"""
    s = City(seed)
    r, s.least = s.r, 170.0
    for z, w in ((-34, 168), (28, 128)):
        s.band('round', (z, w, 0.9 * w, 17, 0, 0), 6, 0, size=6).band('round', (z - 2, w - 4, 0.9 * w - 4, 17, 0, 0), 2, 0, LIGHT, size=2.4).band('cut', (z - 24, 0.72 * w, 0.66 * w, 17, 0, 0), 24, 0, HOUSE, size=12)
        for k in range(9):
            a, t = math.tau * (k + r.uniform(-0.3, 0.3)) / 9, r.uniform(0.22, 0.45) * w
            x, y = t * math.cos(a), 0.9 * t * math.sin(a)
            for flip in (False, True) if k % 2 else (False,):
                s.frame(x, y, z + (0 if flip else 6), r.uniform(0, 360), flip)
                w_ = r.uniform(14, 32)
                s.tower(w_, r.uniform(0.7, 1.0) * w_, r.uniform(45, 112) * (1.2 - t / w), r.choice(('cut', 'lens', 'three', 'six', 'round')), KINDS[r.randrange(5)], 1, thin=0.62, lines=0, gardens=1, pods=2, decks=k % 3 == 0, parts=3,
                        fins=False)
        s.frame()
    return s


def cell():
    """What the machines place, 80 x 80 x 50 m, origin at the middle of the bottom: four floors around a core, open on all sides, some of them already with glass. It gets stretched to all sizes and it
    moves, so nothing of it is a HOUSE"""
    s = City(4)
    for z in (0.3, 12.4, 24.6, 36.8, 48.0):
        s.loft('round', [(z, 79, 79, 0, 0, 0), (z + 1.7, 79, 79, 0, 0, 0)], STONE, 1.7)
    s.loft('cut', [(0.5, 34, 34, 0, 0, 0), (49.5, 34, 34, 0, 0, 0)], STONE)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        s.bar(35 * math.cos(a), 35 * math.sin(a), 0.4, 49.6, 3.4, 3.4, 22.5 + 45 * k, size=3.4)
    for z, w, look in ((14.1, 68, LEAD), (26.3, 62, GLASS_COLD), (38.5, 70, LEAD)):
        s.loft('round', [(z, w, w, 0, 0, 0), (z + 10.4, w, w, 0, 0, 0)], STONE if look == LEAD else LEAD, 10, False)
        s.loft('round', [(z + 5, w + 0.6, w + 0.6, 0, 0, 0), (z + 8.4, w + 0.6, w + 0.6, 0, 0, 0)], look, 3, False)
    return s


# For the look 'Horizon' in build_kit_deep.py, instead of the shapes of far_shapes.py with the same names
SHAPES = {'Trunk_A': (trunk, 3, 5, 92, 'round'), 'Trunk_B': (trunk, 5, 6, 78, 'six'), 'Trunk_C': (trunk, 8, 4, 104, 'cut'), 'Mass_A': (mass, 11), 'Mass_B': (mass, 12), 'Hanging': (hanging, 21), 'Brick': (cell,)}
