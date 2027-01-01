"""Shared by build_kit.py and build_kit_demo.py: materials, the Shape builder and writing meshes with LODs. Units are cm."""
import math
import random

import unreal

# Small chamfers on the edges of LOD 0, for parts that ask for one with `bevel`. They catch the light, but a box then has
# 44 triangles instead of 12. Measure with Tools/run_benchmark.ps1 in stereo after turning this on.
BEVELS = True

FOLDER = '/Game/Stratum/Greybox'
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
prims = unreal.GeometryScript_Primitives
QUERIES = unreal.GeometryScript_MeshQueries
CENTER = unreal.GeometryScriptPrimitiveOriginMode.CENTER
OPTIONS = unreal.GeometryScriptPrimitiveOptions()


# --- Materials ---------------------------------------------------------------

# Handles and buttons can be found in the dark, but have to keep their form there: the glow comes from above and a bit from one side, as if it was
# light. Under the hand (Amount 0.4) mostly the rim gets bright, pressed (1.0) everything
CONTROL = '''
float form = 0.18 + 0.82 * saturate(0.62 * (0.5 + 0.5 * Normal.z) + 0.38 * (0.5 + 0.5 * dot(Normal, float3(0.83, 0.55, 0.0))));
form *= form;
float rim = pow(1.0 - saturate(dot(Normal, View)), 2.2);
float rest = 0.12 * form;
float near = 0.20 * form + 1.5 * rim;
float held = 0.90 * form + 1.5 * rim;
return Color * (Amount < 0.4 ? lerp(rest, near, Amount / 0.4) : lerp(near, held, (Amount - 0.4) / 0.6));
'''


def custom(node, code, output, outputs=(), preamble='', **inputs):
    """HLSL node. `inputs` maps names to (expression, output name)."""
    n = node(unreal.MaterialExpressionCustom, -500, 900)
    pins = []
    for key in inputs:
        pin = unreal.CustomInput()
        pin.set_editor_property('input_name', key)
        pins.append(pin)
    n.set_editor_property('inputs', pins)
    n.set_editor_property('output_type', output)
    n.set_editor_property('additional_outputs', list(outputs))
    n.set_editor_property('preamble', preamble)
    n.set_editor_property('code', code)
    for key, (source, pin) in inputs.items():
        if not mel.connect_material_expressions(source, pin, n, key):
            raise RuntimeError(f'Custom node: input {key} was not connected')
    return n


# For the unlit materials of what is far away: fields of 26 x 9 m, each a little darker or brighter, so a flat side of 300 m gets a size. `n`: normal, `Pos`: in the world.
# Every border is as soft as a pixel, and a field smaller than about 4 pixels is gone, so nothing glitters. Leaves a factor in `field`
COURSES = '''
#define FAR_TONE(c) frac(sin(dot(c, float2(12.9898, 78.233))) * 43758.5453)
float2 grid = float2(abs(n.x) > abs(n.y) ? Pos.y : Pos.x, Pos.z) / float2(2600.0, 900.0);
float2 pixel = max(fwidth(grid), 0.0001);
float2 cell = floor(grid + 0.5 * pixel);
float2 part = saturate((grid + 0.5 * pixel - cell) / pixel);
float tone = lerp(lerp(FAR_TONE(cell - 1.0), FAR_TONE(cell - float2(0.0, 1.0)), part.x), lerp(FAR_TONE(cell - float2(1.0, 0.0)), FAR_TONE(cell), part.x), part.y);
float field = lerp(1.0, lerp(0.74, 1.16, tone), saturate((0.27 - max(pixel.x, pixel.y)) / 0.15) * step(abs(n.z), 0.7));
'''


def new_material(name, **props):
    """An empty material and a function that adds nodes to it. For materials that share nothing with material() below."""
    path = f'{FOLDER}/{name}'
    if lib.does_asset_exist(path):
        mat = lib.load_asset(path)
        mel.delete_all_material_expressions(mat)
    else:
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    for key, value in props.items():
        mat.set_editor_property(key, value)

    def node(cls, x, y, **values):
        n = mel.create_material_expression(mat, cls, x, y)
        for key, value in values.items():
            n.set_editor_property(key, value)
        return n

    return mat, node


def existing(name):
    """A material or mesh that build_kit.py made."""
    asset = lib.load_asset(f'{FOLDER}/{name}') if lib.does_asset_exist(f'{FOLDER}/{name}') else None
    if not asset:
        raise RuntimeError(f'{name} is missing. Run build_kit.py first.')
    return asset


# Dark grooves across a walkway: 5 cm wide, every 20 cm, on the top side only. UVs are in meters. The share of a groove
# inside each pixel is computed exactly, so the pattern turns into its average in the distance instead of flickering or popping.
SLATS = '''
if (Normal.z < 0.9 || abs(UV.y) > 1.9) return 1.0;
const float Period = 0.2, Width = 0.05;
float x = UV.x - 0.075;
float w = max(abs(ddx(x)) + abs(ddy(x)), 0.0005);
float2 e = float2(x - 0.5 * w, x + 0.5 * w) / Period;
float2 i = floor(e) * Width + min(frac(e) * Period, Width);
return 1.0 - 0.65 * saturate((i.y - i.x) / w);
'''


# Darkens edges where surfaces meet. It asks the engine's distance map of the scene how much room there is above the surface,
# so unlike screen-space ambient occlusion it also dims lamp light and looks the same in both eyes. Only near the camera.
# `Unused` makes the engine keep the distance map up to date. The compiler drops it.
OCCLUSION = '''
const float Range = 3000.0;
float3 p = Parameters.WorldPosition_CamRelative;
float fade = saturate((Range - length(p)) / (0.5 * Range));
BRANCH if (fade <= 0.0) return 1.0;
float3 n = normalize(Parameters.TangentToWorld[2]);
float small = saturate(GetDistanceToNearestSurfaceGlobal(p + n * 30.0) / 26.0);
float large = saturate(GetDistanceToNearestSurfaceGlobal(p + n * 110.0) / 100.0);
return 1.0 - 0.8 * fade * (1.0 - (0.5 * small + 0.5 * large));
'''


