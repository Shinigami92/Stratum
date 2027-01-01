"""Builds the meshes for the far space of L_Demo in /Game/Stratum/Greybox. Units are cm. Safe to run again. Needs nothing but kit_lib.py.

Everything here is seen from 0.5 to 7 km away. No part is thinner than about 8 m, because smaller relief is only 1 to 3 pixels wide out there
and glitters. For the same reason there are no LODs: nothing would be small enough to leave out.
"""
import importlib
import math
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)   # an open editor would keep the old version
from kit_lib import COURSES, Shape, custom, lib, mel, new_material, report, static_mesh

# --- Material ----------------------------------------------------------------

# Light is not real out here: one soft light in the hole of the upper layer and one in the gap of the lower one, computed right in the material.
# That is cheaper than the lit concrete, and the sides turned to the player stay black. The places belong to demo_far.py.
FAR_DARK = (0.0011, 0.0015, 0.0021)         # own color without any light
FAR_HOLE = (330000, 25000, 185000)          # middle of the light that falls through the upper layer
FAR_HOLE_REACH = 165000                     # at this distance about a third of it is left
FAR_HOLE_COLOR = (0.115, 0.16, 0.21)
FAR_DEEP = (185000, -20000, -75000)         # middle of the glow below the lower layer
FAR_DEEP_REACH = 85000
FAR_DEEP_COLOR = (0.075, 0.105, 0.135)
FAR_COURSES = False                         # fields of different brightness, see kit_lib.py. build_kit_deep.py turns them on
FAR_FINE = False                            # for the shapes of far_shapes.py, which say what each part is made of: facades with windows. build_kit_deep.py turns it on
FAR_FILL = (0.0, 0.0, 0.0)                  # weak light from the side of the player, so that the sides turned to him have a form too
FAR_FILL_FROM = (0.0, 0.0, 1.0)             # where it comes from, as a direction in the map
FAR_WINDOW = (0.78, 0.43, 0.165)             # light behind a window
FAR_COLD = (0.30, 0.46, 0.62)               # and behind some of them
FAR_LINE = (1.3, 1.9, 2.5)                  # a line of light
FAR_LIT = 0.15                              # part of the fields of a facade in which most windows are lit. In the others it is one of fifty
FAR_HALLS = 0.012                            # part of the fields that are a single large window with light behind it
FAR_BAY = (6.4, 8.6)                        # width and height in m that one window of a facade gets

# `Part` is random per box of a mesh (vertex color), `Instance` per instance: overlapping masses stay apart without any texture.
FAR_SHADE = '''
float3 n = normalize(Normal);
float shade = lerp(0.6, 1.4, Part * Part) * lerp(0.7, 1.1, Instance);
FIELDS
float3 color = Dark * (0.6 + 0.4 * n.z);
float3 v = Hole.xyz - Pos;
float d = dot(v, v);
color += HoleColor * saturate(dot(n, v) * rsqrt(d)) * exp(-d / (HOLE_REACH * HOLE_REACH));
v = Deep.xyz - Pos;
d = dot(v, v);
color += DeepColor * saturate(dot(n, v) * rsqrt(d)) * exp(-d / (DEEP_REACH * DEEP_REACH));
return color * shade * field;
'''

