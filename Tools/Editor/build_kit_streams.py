"""Streams of air in the largest halls: particles that fly along a long bent way, wide soft puffs, fine threads and a few motes. Only to look at, nothing touches them and they touch nothing.

    SM_Stream_Rise   winds upwards around the Z axis, one and a half times. 30 high, around a circle with a radius of 4 to 5.6
    SM_Stream_Way    goes through four points, custom primitive data 12 to 26 (x, y, z and one that is not used). Its bounds need a factor
    SM_Stream_Sand   sand and dust that pour down out of a hopper, 59 m, and blow apart over the heap at its foot. In cm, not in radii

All sizes are in radii of the stream: scale them evenly by the radius that is wanted, in meters. See Place.stream()
Like the particles of build_effects.py they need no CPU: every one is a strip of a static mesh, and the vertex shader moves it.
Custom primitive data: brightness, a number that makes it different, speed in radii per second, how much it wobbles; its color and its radius in cm; how far along its way it is there, 0 to 1, and for Way its length in radii.
"""
import math
import random
import re

import unreal
from kit_lib import append_buffers, custom, lib, mel, new_material, report, static_mesh

# Where the middle of the stream is, in radii, for T from 0 to 1. The same in HLSL and in Python, which only needs it for length and bounds
WAYS = {
    'Rise': ('float3((4.0 + 1.6 * sin(3.14159 * T)) * float2(cos(9.42478 * T), sin(9.42478 * T)), 30.0 * T)',
             lambda t: ((4.0 + 1.6 * math.sin(math.pi * t)) * math.cos(3 * math.pi * t), (4.0 + 1.6 * math.sin(math.pi * t)) * math.sin(3 * math.pi * t), 30.0 * t)),
    # Through four points, which the placed one tells, as well as its length
    'Way': ('(-4.5 * (T - 0.33333) * (T - 0.66667) * (T - 1.0) * A + 13.5 * T * (T - 0.66667) * (T - 1.0) * B - 13.5 * T * (T - 0.33333) * (T - 1.0) * C + 4.5 * T * (T - 0.33333) * (T - 0.66667) * D)', None),
}
PUFFS, THREADS = 0.30, 0.78             # up to these shares of the particles, the rest are motes
SAND = 5900.0                           # how far it falls

# What all of them begin and end with: Offset is where a point of a strip goes, Way in which direction the strip lies there, Half how wide it is
BEGIN = '''
#define PLACE(P) ((P.x - Rest.x) * X + (P.y - Rest.y) * Y + (P.z - Rest.z) * Z)
'''
END = '''
const float3 Look = World + Offset - ResolvedView.TranslatedWorldCameraOrigin;
const float Dist = max(length(Look), 1.0);
const float3 Across = cross(Way.x * X + Way.y * Y + Way.z * Z, Look);
const float Drawn = max(Half, 0.0010 * Dist);              // never thinner than about a pixel in the headset, dimmer instead
Fade *= Half / Drawn * saturate((Dist - 1.3 * Size) / (2.5 * Size)) * exp(-Dist / 60000.0);                    // nobody gets into it, and far away the mist takes it
if (Fade < 0.0005) return Offset;
return Offset + normalize(Across + 0.0001) * Corner.x * Drawn;
'''

