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
from kit_lib import QUERIES, Shape, custom, existing, lib, material, mel, new_material, report, static_mesh

# --- Numbers that the map script needs as well ---------------------------------

PIECE = 12000               # one piece of tunnel
SWELL = 6000                # the light lines get brighter and darker over this distance: 60 m at 25 m/s are 0.42 Hz
RIB = 3000                  # ribs and cable holders: 0.83 Hz
TUNNEL_Y, TUNNEL_LOW, TUNNEL_HIGH = 400, -300, 460
BEAM_TOP = -112
MOUTH_A, MOUTH_B = 6000, 42000      # way from the standing train to the tunnel, at each station

CABIN_X, CABIN_Y, CABIN_HIGH, SKIN = 380, 150, 242, 16
WINDOW_LOW, WINDOW_HIGH = 98, 182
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


# Vertex colors of Painted: R is how bright a part is, G random per part, B above 0.9 means it glows (R then picks cold or warm).
# Light of endless lines falls off with 1 / distance. All positions are in the mesh, so nothing changes when it moves.
LINE_LIT = '''
float3 n = normalize(Normal);
float dist = length(Parameters.WorldPosition_CamRelative);
float pixel = 2.0 * dist * ResolvedView.ViewSizeAndInvSize.z / ResolvedView.ViewToClip[0][0];
float swell = lerp(SWELL_LOW, 1.0, 0.5 + 0.5 * cos(Pos.x * 6.2831853 / SWELL_LENGTH));
float3 color;
if (Paint.b > 0.9)
{
    // A line that is thinner than a pixel would glitter, so it gets darker instead
    color = (Paint.r > 0.5 ? COLD_GLOW * swell : WARM_GLOW) * saturate(GLOW_WIDTH / pixel);
}
else
{
    float light = 0.0;
LINES
    color = light * swell * COLD_TINT + AMBIENT * (0.75 + 0.25 * n.z);
    float3 l = LAMP - Pos;
    float r2 = dot(l, l) + 900.0;
    color += WARM_TINT * LAMP_STRENGTH * saturate(dot(n, l) * rsqrt(r2)) / r2;
    color *= Paint.r * lerp(0.88, 1.12, Paint.g);
}
return lerp(AIR, color, exp(-dist / REACH));
'''
ONE_LINE = '''    { float2 d = float2(LINE_Y, LINE_Z) - Pos.yz; float r = rsqrt(dot(d, d) + SOFT); light += STRENGTH * r * (saturate(dot(n.yz, d) * r) + 0.3 * abs(n.x)); }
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


def finish_unlit(mat, color, name):
    if not mel.connect_material_property(color, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f'{name}: color was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


def line_lit_material(name, lines, strength, soft, ambient, air, reach, lamp=(0, 0, 0), lamp_strength=0.0, swell_low=1.0):
    """For the inside of the tunnel and for hall A. `lines`: (y, z) of long lights along X. `soft`: their thickness, so that nothing next to them burns out."""
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_instanced_static_meshes=True)
    code = LINE_LIT.replace('LINES\n', ''.join(ONE_LINE.replace('LINE_Y', f'{y:.1f}').replace('LINE_Z', f'{z:.1f}') for y, z in lines))
    for key, value in (('SWELL_LENGTH', f'{SWELL:.1f}'), ('SWELL_LOW', f'{swell_low:.3f}'), ('GLOW_WIDTH', '10.0'), ('LAMP_STRENGTH', f'{lamp_strength:.1f}'),
                       ('STRENGTH', f'{strength:.2f}'), ('SOFT', f'{soft * soft:.1f}'), ('LAMP', float3(lamp)), ('REACH', f'{reach:.1f}'),
                       ('COLD_GLOW', float3((0.36, 0.47, 0.60))), ('WARM_GLOW', float3((0.90, 0.50, 0.20))),
                       ('COLD_TINT', float3((0.76, 0.96, 1.18))), ('WARM_TINT', float3((1.0, 0.56, 0.25))), ('AMBIENT', float3(ambient)), ('AIR', float3(air))):
        code = code.replace(key, value)
    color = custom(node, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, Pos=through_vertex(node, unreal.MaterialExpressionLocalPosition, 100),
                   Normal=through_vertex(node, unreal.MaterialExpressionPreSkinnedNormal, 300), Paint=vertex_paint(node))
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

# Black shapes in the mist. It is thicker below the player and thinner above. Works with the vertex colors of SM_Far_* too: their B stays below 0.8.
IN_MIST = '''
float3 ray = Parameters.WorldPosition_CamRelative;
float dist = max(length(ray), 1.0);
float3 dir = ray / dist;
float3 n = normalize(Normal);
float shade = lerp(0.6, 1.4, Paint.g) * lerp(0.85, 1.15, Instance);
float thick = ray.z < 0.0 ? 1.0 - ray.z / 90000.0 : 1.0 / (1.0 + ray.z / 150000.0);
float t = 1.0 - exp(-dist * thick / MIST_REACH);
float3 color = shade * (DARK * (0.16 + 0.10 * n.z) + PALE * 0.11 * saturate(dot(n.xy, float2(LIGHT_X, LIGHT_Y))));
if (Paint.b > 0.9)
{
    float pixel = 2.0 * dist * ResolvedView.ViewSizeAndInvSize.z / ResolvedView.ViewToClip[0][0];
    color = (Paint.r > 0.5 ? float3(0.30, 0.40, 0.52) : float3(1.1, 0.60, 0.24)) * saturate(6.0 / pixel + saturate((dist - 30000.0) / 30000.0));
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
    color = custom(node, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, preamble=MIST, Normal=(node(unreal.MaterialExpressionVertexNormalWS, -900, 300), ''),
                   Paint=vertex_paint(node), Instance=(node(unreal.MaterialExpressionPerInstanceRandom, -900, 700), ''))
    finish_unlit(mat, color, shapes)

    sky, node = new_material(backdrop, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    # The input is not needed, but a custom node without one cannot be told apart from a constant
    color = custom(node, 'return MaglevMist(normalize(Parameters.WorldPosition_CamRelative)) + 0.0 * Unused;', unreal.CustomMaterialOutputType.CMOT_FLOAT3, preamble=MIST,
                   Unused=(node(unreal.MaterialExpressionPixelDepth, -900, 300), ''))
    return mat, finish_unlit(sky, color, backdrop)


def mouth_material(name):
    """The way out of the tunnel, seen from far away. AStratumMaglev writes color and brightness into custom primitive data 0 to 3."""
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
    glow = node(unreal.MaterialExpressionVectorParameter, -900, 0, parameter_name='Glow', use_custom_primitive_data=True, primitive_data_index=0,
                default_value=unreal.LinearColor(0, 0, 0, 0))
    color = node(unreal.MaterialExpressionMultiply, -500, 0)
    mel.connect_material_expressions(glow, '', color, 'A')
    if not mel.connect_material_expressions(glow, 'A', color, 'B'):
        raise RuntimeError(f'{name}: brightness was not connected')
    return finish_unlit(mat, color, name)


# --- Shapes ------------------------------------------------------------------------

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
        """A frame around an opening in a wall across `axis`, centered on `at`."""
        for a, b, low, high in ((u0 - width, u1 + width, z0 - width, z0), (u0 - width, u1 + width, z1, z1 + width),
                                (u0 - width, u0, z0 - 1, z1 + 1), (u1, u1 + width, z0 - 1, z1 + 1)):
            thick = depth if high - low == width else depth - 1.0
            if axis == 'y':
                self.span(a, b, at - thick / 2, at + thick / 2, low, high)
            else:
                self.span(at - thick / 2, at + thick / 2, a, b, low, high)
        return self


class Painted(Boxes):
    """Boxes with a brightness per part, for the unlit materials above."""
    COLD_LIGHT, WARM_LIGHT = (1.0, 1.0), (0.0, 1.0)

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
            # Stored as sRGB, but the material reads the stored number
            color = unreal.LinearColor(shade ** 2.2, random.Random(i * 7 + 3).random() ** 2.2, glow, 1)
            colors += [color] * (QUERIES.get_vertex_count(m) - len(colors))
        unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(m, unreal.GeometryScript_List.convert_array_to_color_list(colors))
        return m


# --- The cabin ------------------------------------------------------------------------

X, Y, HIGH, OUT = CABIN_X, CABIN_Y, CABIN_HIGH, CABIN_Y + SKIN
BIG_WINDOWS = [(-317.5, -152.5), (-82.5, 82.5), (152.5, 317.5)]
SIDE_WINDOWS = [(-315, -165), (165, 315)]
END_WINDOW = (-55, 55, 98, 178)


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
    # Below the floor: the body of the train and the skirts that go around the beam. The nose slopes, so that the view to the front stays free.
    s.span(-X, X, -Y + 6, Y - 6, -96, -10)
    for side in (-1, 1):
        s.span(-X - 200, X + 200, side * 146, side * (OUT - 3), -148, -11)
        s.box(side * (X + 128), 0, 18, 262, 2 * OUT - 40, 24, pitch=-side * 24)
        s.span(side * (X + 14), side * (X + 215), -140, 140, -96, -30)
    # Inside: a flat band below the windows and a rounded corner to the ceiling
    for side in (-1, 1):
        s.box(0, side * (Y - 8), HIGH - 8, 2 * X, 26, 3, roll=side * 45)
    s.span(-X, X, Y - 1.5, Y + 2, 60, 88)
    return s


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
    s = Boxes().span(-81, 0, -3, 3, 1.5, 100).span(-81, 0, -3, 3, 180, DOOR_HIGH + 1)
    s.span(-81, -60, -2.6, 2.6, 98, 182).span(-22, 0, -2.6, 2.6, 98, 182)
    s.span(-3, 0, -3.4, 3.4, 1.8, DOOR_HIGH + 0.7)                                  # rubber edge
    s.span(-70, -12, -3.5, 3.5, 40, 44)
    return s


# --- The tunnel ----------------------------------------------------------------------------

LINE_Y, LINE_Z = 388, 200
TUNNEL_LAMP = (9115, 384, 152)


def tunnel():
    """120 m of tunnel along +X. Both ends fit together: pipes, cables and light lines go through."""
    r = random.Random(17)
    s = Painted().brush(0.20)
    L, w, low, high = PIECE, TUNNEL_Y, TUNNEL_LOW, TUNNEL_HIGH
    for side in (-1, 1):
        s.span(0, L, side * w, side * (w + 40), low, 310)
        s.box(L / 2, side * 334, 394, L, 262, 40, roll=side * 45)                   # chamfer to the ceiling
    s.span(0, L, -260, 260, high, high + 40).brush(0.12).span(0, L, -w - 40, w + 40, low - 40, low)
    s.brush(0.17).span(0, L, -120, 120, low, BEAM_TOP)                              # the beam that carries the train
    for side in (-1, 1):
        s.brush(0.24).span(0, L, side * 300, side * w, low, -44).brush(0.14).span(0, L, side * 296, side * 330, -46, -36)
        # Panels of different length on the walls, always the same ones. Long and hardly different, so nothing flickers.
        for z0, z1 in ((-30, 186), (216, 300)):
            x = 0.0
            while x < L - 1:
                b = x + r.uniform(1000, 2300)
                b = L if L - b < 1000 else b
                s.brush(r.uniform(0.19, 0.24)).span(x + 4, b - 4, side * (w - r.uniform(2, 5)), side * (w + 5), z0, z1)
                x = b
        # The light line and its housing. It stands out further than the ribs, so they don't interrupt it.
        s.brush(0.10).span(0, L, side * 383, side * w, LINE_Z + 6, LINE_Z + 13).span(0, L, side * 383, side * w, LINE_Z - 13, LINE_Z - 6)
        s.brush(*Painted.COLD_LIGHT).span(0, L, side * LINE_Y, side * (w - 1), LINE_Z - 5.5, LINE_Z + 5.5)
        s.brush(0.16)
        for x in range(RIB // 2, L, RIB):                                           # ribs
            s.span(x - 35, x + 35, side * (w - 11), side * (w + 6), -44, 300)
            s.box(x, side * 325, 385, 70, 250, 30, roll=side * 45)
        for z, radius, y in ((-6, 12, 378), (28, 7, 384), (262, 16, 374)):          # pipes
            s.brush(r.uniform(0.10, 0.22)).tube(L / 2, side * y, z, radius, L, 10, pitch=90)
    s.brush(0.16)
    for x in range(RIB // 2, L, RIB):
        s.span(x - 34, x + 34, -245, 245, high - 13, high + 5)
    s.brush(0.07)                                                                   # cables between the ribs, below the ceiling
    for y, sag, radius in ((-170, 34, 5), (-150, 22, 3.5), (150, 28, 4), (185, 40, 6)):
        points = []
        for x in range(0, L + 1, 500):
            u = ((x - RIB / 2) / RIB) % 1.0
            points.append((x, y, high - 16 - sag * 4 * u * (1 - u)))
        s.path(points, radius, 6)
    # A door that nobody opens anymore, with a warm lamp beside it
    s.brush(0.09).span(8940, 9060, w - 6, w + 5, -44, 172)
    s.brush(0.26).span(8928, 8940, w - 12, w + 5, -44, 182).span(9060, 9072, w - 12, w + 5, -44, 182).span(8928, 9072, w - 12.5, w + 5, 172, 184)
    s.brush(0.12).span(9104, 9126, w - 10, w + 5, 130, 174)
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


def collar(s, x, out, shade=0.26):
    """A thick frame around the tunnel mouth, on the side of the wall where `out` points."""
    a, b, low, high = HOLE
    s.brush(shade)
    for y0, y1, z0, z1, d in ((a - 150, a, low - 60, high + 150, 90), (b, b + 150, low - 60, high + 150, 90), (a - 2, b + 2, high, high + 148, 84)):
        s.span(x - out * 20, x + out * d, y0, y1, z0, z1)
    return s


def hall_a():
    """150 m long, 40 m wide and 37 m high. The line runs along one side of it, high above the floor."""
    r = random.Random(29)
    x0, x1, y0, y1, z0, z1 = HALL_A
    s = Painted().brush(0.18)
    s.span(x0 - 100, x1 + 90, y0 - 100, y1 + 100, z0 - 100, z0).span(x0 - 100, x1 + 90, y0 - 100, y1 + 100, z1, z1 + 100)
    s.brush(0.20).span(x0 - 100, x1 + 90, y1, y1 + 100, z0, z1).span(x0 - 100, x0, y0, y1, z0, z1)
    # The wall behind the platform, with a hole for the corridor. The concrete of the station stands in it.
    c0, c1, _, tall = CORRIDOR
    s.span(x0, c0 - 30, y0 - 100, y0, z0, z1).span(c1 + 30, x1, y0 - 100, y0, z0, z1).span(c0 - 32, c1 + 32, y0 - 99, y0 - 0.5, tall + 30, z1)
    s.span(c0 - 32, c1 + 32, y0 - 99, y0 - 0.5, z0, -50)
    wall_x(s, x1 - 10, x1 + 90, y0, y1, z0, z1, HOLE)
    collar(s, x1 - 10, -1)
    # The beam and its pillars, and a second line that ends at a closed gate
    s.brush(0.17).span(x0, x1 - 1, -120, 120, TUNNEL_LOW, BEAM_TOP).span(x0, x1 - 60, 980, 1220, TUNNEL_LOW, BEAM_TOP)
    s.brush(0.07).span(x1 - 60, x1, 620, 1580, -250, 440)
    for a, b, low, high in ((480, 620, -330, 600), (1580, 1720, -330, 600), (618, 1582, 440, 598)):
        s.brush(0.25).span(x1 - 100, x1, a, b, low, high)
    for x in range(x0 + 1000, x1, 1500):
        s.brush(0.15).span(x - 60, x + 60, -70, 70, z0, TUNNEL_LOW + 5).span(x - 60, x + 60, 1030, 1170, z0, TUNNEL_LOW + 5)
        s.brush(0.19).span(x - 75, x + 75, 1640, 1790, z0, z1).span(x - 110, x + 110, 1600, 1830, 760, 900)       # pillars, 15 m apart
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
    s.span(c0 - 41, c1 + 41, end - 40, end, -60, tall + 41)
    for a, b in ((c0 - 16, c0 + 2), (c1 - 2, c1 + 16)):                                             # frame
        s.span(a, b, BACK - 4, BACK + 8, 0, tall + 16)
    s.span(c0 - 15, c1 + 15, BACK - 4, BACK + 7, tall - 2, tall + 15)
    return s


def platform_a_collision():
    """The floor reaches up to the train, so there is no gap to fall into. The edges are closed up to the ceiling."""
    c0, c1, end, tall = CORRIDOR
    s = Boxes().span(-930, 930, BACK, -166, -60, 0).span(c0 - 40, c1 + 40, end, BACK, -60, 0)
    s.span(-930, c0, BACK - 28, BACK, 0, 420).span(c1, 930, BACK - 28, BACK, 0, 420).span(c0, c1, BACK - 28, BACK, tall, 420)
    s.span(c0 - 40, c0, end, BACK - 28, 0, tall).span(c1, c1 + 40, end, BACK - 28, 0, tall)
    s.span(c0 - 40, c1 + 40, end - 40, end, 0, tall).span(c0 - 40, c1 + 40, end, BACK - 28, tall, tall + 40)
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
    s.tube(0, BACK + 24, 350, 9, 1780, 10, pitch=90).tube(0, BACK + 20, 322, 5, 1780, 8, pitch=90)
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
B_RAILS = [(-GAP, RAIL_Y, -890, RAIL_Y), (GAP, RAIL_Y, 910, RAIL_Y), (-890, BACK + 5, -890, RAIL_Y), (910, RAIL_Y, 910, 890),
           (910, 890, 2190, 890), (2190, BACK + 5, 2190, 890)]


def platform_b():
    x0, x1, y0, y1 = BALCONY
    s = Boxes().span(-900, x0 + 1, BACK, EDGE, -60, 0).span(x0, x1, y0, y1, -61, -0.3)
    s.span(-1300, 2600, BACK - 60, BACK, -500, 900)                                                 # the wall of the tower
    s.span(-930, 1000, BACK - 5, -270, 420, 452)                                                    # roof over the platform
    for x in (-620, 620):
        s.span(x - 22, x + 22, -352, -308, -5, 425, bevel=2.0)
    for x in (-1000, -420, 420, 1120, 1700):                                                        # ribs on the wall
        s.span(x - 26, x + 26, BACK - 5, BACK + 16, -500, 900)
    s.span(-1300, 2600, BACK - 5, BACK + 24, 560, 610)
    # A closed gate: this is where the way goes on
    s.span(1230, 1262, BACK - 5, BACK + 22, 0, 330).span(1558, 1590, BACK - 5, BACK + 22, 0, 330).span(1228, 1592, BACK - 5, BACK + 21, 300, 334)
    return s


def platform_b_collision():
    x0, x1, y0, y1 = BALCONY
    s = Boxes().span(-900, x0, BACK, -166, -60, 0).span(x0, x1, y0, y1, -60, 0)
    s.span(-1300, 2600, BACK - 60, BACK, -500, 900).span(-930, 1000, BACK, -270, 420, 452)
    for x in (-620, 620):
        s.span(x - 22, x + 22, -352, -308, 0, 420)
    return s


def platform_b_metal():
    s = lip(Boxes())
    for a in B_RAILS:
        s.rail(*a)
    s.span(1260, 1409, BACK - 5, BACK + 9, 1, 302).span(1411, 1560, BACK - 5, BACK + 9, 1, 302)     # leaves of the gate
    s.span(1262, 1558, BACK - 5, BACK + 12, 96, 104)
    for side in (-1, 1):
        s.span(side * 480, side * 320, -540, -500, 412, 421)                                        # lamps
    s.span(1380, 1440, BACK - 5, BACK + 42, 352, 366)
    s.tube(0, BACK + 26, 372, 9, 1700, 10, pitch=90)
    return s


def platform_b_metal_collision():
    return rail_collision(Boxes(), *B_RAILS)


def lamp_strips(*places):
    """Glowing strips along X: (x, y, z of the underside)."""
    s = Boxes()
    for x, y, z in places:
        s.span(x - 72, x + 72, y - 8, y + 8, z, z + 5)
    return s


# --- Hall B: what stands in the mist ---------------------------------------------------------------------

def viaduct():
    """The beam from the tunnel to station B, on supports that vanish in the depth. Two thin light lines lead the eye."""
    s = Painted().brush(0.5).span(-MOUTH_B + 5, BALCONY[0] - 25, -120, 120, TUNNEL_LOW, BEAM_TOP)
    s.span(-MOUTH_B + 5, BALCONY[0] - 25, -170, 170, TUNNEL_LOW + 60, TUNNEL_LOW + 95)
    for x in range(-MOUTH_B + 3000, 0, 6000):
        s.span(x - 260, x + 260, -160, 160, -92000, TUNNEL_LOW + 5).span(x - 420, x + 420, -210, 210, -1150, -700)
    s.brush(*Painted.COLD_LIGHT)
    for side in (-1, 1):
        s.span(-MOUTH_B + 5, 420, side * 108, side * 114, BEAM_TOP - 2, BEAM_TOP + 3)
    return s


def cliff():
    """The wall with the tunnel mouth, 180 m wide and 1 km high. Its front is at the mouth, pieces of SM_Far_Ceiling continue it on both sides."""
    r = random.Random(43)
    front = -MOUTH_B + 10
    s = Painted().brush(0.5)
    wall_x(s, front - 2000, front, -9000, 9000, -50000, 50000, HOLE)
    for i in range(70):
        w, tall, depth = r.uniform(700, 4200), r.uniform(700, 9000), r.uniform(150, 1300)
        y, z = r.uniform(-8600, 8600), r.uniform(-30000, 30000) if i % 2 else r.uniform(-7000, 7000)
        # Keep the way of the train and the view along the beam free
        if abs(y) - w / 2 < 1100 and abs(z) - tall / 2 < 1500:
            continue
        s.span(front - 100, front + depth, y - w / 2, y + w / 2, z - tall / 2, z + tall / 2)
    for y, radius in ((-3300, 260), (2500, 340), (3400, 180), (6900, 420)):
        s.tube(front + radius * 0.6, y, 0, radius, 90000, 10)
    collar(s, front, 1, 0.5)
    s.brush(*Painted.COLD_LIGHT).span(front, front + 60, -300, 300, HOLE[3] + 190, HOLE[3] + 215)
    s.brush(*Painted.WARM_LIGHT).span(front, front + 60, 760, 860, 40, 75)
    return s


def tower_foot():
    """What station B hangs on, between the platform and the tower behind it. Seen only from the balcony and the last meters of the ride."""
    r = random.Random(57)
    s = Painted().brush(0.5).span(-3200, 4300, -9000, BACK - 65, -9000, 5200)
    for i in range(34):
        w, tall, depth = r.uniform(400, 2600), r.uniform(500, 4200), r.uniform(60, 520)
        x, z = r.uniform(-3000, 4100), r.uniform(-8000, 4600)
        if -1500 - w / 2 < x < 2800 + w / 2 and -650 - tall / 2 < z < 1000 + tall / 2:
            continue        # there is the concrete of the platform
        s.span(x - w / 2, x + w / 2, BACK - 100, BACK - 65 + depth, z - tall / 2, z + tall / 2)
    for x in (-500, 300, 1200, 1900):       # brackets below the platform
        s.box(x, -480, -330, 90, 760, 90, roll=-38)
    return s


def far_light(warm):
    """Lights in the distance: a warm window or a long cold line. Large, because a pixel is about a meter wide there."""
    if warm:
        return Painted().brush(*Painted.WARM_LIGHT).box(0, 0, 0, 500, 500, 260)
    return Painted().brush(*Painted.COLD_LIGHT).box(0, 0, 0, 420, 420, 11000)


# --- Build --------------------------------------------------------------------------------------------

def build():
    paint = material('M_Maglev_Paint', (0.085, 0.098, 0.110), 0.5, 0.1, texture='Paint', tile=200.0, rust=True)     # dark, or the cabin outshines the view
    glow = material('M_Maglev_Light', (0.0, 0.0, 0.0), 1.0, emissive=(0.75, 0.88, 1.0))
    inside = line_lit_material('M_Maglev_Tunnel', [(LINE_Y - 8, LINE_Z), (8 - LINE_Y, LINE_Z)], 15.0, 14.0, (0.0010, 0.0014, 0.0020), (0.0, 0.0, 0.0), 9000.0,
                               TUNNEL_LAMP, 700.0, 0.35)
    hall = line_lit_material('M_Maglev_Hall', [(HALL_A[3] - 60, 650), (890, HALL_A[5] - 200)], 170.0, 320.0, (0.0050, 0.0074, 0.0105), (0.0042, 0.0068, 0.0104), 14000.0)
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
    add('SM_Maglev_Door', door_leaf(), paint, Boxes().span(-81, 0, -3, 3, 1.5, DOOR_HIGH + 1))

    add('SM_Maglev_Tunnel', tunnel(), inside)
    add('SM_Maglev_Mouth', Boxes().span(-2, 2, -430, 430, -330, 490), mouth)

    add('SM_Maglev_HallA', hall_a(), hall)
    add('SM_Maglev_PlatformA', platform_a(), concrete, platform_a_collision())
    add('SM_Maglev_PlatformA_Metal', platform_a_metal(), metal, platform_a_metal_collision())
    add('SM_Maglev_PlatformA_Lamps', lamp_strips((-400, -480, 385), (400, -480, 385)), warm)

    add('SM_Maglev_PlatformB', platform_b(), concrete, platform_b_collision())
    add('SM_Maglev_PlatformB_Metal', platform_b_metal(), metal, platform_b_metal_collision())
    add('SM_Maglev_PlatformB_Lamps', lamp_strips((-400, -520, 407), (400, -520, 407), (1410, BACK + 28, 347)), warm)

    add('SM_Maglev_Viaduct', viaduct(), far)
    add('SM_Maglev_Cliff', cliff(), far)
    add('SM_Maglev_TowerFoot', tower_foot(), far)
    add('SM_Maglev_FarLight_Warm', far_light(True), far)
    add('SM_Maglev_FarLight_Cold', far_light(False), far)
    return report(meshes)


if __name__ != 'build_kit_maglev':      # build_maglev.py only wants the numbers
    RESULT = build()