# The same light, for parts that are made of something: `Kind` as in far_shapes.py, `Open` how much light gets there. A HOUSE has windows in rows, belts and piers, all of it computed as what
# a pixel covers, so nothing glitters: far away only the average is left. RUN is the length covered from 0 to x by something that begins at `a` in every field and is `w` wide
FAR_SHADE_FINE = '''
#define FAR_RUN(x, a, w) (floor(x) * (w) + clamp(frac(x) - (a), 0.0, (w)))
#define FAR_COVER(x, p, a, w) ((FAR_RUN((x) + 0.5 * (p), a, w) - FAR_RUN((x) - 0.5 * (p), a, w)) / (p))
#define FAR_DICE(c) frac(sin(dot(c, float2(12.9898, 78.233))) * 43758.5453)
// How much of a pixel at `f` lies in a box that begins at `a` and is `s` large, `p`: how large the pixel is
#define FAR_BOX(f, p, a, s) (saturate(((f).x - (a).x) / (p).x + 0.5) * saturate(((a).x + (s).x - (f).x) / (p).x + 0.5) * saturate(((f).y - (a).y) / (p).y + 0.5) * saturate(((a).y + (s).y - (f).y) / (p).y + 0.5))
float3 n = normalize(Normal);
float kind = floor(Kind * 8.0 + 0.5);
float shade = lerp(0.6, 1.4, Part) * lerp(0.7, 1.1, Instance) * lerp(0.3, 1.0, Open);
FIELDS
float3 glow = float3(0.0, 0.0, 0.0);
float2 along = normalize(float2(-n.y, n.x) + 0.00001);
float2 q = float2(dot(Pos.xy, along), Pos.z) / 100.0 + Part * float2(37.0, 53.0);
float2 px = max(fwidth(q), 0.001);
// Where the light comes from, as seen on this wall: so far to the side and down a shadow falls for every meter that something stands out of it
float3 toward = normalize(Hole.xyz - Pos);
float2 falls = clamp(float2(dot(toward.xy, along), toward.z) / max(dot(n, toward), 0.3), -1.5, 1.5);
// How many windows are lit around here, 0 to 1: whole stretches of a tower are dark, in a few nearly every window burns. Changes too slowly to cut a window in two
float3 spot = Pos / 100.0;
float lively = smoothstep(-0.25, 0.50, sin(spot.z / 14.0 + 2.6 * sin(spot.x / 27.0 + 6.3 * Instance)) * sin(spot.y / 22.0 + 2.2 * sin(spot.z / 33.0 + 1.7)));
if (kind == 1.0)
{
    field = 1.0;
    if (abs(n.z) < 0.5)
    {
        float2 bay = float2(BAY_X, BAY_Z);
        float2 g = q / bay, gp = px / bay;
        float2 b = g / float2(4.0, 5.0), bp = gp / float2(4.0, 5.0);
        float pier = FAR_COVER(b.x, bp.x, 0.0, 0.13), belt = FAR_COVER(b.y, bp.y, 0.0, 0.09), under = FAR_COVER(b.y, bp.y, 0.91, 0.09);
        // Four kinds of houses: single windows, tall slots between fins, bands of glass with a parapet in front of every floor, and closed walls with few openings
        float style = floor(frac(Part * 43.7 + 0.13) * 4.0);
        float fins = style == 1.0 ? 1.0 : 0.0, bands = style == 2.0 ? 1.0 : 0.0, closed = style == 3.0 ? 1.0 : 0.0;
        float single = FAR_COVER(g.x, gp.x, 0.30, 0.42) * FAR_COVER(g.y, gp.y, 0.20, 0.56);
        float slots = FAR_COVER(g.x, gp.x, 0.34, 0.40) * FAR_COVER(b.y, bp.y, 0.12, 0.74), glass = FAR_COVER(g.y, gp.y, 0.38, 0.44) * (1.0 - 0.8 * FAR_COVER(g.x, gp.x, 0.0, 0.07));
        float hole = (fins > 0.0 ? slots : bands > 0.0 ? glass : single * lerp(1.0, step(0.72, FAR_DICE(floor(g / float2(2.0, 1.0)) + floor(Part * 61.0))), closed)) * (1.0 - (bands > 0.0 ? 0.0 : pier)) * (1.0 - belt) * (1.0 - under);
        float seed = floor(Part * 97.0);
        float2 area = floor(b) + seed;
        float chance = FAR_DICE(area) < LIT_PART * 2.2 * lively ? 0.7 : 0.012;
        // Here and there one field is a single large window with bars: a hall in which somebody left the light on
        float hall = step(1.0 - HALLS, FAR_DICE(area + 11.0));
        float bars = (1.0 - FAR_COVER(g.x, min(gp.x, 1.0), 0.0, 0.10)) * (1.0 - FAR_COVER(g.y, min(gp.y, 1.0), 0.0, 0.06));
        hole = lerp(hole, FAR_COVER(b.x, bp.x, 0.20, 0.73) * FAR_COVER(b.y, bp.y, 0.14, 0.72) * bars, hall);
        float dice = FAR_DICE(floor(g) + seed);
        float near = saturate((0.6 - max(gp.x, gp.y)) / 0.3);
        glow = (FAR_DICE(area + 7.0) < 0.2 ? Cold : Window) * hole * lerp(lerp(0.6 * chance, step(1.0 - chance, dice) * lerp(0.3, 1.1, frac(dice * 57.0)), near), lerp(0.45, 0.8, g.y - 5.0 * floor(b.y) < 2.5 ? 1.0 : 0.6), hall);
        field = lerp(0.82, 1.12, FAR_DICE(area + 3.0)) * (1.0 - 0.75 * hole) * (1.0 + 0.7 * pier * (1.0 - bands) + 0.9 * belt - 0.6 * under);
        // What stands out: one side of a fin is lit and the other one dark, a parapet throws a shadow on the glass below it. Side of a window that the light reaches
        float lit = falls.x > 0.0 ? 1.0 : 0.0;
        field *= 1.0 + fins * (0.55 * FAR_COVER(g.x, gp.x, lerp(0.20, 0.74, 1.0 - lit), 0.08) - 0.45 * FAR_COVER(g.x, gp.x, lerp(0.74, 0.20, 1.0 - lit), 0.10));
        field *= 1.0 + bands * (0.45 * FAR_COVER(g.y, gp.y, 0.30, 0.08) - 0.50 * FAR_COVER(g.y, gp.y, 0.82, 0.18));
        field *= 1.0 + (1.0 - fins) * (1.0 - bands) * 0.5 * FAR_COVER(g.x, gp.x, lit > 0.0 ? 0.24 : 0.72, 0.06) * FAR_COVER(g.y, gp.y, 0.20, 0.56) * (1.0 - closed);
        // Water has run down from the belts for a long time
        float2 run = float2(q.x / 1.9, b.y);
        field *= 1.0 - 0.34 * saturate((0.6 - px.x / 1.9) / 0.3) * step(0.66, FAR_DICE(float2(floor(run.x), floor(run.y)) + seed)) * frac(run.y) * lerp(0.4, 1.0, FAR_DICE(float2(floor(run.x), seed)));
    }
}
else if (kind == 2.0 || kind == 3.0)
{
    // Glass of one window. The mesh says where there could be light, here it is decided for every copy of the mesh anew: most are out, some are dim, one of twenty is very bright
    float2 pane = q / float2(1.9, 3.1), pp = px / float2(1.9, 3.1);
    float who = FAR_DICE(float2(floor(Part * 251.0), floor(Instance * 509.0))), tone = frac(who * 61.7), much = frac(who * 23.3);
    float on = saturate((lerp(0.10, 0.95, lively) - who) * 9.0);      // soft, or the edge of a stretch would cut windows in two
    much = much > 0.94 ? 2.2 : lerp(0.35, 1.3, much * much);
    glow = (kind == 3.0 || tone < 0.10 ? Cold : tone < 0.45 ? Window * float3(0.95, 0.72, 0.50) : Window) * on * much
        * lerp(0.8, lerp(0.45, 1.15, FAR_DICE(floor(pane) + floor(Part * 97.0))), saturate((0.7 - max(pp.x, pp.y)) / 0.4));
    shade *= 0.5;
}
else if (kind == 4.0)
    shade *= 0.55;
else if (kind == 0.0)
{
    // Plates and pours with joints between them, each a little lighter or darker, until they are smaller than a pixel. On a pipe only the rings are left, across it the pattern would run too fast
    float2 g = (abs(n.z) < 0.5 ? q : Pos.xy / 100.0) / lerp(float2(8.7, 5.3), float2(17.0, 12.0), Part), gp = max(fwidth(g), 0.001);
    g.x += 0.37 * floor(g.y);
    float seen = saturate((0.55 - max(gp.x, gp.y)) / 0.3), rings = saturate((0.55 - gp.y) / 0.3);
    float seam = max(seen * FAR_COVER(g.x, min(gp.x, 1.0), 0.0, 0.035), rings * FAR_COVER(g.y, min(gp.y, 1.0), 0.0, 0.05));
    float2 plate = float2(seen > 0.0 ? floor(g.x) : 0.0, floor(g.y)) + floor(Part * 97.0);
    field *= (1.0 - 0.42 * seam) * lerp(1.0, lerp(0.86, 1.1, FAR_DICE(plate)), seen);
    // Dirt runs down from the joints
    field *= 1.0 - 0.22 * seen * frac(g.y) * step(0.6, FAR_DICE(plate + 5.0));
}
else if (kind == 5.0)
    glow = Line * lerp(0.6, 1.2, Part);
// What was hung on the walls later: machines and sheds with a lit upper edge and a shadow, and pipes that climb up. Also on plain walls, smaller there
if ((kind == 0.0 || kind == 1.0) && abs(n.z) < 0.5)
{
    float2 cell = kind == 1.0 ? float2(14.0, 12.0) : float2(11.0, 9.0);
    for (int i = 0; i < 2; i++)
    {
        float2 c = q / cell + float2(0.37, 0.61) * i, cp = px / cell, f = frac(c);
        float2 id = floor(c) + floor(Part * 113.0) + 17.0 * i;
        float there = step(FAR_DICE(id + 21.0), (kind == 1.0 ? 0.24 : 0.16)) * saturate((0.35 - max(cp.x, cp.y)) / 0.2);
        float2 size = lerp(float2(0.14, 0.12), float2(0.52, 0.40), float2(FAR_DICE(id + 33.0), FAR_DICE(id + 45.0)));
        float2 corner = lerp(float2(0.14, 0.16), 0.90 - size, float2(FAR_DICE(id + 57.0), FAR_DICE(id + 69.0)));
        float thing = there * FAR_BOX(f, cp, corner, size), shadow = there * FAR_BOX(f, cp, corner - falls * float2(0.085, 0.10), size) * (1.0 - thing);
        field = lerp(field * (1.0 - 0.55 * shadow), lerp(0.62, 1.2, FAR_DICE(id + 81.0)) * (1.0 + 0.55 * there * FAR_BOX(f, cp, corner + float2(0.0, size.y - 0.05), float2(size.x, 0.05))), thing);
        glow *= (1.0 - thing) * (1.0 - 0.4 * shadow);
    }
    float lane = q.x / 19.0 + Part * 7.0, lp = px.x / 19.0, who = FAR_DICE(float2(floor(lane), floor(Part * 131.0)));
    float wide = lerp(0.03, 0.075, frac(who * 17.3)), from = lerp(0.1, 0.8, frac(who * 31.9)), across = (frac(lane) - from) / wide;
    float pipe = step(who, 0.34) * saturate((0.10 - lp) / 0.06) * saturate((frac(lane) - from) / lp + 0.5) * saturate((from + wide - frac(lane)) / lp + 0.5);
    float beside = step(who, 0.34) * saturate((0.10 - lp) / 0.06) * saturate(1.0 - abs(across - 0.5 + 1.1 * sign(falls.x)) / 0.9) * (1.0 - pipe);
    field = lerp(field * (1.0 - 0.45 * beside), 0.55 + 0.85 * saturate(falls.x > 0.0 ? across : 1.0 - across), pipe);
    glow *= 1.0 - pipe;
}
// Whole stretches are older or newer than their neighbours, and warmer or colder
float age = sin(q.x / 31.0 + 9.0 * Part) * sin(q.y / 47.0 + 5.0 * Part + 1.7 * sin(q.x / 53.0));
field *= 1.0 + 0.16 * age;
float3 tint = lerp(float3(1.09, 1.0, 0.89), float3(0.92, 1.0, 1.08), frac(Part * 23.1)) ;
float3 color = Dark * (0.6 + 0.4 * n.z) + Fill * pow(saturate(0.25 + 0.75 * dot(n, FillFrom)), 1.5);
float3 v = Hole.xyz - Pos;
float d = dot(v, v);
color += HoleColor * saturate(dot(n, v) * rsqrt(d)) * exp(-d / (HOLE_REACH * HOLE_REACH));
v = Deep.xyz - Pos;
d = dot(v, v);
color += DeepColor * saturate(dot(n, v) * rsqrt(d)) * exp(-d / (DEEP_REACH * DEEP_REACH));
color *= tint;
return lerp(color * shade * field + glow, INTO_COLOR, INTO);
'''
# What reaches up into a soft ceiling takes on its color, or one would see it end there. `FAR_INTO`: (middle of the ceiling in the map, its color) or None. The ceiling is under() of build_kit_dawn.py
FAR_INTO = None
INTO = 'smoothstep(-60000.0, -12000.0, Pos.z - INTO_Z + 34000.0 * exp(-dot(Pos.xy - INTO_AT, Pos.xy - INTO_AT) / 2.7e10) + 170000.0 * pow(max(0.0, length(Pos.xy - INTO_AT) - 700000.0) / 450000.0, 2.0))'

