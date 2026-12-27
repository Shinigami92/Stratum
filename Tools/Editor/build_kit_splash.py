"""Where water falls on water or on a floor: SM_Splash, M_Splash in /Game/Stratum/Greybox. Units are cm. Safe to run again. Needs build_surfaces.py.

A flat disc of 100 around the origin, 0 high. Foam in the middle that churns, rings that run outwards and die, and a film of water with a ragged edge. Without it falling water ended in a straight
line above the floor. Lit, so it is only as bright as what is around it. Custom primitive data 0: 0 nothing falls yet, 1 everything.
1: its radius in cm. 2: 1, and 0 when nothing falls any more. Two numbers, because two StratumFader on the same one would overwrite each other.
"""
import importlib
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)               # an open editor would keep the old version
from kit_lib import Shape, custom, lib, mel, new_material, report, static_mesh

SPLASH = '''
const float2 at = World.xy - Middle.xy;
const float reach = max(Size, 1.0);
const float2 p = at / reach;
const float r = length(p);
const float2 away = p / max(r, 0.001);
const float3 n1 = Texture2DSample(Clouds, CloudsSampler, at / 210.0 + float2(0.031, -0.023) * Time).rgb - 0.5;
const float3 n2 = Texture2DSample(Clouds, CloudsSampler, at / 74.0 - away * 0.21 * Time + 0.37).rgb - 0.5;
const float3 n3 = Texture2DSample(Clouds, CloudsSampler, at.yx / 31.0 + float2(-0.37, 0.29) * Time).rgb - 0.5;
// It hits the water in many places and never in the same ones
const float churn = 1.20 - 2.4 * r + 1.5 * n2.g + 1.3 * n3.r;
const float foam = smoothstep(0.15, 0.80, churn);
const float pixel = 2.0 * length(Parameters.WorldPosition_CamRelative) * ResolvedView.ViewSizeAndInvSize.z / ResolvedView.ViewToClip[0][0];
const float phase = 0.21 * reach * r - 7.5 * Time + 5.0 * n1.r;
const float rings = exp(-2.4 * r) * smoothstep(1.0, 0.6, r) * saturate(1.4 - pixel / 6.0);          // 30 cm from one to the next: from far away they would only glitter
const float2 slope = away * cos(phase) * 0.30 * rings + 0.55 * foam * float2(n3.g, n2.b);
Normal = normalize(float3(-slope, 1.0));
const float film = smoothstep(1.0, 0.86, r + 0.55 * n1.g + 0.10 * n2.r);
Rough = lerp(0.07, 0.65, foam);
Opacity = saturate(On) * saturate(Left) * film * lerp(0.62, 0.92, foam);
return lerp(float3(0.0045, 0.0060, 0.0056), float3(0.36, 0.40, 0.41), foam * (0.75 + 0.5 * n3.b));
'''


def material(name):
    kinds = unreal.CustomMaterialOutputType
    mat, node = new_material(name, tangent_space_normal=False, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF,
                             translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)

    def world(source, y):
        n = node(unreal.MaterialExpressionTruncateLWC, -900, y)
        if not mel.connect_material_expressions(node(source, -1200, y), '', n, ''):
            raise RuntimeError(f'{name}: {source} was not connected')
        return n, ''

    more = []
    for key, kind in (('Normal', kinds.CMOT_FLOAT3), ('Rough', kinds.CMOT_FLOAT1), ('Opacity', kinds.CMOT_FLOAT1)):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', kind)
        more.append(output)
    clouds = node(unreal.MaterialExpressionTextureObject, -900, 450, texture=lib.load_asset('/Game/Stratum/Textures/T_Noise'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''
    data = lambda key, index, value, y: (node(unreal.MaterialExpressionScalarParameter, -900, y, parameter_name=key, default_value=value, use_custom_primitive_data=True, primitive_data_index=index), '')
    look = custom(node, SPLASH, kinds.CMOT_FLOAT3, more, World=world(unreal.MaterialExpressionWorldPosition, 0), Middle=world(unreal.MaterialExpressionObjectPositionWS, 150),
                  Time=(node(unreal.MaterialExpressionTime, -900, 300), ''), Clouds=clouds, On=data('On', 0, 0.0, 850), Size=data('Size', 1, 100.0, 1000), Left=data('Left', 2, 1.0, 1150))
    for key, target in (('', 'BASE_COLOR'), ('Normal', 'NORMAL'), ('Rough', 'ROUGHNESS'), ('Opacity', 'OPACITY')):
        if not mel.connect_material_property(look, key, getattr(unreal.MaterialProperty, f'MP_{target}')):
            raise RuntimeError(f'{name}: {key or "the result"} was not connected to {target}')
    mel.connect_material_property(node(unreal.MaterialExpressionConstant, -200, 300, r=0.6), '', unreal.MaterialProperty.MP_SPECULAR)
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:900])
    return mat


meshes = {'SM_Splash': static_mesh('SM_Splash', Shape().lathe(0, 0, 0, [(100, 0), (50, 0), (0.1, 0)], 32, size=2000), material('M_Splash'), None, lods=False)}
RESULT = report(meshes)
