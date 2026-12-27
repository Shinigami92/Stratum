"""Meshes and materials that only the water without end uses (place_basin.py). Units are cm. Safe to run again. Run build_kit.py and build_surfaces.py first.

Everything out there is drawn twice, once above the water and once upside down below it, and the water is a dark film that one sees through the less steeply one looks at it. So there are
reflections without a second picture, and they are right for both eyes. All meshes with both halves have their origin at the level of the water.

What the machines, pillars and layers are made of (M_Basin_Far, no light of the engine): `Far_` is in their names, so no lamp looks for a wall there
    SM_Basin_Far_Pillar     from the water to the ceiling, 4040 high, 640 x 520. _Bundle: four slim ones, held together by plates. _Lean: leans by 560 and doesn't reach the ceiling
    SM_Basin_Far_Broken     ends in 2300, and what is left of its upper end hangs from the ceiling. _Stump: a few meters above the water. _New: 1900 and the scaffold for the rest
    SM_Basin_Far_Ceiling    12000 x 12000 with beams, underside of the slab 4040 above the water, middle of the tile at the origin. _Hole: with an opening of about 46 m, light comes from above
    SM_Basin_Far_Sky        the light above that opening
    SM_Basin_Far_Shore      a wall of 6000 along Y, faces +X
    SM_Basin_Far_Tower      where the lamps in the water lead to: 4200 x 3400, up to the ceiling. Its windows are in WINDOWS
    SM_Basin_Far_Ferry      9200 along X, the same at both ends. SM_Basin_Ferry_Lamps: its lamps
The gantry, for StratumBuilder. _M: the same upside down, for the one that works below the water
    SM_Basin_Far_Hull       the barge it stands on. Origin at the mast, the hold at (HOLD, 0)
    SM_Basin_Far_Mast       4000 high
    SM_Basin_Far_Drum       a piece of a pillar, DRUM high, origin in its middle
    SM_Basin_Far_Climber, _Arm      origin like in build_kit_deep.py: the axis of the mast, and the middle of the piece that hangs on it
The water
    SM_Basin_Water          the surface, origin at MIDDLE, faces up. Looks out to 1600 m towards -16 to 104 degrees, and 50 m to the other sides
    SM_Basin_Fall           200 along Y, falls 1700 onto the origin, faces +X. _Twin: its reflection. Custom primitive data: height of the edge in the map, height of its origin at which
                            nothing falls any more, over how many cm it gets less, a number that makes it different
Materials: M_Basin_Far, _Sky, _Water, _Fall
"""
import importlib
import math
import os
import random
import re
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)
import strata
importlib.reload(strata)
from kit_lib import Shape, append_buffers, cross, custom, existing, lib, mel, new_material, report, static_mesh, sub, unit

# place_basin.py uses the same numbers, all in its own coordinates
WATER = -5840.0
HIGH = 4040.0                                                   # from the water to the ceiling
TILE, FIRST = 12000.0, (7300.0, -6190.0)                        # tiles of the ceiling and the corner where they begin
HOLES = ((2, 0), (1, 2), (4, 1), (3, 3), (5, -1))                # tiles with an opening. The first one is above the gantry
FALL, FALL_YAW, FALL_HALF = (11000.0, -2700.0), 240.0, 1150.0   # middle of the falling water, where it faces, half its width
MIDDLE = (10000.0, -5000.0)                                     # of the water
STAGE = (11100.0, -5950.0)                                      # where the warm lamp stands
DRUM, HOLD, REACH = 480.0, 900.0, 1750.0                        # of the gantry
WINDOWS = [(-2130, y, z) for y, z in ((-1200, 900), (-700, 900), (300, 900), (900, 1420), (-1200, 1420), (-200, 1940), (300, 1940), (1300, 1940), (-700, 2460), (900, 2980))]

meshes = {}
ALWAYS = 5000.0                                                 # `size` of parts that stay in every LOD


# --- Materials ----------------------------------------------------------------------------------------------------------

KINDS = unreal.CustomMaterialOutputType
TEXTURES = {'Clouds': 'Noise', 'Ripples': 'Ripples'}


