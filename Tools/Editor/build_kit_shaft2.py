"""Builds the second set of meshes for stratum 1 in /Game/Stratum/Greybox: what is huge, dark and far away, and the lamps that run up to the ring.
Units are cm. Safe to run again. Needs build_kit.py.

What is only seen from far away has one dark, rough material without texture and no thin parts: thin metal in front of pale mist sparkles.
  SM_Shaft_Hook         block and hook of a crane, 14 m wide, 30 m tall, with an own worn look. Origin where its ropes begin, hangs down. Seen from +X or -X
  SM_Shaft_Ropes        20 m of its eight ropes, going up from the origin
The gap in the wall opposite the first door, and the hall behind it:
  SM_Gap_Frame          10 m of its frame along +Z: y = 0 is the edge of the opening, the wall goes on along +Y, the shaft is at +X. 700 deep
  SM_Gap_Torn           where the frame broke off, 11 m along +Z, same origin. Comes up to 330 into the opening, its iron 530
  SM_Gap_Walk           20 m of a walkway along +X, with railings and a lattice below, walking surface at 0
  SM_Gap_Tower_A/B/C, SM_Gap_Mass      what stands and hangs in the hall: far_shapes.py, ten times smaller than there. 24 m wide, a tower is 40 m tall and goes on in the next
  SM_Shaft_Carrier      machine that hangs from two rails along Y at x = +-500, 34 m wide, 78 m tall. Origin between the rails
  SM_Shaft_Gear         spoked wheel of 13 m, turns around its Z axis
The lamps of the shaft: origin at the back of the glowing bars, front +X, 11 m long along Y
  SM_Shaft_Lamp         only what glows, for AStratumLightRow
  SM_Shaft_Lamp_Case    its housing with arms that reach 230 back to the wall. Always there, also while the lamp is dark
  SM_Shaft_Glow         its patch of light on the wall, 34 x 30 m, a soft additive picture. Lies 120 behind the lamp, comes on together with it
For the walls of the shaft, all thick and dark: thin bright ones flicker as a line of single pixels when they are 100 m away
  SM_Shaft_Garland      two hoses along the wall, 20 m along +Y, hangs down 380
  SM_Shaft_Bridge       10 m of a bridge along +X, a closed girder with full sides
  SM_Shaft_Drape        torn cables, hangs down 55 m
  SM_Shaft_Elbow        the upper end of an SM_Pipe: it goes back into the wall at -X. roll=180 for the lower end
  SM_Shaft_Weight       the counterweight in the hall behind the ledge: 600 (X) x 786, 560 high, one walks on its top, the origin is the middle of that
  SM_Shaft_Shutter      an iron shutter, 480 (X) x 710 (up from its origin), ribs on both sides
For the first room, origin on the floor
  SM_Cell_Mattress      210 (X) x 96 on two planks, the pillow at +X
  SM_Cell_Blanket       lies on it, thrown back, one corner hangs down to the floor
  SM_Cell_Cloth         130 (Y) x 170 (down from its origin) on a line, seen from both sides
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
from kit_lib import Shape, custom, existing, lib, material, mel, new_material, report, static_mesh
import far_shapes
importlib.reload(far_shapes)
import round_lib
importlib.reload(round_lib)
from round_lib import Round

iron = material('M_Shaft_Iron', (0.034, 0.035, 0.038), 0.85, texture='Metal', tile=300.0, rust=True)
meshes = {}


def add(name, shape, mat=iron, collision=None, **more):
    meshes[name] = static_mesh(name, shape, mat, collision, **more)


def limb(s, a, b, wide, deep, x=0.0, **more):
    """A beam between two points (y, z) in the plane that one looks at. `deep`: along X"""
    dy, dz = b[0] - a[0], b[1] - a[1]
    return s.box(x, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, deep, wide, math.hypot(dy, dz), roll=math.degrees(math.atan2(dy, dz)), **more)


# --- The hook in the depth of the shaft -------------------------------------------------------------------

# The hook moves, so its look sits on the mesh and not on the world. Paint with rust eating through it, runs of dirt from above, warning stripes on the crossbeam.
# Below the crossbeam it is forged steel, bright where loads slide. Around the axle everything is black with grease.
# The pattern goes by the side a face looks to. The mean of all three is stripes in two directions on a flat one, like cloth, and grain like wood on a round one.
HOOK = '''
float3 side = abs(cross(ddx(Pos), ddy(Pos)));
side = pow(side / max(max(side.x, side.y), max(side.z, 1e-6)), 4.0);
side /= side.x + side.y + side.z;
float3 q = Pos / 520.0;
float3 a = Texture2DSample(Clouds, CloudsSampler, q.xy).rgb * side.z + Texture2DSample(Clouds, CloudsSampler, q.yz + 0.37).rgb * side.x + Texture2DSample(Clouds, CloudsSampler, q.zx + 0.71).rgb * side.y;
q *= 5.3;
float3 b = Texture2DSample(Clouds, CloudsSampler, q.xy).gbr * side.z + Texture2DSample(Clouds, CloudsSampler, q.yz + 0.13).gbr * side.x + Texture2DSample(Clouds, CloudsSampler, q.zx + 0.53).gbr * side.y;
float runs = Texture2DSample(Clouds, CloudsSampler, float2((Pos.x + Pos.y) / 260.0, Pos.z / 2600.0)).g;
float forged = step(Pos.z, -1312.0);
runs = lerp(runs, 0.5, forged);
float rust = saturate(lerp(0.40, 0.22, forged) + 2.6 * (a.r - 0.5) + 1.5 * (b.g - 0.5) + 1.2 * (runs - 0.5));
float3 paint = float3(0.230, 0.052, 0.025);
float stripe = step(0.5, frac((Pos.y + Pos.z) / 170.0));
paint = lerp(paint, lerp(float3(0.018, 0.017, 0.016), float3(0.300, 0.190, 0.040), stripe), step(abs(Pos.z + 1190.0), 96.0) * step(280.0, abs(Pos.x)));
paint = lerp(paint, float3(0.044, 0.047, 0.052), forged);
float bow = length(Pos.yz - float2(0, -2330));
float bare = saturate((470.0 - bow + 60.0 * (b.r - 0.5)) / 30.0) * forged * saturate(1.2 - 0.6 * rust);
float grease = saturate(1.35 - length(Pos.yz - float2(0, -430)) / 330.0 + 1.2 * (b.b - 0.5));
grease = max(grease, saturate((205.0 - abs(Pos.x)) / 20.0) * step(-1040.0, Pos.z) * 0.5);
float3 color = lerp(paint * lerp(0.62, 1.12, a.b), lerp(float3(0.105, 0.043, 0.019), float3(0.060, 0.034, 0.022), forged) * lerp(0.55, 1.3, b.r), rust) * lerp(1.0, 0.45, saturate(2.2 * (runs - 0.52)));
color = lerp(lerp(color, float3(0.42, 0.42, 0.42), bare), float3(0.012, 0.011, 0.010), grease);
Rough = lerp(lerp(lerp(0.55, 0.93, rust), 0.38, bare), 0.42, grease);
Metal = 0.6 * bare;
return color;
'''
# Six strands, wound around each other. Far away they would flicker, so there it is one even grey
ROPE = '''
float2 c = float2(abs(abs(Pos.x) - 120.0) - 30.0, abs(Pos.y) - 522.0);
float lay = 6.0 * atan2(c.y, c.x) / 6.28318 + Pos.z / 34.0;
float wide = Pos.z / 34.0;
float groove = pow(abs(2.0 * frac(lay) - 1.0), 3.0);
groove = lerp(groove, 0.25, saturate(3.0 * fwidth(wide) - 0.4));
float spots = Texture2DSample(Clouds, CloudsSampler, float2(Pos.y / 300.0, Pos.z / 700.0)).r;
Rough = 0.62;
Metal = 0.0;
return lerp(float3(0.085, 0.078, 0.070), float3(0.080, 0.040, 0.021), saturate(3.0 * (spots - 0.42))) * lerp(1.15, 0.16, groove);
'''


def worn(name, code):
    mat, node = new_material(name, used_with_instanced_static_meshes=True)
    one, three = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3
    clouds = existing_texture('T_Noise')
    outputs = []
    for key in ('Rough', 'Metal'):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', one)
        outputs.append(output)
    position = node(unreal.MaterialExpressionVertexInterpolator, -900, 0)
    color = custom(node, code, three, outputs, Pos=(position, ''),
                   Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 450, texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
    links = (mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1100, 0), '', position, ''), mel.connect_material_property(color, '', unreal.MaterialProperty.MP_BASE_COLOR),
             mel.connect_material_property(color, 'Rough', unreal.MaterialProperty.MP_ROUGHNESS), mel.connect_material_property(color, 'Metal', unreal.MaterialProperty.MP_METALLIC))
    if not all(links):
        raise RuntimeError(f'{name}: something was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


def existing_texture(name):
    texture = lib.load_asset(f'/Game/Stratum/Textures/{name}')
    if not texture:
        raise RuntimeError(f'{name} is missing. Run build_textures.py first.')
    return texture


SHEAVE = (-430, 522)                        # height of the axle, and the radius at which the ropes lie in the grooves
ROPES = (-150, -90, 90, 150)


def bow(s, stations, sides=16):
    """The forged hook: (y, z, half its depth along X, half its width) along a line in the plane that one looks at. Closed at both ends."""
    def build(m, error):
        n = sides if error < 12 else 8
        vertices, normals, triangles = [], [], []
        last = len(stations) - 1
        for i, (y, z, deep, wide) in enumerate(stations):
            a, b = stations[max(i - 1, 0)], stations[min(i + 1, last)]
            dy, dz = b[0] - a[0], b[1] - a[1]
            long = math.hypot(dy, dz)
            ny, nz = -dz / long, dy / long
            for j in range(n):
                c, q = math.cos(math.tau * j / n), math.sin(math.tau * j / n)
                c, q = math.copysign(abs(c) ** 0.75, c), math.copysign(abs(q) ** 0.75, q)       # flatter sides than an ellipse, as forged ones have
                vertices.append((deep * c, y + wide * q * ny, z + wide * q * nz))
                t = math.hypot(c / deep, q / wide)
                normals.append((c / deep / t, q / wide / t * ny, q / wide / t * nz))
                if i:
                    p, k = (i - 1) * n + j, (i - 1) * n + (j + 1) % n
                    triangles += [(p, k, k + n), (p, k + n, p + n)]
        for i, way in ((0, -1), (last, 1)):
            a, b = stations[max(i - 1, 0)], stations[min(i + 1, last)]
            long = math.hypot(b[0] - a[0], b[1] - a[1])
            first = len(vertices)
            vertices += vertices[i * n:(i + 1) * n]
            normals += [(0.0, way * (b[0] - a[0]) / long, way * (b[1] - a[1]) / long)] * n
            triangles += [(first, first + j, first + j + 1) for j in range(1, n - 1)]
        kit_lib.append_buffers(m, vertices, normals, triangles)

    s.parts.append((300, build))
    return s


def hook():
    s = far_shapes.Far(relief=False)

    def plate(x0, x1, outline, size=400):
        """An outline in the plane that one looks at, (y, z)"""
        return s.hexa([(x0, y, z) for y, z in outline], [(x1, y, z) for y, z in outline], size)

    AXLE, REACH = SHEAVE
    for side in (-1, 1):                                # two sheaves with two grooves each, seen through the windows of the cheeks and above them
        for x in (60, 120, 180):
            s.tube(side * x, 0, AXLE, REACH + 48, 15, 32, pitch=90, size=500)
        for x in (90, 150):
            s.tube(side * x, 0, AXLE, REACH - 14, 46, 32, pitch=90, size=500)
        for k in range(6):
            a = 60 * k + 15
            s.box(side * 194, 330 * math.cos(math.radians(a)), AXLE + 330 * math.sin(math.radians(a)), 16, 330, 60, roll=-a, size=60)
        s.tube(side * 196, 0, AXLE, REACH - 40, 8, 32, pitch=90, size=120)
    s.tube(0, 0, AXLE, 190, 440, 18, pitch=90, size=300).tube(0, 0, AXLE, 104, 730, 16, pitch=90, size=200)
    for x in ROPES:                                     # the ropes come down on both sides and run below the sheaves
        s.path([(x, -REACH, -100)] + [(x, -REACH * math.cos(math.pi * k / 14), AXLE - REACH * math.sin(math.pi * k / 14)) for k in range(15)] + [(x, REACH, -100)], 14, 6, size=28)
    for side in (-1, 1):
        x0, x1 = sorted((side * 235, side * 295))
        f0, f1 = sorted((side * 293, side * 322))       # what sits on the cheeks
        g0, g1 = sorted((side * 319, side * 340))
        plate(x0, x1, [(-190, -1100), (190, -1100), (190, -80), (120, -10), (-120, -10), (-190, -80)])       # the middle strap carries the axle
        plate(x0 + 3, x1 - 3, [(-655, -800), (-655, -900), (-440, -1120), (440, -1120), (655, -900), (655, -800)])
        for y in (-1, 1):
            plate(x0 + 6, x1 - 6, [(y * 655, -860), (y * 655, -250), (y * 610, -205), (y * 490, -205), (y * 470, -250), (y * 470, -860)])
            plate(x0 + 9, x1 - 9, [(y * 640, -240), (y * 610, -205), (y * 150, -20), (y * 150, -140), (y * 470, -290)], 200)
            limb(s, (y * 640, -870), (y * 640, -250), 26, 34, side * 306, size=60)              # edges that stand up
            limb(s, (y * 646, -900), (y * 442, -1108), 26, 34, side * 306, size=60)
            for z in (-330, -430, -530, -630, -730, -830):
                s.tube(side * 299, y * 600, z, 17, 14, 8, pitch=90, size=34)
            for z in (-880, -960, -1040):
                s.tube(side * 325, y * 150, z, 19, 14, 8, pitch=90, size=38)
            for z in (-120, -200):
                s.tube(side * 325, y * 118, z, 19, 14, 8, pitch=90, size=38)
        plate(f0, f1, [(-160, -1080), (160, -1080), (160, -120), (100, -60), (-100, -60), (-160, -120)], 200)          # a second plate, then the cap of the axle
        plate(g0, g1, [(210 * math.cos(math.radians(a)), AXLE + 210 * math.sin(math.radians(a))) for a in range(0, 360, 30)], 200)
        s.tube(side * 352, 0, AXLE, 128, 30, 16, pitch=90, size=200)
        for k in range(8):
            s.tube(side * 345, 168 * math.cos(math.tau * k / 8), AXLE + 168 * math.sin(math.tau * k / 8), 18, 16, 6, pitch=90, size=36)
        s.box(side * 308, 0, -845, 32, 1180, 34, size=60)                                       # stiffeners over the lower plate
        for y in (-420, -270, 270, 420):
            s.box(side * 306, y, -970, 26, 24, 220, size=60)
        s.box(side * 301, -330, -920, 14, 120, 70, size=30)                                     # the plate with its load
    for y, z in ((-560, -560), (560, -560), (-560, -780), (560, -780), (0, -1060)):              # bolts that keep the cheeks apart
        s.tube(0, y, z, 30, 640, 8, pitch=90, size=60)
    # The crossbeam in which the hook turns
    s.box(0, 0, -1190, 660, 640, 236, size=400, bevel=14)
    for x in (-300, 300):
        s.box(x, 0, -1190, 96, 860, 180, size=200, bevel=8)
        for y in (-390, -350, 350, 390):
            s.tube(x * 1.18, y, -1190 + 40 * (1 if abs(y) > 370 else -1), 18, 16, 6, pitch=90, size=36)
    s.tube(0, 0, -1322, 250, 44, 24, size=200).tube(0, 0, -1362, 212, 60, 24, size=200).tube(0, 0, -1412, 236, 50, 6, size=200)
    s.tube(0, 0, -1450, 168, 50, 20, size=200)
    # The hook itself: thick where it bends, thin at the tip, which points outwards
    line = [(0, -1420, 122, 122), (0, -1540, 122, 122), (22, -1628, 124, 130), (110, -1706, 126, 140)]
    for a in range(66, -205, -9):
        t = (66 - a) / 270
        wide = 140 + 78 * math.sin(math.pi * min(1.0, t * 1.12)) ** 0.8 - 62 * max(0.0, t - 0.55) / 0.45
        line.append((600 * math.cos(math.radians(a)), -2330 + 600 * math.sin(math.radians(a)), 0.80 * wide, wide))
    y, z = line[-1][:2]
    line += [(y - 26, z + 110, 58, 66), (y - 74, z + 205, 46, 50), (y - 120, z + 262, 30, 32)]
    bow(s, line)
    # The latch: two cheeks on a bolt, a tongue that lies against the tip, and the spring that pushes it there
    a, b = (-96, -1700), (-505, -1985)
    for x in (-66, 66):
        limb(s, a, (-310, -1849), 74, 15, x, size=60)
    limb(s, (-150, -1742), b, 62, 116, size=60)
    s.tube(0, *a, 34, 300, 10, pitch=90, size=60).tube(-138, *a, 58, 26, 12, pitch=90, size=60).tube(138, *a, 58, 26, 12, pitch=90, size=60)
    s.box(0, -52, -1690, 250, 120, 104, roll=-24, size=80)
    for x in (-330, 330):                               # somebody has to get to it
        s.box(x, 0, -1130, 130, 1500, 26, size=60)
        for y in (-740, -555, -370, -185, 0, 185, 370, 555, 740):
            s.box(x * 1.15, y, -1070, 14, 14, 120, size=20)
        s.box(x * 1.15, 0, -1010, 14, 1500, 14, size=20).box(x * 1.152, 0, -1062, 10, 1492, 10, size=16)
        for y in (-560, 560):
            limb(s, (y, -1144), (0.6 * y, -1240), 26, 26, x * 0.94, size=40)
    for y in (-1, 1):                                   # rungs up to the axle
        for k in range(8):
            s.box(-312, y * 545, -960 + 62 * k + 6, 40, 70, 9, size=16)
    return s


add('SM_Shaft_Hook', hook(), worn('M_Shaft_Hook', HOOK), collision=None, lod_scale=1.0)
ropes = Shape()
for x in ROPES:
    for y in (-SHEAVE[1], SHEAVE[1]):
        ropes.tube(x, y, 1000, 14, 2000, 8)
add('SM_Shaft_Ropes', ropes, worn('M_Shaft_Rope', ROPE), thin=5.0)


# --- What moves in the black space beside the long lift -------------------------------------------------------

def carrier():
    """The lift passes it 50 m away: 8 cm are 2 pixels there. Everything that is turned to the lift is at -X."""
    s = far_shapes.Far(relief=False)

    def plate(x0, x1, outline, size=400):
        """An outline in the plane that one looks at, (y, z)"""
        s.hexa([(x0, y, z) for y, z in outline], [(x1, y, z) for y, z in outline], size)

    for x in (-500, 500):                               # runs on two rails
        s.box(x, 0, 60, 260, 2300, 150, size=200)
        for y in (-735, 735):                           # with four wheels on each, in pairs
            plate(x - 150, x + 150, [(y - 440, 60), (y + 440, 60), (y + 300, -90), (y - 300, -90)], 200)
            for side in (-215, 215):
                s.tube(x, y + side, 150, 150, 120, 12, pitch=90, size=150)
    s.box(0, -700, 40, 900, 200, 150, size=150).box(0, 700, 42, 900, 200, 150, size=150)
    for x in (-440, 440):                               # neck
        limb(s, (-820, 0), (-560, -2500), 170, 150, x, size=170)
        limb(s, (820, 0), (760, -2300), 150, 150, x, size=170)
        left, right = [(x, -820 + 260 * t, -2500 * t) for t in (0.1, 0.32, 0.54, 0.76, 0.97)], [(x, 820 - 60 * t, -2300 * t) for t in (0.1, 0.35, 0.6, 0.85, 1.0)]
        s.struts([(a, b, 80) for a, b in zip(left, right[1:])] + [(b, a, 60) for a, b in zip(left[1:], right[1:])], 80)
    s.struts([((-440, y, z), (440, y, z)) for y, z in ((-740, -760), (-650, -1650), (800, -760), (780, -1650))], 90)
    # The body. Nothing about it is symmetrical
    plate(-750, 750, [(-1190, -2920), (-960, -2700), (1170, -2700), (1310, -2840), (1310, -3420), (1110, -3600), (-1010, -3600), (-1190, -3440)], 800)
    plate(-550, 550, [(400, -2840), (400, -2400), (560, -2280), (1290, -2280), (1400, -2420), (1400, -2840)], 500)
    s.box(0, 1180, -2180, 700, 420, 300, size=300)
    s.tube(0, -1080, -2660, 260, 860, 12, pitch=90, size=300).box(0, -1080, -2830, 900, 620, 200, size=200)
    plate(-625, 625, [(-1050, -3560), (450, -3560), (330, -3900), (150, -4040), (-800, -4040), (-1050, -3860)], 500)
    s.box(0, 720, -3690, 1000, 620, 340, size=300)
    for side, outline in ((-1, [(-1100, -2760), (-1320, -2690), (-1880, -3290), (-1930, -3520), (-1700, -3740), (-1460, -3640), (-1100, -3330)]),      # shoulders: two cheeks, open between them
                          (1, [(1240, -2790), (1420, -2760), (1790, -3330), (1770, -3490), (1590, -3500), (1240, -3260)])):
        for x in (-400, 400):
            plate(x - 45, x + 45, outline, 300)
            s.struts([((x * 1.14, *a), (x * 1.14, *b)) for a, b in zip(outline, outline[1:])], 46)
        s.struts([((-400, side * y, z), (400, side * y, z)) for y, z in (((1240, -2850), (1560, -3130), (1340, -3420)) if side < 0 else ((1420, -2900), (1650, -3380)))], 120)
    for i, y in enumerate((-980, -640, -300, 40, 380, 720, 1060)):
        s.box(0, y, -3120 - 12 * (i % 3), 1620, 90, 860 - 60 * (i % 2), size=90)
    for i, (y, z, w, h) in enumerate(((-810, -2990, 200, 300), (-470, -3260, 210, 380), (210, -3040, 200, 420), (890, -3240, 210, 300))):       # hatches between its ribs
        s.box(-756, y, z, 44, w, h, size=60)
    s.tube(-770, -130, -3300, 105, 90, 10, pitch=90, size=120)
    for y, top, wide in ((-420, -2350, 260), (-60, -2480, 340), (330, -2260, 180)):
        s.box(0, y, (top - 2720) / 2, 520, wide, top + 2720, size=160)
        s.box(0, y, top - 30, 600, wide + 90, 44, size=60)
    for z, y0, y1 in ((-2690, -960, 60), (-3610, -1180, 200)):          # walkways, the one thing that has the size of people. The wheel of place_descent.py turns beside them
        s.box(-890, (y0 + y1) / 2, z, 180, y1 - y0, 14, size=60)
        n = round((y1 - y0) / 230)
        s.struts([((-972, y0, z + 110), (-972, y1, z + 110)), ((-972, y0, z + 58), (-972, y1, z + 58))] + [((-972, y0 + (y1 - y0) * k / n, z), (-972, y0 + (y1 - y0) * k / n, z + 112)) for k in range(n + 1)], 8)
        s.struts([((-972, y0 + (y1 - y0) * k / 4, z - 6), (-752, y0 + (y1 - y0) * k / 4, z - 170)) for k in range(5)], 22)
    s.hexa([(-850, -1500, -3680), (-430, -1500, -3680), (-430, -1160, -3680), (-850, -1160, -3680)], [(-800, -1500, -3330), (-430, -1500, -3280), (-430, -1160, -3280), (-800, -1160, -3330)], 200)      # the cab
    s.box(-630, -1330, -3275, 480, 400, 26, size=60)
    s.box(0, -1560, -3560, 760, 620, 240, size=200)
    # Arms. The long one is folded, the second carries a block, the third hangs loose
    for x in (-210, 210):
        limb(s, (-1680, -3480), (-2020, -5000), 190, 120, x, size=190)
        limb(s, (-2020, -4900), (-1240, -6500), 150, 110, x, size=150)
    s.struts([((-210 if k % 2 else 210, -1700 - 75 * k, -3600 - 330 * k), (210 if k % 2 else -210, -1700 - 75 * (k + 1), -3600 - 330 * (k + 1))) for k in range(4)], 60)
    s.struts([((-210 if k % 2 else 210, -1960 + 158 * k, -5050 - 325 * k), (210 if k % 2 else -210, -1960 + 158 * (k + 1), -5050 - 325 * (k + 1))) for k in range(4)], 56)
    for y, z, radius, long in ((-2020, -4960, 210, 620), (-1700, -3480, 230, 960), (-1240, -6500, 170, 560)):           # its joints
        s.tube(0, y, z, radius, long, 14, pitch=90, size=300).tube(0, y, z, 0.55 * radius, long + 90, 10, pitch=90, size=200)
        for x in (-0.36, 0.36):
            s.tube(x * long, y, z, 1.22 * radius, 44, 14, pitch=90, size=200)
    for x in (-105, 105):                               # what moves them: cylinder and rod
        s.path([(x, -1180, -3700), (x, -1560, -4270)], 62, 8, size=120).path([(x, -1500, -4180), (x, -1880, -4750)], 34, 6, size=68)
        s.path([(x, -2230, -5080), (x, -1960, -5650)], 54, 8, size=100).path([(x, -1990, -5590), (x, -1620, -5760)], 30, 6, size=60)
    s.path([(-290, -1720, -3420), (-300, -2060, -3900), (-300, -2300, -4700), (-300, -2290, -5180), (-290, -1990, -5560), (-280, -1560, -6200), (-260, -1330, -6480)], 26, 6, size=52)
    s.path([(-320, -1560, -3560), (-330, -1800, -4100), (-330, -2180, -4600), (-320, -2060, -4900)], 20, 6, size=40)
    for y0, y1, y2 in ((-1240, -1620, -1420), (-1240, -1200, -1130), (-1240, -830, -960)):      # its claw
        limb(s, (y0, -6480), (y1, -7060), 100, 110, size=100)
        s.tube(0, y1, -7040, 74, 170, 8, pitch=90, size=120)
        plate(-45, 45, [(y1 - 52, -7020), (y1 + 52, -7020), (y2 + 16, -7620), (y2 - 16, -7620)], 84)
    limb(s, (420, -3850), (520, -5150), 230, 260, size=230)
    s.box(0, 432, -4080, 340, 320, 90, size=90).box(0, 508, -5060, 360, 330, 90, size=90)
    s.struts([((x, 512, -5120), (1.75 * x, y, -5400)) for x in (-190, 190) for y in (180, 880)], 46)                     # it is a motor, on slings
    plate(-380, 380, [(80, -5480), (220, -5370), (840, -5370), (980, -5480), (980, -5680), (860, -5770), (200, -5770), (80, -5680)], 400)
    for y in (250, 440, 630, 820):
        s.box(0, y, -5570, 800, 46, 440, size=60)
    s.box(0, 760, -5900, 520, 300, 300, size=250).tube(0, 300, -5860, 130, 420, 10, pitch=90, size=200)
    limb(s, (1040, -3700), (1290, -4600), 130, 130, size=130)
    limb(s, (1290, -4560), (1120, -5200), 100, 100, size=100)
    s.tube(0, 1290, -4580, 105, 210, 10, pitch=90, size=150).box(0, 1110, -5230, 150, 260, 60, size=60)
    for y, z in ((-560, -6900), (-140, -5700), (900, -6700), (1500, -5300)):        # what still hangs from it
        s.tube(0, y, (z - 3600) / 2, 20, -3600 - z, 6, size=40)
        s.taper(0, y, z - 190, z + 10, (170, 170), (90, 90))
    s.box(0, 1500, -3570, 160, 520, 90, size=90)
    s.rope((-300, 150, -4000), (-300, -740, -4020), 420, 20, 9, 6).rope((-420, 470, -3700), (-420, 1030, -3830), 380, 20, 8, 6).rope((-560, -980, -3560), (-300, -1690, -3560), 330, 24, 7, 6)
    s.struts([((-250, -500, -2420), (-815, -500, -2420)), ((-540, 1010, -2300), (-815, 1010, -2300)), ((-370, 420, -5450), (-815, 420, -5450)), ((-370, 640, -5450), (-815, 420, -5450))], 24)      # they hold its lamps
    return s


add('SM_Shaft_Carrier', carrier(), lod_scale=1.0)


def gear():
    s = Shape()
    n = 24
    for i in range(n):                                  # rim of straight pieces with teeth
        a = 360 / n * i
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.box(590 * c, 590 * q, 0, 90, 172, 170, yaw=a, size=90)
        s.box(655 * c, 655 * q, 0, 70, 70, 150, yaw=a, size=70)
    for i in range(6):
        a = 60 * i + 10
        s.box(330 * math.cos(math.radians(a)), 330 * math.sin(math.radians(a)), 0, 480, 80, 90, yaw=a, size=80)
    return s.tube(0, 0, 0, 130, 260, 16, size=200)


# build_kit_fine.py makes SM_Shaft_Gear, gear() is its first version


# --- Lamps that one sees from 200 m ---------------------------------------------------------------------------------

GLOW = (0.150, 0.089, 0.042)        # light of the lamps on the wall, also in build_wall_lights.py
tin = material('M_Shaft_Case', (0.062, 0.064, 0.068), 0.6, 0.4, texture='Metal', tile=200.0, rust=True)        # one also stands right beside one of them, and sees its back
lamp = Shape().box(11, 0, 0, 22, 1090, 60, size=60).box(9, 0, -62, 16, 1000, 12, size=12)
case = Shape().box(-14, 0, 0, 26, 1160, 170, size=170)
case.box(40, 0, 78, 110, 1170, 12, size=60).box(34, -578, 10, 90, 12, 148, size=60).box(34, 578, 10, 90, 12, 148, size=60)
case.box(6, 0, -44, 12, 1120, 10, size=20).box(6, 0, 44, 12, 1120, 10, size=20)
for y in (-400, 0, 400):
    case.box(-130, y, 40, 210, 34, 34, size=60).box(-130, y, -10, 246, 22, 22, pitch=-28, size=40).box(-222, y, 0, 16, 90, 200, size=60)
for y in range(-540, 541, 135):                      # its back: ribs, plates with bolts between them, and where the cable comes in
    case.box(-29, y, 0, 8, 12, 166, size=100)
for k, y in enumerate(range(-472, 473, 135)):
    if k % 3 != 1:
        case.box(-28, y, 6 - 12 * (k % 2), 4, 104, 118, size=60)
        for dy in (-44, 44):
            for dz in (-50, 50):
                case.tube(-31.5, y + dy, 6 - 12 * (k % 2) + dz, 3.4, 4, 6, pitch=90, size=8)
case.box(-37, 205, -4, 24, 58, 76, size=60).box(-50, 205, -4, 4, 48, 64, size=40)
case.path([(-44, 180, -40), (-46, 176, -76), (-70, 168, -104), (-130, 158, -112), (-190, 150, -96), (-224, 146, -70)], 4.5, 8, size=20)
case.path([(-26, 520, 72), (-34, 520, 60), (-34, 300, 60), (-34, 236, 24)], 2.6, 6, size=12)
for z in (-79, 79):
    case.box(-6, 0, z, 46, 1166, 8, size=60)
add('SM_Shaft_Lamp', lamp, existing('M_Light_Warm'), lod_scale=1.0)
add('SM_Shaft_Lamp_Case', case, tin)
add('SM_Shaft_Glow', Shape().sheet(4, 4, lambda u, v: (0, (u - 0.5) * 3400, -1900 + 3000 * v)), kit_lib.wall_light_material('M_Shaft_Glow', GLOW), lods=False)


# --- Dark things on the far walls -------------------------------------------------------------------------------------------

def garland():
    s = Shape()
    for x, deep, r, k in ((44, 300, 15, 0), (78, 210, 11, 1)):
        s.path([(x + 5 * math.sin(3 * i / 16 * math.pi + k), 2000 * i / 16, -deep * 4 * (i / 16) * (1 - i / 16) - 14 * k) for i in range(17)], r, sides=8, size=400)
    return s.box(45, 0, 2, 120, 34, 90, size=300).box(45, 2000, 1, 119, 33, 88, size=300)


def bridge():
    s = Shape().box(500, 0, -28, 1000, 330, 52, size=2000)
    for y in (-150, 150):
        s.box(500, y, -120, 999, 44, 180, size=2000).box(500, y * 1.02, 52, 998, 20, 108, size=2000).box(500, y * 1.02, 112, 1000, 34, 16, size=600)
        for x in (125, 375, 625, 875):
            s.box(x, y * 1.1, -60, 40, 30, 330, size=400)
    for x in (250, 750):
        s.box(x, 0, -170, 60, 280, 60, size=400)
    return s


def drape():
    s = Shape()
    for i, (x, y, long, r) in enumerate(((-60, -90, 3300, 17), (40, -20, 5500, 21), (90, 80, 2100, 14), (-90, 70, 4300, 15), (0, 150, 1300, 24))):
        s.path([(x * (1 - 0.4 * t) + 26 * math.sin(5 * t + i), y * (1 - 0.4 * t) + 30 * math.sin(4 * t + 2 * i), 40 - (long + 40) * t) for t in (k / 9 for k in range(10))], r, sides=8, size=500)
    return s.box(0, 20, 20, 300, 420, 70, size=500)


def elbow():
    s = Shape().path([(0, 0, -10)] + [(-110 + 110 * math.cos(a), 0, 60 + 110 * math.sin(a)) for a in (k * math.pi / 12 for k in range(7))] + [(-240, 0, 170)], 60, sides=24, size=500)
    s.tube(0, 0, 18, 78, 40, 24, size=300).tube(-150, 0, 170, 92, 46, 24, pitch=90, size=300)
    for i in range(10):                                 # bolts of both flanges, and the seam where the bend was cast in two halves
        a = math.tau * (i + 0.5) / 10
        s.tube(70 * math.cos(a), 70 * math.sin(a), 41, 4.6, 7, 6, size=14)
        s.tube(-124, 77 * math.cos(a), 170 + 77 * math.sin(a), 5.4, 8, 6, pitch=90, size=16)
    for y in (-1, 1):
        s.path([(-110 + 110 * math.cos(a), 60 * y, 60 + 110 * math.sin(a)) for a in (k * math.pi / 16 for k in range(9))], 2.6, 6, size=12)
    return s


# --- The gap opposite the first door, and what stands behind it -----------------------------------------------------------------

def gap_frame():
    """Steps out of the wall in three layers, a channel of steel with ribs on top. Inside the opening there are cassettes between ribs."""
    s = Shape().box(-300, 215, 500, 800, 430, 1000, size=900)
    s.box(125, 190, 500, 70, 300, 999, size=600)
    s.box(178, 60, 500, 130, 26, 998, size=500).box(178, 320, 500, 130, 26, 998, size=500)      # the flanges
    s.box(236, 60, 500, 16, 78, 1000, size=300).box(236, 320, 500, 16, 78, 1000, size=300)
    for z in (62, 312, 562, 812):                       # ribs between them, two of them with a foot on the wall
        s.box(196, 190, z, 76, 236, 22, size=200)
        s.box(150, 372, z, 110, 80, 60, size=80).box(110, 470, z, 34, 150, 90, size=90)
    s.box(166, 190, 190, 16, 170, 150, size=60).box(166, 190, 690, 16, 150, 110, size=60)       # lids
    for z in (20, 980):                                 # the joint with the next one, bolted
        s.box(214, 190, z, 104, 330, 30, size=300)
        for y in (90, 156, 224, 290):
            s.tube(262, y, z, 12, 40, 6, pitch=90, size=36)
    for x, w in ((-640, 90), (-400, 60), (-160, 90), (60, 70)):          # inside of the opening
        s.box(x, -14, 500, w, 60, 1000 - 0.5 * w, size=300)
    for z in (6, 250, 500, 750):
        s.box(-300, -8, z, 700, 44, 40, size=200)
    s.box(-280, -10, 375, 150, 50, 160, size=100).box(-520, -10, 640, 130, 44, 130, size=100)
    s.tube(140, 420, 500, 34, 1004, 10, size=400).tube(120, 505, 500, 22, 1004, 8, size=300)
    for z in (156, 656):
        s.box(130, 455, z, 96, 170, 26, size=80)
    s.path([(262, 120, -4), (262, 120, 330), (262, 150, 380), (262, 236, 430), (262, 236, 1004)], 9, 6, size=18)
    return s


def gap_torn():
    r = random.Random(77)
    s = far_shapes.Far(relief=False)
    for x, thick, reach in ((-560, 250, 1.0), (-290, 270, 0.72), (-20, 250, 0.45), (120, 60, 0.2)):              # layers of the wall, each broken along another line
        z, edge = -40.0, []
        while z < 1100:
            edge.append((-330 * reach * math.sin(math.pi * min(1, max(0, (z + 40) / 1140))) ** 0.6 * r.uniform(0.45, 1.0), z))
            z += r.uniform(70, 170)
        edge.append((0.0, 1100.0))
        for (y0, z0), (y1, z1) in zip(edge, edge[1:]):
            s.hexa([(x - thick / 2, 440, z0), (x - thick / 2, y0, z0), (x - thick / 2, y1, z1), (x - thick / 2, 440, z1)],
                   [(x + thick / 2, 440, z0), (x + thick / 2, y0 + 12, z0), (x + thick / 2, y1 + 12, z1), (x + thick / 2, 440, z1)], 400)
    rows = []
    for _ in range(26):                                 # its iron
        x, z, long = r.uniform(-650, 100), r.uniform(60, 1020), r.uniform(120, 420)
        a, b = (x, 30, z), (x + r.uniform(-60, 90), -230 - 0.6 * long, z + r.uniform(-160, 40))
        c = (b[0] + r.uniform(-60, 60), b[1] - r.uniform(20, 90), b[2] - r.uniform(40, 220))
        rows += [(a, b), (b, c)]
    s.struts(rows, 9)
    s.box(196, 250, 180, 150, 200, 26, roll=24, size=100).box(150, 200, 820, 26, 260, 330, roll=-17, size=100)      # what is left of the channel
    s.path([(60, 360, 1000), (110, 40, 940), (100, -190, 700), (110, -240, 300), (90, -215, -380)], 16, 6, size=32)
    s.path([(-120, 200, 760), (-110, -160, 700), (-120, -260, 420), (-130, -270, -90)], 11, 6, size=22)
    return s


def gap_walk():
    s = far_shapes.Far(relief=False)
    s.box(1000, 0, -7, 2000, 236, 14, size=900)
    rows = []
    for y in (-118, 118):
        s.box(1000, y, -16, 1999, 16, 38, size=300)
        rows += [((0, y, z), (2000, y, z), 8) for z in (56, 110)] + [((200 * k + 100, y, -10), (200 * k + 100, y, 112), 8) for k in range(10)]
        rows += [((0, 0.6 * y, -190), (2000, 0.6 * y, -190), 18)]
        for k in range(10):
            a, b = (200 * k, y, -22), (200 * k + 100, 0.6 * y, -190)
            rows += [(a, b, 12), (b, (200 * k + 200, y, -22), 12)]
    rows += [((200 * k + 100, -72, -190), (200 * k + 100, 72, -190), 12) for k in range(10)]
    s.struts(rows, 12)
    s.path([(500 * k / 4, 131 + 5 * math.sin(2 * k), -30 - 26 * math.sin(math.pi * (k % 4) / 4)) for k in range(17)], 7, 6, size=14)
    return s


rust = existing('M_Rim_Iron')           # from build_kit_shaft_look.py
add('SM_Gap_Frame', gap_frame(), rust, thin=20.0)
add('SM_Gap_Torn', gap_torn(), existing('M_Concrete'), thin=9.0)
add('SM_Gap_Walk', gap_walk(), rust, thin=8.0)
for name, short in (('Tower_A', 'Trunk_A'), ('Tower_B', 'Trunk_B'), ('Tower_C', 'Trunk_C'), ('Mass', 'Mass_A')):
    shape = far_shapes.fine(short)
    shape.relief = False                # its shades are meant for the material of the far view
    add(f'SM_Gap_{name}', shape, lods=False)

for name, shape in (('Garland', garland), ('Bridge', bridge), ('Drape', drape), ('Elbow', elbow)):
    add(f'SM_Shaft_{name}', shape(), thin=30)


def weight():
    s = Shape()
    for i in range(6):                                  # slabs of iron, not quite above each other
        s.box(4 * math.sin(2.1 * i), 5 * math.cos(1.7 * i), -54 - 86 * i - 40, 560 - 14 * (i % 2), 740 - 16 * (i % 3), 78, size=900, bevel=2)
    s.box(0, 0, -7, 600, 786, 14, size=900).box(0, 0, -546, 590, 770, 28, size=900)
    for x in (-262, 262):
        for y in (-330, 0, 330):
            s.box(x * 1.06, y, -280, 34, 60, 530, size=400)
        s.box(x, 0, 22, 44, 90, 44, size=200, bevel=3).tube(x, 0, 52, 24, 20, 12, roll=90, size=100)
    for y in (-372, 372):
        for x in (-150, 150):
            s.box(x, y * 1.03, -280, 60, 24, 530, size=400)
    for y in range(-330, 331, 110):                     # strips that keep a foot from slipping
        s.box(0, y, 1, 420, 10, 3, size=60)
    return s


add('SM_Shaft_Weight', weight(), existing('M_Deck'), Shape().box(0, 0, -280, 600, 786, 560))      # not of the dark iron: one has to see where to step


def shutter():
    s = Shape().box(0, 0, 355, 480, 10, 710, size=900)
    for z in (14, 180, 355, 530, 696):
        s.box(0, 0, z, 478, 26, 26, size=300)
    for x in (-232, -78, 78, 232):
        s.box(x, 0, 355, 16, 20, 706, size=300)
    return s


add('SM_Shaft_Shutter', shutter(), collision=Shape().box(0, 0, 355, 480, 22, 710))

# --- The bed in the first room ------------------------------------------------------------------------------------------

wool = material('M_Cell_Wool', (0.058, 0.073, 0.088), 0.95, texture='Weave', tile=40.0)
cloth = existing('M_Cloth')
material('M_Cell_Linen', (0.215, 0.135, 0.064), 0.95, texture='Weave', tile=40.0)        # washing, faded yellow


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def blanket(u, v):
    """u along the bed from the feet, v across it. Folds run over it at an angle, at the head it is thrown back."""
    x, y = -112 + 150 * u + 9 * math.sin(7 * v), -64 + 134 * v + 10 * math.sin(4 * u + 1)
    over = smooth((52 - abs(y - 4)) / 12)                               # on the mattress, or beside it on the floor
    ridge = lambda t, sharp: (1 - abs(math.sin(t))) ** sharp             # folds are narrow and long, with flat cloth between them
    z = 2.5 + 24 * over + over * (4.2 * ridge(0.016 * x + 0.041 * y + 0.5 * math.sin(0.021 * x + 1.0), 5) + 2.8 * ridge(0.037 * x - 0.017 * y + 1.2 + 0.7 * math.sin(0.033 * y), 6)
                                  + 1.5 * ridge(0.052 * x + 0.029 * y + 2.1 + 0.6 * math.sin(0.05 * x), 4)) + 0.5 * math.sin(0.11 * x + 0.07 * y) + 0.25 * math.sin(0.29 * x - 0.16 * y)
    roll = smooth((u - 0.80) / 0.14)                                    # the roll of cloth at the open end
    return x - 26 * roll * roll, y, z + 7 * math.sin(math.pi * smooth((u - 0.76) / 0.24)) * over


def hanging(u, v):
    """v from the lower edge up to the line. It is held in three places: between them the upper edge sags, and the folds start there and get deeper further down."""
    a = u - 0.5
    held = min(abs(a - pin) for pin in (-0.47, 0.06, 0.47))
    sag = 5.5 * smooth(held / 0.24)
    low = 1 - v
    wave = (1.6 + 6.0 * low ** 0.8) * math.sin(17 * a + 1.5 * math.sin(5 * a) + 0.9 * v) + (0.6 + 2.2 * low) * math.sin(37 * a + 2.0 * v) - 0.5 * sag * v
    return wave, 130 * a * (1 - 0.05 * low - 0.03 * math.sin(3 * v)), -170 + 170 * v - sag * v * v - (5 * math.sin(8 * a + 2) + 12 * a + 2.0 * math.sin(23 * a)) * low


bed = Shape().box(0, -30, 4, 214, 14, 8, bevel=1).box(4, 32, 4, 206, 15, 8, yaw=2, bevel=1)
bed.box(-52, 0, 15, 104, 94, 14, size=40, bevel=4).box(50, 1, 15.4, 102, 96, 14.6, size=40, bevel=4)
bed.box(78, -4, 28, 40, 66, 13, yaw=9, pitch=5, size=30, bevel=5)
for x0, x1, y0, y1, z in ((-103.5, -0.5, -46.5, 46.5, 8.4), (-103.5, -0.5, -46.5, 46.5, 21.6), (-0.5, 100.5, -46.5, 48.5, 8.5), (-0.5, 100.5, -46.5, 48.5, 22.2)):       # the seams around both halves
    bed.path([(x0 + 4, y0, z), (x1 - 4, y0, z), (x1, y0 + 4, z), (x1, y1 - 4, z), (x1 - 4, y1, z), (x0 + 4, y1, z), (x0, y1 - 4, z), (x0, y0 + 4, z), (x0 + 4, y0, z)], 0.7, 6, size=10)
for x in (-78, -52, -26, 25, 50, 75):                   # what is sewn through them
    for y in (-26, 0, 26):
        bed.tube(x, y, 22.3 if x < 0 else 22.9, 1.5, 0.8, 8, size=5)
add('SM_Cell_Mattress', bed, cloth)
add('SM_Cell_Blanket', Round().sheet(66, 54, blanket, size=60, thick=1.4), wool)
add('SM_Cell_Cloth', Round().sheet(56, 14, hanging, size=60, thick=0.8, up=(1.0, 0.0, 0.0)), wool)

RESULT = report(meshes)