# Textures from build_textures.py. They are mapped by position along the main axis of each face, so the meshes need no UVs.
# `Part` is random per part of a wall panel (vertex color), `Instance` per instance. Nothing may repeat visibly:
# - Concrete (`Slabs` > 0): every 2 m slab between the joints is one of 16 in the texture, mirrored, on floors also turned.
# - Metal and paint: patches of about 1 m show different places of the texture.
# - Large stains come from two layers of clouds with sizes and angles that never line up again.
SURFACE_FUNCTIONS = '''
float3 SurfaceRand(float2 cell, float2 seed, int salt)
{
    uint3 v = uint3(int3(int2(cell), int(seed.x * 256.0 + seed.y) * 8 + salt)) * 1664525u + 1013904223u;
    v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
    v ^= v >> 16u;
    v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
    return float3(v & 0xffffffu) / 16777216.0;
}
'''
SURFACE = '''
const float3 WorldPos = Parameters.WorldPosition_CamRelative;
float3 N = normalize(Parameters.TangentToWorld[2]);
// Beveled edges are turned by exactly 45 degrees. Without the factors, every pixel there would choose at random and flicker.
float3 facing = cross(ddx(Pos), ddy(Pos));
float3 face = abs(facing) * float3(1.06, 1.0, 1.12);
float wall = 1.0;
float2 p;
if (face.z >= max(face.x, face.y)) { p = Pos.xy; wall = 0.0; }
else if (face.x >= face.y) p = float2(Pos.y, -Pos.z);
else p = float2(Pos.x, -Pos.z);
// Two walls across from each other would be mirror images
if ((face.z >= max(face.x, face.y) ? facing.z : face.x >= face.y ? facing.x : facing.y) > 0.0) p += wall > 0.0 ? float2(437.0, 0.0) : float2(437.0, 291.0);
float2 dx = ddx(p), dy = ddy(p);

// Relief of wall panels (blue is how far the part sticks out, in 2 m). In the distance the sides of its parts are only a few pixels wide,
// and every small step would swap bright and dark ones: the wall glitters. So the sides slowly take over direction and shade of the front.
float flatten = 0.0;
if (Relief.b < 0.8)
{
    float pixel = 2.0 * length(WorldPos) * ResolvedView.ViewSizeAndInvSize.z / ResolvedView.ViewToClip[0][0];      // in cm
    flatten = FlattenMost * smoothstep(FlattenFrom, FlattenTo, pixel / max(200.0 * pow(abs(Relief.b), 2.2), 1.0));       // stored as sRGB
    // `Outward` comes from the vertex shader. Derivatives are wrong in the pixels at an edge, and here nearly all pixels are at one.
    // The side towards the viewer: something thin with parts on both sides would be black from behind.
    N = normalize(lerp(N, normalize(dot(Outward, WorldPos) > 0.0 ? -Outward : Outward), flatten));
}
// Whole numbers, because the last digits differ between pixels
float2 seed = floor(float2(Instance, Part) * 255.0 + 0.5);
p += 1000.0 * SurfaceRand(0.0, seed, 0).xy;

// The only thing left in the distance
float3 clouds = Texture2DSample(Clouds, CloudsSampler, p / 2900.0).rgb;
float3 clouds2 = Texture2DSample(Clouds, CloudsSampler, float2(0.8 * p.x - 0.6 * p.y, 0.6 * p.x + 0.8 * p.y) / 7300.0).rgb;
float broad = lerp(0.66, 1.34, 0.5 * (clouds.r + clouds2.g));

// How far everything finer is seen is up to the player, `Reach` is the factor (see walls_reach). Most of the picture is further away than 60 m, so it costs time.
float3 bc = 1.0;
float3 m = float3(1.0, Dull, 0.12);
Normal = N;
float dist = length(WorldPos);
REACH
float near = saturate((6000.0 * reach.x - dist) / (2500.0 * reach.x));
float seen = saturate((13000.0 * reach.y - dist) / (6000.0 * reach.y));      // What has a color is seen from further away than what has a relief
BRANCH if (seen > 0.0)
{
    float2 uv;
    float3 fineColor, fine, t = float3(0.0, 0.0, 1.0);
    if (Slabs > 0.0)
    {
        float2 g = p * Slabs / Tile;
        float2 cell = floor(g);
        float2 f = g - cell - 0.5;
        float3 how = SurfaceRand(cell, seed, 1);
        float3 which = SurfaceRand(cell, seed, 2);
        // Dirt runs down, so slabs on walls are only mirrored
        float2 flip = float2(how.x < 0.5 ? -1.0 : 1.0, how.y < 0.5 && wall == 0.0 ? -1.0 : 1.0);
        f *= flip; dx *= flip; dy *= flip;
        if (how.z < 0.5 && wall == 0.0) { f = f.yx; dx = dx.yx; dy = dy.yx; }
        uv = (floor(which.xy * Slabs) + f + 0.5) / Slabs;
        float2 gx = dx / Tile, gy = dy / Tile;
        fineColor = 2.0 * Texture2DSampleGrad(BC, BCSampler, uv, gx, gy).rgb * lerp(0.9, 1.1, which.z);
        fine = Texture2DSampleGrad(M, MSampler, uv, gx, gy).rgb;
        BRANCH if (near > 0.0) t = UnpackNormalMap(Texture2DSampleGrad(NM, NMSampler, uv, gx, gy)).xyz;
    }
    else
    {
        // The level of a cloud decides which place of the texture shows. Only the borders between two places need both.
        uv = p / Tile;
        float2 gx = dx / Tile, gy = dy / Tile;
        float level = 10.0 * Texture2DSampleGrad(Clouds, CloudsSampler, p / 1600.0, dx / 1600.0, dy / 1600.0).b;
        float place = floor(level);
        float mix = smoothstep(0.35, 0.65, level - place);
        float2 here = uv + SurfaceRand(place + (mix >= 1.0 ? 1.0 : 0.0), seed, 1).xy;
        fineColor = 2.0 * Texture2DSampleGrad(BC, BCSampler, here, gx, gy).rgb;
        fine = Texture2DSampleGrad(M, MSampler, here, gx, gy).rgb;
        BRANCH if (near > 0.0) t = UnpackNormalMap(Texture2DSampleGrad(NM, NMSampler, here, gx, gy)).xyz;
        BRANCH if (mix > 0.0 && mix < 1.0)
        {
            float2 there = uv + SurfaceRand(place + 1.0, seed, 1).xy;
            float3 fine2 = Texture2DSampleGrad(M, MSampler, there, gx, gy).rgb;
            // Rust wins over clean metal, so it keeps its sharp outline
            mix = saturate(mix + 4.0 * mix * (1.0 - mix) * 0.5 * (fine2.b - fine.b));
            fineColor = lerp(fineColor, 2.0 * Texture2DSampleGrad(BC, BCSampler, there, gx, gy).rgb, mix);
            BRANCH if (near > 0.0) t = lerp(t, UnpackNormalMap(Texture2DSampleGrad(NM, NMSampler, there, gx, gy)).xyz, mix);
            fine = lerp(fine, fine2, mix);
        }
        // Rust is stronger in some places than in others
        fine.b *= lerp(0.65, 1.0, smoothstep(0.38, 0.52, 0.5 * (clouds.g + clouds2.r)));
    }
    BOOST
    bc = lerp(bc, fineColor, seen);
    fine.g = lerp(fine.g, Dull, saturate((dist - 1500.0) / 3000.0));
    m = float3(lerp(m.r, fine.r, seen), lerp(m.g, fine.g, near), lerp(m.b, fine.b, seen));

    float3 a = cross(ddy(WorldPos), N), b = cross(N, ddx(WorldPos));
    float3 T = a * dx.x + b * dy.x, B = a * dx.y + b * dy.y;
    float scale = rsqrt(max(max(dot(T, T), dot(B, B)), 1e-12));
    Normal = normalize((T * t.x + B * t.y) * scale * near * Bump + N * t.z);
}

float3 color = Tint * bc * broad * lerp(0.8, 1.2, frac(Part * 3.7));
Rough = m.g;
Metal = Metallic;
// The shade baked into the relief is multiplied in later, so it is divided out here.
Cavity = m.r * lerp(1.0, 1.0 / max(Relief.r, 0.2), flatten);
if (Rust > 0.0)
{
    color = lerp(color, float3(0.058, 0.033, 0.021) * bc, m.b * Rust);
    Metal *= 1.0 - m.b;
}
else
{
    color *= 1.0 - 0.6 * m.b * wall;
    Rough -= 0.18 * m.b * wall;
    // Smooth stains mirror the haze of the next room and then look like torn paint, so little of their difference is left
    Rough = lerp(Rough, Dull, 0.7);
}
return color;
'''
# Size of a pixel, compared to the depth of a part, at which its sides start to flatten and are as flat as they get, and how flat that is
# Rays that hit a wall far away know no size of a pixel and would read the finest texture there, so for them it stays at 60 m
REACH = '''#if defined(RAYHITGROUPSHADER) && RAYHITGROUPSHADER
const float3 reach = 1.0;
#else
const float3 reach = max(Reach.xyz, 0.01);
#endif'''
# Mip maps take away all contrast that is finer than a pixel, so far walls turn grey. What is left of it is made stronger from 15 m on, all of it at 90 m: joints and stains stay about as clear
# as up close. What is strong already, like a hole, hardly changes. Nothing finer is added, so nothing glitters
BOOST = '''const float boost = (reach.z - 1.0) * saturate((dist - 1500.0) / 7500.0);
    const float3 off = fineColor - 1.0;
    fineColor = 1.0 + off * ((1.0 + boost) / (1.0 + 3.0 * boost * abs(off.g)));
    fine.r = 1.0 - (1.0 - fine.r) * ((1.0 + boost) / (1.0 + 3.0 * boost * (1.0 - fine.r)));
    t.xy *= 1.0 + 0.7 * boost;'''
