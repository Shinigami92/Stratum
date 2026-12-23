"""Builds the greybox materials and meshes in /Game/Stratum/Greybox. Units are cm. Safe to run again."""
import math
import random

import unreal

FOLDER = '/Game/Stratum/Greybox'
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
prims = unreal.GeometryScript_Primitives
QUERIES = unreal.GeometryScript_MeshQueries
CENTER = unreal.GeometryScriptPrimitiveOriginMode.CENTER
OPTIONS = unreal.GeometryScriptPrimitiveOptions()


# --- Materials ---------------------------------------------------------------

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
const float3 N = normalize(Parameters.TangentToWorld[2]);
float3 face = abs(cross(ddx(Pos), ddy(Pos)));
float wall = 1.0;
float2 p;
if (face.z >= max(face.x, face.y)) { p = Pos.xy; wall = 0.0; }
else if (face.x >= face.y) p = float2(Pos.y, -Pos.z);
else p = float2(Pos.x, -Pos.z);
float2 dx = ddx(p), dy = ddy(p);
// Whole numbers, because the last digits differ between pixels
float2 seed = floor(float2(Instance, Part) * 255.0 + 0.5);
p += 1000.0 * SurfaceRand(0.0, seed, 0).xy;

// The only thing left in the distance
float3 clouds = Texture2DSample(Clouds, CloudsSampler, p / 2900.0).rgb;
float3 clouds2 = Texture2DSample(Clouds, CloudsSampler, float2(0.8 * p.x - 0.6 * p.y, 0.6 * p.x + 0.8 * p.y) / 7300.0).rgb;
float broad = lerp(0.66, 1.34, 0.5 * (clouds.r + clouds2.g));

// Everything finer is gone after 60 m. Most of the picture is further away than that.
float3 bc = 1.0;
float3 m = float3(1.0, Dull, 0.12);
Normal = N;
float dist = length(WorldPos);
float near = saturate((6000.0 - dist) / 2500.0);
BRANCH if (near > 0.0)
{
    float2 uv;
    float3 fineColor, fine, t;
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
        t = UnpackNormalMap(Texture2DSampleGrad(NM, NMSampler, uv, gx, gy)).xyz;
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
        t = UnpackNormalMap(Texture2DSampleGrad(NM, NMSampler, here, gx, gy)).xyz;
        BRANCH if (mix > 0.0 && mix < 1.0)
        {
            float2 there = uv + SurfaceRand(place + 1.0, seed, 1).xy;
            float3 fine2 = Texture2DSampleGrad(M, MSampler, there, gx, gy).rgb;
            // Rust wins over clean metal, so it keeps its sharp outline
            mix = saturate(mix + 4.0 * mix * (1.0 - mix) * 0.5 * (fine2.b - fine.b));
            fineColor = lerp(fineColor, 2.0 * Texture2DSampleGrad(BC, BCSampler, there, gx, gy).rgb, mix);
            t = lerp(t, UnpackNormalMap(Texture2DSampleGrad(NM, NMSampler, there, gx, gy)).xyz, mix);
            fine = lerp(fine, fine2, mix);
        }
        // Rust is stronger in some places than in others
        fine.b *= lerp(0.65, 1.0, smoothstep(0.38, 0.52, 0.5 * (clouds.g + clouds2.r)));
    }
    bc = lerp(bc, fineColor, near);
    fine.g = lerp(fine.g, Dull, saturate((dist - 1500.0) / 3000.0));
    m = lerp(m, fine, near);

    float3 a = cross(ddy(WorldPos), N), b = cross(N, ddx(WorldPos));
    float3 T = a * dx.x + b * dy.x, B = a * dx.y + b * dy.y;
    float scale = rsqrt(max(max(dot(T, T), dot(B, B)), 1e-12));
    Normal = normalize((T * t.x + B * t.y) * scale * near * Bump + N * t.z);
}

