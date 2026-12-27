"""Soft dark patches that lie under things that stand on a floor, in /Game/Stratum/Greybox. Without them a chair or a crate that no lamp throws a shadow of looks as if it floated. Units are cm.
Safe to run again. map_lib.py lays them under everything in its list CONTACT.

  SM_Contact_Solid      1 x 1 m, faces up, origin in its middle: scale it to the size of the thing and a hand more. For crates, buckets and everything that touches the floor with its whole side
  SM_Contact_Open       the same, weaker, for things on legs
  SM_Contact_Joint      where a wall meets a floor, 1 m along X: dark and dirt, 50 out over the floor along +Y and 40 up the wall. Origin in the joint. joint_lib.py lays them
  SM_Contact_Joint_Out  the same from X 200 to 300, where it fades out. _In: from -300, where it begins, to -200
"""
import importlib
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)   # an open editor would keep the old version
from kit_lib import Shape, append_buffers, custom, lib, mel, new_material, report, static_mesh

PATCH = '''
float2 q = saturate((1.0 - abs(Local.xy) / 50.0) / 0.45);
q = q * q * (3.0 - 2.0 * q);
return q.x * q.y * DARK;
'''


# Uneven, because dirt is: more of it in some places, and its border is not a line. From far away a dark line would only flicker
JOINT = '''
const float away = max(Local.y / 50.0, Local.z / 40.0);
const float3 n = Texture2DSample(Clouds, CloudsSampler, (World.xy + World.z * float2(0.7, 0.4)) / 330.0).rgb - 0.5;
const float m = Texture2DSample(Clouds, CloudsSampler, (World.yx - World.z * float2(0.3, 0.8)) / 71.0).g - 0.5;
const float t = saturate(1.0 - away * (1.0 - 1.5 * n.r - 0.7 * m));
const float ends = 1.0 - saturate((abs(Local.x) - 200.0) / 100.0);
const float dist = length(Parameters.WorldPosition_CamRelative);
return saturate((0.60 + 0.5 * n.g) * t * t + 0.32 * exp(-20.0 * away)) * smoothstep(0.0, 0.45, 1.0 - away) * ends * ends * (3.0 - 2.0 * ends) * saturate(3.0 - dist / 3500.0);
'''


def patch(name, dark):
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT,
                             translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF, used_with_instanced_static_meshes=True)
    local = node(unreal.MaterialExpressionVertexInterpolator, -900, 0)
    if not mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1200, 0), '', local, ''):
        raise RuntimeError(f'{name}: the position was not connected')
    if dark:
        look = custom(node, PATCH.replace('DARK', f'{dark:.3f}'), unreal.CustomMaterialOutputType.CMOT_FLOAT1, Local=(local, ''))
    else:
        world = node(unreal.MaterialExpressionTruncateLWC, -900, 200)
        if not mel.connect_material_expressions(node(unreal.MaterialExpressionWorldPosition, -1200, 200), '', world, ''):
            raise RuntimeError(f'{name}: the place in the world was not connected')
        clouds = node(unreal.MaterialExpressionTextureObject, -900, 400, texture=lib.load_asset('/Game/Stratum/Textures/T_Noise'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        look = custom(node, JOINT, unreal.CustomMaterialOutputType.CMOT_FLOAT1, Local=(local, ''), World=(world, ''), Clouds=(clouds, ''))
    mel.connect_material_property(node(unreal.MaterialExpressionConstant, -300, -200, r=0.0), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    if not mel.connect_material_property(look, '', unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f'{name}: the opacity was not connected')
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:900])
    return mat


def sheet():
    s = Shape()
    s.parts.append((5000.0, lambda m, error: append_buffers(m, [(-50, -50, 0), (50, -50, 0), (50, 50, 0), (-50, 50, 0)], [(0, 0, 1)] * 4, [(0, 1, 2), (0, 2, 3)])))
    return s


def joint(x0, x1):
    s = Shape()
    e = 0.7                 # in front of the surfaces
    s.parts.append((5000.0, lambda m, error: append_buffers(m, [(x0, 0, e), (x1, 0, e), (x1, 50, e), (x0, 50, e)], [(0, 0, 1)] * 4, [(0, 1, 2), (0, 2, 3)])))
    s.parts.append((5000.0, lambda m, error: append_buffers(m, [(x0, e, 0), (x0, e, 40), (x1, e, 40), (x1, e, 0)], [(0, 1, 0)] * 4, [(0, 1, 2), (0, 2, 3)])))
    return s


meshes = {f'SM_Contact_{kind}': static_mesh(f'SM_Contact_{kind}', sheet(), patch(f'M_Contact_{kind}', dark), lods=False) for kind, dark in (('Solid', 0.70), ('Open', 0.46))}
dirt = patch('M_Contact_Joint', 0)
meshes.update({f'SM_Contact_Joint{end}': static_mesh(f'SM_Contact_Joint{end}', joint(x0, x1), dirt, lods=False) for end, x0, x1 in (('', -50, 50), ('_Out', 200, 300), ('_In', -300, -200))})
RESULT = report(meshes)