# Banks of mist at different heights, only on what stands further away: the haze alone gives everything in the distance one tone. `FAR_BANKS`: ((x, y) in the map from where the way is measured, where they begin
# and where they are complete, ((height, half its thickness, how much, color), ...)), all in cm, or None. They wave a little, or they would look like stripes
FAR_BANKS = None


def far_banks():
    (x, y), begin, full, banks = FAR_BANKS
    code = f'float3 seen_ = RESULT;\nfloat far_ = smoothstep({begin:.1f}, {full:.1f}, length(Pos.xy - float2({x:.1f}, {y:.1f})));\nfloat wave_ = sin(Pos.x / 61000.0) + sin(Pos.y / 47000.0 + 1.3) + 0.5 * sin((Pos.x + Pos.y) / 23000.0);\nfloat h_;\n'
    for z, thick, much, color in banks:
        code += f'h_ = (Pos.z - ({z:.1f}) - {0.35 * thick:.1f} * wave_) / {thick:.1f};\nseen_ = lerp(seen_, float3({color[0]}, {color[1]}, {color[2]}), {much} * far_ * exp(-h_ * h_));\n'
    return code + 'return seen_;'


def far_code():
    code = FAR_SHADE_FINE if FAR_FINE else FAR_SHADE
    if FAR_INTO:
        (x, y, z), color = FAR_INTO
        code = code.replace('INTO_COLOR, INTO)', f'float3({color[0]}, {color[1]}, {color[2]}), {INTO})').replace('INTO_AT', f'float2({x:.1f}, {y:.1f})').replace('INTO_Z', f'({z:.1f})')
    else:
        code = code.replace('lerp(color * shade * field + glow, INTO_COLOR, INTO)', 'color * shade * field + glow')
    if FAR_BANKS and FAR_FINE:
        body, last = code.rstrip().rsplit('return ', 1)
        code = body + far_banks().replace('RESULT', last.rstrip(';')) + '\n'
    return (code.replace('FIELDS', COURSES if FAR_COURSES else 'float field = 1.0;').replace('HOLE_REACH', f'{FAR_HOLE_REACH:.1f}').replace('DEEP_REACH', f'{FAR_DEEP_REACH:.1f}')
            .replace('LIT_PART', f'{FAR_LIT:.3f}').replace('HALLS', f'{FAR_HALLS:.4f}').replace('BAY_X', f'{FAR_BAY[0]:.2f}').replace('BAY_Z', f'{FAR_BAY[1]:.2f}'))


