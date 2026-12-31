"""Builds the cord that switches a lamp on, see cord_lamp() in place_lib.py: AStratumLever with bCord. Units are cm. Safe to run again, takes a few seconds. Needs build_surfaces.py (T_Noise).

    SM_Cell_Cord      three strands twisted into each other, and a wooden knob with a knot above it. Origin in the middle of the knob, 66 high
    M_Cell_Cord       both in one material, it tells them apart by the height

Hardly any light of its own: in a dark room it hung there like a glowing stick. A hand or somebody who looks at it brings a little.
The bright edge around it on a screen comes from build_kit_outlines.py, which has to run after this one.
"""
import importlib
import math
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)       # an open editor would keep the old version
import round_lib
importlib.reload(round_lib)
from kit_lib import TEXTURES, custom, lib, mel, new_material, report, static_mesh
from round_lib import Round

KINDS = unreal.CustomMaterialOutputType
ALWAYS = 99999                  # as `size`: a part that no LOD leaves out
KNOB, KNOT, TOP = 4.2, 5.6, 66.0
STRAND, TWIST, TURN = 0.235, 0.245, 2.7         # radius of a strand, how far it is from the middle, cm for one turn

# `At` in the space of the mesh. Highlight: 0.4 in focus, 1 held, see AStratumControl
LOOK = '''
const float r = length(At.xy);
const float2 around = float2(atan2(At.y, At.x) / 6.2832, At.z);
const float knob = 1.0 - smoothstep(4.0, 4.3, At.z);
const float3 noise = Texture2DSample(Clouds, CloudsSampler, around * float2(1.0, 0.11) + 0.13).rgb;
const float3 grain = Texture2DSample(Clouds, CloudsSampler, float2(around.x * 2.0 + 0.4 * noise.g, around.y * 0.02)).rgb;
// Cotton that was white once. Grey from the dust, and brown where hands are
const float hands = 1.0 - smoothstep(5.0, 24.0, At.z);
float3 cotton = lerp(float3(0.200, 0.176, 0.142), float3(0.105, 0.078, 0.052), 0.75 * hands + 0.35 * (noise.r - 0.5));
const float deep = smoothstep(0.16, 0.46, r);
cotton *= (0.25 + 0.75 * deep) * (0.8 + 0.4 * noise.b);
// Dark wood, polished by the same hands at its thickest place
float3 wood = lerp(float3(0.046, 0.024, 0.012), float3(0.135, 0.072, 0.034), smoothstep(0.35, 0.68, grain.r)) * (0.8 + 0.4 * noise.g);
const float groove = smoothstep(0.10, 0.22, abs(At.z - 2.2)) * smoothstep(0.10, 0.22, abs(At.z + 2.2));
wood *= 0.35 + 0.65 * groove;
const float3 color = lerp(cotton, wood, knob);
Rough = lerp(0.95, 0.42 + 0.2 * noise.r, knob);
Shade = lerp(deep, groove, knob);
const float focus = saturate(Highlight / 0.4), held = saturate((Highlight - 0.4) / 0.6);
const float rim = pow(1.0 - saturate(dot(normalize(N), V)), 3.0);
Glow = (color + 0.02) * Warm * (0.022 + focus * (0.10 + 0.55 * rim) + 0.20 * held);
return color;
'''


def look():
    mat, node = new_material('M_Cell_Cord')
    clouds = lib.load_asset(f'{TEXTURES}/T_Noise') if lib.does_asset_exist(f'{TEXTURES}/T_Noise') else None
    if not clouds:
        raise RuntimeError('T_Noise is missing. Run build_surfaces.py first.')
    more = []
    for key in ('Rough', 'Shade', 'Glow'):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', KINDS.CMOT_FLOAT3 if key == 'Glow' else KINDS.CMOT_FLOAT1)
        more.append(output)
    skin = custom(node, LOOK, KINDS.CMOT_FLOAT3, more,
                  At=(node(unreal.MaterialExpressionLocalPosition, -1000, 0), ''), N=(node(unreal.MaterialExpressionVertexNormalWS, -1000, 200), ''), V=(node(unreal.MaterialExpressionCameraVectorWS, -1000, 300), ''),
                  Warm=(node(unreal.MaterialExpressionConstant3Vector, -1000, 400, constant=unreal.LinearColor(1.0, 0.62, 0.32, 1)), ''),
                  Highlight=(node(unreal.MaterialExpressionScalarParameter, -1000, 500, parameter_name='Highlight', default_value=0.0, use_custom_primitive_data=True, primitive_data_index=0), ''),
                  Clouds=(node(unreal.MaterialExpressionTextureObject, -1000, 600, texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
    for output, target in (('', 'BASE_COLOR'), ('Rough', 'ROUGHNESS'), ('Shade', 'AMBIENT_OCCLUSION'), ('Glow', 'EMISSIVE_COLOR')):
        if not mel.connect_material_property(skin, output, getattr(unreal.MaterialProperty, f'MP_{target}')):
            raise RuntimeError(f'M_Cell_Cord: {output or "result"} was not connected to {target}')
    mel.connect_material_property(node(unreal.MaterialExpressionConstant, -300, 300, r=0.3), '', unreal.MaterialProperty.MP_SPECULAR)
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError('M_Cell_Cord: ' + ' | '.join(errors)[:1500])
    return mat


def cord():
    s = Round()
    steps = round((TOP - KNOT) / 0.45)
    for k in range(3):
        way = []
        for i in range(steps + 1):
            z = KNOT + (TOP - KNOT) * i / steps
            a = math.tau * (z / TURN + k / 3)
            way.append((TWIST * math.cos(a), TWIST * math.sin(a), z))
        s.path(way, STRAND, 6, size=ALWAYS)
    s.lathe(0, 0, 0, [(0.0, KNOB - 0.1), (0.5, KNOB - 0.05), (0.92, KNOB + 0.4), (0.95, KNOB + 0.85), (0.6, KNOB + 1.35), (0.3, KNOB + 1.6)], 12, smooth=True, size=ALWAYS)      # the knot
    # As large as before, a hand closes around it
    profile = [(0.0, -4.2)] + [(2.1 * math.sin(math.radians(a)) + 0.25, -4.2 * math.cos(math.radians(a))) for a in range(12, 169, 12)] + [(0.45, 4.2), (0.0, 4.15)]
    s.lathe(0, 0, 0, profile, 24, smooth=True, size=ALWAYS)
    return s


meshes = {'SM_Cell_Cord': static_mesh('SM_Cell_Cord', cord(), look(), Round().box(0, 0, 8, 9, 9, 34), lods=False)}      # the collision is larger than it looks, a hand finds it
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
settings = sms.get_lod_build_settings(meshes['SM_Cell_Cord'], 0)
settings.set_editor_property('distance_field_resolution_scale', 0.0)
settings.set_editor_property('bGenerateLightmapUVs', False)
sms.set_lod_build_settings(meshes['SM_Cell_Cord'], 0, settings)
lib.save_loaded_asset(meshes['SM_Cell_Cord'])
RESULT = report(meshes)
