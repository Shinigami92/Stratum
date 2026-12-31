"""Cables and hoses that lie still: a tube along any points with texture coordinates, and the rubber it is made of. Used by build_kit_power.py, build_kit_mist.py and build_kit_things.py. Units are cm.
Builds nothing by itself. For ropes that run see rope_lib.py.

  Tubes(ways)            the mesh of one or more rope_lib.Way, for static_mesh() of kit_lib. UV.x is how far along in radii, UV.y once around
  laid(points, radius)   a Way through points that lie close to each other
  exact(mesh)            afterwards: texture coordinates of full precision
  rubber(name, ...)      M_*: black rubber with what lies below it showing through, dust on top, scuffs, a printed line
  glaze(name)            M_*: brown glazed porcelain between two caps of iron, for insulators
"""
import math
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
import rope_lib
from kit_lib import cross, custom, lib, mel, new_material


def laid(points, radius):
    """Every other point is only there from near."""
    points = [p for i, p in enumerate(points) if not i or math.dist(p, points[i - 1]) > 0.05]
    way = rope_lib.Way(points[0], rope_lib.add(points[1], points[0], -1), radius)
    for i, p in enumerate(points[1:], 1):
        after = points[min(i + 1, len(points) - 1)]
        way.put(p, rope_lib.unit(rope_lib.add(after, points[i - 1], -1)), i % 2 == 0)
    return way