def far_material(name):
    """Unlit, about 30 instructions. Fog still covers it, because forward rendering applies fog to every surface."""
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_instanced_static_meshes=True)

    def constant(value, y):
        return node(unreal.MaterialExpressionConstant3Vector, -900, y, constant=unreal.LinearColor(*value, 1)), ''

    position = node(unreal.MaterialExpressionTruncateLWC, -900, 100)
    mel.connect_material_expressions(node(unreal.MaterialExpressionWorldPosition, -1100, 100), '', position, '')
    vertex = node(unreal.MaterialExpressionVertexColor, -900, 300)
    more = dict(Open=(vertex, 'R'), Kind=(vertex, 'B'), Window=constant(FAR_WINDOW, 1000), Cold=constant(FAR_COLD, 1100), Line=constant(FAR_LINE, 1150), Fill=constant(FAR_FILL, 1200), FillFrom=constant(FAR_FILL_FROM, 1300)) if FAR_FINE else {}
    color = custom(node, far_code(), unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                   Pos=(position, ''), Normal=(node(unreal.MaterialExpressionVertexNormalWS, -900, 200), ''),
                   Part=(vertex, 'G'), Instance=(node(unreal.MaterialExpressionPerInstanceRandom, -900, 400), ''),
                   Dark=constant(FAR_DARK, 500), Hole=constant(FAR_HOLE, 600), HoleColor=constant(FAR_HOLE_COLOR, 700),
                   Deep=constant(FAR_DEEP, 800), DeepColor=constant(FAR_DEEP_COLOR, 900), **more)
    if not mel.connect_material_property(color, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f'{name}: color was not connected')
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:1500])
    lib.save_loaded_asset(mat)
    return mat


# --- Towers -------------------------------------------------------------------

TALL = 40000        # height of a segment. Its core is a bit taller, so stacked segments run into each other


def far_shape():
    return Shape(relief=True)       # only for the random value per part


