"""Builds the surfaces of the strata: textures, materials, the parameter collection for the lamp, marks and water. Safe to run again.
Needs build_textures.py, build_kit.py and a GPU. surface_lib.py says which stratum gets what and puts it onto the meshes of a place.

    Tools/run_scripts.sh build_surfaces                         everything
    Tools/run_scripts.sh build_surfaces -KeepTextures           paints only textures that are missing, for work on the materials
    Tools/run_scripts.sh build_surfaces -Only=Fused             one surface with its material, about a minute

All materials here use one piece of HLSL, SKIN. It is SURFACE from kit_lib.py with these additions:
- A detail texture of 60 cm that is mixed in closer than 9 m. Without it, concrete has 5 pixels per cm, with it 17
- Chipped edges on chamfers (where the normal turns quickly) and on the edges of SM_Block (which knows its size)
- Water that ran down, stronger below edges and overhangs. Dust on top faces, less where feet go
- SM_Block takes its texture from its own sides instead of the world. That is exact far away from the origin as well, stays in place on things that
  move, and puts the joints of the slabs at 2, 4, 6 ... m below its upper edge, so they work as a ruler
RESULT has the instructions and texture samples of every material, next to those of the kit.
"""
import importlib
import os
import re
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)       # an open editor would keep the old version
import build_textures
importlib.reload(build_textures)
import surface_lib
importlib.reload(surface_lib)
from kit_lib import FOLDER, Shape, append_buffers, custom, lib, mel, new_material, static_mesh

KEEP = '-KeepTextures' in unreal.SystemLibrary.get_command_line()
ONLY = re.search(r'-Only=(\w+)', unreal.SystemLibrary.get_command_line())
ONLY = ONLY and ONLY[1]
TEXTURES = build_textures.FOLDER
KINDS = unreal.CustomMaterialOutputType
SAMPLERS = unreal.MaterialSamplerType
PROPERTIES = unreal.MaterialProperty
problems = []


# --- Textures ------------------------------------------------------------------------------------
# As in build_textures.py: size in cm, pixels, and `Surface Make(float2 uv)`. Heights in cm, V runs down on walls. The finest noise has at least
# 2.5 pixels per cell, or the texture itself would glitter.

SURFACES = {
    # 2 x 2 plates of 2 m. Rivets sit in the middle of a grid of 12.5 cm, some are lost. Half of the plates are made of two that overlap
    'Plate': (400.0, 2048, '''
Surface Make(float2 uv)
{
    Surface s;
    float2 g = uv * 2.0;
    int2 plate = int2(floor(g));
    float3 r = Rand(plate, 2, 511);
    float2 q = frac(g) * 200.0;                         // cm in the plate
    float2 side = min(q, 200.0 - q);
    float border = min(side.x, side.y);
    float broad = Fbm(uv, 4, 5, 521);
    float mottled = Fbm(uv, 36, 4, 523);
    float grain = Fbm(uv, 200, 3, 541);

    float seam = saturate(1.0 - border / 0.8);
    bool upright = r.x < 0.5;
    bool two = r.z < 0.6;
    float at = 2.25 + 12.5 * floor(lerp(6.0, 10.0, r.y));
    float cut = two ? (upright ? q.x : q.y) - at : 100.0;
    float lap = saturate(1.0 - abs(cut) / 0.6);

    // Rows of rivets along the four sides, and one beside the overlap
    float2 o = (frac(q / 12.5) - 0.5) * 12.5;
    float2 inset = abs(side - 6.25);
    float d = min(length(float2(inset.x, o.y)), length(float2(inset.y, o.x)));
    d = min(d, length(float2(cut - 4.0, upright ? o.y : o.x)));
    float gone = Rand(int2(floor(uv * 32.0)), 32, 547).x < 0.05 ? 1.0 : 0.0;
    float dome = saturate(1.0 - d * d / 2.25) * (1.0 - gone);
    float hole = saturate(2.0 * (1.2 - d)) * gone;
    float rim = saturate(1.0 - abs(d - 1.9) / 0.7);

    // Rust begins where water stays: at seams, under rivets, and in clouds
    float near = exp(-min(border, abs(cut)) / 7.0);
    float isle = Islands(uv, 12, 0.56, 559);
    float leak = saturate(2.2 * Fbm(uv, int2(90, 2), 4, 557) - 0.10) * exp(-q.y / 55.0);        // runs that begin at the upper seam of a plate
    float rust = smoothstep(0.10, 0.34, 0.6 * broad + 0.7 * mottled + 0.12 * grain + 0.42 * near + 0.20 * leak + 0.15 * (r.y - 0.5) - 0.12);       // in the seams and along them
    rust = max(rust, smoothstep(0.0, 0.05, isle));
    float run = max(Runs(uv, 12, 0.56, 0.12, 559), 0.9 * leak) * saturate(0.8 + 1.2 * Noise(uv, int2(340, 6), 569)) * (1.0 - rust);
    float scale = smoothstep(0.26, 0.30, broad + 0.8 * mottled) * rust;     // thick scales of rust

    s.Height = 0.35 * broad + 0.5 * dome - 0.3 * hole - 0.6 * seam + 0.35 * saturate(cut / 0.5) * (two ? 1.0 : 0.0)
        + rust * (0.05 * mottled + 0.05 * grain) + 0.10 * scale;
    float tone = 0.5 + 0.06 * broad + 0.05 * mottled + 0.03 * grain + 0.10 * grain * rust;
    tone *= 1.0 - 0.5 * max(max(seam, lap), hole);
    tone *= 1.0 - 0.35 * saturate(rust * 2.0) * saturate(1.0 - rust);
    tone *= (1.0 - 0.25 * rim) * (1.0 + 0.25 * dome * (1.0 - rust));
    float3 tint = lerp(float3(1.14, 0.96, 0.80), float3(0.80, 0.84, 0.90), saturate(0.5 + 1.6 * mottled));
    s.Color = tone * lerp(float3(1.0, 1.0, 1.0), tint, rust);
    s.Rough = saturate(lerp(0.47 + 0.04 * mottled - 0.10 * dome + 0.18 * run, 0.90, rust));
    s.Cavity = 1.0 - 0.7 * max(seam, hole) - 0.25 * max(rim, lap);
    s.Stain = max(rust * (1.0 - 0.35 * dome), 0.48 * run);
    return s;
}
'''),
    # Smoothed by hand, a few fine cracks, some places where it came off. Also the sand-colored halls
    'Plaster': (400.0, 2048, '''
// Above 0.34 the coat is gone
float Coat(float2 uv)
{
    return Fbm(uv, 3, 4, 611) + 0.55 * Fbm(uv, 30, 4, 617) + 0.05 * Fbm(uv, 190, 3, 619);
}

Surface Make(float2 uv)
{
    Surface s;
    float broad = Fbm(uv, 3, 4, 611);
    float waves = Fbm(uv, 9, 3, 613);
    float mottled = Fbm(uv, 30, 4, 617);
    float grain = Fbm(uv, 190, 3, 619);
    float2 bent = uv + 0.02 * float2(waves, broad);
    float trowel = Fbm(bent, int2(5, 26), 3, 631);
    float2 loose = uv + 0.006 * float2(mottled, Fbm(uv, 30, 3, 641));
    float craze = saturate(1.0 - Borders(loose, 14, 643) / (0.003 + 0.022 * saturate(0.4 + 1.1 * Fbm(uv, 40, 2, 645)))) * smoothstep(0.04, 0.22, Fbm(uv, 4, 3, 647));

    float skin = broad + 0.55 * mottled + 0.05 * grain;
    float off = smoothstep(0.33, 0.35, skin);
    float rim = smoothstep(0.28, 0.33, skin) * (1.0 - off);
    // Under it lies coarse, darker render. The upper edge of the coat throws a shadow into the hole, and dirt runs down out of it
    float shadow = off * (1.0 - smoothstep(0.32, 0.36, Coat(uv - float2(0.0, 0.0045))));
    float below = 0.0;
    float2 at = uv + float2(0.0020 * Noise(uv, int2(30, 5), 675), 0.0);
    [loop] for (int k = 1; k <= 40; k++)
    {
        float q = k / 40.0;
        below = max(below, smoothstep(0.33, 0.37, Coat(at - float2(0.0, 0.14 * q))) * (1.0 - q) * (1.0 - q));
    }
    below *= (1.0 - off) * saturate(0.25 + 1.8 * Noise(uv, int2(110, 3), 677));

    float streak = saturate(1.1 * Fbm(uv, int2(44, 2), 4, 653) + 1.0 * Fbm(uv, int2(11, 3), 3, 659)) * smoothstep(-0.10, 0.25, Fbm(uv, int2(4, 2), 3, 673));
    float damp = smoothstep(-0.05, 0.25, Fbm(uv + 0.31, 5, 4, 661));

    s.Height = 0.25 * broad + 0.12 * waves + 0.05 * trowel + 0.012 * grain - 0.10 * craze - off * (0.30 - 0.10 * mottled - 0.06 * grain);
    float tone = 0.5 + 0.10 * broad + 0.07 * mottled + 0.05 * trowel + 0.04 * grain;
    tone *= 1.0 - 0.30 * craze;
    s.Color = tone * lerp(float3(1.02, 1.0, 0.96), float3(0.96, 1.0, 1.03), saturate(0.5 + 1.5 * waves));
    float3 render = float3(0.345, 0.315, 0.280) * (1.0 + 0.45 * grain + 0.35 * mottled);
    s.Color = lerp(s.Color, render, off) * (1.0 - 0.45 * shadow);
    s.Rough = saturate(0.52 + 0.08 * mottled + 0.05 * trowel - 0.26 * damp * (1.0 - off) + 0.30 * off);
    s.Cavity = 1.0 - max(max(0.35 * craze, 0.15 * rim), 0.5 * shadow);
    s.Stain = max(streak, 0.75 * below);
    return s;
}
'''),
    # Concrete that has just been cast, without joints: pores in groups, the faint grain of the forms, places that dried earlier. Nothing has come off yet
    'Cast': (400.0, 2048, '''
Surface Make(float2 uv)
{
    Surface s;
    float broad = Fbm(uv, 3, 4, 911);
    float mottled = Fbm(uv, 16, 4, 913);
    float grain = Fbm(uv, 200, 3, 917);
    float flow = smoothstep(0.02, 0.36, broad + 0.6 * mottled);
    float big = saturate(Holes(uv, 28, 0.02 + 0.26 * flow, 0.03, 0.075, 919).x * 1.5);
    float small = saturate(Holes(uv, 90, 0.05 + 0.40 * flow, 0.05, 0.15, 929).x * 1.5);
    float wood = Fbm(uv, int2(5, 170), 3, 937);
    float dry = smoothstep(-0.12, 0.26, Fbm(uv + 0.19, 5, 5, 941));

    s.Height = 0.14 * broad + 0.07 * mottled + 0.025 * wood + 0.02 * grain - 0.15 * big - 0.07 * small;
    float tone = 0.49 + 0.06 * broad + 0.07 * mottled + 0.035 * wood + 0.05 * grain + 0.05 * dry;
    s.Color = tone * (1.0 - 0.22 * saturate(big + 0.6 * small)) * lerp(float3(1.02, 1.0, 0.97), float3(0.97, 1.0, 1.02), saturate(0.5 + 1.4 * broad));
    s.Rough = saturate(0.80 + 0.08 * dry + 0.06 * grain);
    s.Cavity = 1.0 - 0.25 * big - 0.12 * small;
    s.Stain = saturate(1.1 * Fbm(uv, int2(40, 2), 4, 947) + 0.7 * Fbm(uv, int2(12, 3), 3, 953) - 0.05);
    return s;
}
'''),
    # Everything that was ever there, pressed together and molten: folds, lumps, holes, and places as smooth as glass
    'Fused': (400.0, 2048, '''
Surface Make(float2 uv)
{
    Surface s;
    float2 bent = uv + 0.11 * float2(Fbm(uv, 3, 5, 711), Fbm(uv, 3, 5, 719));
    float fold = 1.0 - saturate(4.5 * abs(Fbm(bent, int2(3, 8), 3, 727)));       // like something that flowed and stopped
    float lumps = Fbm(bent, 14, 4, 733);
    float grain = Fbm(uv, 190, 3, 739);
    float pit = saturate(2.0 * Holes(bent, 40, 0.16, 0.05, 0.35, 743).x);
    float crack = saturate(1.0 - Borders(bent, 3, 751) / 0.035) * smoothstep(-0.02, 0.16, Fbm(uv, 4, 3, 761));     // seams that did not close everywhere
    float glass = smoothstep(0.08, 0.20, Fbm(uv, 6, 4, 757) + 0.3 * lumps);

    s.Height = 1.3 * fold * fold + 1.2 * lumps - 0.15 * pit - 1.1 * crack * crack + 0.05 * grain * (1.0 - glass);
    float tone = 0.5 + 0.20 * lumps + 0.10 * fold + 0.10 * grain * (1.0 - glass);
    tone *= (1.0 - 0.12 * pit) * (1.0 - 0.5 * crack);
    s.Color = tone * lerp(float3(1.06, 1.0, 0.94), float3(0.92, 0.98, 1.08), saturate(0.5 + 1.5 * lumps));
    s.Rough = saturate(lerp(0.82 + 0.10 * grain, 0.62, glass));
    s.Cavity = 1.0 - 0.6 * max(0.3 * pit, crack) - 0.15 * (1.0 - fold);
    s.Stain = glass;
    return s;
}
'''),
    # Panels of 2 x 1 m with a gap around them and a screw in every corner. The older, the yellower
    'Panel': (400.0, 2048, '''
Surface Make(float2 uv)
{
    Surface s;
    int2 count = int2(2, 4);
    float2 size = float2(200.0, 100.0);
    float2 g = uv * float2(count);
    int2 panel = int2(floor(g));
    float3 r = Rand(panel, count, 811);
    float2 q = frac(g) * size;
    float2 side = min(q, size - q);
    float border = min(side.x, side.y);
    float broad = Fbm(uv, 3, 4, 821);
    float mottled = Fbm(uv, 26, 4, 823);
    float grain = Fbm(uv, 190, 3, 827);

    float gap = saturate(1.5 - border / 0.45);
    float screw = length(side - 6.0);
    float ring = saturate(1.0 - abs(screw - 0.9) / 0.35);
    float grime = saturate(1.0 * Fbm(uv, int2(60, 2), 4, 829) + 0.9 * Fbm(uv, int2(14, 4), 3, 853) + 0.05) * exp(-q.y / 24.0);
    float yellow = saturate(0.35 + 0.9 * broad + 0.4 * exp(-border / 14.0) + 0.5 * (r.x - 0.5));
    float dent = smoothstep(0.0, 1.0, Holes(uv, 5, 0.40, 0.05, 0.15, 839).x);        // where something knocked against it: round, soft, 4 to 12 cm. The edge of a cloud looked scribbled

    s.Height = 0.10 * broad + 0.008 * grain - 0.5 * gap - 0.10 * exp(-border / 0.9) - 0.12 * ring - 0.20 * dent;
    float tone = 0.5 + 0.05 * broad + 0.03 * mottled + 0.02 * grain + 0.05 * (r.y - 0.5);
    tone *= (1.0 - 0.6 * gap) * (1.0 - 0.35 * ring) * (1.0 - 0.18 * grime);
    s.Color = tone * lerp(float3(0.99, 1.0, 1.01), float3(1.05, 0.98, 0.83), yellow);
    s.Rough = saturate(0.44 + 0.10 * mottled + 0.25 * grime);
    s.Cavity = 1.0 - 0.7 * gap - 0.3 * ring;
    s.Stain = grime;
    return s;
}
'''),
}

