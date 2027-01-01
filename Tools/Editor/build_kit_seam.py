"""Builds the meshes of `seam` in /Game/Stratum/Greybox: two structures that grew into each other. Units are cm. Safe to run again.
Needs build_textures.py, build_kit.py, build_kit_demo.py and build_kit_builders.py (its steel). place_seam.py places them.

The old side is painted steel, the new one becomes the dark fused mass of the stratum (surface_lib.py). Wall pieces face +X, origin at the wall,
at the floor and in the middle of their length along Y. They are 300 long and 260 high and get scaled a little. Up to head height nothing
sticks out more than 17 cm, because the wall behind them is what stops the player.
The new mass is one skin without cut edges. At its border every piece has the same height, whichever way round it is turned, so neighbours run into each other.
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
import build_kit_builders
importlib.reload(build_kit_builders)
import build_textures
importlib.reload(build_textures)
import strata
importlib.reload(strata)
from build_kit_builders import EVEN, PRIMER, own_material
from kit_lib import TEXTURES, Shape, append_buffers, cross, custom, existing, lib, mel, new_material, report, static_mesh, sub, unit

LONG, HIGH = 300.0, 260.0       # of the wall pieces
ROOF_LOW = 30.0                 # how far the longest stub of the roof piece hangs down
RIB_CLEAR = (180.0, 226.0)      # width and height between the posts of the rib, at scale 1
PLUG = (200.0, 350.0, 320.0)    # through the wall, along it, height


# --- The grown surface ------------------------------------------------------------
# The new structure is laid down like a rope: bead upon bead, in courses of 32 cm, always level. So its lines run around every corner and over every
# bulge like the height lines of a map. On floors and ceilings the beads run along the way, from the building site back into the old rooms.

GROWN_TILE, GROWN_SIZE = 256.0, 2048
# 8 courses of 32 cm. The material picks one of them for every course of a wall, so nothing repeats. Heights in cm, V runs down
GROWN = """
Surface Make(float2 uv)
{
    Surface s;
    float2 q = uv * 8.0;
    int course = int(floor(q.y));
    int row = ((course % 8) + 8) % 8;
    float t = q.y - course;                         // 0 at the upper edge of the course, 1 at the lower one
    const float calm = saturate(9.0 * t) * saturate(9.0 * (1.0 - t));

    // Beads, 2.5 to 4 cm thick and as even as a machine lays them. Only here and there they sagged
    const float counts[8] = { 11.0, 12.0, 10.0, 13.0, 8.0, 12.0, 11.0, 10.0 };
    const float n = counts[row];
    float sag = smoothstep(0.24, 0.62, Noise(uv, int2(7, 8), 903));
    float bent = t + calm * (0.012 * Noise(uv, int2(11, 24), 907) + 0.004 * Noise(uv, int2(60, 40), 911) - 0.055 * sag);
    float bead = clamp(floor(bent * n), 0.0, n - 1.0);
    float f = saturate(bent * n - bead);
    float3 r = Rand(int2(row * 16 + int(bead), 5), 4096, 917);
    float round = sqrt(saturate(1.0 - (2.0 * f - 1.0) * (2.0 * f - 1.0)));

    // What was too much ran over the lower beads before it set: a drop with a thin tail above it
    float2 d = uv * float2(14.0, 8.0);
    float drop = 0.0;
    for (int k = -1; k <= 1; k++)
    {
        int2 c = int2(int(floor(d.x)) + k, course);
        float3 h = Rand(c, int2(14, 8), 929);
        float3 g = Rand(c, int2(14, 8), 931);
        if (h.z > 0.30) continue;
        float2 at = float2((d.x - c.x - h.x) * Tile / 14.0 + 0.5 * Noise(uv, int2(40, 32), 937), t * 32.0);
        float from = 2.0 + 8.0 * g.x, to = from + 4.0 + 13.0 * g.y * g.y;
        float down = clamp(at.y, from, to);
        float wide = (1.0 + 1.6 * g.z) * lerp(0.25, 1.0, pow(saturate((down - from) / (to - from)), 1.6));
        drop = max(drop, 1.0 - length(float2(at.x, at.y - down)) / wide);
    }
    drop = sqrt(saturate(drop * 1.3));

    float grain = Fbm(uv, 300, 2, 941);
    float mottled = Fbm(uv, int2(12, 20), 5, 947);
    float pit = saturate(2.2 * Holes(uv, 120, 0.05 + 0.03 * row, 0.08, 0.30, 953).x);
    float ripple = Noise(uv, int2(150, 96), 957);                           // the nozzle did not run quite evenly

    // The course as a whole leans out towards its lower edge and ends in a lip
    float lip = saturate((t - 0.86) / 0.10);
    float under = saturate(1.0 - t * 32.0 / 1.6);
    s.Height = 0.85 * round * (1.0 + 0.10 * ripple) + 1.3 * t + 0.6 * lip * lip - 1.1 * under + 0.75 * drop * lerp(1.0, 0.6, round) - 0.20 * pit + 0.04 * grain + 0.25 * mottled;
    float groove = saturate(1.0 - round * 1.35) * (1.0 - 0.8 * drop);
    float tone = 0.47 + 0.05 * (r.y - 0.5) + 0.07 * round + 0.16 * mottled + 0.07 * grain - 0.14 * groove - 0.12 * pit - 0.16 * under;
    s.Color = saturate(tone) * lerp(float3(1.03, 1.0, 0.97), float3(0.97, 1.0, 1.04), saturate(0.5 + 1.4 * mottled));
    s.Rough = saturate(0.80 + 0.10 * grain + 0.10 * mottled - 0.12 * drop + 0.06 * groove);
    s.Cavity = 1.0 - 0.62 * max(max(groove, under), 0.6 * pit);
    s.Stain = saturate(smoothstep(0.10, 0.75, mottled) * round);            // where it stayed pale
    return s;
}
"""

GROWN_LOOK = dict(
    Old=(0.031, 0.034, 0.039), New=(0.058, 0.061, 0.063),      # the closer to the building site, the younger and paler
    From=9000.0, To=20500.0,                                    # along the way, in cm
    Dull=0.84, Bump=0.85, FloorBump=0.28, Grain=0.55, Dust=0.35, DustColor=(0.062, 0.059, 0.055))
# Mapped by its place in the world from three sides, without UVs and without anything per piece, so that no piece shows where it ends.
# `Pos` counts from the entrance of `seam`, or floats would be too coarse 10 km from the origin
GROWN_SKIN = """
const float3 WorldPos = Parameters.WorldPosition_CamRelative;
const float dist = length(WorldPos);
const float3 Front = normalize(Parameters.TangentToWorld[2]);
const float3 Up = float3(0.0, 0.0, 1.0);
const float3 q = float3(dot(Pos, AxisX), dot(Pos, AxisY), Pos.z);
const float3 wx = ddx(WorldPos), wy = ddy(WorldPos);        // on their own: with ray tracing ddx() is a plain 0, and 0.z does not compile
const float3 qx = float3(dot(wx, AxisX), dot(wx, AxisY), wx.z);
const float3 qy = float3(dot(wy, AxisX), dot(wy, AxisY), wy.z);
const float3 turned = float3(dot(Front, AxisX), dot(Front, AxisY), Front.z);

