"""What belongs to the player: gloves (UStratumHandComponent), body (UStratumBodyComponent) and the hand lamp (AStratumLampPickup).
Units are cm. Safe to run again. Run build_textures.py and build_kit_demo.py first (this replaces the lamp of the latter).
The components move stiff parts, so their lengths have to match the tables in StratumHandComponent.cpp and StratumBodyComponent.cpp."""
import importlib
import math
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)   # an open editor would keep the old version
from kit_lib import Shape, append_buffers, cross, custom, dot, existing, lib, mel, new_material, report, static_mesh, sub, unit


# --- Material ----------------------------------------------------------------

# Vertex colors: red is the shade, green the kind of surface, blue how worn the part is, alpha how clean. Everything is projected from three sides,
# so the meshes need no UVs. Nothing here depends on the instance: the parts of one hand must have the same shade.
# Whatever gets finer than a pixel fades out before it can shimmer.
KIND_COUNT = 6
PLAYER = '''
const float3 Colors[KIND_COUNT] = { COLORS };
const float3 Bares[KIND_COUNT] = { BARES };
const float4 Values[KIND_COUNT] = { VALUES };       // roughness, metallic, and the same where it is worn
const float4 Forms[KIND_COUNT] = { FORMS };         // depth of threads, grain and creases in cm, and how scratched it is
const int kind = int(round(saturate(Vertex.g) * (KIND_COUNT - 1.0)));
const float4 form = Forms[kind];
const float3 stepX = ddx(Pos), stepY = ddy(Pos);
float3 side = cross(stepX, stepY);
side = side * side + float3(0.0, 0.0, 1e-20);      // tiny numbers close to the eyes, and none at all in a pixel at an edge
side /= side.x + side.y + side.z;
const float Large = 16.0, Small = 3.1;              // cm that the clouds go over
const float3 p = Pos / Large;
const float3 clouds = Texture2DSample(Clouds, CloudsSampler, p.yz).rgb * side.x + Texture2DSample(Clouds, CloudsSampler, p.xz + 0.37).rgb * side.y
    + Texture2DSample(Clouds, CloudsSampler, p.xy + 0.71).rgb * side.z;

// The side it is seen from most
const bool alongX = side.x > max(side.y, side.z), alongY = !alongX && side.y > side.z;
const float2 at = alongX ? Pos.yz : alongY ? Pos.xz : Pos.xy;
const float2 atX = alongX ? stepX.yz : alongY ? stepX.xz : stepX.xy, atY = alongX ? stepY.yz : alongY ? stepY.xz : stepY.xy;

// Threads that go over and under each other
const float Thread = 0.30;
const float covered = max(abs(atX.x) + abs(atY.x), abs(atX.y) + abs(atY.y)) / Thread;
const float woven = form.x > 0.0 ? saturate(1.6 - 4.0 * covered) : 0.0;
float2 slope = 0.0;
float thread = 0.6;
if (woven > 0.0)
{
    const float Off = 0.08;
    float high[3];
    for (int i = 0; i < 3; ++i)
    {
        const float2 t = at / Thread + float2(i == 1 ? Off : 0.0, i == 2 ? Off : 0.0);
        const float2 bow = abs(sin(3.14159 * t));
        high[i] = frac(0.5 * (floor(t.x) + floor(t.y))) < 0.25 ? bow.x : bow.y;
    }
    thread = lerp(0.6, high[0], woven);
    slope = clamp(float2(high[1] - high[0], high[2] - high[0]) * form.x * woven / (Off * Thread), -0.3, 0.3);
}
// Grain and creases. Their slope comes from three places beside each other: ddx() is the same for four pixels, close to the eyes one sees them as blocks.
const float cloudAt = alongX ? 0.0 : alongY ? 0.37 : 0.71, fineAt = alongX ? 0.13 : alongY ? 0.59 : 0.29;
const float Beside = max(0.05, covered * Thread);
float3 fine = 0.5;
float crease = 0.0;
float relief[3];
for (int k = 0; k < 3; ++k)
{
    const float2 here = at + float2(k == 1 ? Beside : 0.0, k == 2 ? Beside : 0.0);
    const float3 grain = Texture2DSampleGrad(Clouds, CloudsSampler, here / Small + fineAt, atX / Small, atY / Small).rgb;
    const float2 folds = Texture2DSampleGrad(Clouds, CloudsSampler, here / Large + cloudAt, atX / Large, atY / Large).rg;
    const float fold = form.z > 0.0 ? 1.0 - smoothstep(0.0, 0.09, abs(folds.r - folds.g)) : 0.0;
    relief[k] = form.y * grain.r - form.z * fold;
    if (k == 0)
    {
        fine = grain;
        crease = fold;
    }
}
slope += clamp(float2(relief[1] - relief[0], relief[2] - relief[0]) / Beside, -0.5, 0.5);
const float2 rise = float2(dot(slope, atX), dot(slope, atY));

const float3 N = normalize(Parameters.TangentToWorld[2]);
const float3 worldX = ddx(Parameters.WorldPosition_CamRelative), worldY = ddy(Parameters.WorldPosition_CamRelative);
const float3 right = cross(worldY, N), up = cross(N, worldX);
const float area = dot(worldX, right);
const float3 bent = abs(area) * N - (area < 0.0 ? -1.0 : 1.0) * (right * rise.x + up * rise.y);
Normal = dot(bent, bent) > 1e-16 ? normalize(bent) : N;

const float worn = smoothstep(0.62, 0.38, clouds.r + 0.5 * (1.0 - Vertex.b) + 0.35 * (fine.g - 0.5)) * saturate(4.0 * Vertex.b);
Rough = saturate(lerp(Values[kind].x, Values[kind].z, worn) + 0.25 * (clouds.b - 0.5) + 0.15 * (fine.g - 0.5));
Metal = lerp(Values[kind].y, Values[kind].w, worn);
float3 color = lerp(Colors[kind], Bares[kind], worn) * lerp(0.75, 1.25, clouds.g) * lerp(0.85, 1.15, fine.r) * lerp(0.72, 1.12, thread) * (1.0 - 0.3 * crease);
if (form.w > 0.0)
{
    const float2 Way = float2(0.05, 0.85);
    const float marks = Texture2DSampleGrad(Clouds, CloudsSampler, at * Way + 0.17, atX * Way, atY * Way).r;
    const float scratch = form.w * smoothstep(0.60, 0.72, marks) * saturate(0.3 + Vertex.b);
    color = lerp(color, Bares[kind] * 1.2, 0.7 * scratch);
    Rough = lerp(Rough, 0.32, 0.5 * scratch);
}
// Dust from the ground lies in the cloth and in every corner
const float dirt = saturate(2.2 * (1.0 - Clean) - 1.5 * clouds.b - 0.4 * (fine.b - 0.5)) * 0.8;
color = lerp(color, float3(0.085, 0.077, 0.066) * lerp(0.7, 1.2, fine.r), dirt);
Rough = lerp(Rough, 0.95, dirt);
Metal *= 1.0 - dirt;
// Just enough to know where the own hands are when there is no light at all
const float facing = saturate(dot(N, -normalize(Parameters.WorldPosition_CamRelative)));
Glow = float3(0.7, 0.85, 1.0) * RIM * pow(1.0 - facing, 3.0);
return color * Vertex.r;
'''


