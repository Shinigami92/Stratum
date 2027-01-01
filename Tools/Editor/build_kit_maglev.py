"""Builds the meshes and materials of the maglev line in /Game/Stratum/Greybox. Units are cm. Safe to run again.
Needs build_textures.py and build_kit.py. build_maglev.py places everything and also needs build_kit_demo.py and build_kit_far.py.

All meshes use the coordinates of the train: its middle on the cabin floor is the origin, +X is the way to station B, the big windows are at +Y,
the door and the platforms at -Y. During a ride the train stands still and all the rest moves along X.

What moves cannot use the textures that are mapped by world position (M_Concrete_Block), they would slide. Most of it is unlit: the light of the long
lines in the tunnel has a simple formula, so it costs next to nothing and doesn't need a single real lamp.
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
from kit_lib import QUERIES, Shape, append_buffers, cross, custom, dot, existing, lib, material, mel, new_material, report, static_mesh, sub, unit

# --- Numbers that the map script needs as well ---------------------------------

PIECE = 12000               # one piece of tunnel
SWELL = 6000                # the light lines get brighter and darker over this distance: 60 m at 25 m/s are 0.42 Hz
TUNNEL_Y, TUNNEL_LOW, TUNNEL_HIGH = 400, -300, 460
BEAM_TOP = -112
MOUTH_A, MOUTH_B = 6000, 42000      # way from the standing train to the tunnel, at each station

CABIN_X, CABIN_Y, CABIN_HIGH, SKIN = 380, 150, 242, 16
WINDOW_LOW, WINDOW_HIGH = 98, 218              # high enough for eyes at 1.7 m and for a view up from a seat
DOOR_HALF, DOOR_HIGH = 80, 212
EDGE, BACK = -180, -800             # platforms: the edge at the train and the wall behind
HALL_A = (-9000, 6000, -830, 3200, -1500, 2200)
CORRIDOR = (-720, -480, -1600, 260)         # x0, x1, end, height

# Mist of the hall at station B. Black shapes stand in front of it.
PALE, DARK, DEEP = (0.105, 0.150, 0.200), (0.0060, 0.0094, 0.0150), (0.0026, 0.0044, 0.0076)
LIGHT_FROM = (0.34, 0.94)           # where the mist is brightest, seen from the train
MIST_REACH = 180000                 # at this distance a third of a shape's own darkness is left


def mist(x, y, z):
    """The same as MIST below, for the glow at the end of the tunnel. Takes a direction of length 1."""
    band = math.exp(-z * z * (5.0 if z > 0 else 9.0))
    light = max(x * LIGHT_FROM[0] + y * LIGHT_FROM[1], 0.0) ** 3
    share, deep = band * (0.22 + 0.78 * light), min(max(-1.4 * z, 0.0), 1.0)
    return tuple((d + (p - d) * share) * (1 - deep) + b * deep for p, d, b in zip(PALE, DARK, DEEP))


# --- Materials -------------------------------------------------------------------

def float3(value):
    return 'float3(' + ', '.join(f'{v:.5f}' for v in value) + ')'


# How much of a pixel a line covers, so it turns into its average in the distance instead of flickering
LINE_SHARE = '''
float LineShare(float from, float wide, float covered)
{
    return saturate((min(from + 0.5 * covered, 0.5 * wide) - max(from - 0.5 * covered, -0.5 * wide)) / covered);
}
'''

# Vertex colors of Painted: R is how bright a part is, G random per part, B above 0.9 means it glows (R then picks cold or warm), B 0.5 is the lining.
# Light of endless lines falls off with 1 / distance. All positions are in the mesh, so nothing changes when it moves.
# There is only one lamp per pixel, the closest one. Lamps are far enough apart that nobody sees the border.
# Dirt and joints are large and soft, because they pass at 25 m/s. The noise is a texture, its mips take out what is smaller than a pixel.
LINE_LIT = '''
float3 n = normalize(Normal);
float dist = length(Parameters.WorldPosition_CamRelative);
float pixel = 2.0 * dist * ResolvedView.ViewSizeAndInvSize.z / ResolvedView.ViewToClip[0][0];
float swell = lerp(SWELL_LOW, 1.0, 0.5 + 0.5 * cos(Pos.x * 6.2831853 / SWELL_LENGTH));
// Along a surface and down on it. Wall, slope and ceiling continue each other
float2 at = abs(n.x) > 0.7 ? Pos.yz : float2(Pos.x, Pos.z - abs(Pos.y));
float2 covered = abs(ddx(at)) + abs(ddy(at)) + 0.01;
// The sizes fit into a piece of tunnel, so the pattern goes on in the next one
float3 zones = Texture2DSample(Clouds, CloudsSampler, at / 4000.0).rgb;
float3 streaks = Texture2DSample(Clouds, CloudsSampler, at * float2(1.0, 0.14) / 750.0).rgb;
float grain = Texture2DSample(Clouds, CloudsSampler, at / 240.0).g;
float3 color;
if (Paint.b > 0.9)
{
    // A line that is thinner than a pixel would glitter, so it gets darker instead. Failing lamps have an R between 0.5 and 1
    color = (Paint.r > 0.5 ? COLD_GLOW * swell * saturate(2.0 * Paint.r - 1.0) : WARM_GLOW) * saturate(GLOW_WIDTH / pixel);
}
else
{
    float light = 0.0;
LINES
    color = light * swell * COLD_TINT + AMBIENT * (0.75 + 0.25 * n.z);
    float4 lamp = LAMP;
    float3 l = lamp.xyz - Pos;
    float l2 = dot(l, l) + max(900.0, lamp.w);      // strong ones are large, so nothing next to them burns out
    color += WARM_TINT * lamp.w * saturate(dot(n, l) * rsqrt(l2)) / l2;

    float dirt = lerp(0.80, 1.22, smoothstep(0.36, 0.60, zones.r)) * lerp(0.84, 1.16, grain) * GRIME;
    float stain = smoothstep(0.51, 0.65, streaks.r) * RUN * (1.0 - 0.75 * smoothstep(0.38, 0.55, zones.r));      // in groups, or it would blink
    if (Paint.b > 0.2)
    {
        // The lining: segments with uneven joints, and two plates on each. Every one has its own shade, one in six was replaced by a darker one.
        // Both sides of a joint are mixed by their share of the pixel
        float2 s = float2(at.x / SEGMENT, (Pos.z - ROW_FROM) / ROW_TALL + 0.5);
        float2 i = floor(s);
        float2 off = (s - i - float2(lerp(0.35, 0.65, frac(i.x * 0.618034 + 0.27)), 0.5)) * float2(SEGMENT, ROW_TALL);
        float next = i.x + 1.0 >= SEGMENTS ? 0.0 : i.x + 1.0;
        float4 plate = frac(float4(i.x, next, i.x, next) * 0.754878 + (i.y + float4(0.0, 0.0, 1.0, 1.0)) * 0.569840 + (Pos.y > 0.0 && n.z > -0.9 ? 0.31 : 0.0));
        plate = (0.84 + 0.28 * plate) * (1.0 - 0.42 * step(plate, float4(0.17, 0.17, 0.17, 0.17)));
        float2 beyond = saturate(off / covered + 0.5);
        plate.xy = lerp(plate.xy, plate.zw, beyond.y);
        dirt *= lerp(plate.x, plate.y, beyond.x);
        dirt *= 1.0 - 0.42 * max(LineShare(off.x, 11.0, covered.x), 0.8 * LineShare(off.y, 8.0, covered.y));
        dirt *= 1.0 - 0.34 * exp(-abs(off.x) / 45.0) * smoothstep(0.40, 0.58, zones.b + 0.3 * (streaks.g - 0.5));       // damp beside a joint
    }
    color *= Paint.r * lerp(0.88, 1.12, Paint.g) * dirt * lerp(float3(1.0, 1.0, 1.0), float3(0.70, 0.59, 0.50), stain);
}
return lerp(AIR, color, exp(-dist / REACH));
'''
ONE_LINE = '''    { float2 d = float2(LINE_Y, LINE_Z) - Pos.yz; float r = rsqrt(dot(d, d) + SOFT); light += STRENGTH * r * (saturate(dot(n.yz, d) * r) + 0.3 * abs(n.x)); }
'''
# The two lines of the tunnel. Where the closer one has a gap or a failing lamp, its light is missing on the wall as well, with soft ends. That is the exact
# formula for a piece of a line. In the side rooms only the line across the tunnel can be seen, and some light that falls in through the opening.
LINES_WITH_GAPS = '''    float side = Pos.y > 0.0 ? 1.0 : -1.0;
    if (abs(Pos.y) < WALL_Y)
    {
        float2 d = float2(side * LINE_Y, LINE_Z) - Pos.yz;
        float r2 = dot(d, d) + SOFT;
        float r = rsqrt(r2);
        float missing = 0.0;
GAPS
        light += (1.0 - missing) * STRENGTH * r * (saturate(dot(n.yz, d) * r) + 0.3 * abs(n.x));
    }
    else
        light += 0.055 * exp((WALL_Y - abs(Pos.y)) / 1300.0) * (0.6 + 0.4 * n.z);
'''
FOUR_GAPS = '''        { float4 a = Pos.x - (side > 0.0 ? FROM_R : FROM_L); float4 b = Pos.x - (side > 0.0 ? TO_R : TO_L);
          missing += 0.5 * dot(a * rsqrt(a * a + r2) - b * rsqrt(b * b + r2), side > 0.0 ? SHARE_R : SHARE_L); }
'''


def constant_color(node, value, y):
    return node(unreal.MaterialExpressionConstant3Vector, -900, y, constant=unreal.LinearColor(*value, 1)), ''


def through_vertex(node, kind, y):
    """The value of a node that only exists in the vertex shader."""
    passed = node(unreal.MaterialExpressionVertexInterpolator, -900, y)
    if not mel.connect_material_expressions(node(kind, -1100, y), '', passed, ''):
        raise RuntimeError('Vertex value was not connected')
    return passed, ''


def vertex_paint(node):
    paint = node(unreal.MaterialExpressionVertexColor, -900, 500)
    return paint, ''


def noise_texture(node):
    """T_Noise: three different clouds, the same on all sides, so it can be repeated."""
    asset = lib.load_asset('/Game/Stratum/Textures/T_Noise')
    if not asset:
        raise RuntimeError('T_Noise is missing. Run build_textures.py first.')
    return node(unreal.MaterialExpressionTextureObject, -900, 1100, texture=asset, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''


def finish_unlit(mat, color, name):
    if not mel.connect_material_property(color, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f'{name}: color was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


def line_lit_material(name, lines, strength, soft, ambient, air, reach, lamp='float4(0.0, 0.0, 0.0, 0.0)', swell_low=1.0, gaps=None,
                      segment=(1000.0, 12), row=(100000.0, 96.0), run='1.0', grime='1.0', still=False, gone=None):
    """For the inside of the tunnel and for hall A. `lines`: (y, z) of long lights along X. `soft`: their thickness, so that nothing next to them burns out.
    `lamp`: HLSL for place and strength of the closest warm lamp. `gaps`: (from, to, missing share) in the line at +Y and in the one at -Y, then `lines`
    is only the one at +Y. `segment`: length of a piece of lining and after how many of them the pattern starts again. `row`: distance and height of the
    joints along X. `run` and `grime`: HLSL for how strong stains are and how much darker it is close to a floor. `still`: the same everywhere along X, so nothing
    shows how fast it passes. `gone`: from this distance on it is black, whatever `reach` says."""
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_instanced_static_meshes=True)
    code = ''.join(ONE_LINE.replace('LINE_Y', f'{y:.1f}').replace('LINE_Z', f'{z:.1f}') for y, z in lines)
    if gaps:
        (y, z), = lines
        count = max(len(side) for side in gaps)
        gaps = [[*side, *[(0.0, 0.0, 0.0)] * (-(-count // 4) * 4 - len(side))] for side in gaps]
        fours = ''
        for i in range(0, len(gaps[0]), 4):
            fours += FOUR_GAPS
            for key, side, value in (('FROM_R', 0, 0), ('TO_R', 0, 1), ('SHARE_R', 0, 2), ('FROM_L', 1, 0), ('TO_L', 1, 1), ('SHARE_L', 1, 2)):
                fours = fours.replace(key, 'float4(' + ', '.join(f'{gap[value]:.2f}' for gap in gaps[side][i:i + 4]) + ')')
        code = LINES_WITH_GAPS.replace('GAPS\n', fours) + ONE_LINE.replace('LINE_Y', '-side * LINE_Y')
        for key, value in (('LINE_Y', y), ('LINE_Z', z), ('WALL_Y', TUNNEL_Y + 36.0)):
            code = code.replace(key, f'{value:.1f}')
    code = LINE_LIT.replace('LINES\n', code)
    if gone:
        code = code.replace('exp(-dist / REACH)', f'exp(-dist / REACH) * smoothstep(0.0, 1.0, ({gone:.1f} - dist) / {0.55 * gone:.1f})')
    if still:
        code = f'Pos.x = {SWELL / 4:.1f};\n' + code
    for key, value in (('SWELL_LENGTH', f'{SWELL:.1f}'), ('SWELL_LOW', f'{swell_low:.3f}'), ('GLOW_WIDTH', '10.0'),
                       ('STRENGTH', f'{strength:.2f}'), ('SOFT', f'{soft * soft:.1f}'), ('LAMP', lamp), ('REACH', f'{reach:.1f}'),
                       ('SEGMENTS', f'{segment[1]:.1f}'), ('SEGMENT', f'{segment[0]:.1f}'), ('ROW_TALL', f'{row[0]:.1f}'), ('ROW_FROM', f'{row[1]:.1f}'),
                       ('RUN', run), ('GRIME', grime),
                       ('COLD_GLOW', float3((0.36, 0.47, 0.60))), ('WARM_GLOW', float3((0.90, 0.50, 0.20))),
                       ('COLD_TINT', float3((0.76, 0.96, 1.18))), ('WARM_TINT', float3((1.0, 0.56, 0.25))), ('AMBIENT', float3(ambient)), ('AIR', float3(air))):
        code = code.replace(key, value)
    color = custom(node, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, preamble=LINE_SHARE, Pos=through_vertex(node, unreal.MaterialExpressionLocalPosition, 100),
                   Normal=through_vertex(node, unreal.MaterialExpressionPreSkinnedNormal, 300), Paint=vertex_paint(node), Clouds=noise_texture(node))
    return finish_unlit(mat, color, name)


MIST = f'''
float3 MaglevMist(float3 d)
{{
    float band = exp(-d.z * d.z * (d.z > 0.0 ? 5.0 : 9.0));
    float light = saturate(dot(d.xy, float2({LIGHT_FROM[0]}, {LIGHT_FROM[1]})));
    float3 color = lerp({float3(DARK)}, {float3(PALE)}, band * (0.22 + 0.78 * light * light * light));
    return lerp(color, {float3(DEEP)}, saturate(-1.4 * d.z));
}}
'''

# Dark shapes in the mist. Mist lights them from all sides, so even an underside close by is not black. It is thicker below the player and thinner above.
# Works with the vertex colors of SM_Far_* too: their B stays between 0.1 and 0.8. Their G is evenly spread, the one of Painted is mostly low.
# Weather and joints are in the coordinates of the mesh, because the station moves with the train. Every box has its own.
IN_MIST = '''
float3 ray = Parameters.WorldPosition_CamRelative;
float dist = max(length(ray), 1.0);
float3 dir = ray / dist;
float3 n = normalize(Normal);
bool painted = Paint.b < 0.1;
float id = floor(Paint.g * 255.0 + 0.5);        // a whole number, because the last digits differ between pixels
float3 face = abs(cross(ddx(Pos), ddy(Pos)));
float2 at = face.z > max(face.x, face.y) ? Pos.xy : float2(Pos.x + Pos.y, Pos.z);
float2 covered = abs(ddx(at)) + abs(ddy(at)) + 0.01;
at += float2(613.0, 379.0) * id;
float3 zones = Texture2DSample(Clouds, CloudsSampler, at / (painted ? 10500.0 : 30000.0)).rgb;
float3 streaks = Texture2DSample(Clouds, CloudsSampler, at * float2(1.0, 0.13) / (painted ? 1700.0 : 9000.0)).rgb;
float shade = (painted ? lerp(0.40, 1.34, sqrt(Paint.g)) * 4.0 * Paint.r : lerp(0.6, 1.4, Paint.g)) * lerp(0.85, 1.15, Instance);     // 0.5 is the normal brush
shade *= lerp(0.76, 1.16, smoothstep(0.32, 0.66, zones.r)) * (1.0 - 0.18 * smoothstep(0.46, 0.70, streaks.g));
if (painted)
{
    // Joints of what was cast in one go, 2.4 to 5.6 m high and up to 12 m long
    float2 part = lerp(float2(240.0, 520.0), float2(560.0, 1200.0), frac(id * float2(0.618034, 0.754878)));
    float2 off;
    off.x = (frac(at.y / part.x) - 0.5) * part.x;
    off.y = (frac(at.x / part.y + 0.381966 * floor(at.y / part.x)) - 0.5) * part.y;        // never one above the other
    shade *= 1.0 - max(0.24 * LineShare(abs(off.x) - 0.5 * part.x, 12.0, covered.y), 0.17 * LineShare(off.y, 12.0, covered.x));
}
float thick = ray.z < 0.0 ? 1.0 - ray.z / 90000.0 : 1.0 / (1.0 + ray.z / 150000.0);
float t = 1.0 - exp(-dist * thick / MIST_REACH);
float3 color = shade * (DARK * (0.62 + 0.20 * n.z) + PALE * 0.11 * saturate(dot(n.xy, float2(LIGHT_X, LIGHT_Y))));
if (Paint.b > 0.9)
{
    float pixel = 2.0 * dist * ResolvedView.ViewSizeAndInvSize.z / ResolvedView.ViewToClip[0][0];
    // The small lamps on the walls are smaller than a pixel far away, so they fade. The large ones are made for the distance
    float glow = Paint.b > 0.97 ? 6.0 / pixel + saturate((dist - 30000.0) / 30000.0) : 15.0 / pixel;
    color = (Paint.r > 0.5 ? float3(0.30, 0.40, 0.52) : float3(1.1, 0.60, 0.24)) * saturate(glow);
    t *= 0.7;
}
return lerp(color, MaglevMist(dir), t);
'''


def mist_materials(shapes, backdrop):
    """The material of everything in hall B, and the one of the sphere behind it. Both use the same mist, so far shapes melt into the background."""
    mat, node = new_material(shapes, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_instanced_static_meshes=True)
    code = IN_MIST
    for key, value in (('MIST_REACH', f'{MIST_REACH:.1f}'), ('DARK', float3(DARK)), ('PALE', float3(PALE)), ('LIGHT_X', str(LIGHT_FROM[0])), ('LIGHT_Y', str(LIGHT_FROM[1]))):
        code = code.replace(key, value)
    color = custom(node, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, preamble=MIST + LINE_SHARE, Normal=(node(unreal.MaterialExpressionVertexNormalWS, -900, 300), ''),
                   Paint=vertex_paint(node), Instance=(node(unreal.MaterialExpressionPerInstanceRandom, -900, 700), ''),
                   Pos=through_vertex(node, unreal.MaterialExpressionLocalPosition, 900), Clouds=noise_texture(node))
    finish_unlit(mat, color, shapes)

    sky, node = new_material(backdrop, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    # The input is not needed, but a custom node without one cannot be told apart from a constant
    color = custom(node, 'return MaglevMist(normalize(Parameters.WorldPosition_CamRelative)) + 0.0 * Unused;', unreal.CustomMaterialOutputType.CMOT_FLOAT3, preamble=MIST,
                   Unused=(node(unreal.MaterialExpressionPixelDepth, -900, 300), ''))
    return mat, finish_unlit(sky, color, backdrop)


def mouth_material(name):
    """The way out of the tunnel, seen from far away. AStratumMaglev writes color and brightness into custom primitive data 0 to 3.
    The brush of the parts makes the soft glow around it."""
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
    glow = node(unreal.MaterialExpressionVectorParameter, -900, 0, parameter_name='Glow', use_custom_primitive_data=True, primitive_data_index=0,
                default_value=unreal.LinearColor(0, 0, 0, 0))
    color = node(unreal.MaterialExpressionMultiply, -500, 0)
    mel.connect_material_expressions(glow, '', color, 'A')
    if not mel.connect_material_expressions(glow, 'A', color, 'B'):
        raise RuntimeError(f'{name}: brightness was not connected')
    soft = node(unreal.MaterialExpressionMultiply, -250, 0)
    mel.connect_material_expressions(color, '', soft, 'A')
    if not mel.connect_material_expressions(vertex_paint(node)[0], 'R', soft, 'B'):
        raise RuntimeError(f'{name}: vertex color was not connected')
    return finish_unlit(mat, soft, name)


# --- Shapes ------------------------------------------------------------------------

def rounded(points, radius, steps=4):
    """A list of points with its corners cut round, for pipes. `radius`: how far from a corner the bend starts."""
    found = [points[0]]
    for a, corner, b in zip(points, points[1:], points[2:]):
        p, q = ([corner[k] + radius * v for k, v in enumerate(unit(sub(end, corner)))] for end in (a, b))
        found += [tuple((1 - t) ** 2 * p[k] + 2 * t * (1 - t) * corner[k] + t * t * q[k] for k in range(3)) for t in (i / steps for i in range(steps + 1))]
    return [*found, points[-1]]


class Boxes(Shape):
    def span(self, x0, x1, y0, y1, z0, z1, **more):
        """A box between two corners."""
        return self.box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), **more)

    def rail(self, x0, y0, x1, y1, z=0.0, post=200.0):
        """A railing as in map_lib.py: 110 cm high, bars at 38, 74 and 110 cm. Along X or Y only."""
        length = abs(x1 - x0) + abs(y1 - y0)
        along_x = y0 == y1
        for h in (38, 74, 110):         # a little lower along Y, because the bars run into each other at the corners
            self.box((x0 + x1) / 2, (y0 + y1) / 2, z + h - (2.5 if along_x else 3.2), length if along_x else 5, 5 if along_x else length, 5)
        n = max(1, round(length / post))
        for i in range(n + 1):
            self.box(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, z + 52.5, 4, 4, 105)
        return self

    def frame(self, axis, at, u0, u1, z0, z1, width, depth):
        """A frame around an opening in a wall across `axis`, centered on `at`. It covers the cut in the wall: in the same plane, both would flicker."""
        lip = 0.8
        for a, b, low, high, thick in ((u0 - width, u1 + width, z0 - width, z0 + lip, depth), (u0 - width, u1 + width, z1 - lip, z1 + width, depth),
                                       (u0 - width, u0 + lip, z0 - 1, z1 + 1, depth - 1.0), (u1 - lip, u1 + width, z0 - 1, z1 + 1, depth - 1.0)):
            if axis == 'y':
                self.span(a, b, at - thick / 2, at + thick / 2, low, high)
            else:
                self.span(at - thick / 2, at + thick / 2, a, b, low, high)
        return self

    def solid(self, *rings, size=10.0):
        """For slanted parts: `rings` are cross-sections one behind the other, each with four corners in the same order around it.
        Faces of such a part are not checked for z-fighting, so keep them a centimeter away from others."""
        def build(m, error):
            vertices, normals, triangles = [], [], []
            for i, (a, b) in enumerate(zip(rings, rings[1:])):
                middle = [sum(p[k] for p in (*a, *b)) / 8 for k in range(3)]
                faces = [(a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]) for j in range(4)]
                faces += ([a] if i == 0 else []) + ([b] if i == len(rings) - 2 else [])
                for face in faces:
                    n = unit(cross(sub(face[2], face[0]), sub(face[3], face[1])))
                    if dot(n, sub([sum(p[k] for p in face) / 4 for k in range(3)], middle)) < 0:
                        n = (-n[0], -n[1], -n[2])
                    first = len(vertices)
                    vertices += face
                    normals += [n] * 4
                    triangles += [(first, first + 1, first + 2), (first, first + 2, first + 3)]
            append_buffers(m, vertices, normals, triangles)

        self.parts.append((size, build))
        return self

    def skin(self, columns, rows, point, inside, size=1000.0):
        """A round surface that is only seen from outside. `point(u, v)` as in sheet(), `inside`: a place behind it."""
        grid = [[point(i / columns, j / rows) for j in range(rows + 1)] for i in range(columns + 1)]           # now, because `point` may use the variable of a loop

        def build(m, error):
            vertices, normals, triangles = [], [], []
            for i in range(columns + 1):
                for j in range(rows + 1):
                    n = cross(sub(grid[min(i + 1, columns)][j], grid[max(i - 1, 0)][j]), sub(grid[i][min(j + 1, rows)], grid[i][max(j - 1, 0)]))
                    n = unit(n) if dot(n, n) > 1e-9 else unit(sub(grid[i][j], inside))
                    vertices.append(grid[i][j])
                    normals.append(n if dot(n, sub(grid[i][j], inside)) >= 0 else (-n[0], -n[1], -n[2]))
                    if i and j:
                        d = i * (rows + 1) + j
                        a, b, c = d - rows - 2, d - rows - 1, d - 1
                        triangles += [(a, b, d), (a, d, c)]
            append_buffers(m, vertices, normals, triangles)

        self.parts.append((size, build))
        return self

    def cable(self, a, b, sag, radius, steps=8, sides=5):
        """Hangs between two points."""
        return self.path([(*(a[k] + (b[k] - a[k]) * i / steps for k in range(2)), a[2] + (b[2] - a[2]) * i / steps - 4 * sag * i / steps * (1 - i / steps))
                          for i in range(steps + 1)], radius, sides)

    def wall_pipe(self, x0, x1, y, z, radius, wall):
        """A pipe along X on a wall at `wall`. Both ends turn into it through a flange."""
        inside = wall + (wall - y) * 0.6
        self.path(rounded([(x0, inside, z), (x0, y, z), (x1, y, z), (x1, inside, z)], abs(wall - y)), radius, 10)
        for x in (x0, x1):
            self.tube(x, wall, z, radius * 2, 10, 12, roll=90)
        return self

    def beam(self, x0, x1, y=0.0):
        """What carries the train. The upper part sticks out, the skirts of the train reach around it."""
        return self.span(x0, x1, y - 120, y + 120, BEAM_TOP - 38, BEAM_TOP).span(x0, x1, y - 80, y + 80, TUNNEL_LOW, BEAM_TOP - 30)

    def portal(self, x0, x1, half=305.0, low=-205.0, high=378.0, cut=90.0):
        """A plain frame in the end of the tunnel. It hides the ends of pipes and ribs, so that the outline of the way out is clean."""
        y, z0, z1 = HOLE[1] + 8, HOLE[2] - 8, HOLE[3] + 8
        self.span(x0, x1, -y, -half, z0, z1).span(x0, x1, half, y, z0, z1)
        self.span(x0 + 1, x1 - 1, -y + 1, y - 1, z0 + 1, low).span(x0 + 1, x1 - 1, -y + 1, y - 1, high, z1 - 1)
        for side in (-1, 1):
            p, q = side * (half - cut), side * (half + 2)
            self.solid(*([(x, p, high + 2), (x, q, high - cut), (x, q + side * 9, high - cut), (x, q + side * 9, high + 2)] for x in (x0 + 2, x1 - 2)))
        return self


class Painted(Boxes):
    """Boxes with a brightness per part, for the unlit materials above."""
    COLD_LIGHT, WARM_LIGHT = (1.0, 1.0), (0.0, 1.0)
    COLD_SPOT, WARM_SPOT, DEAD_SPOT = (1.0, 0.95), (0.0, 0.95), (0.3, 0.0)      # small lamps in the mist
    FAILING_LIGHT = (0.836, 1.0)                            # a third of COLD_LIGHT, only in the tunnel
    LINING = 0.5                                            # instead of the glow: a wall with joints, only in the tunnel and in hall A

    def __init__(self):
        super().__init__()
        self.marks = [(0, 0.22, 0.0)]

    def brush(self, shade, glow=0.0):
        """Applies to all parts that follow."""
        self.marks.append((len(self.parts), shade, glow))
        return self

    def mesh(self, error=0.0, meters=False):
        m = unreal.new_object(unreal.DynamicMesh)
        colors = []
        for i, (size, build) in enumerate(self.parts):
            if i and size < error:
                continue
            build(m, error)
            _, shade, glow = [mark for mark in self.marks if mark[0] <= i][-1]
            # Compared with pictures of the game, the material gets about shade ** 2: 0.2 is nearly black, 0.5 a quarter of white
            color = unreal.LinearColor(shade ** 2.2, random.Random(i * 7 + 3).random() ** 2.2, glow, 1)
            colors += [color] * (QUERIES.get_vertex_count(m) - len(colors))
        unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(m, unreal.GeometryScript_List.convert_array_to_color_list(colors))
        return m


# --- The cabin ------------------------------------------------------------------------

X, Y, HIGH, OUT = CABIN_X, CABIN_Y, CABIN_HIGH, CABIN_Y + SKIN
BIG_WINDOWS = [(-317.5, -152.5), (-82.5, 82.5), (152.5, 317.5)]
SIDE_WINDOWS = [(-315, -165), (165, 315)]
END_WINDOW = (-55, 55, 98, 206)


def cabin_shell():
    """Walls and roof. Whole strips above and below the windows, and posts that reach a little into them, so there are no cracks between boxes."""
    s = Boxes()
    end = X + SKIN
    low, high = WINDOW_LOW, WINDOW_HIGH
    s.span(-end, end, Y, OUT, -12, low).span(-end, end, Y, OUT, high, HIGH + 12)
    for a, b in ((-end, -317.5), (-152.5, -82.5), (82.5, 152.5), (317.5, end)):
        s.span(a, b, Y + 0.6, OUT - 0.6, low - 2, high + 2)
    s.span(-end, end, -OUT, -Y, DOOR_HIGH, HIGH + 12)
    for side in (-1, 1):
        s.span(side * DOOR_HALF, side * end, -OUT, -Y, -12, low)
        s.span(side * DOOR_HALF, side * end, -OUT + 0.3, -Y - 0.3, high, DOOR_HIGH + 2)
        s.span(side * DOOR_HALF, side * 165, -OUT + 0.6, -Y - 0.6, low - 2, high + 2)
        s.span(side * 315, side * end, -OUT + 0.6, -Y - 0.6, low - 2, high + 2)
    u0, u1, w0, w1 = END_WINDOW
    for side in (-1, 1):
        a, b = side * X, side * end
        s.span(a, b, -Y - 4, Y + 4, -12, w0).span(a, b, -Y - 4, Y + 4, w1, HIGH + 12)
        s.span(a + side * 0.6, b - side * 0.6, -Y - 4, u0, w0 - 2, w1 + 2).span(a + side * 0.6, b - side * 0.6, u1, Y + 4, w0 - 2, w1 + 2)
    s.span(-X - 6, X + 6, -Y - 6, Y + 6, HIGH, HIGH + 11)                       # ceiling
    s.span(-X - 4, X + 4, -128, 128, HIGH + 9, HIGH + 34)                       # roof
    s.span(-X, X, -Y + 6, Y - 6, -96, -10)                                      # the body below the floor. All the rest outside is in hull()
    # Inside: a flat band below the windows and a rounded corner to the ceiling
    for side in (-1, 1):
        s.box(0, side * (Y - 8), HIGH - 8, 2 * X, 26, 3, roll=side * 45)
    s.span(-X, X, Y - 1.5, Y + 2, 60, 88)
    return s


NOSE_FROM, NOSE, WAIST = CABIN_X + SKIN + 2, 258.0, -70.0         # where the nose begins, how long it is, and the height at which it is widest
LAMP_Y, LAMP_AT = 66.0, -46.0


def nose_size(x):
    """Half its width, how high it is above WAIST, and how angular, 2 is an ellipse."""
    q = min(max((x - NOSE_FROM) / NOSE, 0.0), 1.0)
    return 160 * (1 - q ** 5) ** 0.4 + 8 * (1 - q) ** 3, 159 * (1 - q ** 1.9) ** 0.741, 2.4 + 5.6 * (1 - q) ** 1.5


def nose(u, v, off=0.0):
    """The bonnet: u from the cabin to the tip, v from one side over the top to the other. `off`: that far outside of it."""
    x = NOSE_FROM + NOSE * math.sin(math.pi / 2 * min(u, 0.9999))
    wide, high, n = nose_size(x)
    c, d = math.cos(math.pi * v), math.sin(math.pi * v)
    return (x + off * u ** 3, (wide + off) * math.copysign(abs(c) ** (2 / n), c), WAIST + (high + off) * max(d, 0.0) ** (2 / n))


def nose_at(y, z):
    """x of the bonnet at this place, seen from the front."""
    low, high = 0.0, NOSE
    for _ in range(40):
        middle = (low + high) / 2
        wide, up, n = nose_size(NOSE_FROM + middle)
        outside = up < 0.01 or wide < 0.01 or abs(y / wide) ** n + abs((z - WAIST) / up) ** n > 1
        low, high = (low, middle) if outside else (middle, high)
    return NOSE_FROM + low


FRONT_FROM, FRONT_HALF = 392.0, 169.5


def front(turn, z, off=0.0, half=FRONT_HALF, back=0.0):
    """What stands above the bonnet: it leans back and is round at the corners. `turn`: 0 in the middle, +-90 at the sides of the train."""
    a, n = 84 - 0.36 * (z - 80) + off + back, 3.2
    c, d = max(math.cos(math.radians(turn)), 0.0), math.sin(math.radians(turn))
    return FRONT_FROM - back + max(a, 1.0) * c ** (2 / n), half * math.copysign(abs(d) ** (2 / n), d), z


PILLAR = 19.0                               # `turn` at which the window ends


def windscreen(m, off):
    def point(u, v):
        x, y, z = front((2 * u - 1) * (PILLAR + 1.6), 74 + 146 * v, off)
        return m * x, y, z
    return point


def hull():
    """The outside of the train, a skin around cabin_shell(): both ends lean back, the skirts reach around the beam with a gap of a hand's width, and
    there is equipment on the roof. Nothing of it can be seen from inside, except the nose through the front window. It keeps away from the
    windows and from the doors, which slide along the outside at -Y."""
    s = Boxes()
    end = X + SKIN
    for m in (-1, 1):
        # Nose: low enough to look over it, round towards the front. A skin of plates on a second one, so there is a groove between them. rubber() makes it black
        def seen(p):
            return m * p[0], p[1], p[2]
        behind = (m * (end - 40), 0.0, WAIST - 40)
        s.skin(18, 36, lambda u, v: seen(nose(u, v)), behind)
        for u0, u1, v0, v1, across, along in ((0.0, 0.53, 0.0, 0.294, 9, 8), (0.0, 0.53, 0.306, 0.694, 9, 14), (0.0, 0.53, 0.706, 1.0, 9, 8), (0.545, 0.80, 0.0, 0.395, 6, 12), (0.545, 0.80, 0.408, 0.592, 6, 6),
                                              (0.545, 0.80, 0.605, 1.0, 6, 12), (0.816, 1.0, 0.0, 1.0, 8, 32)):
            s.skin(across, along, lambda u, v: seen(nose(u0 + (u1 - u0) * u, v0 + (v1 - v0) * v, 2.4)), behind)
            for a in (u0, u1) if u1 < 1 else (u0,):             # the edges of the plate
                s.skin(1, along, lambda u, v: seen(nose(a, v0 + (v1 - v0) * v, 2.4 * u)), seen(nose((u0 + u1) / 2, (v0 + v1) / 2)))
            for b in (v0, v1) if v1 - v0 < 1 else ():
                s.skin(across, 1, lambda u, v: seen(nose(u0 + (u1 - u0) * u, b, 2.4 * v)), seen(nose((u0 + u1) / 2, (v0 + v1) / 2)))

        rim = [nose(i / 16, 0.0)[:2] for i in range(17)]
        rim = [*rim, *((x, -y) for x, y in reversed(rim[:-1]))]
        s.skin(32, 2, lambda u, v: (m * (rim[round(u * 32)][0] - 6 * v * v), rim[round(u * 32)][1] * (1 - 0.03 * v * v), WAIST - 2.5 - 24 * v), (m * (end - 40), 0.0, WAIST))
        for y in (-34, -17, 0, 17, 34):                         # slats in the middle plate, two latches and a hinge
            over = [nose(0.16 + 0.025 * k, 0.5) for k in range(9)]                          # along the bonnet, both ends go into the plate
            s.path([(m * p[0], y, p[2] + (-2.0 if k in (0, 8) else 3.4)) for k, p in enumerate(over)], 2.2, 10)
        for side in (-1, 1):
            p = nose(0.50, 0.5 - side * 0.12, 2.0)
            s.box(m * p[0], p[1], p[2] + 1.2, 15, 7, 5, pitch=m * -27, bevel=1)
            x = nose_at(side * LAMP_Y, LAMP_AT)                 # the housing of a lamp
            s.tube(m * (x - 8), side * LAMP_Y, LAMP_AT, 20.5, 34, 20, pitch=90).tube(m * (x + 8), side * LAMP_Y, LAMP_AT, 22, 4, 20, pitch=90)
        x = nose_at(0, WAIST + 1)                               # what another train would hook into, and a bar that takes the first bump
        s.span(m * (x - 60), m * (x + 10), -13, 13, WAIST - 30, WAIST - 8, bevel=2).tube(m * (x + 12), 0, WAIST - 19, 8, 9, 10, pitch=90)
        # The front leans back above it: a cheek on each side of the window, and a visor
        for side in (-1, 1):
            s.solid(*([(m * (end - 6), side * a, z), (m * (end - 6), side * b, z), (m * c, side * d, z), (m * e, side * f, z)]
                      for z, a, b, c, d, e, f in ((80, 63, 160, 456, 132, 468, 90), (190, 63, 160, 422, 138, 433, 82), (252, 63, 160, 403, 140, 410, 72))))
            s.skin(12, 8, lambda u, v, side=side: seen(front(side * (PILLAR + (90 - PILLAR) * u), 56 + 164 * v)), (m * 300, side * 60, 140))        # round corner in front of it
            bar = [front(side * 46, z, 8) for z in (98, 130, 165, 198)]                                   # to hold on to
            s.path([seen(front(side * 46, 94, -2)), *map(seen, bar), seen(front(side * 46, 202, -2))], 1.5, 8)
        visor = [(213, -14, 169.5), (212, 2, 170), (214.5, 8, 170.5), (222, 11, 171), (236, 10, 171), (250, 6, 170), (261, 0, 166), (269, -8, 158), (274, -20, 147), (276.5, -40, 132)]
        s.skin(28, len(visor) - 1, lambda u, v: seen(front(-90 + 180 * u, visor[round(v * (len(visor) - 1))][0], visor[round(v * (len(visor) - 1))][1], visor[round(v * (len(visor) - 1))][2], 8.0)), (m * 330, 0.0, 236))
        s.solid(*([(m * (end - 6), -152, z), (m * (end - 6), 152, z), (m * x, 118, z), (m * x, -118, z)] for z, x in ((214, 424), (250, 408))))            # the inner side of the visor
        s.span(m * (end + 1), m * (end + 9), -73, -59, 92, 213).span(m * (end + 1), m * (end + 9), 59, 73, 92, 213)                       # a deeper frame

    # Skin on the sides, in pieces of different length with a groove between them
    for x0, x1 in ((-394, -270), (-266, -96), (-92, 118), (122, 262), (266, 394)):
        s.span(x0, x1, OUT - 1, OUT + 5, -9, 26).span(x0 + 1, x1 - 1, OUT - 1, OUT + 3.5, 29, 89)
    for x0, x1 in ((-394, -150), (-146, 60), (64, 394)):
        s.span(x0, x1, OUT - 1, OUT + 4, WINDOW_HIGH + 7, 236)
    s.span(-394, 394, OUT + 2, OUT + 7.5, 24, 31)
    for m in (-1, 1):                                       # the side of the doors
        for x0, x1 in ((167, 278), (282, 394)):
            s.span(m * x0, m * x1, -OUT - 5, -OUT + 1, -9, 26).span(m * (x0 + 1), m * (x1 - 1), -OUT - 3.5, -OUT + 1, 29, 89)
        s.span(m * 167, m * 394, -OUT - 7.5, -OUT - 2, 24, 31).span(m * 167, m * 394, -OUT - 4, -OUT + 1, WINDOW_HIGH + 7, 236)
        s.span(m * 322, m * 394, -OUT - 3, -OUT + 1, 91, WINDOW_HIGH + 5).span(m * 322, m * 394, OUT - 1, OUT + 3, 91, WINDOW_HIGH + 5)
    s.span(-165, 165, -OUT - 4.5, -OUT + 1, 221, 235.4)
    # A round shoulder up to the roof
    for side in (-1, 1):
        for a, b in ((-392, -132), (-129, 171), (174, 392)):
            s.solid(*([(x, side * (OUT + 5), 234), (x, side * (OUT + 2), 256), (x, side * 146, 275), (x, side * 124, 262)] for x in (a, b)))
            s.solid(*([(x, side * 148, 270), (x, side * 146, 276), (x, side * 118, 285), (x, side * 118, 272)] for x in (a, b)))

    # Skirts: down beside the beam, then a foot that reaches below its edge. Panels with vents, thinner at the ends of the train.
    for side in (-1, 1):
        for i, (x0, x1) in enumerate(((-396, -262), (-258, -92), (-88, 74), (78, 250), (254, 396))):
            s.span(x0, x1, side * 140, side * 164, -168 + 4 * (i % 2), -11)
            s.span(x0 + 14, x1 - 14, side * 150, side * 168, -92, -84).span(x0 + 14, x1 - 14, side * 150, side * 168, -78, -70).span(x0 + 14, x1 - 14, side * 150, side * 168, -64, -56)
        s.span(-398, 398, side * 134, side * 158, -186, -13).span(-420, 420, side * 92, side * 157, -188, -167)
        s.span(-404, 404, side * 131, side * 141, -146, -119)                                          # magnets at the edge of the beam
        for m in (-1, 1):
            s.solid([(m * 397, side * 134, -188), (m * 397, side * 164, -188), (m * 397, side * 164, -11), (m * 397, side * 134, -11)],
                    [(m * 520, side * 134, -184), (m * 520, side * 157, -184), (m * 520, side * 155, 10), (m * 520, side * 134, 10)],
                    [(m * 604, side * 118, -150), (m * 604, side * 132, -150), (m * 604, side * 126, -76), (m * 604, side * 114, -76)])
            s.solid(*([(m * x, side * a, -188.5), (m * x, side * 150, -188.5), (m * x, side * 150, -167.5), (m * x, side * a, -167.5)] for x, a in ((421, 93), (560, 104))))

    # On the roof
    for x0, x1, y0, y1, top in ((-318, -96, -104, 62, 322), (54, 176, -96, 30, 312)):
        s.solid([(x0, y0, 274), (x0, y1, 274), (x1, y1, 274), (x1, y0, 274)], [(x0 + 22, y0 + 9, top), (x0 + 22, y1 - 9, top), (x1 - 22, y1 - 9, top), (x1 - 22, y0 + 9, top)])
        for k in range(6):
            x = x0 + 40 + (x1 - x0 - 80) * k / 5
            s.span(x - 5, x + 5, y0 + 18, y1 - 18, top - 2, top + 5)
    for x, y, radius, tall in ((-40, -58, 24, 34), (14, -62, 24, 30), (-20, 34, 15, 46), (232, -40, 30, 26), (292, 48, 18, 38)):
        s.tube(x, y, 274 + tall / 2, radius, tall, 12).tube(x, y, 274 + tall, radius + 5, 6, 12)
    s.span(200, 330, -100, -78, 274, 300).span(226, 268, 66, 104, 274, 290).span(-366, -334, -40, 40, 274, 291)
    s.tube(0, 88, 283, 5, 690, 8, pitch=90).tube(20, 102, 281, 3.5, 640, 8, pitch=90).tube(-10, -114, 291, 3, 600, 6, pitch=90)
    for x in (-290, -170, -30, 90, 210, 280):
        s.span(x - 3, x + 3, -117, -111, 274, 293).span(x - 4, x + 4, 80, 108, 274, 288)
    s.path([(182, -40, 288), (200, -44, 300), (232, -42, 306)], 4, 8).tube(346, -66, 304, 1.6, 62, 6)
    return s


def rubber():
    """What is black outside: the skin below the plates of the nose, the rubber around the front window, its wiper."""
    s = Boxes()
    for m in (-1, 1):
        def seen(p):
            return m * p[0], p[1], p[2]
        s.skin(18, 36, lambda u, v: seen(nose(u, v, 0.6)), (m * (X - 24), 0.0, WAIST - 40))
        rim = [nose(i / 16, 0.0)[:2] for i in range(17)]
        s.path([(m * (x - 2.2), y * 0.985, WAIST - 1) for x, y in (*rim[1:], *((x, -y) for x, y in reversed(rim[1:-1])))], 1.5, 6)
        turns = (-PILLAR, -10, 0, 10, PILLAR)
        for side in (-1, 1):
            s.path([seen(front(side * PILLAR, z, 0.3)) for z in (70, 110, 150, 190, 214)], 1.7, 6)
        s.path([seen(front(turn, 213)) for turn in turns], 1.7, 6).path([seen(front(turn, 83, 1.0)) for turn in turns], 2.4, 6)
        s.path([seen(front(3, 78, -3)), seen(front(3, 82, 2)), seen(front(3, 87, 4)), seen(front(-7, 91, 2.6))], 0.9, 8).path([seen(front(turn, 90 + 0.12 * abs(turn), 1.2)) for turn in range(0, -16, -3)], 1.2, 6)      # it rests at the lower edge
    return s


def headlights():
    """Two dim lamps at each end."""
    s = Boxes()
    for m in (-1, 1):
        for side in (-1, 1):
            s.tube(m * (nose_at(LAMP_Y, LAMP_AT) + 8), side * LAMP_Y, LAMP_AT, 16.5, 8, 20, pitch=90)
    return s


def panes():
    """The glass of the train. Only seen from outside: from inside one looks through it as if it was not there, and it costs nothing."""
    s = Boxes()
    for m in (-1, 1):
        s.skin(10, 4, windscreen(m, -1.6), (m * 300, 0.0, 150))
    for windows, y in ((BIG_WINDOWS, OUT - 4), (SIDE_WINDOWS, -OUT + 4)):
        for a, b in windows:
            s.skin(1, 1, lambda u, v, a=a, b=b, y=y: (a - 1 + (b - a + 2) * u, y, WINDOW_LOW - 1 + (WINDOW_HIGH - WINDOW_LOW + 2) * v), ((a + b) / 2, 0.0, 150))
    return s


PANE = '''
// Dark from the front and a mirror at a slant, with a film of dust that is thicker at the edges of what the wipers reach
const float3 N = normalize(Parameters.TangentToWorld[2]);
const float edge = pow(1.0 - saturate(abs(dot(N, Parameters.CameraVector))), 3.0);
Dull = lerp(0.10, 0.34, Dust);
return saturate(0.24 + 0.16 * Dust + 0.55 * edge);
'''


def pane_material():
    mat, node = new_material('M_Maglev_Glass', blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF,
                             translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    dull = unreal.CustomOutput()
    dull.set_editor_property('output_name', 'Dull')
    dull.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    noise = node(unreal.MaterialExpressionTextureSample, -900, 0, texture=lib.load_asset('/Game/Stratum/Textures/T_Noise'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    where = node(unreal.MaterialExpressionLocalPosition, -1400, 0)
    look = custom(node, 'return float2(P.x + P.y, P.z) / 210.0;', unreal.CustomMaterialOutputType.CMOT_FLOAT2, P=(where, ''))
    if not mel.connect_material_expressions(look, '', noise, 'UVs'):
        raise RuntimeError('M_Maglev_Glass: the noise was not connected')
    seen = custom(node, PANE, unreal.CustomMaterialOutputType.CMOT_FLOAT1, [dull], Dust=(noise, 'R'))
    color = node(unreal.MaterialExpressionConstant3Vector, -300, 300, constant=unreal.LinearColor(0.010, 0.012, 0.014, 1))
    for source, key, target in ((color, '', 'BASE_COLOR'), (seen, '', 'OPACITY'), (seen, 'Dull', 'ROUGHNESS')):
        if not mel.connect_material_property(source, key, getattr(unreal.MaterialProperty, f'MP_{target}')):
            raise RuntimeError(f'M_Maglev_Glass: nothing connected to {target}')
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError('M_Maglev_Glass: ' + ' | '.join(errors)[:900])
    return mat


def cabin_collision():
    """Solid windows: hands and heads stay inside. Only the doorway is open."""
    s = Boxes()
    end = X + SKIN
    s.span(-end, end, Y, OUT, -12, HIGH).span(-end, end, -OUT, -Y, DOOR_HIGH, HIGH)
    for side in (-1, 1):
        s.span(side * DOOR_HALF, side * end, -OUT, -Y, -12, HIGH)
        s.span(side * X, side * end, -Y, Y, -12, HIGH)
    s.span(-end, end, -OUT, OUT, HIGH, HIGH + 30)
    for x in (-140, 140):                                                       # poles
        s.span(x - 2, x + 2, 93, 97, 0, HIGH)
    return s


def cabin_trim():
    """Metal: frames, handrails, poles. The frames stand out a little on both sides of the wall."""
    s = Boxes()
    for a, b in BIG_WINDOWS:
        s.frame('y', Y + SKIN / 2, a, b, WINDOW_LOW, WINDOW_HIGH, 4, SKIN + 5)
    for a, b in SIDE_WINDOWS:
        s.frame('y', -Y - SKIN / 2, a, b, WINDOW_LOW, WINDOW_HIGH, 4, SKIN + 2)     # the open door slides past
    for side in (-1, 1):
        s.frame('x', side * (X + SKIN / 2), *END_WINDOW, 4, SKIN + 5)
        s.span(side * (DOOR_HALF - 1), side * (DOOR_HALF + 5), -Y - 14, -Y + 2.5, 0, DOOR_HIGH + 4)
    s.span(-DOOR_HALF - 5, DOOR_HALF + 5, -Y - 14, -Y + 2, DOOR_HIGH - 1, DOOR_HIGH + 5)
    s.span(-DOOR_HALF, DOOR_HALF, -OUT, -Y - 4, -1, 0.5)                             # threshold
    for y in (-62, 62):                                                              # handrails below the ceiling
        s.tube(0, y, 205, 1.7, 700, 10, pitch=90)
        for x in (-340, -170, 0, 170, 340):
            s.box(x, y, 224, 2.5, 2.5, 38)
    for x in (-140, 140):
        s.tube(x, 95, HIGH / 2, 1.8, HIGH, 10).tube(x, 95, 2, 5, 4, 12)
    s.tube(0, Y - 7, 92, 1.6, 620, 10, pitch=90)                                     # to lean on, below the big windows
    for x in (-300, -118, 118, 300):
        s.box(x, Y - 3.5, 92, 2.5, 8, 2.5)
    return s


BENCHES = [(-330, 250, 108, 150), (-340, -130, -150, -112), (130, 340, -150, -112)]


def cabin_seats():
    s = Boxes()
    for x0, x1, y0, y1 in BENCHES:
        wall = 1 if y1 == 150 else -1
        front, back = (y0, y1) if wall > 0 else (y1, y0)
        s.span(x0 + 6, x1 - 6, front + wall * 7, back, 0, 39)                       # box
        n = max(2, round((x1 - x0) / 95))
        for i in range(n):                                                          # cushions
            a, b = x0 + (x1 - x0) * i / n + 1, x0 + (x1 - x0) * (i + 1) / n - 1
            s.span(a, b, front, back, 38, 48, bevel=2.0)
            if wall > 0:
                s.span(a, b, back - 9, back, 50, 86, bevel=2.0)
    return s


def cabin_seats_collision():
    s = Boxes()
    for x0, x1, y0, y1 in BENCHES:
        s.span(x0, x1, y0, y1, 0, 48)
    return s


def cabin_floor():
    return Boxes().span(-X - 4, X + 4, -Y - 4, Y + 4, -12, 0).span(-DOOR_HALF, DOOR_HALF, -OUT, -Y, -12.5, -0.4)


def cabin_lights():
    s = Boxes()
    for y in (-88, 88):
        s.span(-330, 330, y - 5, y + 5, HIGH - 2, HIGH + 3)
    return s


def door_leaf():
    """One half of the door. It has to look the same from both sides, the other half is this one turned around."""
    s = Boxes().span(-81, 0, -3, 3, 1.5, 100).span(-81, 0, -3, 3, 200, DOOR_HIGH + 1)
    s.span(-81, -60, -2.6, 2.6, 98, 202).span(-22, 0, -2.6, 2.6, 98, 202)
    s.span(-3, 0, -3.4, 3.4, 1.8, DOOR_HIGH + 0.7)                                  # rubber edge
    s.span(-70, -12, -3.5, 3.5, 40, 44)
    return s


# --- The tunnel ----------------------------------------------------------------------------

# Everything in a piece stands at uneven distances, otherwise nobody can see how fast the train is. Large and bright things stay at least 25 m apart:
# at 25 m/s that is 1 Hz, anything faster is tiring in VR. What comes more often is thin or hardly brighter than the wall.
LINE_Y, LINE_Z = 388, 200
# Gaps are short, because from close by a window shows only 7 m of the line, and a long one would darken the whole view.
GAPS = (((1220, 1390), (4730, 4950), (7210, 7470), (10240, 10420)), ((2230, 2440), (5130, 5670), (8090, 8260), (10730, 10960)))      # at +Y and at -Y
FAILING = (((2880, 3090), (8700, 8900)), ((3900, 4080), (9380, 9600)))      # lamps in the line that only glow a little
RIBS = (560, 2260, 4300, 5900, 6760, 8420, 9760, 11340)
# Side rooms: x0, x1, height of the opening. Nothing deep may be in the last 20 m of a piece, there the tunnel ends in the solid cliff of station B.
SIDE_HALL, SIDE_TUNNEL, NICHE = (2600, 3900, 178), (7050, 7650, 300), (5140, 5660, 262)
SHELF = -44                 # floor of the side rooms
TUNNEL_LAMPS = {'door': (9115, 384, 152, 700), 'hall': (3560, 3100, 240, 130000), 'side': (7150, 3820, 200, 90000)}        # x, y, z, strength


def tunnel_wall(s, side, rooms):
    """The wall at one side, with openings."""
    w, x = side * TUNNEL_Y, 0
    for x0, x1, tall in sorted(rooms):
        s.span(x, x0, w, w + side * 40, TUNNEL_LOW, 310).span(x0 - 1, x1 + 1, w + side * 0.5, w + side * 40, TUNNEL_LOW, SHELF - 2)
        s.span(x0 - 1, x1 + 1, w + side * 0.5, w + side * 40, tall, 309)
        x = x1
    s.span(x, PIECE, w, w + side * 40, TUNNEL_LOW, 310)


def mouth_glow():
    """The end of the tunnel from far away: the same outline as portal(), and around it a soft glow in steps smaller than a pixel."""
    s = Painted().brush(1.0).span(-2, 2, -305, 305, -205, 288).span(-1.5, 1.5, -215, 215, 286, 378)
    for side in (-1, 1):
        s.solid(*([(x, side * 213, 286), (x, side * 305, 286), (x, side * 303, 290), (x, side * 213, 378)] for x in (-1, 1)))
    last = (305, -205, 378)
    for i in range(5):
        y, z0, z1 = 305 + 25 * (i + 1), -205 - 25 * (i + 1), 378 + 22 * (i + 1)
        x = 0.8 - 0.1 * i
        s.brush(0.52 - 0.09 * i).span(-x, x, -y, -last[0], z0, z1).span(-x, x, last[0], y, z0, z1)
        s.span(-x, x, -last[0], last[0], z0, last[1]).span(-x, x, -last[0], last[0], last[2], z1)
        last = (y, z0, z1)
    return s


def side_room(s, x0, x1, y1, z1, side=1, shade=0.42):
    """A dark room behind the wall of the tunnel, seen only from inside."""
    y0, z0 = TUNNEL_Y + 38, SHELF
    s.brush(shade).span(x0 - 30, x0, side * y0, side * y1, z0 - 1, z1 + 1).span(x1, x1 + 30, side * y0, side * y1, z0 - 1, z1 + 1)
    s.span(x0 - 30, x1 + 30, side * y1, side * (y1 + 30), z0 - 2, z1 + 2)
    s.brush(shade * 0.8).span(x0 - 30, x1 + 30, side * (TUNNEL_Y + 1), side * (y1 + 29), z0 - 32, z0 - 2)
    s.span(x0 - 30, x1 + 30, side * y0, side * (y1 + 29), z1, z1 + 30)


def pipe(s, side, x0, x1, y, z, radius, shade, joints=()):
    """Runs along the wall. An end inside the piece turns into the wall through a flange, one at the border goes on in the next piece."""
    inside, ends = side * (TUNNEL_Y + 14), [x for x in (x0, x1) if 0 < x < PIECE]
    points = [*([(x0, inside, z)] if x0 in ends else []), (x0, side * y, z), (x1, side * y, z), *([(x1, inside, z)] if x1 in ends else [])]
    s.brush(shade).path(rounded(points, TUNNEL_Y + 5 - y, 3), radius, 8)
    for x in ends:
        s.brush(shade * 1.2).tube(x, side * (TUNNEL_Y - 4), z, radius * 2.1, 12, 8, roll=90)
    for x in joints:
        s.brush(shade * 1.12).tube(x, side * y, z, radius * 1.45, 9, 6, pitch=90)


FAST_STEP = 2000                            # from ring to ring where the train is fast: 1.25 of them per second. Less than 3 per second, or it would be a flicker
FAST_SIDE, FAST_LOW = (4460, 5540, 262), (8400, 9600, 150)      # dark openings: at +Y, at -Y


def ring(s, x, side, wide=36, deep=32, shade=0.66):
    """What holds the lining, on one side: a rib with a flange. The light line goes through a notch in it, or it would blink with every one."""
    w = side * TUNNEL_Y
    for half, d, dark in ((wide, deep, 1.0), (wide + 22, deep * 0.42, 0.86)):
        s.brush(shade * dark)
        for z0, z1 in ((SHELF, LINE_Z - 15), (LINE_Z + 15, 306)):
            s.span(x - half, x + half, w - side * d, w + side * 5, z0, z1)
        s.box(x, side * (334 - 0.7 * d), 394 - 0.7 * d, 2 * half, 268, 40, roll=side * 45)
        s.span(x - half, x + half, 0, side * 262, TUNNEL_HIGH - d, TUNNEL_HIGH + 4)
    s.brush(shade * 0.7)
    for z in (-10, 40, 90, 140, 250, 290):                                          # bolts on the flange
        for dx in (-wide - 11, wide + 11):
            s.box(x + dx, w - side * (deep * 0.42 + 1.5), z, 7, 4, 7)


def tunnel_fast():
    """120 m of tunnel where the train is at its fastest. Everything in it comes again after 20 or 120 m: rings, joints, cables that rise and fall between them, a lamp now and then, dark
    openings on both sides. Until 2026-12-30 nothing in here showed any speed, and it looked like a stretched picture. Slow enough to be no flicker, see FAST_STEP."""
    r = random.Random(29)
    s = Painted().brush(0.62, Painted.LINING)
    L, w, low, high = PIECE, TUNNEL_Y, TUNNEL_LOW, TUNNEL_HIGH
    rooms = {1: (FAST_SIDE,), -1: (FAST_LOW,)}
    rings = range(FAST_STEP // 2, L, FAST_STEP)
    for side in (-1, 1):
        tunnel_wall(s.brush(0.62, Painted.LINING), side, rooms[side])
        s.box(L / 2, side * 334, 394, L, 262, 40, roll=side * 45)
        s.brush(0.52).span(0, L, side * 300, side * w, low, SHELF)
        for x in range(0, L, 1000):                                                 # covers on the ledge, a few are gone
            if r.random() < 0.8:
                s.brush(r.uniform(0.44, 0.56)).span(x + 8, x + 992, side * 312, side * r.uniform(364, 374), SHELF - 6, SHELF + r.uniform(5, 9))
        s.brush(0.36).span(0, L, side * 383, side * w, LINE_Z + 6, LINE_Z + 13).span(0, L, side * 383, side * w, LINE_Z - 13, LINE_Z - 6)
        s.brush(*Painted.COLD_LIGHT).span(0, L, side * LINE_Y, side * (w - 1), LINE_Z - 5.5, LINE_Z + 5.5)
        for x in rings:
            ring(s, x, side)
        for (x0, x1, tall) in rooms[side]:
            s.brush(0.74)
            for a, b in ((x0 - 30, x0 + 4), (x1 - 4, x1 + 30)):
                s.span(a, b, side * (w - 16), side * (w + 46), SHELF, tall + 14)
            s.brush(0.66).span(x0, x1, side * (w - 12), side * (w + 47), tall - 12, tall + 10)
        # Panels between the rings, a few of them darker
        for x in rings:
            for z0, z1 in ((-30, 150), (222, 298)):
                a, b = x + 80, x + FAST_STEP - 80
                if b < L and not any(a < x1 + 40 and b > x0 - 40 and z0 < tall for x0, x1, tall in rooms[side]):
                    half = (a + b) / 2 + r.uniform(-400, 400)
                    for p, q in ((a, half - 6), (half + 6, b)):
                        s.brush(r.uniform(0.58, 0.68) * r.choice((1.0, 1.0, 0.78)), Painted.LINING).span(p, q, side * (w - r.uniform(3, 7)), side * (w + 5), z0, z1)
        # Cables: they rise to every ring and sink between them
        for y, z, sag, radius, shade in ((w - 26, 128, 30, 5.0, 0.36), (w - 20, 116, 44, 3.6, 0.30), (w - 24, 288, 26, 5.5, 0.40)):
            points = []
            for x in (rings[0] - FAST_STEP, *rings):
                points += [(x + FAST_STEP * k / 10, side * y, z - sag * 4 * (k / 10) * (1 - k / 10)) for k in range(10)]
            s.brush(shade).path([(0, side * y, z - sag), *(q for q in points if 0 < q[0] < L), (L, side * y, z - sag)], radius, 8)
        for x in rings:
            s.brush(0.66).span(x - 7, x + 7, side * (w - 36), side * (w - 18), 108, 140).span(x - 7, x + 7, side * (w - 34), side * (w - 18), 280, 298)
    s.brush(0.62, Painted.LINING).span(0, L, -260, 260, high, high + 40).brush(0.40).span(0, L, -w - 40, w + 40, low - 40, low)
    s.brush(0.50).beam(0, L)
    for x in rings:                                                                 # a bar across the floor below each ring
        s.brush(0.46).span(x - 40, x + 40, -w + 90, w - 90, low - 1, low + 26)
    # Pipes. One of them climbs over the opening
    x0, x1, tall = FAST_SIDE
    pipe(s, 1, 0, x0 - 260, w - 24, 10, 13, 0.56, [x + 90 for x in rings if x < x0 - 400])
    pipe(s, 1, x1 + 260, L, w - 24, 10, 13, 0.56, [x + 90 for x in rings if x > x1 + 200])
    s.brush(0.60).path(rounded([(0, w - 36, 66), (x0 - 420, w - 36, 66), (x0 - 160, w - 36, tall + 42), (x1 + 160, w - 36, tall + 42), (x1 + 420, w - 36, 66), (L, w - 36, 66)], 60, 5), 9, 10)
    pipe(s, -1, 0, L, w - 24, 262, 15, 0.50, [x + 90 for x in rings])
    pipe(s, -1, 0, FAST_LOW[0] - 200, w - 24, 20, 12, 0.56, [x + 90 for x in rings if x < 7000])
    # A white lamp in the slope of the ceiling every 60 m, once on each side
    for x, side in ((2000, 1), (8000, -1)):
        s.brush(0.30).box(x, side * 322, 380, 190, 60, 26, roll=side * 45)
        s.brush(*Painted.COLD_LIGHT).box(x, side * 313, 371, 150, 34, 6, roll=side * 45)
    for x, wide, z0, z1, depth in ((1560, 90, 20, 104, 24), (6400, 200, SHELF, 96, 34), (7420, 70, 34, 100, 18), (10500, 150, SHELF, 88, 30)):
        s.brush(0.70).span(x - wide / 2, x + wide / 2, w - depth, w + 3, z0, z1).brush(0.42).span(x - wide * 0.38, x + wide * 0.38, w - depth - 1.5, w + 2, z0 + (z1 - z0) * 0.5, z0 + (z1 - z0) * 0.86)
    for x, wide, z0, z1, depth in ((3400, 150, SHELF, 92, 30), (5600, 80, 30, 104, 20), (11500, 110, 10, 100, 24)):
        s.brush(0.70).span(x - wide / 2, x + wide / 2, -w + depth, -w - 3, z0, z1)
    # Behind the openings: a way across with pillars, and a low room full of pipes
    side_room(s, x0 - 60, x1 + 60, 2600, 330)
    for y in (760, 1300, 1840, 2380):
        s.brush(0.66).span(x0 - 61, x0 + 10, y - 26, y + 26, SHELF - 1, 331).span(x1 - 10, x1 + 61, y - 26, y + 26, SHELF - 1, 331).span(x0 - 61, x1 + 61, y - 24, y + 24, 290, 331)
    s.brush(*Painted.COLD_LIGHT).span(x0 + 460, x0 + 620, 2560, 2598, 220, 234)
    a, b, _ = FAST_LOW
    side_room(s, a - 30, b + 30, 760, 170, -1)
    for y, z, radius in ((-520, 0, 30), (-600, 60, 44), (-690, -4, 26)):
        s.brush(0.60).tube((a + b) / 2, y, z, radius, b - a + 40, 12, pitch=90)
    return s


def tunnel():
    """120 m of tunnel along +X. Both ends fit together: pipes, cables and light lines go through."""
    r = random.Random(17)
    s = Painted().brush(0.62, Painted.LINING)
    L, w, low, high = PIECE, TUNNEL_Y, TUNNEL_LOW, TUNNEL_HIGH
    rooms = {1: (SIDE_HALL, SIDE_TUNNEL), -1: (NICHE,)}
    for side in (-1, 1):
        tunnel_wall(s, side, rooms[side])
        s.box(L / 2, side * 334, 394, L, 262, 40, roll=side * 45)                   # chamfer to the ceiling
    s.span(0, L, -260, 260, high, high + 40).brush(0.40).span(0, L, -w - 40, w + 40, low - 40, low)
    s.brush(0.50).beam(0, L)                                                        # carries the train
    dark = random.Random(23)
    for side in (-1, 1):
        s.brush(0.52).span(0, L, side * 300, side * w, low, SHELF)
        # Covers on the ledge, some are missing
        x = 260.0
        while x < L - 900:
            b = x + r.uniform(260, 1150)
            s.brush(r.uniform(0.44, 0.56)).span(x, b, side * 312, side * r.uniform(362, 376), SHELF - 6, SHELF + r.uniform(5, 9))
            x = b + r.choice((12, 12, 90, 420))
        # Panels of different length on the walls, always the same ones. Hardly different in brightness, so nothing flickers. A few long ones are darker.
        for z0, z1 in ((-30, 184), (216, 300)):
            x = 0.0
            while x < L - 1:
                b = x + r.uniform(700, 2100)
                b = L if L - b < 700 else b
                for x0, x1, tall in rooms[side]:            # none in front of a room
                    if x < x1 and b > x0 and z0 < tall:
                        if x < x0 - 60:
                            b = x0 - 40
                        else:
                            x, b = x1 + 40, max(b, x1 + 700)
                shade = r.uniform(0.60, 0.68) * (0.8 if dark.random() < 0.25 else 1.0)
                s.brush(shade, Painted.LINING).span(x + 5, b - 5, side * (w - r.uniform(2, 6)), side * (w + 5), z0, z1)
                x = b
        # The light line and its housing. It stands out further than the ribs, so they don't interrupt it. Its lamps are gone in some places.
        x = 0
        for x0, x1 in (*GAPS[side < 0], (L, L)):
            open_wall = any(x0 < room[0] and x1 > room[1] for room in rooms[side])
            until = x0 if open_wall or x1 == L else x1
            s.brush(0.36).span(x, until, side * 383, side * w, LINE_Z + 6, LINE_Z + 13).span(x, until, side * 383, side * w, LINE_Z - 13, LINE_Z - 6)
            cuts = [x, *(cut for lamp in FAILING[side < 0] if x < lamp[0] < x0 for cut in lamp), x0]
            for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
                s.brush(*(Painted.FAILING_LIGHT if i % 2 else Painted.COLD_LIGHT)).span(a, b, side * LINE_Y, side * (w - 1), LINE_Z - 5.5, LINE_Z + 5.5)
            if x1 < L and not open_wall:                    # what is left of the lamp
                s.brush(0.25).span(x0 - 2, x1 + 2, side * (LINE_Y + 7), side * (w - 1), LINE_Z - 7, LINE_Z + 7)
                if x1 - x0 < 215 and (x0 < 2000 or x0 > 8000):      # its tube hangs down at one end, behind the cables
                    long, down = (x1 - x0) * 0.7, math.radians(24)
                    s.brush(0.74).box(x0 + 6 + long / 2 * math.cos(down), side * (w - 8.5), LINE_Z - 14 - long / 2 * math.sin(down), long, 7, 9, pitch=-24)
                    s.brush(0.40).path([(x1 - 8, side * (w - 9), LINE_Z - 6), (x1 - 14, side * (w - 9), LINE_Z - 46), (x1 - 34, side * (w - 9), LINE_Z - 74),
                                        (x0 + 4 + long * math.cos(down), side * (w - 9), LINE_Z - 15 - long * math.sin(down))], 1.8, 5)
            x = x1
        s.brush(0.58)
        for x in RIBS:
            s.span(x - 35, x + 35, side * (w - 11), side * (w + 6), SHELF, 300)
            s.box(x, side * 325, 385, 70, 250, 30, roll=side * 45)
    s.brush(0.55)
    for x in RIBS:
        s.span(x - 34, x + 34, -245, 245, high - 13, high + 5)
    s.brush(0.30)                                                                   # cables between the ribs, below the ceiling
    for y, sag, radius in ((-170, 34, 5), (-150, 22, 3.5), (150, 28, 4), (185, 40, 6)):
        points, stops = [], (RIBS[-1] - L, *RIBS, RIBS[0] + L)
        for a, b in zip(stops, stops[1:]):
            points += [(a + (b - a) * t, y, high - 16 - sag * 4 * t * (1 - t) * (b - a) / 1500) for t in (0.0, 0.25, 0.5, 0.75)]
        inside = [p for p in points if 0 < p[0] < L]
        before, after = [p for p in points if p[0] <= 0][-1], inside[0]
        z = before[2] + (after[2] - before[2]) * -before[0] / (after[0] - before[0])        # the same at both ends
        s.path([(0, y, z), *inside, (L, y, z)], radius, 4)

    # --- The wall at the big windows
    for x0, x1, y, z, radius, shade, joints in (
            (0, 2410, 378, -6, 12, 0.55, (1030, 1900)), (4090, 6880, 378, -6, 12, 0.55, (4900, 6300)), (7830, L, 378, -6, 12, 0.55, (8300, 10350, 11600)),
            (0, 1620, 384, 26, 7, 0.46, (700,)), (4450, 6420, 384, 26, 7, 0.46, ()), (9290, L, 384, 26, 7, 0.46, (10900,)),
            (4170, 5560, 382, 74, 9, 0.60, (4390, 5100)), (9340, 11180, 382, 68, 10, 0.62, (9660, 10290, 10990)),
            (0, L, 372, 264, 16, 0.50, (900, 3080, 4980, 7360, 9200, 11050))):
        pipe(s, 1, x0, x1, y, z, radius, shade, joints)
    # Two cables that hang between holders, also across the openings
    holders = (0, 330, 940, 1370, 2050, 2560, 3350, 3940, 4380, 5190, 5480, 6260, 6980, 7720, 8240, 8870, 9250, 9980, 10460, 11230, 11690, L)
    for y, z, depth, radius in ((379, 150, 1.0, 4.5), (386, 158, 0.6, 3.0)):
        points = []
        for a, b in zip(holders, holders[1:]):
            points += [(a + (b - a) * t, y, z - depth * 4 * t * (1 - t) * min((b - a) / 26, 30)) for t in (0.0, 0.3, 0.7)]
        s.brush(0.42).path([*points, (L, y, z)], radius, 5)
    for x in holders[1:-1]:
        s.brush(0.66).span(x - 4, x + 4, 372, w + 2, 142, 167)
    # Boxes: x, width, from, to, how far they stand out
    for x, wide, z0, z1, depth in ((700, 90, 48, 132, 20), (1700, 60, 62, 118, 14), (2085, 170, SHELF, 128, 32), (4555, 70, -22, 52, 17), (5260, 250, SHELF, 96, 36),
                                   (5690, 46, 92, 136, 12), (6350, 84, 38, 130, 20), (6620, 40, 60, 120, 12), (8015, 190, SHELF, 116, 30), (8690, 64, 46, 124, 16),
                                   (9480, 56, 84, 134, 13), (10360, 260, SHELF, 104, 38), (10820, 74, 52, 130, 18), (11810, 110, 20, 126, 22)):
        s.brush(r.uniform(0.62, 0.78)).span(x - wide / 2, x + wide / 2, w - depth, w + 3, z0, z1)
        s.brush(0.40).span(x - wide * 0.38, x + wide * 0.38, w - depth - 1.5, w + 2, z0 + (z1 - z0) * 0.55, z0 + (z1 - z0) * 0.86)        # its lid
        s.brush(0.44).tube(x + wide * 0.2, w - depth * 0.5, (z1 + 188) / 2, 2.6, 188 - z1, 6)                                             # cable to the line
    # The other wall can only be seen through the small windows
    for x0, x1, y, z, radius, shade, joints in ((0, 4960, 378, -6, 12, 0.55, (1500, 3600)), (5840, L, 378, -6, 12, 0.55, (7000, 9900)), (0, L, 374, 262, 14, 0.50, (2700, 7900)),
                                               (6100, 9000, 382, 64, 9, 0.60, (6900, 8500)), (1000, 3300, 382, 58, 9, 0.60, (2300,))):
        pipe(s, -1, x0, x1, y, z, radius, shade, joints)
    for x, wide, z0, z1, depth in ((620, 70, 50, 130, 16), (1700, 210, SHELF, 110, 32), (3820, 90, 30, 126, 20), (4700, 60, 60, 120, 14), (6480, 230, SHELF, 98, 34),
                                   (7540, 70, 48, 128, 16), (9350, 120, SHELF, 122, 26), (10400, 60, 62, 122, 14), (11650, 90, 34, 130, 20)):
        s.brush(r.uniform(0.62, 0.78)).span(x - wide / 2, x + wide / 2, -w + depth, -w - 3, z0, z1)

    # --- Side rooms
    for (x0, x1, tall), side in ((SIDE_HALL, 1), (SIDE_TUNNEL, 1), (NICHE, -1)):     # frames, brighter than the wall
        s.brush(0.74)
        for a, b in ((x0 - 26, x0 + 4), (x1 - 4, x1 + 26)):
            s.span(a, b, side * (w - 13), side * (w + 46), SHELF, min(tall + 8, 296))
        s.brush(0.66).span(x0, x1, side * (w - 9), side * (w + 47), tall - 12, tall + 6)
    x0, x1, tall = SIDE_HALL            # a low wide opening, behind it a hall with pillars and one lamp at its end
    side_room(s, 2080, 4620, 3400, 430)
    s.brush(0.70).span(3290, 3370, w - 12, w + 48, SHELF, tall)
    for y, places in ((980, (2540, 3160, 3840, 4400)), (1760, (2420, 2990, 3700, 4330)), (2540, (2600, 3270, 3950, 4470))):
        for x in places:
            s.brush(0.60).span(x - 42, x + 42, y - 42, y + 42, SHELF - 1, 431)
        s.brush(0.44).span(2081, 4619, y - 30, y + 30, 372, 431)
    for x, y, wide, deep, z in ((2300, 1400, 300, 420, 120), (2860, 2200, 260, 300, 210), (4180, 1330, 330, 260, 86), (4090, 2850, 420, 360, 150)):
        s.brush(0.55).span(x - wide / 2, x + wide / 2, y - deep / 2, y + deep / 2, SHELF - 1, z)
    s.brush(0.34).cable((2700, 900, 440), (3900, 2500, 440), 170, 7).cable((3500, 700, 440), (3100, 3405, 360), 120, 5)
    s.brush(0.72).span(3200, 3420, 3366, 3401, SHELF, 190).brush(0.30).span(3222, 3398, 3362, 3400, SHELF, 170)      # a door at its end
    s.brush(*Painted.WARM_LIGHT).span(3540, 3580, 3376, 3399, 196, 210)
    x0, x1, tall = SIDE_TUNNEL          # high and narrow, goes on for 40 m
    side_room(s, x0 - 60, x1 + 60, 4400, 336)
    for y in (760, 1290, 1980, 2460, 3180, 3740):
        s.brush(0.66).span(x0 - 61, x0 - 20, y - 20, y + 20, SHELF - 1, 337).span(x1 + 20, x1 + 61, y - 20, y + 20, SHELF - 1, 337).span(x0 - 61, x1 + 61, y - 19, y + 19, 300, 337)
    s.brush(0.60).tube(x1 + 6, 2440, 40, 15, 3960, 8, roll=90).tube(x1 + 14, 2440, 250, 10, 3960, 8, roll=90)
    s.brush(0.48).span(7210, 7490, 700, 4390, SHELF - 1, SHELF + 12)
    s.brush(*Painted.WARM_LIGHT).span(7116, 7144, 4010, 4022, 186, 206).brush(0.5).span(7122, 7138, 4020, 4400, 192, 200)
    x0, x1, tall = NICHE                # only as deep as an arm, full of pipes
    side_room(s, x0 - 10, x1 + 10, 640, 300, -1)
    for x, y, radius in ((5230, 560, 26), (5310, 520, 14), (5470, 575, 34), (5590, 505, 11)):
        s.brush(0.62).tube(x, -y, 128, radius, 344, 10)
    s.brush(0.70).span(5340, 5430, -500, -642, SHELF - 1, 96)

    # A door that nobody opens anymore, with a warm lamp beside it
    s.brush(0.38).span(8940, 9060, w - 6, w + 5, SHELF, 172)
    s.brush(0.68).span(8928, 8940, w - 12, w + 5, SHELF, 182).span(9060, 9072, w - 12, w + 5, SHELF, 182).span(8928, 9072, w - 12.5, w + 5, 172, 184)
    s.brush(0.45).span(9104, 9126, w - 10, w + 5, 130, 174)
    s.brush(*Painted.WARM_LIGHT).span(9109, 9121, w - 16, w - 9, 136, 168)
    return s


# --- Station A: a long closed hall ------------------------------------------------------------

def wall_x(s, x0, x1, y0, y1, z0, z1, hole):
    """A wall across X with a hole for the train."""
    a, b, low, high = hole
    s.span(x0, x1, y0, a, z0, z1).span(x0, x1, b, y1, z0, z1)
    return s.span(x0 + 0.5, x1 - 0.5, a - 2, b + 2, z0, low).span(x0 + 0.5, x1 - 0.5, a - 2, b + 2, high, z1)


# A bit larger than the tunnel, so that no two walls lie in one plane
HOLE = (-TUNNEL_Y - 12, TUNNEL_Y + 12, TUNNEL_LOW - 12, TUNNEL_HIGH + 12)

# Lamps that go into the tunnel at station A: x of the first one in the tunnel, distance, y, z, strength. One more hangs in front of the mouth.
MOUTH_LAMPS = (6690, 800, 360, 318, 5000)


def mouth_a(s, wall):
    """The tunnel mouth in hall A: frames in frames, 5.6 m deep, then lamps that lead on into the dark. Seen from the platform, which is on the side of -Y,
    so there the steps are wide. At +Y is only little room beside the closed gate."""
    top = 1040
    for i, (deep, left, right, high) in enumerate(((560, 648, 474, 724), (425, 584, 458, 652), (290, 520, 442, 584), (155, 462, 427, 520))):
        s.brush((0.50, 0.58)[i % 2], Painted.LINING)
        s.span(wall - deep, wall + 5, -829 + i, -left, -1480 + i, top - 20 - i * 14).span(wall - deep, wall + 5, right, 632 - i * 3, -1480 + i, top - 20 - i * 14)
        s.span(wall - deep + 1, wall + 5, -left - 1, right + 1, high, top - 22 - i * 14).span(wall - deep + 1, wall + 5, -left - 1, right + 1, -1478 + i, -336 + i * 8)
    s.brush(0.54, Painted.LINING).span(wall - 640, wall + 5, -828, 1600, top - 90, top + 60).span(wall - 520, wall + 5, -828, 1600, top + 60, top + 210)     # a lintel over both tracks
    s.brush(0.46).portal(wall - 60, MOUTH_A + 480)
    x0, step, y, z, _ = MOUTH_LAMPS
    for k in range(-1, 5):
        x = x0 + k * step + 40 if k >= 0 else wall - 60
        for side in (-1, 1):
            if k >= 0:                      # a frame that catches the light of its lamp
                s.brush(0.62).span(x, x + 60, side * 346, side * 401, SHELF - 2, 300).box(x + 30, side * 318, 378, 60, 250, 34, roll=side * 45)
            s.brush(0.40).span(x - 40, x + 1, side * (y - 3), side * (y + 3), z + 9, z + 15)
            s.brush(*Painted.WARM_LIGHT).span(x - 48, x - 32, side * (y - 13), side * (y + 13), z - 9, z + 10)
        if k >= 0:
            s.brush(0.62).span(x + 1, x + 59, -240, 240, 436, 462)
    return s


def hall_a():
    """150 m long, 40 m wide and 37 m high. The line runs along one side of it, high above the floor."""
    r = random.Random(29)
    x0, x1, y0, y1, z0, z1 = HALL_A
    s = Painted().brush(0.18, Painted.LINING)
    s.span(x0 - 100, x1 + 90, y0 - 100, y1 + 100, z0 - 100, z0).span(x0 - 100, x1 + 90, y0 - 100, y1 + 100, z1, z1 + 100)
    s.brush(0.20, Painted.LINING).span(x0 - 100, x1 + 90, y1, y1 + 100, z0, z1).span(x0 - 100, x0, y0, y1, z0, z1)
    # The wall behind the platform, with a hole for the corridor. The concrete of the station stands in it.
    c0, c1, _, tall = CORRIDOR
    s.span(x0, c0 - 30, y0 - 100, y0, z0, z1).span(c1 + 30, x1, y0 - 100, y0, z0, z1).span(c0 - 32, c1 + 32, y0 - 99, y0 - 0.5, tall + 30, z1)
    s.span(c0 - 32, c1 + 32, y0 - 99, y0 - 0.5, z0, -50)
    wall_x(s, x1 - 10, x1 + 90, y0, y1, z0, z1, HOLE)
    mouth_a(s, x1 - 10)
    # The beam and its pillars, and a second line that ends at a closed gate
    s.brush(0.30).beam(x0, x1 - 1).beam(x0, x1 - 60, 1100)
    s.brush(0.07).span(x1 - 60, x1, 620, 1580, -250, 440)
    for a, b, low, high in ((480, 620, -330, 600), (1580, 1720, -330, 600), (618, 1582, 440, 598)):
        s.brush(0.25).span(x1 - 100, x1, a, b, low, high)
    for x in range(x0 + 1000, x1, 1500):
        s.brush(0.15).span(x - 60, x + 60, -70, 70, z0, TUNNEL_LOW + 5).span(x - 60, x + 60, 1030, 1170, z0, TUNNEL_LOW + 5)
        s.brush(0.19, Painted.LINING).span(x - 75, x + 75, 1640, 1790, z0, z1).span(x - 110, x + 110, 1600, 1830, 760, 900)       # pillars, 15 m apart
        s.brush(0.14).span(x - 45, x + 45, y0, y1, z1 - 170, z1).span(x - 60, x + 60, y1 - 70, y1, z0, z1)         # girders and ribs
    # Along the far wall: a platform nobody uses, walkways, ducts, panels
    s.brush(0.22).span(x0, x1 - 11, 2480, y1, -40, 0).brush(0.15).span(x0, x1 - 11, 2700, y1, z0, -38)
    s.brush(0.20).span(x0, x1 - 11, 2900, y1, 1180, 1215).brush(0.12).span(x0, x1 - 11, 2960, 3140, 1400, 1560)
    for z, y, radius in ((330, 3120, 55), (1010, 3130, 38), (1290, 3090, 60), (1960, 2600, 70), (1900, 700, 45)):
        s.brush(r.uniform(0.10, 0.2)).tube((x0 + x1) / 2, y, z, radius, x1 - x0 - 30, 10, pitch=90)
    x = x0 + 200.0
    while x < x1 - 1400:
        w = r.uniform(600, 1300)
        s.brush(r.uniform(0.15, 0.25)).span(x, x + w, y1 - r.uniform(12, 40), y1 + 5, r.uniform(20, 120), r.uniform(700, 960))
        s.brush(r.uniform(0.15, 0.25)).span(x + 90, x + w + 60, y1 - r.uniform(12, 40), y1 + 5, -1380, -r.uniform(200, 700))
        x += w + r.uniform(40, 260)
    # Long cold lines, and a few warm lamps where people once waited
    s.brush(*Painted.COLD_LIGHT).span(x0, x1 - 12, y1 - 30, y1 - 8, 640, 662).span(x0, x1 - 12, 880, 902, z1 - 190, z1 - 171)
    s.brush(*Painted.WARM_LIGHT)
    for x in range(x0 + 1750, x1, 3000):
        s.span(x - 60, x + 60, y1 - 85, y1 - 60, 250, 268)
    return s


# --- The platforms, lit by real lamps -----------------------------------------------------------

def platform_a():
    c0, c1, end, tall = CORRIDOR
    s = Boxes().span(-900, 900, BACK, EDGE, -60, 0)
    s.span(-930, c0, BACK - 28, BACK, -60, 420).span(c1, 930, BACK - 28, BACK, -60, 420).span(c0 - 2, c1 + 2, BACK - 27, BACK - 1, tall, 420)
    s.span(-930, 930, BACK - 28, EDGE - 14, 420, 462)
    for side in (-1, 1):
        s.span(side * 900, side * 930, BACK, EDGE - 14, -60, 100)
        s.span(side * 862, side * 930, EDGE - 82, EDGE - 14, -60, 422, bevel=2.0)                   # pillars at the edge
        s.span(side * 400, side * 440, BACK, BACK + 14, 0, 420).span(side * 850, side * 890, BACK, BACK + 14, 0, 420)
    s.span(-898, 898, BACK, EDGE - 40, 396, 421)
    s.span(c0 - 40, c1 + 40, end, BACK - 20, -60, -0.5).span(c0 - 40, c1 + 40, end, BACK - 20, tall, tall + 40)     # the corridor
    s.span(c0 - 40, c0, end, BACK - 20, -60, tall + 10).span(c1, c1 + 40, end, BACK - 20, -60, tall + 10)
    for a, b in ((c0 - 16, c0 + 2), (c1 - 2, c1 + 16)):                                             # frame
        s.span(a, b, BACK - 4, BACK + 8, 0, tall + 16)
    s.span(c0 - 15, c1 + 15, BACK - 4, BACK + 7, tall - 2, tall + 15)
    return s


def corridor_end():
    """Closes the corridor of station A. Left out where a way leads on."""
    c0, c1, end, tall = CORRIDOR
    return Boxes().span(c0 - 41, c1 + 41, end - 40, end, -60, tall + 41)


def platform_a_collision():
    """The floor reaches up to the train, so there is no gap to fall into. The edges are closed up to the ceiling."""
    c0, c1, end, tall = CORRIDOR
    s = Boxes().span(-930, 930, BACK, -166, -60, 0).span(c0 - 40, c1 + 40, end, BACK, -60, 0)
    s.span(-930, c0, BACK - 28, BACK, 0, 420).span(c1, 930, BACK - 28, BACK, 0, 420).span(c0, c1, BACK - 28, BACK, tall, 420)
    s.span(c0 - 40, c0, end, BACK - 28, 0, tall).span(c1, c1 + 40, end, BACK - 28, 0, tall)
    s.span(c0 - 40, c1 + 40, end, BACK - 28, tall, tall + 40)
    s.span(-930, 930, BACK, -166, 420, 460)
    for side in (-1, 1):
        s.span(side * 900, side * 930, BACK, -166, 0, 420)
        s.span(side * 862, side * 900, EDGE - 82, -166, 0, 420)
    return s


RAIL_Y = EDGE - 10
GAP = 95                    # half of the opening in the railing at the door


def lip(s):
    """A metal edge at the door."""
    return s.span(-GAP, GAP, EDGE - 16, EDGE + 4, -7, 0.6)


def platform_a_metal():
    s = lip(Boxes())
    for side in (-1, 1):
        s.rail(side * GAP, RAIL_Y, side * 860, RAIL_Y)
        s.rail(side * 890, BACK + 20, side * 890, EDGE - 84, z=0)
        s.span(side * 480, side * 320, -500, -460, 390, 397)                                        # lamps
    s.wall_pipe(-822, 822, BACK + 26, 350, 9, BACK).wall_pipe(-790, 806, BACK + 21, 318, 5, BACK)
    return s


def rail_collision(s, *rails):
    """As high as a ceiling: behind a railing at a station is nothing the player could come back from."""
    for x0, y0, x1, y1 in rails:
        s.span(min(x0, x1) - 5, max(x0, x1) + 5, min(y0, y1) - 5, max(y0, y1) + 5, 0, 300)
    return s


def platform_a_metal_collision():
    sides = [(side * 890, BACK, side * 890, EDGE - 84) for side in (-1, 1)]
    return rail_collision(Boxes(), (-860, RAIL_Y, -GAP, RAIL_Y), (GAP, RAIL_Y, 860, RAIL_Y), *sides)


# --- Station B: a balcony in front of nothing -------------------------------------------------------

BALCONY = (900, 2200, BACK, 900)            # around the end of the line, open to three sides
GATE = (1262, 1558, 300)                    # x0, x1, height
B_RAILS = [(-GAP, RAIL_Y, -890, RAIL_Y), (GAP, RAIL_Y, 910, RAIL_Y), (-890, BACK + 5, -890, RAIL_Y), (910, RAIL_Y, 910, 890),
           (910, 890, 1350, 890), (1750, 890, 2190, 890), (2190, BACK + 5, 2190, 890)]        # open between 1350 and 1750, build_ferry.py docks there


def around_gate(s, y0, y1, z0, z1, x0=-1300, x1=2600, margin=0):
    """A wall along X with a hole for the gate."""
    a, b, tall = GATE[0] - margin, GATE[1] + margin, GATE[2] + margin
    return s.span(x0, a, y0, y1, z0, z1).span(b, x1, y0, y1, z0, z1).span(a, b, y0, y1, z0, -0.3 - margin).span(a, b, y0, y1, tall, z1)


def platform_b():
    x0, x1, y0, y1 = BALCONY
    s = Boxes().span(-900, x0 + 1, BACK, EDGE, -60, 0).span(x0, x1, y0, y1, -61, -0.3)
    around_gate(s, BACK - 60, BACK, -500, 900)                                                      # the wall of the tower
    s.span(-930, 1000, BACK - 5, -270, 420, 452)                                                    # roof over the platform
    for x in (-620, 620):
        s.span(x - 22, x + 22, -352, -308, -5, 425, bevel=2.0)
    for x in (-1000, -420, 420, 1120, 1700):                                                        # ribs on the wall
        s.span(x - 26, x + 26, BACK - 5, BACK + 16, -500, 900)
    s.span(-1300, 2600, BACK - 5, BACK + 24, 560, 610)
    # The frame of the gate: this is where the way goes on
    s.span(1230, 1262, BACK - 5, BACK + 22, 0, 330).span(1558, 1590, BACK - 5, BACK + 22, 0, 330).span(1228, 1592, BACK - 5, BACK + 21, 300, 334)
    return s


def platform_b_collision():
    x0, x1, y0, y1 = BALCONY
    s = Boxes().span(-900, x0, BACK, -166, -60, 0).span(x0, x1, y0, y1, -60, 0)
    around_gate(s, BACK - 60, BACK, -500, 900).span(-930, 1000, BACK, -270, 420, 452)
    for x in (-620, 620):
        s.span(x - 22, x + 22, -352, -308, 0, 420)
    return s


def platform_b_metal():
    s = lip(Boxes())
    for a in B_RAILS:
        s.rail(*a)
    for x in (1347, 1753):                                                                          # high posts, so the opening can be found
        s.span(x - 7, x + 7, 883, 897, 0, 236)
    for side in (-1, 1):
        s.span(side * 480, side * 320, -540, -500, 412, 421)                                        # lamps
    s.span(850, 1010, -330, -290, 412, 421)                                                         # the one that shows the front of the train
    # The hood of the lamp at the gate, and a pipe that leads there from the platform
    s.span(1284, 1536, BACK - 5, BACK + 46, 355, 368).span(1262, 1306, BACK - 5, BACK + 50, 348, 396)
    s.path(rounded([(-850, BACK - 14, 372), (-850, BACK + 27, 372), (1290, BACK + 27, 372)], 26), 9, 10).tube(-850, BACK, 372, 18, 10, 12, roll=90)
    for x in (-700, -160, 300, 790, 1010, 1190):
        s.span(x - 5, x + 5, BACK - 5, BACK + 38, 360, 384)
    return s


def gate_lamp():
    """The way on: longer and brighter than the other lamps of the station."""
    return Boxes().span(1316, 1524, BACK + 12, BACK + 40, 341, 353)


def gate():
    """Closes the gate of station B. Left out where a way leads on."""
    s = Boxes().span(1260, 1409, BACK - 5, BACK + 9, 1, 302).span(1411, 1560, BACK - 5, BACK + 9, 1, 302)
    return s.span(1262, 1558, BACK - 5, BACK + 12, 96, 104)


def platform_b_metal_collision():
    return rail_collision(Boxes(), *B_RAILS)


def lamp_strips(*places):
    """Glowing strips along X: (x, y, z of the underside)."""
    s = Boxes()
    for x, y, z in places:
        s.span(x - 72, x + 72, y - 8, y + 8, z, z + 5)
    return s


# --- Hall B: what stands in the mist ---------------------------------------------------------------------

class Relief:
    """Puts parts on a large wall. `u` runs along the wall, `out` is how far something stands out, so it works for walls across X and along X.
    A plain rectangle in the mist looks cut out of paper. So every block gets smaller ones on its edges, something that hangs down and thin lines."""

    def __init__(self, shape, axis, at, r, free=None, side=1):
        """`free`(u0, u1, z0, z1, out): True where nothing may be. `side`: where the wall looks along the other axis."""
        self.s, self.axis, self.at, self.r, self.free, self.side = shape, axis, at, r, free or (lambda *box: False), side
        self.fronts = []        # of everything on the wall: u0, u1, z0, z1, how far out. So small things find a flat place
        self.flanks = []        # the same for the sides of blocks: (u, side) and a front
        self.ways = []          # the narrow ways of flank(): (u, side), from, to, height

    def point(self, u, z, out):
        out = self.at + self.side * out
        return (out, u, z) if self.axis == 'x' else (u, out, z)

    def box(self, u0, u1, z0, z1, out, start=-60.0):
        if self.free(u0, u1, z0, z1, out):
            return False
        a, b = (self.at + self.side * v for v in ((start, out) if start < out else (out - 60.0, out)))
        if self.axis == 'x':
            self.s.span(a, b, u0, u1, z0, z1)
        else:
            self.s.span(u0, u1, a, b, z0, z1)
        self.fronts.append((min(u0, u1), max(u0, u1), z0, z1, out))
        return True

    def line(self, u, z0, z1, out, radius, sides=6):
        """A pipe or cable that hangs straight down."""
        if not self.free(u - radius, u + radius, z0, z1, out + radius):
            self.s.tube(*self.point(u, (z0 + z1) / 2, out), radius, z1 - z0, sides)

    def block(self, u, z, wide, tall, out, start=-60.0, hanging=3, edges=3):
        """A block with a ragged outline."""
        r, u0, u1, z0, z1 = self.r, u - wide / 2, u + wide / 2, z - tall / 2, z + tall / 2
        if not self.box(u0, u1, z0, z1, out, start):
            return
        for _ in range(edges):                  # over an edge, a bit further out or further back
            w, h, d = wide * r.uniform(0.12, 0.42), tall * r.uniform(0.10, 0.45), out * r.uniform(0.55, 1.12)
            where = r.random()
            cu, cz = (r.choice((u0, u1)), r.uniform(z0, z1)) if where < 0.6 else (r.uniform(u0, u1), r.choice((z0, z1)))
            self.box(cu - w / 2, cu + w / 2, cz - h / 2, cz + h / 2, d, min(start, d - 60))
        for _ in range(hanging):
            cu, down, d = r.uniform(u0, u1), tall * r.uniform(0.12, 0.7), start + (out - start) * r.uniform(0.45, 0.93)
            if r.random() < 0.5:
                w = min(wide * r.uniform(0.03, 0.13), 900)
                self.box(cu - w / 2, cu + w / 2, z0 - down, z0 + tall * 0.3, d, d - w * r.uniform(0.6, 1.6))
            else:
                self.line(cu, z0 - down * 1.3, z0 + 20, d, max(min(wide, tall) * 0.012, 5))

    def balcony(self, u, z, wide, deep, start=0.0, bar=9.0, lamp=None):
        """As large as one for people, so the eye has something to compare with. Nobody gets there. `lamp`: the kind of the one beside the door."""
        u0, u1, out = u - wide / 2, u + wide / 2, start + deep
        if not self.box(u0, u1, z - 22, z, out, start - 40):
            return
        for h in (55, 110):
            self.box(u0, u1, z + h - bar, z + h, out - 4, out - 4 - bar)
        n = max(2, round(wide / 170))
        for i in range(n + 1):
            p = u0 + (u1 - u0 - bar) * i / n
            self.box(p, p + bar, z - 5, z + 109, out - 5, out - 5 - bar)
        self.door(u, z, start)
        if lamp:
            self.lamp(u + 99, z + 192, start, lamp)

    # Things that everybody knows the size of. Always life-size, only their distance differs. Parts are 20 cm apart, so that nothing flickers far away.

    def door(self, u, z, out):
        for a, b, low, high in ((-62, -46, 0, 205), (46, 62, 0, 205), (-66, 66, 205, 221)):
            self.box(u + a, u + b, z + low, z + high, out + 42, out - 10)
        self.dark(u - 46, u + 46, z - 1, z + 205.5, out + 21)

    def dark(self, u0, u1, z0, z1, out, shade=0.22):
        before = self.s.marks[-1][1:]
        self.s.brush(shade)
        self.box(u0, u1, z0, z1, out, out - 31)
        self.s.brush(*before)

    def lamp(self, u, z, out, kind):
        """A small lamp under a hood. `kind`: Painted.WARM_SPOT, COLD_SPOT or DEAD_SPOT."""
        before = self.s.marks[-1][1:]
        self.box(u - 21, u + 21, z, z + 9, out + 48, out - 10)
        self.s.brush(*kind)
        self.box(u - 16, u + 16, z - 17, z, out + 41, out + 6)
        self.s.brush(*before)

    def windows(self, u, z, count, out):
        """A short row of small dark windows over a common sill. Some were closed later."""
        self.box(u - 26, u + 128 * count - 32, z - 21, z - 9, out + 46, out - 10)
        for i in range(count):
            a = u + 128 * i
            if self.r.random() < 0.78:
                self.dark(a, a + 70, z, z + 98, out + 22)
            else:
                self.box(a - 4, a + 74, z - 3, z + 102, out + 24, out - 10)

    def ladder(self, u, z0, z1, out):
        for side in (-1, 1):
            self.box(*sorted((u + side * 23, u + side * 30)), z0, z1, out + 34, out + 27)
        for i in range(int((z1 - z0) / 42)):
            self.box(u - 24, u + 24, z0 + 20 + 42 * i, z0 + 26 + 42 * i, out + 33, out + 28)
        for z in range(int(z0) + 60, int(z1), 310):
            self.box(u - 29, u + 29, z, z + 7, out + 27.5, out - 10)

    def stairs(self, u, z, down, side, out, wide=88.0):
        """A flight along the wall. `u` and `z` are its upper end, it goes down towards `side`. Returns its lower end."""
        n = max(3, round(down / 20))
        rise, long = down / n, 27.0
        for i in range(n):
            self.box(*sorted((u + side * long * i, u + side * long * (i + 1))), z - rise * (i + 1) - 17, z - rise * (i + 1), out + wide, out - 10)
        end = u + side * long * n
        self.s.path([self.point(u, z + 98, out + wide - 6), self.point(end, z - down + 98, out + wide - 6)], 4, 5)
        for i in range(0, n + 1, 5):
            p = u + side * long * min(i + 0.5, n - 0.5)
            self.box(p - 3.5, p + 3.5, z - rise * (i + 1), z - rise * i + 92, out + wide - 3, out + wide - 10)
        return end, z - down

    def pipe(self, u, z0, z1, out, radius):
        """A thin pipe that comes out of the wall and goes back into it further down, with a plate at both ends."""
        away = out + 2.2 * radius + 9
        self.s.path(rounded([self.point(u, *p) for p in ((z1, out - 20), (z1, away), (z0, away), (z0, out - 20))], away - out - 1, 3), radius, 6)
        for z in (z0, z1):
            self.box(u - 2.3 * radius, u + 2.3 * radius, z - 2.3 * radius, z + 2.3 * radius, out + 6 + radius * 0.4, out - 20)

    def front(self, u0, u1, z0, z1):
        """How far out the wall is there, if that is one flat surface with nothing on it. Otherwise None."""
        near = [f for f in self.fronts if f[0] < u1 and f[1] > u0 and f[2] < z1 and f[3] > z0]
        if near:
            top = max(near, key=lambda f: f[4])
            if top[0] <= u0 and top[1] >= u1 and top[2] <= z0 and top[3] >= z1:
                return top[4]
        return None

    def place(self, area, left, right, low, high, reach=170.0):
        """A random point (u, z, out) in `area` (u0, u1, z0, z1) with that much flat wall around it, or None."""
        for _ in range(400):
            u, z = self.r.uniform(*area[:2]), self.r.uniform(*area[2:])
            box = u - left, u + right, z - low, z + high
            out = self.front(*box)
            if out is not None and not self.free(*box, out + reach):
                return u, z, out
        return None

    def beside(self, u, side):
        """The side of a block as a wall of its own, with what flank() put there."""
        wall = Relief(self.s, 'y' if self.axis == 'x' else 'x', u, self.r, side=side)
        wall.fronts = [front for key, front in self.flanks if key == (u, side)]
        for u0, u1, z0, z1, out in self.fronts:         # what reaches around the edge
            stand = u1 - u if side > 0 else u - u0
            if u0 < u < u1 and stand > 1:
                wall.fronts.append((self.at - 60, self.at + out, z0, z1, stand))
        return wall

    def life(self, area, balconies=(), windows=0, ladders=0, pipes=0, lamps=()):
        """Some of everything at random places in `area` (u0, u1, z0, z1). `balconies`: the lamp of each one, or None. What finds no place is left out."""
        r = self.r
        for kind in balconies:
            wide = r.uniform(230, 400)
            if spot := self.place(area, wide / 2 + 20, wide / 2 + 20, 50, 260):
                self.balcony(spot[0], spot[1], wide, 125, spot[2], 7.0, kind)
        for _ in range(windows):
            count = r.randint(3, 6)
            if spot := self.place(area, 45, 128 * count - 10, 40, 125):
                self.windows(spot[0], spot[1], count, spot[2])
        for _ in range(ladders):
            tall = r.uniform(420, 900)
            if spot := self.place(area, 45, 45, 10, tall + 10):
                self.ladder(spot[0], spot[1], spot[1] + tall, spot[2])
        for _ in range(pipes):
            tall, radius = r.uniform(350, 1300), r.uniform(6, 13)
            if spot := self.place(area, 50, 50, 40, tall + 40):
                self.pipe(spot[0], spot[1], spot[1] + tall, spot[2], radius)
        for kind in lamps:
            if spot := self.place(area, 30, 30, 30, 30, 60):
                self.lamp(*spot, kind)

    def flank(self, u, side, out0, out1, z0, z1, count, size=1.0, rail=True):
        """Small things on the side of a block that is seen from the train. `side`: where this face looks along `u`. Only for walls across X."""
        r, s = self.r, self.s
        self.flanks.append(((u, side), (self.at + out0, self.at + out1, z0, z1, 0.0)))

        def on(o0, o1, a, b, stand):
            s.span(self.at + o0, self.at + o1, u - side * 40, u + side * stand, a, b)
            self.flanks.append(((u, side), (self.at + o0, self.at + o1, a, b, stand)))

        for _ in range(count):
            w, h = (out1 - out0) * r.uniform(0.05, 0.30), (z1 - z0) * r.uniform(0.03, 0.22)
            o, z = r.uniform(out0, out1 - w), r.uniform(z0, z1 - h)
            on(o, o + w, z, z + h, r.uniform(14, 90) * size)
        for _ in range(max(2, count // 3)):         # pipes, some reach past the edge
            radius, o = r.uniform(5, 17) * size, r.uniform(out0, out1)
            a, b = z0 - (z1 - z0) * r.uniform(-0.3, 0.25), z1 - (z1 - z0) * r.uniform(-0.05, 0.4)
            s.tube(self.at + o, u + side * radius * 1.7, (a + b) / 2, radius, b - a, 6)
            self.flanks.append(((u, side), (self.at + o - radius, self.at + o + radius, a, b, radius * 2.7)))
        if rail:                                    # a narrow way along it
            z, bar = z0 + (z1 - z0) * r.uniform(0.35, 0.65), 7 * size
            o0, o1, edge = out0 + (out1 - out0) * r.uniform(0.0, 0.2), out1 - (out1 - out0) * r.uniform(0.0, 0.3), 105 * max(1.0, size * 0.5)
            self.ways.append(((u, side), self.at + o0, self.at + o1, z))
            on(o0, o1, z - 16 * size, z, edge)
            for h in (55, 110):
                s.span(self.at + o0, self.at + o1, u + side * (edge - 4 - bar), u + side * (edge - 4), z + h - bar, z + h)
            n = max(3, round((o1 - o0) / (230 * size)))
            for i in range(n + 1):
                o = self.at + o0 + (o1 - o0 - bar) * i / n
                s.span(o, o + bar, u + side * (edge - 5 - bar), u + side * (edge - 5), z - 4, z + 109)

    def rope(self, a, b, sag, radius):
        self.s.cable(self.point(*a), self.point(*b), sag, radius, 9, 4)


def viaduct():
    """The beam from the tunnel to station B, on supports that vanish in the depth. Two thin light lines lead the eye. A narrow way with a railing
    runs along it, or it would look like a toy from the balcony."""
    x0, x1 = -MOUTH_B + 5, BALCONY[0] - 25
    s = Painted().brush(0.38).beam(x0, x1)
    s.span(x0, x1, -170, 170, TUNNEL_LOW + 60, TUNNEL_LOW + 95).span(x0, -1200, 168, 296, TUNNEL_LOW + 48, TUNNEL_LOW + 64)
    for h in (55, 110):
        s.span(x0, -1200, 284, 292, TUNNEL_LOW + 58 + h, TUNNEL_LOW + 65 + h)
    for x in range(-MOUTH_B + 700, -1200, 900):
        s.span(x, x + 8, 285, 291, TUNNEL_LOW + 60, TUNNEL_LOW + 174)
    s.tube((x0 + x1) / 2, 196, TUNNEL_LOW + 22, 15, x1 - x0, 6, pitch=90).tube((x0 + x1) / 2, -190, TUNNEL_LOW + 30, 22, x1 - x0, 6, pitch=90)
    for i, x in enumerate(range(-MOUTH_B + 3000, 0, 6000)):
        for a, b in ((x - 260, x - 90), (x + 90, x + 260)):                         # two legs, tied together
            s.span(a, b, -160, 160, -92000, TUNNEL_LOW + 5)
        for z in (-2600, -5200, -8300, -12500, -19000):
            s.span(x - 100, x + 100, -120, 120, z - 160, z + 160 + 40 * (i % 3))
        s.span(x - 420, x + 420, -230, 230, -760, -470).span(x - 700, x + 700, -100, 100, -475, TUNNEL_LOW + 4)
        for side in (-1, 1):
            s.solid(*([(x + side * 250, y, -1500), (x + side * 330, y, -1500), (x + side * 1290, y, -300), (x + side * 1160, y, -300)] for y in (-70, 70)))
        s.span(x + 262, x + 420 + 90 * (i % 2), -130, 190, -3400 - 700 * (i % 4), -2300)                    # something was added here later
        s.tube(x - 300, 90, -46000, 28, 91000, 6)
    s.brush(*Painted.COLD_LIGHT)
    for side in (-1, 1):
        s.span(x0, x1 - 6, side * 108, side * 114, BEAM_TOP - 2, BEAM_TOP + 3)
    return s


def cliff():
    """The wall with the tunnel mouth, 350 m wide and 1 km high. Its front is at the mouth, crag() and pieces of SM_Far_Ceiling continue it.
    The mouth lies deep in a surround of 60 m, so from the balcony it is a small hole in something immense."""
    r = random.Random(43)
    front = -MOUTH_B + 10
    s = Painted().brush(0.5)
    wall_x(s, front - 2000, front, -9000, 9000, -50000, 50000, HOLE)
    for side in (-1, 1):
        s.span(front - 2100, front - 760, side * 8900, side * 17900, -50100, 50100)
    s.portal(front - 490, front + 60)

    # Steps that lead in to the mouth. Not quite even, and every one is made of several pieces.
    steps = ((2300, 2700, 3100, -3900, 2350), (1800, 1950, 2280, -2900, 1700), (1290, 1480, 1560, -2050, 1080), (800, 960, 980, -1250, 520))
    for i, (left, right, high, low, out) in enumerate(steps):
        s.brush((0.58, 0.51, 0.44, 0.37)[i])
        for side, half in ((-1, left), (1, right)):
            z, wide = low - r.uniform(900, 2600), r.uniform(650, 1100)
            while z < high + 300:
                tall = r.uniform(900, 2300)
                s.span(front - 50, front + out + r.uniform(-90, 90), side * half, side * (half + wide * r.uniform(0.75, 1.35)), z, z + tall + 30)
                z += tall
        u = -left - 500.0
        while u < right + 300:
            w = r.uniform(600, 1500)
            s.span(front - 50, front + out + r.uniform(-110, 110), u, u + w + 20, high + r.uniform(0, 60), high + r.uniform(560, 1500))
            u += w
        s.span(front - 50, front + out - 130, -left - 60, right + 60, low - r.uniform(800, 1900), low)

    s.brush(0.5)

    def free(u0, u1, z0, z1, out):              # the surround, and the way of the train in front of it
        return u0 < 3700 and u1 > -3300 and z1 > -4300 and z0 < 4300

    wall = Relief(s, 'x', front, r, free)
    for i, (left, right, high, low, out) in enumerate(steps[:3]):                   # the sides of the steps pass close to the windows
        inner = steps[i + 1][4]
        for u, side in ((right, -1), (-left, 1)):
            wall.flank(u, side, inner + 60, out - 130, -1500, 1500, 16 if side < 0 else 8, rail=i < 2)
    for i in range(24):                                                             # large
        wall.block(r.uniform(-16500, 16500), r.uniform(-26000, 26000), r.uniform(1500, 5200), r.uniform(1800, 9000), r.uniform(250, 1300))
    for i in range(40):                                                             # closer to the line, finer
        u = r.uniform(3300, 15500) * r.choice((-1, 1, 1))
        z, wide, tall, out = r.uniform(-6500, 7500), r.uniform(350, 1700), r.uniform(400, 2900), r.uniform(120, 900)
        wall.block(u, z, wide, tall, out, hanging=2, edges=2)
        if u - wide / 2 > 3700 and out > 350 and abs(z) < 4500 and tall > 900:      # seen edge-on from the window
            wall.flank(u - wide / 2, -1, 40, out, z - tall / 2, z + tall / 2, 5, rail=False)
    for i in range(30):
        u = r.uniform(2800, 11000) * r.choice((-1, 1, 1))
        wall.box(u, u + r.uniform(80, 420), *sorted((z := r.uniform(-3600, 4200), z + r.uniform(60, 520))), r.uniform(700, 1250), 100)
    for y, radius in ((-3300, 260), (2500, 340), (3400, 180), (6900, 420)):
        s.tube(front + radius * 0.6, y, -27000 if abs(y) < 3000 else 0, radius, 44000 if abs(y) < 3000 else 90000, 10)
    for u, n, radius, out in ((4550, 4, 42, 1050), (8600, 3, 60, 1330), (12900, 5, 34, 900), (-5200, 4, 50, 1100), (-9700, 3, 38, 960)):         # bundles, not all of one length
        for k in range(n):
            wall.line(u + k * radius * 3.1, r.uniform(-24000, -5000), r.uniform(5000, 26000), out + r.uniform(-60, 60), radius)
    for a, b, sag, radius in (((3900, 3900, 1150), (9100, 5200, 1300), 1500, 9), ((4300, 3600, 1200), (12800, 4600, 1000), 2300, 13), ((8900, 2100, 1350), (15800, 3900, 1000), 1500, 10),
                              ((5200, -900, 1200), (10900, 500, 1250), 1300, 8), ((-3700, 4100, 1200), (-9500, 5600, 1150), 1700, 12), ((-9400, 1900, 1100), (-4600, 900, 1250), 900, 8)):
        wall.rope(a, b, sag, radius)
    for u, z, start, lamp in ((4700, 620, 900, True), (7450, -760, 980, False), (6100, 2350, 1000, False), (10300, 1240, 1050, True), (13800, -300, 700, False),
                              (-4300, 1350, 900, False), (-6700, -520, 1000, True)):
        wall.block(u + 60, z + 260, 760, 900, start, hanging=2, edges=2)
        wall.balcony(u, z, r.uniform(420, 700), 170, start, lamp=Painted.WARM_SPOT if lamp else None)
    for u, z0, z1, out in ((3760, -2600, 1900, 1500), (5200, -4200, -900, 1150), (4900, 700, 3900, 1350)):     # the first ones beside the surround
        wall.block(u + 420, (z0 + z1) / 2, 840, z1 - z0, out, hanging=3, edges=3)
        wall.flank(u, -1, 60, out, z0, z1, 14)
    # Small things on the sides that pass close to the windows, so that they can be seen as the walls of something people once used
    wall.r = random.Random(47)
    warm, cold, dead = Painted.WARM_SPOT, Painted.COLD_SPOT, Painted.DEAD_SPOT
    for u, side, x0, x1, more in ((2700, -1, 1600, 2300, dict(windows=1, ladders=1, pipes=2, lamps=(cold, dead))), (1950, -1, 1080, 1600, dict(ladders=1, pipes=1, lamps=(dead,))),
                                  (-2300, 1, 1600, 2300, dict(windows=1, pipes=1, lamps=(cold,))), (5200, -1, 60, 1150, dict(balconies=(None,), windows=1, pipes=2, lamps=(dead,))),
                                  (4900, -1, 60, 1350, dict(balconies=(cold,), windows=2, ladders=1, pipes=2))):
        face = wall.beside(u, side)
        for key, a, b, z in wall.ways:
            if key == (u, side):
                doors = [x for x in (a + (b - a) * k / 12 for k in range(2, 11)) if face.front(x - 75, x + 75, z + 2, z + 235) == 0]
                for x in doors[len(doors) // 2:][:1]:
                    face.door(x, z, 0)
        face.life((front + x0, front + x1, -1300 if u < 4000 else -4000, 1300 if u < 4000 else 3800), **more)
    # Lights at the mouth: a cold line above it and small lamps on the steps
    s.brush(*Painted.COLD_LIGHT).span(front, front + 60, -300, 300, HOLE[3] + 190, HOLE[3] + 215)
    s.brush(*Painted.WARM_LIGHT).span(front, front + 60, 560, 620, 40, 75).span(front + 1010, front + 1062, 1470, 1490, -30, -14)
    s.span(front + 1000, front + 1052, -1300, -1280, 700, 716)
    return s


def crag():
    """The wall goes on at +Y, 900 m wide: what passes in the big windows after the tunnel, 150 to 400 m away. Masses stand far out of it,
    larger towards the outside, with everything on them that gives a measure: pipes, cables, balconies and two small lamps."""
    r = random.Random(61)
    s = Painted().brush(0.5).span(-46500, -42900, 17200, 112000, -49000, 71000)
    wall = Relief(s, 'x', -42900, r)
    for i in range(20):
        wall.block(r.uniform(21000, 106000), r.uniform(-42000, 62000), r.uniform(6000, 22000), r.uniform(6000, 24000), r.uniform(1200, 5200), hanging=3, edges=3)
    s.brush(0.47)
    masses = ((19800, 3900, 5200, 6100, 6400), (23800, -5200, 6800, 5200, 9800), (28500, 9800, 9400, 7600, 13500), (33800, -900, 8800, 6400, 17500), (39500, -13500, 12500, 9000, 12500),
              (45500, 14500, 13500, 12000, 21500), (52500, -5200, 14000, 9500, 24500), (66000, 7000, 20000, 15000, 17000), (30500, -21000, 9000, 9000, 8500))
    for y, z, wide, tall, out in masses:
        wall.block(y, z, wide, tall, out, hanging=5, edges=4)
        wall.flank(y - wide / 2, -1, out * 0.12, out * 0.98, z - tall / 2, z + tall / 2, 13, 4.0)      # the side that points to the line
        wall.flank(y - wide / 2, -1, out * 0.4, out * 0.96, z - tall * 0.3, z + tall * 0.4, 7, 2.2, rail=False)
    # Doors, windows and railings on the masses that are close enough, on the side that passes the windows
    wall.r = random.Random(67)
    warm, cold, dead = Painted.WARM_SPOT, Painted.COLD_SPOT, Painted.DEAD_SPOT
    for (y, z, wide, tall, out), more in ((masses[0], dict(balconies=(dead, None), windows=3, ladders=1, pipes=3, lamps=(cold,))),
                                          (masses[1], dict(balconies=(warm, None), windows=3, ladders=1, pipes=3, lamps=(dead,))),
                                          (masses[2], dict(balconies=(None,), windows=3, pipes=3, lamps=(cold,))), (masses[3], dict(balconies=(None,), windows=2, pipes=2))):
        face = wall.beside(y - wide / 2, -1)
        face.life((-42900 + out * 0.15, -42900 + out * 0.95, z - tall / 2, z + tall / 2), **more)
        for key, a, b, h in wall.ways:
            if key == (y - wide / 2, -1):
                for x in [x for x in (a + (b - a) * k / 20 for k in range(2, 19)) if face.front(x - 75, x + 75, h + 2, h + 235) == 0][::7]:
                    face.door(x, h, 0)
    for (y0, z0, w0, t0, o0), (y1, z1, w1, t1, o1), sag, radius in ((masses[0], masses[1], 1700, 16), (masses[1], masses[3], 2600, 20), (masses[2], masses[3], 2400, 18),
                                                                  (masses[2], masses[5], 4200, 26), (masses[3], masses[6], 4600, 26), (masses[1], masses[4], 3000, 22)):
        for k in range(2):
            wall.rope((y0 + w0 * 0.3, z0 + t0 * (0.2 - 0.25 * k), o0 * (0.9 - 0.2 * k)), (y1 - w1 * 0.4, z1 + t1 * (0.3 - 0.2 * k), o1 * (0.9 - 0.15 * k)), sag * (1 + 0.4 * k), radius)
    s.brush(*Painted.WARM_LIGHT)
    for (y, z, wide, tall, out), up, back in ((masses[1], 0.18, 0.3), (masses[3], -0.12, 0.16)):
        s.span(-42900 + out * (1 - back), -42840 + out * (1 - back), y - wide / 2 - 30, y - wide / 2 + 30, z + tall * up, z + tall * up + 45)
    return s


def tower_foot():
    """What station B hangs on, between the platform and the tower behind it. It goes on upwards until the mist takes it. Above the concrete wall hang
    masses in layers, each further out than the one below, so that its upper edge is never a clean line. Undersides are lit by the mist."""
    r = random.Random(57)
    s = around_gate(Painted().brush(0.40), -9000, BACK - 65, -9000, 9000, -9000, 5200, 60)
    s.span(-13500, -8900, -9000, BACK - 420, -7000, 12500).span(-12000, 6400, -9100, BACK - 700, 7000, 21000).span(5100, 7600, -8900, BACK - 260, -2400, 6200)

    def free(u0, u1, z0, z1, out):              # the platform with its light, the balcony, the train and the view along the line
        return (u1 > -1500 and u0 < 2800 and z1 > -650 and z0 < 640) or (out > 420 and u1 > -4500 and u0 < 4600 and z1 > -650 and z0 < 1050) or \
            (out > 600 and z1 > -600 and z0 < 900)

    wall = Relief(s, 'y', BACK - 65, r, free)
    for i in range(26):                                                             # below and beside the platform
        wall.block(r.uniform(-9500, 4800), r.uniform(-8000, 4600), r.uniform(400, 2600), r.uniform(500, 3600), r.uniform(60, 520), hanging=2, edges=2)
    # The layers above: x from, x to, lowest edge, height, how far out
    for shade, x0, x1, low, spread, tall, out, step in ((0.33, -2100, 3300, 665, 260, 900, 110, 420), (0.36, -3400, 4300, 960, 420, 1500, 250, 760), (0.41, -5200, 5200, 1500, 800, 2300, 520, 1150),
                                                      (0.46, -7600, 6000, 2700, 1300, 3400, 980, 1700), (0.50, -9500, 6400, 5200, 2200, 5200, 1600, 2600)):
        x = x0
        s.brush(shade)
        while x < x1:
            w, z = step * r.uniform(0.55, 1.35), low + spread * r.random()
            if r.random() < 0.86:               # some are missing, there the layer behind shows
                h = tall * r.uniform(0.7, 1.3)
                wall.block(x + w / 2, z + h / 2, w * 1.04, h, out * r.uniform(0.72, 1.25), hanging=3, edges=2)
            x += w
    s.brush(0.40)
    for x, n, z, radius, out in ((-1130, 3, 700, 11, 150), (330, 4, 1130, 9, 330), (1870, 3, 760, 13, 175), (2480, 2, 1010, 24, 300), (-2600, 4, 900, 17, 260), (-6100, 3, -900, 40, 420)):
        for k in range(n):                      # bundles that come down between them, each into a box
            low, there = z + r.uniform(0, 420), out + r.uniform(-12, 12)
            wall.line(x + k * radius * 3.2, low, 9000, there, radius)
            if k % 2 == 0:
                wall.box(x + (k * 3.2 - 2.0) * radius, x + (k * 3.2 + 2.0) * radius, low - 5 * radius, low + 4, there + 2.0 * radius, there - 2.2 * radius)
    for a, b, sag, radius in (((-1900, 1500, 420), (420, 1330, 380), 360, 7), ((-700, 1750, 560), (1950, 1600, 600), 470, 9), ((1500, 1420, 420), (3300, 1700, 480), 380, 7),
                              ((-6200, 3300, 900), (-1500, 2600, 700), 800, 13), ((-8800, 2300, 700), (-3000, 1900, 620), 900, 11), ((-300, 3400, 1100), (3900, 3900, 1200), 900, 14)):
        wall.rope(a, b, sag, radius)
    for x, z, start, lamp in ((-3300, 1290, 330, True), (3500, 1420, 380, False), (-6400, 640, 340, False), (-5000, 2550, 800, True), (900, 2380, 760, False)):
        wall.block(x + 50, z + 210, 640, 760, start, hanging=2, edges=2)
        wall.balcony(x, z, r.uniform(330, 480), 130, start, 7.0, Painted.WARM_SPOT if lamp else None)
    # Blocks, ribs and pipes over the edges of the concrete wall of the station, or it would be a clean rectangle in the cliff. All of it is out of reach.
    q = random.Random(91)
    edge = Relief(s, 'y', BACK - 65, q)
    edge.fronts = wall.fronts
    for shade, x0, x1, z0, z1, out in (
            (0.42, -1760, -1105, 150, 590, 235), (0.36, -1590, -1190, -240, 118, 170), (0.45, -1330, -1090, 640, 905, 330), (0.40, -2050, -1265, -760, -300, 280), (0.33, -1172, -1118, -690, 120, 128),
            (0.44, -1420, -1290, 20, 400, 300), (0.41, 2395, 2990, -150, 345, 215), (0.35, 2500, 2790, 372, 790, 150), (0.45, 2275, 2730, -690, -255, 265), (0.33, 2352, 2408, -430, 640, 118),
            (0.38, 2660, 3260, 430, 930, 300), (0.46, 2560, 2690, 120, 500, 285), (0.40, -760, -130, -790, -345, 185), (0.36, 180, 640, -650, -225, 120), (0.43, 860, 1490, -860, -430, 250),
            (0.37, 1800, 2230, -720, -160, 165), (0.33, -60, 20, -930, -110, 108), (0.35, 690, 740, -900, -90, 125), (0.42, 1745, 2140, 640, 1010, 205), (0.36, 2030, 2100, 480, 700, 140),
            (0.38, -905, -650, 545, 830, 160)):
        s.brush(shade)
        edge.box(x0, x1, z0, z1, out)
    s.brush(0.40)
    for x, z0, z1, out, radius in ((-1150, -560, 610, 238, 10), (-1236, -800, 140, 175, 7), (2448, -900, 366, 220, 12), (2330, -300, 1040, 70, 8), (520, -1250, -240, 126, 9), (1900, -1500, -180, 170, 11)):
        edge.pipe(x, z0, z1, out, radius)
    edge.rope((-420, -560, 180), (900, -640, 245), 210, 6)

    # Small things that give the wall its size, in loose groups beside the station, above and below it. Only a few lamps still work.
    s.brush(0.42)
    wall.r = q
    wall.fronts.append((-9000, 9000, -9000, 5200, 0.0))
    warm, cold, dead = Painted.WARM_SPOT, Painted.COLD_SPOT, Painted.DEAD_SPOT
    for area, more in (((-4200, -1700, 150, 2300), dict(balconies=(dead, None), windows=2, ladders=1, pipes=3, lamps=(cold, dead))),
                       ((-3600, -1500, -2300, -100), dict(balconies=(None,), windows=1, ladders=1, pipes=3, lamps=(dead, cold))),
                       ((2700, 5000, -100, 2300), dict(balconies=(warm, None), windows=2, ladders=1, pipes=3, lamps=(cold, dead))),
                       ((900, 5000, -3200, -700), dict(balconies=(dead,), windows=2, ladders=1, pipes=2)),
                       ((-1500, 2800, 900, 3300), dict(balconies=(None, dead), windows=2, ladders=1, pipes=2, lamps=(cold,))),
                       ((-8000, -4200, -1500, 3500), dict(balconies=(None,), windows=2, pipes=3, lamps=(cold, dead))),
                       ((-5000, 5600, 3300, 7000), dict(balconies=(cold,), windows=2, ladders=1, pipes=2))):
        wall.life(area, **more)
    for area, side in (((-4600, -2300, 300, 2600), 1), ((3100, 4700, -1700, 1500), -1), ((-1000, 2600, 1300, 4200), 1)):       # a flight of stairs from one balcony to the next
        down = q.uniform(300, 420)
        long = round(down / 20) * 27
        left, right = 170, long + 300
        if spot := wall.place(area, *((left, right) if side > 0 else (right, left)), down + 50, 270):
            u, z, out = spot
            wall.balcony(u, z, 300, 125, out, 7.0)
            u, z = wall.stairs(u + side * 152, z, down, side, out)
            wall.balcony(u + side * 125, z, 246, 125, out, 7.0, warm if side < 0 else None)
    for x in (-500, 300, 1200, 1900):       # brackets below the platform
        s.box(x, -490, -318, 90, 720, 90, roll=-38)
    return s


def far_light(warm):
    """Lights in the distance: a warm window or a long cold line. Large, because a pixel is about a meter wide there."""
    if warm:
        return Painted().brush(*Painted.WARM_LIGHT).box(0, 0, 0, 500, 500, 260)
    return Painted().brush(*Painted.COLD_LIGHT).box(0, 0, 0, 420, 420, 11000)


# --- Build --------------------------------------------------------------------------------------------

def build():
    paint = material('M_Maglev_Paint', (0.085, 0.098, 0.110), 0.5, 0.1, texture='Paint', tile=200.0, rust=True)     # dark, or the cabin outshines the view
    skin = material('M_Maglev_Hull', (0.072, 0.080, 0.088), 0.5, 0.35, texture='Metal', tile=200.0, rust=True)
    glow = material('M_Maglev_Light', (0.0, 0.0, 0.0), 1.0, emissive=(0.75, 0.88, 1.0))
    front = material('M_Maglev_Headlight', (0.0, 0.0, 0.0), 1.0, emissive=(0.26, 0.21, 0.15))
    way_on = material('M_Maglev_GateLight', (0.0, 0.0, 0.0), 1.0, emissive=(34.0, 19.5, 8.5))       # more than twice M_Light_Warm
    lamps = {key: 'float4(' + ', '.join(f'{v:.1f}' for v in lamp) + ')' for key, lamp in TUNNEL_LAMPS.items()}
    inside = line_lit_material('M_Maglev_Tunnel', [(LINE_Y - 8, LINE_Z)], 15.0, 14.0, (0.0010, 0.0014, 0.0020), (0.0, 0.0, 0.0), 9000.0,
                               f'Pos.y < {TUNNEL_Y + 36.0} ? {lamps["door"]} : (Pos.x < 5500.0 ? {lamps["hall"]} : {lamps["side"]})', 0.6,
                               [[(*gap, 0.8) for gap in GAPS[i]] + [(*lamp, 0.5) for lamp in FAILING[i]] for i in (0, 1)], (PIECE / 12, 12), (100000.0, 98.0),
                               # Water runs down from the ceiling and dries up at different heights
                               'saturate((Pos.z - lerp(-90.0, 190.0, zones.g)) / 120.0)', f'lerp(0.62, 1.0, saturate((Pos.z - ({SHELF}.0)) / 75.0))')
    fast = line_lit_material('M_Maglev_Tunnel_Fast', [(LINE_Y - 8, LINE_Z), (8 - LINE_Y, LINE_Z)], 15.0, 14.0, (0.0010, 0.0014, 0.0020), (0.0, 0.0, 0.0), 7600.0, swell_low=0.7, segment=(PIECE / 12, 12), row=(100000.0, 98.0),
                             run='saturate((Pos.z - lerp(-90.0, 190.0, zones.g)) / 120.0)', grime=f'lerp(0.62, 1.0, saturate((Pos.z - ({SHELF}.0)) / 75.0))')
    x, step, y, z, strength = MOUTH_LAMPS
    hall = line_lit_material('M_Maglev_Hall', [(HALL_A[3] - 60, 650), (890, HALL_A[5] - 200)], 170.0, 320.0, (0.0050, 0.0074, 0.0105), (0.0042, 0.0068, 0.0104), 14000.0,
                             f'float4(clamp(round((Pos.x - {x}.0) / {step}.0), -1.0, 4.0) * {step}.0 + {x}.0, Pos.y > 0.0 ? {y}.0 : -{y}.0, {z}.0, {strength}.0)',
                             segment=(620.0, 100000), row=(330.0, 40.0), run='0.8')
    far, _ = mist_materials('M_Maglev_Far', 'M_Maglev_Mist')
    mouth = mouth_material('M_Maglev_Mouth')
    concrete, metal, deck, cushions, warm = (existing(name) for name in ('M_Concrete', 'M_Metal', 'M_Deck', 'M_Cable', 'M_Light_Warm'))

    meshes = {}

    def add(name, shape, mat, collision=None, **more):
        # One of each and nearly everything is close to the player, so there are no LODs. Large ones hold everything outside in one draw call.
        meshes[name] = static_mesh(name, shape, mat, collision=collision, lods=False, **more)

    # The name with "Deck" gives the floor the sound of metal
    add('SM_Maglev_Deck', cabin_floor(), deck, Boxes().span(-X - 4, X + 4, -OUT, OUT, -12, 0), meters=True)
    add('SM_Maglev_Cabin', cabin_shell(), paint, cabin_collision())
    add('SM_Maglev_Trim', cabin_trim(), metal)
    add('SM_Maglev_Seats', cabin_seats(), cushions, cabin_seats_collision())
    add('SM_Maglev_Lights', cabin_lights(), glow)
    add('SM_Maglev_Hull', hull(), skin)
    add('SM_Maglev_Lights_Front', headlights(), front)
    add('SM_Maglev_Glass', panes(), pane_material())
    add('SM_Maglev_Rubber', rubber(), cushions)
    add('SM_Maglev_Door', door_leaf(), paint, Boxes().span(-81, 0, -3, 3, 1.5, DOOR_HIGH + 1))

    add('SM_Maglev_Tunnel', tunnel(), inside)
    add('SM_Maglev_Tunnel_Fast', tunnel_fast(), fast)
    add('SM_Maglev_Mouth', mouth_glow(), mouth)

    add('SM_Maglev_HallA', hall_a(), hall)
    add('SM_Maglev_PlatformA', platform_a(), concrete, platform_a_collision())
    add('SM_Maglev_PlatformA_Metal', platform_a_metal(), metal, platform_a_metal_collision())
    add('SM_Maglev_PlatformA_End', corridor_end(), concrete, corridor_end())
    add('SM_Maglev_PlatformA_Lamps', lamp_strips((-400, -480, 385), (400, -480, 385)), warm)

    add('SM_Maglev_PlatformB', platform_b(), concrete, platform_b_collision())
    add('SM_Maglev_PlatformB_Metal', platform_b_metal(), metal, platform_b_metal_collision())
    add('SM_Maglev_PlatformB_Gate', gate(), metal, Boxes().span(GATE[0], GATE[1], BACK - 60, BACK, 0, GATE[2]))
    add('SM_Maglev_PlatformB_Lamps', lamp_strips((-400, -520, 407), (400, -520, 407), (930, -310, 407)), warm)
    add('SM_Maglev_PlatformB_GateLamp', gate_lamp(), way_on)

    add('SM_Maglev_Viaduct', viaduct(), far)
    add('SM_Maglev_Cliff', cliff(), far)
    add('SM_Maglev_Crag', crag(), far)
    add('SM_Maglev_TowerFoot', tower_foot(), far)
    add('SM_Maglev_FarLight_Warm', far_light(True), far)
    add('SM_Maglev_FarLight_Cold', far_light(False), far)
    return report(meshes)


if __name__ != 'build_kit_maglev':      # build_maglev.py only wants the numbers
    RESULT = build()
