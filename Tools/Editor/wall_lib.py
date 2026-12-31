"""Large calm walls for one stratum each, flat or on a circle, on top of kit_lib. Used by build_kit_walls_*.py. Units are cm.

A wall is described by (u, z, d): u along it, z up, d out of it, 0 is the surface. `Flat` and `Arc` say where that is in the mesh, so every panel is
written once and fits a flat wall as well as every radius of round_place.py. Origin and size are those of SM_Wall_A and SM_Wall_In_<radius>.

Most of what one sees is painted into the corners of a coarse grid instead of being built: shade in corners (red), tone (green), depth for the shader (blue), and
in alpha what ran down the wall: 0 rust, 0.5 nothing, 1 lime. With `iron` alpha means what it does in every other mesh: how far below the upper edge of its part a
point is, that is where the materials of build_surfaces.py let water run. So a wall of 10 m needs fewer triangles than the ones it replaces and has fewer edges to smooth.
"""
import math
import random

import unreal

import kit_lib
import round_lib
import round_place as rp

ALWAYS = 5000.0             # `size` of what stays in every LOD

# Where the lake of `cistern` stood for long: one pale line and two thin ones below it, HLSL. Painted, so they follow every fold of the wall and end softly. LAKE in place_cistern.py.
# Reads World, pixel and Clouds, p with dx and dy along the surface (p.x level), and says in `chalk` how much lime there is
LAKE_LINES = -60.0, -560.0, -1260.0


def lake_lines(origin):
    """`origin`: height of the place in the map"""
    return '''
float chalk = 0.0;
{
    const float up = World.z - (%.1f);
    const float level = up > -260.0 ? %.1f : up > -900.0 ? %.1f : %.1f;
    BRANCH if (abs(up - level + 45.0) < 85.0)
    {
        const float3 n1 = Texture2DSampleGrad(Clouds, CloudsSampler, p / 310.0, dx / 310.0, dy / 310.0).rgb;
        const float3 n2 = Texture2DSampleGrad(Clouds, CloudsSampler, p / 74.0, dx / 74.0, dy / 74.0).rgb;
        const float h = up - level + 3.0 * sin(World.x / 61.0 + 1.3 * sin(World.y / 83.0)) + 2.0 * sin(World.y / 47.0 + World.x / 131.0) + 13.0 * (n1.r - 0.5) + 7.0 * (n2.g - 0.5);
        const float thin = 0.7 * pixel, there = smoothstep(0.30, 0.56, 0.6 * n1.g + 0.4 * n2.r);
        const float band = saturate((5.0 - h) / (4.0 + pixel) + 0.5) * smoothstep(-34.0 - 16.0 * n1.b, -8.0, h);
        const float line1 = exp(-pow((h + 56.0) / (3.2 + thin), 2.0)) * 3.2 / (3.2 + thin), line2 = exp(-pow((h + 89.0) / (2.0 + thin), 2.0)) * 2.0 / (2.0 + thin);
        chalk = saturate(band * lerp(0.30, 1.0, there) * lerp(0.75, 1.15, n2.b) + (0.60 * line1 + 0.45 * line2) * lerp(0.15, 1.0, there));
    }
}
''' % (origin, *LAKE_LINES)


def linear(value):
    """Vertex colors are stored as sRGB and the shader reads them as they are stored. `value` is what it shall read."""
    value = min(max(value, 0.0), 1.0)
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


class Flat:
    def __init__(self, width=1000.0):
        self.half = width / 2

    def detail(self, error):
        pass

    def cuts(self, u0, u1):
        return [u0, u1]

    def point(self, u, z, d):
        return d, u, z

    def turned(self, u, along, up, out):
        return out, along, up


class Arc:
    """The inside of a circle of `radius` meters, 15 degrees of it, or with `inside` False the outside of a cylinder. u is measured on the surface and grows with the angle."""

    def __init__(self, radius, inside=True):
        self.big, self.curve, self.steps, self.inside = 100.0 * radius, round_lib.wall(100.0 * radius, inside), rp.FACETS[radius], inside
        self.half, self.n = self.big * math.radians(rp.ARC / 2), self.steps

    def detail(self, error):
        self.n = 1
        while self.n < self.steps and self.big * (1 - math.cos(math.radians(rp.ARC) / self.n / 2)) > 0.4 * error:
            self.n += 1

    def cuts(self, u0, u1):
        step = 2 * self.half / self.n
        return [u0, *(u for u in (i * step - self.half for i in range(1, self.n)) if u0 + 0.5 < u < u1 - 0.5), u1]

    def point(self, u, z, d):
        """On the straight line between two of the flat pieces, so nothing sinks into the wall."""
        t = (u + self.half) / (2 * self.half) * self.n
        i = min(max(math.floor(t), 0), self.n - 1)
        p, q = (self.curve.at(rp.ARC * ((i + k) / self.n - 0.5)).point(d, z) for k in (0, 1))
        return tuple(a + (b - a) * (t - i) for a, b in zip(p, q))

    def turned(self, u, along, up, out):
        """A direction there. Between the flat pieces it turns evenly, so the wall is shaded round."""
        s = self.curve.at(math.degrees(u / self.big))
        return tuple(s.t[k] * along + s.v[k] * up + s.u[k] * out for k in range(3))


