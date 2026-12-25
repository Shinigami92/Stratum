"""Generates our own PBR textures in /Game/Stratum/Textures. Safe to run again. Needs a GPU, so not with -nullrhi.

Every surface is a height field plus color, written in HLSL and drawn into a render target. All noise repeats at the tile
border, so the textures tile without seams. Per surface:
    T_<Name>_BC   color relative to the material's own color, 0.5 is neutral
    T_<Name>_N    normal, from the height
    T_<Name>_M    R cavities, G roughness, B stains (concrete: streaks running down, metal: rust)
T_Noise holds plain clouds. The materials use it for large differences between places.
V runs downwards on walls. PNG previews go to Saved/Textures.
The surfaces of the single strata are in build_surfaces.py, which uses the functions of this file.
"""
import unreal

FOLDER = '/Game/Stratum/Textures'
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
render = unreal.RenderingLibrary
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

NOISE = '''
float3 Rand(int2 c, int2 period, int seed)
{
    c = ((c % period) + period) % period;
    uint3 v = uint3(c.x, c.y, seed) * 1664525u + 1013904223u;
    v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
    v ^= v >> 16u;
    v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
    return float3(v & 0xffffffu) / 16777215.0;
}

// Gradient noise, about -1 to 1. `period` is the number of cells per tile.
float Noise(float2 uv, int2 period, int seed)
{
    float2 p = uv * period;
    int2 i = int2(floor(p));
    float2 f = p - i;
    float2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    float4 g;
    for (int k = 0; k < 4; k++)
    {
        int2 o = int2(k & 1, k >> 1);
        float a = 6.2831853 * Rand(i + o, period, seed).x;
        g[k] = dot(float2(cos(a), sin(a)), f - o);
    }
    return 1.5 * lerp(lerp(g.x, g.y, u.x), lerp(g.z, g.w, u.x), u.y);
}

float Fbm(float2 uv, int2 period, int octaves, int seed)
{
    float sum = 0.0, a = 0.5;
    for (int o = 0; o < octaves; o++)
    {
        sum += a * Noise(uv, period, seed + o);
        period *= 2;
        a *= 0.5;
    }
    return sum;
}

// Round holes. x: 1 in the middle to 0 at the rim, y: random number of the hole.
float2 Holes(float2 uv, int period, float share, float smallest, float largest, int seed)
{
    float2 p = uv * period;
    int2 i = int2(floor(p));
    float2 best = 0.0;
    for (int y = -1; y <= 1; y++)
    for (int x = -1; x <= 1; x++)
    {
        int2 c = i + int2(x, y);
        float3 r = Rand(c, period, seed);
        float3 s = Rand(c, period, seed + 7);
        if (r.z > share) continue;
        float d = length(p - (c + 0.2 + 0.6 * r.xy)) / lerp(smallest, largest, s.x * s.x);
        if (1.0 - d > best.x) best = float2(1.0 - d, s.y);
    }
    return best;
}

// Distance to the border between cells, in cells. Used for cracks.
float Borders(float2 uv, int period, int seed)
{
    float2 p = uv * period;
    int2 i = int2(floor(p));
    float a = 9.0, b = 9.0;
    for (int y = -1; y <= 1; y++)
    for (int x = -1; x <= 1; x++)
    {
        float d = length(p - (i + int2(x, y) + Rand(i + int2(x, y), period, seed).xy));
        if (d < a) { b = a; a = d; } else if (d < b) { b = d; }
    }
    return b - a;
}

struct Surface { float3 Color; float Height; float Rough; float Cavity; float Stain; };
'''

