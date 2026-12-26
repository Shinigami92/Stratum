"""Builds the particle effects in /Game/Stratum/Greybox: one mesh of small quads per effect, moved by its material. Units are cm.

One draw call each, no Niagara. The mesh only holds the bounds and random numbers, the vertex shader places every quad.
Quads turn towards the camera, stay at least about one pixel wide and fade out closer than 60 cm to the eyes.
Safe to run again. Run build_textures.py first (T_Noise).

    SM_Dust     slow motes in a box of 6 x 6 x 4 m around the origin, brightest in the middle, so put a lamp there
    SM_Drops    drops falling through 3 x 3 x 60 m, origin at the top
    SM_Steam    puffs rising 3 m, origin at the vent
    SM_Jet      one burst along +X from the origin, about 4 m, whenever AStratumSteamJet says so
    SM_Sparks   bursts every few seconds from the origin towards +X, falling about 4 m
    SM_Air      the dust in the air around the player. AStratumAtmosphere moves it along, how it looks in a place is in strata.AIR. The only one that is lit by lamps

-OnlyEffects=<part of the name> builds only those.
Custom primitive data 0 to 2: wind in cm/s along the axes of the actor (dust and steam). 3: added brightness, -1 turns it off.
Every actor starts at another point in time, depending on its position.
"""
import importlib
import os
import random
import re
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)   # an open editor would keep the old version
from kit_lib import append_buffers, custom, lib, mel, new_material, report, static_mesh


# --- Vertex shader -----------------------------------------------------------
# Each effect sets P (center in the space of the actor), Half (half width and height), Fade, and Along for streaks.
# R1 and R2 are random numbers per quad from 0 to 1. Life is for the pixel shader.

START = '''
float3 P = 0.0, Along = 0.0;
float2 Half = 0.0;
Fade = 0.0;
Life = 0.0;
'''

DUST = '''
const float3 Box = float3(600.0, 600.0, 400.0);
float3 Q = frac(float3(R1, R2.x) + Seed + (float3(1.1, 0.6, -1.4) + Wind) * (0.6 + 0.8 * R2.y) * Time / Box);
float3 C = 2.0 * Q - 1.0;
P = 0.5 * C * Box + 14.0 * sin(Time * float3(0.21, 0.17, 0.13) * (0.5 + R2.y) + 19.0 * float3(R2.x, R1));
Half = lerp(0.22, 0.75, R2.y * R2.y);
float3 Edge = saturate(4.0 - 4.0 * abs(C));
Fade = Edge.x * Edge.y * Edge.z * saturate(1.1 - dot(C, C)) * (0.65 + 0.35 * sin(Time * (0.5 + R2.y) + 40.0 * R1.x));
'''

DROPS = '''
float Period = 4.5 + 4.0 * R2.x;
float Cycle = Time / Period + R2.y + Seed;
float Round = floor(Cycle);
float T = (Cycle - Round) * Period;
float Fall = 490.0 * T * T;
P = float3(300.0 * (frac(R1 + Round * float2(0.754878, 0.569840)) - 0.5), -min(Fall, 6000.0));
Along = float3(0.0, 0.0, 1.0);
Half = float2(0.2, clamp(7.8 * T, 1.5, 28.0));
Fade = saturate(6.0 * T) * saturate((6000.0 - Fall) / 500.0);
'''

STEAM = '''
float Cycle = Time / 4.2 + R2.y + Seed;
float Round = floor(Cycle);
float A = Cycle - Round;
float2 Turn = 6.2832 * R1 + Round * float2(1.0, 1.7);
P = float3(float2(sin(Turn.x + 3.0 * A), cos(Turn.y + 2.3 * A)) * (4.0 + 45.0 * A), 300.0 * pow(A, 0.75)) + Wind * 4.2 * A * A;
Half = lerp(8.0, 62.0, sqrt(A));
Fade = smoothstep(0.0, 0.12, A) * (1.0 - A) * (1.0 - A);
'''

# One burst along +X. Wind holds how old it is, for how long it comes out and how far it goes, all from AStratumSteamJet
JET = '''
float Born = R2.y * Wind.y;
float Life_ = 1.3 + 1.3 * R2.x;
float T = Wind.x - Born;
float A = T / Life_;
if (T > 0.0 && A < 1.0)
{
    float Far = Wind.z * (1.0 - exp(-2.6 * T)) * (0.65 + 0.35 * R1.x);
    float Around = 6.2832 * R1.y;
    P = float3(Far, float2(cos(Around), sin(Around)) * Far * 0.17 * R1.x) + float3(0.0, 0.0, 34.0 * T * T);
    Along = float3(1.0, 0.0, 0.0);
    Half = 4.5 + 0.19 * Far + 16.0 * T;
    Half.y += 34.0 * exp(-7.0 * T);      // close to the pipe the puffs are so fast that they have to be long, or one sees them one by one
    float Press = saturate(1.15 - 0.6 * Born / max(Wind.y, 0.1));       // it gets weaker towards the end
    Fade = Press * saturate(T / 0.05) * (1.0 - A) * (1.0 - A) * lerp(1.8, 0.8, saturate(Far / (0.4 * Wind.z)));
}
'''

