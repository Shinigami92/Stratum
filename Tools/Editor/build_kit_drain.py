"""What the place `drain` has for itself: its puddles. Units are cm. Safe to run again. Needs build_textures.py and build_surfaces.py (T_Noise, T_Ripples).

    SM_Drain_Puddle         a flat disc of radius 100, faces up, origin in its middle. Scale it to the size of the puddle with everything that is wet around it
    SM_Drain_Tread          an iron tread of 105 along +X, 48 wide, its top at z 0
    M_Drain_Puddle          its border is torn, the stone around it is dark and wet for 20 to 40 cm, and from above one sees the floor through the water.
                            Custom data of the actor: 0 and 1 half of its size along X and Y in cm, 2 anything, so that no two borders look the same
"""
import math
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import importlib
import kit_lib
importlib.reload(kit_lib)       # an open editor would keep the old version
import round_lib
importlib.reload(round_lib)
from kit_lib import Shape, custom, existing, lib, mel, new_material, report, static_mesh
from round_lib import Hull, Round

KINDS = unreal.CustomMaterialOutputType

# `inside`: cm from the border of the ellipse. The noise is in cm as well, so a small puddle has the same torn border as a large one.
# Slow noise pushes the whole outline around, because in the light of the own lamp a plain ellipse looks like a lid
PUDDLE = '''
const float2 size = max(Data.xy, 1.0);
const float low = min(size.x, size.y);
const float2 at = World.xy + 173.0 * Data.z;
const float2 push = Texture2DSample(Clouds, CloudsSampler, at / (5.0 * low) + 0.61).rg - 0.5;
const float2 half1 = 0.86 * size;
const float2 q = Local.xy / 100.0 * size + 2.2 * low * push;
const float f = max(length(q / half1), 0.02);
const float rim = (1.0 - length(Local.xy) / 100.0) * low;
const float inside = min(f * (1.0 - f) / max(length(q / (half1 * half1)), 0.0001), rim);
const float n1 = Texture2DSample(Clouds, CloudsSampler, at / 420.0).r - 0.5;
const float n2 = Texture2DSample(Clouds, CloudsSampler, at.yx / 130.0 + 0.37).g - 0.5;
const float wide = 26.0 + 40.0 * n1 + 12.0 * n2;                        // of what is only wet
const float shore = inside - 6.0 + 20.0 * n1 + 16.0 * n2;
const float wet = smoothstep(0.0, 9.0, min(shore, inside));
const float pool = smoothstep(0.0, 2.5, shore - max(0.7 * wide, 10.0));
const float dist = length(Parameters.WorldPosition_CamRelative);
const float2 wave1 = World.xy / 170.0 + float2(0.0060, 0.0035) * Time;
const float2 wave2 = float2(0.8 * World.x - 0.6 * World.y, 0.6 * World.x + 0.8 * World.y) / 260.0 - float2(0.0030, 0.0052) * Time;
const float2 slope = (Texture2DSample(Ripples, RipplesSampler, wave1).rg + Texture2DSample(Ripples, RipplesSampler, wave2).rg - 1.0) * 0.035 * pool * saturate(1.2 - dist / 2500.0);
Normal = normalize(float3(slope, 1.0));
Rough = lerp(0.42 + 0.3 * n2, 0.06, pool);
const float along = pow(1.0 - saturate(Parameters.CameraVector.z), 3.0);         // who looks along the water sees a mirror, who looks down sees the floor
Opacity = lerp(wet * (0.50 + 0.25 * n2), lerp(0.55, 0.97, along), pool);
return lerp(float3(0.0110, 0.0105, 0.0095), float3(0.0045, 0.0060, 0.0052), pool);
'''


def puddle_material(name):
    mat, node = new_material(name, tangent_space_normal=False, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF,
                             translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, used_with_instanced_static_meshes=True)

    def through(kind, source, y):
        n = node(kind, -900, y)
        if not mel.connect_material_expressions(node(source, -1200, y), '', n, ''):
            raise RuntimeError(f'{name}: {kind} was not connected')
        return n, ''

    def texture(which, y):
        path = f'/Game/Stratum/Textures/T_{which}'
        found = lib.load_asset(path) if lib.does_asset_exist(path) else None
        if not found:
            raise RuntimeError(f'{path} is missing. Run build_textures.py and build_surfaces.py first.')
        return node(unreal.MaterialExpressionTextureObject, -900, y, texture=found, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''

    more = []
    for key, kind in (('Normal', KINDS.CMOT_FLOAT3), ('Rough', KINDS.CMOT_FLOAT1), ('Opacity', KINDS.CMOT_FLOAT1)):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', kind)
        more.append(output)
    look = custom(node, PUDDLE, KINDS.CMOT_FLOAT3, more,
                  World=through(unreal.MaterialExpressionTruncateLWC, unreal.MaterialExpressionWorldPosition, 0),
                  Local=through(unreal.MaterialExpressionVertexInterpolator, unreal.MaterialExpressionLocalPosition, 150),
                  Time=(node(unreal.MaterialExpressionTime, -900, 300), ''), Clouds=texture('Noise', 450), Ripples=texture('Ripples', 650),
                  Data=(node(unreal.MaterialExpressionVectorParameter, -900, 850, parameter_name='Data', use_custom_primitive_data=True, primitive_data_index=0), ''))
    for key, target in (('', 'BASE_COLOR'), ('Normal', 'NORMAL'), ('Rough', 'ROUGHNESS'), ('Opacity', 'OPACITY')):
        if not mel.connect_material_property(look, key, getattr(unreal.MaterialProperty, f'MP_{target}')):
            raise RuntimeError(f'{name}: {key or "the result"} was not connected to {target}')
    mel.connect_material_property(node(unreal.MaterialExpressionConstant, -200, 300, r=0.5), '', unreal.MaterialProperty.MP_SPECULAR)
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:900])
    return mat


def tread(wide=48.0, long=105.0):
    s = Round()
    for y in (-wide / 2 + 2, wide / 2 - 2):                                 # the frame, higher at the nose
        s.span(0, long, y - 2, y + 2, -8, 0, bevel=0.6)
    for x in (2, long - 2):
        s.span(x - 2, x + 2, -wide / 2 + 4, wide / 2 - 4, -8, 0, bevel=0.6)
    for i in range(1, 8):                                                   # bars on edge
        y = -wide / 2 + 4 + (wide - 8) * i / 8
        s.span(4, long - 4, y - 0.6, y + 0.6, -5, -0.4)
    for x in (30, 55, 80):
        s.span(x - 0.5, x + 0.5, -wide / 2 + 4, wide / 2 - 4, -4.4, -1.2)
    return s, Hull().span(0, long, -wide / 2, wide / 2, -8, 0)


mesh = static_mesh('SM_Drain_Puddle', Shape().lathe(0, 0, 0, [(100, 0), (66, 0), (33, 0), (0.1, 0)], 28, size=2000), puddle_material('M_Drain_Puddle'), lods=False)
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
settings = sms.get_lod_build_settings(mesh, 0)
settings.set_editor_property('distance_field_resolution_scale', 0.0)         # not part of the distance map that darkens edges
settings.set_editor_property('bGenerateLightmapUVs', False)
sms.set_lod_build_settings(mesh, 0, settings)
lib.save_loaded_asset(mesh)
steps, hull = tread()
RESULT = report({'SM_Drain_Puddle': mesh, 'SM_Drain_Tread': static_mesh('SM_Drain_Tread', steps, existing('M_Metal'), hull, lod_scale=1.0)})
