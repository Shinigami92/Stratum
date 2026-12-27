"""Light that bounces (Source/Stratum/World/StratumBounce.h): lets all lit materials read it, and takes over what was collected in the halls.

    Tools/run_scripts.sh build_bounce        Tools/run_scripts.sh runs it after every kit by itself, because a kit writes its materials from scratch
    Tools/bake_bounce.sh <hall+hall|all>     collects the light of halls again

Only touches materials that do not have it yet, or have an older version of the code below. -Again does all of them.
"""
import os

import unreal
from kit_lib import custom, lib, mel

FOLDER = '/Game/Stratum/Greybox'
VOLUMES = '/Game/Stratum/Bounce'
SIZE = (64, 64, 32)                     # UStratumBounce::MaxSize. Red, green and blue lie above each other in one texture
MARK = 'Light that bounces'
# w: how much light comes from all sides, xyz: where from. Size.w is 0 outside of the halls, then all of it is skipped
CODE = '''
[branch] if (Size.w <= 0.0) return Old;
float3 at = (Pos - Min.xyz + N * Min.w * 0.35) / Min.w;
float3 edge = saturate(min(at + 1.0, Size.xyz - at));
float part = edge.x * edge.y * edge.z * Size.w;
[branch] if (part <= 0.0) return Old;
at = clamp(at, 0.0, Size.xyz - 1.0) + 0.5;
const float3 texel = 1.0 / float3(%d, %d, %d);
float4 r = Light.SampleLevel(LightSampler, at * texel, 0);
float4 g = Light.SampleLevel(LightSampler, (at + float3(0, 0, %d)) * texel, 0);
float4 b = Light.SampleLevel(LightSampler, (at + float3(0, 0, %d)) * texel, 0);
float3 light = max(0.0, float3(r.w + dot(r.xyz, N), g.w + dot(g.xyz, N), b.w + dot(b.xyz, N)));
return Old + Color * (1.0 - Metal) * light * part;
''' % (SIZE[0], SIZE[1], SIZE[2] * 3, SIZE[2], SIZE[2] * 2)

prop = unreal.MaterialProperty
tools = unreal.AssetToolsHelpers.get_asset_tools()
problems, made, renewed, there = [], [], [], 0


def shared():
    """MPC_Stratum with the two values that say where the hall is. build_surfaces.py keeps rows it does not know."""
    path = f'{FOLDER}/MPC_Stratum'
    found = lib.load_asset(path)
    rows = list(found.get_editor_property('vector_parameters'))
    names = {str(row.get_editor_property('parameter_name')) for row in rows}
    for name, value in (('BounceMin', (0, 0, 0, 1)), ('BounceSize', (2, 2, 2, 0))):
        if name not in names:
            row = unreal.CollectionVectorParameter()
            row.set_editor_property('parameter_name', name)
            row.set_editor_property('default_value', unreal.LinearColor(*value))
            rows.append(row)
    if len(rows) != len(names):
        found.set_editor_property('vector_parameters', rows)
        lib.save_loaded_asset(found)
    return found


def texture():
    path = f'{FOLDER}/RT_Bounce'
    if lib.does_asset_exist(path):
        return lib.load_asset(path)
    target = tools.create_asset('RT_Bounce', FOLDER, unreal.TextureRenderTargetVolume, unreal.TextureRenderTargetVolumeFactoryNew())
    for key, value in (('size_x', SIZE[0]), ('size_y', SIZE[1]), ('size_z', SIZE[2] * 3), ('hdr', True), ('filter', unreal.TextureFilter.TF_BILINEAR)):         # HDR: four half floats
        target.set_editor_property(key, value)
    lib.save_loaded_asset(target)
    return target


def wants(mat):
    """Lit by lamps and solid. What glows, haze and glass stay as they are."""
    return (mat.get_editor_property('material_domain') == unreal.MaterialDomain.MD_SURFACE
            and mat.get_editor_property('blend_mode') in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED)
            and mat.get_editor_property('shading_model') == unreal.MaterialShadingModel.MSM_DEFAULT_LIT
            and not mat.get_editor_property('use_material_attributes'))


def add(mat):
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
        many = isinstance(default, tuple)
        return node(unreal.MaterialExpressionConstant3Vector if many else unreal.MaterialExpressionConstant, 200, 1500,
                    **({'constant': unreal.LinearColor(*default, 1)} if many else {'r': default})), ''

    position = node(unreal.MaterialExpressionTruncateLWC, 0, 1600)
    mel.connect_material_expressions(node(unreal.MaterialExpressionWorldPosition, -200, 1600), '', position, '')
    glow = custom(node, CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3, Pos=(position, ''), N=(node(unreal.MaterialExpressionPixelNormalWS, 0, 1500), ''),
                  Color=before(prop.MP_BASE_COLOR, (0.0, 0.0, 0.0)), Metal=before(prop.MP_METALLIC, 0.0), Old=before(prop.MP_EMISSIVE_COLOR, (0.0, 0.0, 0.0)),
                  Light=(node(unreal.MaterialExpressionTextureObject, 0, 1700, texture=light, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''),
                  Min=(node(unreal.MaterialExpressionCollectionParameter, 0, 1850, collection=values, parameter_name='BounceMin'), ''),
                  Size=(node(unreal.MaterialExpressionCollectionParameter, 0, 1950, collection=values, parameter_name='BounceSize'), ''))
    glow.set_editor_property('description', MARK)
    if not mel.connect_material_property(glow, '', prop.MP_EMISSIVE_COLOR):
        raise RuntimeError('light not connected')


values, light = shared(), texture()
again = '-Again' in unreal.SystemLibrary.get_command_line()
for data in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path('/Game/Stratum', recursive=True):
    if str(data.asset_class_path.asset_name) != 'Material' or '/Trial/' in str(data.package_name):
        continue
    mat = data.get_asset()
    if not mat or not wants(mat):
        continue
    last = mel.get_material_property_input_node(mat, prop.MP_EMISSIVE_COLOR)
    old = isinstance(last, unreal.MaterialExpressionCustom) and last.get_editor_property('description') == MARK
    if old and last.get_editor_property('code') == CODE and not again:
        there += 1
        continue
    try:
        if old:
            last.set_editor_property('code', CODE)
            renewed.append(mat.get_name())
        else:
            add(mat)
            made.append(mat.get_name())
        mel.recompile_material(mat)
        lib.save_loaded_asset(mat)
    except RuntimeError as error:
        problems.append(f'{mat.get_name()}: {error}')

halls = {}
folder = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'Bounce')
line = unreal.SystemLibrary.get_command_line()
if '-Halls=' in line:
    for name in line.split('-Halls=')[1].split()[0].split('+'):
        path = f'{VOLUMES}/DA_Bounce_{name}'
        if lib.does_asset_exist(path):
            hall = lib.load_asset(path)
        else:
            factory = unreal.DataAssetFactory()
            factory.set_editor_property('data_asset_class', unreal.StratumBounceVolume)
            hall = tools.create_asset(f'DA_Bounce_{name}', VOLUMES, unreal.StratumBounceVolume, factory)
        if not hall.read_bake(os.path.join(folder, f'{name}.bin')):
            problems.append(f'{name}: Saved/Bounce/{name}.bin could not be read, or has more points than {SIZE}')
            continue
        lib.save_loaded_asset(hall)
        size = hall.get_editor_property('size')
        halls[name] = (size.x, size.y, size.z)
RESULT = {'problems': problems, 'new': len(made), 'renewed': len(renewed), 'there already': there, 'halls': halls, 'materials': made + renewed}