# Height is in cm, `Tile` is the size of the texture in cm, followed by its size in pixels.
SURFACES = {
    # 4 x 4 slabs of 2 m, each with its own wear. The material shuffles them, which works because the joints hide the change.
    'Concrete': (800.0, 4096, '''
Surface Make(float2 uv)
{
    Surface s;
    int2 plate = int2(floor(uv * 4.0));
    float3 plateRand = Rand(plate, 4, 53);
    float broad = Fbm(uv, 5, 5, 11);
    float mottled = Fbm(uv, 28, 4, 23);
    float grain = Fbm(uv, 440, 3, 31);

    // Air holes from casting, a few big ones and many small ones
    float big = saturate(Holes(uv, 52, 0.10 + 0.35 * plateRand.z, 0.02, 0.075, 41).x * 2.5);
    float small = saturate(Holes(uv, 180, 0.35, 0.05, 0.16, 43).x * 2.0);

    // Joints of the formwork, every 2 m, slightly uneven
    float2 toJoint = abs(frac(uv * 4.0 + 0.5) - 0.5) * 200.0 + 0.25 * Noise(uv, 120, 51);
    float joint = saturate(1.0 - min(toJoint.x, toJoint.y) / 0.7);
    // Four tie holes in every plate
    float2 tie = abs(abs(frac(uv * 4.0) - 0.5) - 0.3) * 200.0;
    float tieHole = saturate((1.9 - length(tie)) * 1.5);

    // Hairline cracks, only in every fourth plate or so
    float2 bent = uv + 0.006 * float2(Fbm(uv, 18, 4, 61), Fbm(uv, 18, 4, 67));
    float crack = saturate(1.0 - Borders(bent, 6, 71) / 0.004) * smoothstep(0.02, 0.22, Fbm(uv, 7, 3, 73) + 0.5 * (Rand(plate, 4, 59).x - 0.6));

    // Where the surface has worn off, sand and stones show
    float worn = smoothstep(0.10, 0.30, broad + 0.5 * mottled + 0.25 * (plateRand.x - 0.5));
    float stones = Holes(uv, 240, 0.8, 0.3, 0.6, 81).x;

    // Dirt that ran down, narrow and long
    float streak = saturate(1.6 * Fbm(uv, int2(80, 2), 4, 91) + 0.9 * Fbm(uv, int2(18, 4), 3, 97) - 0.05 + 0.3 * (Rand(plate, 4, 59).y - 0.5));
    float damp = smoothstep(0.06, 0.30, Fbm(uv + 0.37, 7, 5, 101) + 0.35 * (plateRand.y - 0.6));

    s.Height = 0.10 * mottled + 0.03 * grain - 0.35 * big - 0.15 * small - 0.30 * joint - 0.9 * tieHole - 0.25 * crack
        + worn * (0.10 * saturate(stones * 2.0) - 0.08);
    float tone = 0.5 + 0.16 * broad + 0.16 * mottled + 0.10 * grain + 0.05 * worn * (stones - 0.3);
    tone *= 1.0 - 0.45 * saturate(big + 0.6 * small);
    tone *= 1.0 - 0.55 * max(joint, max(tieHole, crack));
    tone *= 1.0 - 0.20 * damp;
    s.Color = tone * lerp(float3(1.03, 1.0, 0.95), float3(0.95, 1.0, 1.05), saturate(0.5 + broad));
    s.Rough = saturate(0.86 + 0.10 * grain + 0.08 * worn - 0.42 * damp * (1.0 - 0.6 * worn));
    s.Cavity = 1.0 - 0.7 * max(max(big, joint), max(tieHole, crack)) - 0.3 * small;
    s.Stain = streak;
    return s;
}
'''),
    'Metal': (200.0, 2048, '''
Surface Make(float2 uv)
{
    Surface s;
    float broad = Fbm(uv, 3, 5, 211);
    float mottled = Fbm(uv, 24, 4, 223);
    float grain = Fbm(uv, 256, 2, 227);
    // Rolling marks along U and a few scratches
    float rolled = Fbm(uv, int2(4, 300), 2, 229);
    float2 bent = uv + 0.01 * Fbm(uv, 5, 2, 233);
    float scratch = smoothstep(0.62, 0.75, abs(Noise(bent, int2(5, 210), 239))) * smoothstep(0.1, 0.3, Noise(uv, 7, 241));
    scratch = max(scratch, smoothstep(0.62, 0.75, abs(Noise(bent, int2(190, 6), 251))) * smoothstep(0.15, 0.35, Noise(uv, 6, 257)));

    float rust = smoothstep(0.17, 0.35, broad + 0.55 * mottled + 0.15 * grain);
    float pit = saturate(Holes(uv, 130, 0.5, 0.1, 0.4, 263).x * 2.0);
    float spots = saturate(Holes(uv, 48, 0.16, 0.05, 0.22, 269).x * 3.0);
    rust = saturate(max(rust, spots * 0.9));

    s.Height = 0.10 * broad + 0.05 * mottled + 0.010 * rolled - 0.02 * scratch + rust * (0.06 + 0.06 * grain - 0.10 * pit);
    float tone = 0.5 + 0.14 * broad + 0.10 * mottled + 0.10 * rolled + 0.22 * scratch * (1.0 - rust);
    s.Color = tone * (1.0 + rust * 0.5 * (grain + mottled));
    s.Rough = saturate(lerp(0.40 + 0.16 * mottled + 0.10 * rolled + 0.10 * broad - 0.10 * scratch, 0.92, rust));
    s.Cavity = 1.0 - 0.45 * rust * pit;
    s.Stain = rust;
    return s;
}
'''),
    'Paint': (200.0, 2048, '''
Surface Make(float2 uv)
{
    Surface s;
    float broad = Fbm(uv, 3, 5, 311);
    float mottled = Fbm(uv, 20, 5, 317);
    float grain = Fbm(uv, 200, 3, 331);
    // Paint flakes off along ragged borders, bare rusty metal shows
    float flake = broad + 0.75 * mottled + 0.10 * grain;
    float bare = smoothstep(0.235, 0.25, flake);
    float rim = smoothstep(0.17, 0.235, flake) * (1.0 - bare);
    float chips = saturate(Holes(uv + 0.004 * float2(mottled, grain), 60, 0.12, 0.05, 0.25, 337).x * 12.0);
    bare = max(bare, chips);
    // Rust runs down from there
    float run = saturate(1.8 * Fbm(uv, int2(34, 1), 4, 347) + 0.4 * broad - 0.12);
    float orange = Fbm(uv, 150, 2, 353);

    s.Height = 0.09 * (1.0 - bare) + 0.04 * rim + 0.02 * orange * (1.0 - bare) + 0.05 * bare * grain + 0.12 * broad;
    float tone = 0.52 + 0.10 * broad + 0.06 * mottled + 0.04 * grain;
    s.Color = tone * lerp(1.0, 0.75, rim * 0.5);
    s.Rough = saturate(lerp(0.52 + 0.12 * mottled + 0.10 * broad, 0.88 + 0.1 * grain, max(bare, 0.5 * run)));
    s.Cavity = 1.0 - 0.35 * rim;
    s.Stain = saturate(max(bare * (0.85 + 0.3 * grain), 0.55 * run));
    return s;
}
'''),
}

