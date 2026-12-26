"""Only for the trial of indirect light (Source/Stratum/Dev/StratumBounceTrial.h): copies of the materials that also read baked light from a volume. Not part of the game, and not in git.

    stratum.BounceList in a running game writes the materials around the eyes to Saved/Bounce/materials.txt
    Tools/run_scripts.sh build_bounce_trial        copies all of them to Content/Stratum/Trial as MB_<name>
"""
import os

import unreal
from kit_lib import custom, lib, mel

TARGET = '/Game/Stratum/Trial'
# Three textures: how much red, green and blue light comes from all sides (w), and where from (xyz)
READ = '''
float3 size = Size.xyz;
float3 at = (Pos - Min.xyz + N * Min.w * 0.35) / Min.w;
float3 edge = saturate(min(at + 1.0, size - at));
float3 uvw = (clamp(at, 0.0, size - 1.0) + 0.5) / size;
float4 r = Red.SampleLevel(RedSampler, uvw, 0), g = Green.SampleLevel(RedSampler, uvw, 0), b = Blue.SampleLevel(RedSampler, uvw, 0);
float3 light = max(0.0, float3(r.w + dot(r.xyz, N), g.w + dot(g.xyz, N), b.w + dot(b.xyz, N)));
return Old + Color * (1.0 - Metal) * light * Size.w * edge.x * edge.y * edge.z;
'''
problems = []
path = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'Bounce', 'materials.txt')
names = [line.strip() for line in open(path, encoding='utf-8-sig') if line.strip()]
prop = unreal.MaterialProperty
made = 0
for source in names:
    name = 'MB' + source.rsplit('/', 1)[1][1:]
    target = f'{TARGET}/{name}'
    if lib.does_asset_exist(target):
        continue
    mat = lib.duplicate_asset(source, target)
    if not mat:
        problems.append(f'{source} could not be copied')
        continue

    def node(cls, x, y, **values):
        n = mel.create_material_expression(mat, cls, x, y)
        for key, value in values.items():
            n.set_editor_property(key, value)
        return n

    def before(which, default):
        """What the material has there today."""
        n = mel.get_material_property_input_node(mat, which)
        if n:
            return n, mel.get_material_property_input_node_output_name(mat, which)
        return node(unreal.MaterialExpressionConstant3Vector if isinstance(default, tuple) else unreal.MaterialExpressionConstant, 200, 1500,
                    **({'constant': unreal.LinearColor(*default, 1)} if isinstance(default, tuple) else {'r': default})), ''

    position = node(unreal.MaterialExpressionTruncateLWC, 0, 1600)
    mel.connect_material_expressions(node(unreal.MaterialExpressionWorldPosition, -200, 1600), '', position, '')
    empty = lib.load_asset('/Engine/EngineResources/DefaultVolumeTexture')
    kind = unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if empty.get_editor_property('srgb') else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
    textures = {key: (node(unreal.MaterialExpressionTextureObjectParameter, 0, 1700 + 150 * i, parameter_name=f'Bounce{key}', texture=empty, sampler_type=kind), '')
                for i, key in enumerate(('Red', 'Green', 'Blue'))}
    low = node(unreal.MaterialExpressionVectorParameter, 0, 2200, parameter_name='BounceMin', default_value=unreal.LinearColor(0, 0, 0, 1))
    size = node(unreal.MaterialExpressionVectorParameter, 0, 2350, parameter_name='BounceSize', default_value=unreal.LinearColor(2, 2, 2, 0))
    joined = {}
    for key, n in (('Min', low), ('Size', size)):
        both = node(unreal.MaterialExpressionAppendVector, 200, 2200)
        mel.connect_material_expressions(n, '', both, 'A')
        mel.connect_material_expressions(n, 'A', both, 'B')
        joined[key] = (both, '')
    try:
        glow = custom(node, READ, unreal.CustomMaterialOutputType.CMOT_FLOAT3, Pos=(position, ''), N=(node(unreal.MaterialExpressionPixelNormalWS, 0, 1500), ''),
                      Color=before(prop.MP_BASE_COLOR, (0.2, 0.2, 0.2)), Metal=before(prop.MP_METALLIC, 0.0), Old=before(prop.MP_EMISSIVE_COLOR, (0.0, 0.0, 0.0)),
                      **textures, **joined)
        if not mel.connect_material_property(glow, '', prop.MP_EMISSIVE_COLOR):
            raise RuntimeError('light not connected')
        mel.recompile_material(mat)
        lib.save_loaded_asset(mat)
        made += 1
    except RuntimeError as error:
        problems.append(f'{name}: {error}')
RESULT = {'problems': problems, 'made': made, 'of': len(names)}