SPARKS = '''
const float Period = 3.4, Drag = 1.2;
float Cycle = Time / Period + 7.0 * Seed;
float Round = floor(Cycle);
float Chance = frac(sin(Round * 12.9898 + Seed * 78.2) * 43758.5);
float3 H = frac(float3(R1, R2.x) + Round * float3(0.754878, 0.569840, 0.430160));
float T = (Cycle - Round) * Period - 0.9 * Chance - 0.25 * R2.y * R2.y;
float S = T / (0.35 + 0.8 * H.z);
if (T > 0.0 && S < 1.0 && Chance > 0.25)
{
    float3 V = float3(60.0 + 220.0 * H.x, 260.0 * (H.y - 0.5), 240.0 * frac(7.3 * H.x + H.z) - 60.0);
    float Slow = exp(-Drag * T);
    float E = (1.0 - Slow) / Drag;
    P = V * E - float3(0.0, 0.0, 980.0 * (T - E) / Drag);
    Along = V * Slow - float3(0.0, 0.0, 980.0 * E);
    Half = float2(0.22, clamp(0.012 * length(Along), 0.8, 9.0));
    Fade = 1.0 - S * S;
    Life = S;
}
'''

# The box around the eyes that StratumAtmosphere.cpp calls DustBox. `Shift` moves all motes on, in boxes, so that they stay where they are while the box follows the player.
# Closer than Reach to a surface, the engine's distance map of the scene pushes a mote away from it, more the closer it comes: it goes around corners and along walls.
# Deeper in than Deep it would have to come out on the other side, there it is gone. The same where the push has no direction, in the middle of a thin wall.
# During a ride `Flow` is half the way in one picture, so motes become lines, and there are none in the cabin (`Cabin`, turned by Turned, half its size in CabinHalf).
AIR_BOX = (900, 900, 700)
AIR = '''
const float3 Box = float3(%d.0, %d.0, %d.0);
float3 C = 2.0 * frac(float3(R1, R2.x) + Shift) - 1.0;
float3 Phase = 6.2832 * float3(R2.x, R1);
float3 Slow = Time * float3(0.23, 0.19, 0.15) * (0.6 + 0.8 * R2.y), Quick = Time * float3(0.71, 0.63, 0.57);
P = 0.5 * C * Box + Sway * (sin(Slow + Phase) + 0.35 * sin(Quick + 3.0 * Phase.yzx));
Half = Size * lerp(0.5, 1.8, R2.y * R2.y * R2.y);
Fade = saturate(4.0 - 4.0 * length(C)) * saturate(12.0 * (0.5 * Amount - frac(97.3 * R1.x + 31.7 * R1.y)) + 1.0) * step(0.001, Amount);
Fade *= 0.6 + 0.4 * sin(Time * (0.4 + 1.3 * R2.x) + 40.0 * R1.x);
const float Reach = 70.0, Deep = 20.0, Closest = 12.0, Around = 15.0;
float3 There = World - Rest + P;
float Room = GetDistanceToNearestSurfaceGlobal(There);
if (Fade > 0.0005 && Room < Reach)
{
    const float2 K = float2(1.0, -1.0);
    float3 Away = K.xyy * GetDistanceToNearestSurfaceGlobal(There + Around * K.xyy) + K.yyx * GetDistanceToNearestSurfaceGlobal(There + Around * K.yyx)
        + K.yxy * GetDistanceToNearestSurfaceGlobal(There + Around * K.yxy) + K.xxx * GetDistanceToNearestSurfaceGlobal(There + Around * K.xxx);
    float Sure = length(Away) / (4.0 * Around);
    float T = saturate((Room + Deep) / (Reach + Deep));
    float Wanted = lerp(Closest, Reach, T * T * (3.0 - 2.0 * T)) + T * T * (T - 1.0) * (Reach + Deep);
    float Push = max(Wanted - Room, 0.0);
    P += Push * Away / max(length(Away), 0.001);
    Fade *= saturate((Room + Deep) / 10.0) * lerp(1.0, smoothstep(0.15, 0.6, Sure), saturate(Push / 15.0));
}
float2 Turn = float2(cos(Turned), sin(Turned));
float3 Off = P - Cabin;
float3 Beside = max(abs(float3(dot(Off.xy, Turn), dot(Off.xy, float2(-Turn.y, Turn.x)), Off.z)) - CabinHalf, 0.0);
Fade *= 1.0 - CabinShare * saturate(1.0 - length(Beside) / 12.0);
float Long = length(Flow);
if (Long > 0.01)
{
    Along = Flow;
    Fade *= sqrt(Half.x / (Half.x + Long));
    Half.y += Long;
    Fade *= Half.y / max(Half.y, 0.0011 * length(P));
}
''' % AIR_BOX