# The finest layer, 60 cm wide. R and G are the direction of the surface, B its tone, 0.5 is neutral
DETAIL_TILE = 60.0
DETAILS = {
    # Sand, grains and pores
    'Detail_Rough': '''
float Relief(float2 uv)
{
    float pore = saturate(2.0 * Holes(uv, 56, 0.35, 0.06, 0.28, 823).x);
    float stone = saturate(2.0 * Holes(uv, 110, 0.7, 0.3, 0.6, 827).x);
    return 0.045 * Fbm(uv, 40, 4, 811) + 0.02 * stone - 0.08 * pore;
}
float Tone(float2 uv)
{
    float pore = saturate(2.0 * Holes(uv, 56, 0.35, 0.06, 0.28, 823).x);
    return 0.015 + 1.1 * Fbm(uv, 64, 3, 853) + 0.5 * Fbm(uv, 12, 3, 857) - 0.6 * pore;
}
''',
    # Hair-thin scratches in four directions and the skin of an orange
    'Detail_Smooth': '''
float Scratches(float2 uv, int seed)
{
    return smoothstep(0.60, 0.80, abs(Noise(uv, int2(3, 110), seed))) * smoothstep(0.05, 0.35, Noise(uv, 5, seed + 3));
}
float All(float2 uv)
{
    // Only whole numbers, so it still repeats at the border
    float a = max(Scratches(uv, 911), Scratches(float2(uv.y, -uv.x), 919));
    float b = max(Scratches(float2(uv.x + uv.y, uv.y - uv.x), 929), Scratches(float2(2.0 * uv.x + uv.y, 2.0 * uv.y - uv.x), 937));
    return max(a, b);
}
float Relief(float2 uv) { return 0.022 * Fbm(uv, 30, 3, 941) + 0.005 * Fbm(uv, 90, 2, 947) - 0.012 * All(uv); }
float Tone(float2 uv) { return 0.55 * All(uv) + 0.7 * Fbm(uv, 70, 3, 953) + 0.4 * Fbm(uv, 9, 3, 967) - 0.03; }
''',
}
DETAIL = '''
float e = 1.0 / Size;
float2 slope = float2(Relief(UV + float2(e, 0)) - Relief(UV - float2(e, 0)), Relief(UV + float2(0, e)) - Relief(UV - float2(0, e))) / (2.0 * e * Tile);
return 0.5 + 0.5 * float3(normalize(float3(-slope, 1.0)).xy, clamp(Tone(UV), -1.0, 1.0));
'''

