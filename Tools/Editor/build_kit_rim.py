"""Meshes that only the ledge of the shaft uses (place_rim.py). Units are cm. Safe to run again. Run build_textures.py, build_kit.py and build_kit_shaft_look.py first.

  SM_Rim_Agitator           what once stirred the tank: an axle with two wheels of paddles, half in the water. Origin on its axis, at the surface of the water
  SM_Rim_Patch_A, _B, _C    plates that somebody bolted over a hole, 1 to 2.5 m. Origin on the surface behind them, +X out of it
  SM_Rim_Torn, _Copper      a supply cable that is torn: one end lies on the floor, the other one hangs out of a post at x = 0, 45 up. The floor is at z 0, it comes from -Y
  SM_Hoist_Wheel            40 teeth that SM_Hoist_Pinion of build_kit_shaft3.py fits into, one broken off, cast in four pieces that are bolted together, a counterweight between two
                            spokes, turns around Z. Its paint is M_Hoist_Iron, made for its size in the hall (1.75 times as large), M_Hoist_Iron_Pinion the same for the pinion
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
importlib.reload(kit_lib)
import round_lib
importlib.reload(round_lib)
import fine_lib
importlib.reload(fine_lib)
from fine_lib import ALWAYS, Fine, cast, mix, smooth
from kit_lib import Shape, custom, existing, lib, mel, new_material, report, static_mesh
from round_lib import Line, rect

RAMP = (1840, 500, 170)         # length on the ground, rise, width
RODS = 1500                     # how far the rods go up


def tank_ramp():
    """A walkway that hangs on four rods, along +X and up. Origin: middle of the lower end, on the walking surface."""
    length, rise, width = RAMP
    pitch = math.degrees(math.atan2(rise, length))
    c, d = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    whole = math.hypot(length, rise)

    def at(t, z):
        """Point at `t` cm along the slope, `z` above the deck."""
        return t * c - z * d, t * d + z * c

    s, hull = Shape(), Shape()
    x, z = at(whole / 2, -4)
    s.box(x, 0, z, whole, width, 8, pitch=pitch)
    hull.box(*(lambda q: (q[0], 0, q[1]))(at(whole / 2, -10)), whole, width, 20, pitch=pitch)
    for y in (-width / 2 + 6, width / 2 - 6):
        x, z = at(whole / 2, -20)
        s.box(x, y, z, whole, 12, 34, pitch=pitch, bevel=1.2)
        for h in (38, 74, 110):
            x, z = at(whole / 2, h)
            s.tube(x, y, z, 2.4, whole, 8, pitch=pitch + 90)
        for i in range(11):
            x, z = at(6 + (whole - 12) * i / 10, 55)
            s.box(x, y, z, 5, 5, 112, pitch=0)
        x, z = at(whole / 2, 55)
        hull.box(x, y, z, whole, 8, 112, pitch=pitch)
    for i in range(46):         # bars across, for the feet
        x, z = at(20 + (whole - 40) * i / 45, 1.2)
        s.box(x, 0, z, 5, width - 26, 2.4, pitch=pitch, size=4)
    for i in range(10):
        x, z = at(60 + (whole - 120) * i / 9, -18)
        s.box(x, 0, z, 10, width - 20, 20, pitch=pitch)
    for t in (260, whole - 260):
        for y in (-width / 2 - 6, width / 2 + 6):
            x, z = at(t, -20)
            s.tube(x, y, z + RODS / 2, 2.2, RODS, 8)
            s.box(x, y, z, 26, 12, 30, bevel=1.5)
            for k in range(1, 5):
                s.tube(x, y, z + RODS * k / 5, 4.2, 14, 8)
    return s, hull


AXLE = 860                      # how far the axle of the agitator comes out of the water. There the beam across the tank holds it


def agitator():
    """Seen from the ledge it is a black shape in front of the lamp in the depth. It turns slowly, nobody knows for what."""
    s = Shape()
    s.tube(0, 0, AXLE / 2 - 60, 24, AXLE + 120, 20)
    for z in (96, 330, 560, 780):
        s.tube(0, 0, z, 36, 26, 20, size=40)
        for i in range(6):
            a = math.tau * i / 6
            s.box(37 * math.cos(a), 37 * math.sin(a), z, 7, 9, 34, yaw=math.degrees(a), size=9)
    for z, reach, n, shift in ((40, 640, 4, 0.0), (430, 430, 3, 0.4)):
        for i in range(n):
            a = math.tau * i / n + shift
            c, d = math.cos(a), math.sin(a)
            yaw = math.degrees(a)
            s.box(reach / 2 * c, reach / 2 * d, z, reach - 40, 26, 40, yaw=yaw, bevel=3.0, size=60)
            up = math.hypot(reach * 0.62, 150)                                  # the rod that holds the arm from above
            s.tube(reach * 0.31 * c, reach * 0.31 * d, z + 85, 4.0, up, 8, pitch=90 - math.degrees(math.atan2(150, reach * 0.62)), yaw=yaw, size=14)
            if (n, i) == (4, 2):
                continue                                                        # its paddle is gone
            for t in (0.60, 0.80, 0.965):
                s.box(reach * t * c, reach * t * d, z - 66, 10, 84, 180, yaw=yaw + 114, bevel=1.0, size=80)
                s.box(reach * t * c, reach * t * d, z + 4, 34, 30, 46, yaw=yaw, size=30)
        s.tube(0, 0, z, 46, 44, 20, size=60)
    s.box(0, 0, AXLE + 10, 96, 96, 70, bevel=4.0, size=90).tube(0, 0, AXLE - 34, 44, 18, 20, size=40)
    return s


def patch(plates, seed):
    """Plates (y, z, wide, high, turned) that lie over each other, with a bolt every 20 cm."""
    r = random.Random(seed)
    s = Shape()
    for i, (y, z, wide, high, turn) in enumerate(plates):
        x = 1.0 + 1.6 * i
        s.box(x, y, z, 2.0, wide, high, roll=turn, bevel=0.5, size=min(wide, high))
        c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        for along, across, k in ((wide, high, 0), (high, wide, 1)):
            n = max(2, round((along - 12) / 24))
            for j in range(n + 1 - k):
                u = -along / 2 + 6 + (along - 12) * (j + 0.5 * k) / n
                for side in (-1, 1):
                    if r.random() < 0.12:                                       # some are missing
                        continue
                    a, b = (u, side * (across / 2 - 5)) if not k else (side * (across / 2 - 5), u)
                    s.tube(x + 1.3, y + a * c + b * d, z - a * d + b * c, 1.5, 1.6, 6, pitch=90, size=3)
    return s


def torn():
    """The cable and the bare wires in it."""
    s, copper = Shape(), Shape()
    r = random.Random(4)
    lying = [(16, -330, 4), (20, -240, 4), (9, -170, 4), (24, -112, 4), (40, -74, 4.4), (45, -50, 7), (42, -34, 13)]
    hanging = [(-12, 0, 47), (4, 1, 46), (14, 2, 41), (21, 3, 31), (23, 5, 20), (21, 8, 12)]
    for line in (lying, hanging):
        s.path(line, 3.6, 10, size=9)
        a, b = line[-2], line[-1]
        long = math.dist(a, b)
        way = [(b[k] - a[k]) / long for k in range(3)]
        for i in range(9):                                                      # the wires fan out where it tore
            t = math.tau * i / 9
            q = [b[k] - way[k] * 1.5 for k in range(3)]
            bend = [way[k] * r.uniform(5, 9) + (math.cos(t), math.sin(t), 0.35 * math.sin(2 * t))[k] * r.uniform(2, 5) for k in range(3)]
            copper.path([tuple(q), tuple(q[k] + 0.5 * bend[k] * (1.15 if k < 2 else 1) for k in range(3)), tuple(q[k] + bend[k] * (1.5 if k < 2 else 1) for k in range(3))], 0.42, 5, size=3)
    s.box(-4, 0, 47, 14, 13, 13, bevel=0.8, size=12)                            # where it came out of the post, or out of the conduit between its pipes
    return s, copper


# --- The big wheel in the hall behind the wall ---------------------------------------------------------------------

# On top of the paint of kit_lib.surface(), which has the small chips: whole areas where it is gone. Their edge is as fine as the grain of the texture, so it stays sharp from close by.
# Around BARE other teeth run over it: there it is polished, and grease lies at the feet of the teeth. HALF: how far the teeth reach to both sides
IRON = """
const float3 facing = abs(cross(ddx(Pos), ddy(Pos))) * float3(1.06, 1.0, 1.12);
const float2 p = facing.z >= max(facing.x, facing.y) ? Pos.xy : facing.x >= facing.y ? Pos.yz + 311.0 : Pos.xz + 173.0;
const float3 a = Texture2DSample(Clouds, CloudsSampler, p / 640.0).rgb;
const float3 b = Texture2DSample(Clouds, CloudsSampler, float2(0.8 * p.x - 0.6 * p.y, 0.6 * p.x + 0.8 * p.y) / 137.0).rgb;
const float3 c = Texture2DSample(Clouds, CloudsSampler, p.yx / 33.0 + 0.71).rgb;
const float grain = dot(Coat, 0.3333) / dot(PAINT, 0.3333);
const float field = EATEN + 1.9 * (a.r - 0.5) + 1.0 * (b.g - 0.5) + 0.7 * (c.b - 0.5) + 0.22 * (1.0 - grain) + 0.5 * (1.0 - Hole);
const float soft = 0.012 + 0.7 * fwidth(field);
const float rust = smoothstep(0.5 - soft, 0.5 + soft, field);
const float film = smoothstep(0.22, 0.5, field) * (1.0 - rust);
const float r = length(Pos.xy);
const float bare = smoothstep(BARE - 3.0, BARE + 9.0, r + 34.0 * (b.r - 0.5)) * (abs(Pos.z) > HALF ? 0.22 : 1.0) * (1.0 - 0.55 * rust);
const float grease = smoothstep(34.0, 6.0, abs(r - BARE + 14.0) + 40.0 * (c.r - 0.5)) * smoothstep(0.34, 0.55, b.b) * (abs(Pos.z) > HALF + 4.0 ? 0.35 : 1.0);
const float3 eaten = lerp(float3(0.040, 0.019, 0.011), float3(0.150, 0.060, 0.022), saturate(0.45 + 1.6 * (c.g - 0.5) + 1.1 * (b.r - 0.5))) * lerp(0.7, 1.25, saturate(0.5 * grain));
float3 color = lerp(Coat * lerp(1.0, float3(0.74, 0.55, 0.42), 0.85 * film), eaten, rust);
Rough = lerp(Dull + 0.12 * film, 0.93, rust);
Metal = 0.75 * bare;
color = lerp(color, float3(0.36, 0.35, 0.33) * lerp(0.7, 1.1, c.g), bare);
Rough = lerp(Rough, 0.32 + 0.25 * c.r, bare);
color = lerp(color, float3(0.014, 0.012, 0.010), 0.9 * grease);
Rough = lerp(Rough, 0.34, grease);
Metal *= 1.0 - grease;
return color * Tone * Hole;
"""
PAINT = (0.098, 0.113, 0.108)


def iron_material(name, bare, half, eaten, tile):
    """`tile`: how many cm of the mesh show the 2 m of the texture."""
    mat, node = new_material(name, used_with_instanced_static_meshes=True, tangent_space_normal=False)
    kinds = unreal.CustomMaterialOutputType
    outputs = []
    for key in ('Rough', 'Metal'):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', kinds.CMOT_FLOAT1)
        outputs.append(output)
    tint = node(unreal.MaterialExpressionConstant3Vector, -1200, 0, constant=unreal.LinearColor(*PAINT, 1))
    coat = kit_lib.surface(node, 'Paint', tile, 0, tint, 0.52, 0.0, True, 0.9, False)
    position = node(unreal.MaterialExpressionVertexInterpolator, -900, 0)
    if not mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1100, 0), '', position, ''):
        raise RuntimeError(f'{name}: no position')
    code = IRON
    for key, value in (('EATEN', f'{eaten:.3f}'), ('BARE', f'{bare:.1f}'), ('HALF', f'{half:.1f}'), ('PAINT', 'float3({:.4f}, {:.4f}, {:.4f})'.format(*PAINT))):
        code = code.replace(key, value)
    look = custom(node, code, kinds.CMOT_FLOAT3, outputs, Pos=(position, ''), Coat=(coat, 'return'), Hole=(coat, 'Cavity'), Dull=(coat, 'Rough'), Tone=(node(unreal.MaterialExpressionVertexColor, -900, 300), 'R'),
                  Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 450, texture=lib.load_asset(f'{kit_lib.TEXTURES}/T_Noise'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
    for source, pin, prop in ((look, 'return', 'BASE_COLOR'), (look, 'Rough', 'ROUGHNESS'), (look, 'Metal', 'METALLIC'), (coat, 'Normal', 'NORMAL')):
        if not mel.connect_material_property(source, pin, getattr(unreal.MaterialProperty, f'MP_{prop}')):
            raise RuntimeError(f'{name}: {prop} was not connected')
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:900])
    return mat


def hoist_tone(x, y, z):
    """Dirt: between the teeth, in the corner under the rim and around the hub."""
    r = math.hypot(x, y)
    return mix(0.35, 1.0, min(smooth(abs(r - 618) / 26), smooth(abs(r - 570) / 16), smooth(abs(r - 160) / 34)))


def hoist_wheel():
    s = Fine(hoist_tone)
    at = lambda r, a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    # The rim: a web between two thick rings, with a bead on the edge of every one
    s.ring([(546, -36), (562, -36), (567, -14), (600, -14), (604, -70), (601, -73), (601, -79), (606, -84), (613, -84), (616, -80), (629, -80), (629, 80), (616, 80), (613, 84), (606, 84), (601, 79), (601, 73),
            (604, 70), (600, 14), (567, 14), (562, 36), (546, 36)], 120, ALWAYS, far=48)
    for i in range(40):
        a = 9 * i
        for side in (-1, 1):                            # what holds every tooth: a rib under it and a bolt in the ring
            with s.at(*at(583, a + 4.5), side * 14, yaw=a + 4.5):
                s.box(0, 0, side * 22, 34, 5, 44, size=44, skip=('-z' if side > 0 else '+z',))
            s.nut(*at(622.5, a), side * 80, 4.6, side * 4, turn=0.4, size=9)
        if i == 17:                                     # one broke off
            s.tooth([(622, 30), (634, 27), (641, 23)], -78, 60, a, 90, 4)
            continue
        s.tooth([(622, 31), (642, 27), (655, 23), (668, 19), (680, 14.5), (690, 10)], -80, 80, a, 200, 5)
    for i in range(8):                                  # spokes: a web between two flanges
        a = 45 * i + 8
        s.arm(lambda t, a=a: (mix(150, 552, t), a, 0), cast(112, 60, 34), lambda t: 24, 5, ALWAYS)
        half = cast(112, 60, 34)
        for side in (-1, 1):
            s.arm(lambda t, a=a, side=side: (math.hypot(mix(150, 552, t), half(t) / 2), a + side * math.degrees(math.atan2(half(t) / 2, mix(150, 552, t))), 0), lambda t: 10, cast(80, 64, 10), 8, 200, 2.0)
        for x in (235, 330, 425):                       # ribs across the web
            s.box(*at(x, a), 0, 9, 2 * (62 - (x - 150) * 28 / 410) - 14, 56, yaw=a, size=60, skip=('-y', '+y'))
        for side in (-1, 1):
            for x, wide in ((192, 58), (508, 40)):      # plates where a spoke is bolted to the hub and to the rim
                with s.at(*at(x, a), side * 12, yaw=a):
                    s.box(0, 0, side * 2.5, 52, wide, 5, size=50, bevel=1.0, skip=('-z' if side > 0 else '+z',))
                    for u in (-17, 17):
                        for v in (-wide / 2 + 9, wide / 2 - 9):
                            s.nut(u, v, side * 5, 5.2, side * 5, turn=0.3 * u, size=10)
    for a in (75.5, 165.5, 255.5, 345.5):               # it came in four pieces: a flange at each end of each piece, with bolts through both
        for q in (-1, 1):
            with s.at(*at(574, a), 0, yaw=a):
                s.box(-30, q * 7.5, 0, 52, 12, 118, size=100, bevel=1.5, skip=('-y' if q > 0 else '+y',))
                for z in (-42, -14, 14, 42):
                    for x in (-44, -24):
                        with s.at(x, q * 13.5, z, roll=-q * 90):
                            s.nut(0, 0, 0, 5.6, 6, size=11)
        for side in (-1, 1):                            # and a plate over the joint on both rings
            with s.at(*at(615, a), side * 79, yaw=a):
                s.box(0, 0, side * 4.5, 22, 66, 9, size=60, bevel=1.2, skip=('-z' if side > 0 else '+z',))
                for y in (-24, -9, 9, 24):
                    s.nut(0, y, side * 9, 4.8, side * 5, turn=0.2 * y, size=9)
    s.ring([(318, -9), (322, -13), (338, -13), (342, -9), (342, 9), (338, 13), (322, 13), (318, 9)], 80, ALWAYS, far=40)        # ties the spokes to each other
    for i, z in enumerate((-46.5, -15.5, 15.5, 46.5)):  # the counterweight between two of the spokes: four plates of iron, not cut quite the same
        with s.at(yaw=30.5):
            s.loft(Line((421 + 3 * (i % 2), 0, z), (539 - 2 * (i % 3), 0, z)).stations(), lambda t, i=i: rect(-mix(126, 160, t) + 2 * (i % 2), mix(126, 160, t) - 3 * (i % 3 == 1), -14.5, 14.5), 2.5, size=200)
    for y in (-70, 0, 70):
        for x in (448, 512):
            for side in (-1, 1):
                q = math.radians(30.5)
                s.nut(x * math.cos(q) - y * math.sin(q), x * math.sin(q) + y * math.cos(q), side * 61, 11, side * 9, size=22)
                s.nut(x * math.cos(q) - y * math.sin(q), x * math.sin(q) + y * math.cos(q), side * 70, 5.5, side * 9, sides=8, size=11)
    s.lathe(0, 0, 0, [(0, -130), (62, -130), (66, -127), (70, -124), (70, -107), (100, -107), (106, -104), (113, -98), (115, -84), (121, -79), (148, -75), (155, -72), (159, -66), (159, -34), (163, -31), (163, 31), (159, 34),
                      (159, 66), (155, 72), (148, 75), (121, 79), (115, 84), (113, 98), (106, 104), (100, 107), (70, 107), (70, 124), (66, 127), (62, 130), (0, 130)], 40, size=ALWAYS)
    for side in (-1, 1):
        s.nuts(16, 138, side * 76, 7.5, side * 10, size=15)
        s.nuts(8, 90, side * 107, 9, side * 11, 0.5, size=18)
        s.box(72, 0, side * 116, 18, 24, 18, size=18, bevel=1.5)                             # key
        for a in (100, 280):                            # nipples for the grease
            s.tube(*at(128, a + 11), side * 86, 3.2, 14, 8, size=8, closed=True)
    # Somebody put a plate over a crack in one of the spokes
    with s.at(*at(372, 188), 12, yaw=188):
        s.box(0, 0, 2, 74, 50, 4, yaw=6, size=60, bevel=0.8, skip=('-z',))
        for x in (-28, 0, 28):
            for y in (-17, 17):
                s.nut(x, y, 4, 4.4, 4, turn=0.7 * x, size=8)
    return s


metal, rust, patches = existing('M_Metal'), existing('M_Rim_Iron'), existing('M_Rim_Patch')
shape, collision = tank_ramp()
meshes = {'SM_Tank_Ramp': static_mesh('SM_Tank_Ramp', shape, metal, collision, thin=4.0),
          'SM_Rim_Agitator': static_mesh('SM_Rim_Agitator', agitator(), rust, thin=8.0, lod_scale=1.0)}
for name, plates in (('A', ((0, 0, 150, 110, 0), (44, 38, 90, 74, 4))), ('B', ((0, 0, 96, 210, 0), (-20, -66, 120, 60, -3), (12, 78, 74, 48, 7))),
                     ('C', ((-50, 0, 120, 84, 1), (52, 12, 116, 96, -2), (4, -30, 64, 40, 9)))):
    meshes[f'SM_Rim_Patch_{name}'] = static_mesh(f'SM_Rim_Patch_{name}', patch(plates, len(plates)), patches)
shape, copper = torn()
meshes['SM_Rim_Torn'] = static_mesh('SM_Rim_Torn', shape, existing('M_Cable'), lod_scale=1.0)
meshes['SM_Rim_Torn_Copper'] = static_mesh('SM_Rim_Torn_Copper', copper, existing('M_Power_Copper'), lod_scale=1.0)
meshes['SM_Hoist_Wheel'] = static_mesh('SM_Hoist_Wheel', hoist_wheel(), iron_material('M_Hoist_Iron', 636.0, 79.0, 0.16, 115.0), lod_scale=1.0)
iron_material('M_Hoist_Iron_Pinion', 178.0, 85.0, 0.14, 115.0)
RESULT = report(meshes)
