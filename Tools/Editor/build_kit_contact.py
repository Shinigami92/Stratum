"""Soft dark patches that lie under things that stand on a floor, in /Game/Stratum/Greybox. Without them a chair or a crate that no lamp throws a shadow of looks as if it floated. Units are cm.
Safe to run again. map_lib.py lays them under everything in its list CONTACT.

  SM_Contact_Solid      1 x 1 m, faces up, origin in its middle: scale it to the size of the thing and a hand more. For crates, buckets and everything that touches the floor with its whole side
  SM_Contact_Open       the same, weaker, for things on legs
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


def patch(name, dark):
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT,
                             translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF, used_with_instanced_static_meshes=True)
    local = node(unreal.MaterialExpressionVertexInterpolator, -900, 0)
    if not mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1200, 0), '', local, ''):
        raise RuntimeError(f'{name}: the position was not connected')
    look = custom(node, PATCH.replace('DARK', f'{dark:.3f}'), unreal.CustomMaterialOutputType.CMOT_FLOAT1, Local=(local, ''))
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


meshes = {f'SM_Contact_{kind}': static_mesh(f'SM_Contact_{kind}', sheet(), patch(f'M_Contact_{kind}', dark), lods=False) for kind, dark in (('Solid', 0.70), ('Open', 0.46))}
RESULT = report(meshes)