def player_material(name, kinds, rim, thread=0.30, **props):
    """`kinds`: up to KIND_COUNT of (color, roughness, metallic, worn color, worn roughness, worn metallic, (depth of threads, grain, creases, scratches)). `thread`: how wide one is. `props`: of the material."""
    kinds = (kinds + kinds[-1:] * KIND_COUNT)[:KIND_COUNT]
    mat, node = new_material(name, tangent_space_normal=False, **props)
    code = PLAYER.replace('Thread = 0.30', f'Thread = {thread}').replace('COLORS', ', '.join('float3({}, {}, {})'.format(*k[0]) for k in kinds))
    code = code.replace('BARES', ', '.join('float3({}, {}, {})'.format(*k[3]) for k in kinds))
    code = code.replace('VALUES', ', '.join(f'float4({k[1]}, {k[2]}, {k[4]}, {k[5]})' for k in kinds)).replace('RIM', str(rim))
    code = code.replace('FORMS', ', '.join('float4({}, {}, {}, {})'.format(*k[6]) for k in kinds)).replace('KIND_COUNT', str(KIND_COUNT))

    # The vertex shader has the position for free
    position = node(unreal.MaterialExpressionVertexInterpolator, -900, 100)
    if not mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1100, 100), '', position, ''):
        raise RuntimeError('Local position was not connected')
    clouds = lib.load_asset(f'{kit_lib.TEXTURES}/T_Noise')
    if not clouds:
        raise RuntimeError('T_Noise is missing. Run build_textures.py first.')
    outputs = []
    for key, kind in (('Rough', 'FLOAT1'), ('Metal', 'FLOAT1'), ('Glow', 'FLOAT3'), ('Normal', 'FLOAT3')):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', getattr(unreal.CustomMaterialOutputType, f'CMOT_{kind}'))
        outputs.append(output)
    vertex = node(unreal.MaterialExpressionVertexColor, -900, 300)
    look = custom(node, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, outputs, Pos=(position, ''), Vertex=(vertex, ''), Clean=(vertex, 'A'),
                  Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 500, texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
    properties = unreal.MaterialProperty
    for output, prop in (('', properties.MP_BASE_COLOR), ('Rough', properties.MP_ROUGHNESS), ('Metal', properties.MP_METALLIC), ('Glow', properties.MP_EMISSIVE_COLOR),
                         ('Normal', properties.MP_NORMAL)):
        if not mel.connect_material_property(look, output, prop):
            raise RuntimeError(f'{name}: {output or "color"} was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


# --- Building smooth parts ---------------------------------------------------

CLOTH, RUBBER, PLATE, LEATHER, JACKET, WEB = range(KIND_COUNT)
PAINT = 0       # the lamp has its own material and no cloth


def add3(a, b, t=1.0):
    return a[0] + b[0] * t, a[1] + b[1] * t, a[2] + b[2] * t


def scaled(a, t):
    return a[0] * t, a[1] * t, a[2] * t


class Parts(Shape):
    """A Shape for small, round things that are seen from close up. look() says what the parts after it are made of."""

    def __init__(self, mirror=False):
        super().__init__()
        self.looks = []
        self.side = -1.0 if mirror else 1.0     # everything is given for the right hand
        self.outward = lambda x, y, z: (0.0, y, z)      # roughly, for stitches
        self.look(CLOTH)

    def look(self, kind, shade=1.0, worn=0.0, dirt=0.0):
        """Each is a number or a function of x, y and z, from 0 to 1."""
        self.looks.append((len(self.parts), kind, shade, worn, dirt))
        return self

    def separate(self):
        return []       # made for buildings: here it would move everything that is less than 2 mm apart

    def box(self, x, y, z, sx, sy, sz, pitch=0.0, yaw=0.0, roll=0.0, size=None, bevel=0.0):
        return super().box(x, y * self.side, z, sx, sy, sz, pitch, yaw * self.side, roll * self.side, size, bevel)

    def add(self, vertices, normals, triangles, m):
        s = self.side
        append_buffers(m, [(x, y * s, z) for x, y, z in vertices], [(x, y * s, z) for x, y, z in normals], triangles)

    def mesh(self, error=0.0, meters=False):
        m = unreal.new_object(unreal.DynamicMesh)
        colors = []
        for i, (size, build) in enumerate(self.parts):
            if i and size < error:
                continue
            build(m, error)
            _, kind, *values = [look for look in self.looks if look[0] <= i][-1]
            for v in range(len(colors), kit_lib.QUERIES.get_vertex_count(m)):
                p = kit_lib.QUERIES.get_vertex_position(m, v)[0] if any(callable(value) for value in values) else None
                shade, worn, dirt = [min(max(value(p.x, p.y * self.side, p.z) if callable(value) else value, 0.0), 1.0) for value in values]
                # The material gets exactly these numbers. With a conversion to sRGB on top every kind became the one before it, and leather was shown as steel
                colors.append(unreal.LinearColor(shade, kind / (KIND_COUNT - 1), worn, 1.0 - dirt))
        unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(m, unreal.GeometryScript_List.convert_array_to_color_list(colors))
        return m

    def sweep(self, frames, sides=14, power=2.0, hollow=False, size=None):
        """A smooth skin over rings: (center, half axis u, half axis v). `power` above 2 makes them boxy.
        `hollow`: the rings come back on the inside, so the last one is the bottom of a hole."""
        length = max(math.sqrt(dot(f[k], f[k])) for f in frames for k in (1, 2))

        def build(m, error):
            n = next((n for n in (6, 8, 10) if n < sides and length * (1 - math.cos(math.pi / n)) < error), sides)
            circle = []
            for j in range(n):
                c, s = math.cos(math.tau * (j + 0.5) / n), math.sin(math.tau * (j + 0.5) / n)
                circle.append((math.copysign(abs(c) ** (2 / power), c), math.copysign(abs(s) ** (2 / power), s)))
            rings = [[add3(add3(center, u, a), v, b) for a, b in circle] for center, u, v in frames]
            last = len(rings) - 1
            vertices, normals, triangles, facing = [], [], [], 0.0
            for i, ring in enumerate(rings):
                for j, p in enumerate(ring):
                    along = sub(rings[min(i + 1, last)][j], rings[max(i - 1, 0)][j])
                    normal = cross(along, sub(ring[(j + 1) % n], ring[j - 1]))
                    out = sub(p, frames[i][0])
                    if not hollow or i < last / 2:
                        facing += dot(normal, out)
                    vertices.append(p)
                    normals.append(unit(normal) if dot(normal, normal) > 1e-10 else unit(out))
                    if i:
                        a, b = (i - 1) * n + j, (i - 1) * n + (j + 1) % n
                        triangles += [(a, b, b + n), (a, b + n, a + n)]
            if facing < 0:
                normals = [scaled(normal, -1.0) for normal in normals]
            for i, other in ((0, 1), (last, last - 1)):
                cap = unit(cross(frames[i][1], frames[i][2]))
                outward = dot(cap, sub(frames[i][0], frames[other][0])) > 0
                if outward == bool(hollow and i):
                    cap = scaled(cap, -1.0)
                first = len(vertices)
                vertices += rings[i]
                normals += [cap] * n
                triangles += [(first, first + j, first + j + 1) for j in range(1, n - 1)]
            self.add(vertices, normals, triangles, m)

        self.parts.append((size or 2 * length, build))
        return self

    def rings(self, rings, middles, size=99.0, closed=False):
        """A smooth skin over rings of points. `closed`: the last ring goes on with the first one, otherwise both ends get a lid."""
        def build(m, error):
            n, last = len(rings[0]), len(rings) - 1
            vertices, normals, triangles, facing = [], [], [], 0.0
            for i, ring in enumerate(rings):
                for j, p in enumerate(ring):
                    along = sub(rings[(i + 1) % len(rings) if closed else min(i + 1, last)][j], rings[i - 1 if closed else max(i - 1, 0)][j])
                    normal = cross(along, sub(ring[(j + 1) % n], ring[j - 1]))
                    out = sub(p, middles[i])
                    facing += dot(normal, out)
                    vertices.append(p)
                    normals.append(unit(normal) if dot(normal, normal) > 1e-12 else unit(out))
                    if i or closed:
                        a, b = (i - 1) % len(rings) * n + j, (i - 1) % len(rings) * n + (j + 1) % n
                        c, d = i * n + (j + 1) % n, i * n + j
                        triangles += [(a, b, c), (a, c, d)]
            if facing < 0:
                normals = [scaled(normal, -1.0) for normal in normals]
            for i, other in () if closed else ((0, 1), (last, last - 1)):
                lid = unit(sub(middles[i], middles[other]))
                first = len(vertices)
                vertices += rings[i]
                normals += [lid] * n
                triangles += [(first, first + j, first + j + 1) for j in range(1, n - 1)]
            self.add(vertices, normals, triangles, m)

        self.parts.append((size, build))
        return self

    def cover(self, c, sides=18):
        """The skin of a Cover."""
        return self.rings([[c.at(row[0], math.tau * (j + 0.5) / sides) for j in range(sides)] for row in c.rows], [c.middle(row[0]) for row in c.rows])

    def strap(self, c, start, end, out=0.3, sides=18):
        """A band around a Cover, that lies in its folds as well."""
        edge = min(0.12, 0.2 * (end - start))
        steps = ((start, -0.15), (start + edge, out), (end - edge, out), (end, -0.15))
        return self.rings([[c.at(t, math.tau * (j + 0.5) / sides, more) for j in range(sides)] for t, more in steps], [c.middle(t) for t, _ in steps], end - start)

    def cord(self, points, radius=0.09, sides=3, closed=False):
        """A thin tube along points: seams, laces, wire."""
        count = len(points)
        rings, up = [], None
        for i, p in enumerate(points):
            along = unit(sub(points[(i + 1) % count if closed else min(i + 1, count - 1)], points[i - 1 if closed else max(i - 1, 0)]))
            if up is None:
                up = (0.0, 0.0, 1.0) if abs(along[2]) < 0.8 else (1.0, 0.0, 0.0)
            right = unit(cross(up, along))
            up = unit(cross(along, right))      # carried along, so the tube does not twist
            rings.append([add3(add3(p, right, radius * math.cos(math.tau * j / sides)), up, radius * math.sin(math.tau * j / sides)) for j in range(sides)])
        return self.rings(rings, points, 2 * radius, closed)

    def stitches(self, points, length=0.34, gap=0.24, radius=0.045):
        """Yarn that comes up out of the surface again and again along a line. Flat, because there are so many of them."""
        outward = self.outward

        def build(m, error):
            vertices, normals, triangles = [], [], []
            left, thread, begin = 0.0, True, points[0]
            for a, b in zip(points, points[1:]):
                way = sub(b, a)
                total, done = math.sqrt(dot(way, way)), 0.0
                while total - done > 1e-6:
                    step = min((length if thread else gap) - left, total - done)
                    left, done = left + step, done + step
                    if left >= (length if thread else gap) - 1e-6:
                        here = add3(a, way, done / total)
                        if thread:
                            out = unit(outward(*here))
                            across = scaled(unit(cross(sub(here, begin), out)), 1.3 * radius)
                            first = len(vertices)
                            for p in (begin, here):
                                vertices += [add3(add3(p, across, side), out, 0.6 * radius) for side in (-1.0, 1.0)]
                            normals += [out] * 4
                            triangles += [(first, first + 1, first + 3), (first, first + 3, first + 2)]
                        begin, left, thread = here, 0.0, not thread
            if triangles:
                self.add(vertices, normals, triangles, m)

        self.parts.append((2 * radius, build))
        return self

    def patch(self, point, u, v, thick, steps=(6, 6), size=None):
        """Something flat that is sewn onto a surface: `point` gives the place for two numbers and a distance from the surface. Its edges are round."""
        def places(low, high, count):
            edge = min(0.1, 0.6 / count)
            return [(low + (high - low) * t, h) for t, h in [(0.0, -0.3), (0.5 * edge, 0.85)] + [(i / count, 1.0) for i in range(1, count)] + [(1 - 0.5 * edge, 0.85), (1.0, -0.3)]]

        rows, columns = places(*u, steps[0]), places(*v, steps[1])
        rows, columns = sorted(rows), sorted(columns)

        def build(m, error):
            grid = [[point(a, b, thick * min(ha, hb)) for b, hb in columns] for a, ha in rows]
            n, last = len(columns), len(rows) - 1
            out = sub(point(sum(u) / 2, sum(v) / 2, 1.0), point(sum(u) / 2, sum(v) / 2, 0.0))
            vertices, normals, triangles = [], [], []
            turned = 1.0
            for i in range(len(rows)):
                for j in range(n):
                    normal = cross(sub(grid[min(i + 1, last)][j], grid[max(i - 1, 0)][j]), sub(grid[i][min(j + 1, n - 1)], grid[i][max(j - 1, 0)]))
                    vertices.append(grid[i][j])
                    normals.append(unit(normal) if dot(normal, normal) > 1e-12 else unit(out))
                    if i and j:
                        a = (i - 1) * n + j - 1
                        triangles += [(a, a + 1, a + n + 1), (a, a + n + 1, a + n)]
            if dot(normals[len(rows) // 2 * n + n // 2], out) < 0:
                normals = [scaled(normal, -1.0) for normal in normals]
            self.add(vertices, normals, triangles, m)

        self.parts.append((size or 2 * thick, build))
        return self

    def outline(self, point, u, v, out=0.05, inset=0.35, **more):
        """Stitches along the edge of a patch. `inset` is given in the numbers of the patch."""
        inset = inset if isinstance(inset, tuple) else (inset, inset)
        (a, b), (c, d) = (u[0] + inset[0], u[1] - inset[0]), (v[0] + inset[1], v[1] - inset[1])
        corners = [(a, c), (a, d), (b, d), (b, c), (a, c)]
        line = []
        for (a, c), (b, d) in zip(corners, corners[1:]):
            line += [point(a + (b - a) * i / 8, c + (d - c) * i / 8, out) for i in range(9)]
        return self.stitches(line, **more)

    def buckle(self, point, u, v, wide, long, radius=0.17, kind=PLATE):
        """A frame of thick wire with a pin, on a strap that runs along v. `wide` and `long` are in cm."""
        middle = point(u, v, 0.0)
        out = unit(sub(point(u, v, 1.0), middle))
        way = sub(point(u, v + 0.01, 0.0), point(u, v - 0.01, 0.0))
        way = unit(sub(way, scaled(out, dot(way, out))))
        side = cross(out, way)

        def at(a, b, c=0.0):
            return add3(add3(add3(middle, side, a), way, b), out, c)

        w, l, r = wide / 2, long / 2, min(wide, long) * 0.16
        self.cord([at(-w, -l + r), at(-w, l - r), at(-w + r, l), at(w - r, l), at(w, l - r), at(w, -l + r), at(w - r, -l), at(-w + r, -l)], radius, 5, closed=True)
        self.cord([at(-w, 0.0), at(w, 0.0)], 0.8 * radius, 4)
        return self.cord([at(0.0, 0.0, 0.12), at(0.0, l + 0.1, 0.2)], 0.7 * radius, 4)

    def button(self, point, u, v, radius=0.5, high=0.22):
        middle = point(u, v, 0.0)
        out = unit(sub(point(u, v, 1.0), middle))
        a = unit(cross(out, (0.0, 0.0, 1.0) if abs(out[2]) < 0.8 else (1.0, 0.0, 0.0)))
        b = cross(out, a)
        profile = ((radius, -0.1), (radius, 0.6 * high), (0.8 * radius, high), (0.45 * radius, 0.75 * high))
        return self.sweep([(add3(middle, out, h), scaled(a, r), scaled(b, r)) for r, h in profile], 8, size=radius)

    def turned(self, profile, sides=20, smooth=False, size=None):
        """Turns a list of (radius, x) around the X axis. Going along +X means facing outwards. Like lathe(), but lying."""
        def build(m, error):
            widest = max(r for r, _ in profile)
            n = next((n for n in (6, 8, 12) if n < sides and widest * (1 - math.cos(math.pi / n)) < error), sides)
            slopes = [unit((b[1] - a[1], a[0] - b[0], 0.0))[:2] for a, b in zip(profile, profile[1:])]
            vertices, normals, triangles = [], [], []
            for i, pair in enumerate(zip(profile, profile[1:])):
                ends = [slopes[i], slopes[i]]
                if smooth:
                    for k, other in ((0, i - 1), (1, i + 1)):
                        if 0 <= other < len(slopes):
                            ends[k] = unit((slopes[i][0] + slopes[other][0], slopes[i][1] + slopes[other][1], 0.0))[:2]
                first = len(vertices)
                for j in range(n):
                    c, s = math.cos(math.tau * j / n), math.sin(math.tau * j / n)
                    for (r, x), (out, along) in zip(pair, ends):
                        vertices.append((x, r * c, r * s))
                        normals.append((along, out * c, out * s))
                    p, q = first + 2 * j, first + 2 * ((j + 1) % n)
                    triangles += [(p, q, q + 1), (p, q + 1, p + 1)]
            self.add(vertices, normals, triangles, m)

        self.parts.append((size or 2 * max(r for r, _ in profile), build))
        return self

    def pad(self, center, u, v, w, power=2.6, sides=12, size=None):
        """A cushion: half axes u, v and w, flattened along w."""
        frames = []
        for t in (-1.0, -0.88, -0.55, 0.0, 0.55, 0.88, 1.0):
            r = max((1 - abs(t) ** power) ** (1 / power), 0.08)
            frames.append((add3(center, w, t), scaled(u, r), scaled(v, r)))
        return self.sweep(frames, sides, power, size=size)

    def dome(self, center, u, v, w, power=2.6, sides=12, size=None):
        """The upper half of a pad, for what sits on something else."""
        frames = []
        for t in (-0.2, 0.5, 0.86, 1.0):
            r = max((1 - abs(t) ** power) ** (1 / power), 0.1)
            frames.append((add3(center, w, t), scaled(u, r), scaled(v, r)))
        return self.sweep(frames, sides, power, size=size)

    def skin(self, table, axis='x', sides=14, power=2.3, hollow=False):
        return self.sweep([frame(row, axis) for row in table], sides, power, hollow)


def frame(row, axis):
    """A row of a table is (place along the axis, center, center, half size, half size): y and z along X, x and y along Z."""
    t, a, b, ra, rb = row
    if axis == 'x':
        return (t, a, b), (0.0, ra, 0.0), (0.0, 0.0, rb)
    return (a, b, t), (ra, 0.0, 0.0), (0.0, rb, 0.0)


def row_at(table, t):
    for low, high in zip(table, table[1:]):
        if low[0] <= t <= high[0]:
            part = (t - low[0]) / (high[0] - low[0])
            return tuple(a + (b - a) * part for a, b in zip(low, high))
    raise ValueError(f'{t} is outside of the table')


def smooth(table, step):
    """More rows, along a curve that goes through all of them without swinging over."""
    slopes = [tuple((b - a) / (high[0] - low[0]) for a, b in zip(low, high)) for low, high in zip(table, table[1:])]
    bends = [slopes[0]]
    for before, after in zip(slopes, slopes[1:]):
        bends.append(tuple(2 * a * b / (a + b) if a * b > 0 else 0.0 for a, b in zip(before, after)))
    bends.append(slopes[-1])
    rows = []
    for low, high, start, end in zip(table, table[1:], bends, bends[1:]):
        length = high[0] - low[0]
        count = max(round(length / step), 1)
        for i in range(count):
            t = i / count
            row = [(1 + 2 * t) * (1 - t) ** 2 * a + t * (1 - t) ** 2 * length * p + t * t * (3 - 2 * t) * b + t * t * (t - 1) * length * q for a, b, p, q in zip(low, high, start, end)]
            rows.append((low[0] + length * t, *row[1:]))
    return rows + [tuple(table[-1])]


class Cover:
    """The surface of a part, so that seams and pockets can lie on it. A place on it is how far along the axis and an angle: along X 0 is +Y and
    a quarter turn is +Z, along Z 0 is +X and a quarter turn is +Y. `folds`: (place, reach, depth, distance between two folds)."""

    def __init__(self, table, axis='x', power=2.3, step=1.0, folds=(), seed=0.0, lumps=0.08):
        self.rows, self.axis, self.power, self.folds, self.seed, self.lumps = smooth(table, step), axis, power, folds, seed, lumps

    def relief(self, t, a):
        s = self.seed
        high = self.lumps * (math.sin(0.55 * t + 2 * a + s) + 0.6 * math.sin(0.9 * t - 3 * a + 2.3 * s))
        for place, reach, depth, wave in self.folds:
            near = max(1 - ((t - place) / reach) ** 2, 0.0)
            if near:
                turn = t / wave + 0.42 * math.sin(a + s) + 0.24 * math.sin(2 * a + 1.7 * s) + 0.10 * math.sin(3 * a + 3.1 * s)
                high += depth * near * (1.6 * abs(math.sin(math.pi * turn)) ** 0.9 - 1) * (0.75 + 0.25 * math.sin(2 * a + t + s))
        return high

    def middle(self, t):
        _, a, b, _, _ = row_at(self.rows, t)
        return (t, a, b) if self.axis == 'x' else (a, b, t)

    def at(self, t, a, out=0.0):
        _, x, y, rx, ry = row_at(self.rows, t)
        c, s = math.cos(a), math.sin(a)
        out += self.relief(t, a) * min(rx / 2.5, 1.0)
        px, py = math.copysign(abs(c) ** (2 / self.power), c), math.copysign(abs(s) ** (2 / self.power), s)
        nx, ny, _ = unit((c / rx, s / ry, 0.0))
        x, y = x + rx * px + nx * out, y + ry * py + ny * out
        return (t, x, y) if self.axis == 'x' else (x, y, t)

    def place(self, x, y, z):
        """The other way around."""
        t, u, v = (x, y, z) if self.axis == 'x' else (z, x, y)
        t = min(max(t, self.rows[0][0]), self.rows[-1][0])
        _, a, b, ra, rb = row_at(self.rows, t)
        u, v = (u - a) / ra, (v - b) / rb
        half = self.power / 2
        return t, math.atan2(math.copysign(abs(v) ** half, v), math.copysign(abs(u) ** half, u))

    def outside(self, distance):
        """The same surface, further out."""
        return lambda t, a, out: self.at(t, a, out + distance)

    def tone(self, shade, dark=0.45, depth=0.35):
        """Darker down in the folds."""
        return lambda x, y, z: (shade(x, y, z) if callable(shade) else shade) * (1 - dark * min(max(-self.relief(*self.place(x, y, z)) / depth, 0.0), 1.0))

    def rubbed(self, worn, more=0.35, depth=0.35):
        """And worn on top of them."""
        return lambda x, y, z: (worn(x, y, z) if callable(worn) else worn) + more * min(max(self.relief(*self.place(x, y, z)) / depth, 0.0), 1.0)

    def line(self, start, end, a, out=0.03, step=1.0, b=None):
        """Points along the axis, from one angle to another."""
        count = max(round((end - start) / step), 2)
        return [self.at(start + (end - start) * i / count, a + ((a if b is None else b) - a) * i / count, out) for i in range(count + 1)]

    def ring(self, t, out=0.03, count=28, start=0.0, end=math.tau):
        return [self.at(t, start + (end - start) * i / count, out) for i in range(count + (end - start < math.tau - 0.001))]


def round_rows(*rows):
    """(place, radius) for round parts."""
    return [(t, 0.0, 0.0, r, r) for t, r in rows]


def tube_frames(points, radii):
    """Rings across a line of points."""
    frames = []
    for i, p in enumerate(points):
        along = unit(sub(points[min(i + 1, len(points) - 1)], points[max(i - 1, 0)]))
        u = unit(cross((0.0, 0.0, 1.0) if abs(along[2]) < 0.9 else (1.0, 0.0, 0.0), along))
        frames.append((p, scaled(u, radii[i]), scaled(cross(along, u), radii[i])))
    return frames


# --- Gloves ------------------------------------------------------------------

QUARTER = math.pi / 2


def limit(value):
    return min(max(value, 0.0), 1.0)


def palm(mirror):
    """The right one, if not mirrored. X points along the fingers, Y out of the back of the hand, Z to the thumb.
    The origin is the middle of the closed fist, the wrist is at (-8.2, 2.2, -0.2)."""
    s = Parts(mirror)
    s.outward = lambda x, y, z: (0.0, 1.0 if y > 2.0 else -1.0, 0.0)

    # The hand itself. Its front is slanted like the row of knuckles. The inside is worn smooth and darker.
    s.look(LEATHER, lambda x, y, z: 0.55 + 0.45 * limit((y - 0.6) / 2.4), lambda x, y, z: 0.45 - 0.25 * limit((y - 1.0) / 2.0), 0.12)
    rows = [(-9.6, 2.2, -0.2, 2.2, 2.8, 0.0), (-8.0, 2.2, -0.2, 2.1, 3.0, 0.0), (-6.0, 2.3, 0.1, 2.0, 3.6, 0.0), (-3.5, 2.6, 0.1, 1.85, 4.05, 0.04),
            (-1.2, 2.9, 0.0, 1.6, 4.1, 0.1), (0.4, 3.1, 0.0, 1.4, 4.0, 0.16), (1.4, 3.2, 0.0, 1.1, 3.75, 0.2), (1.9, 3.2, 0.0, 0.5, 3.3, 0.2)]
    table = [row[:5] for row in rows]
    slants = [(row[0], row[5], 0.0, 0.0, 0.0) for row in rows]
    hand = Cover(table, power=2.5, step=0.9, folds=[(-7.0, 2.4, 0.13, 0.9)], seed=0.7, lumps=0.04)

    def back(x, z, out=0.0):
        """On the back of the hand."""
        _, cy, cz, ry, rz = row_at(hand.rows, x)
        a = math.asin(max(min((z - cz) / rz, 0.98), -0.98))
        for _ in range(4):      # the outline is not quite an ellipse
            a += (z - hand.at(x, a)[2]) / rz
        px, py, pz = hand.at(x, a, out)
        return px + row_at(slants, x)[1] * (pz - cz), py, pz

    def skewed(points):
        return [(x + row_at(slants, x)[1] * z, y, z) for x, y, z in points]

    s.rings([skewed([hand.at(row[0], math.tau * (j + 0.5) / 20) for j in range(20)]) for row in hand.rows], [hand.middle(row[0]) for row in hand.rows])
    # From the wrist to the thumb
    a, b = (-6.6, 1.9, 2.0), (-1.5, -0.4, 4.2)
    way = sub(b, a)
    s.look(LEATHER, 0.82, 0.3, 0.1)
    s.sweep(tube_frames([add3(a, way, t) for t in (-0.18, 0.0, 0.18, 0.35, 0.58, 0.8, 1.0, 1.12, 1.18)], (0.7, 1.6, 1.78, 1.8, 1.62, 1.4, 1.22, 0.8, 0.25)), 14)
    s.look(LEATHER, 0.6, 0.35)
    s.dome((-2.0, 0.9, 2.9), (1.9, -0.75, 0.75), (0.25, 0.6, -0.1), (-0.25, 0.35, 0.95), 2.6, 12)       # leather between thumb and index finger

    # A worn patch on the inside, sewn on in two halves so that it can bend
    s.look(LEATHER, 0.5, 0.95, 0.15)
    s.dome((-5.1, 0.95, -0.4), (1.75, 0.0, 0.0), (0.0, 0.0, 3.0), (0.0, -0.55, 0.0), 3.4, 16)
    s.dome((-1.45, 1.1, -0.3), (1.75, 0.0, 0.0), (0.0, 0.0, 3.3), (0.0, -0.6, 0.0), 3.4, 16)
    s.look(WEB, 0.95, 0.3)
    for x, y, long, wide in ((-5.1, 0.47, 1.35, 2.5), (-1.45, 0.57, 1.35, 2.8)):
        s.stitches([(x - long, y, -0.35 - wide), (x - long, y, -0.35 + wide), (x + long, y, -0.35 + wide), (x + long, y, -0.35 - wide), (x - long, y, -0.35 - wide)], 0.3, 0.2, 0.05)

    # Seams along both edges and up between the fingers
    s.look(LEATHER, 0.4, 0.1)
    for a in (-QUARTER, QUARTER):
        s.cord(skewed(hand.line(-7.8, 1.0, a + 0.12, 0.02, 0.8)), 0.1)
    for z in (1.95, -0.05, -2.0):
        s.cord([back(x, z * (1.0 + 0.02 * x), 0.02) for x in (-6.2, -4.6, -3.0, -1.5, 0.0, 0.9)], 0.1)
    s.look(WEB, 0.9, 0.2)
    for z in (1.7, 2.2, -0.3, 0.2, -2.25, -1.75):
        s.stitches([back(x, z * (1.0 + 0.02 * x), 0.03) for x in (-6.0, -5.0, -4.0, -3.0, -2.0, -1.4)], 0.26, 0.2, 0.04)

    # Armor on the back: a rib over every bone, a cap on every knuckle, and a plate
    s.look(RUBBER, 0.95, lambda x, y, z: 0.15 + 0.5 * limit((y - 4.5) / 0.6), 0.12)
    for x, z, r in ((1.1, 2.95, 1.0), (1.5, 0.95, 1.05), (1.0, -1.05, 1.0), (0.2, -2.95, 0.9)):
        s.dome((x - 0.3, 4.1, z), (1.15, 0.0, 0.0), (0.0, 0.0, 0.84 * r), (0.0, 0.68, 0.0), 2.6, 10)
        for i in range(3):
            s.dome((x - 1.75 - 0.75 * i, back(max(x - 1.75 - 0.75 * i, -5.0), z * 0.98)[1] + 0.1, z * (0.98 - 0.02 * i)), (0.34, 0.0, 0.0), (0.0, 0.0, (0.72 - 0.06 * i) * r), (0.0, 0.34, 0.0), 2.8, 8)
    s.dome((-5.35, 4.25, 0.1), (1.45, 0.0, 0.0), (0.0, 0.0, 2.35), (0.0, 0.5, 0.0), 3.6, 18)
    s.look(PLATE, 0.8, 0.75)
    s.box(-5.35, 4.72, 0.1, 1.9, 0.3, 3.5, bevel=0.1)
    s.look(PLATE, 0.5, 0.3)
    for x in (-5.95, -4.75):
        for z in (-1.3, 1.5):
            s.dome((x, 4.9, z), (0.17, 0.0, 0.0), (0.0, 0.0, 0.17), (0.0, 0.1, 0.0), 2.4, 6)
    return s


# The wrist bends between the glove and the sleeve, so the cuff is no part of the hand. Origin of both: the wrist, X goes to the fingers. Left and right share them.

def cuff():
    """Points along the forearm and covers the end of the sleeve. Without a body one can look into it from behind."""
    table = [(-8.6, 0.0, 0.0, 4.35, 4.65), (-5.4, 0.0, 0.0, 3.8, 4.15), (-2.6, 0.0, 0.0, 3.15, 3.7), (-1.2, 0.0, 0.0, 2.95, 3.5), (-0.4, 0.0, 0.0, 2.55, 3.1)]
    c = Cover(table, step=0.7, folds=[(-5.6, 1.8, 0.16, 1.5)], seed=1.3, lumps=0.07)
    s = Parts().look(LEATHER, c.tone(lambda x, y, z: 0.85 if math.hypot(y, z) > 2.85 + max(-x - 1.2, 0.0) * 0.13 else 0.25, 0.4, 0.15), c.rubbed(lambda x, y, z: 0.2 + 0.5 * limit((-x - 7.6) / 1.0), 0.3, 0.15), 0.15)
    inside = [(-9.0, 4.2, 4.5, 0.0), (-9.1, 4.05, 4.35, 0.0), (-9.0, 3.9, 4.2, 0.0), (-5.4, 3.35, 3.7, 0.0), (-2.4, 2.65, 3.15, 0.0)]
    angles = [math.tau * (j + 0.5) / 22 for j in range(22)]
    s.rings([[c.at(row[0], a) for a in angles] for row in reversed(c.rows)] + [[(x, ry * math.cos(a), rz * math.sin(a)) for a in angles] for x, ry, rz, _ in inside],
            [c.middle(row[0]) for row in reversed(c.rows)] + [(row[0], 0.0, 0.0) for row in inside])
    # Hems and the seam along the side of the thumb
    s.look(LEATHER, 0.45, 0.5, 0.2)
    s.cord([c.at(-8.55, a, 0.03) for a in angles], 0.17, 4, closed=True)
    s.cord([c.at(-7.3, a, 0.0) for a in angles], 0.08, closed=True)
    s.cord(c.line(-8.4, -3.8, QUARTER + 0.35, 0.02, 0.5), 0.1)
    s.cord(c.line(-8.4, -3.8, -QUARTER - 0.35, 0.02, 0.5), 0.1)
    s.look(WEB, 0.9, 0.2)
    s.stitches([c.at(-7.65, a, 0.03) for a in angles + angles[:1]], 0.32, 0.22, 0.05)
    s.stitches([c.at(-8.0, a, 0.03) for a in angles + angles[:1]], 0.32, 0.22, 0.05)
    for a in (QUARTER + 0.25, QUARTER + 0.45, -QUARTER - 0.25, -QUARTER - 0.45):
        s.stitches(c.line(-7.2, -3.9, a, 0.03, 0.5), 0.28, 0.2, 0.045)
    # The strap that holds the glove, with a buckle on the back and its loose end behind it
    s.look(WEB, 0.75, 0.35, 0.1).strap(c, -3.7, -2.1, 0.2, 22)
    s.patch(c.at, (-3.6, -2.2), (0.35, 1.35), 0.42, (3, 6))
    s.look(LEATHER, 0.55, 0.5).patch(c.at, (-3.95, -1.85), (0.62, 0.8), 0.6, (3, 2))
    s.look(PLATE, 0.8, 0.8).buckle(c.outside(0.28), -2.9, 0.1, 2.1, 1.7, 0.15)
    return s


def wrist():
    """Soft folds that turn half of the way, so there is never a gap between glove and cuff."""
    table = [(-3.0, 0.0, 0.0, 0.9, 1.3), (-2.6, 0.0, 0.0, 2.0, 2.5), (-1.7, 0.0, 0.0, 2.75, 3.25), (-0.8, 0.0, 0.0, 2.6, 3.1), (0.2, 0.0, 0.0, 2.85, 3.45), (1.1, 0.0, 0.0, 2.55, 3.25),
             (2.0, 0.0, 0.0, 2.6, 3.5), (2.8, 0.0, 0.0, 2.1, 3.1), (3.2, 0.0, 0.0, 1.0, 1.6)]
    c = Cover(table, step=0.45, folds=[(0.0, 2.6, 0.12, 0.95)], seed=2.1, lumps=0.03)
    return Parts().look(LEATHER, c.tone(0.85, 0.6, 0.12), c.rubbed(0.15, 0.4, 0.12), 0.15).cover(c, 18)


def finger(length, radii, seed, tip=False):
    """A joint of a finger along +X with its back on +Y, the same for both hands. It starts and ends round, so that it can bend."""
    folds = [(0.3, 1.0, 0.05, 0.5)] + ([] if tip else [(length - 0.3, 1.0, 0.05, 0.5)])
    c = Cover(round_rows(*radii), power=2.15, step=0.55, folds=folds, seed=seed, lumps=0.015)
    ends = lambda x, y, z: 0.5 + 0.5 * limit(min(x + 0.2, length - x + (9.0 if tip else 0.0)) / 0.7)
    s = Parts()
    s.look(LEATHER, c.tone(ends, 0.5, 0.05), c.rubbed(lambda x, y, z: 0.25 + 0.5 * limit(-y / 0.8), 0.25, 0.05), 0.1)
    s.cover(c, 10)
    # Where the back and the inside are sewn together
    s.look(LEATHER, 0.45, 0.15)
    for a in (0.95, -0.95):
        s.cord(c.line(0.1, length - (0.25 if tip else 0.1), a, 0.0, 0.8), 0.065)
    s.look(WEB, 0.85, 0.2)
    for a in (0.72, -0.72):
        s.stitches(c.line(0.35, length - 0.4, a, 0.0, 0.4), 0.2, 0.17, 0.034)
    return s, c


def finger_a():
    s, _ = finger(4.4, [(-1.0, 0.15), (-0.8, 0.6), (-0.4, 0.9), (0.0, 1.0), (1.1, 0.97), (2.2, 0.93), (3.4, 0.95), (4.4, 0.98), (4.9, 0.8), (5.2, 0.5), (5.35, 0.15)], 0.4)
    s.look(RUBBER, 0.95, lambda x, y, z: 0.1 + 0.5 * limit((y - 0.95) / 0.25), 0.1)
    s.dome((1.55, 0.84, 0.0), (0.62, 0.0, 0.0), (0.0, 0.0, 0.66), (0.0, 0.34, 0.0), 2.8, 8)
    return s.dome((2.95, 0.83, 0.0), (0.68, 0.0, 0.0), (0.0, 0.0, 0.64), (0.0, 0.34, 0.0), 2.8, 8)


def finger_b():
    s, _ = finger(2.8, [(-0.9, 0.15), (-0.7, 0.55), (-0.35, 0.82), (0.0, 0.92), (0.7, 0.9), (1.4, 0.87), (2.2, 0.89), (2.8, 0.92), (3.25, 0.75), (3.55, 0.42), (3.68, 0.12)], 1.6)
    s.look(RUBBER, 0.95, lambda x, y, z: 0.1 + 0.5 * limit((y - 0.88) / 0.25), 0.1)
    return s.dome((1.4, 0.76, 0.0), (0.8, 0.0, 0.0), (0.0, 0.0, 0.6), (0.0, 0.34, 0.0), 2.8, 8)


def finger_c():
    """The tip, with a grip on the inside."""
    s, c = finger(2.4, [(-0.8, 0.15), (-0.6, 0.5), (-0.3, 0.76), (0.0, 0.86), (0.8, 0.86), (1.5, 0.82), (2.1, 0.72), (2.6, 0.5), (2.88, 0.25), (2.96, 0.08)], 2.9, tip=True)
    s.look(LEATHER, 0.45, 0.15)
    s.cord([c.at(2.15 + 0.62 * math.cos(1.15 * t), 0.95 * t, 0.0) for t in (-1.0, -0.5, 0.0, 0.5, 1.0)], 0.065)        # around the nail
    s.look(RUBBER, 0.95, 0.5, 0.1).dome((1.35, -0.42, 0.0), (1.2, 0.0, 0.0), (0.0, 0.0, 0.68), (0.0, -0.5, 0.0), 2.8, 12)
    for x in (0.8, 1.35, 1.9):
        s.dome((x, -0.88, 0.0), (0.1, 0.0, 0.0), (0.0, 0.0, 0.5), (0.0, -0.1, 0.0), 2.4, 6)
    return s


# --- Body --------------------------------------------------------------------
# Hips, waist and chest: X is forward, Z up, the origin is the joint. Arms and legs: X goes to the next joint, Z is the side of the knee
# or the elbow. Left and right share their meshes.

HIPS = [(-15.0, 0.0, 0.0, 2.0, 4.0), (-13.0, 0.0, 0.0, 6.5, 10.0), (-9.0, 0.0, 0.0, 9.6, 15.0), (-4.0, -0.3, 0.0, 11.0, 16.6), (2.0, -0.3, 0.0, 11.0, 16.2),
        (8.0, 0.0, 0.0, 10.2, 14.6), (12.0, 0.0, 0.0, 9.6, 13.8), (15.0, 0.0, 0.0, 8.5, 12.5), (16.0, 0.0, 0.0, 5.0, 8.0)]
CHEST = [(-8.6, 0.0, 0.0, 8.0, 12.0), (-8.0, 0.0, 0.0, 10.6, 14.7), (0.0, 0.4, 0.0, 11.4, 15.6), (8.0, 1.0, 0.0, 12.4, 17.0), (15.0, 0.6, 0.0, 11.9, 17.4),
         (20.0, 0.0, 0.0, 10.2, 15.6), (23.5, -0.5, 0.0, 8.2, 11.5), (26.0, -1.0, 0.0, 6.9, 8.2), (27.5, -1.0, 0.0, 6.0, 7.0)]
CHEST_COVER = Cover(CHEST, 'z', 2.4, 1.6, [(-4.0, 6.0, 0.35, 4.2), (13.0, 7.0, 0.2, 5.5)], 0.3, 0.12)


def hips():
    c = Cover(HIPS, 'z', 2.3, 1.7, [(-5.0, 7.0, 0.45, 3.6)], 1.1, 0.15)
    s = Parts().look(CLOTH, c.tone(1.0), c.rubbed(0.15), 0.1).cover(c, 21)
    s.outward = lambda x, y, z: (x, 0.5 * y, 0.0)
    # The fly, and the seams of two pockets that are cut into the front
    s.look(CLOTH, 0.5, 0.1)
    s.cord([c.at(z, 0.0, 0.02) for z in (7.4, 5.0, 2.5, 0.0, -2.5, -5.0, -7.5, -10.0)], 0.16)
    s.look(WEB, 0.7, 0.2).stitches([c.at(z, 0.13 * limit((z + 6.0) / 4.0), 0.03) for z in (7.4, 5.0, 2.5, 0.0, -2.5, -5.0, -6.0)], 0.4, 0.28, 0.06)
    for y in (-1, 1):
        s.look(CLOTH, 0.45, 0.1).cord([c.at(7.4 - 9.0 * t, y * (0.55 + 0.62 * t * t), 0.03) for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)], 0.18)
        s.look(WEB, 0.7, 0.2).stitches([c.at(7.2 - 9.0 * t, y * (0.48 + 0.62 * t * t), 0.03) for t in (0.0, 0.2, 0.4, 0.6, 0.8, 0.95)], 0.4, 0.28, 0.06)
    # The belt with its loops
    s.look(WEB, 0.6, 0.35, 0.1).strap(c, 7.7, 11.5, 0.75, 20)
    s.look(WEB, 0.85, 0.2)
    for z in (8.2, 11.0):
        s.stitches(c.ring(z, 0.78, 32), 0.45, 0.3, 0.05)
    s.look(CLOTH, 0.75, 0.5, 0.1)
    for a in (0.62, 1.35, 2.2):
        for y in (-1, 1):
            s.patch(c.at, (7.0, 12.0), (y * a - 0.055, y * a + 0.055), 1.05, (2, 1))
    s.look(PLATE, 0.8, 0.7).buckle(c.outside(0.85), 9.6, 0.0, 4.4, 5.0, 0.32)
    s.look(WEB, 0.55, 0.4).patch(c.at, (8.0, 11.2), (0.24, 0.5), 1.0, (3, 5))
    # A pouch on each side, with a lid and a button
    for y in (-1, 1):
        s.look(WEB, 0.6, 0.35, 0.2).box(1.0, y * 16.4, 1.6, 8.6, 4.4, 11.0, bevel=1.1)
        s.look(WEB, 0.8, 0.5, 0.15).box(1.0, y * 16.9, 5.6, 9.3, 4.7, 4.4, bevel=0.7)
        s.look(WEB, 1.0, 0.2)
        for z in (3.9, 7.0):
            s.stitches([(-3.2, y * 19.27, z), (5.2, y * 19.27, z)], 0.45, 0.3, 0.06)
        s.stitches([(5.68, y * 15.0, 7.0), (5.68, y * 18.8, 7.0)], 0.45, 0.3, 0.06)
        s.look(RUBBER, 0.9, 0.3).box(1.0, y * 17.0, 1.8, 2.4, 4.9, 11.6, bevel=0.2)
        s.look(PLATE, 0.8, 0.8).box(1.0, y * 19.4, 3.0, 3.2, 0.5, 1.5, bevel=0.15)
    return s


def waist():
    table = [(-9.0, 0.0, 0.0, 4.0, 7.0), (-7.5, 0.0, 0.0, 8.6, 12.4), (-3.0, 0.0, 0.0, 9.8, 13.6), (3.0, 0.0, 0.0, 9.8, 13.5), (7.0, 0.0, 0.0, 9.6, 13.3),
             (12.0, 0.0, 0.0, 8.8, 12.4), (14.0, 0.0, 0.0, 5.0, 8.0)]
    c = Cover(table, 'z', 2.3, 1.0, [(1.5, 8.0, 0.55, 3.4)], 0.9, 0.12)
    s = Parts().look(JACKET, c.tone(0.95), c.rubbed(0.15), 0.05).cover(c, 21)
    s.look(JACKET, 0.7, 0.4).patch(lambda z, a, out: c.at(z, a, out), (-6.0, 11.0), (-0.13, 0.13), 0.3, (10, 2))
    return s


def chest_surface(z, y, front, out=0.0):
    """A place on the chest, in front or at the back."""
    _, _, _, _, ry = row_at(CHEST_COVER.rows, z)
    a = math.asin(math.copysign(min(abs(y / ry), 1.0) ** (CHEST_COVER.power / 2), y))
    return CHEST_COVER.at(z, a if front > 0 else math.pi - a, out)


def ribbon(s, edges, thick):
    """A flat strap on a surface, from the points of its left and right edge."""
    frames = []
    points = [scaled(add3(a, b), 0.5) for a, b in edges]
    for i, (p, (a, b)) in enumerate(zip(points, edges)):
        side = scaled(sub(b, a), 0.5)
        out = unit(cross(sub(points[min(i + 1, len(points) - 1)], points[max(i - 1, 0)]), side))
        if dot(out, sub(p, (0.0, 0.0, 8.0))) < 0:
            out = scaled(out, -1.0)
        frames.append((add3(p, out, 0.3), side, scaled(out, thick)))
    width = max(math.sqrt(dot(sub(b, a), sub(b, a))) for a, b in edges)
    s.sweep(frames, 8, 4.0, size=width)
    # Yarn along both edges
    lines = [[add3(add3(p, side, t), out, 0.9) for p, side, out in frames] for t in (-0.78, 0.78)]
    kind, *others = s.looks[-1][1:]
    s.look(WEB, 1.0, 0.2)
    for line in lines:
        s.stitches(line, 0.42, 0.3, 0.055)
    return s.look(kind, *others)


def chest():
    c = CHEST_COVER

    def front(z, y, out):
        return chest_surface(z, y, 1, out)

    # The neck is closed and dark, because looking straight down shows it from above.
    s = Parts().look(JACKET, c.tone(lambda x, y, z: 0.25 if z > 26.5 else 1.0), c.rubbed(0.15), 0.05).cover(c, 21)
    s.outward = lambda x, y, z: (x, 0.4 * y, max(z - 18.0, 0.0))
    s.look(JACKET, 0.8, 0.45)
    turn = [math.tau * i / 30 for i in range(30)]
    s.cord([(-1.0 + 7.6 * math.cos(a), 8.6 * math.sin(a), 26.8 - 1.8 * math.cos(a)) for a in turn], 1.7, 8, closed=True)
    s.look(JACKET, 0.5, 0.2)
    s.cord([(-1.0 + 9.05 * math.cos(a), 10.05 * math.sin(a), 26.0 - 1.8 * math.cos(a)) for a in turn], 0.14, closed=True)
    s.look(WEB, 0.7, 0.2)
    s.stitches([(-1.0 + 8.0 * math.cos(a), 9.0 * math.sin(a), 28.5 - 1.8 * math.cos(a)) for a in turn + turn[:1]], 0.4, 0.28, 0.06)
    # A zipper under a flap, down the middle
    s.look(JACKET, 0.75, 0.4).patch(front, (-8.0, 22.0), (-1.7, 1.3), 0.35, (12, 2))
    s.look(WEB, 0.8, 0.2).stitches([front(-7.6 + 1.4 * i, -1.35, 0.38) for i in range(21)], 0.42, 0.3, 0.055)
    s.look(PLATE, 0.8, 0.6)
    s.cord([front(-7.6 + 1.4 * i, 1.55, 0.05) for i in range(21)], 0.17)
    # Two pockets with lids
    for y in (-1, 1):
        def pocket(z, v, out, y=y):
            return front(z, y * v, out)

        s.look(JACKET, 0.8, 0.4, 0.1).patch(pocket, (-5.6, 5.2), (3.2, 12.6), 0.4, (6, 6))
        s.look(JACKET, 0.95, 0.6, 0.05).patch(pocket, (2.2, 6.0), (2.9, 12.9), 0.75, (2, 6))
        s.look(WEB, 0.8, 0.2).outline(pocket, (2.2, 6.0), (2.9, 12.9), 0.78, (0.35, 0.35), length=0.42, gap=0.3, radius=0.055)
        s.outline(pocket, (-5.6, 2.4), (3.2, 12.6), 0.43, (0.35, 0.35), length=0.42, gap=0.3, radius=0.055)
        s.look(PLATE, 0.8, 0.5).button(pocket, 3.1, 4.4, 0.55, 0.95)
    # The harness
    s.look(WEB, 0.6, 0.35, 0.1)
    heights = (-7.6, -5.0, -2.5, 0.0, 2.5, 5.0, 8.0, 11.5, 15.0, 18.0, 20.0, 22.0)
    for y in (-8.0, 8.0):
        def across(z, side):
            return [chest_surface(z, y + v, side, 0.45 if side > 0 and z < 8.0 else 0.0) for v in (-2.1, 2.1)]

        edges = [across(z, 1) for z in heights] + [[(x, y - 2.1, 25.0), (x, y + 2.1, 24.6)] for x in (2.0, -3.0)]
        ribbon(s, edges + [across(z, -1) for z in reversed(heights)], 0.5)
    ribbon(s, [[chest_surface(z, y, 1, 0.35) for z in (9.7, 12.3)] for y in (-8.0, -5.0, -2.0, 2.0, 5.0, 8.0)], 0.45)
    s.look(PLATE, 0.8, 0.7)
    x = front(11.0, 0.0, 0.0)[0]
    s.box(x + 1.0, 0, 11.0, 0.8, 3.4, 3.2, bevel=0.25)
    s.look(PLATE, 0.6, 0.6).box(x + 1.45, 0, 11.0, 0.3, 1.9, 1.7, bevel=0.1)
    s.look(PLATE, 0.8, 0.7)
    for y in (-8, 8):
        x = front(13.6, y, 0.0)[0]
        s.box(x + 1.0, y, 13.6, 0.5, 5.0, 0.55, bevel=0.15).box(x + 1.0, y, 15.4, 0.5, 5.0, 0.55, bevel=0.15)
        for side in (-2.3, 2.3):
            s.box(x + 1.0, y + side, 14.5, 0.5, 0.5, 2.2, bevel=0.15)
    return s


def upper_arm():
    """29 cm from the shoulder to the elbow."""
    table = round_rows((-6.6, 1.0), (-5.6, 4.4), (-3.0, 6.2), (0.0, 6.7), (4.0, 6.5), (10.0, 5.7), (18.0, 5.1), (25.0, 4.9), (29.0, 4.8), (31.5, 3.9), (33.0, 2.0), (33.6, 0.5))
    c = Cover(table, step=1.2, folds=[(26.0, 9.0, 0.5, 3.1), (4.0, 6.0, 0.35, 3.8)], seed=0.5)
    s = Parts().look(JACKET, c.tone(1.0), c.rubbed(0.12), 0.05).cover(c, 16)
    s.look(JACKET, 0.5, 0.2).cord([c.at(1.2 - 1.4 * math.cos(a), a, 0.0) for a in (math.tau * i / 16 for i in range(16))], 0.17, closed=True)      # the sleeve is sewn on
    s.look(WEB, 0.8, 0.2).stitches([c.at(1.8 - 1.4 * math.cos(a), a, 0.03) for a in (math.tau * i / 16 for i in range(17))], 0.42, 0.3, 0.055)
    for a in (0.0, math.pi):
        s.look(JACKET, 0.5, 0.2).cord(c.line(2.0, 30.0, a, 0.0, 1.5), 0.13)
    s.look(WEB, 0.6, 0.35, 0.1).strap(c, 11.6, 14.2, 0.28)
    return s.look(PLATE, 0.8, 0.7).buckle(c.outside(0.35), 12.9, -QUARTER, 3.2, 2.6, 0.2)


def forearm():
    """26 cm from the elbow to the wrist. The end is round and disappears in the cuff of the glove."""
    table = round_rows((-4.6, 0.6), (-3.8, 2.6), (-2.0, 4.2), (0.0, 4.7), (4.0, 5.0), (9.0, 4.7), (15.0, 4.0), (20.0, 3.3), (24.0, 2.9), (26.0, 2.7), (28.0, 2.1), (29.0, 0.9))
    c = Cover(table, step=1.1, folds=[(3.0, 8.0, 0.5, 2.9), (15.5, 4.0, 0.3, 1.9)], seed=1.9)
    s = Parts().look(JACKET, c.tone(1.0), c.rubbed(0.15), 0.06).cover(c, 16)
    for a in (0.0, math.pi):
        s.look(JACKET, 0.5, 0.2).cord(c.line(0.0, 18.0, a, 0.0, 1.5), 0.12)
        s.look(WEB, 0.75, 0.2).stitches(c.line(1.0, 17.5, a + 0.07, 0.03), 0.4, 0.28, 0.05)
    # Leather over the elbow
    s.look(LEATHER, 0.6, 0.7, 0.2).patch(c.at, (-3.0, 7.5), (0.75, math.pi - 0.75), 0.35, (8, 6))
    s.look(WEB, 0.9, 0.2).outline(c.at, (-3.0, 7.5), (0.75, math.pi - 0.75), 0.36, (0.45, 0.1), length=0.4, gap=0.28, radius=0.055)
    # The sleeve can be made tighter
    s.look(WEB, 0.65, 0.35, 0.1).strap(c, 11.4, 13.2, 0.22)
    s.look(LEATHER, 0.6, 0.6).patch(c.at, (11.2, 13.4), (-1.9, -0.7), 0.42, (2, 4))
    return s.look(PLATE, 0.8, 0.6).button(c.at, 12.3, -0.95, 0.42, 0.62)


def ground(low, high):
    """How dusty the legs are, from one place to the other."""
    return lambda x, y, z: 0.08 + 0.47 * limit((x - low) / (high - low))


def thigh():
    """43 cm from the hip to the knee."""
    table = [(-9.0, 0.0, 0.0, 1.0, 1.0), (-7.5, 0.0, 0.0, 4.8, 4.8), (-4.0, 0.0, 0.0, 7.4, 7.7), (0.0, 0.0, 0.0, 8.0, 8.6), (8.0, 0.0, 0.0, 8.0, 8.5), (18.0, 0.0, 0.0, 7.3, 7.7),
             (28.0, 0.0, 0.0, 6.6, 6.8), (36.0, 0.0, 0.0, 6.1, 6.3), (43.0, 0.0, 0.0, 5.7, 5.8), (46.5, 0.0, 0.0, 4.5, 4.5), (48.4, 0.0, 0.0, 2.2, 2.2), (49.0, 0.0, 0.0, 0.5, 0.5)]
    c = Cover(table, step=1.3, folds=[(37.0, 10.0, 0.6, 3.5), (2.0, 9.0, 0.5, 4.3), (22.0, 8.0, 0.2, 5.0)], seed=0.2, lumps=0.13)
    dust = ground(20.0, 60.0)
    s = Parts().look(CLOTH, c.tone(1.0), c.rubbed(0.15), dust).cover(c, 17)
    # Seams on both sides
    for a in (-0.12, math.pi + 0.12):
        s.look(CLOTH, 0.5, 0.2, dust).cord(c.line(-3.0, 45.0, a, 0.0, 1.6), 0.15)
        s.look(WEB, 0.7, 0.2, dust)
        s.stitches(c.line(0.0, 44.0, a + (0.07 if a < 1.0 else -0.07), 0.03, 1.2), 0.45, 0.32, 0.055)
    # A pocket on the front, with a lid and two buttons
    u, v = (14.5, 27.5), (0.72, math.pi - 0.72)
    s.look(CLOTH, 0.88, 0.4, dust).patch(c.at, u, v, 0.45, (6, 7))
    s.look(CLOTH, 1.0, 0.6, dust).patch(c.at, (13.6, 18.4), (v[0] - 0.05, v[1] + 0.05), 0.85, (2, 7))
    s.look(WEB, 0.75, 0.2, dust)
    s.outline(c.at, (13.6, 18.4), (v[0] - 0.05, v[1] + 0.05), 0.88, (0.4, 0.06), length=0.45, gap=0.32, radius=0.06)
    s.outline(c.at, (18.0, 27.5), v, 0.48, (0.45, 0.06), length=0.45, gap=0.32, radius=0.06)
    s.look(PLATE, 0.8, 0.6)
    for a in (1.1, math.pi - 1.1):
        s.button(c.at, 17.3, a, 0.55, 1.05)
    # A strap above it, and cloth in two layers over the knee
    s.look(WEB, 0.6, 0.35, dust).strap(c, 8.4, 11.2, 0.32, 20)
    s.look(WEB, 0.65, 0.4, dust).patch(c.at, (8.6, 11.0), (1.0, 2.0), 0.62, (2, 4))
    s.look(PLATE, 0.8, 0.7).buckle(c.outside(0.55), 9.8, 2.05, 3.6, 3.0, 0.23)
    s.look(CLOTH, 0.8, 0.75, ground(10.0, 50.0)).patch(c.at, (33.0, 47.0), (0.45, math.pi - 0.45), 0.3, (9, 7))
    return s.look(WEB, 0.75, 0.2, dust).outline(c.at, (33.0, 47.0), (0.45, math.pi - 0.45), 0.33, (0.5, 0.08), length=0.45, gap=0.32, radius=0.055)


def laces(s, left, right, radius=0.13):
    """Across between two rows of eyelets, from both sides over each other."""
    s.look(PLATE, 0.8, 0.7)
    for p in left + right:
        s.sweep([(add3(p, (0.0, 0.0, 1.0), h), (r, 0.0, 0.0), (0.0, r, 0.0)) for h, r in ((-0.12, 0.33), (0.1, 0.27), (0.03, 0.12))], 6, size=0.5)
    s.look(WEB, 1.0, 0.3, 0.3)
    for i in range(len(left) - 1):
        for a, b, high in ((left[i], right[i + 1], 0.24), (right[i], left[i + 1], 0.42)):
            middle = add3(scaled(add3(a, b), 0.5), (0.0, 0.0, high + 0.1))
            s.cord([add3(a, (0.0, 0.0, 0.05)), middle, add3(b, (0.0, 0.0, 0.05))], radius, 4)
    return s


def shin():
    """41 cm from the knee to the ankle, with the shaft of the boot."""
    table = [(-5.5, 0.0, 0.0, 0.8, 0.8), (-4.5, 0.0, 0.0, 3.2, 3.2), (-2.5, 0.0, 0.0, 5.0, 5.1), (0.0, 0.0, 0.0, 5.7, 5.9), (6.0, 0.0, -0.5, 5.5, 6.1), (13.0, 0.0, -1.2, 5.7, 6.5),
             (18.0, 0.0, -1.1, 6.0, 6.7), (21.5, 0.0, -0.9, 6.3, 6.9), (24.0, 0.0, -0.8, 5.9, 6.5), (25.6, 0.0, -0.7, 4.9, 5.4), (30.0, 0.0, -0.3, 4.0, 4.4)]
    # The trousers are stuffed into the boots and hang over them a little
    c = Cover(table, step=1.1, folds=[(19.0, 7.0, 0.65, 2.7), (7.0, 6.0, 0.35, 3.3)], seed=2.6, lumps=0.13)
    dust = ground(-15.0, 34.0)
    s = Parts().look(CLOTH, c.tone(1.0), c.rubbed(0.15), dust).cover(c, 17)
    for a in (-0.12, math.pi + 0.12):
        s.look(CLOTH, 0.5, 0.2, dust).cord(c.line(-1.0, 23.5, a, 0.0, 1.4), 0.14)
        s.look(WEB, 0.7, 0.2, dust).stitches(c.line(0.0, 23.0, a + 0.07, 0.03), 0.45, 0.32, 0.055)
    # The knee: straps around the leg, a soft pad, and three shells over each other
    s.look(WEB, 0.6, 0.35, dust).strap(c, -1.9, -0.1, 0.3, 20).strap(c, 5.6, 7.4, 0.3, 20)
    s.look(PLATE, 0.8, 0.7)
    for a in (0.15, math.pi - 0.15):
        s.buckle(c.outside(0.38), 6.5, a, 2.4, 2.0, 0.18)
    s.look(RUBBER, 0.9, 0.35, dust).dome((1.2, 0.0, 5.0), (7.4, 0.0, 0.0), (0.0, 5.0, 0.0), (0.0, 0.0, 1.9), 3.0, 18)
    s.look(WEB, 0.8, 0.2, 0.3).stitches([(1.2 + 6.3 * math.cos(a), 4.25 * math.sin(a), 6.15) for a in (math.tau * i / 28 for i in range(29))], 0.42, 0.3, 0.06)
    s.look(RUBBER, 1.0, lambda x, y, z: 0.35 + 0.65 * limit((z - 7.0) / 0.9), 0.25)
    for x, long, wide, high in ((-2.6, 2.4, 3.3, 0.85), (5.2, 2.5, 3.2, 0.85), (1.2, 3.1, 3.9, 1.35)):
        s.dome((x, 0.0, 6.5), (long, 0.0, 0.0), (0.0, wide, 0.0), (0.0, 0.0, high), 3.2, 14)
    s.look(RUBBER, 0.7, 0.8, 0.2)
    for x in (-0.3, 1.2, 2.7):
        s.dome((x, 0.0, 7.8), (0.42, 0.0, 0.0), (0.0, 2.7, 0.0), (0.0, 0.0, 0.3), 2.8, 8)
    s.look(PLATE, 0.9, 0.8)
    for x in (-3.9, 6.5):
        for y in (-1.7, 1.7):
            s.button(lambda a, b, out: (a, b, 6.95 + out), x, y, 0.42, 0.3)

    # The shaft of the boot: a tongue under the laces, a padded edge, and a strap
    shaft = Cover([(23.6, 0.0, -0.8, 4.6, 5.2), (24.0, 0.0, -0.8, 5.5, 6.2), (32.0, 0.0, -0.3, 5.2, 5.7), (41.0, 0.0, 0.0, 5.1, 5.6), (43.8, 0.0, 0.0, 4.4, 4.8), (45.4, 0.0, 0.0, 2.4, 2.6)],
                  step=1.4, folds=[(39.0, 5.0, 0.3, 2.3)], seed=1.4, lumps=0.07)
    mud = ground(6.0, 50.0)
    s.look(LEATHER, shaft.tone(0.6), shaft.rubbed(0.3), mud).cover(shaft, 16)
    s.look(LEATHER, 0.42, 0.4, mud).strap(shaft, 24.0, 25.5, 0.35)
    s.look(LEATHER, 0.35, 0.2, mud)
    for a in (-0.35, math.pi + 0.35):
        s.cord(shaft.line(25.5, 42.0, a, 0.0, 1.6), 0.13)
    s.look(LEATHER, 0.4, 0.3, mud).patch(shaft.at, (24.6, 42.5), (1.28, math.pi - 1.28), 0.3, (8, 2))
    s.look(LEATHER, 0.55, 0.55, mud)
    for low, high in ((0.92, 1.3), (math.pi - 1.3, math.pi - 0.92)):
        s.patch(shaft.at, (25.8, 42.8), (low, high), 0.45, (8, 2))
        s.look(WEB, 0.7, 0.2, mud).outline(shaft.at, (25.8, 42.8), (low, high), 0.48, (0.35, 0.055), length=0.42, gap=0.3, radius=0.05).look(LEATHER, 0.55, 0.55, mud)
    places = (26.8, 28.8, 30.8, 36.2, 38.2, 40.2)
    laces(s, [shaft.at(x, math.pi - 1.11, 0.5) for x in places], [shaft.at(x, 1.11, 0.5) for x in places])
    s.look(WEB, 0.6, 0.4, mud).strap(shaft, 32.2, 34.6, 0.62)
    s.patch(shaft.at, (32.4, 34.4), (0.2, 1.0), 0.95, (2, 4))
    return s.look(PLATE, 0.8, 0.75).buckle(shaft.outside(0.8), 33.4, 1.02, 3.0, 2.4, 0.2)


SOLE = 0.55     # darker than the rest


def treads(s, rows, low):
    """Blocks along both edges of a sole: (x, half the width of the sole)."""
    for x, y in rows:
        for side in (-1, 1):
            s.box(x, side * (y - 0.75), low, 1.15, 1.9, 0.75, yaw=side * 12, size=0.8)


def boot():
    """The origin is the ankle, 9 cm above the ground. The toes are their own part, which bends at (12, 0, -7.5)."""
    table = [(-8.4, 0.0, -5.6, 1.2, 1.4), (-7.8, 0.0, -5.2, 3.2, 3.1), (-5.5, 0.0, -3.7, 4.3, 4.9), (-2.0, 0.0, -2.7, 4.7, 5.9), (2.0, 0.0, -3.0, 4.8, 5.5), (6.0, 0.0, -4.3, 4.8, 4.1),
             (10.0, 0.0, -5.3, 4.9, 3.1), (12.5, 0.0, -5.6, 4.85, 2.75), (14.2, 0.0, -5.8, 4.1, 2.2), (15.2, 0.0, -5.9, 2.0, 1.1)]
    c = Cover(table, step=1.2, folds=[(9.5, 3.5, 0.22, 1.7), (1.0, 3.5, 0.22, 2.2)], seed=0.8, lumps=0.05)

    def mud(x, y, z):
        return 0.30 + 0.45 * limit((-z - 3.0) / 4.0)

    s = Parts().look(LEATHER, c.tone(0.6), c.rubbed(0.3), mud).cover(c, 17)
    s.outward = lambda x, y, z: (0.0, y, z + 4.5)
    s.look(LEATHER, 0.55, 0.3, 0.3).pad((0.0, 0.0, 0.0), (5.1, 0.0, 0.0), (0.0, 4.9, 0.0), (0.0, 0.0, 5.0), 2.0, 12)
    # Tongue and laces over the instep, a cap over the heel
    s.look(LEATHER, 0.42, 0.35, 0.35).patch(c.at, (3.4, 12.0), (1.2, math.pi - 1.2), 0.25, (6, 3))
    s.look(LEATHER, 0.58, 0.6, 0.35)
    for low, high in ((0.72, 1.18), (math.pi - 1.18, math.pi - 0.72)):
        s.patch(c.at, (3.2, 11.2), (low, high), 0.4, (5, 2))
        s.look(WEB, 0.7, 0.2, 0.4).outline(c.at, (3.2, 11.2), (low, high), 0.43, (0.35, 0.07), length=0.4, gap=0.3, radius=0.05).look(LEATHER, 0.58, 0.6, 0.35)
    places = (4.4, 6.3, 8.2, 10.1)
    laces(s, [c.at(x, math.pi - 0.98, 0.45) for x in places], [c.at(x, 0.98, 0.45) for x in places])
    s.look(LEATHER, 0.45, 0.6, 0.55).patch(c.at, (-7.6, -2.6), (math.pi + 0.05, math.tau - 0.05), 0.3, (3, 5))
    for y in (0.0, math.pi):
        s.look(LEATHER, 0.35, 0.3, 0.5).cord([c.at(x, y + (0.35 if y == 0.0 else -0.35) * math.sin(0.35 * x), 0.02) for x in (-6.0, -4.0, -2.0, 0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0)], 0.13)
    # The sole: a rim with a seam, and blocks below it
    s.look(RUBBER, SOLE + 0.2, 0.4, 0.45)
    s.skin([(-9.0, 0.0, -7.75, 2.4, 0.35), (-8.4, 0.0, -7.75, 4.1, 0.45), (-5.0, 0.0, -7.75, 4.8, 0.45), (1.0, 0.0, -7.75, 4.7, 0.45), (6.0, 0.0, -7.75, 4.8, 0.45), (10.0, 0.0, -7.75, 5.25, 0.45),
            (12.8, 0.0, -7.75, 5.25, 0.45), (13.4, 0.0, -7.75, 4.7, 0.3)], sides=12, power=5.0)
    s.look(RUBBER, SOLE, 0.2, 0.5)
    s.skin([(-8.8, 0.0, -8.3, 2.3, 0.6), (-8.2, 0.0, -8.3, 3.7, 0.65), (-5.0, 0.0, -8.3, 4.3, 0.65), (1.0, 0.0, -8.3, 4.2, 0.65), (6.0, 0.0, -8.3, 4.3, 0.65), (10.0, 0.0, -8.3, 4.8, 0.65),
            (12.8, 0.0, -8.3, 4.8, 0.65), (13.3, 0.0, -8.3, 4.4, 0.5)], sides=12, power=5.0)
    treads(s, ((-6.8, 4.4), (-5.0, 4.75), (-3.2, 4.8), (4.4, 4.7), (6.2, 4.8), (8.0, 5.0), (9.8, 5.2), (11.6, 5.2)), -8.6)
    s.look(WEB, 0.75, 0.2, 0.5)
    for y in (-1, 1):
        s.stitches([(-7.8, y * 3.9, -7.28), (-5.0, y * 4.45, -7.28), (1.0, y * 4.4, -7.28), (6.0, y * 4.5, -7.28), (10.0, y * 4.95, -7.28), (12.6, y * 4.95, -7.28)], 0.42, 0.3, 0.06)
    return s


def toe():
    """The origin is where the toes bend, 1.5 cm above the ground."""
    c = Cover([(-2.6, 0.0, 1.9, 2.4, 1.4), (-2.0, 0.0, 1.9, 4.2, 2.3), (0.0, 0.0, 1.9, 4.95, 2.8), (4.0, 0.0, 1.6, 4.9, 2.7), (7.0, 0.0, 1.2, 4.3, 2.3), (9.2, 0.0, 0.8, 2.9, 1.6), (10.1, 0.0, 0.6, 1.3, 0.8)],
              step=1.0, folds=[(0.5, 1.9, 0.16, 1.2)], seed=1.0, lumps=0.03)
    s = Parts().look(LEATHER, c.tone(0.6, 0.45, 0.15), c.rubbed(0.35, 0.3, 0.15), lambda x, y, z: 0.35 + 0.35 * limit((1.6 - z) / 1.6)).cover(c, 17)
    s.outward = lambda x, y, z: (0.6 * max(x - 4.0, 0.0), y, z + 0.5)
    # A second layer over the toes. Steel shows where it is worn through.
    s.look(LEATHER, 0.62, lambda x, y, z: 0.5 + 0.5 * limit((x - 5.0) / 3.0), lambda x, y, z: 0.45 - 0.3 * limit((z - 1.5) / 2.0))
    s.patch(c.at, (2.9, 9.7), (-0.25, math.pi + 0.25), 0.28, (6, 11))
    s.look(WEB, 0.75, 0.3, 0.4)
    for x in (3.25, 3.65):
        s.stitches([c.at(x, 0.05 + (math.pi - 0.1) * i / 16, 0.3) for i in range(17)], 0.38, 0.26, 0.055)
    s.look(PLATE, 0.6, 0.7, 0.3).patch(c.at, (7.9, 9.3), (0.95, 1.9), 0.31, (3, 5))
    s.look(RUBBER, SOLE + 0.2, 0.5, 0.45)
    s.skin([(-1.6, 0.0, -0.25, 4.9, 0.35), (0.0, 0.0, -0.25, 5.3, 0.45), (4.0, 0.0, -0.25, 5.25, 0.45), (7.2, 0.0, -0.25, 4.65, 0.45), (9.6, 0.0, -0.25, 3.15, 0.45), (10.65, 0.0, -0.25, 1.5, 0.35)], sides=12, power=4.0)
    s.look(RUBBER, SOLE, 0.2, 0.5)
    s.skin([(-1.6, 0.0, -0.8, 4.5, 0.6), (0.0, 0.0, -0.8, 4.85, 0.65), (4.0, 0.0, -0.8, 4.8, 0.65), (7.2, 0.0, -0.8, 4.2, 0.65), (9.4, 0.0, -0.8, 2.8, 0.65), (10.3, 0.0, -0.8, 1.3, 0.5)], sides=12, power=4.0)
    treads(s, ((0.6, 5.2), (2.4, 5.25), (4.2, 5.15), (6.0, 4.9), (7.8, 4.3)), -1.1)
    s.look(WEB, 0.75, 0.2, 0.5)
    for y in (-1, 1):
        s.stitches([(-0.6, y * 4.95, 0.22), (2.0, y * 5.0, 0.22), (4.0, y * 4.95, 0.22), (7.2, y * 4.35, 0.22), (9.2, y * 3.1, 0.22)], 0.42, 0.3, 0.06)
    return s


# --- Lamp --------------------------------------------------------------------

GRIP_TILT = 30.0        # of the handle. A closed hand holds it like this when it points forward, see AStratumVRCharacter::LampGloveAngle


def hand_lamp():
    """Heavy hand lamp, 24 cm long. The origin is 9 cm above its feet, in line with the glass, which is its own mesh in front along +X.
    The hand is at (0, 0, 10.5), in the middle of the handle."""
    s = Parts().look(PAINT, 0.95, 0.45)
    s.turned([(3.9, -9.6), (4.6, -9.3), (4.6, 1.2), (5.3, 2.2), (7.3, 4.6), (7.6, 5.2), (7.6, 8.4)], 24, size=20)
    for x in (-7.8, -6.4, -5.0, -3.6):
        s.turned([(4.5, x - 0.3), (5.1, x - 0.2), (5.1, x + 0.2), (4.5, x + 0.3)], 24, size=0.8)
    # The cap over the battery
    s.look(RUBBER, 0.9, 0.3).turned([(0.0, -12.5), (3.5, -12.5), (4.25, -11.9), (4.25, -9.7), (3.8, -9.6)], 24)
    for i in range(12):
        a = math.tau * i / 12
        s.box(-10.8, 4.2 * math.cos(a), 4.2 * math.sin(a), 1.7, 0.5, 0.6, roll=-math.degrees(a), size=0.5, bevel=0.12)
    # Front ring with a seat for the glass, screws, and bars that protect it
    s.look(PLATE, 0.9, 0.6)
    s.turned([(7.5, 8.4), (8.1, 8.6), (8.1, 10.7), (7.8, 11.0), (6.2, 11.0), (5.6, 10.2), (5.45, 8.7), (0.0, 8.5)], 24, size=16)
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        s.tube(11.05, 7.0 * math.cos(a), 7.0 * math.sin(a), 0.42, 0.4, 6, pitch=90)
    for y in (-2.6, 2.6):
        s.path([(10.8, y, -6.3), (11.7, y, -4.6), (12.15, y, -1.6), (12.15, y, 1.6), (11.7, y, 4.6), (10.8, y, 6.3)], 0.3, 6)
    s.path([(10.8, -6.8, 0), (11.8, -4.8, 0), (12.35, -1.8, 0), (12.35, 1.8, 0), (11.8, 4.8, 0), (10.8, 6.8, 0)], 0.3, 6)
    # A frame that carries the handle over the body
    c, d = math.cos(math.radians(GRIP_TILT)), math.sin(math.radians(GRIP_TILT))

    def at(t):
        return t * c, 0.0, 10.5 + t * d

    s.path([(-9.0, 0, 3.0), (-8.8, 0, 5.0), (-7.8, 0, 6.4), (-6.2, 0, 7.2), at(-5.0), at(5.0), (5.9, 0, 13.3), (6.9, 0, 12.6), (7.2, 0, 11.2), (7.2, 0, 6.5)], 0.8, 10, size=8)
    s.turned([(4.4, -9.4), (4.95, -9.3), (4.95, -8.4), (4.4, -8.3)], 24, size=1.5)
    # Tape or rubber around it, worn by many hands
    s.look(RUBBER, 0.95, 0.4)
    steps = 12
    s.sweep(tube_frames([at(-4.5 + 9.0 * i / steps) for i in range(steps + 1)], [0.85 if i in (0, steps) else 1.42 if i % 2 else 1.3 for i in range(steps + 1)]), 12, size=4)
    # Feet
    s.box(-7.4, 0, -6.6, 2.2, 7.0, 4.8, bevel=0.5)
    s.box(5.9, 0, -8.0, 2.2, 8.6, 2.0, bevel=0.4)
    # The cable from the battery to the lamp, the switch, and a plate without a name
    s.path([(-11.2, 2.6, -2.8), (-10.2, 4.2, -3.5), (-8.5, 4.5, -3.6), (0.0, 4.2, -3.2), (3.2, 5.0, -3.7), (5.6, 5.9, -4.3)], 0.36, 8)
    s.box(-11.0, 0, 4.45, 1.7, 1.5, 0.9, bevel=0.2)
    s.look(PLATE, 1.0, 0.8).box(-0.9, -4.5, 0.4, 3.6, 0.5, 2.4, bevel=0.12)
    s.tube(4.45, 0, 13.85, 0.5, 1.0, 8, pitch=-GRIP_TILT)
    return s, Shape().box(-0.8, 0, 2.2, 23.5, 15, 22.4)


def lamp_glass():
    """Slightly round, so that it shines like a lens. It lies in the front ring of the lamp."""
    return Parts().turned([(5.5, 8.75), (5.5, 9.6), (5.0, 9.95), (3.8, 10.2), (2.0, 10.38), (0.0, 10.45)], 24, smooth=True)


# --- Build -------------------------------------------------------------------

if __name__ != 'build_kit_player':        # build_kit_chain.py and build_kit_ring.py only want its cloth: player_material() and Parts
    meshes = {}

    def add(name, shape, mat, **options):
        shape, hull = shape if isinstance(shape, tuple) else (shape, None)
        options.setdefault('lod_scale', 1.0)
        meshes[name] = static_mesh(name, shape, mat, hull, **options)

    # Color, roughness, metallic, and the same three where it is worn
    player = player_material('M_Player', [
        ((0.036, 0.034, 0.030), 0.95, 0.0, (0.072, 0.068, 0.060), 0.92, 0.0, (0.018, 0.05, 0.025, 0.0)),     # canvas of the trousers
        ((0.016, 0.016, 0.017), 0.62, 0.0, (0.045, 0.044, 0.042), 0.82, 0.0, (0.0, 0.06, 0.0, 0.0)),        # rubber
        ((0.075, 0.078, 0.080), 0.50, 0.6, (0.260, 0.255, 0.240), 0.38, 0.9, (0.0, 0.02, 0.0, 1.0)),        # plates and buckles
        ((0.056, 0.044, 0.033), 0.70, 0.0, (0.098, 0.077, 0.057), 0.62, 0.0, (0.0, 0.08, 0.025, 0.0)),       # leather
        ((0.024, 0.028, 0.032), 0.93, 0.0, (0.055, 0.060, 0.064), 0.90, 0.0, (0.014, 0.05, 0.03, 0.0)),     # the jacket
        ((0.044, 0.043, 0.036), 0.90, 0.0, (0.090, 0.086, 0.074), 0.92, 0.0, (0.022, 0.03, 0.0, 0.0)),      # webbing, laces and yarn
    ], rim=0.004)
    enamel = player_material('M_Player_Lamp', [
        ((0.105, 0.118, 0.100), 0.45, 0.0, (0.190, 0.180, 0.165), 0.45, 0.8, (0.0, 0.02, 0.0, 0.35)),       # paint, bare metal where it came off
        ((0.016, 0.016, 0.017), 0.62, 0.0, (0.045, 0.044, 0.042), 0.80, 0.0, (0.0, 0.06, 0.0, 0.0)),        # rubber
        ((0.150, 0.150, 0.145), 0.42, 0.8, (0.360, 0.350, 0.330), 0.32, 0.9, (0.0, 0.02, 0.0, 1.0)),        # steel
    ], rim=0.0)

    # Always close to the eyes, so they have no LODs
    for key, shape in (('Palm_L', palm(True)), ('Palm_R', palm(False)), ('Finger_A', finger_a()), ('Finger_B', finger_b()), ('Finger_C', finger_c()), ('Cuff', cuff()), ('Wrist', wrist()),
                       ('Hips', hips()), ('Waist', waist()), ('Chest', chest()), ('UpperArm', upper_arm()), ('Forearm', forearm()),
                       ('Thigh', thigh()), ('Shin', shin()), ('Boot', boot()), ('Toe', toe())):
        add(f'SM_Player_{key}', shape, player, lods=False)
    # The names of the lamp are the ones that the maps, the pickups and the hand in VR already use.
    add('SM_Lamp', hand_lamp(), enamel)
    add('SM_Lamp_Glass', lamp_glass(), existing('M_Sphere'), lods=False)

    RESULT = report(meshes)