class Tubes:
    """`sides`: around, from near. Both ends of every tube are closed."""

    def __init__(self, ways, sides=12, origin=(0.0, 0.0, 0.0)):
        self.ways, self.sides, self.origin = ways, sides, origin

    def separate(self):
        return []

    def mesh(self, error=0.0, meters=False):
        vertices, normals, uvs, triangles = [], [], [], []
        for way in self.ways:
            radius, points = way.radius, [q for part in way.parts for q in part]
            n = self.sides if error < 0.25 * radius else max(5, self.sides // 2)
            points = [q for i, q in enumerate(points) if q[4] or error < 0.12 * radius or i in (0, len(points) - 1)]
            first = len(vertices)
            for k, (p, t, side, gone, _) in enumerate(points):
                other = cross(t, side)
                for i in range(n + 1):
                    a = math.tau * i / n
                    out = tuple(math.cos(a) * u + math.sin(a) * v for u, v in zip(side, other))
                    vertices.append(tuple(p[j] - self.origin[j] + radius * out[j] for j in range(3)))
                    normals.append(out)
                    uvs.append((gone / radius, i / n))
                if k:
                    b = first + k * (n + 1)
                    a = b - n - 1
                    triangles += [q for i in range(n) for q in ((a + i, b + i, b + i + 1), (a + i, b + i + 1, a + i + 1))]
            for (p, t, side, gone, _), ahead in ((points[0], -1), (points[-1], 1)):
                other, middle = cross(t, side), len(vertices)
                vertices.append(tuple(p[j] - self.origin[j] for j in range(3)))
                normals.append(tuple(ahead * v for v in t))
                uvs.append((gone / radius, 0.5))
                for i in range(n + 1):
                    a = math.tau * i / n
                    out = tuple(math.cos(a) * u + math.sin(a) * v for u, v in zip(side, other))
                    vertices.append(tuple(p[j] - self.origin[j] + radius * out[j] for j in range(3)))
                    normals.append(tuple(ahead * v for v in t))
                    uvs.append((gone / radius + ahead, i / n))
                triangles += [(middle, middle + i + 1, middle + i + 2) if ahead > 0 else (middle, middle + i + 2, middle + i + 1) for i in range(n)]
        m = unreal.new_object(unreal.DynamicMesh)
        kit_lib.append_buffers(m, vertices, normals, triangles, uvs)
        return m


# The jacket follows what lies below it: `LOBES` cores or one band that winds around, one turn every `TURN` cm. Over that a fine cloth of `THREADS` threads each way.
# As in WIRE of build_kit_fine.py everything fades into its average before it gets as small as a pixel. All numbers of turns around are whole, so the seam does not show
RUBBER = '''
const float3 N = normalize(Parameters.TangentToWorld[2]);
const float3 X = normalize(Parameters.TangentToWorld[0]);
const float3 Y = cross(X, N);
const float girth = 6.2831853 * RADIUS;
const float along = RADIUS * UV.x, around = UV.y;
const float2 px = float2(RADIUS * ddx(UV.x), girth * ddx(UV.y)), py = float2(RADIUS * ddy(UV.x), girth * ddy(UV.y));      // one pixel: cm along and around

const float3 large = Texture2DSample(Clouds, CloudsSampler, float2(along / 71.0, around)).rgb;
const float3 fine = Texture2DSample(Clouds, CloudsSampler, float2(along / 9.0, 2.0 * around)).rgb;

const float2 growS = float2(-1.0 / TURN, LOBES / girth);
const float u = 2.0 * frac(LOBES * around - along / TURN) - 1.0;
const float pixelS = abs(dot(growS, px)) + abs(dot(growS, py));
const float showS = saturate(1.6 - 4.0 * pixelS), turnS = saturate((1.0 - abs(u)) / (2.0 * pixelS + 1e-4));
const float edge = smoothstep(SHARP, 1.0, abs(u));

const float2 growA = float2(THREADS / girth, THREADS / girth), growB = float2(-growA.x, growA.y);
const float pixelT = max(abs(dot(growA, px)) + abs(dot(growA, py)), abs(dot(growB, px)) + abs(dot(growB, py)));
const float showT = saturate(1.6 - 4.0 * pixelT);
const float a = 6.2831853 * (THREADS * around + growA.x * along), b = 6.2831853 * (THREADS * around - growA.x * along);
const float over = smoothstep(-0.4, 0.4, cos(0.5 * a) * cos(0.5 * b));       // which of the two threads lies on top
const float thread = lerp(cos(a), cos(b), over);

float3 color = float3(0.026, 0.025, 0.024) * lerp(0.75, 1.35, large.g);
Rough = lerp(0.50, 0.68, fine.g);
// Rubber gets grey where it is rubbed, and brown dust lies on its upper side
const float worn = smoothstep(0.50, 0.68, large.r + 0.30 * (fine.r - 0.5) + 0.10 * (1.0 - edge) * showS + 0.10 * thread * showT);
color = lerp(color, float3(0.088, 0.083, 0.076), 0.75 * worn);
Rough = lerp(Rough, 0.40, 0.7 * worn);
const float dust = saturate(1.25 * N.z - 0.15) * smoothstep(0.34, 0.62, large.b + 0.35 * (fine.b - 0.5)) + 0.5 * edge * showS * saturate(N.z + 0.6);
color = lerp(color, float3(0.125, 0.102, 0.074), 0.62 * saturate(dust));
Rough = lerp(Rough, 0.88, 0.7 * saturate(dust));
// What was printed on it, too worn to be read
const float2 glyph = float2(along / (0.62 * RADIUS), (around - 0.25) * girth / (0.5 * RADIUS));
const float letter = frac(sin(dot(floor(glyph), float2(12.9898, 78.233))) * 43758.5453);
const float word = step(frac(along / (30.0 * RADIUS)), 0.34) * step(0.24, letter) * step(abs(glyph.y), 0.5) * smoothstep(0.02, 0.14, frac(glyph.x)) * smoothstep(0.98, 0.72 + 0.2 * letter, frac(glyph.x));
const float print_ = PRINT * word * smoothstep(0.62, 0.40, large.r + 0.4 * (fine.r - 0.5)) * saturate(1.5 - 3.0 * (length(px) + length(py)) / RADIUS);
color = lerp(color, float3(0.40, 0.36, 0.25), 0.8 * print_);

float2 tilt = normalize(growS) * STEP * u * edge * showS * turnS + (normalize(growA) * sin(a) * (1.0 - over) + normalize(growB) * sin(b) * over) * WEAVE * showT + (fine.rb - 0.5) * 0.22;
tilt *= min(1.0, 0.9 / max(length(tilt), 1e-4));
Normal = normalize(N * sqrt(1.0 - dot(tilt, tilt)) + X * tilt.x + Y * tilt.y);
return color * lerp(1.0, 0.55, edge * showS * GROOVE) * lerp(0.92, 0.78 + 0.22 * thread, showT);
'''


def exact(mesh):
    """Hundreds of radii along, with a pattern of a tenth of one: half precision is too little for these texture coordinates."""
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for lod in range(mesh.get_num_lods()):
        settings = sms.get_lod_build_settings(mesh, lod)
        settings.set_editor_property('use_full_precision_u_vs', True)
        sms.set_lod_build_settings(mesh, lod, settings)
    lib.save_loaded_asset(mesh)


def link(name, *ends):
    if not mel.connect_material_expressions(*ends):
        raise RuntimeError(f'{name}: something was not connected')


def outputs(*wanted):
    found = []
    for key, kind in wanted:
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', key)
        o.set_editor_property('output_type', getattr(unreal.CustomMaterialOutputType, f'CMOT_FLOAT{kind}'))
        found.append(o)
    return found


def finished(name, mat, node, look):
    """Connects a node with the outputs Rough, Metal and Normal, and makes it darker near other things, as in material() of kit_lib."""
    near = node(unreal.MaterialExpressionDistanceToNearestSurface, -900, 1200)
    link(name, node(unreal.MaterialExpressionWorldPosition, -1100, 1200), '', near, '')
    room = custom(node, kit_lib.OCCLUSION, unreal.CustomMaterialOutputType.CMOT_FLOAT1, Unused=(near, ''))
    shaded, shine = node(unreal.MaterialExpressionMultiply, -200, 0), node(unreal.MaterialExpressionMultiply, -200, 300, const_b=0.5)
    link(name, look, '', shaded, 'A')
    link(name, room, '', shaded, 'B')
    link(name, room, '', shine, 'A')
    kind = unreal.MaterialProperty
    for source, pin, prop in ((shaded, '', kind.MP_BASE_COLOR), (shine, '', kind.MP_SPECULAR), (look, 'Rough', kind.MP_ROUGHNESS), (look, 'Metal', kind.MP_METALLIC), (look, 'Normal', kind.MP_NORMAL)):
        if not mel.connect_material_property(source, pin, prop):
            raise RuntimeError(f'{name}: {pin or "color"} was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


def clouds(node):
    found = lib.load_asset(f'{kit_lib.TEXTURES}/T_Noise')
    if not found:
        raise RuntimeError('T_Noise is missing. Run build_textures.py first.')
    return node(unreal.MaterialExpressionTextureObject, -900, 600, texture=found, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''


def rubber(name, radius, lobes, turn, step, sharp=0.0, groove=0.8, threads=10, weave=0.25, printed=True):
    """`step`: how far the winding of the jacket tilts the light, `sharp`: from where on, 0 for round cores, 0.8 for the edge of a band."""
    mat, node = new_material(name, used_with_instanced_static_meshes=True, tangent_space_normal=False)
    code = 'Metal = 0.0;' + RUBBER
    for key, value in (('RADIUS', radius), ('LOBES', lobes), ('TURN', turn), ('STEP', step), ('SHARP', sharp), ('GROOVE', groove), ('THREADS', threads), ('WEAVE', weave), ('PRINT', float(printed))):
        code = code.replace(key, f'{value:.4f}')
    look = custom(node, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, outputs(('Rough', 1), ('Metal', 1), ('Normal', 3)),
                  UV=(node(unreal.MaterialExpressionTextureCoordinate, -900, 0), ''), Clouds=clouds(node))
    return finished(name, mat, node, look)


# Glazed porcelain between two caps of cast iron, for something that stands on its Z axis. The red of the vertex color is how thin the glaze lies: at the rims the clay shows through
GLAZE = '''
const float3 N = normalize(Parameters.TangentToWorld[2]);
const float3 near3 = Pos / 13.0 + 3.7 * Instance, far3 = Pos / 47.0 + 5.3 * Instance;
// From three sides, each where the surface faces it. With only two of them the ends had stripes in both directions, like cloth
float3 side = abs(normalize(cross(ddx(Pos), ddy(Pos)) + 1e-9));
side = pow(side, 4.0);
side /= side.x + side.y + side.z;
const float3 fine = Texture2DSample(Clouds, CloudsSampler, near3.yz + 0.37).rgb * side.x + Texture2DSample(Clouds, CloudsSampler, near3.xz).rgb * side.y + Texture2DSample(Clouds, CloudsSampler, near3.xy + 0.71).rgb * side.z;
const float3 large = Texture2DSample(Clouds, CloudsSampler, far3.yz + 0.37).rgb * side.x + Texture2DSample(Clouds, CloudsSampler, far3.xz).rgb * side.y + Texture2DSample(Clouds, CloudsSampler, far3.xy + 0.71).rgb * side.z;
const float thin = saturate(Thin);
// The glaze ran down before it was hard, so it is darker below and has streaks
const float turn = atan2(Pos.y, Pos.x);
const float streak = Texture2DSample(Clouds, CloudsSampler, float2(turn * 0.95493, Pos.z / 160.0 + Instance)).g;
float3 color = lerp(float3(0.062, 0.021, 0.010), float3(0.150, 0.058, 0.024), saturate(0.55 * large.g + 1.1 * (streak - 0.28)));
color = lerp(color, float3(0.330, 0.205, 0.110), smoothstep(0.35, 0.95, thin + 0.35 * (fine.r - 0.5)));
Rough = lerp(0.13, 0.24, large.r);
Metal = 0.0;
const float chip = smoothstep(0.60, 0.66, fine.g + 0.16 * thin - 0.05);     // broken out of the rims: white and dull
color = lerp(color, float3(0.46, 0.42, 0.35), chip * step(0.3, thin));
Rough = lerp(Rough, 0.75, chip * step(0.3, thin));
const float dust = saturate(1.4 * N.z - 0.25) * smoothstep(0.30, 0.62, 0.6 * large.b + 0.4 * fine.b);
color = lerp(color, float3(0.150, 0.124, 0.092), 0.66 * dust);
Rough = lerp(Rough, 0.80, 0.85 * dust);
if (Pos.z < 7.6 || Pos.z > 85.0)
{
    const float rust = smoothstep(0.42, 0.60, 0.5 * large.g + 0.5 * fine.r);
    color = lerp(float3(0.085, 0.080, 0.074), float3(0.120, 0.052, 0.022), rust) * lerp(0.7, 1.3, fine.b);
    Rough = lerp(0.50, 0.86, rust);
    Metal = 0.6 * (1.0 - rust);
}
Normal = normalize(N + 0.05 * (large - 0.5));
return color;
'''


def glaze(name):
    mat, node = new_material(name, used_with_instanced_static_meshes=True, tangent_space_normal=False)
    place = node(unreal.MaterialExpressionVertexInterpolator, -900, 200)
    link(name, node(unreal.MaterialExpressionLocalPosition, -1200, 200), '', place, '')
    look = custom(node, GLAZE, unreal.CustomMaterialOutputType.CMOT_FLOAT3, outputs(('Rough', 1), ('Metal', 1), ('Normal', 3)), Pos=(place, ''),
                  Thin=(node(unreal.MaterialExpressionVertexColor, -900, 400), 'R'), Instance=(node(unreal.MaterialExpressionPerInstanceRandom, -900, 500), ''), Clouds=clouds(node))
    return finished(name, mat, node, look)
