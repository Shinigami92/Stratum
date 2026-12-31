"""Shapes with small parts for build_kit_fine.py and build_kit_rim.py: wheels with teeth, spokes and nuts. Units are cm. Only functions, builds nothing."""
import math
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
import round_lib
from kit_lib import sub, unit
from round_lib import Faces, Line, Round, Station, moved, ngon, rect

ALWAYS = 5000.0             # `size` of parts that stay in every LOD


class Fine(Round):
    """`tone(x, y, z)`: how bright a point is, 0 to 1, for materials of material() in kit_lib: the grease between teeth."""

    def __init__(self, tone=None):
        super().__init__()
        self.tone = tone

    def separate(self):
        return []       # made for buildings, here it would move small parts. Nothing below lies in the plane of something else

    def mesh(self, error=0.0, meters=False):
        out = Faces()
        for i, (size, build) in enumerate(self.parts):
            if i == 0 or size >= error:
                build(out, error)
        m = unreal.new_object(unreal.DynamicMesh)
        kit_lib.append_buffers(m, out.vertices, out.normals, out.triangles)
        if self.tone:
            colors = [unreal.LinearColor(min(max(self.tone(*p), 0.0), 1.0), 1.0, 1.0, 1.0) for p in out.vertices]
            unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(m, unreal.GeometryScript_List.convert_array_to_color_list(colors))
        return m

    def ring(self, profile, sides, size, smooth=False, far=None):
        """Turned around the Z axis. `profile`: (radius, z), once around, up on the outside. `far`: how many sides are enough in all other LODs."""
        self.lathe(0, 0, 0, profile + profile[:1], sides, size=size, smooth=smooth)
        if far:
            _, near = self.parts.pop()
            self.grains.pop()
            self.lathe(0, 0, 0, profile + profile[:1], far, size=size, smooth=smooth)
            wide, rough = self.parts.pop()
            self.parts.append((wide, lambda out, error: (rough if error else near)(out, error)))
        return self

    def nut(self, x, y, z, radius, high, sides=6, turn=0.0, size=10):
        """Stands on z, or hangs below it if `high` is negative. Its hidden end is left out."""
        with self.at(x, y, z):
            return self.loft(Line((0, 0, 0), (0, 0, high), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)).stations(), ngon(0, 0, radius, sides, turn), caps=(False, True), size=size)

    def nuts(self, count, radius, z, wide, high, start=0.0, size=10):
        for i in range(count):
            a = math.tau * (i + start) / count
            self.nut(radius * math.cos(a), radius * math.sin(a), z, wide, high, turn=0.5, size=size)
        return self

    def tooth(self, flank, z0, z1, angle, size, chamfer=0.0):
        """One tooth of a wheel around Z. `flank`: (radius, half its width) from the root to the tip."""
        c, q = math.cos(math.radians(angle)), math.sin(math.radians(angle))

        def turned(r, y, z):
            return c * r - q * y, q * r + c * y, z

        def build(out, error):
            b = self.chamfer(chamfer, error)
            line = flank if error < 1.0 else [flank[0], flank[len(flank) // 2], flank[-1]] if error < 4.0 else [flank[0], flank[-1]]
            slopes = [unit((p[1] - o[1], o[0] - p[0], 0.0)) for p, o in zip(line, line[1:])]
            soft = [unit(moved(slopes[max(i - 1, 0)], (slopes[min(i, len(slopes) - 1)], 1.0))) for i in range(len(line))]
            tip = len(line) - 1
            for side in (-1, 1):
                for i in range(tip):
                    ends = [(line[k], turned(soft[k][0], side * soft[k][1], 0.0)) for k in (i, i + 1)]
                    (p, n), (o, m) = ends
                    out.face([turned(p[0], side * p[1], z0 + b), turned(o[0], side * o[1], z0 + b), turned(o[0], side * o[1], z1 - b), turned(p[0], side * p[1], z1 - b)], [n, m, m, n])
            r, h = line[-1]
            up = turned(1.0, 0.0, 0.0)
            out.face([turned(r, -h, z0 + b), turned(r, h, z0 + b), turned(r, h, z1 - b), turned(r, -h, z1 - b)], [up] * 4)
            for z, way in ((z0, 1), (z1, -1)):
                flat = (0.0, 0.0, -float(way))
                inner = [(p[0] - (b if i == tip else 0.0), max(p[1] - b, 0.5)) for i, p in enumerate(line)]
                for i in range(tip):
                    (r0, h0), (r1, h1) = inner[i], inner[i + 1]
                    out.face([turned(r0, -h0, z), turned(r1, -h1, z), turned(r1, h1, z), turned(r0, h0, z)], [flat] * 4)
                    if b:
                        for side in (-1, 1):
                            n, m = (turned(soft[k][0], side * soft[k][1], 0.0) for k in (i, i + 1))
                            out.face([turned(line[i][0], side * line[i][1], z + way * b), turned(line[i + 1][0], side * line[i + 1][1], z + way * b), turned(r1, side * h1, z), turned(r0, side * h0, z)], [n, m, flat, flat])
                if b:
                    r1, h1 = inner[-1]
                    out.face([turned(r, -h, z + way * b), turned(r, h, z + way * b), turned(r1, h1, z), turned(r1, -h1, z)], [up, up, flat, flat])
        return self.part(size, build)

    def arm(self, middle, wide, deep, cuts, size, bevel=0.0):
        """A spoke. `middle(t)`: (radius, angle, z) for t from 0 at the hub to 1 at the rim. `wide(t)` lies in the plane of the wheel, `deep(t)` along its axis."""
        def place(t):
            r, a, z = middle(t)
            return r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z

        def stations(error):
            n = cuts if error < 2.0 else max(cuts // 2, 1) if error < 6.0 else max(cuts // 4, 1)
            found = []
            for i in range(n + 1):
                t = i / n
                along = unit(sub(place(min(t + 0.01, 1.0)), place(max(t - 0.01, 0.0))))
                found.append(Station(place(t), unit((-along[1], along[0], 0.0)), (0.0, 0.0, 1.0), along))
            return found
        return self.loft(stations, lambda t: rect(-wide(t) / 2, wide(t) / 2, -deep(t) / 2, deep(t) / 2), bevel, caps=(False, False), size=size)


def mix(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def cast(a, b, flare):
    """Width of a cast spoke: from `a` to `b`, and wider where it runs into hub and rim."""
    return lambda t: mix(a, b, t) + flare * (max(0.0, 1 - t / 0.16) ** 2 + max(0.0, 1 - (1 - t) / 0.16) ** 2)


def greased(root, tip, dark=0.24):
    """Tone of a gear around Z: dark at the feet of its teeth, bare at their tips."""
    return lambda x, y, z: mix(dark, 1.0, smooth(abs(math.hypot(x, y) - root) / (0.8 * (tip - root))))
