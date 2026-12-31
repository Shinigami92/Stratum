"""Far away things that look like cathedrals: towers, churches that hang from a layer upside down, bridges on pointed arches. Used by build_kit_deep.py, see LOOKS there.

Written in meters, the class turns them into cm. What makes the outline: spires with crockets, pinnacles on buttresses, gables, flying buttresses, galleries. What gives the size: tall
windows with light behind some of them, rows of small ones from the material (kind HOUSE), belts and corner piers.
Everything stands on z = 0 and goes up. To let it hang, place it with roll=180.
A part disappears in the distance once it is smaller than about 1.5 pixels, so every small one gets its true `size`.
"""
import math
import random

from far_shapes import GLASS, GLASS_COLD, HOUSE, LEAD, STONE, Far, spun
from kit_lib import cross, dot, sub, unit

M = 100.0


def pointed(w, h, steps=3, steep=1.0):
    """Outline of a pointed arch, convex, from the lower left corner on: (along, up)"""
    rise = min(0.866 * w * steep, 0.8 * h)
    low, r = h - rise, w
    right = [(w / 2 - r + r * math.cos(a), low + rise * math.sin(a) / math.sin(math.pi / 3)) for a in (math.pi / 3 * k / steps for k in range(steps))]
    return [(-w / 2, 0.0), (w / 2, 0.0)] + right + [(0.0, h)] + [(-x, z) for x, z in reversed(right)]


