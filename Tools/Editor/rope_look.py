"""What ropes look like: strands that wind around each other, for a tube along any way. UV.x is how far along it in radii, UV.y once around it, as Shape.path() of kit_lib.py makes them.

rope_material(name)                 steel wire, greased and rusty
rope_material(name, marks=True)     with a band of paint every 22 m (for a radius of 20 cm). It tells that the rope runs: strands alone could as well only turn
rope_material(name, hemp=True)      four thick strands of hemp
"""
import unreal

import kit_lib
from kit_lib import custom, lib, mel, new_material

# `Way` is how far the steel has come, in radii too. All lengths below are those of a rope with a radius of 20 cm, and each of them fits into PERIOD of rope_lib.py a whole number of times.
RUN = '''
const float3 N = normalize(Parameters.TangentToWorld[2]);
const float3 X = normalize(Parameters.TangentToWorld[0]);
const float3 Y = cross(X, N);
const float Strands = STRANDS, Turns = TURNS, Back = 1568.0 / 8800.0, Wires = 7.0;
const float around = UV.y, along = 20.0 * (UV.x - Way);
const float2 px = float2(20.0 * ddx(UV.x), 125.66 * ddx(UV.y)), py = float2(20.0 * ddy(UV.x), 125.66 * ddy(UV.y));       // one pixel: cm along and around

const float3 large = Texture2DSample(Clouds, CloudsSampler, float2(along / 110.0, around + along * 13.0 / 8800.0)).rgb;
const float3 fine = Texture2DSample(Clouds, CloudsSampler, float2(along / 11.0, 11.0 * around + along * 3.0 / 8800.0)).rgb;

const float2 growS = float2(-Turns, Strands / 125.66);
const float s = Strands * around - Turns * along;
const float u = 2.0 * frac(s) - 1.0;                                        // across one strand
const float pixelS = abs(dot(growS, px)) + abs(dot(growS, py));
const float showS = saturate(1.6 - 4.0 * pixelS);
const float bow = sqrt(1.0 - 0.9025 * u * u);
const float2 growW = Wires / 3.14159265 * 1.9 * growS / bow + float2(Back, 0.0);
const float w = 2.0 * frac(Wires / 3.14159265 * asin(0.95 * u) + Back * along) - 1.0;       // across one wire
const float pixelW = abs(dot(growW, px)) + abs(dot(growW, py));
const float showW = saturate(1.6 - 4.0 * pixelW) * showS;

const float grooveS = smoothstep(0.55, 1.0, abs(u)), grooveW = smoothstep(0.5, 1.0, abs(w));
const float cavity = lerp(0.62, 1.0 - 0.93 * grooveS, showS) * lerp(0.80, 1.0 - 0.62 * grooveW, showW);
const float crown = lerp(0.4, saturate(1.0 - 1.2 * u * u), showS) * lerp(0.7, 1.0 - 0.6 * w * w, showW);

const float grease = saturate(smoothstep(0.50, 0.64, large.r + 0.22 * (fine.g - 0.5)) + 0.7 * grooveS * showS);
const float rust = smoothstep(0.50, 0.66, large.g + 0.35 * (fine.r - 0.5)) * (1.0 - 0.75 * grease);
float3 color = lerp(float3(0.078, 0.073, 0.065), float3(0.255, 0.243, 0.222), crown * crown);
color = lerp(color, float3(0.130, 0.060, 0.027) * lerp(0.6, 1.4, fine.b), 0.75 * rust);
color = lerp(color, float3(0.028, 0.025, 0.021), 0.80 * grease);
Rough = lerp(lerp(0.46, 0.34, crown), 0.85, rust);
Rough = lerp(Rough, 0.42 + 0.3 * (fine.g - 0.5), grease);
Rough = lerp(0.72, Rough, lerp(0.35, 1.0, showS));
Metal = 0.75 * (1.0 - 0.9 * rust) * (1.0 - 0.7 * grease) * lerp(0.5, 1.0, showS);
// A band of paint every 22 m, by which whoever stood at the brake counted the rope. Worn off on top of the strands
const float mark = abs(frac(along / 2200.0) - 0.5) * 2200.0 + 7.0 * (fine.b - 0.5) + 16.0 * (large.r - 0.5);
const float paint = smoothstep(15.0, 11.0, mark) * smoothstep(0.46, 0.66, fine.r + 0.35 * large.b - 0.20 * crown * showW);
color = lerp(color, float3(0.27, 0.235, 0.170), 0.80 * paint);
Rough = lerp(Rough, 0.62, paint);
Metal *= 1.0 - paint;

const float turnS = saturate((1.0 - abs(u)) / (2.0 * pixelS + 1e-4)), turnW = saturate((1.0 - abs(w)) / (2.0 * pixelW + 1e-4));
float2 tilt = normalize(growS) * 0.78 * u * showS * turnS + normalize(growW) * 0.42 * w * showW * turnW;
tilt *= min(1.0, 0.9 / max(length(tilt), 1e-4));
Normal = normalize(N * sqrt(1.0 - dot(tilt, tilt)) + X * tilt.x + Y * tilt.y);
return color * cavity;
'''

# Instead of the colors of steel
HEMP = '''
float3 color = lerp(float3(0.095, 0.070, 0.042), float3(0.300, 0.232, 0.140), crown * crown) * lerp(0.72, 1.25, fine.b) * lerp(0.80, 1.12, large.g);
Rough = 0.92;
Metal = 0.0;
'''


def rope_material(name, marks=False, hemp=False):
    code = RUN.replace('STRANDS', '4.0' if hemp else '12.0').replace('TURNS', '0.03' if hemp else '0.04')
    if hemp:
        a, b = code.index('float3 color ='), code.index('// A band of paint')
        code = code[:a] + HEMP + code[b:]
    if not marks:
        code = code[:code.index('// A band of paint')] + code[code.index('const float turnS'):]
    mat, node = new_material(name, used_with_instanced_static_meshes=True, tangent_space_normal=False)
    kinds = unreal.CustomMaterialOutputType
    outputs = []
    for key, kind in (('Rough', kinds.CMOT_FLOAT1), ('Metal', kinds.CMOT_FLOAT1), ('Normal', kinds.CMOT_FLOAT3)):
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', key)
        o.set_editor_property('output_type', kind)
        outputs.append(o)
    clouds = lib.load_asset(f'{kit_lib.TEXTURES}/T_Noise')
    look = custom(node, code, kinds.CMOT_FLOAT3, outputs, UV=(node(unreal.MaterialExpressionTextureCoordinate, -900, 0), ''),
                  Way=(node(unreal.MaterialExpressionScalarParameter, -900, 200, parameter_name='Way', default_value=0.0, use_custom_primitive_data=True, primitive_data_index=0), ''),
                  Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 400, texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
    kind = unreal.MaterialProperty
    for source, pin, prop in ((look, '', kind.MP_BASE_COLOR), (node(unreal.MaterialExpressionConstant, -200, 300, r=0.45), '', kind.MP_SPECULAR), (look, 'Rough', kind.MP_ROUGHNESS),
                              (look, 'Metal', kind.MP_METALLIC), (look, 'Normal', kind.MP_NORMAL)):
        if not mel.connect_material_property(source, pin, prop):
            raise RuntimeError(f'{name}: {pin or "color"} was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat
