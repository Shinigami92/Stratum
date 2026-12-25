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

# Vertex colors: red is the shade, green the kind of surface, blue how worn the part is. The clouds are projected from three sides,
# so the meshes need no UVs. Nothing here depends on the instance: the parts of one hand must have the same shade.
PLAYER = '''
const float3 Colors[4] = { COLORS };
const float3 Bares[4] = { BARES };
const float4 Values[4] = { VALUES };       // roughness, metallic, and the same where it is worn
int kind = int(round(saturate(Vertex.g) * 3.0));
float3 side = cross(ddx(Pos), ddy(Pos));
side = side * side + float3(0.0, 0.0, 1e-20);      // tiny numbers close to the eyes, and none at all in a pixel at an edge
side /= side.x + side.y + side.z;
float3 p = Pos / 16.0;
float3 clouds = Texture2DSample(Clouds, CloudsSampler, p.yz).rgb * side.x + Texture2DSample(Clouds, CloudsSampler, p.xz + 0.37).rgb * side.y
    + Texture2DSample(Clouds, CloudsSampler, p.xy + 0.71).rgb * side.z;
float worn = smoothstep(0.62, 0.38, clouds.r + 0.5 * (1.0 - Vertex.b)) * saturate(4.0 * Vertex.b);
Rough = saturate(lerp(Values[kind].x, Values[kind].z, worn) + 0.25 * (clouds.b - 0.5));
Metal = lerp(Values[kind].y, Values[kind].w, worn);
// Just enough to know where the own hands are when there is no light at all
float facing = saturate(dot(normalize(Parameters.TangentToWorld[2]), -normalize(Parameters.WorldPosition_CamRelative)));
Glow = float3(0.7, 0.85, 1.0) * RIM * pow(1.0 - facing, 3.0);
return lerp(Colors[kind], Bares[kind], worn) * lerp(0.75, 1.25, clouds.g) * Vertex.r;
'''