def hlsl_material(name, code, opacity=False, **props):
    """A material without light out of one piece of HLSL. It only gets the inputs that its text names."""
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_instanced_static_meshes=True, **props)

    def through(source, kind, y):
        n = node(kind, -900, y)
        if not mel.connect_material_expressions(source, '', n, ''):
            raise RuntimeError(f'{name}: {kind} was not connected')
        return n, ''

    def texture(which, y):
        path = f'/Game/Stratum/Textures/T_{TEXTURES[which]}'
        found = lib.load_asset(path) if lib.does_asset_exist(path) else None
        if not found:
            raise RuntimeError(f'{path} is missing. Run build_textures.py and build_surfaces.py first.')
        return node(unreal.MaterialExpressionTextureObject, -900, y, texture=found, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''

    makers = {
        'World': lambda y: through(node(unreal.MaterialExpressionWorldPosition, -1200, y), unreal.MaterialExpressionTruncateLWC, y),
        'Place': lambda y: through(node(unreal.MaterialExpressionObjectPositionWS, -1200, y), unreal.MaterialExpressionTruncateLWC, y),
        'Local': lambda y: through(node(unreal.MaterialExpressionLocalPosition, -1200, y), unreal.MaterialExpressionVertexInterpolator, y),
        'Front': lambda y: (node(unreal.MaterialExpressionVertexNormalWS, -900, y), ''),
        'Part': lambda y: (node(unreal.MaterialExpressionVertexColor, -900, y), 'G'),
        'Time': lambda y: (node(unreal.MaterialExpressionTime, -900, y), ''),
        'Instance': lambda y: (node(unreal.MaterialExpressionPerInstanceRandom, -900, y), ''),
        **{key: lambda y, key=key: texture(key, y) for key in TEXTURES}}
    inputs = {key: make(150 * i) for i, (key, make) in enumerate(makers.items()) if re.search(rf'\b{key}\b', code)}
    if re.search(r'\bEdge\b', code):
        data = node(unreal.MaterialExpressionVectorParameter, -900, 1800, parameter_name='Edge', use_custom_primitive_data=True, primitive_data_index=0)
        inputs.update(Edge=(data, ''), Seed=(data, 'A'))
    more = []
    if opacity:
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', 'Opacity')
        output.set_editor_property('output_type', KINDS.CMOT_FLOAT1)
        more.append(output)
    look = custom(node, code, KINDS.CMOT_FLOAT3, more, **inputs)
    for key, target in (('', 'EMISSIVE_COLOR'), *((('Opacity', 'OPACITY'),) if opacity else ())):
        if not mel.connect_material_property(look, key, getattr(unreal.MaterialProperty, f'MP_{target}')):
            raise RuntimeError(f'{name}: {key or "the result"} was not connected to {target}')
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:900])
    return mat


def in_map(x, y, z=0.0):
    return strata.to_map('basin', x, y, z)


def vector(values, digits=1):
    return f'float{len(values)}(' + ', '.join(f'{v:.{digits}f}' for v in values) + ')'


def table(kind, name, rows, digits=1):
    return f'const {kind} {name}[{len(rows)}] = {{ ' + ', '.join(vector(row, digits) for row in rows) + ' };\n'


LEVEL = in_map(0, 0, WATER)[2]
hole_at = [(FIRST[0] + (i + 0.5) * TILE, FIRST[1] + (k + 0.5) * TILE) for i, k in HOLES]
t = math.radians(FALL_YAW)
front = math.cos(t), math.sin(t)
# (place, how far it reaches), color: pale light out of every opening, the falling water, the lamp of the stage
LIGHTS = [((*in_map(x, y, WATER + HIGH - 500), 5600.0), (0.105, 0.155, 0.162)) for x, y in hole_at]
LIGHTS += [((*in_map(FALL[0] + 500 * front[0], FALL[1] + 500 * front[1], WATER + 700), 2300.0), (0.060, 0.082, 0.087)), ((*in_map(*STAGE, WATER + 330), 1700.0), (0.085, 0.050, 0.023))]

# Stone that is far away. What lies below the water is the reflection: it is lit and stained as the point above the water of which it is the picture. Streaks run down, there is a joint every 480,
# a dark wet band at the water and a pale line above it
FAR = f'const float Level = {LEVEL:.1f};\n' + table('float4', 'Lamps', [a for a, _ in LIGHTS]) + table('float3', 'Colors', [b for _, b in LIGHTS], 4) + '''
const float side = World.z < Level ? -1.0 : 1.0;
const float high = abs(World.z - Level);
const float3 P = float3(World.xy, Level + high);
const float3 N = normalize(Front) * float3(1.0, 1.0, side);
const float along = abs(N.x) > abs(N.y) ? World.y : World.x;
const float lying = smoothstep(0.6, 0.8, abs(N.z));
const float n1 = Texture2DSample(Clouds, CloudsSampler, lerp(float2(along / 900.0 + 3.7 * Instance, high / 5200.0), World.xy / 2300.0, lying)).r;
const float n2 = Texture2DSample(Clouds, CloudsSampler, lerp(float2(along / 310.0, high / 420.0 + Instance), World.xy / 610.0, lying)).g;
const float px = max(fwidth(high), 1.0);
const float joint = (1.0 - lying) * saturate(9.0 / px) * saturate(1.5 - abs(frac(high / 480.0 + 0.5) - 0.5) * 480.0 / max(5.0, px));
float stone = lerp(0.55, 1.25, n1) * lerp(0.75, 1.2, n2) * (1.0 - 0.55 * joint);
const float tide = high + 130.0 * (n2 - 0.5);
stone *= lerp(0.30, 1.0, smoothstep(60.0, 230.0, tide)) + 0.5 * (1.0 - lying) * smoothstep(200.0, 235.0, tide) * (1.0 - smoothstep(245.0, 330.0, tide));
float3 light = float3(0.0026, 0.0056, 0.0063) * (0.7 + 0.3 * N.z);
for (int i = 0; i < COUNT; i++)
{
    const float3 v = Lamps[i].xyz - P;
    const float d = dot(v, v);
    light += Colors[i] * saturate(0.12 + 0.88 * dot(N, v) * rsqrt(d)) * exp(-d / (Lamps[i].w * Lamps[i].w));
}
return light * stone * lerp(0.65, 1.35, Part) * lerp(0.75, 1.1, Instance);
'''.replace('COUNT', str(len(LIGHTS)))