FLY = '''
#define WAY(T) (PATH)
const float Kind_ = R2.y;
const bool Puff = Kind_ < PUFFS, Thread = !Puff && Kind_ < THREADS;
const float Speed = Kind.z * (0.72 + 0.56 * R2.x) / LENGTH;
const float Reach = (Puff ? 2.2 + 1.8 * frac(7.3 * R2.x) : Thread ? 1.0 + 2.6 * frac(7.3 * R2.x) : 0.10) / LENGTH;        // half of its length
const float T = (frac(R1.x + Kind.y + Speed * Time)) * (1.0 + 2.0 * Reach) - Reach + Corner.y * Reach;
const float S = T * LENGTH;
// Around the middle they wind like the threads of a rope, and none of them keeps its distance
const float Turn = 6.28319 * R1.y + 0.085 * S + 0.7 * sin(0.21 * S - 0.31 * Time + 40.0 * R2.x);
const float Out = (Puff ? 0.75 * sqrt(R2.x) : 0.20 + 0.75 * sqrt(frac(17.3 * R1.y + 5.1 * R2.x))) * (1.0 + 0.26 * sin(0.55 * S - 0.5 * Kind.z * Time + 9.0 * Kind.y)) + 0.16 * sin(0.42 * S + 0.53 * Time + 23.0 * R1.y);
const float3 Way = normalize(WAY(T + 0.004) - WAY(T - 0.004));
const float3 Side = normalize(cross(Way, float3(0.31, 0.90, 0.31))), Up = cross(Way, Side);
// The whole stream wobbles, slowly and never the same
const float2 Slow = Time * float2(0.23, 0.17) + 40.0 * Kind.y;
const float3 Wobble = float3(sin(0.23 * S - 2.1 * Slow.x) + 0.45 * sin(0.61 * S - 3.7 * Slow.y), sin(0.19 * S - 2.3 * Slow.y + 1.7) + 0.45 * sin(0.53 * S - 3.1 * Slow.x + 1.0), 0.7 * sin(0.16 * S - 1.7 * Slow.x + 4.0));
const float3 P = WAY(T) + Out * (cos(Turn) * Side + sin(Turn) * Up) + Sway * 0.75 * Wobble;
const float3 Offset = PLACE((100.0 * P));
const float Half = Size * (Puff ? 0.28 + 0.40 * R1.y : Thread ? 0.03 + 0.11 * R1.y * R1.y : 0.010 + 0.012 * R2.x);
Fade = (Puff ? 0.30 : Thread ? 0.13 : 0.8) * LENGTH / 45.0;
Fade *= smoothstep(0.0, 0.24, T) * smoothstep(1.0, 0.70, T) * smoothstep(0.0, 0.12, Shown * 1.12 - T);
Fade *= 0.55 + 0.45 * sin(0.37 * S - 0.33 * Kind.z * Time + 15.0 * Kind.y);             // it comes in swells
'''
# Threads of sand that fall faster and faster, dust around them that hangs behind and sways, and at the foot clouds that roll away from the heap
POUR = '''
const bool Dust = R2.y < 0.20, Cloud = R2.y > 0.90;
const float Pace = Time * Kind.z;
const float Around = 6.28319 * R1.y;
float3 P = 0.0, Way = float3(0.0, 0.0, 1.0);
float Half = 0.0;
if (Cloud)
{
    const float A = frac(R1.x + 0.11 * Pace * (0.7 + 0.6 * R2.x));
    const float Far = 90.0 + 980.0 * pow(A, 0.7) * (0.5 + 0.6 * R2.x);
    Half = (110.0 + 300.0 * A) * (0.6 + 0.8 * R1.y);
    P = float3(float2(cos(Around + 0.6 * A), sin(Around + 0.6 * A)) * Far, 0.75 * Half * Corner.y - LONG + 210.0 * (1.0 - A) + 260.0 * sin(2.4 * A) * R2.x * R2.x + 50.0);
    Fade = 0.10 * smoothstep(0.0, 0.18, A) * (1.0 - A) * (1.0 - A);
}
else
{
    const float Reach = Dust ? 0.030 + 0.045 * R1.y : 0.010 + 0.022 * R2.x;
    const float T = frac(R1.x + (Dust ? 0.13 : 0.31) * Pace * (0.8 + 0.4 * R2.x)) * (1.0 + 2.0 * Reach) - Reach + Corner.y * Reach;
    const float Low = saturate(Dust ? T : T * (0.30 + 0.70 * T));           // sand gets faster, dust doesn't
    const float Wide = 58.0 + 150.0 * Low + 90.0 * Low * Low;
    const float Out = Wide * (Dust ? 0.55 + 0.9 * R2.x : 0.95 * sqrt(frac(17.3 * R1.y + 5.1 * R2.x))) * (1.0 + 0.20 * sin(11.0 * Low - 2.1 * Pace + 2.0 * Around));
    const float Turn = Around + (Dust ? 1.4 : 0.35) * sin(3.0 * Low - 0.5 * Pace + 30.0 * R2.x);
    float2 Bent = Sway * 95.0 * Low * sqrt(Low) * float2(sin(4.3 * Low - 0.71 * Pace) + 0.4 * sin(11.0 * Low - 1.9 * Pace), sin(3.7 * Low - 0.53 * Pace + 2.0));
    Bent += (Dust ? 70.0 : 16.0) * Low * float2(sin(13.0 * Low - 1.3 * Pace + 41.0 * R2.x), sin(11.0 * Low - 1.1 * Pace + 57.0 * R2.x));            // and every thread on its own
    P = float3(float2(cos(Turn), sin(Turn)) * Out + Bent, -LONG * Low);
    Half = Dust ? (45.0 + 230.0 * Low) * (0.5 + R1.y) : 3.0 + 15.0 * R1.y * R1.y + 9.0 * Low;
    // It comes in gushes, which one can follow down with the eyes
    const float Gush = 0.60 + 0.40 * sin(9.0 * T - 1.95 * Pace + 0.8 * sin(Around));
    Fade = (Dust ? 0.17 : 0.62) * Gush * saturate(25.0 * T) * smoothstep(1.0, 0.93, T) * lerp(1.0, 0.34, Low);
}
// The lamps are up there, the foot lies in the dark
Fade *= 0.12 + 0.88 * exp(-2.2 * saturate(-P.z / LONG));
const float3 Offset = PLACE(P);
'''
LOOK = '''
const float2 R = saturate(1.0 - Corner * Corner);
// Air has no edge: every strip is torn into streaks along its way, and no two are the same
const float2 At = float2(0.17 * Corner.x, 0.085 * Corner.y);
const float n = 0.6 * Texture2DSample(Clouds, CloudsSampler, At + 7.0 * R1).r + 0.4 * Texture2DSample(Clouds, CloudsSampler, float2(2.7, 1.9) * At + 11.0 * R1.yx).g;
return Color * Power * Fade * R.x * R.x * R.y * smoothstep(0.30, 0.72, n) * saturate((SceneZ - PixZ) / (0.5 * Size));                // it ends softly at walls
'''