class Gothic(Far):
    """Lengths in meters. `yaw`: the direction out of a wall"""

    def __init__(self, seed):
        super().__init__()
        self.r = random.Random(seed)
        self.least = 80.0

    # --- Parts ---

    def solid(self, polygons, size, look=STONE):
        """`polygons`: (points in m, normal)"""
        old, self.look = self.look, look
        self.faces([([tuple(M * v for v in p) for p in points], normal) for points, normal in polygons], M * size)
        self.look = old
        return self

    def bar(self, x, y, z0, z1, w, d, yaw=0.0, look=STONE, size=None, top=None, caps=True):
        """An upright box, or a stump when `top` (w, d) is another size"""
        a, b = (w / 2, d / 2), ((top or (w, d))[0] / 2, (top or (w, d))[1] / 2)
        low, high = ([(x + u, y + v, z) for u, v in (spun(i * s[0], j * s[1], yaw) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)))] for s, z in ((a, z0), (b, z1)))
        rows = []
        for k in range(4):
            n = (k + 1) % 4
            rows.append(([low[k], low[n], high[n], high[k]], self.out(low[k], low[n], high[n] if b != (0, 0) else high[k], (x, y, (z0 + z1) / 2))))
        if caps:
            rows += [(low, (0.0, 0.0, -1.0)), (high, (0.0, 0.0, 1.0))]
        return self.solid(rows, size or min(w, d), look)

    @staticmethod
    def out(a, b, c, middle):
        n = unit(cross(sub(b, a), sub(c, a)))
        return n if dot(n, sub(a, middle)) >= 0 else tuple(-v for v in n)

    def peak(self, x, y, z0, z1, r, sides=8, yaw=22.5, look=LEAD, size=None):
        """A pyramid"""
        ring = [(x + r * math.cos(math.radians(yaw + 360 * k / sides)), y + r * math.sin(math.radians(yaw + 360 * k / sides)), z0) for k in range(sides)]
        tip = (x, y, z1)
        return self.solid([([ring[k], ring[(k + 1) % sides], tip], self.out(ring[k], ring[(k + 1) % sides], tip, (x, y, z0))) for k in range(sides)], size or 0.6 * r, look)

    def drum(self, x, y, z0, z1, r, sides=8, yaw=22.5, look=STONE, size=None, top=None, caps=True):
        """An octagon, `top`: its radius at the upper end"""
        rings = [[(x + q * math.cos(math.radians(yaw + 360 * k / sides)), y + q * math.sin(math.radians(yaw + 360 * k / sides)), z) for k in range(sides)] for q, z in ((r, z0), (top or r, z1))]
        rows = [([rings[0][k], rings[0][(k + 1) % sides], rings[1][(k + 1) % sides], rings[1][k]], self.out(rings[0][k], rings[0][(k + 1) % sides], rings[1][k], (x, y, (z0 + z1) / 2))) for k in range(sides)]
        if caps:
            rows += [(rings[0], (0.0, 0.0, -1.0)), (rings[1], (0.0, 0.0, 1.0))]
        return self.solid(rows, size or r, look)

    def spire(self, x, y, z, r, h, sides=8, crockets=0, sit=True):
        """A pointed roof with knobs along four of its edges, a tip, and small gables around its foot"""
        yaw = 22.5 if sides == 8 else 45
        self.peak(x, y, z, z + h, r, sides, yaw)
        for k in range(crockets):
            t = (k + 0.6) / (crockets + 0.8)
            q, s = r * (1 - t), max(0.7, 0.13 * r * (1 - 0.6 * t))
            for i in range(4):
                a = math.radians(yaw + 90 * i)
                self.peak(x + (q + 0.2 * s) * math.cos(a), y + (q + 0.2 * s) * math.sin(a), z + h * t - 0.4 * s, z + h * t + 1.5 * s, s, 4, math.degrees(a), size=1.2 * s)
        s = max(0.6, 0.12 * r)
        self.bar(x, y, z + 0.94 * h, z + 1.07 * h, 0.7 * s, 0.7 * s, 45, LEAD, size=0.7 * s).bar(x, y, z + 0.985 * h, z + 1.01 * h, 2.4 * s, 0.7 * s, 0, LEAD, size=0.7 * s)
        if sit:
            for i in range(4):
                self.lucarne(x, y, z + 0.02 * h, 90 * i, 0.93 * r * (math.cos(math.pi / 8) if sides == 8 else 0.7071), 0.62 * r, 0.24 * h)
        return self

    def lucarne(self, x, y, z, yaw, out, w, h):
        """A small gable with a window that stands in front of a spire"""
        ox, oy = spun(out - 0.35 * w, 0, yaw)
        self.bar(x + ox, y + oy, z, z + 0.62 * h, 0.9 * w, w, yaw, size=0.8 * w)
        self.gable(x, y, z + 0.6 * h, yaw, out + 0.12 * w, 1.15 * w, 0.62 * h, 0.9 * w, knobs=0)
        self.window(x, y, z + 0.06 * h, yaw, out + 0.1 * w, 0.42 * w, 0.62 * h, bars=0)
        return self

    def pinnacle(self, x, y, z, w, h, yaw=0.0, knobs=0):
        """A shaft with a pointed cap, for corners and buttresses"""
        self.bar(x, y, z, z + 0.42 * h, w, w, yaw, size=w)
        self.bar(x, y, z + 0.38 * h, z + 0.46 * h, 1.35 * w, 1.35 * w, yaw, size=0.8 * w)
        self.peak(x, y, z + 0.46 * h, z + h, 0.62 * w, 4, yaw + 45, size=0.7 * w)
        for k in range(knobs):
            t = (k + 0.7) / (knobs + 0.6)
            for i in range(4):
                a = math.radians(yaw + 45 + 90 * i)
                q = 0.62 * w * (1 - t)
                self.peak(x + q * math.cos(a), y + q * math.sin(a), z + (0.46 + 0.54 * t) * h - 0.1 * w, z + (0.46 + 0.54 * t) * h + 0.3 * w, 0.2 * w, 4, math.degrees(a), size=0.24 * w)
        return self

    def wall_frame(self, x, y, yaw, out, aside):
        """Origin on a wall, and its two directions"""
        (ox, oy), (ux, uy), (nx, ny) = spun(out, aside, yaw), spun(0, 1, yaw), spun(1, 0, yaw)
        return (x + ox, y + oy), (ux, uy), (nx, ny)

    def plate(self, x, y, z, yaw, out, points, deep, look=STONE, size=1.0, aside=0.0, sides=True):
        """A flat shape on a wall: `points` (along, up), convex. It stands `deep` out of the plane `out`"""
        (px, py), (ux, uy), (nx, ny) = self.wall_frame(x, y, yaw, out, aside)

        def at(a, b, d):
            return px + ux * a + nx * d, py + uy * a + ny * d, z + b
        rows = [([at(a, b, deep) for a, b in points], (nx, ny, 0.0))]
        if sides:
            area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(points, points[1:] + points[:1]))
            for p, q in zip(points, points[1:] + points[:1]):
                e = unit((q[1] - p[1], p[0] - q[0], 0.0)) if area > 0 else unit((p[1] - q[1], q[0] - p[0], 0.0))
                rows.append(([at(*p, deep), at(*q, deep), at(*q, 0.0), at(*p, 0.0)], (ux * e[0], uy * e[0], e[1])))
        return self.solid(rows, size, look)

    def hoop(self, x, y, z, yaw, out, outer, inner, deep, size=1.0, aside=0.0, look=STONE, back=0.0):
        """What is left between two outlines with the same number of points: the frame of a window, an open arch. The first edge, the sill, stays open"""
        (px, py), (ux, uy), (nx, ny) = self.wall_frame(x, y, yaw, out, aside)

        def at(p, d):
            return px + ux * p[0] + nx * d, py + uy * p[0] + ny * d, z + p[1]
        rows, n = [], len(outer)
        for k in range(1, n):
            a, b, c, d = outer[k], outer[(k + 1) % n], inner[(k + 1) % n], inner[k]
            rows.append(([at(a, deep), at(b, deep), at(c, deep), at(d, deep)], (nx, ny, 0.0)))
            if back:
                rows.append(([at(a, -back), at(b, -back), at(c, -back), at(d, -back)], (-nx, -ny, 0.0)))
            for p, q, s in ((a, b, 1), (d, c, -1)):
                e = unit((q[1] - p[1], p[0] - q[0], 0.0))
                rows.append(([at(p, deep), at(q, deep), at(q, -back), at(p, -back)], (s * ux * e[0], s * uy * e[0], s * e[1])))
        return self.solid(rows, size, look)

    def window(self, x, y, z, yaw, out, w, h, bars=None, aside=0.0, lit=None, frame=None):
        """A pointed window: glass, a frame that stands out, bars, and a circle in the point of large ones. `lit`: chance that there is light behind it"""
        f = frame or max(0.5, 0.13 * w)
        glass = (GLASS if self.r.random() < 0.9 else GLASS_COLD) if self.r.random() < (0.5 if lit is None else lit) else LEAD
        self.plate(x, y, z, yaw, out, pointed(w, h), 0.12 + 0.02 * w, glass, w, aside, sides=False)
        self.hoop(x, y, z, yaw, out, [(a * (1 + 2 * f / w), b * (1 + 1.1 * f / h)) for a, b in pointed(w, h)], pointed(w, h), 0.9 * f, 1.6 * f, aside)
        bars = bars if bars is not None else (3 if w > 9 else 1 if w > 3.5 else 0)
        t, low = max(0.35, 0.05 * w), h - 0.8 * w
        for k in range(bars):
            a = w * ((k + 1) / (bars + 1) - 0.5)
            top = low + (0.42 * w if abs(a) < 0.1 * w else 0.2 * w)
            self.plate(x, y, z, yaw, out, [(a - t / 2, 0.0), (a + t / 2, 0.0), (a + t / 2, top), (a - t / 2, top)], 0.5 * f, size=1.3 * t, aside=aside)
        if bars:
            for b in (0.36 * h, 0.66 * h) if h > 3 * w else (0.45 * h,):
                self.plate(x, y, z, yaw, out, [(-w / 2, b - t / 2), (w / 2, b - t / 2), (w / 2, b + t / 2), (-w / 2, b + t / 2)], 0.4 * f, size=1.3 * t, aside=aside)
        if bars > 1:
            r, n, c = 0.22 * w, 8, low + 0.36 * w
            ring = [[(q * math.cos(math.tau * k / n), c + q * math.sin(math.tau * k / n)) for k in range(n)] for q in (r, 0.7 * r)]
            (px, py), (ux, uy), (nx, ny) = self.wall_frame(x, y, yaw, out + 0.55 * f, aside)
            self.solid([([(px + ux * p[0], py + uy * p[0], z + p[1]) for p in (ring[0][k], ring[0][(k + 1) % n], ring[1][(k + 1) % n], ring[1][k])], (nx, ny, 0.0)) for k in range(n)], 0.3 * r)
        return self

    def gable(self, x, y, z, yaw, out, w, h, deep, knobs=0, aside=0.0, eye=False):
        """A steep triangle of stone, `deep` back from the plane `out`"""
        (px, py), (ux, uy), (nx, ny) = self.wall_frame(x, y, yaw, out, aside)

        def at(a, b, d):
            return px + ux * a + nx * d, py + uy * a + ny * d, z + b
        slope = unit((h, w / 2, 0.0))
        rows = [([at(-w / 2, 0, 0), at(w / 2, 0, 0), at(0, h, 0)], (nx, ny, 0.0)), ([at(-w / 2, 0, -deep), at(w / 2, 0, -deep), at(0, h, -deep)], (-nx, -ny, 0.0))]
        for s in (-1, 1):
            rows.append(([at(s * w / 2, 0, 0), at(0, h, 0), at(0, h, -deep), at(s * w / 2, 0, -deep)], (s * ux * slope[0], s * uy * slope[0], slope[1])))
        self.solid(rows, 0.5 * w)
        for k in range(knobs):
            t = (k + 0.5) / knobs
            for s in (-1, 1):
                q = at(s * w / 2 * (1 - t), h * t, -0.4)
                self.peak(q[0], q[1], q[2] - 0.2, q[2] + 0.12 * w, 0.055 * w, 4, yaw, size=0.07 * w)
        if knobs:
            q = at(0, h, -0.4)
            self.bar(q[0], q[1], q[2] - 0.3, q[2] + 0.22 * w, 0.05 * w, 0.05 * w, yaw, size=0.06 * w).bar(q[0], q[1], q[2] + 0.09 * w, q[2] + 0.13 * w, 0.05 * w, 0.17 * w, yaw, size=0.05 * w)
        if eye:                                         # a round window
            n, c, q = 8, 0.33 * h, 0.15 * w
            self.plate(x, y, z, yaw, out, [(q * math.cos(math.tau * k / n), c + q * math.sin(math.tau * k / n)) for k in range(n)], 0.15, GLASS if self.r.random() < 0.7 else LEAD, 1.6 * q, aside, sides=False)
        return self

    def pier(self, x, y, yaw, out, z0, z1, w, reach, steps=3, top=True, aside=0.0, knobs=0):
        """A buttress: every step stands less far out, with a slope on it. A pinnacle on top"""
        (px, py), (ux, uy), (nx, ny) = self.wall_frame(x, y, yaw, out, aside)
        z, tall = z0, z1 - z0

        def at(a, d, b):
            return px + ux * a + nx * d, py + uy * a + ny * d, b
        for k in range(steps):
            deep, last = reach * (1 - 0.27 * k), k == steps - 1
            low, high = z0 + tall * k / steps - (0.3 if k else 0), z0 + tall * (k + 1) / steps
            inner = reach * (1 - 0.27 * (k + 1)) if not last else deep
            half = w / 2 * (1 - 0.06 * k)
            shoulder = high - (deep - inner) * 1.7
            rows = [([at(-half, deep, low), at(half, deep, low), at(half, deep, shoulder), at(-half, deep, shoulder)], (nx, ny, 0.0))]
            if not last:
                s = unit((1.7, 1.0, 0.0))
                rows.append(([at(-half, deep, shoulder), at(half, deep, shoulder), at(half, inner, high), at(-half, inner, high)], (nx * s[0], ny * s[0], s[1])))
            for s in (-1, 1):
                rows.append(([at(s * half, 0, low), at(s * half, deep, low), at(s * half, deep, shoulder), at(s * half, inner, high), at(s * half, 0, high)], (s * ux, s * uy, 0.0)))
            rows.append(([at(-half, 0, high), at(half, 0, high), at(half, inner, high), at(-half, inner, high)], (0.0, 0.0, 1.0)))
            if k == 0:
                rows.append(([at(-half, 0, low), at(half, 0, low), at(half, deep, low), at(-half, deep, low)], (0.0, 0.0, -1.0)))
            self.solid(rows, 0.8 * w)
        if top:
            q = at(0, reach * (1 - 0.27 * (steps - 1)) - 0.5 * w, 0)
            self.pinnacle(q[0], q[1], z1 - 0.5, 0.86 * w, 5.2 * w, yaw, knobs)
        return self

    def flyer(self, a, b, thick, arch=0.35, n=4):
        """A flying buttress from the pier at `a` up to the wall at `b`: straight on top, an arc below"""
        side = unit(cross(sub(b, a), (0.0, 0.0, 1.0)))
        h = thick * 0.5
        length = math.dist(a, b)

        def at(t, low):
            z = a[2] + (b[2] - a[2]) * t - (thick * 1.2 + arch * length * (1 - math.sin(math.pi / 2 * min(1.0, 0.18 + t))) if low else 0.0)
            return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z
        rows = []
        for k in range(n):
            p, q, u, v = at(k / n, False), at((k + 1) / n, False), at((k + 1) / n, True), at(k / n, True)
            for s in (-1, 1):
                rows.append(([tuple(c + s * h * e for c, e in zip(c4, side)) for c4 in (p, q, u, v)], tuple(s * e for e in side)))
            for (c, d), up in (((p, q), 1), ((v, u), -1)):
                m = unit(cross(sub(d, c), side))
                m = m if m[2] * up > 0 else tuple(-e for e in m)
                rows.append(([tuple(i + s * h * e for i, e in zip(c4, side)) for c4, s in ((c, -1), (d, -1), (d, 1), (c, 1))], m))
        return self.solid(rows, thick)

    def belt(self, x, y, z, w, d, h=1.6, yaw=0.0):
        """A ledge around a tower"""
        return self.bar(x, y, z - 0.6 * h, z, w - 0.7 * h, d - 0.7 * h, yaw, size=0.7 * h, top=(w, d)).bar(x, y, z, z + 0.6 * h, w, d, yaw, size=0.7 * h)

    def parapet(self, a, b, z, n, h, thick=0.8):
        """Battlements with small points from a to b"""
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        long = math.dist(a, b)
        self.bar((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z, z + 0.45 * h, long, thick, yaw, size=0.5 * h)
        for k in range(n):
            t = (k + 0.5) / n
            self.bar(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z + 0.4 * h, z + h, 0.5 * long / n, 0.9 * thick, yaw, size=0.4 * h, top=(0.12 * long / n, 0.3 * thick))
        return self

    def arcade(self, a, b, z, h, n, deep, pier=0.24, lit=0.0):
        """Open pointed arches side by side from a to b, with something dark, or with light, behind them when `lit`"""
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) - 90
        long = math.dist(a, b) / n
        for k in range(n):
            t = (k + 0.5) / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            w = long * (1 - pier)
            inner = pointed(w, 0.9 * h, 2)
            outer = [(-long / 2, 0.0), (long / 2, 0.0), (long / 2, inner[2][1]), (long / 2, 0.97 * h), (0.0, h), (-long / 2, 0.97 * h), (-long / 2, inner[2][1])]
            self.hoop(x, y, z, yaw, 0.0, outer, inner, deep / 2, pier * long, back=deep / 2)
            if lit and self.r.random() < lit:
                self.plate(x, y, z, yaw, -0.8 * deep, inner, 0.0, GLASS, w, sides=False)
        return self

    # --- Pieces of a building ---

    def tier(self, x, y, z, w, h, rows=1, across=2, lit=0.5, yaw=0.0, corner=0.16, house=True, sides=(0, 90, 180, 270), belts=True, tall=0.78):
        """One storey of a square tower: a core with small windows, piers on its corners, tall windows between them"""
        self.bar(x, y, z, z + h, w, w, yaw, HOUSE if house else STONE, size=w)
        c = corner * w
        for i in range(4):
            u, v = spun((w / 2) * (1 if i in (0, 3) else -1), (w / 2) * (1 if i < 2 else -1), yaw)
            self.drum(x + u, y + v, z - 0.2, z + h + 0.2, 0.62 * c, 8, yaw + 22.5, size=c)
            self.drum(x + u, y + v, z + 0.48 * h, z + 0.5 * h + 0.12 * c, 0.75 * c, 8, yaw + 22.5, size=0.3 * c)
        room = w - 1.5 * c
        each = room / across
        for side in sides:
            for i in range(across):
                aside = each * (i - (across - 1) / 2)
                for k in range(rows):
                    q = h / rows
                    self.window(x, y, z + q * k + 0.5 * (1 - tall) * q, yaw + side, w / 2, 0.52 * each, tall * q, aside=aside, lit=lit)
                if i:
                    self.pier(x, y, yaw + side, w / 2 - 0.2, z, z + h, 0.12 * each, 0.16 * each, 1, top=False, aside=aside - each / 2)
        if belts:
            self.belt(x, y, z + h, w + 0.9 * c, w + 0.9 * c, max(1.2, 0.05 * w), yaw)
        return self

    def turret(self, x, y, z, w, h, cap, lit=0.4, tiers=2, crockets=3, foot=0.0):
        """A slender tower with a spire. `foot`: it hangs on a wall, so it ends in a point below"""
        r = w / 2
        if foot:
            self.drum(x, y, z - foot, z, 0.12 * r, 8, look=STONE, top=r, size=r)
        for k in range(tiers):
            q = r * (1 - 0.09 * k)
            z0, z1 = z + h * k / tiers, z + h * (k + 1) / tiers
            self.drum(x, y, z0 - 0.2, z1, q, 8, look=HOUSE)
            self.drum(x, y, z1 - 0.05 * h / tiers, z1 + 0.02 * h, 1.16 * q, 8, size=0.05 * h)
            for i in range(4):
                self.window(x, y, z0 + 0.16 * h / tiers, 90 * i, q * math.cos(math.pi / 8), 0.44 * q, 0.68 * h / tiers, bars=0, lit=lit)
        for i in range(4):
            a = math.radians(45 + 90 * i)
            self.pinnacle(x + 0.96 * r * math.cos(a), y + 0.96 * r * math.sin(a), z + 0.92 * h, 0.24 * w, 0.42 * cap, 45)
        return self.spire(x, y, z + 1.01 * h, 0.86 * r, cap, crockets=crockets)

    def nave(self, x, y, z, yaw, start, long, w, h, bays, lit=0.6, aisle=0.6, front=True, cap=1.0):
        """An arm of a church, away from (x, y) along `yaw`: high walls with windows, a steep roof, lower aisles, flying buttresses, and a front with one great window"""
        def at(u, v):
            a, b = spun(u, v, yaw)
            return x + a, y + b
        roof = 0.95 * w
        cx, cy = at(start + long / 2, 0)
        self.bar(cx, cy, z, z + h, long, w, yaw, HOUSE, size=w)
        self.bar(cx, cy, z + h, z + h + roof, long - 0.2, w + 1.0, yaw, LEAD, size=w, top=(long - 0.2, 0.6))
        n = max(3, round(long / 5))
        for k in range(n):                              # a crest along the ridge
            u = start + long * (k + 0.5) / n
            self.peak(*at(u, 0), z + h + roof - 0.4, z + h + roof + 2.4, 0.9, 4, yaw, size=1.1)
        low, out = 0.46 * h, aisle * w
        for side in (-1, 1):
            ax, ay = at(start + long / 2, side * (w / 2 + out / 2))
            self.bar(ax, ay, z, z + low, long - 0.4, out, yaw, HOUSE, size=out)
            edge = [(*at(start + 0.2, side * v), q) for v, q in ((w / 2 + out + 0.3, z + low), (w / 2, z + low + 0.55 * out))] + [(*at(start + long - 0.2, side * v), q) for v, q in ((w / 2, z + low + 0.55 * out), (w / 2 + out + 0.3, z + low))]
            slope = unit((0.55, 1.0, 0.0))
            s = spun(0, side, yaw)
            self.solid([(edge, (s[0] * slope[0], s[1] * slope[0], slope[1]))], out, LEAD)
            for k in range(bays + 1):
                u = start + long * k / bays
                if k < bays:
                    m = start + long * (k + 0.5) / bays
                    each = long / bays
                    self.window(*at(m, 0), z + low + 0.62 * out, yaw + 90 * side, w / 2, 0.55 * each, h - low - 0.72 * out, lit=lit)
                    self.window(*at(m, 0), z + 0.12 * low, yaw + 90 * side, w / 2 + out, 0.5 * each, 0.74 * low, lit=lit)
                    self.gable(*at(m, 0), z + h - 0.3, yaw + 90 * side, w / 2 + 0.5, 0.62 * each, 0.7 * each, 1.4, knobs=2)
                if k == 0:
                    continue
                self.pier(*at(u, 0), yaw + 90 * side, w / 2 + out - 0.4, z, z + low + 0.36 * h, 0.2 * long / bays, 0.42 * out, 3, knobs=2)
                foot, head = at(u, side * (w / 2 + out + 0.05 * out)), at(u, side * w / 2)
                for f0, f1 in ((0.30, 0.86), (0.02, 0.62)):
                    self.flyer((*foot, z + low + f0 * h), (*head, z + low + f1 * (h - low)), 0.09 * long / bays, 0.22)
        if front:
            end = start + long
            self.window(x, y, z + 0.16 * h, yaw, end, 0.56 * w, 0.92 * h, bars=3, lit=1.0)
            self.gable(x, y, z + h - 0.5, yaw, end + 1.2, 1.08 * w, 1.15 * w, 2.4, knobs=6, eye=True)
            self.arcade(at(end + 1.6, -0.36 * w), at(end + 1.6, 0.36 * w), z, 0.14 * h, 5, 1.6, lit=0.8)
            for side in (-1, 1):
                self.turret(*at(end - 0.1 * w, side * 0.62 * w), z, 0.32 * w, h * 1.22, 0.9 * h * cap * self.r.uniform(0.85, 1.12), lit=lit, tiers=4)
        return self