OUT, LEFT, RIGHT, UP, DOWN, BACK = (0, 0, 1), (-1, 0, 0), (1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, -1)       # (along, up, out)


class Buffers:
    def __init__(self, face):
        self.face, self.top = face, None
        self.vertices, self.normals, self.colors, self.triangles = [], [], [], []

    def vertex(self, u, z, d, normal, color, offset=(0.0, 0.0, 0.0)):
        """`offset`: from there, in the directions (along, up, out)"""
        p = self.face.point(u, z, d)
        if any(offset):
            p = tuple(a + b for a, b in zip(p, self.face.turned(u, *offset)))
        self.vertices.append(p)
        self.normals.append(self.face.turned(u, *normal))
        self.colors.append(color if self.top is None else (*color[:3], 2 * min(max((self.top - z) / 200, 0.0), 1.0) - 1))
        return len(self.vertices) - 1

    def quad(self, a, b, c, d):
        self.triangles += [(a, b, c), (a, c, d)]


class Wall:
    """Used like a kit_lib.Shape. Every part has a `size`: the error in cm at which it may disappear."""

    def __init__(self, face, seed, iron=False):
        self.face, self.random, self.iron = face, random.Random(seed), iron
        self.parts = []
        self.runs, self.tides, self.corners = [], [], []
        self.holes = []                 # (u0, u1, z0, z1, depth, chamfer)
        self.closes = 0.65              # a hole is closed in the distance as soon as the error is this much of its depth
        self.bright, self.ragged = 0.94, 3.0
        self.stain = 0.0                # of everything that is not a field
        n = 2 + seed % 2
        self.wave = lambda u: self.ragged * (math.sin(math.tau * n * (u / (2 * face.half) + 0.5)) + 0.6 * math.sin(math.tau * (n + 3) * (u / (2 * face.half) + 0.5)))        # 0 at both sides

    def separate(self):
        return []                       # nothing here lies in one plane with something else

    def part(self, size, build, top=1000.0):
        self.parts.append((size, build, top))
        return self

    # --- Paint -----------------------------------------------------------------------

    def run(self, u, wide, top, low, amount, dark=0.0):
        """Something ran down the wall: 2 * `wide` across, from `top` to `low`. `amount`: 1 lime, -1 rust. `dark`: how wet the wall is there."""
        self.runs.append((u, wide, top, low, amount, dark))
        return self

    def tide(self, z, amount=0.7, high=26.0, below=0.0):
        """Water stood here for a long time: a pale line with a sharp upper edge. `below`: how much darker everything under it is."""
        self.tides.append((z, amount, high, below))
        return self

    def corner(self, u, side, wide=46.0, dark=0.30, z0=-1.0, z1=1001.0):
        """Shade beside something that stands out at `u`, to its left (-1) or right (1)."""
        self.corners.append((u, side, wide, dark, z0, z1))
        return self

    @staticmethod
    def across(t):
        """How strong a run is at -1 to 1 of its width"""
        t = abs(t)
        return 0.0 if t >= 1 else 1.0 if t <= 0.3 else (1 - t) / 0.7

    @staticmethod
    def along(t):
        """and at 0 (top) to 1 of its length"""
        return 0.0 if t < 0 or t >= 1 else 0.85 + t if t < 0.15 else 1.0 - 0.45 * (t - 0.15) / 0.4 if t < 0.55 else 0.55 * (1 - t) / 0.45

    def paint(self, u, z):
        """(shade, stain) of a point of the plain wall"""
        shade, stain = self.bright, 0.0
        for c, side, wide, dark, z0, z1 in self.corners:
            away = (u - c) * side
            if -0.5 <= away < wide and z0 <= z <= z1:
                shade *= 1 - dark * (1 - max(away, 0.0) / wide) ** 1.5
        for c, wide, top, low, amount, dark in self.runs:
            k = self.across((u - c) / wide) * self.along((top - z) / (top - low))
            stain += k * amount
            shade *= 1 - dark * k
        for at, amount, high, below in self.tides:
            if z <= at + 0.01:
                shade *= 1 - below
                stain += amount * max(0.0, 1 - (at - z) / high)
        return shade, min(max(stain, -1.0), 1.0)

    def lines(self, u0, u1, z0, z1, error):
        """The grid a field needs so that the paint shows: columns (corners along u, corners along z, those of them that are lines of water). Only the columns of a run have
        the corners for it."""
        waves = [v for at, amount, high, below in self.tides if high > error for v in (at + 0.8, at, at - high) if z0 + 6 < v < z1 - 6]
        found = []
        for run in self.runs:
            c, wide, top, low = run[:4]
            if top > z0 and low < z1 and 2 * wide > 3 * error and c + wide > u0 and c - wide < u1:
                found.append([c - wide, c + wide, [run]])
        columns = []
        for a, b, runs in sorted(found, key=lambda q: q[0]):
            if columns and a < columns[-1][1] + 0.5:            # they touch, so they share a grid
                columns[-1][1] = max(columns[-1][1], b)
                columns[-1][2] += runs
            else:
                columns.append([a, b, runs])
        at, pieces = u0, []
        for a, b, runs in columns:
            if a > at + 0.4:
                pieces.append((at, a, []))
            pieces.append((max(a, at), min(b, u1), runs))
            at = min(b, u1)
        if at < u1 - 0.4:
            pieces.append((at, u1, []))
        elif pieces:
            pieces[-1] = pieces[-1][0], u1, pieces[-1][2]
        cuts = self.face.cuts(u0, u1)[1:-1]
        for c, side, wide, dark, a, b in self.corners:
            if a < z1 and b > z0 and wide > 2 * error:
                cuts += [c + side * wide * t for t in ((0.45, 1.0) if error < 5 else (1.0,))]

        def tidy(found, low, high):
            kept = [low]
            for v in sorted(v for v in found if low + 0.4 < v < high - 0.4):
                if v - kept[-1] >= 0.4:
                    kept.append(v)
            return kept + [high]
        for a, b, runs in pieces:
            us, zs = list(cuts), []
            for c, wide, top, low, amount, dark in runs:
                us += [c - wide, c - 0.3 * wide, c + 0.3 * wide, c + wide] if error < 5 else [c - wide, c, c + wide]
                zs += [top + 0.8, top, top - 0.15 * (top - low), top - 0.55 * (top - low), low] if error < 5 else [top + 0.8, top, low]
            zs = [v for v in zs if all(abs(v - w) > 5 + self.ragged for w in waves)]
            yield tidy(us, a, b), tidy(zs + waves, z0, z1), set(waves)

    # --- Parts -----------------------------------------------------------------------

    def tone(self, spread=0.03, middle=0.135):
        """The green channel: moves the texture, and makes the part up to 20 % brighter or darker. 0.135 is in the middle, and `spread` 0.03 is 4 %."""
        return middle + self.random.uniform(-1, 1) * spread

    def open(self, error):
        """The holes that one still sees"""
        return [h for h in self.holes if min(h[1] - h[0], h[3] - h[2], self.closes * h[4]) > error]

    def fields(self, u0, u1, lifts, rim=3.0, tone=None):
        """The plain wall between two heights, one field per lift (z0, z1, d). In the distance the lifts are one."""
        tones = [self.tone() if tone is None else tone for _ in lifts]

        def build(out, error):
            found = [(*lift, t) for lift, t in zip(lifts, tones)] if error < 2.5 else [(lifts[0][0], lifts[-1][1], lifts[0][2], tones[0])]
            for z0, z1, d, tone in found:
                cut = []
                for a, b, c, e, _, bevel in self.open(error):
                    b0 = bevel if error == 0 else 0.0
                    if c - b0 < z1 and e + b0 > z0:
                        cut.append((a - b0, b + b0, max(c - b0, z0), min(e + b0, z1)))
                for a, b, c, e in around((u0, u1, z0, z1), cut):
                    self.sheet(out, a, b, c, e, d, tone, error, rim if error < 2.5 else 0.0, c <= z0, e >= z1)
        return self.part(ALWAYS, build)

    def sheet(self, out, u0, u1, z0, z1, d, tone, error, rim=0.0, below=True, above=True):
        for us, zs, waves in self.lines(u0, u1, z0, z1, error):
            rows = []
            for z in zs:
                row = []
                for u in us:
                    shade, stain = self.paint(u, z)
                    row.append(out.vertex(u, z + (self.wave(u) if z in waves else 0.0), d, OUT, (shade, tone, 0.5, stain)))
                rows.append(row)
            for r, s in zip(rows, rows[1:]):
                for i in range(len(us) - 1):
                    out.quad(r[i], r[i + 1], s[i + 1], s[i])
        if rim:                         # its upper and lower edge, or one could look between two lifts
            for z, n, wanted in ((z0, DOWN, below), (z1, UP, above)):
                if wanted:
                    cuts = self.face.cuts(u0, u1)
                    row = [[out.vertex(u, z, a, n, (0.75, tone, 0.05, 0.0)) for u in cuts] for a in (d, d - rim)]
                    for i in range(len(cuts) - 1):
                        out.quad(row[0][i], row[0][i + 1], row[1][i + 1], row[1][i])

    def block(self, u0, u1, z0, z1, d1, d0=-4.0, bevel=0.0, size=None, tone=None, low=0.70, high=1.0, stain=None, skip=(), back=False, front=True):
        """A box that stands on the wall. `low`, `high`: its shade at the wall and in front. `skip`: sides nobody sees."""
        tone = self.tone(0.06) if tone is None else tone
        stain = self.stain if stain is None else stain
        base = max(d0, 0.0)
        deep = min(max(d1 - base, 0.5) / 200, 0.5)

        def build(out, error):
            b = min(bevel, 0.3 * (u1 - u0), 0.3 * (z1 - z0)) if error == 0 and kit_lib.BEVELS else 0.0
            # Where something goes on above or below there is no bevel either, or one looks into the open end between the two
            low_b, high_b = 0.0 if DOWN in skip else b, 0.0 if UP in skip else b

            def color(d):
                return low + (high - low) * min(max((d - base) / max(d1 - base, 0.5), 0.0), 1.0) ** 0.7, tone, deep, stain
            cuts = self.face.cuts(u0, u1)
            inner = [u0 + b, *(u for u in cuts[1:-1] if u0 + b < u < u1 - b), u1 - b]

            def strip(rows, us):
                """rows of (z, d, normal)"""
                made = [[out.vertex(u, z, d, n, color(d)) for u in us] for z, d, n in rows]
                for r, s in zip(made, made[1:]):
                    for i in range(len(us) - 1):
                        out.quad(r[i], r[i + 1], s[i + 1], s[i])
            if front:
                strip([(z0 + low_b, d1, OUT), (z1 - high_b, d1, OUT)], inner)
            for z, inside, n in ((z0, z0 + b, DOWN), (z1, z1 - b, UP)):
                if n not in skip:
                    if b:
                        strip([(inside, d1, OUT), (z, d1 - b, n)], inner)
                    strip([(z, d1 - b, n), (z, d0, n)], inner)
            for u, inside, n in ((u0, u0 + b, LEFT), (u1, u1 - b, RIGHT)):
                if n in skip:
                    continue
                q = [out.vertex(u, z, d, n, color(d)) for z, d in ((z0 + low_b, d1 - b), (z1 - high_b, d1 - b), (z1 - high_b, d0), (z0 + low_b, d0))]
                out.quad(*q)
                if b:
                    e = [out.vertex(inside, z, d1, OUT, color(d1)) for z in (z0 + low_b, z1 - high_b)]
                    out.quad(e[0], e[1], q[1], q[0])
                    for z, m, i, j in ((z0, DOWN, 0, 3), (z1, UP, 1, 2)):
                        if m not in skip:
                            f = [out.vertex(inside, z, d, m, color(d)) for d in (d1 - b, d0)]
                            out.quad(q[i], q[j], f[1], f[0])
                            out.triangles.append((e[i], q[i], f[0]))
            if back:
                strip([(z0, d0, BACK), (z1, d0, BACK)], cuts)
        return self.part(size or min(u1 - u0, z1 - z0, max(d1 - base, 0.5)), build, z1)

    def slab(self, thick=100.0, light=False, end=0.0):
        """What the wall is made of, thinner behind a hole. `light`: far away it loses its upper and lower side. Its front is not there, the fields cover it.
        `end`: so much shorter on all four sides."""
        def build(out, error):
            half, holes = self.face.half, self.open(error)
            inner = Wall(self.face, 1)
            # It ends 2 cm behind the sides of a recess. In one plane with them both flicker
            for a, b, c, e in around((-half + end, half - end, end, 1000.0 - end), [(max(h[0] - 2, -half), min(h[1] + 2, half), max(h[2] - 2, 0.0), min(h[3] + 2, 1000.0)) for h in holes]):
                inner.block(a, b, c, e, -3.0, -thick, low=0.8, high=0.8, tone=0.135, stain=0.0, back=True, front=False, skip=(UP, DOWN) if light and error > 20 else ())
            for a, b, c, e, depth, _ in holes:
                inner.block(a, b, c, e, -depth - 0.5, -thick, low=0.5, high=0.5, tone=0.135, stain=0.0, back=True, front=False)
            for _, made, _ in inner.parts:
                made(out, error)
            # From the fields back to the slab, all around: without it one looks through a slit of 3 cm where something other than such a panel is beside it
            across, color = self.face.cuts(-half, half), (0.5, 0.135, 0.02, 0.0)
            for u, n in ((-half, LEFT), (half, RIGHT)):
                out.quad(*[out.vertex(u, z, d, n, color) for z, d in ((0.0, 0.3), (1000.0, 0.3), (1000.0, -4.0), (0.0, -4.0))])
            for z, n in ((0.0, DOWN), (1000.0, UP)):
                rim = [[out.vertex(u, z, d, n, color) for u in across] for d in (0.3, -4.0)]
                for j in range(len(across) - 1):
                    out.quad(rim[0][j], rim[0][j + 1], rim[1][j + 1], rim[1][j])
        return self.part(ALWAYS, build)

    def recess(self, u0, u1, z0, z1, depth, bevel=3.0, dark=0.42, stain=0.0, open_ends=False):
        """The inside of a hole in the wall. `open_ends`: it goes on in the panels above and below."""
        tone = self.tone()
        size = min(u1 - u0, z1 - z0, self.closes * depth)          # as in open()
        self.holes.append((u0, u1, z0, z1, depth, bevel))

        def build(out, error):
            b = bevel if error == 0 and kit_lib.BEVELS else 0.0

            def color(d):
                return self.bright + (dark - self.bright) * min(-d / depth, 1.0) ** 0.6, tone, 0.5, stain
            for u, wider, n in ((u0, u0 - b, RIGHT), (u1, u1 + b, LEFT)):
                q = [out.vertex(u, z, d, n, color(d)) for z, d in ((z0, -b), (z1, -b), (z1, -depth), (z0, -depth))]
                out.quad(*q)
                if b:
                    e = [out.vertex(wider, z, 0.0, OUT, color(0)) for z in ((z0, z1) if open_ends else (z0 - b, z1 + b))]
                    out.quad(e[0], e[1], q[1], q[0])
            if not open_ends:
                for z, wider, n in ((z0, z0 - b, UP), (z1, z1 + b, DOWN)):
                    q = [out.vertex(u, z, d, n, color(d)) for u, d in ((u0, -b), (u1, -b), (u1, -depth), (u0, -depth))]
                    out.quad(*q)
                    if b:
                        e = [out.vertex(u, wider, 0.0, OUT, color(0)) for u in (u0 - b, u1 + b)]
                        out.quad(e[0], e[1], q[1], q[0])
            us = [u0, *(u for u in (u0 + 18, (u0 + u1) / 2, u1 - 18) if u0 + 1 < u < u1 - 1), u1] if error < 5 else [u0, u1]
            rows = [[out.vertex(u, z, -depth, OUT, (dark * (0.8 if u in (u0, u1) else 1.25), tone, 0.5, stain)) for u in us] for z in (z0, z1)]
            for i in range(len(us) - 1):
                out.quad(rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i])
        return self.part(size, build)

    def line(self, u0, u1, z0, z1, d, shade=0.5, size=1.6):
        """A joint: a dark strip just in front of the wall."""
        tone = 0.135

        def build(out, error):
            cuts = self.face.cuts(u0, u1)
            rows = [[out.vertex(u, z, d, OUT, (shade * self.paint(u, z)[0], tone, 0.02, 0.0)) for u in cuts] for z in (z0, z1)]
            for i in range(len(cuts) - 1):
                out.quad(rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i])
        return self.part(size, build)

    def disc(self, u, z, d, radius, sides=6, shade=0.3, stain=None, size=None, turn=0.0):
        stain = self.stain if stain is None else stain

        def build(out, error):
            made = []
            for i in range(sides):
                a = math.tau * (i + turn) / sides
                made.append(out.vertex(u, z, d, OUT, (shade, 0.135, 0.02, stain), (radius * math.cos(a), radius * math.sin(a), 0.0)))
            out.triangles += [(made[0], made[i], made[i + 1]) for i in range(1, sides - 1)]
        return self.part(size or radius, build)

    def pipe(self, u, d, z0, z1, radius, sides=12, stain=None, size=None, low=0.55, high=0.95, tone=None):
        """Upright, its middle at (u, d)."""
        stain, tone = self.stain if stain is None else stain, self.tone(0.06) if tone is None else tone

        def build(out, error):
            n = fewer(sides, radius, error)
            rows = []
            for z in (z0, z1):
                row = []
                for i in range(n):
                    a = math.tau * i / n
                    c, s = math.cos(a), math.sin(a)
                    row.append(out.vertex(u, z, d, (c, 0, s), (low + (high - low) * (0.5 + 0.5 * s), tone, 0.5, stain), (radius * c, 0.0, radius * s)))
                rows.append(row)
            for i in range(n):
                j = (i + 1) % n
                out.quad(rows[0][i], rows[0][j], rows[1][j], rows[1][i])
        return self.part(size or 2 * radius, build)

    def spout(self, u, z, d0, d1, radius, hole=0.72, sides=10, stain=None, size=None):
        """A short pipe out of the wall. Its end is a ring around something dark. `hole`: 0 for a closed lid."""
        stain, tone = self.stain if stain is None else stain, self.tone(0.06)

        def build(out, error):
            n = fewer(sides, radius, error)
            deep = min((d1 - d0) / 200, 0.5)

            def ring(d, r, normal, shade):
                made = []
                for i in range(n):
                    a = math.tau * i / n
                    c, s = math.cos(a), math.sin(a)
                    made.append(out.vertex(u, z, d, normal or (c, s, 0), (shade, tone, deep, stain), (r * c, r * s, 0.0)))
                return made

            def join(a, b):
                for i in range(n):
                    out.quad(a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])
            join(ring(d0, radius, None, 0.6), ring(d1, radius, None, 0.95))
            if hole:
                join(ring(d1, radius, OUT, 0.98), ring(d1, hole * radius, OUT, 0.98))
            inside = ring(d1 if not hole else d1 - 1.5, (hole or 1.0) * radius, OUT, 0.98 if not hole else 0.12)
            out.triangles += [(inside[0], inside[i], inside[i + 1]) for i in range(1, n - 1)]
        return self.part(size or 2 * radius, build)

    # --- Iron ------------------------------------------------------------------------

    def rivets(self, points, radius=2.7, size=2.6):
        """`points`: (u, z, d) of the surface. Flat, but shaded like a dome, so three triangles each."""
        def build(out, error):
            for u, z, d in points:
                made = []
                for i in range(5):
                    c, s = math.cos(math.tau * (i + 0.25) / 5), math.sin(math.tau * (i + 0.25) / 5)
                    made.append(out.vertex(u, z, d + 1.1, (0.75 * c, 0.75 * s, 0.66), (0.92, 0.135, 0.02, 0.0), (radius * c, radius * s, 0.0)))
                out.triangles += [(made[0], made[i], made[i + 1]) for i in range(1, 4)]
        return self.part(size, build)

    def strakes(self, u0, u1, rows, seams, gone=(), lap=2.6, spacing=31.0):
        """Sheets of iron in rows, each one hangs a little over the one below it. `rows`: heights of their edges. `seams`: per row where one sheet ends, as parts of the width.
        `gone`: (row, sheet) that are missing. Returns the places of the missing ones."""
        r, sheets, points, holes = self.random, [], [], []
        for i, (z0, z1) in enumerate(zip(rows, rows[1:])):
            edges = [u0, *(u0 + (u1 - u0) * t for t in seams[i % len(seams)]), u1]
            for k, (a, b) in enumerate(zip(edges, edges[1:])):
                if (i, k) in gone:
                    holes.append((a, b, z0, z1))
                    continue
                bent = [(r.uniform(-0.06, 0.06), r.uniform(-0.03, 0.08)) for _ in range(6)]         # no sheet is quite flat
                sheets.append((a, b, z0, z1, self.tone(0.07), bent))
                n = max(2, round((b - a - 14) / spacing))
                points += [(a + 7 + (b - a - 14) * j / n, z0 + 5.5, lap) for j in range(n + 1)]
                if k:
                    points += [(a + side * 7, z0 + 5.5 + (z1 - z0) * j / 6, 0.5 + lap * (1 - j / 6)) for j in range(1, 6) for side in ((-1, 1) if j % 2 else (1,))
                               if side > 0 or (i, k - 1) not in gone]

        def build(out, error):
            if error > 20:
                missing = [h[:4] for h in self.open(error)]
                for a, b, c, e in around((u0, u1, rows[0], rows[-1]), missing):
                    cuts = self.face.cuts(a, b)
                    out.top = None if error > 30 else e
                    q = [[out.vertex(u, z, 1.0, OUT, (0.84, 0.135, 0.5, 1.0)) for u in cuts] for z in (c, e)]
                    for j in range(len(cuts) - 1):
                        out.quad(q[0][j], q[0][j + 1], q[1][j + 1], q[1][j])
                return
            for a, b, z0, z1, tone, bent in sheets:
                out.top = z1
                cuts = self.face.cuts(a, b)
                if error < 2 and len(cuts) < 3:
                    cuts = [a, (a + b) / 2, b]
                lines = [(z0, lap, 0.94, 0), (z1 - 26, 0.6, 0.92, 1), (z1, 0.3, 0.55, 1)] if error < 12 else [(z0, lap, 0.92, 0), (z1, 0.3, 0.76, 1)]
                q = []
                for z, d, shade, at in lines:
                    row = []
                    for j, u in enumerate(cuts):
                        x, y = bent[3 * at + (0 if j == 0 else 2 if j == len(cuts) - 1 else 1)]
                        row.append(out.vertex(u, z, d, (x, y, 1.0), (shade * self.paint(u, z)[0] / self.bright, tone, 0.5, 0.0)))
                    q.append(row)
                for low, high in zip(q, q[1:]):
                    for j in range(len(cuts) - 1):
                        out.quad(low[j], low[j + 1], high[j + 1], high[j])
                # The edge below, else one looks behind the sheets from below. The sides only show beside a hole
                ends = [[out.vertex(u, z0, d, DOWN, (0.35, tone, 0.02, 0.0)) for u in (a, b)] for d in (lap, -1.0)]
                out.quad(ends[0][0], ends[0][1], ends[1][1], ends[1][0])
        self.part(ALWAYS, build)
        self.rivets(points)
        for i in range(len(rows) - 1):
            for k, t in enumerate(seams[i % len(seams)]):
                if (i, k) not in gone and (i, k + 1) not in gone:
                    u = u0 + (u1 - u0) * t
                    self.line(u - 0.8, u + 0.8, rows[i] + 1, rows[i + 1] - 3, lap + 0.4, 0.42)
        return holes

    def bar(self, a, b, wide, d0, d1, size=None, low=0.6, high=0.97, tone=None):
        """A flat bar from a to b, both (u, z), at any angle. It follows the wall."""
        tone = self.tone(0.06) if tone is None else tone
        du, dz = b[0] - a[0], b[1] - a[1]
        long = math.hypot(du, dz)
        su, sz = -dz / long * wide / 2, du / long * wide / 2

        def build(out, error):
            cuts = self.face.cuts(min(a[0], b[0]), max(a[0], b[0]))
            at = [a] + [(u, a[1] + dz * (u - a[0]) / du) for u in (cuts[1:-1] if du > 0 else cuts[-2:0:-1])] + [b] if abs(du) > 1 else [a, b]
            deep = min((d1 - d0) / 200, 0.5)
            front = [[out.vertex(u + s * su, z + s * sz, d1, OUT, (high, tone, deep, 0.0)) for u, z in at] for s in (-1, 1)]
            for j in range(len(at) - 1):
                out.quad(front[0][j], front[0][j + 1], front[1][j + 1], front[1][j])
            if error < 12:
                for s in (-1, 1):
                    n = (s * su, s * sz, 0.0)
                    rows = [[out.vertex(u + s * su, z + s * sz, d, n, (shade, tone, deep, 0.0)) for u, z in at] for d, shade in ((d0, low), (d1, high))]
                    for j in range(len(at) - 1):
                        out.quad(rows[0][j], rows[0][j + 1], rows[1][j + 1], rows[1][j])
        return self.part(size or wide, build, max(a[1], b[1]))

    def console(self, u, z, wide, reach, high, d0=0.0, size=16.0):
        """A bracket: a triangle that stands on the wall, its upper edge is at z."""
        tone = self.tone(0.06)

        def build(out, error):
            corners = (z, d0), (z, d0 + reach), (z - 0.18 * high, d0 + reach), (z - high, d0)
            for s, n in ((-1, LEFT), (1, RIGHT)):
                q = [out.vertex(u + s * wide / 2, h, d, n, (0.55 + 0.4 * (d - d0) / reach, tone, 0.2, 0.0)) for h, d in corners]
                out.quad(*q)
            for (h0, e0), (h1, e1), n in ((corners[0], corners[1], UP), (corners[1], corners[2], OUT), (corners[2], corners[3], (0, -0.5, 0.85))):
                q = [out.vertex(u + s * wide / 2, h, d, n, (0.95 if n != corners[3] else 0.6, tone, 0.2, 0.0)) for h, d in ((h0, e0), (h1, e1)) for s in (-1, 1)]
                out.quad(q[0], q[1], q[3], q[2])
        return self.part(size, build, z)

    def loose(self, corners, thick=1.6, size=60.0):
        """A sheet that hangs somewhere. `corners`: four (u, z, d), around it."""
        tone = self.tone(0.07)
        a, b, c, e = corners
        p, q = [b[k] - a[k] for k in range(3)], [e[k] - a[k] for k in range(3)]
        n = kit_lib.unit((p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]))
        n = n if n[2] > 0 else tuple(-v for v in n)

        def build(out, error):
            front = [out.vertex(*corner, n, (0.95, tone, 0.1, 0.0)) for corner in corners]
            out.quad(*front)
            if error < 6:
                for i in range(4):
                    v, w = corners[i], corners[(i + 1) % 4]
                    side = kit_lib.unit((w[1] - v[1], v[0] - w[0], 0.0))
                    middle = [sum(k[j] for k in corners) / 4 for j in range(2)]
                    if side[0] * (v[0] - middle[0]) + side[1] * (v[1] - middle[1]) < 0:
                        side = tuple(-x for x in side)
                    out.quad(*(out.vertex(u, z, d - t, side, (0.45, tone, 0.02, 0.0)) for (u, z, d), t in ((v, 0), (w, 0), (w, thick), (v, thick))))
        return self.part(size, build, max(k[1] for k in corners))

    # --- Large smooth slabs --------------------------------------------------------------

    def monolith(self, u0, u1, z0, z1, edge, middle, foot=4.0, batter=0.0, bevel=2.5, groove=None, joint=0.0):
        """One slab, slightly round from side to side: `edge` and `middle` say how far it stands out there. `foot`: how far the joints beside it do.
        `batter`: how much further its lower end comes forward. `groove`: height of a thin line across it. `joint`: width of the joints, far away the slab covers them."""
        tone = self.tone(0.05)
        wide, bend = u1 - u0, abs(middle - edge)

        def surface(t, z):
            return edge + (middle - edge) * (1 - (2 * t - 1) ** 2) + batter * (1 - (z - z0) / (z1 - z0))

        def build(out, error):
            n = 8 if error < 2 else 4 if error < 8 else 2 if error < 14 and bend > 0.4 * error else 1
            b = bevel if error == 0 and kit_lib.BEVELS else 0.0
            ts = [i / n for i in range(n + 1)]
            us = [u0 + b + (wide - 2 * b) * t for t in ts]
            closed = joint and error > 0.8 * joint
            if closed:
                us = [u0 - joint / 2, *us[1:-1], u1 + joint / 2]
            slope = [-(middle - edge) * 4 * (1 - 2 * t) / wide for t in ts]        # of the curve, as part of its normal
            levels = [z0 + b, z0 + 90, z1 - 130, z1 - b] if error < 14 else [0.0 if closed else z0, z1]
            dark = [0.86, 0.97, 0.95, 0.84] if error < 14 else [0.93, 0.93]        # what lies in the dust at its foot, and what the joint above it sheds
            rows = []
            for z, shade in zip(levels, dark):
                rows.append([out.vertex(u, z, surface(t, z), (s, 0.0, 1.0), (shade * (0.94 if t in (0.0, 1.0) else 1.0), tone, 1.0, 0.0)) for u, t, s in zip(us, ts, slope)])
            for low, high in zip(rows, rows[1:]):
                for i in range(n):
                    out.quad(low[i], low[i + 1], high[i + 1], high[i])
            if error > 0.6 * edge:
                return
            for side, u, inside, normal in ((0, u0, us[0], LEFT), (1, u1, us[-1], RIGHT)):
                ends = [(levels[0], surface(side, levels[0])), (levels[-1], surface(side, levels[-1]))]
                q = [[out.vertex(u, z, d, normal, (shade, tone, 0.3, 0.0)) for z, d in at] for shade, at in
                     ((0.62, [(z, d - b) for z, d in ends]), (0.16, [(z, foot - 0.5) for z, _ in ends]))]
                out.quad(q[0][0], q[0][1], q[1][1], q[1][0])
                if b:
                    front = [out.vertex(inside, z, d, (slope[-side], 0.0, 1.0), (0.9, tone, 0.3, 0.0)) for z, d in ends]
                    out.quad(front[0], front[1], q[0][1], q[0][0])
            for z, inside, normal, at in ((z0, levels[0], DOWN, 0), (z1, levels[-1], UP, -1)):
                made = [[out.vertex(u, h, d, normal, (shade, tone, 0.3, 0.0)) for u, h, d in line] for shade, line in
                        ((0.50, [(u, z, surface(t, inside) - b) for u, t in zip(us, ts)]), (0.16, [(u, z, foot - 0.5) for u in us]))]
                for i in range(n):
                    out.quad(made[0][i], made[0][i + 1], made[1][i + 1], made[1][i])
                if b:
                    front = [out.vertex(u, inside, surface(t, inside), (s, 0.0, 1.0), (0.9, tone, 0.3, 0.0)) for u, t, s in zip(us, ts, slope)]
                    for i in range(n):
                        out.quad(front[i], front[i + 1], made[0][i + 1], made[0][i])
        self.part(ALWAYS, build, z1)
        if groove:
            def cut(out, error):
                ts = [i / 8 for i in range(9)]
                rows = [[out.vertex(u0 + 1.5 + (wide - 3) * t, z, surface(t, z) + 0.8, OUT, (shade, 0.135, 0.3, 0.0)) for t in ts] for z, shade in
                        ((groove - 1.6, 0.62), (groove + 1.6, 0.30))]
                for i in range(8):
                    out.quad(rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i])
            self.part(2.4, cut)              # closer to the slab or for longer, and the two flicker in the distance
        return self

    # --- For kit_lib.static_mesh() ------------------------------------------------------

    def mesh(self, error=0.0, meters=False):
        self.face.detail(error)
        out = Buffers(self.face)
        for size, build, top in self.parts:
            if size > error:
                out.top = top if self.iron else None
                build(out, error)
        self.face.detail(0.0)
        used = sorted({i for t in out.triangles for i in t})
        index = {i: k for k, i in enumerate(used)}
        m = unreal.new_object(unreal.DynamicMesh)
        kit_lib.append_buffers(m, [out.vertices[i] for i in used], [kit_lib.unit(out.normals[i]) for i in used], [tuple(index[i] for i in t) for t in out.triangles])
        colors = [out.colors[i] for i in used]
        unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(m, unreal.GeometryScript_List.convert_array_to_color_list(
            [unreal.LinearColor(linear(shade), linear(tone), deep, 0.5 + 0.5 * stain) for shade, tone, deep, stain in colors]))
        return m


