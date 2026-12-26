"""Builds all controls: buttons, levers, wheels to turn (AStratumCrank), handles on a chain (AStratumLever with bPullDown), and their materials.
Every region has its own family. control_shapes.py has the shapes, colors and wear, and says which measures may never change.
Units are cm. Safe to run again, takes about two minutes. Run build_textures.py, build_kit.py and build_surfaces.py first.

    SM_Button, SM_Lever_Base, SM_Lever_Handle, SM_Crank_Base, SM_Crank_Wheel, SM_Chain_Handle, SM_Chain_Sleeve      the shaft
    the same with _Works, _Cisterns, _Layer, _Mist, _Planet                                                         all others
    SM_Chain              1 m of chain, for all of them
    SM_Button_Layer_Left, _Down, _Right     with an arrow, for the crane in `builders`
    SM_Link_Base, _Rack, _Pin, _Weight      what a lever for something large moves beside it: a rack, a wheel and a weight. Every family too
    SM_Control_Index      no control: a steel finger that shows on a ruler where something stands
    M_Control_<Family>    one material for all meshes of a family

Tools/run_scripts.sh build_kit_controls -OnlyControls=Button_Layer_     builds only the meshes with this in their name, and leaves everything else as it is.

StratumControl.cpp writes two numbers into the custom primitive data: 0 is the highlight (0.4 in focus, 1 held), 1 is whether the pilot lamp is on.
M_Control is not one of these. It stays in build_kit.py, the pointer of the VR menu uses it.
"""
import importlib
import math
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)
import control_cast
importlib.reload(control_cast)
import control_shapes
importlib.reload(control_shapes)
from kit_lib import FOLDER, TEXTURES, Shape, append_buffers, custom, existing, lib, mel, new_material, report, static_mesh

KINDS = unreal.CustomMaterialOutputType
SAMPLERS = unreal.MaterialSamplerType
ONLY = unreal.SystemLibrary.get_command_line().partition('-OnlyControls=')[2].split(' ')[0]
meshes = {}

# --- Material --------------------------------------------------------------------------------------