# Slopes of nearly still water, drawn 20 times too steep so that 8 bits are enough. WATER takes that back
RIPPLES = '''
float e = 1.0 / Size;
float2 slope = float2(Fbm(UV + float2(e, 0), 5, 3, 971) - Fbm(UV - float2(e, 0), 5, 3, 971),
                      Fbm(UV + float2(0, e), 5, 3, 971) - Fbm(UV - float2(0, e), 5, 3, 971)) / (2.0 * e);
return float3(0.5 + 0.5 * clamp(slope / 20.0, -1.0, 1.0), 0.5);
'''

# Four signs of 1 x 1 m in one texture, painted with a broad brush. R: paint, G: how thick it lies. Nothing here may look like a letter or a number
MARKS = '''
float Bristle(float2 p, float2 dir, int seed)
{
    return Noise(float2(dot(p, dir), dot(p, float2(-dir.y, dir.x))) / 100.0, int2(3, 80), seed);
}
// From a to b, `wide` cm. The paint ends ragged and gets thin towards the end
float Stroke(float2 p, float2 a, float2 b, float wide, int seed)
{
    float2 dir = normalize(b - a);
    float full = length(b - a);
    float along = dot(p - a, dir);
    float across = dot(p - a, float2(-dir.y, dir.x)) + 0.16 * wide * sin(3.0 * along / full + seed);
    float hair = Bristle(p, dir, seed);
    float body = saturate((0.5 * wide - abs(across) + 0.9 * hair) / 0.5);
    float ends = saturate((along + 1.5 * hair) / 0.6) * saturate((full - along + 7.0 * hair) / 0.8);
    float dry = smoothstep(-0.75, -0.25, hair + 0.5 * Noise(p / 100.0, 21, seed + 5) - 0.75 * saturate(along / full) + 0.45);
    return body * ends * dry;
}
// Pressed on with a rag
float Dab(float2 p, float2 c, float wide, int seed)
{
    float d = length((p - c) * float2(1.0, 0.88));
    float worn = Noise(p / 100.0, 60, seed) + 0.6 * Noise(p / 100.0, 19, seed + 1);
    return saturate((wide - d + 1.1 * Noise(p / 100.0, 14, seed + 2)) / 0.6) * smoothstep(-0.85, -0.35, worn);
}
// Paint that ran down
float Run(float2 p, float2 c, float full)
{
    float t = saturate((p.y - c.y) / full);
    float wide = lerp(0.9, 0.45, t) + 0.5 * smoothstep(0.86, 0.97, t);
    return saturate((wide - abs(p.x - c.x - 0.5 * sin(0.25 * p.y))) / 0.4) * step(c.y, p.y) * step(p.y, c.y + full);
}
float Sign(float2 p, int which)
{
    float v = 0.0;
    if (which == 0)             // arrow to the right
    {
        v = Stroke(p, float2(11, 53), float2(84, 48), 9.0, 11);
        v = max(v, Stroke(p, float2(61, 24), float2(89, 49), 8.0, 12));
        v = max(v, Stroke(p, float2(59, 77), float2(88, 47), 8.0, 13));
        v = max(v, Run(p, float2(30, 54), 17.0));
    }
    else if (which == 1)        // three slanted bands
    {
        v = Stroke(p, float2(12, 33), float2(86, 17), 11.0, 21);
        v = max(v, Stroke(p, float2(15, 57), float2(89, 42), 11.0, 22));
        v = max(v, Stroke(p, float2(11, 81), float2(83, 66), 11.0, 23));
        v = max(v, max(Run(p, float2(24, 82), 9.0), Run(p, float2(37, 55), 13.0)));
    }
    else if (which == 2)        // five dots that grow along the way
    {
        v = max(Dab(p, float2(11, 60), 3.4, 31), Dab(p, float2(25, 55), 4.8, 32));
        v = max(v, max(Dab(p, float2(42, 51), 6.2, 33), Dab(p, float2(61, 47), 7.6, 34)));
        v = max(v, max(Dab(p, float2(83, 43), 9.2, 35), Run(p, float2(80, 50), 14.0)));
    }
    else                        // rays from one point: a place to stop at
    {
        v = Stroke(p, float2(42, 80), float2(11, 58), 7.0, 41);
        v = max(v, Stroke(p, float2(46, 74), float2(27, 24), 7.0, 42));
        v = max(v, Stroke(p, float2(54, 74), float2(60, 13), 7.0, 43));
        v = max(v, Stroke(p, float2(59, 79), float2(88, 37), 7.0, 44));
        v = max(v, Dab(p, float2(50, 87), 5.0, 45));
    }
    return v;
}
'''
MARK = '''
int2 cell = int2(floor(UV * 2.0));
float2 p = frac(UV * 2.0) * 100.0;
float v = Sign(p, clamp(cell.x + 2 * cell.y, 0, 3));
return float3(v, 0.6 + 0.4 * Noise(p / 100.0, 90, 61), 0.0);
'''
SIGNS = ('Arrow', 'Bands', 'Dots', 'Rays')      # in the order of `which`


def paint(name, size, functions, body, compression=build_textures.COLOR):
    if KEEP and lib.does_asset_exist(f'{TEXTURES}/{name}'):
        return
    build_textures.build(name, size, functions, body, compression)


def paint_all():
    for name, (tile, size, make) in SURFACES.items():
        if ONLY and name != ONLY:
            continue
        if not (KEEP and all(lib.does_asset_exist(f'{TEXTURES}/T_{name}_{k}') for k in build_textures.OUTPUTS)):
            build_textures.build_surface(name, tile, size, make)
    if ONLY:
        return
    for name, make in DETAILS.items():
        paint(f'T_{name}', 1024, f'\nstatic const float Tile = {DETAIL_TILE};\nstatic const float Size = 1024.0;\n{make}', DETAIL)
    paint('T_Ripples', 512, '\nstatic const float Size = 512.0;\n', RIPPLES)
    paint('T_Marks', 2048, MARKS, MARK)


# --- The surface ---------------------------------------------------------------------------------

# Numbers of a material, written into its HLSL as constants. The compiler leaves out what is 0. The first ones are those of kit_lib.material()
LOOK = {
    'Tint': (0.16, 0.165, 0.17), 'Dull': 0.85, 'Metallic': 0.0,
    'Tile': 800.0, 'Slabs': 4.0,                    # size of the texture in cm. Slabs per side that get shuffled, 0: patches that blend into each other
    'Bump': 1.0, 'Broad': 0.34,                     # strength of the normals, and of the large clouds
    'FloorBump': 1.0,                               # share of the normals on floors. Light that grazes a strong relief looks like melted plastic
    'Rust': 0.0, 'StainColor': (0.058, 0.033, 0.021),   # above 0 the stains are rust of this color, otherwise they change what is there:
    'StainTone': 0.4, 'StainRough': -0.18, 'StainFloor': 0.0,       # brightness, roughness, and how much of that on floors
    'StainUnder': 0.0,                              # the same on ceilings. Only for textures whose stains don't run down
    'StainFar': 0.12, 'StainLeast': 1.0,            # their average in the distance, and how much is left where the clouds allow least
    'Calm': 0.7,                                    # how much of the differences in roughness is taken away. Smooth stains mirror the next room and look torn
    'Grain': 0.8, 'GritTone': 0.10, 'GritRough': 0.06,              # fine detail: normals, brightness, roughness
    'Whole': 0.25,                                  # 1: an edge is worn along its whole length, as paint on steel. Concrete breaks in places, a line all along looks drawn
    'Chips': 0.8, 'ChipColor': (0.225, 0.23, 0.225), 'ChipRough': 0.9, 'ChipMetal': 0.0,
    'Runs': 0.7, 'RunTone': 0.5, 'RunRough': -0.12,                 # water that ran down
    'Dust': 0.55, 'DustColor': (0.115, 0.112, 0.105), 'Trod': 0.7,
    'Water': 0.0,                                   # 1: Skin.x is the height up to which water once stood
    'Foot': 1.0,                                    # dirt at the foot of walls and in corners, up to 40 cm high
    'Damp': 1.0,                                    # dark damp places on ceilings, 5 to 20 m wide, and a third of that on walls
    'Long': 1.0,                                    # below 1 everything is drawn out along X of the mesh: a pipe, in which all that flows goes one way
    'Cause': 0.0,                                   # above 0 rust needs a reason to be strong: a corner, an edge, dripping water, a floor
    'Even': 0.0,                                    # how much of the texture is gone in large areas between, 2 to 7 m wide: damage comes in groups, spread evenly it looks like leopard skin
    'HoleColor': (0.0, 0.0, 0.0),                   # only for Plaster: the color of the render in its holes. 0: that of the texture times Tint
    'FloorEven': 0.0,                               # the same on all floors, where feet have worn everything flat
    'Trace': 0.0,                                   # height in the mesh up to which water ran through a pipe for a long time
}