def fewer(sides, radius, error):
    return next((n for n in (4, 6, 8, 12) if n < sides and radius * (1 - math.cos(math.pi / n)) < error), sides) if error else sides


def around(whole, holes):
    """What is left of the rectangle (u0, u1, z0, z1) without these, as rectangles."""
    parts = [whole]
    for a, b, c, e in holes:
        left = []
        for u0, u1, z0, z1 in parts:
            if a >= u1 or b <= u0 or c >= z1 or e <= z0:
                left.append((u0, u1, z0, z1))
                continue
            left += [q for q in ((u0, a, z0, z1), (b, u1, z0, z1), (max(a, u0), min(b, u1), z0, c), (max(a, u0), min(b, u1), e, z1)) if q[1] - q[0] > 0.05 and q[3] - q[2] > 0.05]
        parts = left
    return parts


def hull(face, parts):
    """Collision: one convex body per flat piece of every part (u0, u1, z0, z1, d0, d1)."""
    s = round_lib.Hull()
    face.detail(0.0)
    if isinstance(face, Arc) and face.steps > 3:
        face.n = face.steps // 2
    for u0, u1, z0, z1, d0, d1 in parts:
        cuts = face.cuts(u0, u1)
        for a, b in zip(cuts, cuts[1:]):
            corners = [face.point(u, z, d) for d in (d0, d1) for u, z in ((a, z0), (b, z0), (b, z1), (a, z1))]
            middle = [sum(p[k] for p in corners) / 8 for k in range(3)]

            def build(out, error, corners=corners, middle=middle):
                for q in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
                    points = [corners[i] for i in q]
                    out.face(points, [tuple(p[k] - middle[k] for k in range(3)) for p in points])
            s.part(1.0, build)
    face.detail(0.0)
    return s