# The lists have one entry per kind of surface: paint, cast iron, steel, brass, grip, rubber, glass, second paint (see control_cast.py).
# Baked: shade, kind. Worn: how much hands touch it, light of the pilot lamp. More: random number of the part, grease.
SKIN = '''
const int kind = clamp(int(Baked.y + 0.5), 0, 7);
const float dark = saturate(Baked.x), touch = Worn.x, light = Worn.y, seed = More.x, grease = More.y;
const float3 At = Parameters.WorldPosition_CamRelative;
const float3 N = normalize(Parameters.TangentToWorld[2]);
const float3 V = Parameters.CameraVector;
const float3 px = ddx(At), py = ddy(At);
const float pixel = 2.0 * length(At) * ResolvedView.ViewSizeAndInvSize.z / ResolvedView.ViewToClip[0][0];      // in cm

// Every part has its own place in the textures
const float2 p = UV + float2(97.0 * frac(seed * 7.13), 89.0 * frac(seed * 13.7));
const float2 dx = ddx(UV), dy = ddy(UV);
const float3 clouds = Texture2DSample(Clouds, CloudsSampler, p / 70.0).rgb;
const float3 clouds2 = Texture2DSample(Clouds, CloudsSampler, p / 23.0 + float2(0.37, 0.0)).rgb;
const float bc = 2.0 * Texture2DSample(BC, BCSampler, p / 50.0).g;
const float spots = Texture2DSample(M, MSampler, p / 50.0).b;
const float3 detail = 2.0 * Texture2DSample(Detail, DetailSampler, p / 20.0).rgb - 1.0;
const float grit = detail.z;
float3 t = UnpackNormalMap(Texture2DSample(NM, NMSampler, p / 50.0)).xyz;
t.xy += 0.8 * detail.xy;

// Where the normal turns quickly there is an edge. The coat goes there first, and where hands are, last in corners
const float bend = max(length(ddx(N)) / max(length(px), 0.002), length(ddy(N)) / max(length(py), 0.002));
const float edge = smoothstep(0.10, 0.55, bend) * (1.0 - smoothstep(0.12, 0.50, pixel));
const float wear = 0.9 * touch + 0.5 * edge * (0.6 + 1.2 * clouds2.b) - 0.35 * (1.0 - dark) + 1.6 * (clouds.r - 0.5) + 0.7 * (clouds2.g - 0.5) + 0.16 * grit;
const float soft = 0.02 + 0.1 * pixel;
const float bare = smoothstep(Hold[kind] - soft, Hold[kind] + soft, wear);
const float border = smoothstep(Hold[kind] - 0.12, Hold[kind], wear) * (1.0 - bare);
const float tone = lerp(1.0, bc, 0.8) * (1.0 + 0.12 * grit) * (0.75 + 0.5 * clouds.g + 0.1 * frac(seed * 5.3));
float3 color = lerp(Coat[kind], Core[kind], bare);
Rough = lerp(CoatRough[kind], CoreRough[kind], bare) + 0.10 * (clouds2.r - 0.5) - 0.05 * grit;
Metal = lerp(CoatMetal[kind], CoreMetal[kind], bare);

// Rust stays away from where hands are. On paint it only sits where the paint is gone, and at the border
float rust = Rust[kind] * smoothstep(0.40, 0.62, 0.55 * clouds.b + 0.30 * clouds2.r + 0.25 * spots + 0.12 * (1.0 - dark)) * saturate(1.0 - 1.4 * touch) * saturate(1.0 - 0.7 * edge);
if (Painted[kind] > 0.5) rust *= max(bare, 0.8 * border);
color = lerp(color, RustColor * (0.55 + 0.9 * clouds2.g), rust);
Rough = lerp(Rough, 0.88, rust);
Metal *= 1.0 - rust;
color *= tone * (1.0 - 0.3 * border);

// What a grip is made of. Gone before a turn is thinner than two pixels
if (kind == 4 && Wrap.x > 0.5)
{
    const float fade = 1.0 - smoothstep(0.18, 0.50, pixel / Wrap.y);
    const float turn = frac(UV.y / Wrap.y + UV.x / Wrap.w);
    if (Wrap.x < 1.5)           // cord
    {
        const float across = cos(PI * turn);
        t.y += Wrap.z * across * fade;
        color *= 1.0 - 0.55 * fade * smoothstep(0.72, 1.0, abs(across));
    }
    else if (Wrap.x < 2.5)      // tape, every turn lies on the last one
    {
        t.y += Wrap.z * fade * (2.0 * smoothstep(0.92, 0.97, turn) - 0.15);
        color *= 1.0 - 0.5 * fade * smoothstep(0.93, 0.99, turn);
    }
    else                        // wood
    {
        const float2 grain = float2(1.0 / 9.0, 1.0 / 90.0);
        color *= 0.72 + 0.75 * smoothstep(0.35, 0.70, Texture2DSampleGrad(Clouds, CloudsSampler, p * grain, dx * grain, dy * grain).r) * (0.7 + 0.6 * clouds2.g);
    }
}
const float3 a = cross(py, N), b = cross(N, px);
const float3 T = a * dx.x + b * dy.x, B = a * dx.y + b * dy.y;
const float scale = rsqrt(max(max(dot(T, T), dot(B, B)), 1e-14));
const float3 n = normalize((T * t.x + B * t.y) * scale + N * t.z);

const float oil = saturate(grease * (1.2 * clouds2.r + 0.5));
color *= 1.0 - 0.75 * oil;
Rough = lerp(Rough, 0.30, oil);
const float dust = Dust * saturate(3.0 * N.z - 1.5) * saturate(1.0 - 1.6 * touch) * (1.0 - oil) * smoothstep(0.34, 0.62, clouds2.g + 0.35 * (1.0 - dark));
color = lerp(color, DustColor, dust);
Rough = clamp(lerp(Rough, 0.95, dust), 0.12, 1.0);
Metal *= 1.0 - dust;

// The lamp is on while there is something to do. A dead control answers with a short flicker
const float focus = saturate(Highlight / 0.4), held = saturate((Highlight - 0.4) / 0.6);
const float level = Lamp * (0.6 + 1.1 * focus + 0.6 * held) + 0.9 * (1.0 - Lamp) * Highlight;
const float facing = saturate(dot(N, V));
Normal = n;
if (kind == 6)
{
    // Thick glass: bright in the middle, where one sees the wire behind it, dark at the rim
    const float core = smoothstep(0.25, 0.97, facing);
    Emissive = GlowColor * level * (0.015 + 0.08 * core + 0.28 * pow(core, 5.0)) + 0.07 * level * pow(core, 9.0);
    Normal = N;
    Rough = 0.1;
    Metal = 0.0;
    Shine = 0.5;
    Shade = 1.0;
    return 0.05 * GlowColor + 0.004;
}
// Whoever comes close brings a little light to what one can hold: from above, and along the edges
const float hand = max(kind == 4 ? 1.0 : 0.0, smoothstep(0.35, 0.70, touch)) * dark * (focus + 0.8 * held);
const float above = pow(saturate(dot(n, normalize(float3(V.xy, V.z + 1.8)))), 5.0);
const float rim = pow(1.0 - facing, 3.0) * (0.35 + 0.65 * saturate(0.5 + 0.8 * n.z));
const float corner = smoothstep(1.0, 3.0, bend) * (1.0 - smoothstep(0.12, 0.50, pixel));       // a round bar is no edge here
Emissive = 4.0 * light * level * color * GlowColor + hand * NearColor * (color + 0.07) * (0.05 * above + 0.22 * rim + 0.08 * corner);
Shade = dark;
Shine = 0.5 * lerp(0.3, 1.0, dark);
return color * lerp(0.35, 1.0, dark);
'''
NEAR_COLOR = (1.0, 0.62, 0.32)