# --- Whole things -----------------------------------------------------------------------------------------------------------------------------------

def minster(seed):
    """A cathedral, 230 x 200 m and 330 m high with its spire: a cross of four arms, a tower over the middle, four more in the corners. Its foot goes on 25 m below z = 0, into what it stands on.
    From below, or with roll=180 from the side, one sees its towers of different length."""
    s = Gothic(seed)
    r = s.r
    s.bar(0, 0, -25, 9, 96, 96, 0, HOUSE, size=90).belt(0, 0, 9, 99, 99, 2.4)
    s.bar(0, 0, -25, 5, 200, 46, 0, HOUSE, size=40).bar(0, 0, -25, 4, 46, 176, 0, HOUSE, size=40)
    for yaw, long, w, h, bays in ((0, 88, 34, 66, 6), (180, 66, 34, 66, 4), (90, 56, 32, 62, 4), (270, 56, 32, 62, 4)):
        s.nave(0, 0, 4, yaw, 19, long, w, h, bays, cap=1.1)
    # The tower over the middle
    z = 60.0
    for w, h, rows, across in ((44, 44, 1, 2), (40, 46, 2, 3), (35, 26, 1, 3)):
        s.tier(0, 0, z, w, h, rows, across, lit=0.6)
        for i in range(4):
            u, v = (w / 2 + 2.0) * (1 if i in (0, 3) else -1), (w / 2 + 2.0) * (1 if i < 2 else -1)
            s.pinnacle(u, v, z + h - 3, 3.6, 26, 45, knobs=3)
        z += h
    for i in range(4):
        a, b = [(0.5 * 35 * p, 0.5 * 35 * q) for p, q in (((-1, 1), (1, 1)), ((1, 1), (1, -1)), ((1, -1), (-1, -1)), ((-1, -1), (-1, 1)))[i]]
        s.parapet(a, b, z + 0.8, 7, 4.2)
    s.drum(0, 0, z, z + 24, 15, 8, look=HOUSE)
    for k in range(8):
        s.window(0, 0, z + 3, 45 * k, 15 * math.cos(math.pi / 8), 5.2, 18, lit=0.9, bars=1)
        a = math.radians(22.5 + 45 * k)
        s.pinnacle(17.5 * math.cos(a), 17.5 * math.sin(a), z + 1, 2.6, 34, 22.5 + 45 * k, knobs=2)
        s.flyer((17.5 * math.cos(a), 17.5 * math.sin(a), z + 13), (12 * math.cos(a), 12 * math.sin(a), z + 25), 1.2, 0.3, 3)
    s.spire(0, 0, z + 24, 14.5, 116, crockets=13)
    # Towers in the corners, each of another height
    for (u, v), h, cap in zip(((1, 1), (-1, 1), (-1, -1), (1, -1)), (92, 118, 78, 104), (74, 88, 62, 70)):
        x, y, w = 37 * u, 37 * v, 23
        steps = 3 if h > 100 else 2
        for k in range(steps):
            s.tier(x, y, 4 + h * k / steps, w - 1.6 * k, h / steps, 2 if h / steps > 34 else 1, 2, lit=0.42, sides=(0 if u > 0 else 180, 90 if v > 0 else 270))
        w -= 1.6 * (steps - 1)
        for i in range(4):
            p, q = (w / 2) * (1 if i in (0, 3) else -1), (w / 2) * (1 if i < 2 else -1)
            s.pinnacle(x + p, y + q, 4 + h, 3.2, 24, 45, knobs=2)
        s.spire(x, y, 4 + h + 1, 0.47 * w, cap, crockets=8)
    for i in range(10):                                 # small ones along the foot, some end in points below
        a = r.uniform(0, math.tau)
        x, y = 52 * max(-1, min(1, 1.35 * math.cos(a))), 52 * max(-1, min(1, 1.35 * math.sin(a)))
        s.turret(x, y, r.uniform(-6, 6), r.uniform(6, 9), r.uniform(26, 48), r.uniform(22, 40), crockets=2, foot=r.uniform(14, 30))
    return s


