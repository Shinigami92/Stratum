"""Finer versions of what is seen everywhere: wire rope, pipes, gears, rope wheels and the coat, in /Game/Stratum/Greybox. Units are cm. Safe to run again.
Needs build_textures.py, build_kit.py, build_kit_things.py (cloth of the coat) and build_kit_shaft3.py (paint of its two wheels).

All of them are placed by name in hundreds of places, scaled and turned, so size, origin, direction and the one material slot are those of the first versions:
  SM_Cable              10 m of wire rope along +X, radius 6. M_Cable_Wire draws strands and wires that keep their size at every scale and meet those of the next piece
  SM_Pipe               10 m along +Z, radius 60, flanges of 78 at both ends, a clamp in the middle, brackets towards -X
  SM_Coat               hangs at a hook at x 3.4, the wall at x 0, its hem 107 below
  SM_Shaft_Gear         24 teeth, 1380 across, turns around Z
  SM_Loft_Wheel         rope wheel with bent spokes and a ring of teeth beside its groove, turns around Z
  SM_Crane_Gears        two gears on one axle, 968 apart, SM_Crane_Drum_Rims the teeth of the drum they turn, both around Z. MESH_AT: see build_kit_crane.py
  SM_Weight_Wheel       rope wheel of 8 m with its bearings, turns around X
  SM_Crane_Sheave       small rope wheel, radius of the rope 90, turns around Y
  SM_Wheel_Pinion       8 teeth between the pins of the large wheel, with its shaft, turns around Z
Ropes that run, see rope_lib.py. Their material M_Rope_Run moves the strands, everything of steel that turns with them turns around Y:
  SM_Rope_Winch_0 to 5, SM_Rope_Loft, SM_Rope_Weights, SM_Rope_Rise_0 and 1, SM_Rope_Ring_A and B, SM_Crane_Drum_Rope
  SM_Rope_Wheel         for a rope of 40, whose middle lies 120 from its own. SM_Rope_Roller carries the rope from below, radius 15
  SM_Rope_Arm, _Short, _Long    from a wall along +X, holds the axle of a wheel 140, 45 or 209 before it. SM_Rope_Boom: the axle goes on towards +Y into a wall 324 away
  SM_Rope_End           two ropes of 1.3 times SM_Cable end in it, below a beam
  SM_Crane_Wheels       the two wheels at one place of the carriage of the gantry, radius 17
"""
import importlib
import math
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)   # an open editor would keep the old version
import round_lib
importlib.reload(round_lib)
import fine_lib
importlib.reload(fine_lib)
import rope_lib
importlib.reload(rope_lib)
from kit_lib import Shape, cross, custom, dot, existing, lib, mel, new_material, report, static_mesh, sub, unit
from round_lib import Line, moved, ngon, rect
from fine_lib import Fine, cast, greased, mix, smooth

ALWAYS = 5000.0             # `size` of parts that stay in every LOD


# --- Wire rope ------------------------------------------------------------------------------------------------

# Vertex shader. A rope is scaled along X and across it on its own, so everything is worked out in real cm from the scale of the instance.
# A whole number of strands and wires goes into every piece: at the joint to the next one they go on.
WIRE_PLACE = '''
const float along = length(AxisX), thick = length(AxisY);
const float radius = RADIUS * thick, whole = LENGTH * along;
const float strands = clamp(floor(radius / 1.9 + 3.0), 6.0, 12.0);          // thick ropes have more of them
const float turns = max(round(LAY * strands * whole / (6.2831853 * radius)), 1.0);
Way = float4(AxisX / max(along, 1e-6), turns / whole);
Lay = float2(round(2.0 * WIRES / 3.14159265 * turns) / whole, strands);
return float4(Pos.x * along, Pos.yz * thick, radius);
'''

# Strands run around the rope at an angle, the wires in them run back against it, so that on top of a strand they lie along the rope.
# Each of the two fades into its average before it gets as small as a pixel. The normal is worked out and does not come from ddx(): close to the eyes one would see that as blocks.
WIRE = '''
const float3 X = normalize(Way.xyz);
const float3 N = normalize(Parameters.TangentToWorld[2]);
const float3 Y = cross(X, N);                                               // around the rope
const float2 out2 = Place.yz / max(length(Place.yz), 1e-4);
const float3 dx = ddx(Place.xyz), dy = ddy(Place.xyz);
const float2 px = float2(dx.x, dx.z * out2.x - dx.y * out2.y), py = float2(dy.x, dy.z * out2.x - dy.y * out2.y);      // one pixel: cm along and around

const float3 far1 = Place.xyz / 83.0 + 7.3 * Instance, near1 = Place.xyz / 11.0 + 3.1 * Instance;
const float2 share = out2 * out2;
const float3 large = Texture2DSample(Clouds, CloudsSampler, far1.xz).rgb * share.x + Texture2DSample(Clouds, CloudsSampler, far1.xy + 0.37).rgb * share.y;
const float3 fine = Texture2DSample(Clouds, CloudsSampler, near1.xz).rgb * share.x + Texture2DSample(Clouds, CloudsSampler, near1.xy + 0.37).rgb * share.y;

const float strands = round(Lay.y);
const float2 growS = float2(-Way.w, strands / (6.2831853 * Place.w));       // strands per cm, along and around
const float s = strands * atan2(out2.y, out2.x) / 6.2831853 - Way.w * Place.x;
const float u = 2.0 * frac(s) - 1.0;                                        // across one strand
const float pixelS = abs(dot(growS, px)) + abs(dot(growS, py));
const float showS = saturate(1.6 - 4.0 * pixelS);
const float bow = sqrt(1.0 - 0.9025 * u * u);
const float2 growW = WIRES / 3.14159265 * 1.9 * growS / bow + float2(Lay.x, 0.0);
const float w = 2.0 * frac(WIRES / 3.14159265 * asin(0.95 * u) + Lay.x * Place.x) - 1.0;       // across one wire
const float pixelW = abs(dot(growW, px)) + abs(dot(growW, py));
const float showW = saturate(1.6 - 4.0 * pixelW) * showS;

const float grooveS = smoothstep(0.55, 1.0, abs(u)), grooveW = smoothstep(0.5, 1.0, abs(w));
const float cavity = lerp(0.62, 1.0 - 0.93 * grooveS, showS) * lerp(0.80, 1.0 - 0.62 * grooveW, showW);
const float crown = lerp(0.4, saturate(1.0 - 1.2 * u * u), showS) * lerp(0.7, 1.0 - 0.6 * w * w, showW);

// Black grease in the grooves and in long patches, worn steel on top, rust where the grease is gone
const float grease = saturate(smoothstep(0.44, 0.60, large.r + 0.22 * (fine.g - 0.5)) + 0.7 * grooveS * showS);
const float rust = smoothstep(0.50, 0.66, large.g + 0.35 * (fine.r - 0.5)) * (1.0 - 0.75 * grease);
float3 color = lerp(float3(0.052, 0.049, 0.045), float3(0.175, 0.168, 0.155), crown * crown);
color = lerp(color, float3(0.105, 0.047, 0.021) * lerp(0.6, 1.4, fine.b), 0.75 * rust);
color = lerp(color, float3(0.020, 0.018, 0.015), 0.85 * grease);
Rough = lerp(lerp(0.46, 0.34, crown), 0.85, rust);
Rough = lerp(Rough, 0.42 + 0.3 * (fine.g - 0.5), grease);
Rough = lerp(0.72, Rough, lerp(0.35, 1.0, showS));                         // the slopes that are gone still scatter the light
Metal = 0.75 * (1.0 - 0.9 * rust) * (1.0 - 0.7 * grease) * lerp(0.5, 1.0, showS);

// Between two strands the slope turns around at once. It goes through zero over one pixel instead, that edge would flicker
const float turnS = saturate((1.0 - abs(u)) / (2.0 * pixelS + 1e-4)), turnW = saturate((1.0 - abs(w)) / (2.0 * pixelW + 1e-4));
float2 tilt = normalize(growS) * 0.78 * u * showS * turnS + normalize(growW) * 0.42 * w * showW * turnW;
tilt *= min(1.0, 0.9 / max(length(tilt), 1e-4));
Normal = normalize(N * sqrt(1.0 - dot(tilt, tilt)) + X * tilt.x + Y * tilt.y);
if (abs(dot(N, X)) > 0.7)                                                   // where it was cut
{
    Normal = N;
    Rough = 0.7;
    Metal = 0.3;
    return float3(0.035, 0.032, 0.029) * lerp(0.6, 1.3, fine.r);
}
return color * cavity;
'''