def on_side(r, side, reach, depth):
    """Middle of a part that sticks out of one of the four sides by `depth`, sunk in a little: (x, y) for a position along the side."""
    out = reach + depth / 2 - 400
    return lambda u: {0: (out, u), 1: (u, out), 2: (-out, u), 3: (u, -out)}[side]


def trunk_split(seed):
    """240 x 240 x 400 m. Two slabs with a gap between them, so light comes through. Shelves, fins and thick ducts."""
    r = random.Random(seed)
    s = far_shape().box(-5600, 300, TALL / 2, 7400, 20400, TALL + 900).box(5300, -900, TALL / 2, 8200, 17600, TALL + 1300)
    for z in (4200, 13800, 27500, 35200):               # what holds them together
        s.box(r.uniform(-800, 800), r.uniform(-5000, 5000), z, 7000, r.uniform(4000, 11000), r.uniform(1800, 4600))
    for i in range(9):                                  # fins
        side, depth, tall = i % 4, r.uniform(1800, 4200), r.uniform(9000, 30000)
        x, y = on_side(r, side, 9400, depth)(r.uniform(-7500, 7500))
        thick = r.uniform(900, 1700)
        s.box(x, y, r.uniform(tall / 2, TALL - tall / 2), depth if side % 2 == 0 else thick, thick if side % 2 == 0 else depth, tall)
    for i in range(6):                                  # shelves, each on one or two sides only
        z, w = r.uniform(3000, TALL - 3000), r.uniform(9000, 19000)
        s.box(r.uniform(-4500, 4500), r.uniform(-4500, 4500), z, w, r.uniform(17000, 25000), r.uniform(900, 2300))
    for i in range(20):
        side, depth, w, h = r.randrange(4), r.uniform(900, 3600), r.uniform(2200, 7000), r.uniform(1800, 9000)
        x, y = on_side(r, side, 9400, depth)(r.uniform(-7000, 7000))
        s.box(x, y, r.uniform(h / 2, TALL - h / 2), depth if side % 2 == 0 else w, w if side % 2 == 0 else depth, h)
    for x, y, z, tall, tilt in ((-11200, 2500, 11000, 24000, 16), (11800, -3500, 26000, 21000, -14)):       # slanted supports
        s.box(x, y, z, 1600, 5200, tall, pitch=tilt)
    s.box(1500, -9900, 21000, 1500, 1700, 27000, roll=24)
    for x, y, radius in ((10600, 7900, 1500), (-10200, -7200, 1900), (1200, 9800, 1100)):
        s.tube(x, y, TALL / 2, radius, TALL + 700, 8)
    return s


def trunk_bundle(seed):
    """220 x 220 x 400 m. Huge pipes around a core, held by collars, with boxes that settled between them."""
    r = random.Random(seed)
    s = far_shape().box(0, 0, TALL / 2, 8600, 8600, TALL + 1500)
    for i in range(6):
        a, radius = math.tau * (i + r.uniform(-0.18, 0.18)) / 6, r.uniform(2500, 4600)
        x, y = 6600 * math.cos(a), 6600 * math.sin(a)
        s.tube(x, y, TALL / 2 + 40 * i, radius, TALL + 1000, 10)
        for _ in range(2):
            s.tube(x, y, r.uniform(2500, TALL - 2500), radius + r.uniform(500, 1100), r.uniform(1100, 3000), 10)
    for i, z in enumerate((6500, 18800, 31500)):
        s.box(r.uniform(-900, 900), r.uniform(-900, 900), z, r.uniform(16500, 21500), r.uniform(16500, 21500), r.uniform(1000, 2200), yaw=r.uniform(-9, 9))
    for i in range(16):
        a, w, h = r.uniform(0, math.tau), r.uniform(2200, 6200), r.uniform(2000, 9000)
        s.box(9000 * math.cos(a), 9000 * math.sin(a), r.uniform(h / 2, TALL - h / 2), w, r.uniform(2000, 5000), h, yaw=math.degrees(a))
    for i in range(3):          # branches that leave the bundle
        a, z = r.uniform(0, math.tau), r.uniform(9000, 30000)
        s.path([(7000 * math.cos(a), 7000 * math.sin(a), z - 7000), (10500 * math.cos(a), 10500 * math.sin(a), z - 3500), (12500 * math.cos(a), 12500 * math.sin(a), z + 2500),
                (12000 * math.cos(a), 12000 * math.sin(a), z + 9000), (8000 * math.cos(a), 8000 * math.sin(a), z + 14500)], r.uniform(900, 1500), 8)
    return s


def trunk_grown(seed):
    """About 250 x 250 x 400 m. Blocks piled up without a plan, each a little beside and turned against the one below."""
    r = random.Random(seed)
    s = far_shape().box(600, -400, TALL / 2, 9500, 8300, TALL + 1100)
    z = -600.0
    while z < TALL:
        h = r.uniform(4200, 11500)
        s.box(r.uniform(-3600, 3600), r.uniform(-3600, 3600), z + h / 2, r.uniform(9500, 20500), r.uniform(9500, 20500), h, yaw=r.choice((0, 0, 0, r.uniform(-14, 14))))
        z += h * r.uniform(0.72, 0.98)
    for i in range(24):
        a, w, h, d = r.uniform(0, math.tau), r.uniform(1800, 6500), r.uniform(1500, 11000), r.uniform(1800, 6000)
        reach = r.uniform(7000, 10500)
        s.box(reach * math.cos(a), reach * math.sin(a), r.uniform(h / 2, TALL - h / 2), w, d, h)
    for i in range(4):          # slanted supports
        a, tall = math.tau * i / 4 + r.uniform(-0.5, 0.5), r.uniform(14000, 26000)
        s.box(10000 * math.cos(a), 10000 * math.sin(a), r.uniform(tall / 2, TALL - tall / 2), 1500, r.uniform(2000, 5500), tall, yaw=math.degrees(a), pitch=r.uniform(8, 20) * r.choice((-1, 1)))
    for i in range(3):
        a = r.uniform(0, math.tau)
        s.tube(9800 * math.cos(a), 9800 * math.sin(a), TALL / 2, r.uniform(900, 1500), TALL + 500, 8)
    return s