def keep(seed, wide=74.0, high=190.0):
    """A piece of a tower without an end, 110 m across and 190 m high, to be stacked: tall windows between stepped buttresses, galleries, turrets that grow out of its sides and end in points."""
    s = Gothic(seed)
    r = s.r
    s.bar(0, 0, -4, high + 4, 0.86 * wide, 0.86 * wide, 0, HOUSE, size=wide)
    s.bar(0, 0, -4, high + 4, 1.04 * wide, 0.5 * wide, 0, HOUSE, size=wide).bar(0, 0, -3, high + 3, 0.5 * wide, 1.04 * wide, 0, HOUSE, size=wide)
    half = 0.52 * wide
    z = 0.0
    for h, kind in ((52, 'great'), (17, 'gallery'), (44, 'pairs'), (13, 'belt'), (46, 'great'), (18, 'gallery')) if seed % 2 else ((40, 'pairs'), (18, 'gallery'), (62, 'great'), (14, 'belt'), (38, 'pairs'), (18, 'gallery')):
        for yaw in (0, 90, 180, 270):
            if kind == 'great':
                s.window(0, 0, z + 3, yaw, half, 0.27 * wide, h - 6, bars=3, lit=0.62)
                for a in (-1, 1):
                    s.window(0, 0, z + 5, yaw, 0.43 * wide, 0.08 * wide, 0.7 * h, bars=0, aside=a * 0.335 * wide, lit=0.4)
                s.gable(0, 0, z + 0.80 * h, yaw, half + 2.6, 0.36 * wide, 0.36 * wide, 2.6, knobs=5)
            elif kind == 'pairs':
                for a in (-0.155, 0, 0.155):
                    s.window(0, 0, z + 3, yaw, half, 0.1 * wide, h - 7, bars=1, aside=a * wide, lit=0.45)
                    s.gable(0, 0, z + h - 6, yaw, half + 1.0, 0.14 * wide, 0.16 * wide, 1.4, knobs=2, aside=a * wide)
            elif kind == 'gallery':                     # it leans out on brackets, open arches with light behind them
                (cx, cy), (ux, uy), (nx, ny) = s.wall_frame(0, 0, yaw, half + 5, 0)
                a, b = (cx - ux * 0.3 * wide, cy - uy * 0.3 * wide), (cx + ux * 0.3 * wide, cy + uy * 0.3 * wide)
                s.bar(*spun(half + 2.4, 0, yaw), z - 7, z, 0.4, 0.4 * wide, yaw, size=5, top=(6.4, 0.62 * wide))
                s.bar(*spun(half + 2.4, 0, yaw), z, z + 1.6, 7.2, 0.64 * wide, yaw, size=1.6)
                s.arcade(a, b, z + 1.6, h - 5, 9, 1.4, lit=0.7)
                s.bar(*spun(half + 2.4, 0, yaw), z + h - 3.6, z + h - 1, 6.8, 0.63 * wide, yaw, LEAD, size=2.6, top=(2.4, 0.6 * wide))
                for k in range(8):
                    q = (k / 7 - 0.5) * 0.6 * wide
                    s.pinnacle(cx + ux * q, cy + uy * q, z + h - 4.4, 1.3, 9, yaw)
            else:
                s.arcade(*[(spun(half + 0.5, a * 0.26 * wide, yaw)) for a in (-1, 1)], z + 1.5, h - 3, 11, 1.0, lit=0.5)
        if kind != 'gallery':
            s.belt(0, 0, z + h, 1.1 * wide, 0.54 * wide, 2.2).belt(0, 0, z + h - 0.3, 0.54 * wide, 1.1 * wide, 2.2)
        z += h
    for yaw in (0, 90, 180, 270):                       # stepped buttresses in pairs on every side, they start and end at different heights
        for a in (-1, 1):
            low = r.uniform(-4, 26)
            s.pier(0, 0, yaw, half - 0.5, low, low + r.uniform(112, 150), 5.0, r.uniform(11, 15), 4, aside=a * 0.225 * wide, knobs=3)
    for i in range(4):                                  # clustered piers in the corners, with turrets that hang on them
        u, v = (1 if i in (0, 3) else -1), (1 if i < 2 else -1)
        x, y = 0.43 * wide * u, 0.43 * wide * v
        s.drum(x, y, -4, high + 4, 0.105 * wide, 8, size=7)
        s.drum(x + 5.5 * u, y - 2.5 * v, -4, high + 4, 2.1, 6, size=4).drum(x - 2.5 * u, y + 5.5 * v, -4, high + 4, 2.1, 6, size=4)
        for k in range(5):
            q = high * (k + 0.5) / 5
            s.drum(x, y, q - 1.2, q + 1.2, 0.125 * wide, 8, size=2.2)
        z = r.uniform(24, 96)
        s.turret(x + 6.5 * u, y + 6.5 * v, z, r.uniform(11, 15), r.uniform(36, 54), r.uniform(34, 52), lit=0.55, tiers=3, crockets=4, foot=r.uniform(20, 34))
    for i in range(5):                                  # boxes with roofs that settled on it later
        yaw, a, z = 90 * r.randrange(4), r.choice((-1, 1)) * 0.34 * wide, r.uniform(10, high - 40)
        w, h, d = r.uniform(8, 13), r.uniform(12, 26), r.uniform(7, 12)
        x, y = spun(0.43 * wide + d / 2 - 1, a, yaw)
        s.bar(x, y, z - 0.8 * d, z, 0.5, 0.7 * w, yaw, size=4, top=(d, w)).bar(x, y, z, z + h, d, w, yaw, HOUSE, size=w).bar(x, y, z + h, z + h + 1.2 * w, d + 1, w + 1, yaw, LEAD, size=w, top=(d - 1, 0.4))
        s.window(x, y, z + 0.14 * h, yaw, d / 2, 0.4 * w, 0.62 * h, lit=0.9, bars=1)
    return s


def spires(seed):
    """A crowd of slender towers, 220 m across, up to 260 m high: what grows out of a floor in the mist, or down from a layer (roll=180)"""
    s = Gothic(seed)
    r = s.r
    spots = []
    for i in range(60):
        a, q = r.uniform(0, math.tau), 98 * r.random() ** 0.6
        x, y, w = q * math.cos(a), q * math.sin(a), r.uniform(10, 24) * (1.15 - 0.45 * q / 98)
        if all(math.hypot(x - u, y - v) > 0.62 * (w + t) for u, v, t, _ in spots):
            spots.append((x, y, w, (1 - q / 150) * r.uniform(75, 160)))
    for k, (x, y, w, h) in enumerate(spots):
        if w > 15:
            n = 3 if h > 90 else 2
            for i in range(n):
                s.tier(x, y, -20 if not i else h * i / n, w * (1 - 0.1 * i), h / n + (20 if not i else 0), 2, 2, lit=0.35, tall=0.7)
            t = w * (1 - 0.1 * (n - 1))
            for i in range(4):
                s.pinnacle(x + t / 2 * (1 if i in (0, 3) else -1), y + t / 2 * (1 if i < 2 else -1), h - 1, 0.16 * t, 1.5 * t, 45, knobs=1)
            s.spire(x, y, h + 0.6, 0.5 * t, r.uniform(2.6, 4.4) * t, crockets=6)
        else:
            s.turret(x, y, -20, w, h + 20, r.uniform(3.4, 5.4) * w, tiers=4, crockets=5)
    for (x, y, w, h), (u, v, t, g) in zip(spots, spots[1:]):      # small bridges on one arch from one to the next
        d = math.hypot(u - x, v - y)
        if d < 60:
            z, yaw = 0.55 * min(h, g), math.degrees(math.atan2(v - y, u - x))
            s.bar((x + u) / 2, (y + v) / 2, z, z + 2.2, d, 4.4, yaw, HOUSE, size=2.2)
            for a, b in (((x, y), (u, v)), ((u, v), (x, y))):
                s.flyer((*a, z - 0.32 * d), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + 0.4), 2.6, 0.12)
            s.parapet((x, y), (u, v), z + 2.1, max(4, round(d / 5)), 2.4, 4.0)
    return s