END = '''
float3 Offset = P - Rest;
Offset = Offset.x * X + Offset.y * Y + Offset.z * Z;
float3 View = World + Offset - ResolvedView.TranslatedWorldCameraOrigin;
float Dist = max(length(View), 1.0);
View /= Dist;
float3 Up = Along.x * X + Along.y * Y + Along.z * Z;
bool Streak = dot(Up, Up) > 0.000001;
Up = Streak ? normalize(Up) : float3(0.0, 0.0, 1.0);
float3 Right = cross(Up, View);
Right = dot(Right, Right) > 0.000001 ? normalize(Right) : float3(1.0, 0.0, 0.0);
if (!Streak) Up = cross(View, Right);
// Never thinner than about a pixel in the headset, dimmer instead. Otherwise it flickers.
float2 Drawn = max(Half, 0.0011 * Dist);
Fade *= Half.x / Drawn.x * (Streak ? 1.0 : Half.y / Drawn.y);
Fade *= saturate((Dist - 60.0) / 90.0) * exp(-Dist / 5000.0) * max(1.0 + Gain, 0.0);
if (Fade < 0.0005) Drawn = 0.0;
return Offset + Right * Corner.x * Drawn.x + Up * Corner.y * Drawn.y;
'''


# --- Pixel shader ------------------------------------------------------------

SOFT = 'float R = saturate(1.0 - dot(Corner, Corner)); return Color * Fade * R * R;'
LINE = 'float2 R = saturate(1.0 - Corner * Corner); return Color * Fade * R.x * R.y;'
GLOW = '''
float2 R = saturate(1.0 - Corner * Corner);
return lerp(Color, float3(5.0, 1.0, 0.15), saturate(Life)) * Fade * R.x * R.y;
'''
# How much of a mote there is. The light does the rest. Far ones are a pixel or two and need all of it, close ones are out of focus: soft and thin
MASK = '''
float R = saturate(1.0 - dot(Corner, Corner));
float Near = saturate((1.0 / max(length(float2(ddx(Corner.x), ddy(Corner.x))), 0.001) - 1.5) / 4.0);
return Fade * lerp(smoothstep(0.0, 0.7, R), 0.6 * R * R, Near);
'''
CLOUD = '''
float R = saturate(1.0 - dot(Corner, Corner));
float N = Texture2DSample(Clouds, CloudsSampler, 0.11 * Corner + Shift + float2(0.0, 0.006) * Time).r;
float Depth = saturate((SceneZ - PixZ) / 40.0);     // no hard line where it meets a wall
return Color * Fade * R * R * smoothstep(0.32, 0.72, N) * Depth;
'''