def way_length(way, steps=200):
    return sum(math.dist(way(i / steps), way((i + 1) / steps)) for i in range(steps))


def stream_material(name, code):
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=True,
                             use_translucency_vertex_fog=False, translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF)
    kinds = unreal.CustomMaterialOutputType

    def told(parameter, first, y):
        return node(unreal.MaterialExpressionVectorParameter, -1200, y, parameter_name=parameter, default_value=unreal.LinearColor(0, 0, 0, 0), use_custom_primitive_data=True, primitive_data_index=first)

    def uv(index, y):
        return node(unreal.MaterialExpressionTextureCoordinate, -1200, y, coordinate_index=index), ''

    def axis(x, y, z, at):
        turn = node(unreal.MaterialExpressionTransform, -1000, at, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                    transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        mel.connect_material_expressions(node(unreal.MaterialExpressionConstant3Vector, -1200, at, constant=unreal.LinearColor(x, y, z, 0)), '', turn, '')
        return turn, ''

    kind, color, shown = told('Kind', 0, 900), told('Color', 4, 1000), told('Shown', 8, 1100)
    fade = unreal.CustomOutput()
    fade.set_editor_property('output_name', 'Fade')
    fade.set_editor_property('output_type', kinds.CMOT_FLOAT1)
    moved = custom(node, BEGIN + code + END, kinds.CMOT_FLOAT3, [fade], Rest=(node(unreal.MaterialExpressionLocalPosition, -1200, 0), ''),
                   World=(node(unreal.MaterialExpressionWorldPosition, -1200, 150, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS), ''),
                   Corner=uv(0, 300), R1=uv(1, 380), R2=uv(2, 460), X=axis(1, 0, 0, 550), Y=axis(0, 1, 0, 650), Z=axis(0, 0, 1, 750),
                   Kind=(kind, ''), Sway=(kind, 'A'), Size=(color, 'A'), Shown=(shown, 'R'), Long=(shown, 'G'), A=(told('A', 12, 1900), ''), B=(told('B', 16, 1950), ''), C=(told('C', 20, 2000), ''), D=(told('D', 24, 2050), ''),
                   Time=(node(unreal.MaterialExpressionTime, -1200, 1300), ''))
    passed = node(unreal.MaterialExpressionVertexInterpolator, 0, 1500)
    mel.connect_material_expressions(moved, 'Fade', passed, '')
    look = custom(node, LOOK, kinds.CMOT_FLOAT3, Corner=uv(0, 1500), R1=uv(1, 1550),
                  Clouds=(node(unreal.MaterialExpressionTextureObject, -1200, 1900, texture=lib.load_asset('/Game/Stratum/Textures/T_Noise'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''), Fade=(passed, ''), Color=(color, ''), Size=(color, 'A'), Power=(kind, 'R'),
                  SceneZ=(node(unreal.MaterialExpressionSceneDepth, -1200, 1700), ''), PixZ=(node(unreal.MaterialExpressionPixelDepth, -1200, 1800), ''))
    for source, to in ((moved, unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET), (look, unreal.MaterialProperty.MP_EMISSIVE_COLOR)):
        if not mel.connect_material_property(source, '', to):
            raise RuntimeError(f'{name}: {to} was not connected')
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:900])
    return mat


class Particles:
    """`count` strips with `steps` pieces each. At rest they lie along the way, so the bounds are right: `off` cm more than the way itself on every side."""

    def __init__(self, way, count=620, steps=8, off=260.0):
        self.way, self.count, self.steps, self.off = way, count, steps, off

    def mesh(self, error=0.0, meters=False):
        r = random.Random(17)
        vertices, normals, triangles, corner, r1, r2 = [], [], [], [], [], []
        for i in range(self.count):
            t, a, b = i / (self.count - 1), (r.random(), r.random()), (r.random(), (i * 0.6180339) % 1.0)
            steps = 1 if b[1] > 0.9 else self.steps
            middle = [100.0 * c for c in self.way(t)]
            off = self.off if i % 2 else -self.off
            first = len(vertices)
            for k in range(steps + 1):
                for side in (-1, 1):
                    vertices.append((middle[0] + off + 5 * side, middle[1] + off, middle[2] + off + 10.0 * k / steps))
                    normals.append((0.0, -1.0, 0.0))
                    corner.append((float(side), 2.0 * k / steps - 1.0))
                    r1.append(a)
                    r2.append(b)
                if k:
                    n = first + 2 * k
                    triangles += [(n - 2, n - 1, n + 1), (n - 2, n + 1, n)]
        m = unreal.new_object(unreal.DynamicMesh)
        append_buffers(m, vertices, normals, triangles, corner, r1, r2)
        return m

    def separate(self):
        return []


sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
meshes, lengths = {}, {}
made = {}
for name, (path, way) in WAYS.items():
    if way:
        lengths[name] = way_length(way)
    made[name] = Particles(way or (lambda t: (0.0, 0.0, 0.0))), FLY.replace('PATH', re.sub(r'\bT\b', '(T)', path)).replace('LENGTH', f'{lengths[name]:.3f}' if way else 'Long').replace('PUFFS', str(PUFFS)).replace('THREADS', str(THREADS))
made['Sand'] = Particles(lambda t: (0.0, 0.0, -SAND / 100.0 * t), 760, 6, 900.0), POUR.replace('LONG', f'{SAND:.1f}')
for name, (shape, code) in made.items():
    mesh = static_mesh(f'SM_Stream_{name}', shape, stream_material(f'M_Stream_{name}', code), lods=False)
    # Not part of the distance map that darkens edges, and no lightmap UVs that could overwrite the random numbers
    settings = sms.get_lod_build_settings(mesh, 0)
    settings.set_editor_property('distance_field_resolution_scale', 0.0)
    settings.set_editor_property('bGenerateLightmapUVs', False)
    sms.set_lod_build_settings(mesh, 0, settings)
    lib.save_loaded_asset(mesh)
    if sms.get_num_uv_channels(mesh, 0) < 3:
        raise RuntimeError(f'SM_Stream_{name} lost its random numbers')
    meshes[f'SM_Stream_{name}'] = mesh
RESULT = {**report(meshes), 'lengths in radii': {k: round(v, 1) for k, v in lengths.items()}}