def viaduct(seed):
    """400 m along +X, 16 m wide, its way at z = 0: pointed arches on two levels, a turret on every pier, houses on top"""
    s = Gothic(seed)
    r, n = s.r, 8
    each = 400 / n
    s.bar(200, 0, -4, 0, 401, 15, 0, HOUSE, size=4)
    for y in (-7.4, 7.4):
        s.parapet((0, y), (400, y), 0, 80, 2.6, 0.7)
    s.arcade((0, 0), (400, 0), -26, 22.5, 3 * n, 11, 0.22)          # the small arches
    s.bar(200, 0, -28.5, -26, 401, 13.5, 0, size=2.5)
    for k in range(n):                                              # and the great ones
        inner, w = pointed(0.80 * each, 58, 4), each / 2
        outer = [(-w, 0.0), (w, 0.0), (w, inner[2][1]), (w, inner[3][1]), (w, 59.0), (w * 0.4, 59.4), (0.0, 60.0), (-w * 0.4, 59.4), (-w, 59.0), (-w, inner[3][1]), (-w, inner[2][1])]
        s.hoop(each * (k + 0.5), 0, -88, -90, 0, outer, inner, 5.6, 8, back=5.6)
    for k in range(n + 1):
        x = each * k
        for side in (-1, 1):
            s.pier(x, 0, 90 * side, 5.4, -96, -6, 7.0, 6.5, 3, top=False)
            s.turret(x, side * 9.4, -20, 6.0, 34, r.uniform(20, 30), tiers=2, crockets=3, foot=22, lit=0.7)
        s.peak(x, 0, -88, -88 - r.uniform(34, 60), 7.4, 8, look=STONE).drum(x, 0, -90, -86, 8.4, 8, size=4)          # it ends in points, what carries it are both of its ends
    for k in range(7):
        x, w, d, h = 28 + 57 * k + r.uniform(-12, 12), r.uniform(14, 30), r.uniform(10, 13), r.uniform(9, 24)
        s.bar(x, 0, -0.5, h, w, d, 0, HOUSE, size=d).bar(x, 0, h, h + 1.1 * d, w + 1, d + 1.4, 0, LEAD, size=d, top=(w - 2, 0.4))
        for yaw in (-90, 90):
            for i in range(3):
                s.window(x, 0, 1.4, yaw, d / 2, 0.17 * w, 0.78 * h, bars=0, aside=(i - 1) * 0.3 * w, lit=0.7)
    return s


