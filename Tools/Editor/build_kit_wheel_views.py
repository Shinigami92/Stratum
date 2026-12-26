"""Builds what one sees around the great wheel, in /Game/Stratum/Greybox. Units are cm. Safe to run again. Needs build_textures.py, build_kit.py and build_surfaces.py.

  SM_Wheel_Fall         a column of falling dust, origin at its top, 5900 down. Thin at the top and 620 wide at its foot, its edge is torn and everything in it falls
  SM_Wheel_Hopper       where it comes from, origin at its mouth: a hopper that hangs on four rods, 860 across, 520 tall without the rods
  SM_Wheel_Heap         and where it lands, origin on the floor, 1300 across
  SM_Wheel_Port         round window of 6 m, faces +X, origin in the middle. Its lining goes 178 back and fills a square opening of 660. What lies behind it is real,
                        see behind_the_port() in place_wheel.py
  SM_Wheel_Second       a cog of 13 m, turns around its Z axis, 216 thick at the hub
  SM_Wheel_Hole         round opening of 5 m in a wall of 80, faces +X: a ring with ribs and bolts around it, a gutter below, and its lining, which goes 100 back
  SM_Wheel_Shaft        two floors of the round shaft behind it, 840 tall, origin on its axis. 770 in radius, and only 240 degrees of it: from -160 to 80, or it would hide itself
  SM_Wheel_Shaft_Iron   for each of them a ledge with a railing at 54, pipes and a ladder
  SM_Wheel_Shaft_Foot   its floor, all around
  SM_Wheel_Plate_A, _B  riveted plates of 290 x 240 for the walls of the funnel, face +X, origin in the middle of the back
  SM_Wheel_Streaks      what ran down a wall, 420 wide and 900 down from the origin, faces +X
  SM_Wheel_Room         window of 520 x 300, faces +X, with a sill and a railing outside
  SM_Wheel_Room_In      the room behind it, 460 deep: its lining in a wall of 80, walls, ceiling, and a second room behind a door. Origin in the middle of the window, its floor is at -150
  SM_Wheel_Room_Wood    floor, panels, frame of the door, beams, a long shelf, the sill inside
  SM_Wheel_Room_Iron    pipes, a radiator, the rod of the curtains
  SM_Wheel_Trolley      a small cage that hangs from a rail and drives along +X, origin at the rail

What is behind the round opening and the window stands there for real, see behind_the_hole() and behind_the_window() in place_wheel.py. Nobody gets closer than 15 m, so small things are left out.
The walls they are in have real holes, see HOLES in place_descent.py.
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


# Falling dust. It has no light of its own: at its top it gets that of the lamps up there, and 59 m further down the hall is dark, so there only 15% are left. Two layers of noise run down at
# different speeds and tear its edge, which is soft everywhere. Closer than 16 m the streaks lose their sharp edges and then fade, or one looks at a piece of cloth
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
const float away = saturate((dist - 400.0) / 1200.0);
const float torn = saturate((facing + lerp(2.4, 3.6, low) * (n - 0.60)) * lerp(0.7, 1.5, away)) * smoothstep(0.0, 0.6, facing);
const float body = torn * torn * smoothstep(lerp(0.05, 0.32, away), lerp(0.95, 0.62, away), n);
const float ends = saturate(-Local.z / 60.0) * saturate((Local.z + FALL) / 420.0);
const float lit = 0.55 * exp(-1.9 * low);                               // 0.55 at the top, 0.08 at the foot
return COLOR * body * ends * lit * exp(-dist / 14000.0) * away * away;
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
    lining = upright(256, 0).stations(0, 360, 48)
    s.loft(lining, rect(0, 5, -100, -24), 0, {1, 2}, (), (False, False), size=9999)          # through the wall. Nobody sees its outer side
    for x in (-58, -95):
        s.loft(upright(251, 0).stations(0, 360, 32), rect(0, 8, x - 5, x + 5), 0, {1}, (), (False, False), size=8)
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
    for z in (-98, -128):                                   # a railing on the sill: something close by that moves against the room
        s.box(54, 0, z, 4, 586, 5, size=20)
    for y in (-289, -145, 0, 145, 289):
        s.box(54, y, -133, 5.4, 5.4, 68, size=20)
    return s


def room_walls():
    """Boxes that lie edge to edge. The wall of the window is missing: nobody can see it from outside."""
    s = Round()
    s.span(-575, -96, -314, 434, -176, -158, size=999).span(-575, -96, -314, 434, 190, 204, size=999)                       # floor under the boards, ceiling
    s.span(-574, -560, -314, 205, -158, 190, size=999).span(-574, -560, 300, 434, -158, 190, size=999).span(-574, -560, 205, 300, 55, 190, size=999)     # back wall with a door
    s.span(-560, -96, 420, 434, -158, 190, size=999).span(-560, -96, -314, -300, -158, 190, size=999)
    s.span(-894, -575, 106, 446, -176, -151, size=999).span(-894, -575, 106, 446, 130, 144, size=999)                       # the second room, it is lower
    s.span(-894, -880, 106, 446, -151, 130, size=999).span(-880, -574, 432, 446, -151, 130, size=999).span(-880, -574, 106, 120, -151, 130, size=999)
    for y in (-1, 1):                                       # through the wall, around the window
        s.span(-100, -9, *sorted((y * 262, y * 272)), -162, 162, size=999)
    s.span(-100, -9, -262, 262, -162, -152.8, size=999).span(-100, -9, -262, 262, 152, 162, size=999)
    s.span(-561, -551, -299, 419, 177, 191, size=14)        # a ledge of plaster under the ceiling
    return s


def room_wood():
    s = Round(grain=True)
    for i in range(12):                                     # floor
        s.span(-559.4, -100.6, -299.6 + 60 * i, -240.6 + 60 * i, -157.4, -150 - 0.7 * (i * 5 % 3), size=99)
    for y0, y1 in ((-299, 196), (309, 419)):                # panels up to a rail, on the back wall and on the one at +Y
        s.span(-562, -556.6, y0, y1, -151.6, -52, size=99, skip=('-x',)).span(-562, -550.4, y0, y1, -54, -46, size=12, skip=('-x',)).span(-562, -553, y0, y1, -151.6, -136, size=12, skip=('-x',))
        for i in range(1, round((y1 - y0) / 42)):
            y = y0 + (y1 - y0) * i / round((y1 - y0) / 42)
            s.span(-558, -554, y - 2.8, y + 2.8, -137, -53, size=6, skip=('-x', '-z', '+z'))
    s.span(-556, -102, 416.6, 422, -151.6, -52, size=99, skip=('+y',)).span(-556, -102, 410.4, 422, -54, -46, size=12, skip=('+y',)).span(-556, -102, 413, 422, -151.6, -136, size=12, skip=('+y',))
    for i in range(1, 11):
        s.span(-559 + 42 * i, -553.4 + 42 * i, 414, 418, -137, -53, size=6, skip=('+y', '-z', '+z'))
    for y0, y1 in ((196, 207), (298, 309)):                 # frame of the door
        s.span(-575.4, -551, y0, y1, -152, 57, size=24)
    s.span(-576, -550.2, 193, 312, 54, 66, size=24)
    for x in (-166, -286, -406, -526):                      # beams
        s.span(x - 8, x + 8, -300.6, 420.6, 170, 192, size=30, skip=('+z',))
    s.span(-302, -116, 389, 421, 86, 90, size=30)           # a long shelf on the wall at +Y
    for x in (-284, -134):
        s.span(x - 2, x + 2, 416, 421, 56, 86.4, size=12).bar((x, 418, 60), (x, 396, 85), 3.4, 4, size=12)
    s.span(-561, -554, 318, 372, 12, 24, size=12)           # a board with a hook beside the door
    s.span(-122, -12.6, -259.4, 259.4, -153.4, -147.6, size=20)                                  # sill inside
    s.span(-556, -511, -48, 138, -148, -63, size=60).span(-557, -508, -51, 141, -63.4, -60, size=30)            # a sideboard, the shelf with the tins stands on it
    for y in (-26, 45, 116):
        s.span(-512, -509.4, y - 32, y + 32, -142, -69, size=20, skip=('-x',))
    s.span(-881, -834, 372, 431.4, -152, 44, size=60).span(-834.6, -832.6, 400.4, 402.4, -146, 40, size=4)      # a wardrobe in the second room
    return s


def room_iron():
    s = Round()
    s.tube(-111, 0, 146, 1.5, 526, 6, roll=90, size=8)      # rod for the curtains
    for y, z, r in ((398, 160, 5), (384, 163, 3)):          # pipes under the beams, and what holds them
        s.tube(-330, y, z, r, 459, 8, pitch=90, size=12)
    for x in (-166, -286, -406, -526):
        s.box(x, 391, 153, 5, 34, 3, size=12).box(x, 406, 163, 5, 3, 22, size=12)
    for x, y, r in ((-545, 404, 6), (-548, 385, 3.6)):      # and two in the corner
        s.tube(x, y, 20, r, 339, 8, size=12)
        for z in (-28, 96):
            s.tube(x, y, z, r + 2.4, 7, 8, size=12)
    for i in range(10):                                     # a radiator below the long shelf
        s.box(-232 + 13 * i, 402, -108, 8, 13, 62, size=12)
    for z in (-134, -82):
        s.tube(-173, 402, z, 3, 150, 6, pitch=90, size=12)
    s.tube(-101, 402, -108, 2.4, 90, 6, size=12)
    return s


ROUND = 770.0                               # radius of the shaft behind the round opening
ARC = -160, 80, 16                          # from, to, flat pieces. Its other side would stand right behind the opening
FLOORS = 420


def shaft():
    """Walls: rings, ribs and panels, some of them open."""
    s, r = Round(), random.Random(12)
    way = Curve(0.0, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), 1, reach=ROUND).stations(*ARC)
    turns = [ARC[0] + (ARC[1] - ARC[0]) * (i + 0.5) / ARC[2] for i in range(ARC[2])]
    flat = ROUND * math.cos(math.radians(7.5))              # so far away is the middle of a flat piece
    s.loft(way, rect(ROUND, ROUND + 26, 0, 2 * FLOORS), size=9999)
    for k in range(2):
        z = FLOORS * k
        s.loft(way, rect(ROUND - 32, ROUND + 2, z, z + 46), 0, {1}, size=40)
        s.loft(way, rect(ROUND - 16, ROUND + 2, z + 330, z + 350), 0, {1}, size=20)
        for i, a in enumerate(turns):
            with s.at(yaw=a, z=z):
                if r.random() < 0.72:
                    s.box(flat - 4, 0, 188, 12, 150, 230, size=30, skip=('+x',))
                    if r.random() < 0.4:                    # a smaller one on it, somebody mended it
                        s.box(flat - 11, r.uniform(-30, 30), 188 + r.uniform(-50, 50), 6, 70, 90, size=20, skip=('+x',))
                else:                       # an opening for air, with slats
                    for y in (-60, 60):
                        s.box(flat - 9, y, 200, 22, 14, 200, size=20, skip=('+x',))
                    for n in range(6):
                        s.box(flat - 8, 0, 110 + 36 * n, 16, 108, 10, pitch=-24, size=12, skip=('+x', '-y', '+y'))
    for i in range(0, ARC[2] + 1, 2):       # ribs
        with s.at(yaw=ARC[0] + (ARC[1] - ARC[0]) * i / ARC[2]):
            s.box(ROUND - 20, 0, FLOORS, 48, 36, 2 * FLOORS, size=48, skip=('+x', '-z', '+z'))
    return s


def shaft_iron():
    s = Round()
    way = Curve(0.0, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), 1, reach=ROUND).stations(*ARC)
    out = ROUND - 150                       # edge of the ledge
    for a0, a1, z0, z1 in ((0, 138, 46.8, 54), (-5, 3, 34, 55), (4, 8, 158, 163), (4.4, 7.6, 104, 108), (4.6, 7.4, 55.6, 70)):       # floor, its edge, two bars and a plate at the feet
        s.loft(way, rect(out + a0, out + a1, z0, z1), 0, (), size=20)
    step = (ARC[1] - ARC[0]) / ARC[2]
    for i in range(ARC[2] + 1):
        with s.at(yaw=ARC[0] + step * i):
            s.box(out + 6, 0, 105.6, 5, 4, 104.4, size=20, skip=('-z', '+z'))
            if i % 2:                       # what carries it
                s.bar((ROUND - 4, 0, -60), (out + 8, 0, 44), 10, 14, size=20)
    for a, r, x in ((-149, 14, 44), (-142, 7, 34), (-138.5, 7, 34), (-5, 18, 50), (44, 10, 40)):          # pipes
        with s.at(yaw=a):
            s.tube(ROUND - 12 - x, 0, FLOORS, r, 2 * FLOORS, 8, size=20, closed=False)
            for z in (250, 690):
                s.tube(ROUND - 12 - x, 0, z, r + 4, 12, 8, size=20)
                s.box(ROUND - x / 2 - 4, 0, z + 14, x, 8, 8, size=12, skip=('-x', '+x'))
    with s.at(yaw=-85):                     # a ladder from the ledge to the next one
        for y in (-22, 22):
            s.box(ROUND - 56, y, FLOORS + 54, 5, 5, 2 * FLOORS, size=20)
        for i in range(26):
            s.box(ROUND - 56, 0, 90 + 32 * i, 3, 42, 3, size=8, skip=('-y', '+y'))
    return s


def shaft_foot():
    s = Round().lathe(0, 0, 0, [(ROUND + 10, -20), (ROUND + 10, 0), (ROUND - 190, 0), (ROUND - 190, -70), (0, -70)], 24, size=9999)
    for y in (-330, -110, 110, 330):        # beams over the pit in its middle
        half = math.sqrt((ROUND - 180) ** 2 - y * y)
        s.box(0, y, -22, 2 * half, 34, 40, size=40)
    return s.box(330, 330, 12, 240, 200, 36, yaw=45, size=40)               # where the cage would land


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
for name, shape, look in (('Shaft', shaft(), existing('M_Concrete')), ('Shaft_Foot', shaft_foot(), existing('M_Concrete')), ('Shaft_Iron', shaft_iron(), metal)):
    add(f'SM_Wheel_{name}', shape, look, thin=4.0, lod_scale=kit_lib.LOD_SCALE)
add('SM_Wheel_Plate_A', plate(0), thin=3.0)
add('SM_Wheel_Plate_B', plate(1), thin=3.0)
add('SM_Wheel_Streaks', streaks(), material('M_Wheel_Streaks', (0.030, 0.027, 0.024), 0.9), lods=False)
add('SM_Wheel_Room', room(), thin=4.0)
for name, shape, look in (('In', room_walls(), material('M_Wheel_Room_Wall', (0.400, 0.315, 0.215), 0.92, texture='Plaster', tile=300.0, bump=0.8)), ('Wood', room_wood(), existing('M_Wood')),
                          ('Iron', room_iron(), metal)):
    add(f'SM_Wheel_Room_{name}', shape, look, thin=3.0, lod_scale=kit_lib.LOD_SCALE)
add('SM_Wheel_Trolley', trolley(), thin=4.0)
RESULT = report(meshes)