# --- What grows on towers and layers ---------------------------------------------

def mass(seed):
    """About 260 m wide and 320 m tall, around the origin. Dense in the middle, ragged outside, with parts that hang down."""
    r = random.Random(seed)
    s = far_shape().box(0, 0, 0, 11000, 10000, 15000)
    for i in range(30):
        a, reach, size = r.uniform(0, math.tau), r.uniform(2500, 9500), r.uniform(0.35, 1.0)
        s.box(reach * math.cos(a), reach * math.sin(a), r.uniform(-9500, 8500) * (1.25 - reach / 14000),
              r.uniform(5000, 11000) * size, r.uniform(5000, 11000) * size, r.uniform(3000, 13000) * size, yaw=r.choice((0, 0, r.uniform(-20, 20))))
    for i in range(9):          # long and thin, down
        a, reach, tall = r.uniform(0, math.tau), r.uniform(1000, 9000), r.uniform(6000, 16000)
        s.box(reach * math.cos(a), reach * math.sin(a), -5000 - tall / 2, r.uniform(1000, 2600), r.uniform(1000, 2600), tall)
    for i in range(3):
        a = r.uniform(0, math.tau)
        s.tube(5000 * math.cos(a), 5000 * math.sin(a), -3000, r.uniform(900, 1600), 27000, 8)
    return s


def hanging(seed):
    """Hangs 800 m down from the origin. Shafts of different length, thinner towards the lower end, tied together here and there."""
    r = random.Random(seed)
    s = far_shape().box(0, 0, -21000, 8200, 7000, 46000)
    for i in range(9):
        a = math.tau * i / 9 + r.uniform(-0.3, 0.3)
        reach, w = r.uniform(4500, 9500), r.uniform(2400, 6000)
        tall = r.uniform(18000, 66000) * (1.15 - reach / 16000)
        s.box(reach * math.cos(a), reach * math.sin(a), 2000 - tall / 2, w, w * r.uniform(0.6, 1.3), tall, yaw=r.choice((0, 0, 30)))
    for i in range(4):          # the lower end
        tall = r.uniform(14000, 38000)
        s.box(r.uniform(-3200, 3200), r.uniform(-2800, 2800), -42000 - tall / 2, r.uniform(900, 2400), r.uniform(900, 2400), tall)
    for i in range(7):          # collars
        z = -r.uniform(4000, 50000)
        w = 17000 * (1.0 + z / 80000)
        s.box(r.uniform(-1200, 1200), r.uniform(-1200, 1200), z, w * r.uniform(0.7, 1.1), w * r.uniform(0.7, 1.1), r.uniform(900, 2600))
    for i in range(4):
        a, tall = r.uniform(0, math.tau), r.uniform(30000, 78000)
        s.tube(6000 * math.cos(a), 6000 * math.sin(a), 1000 - tall / 2, r.uniform(800, 1500), tall, 8)
    return s


def roots(seed):
    """Thick pipes that spread from a tower into the layer above it, 800 m wide. Origin in the axis of the tower at the underside of the layer."""
    r = random.Random(seed)
    s = far_shape()
    for i in range(9):
        a = math.tau * i / 9 + r.uniform(-0.25, 0.25)
        reach, start, radius = r.uniform(17000, 40000), -r.uniform(26000, 62000), r.uniform(1100, 2600)
        points = []
        for k in range(8):          # up along the tower first, then outwards
            t = k / 7
            out = 8800 + (reach - 8800) * t ** 2.4
            b = a + 0.35 * t * (1 if i % 2 else -1)
            points.append((out * math.cos(b), out * math.sin(b), start + (4000 - start) * (1 - (1 - t) ** 1.6)))
        s.path(points, radius, 8)
    return s


# --- Layers --------------------------------------------------------------------

def layer_body(r, uneven):
    """1000 x 1000 x 450 m, a piece of a layer with its ragged side at z = 0 and the body above. The sides show what it is made of:
    older layers, pressed together. Neighbors overlap."""
    s = far_shape().box(0, 0, 24000, 92000, 91000, 40000)
    for x in range(4):          # the ragged side is a patchwork of fields at different depths
        for y in range(4):
            low = r.uniform(-uneven, uneven)
            out = 1.0 + (0.05 * r.random() if x in (0, 3) or y in (0, 3) else 0.0)
            s.box((x - 1.5) * 25000 * out, (y - 1.5) * 25000 * out, (low + 8500) / 2, r.uniform(25500, 31000), r.uniform(25500, 31000), 8500 - low)
    for z, thick, grow in ((7200, 2500, 6000), (13000, 1400, 11000), (19800, 4300, 3500), (27500, 1700, 10000), (35500, 5200, 4000), (43000, 2000, 9000)):
        s.box(r.uniform(-1500, 1500), r.uniform(-1500, 1500), z, 97000 + r.uniform(0.3, 1) * grow, 97000 + r.uniform(0.3, 1) * grow, thick)
    for i in range(12):         # broken pieces along the sides
        side, u, w, z = i % 4, r.uniform(-44000, 44000), r.uniform(9000, 30000), r.uniform(4000, 40000)
        depth, tall = r.uniform(5000, 13000), r.uniform(2500, 9000)
        x, y = on_side(r, side, 47000, depth)(u)
        s.box(x, y, z, depth if side % 2 == 0 else w, w if side % 2 == 0 else depth, tall)
    return s


