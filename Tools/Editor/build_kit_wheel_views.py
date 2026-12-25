"""Builds what one sees around the great wheel, in /Game/Stratum/Greybox. Units are cm. Safe to run again. Needs build_textures.py, build_kit.py and build_surfaces.py.

  SM_Wheel_Fall         a column of falling dust, origin at its top, 5900 down. Thin at the top and 620 wide at its foot, its edge is torn and everything in it falls
  SM_Wheel_Hopper       where it comes from, origin at its mouth: a hopper that hangs on four rods, 860 across, 520 tall without the rods
  SM_Wheel_Heap         and where it lands, origin on the floor, 1300 across
  SM_Wheel_Port, _View  round window of 6 m, faces +X, origin in the middle. Behind it another hall in which another wheel turns
  SM_Wheel_Hole, _View  torn round hole of 5 m into another shaft, with cold light in it
  SM_Wheel_Room, _View  window of 520 x 300 into a room with a lamp, a table, shelves and somebody's coat
  SM_Wheel_Trolley      a small cage that hangs from a rail and drives along +X, origin at the rail

The halls behind the windows aren't there. Their material works out for every pixel where the view would hit something, like the mouth in build_kit_shaft3.py.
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
from kit_lib import custom, existing, lib, mel, new_material, report, static_mesh
from round_lib import Round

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
# Another hall, 70 m deep. Its wheel turns the other way round and stands black in front of the haze
PORT = LOOK + '''
const float t = (-2700.0 - Pos.x) / d.x;
const float2 q = Pos.yz + d.yz * t - float2(230.0, 60.0);
const float r = length(q), soft = 4.0 + 0.0016 * t;
const float turn = atan2(q.y, q.x) / 6.2831853 * 8.0 - 0.055 * Time;
const float spoke = abs(r * sin((frac(turn) - 0.5) * 0.7853982));
float black = smoothstep(80.0 + soft, 80.0, abs(r - 1230.0)) + smoothstep(22.0 + soft, 22.0, abs(r - 1010.0)) + smoothstep(170.0 + soft, 170.0, r);
black += smoothstep(34.0 + soft, 34.0, spoke) * step(r, 1230.0);
black += smoothstep(9.0 + soft, 9.0, abs(frac(turn * 6.0) - 0.5) * 160.0) * step(abs(r - 1330.0), 36.0);                    // its teeth
black += smoothstep(90.0 + soft, 90.0, abs(q.x) - 0.24 * max(-q.y, 0.0)) * smoothstep(0.0, -60.0, q.y);                     // what it stands on
const float t2 = (-6900.0 - Pos.x) / d.x;                               // the wall behind it, with galleries
const float2 p = Pos.yz + d.yz * t2;
const float far2 = dot(p - float2(500.0, 500.0), p - float2(500.0, 500.0));
float3 color = GLOW * (exp(-far2 / 5.0e6) + 0.25 * exp(-far2 / 4.0e7)) + AIR;
const float2 g = float2(p.x / 620.0, p.y / 760.0);
const float2 cell = floor(g), f = (g - cell - 0.5) * float2(620.0, 760.0);
const float some = frac(sin(dot(cell, float2(12.9898, 78.233))) * 43758.5453);
color *= 1.0 - 0.55 * smoothstep(34.0, 16.0, abs(f.y));
color += LAMP * step(0.72, some) * smoothstep(1.0, 0.3, length((f - float2(0.0, -90.0)) / float2(46.0, 13.0)));
return lerp(color, AIR * 0.7, saturate(black));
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


def hoop(s, radius, wide, deep, x, sides=24, bolts=0):
    """A ring of straight pieces in the plane of the wall."""
    for k in range(sides):
        a = 360 / sides * (k + 0.5)
        e = 0.6 * (k % 2)
        s.box(x, radius * math.cos(math.radians(a)), radius * math.sin(math.radians(a)), deep + e, wide + e, 2 * (radius + wide / 2) * math.tan(math.pi / sides) + 1, roll=a, size=wide, bevel=1.5)
    for k in range(bolts):
        a = math.tau * k / bolts
        s.box(x + deep / 2 + 2, radius * math.cos(a), radius * math.sin(a), 6, 12, 12, roll=math.degrees(a), size=8, bevel=2)


def port():
    s = Round()
    hoop(s, 324, 64, 70, -8, bolts=32)
    hoop(s, 288, 14, 20, 14)
    for i, a in enumerate((0, 60, 120)):            # bars across it
        s.box(7 + i, 0, 0, 10, 16, 590, roll=a, size=30)
    s.tube(12, 0, 0, 34, 22, 16, pitch=90, size=40)
    s.box(-4, 0, -392, 60, 420, 40, size=60, bevel=2)
    return s


def hole():
    """Somebody cut a hole into the plates, and the cut never got a frame."""
    r = random.Random(5)
    s = Round()
    for k in range(22):
        a = 360 / 22 * k
        q = 262 + r.uniform(-9, 20)
        s.box(4, q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), 20 + r.uniform(0, 14), r.uniform(44, 86), r.uniform(76, 112), roll=a + r.uniform(-9, 9), pitch=r.uniform(-9, 9), size=40, bevel=2)
    for a, long in ((35, 120), (100, 90), (160, 150), (215, 70), (300, 130)):
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.path([(2, 262 * c, 262 * q), (12, (262 - 0.6 * long) * c, (262 - 0.6 * long) * q - 4), (24, (262 - long) * c, (262 - long) * q - 0.18 * long)], 2.4, 6, size=20)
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
warm, cold = (0.0100, 0.0063, 0.0036), (0.0052, 0.0070, 0.0088)
views = {
    'Port': view_material('M_Wheel_Port_View', PORT, warm, (0.120, 0.069, 0.032), (0.95, 0.60, 0.32)),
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
add_flat('SM_Wheel_Port_View', disc(292, 24), views['Port'])
add('SM_Wheel_Hole', hole(), thin=2.0)
add_flat('SM_Wheel_Hole_View', disc(270, 24), views['Hole'])
add('SM_Wheel_Room', room(), thin=4.0)
add_flat('SM_Wheel_Room_View', pane(522, 302), views['Room'])
add('SM_Wheel_Trolley', trolley(), thin=4.0)
RESULT = report(meshes)