# RISKY, as nobody has compiled this yet: `Half`, `Skin`, `Lower` as names of inputs, float3 = half3 of TangentToWorld, Texture2DSampleGrad inside BRANCH
SKIN = '''
const float3 WorldPos = Parameters.WorldPosition_CamRelative;
const float dist = length(WorldPos);
const float pixel = 2.0 * dist * ResolvedView.ViewSizeAndInvSize.z / ResolvedView.ViewToClip[0][0];      // its width here, in cm
const float3 px = ddx(WorldPos), py = ddy(WorldPos);
const float3 Front = normalize(Parameters.TangentToWorld[2]);
float3 N = Front;

// A chamfer shares its normals with the faces beside it, so only there the normal turns by a lot within a cm. Also on thin rails, which hands have worn
const float3 nx = ddx(Front), ny = ddy(Front);
const float bend = sqrt((dot(nx, nx) + dot(ny, ny)) / max(dot(px, px) + dot(py, py), 1e-8));

// How much room is above the surface, see OCCLUSION in kit_lib.py. On walls the second point lies higher, so it also tells what is overhead: water drips from there
float room = 1.0, under = 0.0, corner = 0.0;
const float upright = saturate(1.3 - 2.0 * abs(Front.z));
const float roomNear = saturate((3000.0 - dist) / 1500.0);
BRANCH if (roomNear > 0.0)
{
    float small = saturate(GetDistanceToNearestSurfaceGlobal(WorldPos + Front * 30.0 - float3(0.0, 0.0, 16.0 * upright)) / 26.0);       // a little lower, so it finds the floor earlier
    float3 out2 = Front * lerp(110.0, 80.0, upright) + float3(0.0, 0.0, 80.0 * upright);
    float large = saturate(GetDistanceToNearestSurfaceGlobal(WorldPos + out2) / lerp(100.0, 74.0, upright));
    room = 1.0 - 0.8 * roomNear * (1.0 - (0.5 * small + 0.5 * large));
    under = upright * roomNear * (1.0 - large);
    corner = upright * roomNear * (1.0 - small);
}

// From here on as in SURFACE, kit_lib.py. Comments only where something is different
const float3 facing = cross(ddx(Pos), ddy(Pos));
float3 face = abs(facing) * float3(1.06, 1.0, 1.12);
float wall = 1.0;
float2 p;
if (face.z >= max(face.x, face.y)) { p = Pos.xy; wall = 0.0; }
else if (face.x >= face.y) p = float2(Pos.y, -Pos.z);
else p = float2(Pos.x, -Pos.z);
// Two walls across from each other would be mirror images, in a pipe one saw that at once
if ((face.z >= max(face.x, face.y) ? facing.z : face.x >= face.y ? facing.x : facing.y) > 0.0) p += wall > 0.0 ? float2(437.0, 0.0) : float2(437.0, 291.0);
if (Long < 1.0 && face.x < max(face.y, face.z)) p.x *= Long;
float2 dx = ddx(p), dy = ddy(p);

float flatten = 0.0;
if (Blocks <= 0.0 && Relief.b < 0.8)
{
    flatten = 0.85 * smoothstep(0.2, 0.9, pixel / max(200.0 * pow(abs(Relief.b), 2.2), 1.0));
    // Something thin with parts on both sides is also seen from behind, and turned away from the viewer it would be black in any light
    const float3 toFront = dot(Outward, WorldPos) > 0.0 ? -Outward : Outward;
    N = normalize(lerp(N, normalize(toFront), flatten));
}
const float2 seed = floor(float2(Instance, Part) * 255.0 + 0.5);
const float3 shift = SurfaceRand(0.0, seed, 0);

// Distances in cm: to the closest edge, to the upper edge, and to the middle of a narrow way
float fromEdge = 1000.0, fromMiddle = 1000.0;
float fromTop = Lower < 0.99 ? 200.0 * Lower : 1000.0;      // from the vertex color, if a mesh has it
float tall = 1.0;           // water leaves no runs on the edge of a slab. There they were only dark blocks side by side, like a barcode
if (Blocks > 0.0)
{
    const float3 rest = Half - abs(Pos);        // the smallest one is the face itself, the next one is what counts
    const float edge = max(min(rest.x, rest.y), min(max(rest.x, rest.y), rest.z));
    const float narrow = min(Half.x, Half.y);
    if (Skin.z > 0.5)
    {
        fromEdge = edge / clamp(min(narrow, Half.z) / 12.0, 0.1, 1.0);     // thin bars only get thin chips
        fromTop = Half.z - Pos.z;
        tall = smoothstep(40.0, 150.0, 2.0 * Half.z);
        if (narrow > 60.0 && narrow < 260.0) fromMiddle = Half.x < Half.y ? abs(Pos.x) : abs(Pos.y);
    }
    if (wall > 0.0) p += float2(1000.0 * shift.x, Half.z + 200.0 * floor(5.0 * shift.y));       // a joint at the upper edge
    else p += 1000.0 * shift.xy;
}
else p += 1000.0 * shift.xy;

const float3 clouds = Texture2DSample(Clouds, CloudsSampler, p / 2900.0).rgb;
const float3 clouds2 = Texture2DSample(Clouds, CloudsSampler, float2(0.8 * p.x - 0.6 * p.y, 0.6 * p.x + 0.8 * p.y) / 7300.0).rgb;
const float broad = lerp(1.0 - Broad, 1.0 + Broad, 0.5 * (clouds.r + clouds2.g));

// Dust lies in clouds, and most of it in corners
const float top = saturate(4.0 * Front.z - 3.0);
float dust = Dust * top * smoothstep(0.30, 0.72, 0.5 * (clouds.g + clouds2.b) + 0.45 * (1.0 - room));
float chip = 0.0, wet = 0.0, film = 0.0;

float3 bc = 1.0;
float3 m = float3(1.0, Dull, StainFar);
Normal = N;
const float ceiling = smoothstep(0.7, 0.9, -Front.z);          // undersides are no floors: nobody walks on them, but water comes through
REACH
const float near = saturate((6000.0 * reach.x - dist) / (2500.0 * reach.x));
const float seen = saturate((13000.0 * reach.y - dist) / (6000.0 * reach.y));
BRANCH if (seen > 0.0)
{
    float run = 0.0;
    if (Runs > 0.0)
    {
        // One cloud, pulled long: 5 to 50 cm wide, many meters high, and it does not end at the joints
        const float2 narrowed = 1.0 / float2(230.0, 4600.0);
        run = wall * smoothstep(0.50, 0.74, Texture2DSampleGrad(Clouds, CloudsSampler, p * narrowed, dx * narrowed, dy * narrowed).r);
    }

    float2 uv;
    float3 fineColor, fine, t = float3(0.0, 0.0, 1.0);
    if (Slabs > 0.0)
    {
        float2 g = p * Slabs / Tile;
        float2 cell = floor(g);
        float2 f = g - cell - 0.5;
        float3 how = SurfaceRand(cell, seed, 1);
        float3 which = SurfaceRand(cell, seed, 2);
        float2 flip = float2(how.x < 0.5 ? -1.0 : 1.0, how.y < 0.5 && wall == 0.0 ? -1.0 : 1.0);
        f *= flip; dx *= flip; dy *= flip;
        if (how.z < 0.5 && wall == 0.0) { f = f.yx; dx = dx.yx; dy = dy.yx; }
        uv = (floor(which.xy * Slabs) + f + 0.5) / Slabs;
        float2 gx = dx / Tile, gy = dy / Tile;
        fineColor = 2.0 * Texture2DSampleGrad(BC, BCSampler, uv, gx, gy).rgb * (Slabs > 3.0 ? lerp(0.83, 1.13, which.z) : lerp(0.9, 1.1, which.z));
        fine = Texture2DSampleGrad(M, MSampler, uv, gx, gy).rgb;
        if (Slabs > 3.0) fine.g += lerp(-0.09, 0.06, frac(7.3 * which.z));         // no two slabs of concrete were cast on the same day
        BRANCH if (near > 0.0) t = UnpackNormalMap(Texture2DSampleGrad(NM, NMSampler, uv, gx, gy)).xyz;
    }
    else
    {
        uv = p / Tile;
        float2 gx = dx / Tile, gy = dy / Tile;
        float level = 10.0 * Texture2DSampleGrad(Clouds, CloudsSampler, p / 1600.0, dx / 1600.0, dy / 1600.0).b;
        float place = floor(level);
        float mixed = smoothstep(0.35, 0.65, level - place);
        float2 here = uv + SurfaceRand(place + (mixed >= 1.0 ? 1.0 : 0.0), seed, 1).xy;
        fineColor = 2.0 * Texture2DSampleGrad(BC, BCSampler, here, gx, gy).rgb;
        fine = Texture2DSampleGrad(M, MSampler, here, gx, gy).rgb;
        BRANCH if (near > 0.0) t = UnpackNormalMap(Texture2DSampleGrad(NM, NMSampler, here, gx, gy)).xyz;
        BRANCH if (mixed > 0.0 && mixed < 1.0)
        {
            float2 there = uv + SurfaceRand(place + 1.0, seed, 1).xy;
            float3 fine2 = Texture2DSampleGrad(M, MSampler, there, gx, gy).rgb;
            mixed = saturate(mixed + 4.0 * mixed * (1.0 - mixed) * 0.5 * (fine2.b - fine.b));
            fineColor = lerp(fineColor, 2.0 * Texture2DSampleGrad(BC, BCSampler, there, gx, gy).rgb, mixed);
            BRANCH if (near > 0.0) t = lerp(t, UnpackNormalMap(Texture2DSampleGrad(NM, NMSampler, there, gx, gy)).xyz, mixed);
            fine = lerp(fine, fine2, mixed);
        }
    }
    BOOST
    const float stained = fine.b;
    if (Cause > 0.0 && wall == 0.0) fine.b = saturate(2.0 * fine.b - 1.0);         // rust of a floor or a ceiling is only the spots, runs hang on walls (Runs in build_textures.py)
    fine.b *= lerp(StainLeast, 1.0, smoothstep(0.38, 0.52, 0.5 * (clouds.g + clouds2.r)));

    // Where the coat came off one sees what it was put on, not a darker shade of its paint. The bare render is the only thing in T_Plaster that is as rough
    if (HoleColor.r > 0.0) fineColor = lerp(fineColor, fineColor / float3(0.69, 0.63, 0.56) * HoleColor / max(Tint, 0.01), smoothstep(0.66, 0.76, fine.g));
    if (Even + FloorEven > 0.0)
    {
        // A narrow border: a hole that is only half gone has lost its inside, and what is left of its edge looks like scribble
        const float even = saturate(max(FloorEven * top, Even * smoothstep(0.545, 0.515, 0.5 * (clouds.r + clouds2.b) + 0.05 * (fine.b - 0.5))));
        fineColor = lerp(fineColor, 1.0, even);
        fine.g = lerp(fine.g, Dull, even);
        fine.b *= 1.0 - even;
        t.xy *= 1.0 - even;
    }

    // Up close. The mip maps of this texture average out to nothing, and after 9 m it is not even read
    float grit = 0.0;
    float2 gritty = 0.0;
    const float close = saturate((900.0 - dist) / 500.0);
    BRANCH if (close > 0.0)
    {
        float3 d = 2.0 * Texture2DSampleGrad(Detail, DetailSampler, uv * (Tile / DetailTile), dx / DetailTile, dy / DetailTile).rgb - 1.0;
        grit = close * d.z;
        gritty = Grain * close * d.xy;
        t.xy += gritty;
        fineColor *= 1.0 + GritTone * grit;
        fine.g += GritRough * grit;
    }

    // What the texture has in its own spots decides where an edge broke and where feet left something
    const float rag = 2.2 * (fineColor.g - 1.0) + 0.7 * grit;
    if (Chips > 0.0)
    {
        chip = max(smoothstep(0.20, 0.36, bend) * saturate(0.55 * Whole + (2.4 - 1.5 * Whole) * rag), saturate((1.3 * Whole + 2.4 * rag - fromEdge) / max(0.5, pixel)));
        chip *= Chips * (1.0 - smoothstep(0.7, 1.6, pixel));        // gone before it would be thinner than a pixel and glitter
    }
    if (Trod > 0.0)
    {
        const float middle = 1.0 - smoothstep(25.0, 90.0, fromMiddle + 30.0 * rag);
        const float trod = Trod * near * top * max(middle, 0.5 * smoothstep(0.50, 0.66, 0.5 * (clouds.r + clouds2.b) + 0.08 * rag));
        dust *= 1.0 - trod;
        fineColor *= 1.0 + 0.15 * trod;
        fine.g -= 0.14 * trod;
        t.xy *= 1.0 - 0.5 * trod;
    }
    wet = seen * Runs * run * tall * saturate(0.22 + exp(-max(fromTop, 0.0) / 110.0) + 0.9 * under);
    t.xy *= 1.0 - 0.6 * dust;
    if (Cause > 0.0)
    {
        // Rust begins where water stays. In the middle of an open plate only a shade of it is left: blotches everywhere look like camouflage
        const float reason = saturate(0.10 + 1.6 * (1.0 - room) + 0.9 * (1.0 - Relief.r) + 0.8 * wet + exp(-max(fromEdge, 0.0) / 22.0) + 0.55 * top);
        const float left = lerp(1.0, lerp(0.10, 1.0, reason), Cause);
        film = fine.b * (1.0 - left) * near;            // where little is left there is a thin dark film instead of it. Half transparent rust looked like dried mud
        fine.b *= left;
    }
    // Where a spot of rust fades, its relief goes with it. Alone it looked like crumbs pressed into the metal
    if (Rust > 0.0) t.xy = lerp(t.xy, gritty, smoothstep(0.10, 0.32, stained) * (1.0 - smoothstep(0.45, 0.95, fine.b / max(stained, 0.01))));

    bc = lerp(bc, fineColor, seen);
    fine.g = lerp(fine.g, Dull, saturate((dist - 1500.0) / 3000.0));
    m = float3(lerp(m.r, fine.r, seen), lerp(m.g, fine.g, near), lerp(m.b, fine.b, seen));

    float3 a = cross(py, N), b = cross(N, px);
    float3 T = a * dx.x + b * dy.x, B = a * dx.y + b * dy.y;
    float scale = rsqrt(max(max(dot(T, T), dot(B, B)), 1e-12));
    Normal = normalize((T * t.x + B * t.y) * scale * near * Bump * lerp(1.0, FloorBump, top) + N * t.z);
}

float3 color = Tint * lerp(0.6, 1.0, Instance) * bc * broad * lerp(0.8, 1.2, frac(Part * 3.7));
Rough = m.g;
Metal = Metallic;
if (Rust > 0.0)
{
    color *= 1.0 - 0.38 * film;
    Rough = lerp(Rough, Dull + 0.12, 0.6 * film);
    // Bare rust covers what is below, darkest in its middle. What only ran down is a thin film: it tints the metal. Mixed like paint, half of it was a pink cloud
    const float spot = smoothstep(0.36, 0.60, m.b) * Rust;
    const float thin = saturate(m.b / 0.42) * Rust;
    color *= lerp(1.0, float3(0.84, 0.66, 0.52), 0.85 * thin * (1.0 - spot));
    color = lerp(color, StainColor * bc * lerp(1.18, 0.80, smoothstep(0.55, 0.95, m.b)), spot);
    color = lerp(color, 1.6 * StainColor * bc, 0.45 * Cause * wet);         // what ran down took some of it along
    Metal *= 1.0 - max(spot, 0.5 * thin);
}
else
{
    const float stain = m.b * max(lerp(StainFloor, 1.0, wall), StainUnder * ceiling);
    color *= lerp(1.0, StainTone, stain);
    Rough = lerp(Rough + StainRough * stain, Dull, Calm);
}
if (Foot > 0.0)
{
    // What was swept, splashed and kicked against the walls stays at their feet and in the corners
    const float foot = Foot * smoothstep(0.30, 0.95, corner + 0.40 * (bc.g - 1.0) + 0.45 * (clouds.g - 0.5));
    color = lerp(color, 0.55 * DustColor * bc, 0.60 * foot);
    Rough = lerp(Rough, 0.93, 0.6 * foot);
    Metal *= 1.0 - 0.6 * foot;
}
color = lerp(color, ChipColor * bc, chip);
Rough = lerp(Rough, ChipRough, chip);
Metal = lerp(Metal, ChipMetal, chip);
color *= lerp(1.0, RunTone, wet);
Rough += RunRough * wet;
// What is damp for a long time gets dark, and it stays smoother than the dry part beside it. On walls only a hint of that, there the runs of water tell it
const float moist = saturate(ceiling + 0.35 * wall) * Damp * smoothstep(0.48, 0.66, 0.5 * (clouds.g + clouds2.r) + 0.10 * (bc.g - 1.0));
color *= 1.0 - 0.42 * moist;
Rough -= 0.14 * moist;

if (Water > 0.0)
{
    // Level lines, only slightly ragged. All of them are drawn at least a pixel wide
    const float soft = max(4.0, pixel);
    const float above = World.z - Skin.x + 9.0 * (clouds.g - 0.5) + 3.0 * (bc.g - 1.0);
    const float below = Skin.y * saturate(0.5 - above / soft);
    const float crust = Skin.y * exp(-abs(above + 7.0) / (5.0 + pixel)) + 0.5 * Skin.y * exp(-abs(above + 86.0) / (4.0 + pixel));
    const float damp = Skin.y * (1.0 - below) * saturate(1.0 - above / 110.0);
    color *= lerp(1.0, float3(0.40, 0.50, 0.46), below) * (1.0 - 0.35 * damp);
    color = lerp(color, float3(0.21, 0.22, 0.19), 0.45 * saturate(crust) * lerp(0.4, 1.0, clouds2.r));
    Rough = lerp(Rough, 0.30, 0.6 * max(below, 0.6 * damp));
    dust *= 1.0 - below;
}

if (Trace > 0.0)
{
    // Only inside: there the lower half looks up. The floor is less dark than the wall beside it, one has to see where to walk
    const float inside = smoothstep(0.02, 0.10, Front.z);
    const float above = Pos.z - Trace - 26.0 * (clouds.g - 0.5) - 6.0 * (bc.g - 1.0);
    const float below = inside * lerp(1.0, 0.35, top) * saturate(0.5 - above / max(6.0, pixel));
    const float crust = inside * (exp(-abs(above) / (3.5 + pixel)) + 0.55 * exp(-abs(above + 21.0) / (2.0 + pixel)));
    color *= lerp(1.0, float3(0.42, 0.45, 0.43), below);
    color = lerp(color, float3(0.150, 0.118, 0.080), 0.55 * saturate(crust) * lerp(0.35, 1.0, clouds2.r));
    Rough = lerp(Rough, 0.30, 0.6 * below);
    Metal *= 1.0 - 0.7 * saturate(below + crust);
    dust *= 1.0 - below;
}

color = lerp(color, DustColor, 0.8 * dust);
Rough = clamp(lerp(Rough, 0.95, dust), 0.12, 1.0);
Metal *= 1.0 - dust;

// The shade baked into the relief is flattened together with it
const float shade = room * Relief.r * m.r * lerp(1.0, 1.0 / max(Relief.r, 0.2), flatten);
Shine = 0.5 * shade * (1.0 - 0.5 * dust);
return color * shade;
'''.replace('REACH', kit_lib.REACH).replace('BOOST', kit_lib.BOOST)