def ceiling(seed):
    """A piece of a layer seen from below: long girders and pipes, wide hanging blocks, a few long ones."""
    r = random.Random(seed)
    s = layer_body(r, 3800)
    for y in (-31000, 4000, 36000):
        s.box(r.uniform(-3000, 3000), y + r.uniform(-4000, 4000), -r.uniform(2000, 4000), r.uniform(88000, 99000), r.uniform(2600, 5200), r.uniform(8000, 12000))
    for i in range(2):          # off the grid
        s.box(r.uniform(-15000, 15000), r.uniform(-15000, 15000), -r.uniform(4000, 6000), r.uniform(60000, 85000), r.uniform(3000, 4500), r.uniform(5000, 9000), yaw=r.uniform(20, 70))
    for i in range(2):
        s.tube(r.uniform(-38000, 38000), 0, -r.uniform(4500, 7500), r.uniform(1500, 2600), 98000, 8, roll=90)
    for i in range(6):
        w, tall = r.uniform(14000, 30000), r.uniform(5000, 11000)
        s.box(r.uniform(-36000, 36000), r.uniform(-36000, 36000), -tall / 2, w, r.uniform(11000, 26000), tall + 3000, yaw=r.choice((0, 0, r.uniform(-30, 30))))
    for i in range(3):
        w, tall = r.uniform(4000, 8000), r.uniform(14000, 30000)
        s.box(r.uniform(-40000, 40000), r.uniform(-40000, 40000), 2000 - tall / 2, w, w * r.uniform(0.6, 1.6), tall)
    return s


def ground(seed):
    """A piece of a layer seen from above, so it is placed upside down: wide terraces, broken plates at odd angles, ridges and pipes. Only few things stand on it."""
    r = random.Random(seed)
    s = layer_body(r, 1700)
    for i in range(9):          # terraces and plates, some tilted
        tilt = r.choice((0, 0, 1)) * r.uniform(3, 11)
        s.box(r.uniform(-33000, 33000), r.uniform(-33000, 33000), -r.uniform(1500, 5000), r.uniform(18000, 48000), r.uniform(14000, 34000), r.uniform(2500, 5500),
              yaw=r.choice((0, 90, r.uniform(-40, 40))), pitch=tilt)
    for i in range(4):          # ridges
        s.box(r.uniform(-25000, 25000), r.uniform(-38000, 38000), -3500, r.uniform(35000, 80000), r.uniform(2200, 4200), r.uniform(8000, 13000), yaw=r.choice((0, 90, r.uniform(-60, 60))))
    for i in range(2):
        s.tube(0, r.uniform(-40000, 40000), -r.uniform(5000, 7000), r.uniform(1700, 3000), 98500, 8, pitch=90)
    for i in range(5):
        w, tall = r.uniform(4000, 11000), r.uniform(7000, 15000)
        s.box(r.uniform(-40000, 40000), r.uniform(-40000, 40000), 1000 - tall / 2, w, r.uniform(5000, 16000), tall, yaw=r.uniform(-25, 25))
    tall = r.uniform(17000, 24000)      # one that leans
    s.box(r.uniform(-30000, 30000), r.uniform(-30000, 30000), 1000 - tall / 2, 4200, 9500, tall, yaw=r.uniform(0, 360), pitch=r.uniform(14, 28))
    return s


# --- Ways and lines ---------------------------------------------------------------

def far_bridge(seed):
    """1000 m along +X, about 60 m wide. An open girder with ducts and with masses that grew on it."""
    r = random.Random(seed)
    s = far_shape().box(50000, 0, 0, 100800, 5200, 3000).box(50000, 300, -8800, 98000, 2600, 2100)
    for i in range(12):
        if i in (4, 9):         # missing
            continue
        s.box(4200 + 8300 * i, 150, -4900, 1300, 1900, 7400)
    s.tube(50000, 3400, -1900, 1100, 99500, 8, pitch=90).tube(50000, -3300, -700, 800, 100200, 8, pitch=90)
    for i in range(9):
        w, h = r.uniform(3500, 12000), r.uniform(2500, 8000)
        s.box(r.uniform(9000, 91000), r.uniform(-1800, 1800), r.uniform(-7000, 3500), w, r.uniform(4500, 9500), h)
    for i in range(5):
        tall = r.uniform(6000, 21000)
        s.box(r.uniform(8000, 92000), r.uniform(-1500, 1500), -8000 - tall / 2, r.uniform(900, 1900), r.uniform(900, 1900), tall)
    return s