def crown(seed):
    """What grows out of a tower all around, about 150 m across: shoulders of different height with spires, gables between them, and below each one the point in which it ends. Origin where they
    leave the wall, the tower inside is 74 m wide"""
    s = Gothic(seed)
    r = s.r
    for side in range(4):
        yaw = 90 * side
        for a in r.choice(((-0.36, 0.05, 0.38), (-0.3, 0.32), (-0.4, -0.05, 0.3))):
            w, h, out = r.uniform(13, 21), r.uniform(26, 78), 37 + r.uniform(5, 13)
            x, y = spun(out, a * 74, yaw)
            deep = r.uniform(26, 58)
            for k in range(3):                          # corbels, stepped, down to a point
                q0, q1 = (0.05, 0.42, 0.74)[k] * w, (0.42, 0.74, 1.0)[k] * w
                s.bar(x, y, -deep * (1 - (0.0, 0.5, 0.8)[k]), -deep * (1 - (0.5, 0.8, 1.0)[k]) + 0.4, q0, q0, yaw, size=q1, top=(q1, q1))
                s.belt(x, y, -deep * (1 - (0.5, 0.8, 1.0)[k]), 1.12 * q1, 1.12 * q1, 1.6, yaw)
            n = max(1, round(h / 30))
            for k in range(n):
                s.tier(x, y, h * k / n, w * (1 - 0.08 * k), h / n, 1, 2, lit=0.4, yaw=yaw, sides=(0, 90, 270))
            t = w * (1 - 0.08 * (n - 1))
            for i in range(4):
                u, v = spun(t / 2 * (1 if i in (0, 3) else -1), t / 2 * (1 if i < 2 else -1), yaw)
                s.pinnacle(x + u, y + v, h - 1, 0.17 * t, 1.5 * t, yaw + 45, knobs=1)
            s.spire(x, y, h + 0.6, 0.52 * t, r.uniform(2.4, 4.2) * t, crockets=6)
            bx, by = spun(30, a * 74, yaw)              # held from above by an arch
            s.flyer((x, y, 0.72 * h), (bx, by, 0.72 * h + 20), 3.0, 0.2)
    return s