def wire_material(name, radius, length, lay=0.42, wires=7):
    """`lay`: slope of the strands, `wires`: how many one sees across one strand. For a mesh along +X that starts at 0."""
    mat, node = new_material(name, used_with_instanced_static_meshes=True, tangent_space_normal=False)
    kinds = unreal.CustomMaterialOutputType

    def link(*ends):
        if not mel.connect_material_expressions(*ends):
            raise RuntimeError(f'{name}: something was not connected')

    def output(key, kind):
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', key)
        o.set_editor_property('output_type', kind)
        return o

    def axis(vector, y):
        """Not of length 1: its length is the scale. In the vertex shader `local` is that of the instance, see TransformLocalVectorToWorld in MaterialTemplate.ush."""
        turn = node(unreal.MaterialExpressionTransform, -1700, y, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                    transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        link(node(unreal.MaterialExpressionConstant3Vector, -1900, y, constant=unreal.LinearColor(*vector, 1)), '', turn, '')
        return turn, ''

    def filled(code):
        for key, value in (('RADIUS', f'{radius:.2f}'), ('LENGTH', f'{length:.1f}'), ('LAY', f'{lay:.3f}'), ('WIRES', f'{wires:.1f}')):
            code = code.replace(key, value)
        return code

    place = custom(node, filled(WIRE_PLACE), kinds.CMOT_FLOAT4, [output('Way', kinds.CMOT_FLOAT4), output('Lay', kinds.CMOT_FLOAT2)],
                   Pos=(node(unreal.MaterialExpressionLocalPosition, -1700, 0), ''), AxisX=axis((1, 0, 0), 150), AxisY=axis((0, 1, 0), 300))
    passed = {}
    for i, key in enumerate(('', 'Way', 'Lay')):
        passed[key] = node(unreal.MaterialExpressionVertexInterpolator, -900, 150 * i)
        link(place, key, passed[key], '')
    clouds = lib.load_asset(f'{kit_lib.TEXTURES}/T_Noise')
    if not clouds:
        raise RuntimeError('T_Noise is missing. Run build_textures.py first.')
    look = custom(node, filled(WIRE), kinds.CMOT_FLOAT3, [output('Rough', kinds.CMOT_FLOAT1), output('Metal', kinds.CMOT_FLOAT1), output('Normal', kinds.CMOT_FLOAT3)],
                  Place=(passed[''], ''), Way=(passed['Way'], ''), Lay=(passed['Lay'], ''), Instance=(node(unreal.MaterialExpressionPerInstanceRandom, -900, 500), ''),
                  Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 600, texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
    # Darker near other things, as in material() of kit_lib
    near = node(unreal.MaterialExpressionDistanceToNearestSurface, -900, 1200)
    link(node(unreal.MaterialExpressionWorldPosition, -1100, 1200), '', near, '')
    room = custom(node, kit_lib.OCCLUSION, kinds.CMOT_FLOAT1, Unused=(near, ''))
    shaded, shine = node(unreal.MaterialExpressionMultiply, -200, 0), node(unreal.MaterialExpressionMultiply, -200, 300, const_b=0.5)
    link(look, '', shaded, 'A')
    link(room, '', shaded, 'B')
    link(room, '', shine, 'A')
    kind = unreal.MaterialProperty
    for source, pin, prop in ((shaded, '', kind.MP_BASE_COLOR), (shine, '', kind.MP_SPECULAR), (look, 'Rough', kind.MP_ROUGHNESS), (look, 'Metal', kind.MP_METALLIC), (look, 'Normal', kind.MP_NORMAL)):
        if not mel.connect_material_property(source, pin, prop):
            raise RuntimeError(f'{name}: {pin or "color"} was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


# --- A rope that runs --------------------------------------------------------------------------------------------

# As WIRE, for a tube along any way: UV.x is how far along it in radii, UV.y once around it. `Way` is how far the steel has come, in radii too. All lengths below are those of a rope
# with a radius of 20 cm, and each of them fits into PERIOD of rope_lib.py a whole number of times. Marks of paint tell that it moves: strands alone could as well only turn.
RUN = '''
const float3 N = normalize(Parameters.TangentToWorld[2]);
const float3 X = normalize(Parameters.TangentToWorld[0]);
const float3 Y = cross(X, N);
const float Strands = 12.0, Turns = 0.04, Back = 1568.0 / 8800.0, Wires = 7.0;
const float around = UV.y, along = 20.0 * (UV.x - Way);
const float2 px = float2(20.0 * ddx(UV.x), 125.66 * ddx(UV.y)), py = float2(20.0 * ddy(UV.x), 125.66 * ddy(UV.y));       // one pixel: cm along and around

const float3 large = Texture2DSample(Clouds, CloudsSampler, float2(along / 110.0, around + along * 13.0 / 8800.0)).rgb;
const float3 fine = Texture2DSample(Clouds, CloudsSampler, float2(along / 11.0, 11.0 * around + along * 3.0 / 8800.0)).rgb;

const float2 growS = float2(-Turns, Strands / 125.66);
const float s = Strands * around - Turns * along;
const float u = 2.0 * frac(s) - 1.0;                                        // across one strand
const float pixelS = abs(dot(growS, px)) + abs(dot(growS, py));
const float showS = saturate(1.6 - 4.0 * pixelS);
const float bow = sqrt(1.0 - 0.9025 * u * u);
const float2 growW = Wires / 3.14159265 * 1.9 * growS / bow + float2(Back, 0.0);
const float w = 2.0 * frac(Wires / 3.14159265 * asin(0.95 * u) + Back * along) - 1.0;       // across one wire
const float pixelW = abs(dot(growW, px)) + abs(dot(growW, py));
const float showW = saturate(1.6 - 4.0 * pixelW) * showS;

const float grooveS = smoothstep(0.55, 1.0, abs(u)), grooveW = smoothstep(0.5, 1.0, abs(w));
const float cavity = lerp(0.62, 1.0 - 0.93 * grooveS, showS) * lerp(0.80, 1.0 - 0.62 * grooveW, showW);
const float crown = lerp(0.4, saturate(1.0 - 1.2 * u * u), showS) * lerp(0.7, 1.0 - 0.6 * w * w, showW);

const float grease = saturate(smoothstep(0.50, 0.64, large.r + 0.22 * (fine.g - 0.5)) + 0.7 * grooveS * showS);
const float rust = smoothstep(0.50, 0.66, large.g + 0.35 * (fine.r - 0.5)) * (1.0 - 0.75 * grease);
float3 color = lerp(float3(0.078, 0.073, 0.065), float3(0.255, 0.243, 0.222), crown * crown);
color = lerp(color, float3(0.130, 0.060, 0.027) * lerp(0.6, 1.4, fine.b), 0.75 * rust);
color = lerp(color, float3(0.028, 0.025, 0.021), 0.80 * grease);
Rough = lerp(lerp(0.46, 0.34, crown), 0.85, rust);
Rough = lerp(Rough, 0.42 + 0.3 * (fine.g - 0.5), grease);
Rough = lerp(0.72, Rough, lerp(0.35, 1.0, showS));
Metal = 0.75 * (1.0 - 0.9 * rust) * (1.0 - 0.7 * grease) * lerp(0.5, 1.0, showS);
// A band of paint every 22 m, by which whoever stood at the brake counted the rope. Worn off on top of the strands
const float mark = abs(frac(along / 2200.0) - 0.5) * 2200.0 + 7.0 * (fine.b - 0.5) + 16.0 * (large.r - 0.5);
const float paint = smoothstep(15.0, 11.0, mark) * smoothstep(0.46, 0.66, fine.r + 0.35 * large.b - 0.20 * crown * showW);
color = lerp(color, float3(0.27, 0.235, 0.170), 0.80 * paint);
Rough = lerp(Rough, 0.62, paint);
Metal *= 1.0 - paint;

const float turnS = saturate((1.0 - abs(u)) / (2.0 * pixelS + 1e-4)), turnW = saturate((1.0 - abs(w)) / (2.0 * pixelW + 1e-4));
float2 tilt = normalize(growS) * 0.78 * u * showS * turnS + normalize(growW) * 0.42 * w * showW * turnW;
tilt *= min(1.0, 0.9 / max(length(tilt), 1e-4));
Normal = normalize(N * sqrt(1.0 - dot(tilt, tilt)) + X * tilt.x + Y * tilt.y);
return color * cavity;
'''


def running_material(name):
    mat, node = new_material(name, used_with_instanced_static_meshes=True, tangent_space_normal=False)
    kinds = unreal.CustomMaterialOutputType
    outputs = []
    for key, kind in (('Rough', kinds.CMOT_FLOAT1), ('Metal', kinds.CMOT_FLOAT1), ('Normal', kinds.CMOT_FLOAT3)):
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', key)
        o.set_editor_property('output_type', kind)
        outputs.append(o)
    clouds = lib.load_asset(f'{kit_lib.TEXTURES}/T_Noise')
    look = custom(node, RUN, kinds.CMOT_FLOAT3, outputs, UV=(node(unreal.MaterialExpressionTextureCoordinate, -900, 0), ''),
                  Way=(node(unreal.MaterialExpressionScalarParameter, -900, 200, parameter_name='Way', default_value=0.0, use_custom_primitive_data=True, primitive_data_index=0), ''),
                  Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 400, texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
    kind = unreal.MaterialProperty
    for source, pin, prop in ((look, '', kind.MP_BASE_COLOR), (node(unreal.MaterialExpressionConstant, -200, 300, r=0.45), '', kind.MP_SPECULAR), (look, 'Rough', kind.MP_ROUGHNESS),
                              (look, 'Metal', kind.MP_METALLIC), (look, 'Normal', kind.MP_NORMAL)):
        if not mel.connect_material_property(source, pin, prop):
            raise RuntimeError(f'{name}: {pin or "color"} was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


class Running:
    """The mesh of one part of a rope_lib.Way, for static_mesh(). Its origin is the first point."""

    def __init__(self, way, part=0):
        self.radius, self.points = way.radius, way.parts[part]

    def separate(self):
        return []

    def mesh(self, error=0.0, meters=False):
        n = 16 if error < 1.5 else 10 if error < 5 else 6
        points = [q for i, q in enumerate(self.points) if q[4] or error < 1.0 or i in (0, len(self.points) - 1)]
        origin, start = self.points[0][0], self.points[0][3] % (rope_lib.PERIOD * self.radius) - self.points[0][3]
        vertices, normals, uvs, triangles = [], [], [], []
        for k, (p, t, side, gone, _) in enumerate(points):
            other = cross(t, side)
            for i in range(n + 1):
                a = math.tau * i / n
                out = tuple(math.cos(a) * u + math.sin(a) * v for u, v in zip(side, other))
                vertices.append(tuple(p[j] - origin[j] + self.radius * out[j] for j in range(3)))
                normals.append(out)
                uvs.append(((gone + start) / self.radius, i / n))
            if k:
                b = k * (n + 1)
                a = b - n - 1
                triangles += [t for i in range(n) for t in ((a + i, b + i, b + i + 1), (a + i, b + i + 1, a + i + 1))]
        m = unreal.new_object(unreal.DynamicMesh)
        kit_lib.append_buffers(m, vertices, normals, triangles, uvs)
        return m


# --- Shapes ------------------------------------------------------------------------------------------------------

# --- Rope and pipe ------------------------------------------------------------------------------------------------

def rope():
    """Its strands are drawn by the material. Pieces may be short and thick, then the first LODs come close, so those are still round."""
    def build(out, error):
        n = 24 if error == 0 else 16 if error < 2 else 12 if error < 5 else 8 if error < 7 else 6
        round_lib.loft_faces(out, Line((0, 0, 0), (1000, 0, 0)).stations()(error), lambda t: ngon(0, 0, 6, n), 0.0, (), True, (True, True))
    return Fine().part(ALWAYS, build)


def pipe():
    s = Fine(lambda x, y, z: 0.45 if math.hypot(x, y) < 66 and min(abs(z - 14), abs(z - 986), abs(z - 487), abs(z - 513)) < 0.5 else 1.0)        # dirt in the corners
    s.lathe(0, 0, 0, [(60, 27), (60, 973)], 32, size=ALWAYS)
    s.lathe(0, 0, 0, [(0, 0), (78, 0), (78, 14), (65, 14), (58.8, 30)], 24, size=ALWAYS)
    s.lathe(0, 0, 0, [(58.8, 970), (65, 986), (78, 986), (78, 1000), (0, 1000)], 24, size=ALWAYS)
    for z, high in ((14, 7), (986, -7)):
        for i in range(10):
            a = math.tau * (i + 0.5) / 10
            with s.at(71.3 * math.cos(a), 71.3 * math.sin(a), z, yaw=math.degrees(a)):
                s.loft(Line((0, 0, 0), (0, 0, high), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)).stations(), rect(-4.6, 4.6, -4.6, 4.6), skip=(3,), caps=(False, True), size=9)
    s.lathe(0, 0, 0, [(60, 487), (65, 487), (65, 513), (60, 513)], 24, size=60)              # clamp, with two ears and a bolt through them
    for side in (-1, 1):
        s.box(71, side * 4.5, 500, 14, 3.5, 24, size=14, skip=('-x',))
    s.tube(72, 0, 500, 2.8, 19, 6, roll=90, size=8, closed=True)
    s.lathe(0, 0, 0, [(60, 747), (61.8, 750), (60, 753)], 24, size=4, smooth=True)          # weld
    for i in range(3):
        s.box(-84, 0, 170 + i * 330, 52, 30, 40, size=30, skip=('+x', '-x'))
    return s


# --- Gears and rope wheels ------------------------------------------------------------------------------------------

def shaft_gear():
    s = Fine(greased(628, 690))
    s.ring([(548, -60), (566, -60), (572, -24), (596, -24), (602, -82), (628, -82), (628, 82), (602, 82), (596, 24), (572, 24), (566, 60), (548, 60)], 60, ALWAYS)
    for i in range(24):
        s.tooth([(622, 52), (640, 47), (658, 40), (675, 32), (690, 22)], -75, 75, 15 * i, 70, 6)
    for i in range(6):
        a = 60 * i + 10
        s.arm(lambda t, a=a: (mix(118, 552, t), a, 0), cast(112, 74, 46), lambda t: 30, 10, ALWAYS, 3)
        s.arm(lambda t, a=a: (mix(118, 556, t), a, 0), lambda t: 26, cast(150, 84, 24), 6, 80, 3)
    s.lathe(0, 0, 0, [(0, -130), (52, -130), (56, -126), (56, -108), (112, -108), (120, -100), (126, -62), (134, -56), (134, 56), (126, 62), (120, 100), (112, 108), (56, 108), (56, 126), (52, 130), (0, 130)], 32, size=ALWAYS)
    for side in (-1, 1):
        s.nuts(8, 88, side * 107.5, 11, side * 13, 0.5, 22)
        s.box(58, 0, side * 117, 16, 20, 18, size=16)                                        # key
    return s


def loft_wheel():
    s = Fine()
    groove = [(668, -112), (636, -94), (615, -78), (612, -56), (615, -34), (636, -18), (668, 0)]
    s.ring([(584, -128), (668, -128), *groove, (668, 16), (632, 18), (632, 129), (590, 129), (584, 123)], 56, ALWAYS, True)
    for i in range(64):
        s.tooth([(626, 18), (646, 15.5), (664, 12), (686, 6.5)], 34, 128, 5.625 * i, 60)
    for i in range(5):                                  # bent spokes, thick and tapered, cast in one piece
        def middle(t, i=i):
            return mix(140, 590, t), 72 * i + 30 * math.sin(math.pi * t * 0.9), -40
        s.arm(middle, cast(116, 72, 34), cast(44, 36, 0), 10, ALWAYS, 6)
        s.arm(middle, cast(30, 24, 10), cast(108, 82, 18), 10, 200)
    s.lathe(0, 0, 0, [(0, -130), (56, -130), (60, -126), (60, -118), (118, -118), (142, -104), (174, -72), (178, -60), (178, -14), (172, -4), (142, 28), (128, 60), (120, 112), (112, 118), (60, 118), (60, 126), (56, 130), (0, 130)], 36, size=ALWAYS)
    s.nuts(8, 152, -96, 13, -16, 0.5, 26)
    s.box(62, 0, 120, 20, 24, 16, size=16)              # key
    return s


# As in build_kit_crane.py: one tooth of the gear meets a gap of the drum
GEAR, GEAR_TEETH, DRUM_TEETH, MESH_AT = 236.6, 42, 60, 216.0


def crane_gears():
    s = Fine(greased(228, 246.6))
    for side in (-1, 1):
        z = side * 484
        s.ring([(r, z + h) for r, h in ((196, -14), (204, -14), (207, -7), (214, -7), (217, -20), (228, -20), (228, 20), (217, 20), (214, 7), (207, 7), (204, 14), (196, 14))], 42, 300)
        s.lathe(0, 0, z, [(15, -34), (38, -34), (42, -30), (46, -14), (50, -11), (50, 11), (46, 14), (42, 30), (38, 34), (15, 34)], 24, size=60)
        for i in range(6):
            s.arm(lambda t, i=i, z=z: (mix(42, 200, t), 60 * i, z), cast(36, 24, 14), lambda t: 9, 6, 30)
            s.arm(lambda t, i=i, z=z: (mix(42, 200, t), 60 * i, z), lambda t: 8, cast(34, 24, 0), 1, 24)
        for i in range(GEAR_TEETH):
            s.tooth([(226, 9.2), (236.6, 7.2), (246.6, 4.4)], z - 17, z + 17, MESH_AT + 360 * (i + 0.5) / GEAR_TEETH, 12)
        s.nuts(6, 32, z + side * 33.5, 3.6, side * 5, 0.5, 7)
        s.box(17, 0, z + side * 36, 7, 7, 7, size=7)    # key
    s.tube(0, 0, -90, 15, 1240, 16, size=60, closed=True)
    for z in (-690, -664):                              # where the motor holds it
        s.tube(0, 0, z, 44, 20, 24, size=60, closed=True, bevel=1.5)
    for i in range(6):
        a = math.tau * i / 6
        s.tube(33 * math.cos(a), 33 * math.sin(a), -677, 5, 56, 6, size=10, closed=True)
    return s


def drum_rims():
    s = Fine(greased(330, 348))
    for side in (-1, 1):
        s.ring([(300, side * 484 - 22), (330, side * 484 - 22), (330, side * 484 + 22), (300, side * 484 + 22)], 48, 300)
        for i in range(DRUM_TEETH):
            s.tooth([(328, 9.2), (338, 7.4), (348, 4.6)], side * 484 - 17, side * 484 + 17, 360 * i / DRUM_TEETH, 12)
    return s


def weight_wheel():
    """The ropes lie in it at 10 to both sides of its middle and 404 from its axis."""
    s = Fine(lambda x, y, z: 0.35 if abs(math.hypot(y, z) - 400) < 6 and abs(x) < 27 else 1.0)
    with s.at(pitch=90):
        s.ring([(352, -34), (420, -40), (424, -36), (424, -31), (403, -23), (400, -20), (400, 20), (403, 23), (424, 31), (424, 36), (420, 40), (352, 34), (340, 26), (340, -26)], 56, ALWAYS)
        for i in range(8):
            a = 45 * i + 11
            s.arm(lambda t, a=a: (mix(92, 346, t), a, 0), cast(84, 54, 32), lambda t: 20, 8, ALWAYS, 2.5)
            s.arm(lambda t, a=a: (mix(92, 346, t), a, 0), lambda t: 16, cast(84, 58, 14), 6, 60, 2.5)
        s.lathe(0, 0, 0, [(0, -130), (56, -130), (60, -126), (60, -62), (84, -62), (90, -56), (100, -38), (106, -32), (106, 32), (100, 38), (90, 56), (84, 62), (60, 62), (60, 126), (56, 130), (0, 130)], 32, size=ALWAYS)
        for side in (-1, 1):
            s.nuts(8, 73, side * 61.5, 7, side * 9, 0.5, 14)
    for x in (-1, 1):                                   # bearings: a block with a lid that is bolted on, hanging from a post
        s.box(x * 120, 0, 5, 58, 170, 94, size=90, bevel=3)
        s.box(x * 120, 0, 79, 50, 104, 50, size=60, bevel=3)
        for y in (-68, 68):
            s.box(x * 120, y, 56, 54, 34, 9, size=30, bevel=1.5)
            for u in (-14, 14):
                s.nut(x * 120 + u, y, 60, 6, 9, size=12)
        with s.at(x * 146.9, 0, 0, pitch=-90 * x):
            s.lathe(0, 0, 0, [(0, 3), (24, 3)][::-1], 20, size=40)
            s.lathe(0, 0, 0, [(40, -4), (38, 3), (24, 3)], 20, size=40)
        s.box(x * 120, 0, 306, 14, 104, 408, size=100)
        for y in (-1, 1):
            s.box(x * 120, y * 51, 306, 50, 8, 408, size=50, bevel=1)
        for z in (170, 300, 430):
            s.box(x * 120, 0, z, 44, 94, 8, size=40)
    return s


def sheave():
    """A small wheel for a rope. Turns around Y, the rope lies 90 from its middle."""
    s = Fine(lambda x, y, z: 0.4 if abs(math.hypot(x, z) - 90) < 2.5 and abs(y) < 5 else 1.0)
    with s.at(roll=90):
        s.ring([(80, -10), (98, -10), (100, -8), (100, -7), (92, -4), (90, 0), (92, 4), (100, 7), (100, 8), (98, 10), (80, 10), (77, 7), (77, -7)], 40, ALWAYS)
        for i in range(5):
            s.arm(lambda t, i=i: (mix(22, 79, t), 72 * i, 0), cast(19, 13, 9), lambda t: 6, 6, 40)
            s.arm(lambda t, i=i: (mix(22, 79, t), 72 * i, 0), lambda t: 4.5, cast(20, 13, 0), 1, 14)
        s.lathe(0, 0, 0, [(0, -30), (12, -30), (14, -28), (14, -15), (24, -15), (27, -11), (27, 11), (24, 15), (14, 15), (14, 28), (12, 30), (0, 30)], 24, size=60)
        for side in (-1, 1):
            s.nuts(5, 20, side * 14.5, 2.6, side * 3.5, 0.5, 5)
    return s


def rope_wheel():
    """For the rope of the winch: 40 thick, so its groove is deep and its rim heavy. Turns around Y."""
    s = Fine(lambda x, y, z: 0.3 if math.hypot(x, z) > 97 and abs(y) < 21 else 1.0)
    with s.at(roll=90):
        s.ring([(86, -25), (124, -31), (128, -29), (129, -25), (117, -20.4), (107, -15.2), (101.5, -8), (99.6, 0), (101.5, 8), (107, 15.2), (117, 20.4), (129, 25), (128, 29), (124, 31), (86, 25), (82, 20), (82, -20)], 48, ALWAYS)
        for i in range(6):
            s.arm(lambda t, i=i: (mix(28, 85, t), 60 * i, 0), cast(30, 20, 13), lambda t: 12, 6, ALWAYS, 1.0)
            s.arm(lambda t, i=i: (mix(28, 85, t), 60 * i, 0), lambda t: 8, cast(38, 28, 0), 1, 30)
        s.lathe(0, 0, 0, [(0, -48), (13, -48), (15, -46), (15, -27), (30, -27), (34, -22), (34, 22), (30, 27), (15, 27), (15, 46), (13, 48), (0, 48)], 28, size=ALWAYS)
        for side in (-1, 1):
            s.nuts(6, 25, side * 26.5, 3.4, side * 4.5, 0.5, 8)
            s.nuts(12, 105, side * 28.0, 2.6, side * 4, 0.5, 6)
        s.box(15, 0, 38, 6, 7, 16, size=7)          # key
    return s


def rope_roller():
    """A spool that carries a rope from below. Turns around Y."""
    s = Fine(lambda x, y, z: 0.4 if math.hypot(x, z) < 17 and abs(y) < 27 else 1.0)
    with s.at(roll=90):
        s.lathe(0, 0, 0, [(0, -46), (6, -46), (6, -34), (25, -34), (26, -33), (26, -31), (19, -25), (15, -18), (15, 18), (19, 25), (26, 31), (26, 33), (25, 34), (6, 34), (6, 46), (0, 46)], 24, size=ALWAYS)
        for side in (-1, 1):
            s.nuts(5, 17, side * 33.5, 3.4, side * 4, 0.5, 8)
    return s


def crane_wheels():
    """Two wheels with a flange, on one axle. 44 apart, turn around Y."""
    s = Fine(lambda x, y, z: 0.5 if math.hypot(x, z) > 16.5 else 1.0)
    with s.at(roll=90):
        for w in (-1, 1):
            s.ring([(12, 22 * w - 4), (17, 22 * w - 4.5), (17, 22 * w + 4.5), (12, 22 * w + 4)], 28, ALWAYS)
            s.ring([(12, 22 * w + w * 4.5 - 1.5), (20.5, 22 * w + w * 4.5 - 1.5), (20.5, 22 * w + w * 4.5 + 1.5), (12, 22 * w + w * 4.5 + 1.5)], 28, 30)
            for i in range(5):
                s.arm(lambda t, i=i, w=w: (mix(4, 13, t), 72 * i, 22 * w), cast(7, 5, 2), lambda t: 6, 1, 6)
            s.nuts(5, 14.6, 22 * w + w * 5.8, 1.5, w * 1.8, 0.5, 3)
        s.tube(0, 0, 0, 4.6, 74, 12, size=30, closed=True)
    return s


def arm_parts(s, at, high):
    """A beam from the wall to an axle, and a tie from its end up to the wall. `high`: where that one is held, 0 for none."""
    s.box((at + 8) / 2, 0, 0, at + 8, 5, 26, size=ALWAYS, bevel=0.8)
    for z in (-13.5, 13.5):
        s.box((at + 8) / 2, 0, z, at + 8, 15, 3.5, size=60, bevel=0.6)
    for z in (0, *((high,) if high else ())):       # plates on the wall
        s.box(1.8, 0, z, 3.6, 34, 62 if not z else 44, size=60, bevel=0.6)
        for y in (-12, 12):
            for q in ((-23, 23) if not z else (-15, 15)):
                with s.at(3.6, y, z + q, pitch=-90):
                    s.nut(0, 0, 0, 2.8, 3.4, size=7)
    if high:
        s.bar((at - 34, 0, 13), (2, 0, high), 9, 9, size=80, bevel=0.6)
        for x, z in ((at - 38, 18), (10, high - 6)):
            s.box(x, 0, z, 20, 3, 18, size=18)
    # The bearing: a block with a lid that is bolted on
    s.box(at, 0, -4, 44, 18, 40, size=40, bevel=1.5)
    s.box(at, 0, 22, 32, 16, 14, size=30, bevel=1.5)
    for x in (-18, 18):
        s.nut(at + x, 0, 16, 3.4, 8, size=8)
    with s.at(at, 0, 0, roll=90):
        s.lathe(0, 0, 0, [(0, -12), (15, -12), (17, -10), (17, 10), (15, 12), (0, 12)], 20, size=40)
    return s


def rope_arm(at, high):
    return arm_parts(Fine(), at, high)


def rope_end():
    """Two ropes of 8 cm end in it, 20 apart along X. Origin at the beam it is bolted to, it hangs down 44."""
    s = Fine()
    s.box(0, 0, -1.6, 62, 46, 3.2, size=60, bevel=0.6)
    for x in (-25, 25):
        for y in (-17, 17):
            s.nut(x, y, -3.0, 3.0, -4, size=8)
    for x in (-10, 10):
        for y in (-7, 7):
            s.box(x, y, -10, 9, 2.4, 17, size=20, bevel=0.4)
        s.tube(x, 0, -12, 2.6, 21, 10, roll=90, size=12, closed=True)
        s.lathe(x, 0, 0, [(0, -46), (8.6, -46), (9.4, -44), (11.5, -26), (10, -22), (4.5, -20), (4.5, -8), (0, -8)], 14, size=30)
        for z in (-54, -66):                        # clamps on the rope
            s.lathe(x, 0, 0, [(7.6, z - 3), (9.6, z - 3), (9.6, z + 3), (7.6, z + 3)], 12, size=14)
            s.nut(x, 9, z, 1.6, 0.1, size=3)
            s.box(x, 10, z, 7, 4, 5, size=7, bevel=0.4)
    return s


def stair_landing():
    """One plate between two flights of the round stairs in `wheel`, from their feet to the wall: its inner side straight, its outer one round. Origin in the middle between the flights, on top, +X towards
    the wall. The numbers are those of place_wheel.py."""
    middle, wall, rest = 2780.0, 2996.0, 5.5
    turn = math.radians(rest / 2 + math.degrees(math.asin(400 / 2780)))         # from here to the direction of the first step
    half = math.radians(rest / 2)

    def edge(side, back, inner, outer):
        """The line along a foot of the stairs: its inner end, and where it meets a circle of `outer`."""
        x, y = middle * math.cos(half) - middle, side * (middle * math.sin(half) + back)
        c, s = math.cos(turn), side * math.sin(turn)
        k = 0.0
        while math.hypot(middle + x + c * k, y + s * k) < outer:
            k += 0.5
        return (x - c * inner, y - s * inner), (x + c * k, y + s * k)

    def outline(back, inner, outer, n=8):
        (a, b), (c, e) = edge(-1, back, inner, outer), edge(1, back, inner, outer)
        first, last = math.atan2(b[1], middle + b[0]), math.atan2(e[1], middle + e[0])
        around = [(outer * math.cos(first + (last - first) * i / n) - middle, outer * math.sin(first + (last - first) * i / n)) for i in range(n + 1)]
        return [a, *around, c]
    s, hull = Fine(), round_lib.Hull()
    up = lambda z0, z1: Line((0, 0, z0), (0, 0, z1), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)).stations()
    s.loft(up(-22, 0), outline(2, 162, wall), 1.5, size=ALWAYS)
    s.loft(up(-31, -21.4), outline(-6, 150, wall - 14), 1.2, size=60)
    hull.prism(outline(2, 162, wall, 3), -31, 0)          # coarser, the engine takes only few triangles in one body
    return s, hull


def rope_boom(wall):
    """Where the wheel stands across the wall: its axle goes on into the wall, on two bearings on a girder. The wheel hangs over at the end."""
    s = Fine()
    s.tube(0, (44 + wall) / 2, 0, 13, wall - 44, 20, roll=90, size=ALWAYS)
    s.box(0, (52 + wall) / 2, -47, 6, wall - 52, 46, size=ALWAYS)
    for z in (-72, -22):
        s.box(0, (52 + wall) / 2, z, 34, wall - 52, 5, size=ALWAYS, bevel=0.8)
    for y in range(100, int(wall) - 20, 70):        # stiffeners
        s.box(0, y, -47, 30, 3, 46, size=20)
    for y in (84, wall - 78):
        s.box(0, y, -4, 48, 26, 32, size=40, bevel=1.5)
        s.box(0, y, 18, 36, 22, 16, size=30, bevel=1.5)
        for x in (-20, 20):
            s.nut(x, y, 12, 3.6, 9, size=8)
    for y, r in ((58, 19), (120, 17), (wall - 40, 17)):     # collars with a key each, by which one sees it turn if it does
        s.tube(0, y, 0, r, 9, 20, roll=90, size=30, closed=True, bevel=0.8)
    s.bar((0, 130, -74), (0, wall, -250), 20, 20, size=ALWAYS, bevel=1.0)
    s.box(0, wall - 3, -40, 92, 6, 130, size=100, bevel=0.8)
    s.box(0, wall - 3, -250, 60, 6, 70, size=60, bevel=0.8)
    for x in (-36, 36):
        for z in (-92, -40, 12):
            with s.at(x, wall - 6, z, roll=90):
                s.nut(0, 0, 0, 4.2, 5, size=9)
    return s


def wheel_pinion():
    """Its teeth stay inside of the steps they were made of before, so they still pass the pins."""
    s = Fine(greased(134, 224, 0.3))
    s.lathe(0, 0, 0, [(26, -96), (118, -96), (126, -90), (134, -88), (134, 88), (126, 90), (118, 96), (52, 96), (48, 108), (26, 108)], 32, size=120)
    for i in range(8):
        s.tooth([(116, 52), (140, 51), (160, 46.5), (176, 41), (192, 33), (198, 27.5), (212, 23), (224, 16)], -88, 88, 45 * i, 80, 4)
    s.nuts(8, 84, 95.5, 8, 9, 0.5, 16)
    s.nuts(8, 84, -95.5, 8, -9, 0.5, 16)
    for z, r in ((124, 46), (420, 34), (560, 58)):          # collars with keys, so that one sees the shaft turn
        s.tube(0, 0, z, r, 24, 24, size=40, closed=True, bevel=1.5)
        for side in (-1, 1):
            s.box(side * (r + 2.5), 0, z, 13, 18, 18, size=13, bevel=1)
    for i in range(6):                                      # the last one is a coupling
        a = math.tau * (i + 0.5) / 6
        s.tube(46 * math.cos(a), 46 * math.sin(a), 560, 4.5, 38, 6, size=9, closed=True)
    return s.tube(0, 0, 260, 21, 780, 20, size=60, closed=True)


# --- The coat ---------------------------------------------------------------------------------------------------------

# Height, half its width, half its depth, distance of its middle from the wall, how deep the folds are
COAT = ((0.4, 5.4, 3.7, 5.2, 0.0), (-2.4, 6.6, 4.4, 5.9, 0.02), (-5.5, 9.8, 5.1, 6.7, 0.05), (-9.0, 14.8, 5.8, 7.3, 0.10), (-13.0, 18.8, 6.4, 7.8, 0.15), (-18, 20.8, 6.9, 8.2, 0.18), (-25, 21.0, 7.1, 8.5, 0.19), (-34, 20.6, 7.2, 8.7, 0.20),
        (-44, 20.2, 7.2, 8.8, 0.23), (-55, 20.8, 7.4, 9.0, 0.27), (-67, 21.8, 7.6, 9.4, 0.31), (-80, 23.0, 7.8, 9.8, 0.35), (-93, 24.0, 8.0, 10.2, 0.38), (-106, 24.8, 8.2, 10.6, 0.40))


def coat():
    """A work coat on its loop: the shoulders sink, folds run from the loop over chest and shoulders and hang down from there. Its left front lies over the right one."""
    s = Fine()

    def at_height(z):
        z = min(max(z, COAT[-1][0]), COAT[0][0])
        for a, b in zip(COAT, COAT[1:]):
            if z >= b[0]:
                t = (a[0] - z) / (a[0] - b[0])
                return [mix(p, q, t) for p, q in zip(a[1:], b[1:])]

    def body(t, z, out=0.0):
        """`t`: angle from the front edge towards +Y, 0 to tau."""
        wide, deep, middle, folds = at_height(z)
        front = max(math.cos(t), 0.0) ** 0.5
        side = abs(math.sin(t))
        # Folds have round backs and narrow valleys. Further up they lean towards the loop
        lean = 1.5 * math.sin(t) * math.exp(z / 34)
        hang = 1.3 * abs(math.sin(3.5 * t + 0.35 * math.sin(2 * t + 1) + 0.9 + lean + 0.005 * z)) ** 0.75 - 0.85 + 0.3 * math.sin(5 * t + 1.9 - 0.012 * z)
        drag = 0.09 * math.sin(4.0 * t + 0.21 * z + 0.6) * math.exp(-((z + 26) / 15) ** 2) + 0.05 * math.sin(6 * t - 0.16 * z) * math.exp(-((z + 58) / 14) ** 2)
        k = 1 + 1.45 * (folds * hang + drag) * (0.25 + 0.75 * front) * (1 - 0.35 * side)
        over = (1.1 - 0.012 * z) * max(0.0, 1 - t / 1.1) * smooth((-z - 20) / 12)     # the front that lies on top, below the lapels
        # The body is flatter than an oval, and its corners are rounder
        x = middle + deep * k * math.copysign(abs(math.cos(t)) ** 0.8, math.cos(t)) + over + out
        y = wide * (1 + 0.35 * (k - 1)) * math.copysign(side ** 0.9, math.sin(t)) + (-2.6 + 0.02 * z) * max(0.0, 1 - min(t, math.tau - t) / 0.9) ** 2
        return max(x, 0.7 + 0.25 * front), y, z + (0.9 * math.sin(3 * t + 1) - 0.8 * max(0.0, 1 - t / 0.5) if z < -100 else 0.0)

    count = 40
    turns = [0.0, 0.03, *(math.tau * i / count for i in range(1, count)), math.tau - 0.02]
    heights = [0.4, -2.4, -5.5, -9, -13, -18, -25, -34, -45, -57, -70, -84, -96, -106]
    rings = [[body(t, z) for t in turns] for z in heights]
    neck = rings[0]                                     # one looks a bit into it
    rings = [[(mix(p[0], 5.2, k), p[1] * (1 - k), z) for p in neck] for z, k in ((-5.0, 0.16), (0.2, 0.08))] + rings
    inside = [[mix(p[0], 10.7, 0.07) if p[0] > 1.2 else p[0] + 0.4, p[1] * 0.96, p[2] + dz] for dz in (0.0,) for p in rings[-1]]
    rings += [[tuple(p) for p in inside], [(mix(p[0], 10.7, 0.12) + (0.5 if p[0] < 1.6 else 0.0), p[1] * 0.93, p[2] + 9) for p in rings[-1]]]
    skin(s, rings)

    # Collar: stands up around the neck, folds over and falls on the shoulders, with two points in front
    def collar(u, v):
        a = mix(0.42, math.tau - 0.42, u)               # as `t` of body(), pi is at the back
        front = smooth((abs(a - math.pi) - 1.3) / 1.2)
        top = mix(2.6, 0.9, front)
        if v < 0.4:                                     # the part that stands, inside
            x, y, _ = body(a, 0.0)
            k = mix(0.90, 0.98, v / 0.4)
            return mix(5.2, x, k), y * k, mix(-1.5, top, smooth(v / 0.4))
        f = (v - 0.4) / 0.6
        z = mix(top, mix(-4.6, -9.6, front ** 2), f)
        x, y, _ = body(a, min(z, 0.4))
        out = 0.5 + 1.1 * math.sin(math.pi * min(1.0, f * 1.15)) + 0.4 * f
        return max(x + out * math.cos(a), 0.7 + 0.3 * f), y + out * math.sin(a), z
    cloth(s, 16, 5, collar, (6.1, 0, 0), 0.45)

    for side in (-1, 1):
        def lapel(u, v, side=side):                     # turned back from the front edge, narrow at the bottom
            z = -6.5 - 23 * v
            t = 0.05 + u * (0.07 + 0.56 * (1 - v) ** 0.8)
            x, y, z = body(t if side > 0 else math.tau - t, z - 1.6 * u * (1 - v))
            return x + 0.7 + 1.2 * math.sin(math.pi * u) * (1 - 0.6 * v), y, z
        cloth(s, 4, 4, lapel, (0, 0, -20), 0.4)

        def pocket(u, v, side=side):                    # a bag of cloth with a flap over it
            t = mix(0.50, 1.02, u)
            x, y, z = body(t if side > 0 else math.tau - t, -60.5 - 16 * v)
            return x + 0.55 + 0.7 * math.sin(math.pi * u) * math.sin(math.pi * min(1.0, 0.15 + 0.85 * v)), y, z - 0.6 * math.sin(math.pi * u) * v

        def flap(u, v, side=side):
            t = mix(0.47, 1.05, u)
            x, y, z = body(t if side > 0 else math.tau - t, -58.5 - 5.2 * v)
            return x + 0.9 + 1.0 * v * (0.7 + 0.3 * math.sin(5 * u + side)), y, z - 0.9 * math.sin(math.pi * u) * v
        cloth(s, 5, 4, pocket, (0, 0, -68), 0.5)
        cloth(s, 5, 2, flap, (0, 0, -61), 0.4)
        sleeve(s, side)

    for z in (-33, -46, -59, -72):                      # buttons on the front that lies on top
        x, y, z = body(0.16, z)
        s.tube(x + 0.25, y, z, 1.15, 0.7, 10, pitch=90, size=2, closed=True)
    return s.path([(3.4, -1.3, -0.6), (3.4, -1.1, 2.4), (3.4, -0.5, 3.0), (3.4, 0.5, 3.0), (3.4, 1.1, 2.4), (3.4, 1.3, -0.6)], 0.28, 6, size=1)


def sleeve(s, side):
    """Hangs from the shoulder, a little bent. The cloth is pushed together at the elbow and above the cuff."""
    knots = [(7.8, 12.0, -14.2), (8.0, 16.8, -15.2), (8.4, 20.6, -20.0), (9.0, 23.0, -28), (9.6, 24.5, -36), (10.4, 25.2, -44), (11.5, 25.7, -52), (12.4, 26.0, -60), (12.9, 26.1, -66), (13.1, 26.1, -70.5)]
    line = [(x, side * y, z) for x, y, z in round_lib.smooth_path(knots, 2)]
    n, last = 12, len(line) - 1
    rings = []
    for i, p in enumerate(line):
        t = i / last
        along = unit(sub(line[min(i + 1, last)], line[max(i - 1, 0)]))
        u = unit(cross((0.0, 1.0, 0.0), along))
        v = unit(cross(along, u))
        size = mix(6.3, 4.7, smooth(t * 1.2)) * mix(0.62, 1.0, smooth(t / 0.16))
        ring = []
        for j in range(n):
            a = math.tau * j / n
            crease = 0.22 * math.exp(-((t - 0.55) / 0.15) ** 2) + 0.12 * math.exp(-((t - 0.88) / 0.08) ** 2) + 0.10 * math.exp(-((t - 0.16) / 0.1) ** 2)
            k = 1 + crease * (1.6 * abs(math.sin(15 * t + 1.3 * math.sin(a + side) + 0.4)) ** 0.7 - 1.0) + 0.07 * math.sin(3 * a + 5 * t + side)
            ring.append(moved(p, (u, 0.88 * size * k * math.cos(a)), (v, size * k * math.sin(a))))
        rings.append(ring)

    def level(z, wide):
        x, y, _ = line[-1]
        return [(x + 0.88 * wide * math.cos(a), y + side * 0.0 + wide * math.sin(a), z) for a in (math.tau * j / n for j in range(n))]
    # The rings of the end have to begin at the same place as those of the arm
    first = max(range(n), key=lambda j: dot(sub(rings[-1][0], line[-1]), sub(level(0, 1)[j], (line[-1][0], line[-1][1], 0))))
    way = 1 if dot(sub(rings[-1][n // 4], line[-1]), sub(level(0, 1)[(first + n // 4) % n], (line[-1][0], line[-1][1], 0))) > 0 else -1
    for z, wide in ((-71.2, 4.6), (-71.0, 4.1), (-66, 3.8)):                 # its hem, and the inside
        ring = level(z, wide)
        rings.append([ring[(first + way * j) % n] for j in range(n)])
    skin(s, rings, 9)
    band = [[ring[(first + way * j) % n] for j in range(n)] for ring in (level(-64.6, 4.7), level(-64.9, 5.25), level(-70.6, 5.15), level(-71.0, 4.6))]
    skin(s, band, 5, False)                                                       # cuff
    s.tube(line[-1][0] + 4.7, line[-1][1], -67.8, 0.8, 0.6, 10, pitch=90, size=1.6, closed=True)


def skin(s, rings, size=ALWAYS, lids=True):
    """A soft surface through rings of points, as skin() in build_kit_things.py. The rings may turn back into the shape. `lids`: closes both ends."""
    def build(out, error):
        around, along = (1, 1) if error < 0.25 else (2, 1) if error < 0.6 else (3, 2)
        used = rings[::along] + ([rings[-1]] if (len(rings) - 1) % along else [])
        used = [ring[::around] for ring in used]
        n, m = len(used[0]), len(used) - 1
        vertices, normals, triangles = [], [], []
        for i, ring in enumerate(used):
            for j, p in enumerate(ring):
                normals.append(unit(cross(sub(ring[(j + 1) % n], ring[j - 1]), sub(used[min(i + 1, m)][j], used[max(i - 1, 0)][j]))))
                vertices.append(p)
                if i:
                    a, b = (i - 1) * n + j, (i - 1) * n + (j + 1) % n
                    triangles += [(a, b, b + n), (a, b + n, a + n)]
        half = (m + 1) // 2 if m > 3 else 1             # the first and last rings may be an inside
        middle = tuple(sum(p[k] for p in used[half]) / n for k in range(3))
        if sum(dot(normals[half * n + j], sub(used[half][j], middle)) for j in range(n)) < 0:
            normals = [tuple(-v for v in d) for d in normals]
        out.add(vertices, normals, triangles)
        for ring, other in ((used[0], used[1]), (used[-1], used[-2])) if lids else ():
            center = tuple(sum(p[k] for p in ring) / n for k in range(3))
            up = unit(cross(sub(ring[n // 3], ring[0]), sub(ring[2 * n // 3], ring[0])))
            if (up[2] < 0) == (other is used[1]):       # the first ring is above the last one, also where they are the bottoms of holes
                up = tuple(-v for v in up)
            out.add([center, *ring], [up] * (n + 1), [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)])
    return s.part(size, build)


def cloth(s, columns, rows, point, middle, thick):
    """A piece of cloth with a back and edges. `middle`: it looks away from the vertical line through that point, of a flat piece out of the wall if x is 0."""
    x, y, _ = middle
    p = point(0.5, 0.6)
    return s.sheet(columns, rows, point, size=6, thick=thick, up=(1.0, 0.0, 0.0) if not x else unit((p[0] - x, p[1] - y, 0.35)))


# --- Build ------------------------------------------------------------------------------------------------------------

metal, red = existing('M_Metal'), existing('M_Door')
meshes = {}


def add(name, shape, mat, collision=None, **more):
    meshes[name] = static_mesh(name, shape, mat, collision, **more)


# `lod_scale` 1: placed one by one, see static_mesh()
add('SM_Cable', rope(), wire_material('M_Cable_Wire', 6.0, 1000.0), lod_scale=1.0)
add('SM_Pipe', pipe(), metal, Shape().box(0, 0, 500, 120, 120, 1000))
add('SM_Coat', coat(), existing('M_Cloth_Worn'), lod_scale=1.0)
add('SM_Shaft_Gear', shaft_gear(), metal, lod_scale=1.0)
add('SM_Loft_Wheel', loft_wheel(), existing('M_Loft_Wheel'), lod_scale=1.0)
add('SM_Crane_Gears', crane_gears(), red, thin=8.0)
add('SM_Crane_Drum_Rims', drum_rims(), red, thin=8.0)
add('SM_Crane_Sheave', sheave(), red)
add('SM_Weight_Wheel', weight_wheel(), metal)
add('SM_Wheel_Pinion', wheel_pinion(), metal, lod_scale=1.0)
add('SM_Rope_Wheel', rope_wheel(), red, lod_scale=1.0)
add('SM_Rope_Roller', rope_roller(), red, lod_scale=1.0)
add('SM_Crane_Wheels', crane_wheels(), red, lod_scale=1.0)
for name, at, high in (('', 140, 112), ('_Short', 45, 0), ('_Long', 209, 150)):
    add(f'SM_Rope_Arm{name}', rope_arm(at, high), metal, lod_scale=1.0)
add('SM_Rope_Boom', rope_boom(324), metal, lod_scale=1.0)
add('SM_Rope_End', rope_end(), metal)
shape, bodies = stair_landing()
add('SM_Stair_Landing', shape, existing('M_Concrete'), bodies)

run = running_material('M_Rope_Run')
SOUTH, TOP_BOX = -6700.0, 5800.0 - 170.0            # of `weights`: the wall to the next hall, and the box below its ceiling
ways = {f'SM_Rope_Winch_{i}': Running(rope_lib.winch()[0], i) for i in range(6)}
ways |= {'SM_Rope_Rise_0': Running(rope_lib.rise(0)), 'SM_Rope_Rise_1': Running(rope_lib.rise(1)), 'SM_Rope_Ring_A': Running(rope_lib.ring(True)), 'SM_Rope_Ring_B': Running(rope_lib.ring(False))}
ways |= {'SM_Crane_Drum_Rope': Running(rope_lib.drum()), 'SM_Rope_Loft': Running(rope_lib.loft()), 'SM_Rope_Weights': Running(rope_lib.weights(SOUTH - 100, TOP_BOX))}
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
for name, shape in ways.items():
    add(name, shape, run, lod_scale=1.0)
    for lod in range(meshes[name].get_num_lods()):  # hundreds of radii along, with strands of a tenth of one
        settings = sms.get_lod_build_settings(meshes[name], lod)
        settings.set_editor_property('use_full_precision_u_vs', True)
        sms.set_lod_build_settings(meshes[name], lod, settings)
    lib.save_loaded_asset(meshes[name])

RESULT = report(meshes)