# The film between the things and their reflections. How much of a reflection comes through depends on the angle, as with real water, and ripples tilt it: that tears the picture of a lamp into dashes.
# Rings run outwards from the line where the water comes down. Pale spots lie below the openings of the ceiling
a, b = ((FALL[0] - front[1] * s * FALL_HALF, FALL[1] + front[0] * s * FALL_HALF) for s in (-1, 1))
SURFACE = table('float3', 'Spots', [(*in_map(x, y)[:2], 4300.0) for x, y in hole_at]) \
    + f'const float2 A = {vector(in_map(*a)[:2])}, B = {vector(in_map(*b)[:2])};\n' + '''
const float3 Cam = Parameters.WorldPosition_CamRelative;
const float dist = length(Cam);
const float3 V = Parameters.CameraVector;
const float2 wx = ddx(Cam.xy), wy = ddy(Cam.xy);
const float2 turned = float2(0.8 * World.x - 0.6 * World.y, 0.6 * World.x + 0.8 * World.y);
float2 slope = 0.6 * (Texture2DSampleGrad(Ripples, RipplesSampler, World.xy / 430.0 + float2(0.0034, 0.0019) * Time, wx / 430.0, wy / 430.0).rg - 0.5)
             + 0.9 * (Texture2DSampleGrad(Ripples, RipplesSampler, turned / 1100.0 - float2(0.0011, 0.0021) * Time, wx / 1100.0, wy / 1100.0).rg - 0.5)
             + 0.8 * (Texture2DSampleGrad(Ripples, RipplesSampler, turned.yx / 3700.0 + float2(0.0007, 0.0009) * Time, wx / 3700.0, wy / 3700.0).rg - 0.5);
const float2 run = B - A;
const float2 off = World.xy - A - run * saturate(dot(World.xy - A, run) / dot(run, run));
const float d = max(length(off), 1.0);
const float n = Texture2DSampleGrad(Clouds, CloudsSampler, World.xy / 760.0 + float2(0.004, 0.003) * Time, wx / 760.0, wy / 760.0).r;
const float wave = d / 62.0 - 2.7 * Time + 2.4 * n;
const float rings = sin(wave) * exp(-d / 1300.0) * saturate(d / 200.0) * saturate(1.4 - 0.7 * fwidth(d / 62.0));
slope = 0.16 * slope + 0.17 * rings * off / d;
const float into = saturate(V.z + dot(slope, V.xy));
const float mirror = 0.02 + 0.93 * pow(1.0 - into, 5.0);
const float m = Texture2DSampleGrad(Clouds, CloudsSampler, World.xy / 190.0 - float2(0.05, 0.03) * Time, wx / 190.0, wy / 190.0).g;
const float foam = saturate(1.1 * exp(-d / 260.0) * smoothstep(0.35, 0.75, 0.5 * n + 0.5 * m) + 0.10 * exp(-d / 800.0) * smoothstep(0.55, 0.75, m));
float3 body = float3(0.0008, 0.0022, 0.0025);
for (int i = 0; i < COUNT; i++)
{
    const float2 q = World.xy - Spots[i].xy;
    body += float3(0.012, 0.022, 0.023) * exp(-dot(q, q) / (Spots[i].z * Spots[i].z)) * (0.6 + 0.8 * n);
}
Opacity = max(1.0 - mirror, foam);
return lerp(body, float3(0.105, 0.135, 0.140), foam);
'''.replace('COUNT', str(len(HOLES)))

