"""Builds the third set of meshes for stratum 1 in /Game/Stratum/Greybox: what one stands right in front of. Units are cm. Safe to run again. Needs build_kit.py and build_textures.py.

Broken concrete, see rubble_shapes.py:
  SM_Cave_Slab, _Bars   a piece of a ceiling, 230 (X) x 160 x 24 around its origin, with the torn iron in its edges. Both at the same place
  SM_Rubble             a heap 2.4 m across, up to 50 high, flat at its border
  SM_Rebar              bent iron that lies on the floor, 150 (X) x 90
The two wheels, both turn around their Z axis and are as large as SM_Shaft_Gear (1380 across, 260 thick), but nobody confuses them:
  SM_Hoist_Wheel        a gear with 40 bare teeth and a counterweight between two spokes, dark paint
  SM_Loft_Wheel         a rope wheel with bent spokes and a small ring of teeth beside its groove, all rust
  SM_Hoist_Pinion       12 teeth that fit into those of SM_Hoist_Wheel, on its axle: from -520 to 230 along Z. Their middles are 851.5 apart, see PITCH
  SM_Hoist_Rope         a rope as thick as the groove of SM_Loft_Wheel at 0.4 is deep, 100 along Z around its origin. Not drawn above the height in custom primitive data 0
  SM_Hoist_Rope_Arc     half a turn of the same rope over that wheel, from +X over +Z to -X
For the hall and the loft of the winch:
  SM_Hall_Frame         steel around a doorway of 240 (Y) x 290 in a wall of 60. Origin on the floor in the middle of its front, front +X
  SM_Loft_Shutter       riveted plates, as large as SM_Shaft_Shutter: 480 (X) x 710 up from its origin
And for the wall of the shaft:
  SM_Shaft_Mouth        one side of a sheet, 20 (Y) x 30 m up from its origin, front +X. It shows a deep, dark hall that is not there. From behind it cannot be seen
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
from kit_lib import Shape, custom, existing, lib, mel, new_material, report, static_mesh
import round_lib
importlib.reload(round_lib)
from round_lib import Round
import rubble_shapes
importlib.reload(rubble_shapes)

ALWAYS = 5000.0             # `size` of parts that stay in every LOD
FLOAT1, FLOAT3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3
meshes = {}


def add(name, shape, mat, collision=None, **more):
    meshes[name] = static_mesh(name, shape, mat, collision, lod_scale=1.0, **more)


# --- Materials ----------------------------------------------------------------------------------------------------

# Paint with rust eating through it. From the radius BARE on it is polished metal, because other teeth run over it; less so on the flat sides beyond HALF.
WHEEL = '''
float3 q = Pos / 150.0;
float3 a = (Texture2DSample(Clouds, CloudsSampler, q.xy).rgb + Texture2DSample(Clouds, CloudsSampler, q.yz + 0.37).rgb + Texture2DSample(Clouds, CloudsSampler, q.zx + 0.71).rgb) / 3.0;
q *= 4.7;
float3 b = (Texture2DSample(Clouds, CloudsSampler, q.xy).gbr + Texture2DSample(Clouds, CloudsSampler, q.yz + 0.13).gbr + Texture2DSample(Clouds, CloudsSampler, q.zx + 0.53).gbr) / 3.0;
q *= 4.3;
float3 c = (Texture2DSample(Clouds, CloudsSampler, q.xy).brg + Texture2DSample(Clouds, CloudsSampler, q.yz + 0.29).brg + Texture2DSample(Clouds, CloudsSampler, q.zx + 0.83).brg) / 3.0;
// Old paint with one even tone. Where it is gone the rust has a sharp, ragged edge and a brown film around it: mixed softly, it was a pink cloud
float field = EATEN + 2.4 * (a.r - 0.5) + 1.3 * (b.g - 0.5) + 0.9 * (c.r - 0.5);
float soft = 0.035 + 0.7 * fwidth(field);
float rust = smoothstep(0.52 - soft, 0.52 + soft, field);
float film = smoothstep(0.10, 0.52, field) * (1.0 - rust);
float bare = saturate((length(Pos.xy) - BARE + 40.0 * (b.r - 0.5)) / 9.0) * (abs(Pos.z) > HALF ? 0.35 : 1.0) * saturate(1.15 - 0.5 * rust);
Rough = lerp(lerp(0.56 + 0.10 * film, 0.94, rust), 0.36, bare);
Metal = 0.65 * bare;
float3 paint = PAINT * lerp(0.86, 1.10, a.b) * lerp(1.0, float3(0.80, 0.62, 0.48), 0.75 * film);
float3 eaten = RUST * lerp(0.55, 1.20, saturate(0.5 + 1.8 * (c.g - 0.5) + 1.2 * (b.b - 0.5)));
return lerp(lerp(paint, eaten, rust), float3(0.42, 0.41, 0.39), bare);
'''


def wheel_material(name, paint, rust, eaten, bare, half):
    mat, node = new_material(name, used_with_instanced_static_meshes=True)
    code = WHEEL
    for key, value in (('EATEN', f'{eaten:.3f}'), ('BARE', f'{bare:.1f}'), ('HALF', f'{half:.1f}'), ('PAINT', 'float3({:.4f}, {:.4f}, {:.4f})'.format(*paint)), ('RUST', 'float3({:.4f}, {:.4f}, {:.4f})'.format(*rust))):
        code = code.replace(key, value)
    clouds = lib.load_asset('/Game/Stratum/Textures/T_Noise')
    if not clouds:
        raise RuntimeError('T_Noise is missing. Run build_textures.py first.')
    outputs = []
    for key in ('Rough', 'Metal'):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', FLOAT1)
        outputs.append(output)
    position = node(unreal.MaterialExpressionVertexInterpolator, -900, 0)
    color = custom(node, code, FLOAT3, outputs, Pos=(position, ''),
                   Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 450, texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
    links = (mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1100, 0), '', position, ''), mel.connect_material_property(color, '', unreal.MaterialProperty.MP_BASE_COLOR),
             mel.connect_material_property(color, 'Rough', unreal.MaterialProperty.MP_ROUGHNESS), mel.connect_material_property(color, 'Metal', unreal.MaterialProperty.MP_METALLIC))
    if not all(links):
        raise RuntimeError(f'{name}: something was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


# A hall behind an opening, without the hall: for every pixel it works out where the view would hit its walls. It lies 30 m deep behind the sheet and goes on 60 m below its lower edge.
# One cold lamp hangs in it. Everything is given in cm from the lower edge of the opening, -X goes in.
MOUTH = '''
float3 d = -normalize(Toward);
if (d.x > -0.001) return 0;                             // seen along the wall
float3 lo = float3(-3000, -1100, -6000), hi = float3(400, 1100, 3300);
float3 ends = (float3(d.x > 0 ? hi.x : lo.x, d.y > 0 ? hi.y : lo.y, d.z > 0 ? hi.z : lo.z) - Pos) / (d + 0.0002 * (abs(d) < 0.0001));
float t = min(ends.x, min(ends.y, ends.z));
float3 q = Pos + d * t;
float3 n = t == ends.x ? float3(1, 0, 0) : t == ends.y ? float3(0, -sign(d.y), 0) : float3(0, 0, -sign(d.z));
// Rings around it every 6 m, wide pillars on the back wall, and one floor that is still there
float soft = 14.0 + t * 0.0016;
float ring = smoothstep(45.0 + soft, 45.0, abs(frac(q.z / 600.0 + 0.5) - 0.5) * 600.0) * (abs(n.z) < 0.5);
float post = smoothstep(80.0 + soft, 80.0, abs(frac(q.y / 700.0 + 0.5) - 0.5) * 700.0) * n.x;
float3 lamp = float3(-1000, -700, 1450);              // seen from the balcony over the platforms, high up on the other side
float3 to = lamp - q;
float light = saturate(dot(n, normalize(to)) + 0.25) / (1.0 + dot(to, to) / 490000.0);
float3 color = COLOR * light * lerp(0.55, 1.35, max(ring, post)) * lerp(1.0, 0.3, saturate(-q.z / 1500.0));
float along = dot(lamp - Pos, d);
float3 miss = Pos + d * along - lamp;
float bar = smoothstep(1.0, 0.6, max(length(miss.xy) / 150.0, abs(miss.z) / 22.0));
float shelf = (-650.0 - Pos.x) / d.x;                  // a bridge across, black in front of the light
float3 s = Pos + d * shelf;
float black = smoothstep(70.0 + soft, 70.0, abs(s.z - 1080.0)) + smoothstep(14.0 + soft, 14.0, abs(s.z - 1230.0)) + smoothstep(26.0 + soft, 26.0, abs(s.y + 420.0));
return (color + bar * LAMP) * saturate(1.0 - black * (shelf < t ? 1.0 : 0.0));
'''


def mouth_material(name, color, lamp):
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
    code = MOUTH
    for key, value in (('COLOR', color), ('LAMP', lamp)):
        code = code.replace(key, 'float3({:.4f}, {:.4f}, {:.4f})'.format(*value))
    position = node(unreal.MaterialExpressionVertexInterpolator, -900, 0)
    look = custom(node, code, FLOAT3, Pos=(position, ''), Toward=(node(unreal.MaterialExpressionCameraVectorWS, -900, 200), ''))
    if not (mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1100, 0), '', position, '') and mel.connect_material_property(look, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)):
        raise RuntimeError(f'{name}: something was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


concrete, metal, paint = existing('M_Concrete'), existing('M_Metal'), existing('M_Door')
stone = existing('M_Stone')         # from build_kit_things.py
hoist = wheel_material('M_Hoist_Wheel', (0.080, 0.092, 0.092), (0.110, 0.049, 0.023), 0.26, 636.0, 79.0)
loft = wheel_material('M_Loft_Wheel', (0.085, 0.062, 0.046), (0.120, 0.053, 0.025), 0.42, 646.0, 129.0)

# --- Broken concrete ----------------------------------------------------------------------------------------------


def slab(seed, wide, long, high):
    """The slab, and the iron that was in it: rods in both directions, which come out where it broke."""
    r = random.Random(seed)
    edge = rubble_shapes.torn(r, wide, long)
    piece = rubble_shapes.plate(r, edge, high, 0.07)
    s = Round().part(ALWAYS, lambda out, error: rubble_shapes.faces(out, piece))
    for _ in range(9):                                  # what still sticks to its broken edge
        x, y = r.choice(edge)
        s.part(12, lambda out, error, t=rubble_shapes.laid(rubble_shapes.crumb(r, r.uniform(9, 19)), x * 0.93, y * 0.93, r.uniform(0, 360), r.uniform(-40, 40), z=r.uniform(-6, 7)): rubble_shapes.faces(out, t))
    bars = Round()
    for axis, across, step in ((0, long, 23), (1, wide, 31)):
        for k in range(-3, 4):
            at = k * step
            cuts = []
            for a, b in zip(edge, edge[1:] + edge[:1]):
                if (a[1 - axis] - at) * (b[1 - axis] - at) < 0:
                    cuts.append(a[axis] + (b[axis] - a[axis]) * (at - a[1 - axis]) / (b[1 - axis] - a[1 - axis]))
            for end in {min(cuts), max(cuts)} if cuts and abs(at) < across / 2 else ():
                if r.random() < 0.25:                   # torn off short
                    continue
                way, reach = (1 if end > 0 else -1), r.uniform(16, 62)
                fall, turn = r.uniform(-34, 14), r.uniform(-16, 16)
                points = []
                for t in (-0.35, 0.0, 0.3, 0.6, 0.85, 1.0):
                    u, v, w = end + way * reach * t, at + turn * max(0.0, t) ** 2, 3 + axis * 1.6 + fall * max(0.0, t) ** 2 * reach / 45
                    points.append((u, v, w) if axis == 0 else (v, u, w))
                bars.path(points, 0.95, sides=6, size=30)
    return s, bars


big, iron = slab(41, 236, 164, 24)
add('SM_Cave_Slab', big, concrete)
add('SM_Cave_Slab_Bars', iron, metal, thin=0.6)

r = random.Random(52)
heap = rubble_shapes.heap(rubble_shapes.mound(Round(), r, 84, 12, 22, 4), r, 100, (88, 74, 80, 66, 70, 62, 58, 54, 56, 48, 44, 46, 40, 36, 38, 32, 28, 30, 25, 22, 20, 18), 90, (13.0, 21.0), 12.0)
add('SM_Rubble', heap, stone)

rods, r = Round(), random.Random(63)
for i in range(11):
    long, yaw, x, y = r.uniform(60, 150), r.uniform(-32, 32), r.uniform(-25, 25), r.uniform(-30, 30)
    kink, side, lift = r.uniform(0.3, 0.7), r.uniform(-24, 24), r.uniform(2, 26) * (i % 3 == 0)
    points = []
    for k in range(9):
        t = k / 8
        u, v = (t - 0.5) * long, side * (max(0.0, t - kink) * 2) ** 1.5 + 3 * math.sin(5 * t + i)
        c, q = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        points.append((x + c * u - q * v, y + q * u + c * v, 0.9 + 0.5 * (i % 3) + lift * max(0.0, 2 * t - 1) ** 2))
    rods.path(points, 0.95, sides=6, size=40)
add('SM_Rebar', rods, metal, thin=0.6)

# --- The two wheels -------------------------------------------------------------------------------------------------


def plate(s, corners, z0, z1, size=ALWAYS):
    """A flat piece with straight edges that lies in the plane of the wheel. `corners`: (x, y), once around it, convex."""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(corners, corners[1:] + corners[:1])) < 0:
        corners = corners[::-1]

    def build(out, error):
        low, high = [(x, y, z0) for x, y in corners], [(x, y, z1) for x, y in corners]
        out.face(high, [(0.0, 0.0, 1.0)] * len(corners))
        out.face(low, [(0.0, 0.0, -1.0)] * len(corners))
        for i, a in enumerate(corners):
            j = (i + 1) % len(corners)
            n = kit_lib.unit((corners[j][1] - a[1], a[0] - corners[j][0], 0.0))
            out.face([low[i], low[j], high[j], high[i]], [n] * 4)
    return s.part(size, build)


def wedge(s, inner, outer, low, high, z0, z1, angle, size, cut=0.0):
    """A plate that gets narrower towards the outside. `low` and `high`: half its width at both radii. `cut`: its outer corners."""
    c, q = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    outline = [(inner, -low), (outer - cut, -high), *([(outer, -high + cut)] if cut else []), *([(outer, high - cut)] if cut else []), (outer - cut, high), (inner, low)]
    return plate(s, [(c * x - q * y, q * x + c * y) for x, y in outline], z0, z1, size)


def ring(s, profile, sides, size):
    """Turned around the Z axis. `profile`: (radius, z), once around."""
    return s.lathe(0, 0, 0, profile + profile[:1], sides, size=size)


def hoist_wheel():
    s = Round()
    ring(s, [(604, -62), (628, -62), (628, 62), (604, 62)], 72, ALWAYS)         # rim: a band with a rib inside
    ring(s, [(556, -14), (606, -14), (606, 14), (556, 14)], 72, 300)
    ring(s, [(548, -34), (560, -34), (560, 34), (548, 34)], 48, 200)
    teeth = 40
    for i in range(teeth):
        a = 360 / teeth * i
        if i == 17:                                     # one broke off
            wedge(s, 620, 641, 31, 27, -70, 52, a, 90)
            continue
        wedge(s, 620, 690, 31, 16, -73, 73, a, 200, 6)
        wedge(s, 620, 683, 27, 12, -82, 82, a, 60, 5)   # together they give the teeth a step instead of a hard edge
    for i in range(8):                                  # spokes: a web between two flanges
        a = 45 * i + 8
        wedge(s, 150, 560, 62, 34, -12, 12, a, 400)
        for side in (-1, 1):
            c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
            bend = -side * math.degrees(math.atan2(28, 410))
            x, y = 355, side * 48
            s.box(c * x - q * y, q * x + c * y, 0, 414, 10, 74, yaw=a + bend, size=200)
        for x in (250, 420):                            # ribs across the web
            s.box(x * math.cos(math.radians(a)), x * math.sin(math.radians(a)), 0, 10, 2 * (62 - (x - 150) * 28 / 410) - 6, 58, yaw=a, size=60)
    wedge(s, 420, 540, 128, 164, -58, 58, 30.5, 200)    # the counterweight between two of the spokes
    wedge(s, 440, 528, 108, 134, -70, 70, 30.5, 150)
    s.tube(0, 0, 0, 158, 150, 32, size=ALWAYS).tube(0, 0, 0, 112, 214, 24, size=400).tube(0, 0, 0, 70, 260, 20, size=300)
    for i in range(12):
        x, y = 134 * math.cos(math.tau * i / 12), 134 * math.sin(math.tau * i / 12)
        s.tube(x, y, 0, 9, 176, 6, size=40)
    return s


def loft_wheel():
    s = Round()
    # The rim is a deep groove for the rope, beside it runs a narrow ring of teeth
    ring(s, [(584, -128), (668, -128), (668, -112), (612, -78), (612, -34), (668, 0), (668, 16), (584, 16)], 72, ALWAYS)
    ring(s, [(590, 15), (632, 15), (632, 118), (590, 118)], 72, 300)
    teeth = 64
    for i in range(teeth):
        a = 360 / teeth * i
        wedge(s, 626, 686, 17, 9, 34, 128, a, 60, 5)
    for i in range(5):                                  # bent spokes, thick and tapered, cast in one piece
        points = [(140 + 456 * t, 72 * i + 30 * math.sin(math.pi * t * 0.9)) for t in (k / 8 for k in range(9))]
        for k, ((r0, a0), (r1, a1)) in enumerate(zip(points, points[1:])):
            q = [(r0 * math.cos(math.radians(a0)), r0 * math.sin(math.radians(a0))), (r1 * math.cos(math.radians(a1)), r1 * math.sin(math.radians(a1)))]
            yaw, long = math.degrees(math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0])), math.dist(*q)
            wide = 118 - 7 * k
            s.box((q[0][0] + q[1][0]) / 2, (q[0][1] + q[1][1]) / 2, -40, long + 22, wide, 46 - k, yaw=yaw, size=ALWAYS, bevel=6)
            s.box((q[0][0] + q[1][0]) / 2, (q[0][1] + q[1][1]) / 2, -40, long + 14, 26, 104 - 3 * k, yaw=yaw, size=200, bevel=4)
    s.lathe(0, 0, 0, [(0, -130), (120, -130), (142, -112), (176, -70), (176, -8), (142, 40), (120, 118), (96, 130), (0, 130)], 32, size=ALWAYS)
    for i in range(8):
        x, y = 152 * math.cos(math.tau * i / 8), 152 * math.sin(math.tau * i / 8)
        s.tube(x, y, -40, 11, 128, 6, size=40)
    return s


PITCH = 655.0               # radius of SM_Hoist_Wheel at which its teeth meet others


def hoist_pinion():
    s = Round()
    teeth = 12
    middle = PITCH * teeth / 40
    s.lathe(0, 0, 0, [(0, -66), (middle - 38, -66), (middle - 38, 66), (0, 66)], 36, size=ALWAYS)
    for side in (-1, 1):                                # a flange on both sides, it keeps the teeth where they belong
        ring(s, [(60, side * 92 - 6), (middle - 14, side * 92 - 6), (middle - 14, side * 92 + 6), (60, side * 92 + 6)], 36, 300)
    for i in range(teeth):
        a = 360 / teeth * i
        wedge(s, middle - 42, middle + 21, 27, 13, -84, 84, a, ALWAYS, 5)
    for i in range(8):
        a = math.tau * i / 8
        s.tube(96 * math.cos(a), 96 * math.sin(a), 0, 9, 206, 6, size=40)
    s.tube(0, 0, 0, 72, 250, 20, size=300).tube(0, 0, -145, 34, 750, 16, size=ALWAYS)
    for z in (-300, -420):                              # collars, so that one sees the axle turn
        s.tube(0, 0, z, 44, 26, 16, size=60).box(44, 0, z, 16, 18, 20, size=20)
    return s


ROPE_RADIUS, ROPE_AT = 4.5, 612 * 0.4 + 5               # as in place_rim.py


def rope_material(name):
    """Like M_Crane_Rope. A rope that is stiff and rises beside its wheel would come out of the groove, so it ends in it: above the height in custom primitive data 0 there is nothing."""
    mat, node = new_material(name, blend_mode=unreal.BlendMode.BLEND_MASKED)
    height = node(unreal.MaterialExpressionComponentMask, -700, 400, r=False, g=False, b=True, a=False)
    left = node(unreal.MaterialExpressionSubtract, -500, 400)
    links = (mel.connect_material_expressions(node(unreal.MaterialExpressionWorldPosition, -900, 400), '', height, ''),
             mel.connect_material_expressions(node(unreal.MaterialExpressionScalarParameter, -900, 550, parameter_name='Top', use_custom_primitive_data=True, primitive_data_index=0), '', left, 'A'),
             mel.connect_material_expressions(height, '', left, 'B'),
             mel.connect_material_property(left, '', unreal.MaterialProperty.MP_OPACITY_MASK),
             mel.connect_material_property(node(unreal.MaterialExpressionConstant3Vector, -500, 0, constant=unreal.LinearColor(0.17, 0.155, 0.135, 1)), '', unreal.MaterialProperty.MP_BASE_COLOR),
             mel.connect_material_property(node(unreal.MaterialExpressionConstant, -500, 150, r=0.55), '', unreal.MaterialProperty.MP_ROUGHNESS),
             mel.connect_material_property(node(unreal.MaterialExpressionConstant, -500, 250, r=0.15), '', unreal.MaterialProperty.MP_METALLIC))
    if not all(links):
        raise RuntimeError(f'{name}: something was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


# build_kit_rim.py makes SM_Hoist_Wheel with an iron of its own, build_kit_fine.py SM_Loft_Wheel with the materials from here, hoist_wheel() and loft_wheel() are their first versions
add('SM_Hoist_Pinion', hoist_pinion(), wheel_material('M_Hoist_Pinion', (0.120, 0.090, 0.040), (0.125, 0.056, 0.026), 0.20, 178.0, 85.0))
add('SM_Hoist_Rope', Round().tube(0, 0, 0, ROPE_RADIUS, 100, 10, size=ALWAYS), rope_material('M_Hoist_Rope'))
add('SM_Hoist_Rope_Arc', Round().path([(ROPE_AT * math.cos(math.pi * i / 24), 0, ROPE_AT * math.sin(math.pi * i / 24)) for i in range(25)], ROPE_RADIUS, 10, size=ALWAYS), existing('M_Crane_Rope'))

# --- Hall and loft --------------------------------------------------------------------------------------------------------


def hall_frame():
    s, hull = Round(), Shape()
    for side in (-1, 1):                                # beams with a web and two flanges, 34 wide
        y = side * 139
        s.box(-28, y, 146, 60, 8, 324, size=ALWAYS)
        for x in (14, -70):
            s.box(x, y, 146, 9, 38, 326, size=ALWAYS, bevel=1)
        s.box(4, y, 4, 40, 66, 8, size=200, bevel=1).box(4, y, 150, 12, 34, 9, size=60)
        s.box(-28, side * 124.5, 144, 84, 9, 300, size=ALWAYS)          # its inner side is closed, hands and capsules slide along it
        for z in range(24, 300, 36):
            for q in (-13, 13):
                s.tube(19, y + q, z, 2.1, 3, 6, pitch=90, size=6)
        hull.box(-28, y, 146, 92, 38, 326)
    s.box(-28, 0, 306, 60, 330, 8, size=ALWAYS)         # the beam over it
    for x in (17, -73):
        s.box(x, 0, 307, 10, 338, 40, size=ALWAYS, bevel=1)
    s.box(-28, 0, 292, 84, 262, 9, size=ALWAYS)
    for y in range(-150, 151, 25):
        for z in (294, 320):
            s.tube(22.5, y, z, 2.1, 3, 6, pitch=90, size=6)
    for side in (-1, 1):                                # plates in the corners
        with s.at(24, side * 96, 263, roll=-side * 45):
            s.box(0, 0, 0, 3, 12, 70, size=120)
    s.box(-28, 0, -3, 96, 250, 7, size=ALWAYS)          # sill
    hull.box(-28, 0, 307, 92, 330, 38)
    return s, hull


def shutter():
    """Plates of iron that overlap like slates, with rivets along every seam, and ribs behind them."""
    s, r = Round(), random.Random(74)
    s.box(0, 0, 355, 472, 5, 704, size=ALWAYS)
    rows = (0, 128, 249, 377, 498, 610, 710)
    for side in (-1, 1):
        for i, (z0, z1) in enumerate(zip(rows, rows[1:])):
            splits = [-236, r.uniform(-110, -40), r.uniform(50, 120), 236] if i % 2 else [-236, r.uniform(-30, 40), 236]
            for a, b in zip(splits, splits[1:]):
                deep = 4.2 + 2.6 * (i % 2) + 0.7 * r.random()
                s.box((a + b) / 2, side * deep, (z0 + z1) / 2, b - a - 1.2, 3, z1 - z0 + 9, roll=side * r.uniform(-0.5, 0.1), size=400, bevel=0.8)
                for u in range(int(a) + 14, int(b) - 6, 29):
                    for z in (z0 + 8, z1 - 6):
                        s.tube(u, side * (deep + 2.3), z, 2.6, 2.6, 6, roll=90, size=8)
    for x in (-237, 237):                               # its border runs in the rails
        s.box(x, 0, 355, 8, 26, 708, size=ALWAYS, bevel=1)
    for z in (6, 704):
        s.box(0, 0, z, 470, 25, 12, size=ALWAYS, bevel=1)
    return s


frame, frame_hull = hall_frame()
add('SM_Hall_Frame', frame, metal, frame_hull)
add('SM_Loft_Shutter', shutter(), paint, Shape().box(0, 0, 355, 480, 22, 710))
add('SM_Shaft_Mouth', Round().sheet(2, 2, lambda u, v: (0, (u - 0.5) * 2060, -30 + 3060 * v), up=(1.0, 0.0, 0.0)), mouth_material('M_Shaft_Mouth', (0.020, 0.028, 0.040), (0.9, 1.2, 1.6)), lods=False)

RESULT = report(meshes)