float3 color = Tint * bc * broad * lerp(0.8, 1.2, frac(Part * 3.7));
Rough = m.g;
Metal = Metallic;
Cavity = m.r;
if (Rust > 0.0)
{
    color = lerp(color, float3(0.058, 0.033, 0.021) * bc, m.b * Rust);
    Metal *= 1.0 - m.b;
}
else
{
    color *= 1.0 - 0.6 * m.b * wall;
    Rough -= 0.18 * m.b * wall;
}
return color;
'''
TEXTURES = '/Game/Stratum/Textures'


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
                  Part=(node(unreal.MaterialExpressionVertexColor, -1000, 2050), 'G'),
                  BC=texture(f'{name}_BC', samplers.SAMPLERTYPE_COLOR, 2100), M=texture(f'{name}_M', samplers.SAMPLERTYPE_LINEAR_COLOR, 2300),
                  NM=texture(f'{name}_N', samplers.SAMPLERTYPE_NORMAL, 2500),
                  Clouds=texture('Noise', samplers.SAMPLERTYPE_LINEAR_COLOR, 2700))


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
        level = node(unreal.MaterialExpressionLinearInterpolate, -400, 650, const_a=0.15, const_b=4.0)
        mel.connect_material_expressions(amount, '', level, 'Alpha')
        glow = node(unreal.MaterialExpressionMultiply, -200, 600)
        mel.connect_material_expressions(node(unreal.MaterialExpressionConstant3Vector, -400, 520, constant=unreal.LinearColor(*highlight, 1)), '', glow, 'A')
        mel.connect_material_expressions(level, '', glow, 'B')
        mel.connect_material_property(glow, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)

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


# --- Meshes ------------------------------------------------------------------

class Shape:
    """Collects boxes and cylinders, given by their center.

    `size` is how far a part sticks out in cm. It decides at which distance the part may disappear.
    Without it, the thinnest side counts.
    """

    def __init__(self, relief=False):
        self.parts = []
        self.relief = relief    # parts stick out along +X and get darker towards the surface they sit on

    def box(self, x, y, z, sx, sy, sz, pitch=0.0, yaw=0.0, roll=0.0, size=None):
        t = unreal.Transform(location=[x, y, z], rotation=unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))
        self.parts.append((size or min(sx, sy, sz), lambda m, e: prims.append_box(m, OPTIONS, t, sx, sy, sz, 0, 0, 0, CENTER)))
        return self

    def tube(self, x, y, z, radius, length, sides=16, pitch=0.0, yaw=0.0, roll=0.0, size=None):
        t = unreal.Transform(location=[x, y, z], rotation=unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))

        def build(m, error):
            # A polygon with n sides is off by r * (1 - cos(pi / n)).
            n = next((n for n in (4, 6, 8, 12, 16) if n < sides and radius * (1 - math.cos(math.pi / n)) < error), sides)
            prims.append_cylinder(m, OPTIONS, t, radius, length, n, 0, error == 0, CENTER)

        self.parts.append((size or radius * 2, build))
        return self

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
                    shades += [(0.8 if i == 0 else 0.4 + 0.6 * ((v - low) / (high - low)) ** 0.7, part) for v in x]
        if self.relief:
            colors = unreal.GeometryScript_List.convert_array_to_color_list([unreal.LinearColor(s, part, 0, 1) for s, part in shades])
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


def static_mesh(name, shape, mat, collision=None, lods=True, thin=0.0, meters=False):
    """`thin`: parts at least this size stay until the last LOD, for railings."""
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    path = f'{FOLDER}/{name}'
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
            distance = PROJECTION * radius / screen_size * LOD_SCALE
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


def wall_panel(seed):
    """10 x 10 m, faces +X, origin at the bottom center."""
    r = random.Random(seed)
    s = Shape(relief=True).box(-50, 0, 500, 100, 1000, 1000)
    for y in (-480, -160, 160, 480):
        s.box(15, y, 500, 30, 40, 1000, size=30)
    for z in (20, 340, 660, 980):
        s.box(10, 0, z, 20, 1000, 36, size=20)
    for _ in range(110):
        w, h, d = r.choice([20, 40, 60, 120, 200]), r.choice([15, 30, 60, 110]), r.uniform(4, 45)
        s.box(d / 2, r.uniform(-500 + w / 2, 500 - w / 2), r.uniform(h / 2, 1000 - h / 2), d, w, h, size=d)
    for _ in range(9):
        s.tube(r.uniform(18, 45), r.uniform(-450, 450), 500, r.choice([5, 9, 14]), 1000, 14)
    for _ in range(4):
        s.tube(r.uniform(20, 50), 0, r.uniform(60, 940), r.choice([6, 12]), 1000, 14, roll=90)
    return s


def mega_block(seed):
    """50 x 50 m, 20 m deep, faces +X, origin at the bottom center of the back."""
    r = random.Random(seed)
    s = Shape().box(900, 0, 2500, 1800, 5000, 5000)
    for _ in range(160):
        w, h, d = r.uniform(150, 1200), r.uniform(80, 900), r.uniform(20, 200)
        s.box(1800 + d / 2, r.uniform(-2500 + w / 2, 2500 - w / 2), r.uniform(h / 2, 5000 - h / 2), d, w, h, size=d)
    for _ in range(60):
        side = r.choice([-1, 1])
        w, h = r.uniform(100, 700), r.uniform(80, 900)
        s.box(r.uniform(w / 2, 1800 - w / 2), side * 2530, r.uniform(h / 2, 5000 - h / 2), w, 60, h)
    return s


def tower_segment(seed):
    """200 x 200 x 100 m, origin at the bottom center."""
    r = random.Random(seed)
    s = Shape().box(0, 0, 5000, 17000, 17000, 10000)
    for z in range(500, 10000, 1000):
        s.box(0, 0, z, 18000, 18000, 180)
    for yaw in (0, 90, 180, 270):
        c, n = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[yaw]
        for _ in range(70):
            w, h, d = r.uniform(400, 3000), r.uniform(300, 4000), r.uniform(200, 1500)
            u, z = r.uniform(-8500 + w / 2, 8500 - w / 2), r.uniform(h / 2, 10000 - h / 2)
            out = 8500 + d / 2
            s.box(c * out - n * u, n * out + c * u, z, d, w, h, yaw=yaw, size=d)
    return s


def walkway(rails):
    """10 m long along +X, 4 m wide, walking surface at z = 0."""
    s = Shape().box(500, 0, -6, 1000, 400, 12)
    for y in (-185, 185):
        s.box(500, y, -35, 1000, 20, 46)
    for x in range(50, 1000, 100):
        s.box(x, 0, -25, 14, 370, 26)
    c = Shape().box(500, 0, -20, 1000, 400, 40)
    if rails:
        for y in (-194, 194):
            for z in (38, 74, 110):
                s.tube(500, y, z, 2.6, 1000, 10, pitch=90)
            for x in range(50, 1000, 100):
                s.box(x, y, 55, 5, 5, 110)
            c.box(500, y, 55, 1000, 10, 110)
    return s, c


def stair():
    """Rises 5 m over 8 m along +X, 3 m wide. Collision is a ramp, so the VR camera does not bob."""
    s, c = Shape(), Shape()
    steps, rise, run = 25, 20.0, 32.0
    for i in range(steps):
        s.box(run * (i + 0.5), 0, rise * (i + 1) - 4, run + 3, 290, 8)
    angle = 32.005
    length = 943.4
    for y in (-150, 150):
        s.box(400, y, 235, length, 10, 40, pitch=angle)
        for h in (55, 110):
            s.tube(400, y, 250 + h, 2.6, length, 10, pitch=angle + 90)
        for x in range(50, 800, 100):
            s.box(x, y, x * 0.625 + 55, 5, 5, 110)
        c.box(400, y, 300, length, 10, 110, pitch=angle)
    c.box(400 + 10 * 0.53, 0, 250 - 10 * 0.848, length, 300, 20, pitch=angle)
    return s, c


def lift():
    """5 x 5 m platform, open towards -X and +X. The frame gives VR players a fixed reference."""
    s = Shape().box(0, 0, -15, 490, 490, 30).box(0, 0, -45, 300, 300, 30)
    c = Shape().box(0, 0, -15, 490, 490, 30)
    for x in range(-230, 240, 20):
        s.box(x, 0, 0.5, 5, 480, 1)
    for x in (-235, 235):
        for y in (-235, 235):
            s.box(x, y, 150, 16, 16, 300)
            c.box(x, y, 150, 16, 16, 300)
    for y in (-235, 235):
        s.box(0, y, 296, 480, 16, 16)
        for z in (30, 70, 110):
            s.box(0, y, z, 480, 5, 5)
        c.box(0, y, 55, 480, 10, 110)
    for x in (-235, 235):
        s.box(x, 0, 296, 16, 480, 16)
    return s, c


def truss():
    """10 m along +X, 3 x 3 m."""
    s = Shape()
    for y in (-150, 150):
        for z in (-150, 150):
            s.box(500, y, z, 1000, 24, 24, size=60)    # always kept, or a distant truss becomes a single line
    for i in range(5):
        x = i * 200 + 100
        for side in (-150, 150):
            s.box(x, side, 0, 14, 14, 300)
            s.box(x, 0, side, 14, 300, 14)
            s.box(x + 100, side, 0, 361, 10, 10, pitch=56.3 * (1 if i % 2 else -1))
    return s


def pipe():
    """10 m along +Z."""
    s = Shape().tube(0, 0, 500, 60, 1000, 28)
    for z in (15, 500, 985):
        s.tube(0, 0, z, 78, 30, 28)
    for i in range(3):
        s.box(-70, 0, 170 + i * 330, 80, 30, 40)
    return s


CONCRETE = {'color': (0.16, 0.165, 0.17), 'roughness': 0.85, 'texture': 'Concrete', 'tile': 800.0, 'slabs': 4}
METAL = {'color': (0.10, 0.105, 0.11), 'roughness': 0.45, 'metallic': 0.6, 'texture': 'Metal', 'tile': 200.0, 'rust': True}
concrete = material('M_Concrete', **CONCRETE)
concrete_block = material('M_Concrete_Block', **CONCRETE, world=True)
metal = material('M_Metal', **METAL)
deck = material('M_Deck', **METAL, slats=True)
door_metal = material('M_Door', (0.22, 0.14, 0.09), 0.5, 0.4, texture='Paint', tile=200.0, rust=True)
# Forward rendering applies fog to surfaces only, so the open background needs one. Black, colored by the fog.
material('M_Backdrop', (0.0, 0.0, 0.0), 1.0, emissive=(0.0, 0.0, 0.0), unlit=True)
light = material('M_Light', (0.0, 0.0, 0.0), 1.0, emissive=(9.0, 11.0, 13.0))
light_warm = material('M_Light_Warm', (0.0, 0.0, 0.0), 1.0, emissive=(13.0, 7.4, 3.2))
haze_material('M_Haze')
control = material('M_Control', (0.05, 0.05, 0.05), 0.4, highlight=(1.0, 0.45, 0.12))

meshes = {}
# Reaches out to the relief, so nobody gets their eyes into it.
wall_hull = Shape().box(-27.5, 0, 500, 145, 1000, 1000)
for i in range(3):
    meshes[f'SM_Wall_{"ABC"[i]}'] = static_mesh(f'SM_Wall_{"ABC"[i]}', wall_panel(10 + i), concrete, wall_hull)
meshes['SM_Mega_A'] = static_mesh('SM_Mega_A', mega_block(31), concrete, Shape().box(900, 0, 2500, 1800, 5000, 5000))
meshes['SM_Mega_B'] = static_mesh('SM_Mega_B', mega_block(32), concrete, Shape().box(900, 0, 2500, 1800, 5000, 5000))
meshes['SM_Tower'] = static_mesh('SM_Tower', tower_segment(41), concrete, Shape().box(0, 0, 5000, 17000, 17000, 10000))
for name, rails in (('SM_Walkway', True), ('SM_Walkway_Open', False)):
    shape, hull = walkway(rails)
    meshes[name] = static_mesh(name, shape, deck, hull, thin=5.0, meters=True)
shape, hull = stair()
meshes['SM_Stair'] = static_mesh('SM_Stair', shape, metal, hull, thin=5.0)
shape, hull = lift()
meshes['SM_Lift'] = static_mesh('SM_Lift', shape, metal, hull, lods=False)
meshes['SM_Truss'] = static_mesh('SM_Truss', truss(), metal, Shape().box(500, 0, 0, 1000, 324, 324), thin=10.0)
meshes['SM_Pipe'] = static_mesh('SM_Pipe', pipe(), metal, Shape().box(0, 0, 500, 120, 120, 1000))
block = Shape().box(0, 0, 0, 100, 100, 100)
meshes['SM_Block'] = static_mesh('SM_Block', block, concrete_block, block, lods=False)
strip = Shape().box(0, 0, 0, 12, 400, 24)
meshes['SM_LightStrip'] = static_mesh('SM_LightStrip', strip, light, strip, lods=False)
meshes['SM_LightStrip_Warm'] = static_mesh('SM_LightStrip_Warm', strip, light_warm, strip, lods=False)
door = Shape().box(0, 0, 175, 24, 300, 350)
for z in range(40, 350, 45):
    door.box(0, 0, z, 34, 280, 12)
meshes['SM_Door'] = static_mesh('SM_Door', door, door_metal, Shape().box(0, 0, 175, 30, 300, 350), lods=False)
button = Shape().box(3, 0, 0, 6, 26, 34).tube(9, 0, 0, 8, 8, 24, pitch=90)
meshes['SM_Button'] = static_mesh('SM_Button', button, control, Shape().box(6, 0, 0, 14, 26, 34), lods=False)

sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
RESULT = {name: {'lods': [m.get_num_triangles(i) for i in range(m.get_num_lods())],
                 'collision': sms.get_convex_collision_count(m) + sms.get_simple_collision_count(m)} for name, m in meshes.items()}