# Like M_Cistern_Fall of build_kit_cistern.py: every point of the pattern keeps the moment at which it left the edge, so it falls as fast as water does. Finer and denser, because this one is
# as wide as a house, and the same upside down for its reflection
FALLING = '''
const float dist = length(Parameters.WorldPosition_CamRelative);
const float foot = World.z - Local.z, high = abs(Local.z);
const float flow = saturate((foot - Edge.y) / Edge.z);
const float3 F = normalize(Front);
const float across = dot(World.xy - Place.xy, float2(-F.y, F.x));
const float2 side = float2(ddx(across), ddy(across)), sink = float2(ddx(high), ddy(high));
const float below = max(Edge.x - foot - high, 0.0);
const float since = sqrt(below / 490.0), change = 1.0 / (980.0 * max(since, 0.08));
const float2 down = sink * change;
const float left = Time - since, t = saturate(below / 1500.0);
const float n1 = Texture2DSampleGrad(Clouds, CloudsSampler, float2(across / 640.0 + Seed, 0.13 * left), float2(side.x / 640.0, 0.13 * down.x), float2(side.y / 640.0, 0.13 * down.y)).r;
const float n2 = Texture2DSampleGrad(Clouds, CloudsSampler, float2(across / 95.0 + 3.1 * Seed + 0.4 * n1, 0.28 * left), float2(side.x / 95.0, 0.28 * down.x), float2(side.y / 95.0, 0.28 * down.y)).g;
const float n3 = Texture2DSampleGrad(Clouds, CloudsSampler, float2(across / 58.0 + Seed, 1.7 * left), float2(side.x / 58.0, 1.7 * down.x), float2(side.y / 58.0, 1.7 * down.y)).r;
const float rim = smoothstep(0.0, 0.55, 1.0 - abs(Local.y) / 100.0 + 0.5 * (n1 - 0.5));
const float threads = smoothstep(0.30, 0.66, 0.45 * n1 + 0.55 * n2 + 0.22 * (1.0 - t));
const float torn = lerp(1.0, 0.45 + 1.1 * smoothstep(0.35, 0.70, n3), smoothstep(0.1, 0.7, t));
const float veil = threads * torn + 0.16 * t + 0.10;
const float dense = veil * rim * flow * saturate((below - 45.0 * n2) / 40.0) * saturate((dist - 100.0) / 300.0);        // it does not leave the edge everywhere at once
// Where it leaves the edge it is still whole and dark, on the way down it breaks up and gets white. Between the white strands darker ones, or it is a sheet of paper
const float white = lerp(0.34, 1.0, smoothstep(0.03, 0.42, t)) * lerp(0.40, 1.12, smoothstep(0.36, 0.64, 0.55 * n2 + 0.45 * n1));
Opacity = min(0.94 * dense, 0.94);             // it covers what is behind it. While it only added light, the lit openings far behind showed through as rectangles
return float3(0.088, 0.112, 0.118) * white * dense * (1.0 + 0.9 * exp(-high / 130.0)) * exp(-dist / 16000.0);
'''

BEFORE = unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF         # the only pass of translucent things with MSAA
stone = hlsl_material('M_Basin_Far', FAR)
sky = hlsl_material('M_Basin_Sky', 'return float3(0.34, 0.47, 0.48) * lerp(0.75, 1.0, Instance);\n')
water = hlsl_material('M_Basin_Water', SURFACE, opacity=True, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_pass=BEFORE)
veil = hlsl_material('M_Basin_Fall', FALLING, opacity=True, blend_mode=unreal.BlendMode.BLEND_ALPHA_COMPOSITE, translucency_pass=BEFORE, use_translucency_vertex_fog=False, two_sided=True)
warm = existing('M_Light_Warm')


# --- Shapes with a reflection ----------------------------------------------------------------------------------------------

class Both(Shape):
    """Every part also stands below the water, upside down. What reaches the water becomes one part. `sides`: (1,), (-1,) or both."""

    def __init__(self, sides=(1, -1)):
        super().__init__(relief=True)           # only for the random value per part
        self.sides = sides

    def part(self, x, y, z0, z1, sx, sy, yaw=0.0, pitch=0.0, roll=0.0, size=None):
        """A box by its lower and upper end."""
        if len(self.sides) > 1 and z0 <= 0 and not pitch and not roll:
            return self.box(x, y, 0, sx, sy, 2 * z1, yaw=yaw, size=size)
        for s in self.sides:
            self.box(x, y, s * (z0 + z1) / 2, sx, sy, z1 - z0, pitch=s * pitch, yaw=yaw, roll=s * roll, size=size)
        return self

    def bar(self, a, b, wide, size=None):
        """A straight one between two points."""
        flat = math.dist(a[:2], b[:2])
        for s in self.sides:
            self.box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, s * (a[2] + b[2]) / 2, math.dist(a, b), wide, wide, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])),
                     pitch=s * math.degrees(math.atan2(b[2] - a[2], flat)), size=size)
        return self

    def shaft(self, low, high, size=ALWAYS):
        """What lies between two outlines of as many points, from below to above, with flat sides. Both may be ragged: then the end gets a point in its middle."""
        def build(m, error):
            for s in self.sides:
                n = len(low)
                vertices, normals, triangles = [], [], []

                def face(points, out):
                    normal = unit(cross(sub(points[1], points[0]), sub(points[2], points[0])))
                    if sum(normal[k] * out[k] for k in range(3)) < 0:
                        points, normal = points[::-1], tuple(-v for v in normal)
                    first = len(vertices)
                    vertices.extend((p[0], p[1], s * p[2]) for p in points)
                    normals.extend([(normal[0], normal[1], s * normal[2])] * len(points))
                    triangles.extend((first, first + i, first + i + 1) if s > 0 else (first, first + i + 1, first + i) for i in range(1, len(points) - 1))

                middle = [sum(q[k] for q in (*low, *high)) / (2 * n) for k in range(3)]
                for i in range(n):
                    k = (i + 1) % n
                    quad = [low[i], low[k], high[k], high[i]]
                    c = [sum(q[j] for q in quad) / 4 - middle[j] for j in range(2)]
                    for three in ((quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])):
                        face(list(three), (*c, 0.0))
                for ring, up in ((low, -1.0), (high, 1.0)):
                    if max(q[2] for q in ring) < 1:
                        continue            # it stands in its own reflection
                    c = tuple(sum(q[k] for q in ring) / n for k in range(3))
                    for i in range(n):
                        face([ring[i], ring[(i + 1) % n], c], (0.0, 0.0, up))
                append_buffers(m, vertices, normals, triangles)

        self.parts.append((size, build))
        return self


def outline(sx, sy, cut, z, dx=0.0, dy=0.0, rough=None, r=None, more=0):
    """A rectangle with cut corners. `rough`: its points lie up to that much lower. `more`: points on every long side."""
    x, y = sx / 2, sy / 2
    corners = [(x, -y + cut), (x, y - cut), (x - cut, y), (-x + cut, y), (-x, y - cut), (-x, -y + cut), (-x + cut, -y), (x - cut, -y)]
    points = []
    for i, p in enumerate(corners):
        points.append(p)
        if i % 2 == 0:
            q = corners[i + 1]
            points += [(p[0] + (q[0] - p[0]) * (j + 1) / (more + 1), p[1] + (q[1] - p[1]) * (j + 1) / (more + 1)) for j in range(more)]
    return [(px + dx, py + dy, z - (r.uniform(0, rough) if rough else 0.0)) for px, py in points]


def whole(s, sx, sy, r, top=HIGH):
    """Foot, shaft, bands and the wide end that carries the ceiling."""
    s.part(0, 0, -1, 170, sx + 190, sy + 190)
    s.shaft(outline(sx, sy, 90, 0), outline(sx - 60, sy - 60, 80, top - 260))
    for z in (r.uniform(700, 1100), r.uniform(1700, 2200), r.uniform(2700, 3100)):
        s.part(0, 0, z, z + r.uniform(50, 110), sx + 24, sy + 24)
    s.part(0, 0, top - 300, top - 150, sx + 170, sy + 170)
    s.part(0, 0, top - 152, top + 30, sx + 440, sy + 440)
    return s


def pillar(seed=1):
    r = random.Random(seed)
    s = whole(Both(), 640, 520, r)
    for y in (-120, 60):
        s.part(330, y, -1, HIGH, 46, 46)                                            # pipes that run up
    s.part(-60, 285, 300, 2600, 220, 70)
    for z in (1500, 2350):
        s.part(-60, 330, z, z + 14, 420, 190)                                       # platforms for nobody
    return s


def bundle(seed=2):
    r = random.Random(seed)
    s = Both()
    for x, y, a in ((-210, -190, 250), (220, -170, 230), (190, 210, 260), (-230, 200, 210)):
        s.part(x, y, -1, HIGH + 20, a, a * r.uniform(0.85, 1.1))
    s.part(0, 0, -1, 130, 860, 830)
    for z in (520, 1180, 1960, 2540, 3300):
        s.part(r.uniform(-20, 20), r.uniform(-20, 20), z, z + r.uniform(50, 140), 800 * r.uniform(0.9, 1.1), 760 * r.uniform(0.9, 1.1))
    s.part(0, 0, HIGH - 190, HIGH + 30, 1150, 1080)
    s.bar((-210, -330, 1240), (220, -330, 1930), 46).bar((-350, 200, 2620), (-350, -190, 3260), 46)
    return s


def rods(s, r, sx, sy, z, dx=0.0, n=9):
    """Steel that sticks out of a broken end."""
    for _ in range(n):
        x, y = dx + r.uniform(-0.42, 0.42) * sx, r.uniform(-0.42, 0.42) * sy
        s.bar((x, y, z - 260), (x + r.uniform(-120, 120), y + r.uniform(-120, 120), z + r.uniform(90, 330)), 9, size=60)


def broken(seed=3):
    r = random.Random(seed)
    s = Both()
    s.part(0, 0, -1, 160, 850, 720)
    s.shaft(outline(660, 530, 90, 0, more=2), outline(620, 490, 84, 2420, 30, 10, 900, r, 2))
    s.part(0, 0, 820, 900, 690, 560)
    rods(s, r, 620, 490, 2100, 30)
    # Its other end
    low = outline(560, 440, 70, 3650, rough=700, r=r, more=1)
    s.shaft(low, outline(640, 520, 80, HIGH - 200, more=1))
    s.part(0, 0, HIGH - 202, HIGH + 30, 1060, 940)
    for _ in range(5):
        x, y = r.uniform(-200, 200), r.uniform(-160, 160)
        s.bar((x, y, 3300), (x + r.uniform(-60, 60), y + r.uniform(-60, 60), 2700 + r.uniform(0, 300)), 9, size=60)
    # What fell down lies beside it
    s.shaft(outline(420, 300, 60, 0, 640, 260), outline(300, 200, 40, 210, 700, 240, 120, r))
    return s


def lean(seed=4):
    r = random.Random(seed)
    s = Both()
    s.shaft(outline(840, 700, 60, 0), outline(790, 660, 60, 120, 18, 6))
    for z0, z1 in ((0, 1300), (1300, 2500), (2500, 3540)):
        k0, k1 = z0 / 3540 * 560, z1 / 3540 * 560
        s.shaft(outline(620, 520, 80, z0, k0), outline(620, 520, 80, z1, k1, rough=170 if z1 > 3000 else None, r=r))
        if z0:
            s.part(k0, 0, z0 - 40, z0 + 50, 656, 556)
    rods(s, r, 560, 460, 3440, 550, 7)
    s.part(-640, 90, HIGH - 170, HIGH + 30, 900, 860)                               # where it once held the ceiling, or what it was made for
    return s


def stump(seed=5):
    r = random.Random(seed)
    s = Both()
    s.shaft(outline(640, 520, 90, 0, more=2), outline(620, 500, 84, 470, 0, 0, 380, r, 2))
    rods(s, r, 600, 480, 330, n=12)
    s.shaft(outline(560, 260, 50, 0, -780, 240), outline(470, 200, 40, 160, -760, 250, 90, r))
    return s


def new(seed=6):
    r = random.Random(seed)
    s = Both()
    s.part(0, 0, -1, 170, 830, 710)
    s.shaft(outline(640, 520, 90, 0), outline(640, 520, 90, 1880))
    s.part(0, 0, 1400, 1440, 690, 570)
    for x in (-300, 300):
        for y in (-240, 240):
            s.bar((x * 0.85, y * 0.85, 1700), (x * 0.85, y * 0.85, 2450 + r.uniform(-90, 90)), 12, size=60)
    # The scaffold around it goes further up than it does
    for x in (-480, 480):
        for y in (-400, 400):
            s.part(x, y, -1, 2960, 34, 34, size=70)
    for i, z in enumerate((420, 960, 1500, 2040, 2580, 2940)):
        for y in (-400, 400):
            s.part(0, y, z, z + 24, 1000, 24, size=60)
        for x in (-480, 480):
            s.part(x, 0, z, z + 24, 24, 820, size=60)
        if i % 2:
            s.part(-440, 0, z + 24, z + 32, 130, 860, size=90)
        s.bar((-480, -400, z), (480, -400, z + 520 if i < 5 else z - 400), 16, size=50)
    return s


def tile(hole=False, seed=7):
    """Beams below a slab. They are cut where the opening is, each at another length."""
    r = random.Random(seed)
    s = Both()
    half, reach = TILE / 2, 2300
    if hole:
        for x0, x1, y0, y1 in ((-half, -reach, -half, half), (reach + 150, half, -half, half), (-reach, reach + 150, reach - 100, half), (-reach, reach + 150, -half, -reach - 200)):
            s.part((x0 + x1) / 2, (y0 + y1) / 2, HIGH, HIGH + 240, x1 - x0 + 4, y1 - y0 + 4)
        for x, y, sx, sy, a in ((-1900, 1900, 1500, 1000, 38), (2000, -2100, 1600, 900, 41), (2100, 1900, 1300, 900, -36), (-2050, -2250, 1200, 700, -44)):
            s.part(x, y, HIGH + 20, HIGH + 200, sx, sy, yaw=a)                      # not a square
        for x, y, sx, sy in ((-reach - 260, 0, 200, 5400), (reach + 410, 0, 200, 5400), (0, reach + 160, 4700, 200), (0, -reach - 460, 4700, 200)):
            s.part(x, y, HIGH + 238, HIGH + 1500, sx, sy)                           # the shaft above it
    else:
        for x in (-1, 0, 1):
            for y in (-1, 0, 1):
                s.part(x * TILE / 3, y * TILE / 3, HIGH, HIGH + 240, TILE / 3 + 8, TILE / 3 + 8)
    for i in range(6):
        u = -half + TILE * (i + 0.5) / 6
        for turned in (0, 1):
            wide, deep = (110, 150) if turned else (150, 210)
            spans = [(-half + j * TILE / 3, -half + (j + 1) * TILE / 3) for j in range(3)]            # pieces, because the mist is worked out per vertex
            if hole and abs(u) < reach + 250:
                spans = [(-half, -r.uniform(1500, 2500)), (r.uniform(1400, 2600), half)]
            for v0, v1 in spans:
                x, y, sx, sy = (u, (v0 + v1) / 2, wide, v1 - v0) if turned else ((v0 + v1) / 2, u, v1 - v0, wide)
                s.part(x, y, HIGH - deep, HIGH + 5, sx, sy)
    if hole:
        for _ in range(16):
            a = r.uniform(0, math.tau)
            x, y = 2250 * math.cos(a), 2250 * math.sin(a)
            s.bar((x, y, HIGH + 60), (x * 0.86, y * 0.86, HIGH - r.uniform(200, 900)), 12, size=60)
        s.part(1500, 1750, HIGH - 700, HIGH - 480, 900, 700, yaw=24, pitch=52)      # a piece of it that still hangs there
        s.bar((1700, 1950, HIGH + 40), (1600, 1800, HIGH - 480), 16, size=60)
    return s