def number(value):
    return f'float3({", ".join(repr(float(v)) for v in value)})' if isinstance(value, tuple) else repr(float(value))


def constants(values):
    return ''.join(f'const {"float3" if isinstance(v, tuple) else "float"} {k} = {number(v)};\n' for k, v in values.items())


def outputs(**kinds):
    made = []
    for key, kind in kinds.items():
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', kind)
        made.append(output)
    return made


def link(source, pin, target, name=''):
    if not mel.connect_material_expressions(source, pin, target, name):
        raise RuntimeError(f'{source.get_name()}.{pin} was not connected to {target.get_name()}.{name}')
    return target


def plug(source, pin, target):
    if not mel.connect_material_property(source, pin, getattr(PROPERTIES, f'MP_{target}')):
        raise RuntimeError(f'{pin or "result"} was not connected to {target}')


def texture(node, name, sampler, y):
    path = f'{TEXTURES}/T_{name}'
    asset = lib.load_asset(path) if lib.does_asset_exist(path) else None
    if not asset:
        raise RuntimeError(f'T_{name} is missing. Run build_textures.py first, and this script without -KeepTextures.')
    return node(unreal.MaterialExpressionTextureObject, -1000, y, texture=asset, sampler_type=sampler), ''


def world_position(node, y):
    """The place in the map as floats: exact to 0.06 cm at 10 km, so only for what needs no more."""
    return link(node(unreal.MaterialExpressionWorldPosition, -1400, y), '', node(unreal.MaterialExpressionTruncateLWC, -1200, y)), ''