def number(value):
    return f'float3({", ".join(repr(float(v)) for v in value)})' if isinstance(value, tuple) else repr(float(value))


def constants(look):
    lines = [f'const float3 NearColor = {number(NEAR_COLOR)};', f'const float4 Wrap = float4({", ".join(repr(float(v)) for v in look["Wrap"])});',
             f'const float3 GlowColor = {number(look["Glow"])};']
    for key, value in look.items():
        if key in ('Wrap', 'Glow'):
            continue
        if isinstance(value, tuple) and len(value) == 8:
            kind = 'float3' if isinstance(value[0], tuple) else 'float'
            lines.append(f'const {kind} {key}[8] = {{ {", ".join(number(v) for v in value)} }};')
        else:
            lines.append(f'const {"float3" if isinstance(value, tuple) else "float"} {key} = {number(value)};')
    return '\n'.join(lines) + '\n'


def control_material(name, look):
    mat, node = new_material(name, used_with_instanced_static_meshes=True, tangent_space_normal=False)

    def texture(which, sampler, y):
        path = f'{TEXTURES}/T_{which}'
        asset = lib.load_asset(path) if lib.does_asset_exist(path) else None
        if not asset:
            raise RuntimeError(f'T_{which} is missing. Run build_textures.py and build_surfaces.py first.')
        return node(unreal.MaterialExpressionTextureObject, -1000, y, texture=asset, sampler_type=sampler), ''

    def channel(index):
        return node(unreal.MaterialExpressionTextureCoordinate, -1000, 100 * index, coordinate_index=index), ''

    def data(parameter, index):
        return node(unreal.MaterialExpressionScalarParameter, -1000, 500 + 100 * index, parameter_name=parameter, default_value=0.0, use_custom_primitive_data=True,
                    primitive_data_index=index), ''

    more = []
    for key, kind in (('Normal', KINDS.CMOT_FLOAT3), ('Rough', KINDS.CMOT_FLOAT1), ('Metal', KINDS.CMOT_FLOAT1), ('Shine', KINDS.CMOT_FLOAT1), ('Shade', KINDS.CMOT_FLOAT1),
                      ('Emissive', KINDS.CMOT_FLOAT3)):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', kind)
        more.append(output)
    skin = custom(node, constants(look) + SKIN, KINDS.CMOT_FLOAT3, more, UV=channel(0), Baked=channel(1), Worn=channel(2), More=channel(3),
                  Highlight=data('Highlight', 0), Lamp=data('Lamp', 1),
                  BC=texture('Metal_BC', SAMPLERS.SAMPLERTYPE_COLOR, 800), M=texture('Metal_M', SAMPLERS.SAMPLERTYPE_LINEAR_COLOR, 1000),
                  NM=texture('Metal_N', SAMPLERS.SAMPLERTYPE_NORMAL, 1200), Detail=texture('Detail_Smooth', SAMPLERS.SAMPLERTYPE_LINEAR_COLOR, 1400),
                  Clouds=texture('Noise', SAMPLERS.SAMPLERTYPE_LINEAR_COLOR, 1600))
    for output, target in (('', 'BASE_COLOR'), ('Normal', 'NORMAL'), ('Rough', 'ROUGHNESS'), ('Metal', 'METALLIC'), ('Shine', 'SPECULAR'), ('Shade', 'AMBIENT_OCCLUSION'),
                           ('Emissive', 'EMISSIVE_COLOR')):
        if not mel.connect_material_property(skin, output, getattr(unreal.MaterialProperty, f'MP_{target}')):
            raise RuntimeError(f'{name}: {output or "result"} was not connected to {target}')
    errors = [str(e) for e in mel.recompile_material(mat)]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:1500])
    return mat