// How much room is above the surface, as OCCLUSION in kit_lib.py
float room = 1.0;
const float roomNear = saturate((3000.0 - dist) / 1500.0);
BRANCH if (roomNear > 0.0)
{
    float small = saturate(GetDistanceToNearestSurfaceGlobal(WorldPos + Front * 30.0) / 26.0);
    float large = saturate(GetDistanceToNearestSurfaceGlobal(WorldPos + Front * 110.0) / 100.0);
    room = 1.0 - 0.8 * roomNear * (1.0 - (0.5 * small + 0.5 * large));
}

float3 share = pow(abs(turned), 5.0);
share = max(share / (share.x + share.y + share.z) - 0.08, 0.0);
share /= share.x + share.y + share.z;
const float top = saturate(4.0 * Front.z - 3.0);
const float2 wide = float2(q.x + 0.7 * q.y, q.z + 0.4 * q.y - 0.3 * q.x);
const float3 clouds = Texture2DSample(Clouds, CloudsSampler, wide / 1900.0).rgb;
const float3 clouds2 = Texture2DSample(Clouds, CloudsSampler, float2(0.8 * wide.x - 0.6 * wide.y, 0.6 * wide.x + 0.8 * wide.y) / 6100.0).rgb;

float3 bc = 0.0, m = 0.0, tilt = 0.0;
float layers = 0.0;
const float near = saturate((7000.0 - dist) / 3500.0);
const float close = saturate((900.0 - dist) / 500.0);
for (int k = 0; k < 3; k++)
{
    BRANCH if (share[k] > 0.0)
    {
        float2 p, dx, dy;
        float3 T, B;
        if (k == 2)     // flat: the nozzle went in waves. Straight lines on a floor would be planks
        {
            const float lean = 0.46 * cos(q.x / 58.0);
            p = float2(q.x, q.y + 26.7 * sin(q.x / 58.0)); dx = float2(qx.x, qx.y + lean * qx.x); dy = float2(qy.x, qy.y + lean * qy.x);
            T = AxisX; B = AxisY + lean * AxisX;
        }
        else if (k == 1) { p = float2(q.x, -q.z); dx = float2(qx.x, -qx.z); dy = float2(qy.x, -qy.z); T = AxisX; B = -Up; }
        else { p = float2(q.y, -q.z); dx = float2(qx.y, -qx.z); dy = float2(qy.y, -qy.z); T = AxisY; B = -Up; }
        p.y += (k == 2 ? 0.3 : 1.0) * (9.0 * (clouds.g - 0.5) + 14.0 * (clouds2.g - 0.5));       // nothing this large was ever laid down perfectly level. Flat parts would look like wood
        const float course = floor(p.y / 32.0);
        const float3 which = SurfaceRand(float2(course, k == 2 ? 1.0 : 0.0), 0.0, 1);
        const float2 uv = float2(p.x / Tile + which.y, (floor(8.0 * which.x) + p.y / 32.0 - course) / 8.0);
        const float2 gx = dx / Tile, gy = dy / Tile;
        float3 color = 2.0 * Texture2DSampleGrad(BC, BCSampler, uv, gx, gy).rgb;
        float3 fine = Texture2DSampleGrad(M, MSampler, uv, gx, gy).rgb;
        float3 t = UnpackNormalMap(Texture2DSampleGrad(NM, NMSampler, uv, gx, gy)).xyz;
        BRANCH if (close > 0.0)
        {
            float3 d = 2.0 * Texture2DSampleGrad(Detail, DetailSampler, p / DetailTile, dx / DetailTile, dy / DetailTile).rgb - 1.0;
            t.xy += Grain * close * d.xy;
            color *= 1.0 + 0.12 * close * d.z;
            fine.g += 0.06 * close * d.z;
        }
        if (k == 2) color = lerp(1.0, color, lerp(0.24, 0.04, smoothstep(0.42, 0.56, 0.5 * (clouds.r + clouds2.b))));          // walked on for ages: the lines are nearly gone. As strong as on a wall they looked like cloth
        bc += share[k] * color * lerp(1.0, lerp(0.74, 1.24, which.z), k == 2 ? 0.35 : 1.0);
        m += share[k] * fine;
        const float across = max(abs(dx.y), abs(dy.y));                 // a line is 4 cm wide: its relief ends before it is as narrow as a pixel, or it shimmers
        tilt += (k == 2 ? 0.25 : 1.0) * share[k] * (1.0 - 0.85 * smoothstep(0.7, 2.2, across)) * (T * t.x + B * t.y);
    }
}
bc = lerp(1.0, bc, near);
m = lerp(float3(0.85, Dull, 0.4), m, near);
tilt -= Front * dot(tilt, Front);
Normal = normalize(Front + tilt * near * Bump * lerp(1.0, FloorBump, max(top, saturate(-3.0 * Front.z - 1.2))));       // lamps hang right below a ceiling: grazing light turns every line into a stripe