def frame(seed):
    """A skeleton of 200 x 200 x 200 m, origin at the bottom. Not finished: beams are missing and only a few fields are filled."""
    r = random.Random(seed)
    s = far_shape().box(-9000, -9000, 10000, 1500, 1500, 20500)
    for x in (-9000, 0, 9000):
        for y in (-9000, 0, 9000):
            if (x, y) != (-9000, -9000):
                tall = r.choice((20300, 20300, 20300, 14500, 25500))
                s.box(x, y, tall / 2, 1300 + r.uniform(0, 250), 1300 + r.uniform(0, 250), tall)
    for z in (6200, 13000, 19700):
        for u in (-9000, 0, 9000):
            for along_x in (True, False):
                if r.random() < 0.2:
                    continue
                reach = r.uniform(18000, 22500)
                s.box(0 if along_x else u, u if along_x else 0, z + r.uniform(-90, 90), reach if along_x else 1000, 1000 if along_x else reach, 1100)
    for i in range(5):
        x, y, z = r.choice((-4500, 4500)), r.choice((-4500, 4500)), r.choice((2800, 9600, 16300))
        s.box(x + r.uniform(-300, 300), y + r.uniform(-300, 300), z, r.uniform(6500, 9500), r.uniform(6500, 9500), r.uniform(4500, 7200))
    return s


def hoses(seed):
    """Five hoses, 1000 m along +X. They leave together, sag by 90 to 200 m at different places and arrive together."""
    r = random.Random(seed)
    s = far_shape()
    for i in range(5):
        y0, z0, sag, radius = (i - 2) * 1500 + r.uniform(-300, 300), r.uniform(-900, 900), r.uniform(9000, 20000), r.choice((430, 600, 850))
        lean, drift = r.uniform(0.85, 1.2), r.uniform(-2600, 2600)
        points = []
        for k in range(15):
            t = k / 14
            u = t ** lean
            points.append((100000 * t, y0 + drift * math.sin(math.pi * t), z0 - 4 * sag * u * (1 - u)))
        s.path(points, radius, 6)
    return s


# --- The machines that build --------------------------------------------------------

BRICK = (8000, 8000, 5000)


def brick():
    """What a machine places: 80 x 80 x 50 m, origin at the middle of the bottom. A frame with a core, so the joints stay visible."""
    s = far_shape().box(0, 0, 2500, 7500, 7300, 4650)
    for x in (-3500, 3500):
        for y in (-3500, 3500):
            s.box(x, y, 2490, 1150, 1100, 4960)
    s.box(-700, 0, 2300, 5200, 8050, 1500).box(300, 0, 3050, 8100, 4600, 1300)
    return s


def climber():
    """Rides on a post along Z, origin in its axis. 80 m wide, 130 m tall."""
    s = far_shape().box(0, 0, 11800, 5200, 5600, 5200)
    for z, w in ((1500, 6300), (6700, 4300), (17100, 6900)):
        s.box(0, 0, z, w, w * 0.92, 1700)
    for x, y in ((-2300, -2100), (2300, 2100), (-2250, 2150), (2350, -2150)):
        s.box(x, y, 9300, 1050, 1000, 17300)
    return s.box(-4300, 300, 12700, 4600, 3400, 3300)


def arm():
    """Origin where the machine holds the block: the middle of its bottom. The beam lies above the block and reaches back along -X."""
    # Open and tall like a crane, with a mast, stays and a claw. A plain beam with a load below it looked like a rifle.
    s = far_shape()
    for y in (-2100, 2100):
        s.box(-10800, y, 11800, 29000, 850, 900)
    s.box(-11800, 0, 16900, 24000, 900, 850)
    for i, x in enumerate((-20500, -15500, -10500, -5500)):
        s.box(x, 0, 14350, 850, 1000, 6400, pitch=38 if i % 2 else -38)
        s.box(x + 2500, 0, 11750, 900, 5000, 800)
    s.box(-23500, 0, 17500, 2300, 2500, 17000)                  # mast
    s.box(-11500, 0, 20900, 25500, 800, 800, pitch=-20)         # stay from its top to the tip
    s.box(-27200, 0, 12500, 3000, 5600, 5000)                   # weight on the other side
    s.box(0, 0, 11300, 6600, 6200, 1300)                        # claw, holds the block on four sides
    for x, y in ((-2700, -2500), (2700, 2500), (-2650, 2550), (2750, -2450)):
        s.box(x, y, 7000, 900, 850, 8000)
    return s


# --- Build --------------------------------------------------------------------------

far = far_material('M_Far')
meshes = {}
for name, shape in (
        ('SM_Far_Trunk_A', trunk_split(3)), ('SM_Far_Trunk_B', trunk_bundle(5)), ('SM_Far_Trunk_C', trunk_grown(8)),
        ('SM_Far_Mass_A', mass(11)), ('SM_Far_Mass_B', mass(12)), ('SM_Far_Hanging', hanging(21)), ('SM_Far_Roots', roots(22)),
        ('SM_Far_Ceiling_A', ceiling(31)), ('SM_Far_Ceiling_B', ceiling(32)), ('SM_Far_Ground_A', ground(33)), ('SM_Far_Ground_B', ground(34)),
        ('SM_Far_Bridge', far_bridge(41)), ('SM_Far_Frame', frame(42)), ('SM_Far_Hoses', hoses(43)),
        ('SM_Far_Brick', brick()), ('SM_Far_Climber', climber()), ('SM_Far_Arm', arm()),
        ('SM_Far_Block', far_shape().box(0, 0, 0, 100, 100, 100))):
    meshes[name] = static_mesh(name, shape, far, lods=False)

RESULT = report(meshes)