def bay():
    """What the machines place, 80 x 80 x 50 m, origin at the middle of the bottom: a piece of a wall with open arches on every side and piers in its corners. It gets stretched to all kinds of sizes"""
    s = Gothic(4)                  # nothing of it is a HOUSE, because it moves
    s.bar(0, 0, 0.4, 49.6, 44, 42, 0, size=40)
    s.bar(0, 0, 0.2, 5.5, 79, 79, 0, size=5).bar(0, 0, 43.5, 49.4, 78, 78, 0, size=5)
    for i in range(4):
        u, v = (1 if i in (0, 3) else -1), (1 if i < 2 else -1)
        s.bar(35 * u, 35 * v, 0.6, 49.8, 9.5, 9.5, 0, size=9)
        s.bar(39 * u, 35 * v, 2, 30, 4, 6, 0, size=5, top=(1.5, 5)).bar(35 * u, 39 * v, 2, 30, 6, 4, 0, size=5, top=(5, 1.5))
    for a, b in (((-31, 37), (31, 37)), ((37, 31), (37, -31)), ((31, -37), (-31, -37)), ((-37, -31), (-37, 31))):
        s.arcade(a, b, 5.4, 38.4, 3, 3.6, 0.16)
    for yaw in (0, 90, 180, 270):
        for k in (-1, 0, 1):
            s.window(0, 0, 9, yaw, 22 if yaw % 180 == 0 else 21, 7, 28, bars=1, aside=13 * k, lit=0.25)
    return s


SHAPES = {'Minster': (minster, 7), 'Keep_A': (keep, 11), 'Keep_B': (keep, 12), 'Spires_A': (spires, 21), 'Spires_B': (spires, 23), 'Viaduct': (viaduct, 31), 'Bay': (bay,), 'Crown_A': (crown, 41), 'Crown_B': (crown, 44)}
