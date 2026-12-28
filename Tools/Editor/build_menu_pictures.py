"""The two dark pictures for the page "Set the brightness" and the material that shows them, see UStratumGraphics::ShowPictures.

The pictures come from the game itself, as the light of the scene before exposure and colors:
    PAWNS=Flat MAP=L_Strata Tools/run_route.sh Menu_Pictures Tools/menu_pictures.txt
    Tools/run_scripts.sh build_menu_pictures
"""
import os

import unreal

import kit_lib

FOLDER = '/Game/Stratum/UI'
SOURCE = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'RouteTests/Menu_Pictures_Flat_'     # and the number of the part
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary

# The maps have a fixed exposure of 2 stops, and the pictures were taken before it
EXPOSURE = 4.0
# Black around the pictures, so nothing beside them changes how dark they look
CODE = '''
float2 a = (UV - UpperPlace.xy) / max(UpperPlace.zw - UpperPlace.xy, 0.0001);
float2 b = (UV - LowerPlace.xy) / max(LowerPlace.zw - LowerPlace.xy, 0.0001);
float3 upper = Texture2DSample(Upper, UpperSampler, saturate(a)).rgb;
float3 lower = Texture2DSample(Lower, LowerSampler, saturate(b)).rgb;
return (all(a == saturate(a)) ? upper : all(b == saturate(b)) ? lower : 0.0) * Exposure;
'''


def picture(name):
    file = f'{SOURCE}{1 if name == "Upper" else 2}/{name}.exr'
    if not os.path.exists(file):
        raise RuntimeError(f'{file} is missing, see the top of this file')
    task = unreal.AssetImportTask()
    task.filename, task.destination_path, task.destination_name = file, FOLDER, f'T_Menu_{name}'
    task.automated = task.replace_existing = task.replace_existing_settings = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = lib.load_asset(f'{FOLDER}/T_Menu_{name}')
    texture.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_HDR_COMPRESSED)
    texture.set_editor_property('srgb', False)
    texture.set_editor_property('never_stream', True)               # it is looked at right after it was loaded
    texture.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP)
    texture.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
    lib.save_loaded_asset(texture)
    return texture


def material(textures):
    name = 'M_Menu_Pictures'
    path = f'{FOLDER}/{name}'
    mat = lib.load_asset(path) if lib.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property('material_domain', unreal.MaterialDomain.MD_POST_PROCESS)
    mat.set_editor_property('blendable_location', unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_BLOOM)

    def node(cls, x, y, **values):
        n = mel.create_material_expression(mat, cls, x, y)
        for key, value in values.items():
            n.set_editor_property(key, value)
        return n

    inputs = {'UV': (node(unreal.MaterialExpressionScreenPosition, -900, 0), 'ViewportUV')}
    for i, (side, texture) in enumerate(textures.items()):
        inputs[f'{side}Place'] = (node(unreal.MaterialExpressionVectorParameter, -900, 200 + 400 * i, parameter_name=f'{side}Place',
                                       default_value=unreal.LinearColor(0.55, 0.05 + 0.46 * i, 0.97, 0.49 + 0.46 * i)), 'RGBA')
        inputs[side] = (node(unreal.MaterialExpressionTextureObjectParameter, -900, 400 + 400 * i, parameter_name=side, texture=texture,
                             sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), '')
    inputs['Exposure'] = (node(unreal.MaterialExpressionConstant, -900, 1000, r=EXPOSURE), '')
    color = kit_lib.custom(node, CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3, **inputs)
    mel.connect_material_property(color, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


textures = {side: picture(side) for side in ('Upper', 'Lower')}
material(textures)
RESULT = {side: (t.blueprint_get_size_x(), t.blueprint_get_size_y()) for side, t in textures.items()}
