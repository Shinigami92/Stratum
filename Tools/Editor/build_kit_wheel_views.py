"""Builds what one sees around the great wheel, in /Game/Stratum/Greybox. Units are cm. Safe to run again. Needs build_textures.py, build_kit.py and build_surfaces.py.

  SM_Wheel_Fall         a column of falling dust, origin at its top, 5900 down. Thin at the top and 620 wide at its foot, its edge is torn and everything in it falls
  SM_Wheel_Hopper       where it comes from, origin at its mouth: a hopper that hangs on four rods, 860 across, 520 tall without the rods
  SM_Wheel_Heap         and where it lands, origin on the floor, 1300 across
  SM_Wheel_Port         round window of 6 m, faces +X, origin in the middle. Its lining goes 178 back and fills a square opening of 660. What lies behind it is real,
                        see behind_the_port() in place_wheel.py
  SM_Wheel_Second       a cog of 13 m, turns around its Z axis, 216 thick at the hub
  SM_Wheel_Hole, _View  round opening of 5 m into another shaft, with cold light in it and a ring with ribs and bolts around it
  SM_Wheel_Plate_A, _B  riveted plates of 290 x 240 for the walls of the funnel, face +X, origin in the middle of the back
  SM_Wheel_Streaks      what ran down a wall, 420 wide and 900 down from the origin, faces +X
  SM_Wheel_Room, _View  window of 520 x 300 into a room with a lamp, a table, shelves and somebody's coat
  SM_Wheel_Trolley      a small cage that hangs from a rail and drives along +X, origin at the rail

The halls behind the hole and the window of the room aren't there. Their material works out for every pixel where the view would hit something, like the mouth in build_kit_shaft3.py.
Place the views as single actors that are only turned around Z.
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
importlib.reload(kit_lib)       # an open editor would keep the old version
import round_lib
importlib.reload(round_lib)
from kit_lib import custom, existing, lib, material, mel, new_material, report, static_mesh
from round_lib import Curve, Line, Round, rect, upright

KINDS = unreal.CustomMaterialOutputType
UNLIT = unreal.MaterialShadingModel.MSM_UNLIT
FALL, FOOT = 5900.0, 620.0
meshes = {}


# --- Materials ------------------------------------------------------------------------------------------------------------

def linked(source, pin, target, name=''):
    if not mel.connect_material_expressions(source, pin, target, name):
        raise RuntimeError(f'{source.get_name()} was not connected to {name or target.get_name()}')
    return target


def finished(name, mat, look):
    if not mel.connect_material_property(look, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f'{name}: the result was not connected')
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:900])
    return mat


def passed(node, source, y):
    """From the vertex to the pixel shader."""
    return linked(source, '', node(unreal.MaterialExpressionVertexInterpolator, -900, y)), ''


# In the space of the window: `Pos` on its sheet, `d` where the view goes, -X is in
LOOK = '''
const float3 w = -normalize(Toward);
const float2 A = normalize(Axis.xy);
float3 d = float3(dot(w.xy, A), dot(w.xy, float2(-A.y, A.x)), w.z);
if (d.x > -0.02) return AIR;                                            // along the wall
d += 0.0002 * (1.0 - step(0.0001, abs(d)));
'''
# A round shaft: the opening is in its wall, its axis runs upright 9 m behind it
HOLE = LOOK + '''
const float2 q = Pos.xy + float2(930.0, 0.0);
const float a = dot(d.xy, d.xy), b = dot(q, d.xy), c = dot(q, q) - 900.0 * 900.0;
const float t = (sqrt(max(b * b - a * c, 0.0)) - b) / a;
const float3 h = float3(q, Pos.z) + d * t;
const float around = atan2(h.y, h.x) * 900.0;
const float soft = 3.0 + 0.0016 * t;
const float ring = smoothstep(26.0 + soft, 26.0, abs(frac(h.z / 420.0) - 0.5) * 420.0);
const float post = smoothstep(16.0 + soft, 16.0, abs(frac(around / 353.43) - 0.5) * 353.43);
const float3 lamp = float3(-560.0, 420.0, 470.0);
const float3 to = lamp - h;
float3 color = GLOW * lerp(0.6, 1.35, max(ring, post)) / (1.0 + dot(to, to) / 150000.0) + AIR * lerp(0.6, 1.3, ring);
color = lerp(color, 2.2 * AIR, saturate(abs(h.z) / 3600.0));
const float3 miss = float3(q, Pos.z) + d * dot(lamp - float3(q, Pos.z), d) - lamp;
color += LAMP * smoothstep(1.0, 0.5, max(length(miss.xy) / 14.0, abs(miss.z) / 120.0));
const float bridge = (-930.0 - Pos.x) / d.x;                            // a bridge through its middle
const float2 s = Pos.yz + d.yz * bridge;
const float black = smoothstep(20.0 + soft, 20.0, abs(s.y + 150.0)) + smoothstep(3.0 + soft, 3.0, abs(s.y + 30.0))
                  + smoothstep(3.0 + soft, 3.0, abs(frac(s.x / 190.0) - 0.5) * 190.0) * step(abs(s.y + 80.0), 55.0);
return lerp(color, AIR * 0.4, saturate(black));
'''
# A room, 460 deep. Shelves at the back, a table with somebody's things, a coat on the wall
ROOM = LOOK + '''
const float3 lo = float3(-460.0, -330.0, -150.0), hi = float3(20.0, 330.0, 175.0);
const float3 ends = (float3(lo.x, d.y > 0.0 ? hi.y : lo.y, d.z > 0.0 ? hi.z : lo.z) - Pos) / d;
const float t = min(ends.x, min(ends.y, ends.z));
const float3 h = Pos + d * t;
float3 n = float3(1.0, 0.0, 0.0);
if (t == ends.y) n = float3(0.0, -sign(d.y), 0.0);
if (t == ends.z) n = float3(0.0, 0.0, -sign(d.z));
const float3 lamp = float3(-250.0, 70.0, 108.0);
const float3 to = lamp - h;
const float light = (0.25 + saturate(dot(n, normalize(to)))) / (1.0 + dot(to, to) / 26000.0);
float tone = 1.0;
if (n.x > 0.5)
{
    const float2 g = float2(h.y / 34.0, (h.z + 40.0) / 62.0);
    const float2 cell = floor(g);
    const float some = frac(sin(dot(cell, float2(41.7, 289.1))) * 9371.3);
    const float2 f = frac(g);
    const float shelf = step(-40.0, h.z) * step(h.z, 146.0) * step(h.y, 60.0) * step(-280.0, h.y);
    const float thing = step(0.08, f.x) * step(f.y, 0.25 + 0.62 * some);
    tone = lerp(0.8, lerp(lerp(0.14, 0.35 + 0.9 * frac(7.0 * some), thing), 1.3, step(f.y, 0.08)), shelf);
}
else tone = n.z > 0.5 ? 0.6 : 0.85 - 0.25 * step(0.94, frac(h.x / 115.0));
float3 color = GLOW * light * tone + AIR;
const float3 miss = Pos + d * dot(lamp - Pos, d) - lamp;
color += LAMP * smoothstep(1.0, 0.75, length(miss * float3(1.0, 1.0, 1.4)) / 13.0);
const float t1 = (-190.0 - Pos.x) / d.x;                                // black against the light: table, bottle, box, chair
const float2 s = Pos.yz + d.yz * t1;
float black = step(abs(s.y + 62.0), 4.0) * step(abs(s.x - 30.0), 105.0) + step(abs(abs(s.x - 30.0) - 98.0), 4.0) * step(s.y, -62.0);
black += step(abs(s.x - 70.0), 6.0) * step(abs(s.y + 44.0), 16.0) + step(abs(s.x + 20.0), 24.0) * step(abs(s.y + 46.0), 13.0) + step(length((s - float2(-150.0, -84.0)) / float2(26.0, 5.0)), 1.0)
       + step(abs(abs(s.x + 150.0) - 21.0), 2.5) * step(s.y, -84.0) + step(abs(s.x + 172.0), 2.5) * step(abs(s.y + 60.0), 30.0);
const float t3 = (-440.0 - Pos.x) / d.x;
const float2 k = Pos.yz + d.yz * t3 - float2(185.0, 20.0);
black += step(abs(k.x) - 0.16 * (60.0 - k.y), 16.0) * step(abs(k.y), 62.0);
return lerp(color, AIR * 0.6, saturate(black));
'''


def view_material(name, code, air, glow, lamp):
    mat, node = new_material(name, shading_model=UNLIT)
    for key, value in (('AIR', air), ('GLOW', glow), ('LAMP', lamp)):
        code = code.replace(key, 'float3({:.4f}, {:.4f}, {:.4f})'.format(*value))
    turned = node(unreal.MaterialExpressionTransform, -1100, 300, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                  transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    linked(node(unreal.MaterialExpressionConstant3Vector, -1300, 300, constant=unreal.LinearColor(1, 0, 0, 0)), '', turned)
    inputs = dict(Pos=passed(node, node(unreal.MaterialExpressionLocalPosition, -1100, 0), 0), Axis=passed(node, turned, 300), Toward=(node(unreal.MaterialExpressionCameraVectorWS, -900, 500), ''))
    if 'Time' in code:
        inputs['Time'] = node(unreal.MaterialExpressionTime, -900, 650), ''
    return finished(name, mat, custom(node, code, KINDS.CMOT_FLOAT3, **inputs))


# Falling dust. Its light is what the lamps on the floor of the hall give, so its foot is brightest. Two layers of noise run down at different speeds and tear its edge
DUST = '''
const float3 Cam = Parameters.WorldPosition_CamRelative;
const float dist = length(Cam);
const float2 way = normalize(Cam.xy);
const float facing = saturate(-dot(normalize(Local.xy), way));          // 1 in the middle of the column, 0 at its edge
const float2 px = ddx(Local.xy), py = ddy(Local.xy);
const float r2 = max(dot(Local.xy, Local.xy), 1.0);
const float turn = atan2(Local.y, Local.x) / 6.2831853;
const float2 du = float2(Local.x * px.y - Local.y * px.x, Local.x * py.y - Local.y * py.x) / (6.2831853 * r2);
const float2 dz = float2(ddx(Local.z), ddy(Local.z));
const float n1 = Texture2DSampleGrad(Clouds, CloudsSampler, float2(2.0 * turn, Local.z / 3800.0 + 0.17 * Time), float2(2.0 * du.x, dz.x / 3800.0), float2(2.0 * du.y, dz.y / 3800.0)).r;
const float n2 = Texture2DSampleGrad(Clouds, CloudsSampler, float2(5.0 * turn + 0.37, Local.z / 2400.0 + 0.36 * Time), float2(5.0 * du.x, dz.x / 2400.0), float2(5.0 * du.y, dz.y / 2400.0)).g;
const float n = 0.55 * n1 + 0.45 * n2;
const float low = saturate(-Local.z / FALL);
const float torn = saturate((facing + lerp(2.4, 3.6, low) * (n - 0.60)) * 1.5);
const float body = torn * torn * smoothstep(0.32, 0.62, n);
const float ends = saturate(-Local.z / 60.0) * saturate((Local.z + FALL) / 420.0);
return COLOR * body * ends * lerp(0.55, 1.0, low) * exp(-dist / 14000.0) * saturate((dist - 200.0) / 500.0);
'''


def fall_material(name, color):
    mat, node = new_material(name, shading_model=UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF,
                             use_translucency_vertex_fog=False)
    clouds = lib.load_asset('/Game/Stratum/Textures/T_Noise') if lib.does_asset_exist('/Game/Stratum/Textures/T_Noise') else None
    if not clouds:
        raise RuntimeError('T_Noise is missing. Run build_textures.py first.')
    code = DUST.replace('COLOR', 'float3({:.4f}, {:.4f}, {:.4f})'.format(*color)).replace('FALL', f'{FALL:.1f}')
    return finished(name, mat, custom(node, code, KINDS.CMOT_FLOAT3, Local=passed(node, node(unreal.MaterialExpressionLocalPosition, -1100, 0), 0), Time=(node(unreal.MaterialExpressionTime, -900, 200), ''),
                                      Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 350, texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), '')))


# --- Shapes ----------------------------------------------------------------------------------------------------------------

def fall():
    """Wider and wider, and at its foot it runs apart."""
    n = 26
    line = [(70 + 210 * (k / n) + 60 * (k / n) ** 2 + (FOOT - 340) * max(0.0, (k / n - 0.72) / 0.28) ** 2.2, -FALL * k / n) for k in range(n + 1)]
    return Round().lathe(0, 0, 0, line[::-1], sides=28, smooth=True, size=99999)


def hopper():
    s = Round()
    s.lathe(0, 0, 0, [(66, 0), (74, 0), (430, 330), (430, 520), (418, 520), (418, 334), (66, 8)], sides=8, size=800)
    for z, r, wide in ((14, 92, 26), (170, 266, 24), (330, 437, 34), (508, 438, 30)):            # hoops around it
        for k in range(8):
            a = math.radians(45 * k + 22.5)
            q = r * math.cos(math.pi / 8)
            s.box(q * math.cos(a), q * math.sin(a), z, 20, 2 * r * math.sin(math.pi / 8) + 6, wide, yaw=45 * k + 22.5, size=60, bevel=1.5)
    for k in range(8):                              # ribs down to the mouth
        a = math.radians(45 * k)
        s.bar((88 * math.cos(a), 88 * math.sin(a), 10), (442 * math.cos(a), 442 * math.sin(a), 334), 16, 26, size=60)
    for k in range(4):                              # rods up into the dark
        a = math.radians(90 * k + 45)
        s.tube(436 * math.cos(a), 436 * math.sin(a), 1500, 7, 2020, 8, size=60)
        s.box(436 * math.cos(a), 436 * math.sin(a), 520, 44, 44, 60, yaw=90 * k + 45, size=60)
    s.box(0, 0, 46, 250, 30, 24, size=60).box(0, 118, 46, 60, 60, 60, size=60)                    # slide that shuts no more
    return s


def heap():
    r = random.Random(77)
    lumps = [(r.uniform(0, math.tau), r.uniform(1.5, 5.5), r.uniform(6, 34)) for _ in range(7)]
    line = [(650 * (1 - k / 11) ** 0.8, 270 * (k / 11) ** 1.35 - 8) for k in range(12)]
    return Round().lathe(0, 0, 0, line, sides=28, smooth=True, size=1200, dent=lambda a, h: sum(size * math.sin(a * round(f) + at + h / 60) for at, f, size in lumps) * (1 - min(1, h / 280)))


def hoop(s, inner, outer, back, front, steps=64, bevel=1.5, size=None):
    """A ring in the plane of the wall. `inner`, `outer`: its radii."""
    return s.loft(upright(inner, 0).stations(0, 360, steps), rect(0, outer - inner, back, front), bevel, (), (), (False, False), size=size or outer - inner)


def around(count, first=0.0):
    """Cosine and sine of `count` directions."""
    return [(math.cos(math.radians(first + 360 / count * i)), math.sin(math.radians(first + 360 / count * i))) for i in range(count)]


def port():
    s = Round()
    r, half, n = 296.0, 335.0, 28           # the lining: a block with a round hole, out of two halves
    for side in (-1, 1):
        circle = [(side * r * math.sin(math.pi * i / n), r * math.cos(math.pi * i / n)) for i in range(n + 1)]
        section = [(0, -half), (side * half, -half), (side * half, half), (0, half), *circle]
        s.loft(Line((-178, 0, 0), (-38, 0, 0)).stations(), section, 0, {0, 1, 2, 3, n + 4}, range(5, n + 4), (False, True), size=9999)
    hoop(s, 284, 300, -62, 4)               # the frame of the window
    hoop(s, 298, 356, -40, -18)             # the flange that holds it on the wall
    hoop(s, 352, 368, -42, -6)
    hoop(s, 280, 292, -176, -160)           # and one at the far end of the lining
    for i, (c, q) in enumerate(around(24)):
        s.bar((-14, 299 * c, 299 * q), (-14, 354 * c, 354 * q), 20, 9, size=16, bevel=1)
    for c, q in around(48, 3.75):
        s.tube(-15.5, 336 * c, 336 * q, 5.2, 6, 6, pitch=90, size=8, bevel=0.8)
    for c, q in around(24, 7.5):
        s.tube(5, 292 * c, 292 * q, 3.4, 4, 6, pitch=90, size=6)
    for y in (-99, 99):                     # bars
        s.box(-12, y, 0, 10, 14, 2 * math.sqrt(286 ** 2 - 99 ** 2), size=14, bevel=1)
        for z in (-14, 14):
            s.tube(-4, y, z, 2.6, 4, 6, pitch=90, size=5)
        s.box(-5.5, y, 0, 3, 34, 44, size=20, bevel=0.6)
    s.box(-22, 0, 0, 10, 570, 14, size=14, bevel=1)
    for y, z in ((-318, -318), (-318, 318), (318, -318), (318, 318)):                      # the corners of the lining
        s.box(-36, y * 0.965, z * 0.965, 4, 40, 40, roll=45, size=20, bevel=0.8)
    return s.box(-22, 0, -382, 50, 420, 38, size=60, bevel=2)


def second_wheel():
    """A cog of 40 teeth, two of them broken off. Eight spokes, one of them has been mended."""
    s, up = Round(), (0.0, 0.0, 0.0)

    def band(radius, *section, steps=72, bevel=0.0, size=None):
        s.loft(Curve(radius, up, (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)).stations(0, 360, steps), rect(*section), bevel, (), (), (False, False), size=size)

    band(556, 0, 12, -47, 47, size=60)
    for z in (-1, 1):
        band(552, 0, 82, *sorted((z * 46, z * 60)), bevel=1.5, size=90)
        band(620, 0, 18, *sorted((z * 59, z * 70)), bevel=1.5, size=18)
        band(550, 0, 14, *sorted((z * 59, z * 68)), size=14)
        band(322, 0, 26, *sorted((z * 30, z * 38)), size=26)
        for c, q in around(56):
            s.tube(594 * c, 594 * q, z * 61, 5, 5, 6, size=8)
    band(330, 0, 10, -31, 31, size=30)
    for i, (c, q) in enumerate(around(40)):
        if i in (12, 13):                   # what is left of them
            s.box(637 * c, 637 * q, 0, 20, 50, 100, yaw=9 * i + 6, pitch=8, size=40)
            continue
        with s.at(yaw=9 * i):
            s.box(634, 0, 0, 30, 58, 116, size=60, bevel=2)
            s.box(660, 0, 0, 34, 42, 112, size=40, bevel=4)
    for i in range(8):
        with s.at(yaw=45 * i + 4):
            s.box(330, 0, 0, 470, 12, 62, size=60)
            for z in (-1, 1):
                s.box(330, 0, z * 36, 470, 46, 10, size=46, bevel=1)
                s.box(522, 0, z * 42.5, 74, 104, 5, size=60)
                s.box(142, 0, z * 42.5, 80, 84, 5, size=60)
                for x in (500, 542):
                    for y in (-38, 38):
                        s.tube(x, y, z * 46, 4, 4, 6, size=7)
            if i == 3:
                s.box(396, 3, 44, 168, 76, 6, yaw=3, size=60, bevel=1)
                s.box(396, 1, -44, 150, 70, 6, yaw=-2, size=60, bevel=1)
                for x in (330, 374, 418, 462):
                    for y in (-26, 30):
                        s.tube(x, y, 48, 4, 5, 6, size=7)
            if i == 6:                      # a weight against the turning that never got even
                s.box(450, 0, 0, 130, 118, 96, size=90, bevel=3)
    s.lathe(0, 0, 0, [(0, -108), (58, -108), (62, -104), (62, -66), (116, -62), (120, -58), (120, 58), (116, 62), (62, 66), (62, 104), (58, 108), (0, 108)], 32, size=200)
    for z in (-1, 1):
        for c, q in around(12):
            s.tube(94 * c, 94 * q, z * 64, 7, 8, 6, size=12)
    return s


def hole():
    """A round opening with a ring around it: lip, flange with ribs and bolts, an outer band, and four brackets that hold it on the wall."""
    s = Round()
    hoop(s, 254, 270, -26, 24, size=30)
    hoop(s, 268, 322, -4, 9, size=54)
    hoop(s, 318, 336, -6, 20, size=30)
    for c, q in around(24):
        s.bar((13, 269 * c, 269 * q), (13, 320 * c, 320 * q), 16, 8, size=16, bevel=1)
    for c, q in around(48, 3.75):
        s.tube(10.5, 304 * c, 304 * q, 4.6, 6, 6, pitch=90, size=9, bevel=0.8)
    for c, q in around(24, 7.5):
        s.tube(10, 283 * c, 283 * q, 3.2, 4, 6, pitch=90, size=7)
    for i, (c, q) in enumerate(around(4, 45)):
        s.box(8, 356 * c, 356 * q, 16, 58, 96, roll=(135, 45)[i % 2], size=50, bevel=2)
        for d in (-30, 30):
            s.tube(18, 362 * c - d * q, 362 * q + d * c, 5, 6, 6, pitch=90, size=10)
    s.box(12, 0, -372, 30, 360, 22, size=30, bevel=2)       # a gutter below it, and the pipe out of it
    s.path([(12, 150, -380), (12, 150, -470), (12, 164, -500), (12, 164, -640)], 9, 10, size=18)
    s.box(6, 164, -560, 14, 40, 10, size=14)
    return s


def plate(kind):
    """`kind` 1 has a cross of iron on it and a patch."""
    s = Round().box(2.5, 0, 0, 9, 286, 236, size=200, bevel=1.5)
    for y in (-136, 136):
        s.box(9, y, 0, 6, 14, 232, size=20)
    for z in (-111, 111):
        s.box(8.4, 0, z, 6, 262, 14, size=20)
    for i in range(12):
        for z in (-111, 111):
            s.tube(12, -121 + 22 * i, z, 2.6, 3, 6, pitch=90, size=5)
    for i in range(9):
        for y in (-136, 136):
            s.tube(12.6, y, -88 + 22 * i, 2.6, 3, 6, pitch=90, size=5)
    if kind:
        s.box(13, 0, 0, 14, 10, 206, size=20).box(12, 0, 0, 12, 256, 10, size=20)
        s.box(9, 64, -52, 5, 88, 70, roll=3, size=50, bevel=0.8)
        for y, z in ((30, -80), (98, -78), (32, -24), (97, -22)):
            s.tube(12, y, z, 2.6, 3, 6, pitch=90, size=5)
    return s


def streaks():
    """Dark tongues that get thinner on their way down."""
    r, s = random.Random(29), Round()
    for i in range(13):
        y, wide, long, bow = -200 + 33 * i + r.uniform(-10, 10), r.uniform(16, 46), r.uniform(260, 900), r.uniform(-9, 9)
        s.sheet(2, 10, lambda u, v, y=y, wide=wide, long=long, bow=bow, k=i: (
            0.7 + 0.12 * (k % 3), y + (u - 0.5) * wide * (0.55 + 0.45 * math.cos(math.pi * v) + 0.05) + bow * math.sin(3 * v + k), -long * v), size=99999, up=(1.0, 0.0, 0.0))
    return s


def room():
    s = Round()
    for y in (-1, 1):
        s.box(6, y * 276, 0, 34, 32, 332, size=40, bevel=2)
    for z in (-1, 1):
        s.box(6.5, 0, z * 166, 36, 586, 32, size=40, bevel=2)
    s.box(30, 0, -172, 70, 600, 14, size=40, bevel=2)                                             # sill
    for y in (-87, 87):
        s.box(-2, y, 0, 8, 9, 304, size=20)
    s.box(-2.4, 0, 52, 8, 524, 8, size=20)
    return s


def disc(radius, sides):
    s = Round()

    def build(out, error):
        points = [(0.0, radius * math.cos(math.tau * k / sides), radius * math.sin(math.tau * k / sides)) for k in range(sides)]
        out.add([(0.0, 0.0, 0.0), *points], [(1.0, 0.0, 0.0)] * (sides + 1), [(0, k + 1, (k + 1) % sides + 1) for k in range(sides)])
    return s.part(99999, build)


def pane(wide, tall):
    return Round().sheet(2, 2, lambda u, v: (0.0, wide * (u - 0.5), tall * (v - 0.5)), size=99999, up=(1.0, 0.0, 0.0))


def trolley():
    s = Round()
    for x in (-52, 52):
        s.tube(x, 0, 9, 13, 16, 12, roll=90, size=26)
        s.box(x, -11, -14, 14, 5, 62, size=14)
    s.box(0, -11, -46, 150, 12, 14, size=30)
    s.tube(0, -11, -92, 5, 84, 8, size=20)
    s.box(0, 0, -138, 190, 130, 10, size=60, bevel=1).box(0, 0, -330, 190, 130, 10, size=60, bevel=1)
    for x in (-90, 90):
        for y in (-60, 60):
            s.box(x, y, -234, 9, 9, 190, size=30)
    for z in (-292, -256):
        for y in (-60, 60):
            s.box(0, y, z, 176, 5, 5, size=20)
        s.box(-90, 0, z, 5, 116, 5, size=20).box(90, 0, z, 5, 116, 5, size=20)
    s.box(30, 10, -297, 80, 70, 56, yaw=11, size=40, bevel=1.5).box(-46, -14, -306, 50, 60, 38, yaw=-7, size=40, bevel=1.5)
    return s


metal, sand = existing('M_Metal'), existing('M_Sand')
cold = (0.0052, 0.0070, 0.0088)
views = {
    'Hole': view_material('M_Wheel_Hole_View', HOLE, cold, (0.150, 0.190, 0.235), (2.6, 3.0, 3.4)),
    'Room': view_material('M_Wheel_Room_View', ROOM, (0.0070, 0.0046, 0.0028), (0.42, 0.265, 0.140), (3.4, 2.4, 1.5))}


def add(name, shape, material=metal, **more):
    meshes[name] = static_mesh(name, shape, material, **{'lod_scale': 1.0, **more})


def add_flat(name, shape, material):
    """Without coarser levels, and not part of the distance map that darkens edges."""
    add(name, shape, material, lods=False)
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    settings = sms.get_lod_build_settings(meshes[name], 0)
    settings.set_editor_property('distance_field_resolution_scale', 0.0)
    settings.set_editor_property('bGenerateLightmapUVs', False)
    sms.set_lod_build_settings(meshes[name], 0, settings)
    lib.save_loaded_asset(meshes[name])


add_flat('SM_Wheel_Fall', fall(), fall_material('M_Wheel_Fall', (0.145, 0.086, 0.040)))
add('SM_Wheel_Hopper', hopper(), thin=6.0)
add('SM_Wheel_Heap', heap(), sand)
add('SM_Wheel_Port', port(), thin=6.0)
add('SM_Wheel_Second', second_wheel(), thin=6.0)
add('SM_Wheel_Hole', hole(), thin=2.0)
add_flat('SM_Wheel_Hole_View', disc(270, 24), views['Hole'])
add('SM_Wheel_Plate_A', plate(0), thin=3.0)
add('SM_Wheel_Plate_B', plate(1), thin=3.0)
add('SM_Wheel_Streaks', streaks(), material('M_Wheel_Streaks', (0.030, 0.027, 0.024), 0.9), lods=False)
add('SM_Wheel_Room', room(), thin=4.0)
add_flat('SM_Wheel_Room_View', pane(522, 302), views['Room'])
add('SM_Wheel_Trolley', trolley(), thin=4.0)
RESULT = report(meshes)