# --- Meshes ----------------------------------------------------------------------------------------

SCREEN_SIZES = [0.10, 0.035, 0.012]         # a lever changes at 2.5, 7 and 20 m in the headset


class Cast:
    """What static_mesh() wants from a Shape. It asks for one mesh per LOD, in this order."""

    def __init__(self, family, kind):
        self.family, self.kind, self.lod = family, kind, 0

    def separate(self):
        return []

    def mesh(self, error=0.0, meters=False):
        vertices, triangles = control_shapes.surface(self.family, self.kind, self.lod)
        self.lod += 1
        made = unreal.new_object(unreal.DynamicMesh)
        append_buffers(made, [v[0] for v in vertices], [v[1] for v in vertices], triangles, *([v[i] for v in vertices] for i in range(2, 6)))
        return made


def keep_channels(mesh):
    """UV 1 has the shade in it. The engine would put its lightmap there."""
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    changed = False
    for i in range(mesh.get_num_lods()):
        settings = sms.get_lod_build_settings(mesh, i)
        if settings.get_editor_property('bGenerateLightmapUVs'):
            settings.set_editor_property('bGenerateLightmapUVs', False)
            sms.set_lod_build_settings(mesh, i, settings)
            changed = True
    if changed:
        lib.save_loaded_asset(mesh)


def add(name, shape, material, collision=None, **more):
    meshes[name] = static_mesh(name, shape, material, collision, **more)


# As hands, hulls and tests know them
COLLISION = {
    'Button': (6, 0, 0, 14, 26, 34), 'Lever_Base': (7, 0, 0, 14, 30, 50), 'Lever_Handle': (20, 0, 0, 40, 16, 8), 'Crank_Base': (8, 0, -8, 16, 46, 62),
    'Crank_Wheel': (26, 0, 0, 22, 60, 60), 'Chain_Handle': (0, 0, 0, 8, 32, 10),
}


def chain():
    """1 m of chain, origin at the lower end."""
    s = Shape()
    high, wide, radius = 15.6, 7.5, 1.15
    half, r = high / 2 - wide / 2, wide / 2 - radius
    points = [(r * math.cos(a), half + r * math.sin(a)) for a in (math.pi * k / 5 for k in range(6))]
    points += [(-r * math.cos(a), -half - r * math.sin(a)) for a in (math.pi * k / 5 for k in range(6))]
    points.append(points[0])
    for i in range(8):
        z = 12.5 * i + 6.25
        s.path([(0, u, z + v) if i % 2 else (u, 0, z + v) for u, v in points], radius, 6)
    return s


materials = {family: existing(f'M_Control_{family}') if ONLY else control_material(f'M_Control_{family}', look) for family, look in control_shapes.LOOKS.items()}
wanted = [(f'SM_{kind}' + ('' if family == control_shapes.FAMILIES[0] else f'_{family}'), family, kind) for family in control_shapes.FAMILIES for kind in control_shapes.KINDS]
wanted += [(f'SM_Button_Layer_{arrow}', 'Layer', f'Button_{arrow}') for arrow in control_shapes.ARROWS]
wanted += [('SM_Control_Index', 'Works', 'Index')]
wanted += [(f'SM_{kind}' + ('' if family == control_shapes.FAMILIES[0] else f'_{family}'), family, kind) for family in control_shapes.FAMILIES for kind in control_shapes.LINKS]
if ONLY in 'SM_Chain':
    add('SM_Chain', chain(), existing('M_Metal'), thin=1.0)

usual, kit_lib.SCREEN_SIZES = kit_lib.SCREEN_SIZES, SCREEN_SIZES
try:
    for name, family, kind in wanted:
        if ONLY in name:
            box = COLLISION.get('Button' if kind.startswith('Button_') else kind)
            add(name, Cast(family, kind), materials[family], Shape().box(*box) if box else None, lod_scale=1.0)
            keep_channels(meshes[name])
finally:
    kit_lib.SCREEN_SIZES = usual
RESULT = report(meshes)