const float young = smoothstep(From, To, q.x + 5000.0 * (clouds2.r - 0.5));
float3 color = lerp(Old, New, young) * bc * lerp(0.72, 1.28, 0.5 * (clouds.r + clouds2.b)) * lerp(0.94, 1.22, m.b) * lerp(1.0, 0.62, top);     // feet darken floors
const float dust = Dust * top * smoothstep(0.30, 0.70, 0.5 * (clouds.g + clouds2.b) + 0.45 * (1.0 - room));
color = lerp(color, DustColor, dust);
Rough = clamp(lerp(m.g, 0.95, dust), 0.3, 1.0);
const float shade = room * Relief * m.r;
Shine = 0.4 * shade * (1.0 - 0.5 * dust);
return color * shade;
"""


def grown_material(name, **look):
    """The surface above. Textures are painted only when they are missing, or with -PaintGrown."""
    if '-PaintGrown' in unreal.SystemLibrary.get_command_line() or not all(lib.does_asset_exist(f'{TEXTURES}/T_Grown_{k}') for k in ('BC', 'M', 'N')):
        build_textures.build_surface('Grown', GROWN_TILE, GROWN_SIZE, GROWN)
    at, yaw = strata.PLACES['seam']['at'], math.radians(strata.PLACES['seam']['yaw'])
    c, s = round(math.cos(yaw), 6), round(math.sin(yaw), 6)
    mat, node = new_material(name, used_with_instanced_static_meshes=True, tangent_space_normal=False)
    kinds, samplers = unreal.CustomMaterialOutputType, unreal.MaterialSamplerType

    def link(source, pin, target, to):
        if not mel.connect_material_expressions(source, pin, target, to):
            raise RuntimeError(f'{name}: {to} was not connected')
        return target

    def texture(suffix, sampler, y):
        path = f'{TEXTURES}/T_{suffix}'
        if not lib.does_asset_exist(path):
            raise RuntimeError(f'T_{suffix} is missing. Run build_textures.py and build_surfaces.py first.')
        return node(unreal.MaterialExpressionTextureObject, -1000, y, texture=lib.load_asset(path), sampler_type=sampler), ''

    world = node(unreal.MaterialExpressionWorldPosition, -1600, 1700)
    entrance = node(unreal.MaterialExpressionConstant3Vector, -1600, 1800, constant=unreal.LinearColor(*(100.0 * v for v in at), 0))
    away = link(entrance, '', link(world, '', node(unreal.MaterialExpressionSubtract, -1400, 1700), 'A'), 'B')
    position = link(away, '', node(unreal.MaterialExpressionTruncateLWC, -1200, 1700), '')
    distance = link(world, '', node(unreal.MaterialExpressionDistanceToNearestSurface, -1200, 1900), '')     # `Unused` keeps the distance map up to date
    made = []
    for key, kind in (('Normal', kinds.CMOT_FLOAT3), ('Rough', kinds.CMOT_FLOAT1), ('Shine', kinds.CMOT_FLOAT1)):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', kind)
        made.append(output)
    skin = custom(node, grown_header(c, s, **look) + GROWN_SKIN, kinds.CMOT_FLOAT3, made, kit_lib.SURFACE_FUNCTIONS, Pos=(position, ''), Unused=(distance, ''),
                  Relief=(node(unreal.MaterialExpressionVertexColor, -1000, 2050), 'R'),
                  BC=texture('Grown_BC', samplers.SAMPLERTYPE_COLOR, 2200), M=texture('Grown_M', samplers.SAMPLERTYPE_LINEAR_COLOR, 2400),
                  NM=texture('Grown_N', samplers.SAMPLERTYPE_NORMAL, 2600), Clouds=texture('Noise', samplers.SAMPLERTYPE_LINEAR_COLOR, 2800),
                  Detail=texture('Detail_Rough', samplers.SAMPLERTYPE_LINEAR_COLOR, 3000))
    for output, target in (('', 'BASE_COLOR'), ('Normal', 'NORMAL'), ('Rough', 'ROUGHNESS'), ('Shine', 'SPECULAR')):
        if not mel.connect_material_property(skin, output, getattr(unreal.MaterialProperty, f'MP_{target}')):
            raise RuntimeError(f'{name}: {target} was not connected')
    errors = [str(e) for e in mel.recompile_material(mat)]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(' | '.join(errors)[:900])
    return mat


def grown_header(c, s, **look):
    """The numbers of the material as HLSL. c, s: cosine and sine of the direction in which the place lies"""
    values = {'AxisX': (c, s, 0.0), 'AxisY': (-s, c, 0.0), 'Tile': GROWN_TILE, 'DetailTile': 60.0, **GROWN_LOOK, **look}
    return ''.join(f'const {"float3" if isinstance(v, tuple) else "float"} {k} = '
                   + (f'float3({", ".join(repr(float(x)) for x in v)})' if isinstance(v, tuple) else repr(float(v))) + ';\n' for k, v in values.items())


# --- The old structure ------------------------------------------------------------

def old_plates(seed):
    """Painted plates between posts. The new mass pressed on them for so long that hardly one is still straight."""
    r = random.Random(seed)
    s = Shape(relief=True).box(1.5, 0, HIGH / 2, 3, LONG + 8, HIGH)
    for i, y in enumerate((-148, -52, 47, 149)):
        s.box(6.5, y, HIGH / 2, 13 - i * 0.4, 11, HIGH - 2 - i, roll=r.uniform(-1.6, 1.6), size=13)
    for i, (y, wide) in enumerate(((-100, 82), (-2, 84), (98, 86))):
        z = 6
        while z < HIGH - 30:
            tall = min(r.choice((58, 84, 118, 150)), HIGH - 4 - z)
            d = r.uniform(3.2, 7.5)
            s.box(d / 2 + 1, y, z + tall / 2, d + 2, wide, tall - 5, pitch=r.uniform(-2.2, 2.2), roll=r.uniform(-1.5, 1.5), size=d)
            for u in (-1, 1):
                for v in (-1, 1):
                    s.box(d + 2.4, y + u * (wide / 2 - 7), z + tall / 2 + v * (tall / 2 - 9), 2.2, 5, 5, size=1.8)
            z += tall
    for i, z in enumerate((13, 128 + 8 * (seed % 3), 246)):
        s.box(7 - i * 0.3, 0, z, 13 - 0.7 * i, LONG + 6 - i, 9 + 2 * i, roll=r.uniform(-1.2, 1.2), size=12)
    return s


def old_lines(seed):
    """What ran along the walls: a flat duct, pipes, a box for switches. All of it bent the same way."""
    r = random.Random(seed)
    s = Shape(relief=True).box(1, 0, HIGH / 2, 2, LONG + 6, HIGH - 1)
    s.box(8, 0, 226, 16, LONG + 7, 34, size=16)
    for y in (-110, -10, 92):
        s.box(9, y, 226, 18, 7, 39, size=12)
    for i, (z, radius, x) in enumerate(((189, 6.5, 9), (170, 4.5, 7), (156, 3.2, 6), (62, 7.0, 9.5), (41, 3.6, 7))):
        points = [(x + 1.5 * math.sin(2.1 * k + i), -LONG / 2 - 3 + (LONG + 6) * k / 6, z - (7 if 0 < k < 6 else 0) * math.sin(math.pi * k / 6) * (1 + 0.4 * i % 1)) for k in range(7)]
        s.path(points, radius, 8, size=2 * radius)
    for y in (-122, 28, 128):
        s.box(6, y, 122, 12, 7, 178, roll=r.uniform(-1, 1), size=12)
    s.box(8, -50, 112, 16, 74, 62, roll=-2.4, size=16).box(16.4, -50, 112, 1.8, 62, 50, roll=-2.4, size=3)
    s.box(17.4, -30, 112, 2.4, 5, 16, roll=-2.4, size=2.4)
    s.path([(9, -40, 142), (10, -36, 152), (7, -28, 170)], 2.2, 6)
    for i in range(7):                                      # a grille, half of it is gone
        s.box(5, 78, 82 + 11 * i, 7, 72 if i not in (2, 3) else 26, 4, pitch=-24, size=7)
    s.box(3, 78, 116, 6, 84, 92, size=6)
    return s


# --- The new one --------------------------------------------------------------------

def molten(s, columns, rows, point, facing, back, size=LONG, soft=0.0):
    """Adds a skin to a shape. `point(u, v)` returns (x, y, z) for u and v from 0 to 1, `facing` is roughly the side it is seen from.
    All around, a hem goes from its border by `back` into what is behind it, so that it is never seen as thin as paper.
    `soft`: turns the normals of the hem towards `facing`. On floors, where a low lamp would draw every step as a bright line."""
    def build(m, error):
        k = 1 if error < 0.8 else 2 if error < 3.0 else 4
        nu, nv = max(columns // k, 3), max(rows // k, 2)
        grid = [[point(i / nu, j / nv) for j in range(nv + 1)] for i in range(nu + 1)]
        vertices, normals, triangles = [], [], []
        for i in range(nu + 1):
            for j in range(nv + 1):
                n = unit(cross(sub(grid[min(i + 1, nu)][j], grid[max(i - 1, 0)][j]), sub(grid[i][min(j + 1, nv)], grid[i][max(j - 1, 0)])))
                side = 1 if sum(a * b for a, b in zip(n, facing)) >= 0 else -1
                vertices.append(grid[i][j])
                normals.append(tuple(side * v for v in n))
                if i and j:
                    d = i * (nv + 1) + j
                    triangles += [(d - nv - 2, d - nv - 1, d), (d - nv - 2, d, d - 1)]
        middle = grid[nu // 2][nv // 2]
        for edge in ([g[0] for g in grid], [g[-1] for g in grid], grid[0], grid[-1]):
            half = edge[len(edge) // 2]
            out = unit(cross(sub(edge[-1], edge[0]), back))
            out = out if sum(a * (b - c) for a, b, c in zip(out, half, middle)) >= 0 else tuple(-v for v in out)
            out = unit(tuple(a + soft * b for a, b in zip(out, facing)))
            for i, q in enumerate(edge):
                vertices += [q, tuple(a + b for a, b in zip(q, back))]
                normals += [out, out]
                if i:
                    d = len(vertices) - 1
                    triangles += [(d - 3, d - 2, d), (d - 3, d, d - 1)]
        append_buffers(m, vertices, normals, triangles)

    s.parts.append((size, build))
    return s


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def border(a, b, middle=8.0, more=3.0):
    """The height that all pieces have at their border. a and b go from -1 to 1 across a piece. The same after half a turn."""
    return middle + more * math.cos(math.tau * a) * math.cos(math.tau * b)


def inside(a, b, reach):
    """0 at the border of a piece, 1 further in"""
    return smooth(0.0, reach, 1 - abs(a)) * smooth(0.0, reach, 1 - abs(b))


def new_mass(seed):
    """Ran down and set, strand beside strand, each in its own width."""
    r = random.Random(seed)
    strands, y = [], -LONG / 2 - 10
    while y < LONG / 2 + 10:
        radius = r.uniform(10, 30)
        strands.append((y + radius * 0.8, radius, r.uniform(0.45, 1.0), r.uniform(0, 7), r.uniform(0, 7)))
        y += 1.6 * radius
    knots = [(r.uniform(-120, 120), r.uniform(30, 230), r.uniform(16, 40), r.uniform(3, 6)) for _ in range(9)]

    def point(u, v):
        y, z = (u - 0.5) * LONG, v * HIGH
        h = 0.0
        for at, radius, deep, p, q in strands:
            wide = radius * (1 + 0.22 * math.sin(z / 47 + p) + 0.10 * math.sin(z / 19 + q))
            off = (y - at - 7 * math.sin(z / 71 + q) - 3 * math.sin(z / 26 + p)) / wide
            if abs(off) < 1:
                h = max(h, 14.5 * deep * math.sqrt(1 - off * off) * (0.86 + 0.14 * math.sin(z / 38 + 2 * p)))
        h += sum(high * math.exp(-((y - a) ** 2 + (0.6 * (z - b)) ** 2) / wide ** 2) for a, b, wide, high in knots)
        a, b = 2 * u - 1, 2 * v - 1
        w = inside(a, b, 0.22)
        return min(border(a, b) * (1 - w) + (0.5 + 1.0 * h) * w, 16.5), y, z

    s = Shape(relief=True).box(-9, 0, HIGH / 2, 16, LONG + 4, HIGH + 2)
    return molten(s, 42, 11, point, (1, 0, 0), (-13, 0, 0))


def tongues(seed):
    """The new mass on its way over the old wall: it hangs down from the upper edge, one tongue further than the other, with round lips. Turned by 180 degrees it rises from the floor."""
    r = random.Random(seed)
    top = HIGH - 26
    lobes = [(-104, 25, 96), (-62, 19, 40), (-22, 33, 205), (31, 17, 74), (74, 29, 152), (118, 18, 58)]

    def low(y):
        z = top + 5 * math.sin(y / 23) * smooth(150, 110, abs(y))
        for at, wide, long in lobes:
            off = (y - at) / wide
            if abs(off) < 1:
                z = min(z, top - long * (1 - off * off) ** 0.42)
        return z

    line = [(y, low(y)) for y in (-150 + 3 * i for i in range(101))]
    rows = (0.0, 1.5, 5.0, 12.0, 24.0, 48.0, 95.0)          # distances from the lip
    phases = [r.uniform(0, 7) for _ in range(4)]

    def point(u, v):
        y = (u - 0.5) * LONG
        z0 = low(y)
        k = v * len(rows)
        i = min(int(k), len(rows) - 1)
        at = [z0 + d * min(1.0, (HIGH - z0) / 125) for d in rows] + [HIGH]
        z = at[i] + (at[i + 1] - at[i]) * (k - i)
        near = min(math.hypot(y - a, z - b) for a, b in line)
        lip = min(near / 13, 1.0)
        full = 12.4 + 2.4 * math.sin(y / 17 + phases[0]) * math.sin(z / 61 + phases[1]) + 1.6 * math.sin(z / 27 + y / 40 + phases[2])
        w = smooth(0, 45, HIGH - z)
        a, b = 2 * u - 1, 2 * z / HIGH - 1
        full = border(a, b) * (1 - w) + full * w
        return full * math.sqrt(1 - (1 - lip) ** 2) - 3.5 * (1 - lip), y, z

    return molten(Shape(relief=True).box(-6, 0, HIGH - 14, 6, LONG - 4, 20), 60, len(rows), point, (1, 0, 0), (-6, 0, 0))


def roof(seed):
    """300 along X, 260 wide, hangs from z = 0. It dripped here."""
    r = random.Random(seed)
    waves = [(r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0, 7), r.uniform(34, 70)) for _ in range(7)]
    drops = [(r.uniform(-120, 120), r.uniform(-100, 100), r.uniform(11, 21), r.uniform(5, 15)) for _ in range(13)]

    def point(u, v):
        x, y = (u - 0.5) * (LONG + 10), (v - 0.5) * 268
        low = 9 + 2.0 * sum(math.sin((x * a + y * b) / wide + p) for a, b, p, wide in waves)
        low += sum(long * math.exp(-((x - a) ** 2 + (y - b) ** 2) / wide ** 2) for a, b, wide, long in drops)
        a, b = 2 * u - 1, 2 * v - 1
        w = inside(a, b, 0.2)
        return x, y, -min(max(border(a, b, 9.0, 3.0) * (1 - w) + low * w, 2.0), ROOF_LOW)

    return molten(Shape().box(0, 0, 6, LONG + 6, 264, 10), 20, 16, point, (0, 0, -1), (0, 0, 13))


def rib(seed):
    """What is left of a frame, with the mass that ran over it. It stands across the way, which goes along X."""
    r = random.Random(seed)
    half, clear = RIB_CLEAR[0] / 2, RIB_CLEAR[1]
    s, c = Shape(), Shape()
    for side in (-1, 1):
        for i, (x, radius) in enumerate(((-15, 17), (12, 20), (0, 25))):
            y = half + radius - (7, 3, -6)[i] + (0, 0, 14)[i]
            s.path([(x + r.uniform(-4, 4), side * (y + r.uniform(0, 5) + 9 * abs(k / 4 - 0.5) ** 2), -6 + (clear + 40) * k / 8) for k in range(9)], radius, 12, size=30)
        s.path([(r.uniform(-16, 16), side * (half + 4), clear * 0.45), (r.uniform(-16, 16), side * (half + 2), clear * 0.8), (4, side * (half - 6), clear + 18)], 9, 8, size=14)
        c.box(0, side * (half + 22), clear / 2, 34, 44, clear)
    for i, (x, radius) in enumerate(((-13, 18), (14, 15), (0, 24))):
        s.path([(x + r.uniform(-4, 4), (half + 22) * (k / 4 - 1), clear + radius + r.uniform(1, 7) + (14 if i == 2 else 0)) for k in range(9)], radius, 12, size=30)
    s.box(0, 0, clear + 42, 26, 2 * half + 70, 40, size=14)
    return s, c


def foot(seed):
    """Fills the corner between a wall and the floor, or between a skin and the bare wall beside it. 300 along Y, the wall is at x = 0."""
    r = random.Random(seed)
    waves = [(k, r.uniform(0, math.tau), r.uniform(0, math.tau), 1.0 / k) for k in (1, 2, 3, 5, 7)]

    def point(u, v):
        a = math.tau * u                                    # the same at both ends
        reach = 17 + 4.6 * sum(size * math.sin(k * a + p) for k, p, _, size in waves)
        tall = 21 + 8.0 * sum(size * math.sin(k * a + q) for k, _, q, size in waves)
        t = v * math.pi / 2
        return 3 + min(max(reach, 7), 24) * (1 - math.sin(t)), (u - 0.5) * (LONG + 4), min(max(tall, 9), 38) * (1 - math.cos(t)) - 1

    return molten(Shape().box(1, 0, 3, 4, LONG - 4, 8), 20, 3, point, (1, 0, 1), (-3, 0, -3))


def slabs(seed):
    """What one walks on: the last layer of a floor, 300 along X and 200 wide, not higher than 2.6 cm."""
    r = random.Random(seed)
    waves = [(r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0, 7), r.uniform(24, 60)) for _ in range(7)]

    def point(u, v):
        x, y = (u - 0.5) * (LONG + 6), (v - 0.5) * 206
        w = inside(2 * u - 1, 2 * v - 1, 0.25)
        return x, y, min(max(1.2 + 0.36 * w * sum(math.sin((x * a + y * b) / wide + p) for a, b, p, wide in waves), 0.3), 2.3)

    return molten(Shape().box(0, 0, -3, LONG, 200, 4), 12, 8, point, (0, 0, 1), (0, 0, -5), soft=3.0)


def veins(seed):
    """Cables along a wall, 300 along Y, origin at their height. Every piece fits every other one."""
    r = random.Random(seed)
    s = Shape()
    for i, radius in enumerate((6.5, 4.6, 3.6, 3.0, 2.4)):
        z, x, sag, sway = 14 - 9 * i, 8 + 2 * (i % 2), r.uniform(4, 24), r.uniform(-3, 4)
        s.path([(x + sway * math.sin(math.pi * k / 14), -LONG / 2 - 1 + (LONG + 2) * k / 14, z - sag * 4 * (k / 14) * (1 - k / 14)) for k in range(15)], radius, 14, size=2 * radius)
    for y in (-96, 88):
        s.box(7, y, -8, 14, 8, 66, roll=r.uniform(-4, 4), size=14)
    return s


def veins_box():
    """Where these cables begin, end or go around a corner: an iron box on the wall with a collar for every cable on both sides. Origin as SM_Seam_Veins."""
    s = Shape().box(11, 0, -4, 23, 38, 62, size=30, bevel=1.5).box(23.5, 0, -4, 3, 33, 57, size=20, bevel=0.8)
    for y in (-13, 13):
        for z in (-28, 20):
            s.tube(25.6, y, z, 1.7, 1.6, 6, pitch=90, size=4)
    for i, radius in enumerate((6.5, 4.6, 3.6, 3.0, 2.4)):
        for side in (-1, 1):
            s.tube(8 + 2 * (i % 2), side * 21, 14 - 9 * i, radius + 1.5, 8, 14, roll=90, size=12)
    return s


def columns(seed):
    """Stands between floor and ceiling as if it had dripped. 520 high, about 150 wide."""
    r = random.Random(seed)
    s = Shape()
    for i in range(9):
        a, reach = math.tau * i / 8, 0 if i == 8 else r.uniform(28, 48)
        radius = 42 if i == 8 else r.uniform(15, 27)
        x, y, z = reach * math.cos(a), reach * math.sin(a), -6.0
        while z < 520:
            tall = r.uniform(70, 230)
            tall = min(tall, 530 - z)
            waist = 1.0 + 0.9 * abs((z + tall / 2) / 260 - 1) ** 2.5     # wider where it meets floor and ceiling
            s.tube(x * waist, y * waist, z + tall / 2, radius * waist * r.uniform(0.9, 1.12), tall + 3, 6, yaw=r.uniform(0, 60), pitch=r.uniform(-1.5, 1.5), size=18)
            z += tall
    return s, Shape().box(0, 0, 260, 118, 118, 520)


def room_mass(seed, wide=300, high=424, deep=140):
    """The mass where it came through the wall of a room, seen from close by: blocks like grown stone. Each one stands on the floor or comes down from the ceiling.
    Faces +X, origin on the floor at the wall."""
    r = random.Random(seed)
    s = Shape()
    for n in range(36):
        t = ((n * 0.618) % 1.0) ** 0.8                  # 0 stays close to the wall, 1 comes out farthest
        d, w = deep * (0.28 + 0.72 * t) * r.uniform(0.84, 1.04), r.uniform(20, 62) * (1 - 0.35 * t)
        y = r.uniform(-0.5, 0.5) * (wide - w) * (1 - 0.4 * t)
        if n % 3:
            tall = max(high * (1.12 - t) * r.uniform(0.5, 1.0), r.uniform(18, 46))
            s.box(d / 2, y, (min(tall, high + 4) - 8) / 2, d, w, min(tall, high + 4) + 8, size=min(d, w))
        else:
            long = high * (0.72 - 0.5 * t) * r.uniform(0.45, 1.0)
            s.box(d / 2, y, high + 8 - long / 2, d, w, long, size=min(d, w))
    return s


def collar(seed):
    """Layers around something that goes into a wall, up to 44 from its middle: the mass closes over it ring by ring. The wall is at x = 0, it sticks out by 74."""
    r = random.Random(seed)
    waves = [(k, r.uniform(0, math.tau), 0.10 / k ** 0.6) for k in (1, 2, 3, 5)]
    steps = 5

    def point(u, v):
        a = math.tau * u
        t = v * steps                                       # terraces: each one goes up steeply, then in
        k = min(int(t), steps - 1)
        f = t - k
        deep = (k + smooth(0.0, 0.45, f)) / steps
        close = (k + smooth(0.35, 1.0, f)) / steps
        reach = 44 + 92 * (1 - close) ** 1.35 * (1 + sum(size * math.sin(n * a + p) for n, p, size in waves))
        return 74 * deep - 2, reach * math.cos(a), reach * math.sin(a)

    def build(m, error):
        nu, nv = (28, 15) if error < 0.8 else (18, 10) if error < 3 else (10, 5)
        grid = [[point(i / nu, j / nv) for j in range(nv + 1)] for i in range(nu)]
        vertices, normals, triangles = [], [], []
        for i in range(nu):
            for j in range(nv + 1):
                n = unit(cross(sub(grid[(i + 1) % nu][j], grid[i - 1][j]), sub(grid[i][min(j + 1, nv)], grid[i][max(j - 1, 0)])))
                x, y, z = grid[i][j]
                side = 1 if n[0] * 60 + n[1] * y + n[2] * z >= 0 else -1
                vertices.append((x, y, z))
                normals.append(tuple(side * q for q in n))
                if j:
                    d, e = i * (nv + 1) + j, ((i + 1) % nu) * (nv + 1) + j
                    triangles += [(d - 1, e - 1, e), (d - 1, e, d)]
        append_buffers(m, vertices, normals, triangles)

    s = Shape(relief=True)
    s.parts.append((120.0, build))
    s.tube(66, 0, 0, 45, 12, 20, pitch=90, size=40)         # closes it, also when nothing goes through
    return s


# --- The plug, what hums, and what lays the walls ---------------------------------------------------

def plug():
    """2 m thick, x from 0 (the side to the hall) to 200. Origin in the middle of the lower edge of that side. Its underside is seen, too."""
    deep, wide, tall = PLUG
    r = random.Random(77)
    s = Shape().box(deep / 2, 0, tall / 2, deep - 14, wide - 14, tall - 12)
    for i, y in enumerate((-1, 1)):
        s.box(deep / 2, y * (wide / 2 - 15), tall / 2, deep - i, 30, tall - i, size=30, bevel=2)
    for i, z in enumerate((17, tall - 17)):
        s.box(deep / 2, 0, z, deep - 1 - i, wide - 3, 34 - i, size=30, bevel=2)
    for i, y in enumerate((-80, 4, 86)):                    # fields between beams
        s.box(5, y, tall / 2, 10, 16, tall - 50, size=14, bevel=1.5)
    s.box(5.6, 0, 150, 11.2, wide - 40, 22, size=14, bevel=1.5)
    for i, (y, z, w, h) in enumerate(((-121, 92, 62, 90), (-38, 92, 60, 92), (46, 92, 58, 90), (126, 92, 56, 88), (-121, 224, 62, 112), (-38, 226, 60, 108), (46, 224, 58, 110), (126, 226, 56, 112))):
        s.box(4 + 0.3 * i, y, z, 7, w, h, pitch=r.uniform(-2, 2), size=7, bevel=1)
    for side in (-1, 1):                                    # a wide stripe of scratches from the last time it moved
        for k in range(5):
            s.box(1.2, side * (150 - 5 * k), 30 + 52 * k + 20, 3, 3, 70 + 12 * k, size=3)
    for x in range(26, 190, 34):                            # its underside
        s.box(x, 0, 3, 12, wide - 66, 9, size=9)
    for y in (-150, 150):
        for x in (45, 155):
            s.box(x, y, -1.5, 40, 26, 4, size=4)
    for y in (-95, 95):                                     # where it once was lifted
        s.box(deep / 2, y, tall + 10, 60, 16, 32, size=16, bevel=2).tube(deep / 2, y, tall + 14, 9, 22, 12, roll=90)
    return s, Shape().box(deep / 2, 0, tall / 2, deep, wide, tall)


def hummer():
    """The thing that hums, back at x = 0: a body with cooling fins, cables out of its top. 190 high."""
    s = Shape().box(34, 0, 88, 56, 108, 152, size=50, bevel=3).box(34, 0, 7, 66, 122, 14, bevel=1.5).box(34, 0, 170, 62, 116, 10, bevel=1.5)
    for i in range(11):
        s.box(69, -48 + 9.6 * i, 86, 16, 3.2, 118, size=10)
    for z in (40, 86, 132):
        s.box(74, 0, z, 5, 106, 6, size=5)
    for side in (-1, 1):
        for x in (22, 46):
            s.box(x, side * 57, 86, 5, 9, 128, size=9)
    for y in (-34, 0, 34):
        for k in range(4):
            s.tube(34, y, 179 + 7 * k, 9 - 1.2 * (k % 2), 5, 12)
        s.path([(34, y, 200), (33, y, 222), (22, y * 0.8, 246), (8, y * 0.6, 262)], 3.4, 8)
    s.box(4, 0, 100, 8, 40, 20, size=8)
    return s, Shape().box(38, 0, 95, 76, 118, 190)


def layer():
    """The machine that lays the walls, bead by bead. It crawls along +Y with its back to the wall at x = 0, origin at the wall in the height of its nozzle. About 130 wide,
    its hose comes from 4 m above."""
    s = Shape().box(36, 0, 52, 36, 96, 52, size=50, bevel=4).box(36, 0, 82, 26, 70, 12, bevel=2).box(20, 0, 52, 8, 108, 34, size=30, bevel=2)
    for y in (-52, 52):                                     # rollers that hold on to the wall
        for z in (40, 68):
            s.tube(12, y, z, 9, 15, 14, size=18).box(20, y, z, 14, 6, 22, size=14)
    s.tube(38, 14, 100, 21, 32, 16, size=40).tube(38, 14, 118, 24, 5, 16, size=20)          # where the stuff goes in
    s.path([(36, -30, 40), (34, -46, 24), (22, -54, 10), (12, -56, 3)], 7, 10, size=14)      # and where it comes out
    s.box(9, -57, 1, 12, 20, 7, size=12, bevel=2).box(8, 2, 6, 9, 84, 5, size=10)           # behind the nozzle a trowel that smooths the bead
    s.path([(38, 14, 118), (40, 15, 160), (52, 20, 226), (48, 14, 300), (26, 4, 372), (14, 0, 420)], 7.5, 10, size=15)
    for z in (140, 372):
        s.tube(40 if z < 200 else 26, 14 if z < 200 else 4, z, 10, 9, 12, size=12)
    s.box(12, 0, 424, 18, 34, 22, bevel=2)
    for y in (-13, 13):
        s.tube(8, y, 424, 8, 8, 12, pitch=90, size=16)
    s.box(60, 0, 90, 14, 62, 5, pitch=-28, size=30).box(54, 0, 84, 5, 8, 14, size=10)       # a shade, the lamp sits below it
    return s


# --- Build --------------------------------------------------------------------------------

metal, paint, cable = (existing(n) for n in ('M_Metal', 'M_Door', 'M_Cable'))
grown = grown_material('M_Seam_Grown')
# Rails, posts and frames: grey-green paint on steel. For SM_Block, which is scaled
own_material('M_Seam_Paint_Box', (EVEN,), **{**PRIMER, 'color': (0.105, 0.125, 0.105)}, world=True)
# Around the slit: nearly black, so that the own lamp does not outshine what is behind it
own_material('M_Seam_Dark_Box', (EVEN,), **{**PRIMER, 'color': (0.0035, 0.0035, 0.004), 'roughness': 0.85, 'metallic': 0.0, 'rust': False}, world=True)
meshes = {}


def add(name, shape, material, **more):
    shape, hull = shape if isinstance(shape, tuple) else (shape, None)
    meshes[name] = static_mesh(name, shape, material, hull, **more)


add('SM_Seam_Old_A', old_plates(3), paint)
add('SM_Seam_Old_B', old_lines(4), metal)
add('SM_Seam_New_A', new_mass(5), grown)
add('SM_Seam_New_B', tongues(6), grown)
add('SM_Seam_Roof', roof(7), grown)
add('SM_Seam_Rib', rib(8), grown)
add('SM_Seam_Foot', foot(9), grown)
add('SM_Seam_Slabs', slabs(10), grown)
add('SM_Seam_Veins', veins(11), cable)
add('SM_Seam_Veins_Box', veins_box(), metal)
add('SM_Seam_Columns', columns(12), grown)
add('SM_Seam_Mass_A', room_mass(14), grown)
add('SM_Seam_Mass_B', room_mass(15), grown)
add('SM_Seam_Plug', plug(), existing('M_Builders_Primer'), lod_scale=1.0)
add('SM_Seam_Hummer', hummer(), metal, lod_scale=1.0)
add('SM_Seam_Collar', collar(13), grown)
add('SM_Seam_Layer', layer(), existing('M_Builders_Primer'), lod_scale=1.0)

RESULT = report(meshes)