def passed(node, source, y):
    """From the vertex to the pixel shader."""
    return link(source, '', node(unreal.MaterialExpressionVertexInterpolator, -1000, y)), ''


def to_world(node, x, y, z, at):
    """An axis of the instance in the world, as long as the instance is scaled."""
    turn = node(unreal.MaterialExpressionTransform, -1400, at, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    return link(node(unreal.MaterialExpressionConstant3Vector, -1600, at, constant=unreal.LinearColor(x, y, z, 0)), '', turn)


def done(mat):
    """Compiles, saves and returns what it costs."""
    errors = [str(e) for e in mel.recompile_material(mat)]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(' | '.join(errors)[:900])
    return cost(mat)


def cost(mat):
    s = mel.get_statistics(mat)
    return {'pixel': s.get_editor_property('num_pixel_shader_instructions'), 'vertex': s.get_editor_property('num_vertex_shader_instructions'),
            'samples': s.get_editor_property('num_pixel_texture_samples'), 'samplers': s.get_editor_property('num_samplers')}


def skin_material(name, textures, detail, blocks=False, slats=False, **look):
    """`textures`: T_<textures>_BC, _M, _N. `detail`: T_<detail>. `blocks`: for SM_Block, which is scaled. `look`: what differs from LOOK."""
    unknown = set(look) - set(LOOK)
    if unknown:
        raise RuntimeError(f'{name}: LOOK has no {unknown}')
    mat, node = new_material(name, used_with_instanced_static_meshes=True, tangent_space_normal=False)
    local = node(unreal.MaterialExpressionLocalPosition, -1600, 1700)
    if blocks:
        size = custom(node, 'return float3(length(X), length(Y), length(Z));', KINDS.CMOT_FLOAT3, X=(to_world(node, 1, 0, 0, 1500), ''),
                      Y=(to_world(node, 0, 1, 0, 1560), ''), Z=(to_world(node, 0, 0, 1, 1620), ''))
        position = passed(node, custom(node, 'return At * Size;', KINDS.CMOT_FLOAT3, At=(local, ''), Size=(size, '')), 1700)
        half = passed(node, custom(node, 'return 50.0 * Size;', KINDS.CMOT_FLOAT3, Size=(size, '')), 1760)
        outward = node(unreal.MaterialExpressionConstant3Vector, -1000, 1640, constant=unreal.LinearColor(1, 0, 0, 1)), ''
    else:
        position = passed(node, local, 1700)
        half = node(unreal.MaterialExpressionConstant3Vector, -1000, 1760, constant=unreal.LinearColor(0, 0, 0, 1)), ''
        outward = passed(node, to_world(node, 1, 0, 0, 1640), 1640)

    # Makes the engine keep the distance map of the scene up to date, see OCCLUSION in kit_lib.py
    distance = link(node(unreal.MaterialExpressionWorldPosition, -1400, 1900), '', node(unreal.MaterialExpressionDistanceToNearestSurface, -1200, 1900))
    colors = node(unreal.MaterialExpressionVertexColor, -1000, 2050)
    header = constants({**LOOK, **look, 'Blocks': 1.0 if blocks else 0.0, 'DetailTile': DETAIL_TILE})
    skin = custom(node, header + SKIN, KINDS.CMOT_FLOAT3, outputs(Normal=KINDS.CMOT_FLOAT3, Rough=KINDS.CMOT_FLOAT1, Metal=KINDS.CMOT_FLOAT1, Shine=KINDS.CMOT_FLOAT1),
                  kit_lib.SURFACE_FUNCTIONS,
                  Pos=position, Half=half, Outward=outward, World=world_position(node, 1980),
                  Instance=(node(unreal.MaterialExpressionPerInstanceRandom, -1000, 2000), ''),
                  Relief=(colors, ''), Part=(colors, 'G'), Lower=(colors, 'A'), Unused=(distance, ''),
                  Skin=(node(unreal.MaterialExpressionVectorParameter, -1000, 2120, parameter_name='Skin', use_custom_primitive_data=True, primitive_data_index=0), ''),
                  BC=texture(node, f'{textures}_BC', SAMPLERS.SAMPLERTYPE_COLOR, 2200), M=texture(node, f'{textures}_M', SAMPLERS.SAMPLERTYPE_LINEAR_COLOR, 2400),
                  NM=texture(node, f'{textures}_N', SAMPLERS.SAMPLERTYPE_NORMAL, 2600), Clouds=texture(node, 'Noise', SAMPLERS.SAMPLERTYPE_LINEAR_COLOR, 2800),
                  Detail=texture(node, detail, SAMPLERS.SAMPLERTYPE_LINEAR_COLOR, 3000), Reach=kit_lib.walls_reach(node))
    color, shine = (skin, ''), (skin, 'Shine')
    if slats:
        groove = custom(node, kit_lib.SLATS, KINDS.CMOT_FLOAT1, UV=(node(unreal.MaterialExpressionTextureCoordinate, -800, 900), ''),
                        Normal=(node(unreal.MaterialExpressionVertexNormalWS, -800, 1000), ''))
        both = []
        for source, y in ((color, 0), (shine, 200)):
            product = node(unreal.MaterialExpressionMultiply, 100, y)
            link(*source, product, 'A')
            both.append((link(groove, '', product, 'B'), ''))
        color, shine = both
    plug(*color, 'BASE_COLOR')
    plug(*shine, 'SPECULAR')
    for output, target in (('Normal', 'NORMAL'), ('Rough', 'ROUGHNESS'), ('Metal', 'METALLIC')):
        plug(skin, output, target)
    return done(mat)


STEEL = {'Tint': (0.10, 0.105, 0.11), 'Dull': 0.45, 'Metallic': 0.6, 'Tile': 200.0, 'Slabs': 0.0, 'Rust': 1.0, 'StainLeast': 0.65,
         'Grain': 0.7, 'GritTone': 0.09, 'GritRough': 0.10, 'Chips': 0.75, 'ChipColor': (0.24, 0.24, 0.245), 'ChipRough': 0.34, 'ChipMetal': 0.8, 'Runs': 0.55, 'Dust': 0.45, 'Damp': 0.5,
         'Cause': 1.0, 'StainFar': 0.05, 'Whole': 1.0}
MATERIALS = {
    # The kit, only better: same textures, same colors
    'M_Concrete_Fine': dict(textures='Concrete', detail='Detail_Rough'),
    'M_Metal_Fine': dict(textures='Metal', detail='Detail_Smooth', **STEEL),
    'M_Deck_Fine': dict(textures='Metal', detail='Detail_Smooth', slats=True, **STEEL),
    'M_Door_Fine': dict(textures='Paint', detail='Detail_Smooth', **{**STEEL, 'Tint': (0.22, 0.14, 0.09), 'Dull': 0.5, 'Metallic': 0.4, 'ChipColor': (0.17, 0.165, 0.16)}),
    # The big pipes. With the stains of M_Metal_Fine, as wide as they are long, one seemed to walk through camouflage
    'M_Pipe': dict(textures='Metal', detail='Detail_Smooth', **{**STEEL, 'StainLeast': 0.35, 'Long': 0.62, 'Trace': 58.0, 'Cause': 0.5}),
    # Everything thinner than 20 cm in every stratum: painted steel, light enough to be seen as an edge. map_lib.py puts it there
    'M_Bar': dict(textures='Paint', detail='Detail_Smooth', **{**STEEL, 'Tint': (0.150, 0.155, 0.160), 'Dull': 0.5, 'Metallic': 0.25}),
    # 2: the works
    'M_Plate': dict(textures='Plate', detail='Detail_Smooth', **{
        **STEEL, 'Tint': (0.105, 0.098, 0.090), 'Dull': 0.58, 'Metallic': 0.45, 'Tile': 400.0, 'Slabs': 2.0, 'StainColor': (0.098, 0.043, 0.020), 'StainFar': 0.10,
        'StainLeast': 0.55, 'Runs': 0.8, 'RunTone': 0.45, 'Dust': 0.5, 'DustColor': (0.095, 0.070, 0.050), 'Cause': 0.7}),
    # 3: the cisterns
    'M_Plaster': dict(textures='Plaster', detail='Detail_Rough', Tint=(0.150, 0.168, 0.165), Dull=0.46, Tile=400.0, Slabs=0.0, StainTone=0.5, StainRough=-0.10, StainUnder=0.8, StainFar=0.04,
                      Calm=0.25, Even=0.95, Grain=0.35, GritTone=0.06, Chips=0.6, ChipColor=(0.25, 0.26, 0.25), Runs=1.0, RunTone=0.38, RunRough=-0.16, Dust=0.15, Trod=0.4, Water=1.0),
    # 4: the layer
    'M_Fused': dict(textures='Fused', detail='Detail_Rough', Tint=(0.036, 0.035, 0.037), Dull=0.80, Tile=400.0, Slabs=0.0, StainTone=0.85, StainRough=0.0, StainFloor=0.4, StainFar=0.1,
                    Calm=0.8, Bump=0.65, FloorBump=0.35, FloorEven=0.8, Grain=0.6, Chips=0.2, ChipColor=(0.085, 0.080, 0.078), ChipRough=0.6, Runs=0.3, Dust=0.35, DustColor=(0.050, 0.048, 0.046), Trod=0.5),
    # 5: the mist
    'M_Panel': dict(textures='Panel', detail='Detail_Smooth', Tint=(0.50, 0.50, 0.475), Dull=0.46, Tile=400.0, Slabs=2.0, Broad=0.16, StainTone=0.62, StainRough=0.10, StainFar=0.03,
                    Calm=0.4, Grain=0.4, GritTone=0.05, Chips=0.7, ChipColor=(0.20, 0.19, 0.175), ChipRough=0.8, Runs=0.55, RunTone=0.60, RunRough=-0.05,
                    Dust=0.4, DustColor=(0.33, 0.32, 0.29)),
    # 6: the planet
    'M_Sand': dict(textures='Plaster', detail='Detail_Rough', Tint=(0.345, 0.285, 0.205), Dull=0.72, Tile=400.0, Slabs=0.0, Broad=0.12, StainTone=0.88, StainRough=0.0, StainUnder=0.8, StainFar=0.04,
                   Calm=0.85, Even=0.97, Bump=0.7, Grain=0.45, GritTone=0.06, Chips=0.5, ChipColor=(0.42, 0.36, 0.27), Runs=0.25, RunTone=0.75, RunRough=0.0,
                   Dust=0.5, DustColor=(0.34, 0.29, 0.215), Trod=0.6, Damp=0.35),
}
# The houses of the hanging town in `rise`: the same plaster under old coats of paint, so that one tells them apart
for name, tint, under, hole in (
        ('Red', (0.250, 0.098, 0.062), (0.40, 0.33, 0.24), (0.200, 0.155, 0.115)), ('White', (0.470, 0.455, 0.405), (0.27, 0.215, 0.150), (0.330, 0.290, 0.235)),
        ('Blue', (0.120, 0.168, 0.190), (0.36, 0.31, 0.23), (0.200, 0.175, 0.140)), ('Grey', (0.120, 0.112, 0.102), (0.19, 0.175, 0.155), (0.082, 0.073, 0.063))):
    MATERIALS[f'M_Sand_{name}'] = {**MATERIALS['M_Sand'], 'Tint': tint, 'ChipColor': under, 'HoleColor': hole, 'Chips': 0.75, 'Runs': 0.45, 'RunTone': 0.6, 'Broad': 0.18}
# Houses of the layer, in `dawn`: as dark as M_Fused, but poured in pieces with joints. Its wrinkles are half a meter long, on a house they look like crumpled foil and make it small
MATERIALS['M_Fused_House'] = {**MATERIALS['M_Fused'], 'textures': 'Concrete', 'Tile': 800.0, 'Slabs': 4.0, 'Bump': 0.8, 'StainTone': 0.6, 'Runs': 0.6}
# Only in L_Benchmark: so wet that it mirrors everywhere. With ray tracing that is the most expensive thing in the game, there on grates and at the edge of water
MATERIALS['M_Plaster_Wet_Block'] = {**MATERIALS['M_Plaster'], 'blocks': True, 'Dull': 0.24, 'StainRough': 0.0, 'Calm': 0.85, 'RunRough': -0.04, 'Dust': 0.0}
WITH_BLOCKS = ('M_Concrete_Fine', 'M_Bar', 'M_Plate', 'M_Plaster', 'M_Fused', 'M_Panel', 'M_Sand')     # these also as <name>_Block


# --- Paint that answers the lamp -----------------------------------------------------------------

def collection():
    """MPC_Stratum with the lamp of the player, which StratumLampLink.cpp fills."""
    found = kit_lib.collection(LampPosition=(0, 0, 0, 0), LampDirection=(1, 0, 0, 0.848))       # off, half a cone of 32 degrees
    names = [str(n) for n in found.get_vector_parameter_names()]
    if 'LampPosition' not in names or 'LampDirection' not in names:
        raise RuntimeError(f'MPC_Stratum has only {names}')
    return found


# Added to what is behind it, so the paint shows nothing of its square. `Trace` is all that is left without the lamp
GLOW = '''
const float Reach = 4000.0, Trace = 0.0012;         // attenuation radius of the lamp in StratumCharacterBase.cpp
const float3 way = World - Lamp.xyz;
const float away = length(way);
const float3 ray = way / max(away, 1.0);
const float cone = saturate((dot(ray, Beam.xyz) - Beam.w) / max(0.6 * (1.0 - Beam.w), 0.001));
// Falls off a bit slower than the light itself, so the paint stays brighter than the wall around it at any distance
const float lit = Lamp.w * cone * cone * saturate(1.0 - away / Reach) / (0.15 + away * away / 360000.0) * lerp(0.35, 1.0, saturate(-dot(ray, Face)));
const float2 paint = Texture2DSample(Marks, MarksSampler, UV).rg;
return Color * paint.x * paint.y * (Trace + Strength * lit);
'''


def mark_material(name, color=(0.16, 1.0, 0.72), strength=0.8):
    lamp = collection()
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE,
                             translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF,      # the only one that is drawn with MSAA
                             use_translucency_vertex_fog=False, used_with_instanced_static_meshes=True)

    def shared(parameter, y):
        return node(unreal.MaterialExpressionCollectionParameter, -1000, y, collection=lamp, parameter_name=parameter), ''

    glow = custom(node, constants({'Color': color, 'Strength': strength}) + GLOW, KINDS.CMOT_FLOAT3,
                  World=world_position(node, 0), Lamp=shared('LampPosition', 100), Beam=shared('LampDirection', 200),
                  Face=(node(unreal.MaterialExpressionVertexNormalWS, -1000, 300), ''), UV=(node(unreal.MaterialExpressionTextureCoordinate, -1000, 400), ''),
                  Marks=texture(node, 'Marks', SAMPLERS.SAMPLERTYPE_LINEAR_COLOR, 500))
    plug(glow, '', 'EMISSIVE_COLOR')
    return done(mat)