def shore(seed=8):
    r = random.Random(seed)
    s = Both()
    s.part(-60, 0, -1, HIGH + 40, 120, 6008)
    for i in range(5):
        y = -2400 + 1200 * i
        s.part(45, y, -1, HIGH + 20, 110, 170)
        s.part(75, y, -1, r.uniform(600, 1500), 170, 210)
    for z in (430, 1500, 2700):
        s.part(20, r.uniform(-200, 200), z, z + 90, 60, 5600)
    for _ in range(9):
        w, h, z = r.uniform(240, 700), r.uniform(160, 700), r.uniform(500, 3100)
        s.part(20, r.uniform(-2700, 2700), z, z + h, r.uniform(60, 200), w)
    s.part(60, 1500, 90, 3300, 90, 90).part(60, 1630, 90, 2500, 60, 60)
    return s


def tower(seed=9):
    r = random.Random(seed)
    s = Both()
    s.part(200, 0, -1, HIGH + 40, 3700, 2900)
    s.part(-300, 100, -1, 2300, 3640, 3300)
    s.part(500, -900, -1, 1300, 4400, 2400)
    for z in (560, 1080, 1600, 2120, 2640, 3160):
        s.part(-160, 60, z - 40, z, 3980 if z < 2300 else 3860, 3500 if z < 2300 else 3060)
    for _ in range(14):
        w, h, z = r.uniform(260, 900), r.uniform(200, 800), r.uniform(100, 3300)
        s.part(r.choice((-2000, 2000)) + r.uniform(-60, 60), r.uniform(-1400, 1400), z, z + h, r.uniform(200, 600), w)
    s.part(-2500, -300, -1, 90, 1300, 900)                                          # where a boat ends
    s.part(-2300, 700, 90, 3500, 60, 60)
    return s


def ferry():
    s = Both()
    s.part(0, 0, -1, 380, 6900, 1500)
    for e in (-1, 1):
        s.shaft([(e * x, y, z) for x, y, z in ((3440, -750, 0), (4300, -330, 0), (4300, 330, 0), (3440, 750, 0))],
                [(e * x, y, z) for x, y, z in ((3440, -750, 380), (4600, -420, 430), (4600, 420, 430), (3440, 750, 380))])
        s.part(e * 2550, 0, 370, 620, 900, 1100).part(e * 2650, 0, 620, 880, 420, 700)
        s.part(e * 2650, 0, 880, 1750, 60, 60, size=80)
        s.bar((e * 2650, 0, 1650), (e * 700, 0, 900), 14, size=40)
        s.bar((e * 2650, 0, 1650), (e * 4450, 0, 440), 14, size=40)
    for i in range(5):                                                              # what it carries: pieces for pillars
        s.part(-1500 + 750 * i, -260 if i % 2 else 220, 370, 850 - 40 * (i % 3), 620, 500, yaw=4 * (i % 3) - 4)
    s.part(-400, 100, 860, 1290, 620, 500, yaw=7)
    for y in (-745, 745):
        s.part(0, y, 375, 470, 6700, 24)
    return s


def ferry_lamps():
    """Three where somebody could stand, each with a long reflection."""
    s = Shape()
    for x, y, z, tall in ((-2650, 0, 1500, 90), (2650, 0, 1500, 90), (-2440, 380, 760, 60), (-4350, 0, 560, 60)):
        s.box(x, y, z, 34, 60, tall, size=ALWAYS)
        s.box(x, y, -z * 1.08, 24, 46, 6 * tall, size=ALWAYS)
    return s


def hull():
    """Walls around a hold: what the arm lifts comes out of it. Lower towards the pillar, or the arm could not swing over it."""
    s = Both()
    long, wide, top = 3300, 1900, 560
    x0 = -700
    s.part(x0 + 130, 0, -1, top - 60, 1000, wide)                                   # below the mast
    s.part(HOLD + 1230, 0, -1, top, 1000, wide)
    for y in (-1, 1):
        s.part((x0 + HOLD + 1500) / 2, y * (wide / 2 - 130), -1, top - 20, long - 500, 260)
    for x, y, sx, sy, h in ((HOLD + 1400, 300, 460, 520, 300), (HOLD + 1450, 200, 260, 260, 560), (HOLD + 1200, -520, 700, 420, 180), (-500, -620, 300, 300, 240)):
        s.part(x, y, top - 70, top + h, sx, sy)
    s.part(HOLD + 1450, 200, top + 550, top + 1250, 40, 40, size=70)
    return s