SURFACE = SURFACE.replace('REACH', REACH).replace('BOOST', BOOST)
for key, value in (('FlattenFrom', 0.2), ('FlattenTo', 0.9), ('FlattenMost', 0.85)):
    SURFACE = SURFACE.replace(key, str(value))
TEXTURES = '/Game/Stratum/Textures'


def collection(**vectors):
    """MPC_Stratum: values that the game tells many materials at once, by StratumLampLink.cpp and StratumBounce.cpp. An existing one only gets what it lacks."""
    path = f'{FOLDER}/MPC_Stratum'
    if lib.does_asset_exist(path):
        found = lib.load_asset(path)
    else:
        found = unreal.AssetToolsHelpers.get_asset_tools().create_asset('MPC_Stratum', FOLDER, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    rows = list(found.get_editor_property('vector_parameters'))
    there = {str(row.get_editor_property('parameter_name')) for row in rows}
    for name, value in vectors.items():
        if name not in there:
            row = unreal.CollectionVectorParameter()
            row.set_editor_property('parameter_name', name)
            row.set_editor_property('default_value', unreal.LinearColor(*value))
            rows.append(row)
    if len(rows) != len(there):
        found.set_editor_property('vector_parameters', rows)
        lib.save_loaded_asset(found)
    return found


def walls_reach(node):
    """How far away walls keep their relief (x) and the colors of their texture (y), as a factor for 60 and 130 m, and how much stronger their contrast gets there (z).
    From "Distant detail" in the menu, see StratumLampLink.cpp."""
    return node(unreal.MaterialExpressionCollectionParameter, -1000, 2900, collection=collection(WallReach=(1, 1, 1, 0)), parameter_name='WallReach'), ''


def surface(node, name, tile, slabs, tint, roughness, metallic, rust, bump, world):
    """Adds the textures to a material. Outputs: color, Normal (world space), Rough, Metal, Cavity."""
    def texture(suffix, sampler, y):
        asset = lib.load_asset(f'{TEXTURES}/T_{suffix}')
        if not asset:
            raise RuntimeError(f'T_{suffix} is missing. Run build_textures.py first.')
        return node(unreal.MaterialExpressionTextureObject, -1000, y, texture=asset, sampler_type=sampler), ''

    if world:   # blocks are scaled, so their own position cannot be used
        position = node(unreal.MaterialExpressionTruncateLWC, -1000, 1700)
        mel.connect_material_expressions(node(unreal.MaterialExpressionWorldPosition, -1200, 1700), '', position, '')
    else:       # the vertex shader has it for free, the pixel shader would have to load the instance transform
        position = node(unreal.MaterialExpressionVertexInterpolator, -1000, 1700)
        if not mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1200, 1700), '', position, ''):
            raise RuntimeError('Local position was not connected')

    # Where the front of a wall panel points
    outward = node(unreal.MaterialExpressionConstant3Vector, -1400, 1600, constant=unreal.LinearColor(1, 0, 0, 1))
    if not world:
        turned = node(unreal.MaterialExpressionTransform, -1200, 1600, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                      transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        passed = node(unreal.MaterialExpressionVertexInterpolator, -1000, 1600)
        if not (mel.connect_material_expressions(outward, '', turned, '') and mel.connect_material_expressions(turned, '', passed, '')):
            raise RuntimeError('The direction of the wall was not connected')
        outward = passed

    def number(value, y):
        return node(unreal.MaterialExpressionConstant, -1000, y, r=value), ''

    outputs = []
    for key, kind in (('Normal', 'FLOAT3'), ('Rough', 'FLOAT1'), ('Metal', 'FLOAT1'), ('Cavity', 'FLOAT1')):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', getattr(unreal.CustomMaterialOutputType, f'CMOT_{kind}'))
        outputs.append(output)
    samplers = unreal.MaterialSamplerType
    return custom(node, SURFACE, unreal.CustomMaterialOutputType.CMOT_FLOAT3, outputs, SURFACE_FUNCTIONS,
                  Pos=(position, ''), Tint=(tint, ''), Tile=number(tile, 1800), Slabs=number(slabs, 1825), Metallic=number(metallic, 1850), Dull=number(roughness, 1875),
                  Rust=number(1.0 if rust else 0.0, 1900), Bump=number(bump, 1950),
                  Instance=(node(unreal.MaterialExpressionPerInstanceRandom, -1000, 2000), ''),
                  Part=(node(unreal.MaterialExpressionVertexColor, -1000, 2050), 'G'), Relief=(node(unreal.MaterialExpressionVertexColor, -1000, 2075), ''), Outward=(outward, ''),
                  BC=texture(f'{name}_BC', samplers.SAMPLERTYPE_COLOR, 2100), M=texture(f'{name}_M', samplers.SAMPLERTYPE_LINEAR_COLOR, 2300),
                  NM=texture(f'{name}_N', samplers.SAMPLERTYPE_NORMAL, 2500),
                  Clouds=texture('Noise', samplers.SAMPLERTYPE_LINEAR_COLOR, 2700), Reach=walls_reach(node))


def material(name, color, roughness, metallic=0.0, emissive=None, highlight=None, unlit=False, slats=False,
             texture=None, tile=200.0, slabs=0, rust=False, bump=1.0, world=False):
    path = f'{FOLDER}/{name}'
    if lib.does_asset_exist(path):
        mat = lib.load_asset(path)
        mel.delete_all_material_expressions(mat)
    else:
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property('used_with_instanced_static_meshes', True)
    mat.set_editor_property('used_with_nanite', True)

    if unlit:
        mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
        mat.set_editor_property('two_sided', True)

    def node(cls, x, y, **props):
        n = mel.create_material_expression(mat, cls, x, y)
        for key, value in props.items():
            n.set_editor_property(key, value)
        return n

    base = node(unreal.MaterialExpressionConstant3Vector, -600, 0, constant=unreal.LinearColor(*color, 1))
    # Every instance gets its own shade, so repetition reads as built structure.
    shade = node(unreal.MaterialExpressionLinearInterpolate, -400, 150, const_a=0.6, const_b=1.0)
    mel.connect_material_expressions(node(unreal.MaterialExpressionPerInstanceRandom, -600, 200), '', shade, 'Alpha')
    mul = node(unreal.MaterialExpressionMultiply, -200, 0)
    mel.connect_material_expressions(base, '', mul, 'A')
    mel.connect_material_expressions(shade, '', mul, 'B')
    mat.set_editor_property('tangent_space_normal', not texture)
    if texture:
        look = mul = surface(node, texture, tile, slabs, mul, roughness, metallic, rust, bump, world)
    if slats:
        groove = custom(node, SLATS, unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                        UV=(node(unreal.MaterialExpressionTextureCoordinate, -800, 900), ''),
                        Normal=(node(unreal.MaterialExpressionVertexNormalWS, -800, 1000), ''))
        base, mul = mul, node(unreal.MaterialExpressionMultiply, -50, 0)
        mel.connect_material_expressions(base, '', mul, 'A')
        mel.connect_material_expressions(groove, '', mul, 'B')
    if not unlit:
        near = node(unreal.MaterialExpressionDistanceToNearestSurface, -800, 1200)
        mel.connect_material_expressions(node(unreal.MaterialExpressionWorldPosition, -1000, 1200), '', near, '')
        room = custom(node, OCCLUSION, unreal.CustomMaterialOutputType.CMOT_FLOAT1, Unused=(near, ''))
        # Baked into the mesh by Shape.mesh() for small relief. White everywhere else.
        relief = node(unreal.MaterialExpressionVertexColor, -500, 1300)
        occlusion = node(unreal.MaterialExpressionMultiply, -250, 1200)
        mel.connect_material_expressions(room, '', occlusion, 'A')
        if not mel.connect_material_expressions(relief, 'R', occlusion, 'B'):
            raise RuntimeError('Vertex color was not connected')
        if texture:
            deep = node(unreal.MaterialExpressionMultiply, -150, 1300)
            mel.connect_material_expressions(occlusion, '', deep, 'A')
            mel.connect_material_expressions(look, 'Cavity', deep, 'B')
            occlusion = deep
        base, mul = mul, node(unreal.MaterialExpressionMultiply, 100, 0)
        mel.connect_material_expressions(base, '', mul, 'A')
        mel.connect_material_expressions(occlusion, '', mul, 'B')
        shine = node(unreal.MaterialExpressionMultiply, 100, 200, const_b=0.5)
        mel.connect_material_expressions(occlusion, '', shine, 'A')
        if slats:
            both = node(unreal.MaterialExpressionMultiply, 200, 250)
            mel.connect_material_expressions(shine, '', both, 'A')
            mel.connect_material_expressions(groove, '', both, 'B')
            shine = both
        mel.connect_material_property(shine, '', unreal.MaterialProperty.MP_SPECULAR)
    mel.connect_material_property(mul, '', unreal.MaterialProperty.MP_BASE_COLOR)
    if texture:
        for output, prop in (('Normal', 'NORMAL'), ('Rough', 'ROUGHNESS'), ('Metal', 'METALLIC')):
            if not mel.connect_material_property(look, output, getattr(unreal.MaterialProperty, f'MP_{prop}')):
                raise RuntimeError(f'{name}: {output} was not connected')
    else:
        mel.connect_material_property(node(unreal.MaterialExpressionConstant, -200, 300, r=roughness), '', unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(node(unreal.MaterialExpressionConstant, -200, 400, r=metallic), '', unreal.MaterialProperty.MP_METALLIC)

    if emissive:
        glow = node(unreal.MaterialExpressionConstant3Vector, -400, 500, constant=unreal.LinearColor(*emissive, 1))
        mel.connect_material_property(glow, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    if highlight:
        # Driven by AStratumControl through custom primitive data 0.
        amount = node(unreal.MaterialExpressionScalarParameter, -600, 650, parameter_name='Highlight', default_value=0.0,
                      use_custom_primitive_data=True, primitive_data_index=0)
        shaded = custom(node, CONTROL, unreal.CustomMaterialOutputType.CMOT_FLOAT3, Amount=(amount, ''),
                        Color=(node(unreal.MaterialExpressionConstant3Vector, -800, 520, constant=unreal.LinearColor(*highlight, 1)), ''),
                        Normal=(node(unreal.MaterialExpressionVertexNormalWS, -800, 700), ''), View=(node(unreal.MaterialExpressionCameraVectorWS, -800, 800), ''))
        mel.connect_material_property(shaded, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


# Glow inside an ellipsoid, thickest in the middle and gone at its surface. The amount along the view ray has an exact formula,
# so there are no layers to see and both eyes agree. `Haze.a` favors the upper end, `Noise` breaks it up into slow wisps.
HAZE = '''
float3 ro = Cam / 50.0;
float3 ray = Pix / 50.0 - ro;
float len = length(ray);
float3 rd = ray / len;
float b = dot(rd, ro);
float3 q = ro - b * rd;             // closest point of the ray to the center
float k = 1.0 - dot(q, q);
if (k <= 0.0) return 0.0;
float h = sqrt(k);
float s1 = max(-h, b);
float s2 = min(h, b + len * SceneZ / PixZ);
if (s2 <= s1) return 0.0;
float d = 0.75 * (k * (s2 - s1) - (s2 * s2 * s2 - s1 * s1 * s1) / 3.0);
d *= k * k;                         // no visible rim
if (Noise < 0.0) d *= pow(k, -Noise);   // around lamps, where even that reads as a disc
float up = saturate(0.5 + 0.25 * (2.0 * q.z + rd.z * (s1 + s2)));
d *= lerp(1.0, up * up, Top);
if (Noise > 0.0)
{
    // Two samples along the ray, four octaves each. The rotation keeps the octaves from lining up.
    const float3x3 Turn = float3x3(0.0, 1.62, 1.21, -1.62, 0.73, -0.97, -1.21, -0.97, 1.29);
    float n = 0.0;
    for (int i = 1; i <= 2; i++)
    {
        float3 p = (q + rd * lerp(s1, s2, i / 3.0)) * Size + float3(0.021, 0.013, -0.017) * Time + Size;
        p += 0.7 * sin(p.yzx * 0.8);
        float a = 0.5;
        for (int o = 0; o < 4; o++)
        {
            n += a * dot(sin(p), cos(p.yzx));
            p = mul(Turn, p) + 1.7;
            a *= 0.55;
        }
    }
    d *= lerp(1.0, 1.6 * smoothstep(-0.9, 1.3, n), Noise);
}
// Only the outside is drawn, so it fades before the camera gets in.
return d * saturate((length(ro) - 1.0) * 3.0);
'''


def haze_material(name):
    path = f'{FOLDER}/{name}'
    if lib.does_asset_exist(path):
        mat = lib.load_asset(path)
        mel.delete_all_material_expressions(mat)
    else:
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    for key, value in {
        'shading_model': unreal.MaterialShadingModel.MSM_UNLIT,
        'blend_mode': unreal.BlendMode.BLEND_ADDITIVE,
        # The only translucency pass that is drawn with MSAA. After DOF, everything in front of haze gets jagged edges.
        'translucency_pass': unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF,
        'use_translucency_vertex_fog': False,
    }.items():
        mat.set_editor_property(key, value)

    def node(cls, x, y, **props):
        n = mel.create_material_expression(mat, cls, x, y)
        for key, value in props.items():
            n.set_editor_property(key, value)
        return n

    def local(cls, y):
        n = node(unreal.MaterialExpressionTransformPosition, -900, y,
                 transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD,
                 transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
        mel.connect_material_expressions(node(cls, -1200, y), '', n, '')
        return n

    color = node(unreal.MaterialExpressionVectorParameter, -900, 400, parameter_name='Haze',
                 use_custom_primitive_data=True, primitive_data_index=0)
    amount = custom(node, HAZE, unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                    Cam=(local(unreal.MaterialExpressionCameraPositionWS, 0), ''),
                    Pix=(local(unreal.MaterialExpressionWorldPosition, 150), ''),
                    SceneZ=(node(unreal.MaterialExpressionSceneDepth, -900, 250), ''),
                    PixZ=(node(unreal.MaterialExpressionPixelDepth, -900, 320), ''),
                    Top=(color, 'A'),
                    Noise=(node(unreal.MaterialExpressionScalarParameter, -900, 650, parameter_name='Noise',
                                use_custom_primitive_data=True, primitive_data_index=4), ''),
                    Size=(node(unreal.MaterialExpressionScalarParameter, -900, 750, parameter_name='NoiseSize',
                               use_custom_primitive_data=True, primitive_data_index=5), ''),
                    Time=(node(unreal.MaterialExpressionTime, -900, 850), ''))
    glow = node(unreal.MaterialExpressionMultiply, -200, 400)
    mel.connect_material_expressions(color, '', glow, 'A')
    mel.connect_material_expressions(amount, '', glow, 'B')
    mel.connect_material_property(glow, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


WALL_LIGHT = """
// The wall behind this pixel of the card, in the directions of the lamp: X out of the wall, Y along the lamp, Z up. From the depth, so its real relief is lit
float3 ray = -Toward;
float along = (SceneZ - PixZ) / max(dot(ray, ResolvedView.ViewForward), 0.05);
float3 look = float3(dot(ray, normalize(AxisX)), dot(ray, normalize(AxisY)), dot(ray, normalize(AxisZ)));
float3 p = float3(0.0, Card.y, Card.z) + along * look;
float3 n = cross(ddx(p), ddy(p));
n = normalize(dot(n, look) > 0.0 ? -n : n + float3(1e-5, 0.0, 0.0));
float cell = length(ddx(p)) + length(ddy(p));        // how much wall one pixel covers
n = normalize(lerp(n, float3(1.0, 0.0, 0.0), saturate((cell - 25.0) / 60.0)));        // far away the relief is finer than a pixel
// A soft light in front of the lamp for the whole wall, and the lamp itself for what is right behind it
float3 wide = float3(OUT, clamp(p.y, -450.0, 450.0), -60.0) - p;
float3 close = float3(150.0, clamp(p.y, -480.0, 480.0), -20.0) - p;
float2 aside = wide.yz;
float light = saturate(0.08 + 0.92 * dot(n, normalize(wide))) * 0.8 / (1.0 + dot(aside, aside) / (0.36 * OUT * OUT))        // a long tail instead of an edge
            + CORE * saturate(0.15 + 0.85 * dot(n, normalize(close))) * 40000.0 / (dot(close, close) + 15000.0);
float2 reach = float2(p.y / 1700.0, p.z / (p.z > 0.0 ? 1100.0 : 1900.0));
float2 edge = float2(Card.y / 1700.0, Card.z / (Card.z > 0.0 ? 1100.0 : 1900.0));
float fade = saturate(1.0 - dot(reach, reach));
fade *= lerp(1.0, fade, 0.6) * saturate(4.0 - 4.0 * dot(edge, edge)) * saturate(1.0 + along / 20.0);
float tone = Texture2DSampleLevel(Tone, ToneSampler, p.yz / 410.0, log2(max(PixZ, 100.0) / 260.0)).g;
// Plates of the wall in a large scale, so that from afar it is a wall that is lit and not a cloud. Every lamp sees another part of the texture
float large = Texture2DSampleLevel(Tone, ToneSampler, p.yz / float2(3900.0, 2700.0) + Instance * 7.3, log2(max(cell, 1.0) / 1.5)).g;
float plates = frac(sin(dot(floor((p.yz + Instance * 9000.0) / float2(420.0, 260.0)), float2(12.9898, 78.233))) * 43758.5);
plates = lerp(0.62, 1.2, plates);
return COLOR * light * fade * lerp(1.0, 0.45 + 2.6 * tone, 0.7) * lerp(1.0, (0.3 + 3.2 * large) * plates, saturate((cell - 6.0) / 24.0)) * lerp(0.75, 1.1, Instance);
"""


def wall_light_material(name, color, out=600.0, core=1.6, tone='T_Concrete_BC', dims=False):
    """The light of a large lamp on the wall behind it, without a light: for a card of 34 x 30 m, 120 behind the lamp (SM_Shaft_Glow). Several add up.
    `dims`: custom data 0 of the instance says how bright it is, see AStratumLastLamps."""
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, used_with_instanced_static_meshes=True,
                             translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF, use_translucency_vertex_fog=False)

    def passed(source, y):
        n = node(unreal.MaterialExpressionVertexInterpolator, -900, y)
        mel.connect_material_expressions(source, '', n, '')
        return n, ''

    def axis(vector, y):
        turn = node(unreal.MaterialExpressionTransform, -1100, y, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE,
                    transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        mel.connect_material_expressions(node(unreal.MaterialExpressionConstant3Vector, -1300, y, constant=unreal.LinearColor(*vector)), '', turn, '')
        return passed(turn, y)

    light = custom(node, WALL_LIGHT.replace('COLOR', 'float3({:.4f}, {:.4f}, {:.4f})'.format(*color)).replace('OUT', f'{out:.1f}').replace('CORE', f'{core:.3f}'), unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                   Card=passed(node(unreal.MaterialExpressionLocalPosition, -1100, 0), 0), AxisX=axis((1, 0, 0), 100), AxisY=axis((0, 1, 0), 200), AxisZ=axis((0, 0, 1), 300),
                   Toward=(node(unreal.MaterialExpressionCameraVectorWS, -900, 400), ''), SceneZ=(node(unreal.MaterialExpressionSceneDepth, -900, 500), ''),
                   PixZ=(node(unreal.MaterialExpressionPixelDepth, -900, 600), ''), Instance=(node(unreal.MaterialExpressionPerInstanceRandom, -900, 700), ''),
                   Tone=(node(unreal.MaterialExpressionTextureObject, -900, 800, texture=lib.load_asset(f'/Game/Stratum/Textures/{tone}'),
                              sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), ''))
    if dims:
        whole, light = light, node(unreal.MaterialExpressionMultiply, -200, 0)
        mel.connect_material_expressions(whole, '', light, 'A')
        mel.connect_material_expressions(passed(node(unreal.MaterialExpressionPerInstanceCustomData, -1100, 900, data_index=0, const_default_value=1.0), 900)[0], '', light, 'B')
    mel.connect_material_property(light, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


# --- Meshes ------------------------------------------------------------------

def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def sub(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def unit(a):
    length = math.sqrt(dot(a, a)) or 1.0
    return a[0] / length, a[1] / length, a[2] / length


def append_buffers(m, vertices, normals, triangles, *uvs):
    """Adds plain lists of tuples to a mesh. Triangles are turned so that they face the way their normals point.
    `uvs`: one list per UV channel."""
    turned = []
    for a, b, c in triangles:
        # Unreal is left-handed, see VectorUtil::Normal
        face = cross(sub(vertices[c], vertices[a]), sub(vertices[b], vertices[a]))
        if dot(face, face) < 1e-12:
            continue
        side = dot(face, normals[a]) + dot(face, normals[b]) + dot(face, normals[c])
        turned.append((a, b, c) if side >= 0 else (a, c, b))
    buffers = unreal.GeometryScriptSimpleMeshBuffers()
    buffers.set_editor_property('Vertices', [unreal.Vector(*v) for v in vertices])
    buffers.set_editor_property('Normals', [unreal.Vector(*n) for n in normals])
    for i, layer in enumerate(uvs or [[(0.0, 0.0)] * len(vertices)]):
        buffers.set_editor_property(f'UV{i}', [unreal.Vector2D(*uv) for uv in layer])
    buffers.set_editor_property('Triangles', [unreal.IntVector(*t) for t in turned])
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(m, buffers)


def append_beveled_box(m, transform, size, bevel, grain=None):
    """A box with chamfered edges. The bevel shares the vertices of the faces, so it is shaded round and needs no more vertices.
    `grain`: a number for a box of wood. Its UVs are then in meters with U along its longest side, as M_Wood wants them, and no two boxes show the same piece."""
    half = [s / 2 for s in size]
    b = min(bevel, 0.3 * min(size))
    vertices, normals, index, uvs = [], [], {}, []
    long = max(range(3), key=lambda k: size[k])
    for axis in range(3):
        for side in (-1, 1):
            for u in (-1, 1):
                for v in (-1, 1):
                    signs = [0, 0, 0]
                    signs[axis], signs[(axis + 1) % 3], signs[(axis + 2) % 3] = side, u, v
                    at = [s * (h if i == axis else h - b) for i, (s, h) in enumerate(zip(signs, half))]
                    normal = [side if i == axis else 0 for i in range(3)]
                    index[(axis, *signs)] = len(vertices)
                    if grain is not None:
                        start, across = random.Random(grain).uniform(0, 300), [k for k in range(3) if k != long]
                        with_it, over_it = (at[long], at[across[0]] + 0.7 * at[across[1]]) if axis != long else (0.1 * at[across[0]], at[across[1]])       # its ends show where it was cut
                        uvs.append(((with_it + start) / 100, (over_it + 1.7 * start) / 100))
                    p = unreal.MathLibrary.transform_location(transform, unreal.Vector(*at))
                    n = unreal.MathLibrary.transform_direction(transform, unreal.Vector(*normal))
                    vertices.append((p.x, p.y, p.z))
                    normals.append((n.x, n.y, n.z))
    triangles = []
    for axis in range(3):
        other, third = (axis + 1) % 3, (axis + 2) % 3

        def corner(face, a, o, t):
            signs = [0, 0, 0]
            signs[axis], signs[other], signs[third] = a, o, t
            return index[(face, *signs)]

        for side in (-1, 1):    # the two faces across this axis
            q = [corner(axis, side, o, t) for o, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            triangles += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
        for o in (-1, 1):       # the four edges along this axis
            for t in (-1, 1):
                q = [corner(other, -1, o, t), corner(other, 1, o, t), corner(third, 1, o, t), corner(third, -1, o, t)]
                triangles += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                triangles.append(tuple(index[(axis, x, y, z)] for axis in range(3)))
    append_buffers(m, vertices, normals, triangles, *([uvs] if uvs else []))


class Shape:
    """Collects boxes and cylinders, given by their center.

    `size` is how far a part sticks out in cm. It decides at which distance the part may disappear.
    Without it, the thinnest side counts.
    """

    def __init__(self, relief=False):
        self.parts = []
        self.boxes = []         # straight ones, for shared_planes()
        self.relief = relief    # parts stick out along +X and get darker towards the surface they sit on
        self.grain = False      # made of wood, static_mesh() sets it

    def box(self, x, y, z, sx, sy, sz, pitch=0.0, yaw=0.0, roll=0.0, size=None, bevel=0.0):
        """`bevel` is the width of the chamfer in cm. It shows only near the camera and only while BEVELS is on."""
        turned = yaw % 180 != 0
        place, sides = [x, y, z], [sy, sx, sz] if turned else [sx, sy, sz]
        straight = not pitch and not roll and yaw % 90 == 0
        if straight:
            self.boxes.append((place, sides))       # separate() changes them

        number = len(self.parts)

        def build(m, error):
            t = unreal.Transform(location=place, rotation=unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))
            a, b, c = (sides[1], sides[0], sides[2]) if turned else sides
            if self.grain or BEVELS and bevel and error == 0:
                append_beveled_box(m, t, (a, b, c), bevel if BEVELS and bevel and error == 0 else 0.0, number if self.grain else None)
            else:
                prims.append_box(m, OPTIONS, t, a, b, c, 0, 0, 0, CENTER)

        self.parts.append((size or min(sx, sy, sz), build))
        return self

    def tube(self, x, y, z, radius, length, sides=16, pitch=0.0, yaw=0.0, roll=0.0, size=None):
        t = unreal.Transform(location=[x, y, z], rotation=unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))

        def build(m, error):
            # A polygon with n sides is off by r * (1 - cos(pi / n)).
            n = next((n for n in (4, 6, 8, 12, 16) if n < sides and radius * (1 - math.cos(math.pi / n)) < error), sides)
            prims.append_cylinder(m, OPTIONS, t, radius, length, n, 0, radius > 4 * error, CENTER)        # a hub without its ends would be a hole from afar

        self.parts.append((size or radius * 2, build))
        return self

    def path(self, points, radius, sides=10, size=None):
        """A round tube along a list of points, for cables and ropes. The ends are closed.
        U is how far along it in radii and V once around it, as M_Rope_Wire wants them. Wood: both in meters."""
        def build(m, error):
            n = next((n for n in (4, 6, 8) if n < sides and radius * (1 - math.cos(math.pi / n)) < error), sides)
            vertices, normals, triangles, caps, uvs = [], [], [], [], []
            up = (0.0, 0.0, 1.0)
            last, gone, unit_u, unit_v = len(points) - 1, 0.0, *((100.0, math.tau * radius / 100) if self.grain else (radius, 1.0))
            for i, p in enumerate(points):
                along = unit(sub(points[min(i + 1, last)], points[max(i - 1, 0)]))
                if i == 0 and abs(along[2]) > 0.9:
                    up = (1.0, 0.0, 0.0)
                right = unit(cross(up, along))
                up = unit(cross(along, right))      # carried along, so the tube does not twist
                ring = [tuple(right[k] * math.cos(a) + up[k] * math.sin(a) for k in range(3))
                        for a in (math.tau * j / n for j in range(n + 1))]                  # the first one twice, for the seam of the texture
                vertices += [tuple(p[k] + radius * r[k] for k in range(3)) for r in ring]
                normals += ring
                gone += math.dist(p, points[i - 1]) if i else 0.0
                uvs += [(gone / unit_u, unit_v * j / n) for j in range(n + 1)]
                if i:
                    for j in range(n):
                        a = (i - 1) * (n + 1) + j
                        triangles += [(a, a + 1, a + n + 2), (a, a + n + 2, a + n + 1)]
                if i in (0, last):
                    caps.append((vertices[-n - 1:-1], along if i else (-along[0], -along[1], -along[2]), gone / unit_u))
            for rim, cap, at in caps:
                first = len(vertices)
                vertices += rim
                normals += [cap] * n
                uvs += [(at, unit_v * j / n) for j in range(n)]
                triangles += [(first, first + j, first + j + 1) for j in range(1, n - 1)]
            append_buffers(m, vertices, normals, triangles, uvs)

        self.parts.append((size or radius * 2, build))
        return self

    def lathe(self, x, y, z, profile, sides=16, smooth=False, size=None):
        """Turns a list of (radius, height) around the Z axis. Going up means facing outwards, going down inwards."""
        def build(m, error):
            widest = max(r for r, _ in profile)
            n = next((n for n in (6, 8, 12) if n < sides and widest * (1 - math.cos(math.pi / n)) < error), sides)
            slopes = [unit((b[1] - a[1], a[0] - b[0], 0.0))[:2] for a, b in zip(profile, profile[1:])]
            vertices, normals, triangles = [], [], []
            for i, (a, b) in enumerate(zip(profile, profile[1:])):
                ends = [slopes[i], slopes[i]]
                if smooth:
                    for k, other in ((0, i - 1), (1, i + 1)):
                        if 0 <= other < len(slopes):
                            ends[k] = unit((slopes[i][0] + slopes[other][0], slopes[i][1] + slopes[other][1], 0.0))[:2]
                first = len(vertices)
                for j in range(n):
                    c, s = math.cos(math.tau * j / n), math.sin(math.tau * j / n)
                    for (r, h), (out, up) in zip((a, b), ends):
                        vertices.append((x + r * c, y + r * s, z + h))
                        normals.append((out * c, out * s, up))
                    p, q = first + 2 * j, first + 2 * ((j + 1) % n)
                    triangles += [(p, q, q + 1), (p, q + 1, p + 1)]
            append_buffers(m, vertices, normals, triangles)

        self.parts.append((size or 2 * max(r for r, _ in profile), build))
        return self

    def sheet(self, columns, rows, point, size=1000.0):
        """A single-sided surface facing up. `point(u, v)` returns (x, y, z) for u and v from 0 to 1."""
        def build(m, error):
            nu, nv = (columns, rows) if error < 1.0 else (max(columns // 3, 2), max(rows // 3, 2))
            grid = [[point(i / nu, j / nv) for j in range(nv + 1)] for i in range(nu + 1)]
            vertices, normals, triangles = [], [], []
            for i in range(nu + 1):
                for j in range(nv + 1):
                    du = sub(grid[min(i + 1, nu)][j], grid[max(i - 1, 0)][j])
                    dv = sub(grid[i][min(j + 1, nv)], grid[i][max(j - 1, 0)])
                    n = unit(cross(du, dv))
                    vertices.append(grid[i][j])
                    normals.append(n if n[2] >= 0 else (-n[0], -n[1], -n[2]))
                    if i and j:
                        d = i * (nv + 1) + j
                        a, b, c = d - nv - 2, d - nv - 1, d - 1
                        triangles += [(a, b, d), (a, d, c)]
            append_buffers(m, vertices, normals, triangles)

        self.parts.append((size, build))
        return self

    def shared_planes(self, tolerance=0.2):
        """Places where two boxes show a face in the same plane, which would flicker (z-fighting): (point, axis, side, box, other box)"""
        found = []
        low = [[c[k] - s[k] / 2 for k in range(3)] for c, s in self.boxes]
        high = [[c[k] + s[k] / 2 for k in range(3)] for c, s in self.boxes]
        for axis in range(3):
            u, v = (k for k in range(3) if k != axis)
            through = {}                    # height of a plane: the boxes that reach through it. Without it a shape of 7000 boxes takes an hour
            for sign, side in ((-1, low), (1, high)):
                order = sorted(range(len(self.boxes)), key=lambda i: side[i][axis])
                for n, i in enumerate(order):
                    for j in order[n + 1:]:
                        if side[j][axis] - side[i][axis] > tolerance:
                            break
                        area = [(max(low[i][k], low[j][k]), min(high[i][k], high[j][k])) for k in (u, v)]
                        if any(b - a < 0.5 for a, b in area):
                            continue
                        at, ((u0, u1), (v0, v1)) = side[j if sign > 0 else i][axis] + sign * 0.3, area
                        if at not in through:
                            through[at] = [b for b in range(len(self.boxes)) if low[b][axis] < at < high[b][axis]]
                        near = [b for b in through[at] if low[b][u] < u1 and high[b][u] > u0 and low[b][v] < v1 and high[b][v] > v0]
                        # Hidden if every tried point in front of the shared area is inside another box
                        for p, q in ((p, q) for p in (0.03, 0.27, 0.5, 0.73, 0.97) for q in (0.03, 0.27, 0.5, 0.73, 0.97)):
                            point = [0.0] * 3
                            point[axis] = at
                            point[u], point[v] = (a + (b - a) * t for (a, b), t in zip(area, (p, q)))
                            if not any(all(low[b][k] < point[k] < high[b][k] for k in range(3)) for b in near):
                                found.append(([round(c, 1) for c in point], axis, sign, i, j))
                                break
        return found

    def separate(self):
        """Moves such faces apart by some millimeters: the smaller box gets shorter. Returns what could not be fixed."""
        for step in (0.6, 0.9, 1.3, 1.7, 2.2):
            found = self.shared_planes()
            moved = set()
            for _, axis, sign, i, j in found:
                box = min(i, j, key=lambda b: math.prod(s for k, s in enumerate(self.boxes[b][1]) if k != axis))
                if (box, axis, sign) in moved:
                    continue
                moved.add((box, axis, sign))
                place, sides = self.boxes[box]
                by = min(step, 0.3 * sides[axis])
                sides[axis] -= by
                place[axis] -= sign * by / 2
            if not found:
                break
        return self.shared_planes()

    def mesh(self, error=0.0, meters=False):
        """The shape without parts smaller than `error` in cm. The first part always stays."""
        m = unreal.new_object(unreal.DynamicMesh)
        shades = []
        for i, (size, build) in enumerate(self.parts):
            if i == 0 or size >= error:
                build(m, error)
                if self.relief:
                    x = [QUERIES.get_vertex_position(m, v)[0].x for v in range(len(shades), QUERIES.get_vertex_count(m))]
                    low, high = min(x), max(x)
                    part = random.Random(i).random()    # the same in every LOD
                    depth = min((high - low) / 200, 0.5)
                    shades += [(0.8 if i == 0 else 0.4 + 0.6 * ((v - low) / (high - low)) ** 0.7, part, depth) for v in x]
        if self.relief:
            colors = unreal.GeometryScript_List.convert_array_to_color_list([unreal.LinearColor(s, part, depth, 1) for s, part, depth in shades])
            unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(m, colors)
        if meters:
            # UVs are the position from above, in meters.
            unreal.GeometryScript_UVs.set_mesh_u_vs_from_planar_projection(
                m, 0, unreal.Transform(scale=[100, 100, 100]), unreal.GeometryScriptMeshSelection())
        return m


# Screen sizes at which LOD 1 to 6 start, and the size in cm of about 1.5 pixels in the headset at 1 m distance.
SCREEN_SIZES = [0.35, 0.2, 0.12, 0.08, 0.055, 0.035]
PIXELS_AT_1M = 0.128
LOD_SCALE = 3.0         # InstanceLODDistanceScale in AStratumInstancedMesh
PROJECTION = 0.78       # of the headset


WOODEN = {'M_Wood', 'M_Dawn_Wood'}          # materials with a grain along the UVs


def static_mesh(name, shape, mat, collision=None, lods=True, thin=0.0, meters=False, lod_scale=LOD_SCALE):
    """`thin`: parts at least this size stay until the last LOD, for railings. `lod_scale`: 1 for meshes that are placed
    one by one and not through AStratumInstancedMesh, because then the LODs start closer to the camera."""
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    path = f'{FOLDER}/{name}'
    if isinstance(shape, Shape) and mat and str(mat.get_name()) in WOODEN:
        shape.grain = True
    shared = shape.separate()
    if shared:
        unreal.log_warning(f'Stratum {name}: {len(shared)} shared planes, for example at {[s[0] for s in shared[:4]]}')
    if lib.does_asset_exist(path):
        mesh = lib.load_asset(path)
        sms.remove_lods(mesh)
        write_lod(mesh, shape.mesh(meters=meters), 0)
    else:
        options = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        options.set_editor_property('enable_nanite', False)
        result = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(shape.mesh(meters=meters), path, options)
        mesh = result[0] if isinstance(result, tuple) else result
    mesh.set_material(0, mat)

    collision_options = unreal.GeometryScriptCollisionFromMeshOptions()
    collision_options.set_editor_property('method', unreal.GeometryScriptCollisionGenerationMethod.CONVEX_HULLS)
    if collision:
        unreal.GeometryScript_Collision.set_static_mesh_collision_from_mesh(collision.mesh(), mesh, collision_options)

    if lods:
        radius = mesh.get_bounds().sphere_radius / 100
        for i, screen_size in enumerate(SCREEN_SIZES):
            distance = PROJECTION * radius / screen_size * lod_scale
            error = distance * PIXELS_AT_1M
            if thin and i < len(SCREEN_SIZES) - 1:
                error = min(error, thin)
            write_lod(mesh, shape.mesh(error, meters), i + 1)
        if not sms.set_lod_screen_sizes(mesh, [1.0] + SCREEN_SIZES):
            raise RuntimeError(f'{name}: LOD screen sizes were not set')
    lib.save_loaded_asset(mesh)
    return mesh


def write_lod(mesh, source, index):
    result = unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
        source, mesh, unreal.GeometryScriptCopyMeshToAssetOptions(), unreal.GeometryScriptMeshWriteLOD(lod_index=index))
    if unreal.GeometryScriptOutcomePins.FAILURE in (result if isinstance(result, tuple) else (result,)):
        raise RuntimeError(f'{mesh.get_name()}: writing LOD {index} failed')


def report(meshes):
    """Triangles per LOD and collision shapes, for RESULT."""
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    return {name: {'lods': [m.get_num_triangles(i) for i in range(m.get_num_lods())],
                   'collision': sms.get_convex_collision_count(m) + sms.get_simple_collision_count(m)} for name, m in meshes.items()}