class Flat:
    """One flat piece for static_mesh(): `fill(mesh)` adds the triangles. Nothing in it can lie in one plane with something else."""

    def __init__(self, fill):
        self.fill = fill

    def separate(self):
        return []

    def mesh(self, error=0.0, meters=False):
        m = unreal.new_object(unreal.DynamicMesh)
        self.fill(m)
        return m


def mark(which):
    """1 x 1 m, faces +X, origin in the middle on the wall. It floats 0.6 cm in front of it. The way it points is to the right for whoever looks at it (-Y)."""
    def fill(m):
        corners = [(0, 0), (1, 0), (1, 1), (0, 1)]          # u to the right, v down
        append_buffers(m, [(0.6, 50.0 - 100.0 * u, 50.0 - 100.0 * v) for u, v in corners], [(1.0, 0.0, 0.0)] * 4, [(0, 1, 2), (0, 2, 3)],
                       [((which % 2 + u) / 2, (which // 2 + v) / 2) for u, v in corners])
    return Flat(fill)


# --- Water ---------------------------------------------------------------------------------------

# Dark and still. It shows the reflection capture around it and the highlights of lamps. The waves are so flat that a highlight stays one spot,
# and they get flatter with the distance, so nothing sparkles
WATER = '''
const float3 WorldPos = Parameters.WorldPosition_CamRelative;
const float dist = length(WorldPos);
const float2 dx = ddx(WorldPos.xy), dy = ddy(WorldPos.xy);
const float2 a = World.xy / 410.0 + float2(0.0031, 0.0017) * Time;
const float2 b = float2(0.8 * World.x - 0.6 * World.y, 0.6 * World.x + 0.8 * World.y) / 690.0 - float2(0.0012, 0.0023) * Time;
float2 slope = Texture2DSampleGrad(Ripples, RipplesSampler, a, dx / 410.0, dy / 410.0).rg
             + Texture2DSampleGrad(Ripples, RipplesSampler, b, dx / 690.0, dy / 690.0).rg - 1.0;
slope *= Swell * saturate(1.15 - dist / 5000.0);
#ifdef STIR
Rough = 0.0;
const float stir = saturate(On * Left);
if (stir > 0.0)
{
    // Choppy everywhere, and waves that run away from where the water falls in. Each kind ends before it is as narrow as a few pixels, or it sparkles
    const float wide = max(length(dx), length(dy));
    const float2 c = World.xy / 260.0 + float2(0.093, -0.061) * Time;
    const float2 d = float2(0.6 * World.x + 0.8 * World.y, 0.6 * World.y - 0.8 * World.x) / 350.0 + float2(-0.071, 0.052) * Time;
    const float2 chop = Texture2DSampleGrad(Ripples, RipplesSampler, c, dx / 260.0, dy / 260.0).rg + Texture2DSampleGrad(Ripples, RipplesSampler, d, dx / 350.0, dy / 350.0).rg - 1.0;
    const float2 away = World.xy - float2(FromX, FromY);
    const float reach = max(length(away), 1.0);
    const float bent = 5.0 * (chop.x + slope.y);                 // no wave is a perfect circle
    const float ring = cos(6.2832 * (reach / 170.0 - 0.85 * Time) + bent) * saturate(1.6 - wide / 28.0) + 0.6 * cos(6.2832 * (reach / 97.0 - 1.13 * Time) - 1.4 * bent) * saturate(1.6 - wide / 16.0);
    slope += stir * (0.16 * chop * saturate(1.3 - dist / 5000.0) + 0.13 * ring * saturate(reach / 150.0) / (1.0 + reach / 700.0) * away / reach);
    Rough = 0.05 * stir;
}
const float choppy = Rough;
#else
const float choppy = 0.0;
#endif
Normal = normalize(float3(slope, 1.0));
Rough = lerp(0.07, 0.16, saturate(dist / 6000.0)) + choppy;
if (Clear > 0.0)
{
    const float thick = max(SceneZ - PixZ, 0.0) * dist / max(PixZ, 1.0);         // cm of water behind this pixel
    Opacity = 1.0 - Clear * lerp(0.3, 1.0, saturate(Parameters.CameraVector.z)) / (1.0 + thick / 260.0);
}
else Opacity = 1.0;
return Tint;
'''


def water_material(name, clear=0.0, tint=(0.0035, 0.0085, 0.0090), swell=0.05, stir=False):
    """`clear`: how much of what lies just below the surface can be seen from above. 0 is opaque and cheaper.
    `stir`: waves that a StratumFader turns on and off. Custom primitive data of the mesh: 0 on, 1 and 3 where on the map water falls in, 2 what is left."""
    more = dict(blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING,
                translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF) if clear else {}
    mat, node = new_material(name, tangent_space_normal=False, used_with_instanced_static_meshes=True, **more)
    if clear:
        depths = {'SceneZ': (node(unreal.MaterialExpressionSceneDepth, -1000, 300), ''), 'PixZ': (node(unreal.MaterialExpressionPixelDepth, -1000, 380), '')}
    else:
        depths = {k: (node(unreal.MaterialExpressionConstant, -1000, y, r=0.0), '') for k, y in (('SceneZ', 300), ('PixZ', 380))}
    data = {key: (node(unreal.MaterialExpressionScalarParameter, -1000, 900 + 100 * i, parameter_name=key, default_value=float(key == 'Left'), use_custom_primitive_data=True, primitive_data_index=i), '')
            for i, key in enumerate(('On', 'FromX', 'Left', 'FromY'))} if stir else {}
    look = custom(node, ('#define STIR\n' if stir else '') + constants({'Tint': tint, 'Swell': swell, 'Clear': clear}) + WATER, KINDS.CMOT_FLOAT3,
                  outputs(Normal=KINDS.CMOT_FLOAT3, Rough=KINDS.CMOT_FLOAT1, Opacity=KINDS.CMOT_FLOAT1),
                  World=world_position(node, 0), Time=(node(unreal.MaterialExpressionTime, -1000, 200), ''),
                  Ripples=texture(node, 'Ripples', SAMPLERS.SAMPLERTYPE_LINEAR_COLOR, 500), **depths, **data)
    plug(look, '', 'BASE_COLOR')
    plug(look, 'Normal', 'NORMAL')
    plug(look, 'Rough', 'ROUGHNESS')
    plug(node(unreal.MaterialExpressionConstant, -200, 300, r=0.5), '', 'SPECULAR')
    if clear:
        plug(look, 'Opacity', 'OPACITY')
    return done(mat)


def water_disc():
    """Radius 10 m, faces up, origin in the middle. The rings give the mist, which is worked out per vertex, enough points on a large lake."""
    return Shape().lathe(0, 0, 0, [(r, 0) for r in (1000, 860, 720, 580, 440, 300, 160, 0.1)], 96, size=2000)


# --- Build ---------------------------------------------------------------------------------------

def flat_mesh(name, shape, material):
    """Without LODs and collision, and not part of the distance map that darkens edges."""
    mesh = static_mesh(name, shape, lib.load_asset(f'{FOLDER}/{material}'), lods=False)
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    settings = sms.get_lod_build_settings(mesh, 0)
    settings.set_editor_property('distance_field_resolution_scale', 0.0)
    settings.set_editor_property('bGenerateLightmapUVs', False)
    sms.set_lod_build_settings(mesh, 0, settings)
    lib.save_loaded_asset(mesh)
    return mesh.get_num_triangles(0)


def attempt(name, build, *values, **more):
    """One mistake in the HLSL should not hide the next one, so everything gets its turn."""
    try:
        return build(*values, **more)
    except Exception as error:
        problems.append(f'{name}: {str(error)[:1000]}')
        unreal.log_error(f'{name}: {error}')
        return None


attempt('textures', paint_all)
costs = {}
for name, look in MATERIALS.items():
    if ONLY and ONLY != look['textures'] and not name.startswith(ONLY):
        continue
    costs[name] = attempt(name, skin_material, name, **look)
    if name in WITH_BLOCKS:
        costs[f'{name}_Block'] = attempt(f'{name}_Block', skin_material, f'{name}_Block', blocks=True, **look)
RESULT = {'problems': problems, 'cost': costs}
if not ONLY:
    costs['M_Mark_Lamp'] = attempt('M_Mark_Lamp', mark_material, 'M_Mark_Lamp')
    costs['M_Water_Still'] = attempt('M_Water_Still', water_material, 'M_Water_Still')
    costs['M_Water_Clear'] = attempt('M_Water_Clear', water_material, 'M_Water_Clear', clear=0.75)
    costs['M_Water_Stirred'] = attempt('M_Water_Stirred', water_material, 'M_Water_Stirred', clear=0.75, stir=True)         # rises in `spiral`

    triangles = {f'SM_Mark_{sign}': attempt(sign, flat_mesh, f'SM_Mark_{sign}', mark(i), 'M_Mark_Lamp') for i, sign in enumerate(SIGNS)}
    triangles['SM_Water_Disc'] = attempt('SM_Water_Disc', flat_mesh, 'SM_Water_Disc', water_disc(), 'M_Water_Still')

    for name in surface_lib.OURS - set(costs):
        problems.append(f'surface_lib.py wants {name}, nobody builds it')
    kit = {name: attempt(name, lambda n: cost(kit_lib.existing(n)), name) for name in ('M_Concrete', 'M_Concrete_Block', 'M_Metal', 'M_Deck', 'M_Door')}
    RESULT = {'problems': problems, 'cost of the kit': kit, 'cost': costs, 'triangles': triangles}