def player_material(name, kinds, rim):
    """`kinds`: up to four of (color, roughness, metallic, worn color, worn roughness, worn metallic)."""
    kinds = (kinds + kinds[-1:] * 3)[:4]
    mat, node = new_material(name)
    code = PLAYER.replace('COLORS', ', '.join('float3({}, {}, {})'.format(*k[0]) for k in kinds))
    code = code.replace('BARES', ', '.join('float3({}, {}, {})'.format(*k[3]) for k in kinds))
    code = code.replace('VALUES', ', '.join(f'float4({k[1]}, {k[2]}, {k[4]}, {k[5]})' for k in kinds)).replace('RIM', str(rim))

    # The vertex shader has the position for free
    position = node(unreal.MaterialExpressionVertexInterpolator, -900, 100)
    if not mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1100, 100), '', position, ''):
        raise RuntimeError('Local position was not connected')
    clouds = lib.load_asset(f'{kit_lib.TEXTURES}/T_Noise')
    if not clouds:
        raise RuntimeError('T_Noise is missing. Run build_textures.py first.')
    outputs = []
    for key, kind in (('Rough', 'FLOAT1'), ('Metal', 'FLOAT1'), ('Glow', 'FLOAT3')):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', getattr(unreal.CustomMaterialOutputType, f'CMOT_{kind}'))
        outputs.append(output)
    look = custom(node, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, outputs, Pos=(position, ''),
                  Vertex=(node(unreal.MaterialExpressionVertexColor, -900, 300), ''),
                  Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 500, texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
    properties = unreal.MaterialProperty
    for output, prop in (('', properties.MP_BASE_COLOR), ('Rough', properties.MP_ROUGHNESS), ('Metal', properties.MP_METALLIC), ('Glow', properties.MP_EMISSIVE_COLOR)):
        if not mel.connect_material_property(look, output, prop):
            raise RuntimeError(f'{name}: {output or "color"} was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


# --- Building smooth parts ---------------------------------------------------

CLOTH, RUBBER, PLATE, LEATHER = range(4)
PAINT = 0       # the lamp has its own material and no cloth


def add3(a, b, t=1.0):
    return a[0] + b[0] * t, a[1] + b[1] * t, a[2] + b[2] * t


def scaled(a, t):
    return a[0] * t, a[1] * t, a[2] * t


def stored(value):
    """Vertex colors are stored as sRGB. With this the material gets exactly `value`."""
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


class Parts(Shape):
    """A Shape for small, round things that are seen from close up. look() says what the parts after it are made of."""

    def __init__(self, mirror=False):
        super().__init__()
        self.looks = []
        self.side = -1.0 if mirror else 1.0     # everything is given for the right hand
        self.look(CLOTH)

    def look(self, kind, shade=1.0, worn=0.0):
        """`shade` is a number or a function of x, y and z. `worn` goes from 0 to 1."""
        self.looks.append((len(self.parts), kind, shade, worn))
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
            _, kind, shade, worn = [look for look in self.looks if look[0] <= i][-1]
            for v in range(len(colors), kit_lib.QUERIES.get_vertex_count(m)):
                value = shade
                if callable(shade):
                    p = kit_lib.QUERIES.get_vertex_position(m, v)[0]
                    value = shade(p.x, p.y * self.side, p.z)
                colors.append(unreal.LinearColor(stored(min(max(value, 0.0), 1.0)), stored(kind / 3), stored(worn), 1))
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

    def skin(self, table, axis='x', sides=14, power=2.3, hollow=False):
        return self.sweep([frame(row, axis) for row in table], sides, power, hollow)

    def band(self, table, start, end, out, axis='x', sides=14, power=2.3):
        """A strap around a part that was made with the same table."""
        rows = []
        for at, more in ((start, -0.1), (start, out), (end, out), (end, -0.1)):
            t, a, b, ra, rb = row_at(table, at)
            rows.append((t + (0.12 if more > 0 and at == start else -0.12 if more > 0 else 0.0), a, b, ra + more, rb + more))
        return self.sweep([frame(row, axis) for row in rows], sides, power, size=end - start)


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


def round_rows(*rows):
    """(place, radius) for round parts."""
    return [(t, 0.0, 0.0, r, r) for t, r in rows]


def folds(table, start, end, count, depth):
    """Cloth that lies in folds around a joint."""
    steps = 4 * count
    rows = [row for row in table if not start <= row[0] <= end]
    for i in range(steps + 1):
        t, a, b, ra, rb = row_at(table, start + (end - start) * i / steps)
        more = -depth * math.cos(math.tau * i / 4) * math.sin(math.pi * i / steps)
        rows.append((t, a, b, ra + more, rb + more))
    return sorted(rows)


def tube_frames(points, radii):
    """Rings across a line of points."""
    frames = []
    for i, p in enumerate(points):
        along = unit(sub(points[min(i + 1, len(points) - 1)], points[max(i - 1, 0)]))
        u = unit(cross((0.0, 0.0, 1.0) if abs(along[2]) < 0.9 else (1.0, 0.0, 0.0), along))
        frames.append((p, scaled(u, radii[i]), scaled(cross(along, u), radii[i])))
    return frames


# --- Gloves ------------------------------------------------------------------

def palm(mirror):
    """The right one, if not mirrored. X points along the fingers, Y out of the back of the hand, Z to the thumb.
    The origin is the middle of the closed fist, the wrist is at (-8.2, 2.2, -0.2)."""
    s = Parts(mirror)

    # The hand itself. Its front is slanted like the row of knuckles.
    s.look(LEATHER, lambda x, y, z: 0.62 + 0.38 * min(max((y - 0.6) / 2.4, 0.0), 1.0), 0.25)
    rows = [(-9.6, 2.2, -0.2, 2.2, 2.8, 0.0), (-8.0, 2.2, -0.2, 2.1, 3.0, 0.0), (-6.0, 2.3, 0.1, 2.0, 3.6, 0.0), (-3.5, 2.6, 0.1, 1.85, 4.05, 0.04),
            (-1.2, 2.9, 0.0, 1.6, 4.1, 0.1), (0.4, 3.1, 0.0, 1.4, 4.0, 0.16), (1.4, 3.2, 0.0, 1.1, 3.75, 0.2), (1.9, 3.2, 0.0, 0.5, 3.3, 0.2)]
    s.sweep([((x, cy, cz), (0.0, ry, 0.0), (slant * rz, 0.0, rz)) for x, cy, cz, ry, rz, slant in rows], 16, 2.5)
    # From the wrist to the thumb
    a, b = (-6.6, 1.9, 2.0), (-1.5, -0.4, 4.2)
    way = sub(b, a)
    s.look(LEATHER, 0.85, 0.25)
    s.sweep(tube_frames([add3(a, way, t) for t in (-0.18, 0.0, 0.35, 0.8, 1.0, 1.12, 1.18)], (0.7, 1.6, 1.8, 1.4, 1.22, 0.8, 0.25)), 12)

    # Grip on the inside, armor on the back
    s.look(RUBBER, 0.9, 0.3)
    s.pad((-3.3, 1.05, -0.3), (3.5, 0.0, 0.0), (0.0, 0.0, 3.2), (0.0, 0.6, 0.0), 3.0)
    s.pad((-3.2, 4.4, 0.0), (2.6, 0.0, 0.0), (0.0, 0.0, 2.8), (0.0, 0.6, 0.0), 3.5)
    for x, z, r in ((1.1, 2.95, 1.0), (1.5, 0.95, 1.05), (1.0, -1.05, 1.0), (0.2, -2.95, 0.9)):
        s.pad((x - 0.3, 4.15, z), (1.15, 0.0, 0.0), (0.0, 0.0, 0.85 * r), (0.0, 0.62, 0.0), 2.8, 10)
    s.look(PLATE, 1.0, 0.7)
    s.box(-3.3, 4.98, 0.0, 2.7, 0.34, 3.1, bevel=0.12)

    return s


# The wrist bends between the glove and the sleeve, so the cuff is no part of the hand. Origin of both: the wrist, X goes to the fingers. Left and right share them.

def cuff():
    """Points along the forearm and covers the end of the sleeve. Without a body one can look into it from behind."""
    table = [(-8.6, 0.0, 0.0, 4.35, 4.65), (-5.4, 0.0, 0.0, 3.8, 4.15), (-2.6, 0.0, 0.0, 3.15, 3.7), (-1.2, 0.0, 0.0, 2.95, 3.5), (-0.4, 0.0, 0.0, 2.55, 3.1)]
    s = Parts().look(LEATHER, lambda x, y, z: 0.8 if math.hypot(y, z) > 2.9 + max(-x - 1.2, 0.0) * 0.13 else 0.25, 0.2)
    s.skin(table[::-1] + [(-9.1, 0.0, 0.0, 4.25, 4.55), (-9.0, 0.0, 0.0, 3.9, 4.2), (-5.4, 0.0, 0.0, 3.4, 3.75), (-2.4, 0.0, 0.0, 2.7, 3.2)], sides=18, hollow=True)
    s.look(RUBBER, 0.9, 0.2)
    s.band(table, -8.4, -7.2, 0.18, sides=18)
    s.band(table, -3.6, -2.1, 0.3, sides=18)
    s.look(PLATE, 1.0, 0.8)
    s.box(-2.9, 3.75, 0.2, 1.9, 0.42, 1.8, bevel=0.13)
    s.box(-2.9, 3.55, -2.1, 1.0, 0.3, 1.1, roll=-28, bevel=0.1)
    return s


def wrist():
    """Soft folds that turn half of the way, so there is never a gap between glove and cuff."""
    table = [(-3.0, 0.0, 0.0, 0.9, 1.3), (-2.6, 0.0, 0.0, 2.0, 2.5), (-1.7, 0.0, 0.0, 2.75, 3.25), (-0.8, 0.0, 0.0, 2.6, 3.1), (0.2, 0.0, 0.0, 2.85, 3.45), (1.1, 0.0, 0.0, 2.55, 3.25),
             (2.0, 0.0, 0.0, 2.6, 3.5), (2.8, 0.0, 0.0, 2.1, 3.1), (3.2, 0.0, 0.0, 1.0, 1.6)]
    return Parts().look(LEATHER, lambda x, y, z: 0.55 + 0.3 * min(max(math.hypot(y / 2.6, z / 3.2) - 0.9, 0.0) / 0.2, 1.0), 0.2).skin(table, sides=18)


def finger(length, radii, kind_pad, tip=False):
    """A joint of a finger along +X with its back on +Y, the same for both hands. It starts and ends round, so that it can bend."""
    s = Parts()
    s.look(LEATHER, lambda x, y, z: 0.55 + 0.45 * min(max(min(x + 0.2, length - x + (9.0 if tip else 0.0)) / 0.7, 0.0), 1.0), 0.25)
    s.skin(round_rows(*radii), sides=12)
    c, u, v, w = kind_pad
    s.look(RUBBER, 0.95, 0.35).pad(c, (u, 0.0, 0.0), (0.0, 0.0, v), (0.0, w, 0.0), 2.8, 10)
    return s


def finger_a():
    return finger(4.4, [(-1.0, 0.15), (-0.8, 0.6), (-0.4, 0.9), (0.0, 1.0), (1.1, 0.97), (2.2, 0.93), (3.4, 0.95), (4.4, 0.98), (4.9, 0.8), (5.2, 0.5), (5.35, 0.15)],
                  ((2.3, 0.82, 0.0), 1.35, 0.72, 0.36))


def finger_b():
    return finger(2.8, [(-0.9, 0.15), (-0.7, 0.55), (-0.35, 0.82), (0.0, 0.92), (0.7, 0.9), (1.4, 0.87), (2.2, 0.89), (2.8, 0.92), (3.25, 0.75), (3.55, 0.42), (3.68, 0.12)],
                  ((1.4, 0.76, 0.0), 0.85, 0.64, 0.32))


def finger_c():
    """The tip, with a grip on the inside."""
    return finger(2.4, [(-0.8, 0.15), (-0.6, 0.5), (-0.3, 0.76), (0.0, 0.86), (0.8, 0.86), (1.5, 0.82), (2.1, 0.72), (2.6, 0.5), (2.88, 0.25), (2.96, 0.08)],
                  ((1.35, -0.42, 0.0), 1.2, 0.68, 0.52), tip=True)


# --- Body --------------------------------------------------------------------
# Hips, waist and chest: X is forward, Z up, the origin is the joint. Arms and legs: X goes to the next joint, Z is the side of the knee
# or the elbow. Left and right share their meshes.

HIPS = [(-15.0, 0.0, 0.0, 2.0, 4.0), (-13.0, 0.0, 0.0, 6.5, 10.0), (-9.0, 0.0, 0.0, 9.6, 15.0), (-4.0, -0.3, 0.0, 11.0, 16.6), (2.0, -0.3, 0.0, 11.0, 16.2),
        (8.0, 0.0, 0.0, 10.2, 14.6), (12.0, 0.0, 0.0, 9.6, 13.8), (15.0, 0.0, 0.0, 8.5, 12.5), (16.0, 0.0, 0.0, 5.0, 8.0)]
CHEST = [(-8.6, 0.0, 0.0, 8.0, 12.0), (-8.0, 0.0, 0.0, 10.6, 14.7), (0.0, 0.4, 0.0, 11.4, 15.6), (8.0, 1.0, 0.0, 12.4, 17.0), (15.0, 0.6, 0.0, 11.9, 17.4),
         (20.0, 0.0, 0.0, 10.2, 15.6), (23.5, -0.5, 0.0, 8.2, 11.5), (26.0, -1.0, 0.0, 6.9, 8.2), (27.5, -1.0, 0.0, 6.0, 7.0)]
CHEST_POWER = 2.4


def hips():
    s = Parts().skin(HIPS, 'z', 18)
    s.look(RUBBER, 0.9, 0.2).band(HIPS, 7.6, 11.6, 0.8, 'z', 18)
    s.look(PLATE, 1.0, 0.5).box(11.0, 0, 9.6, 1.2, 5.2, 4.4, bevel=0.35)
    for y in (-1, 1):
        s.look(CLOTH, 0.8).box(1.0, y * 16.4, 2.0, 9.0, 4.6, 11.5, bevel=1.2)
        s.look(LEATHER, 0.6, 0.3).box(1.0, y * 16.9, 6.6, 9.6, 4.8, 3.6, bevel=0.8)
    return s


def waist():
    table = [(-9.0, 0.0, 0.0, 4.0, 7.0), (-7.5, 0.0, 0.0, 8.6, 12.4), (-3.0, 0.0, 0.0, 9.8, 13.6), (3.0, 0.0, 0.0, 9.8, 13.5), (7.0, 0.0, 0.0, 9.6, 13.3),
             (12.0, 0.0, 0.0, 8.8, 12.4), (14.0, 0.0, 0.0, 5.0, 8.0)]
    return Parts().look(CLOTH, 0.9).skin(folds(table, -4.0, 7.0, 3, 0.4), 'z', 18)


def chest_surface(z, y, front):
    """Where the surface of the chest is, in front or at the back."""
    _, cx, _, rx, ry = row_at(CHEST, z)
    return cx + front * rx * max(1 - abs(y / ry) ** CHEST_POWER, 0.0) ** (1 / CHEST_POWER)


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
    return s.sweep(frames, 8, 4.0, size=width)


def chest():
    # The neck is closed and dark, because looking straight down shows it from above.
    s = Parts().look(CLOTH, lambda x, y, z: 0.25 if z > 26.5 else 0.95).skin(CHEST, 'z', 20, CHEST_POWER)
    s.look(LEATHER, 0.6, 0.2)
    ring = [math.tau * i / 24 for i in range(-13, 13)]       # closed at the back, a little more than once around
    s.path([(-1.0 + 7.6 * math.cos(a), 8.6 * math.sin(a), 26.8 - 1.8 * math.cos(a)) for a in ring], 1.8, 10)
    s.look(RUBBER, 0.9, 0.2)
    heights = (-7.6, -4.0, 0.0, 4.0, 8.0, 11.5, 15.0, 18.0, 20.0, 22.0)
    for y in (-8.0, 8.0):
        def across(z, front):
            return [(chest_surface(z, y + side, front), y + side, z) for side in (-2.1, 2.1)]

        edges = [across(z, 1) for z in heights] + [[(x, y - 2.1, 25.0), (x, y + 2.1, 24.6)] for x in (2.0, -3.0)]
        ribbon(s, edges + [across(z, -1) for z in reversed(heights)], 0.5)
    ribbon(s, [[(chest_surface(z, y, 1), y, z) for z in (9.7, 12.3)] for y in (-8.0, -5.0, -2.0, 2.0, 5.0, 8.0)], 0.45)
    s.look(PLATE, 1.0, 0.6).box(chest_surface(11.0, 0.0, 1) + 0.6, 0, 11.0, 0.9, 3.6, 3.4, bevel=0.25)
    for y in (-8, 8):
        s.box(chest_surface(3.0, 8.0, 1) + 0.7, y, 3.0, 1.0, 4.8, 2.0, bevel=0.3)
    return s


def upper_arm():
    """29 cm from the shoulder to the elbow."""
    table = round_rows((-6.6, 1.0), (-5.6, 4.4), (-3.0, 6.2), (0.0, 6.7), (4.0, 6.5), (10.0, 5.7), (18.0, 5.1), (25.0, 4.9), (29.0, 4.8), (31.5, 3.9), (33.0, 2.0), (33.6, 0.5))
    s = Parts().look(CLOTH, 0.95).skin(folds(table, 19.0, 29.0, 3, 0.3))
    return s.look(RUBBER, 0.9, 0.2).band(table, 11.0, 13.2, 0.3)


def forearm():
    """26 cm from the elbow to the wrist. The end is round and disappears in the cuff of the glove."""
    table = round_rows((-4.6, 0.6), (-3.8, 2.6), (-2.0, 4.2), (0.0, 4.7), (4.0, 5.0), (9.0, 4.7), (15.0, 4.0), (20.0, 3.3), (24.0, 2.9), (26.0, 2.7), (28.0, 2.1), (29.0, 0.9))
    s = Parts().look(CLOTH, 0.95).skin(folds(table, 2.0, 10.0, 2, 0.3))
    s.look(RUBBER, 0.9, 0.5).pad((-0.5, 0.0, 4.0), (4.8, 0.0, 0.0), (0.0, 3.4, 0.0), (0.0, 0.0, 1.5), 3.0)
    return s.look(RUBBER, 0.9, 0.2).band(table, 15.4, 17.0, 0.3)


def thigh():
    """43 cm from the hip to the knee."""
    table = [(-9.0, 0.0, 0.0, 1.0, 1.0), (-7.5, 0.0, 0.0, 4.8, 4.8), (-4.0, 0.0, 0.0, 7.4, 7.7), (0.0, 0.0, 0.0, 8.0, 8.6), (8.0, 0.0, 0.0, 8.0, 8.5), (18.0, 0.0, 0.0, 7.3, 7.7),
             (28.0, 0.0, 0.0, 6.6, 6.8), (36.0, 0.0, 0.0, 6.1, 6.3), (43.0, 0.0, 0.0, 5.7, 5.8), (46.5, 0.0, 0.0, 4.5, 4.5), (48.4, 0.0, 0.0, 2.2, 2.2), (49.0, 0.0, 0.0, 0.5, 0.5)]
    s = Parts().skin(folds(folds(table, 30.0, 42.0, 3, 0.4), 1.0, 9.0, 2, 0.35), sides=16)
    s.look(RUBBER, 0.9, 0.2).band(table, 19.0, 22.0, 0.35, sides=16)
    return s.look(PLATE, 1.0, 0.6).box(20.5, 0, 8.0, 2.0, 2.8, 0.7, bevel=0.2)


def shin():
    """41 cm from the knee to the ankle, with the shaft of the boot."""
    table = [(-5.5, 0.0, 0.0, 0.8, 0.8), (-4.5, 0.0, 0.0, 3.2, 3.2), (-2.5, 0.0, 0.0, 5.0, 5.1), (0.0, 0.0, 0.0, 5.7, 5.9), (6.0, 0.0, -0.5, 5.5, 6.1), (13.0, 0.0, -1.2, 5.6, 6.5),
             (20.0, 0.0, -1.0, 5.2, 6.0), (27.0, 0.0, -0.5, 4.6, 5.1), (30.0, 0.0, -0.3, 4.0, 4.4)]
    s = Parts().skin(folds(table, 7.0, 21.0, 3, 0.3), sides=16)
    s.look(RUBBER, 0.95, 0.5).pad((0.3, 0.0, 5.4), (7.0, 0.0, 0.0), (0.0, 4.7, 0.0), (0.0, 0.0, 2.0), 3.0, 14)
    s.look(PLATE, 1.0, 0.8).pad((0.0, 0.0, 7.2), (4.4, 0.0, 0.0), (0.0, 3.2, 0.0), (0.0, 0.0, 0.75), 3.4)
    shaft = [(23.6, 0.0, -0.8, 4.6, 5.2), (24.0, 0.0, -0.8, 5.5, 6.2), (32.0, 0.0, -0.3, 5.2, 5.7), (41.0, 0.0, 0.0, 5.1, 5.6), (43.8, 0.0, 0.0, 4.4, 4.8), (45.4, 0.0, 0.0, 2.4, 2.6)]
    s.look(LEATHER, 0.55, 0.3).skin(shaft, sides=16)
    s.look(RUBBER, 0.9, 0.2).band(shaft, 24.2, 25.8, 0.3, sides=16).band(shaft, 30.0, 31.8, 0.35, sides=16).band(shaft, 36.0, 37.8, 0.35, sides=16)
    s.look(PLATE, 1.0, 0.7)
    for x in (30.9, 36.9):
        s.box(x, 0, 5.85, 2.3, 2.6, 0.6, bevel=0.18)
    return s


SOLE = 0.55     # darker than the rest


def boot():
    """The origin is the ankle, 9 cm above the ground. The toes are their own part, which bends at (12, 0, -7.5)."""
    table = [(-8.4, 0.0, -5.6, 1.2, 1.4), (-7.8, 0.0, -5.2, 3.2, 3.1), (-5.5, 0.0, -3.7, 4.3, 4.9), (-2.0, 0.0, -2.7, 4.7, 5.9), (2.0, 0.0, -3.0, 4.8, 5.5), (6.0, 0.0, -4.3, 4.8, 4.1),
             (10.0, 0.0, -5.3, 4.9, 3.1), (12.5, 0.0, -5.6, 4.85, 2.75), (14.2, 0.0, -5.8, 4.1, 2.2), (15.2, 0.0, -5.9, 2.0, 1.1)]
    s = Parts().look(LEATHER, 0.55, 0.35).skin(table, sides=16)
    s.pad((0.0, 0.0, 0.0), (5.1, 0.0, 0.0), (0.0, 4.9, 0.0), (0.0, 0.0, 5.0), 2.0, 14)
    s.look(RUBBER, 0.9, 0.2).band(table, 4.6, 6.8, 0.3, sides=16)
    s.look(RUBBER, SOLE, 0.2)
    return s.skin([(-9.0, 0.0, -8.2, 2.4, 0.7), (-8.4, 0.0, -8.2, 4.0, 0.8), (-5.0, 0.0, -8.2, 4.6, 0.8), (1.0, 0.0, -8.2, 4.5, 0.8), (6.0, 0.0, -8.2, 4.6, 0.8), (10.0, 0.0, -8.2, 5.1, 0.8),
                   (12.8, 0.0, -8.2, 5.1, 0.8), (13.4, 0.0, -8.2, 4.6, 0.6)], sides=16, power=5.0)


def toe():
    """The origin is where the toes bend, 1.5 cm above the ground."""
    s = Parts().look(LEATHER, 0.6, 0.6)
    s.skin([(-2.6, 0.0, 1.9, 2.4, 1.4), (-2.0, 0.0, 1.9, 4.2, 2.3), (0.0, 0.0, 1.9, 4.95, 2.8), (4.0, 0.0, 1.6, 4.9, 2.7), (7.0, 0.0, 1.2, 4.3, 2.3), (9.2, 0.0, 0.8, 2.9, 1.6), (10.1, 0.0, 0.6, 1.3, 0.8)], sides=16)
    s.look(RUBBER, SOLE, 0.2)
    return s.skin([(-1.6, 0.0, -0.7, 4.8, 0.7), (0.0, 0.0, -0.7, 5.15, 0.8), (4.0, 0.0, -0.7, 5.1, 0.8), (7.2, 0.0, -0.7, 4.5, 0.8), (9.6, 0.0, -0.7, 3.0, 0.8), (10.5, 0.0, -0.7, 1.4, 0.6)], sides=16, power=4.0)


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

meshes = {}


def add(name, shape, mat, **options):
    shape, hull = shape if isinstance(shape, tuple) else (shape, None)
    options.setdefault('lod_scale', 1.0)
    meshes[name] = static_mesh(name, shape, mat, hull, **options)


# Color, roughness, metallic, and the same three where it is worn
player = player_material('M_Player', [
    ((0.030, 0.032, 0.036), 0.95, 0.0, (0.060, 0.062, 0.066), 0.90, 0.0),       # cloth
    ((0.016, 0.016, 0.017), 0.60, 0.0, (0.045, 0.044, 0.042), 0.80, 0.0),       # rubber and webbing
    ((0.075, 0.078, 0.080), 0.50, 0.6, (0.260, 0.255, 0.240), 0.38, 0.9),       # plates and buckles
    ((0.058, 0.047, 0.037), 0.72, 0.0, (0.120, 0.098, 0.076), 0.62, 0.0),       # leather
], rim=0.004)
enamel = player_material('M_Player_Lamp', [
    ((0.105, 0.118, 0.100), 0.45, 0.0, (0.190, 0.180, 0.165), 0.45, 0.8),       # paint, bare metal where it came off
    ((0.016, 0.016, 0.017), 0.62, 0.0, (0.045, 0.044, 0.042), 0.80, 0.0),       # rubber
    ((0.150, 0.150, 0.145), 0.42, 0.8, (0.360, 0.350, 0.330), 0.32, 0.9),       # steel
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