def effect_material(name, move, color, look, cloudy=False):
    """Without a `color` it is lit by the lamps around it, and gets its look from the custom primitive data that AStratumAtmosphere::MoveDust writes."""
    lit = color is None
    more = dict(translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, tangent_space_normal=False) if lit else {}
    mat, node = new_material(
        # Foliage lets light through: motes are brightest when one looks towards the lamp behind them, as real ones are
        name, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE if lit else unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=True,
        # The only translucency pass that is drawn with MSAA
        translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF, use_translucency_vertex_fog=False,
        used_with_instanced_static_meshes=not lit, **more)
    kinds = unreal.CustomMaterialOutputType

    def uv(index, y):
        return node(unreal.MaterialExpressionTextureCoordinate, -1200, y, coordinate_index=index), ''

    def axis(x, y, z, at):
        turn = node(unreal.MaterialExpressionTransform, -1000, at, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                    transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        constant = node(unreal.MaterialExpressionConstant3Vector, -1200, at, constant=unreal.LinearColor(x, y, z, 0))
        if not mel.connect_material_expressions(constant, '', turn, ''):
            raise RuntimeError(f'{name}: axis was not connected')
        return turn, ''

    place = node(unreal.MaterialExpressionTruncateLWC, -1000, 900)
    mel.connect_material_expressions(node(unreal.MaterialExpressionObjectPositionWS, -1200, 900), '', place, '')
    seed = custom(node, 'return frac(dot(Place, float3(0.00137, 0.00071, 0.00193)));', kinds.CMOT_FLOAT1, Place=(place, ''))

    def told(parameter, index):
        """Four numbers that the actor sets, see SetCustomPrimitiveData."""
        return node(unreal.MaterialExpressionVectorParameter, -1200, 1100 + 60 * index, parameter_name=parameter, default_value=unreal.LinearColor(0, 0, 0, 0),
                    use_custom_primitive_data=True, primitive_data_index=index)

    if lit:
        shift, tint, sway, cabin, half = told('Shift', 0), told('Tint', 4), told('Sway', 8), told('Cabin', 12), told('CabinHalf', 16)
        flow = node(unreal.MaterialExpressionAppendVector, -1000, 1500), node(unreal.MaterialExpressionAppendVector, -1000, 1600)
        for source, pin, to, into in ((sway, 'G', flow[0], 'A'), (sway, 'B', flow[0], 'B'), (flow[0], '', flow[1], 'A'), (sway, 'A', flow[1], 'B')):
            if not mel.connect_material_expressions(source, pin, to, into):
                raise RuntimeError(f'{name}: the way of the motes was not connected')
        # The compiler drops this one, but with it the engine keeps the distance map of the scene up to date, see OCCLUSION in kit_lib.py
        data = dict(Shift=(shift, ''), Amount=(shift, 'A'), Size=(tint, 'A'), Sway=(sway, 'R'), Flow=(flow[1], ''), Cabin=(cabin, ''), Turned=(cabin, 'A'),
                    CabinHalf=(half, ''), CabinShare=(half, 'A'), Unused=(node(unreal.MaterialExpressionDistanceToNearestSurface, -1200, 1900), ''),
                    Gain=(node(unreal.MaterialExpressionConstant, -1200, 1700, r=0.0), ''))
    else:
        wind = told('Wind', 0)
        data = dict(Wind=(wind, ''), Gain=(wind, 'A'))
    seconds = node(unreal.MaterialExpressionTime, -1200, 1300)

    outputs = []
    for key in ('Fade', 'Life'):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', kinds.CMOT_FLOAT1)
        outputs.append(output)
    moved = custom(node, START + move + END, kinds.CMOT_FLOAT3, outputs,
                   Rest=(node(unreal.MaterialExpressionLocalPosition, -1200, 0), ''),
                   World=(node(unreal.MaterialExpressionWorldPosition, -1200, 150,
                               world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS), ''),
                   Corner=uv(0, 300), R1=uv(1, 380), R2=uv(2, 460),
                   X=axis(1, 0, 0, 550), Y=axis(0, 1, 0, 650), Z=axis(0, 0, 1, 750),
                   Seed=(seed, ''), Time=(seconds, ''), **data)
    if not mel.connect_material_property(moved, '', unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
        raise RuntimeError(f'{name}: the movement was not connected')

    def passed(key, y):
        """From the vertex to the pixel shader."""
        n = node(unreal.MaterialExpressionVertexInterpolator, 0, y)
        if not mel.connect_material_expressions(moved, key, n, ''):
            raise RuntimeError(f'{name}: {key} was not connected')
        return n, ''

    if lit:
        mask = custom(node, look, kinds.CMOT_FLOAT1, Corner=uv(0, 1500), Fade=passed('Fade', 1500))
        towards = node(unreal.MaterialExpressionCameraVectorWS, -200, 1700)
        flat = (node(unreal.MaterialExpressionConstant, -200, 1800, r=1.0), ''), (node(unreal.MaterialExpressionConstant, -200, 1850, r=0.0), '')
        wanted = unreal.MaterialProperty
        for (source, pin), to in (((mask, ''), wanted.MP_OPACITY), ((tint, ''), wanted.MP_BASE_COLOR), ((tint, ''), wanted.MP_SUBSURFACE_COLOR), ((towards, ''), wanted.MP_NORMAL),
                                  (flat[0], wanted.MP_ROUGHNESS), (flat[1], wanted.MP_SPECULAR)):
            if not mel.connect_material_property(source, pin, to):
                raise RuntimeError(f'{name}: {to} was not connected')
        mel.recompile_material(mat)
        lib.save_loaded_asset(mat)
        return mat

    inputs = {'Corner': uv(0, 1500), 'Fade': passed('Fade', 1500),
              'Color': (node(unreal.MaterialExpressionConstant3Vector, -1200, 1600, constant=unreal.LinearColor(*color, 1)), '')}
    if look is GLOW:
        inputs['Life'] = passed('Life', 1600)
    if cloudy:
        noise = lib.load_asset('/Game/Stratum/Textures/T_Noise')
        if not noise:
            raise RuntimeError('T_Noise is missing. Run build_textures.py first.')
        inputs.update(
            Shift=uv(1, 1700), Time=(seconds, ''),
            Clouds=(node(unreal.MaterialExpressionTextureObject, -1200, 1800, texture=noise,
                         sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''),
            SceneZ=(node(unreal.MaterialExpressionSceneDepth, -1200, 1950), ''),
            PixZ=(node(unreal.MaterialExpressionPixelDepth, -1200, 2050), ''))
    glow = custom(node, look, kinds.CMOT_FLOAT3, **inputs)
    mel.connect_material_property(glow, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


# --- Meshes ------------------------------------------------------------------

class Quads:
    """`count` quads inside the bounds. The first two sit in opposite corners, so the bounds hold all of the movement."""

    def __init__(self, count, low, high, seed, even=False):
        self.count, self.low, self.high, self.seed, self.even = count, low, high, seed, even

    def mesh(self, error=0.0, meters=False):
        r = random.Random(self.seed)
        vertices, normals, triangles, corner, r1, r2 = [], [], [], [], [], []
        for i in range(self.count):
            # The lower corner of a quad of 10 x 10 cm
            size = [10.0, 0.0, 10.0]
            at = [(self.low[k], self.high[k] - size[k])[i] if i < 2 else r.uniform(self.low[k], self.high[k] - size[k]) for k in range(3)]
            a, b = (r.random(), r.random()), (r.random(), i / self.count if self.even else r.random())
            first = len(vertices)
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                vertices.append((at[0] + u * size[0], at[1], at[2] + v * size[2]))
                normals.append((0.0, -1.0, 0.0))
                corner.append((2.0 * u - 1.0, 2.0 * v - 1.0))
                r1.append(a)
                r2.append(b)
            triangles += [(first, first + 1, first + 2), (first, first + 2, first + 3)]
        m = unreal.new_object(unreal.DynamicMesh)
        append_buffers(m, vertices, normals, triangles, corner, r1, r2)
        return m

    def separate(self):
        """static_mesh() asks every shape for faces in one plane. Quads that turn to the camera have none."""
        return []


def effect(name, quads, *look, **options):
    mesh = static_mesh(f'SM_{name}', quads, effect_material(f'M_{name}', *look, **options), lods=False)
    # Not part of the distance map that darkens edges, and no lightmap UVs that could overwrite the random numbers
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    settings = sms.get_lod_build_settings(mesh, 0)
    settings.set_editor_property('distance_field_resolution_scale', 0.0)
    settings.set_editor_property('bGenerateLightmapUVs', False)
    sms.set_lod_build_settings(mesh, 0, settings)
    lib.save_loaded_asset(mesh)
    if sms.get_num_uv_channels(mesh, 0) < 3:
        raise RuntimeError(f'SM_{name} lost its random numbers')
    return mesh


only = re.search(r'-OnlyEffects=(\S+)', unreal.SystemLibrary.get_command_line())
x, y, z = (v / 2 + 40 for v in AIR_BOX)
wanted = {
    'SM_Dust': lambda: effect('Dust', Quads(150, (-320, -320, -220), (320, 320, 220), 1), DUST, (0.85, 0.72, 0.55), SOFT),
    'SM_Drops': lambda: effect('Drops', Quads(40, (-160, -160, -6030), (160, 160, 30), 2), DROPS, (0.38, 0.45, 0.55), LINE),
    'SM_Steam': lambda: effect('Steam', Quads(12, (-120, -120, -15), (120, 120, 370), 3, even=True), STEAM, (0.11, 0.12, 0.13), CLOUD, cloudy=True),
    'SM_Jet': lambda: effect('Jet', Quads(44, (-40, -160, -120), (470, 160, 330), 6, even=True), JET, (0.060, 0.064, 0.069), CLOUD, cloudy=True),
    'SM_Sparks': lambda: effect('Sparks', Quads(24, (-10, -150, -500), (300, 150, 130), 4), SPARKS, (22.0, 13.0, 5.0), GLOW),
    'SM_Air': lambda: effect('Air', Quads(4000, (-x, -y, -z), (x, y, z), 5), AIR, None, MASK),
}
meshes = {name: make() for name, make in wanted.items() if not only or only.group(1) in name}
RESULT = report(meshes)