# Three different clouds: R and G for stains, B smooth, to decide which patch of a texture shows
CLOUDS = 'return 0.5 + float3(0.9 * Fbm(UV, 4, 6, 401), 0.9 * Fbm(UV, 5, 6, 409), 0.6 * Fbm(UV, 8, 2, 419));'

OUTPUTS = {
    'BC': 'return Make(UV).Color;',
    'N': '''
float e = 1.0 / Size;
float h = Make(UV).Height;
float2 slope = float2(Make(UV + float2(e, 0)).Height - Make(UV - float2(e, 0)).Height,
                      Make(UV + float2(0, e)).Height - Make(UV - float2(0, e)).Height) / (2.0 * e * Tile);
return 0.5 + 0.5 * normalize(float3(-slope, 1.0));
''',
    'M': 'Surface s = Make(UV); return float3(s.Cavity, s.Rough, s.Stain);',
}
NORMAL = unreal.TextureCompressionSettings.TC_NORMALMAP
COLOR = unreal.TextureCompressionSettings.TC_BC7


def painter(name, functions, body):
    """A temporary material that shows the result of some HLSL."""
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        f'M_Temp_{name}', FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    code = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, -300, 0)
    pin = unreal.CustomInput()
    pin.set_editor_property('input_name', 'UV')
    code.set_editor_property('inputs', [pin])
    code.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    code.set_editor_property('preamble', NOISE + functions)
    code.set_editor_property('code', body)
    mel.connect_material_expressions(mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -600, 0), '', code, 'UV')
    mel.connect_material_property(code, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    # Waits for the shaders. Without it the default material would be drawn.
    if mel.get_statistics(mat).get_editor_property('num_pixel_shader_instructions') <= 0:
        raise RuntimeError(f'{name}: the shader did not compile')
    return mat


def draw(mat, size, texture_format):
    target = render.create_render_target2d(world, size, size, texture_format)
    render.draw_material_to_render_target(world, target, mat)
    return target


def build(name, size, functions, body, compression=COLOR, srgb=False):
    path = f'{FOLDER}/{name}'
    mat = painter(name, functions, body)
    # 8 bits are enough and keep the assets small
    formats = unreal.TextureRenderTargetFormat
    target = draw(mat, size, formats.RTF_RGBA8_SRGB if srgb else formats.RTF_RGBA8)
    if lib.does_asset_exist(path):
        texture = lib.load_asset(path)
        render.convert_render_target_to_texture2d_editor_only(world, target, texture)
    else:
        made = render.render_target_create_static_texture2d_editor_only(
            target, name, compression, unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
        lib.rename_asset(made.get_path_name(), path)
        texture = lib.load_asset(path)
    texture.set_editor_property('compression_settings', compression)
    texture.set_editor_property('srgb', srgb)
    texture.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    # The materials map by position, which the streaming system cannot see. About 100 MB, 175 with those of build_surfaces.py.
    texture.set_editor_property('never_stream', True)
    texture.set_editor_property('address_x', unreal.TextureAddress.TA_WRAP)
    texture.set_editor_property('address_y', unreal.TextureAddress.TA_WRAP)
    lib.save_loaded_asset(texture)

    render.export_render_target(world, target, unreal.Paths.project_saved_dir() + 'Textures', f'{name}.png')
    lib.delete_asset(mat.get_path_name())
    return texture.blueprint_get_size_x()


def build_surface(name, tile, size, make):
    """The three textures of one surface. `make`: HLSL with `Surface Make(float2 uv)`, see SURFACES. Returns their sizes."""
    functions = f'\nstatic const float Tile = {tile};\nstatic const float Size = {size}.0;\n{make}'
    return {f'{name}_{output}': build(f'T_{name}_{output}', size, functions, body, NORMAL if output == 'N' else COLOR, output == 'BC')
            for output, body in OUTPUTS.items()}


# build_surfaces.py imports this file for its functions and paints textures of its own with them.
if __name__ != 'build_textures':
    RESULT = {'Noise': build('T_Noise', 512, '', CLOUDS)}
    for surface, (tile, size, make) in SURFACES.items():
        RESULT.update(build_surface(surface, tile, size, make))