def mast():
    s = Both()
    for x in (-110, 110):
        for y in (-110, 110):
            s.part(x, y, -1, 3960, 42, 42, size=90)
    for i in range(13):
        z = 150 + 300 * i
        for y in (-110, 110):
            s.part(0, y, z, z + 22, 230, 20, size=40)
            s.bar((-110 if i % 2 else 110, y, z), (110 if i % 2 else -110, y, z + 300), 18, size=40)
        for x in (-110, 110):
            s.part(x, 0, z, z + 22, 20, 230, size=40)
    s.part(0, 0, 3900, 3990, 330, 330)
    return s


def drum():
    s = Shape(relief=True)
    s.box(0, 0, 0, 640, 520, DRUM + 2, size=ALWAYS)
    for z in (-150, 160):
        s.box(0, 0, z, 672, 552, 60)
    s.box(330, 40, 0, 40, 130, 300)
    return s


ABOVE = DRUM / 2 + 210                                          # of the arm above the middle of the piece that it holds


def climber(side):
    s = Both((side,))
    s.part(0, 0, ABOVE - 190, ABOVE + 190, 380, 380)
    s.part(-330, 60, ABOVE - 60, ABOVE + 300, 330, 300)
    return s


def arm(side):
    s = Both((side,))
    s.part(-REACH / 2 - 250, 0, ABOVE - 40, ABOVE + 60, REACH + 900, 130)
    s.part(-REACH - 560, 0, ABOVE - 130, ABOVE + 90, 420, 330)                      # its counterweight
    s.bar((-REACH, 0, ABOVE + 330), (60, 0, ABOVE + 60), 26, size=60).bar((-REACH, 0, ABOVE + 330), (-REACH - 600, 0, ABOVE + 60), 26, size=60)
    s.part(-REACH, 0, ABOVE + 40, ABOVE + 350, 60, 60)
    s.part(0, 0, DRUM / 2 + 40, DRUM / 2 + 90, 560, 60)
    s.part(0, 0, DRUM / 2 + 80, ABOVE - 30, 26, 26, size=60)
    for x in (-250, 250):
        s.part(x, 0, DRUM / 2 - 4, DRUM / 2 + 60, 40, 420)
    return s


def surface():
    """Many rings, because in Forward the mist is worked out per vertex."""
    s = Shape()

    def sector(a0, a1, far, columns, rows, bend):
        def point(u, v):
            a, reach = math.radians(a0 + (a1 - a0) * u), far * (math.exp(bend * v) - 1) / (math.exp(bend) - 1)
            return reach * math.cos(a), reach * math.sin(a), 0.0
        s.sheet(columns, rows, point)
    sector(-16, 104, 160000.0, 36, 52, 6.0)
    sector(104, 344, 5200.0, 36, 9, 1.5)
    return s


def curtain(side):
    """A sheet that comes from 150 behind its foot, because the water has some speed when it leaves the edge."""
    def build(m, error):
        rows, columns, vertices, normals, triangles = 14, 6, [], [], []
        for i in range(rows + 1):
            below = 1700 * (1 - i / rows)
            for k in range(columns + 1):
                vertices.append((-150 + 150 * math.sqrt(below / 1700), -100 + 200 * k / columns, side * (1700 - below)))
                normals.append((1.0, 0.0, 0.0))
                if i and k:
                    d = i * (columns + 1) + k
                    a, b, c = d - columns - 2, d - columns - 1, d - 1
                    triangles += [(a, b, d), (a, d, c)]
        append_buffers(m, vertices, normals, triangles)
    s = Shape()
    s.parts.append((ALWAYS, build))
    return s


def add(name, shape, mat=None, **more):
    meshes[name] = static_mesh(name, shape, mat or stone, **more)


for name, shape in (('Pillar', pillar()), ('Bundle', bundle()), ('Broken', broken()), ('Lean', lean()), ('Stump', stump()), ('New', new()), ('Ceiling', tile()), ('Ceiling_Hole', tile(True)),
                    ('Shore', shore()), ('Tower', tower()), ('Mast', mast()), ('Hull', hull())):
    add(f'SM_Basin_Far_{name}', shape)
add('SM_Basin_Far_Sky', Both().part(0, 0, HIGH + 1480, HIGH + 1500, 5000, 5000), sky, lods=False)
for name, shape in (('Ferry', ferry()), ('Drum', drum()), ('Climber', climber(1)), ('Climber_M', climber(-1)), ('Arm', arm(1)), ('Arm_M', arm(-1))):      # each of them is one mesh in the game
    add(f'SM_Basin_Far_{name}', shape, lod_scale=1.6)
add('SM_Basin_Ferry_Lamps', ferry_lamps(), warm, lods=False)
add('SM_Basin_Water', surface(), water, lods=False)
add('SM_Basin_Fall', curtain(1), veil, lods=False)
add('SM_Basin_Fall_Twin', curtain(-1), veil, lods=False)

RESULT = report(meshes)
