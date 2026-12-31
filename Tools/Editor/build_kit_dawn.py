"""Builds the meshes of the first horizon in /Game/Stratum/Greybox: roofs, towers and the shaft from outside, and a few things to stand beside. Units are cm.
Safe to run again. Needs build_textures.py, build_kit.py, build_kit_things.py and build_kit_far.py. place_dawn.py and place_mist.py place them, `stacks` and `chain` may.

Sizes one can read are the point of all this: the house on the roof (5 x 4 x 3 m), its window, a railing and a lamp stand next to the player, and the very same ones
stand on every roof as far as one can see. Nothing here is ever scaled for that reason, except the shaft.

- Near ones (roofs, fronts, the house) are lit concrete and get the skin of their place. Their lamps are a mesh of their own.
- Far ones (towers, the isle, the shaft, the next layer above) are unlit, see far_material(). The mist of the engine covers all of them, worked out per vertex. That is why tall things are
  stacked from pieces of 10 to 30 m and not made of one long box.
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
import strata
importlib.reload(kit_lib)   # an open editor would keep the old version
from kit_lib import QUERIES, Shape, append_buffers, custom, existing, lib, material, mel, new_material, report, static_mesh
import round_lib
importlib.reload(round_lib)
from round_lib import Round
import far_city
importlib.reload(far_city)

# Where the light of the horizon comes from, in the map (0 is +X of the map, 90 is +Y). The moods of the places set their sun the same way: sun_yaw = GLOW_YAW + 180
GLOW_YAW = -166.0
GLOW_PITCH = 8.0

HOUSE = (500.0, 400.0, 310.0)           # along X and Y, height with its roof. The door is on +X, the window looks along -Y
ROOF_A, ROOF_B = (9000.0, 6000.0), (7000.0, 7000.0)
DEEP = 7000.0                           # so far the roofs reach down into the mist
FACE = (3000.0, 9600.0)                 # a piece of a front: along Y, and down from the origin
BELOW = 8000.0                          # so much further down they go on without any detail, until the mist has swallowed them. Else one sees where they end, from the lower roofs and from the ropeway
MAST = 1800.0
SHAFT_LAMP = (0.0, 20800.0, 30000.0)    # the one cold light beside the shaft, seen from the middle of its foot
SPYGLASS = 141.0                        # height of its middle
UNDER = 150000.0                        # so high above the roofs hangs the next layer. There is no sky anywhere, see docs/spoilers/WORLD.md
HOLE = (262500.0, -324700.0, 62000.0, 66000.0)          # where light comes through it, seen from the middle of the mesh, and half its size along X and Y. Not in front of the light
BRIGHT = (HOLE, (-155000.0, -232000.0, 33000.0, 25000.0), (128000.0, 335000.0, 36000.0, 27000.0))           # all such places. Only a paler part of the layer, nothing with an edge
DROP = 95000.0                          # length of the pieces of the town that hangs from it. Their upper half is only there to reach into the haze
HANGING = 118000.0                      # length of the tower that hangs from it
KITE = 640.0                            # so far above its middle the line of the kite ends

# --- Material ----------------------------------------------------------------

FAR_DARK = (0.0012, 0.0015, 0.0020)     # own color without any light
FAR_SKY = (0.0085, 0.0105, 0.0125)      # what a flat top gets from above
FAR_GLOW = (0.050, 0.046, 0.040)        # sides that are turned to the light of the horizon
UNDER_DARK, UNDER_GLOW = (0.0170, 0.0215, 0.0265), (0.028, 0.029, 0.029)        # the layer above: pale and soft, the air below it is full of light
WARM_LAMP, COLD_LAMP = (13.0, 7.4, 3.2), (9.0, 11.0, 13.0)

# Vertex color of far meshes: green is random for every part. Blue 1 is a lamp, then green 1 makes it cold and alpha is its brightness (as a root). Red, green and blue
# are stored as sRGB, only 0 and 1 are sure to arrive as they were. Alpha is stored as it is.
# Red 1 is an opening one can't look into.
# `Shade` is custom data of the actor, 0 if nobody set it.
FAR_CODE = '''
if (Paint.b > 0.9) return lerp(Warm, Cold, step(0.5, Paint.g)) * Power * Power;
float3 n = normalize(Normal);
FIELDS
float shade = field * lerp(0.6, 1.4, Paint.g * Paint.g) * (Shade > 0.0 ? Shade : 1.0) * (Paint.r > 0.9 ? 0.3 : 1.0);
return (Dark + Sky * (0.5 + 0.5 * n.z) + Glow * saturate(dot(n, Light))) * shade;
'''


def far_material(name, dark=FAR_DARK, sky=FAR_SKY, glow=FAR_GLOW):
    """Unlit, about 25 instructions. The light of the horizon is worked out right here, one direction is all there is."""
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_instanced_static_meshes=True)

    def constant(value, y):
        return node(unreal.MaterialExpressionConstant3Vector, -900, y, constant=unreal.LinearColor(*value, 1)), ''

    a, b = math.radians(GLOW_YAW), math.radians(GLOW_PITCH)
    light = (math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))
    paint = node(unreal.MaterialExpressionVertexColor, -900, 300)
    shade = node(unreal.MaterialExpressionScalarParameter, -900, 450, parameter_name='Shade', default_value=0.0, use_custom_primitive_data=True, primitive_data_index=0)
    position = node(unreal.MaterialExpressionTruncateLWC, -900, 100)
    mel.connect_material_expressions(node(unreal.MaterialExpressionWorldPosition, -1100, 100), '', position, '')
    color = custom(node, FAR_CODE.replace('FIELDS', kit_lib.COURSES), unreal.CustomMaterialOutputType.CMOT_FLOAT3, Pos=(position, ''),
                   Normal=(node(unreal.MaterialExpressionVertexNormalWS, -900, 200), ''), Paint=(paint, ''), Power=(paint, 'A'), Shade=(shade, ''),
                   Dark=constant(dark, 550), Sky=constant(sky, 650), Glow=constant(glow, 750), Light=constant(light, 850),
                   Warm=constant(WARM_LAMP, 950), Cold=constant(COLD_LAMP, 1050))
    if not mel.connect_material_property(color, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f'{name}: color was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


def pale_material(name, color):
    """The mist behind a slit, seen from inside: one flat color."""
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_instanced_static_meshes=True)
    mel.connect_material_property(node(unreal.MaterialExpressionConstant3Vector, -400, 0, constant=unreal.LinearColor(*color, 1)), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


# The cloth of the kite in the well, seen from below against the light: threads, slubs in them, four sewn pieces with a double seam, a hem, stains. What is behind it shines through, less
# where the cloth is double. `Pos` is its own place, see kite_cloth()
KITE_CODE = '''
const float2 q = Pos.yz;
const bool tail = q.y < -68.0;
const float side = q.x > 0.0 ? 1.0 : -1.0;
const bool above = q.y > 14.0;
// Distances in cm: to the seams on the sticks, and to the hem
const float seam = tail ? 10.0 : min(abs(q.x), abs(q.y - 14.0));
const float hem = tail ? 10.0 : above ? 37.1 * (1.0 - abs(q.x) / 53.0 - (q.y - 14.0) / 52.0) : 44.2 * (1.0 - abs(q.x) / 53.0 - (14.0 - q.y) / 80.0);
const float3 pale = float3(0.40, 0.355, 0.27), red = float3(0.27, 0.060, 0.034), blue = float3(0.075, 0.125, 0.155);
float3 color = tail ? (frac(q.y / 29.0) > 0.45 ? red : pale) : (above == (side > 0.0) ? red : pale);
// A patch somebody has put over a hole
const float2 patched = abs(float2(dot(q - float2(-17.0, -9.0), float2(0.96, 0.28)), dot(q - float2(-17.0, -9.0), float2(-0.28, 0.96)))) - float2(7.5, 6.0);
const float patchEdge = max(patched.x, patched.y);
if (!tail && patchEdge < 0.0) color = blue;
// Threads: over and under each other, thicker and thinner ones
const float2 slub = float2(Texture2DSample(Clouds, CloudsSampler, float2(q.x / 5.1, q.y / 170.0)).r, Texture2DSample(Clouds, CloudsSampler, float2(q.y / 4.3 + 0.4, q.x / 150.0)).g);
const float2 thread = q / 0.34;
const float2 middle = 2.0 * frac(thread) - 1.0;
const float bend = frac(0.5 * (floor(thread.x) + floor(thread.y))) > 0.25 ? middle.y : middle.x;
const float2 pixel = fwidth(thread);
const float weave = lerp(0.84, lerp(1.12, 0.45, bend * bend), saturate(1.6 - 2.0 * max(pixel.x, pixel.y)));
const float lines = 1.0 + 1.1 * (slub.x - 0.5) + 1.1 * (slub.y - 0.5);
// Faded by the light where it bulges, dirty along its edges
const float3 cloud = Texture2DSample(Clouds, CloudsSampler, q / 83.0 + 0.3).rgb;
const float dirt = saturate(1.5 * (cloud.r - 0.38) + 0.55 * exp(-max(hem, 0.0) / 7.0));
color = lerp(color, dot(color, 0.33) * float3(1.05, 0.95, 0.80), 0.30 * cloud.g);
color *= weave * lines * lerp(1.0, 0.45, dirt);
// Double cloth and stitches
const float isDouble = saturate(max(max(1.0 - smoothstep(1.7, 2.0, seam), 1.0 - smoothstep(2.4, 2.7, hem)), patchEdge < 0.0 ? 1.0 : 0.0));
const float along = seam < hem ? (abs(q.x) < abs(q.y - 14.0) ? q.y : q.x) : q.x + q.y;
const float stitch = step(0.4, frac(along / 1.3)) * (1.0 - smoothstep(0.10, 0.22, min(abs(seam - 1.5), abs(min(hem - 2.0, 9.0)))));
color *= 1.0 - 0.5 * stitch;
Through = color * lerp(1.0, 0.38, isDouble) * float3(1.0, 0.93, 0.80);
return color;
'''


def kite_material(name):
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, two_sided=False, used_with_instanced_static_meshes=True)
    local = node(unreal.MaterialExpressionVertexInterpolator, -900, 0)
    clouds = lib.load_asset('/Game/Stratum/Textures/T_Noise')
    out = unreal.CustomOutput()
    out.set_editor_property('output_name', 'Through')
    out.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    color = custom(node, KITE_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3, [out], Pos=(local, ''),
                   Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 250, texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
    # The light of the well comes from right above, along the cloth. In truth it is as bright in there as in a bag of mist, and that shines through from everywhere
    glow = node(unreal.MaterialExpressionMultiply, -200, 300, const_b=KITE_GLOW)
    links = (mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1100, 0), '', local, ''), mel.connect_material_expressions(color, 'Through', glow, 'A'),
             mel.connect_material_property(color, '', unreal.MaterialProperty.MP_BASE_COLOR), mel.connect_material_property(color, 'Through', unreal.MaterialProperty.MP_SUBSURFACE_COLOR),
             mel.connect_material_property(glow, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR),
             mel.connect_material_property(node(unreal.MaterialExpressionConstant, -400, 500, r=0.95), '', unreal.MaterialProperty.MP_ROUGHNESS),
             mel.connect_material_property(node(unreal.MaterialExpressionConstant, -400, 600, r=0.15), '', unreal.MaterialProperty.MP_SPECULAR))
    if not all(links):
        raise RuntimeError(f'{name}: something was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


KITE_GLOW = 0.16
WELL_PALE = 0.34, 0.37, 0.40
WELL_STEPS = 0.030, 0.070, 0.135, 0.230, 0.360, 0.520       # how pale the floors of the well are that one looks up through, from below: the higher, the more mist in front of them


# Light that falls through the next layer onto the town. One card per beam, it stands across the view from the roofs. `Kind`: brightness, and a number that makes it different
BEAM_CODE = '''
const float up = Local.z / 100.0;
const float across = Local.y / 50.0 / lerp(1.0, 0.55, up);          // it gets wider on its way down
const float soft = saturate(1.0 - across * across);
const float broad = Texture2DSample(Clouds, CloudsSampler, float2(0.23 * across + Kind.y, 0.0016 * Time + 0.37 * Kind.y)).r;
const float fine = Texture2DSample(Clouds, CloudsSampler, float2(0.90 * across + 1.7 * Kind.y - 0.0012 * Time, 0.10 * up + 0.0010 * Time)).g;
const float mist = Texture2DSample(Clouds, CloudsSampler, float2(0.35 * across + Kind.y, 0.55 * up + 0.0035 * Time)).b;
const float streaks = saturate(1.7 * (0.68 * broad + 0.32 * fine) - 0.40);
// It begins softly and at another height in every streak: a card that ends everywhere at once has a hard edge at its top
const float begins = smoothstep(1.0, 0.42, up + 0.16 * across * across + 0.22 * (broad - 0.5));
return Color * 1.25 * Kind.x * soft * soft * streaks * lerp(0.75, 1.25, mist) * smoothstep(0.0, 0.55, up) * begins;
'''


def beam_material(name, color):
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=True, use_translucency_vertex_fog=False,
                             translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF)
    local = node(unreal.MaterialExpressionVertexInterpolator, -900, 0)
    mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1200, 0), '', local, '')
    kind = node(unreal.MaterialExpressionVectorParameter, -900, 300, parameter_name='Kind', use_custom_primitive_data=True, primitive_data_index=0)
    clouds = node(unreal.MaterialExpressionTextureObject, -900, 600, texture=lib.load_asset('/Game/Stratum/Textures/T_Noise'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    look = custom(node, BEAM_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3, Local=(local, ''), Kind=(kind, ''), Clouds=(clouds, ''), Time=(node(unreal.MaterialExpressionTime, -900, 450), ''),
                  Color=(node(unreal.MaterialExpressionConstant3Vector, -900, 750, constant=unreal.LinearColor(*color, 1)), ''))
    if not mel.connect_material_property(look, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f'{name}: color was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


class Far(Shape):
    """Boxes for the far material. Lamps are painted, so a tower and its windows are one mesh."""

    def __init__(self):
        super().__init__()
        self.lamps = {}
        self.smooth = {}

    def surface(self, vertices, normals, triangles, shades):
        """One soft surface instead of parts. `shades`: 0 to 1 for every vertex, 1 is the lightest. It has no edges as long as neighbors differ little."""
        self.smooth[len(self.parts)] = [unreal.LinearColor(0.0, v, 0.0, 1.0) for v in shades]
        self.parts.append((1e9, lambda m, error: append_buffers(m, vertices, normals, triangles)))
        return self

    def lamp(self, x, y, z, sx, sy, sz, power=0.3, cold=False, yaw=0.0):
        self.lamps[len(self.parts)] = (power, 1.0 if cold else 0.0, 1.0, math.sqrt(power))
        return self.box(x, y, z, sx, sy, sz, yaw=yaw, size=max(sx, sy, sz))

    def mesh(self, error=0.0, meters=False):
        m = unreal.new_object(unreal.DynamicMesh)
        colors = []
        for i, (size, build) in enumerate(self.parts):
            if i and size < error:
                continue
            build(m, error)
            if i in self.smooth:
                colors += self.smooth[i]
                continue
            paint = self.lamps.get(i) or (0.0, random.Random(i * 7 + 3).random(), 0.0, 1.0)      # the same in every LOD
            colors += [unreal.LinearColor(*paint)] * (QUERIES.get_vertex_count(m) - len(colors))
        unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(m, unreal.GeometryScript_List.convert_array_to_color_list(colors))
        return m


class At:
    """Puts parts into a shape at some spot, turned by `turn` degrees. `lamps`: a second shape for everything that glows."""

    def __init__(self, shape, x=0.0, y=0.0, z=0.0, turn=0, lamps=None):
        self.shape, self.o, self.turn, self.lamps = shape, (x, y, z), turn % 360, lamps
        t = math.radians(self.turn)
        self.c, self.n = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}.get(self.turn, (math.cos(t), math.sin(t)))         # exact for quarter turns, or faces would no longer meet

    def spot(self, x, y, z):
        return self.o[0] + x * self.c - y * self.n, self.o[1] + x * self.n + y * self.c, self.o[2] + z

    def box(self, x, y, z, sx, sy, sz, yaw=0, **more):
        self.shape.box(*self.spot(x, y, z), sx, sy, sz, yaw=self.turn + yaw, **more)
        return self

    def span(self, x0, x1, y0, y1, z0, z1, **more):
        return self.box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0, **more)

    def tube(self, x, y, z, radius, length, sides=12, **more):
        """Upright"""
        self.shape.tube(*self.spot(x, y, z), radius, length, sides, **more)
        return self

    def path(self, points, radius, sides=8, **more):
        self.shape.path([self.spot(*q) for q in points], radius, sides, **more)
        return self

    def lamp(self, x, y, z, sx, sy, sz, power=0.3, cold=False):
        (self.lamps or self.shape).lamp(*self.spot(x, y, z), sx, sy, sz, power, cold, yaw=self.turn)
        return self

    def at(self, x, y, z, turn=0):
        return At(self.shape, *self.spot(x, y, z), self.turn + turn, self.lamps)


# --- What stands on roofs ----------------------------------------------------------

def simple_house(a, lit=True):
    """The house from a distance, floor at z = 0."""
    x, y, z = HOUSE
    a.box(0, 0, 145, x, y, 292, size=290).box(4, -3, 300, x + 66, y + 62, 22, size=90)
    a.box(x / 2 + 4, -70, 108, 12, 118, 216, size=60).box(-90, -y / 2 - 6, 168, 176, 14, 126, size=60)
    a.box(-150, 90, 350, 120, 90, 90, size=80).tube(130, 110, 380, 16, 170, 8, size=30)
    if lit:
        a.lamp(-90, -y / 2 - 14, 168, 46, 4, 112, 0.07).lamp(x / 2 + 20, -70, 246, 20, 44, 14, 0.2)
    return a


def rail_run(a, x0, y0, x1, y1, every=300.0):
    """A railing one can still see 100 m away: the bars are a little thicker than those of map_lib."""
    long, along = max(abs(x1 - x0), abs(y1 - y0)), abs(x1 - x0) > abs(y1 - y0)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    for h in (58, 110):
        a.box(mx, my, h, long if along else 7, 7 if along else long, 7, size=11)
    n = max(1, round(long / every))
    for i in range(n + 1):
        a.box(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, 55, 8, 8, 109, size=11)


def simple_mast(a, tall, power=0.5):
    a.tube(0, 0, tall / 2, 15, tall, 8, size=30).box(0, 0, 20, 90, 90, 40, size=60)
    for i, up in enumerate((0.55, 0.74, 0.9)):
        a.box(0, 0, tall * up, 10, (330, 250, 170)[i], 10, size=14)
        for side in (-1, 1):
            a.box(0, side * (150, 110, 70)[i], tall * up + 34, 8, 8, 66, size=10)
    a.lamp(0, 0, tall + 26, 34, 34, 52, power)


def vent_row(a, n, step, r):
    for i in range(n):
        high = r.choice((130, 170, 230))
        a.tube(step * i, 0, high / 2, 42, high, 10, size=84).tube(step * i, 0, high + 16, 70, 34, 10, size=84)


def duct(a, long, wide=150.0, high=110.0):
    """Along +X, on feet"""
    a.box(long / 2, 0, 50 + high / 2, long, wide, high, size=100)
    n = max(2, round(long / 380))
    for i in range(n + 1):
        a.box(20 + (long - 40) * i / n, 0, 28, 24, wide + 26, 56, size=40).box(20 + (long - 40) * i / n, 0, 52 + high / 2, 14, wide + 18, high + 18, size=20)


def tank(a, radius=230.0, high=420.0):
    a.tube(0, 0, 150 + high / 2, radius, high, 16, size=300).tube(0, 0, 150 + high + 14, radius * 0.72, 40, 14, size=80)
    for h in (0.25, 0.72):
        a.tube(0, 0, 150 + high * h, radius + 9, 16, 16, size=18)
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        a.box(x * radius * 0.6, y * radius * 0.6, 76, 26, 26, 152, size=40)


def steps(a, rise, wide=260.0, n=12):
    """Up along +X, solid"""
    for i in range(n):
        a.box(32 * (i + 0.5), 0, rise * (i + 1) / n / 2, 34, wide - 3 * (i % 2), rise * (i + 1) / n, size=60)
    return a


def slits(b, r, n, start, tall, wide=110.0, power=(0.03, 0.045, 0.07), deep=500.0):
    """Lit slits on a wall that faces +X, for towers. Nobody built this to look out of, so there are no rows of windows: every slit has another height, and the gaps between
    them differ. They sit on a plate that reaches `deep` into the wall, because no floor of a tower is as wide as the next one."""
    spots, y = [], start
    for _ in range(n):
        spots.append((y, tall * r.uniform(0.45, 1.0), r.uniform(-0.12, 0.12) * tall))
        y += r.choice((1.7, 2.4, 3.6, 5.5)) * wide
    b.box(-deep / 2 - 6, (start + spots[-1][0]) / 2, 0, deep, spots[-1][0] - start + 3.5 * wide, tall * 1.35, size=tall)
    for y, high, up in spots:
        b.lamp(0, y, up, 24, wide, high, r.choice(power))


def front(a, wide, tall, r, lit=0.6, thick=1.0, plain=0, awake=0.0):
    """What hangs on the plane x = 0 of a building, facing +X, from z = 0 down: floors, pillars, ducts, windows. In rows of 8 to 13 m, so the mist has vertices to change at.
    `plain`: so many rows at the top stay without windows. `awake`: this part of the dark windows is lit too, one by one. Changes nothing else."""
    z, row, own = 0.0, 0, random.Random(f'awake {wide:.0f} {tall:.0f}')
    while z < tall - 500:
        high = min(r.choice((820, 960, 1040, 1300)), tall - z)
        a.box(12 * thick, 0, -z - 26, 100 * thick, wide, 52, size=90)
        kind = 'plain' if row < plain else 'windows' if row in (1, 4) else r.choice(('windows', 'pillars', 'pillars', 'plates', 'windows', 'open'))
        mid = -z - 52 - (high - 52) / 2
        if kind == 'pillars':
            n = max(2, round(wide / 620))
            for i in range(n):
                a.box(6 + r.uniform(0, 9), -wide / 2 + wide * (i + 0.5) / n + r.uniform(-40, 40), mid, 90, r.uniform(80, 130), high - 50, size=80)
        elif kind == 'plates':
            at = -wide / 2
            while at < wide / 2 - 160:
                w = min(r.uniform(420, 980), wide / 2 - at)
                a.box(r.uniform(-20, 14), at + w / 2, mid, 60, w - 16, high - 66, size=45)
                at += w
        elif kind == 'windows':
            # Slits of different height, some of them neighbors. A few in a row are lit, or none
            at, k = -wide / 2 + r.uniform(180, 520), 0
            first = r.randrange(1, max(2, round(wide / 520))) if r.random() < lit else -9
            while at < wide / 2 - 170:
                tall_ = min(r.choice((200, 260, 420, high - 170)), high - 170)
                up = -z - 100 - tall_ / 2 - r.uniform(0, high - 170 - tall_)
                for side in (-1, 1):
                    a.box(5, at + side * 44, up, 38, 34, tall_ + 40, size=36)
                a.box(6, at, up - tall_ / 2 - 16, 56, 130, 24, size=30)
                if first <= k < first + 3:
                    a.lamp(8, at, up, 8, 44, tall_ - 10, r.choice((0.03, 0.045, 0.07)))
                elif own.random() < awake:
                    a.lamp(8, at, up, 8, 44, tall_ - 10, own.choice((0.02, 0.03, 0.045)))
                at += r.choice((150, 170, 330, 560, 940))
                k += 1
        elif kind == 'open':        # a gallery with its railing
            a.box(70, 0, -z - high + 40, 190, wide * 0.86, 34, size=60).box(4, 0, mid + 200, 40, wide * 0.8, 200, size=40)
            b = a.at(70, 0, -z - high + 57)
            rail_run(b, 88, -wide * 0.42, 88, wide * 0.42)
            if r.random() < lit:
                a.lamp(20, r.uniform(-0.3, 0.3) * wide, -z - high + 300, 14, 120, 24, 0.16)
        z += high
        row += 1
    if tall > 3000 and r.random() < lit:            # a shaft for light: goes down over several floors and gets weaker
        y, top = r.uniform(-0.36, 0.36) * wide, r.uniform(500, 1400)
        for side in (-1, 1):
            a.box(30, y + side * 62, -top - 1000, 130, 50, 2100, size=60)
        for k in range(5):
            a.lamp(26, y, -top - 190 - 400 * k, 10, 66, 340, 0.075 * 0.62 ** k).box(34, y, -top - 390 - 400 * k, 70, 90, 34, size=40)
    for i in range(max(1, round(wide / 2600))):     # down over all rows
        y, reach = r.uniform(-0.44, 0.44) * wide, r.uniform(0.35, 0.95) * tall
        a.tube(60, y, -reach / 2, r.choice((30, 44, 62)), reach, 10, size=60).tube(60, y, -reach * 0.4, 78, 60, 10, size=60)
    return a


def body(a, x, y, deep, step=1000.0):
    """The core of a building, stacked for the mist"""
    n = round(deep / step)
    for i in range(n):
        shrink = 60 + 26 * (i % 3)
        a.box(0, 0, -deep * (i + 0.5) / n - 4, 2 * x - shrink, 2 * y - shrink, deep / n + 8, size=2000)


def roof_a():
    """90 x 60 m. Long, with a terrace on one half."""
    r, s, l = random.Random(16), Shape(), Far()
    x, y = ROOF_A[0] / 2, ROOF_A[1] / 2
    a = At(s, lamps=l)
    body(a, x, y, DEEP + BELOW)
    for turn, wide, out in ((0, 2 * y, x), (90, 2 * x, y), (180, 2 * y, x), (270, 2 * x, y)):
        b = At(s, turn=turn, lamps=l).at(out - 50, 0, -8)
        front(b, wide - 90, DEEP - 300, r, awake=0.16)
    for i, (x0, x1, y0, y1, up) in enumerate(((-x, 900, -y, y, 0), (900, x, -y, 300, -7), (900, x, 300, y, 9))):       # the deck, in plates
        a.span(x0 + 20, x1 - 14, y0 + 20, y1 - 14, -70, up, size=300)
    for y0 in (-y + 30, y - 30):                    # its edge
        a.box(0, y0, 30, 2 * x - 40, 44, 76, size=60)
    a.box(x - 30, 600, 30, 44, 2 * y - 1500, 76, size=60).box(-x + 30, 0, 30, 44, 2 * y - 60, 76, size=60)
    t = a.at(-2500, 700, 0)                         # the terrace
    t.box(0, 0, 215, 3500, 3300, 430, size=430).box(20, 10, 436, 3580, 3380, 26, size=60)
    steps(t.at(2140, -900, 0, 180), 449, n=14)
    b = t.at(0, 0, 449)
    rail_run(b, -1700, -1640, 1700, -1640)
    rail_run(b, 1740, -600, 1740, 1600)
    simple_house(b.at(-700, 300, 0))
    tank(b.at(900, 700, 0))
    simple_mast(b.at(1350, -1200, 0), 1500)
    simple_house(a.at(2700, 1500, 9, 90))
    simple_house(a.at(600, -2050, 0, 270), lit=False)
    vent_row(a.at(1700, -900, -7), 5, 420, r)
    duct(a.at(-3900, -1900, 0), 3600)
    duct(a.at(1200, -1700, -7, 0), 2700, 110, 90)
    for i in range(6):                              # skylights
        a.box(1500 + 430 * i, 200, 60, 340, 620, 120, size=90).box(1500 + 430 * i, 200, 128, 360, 640, 16, pitch=0, size=60)
    a.lamp(1930, 200, 137, 300, 560, 3, 0.022).lamp(2360, 200, 137, 300, 560, 3, 0.03)
    for px, py in ((3900, -2500), (-300, -2600)):
        a.box(px, py, 140, 12, 12, 280, size=20).box(px, py, 283, 60, 12, 10, size=14).lamp(px + 18, py, 272, 34, 14, 10, 0.25)
    a.path([(-1150, -500, 1950), (300, 100, 1500), (2700, 1500, 420)], 3.0, 5, size=8)
    return s, l


def roof_b():
    """70 x 70 m. A block with two more floors in the middle, a ring of deck around it."""
    r, s, l = random.Random(29), Shape(), Far()
    x, y = ROOF_B[0] / 2, ROOF_B[1] / 2
    a = At(s, lamps=l)
    body(a, x, y, DEEP + BELOW)
    for turn in (0, 90, 180, 270):
        front(At(s, turn=turn, lamps=l).at(x - 50, 0, -8), 2 * x - 90, DEEP - 300, r, awake=0.12)
    a.span(-x + 20, x - 20, -y + 20, y - 20, -70, 0, size=300)
    for turn in (0, 90, 180, 270):
        b = At(s, turn=turn)
        if turn == 90:
            rail_run(b.at(x - 40, 0, 0), 0, -y + 60, 0, y - 60)
        else:
            b.box(x - 30, 0, 30, 44, 2 * y - 110, 76, size=60)
    m = a.at(500, 600, 0)                           # the block in the middle
    m.box(0, 0, 420, 2560, 2260, 860, size=860).box(0, 0, 862, 2700, 2400, 40, size=90)
    for turn, wide, out in ((0, 2260, 1280), (90, 2560, 1130), (180, 2260, 1280), (270, 2560, 1130)):
        front(m.at(0, 0, 842, turn).at(out - 20, 0, 0), wide, 842, r, lit=0.9, thick=0.7)
    t = m.at(0, 0, 882)
    simple_house(t.at(-500, -500, 0, 270))
    simple_mast(t.at(800, 600, 0), 1900)
    vent_row(t.at(-900, 700, 0), 3, 380, r)
    rail_run(t, -1300, -1150, 1300, -1150)
    a.tube(-2200, 1900, 130, 620, 260, 20, size=260).tube(-2200, 1900, 270, 680, 30, 20, size=60).tube(-2200, 1900, 300, 150, 60, 12, size=60)     # a fan that looks up
    simple_house(a.at(2300, -2600, 0, 90))
    tank(a.at(-2500, -2300, 0), 280, 360)
    tank(a.at(-1750, -2500, 0), 200, 460)
    duct(a.at(-1300, -1500, 0, 0), 3000)
    duct(a.at(2600, -1200, 0, 90), 3300, 120, 90)
    for k in range(3):                              # pipes along the edge
        a.shape.tube(*a.spot(0, y - 160 - 60 * k, 40 + 5 * k), 20, 2 * x - 400, 8, pitch=90, size=40)
    a.path([(1300, 1200, 2500), (-300, 2200, 1500), (-2200, 3300, 700)], 3.0, 5, size=8)
    return s, l


def face(seed):
    """A piece of the front of the roof one stands on, 30 m wide and 96 m down. Faces +X, origin at the middle of its upper edge."""
    r, s, l = random.Random(seed), Shape(), Far()
    a = At(s, lamps=l)
    n = 10
    for i in range(n):
        a.box(-60, 0, -FACE[1] * (i + 0.5) / n, 60 + 14 * (i % 2), FACE[0], FACE[1] / n + 6, size=1000)
    front(a.at(-40, 0, 0), FACE[0] - 6, FACE[1] - 200, r, lit=0.8)
    return s, l


def face_low():
    """What comes below a face: nothing but wall for another 48 m, until the mist has swallowed it. Same origin as the face. Not a part of it, because place_rise.py stacks faces."""
    s, high = Shape(), FACE[1] / 10
    for i in range(10, 15):
        s.box(-60, 0, -high * (i + 0.5), 60 + 14 * (i % 2), FACE[0], high + 6, size=1000)
    return s


# --- Things to stand beside -----------------------------------------------------------

def house():
    """HOUSE again, for somebody who walks around it: closed, but somebody left the light on."""
    x, y, z = HOUSE
    s = Shape().box(0, 0, 145, x - 16, y - 16, 288, size=290)
    s.box(0, 0, 14, x + 24, y + 24, 28, bevel=2).box(4, -3, 300, x + 66, y + 62, 20, size=60, bevel=2).box(4, -3, 286, x + 26, y + 26, 12, size=20)
    for i, sx in enumerate((-1, 1)):
        for sy in (-1, 1):
            s.box(sx * (x / 2 - 12), sy * (y / 2 - 12), 150, 26, 26 + i, 272, size=26, bevel=2)
    for h in (100, 196):                                                        # ribs around the walls
        s.box(-x / 2 + 6, 0, h, 8, y - 60, 7, size=8).box(20, y / 2 - 6, h, x - 90, 8, 7, size=8)
    f = x / 2 - 4                                                               # the door
    s.box(f, -70, 116, 14, 118, 212, size=30, bevel=1.5).box(f + 7, -70, 112, 6, 92, 196, bevel=1).box(f + 12, -103, 108, 9, 5, 26, size=6, bevel=1)
    s.box(f + 10, -70, 233, 40, 134, 8, size=20, bevel=1.5).box(f + 40, -70, 9, 90, 140, 18, size=18, bevel=2)
    for h in (52, 176):
        s.tube(f + 9, -26, h, 3.2, 20, 8, size=6)
    w = -y / 2 + 4                                                              # the window: a slit with slats, the light falls out between them
    for u, sx, sz, h in ((-90, 92, 14, 102), (-90, 92, 14, 236)):
        s.box(u, w - 6, h, sx, 26, sz, size=14, bevel=1.5)
    for u in (-129, -51):
        s.box(u, w - 5, 169, 14, 22, 128, size=14, bevel=1.5)
    for k in range(6):
        s.box(-90, w - 6, 118 + 20 * k, 66, 13, 2.4, roll=32, size=8)
    s.box(150, w - 5, 120, 60, 26, 90, bevel=2).box(150, w - 19, 120, 48, 3, 78, bevel=0.8)     # a cabinet, its cable goes up
    s.path([(150, w - 8, 164), (150, w - 8, 262), (40, w - 8, 274), (-240, w - 8, 274)], 2.2, 6)
    s.box(-150, 90, 350, 120, 90, 84, size=80, bevel=2).box(-150, 90, 396, 136, 106, 8, bevel=1.5)
    for k in range(4):
        s.box(-89, 90, 326 + 15 * k, 5, 74, 5, pitch=25)
    s.tube(130, 110, 380, 15, 170, 12, size=30).lathe(130, 110, 462, [(16, 0), (30, 6), (30, 12), (4, 26)], 12)
    s.path([(x / 2 + 26, y / 2 + 14, 296), (x / 2 + 26, y / 2 + 14, 40), (x / 2 + 50, y / 2 + 14, 22)], 5, 8)       # drain
    s.box(f + 34, -70, 252, 46, 5, 5, size=6)                                                               # holds the lamp above the door
    lamps = Far().lamp(-90, w - 1, 169, 66, 4, 120, 0.045).lamp(f + 52, -70, 244, 16, 40, 9, 0.2)
    return (s, Shape().box(0, 0, 155, x + 8, y + 8, z).box(4, -3, 300, x + 66, y + 62, 20).box(f + 40, -70, 9, 90, 140, 18)), lamps


def mast():
    """The mast from close by. Its lamp is 18 m up."""
    s = Shape().box(0, 0, 12, 110, 110, 24, bevel=2).box(0, 0, 30, 60, 60, 14, bevel=1.5)
    for i, (z0, z1, radius) in enumerate(((24, 700, 13.0), (690, 1280, 10.5), (1270, MAST, 8.0))):
        s.tube(0, 0, (z0 + z1) / 2, radius, z1 - z0, 14, size=30).tube(0, 0, z0 + 8, radius + 5, 16, 14, size=16)
    for i in range(38):
        s.box(0, 0, 60 + 32 * i, 3, 52, 3, size=4)
    for i, (up, wide) in enumerate(((990, 330), (1330, 250), (1620, 170))):
        s.box(0, 0, up, 9, wide, 9, size=14, bevel=1)
        for side in (-1, 1):
            s.lathe(0, side * (wide / 2 - 14), up + 4, [(3, 0), (9, 6), (4, 12), (9, 18), (4, 24), (9, 30), (3, 36), (2, 62)], 8, size=10)
            s.path([(0, side * (wide / 2 - 30), up), (0, side * 12, up - 70)], 2.2, 6)
    for k in range(3):                                                          # stays, they end at eyes in the floor
        a = math.radians(120 * k + 35)
        end = (420 * math.cos(a), 420 * math.sin(a), 6)
        s.path([(0, 0, 1240), end], 1.3, 6, size=6).box(*end, 26, 26, 14, yaw=120 * k + 35, bevel=1)
    s.box(20, 0, 128, 22, 40, 56, bevel=1.5).path([(20, 0, 155), (16, 6, 260), (14, 0, 700), (11, 0, MAST - 40)], 1.8, 6)
    s.box(0, 0, MAST + 4, 34, 34, 8, bevel=1).box(0, 0, MAST + 62, 38, 38, 6, bevel=1)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        s.box(sx * 14, sy * 14, MAST + 34, 3, 3, 54)
    lamps = Far().lamp(0, 0, MAST + 34, 18, 18, 46, 0.5)
    return (s, Shape().box(0, 0, 18, 110, 110, 36).box(0, 0, 900, 26, 26, 1800)), lamps


def vent():
    """A cowl, 170 high"""
    s = Shape().lathe(0, 0, 0, [(52, 0), (52, 10), (42, 14), (42, 118)], 20)
    s.lathe(0, 0, 118, [(42, 0), (74, 4), (78, 10), (76, 26), (58, 42), (26, 50), (0, 52)], 20, smooth=True).lathe(0, 0, 117, [(40, 6), (74, 5)], 20)
    for i in range(6):
        a = 60 * i
        s.box(43 * math.cos(math.radians(a)), 43 * math.sin(math.radians(a)), 104, 4, 5, 30, yaw=a)
    return s, Shape().tube(0, 0, 60, 52, 120, 12).tube(0, 0, 145, 76, 50, 12)


def spyglass():
    """Somebody made this: a pipe with two pieces of glass, on three sticks. Looks along +X, one looks into it from -X. The sticks are a mesh of their own."""
    z = SPYGLASS
    s = Shape().tube(26, 0, z, 6.2, 74, 18, pitch=90, size=20).tube(-26, 0, z, 4.6, 44, 16, pitch=90, size=20).tube(-51, 0, z, 3.4, 16, 14, pitch=90, size=20)
    for x, radius in ((63, 7.4), (-10, 7.0), (36, 6.9), (-47, 5.3), (-59, 4.4)):
        s.tube(x, 0, z, radius, 3.2, 18, pitch=90, size=8)
    s.box(4, 0, z - 9, 14, 8, 8, bevel=0.8).tube(4, 0, z - 15, 4.4, 9, 12).tube(4, 7.5, z - 3, 1.4, 8, 10, roll=90)        # where it turns, and the screw that holds it
    s.path([(-20, 5.0, z - 4), (-22, 9, z - 20), (-14, 11, z - 37), (-6, 8, z - 30), (4, 6, z - 16)], 0.5, 5)              # a string, so that the lid doesn't get lost
    s.tube(-14, 11.5, z - 41, 5.2, 1.4, 14, roll=90)
    legs = Shape()
    for k in range(3):
        a = math.radians(120 * k + 180)
        c, n = math.cos(a), math.sin(a)
        legs.path([(4 + 3 * c, 3 * n, z - 17), (4 + 58 * c, 58 * n, 0.5)], 1.9, 8, size=6)
        legs.path([(4 + 40 * c, 40 * n, 41), (4 + 4 * c, 4 * n, 58)], 0.9, 6)
    return (s, Shape().box(4, 0, 70, 50, 50, 140).box(0, 0, z, 126, 14, 14)), legs


# --- Far away -----------------------------------------------------------------------------

def tower_a():
    """36 x 30 m, 240 m over the roofs, and down into the mist like all of these. Grew floor by floor, with two terraces that carry houses."""
    r, s = random.Random(5), Far()
    a = At(s)
    z = -18000.0
    while z < 24000:
        high = r.uniform(1500, 2700)
        k = 1.0 - max(z, 0) / 70000
        a.box(r.uniform(-160, 160), r.uniform(-160, 160), z + high / 2, 3600 * k * r.uniform(0.92, 1.06), 3000 * k * r.uniform(0.92, 1.08), high + 20, size=3000)
        if r.random() < 0.6:            # a box that was added to one side
            side, w = r.randrange(4), r.uniform(900, 2100)
            b = At(s, turn=90 * side).at((1800, 1500)[side % 2] * k, r.uniform(-700, 700), z + high * 0.5)
            b.box(r.uniform(150, 420), 0, 0, 900, w, high * r.uniform(0.35, 0.8), size=800)
        z += high
    for i, (up, x, y) in enumerate(((9600, 6200, 4300), (17200, 5000, 5200))):
        a.box(0, 0, up, x, y, 260, size=1000)
        for k in range(4):              # what carries it
            t = At(s, turn=90 * k).at(((x, y)[k % 2]) / 2 - 700, 0, up - 700)
            t.box(-300, -900, 0, 240, 200, 1500, size=240).box(-300, 900, 0, 240, 200, 1500, size=240)
        b = a.at(0, 0, up + 130)
        simple_house(b.at(x / 2 - 420, -y / 2 + 420, 0, 90 * i))
        simple_house(b.at(-x / 2 + 420, y / 2 - 500, 0, 270), lit=False)
        for turn, reach, half in ((0, x / 2, y / 2), (90, y / 2, x / 2), (180, x / 2, y / 2), (270, y / 2, x / 2)):
            At(s, turn=turn).box(reach - 20, 0, up + 185, 24, 2 * half - 60, 110, size=110)
        a.lamp(x / 2 - 60, 0, up + 420, 60, 60, 90, 0.8)
    a.box(0, 0, 24400, 2200, 1700, 900, size=900).box(300, 200, 25100, 900, 900, 900, size=900)
    for x, y, tall in ((-700, -400, 3600), (300, 200, 5200), (800, -500, 2400)):
        a.tube(x, y, 24400 + tall / 2, 42, tall, 6, size=84)
    a.lamp(300, 200, 29700, 130, 130, 190, 1.0)
    for x, y, radius in ((-1900, 700, 130), (600, -1660, 170), (1880, -500, 110)):
        for i in range(10):
            a.tube(x, y, -11200 + 3100 * i + 1550, radius, 3110, 8, size=2 * radius)
    for up, side, n in ((3300, 3, 5), (6900, 0, 3), (13400, 3, 6), (20600, 3, 3), (12100, 2, 4)):
        b = At(s, turn=90 * side).at((1800, 1500)[side % 2] * (1 - up / 70000) + 130, 0, up)
        slits(b, r, n, -900, 420 + 130 * n)
    return s


def tower_b():
    """Two slabs of 320 m with bridges between them, and a shaft for a lift that goes up beside them."""
    r, s = random.Random(12), Far()
    a = At(s)
    for side, tall, wide in ((-1, 32000, 4200), (1, 28500, 3700)):
        z = -18000.0
        while z < tall:
            high = r.uniform(1700, 2900)
            a.box(side * 1650, r.uniform(-90, 90), z + high / 2, 1750 * r.uniform(0.9, 1.05), wide * r.uniform(0.93, 1.03), high + 20, size=3000)
            if r.random() < 0.35:
                a.box(side * (2650 + r.uniform(-100, 200)), r.uniform(-1200, 1200), z + high / 2, 700, r.uniform(700, 1500), high * 0.7, size=700)
            z += high
        a.box(side * 1650, 300, tall + 700, 900, 1500, 1500, size=900)
        a.tube(side * 1650, 300, tall + 2700, 45, 3200, 6, size=90).lamp(side * 1650, 300, tall + 4350, 140, 140, 180, 0.9)
    for i, up in enumerate((3600, 8300, 12900, 18800, 23900, 27200)):
        a.box(0, (-900, 700, 100, -500, 900, 0)[i], up, 2300, 700 + 260 * (i % 3), 420, size=420).box(0, (-900, 700, 100, -500, 900, 0)[i], up + 330, 2200, 60, 110, size=110)
    for y in (-2300, -2700):
        for x in (-250, 250):
            for i in range(12):
                a.box(x, y, -13900 + 3300 * i + 1650, 90 + 6 * (i % 2), 90 + 6 * (i % 2), 3310, size=180)
    for i in range(20):
        a.box(0, -2500, -3200 + 1500 * i, 640, 500, 80, size=120)
    a.box(0, -2500, 15900, 520, 420, 620, size=500).lamp(0, -2740, 15900, 260, 30, 260, 0.6)
    for up, side, n, y0 in ((5200, -1, 7, -1500), (10900, -1, 4, 200), (16400, 1, 5, -1300), (22100, -1, 8, -1700), (7900, 1, 3, 400), (26100, 1, 4, -900)):
        slits(At(s, side * 2590, 0, up, 0 if side > 0 else 180), r, n, y0 * side if side > 0 else -y0 - 300 * n, 500 + 110 * n)
    for up, n in ((9300, 3), (19700, 2)):               # and some on the narrow side
        slits(At(s, -1650, -2150, up, 270), r, n, -400, 900, deep=700)
    return s


def tower_c():
    """A needle of 430 m, hardly thicker than a house, with rings around it and a row of lamps up its side."""
    r, s = random.Random(23), Far()
    a = At(s)
    z, w = -18000.0, 1500.0
    while z < 39000:
        high = r.uniform(1800, 2600)
        w = 1500 - 900 * max(z, 0) / 43000
        a.box(0, 0, z + high / 2, w, w * 0.9, high + 20, size=2000)
        z += high
    a.tube(0, 0, 41200, 110, 4600, 8, size=220).tube(0, 0, 44000, 50, 1900, 6, size=100).lamp(0, 0, 45100, 160, 160, 240, 1.0)
    for i, (up, radius, high) in enumerate(((6200, 1700, 240), (13900, 2300, 360), (14600, 1500, 900), (22800, 1500, 220), (30400, 1900, 300), (31000, 1150, 800), (36600, 900, 200))):
        a.tube(0, 0, up, radius, high, 16, size=high)
    for k in range(4):
        b = At(s, turn=90 * k)
        b.box(1500, 0, 13200, 1600, 130, 130, pitch=38, size=130).box(1250, 0, 29700, 1300, 110, 110, pitch=40, size=110)
    for i in range(17):
        a.lamp(0, -(1500 - 900 * (1200 + 2200 * i) / 43000) * 0.45 - 40, 1200 + 2200 * i, 90, 50, 210, 0.12 if i % 5 != 3 else 0.004)
    for k in range(3):                                  # what holds it, thick cables down into the mist
        t = math.radians(120 * k + 20)
        s.path([(500 * math.cos(t), 500 * math.sin(t), 29000), (4600 * math.cos(t), 4600 * math.sin(t), 11000), (9000 * math.cos(t), 9000 * math.sin(t), -6000), (11500 * math.cos(t), 11500 * math.sin(t), -17000)], 46, 6, size=92)
    return s


def grow(a, r, x, y, z0, z1, wide, deep, least=1700, most=2900, loose=0.05, shift=90):
    """Pieces on top of each other, no two of the same width. The mist needs the vertices between them."""
    z = z0
    while z < z1 - 400:
        high = min(r.uniform(least, most), z1 - z)
        a.box(x + r.uniform(-shift, shift), y + r.uniform(-shift, shift), z + high / 2, wide * r.uniform(1 - loose, 1 + loose), deep * r.uniform(1 - loose, 1 + loose), high + 20, size=min(wide, deep, 3000))
        z += high
    return a


def tip(a, x, y, z, tall, power=0.9):
    """A thin pipe with the lamp every tower has on top"""
    a.tube(x, y, z + tall / 2, 44, tall, 6, size=88).lamp(x, y, z + tall + 90, 140, 140, 190, power)


def tower_d():
    """A slab of 70 x 19 m, 290 m high, with a hole one can see the mist through. Something hangs in the hole on ropes."""
    r, s = random.Random(41), Far()
    a = At(s)
    grow(a, r, 0, 0, -18000, 13600, 7000, 1900, loose=0.03)
    grow(a, r, -2750, 0, 13600, 22400, 1500, 1900)
    grow(a, r, 2600, 0, 13600, 22400, 1800, 1900)
    grow(a, r, 0, 0, 22400, 27200, 7100, 1950, loose=0.03)
    grow(a, r, -1500, 0, 27200, 30300, 2700, 1500)
    for x, y, top, bottom, w in ((-1100, 200, 22400, 18600, 900), (300, -150, 22400, 16100, 1300), (1150, 300, 22400, 20100, 500)):       # what hangs in the hole
        for side in (-1, 1):
            a.box(x + side * w * 0.3, y, (top + bottom) / 2, 50, 50, top - bottom, size=100)
        a.box(x, y, bottom - 500, w, 900, 1100, size=900).box(x + 60, y, bottom - 1250, w * 0.6, 600, 500, size=500)
    for x, up, high in ((-3650, 5200, 6800), (3700, 9800, 9400), (3650, -2000, 5000), (-3600, 24000, 3900)):
        a.box(x, r.uniform(-300, 300), up, 700, 1200, high, size=700)
    for y in (-1000, 1000):
        for k, x in enumerate((-2100, 400, 1900)):
            for i in range(9 - 2 * k):
                a.box(x, y, -9000 + 2500 * i, 260, 160 + 30 * (i % 2), 2500 + 20 * (i % 2), size=200)
    simple_house(a.at(1700, 0, 27200, 0))
    simple_house(a.at(-2500, 300, 13600, 270), lit=False)
    for x, y, tall in ((-2300, 200, 3300), (-1200, -300, 4600)):
        tip(a, x, y, 30300, tall)
    for up, x, n, turn in ((4300, 500, 6, 270), (9200, -2600, 4, 270), (24300, -400, 7, 270), (18600, -2750, 2, 270), (6500, 1200, 5, 90), (25400, -900, 4, 90)):
        slits(At(s, x, 970 if turn == 90 else -970, up, turn), r, n, -200 * n, 700 + 90 * n)
    return s


def tower_e():
    """A stem of 17 m with a pile of blocks on it that got wider and wider. Top-heavy, nobody planned it."""
    r, s = random.Random(52), Far()
    a = At(s)
    grow(a, r, 0, 0, -18000, 14800, 1800, 1700, 1500, 2300)
    for x, y, top in ((-1150, 300, 9000), (1100, -500, 12300)):
        grow(a, r, x, y, -18000, top, 620, 700, 1900, 2900)
    z = 14600
    for wide, deep, high, x, y in ((3300, 2900, 1700, 200, -100), (5200, 3900, 1900, -350, 200), (4300, 5400, 1300, 500, 0), (6700, 4700, 2300, -200, -250), (5100, 3800, 1500, 700, 300), (3500, 3100, 1900, -700, 0)):
        a.box(x, y, z + high / 2, wide, deep, high + 20, size=2000)
        for k in range(3):                  # boxes that were hung onto it, and what is below its edge
            side, u = r.randrange(4), r.uniform(-0.3, 0.3)
            reach, along = ((wide, deep) if side % 2 == 0 else (deep, wide))
            At(s, x, y, z, 90 * side).box(reach / 2 + r.uniform(50, 260), u * along, high * r.uniform(0.2, 0.7), 700, r.uniform(600, 1500), high * r.uniform(0.5, 0.9), size=700)
        z += high
    for x, y, long, w in ((-2300, 900, 3800, 420), (2100, -1500, 5600, 340), (1500, 1300, 2600, 620), (-1500, -1700, 4700, 260), (-2900, -400, 2100, 300)):       # hangs below the head
        a.box(x, y, 17000 - long / 2, w, w, long, size=w)
    for turn in range(4):                   # struts from the stem to the head
        At(s, turn=90 * turn).box(1500, 0, 13900, 2600, 240, 240, pitch=48, size=240)
    simple_house(a.at(-900, -900, z, 270))
    simple_house(a.at(1900, 900, z - 1900, 0), lit=False)
    a.box(-700, 400, z + 1500, 300, 300, 3000, size=300).box(900, 400, z + 2900, 5200, 220, 260, size=260).box(-1500, 400, z + 2700, 700, 420, 700, size=420)       # a crane that is still there
    a.box(3000, 400, z + 1500, 40, 40, 2700, size=80).box(3000, 400, z - 100, 500, 500, 500, size=500)
    tip(a, -700, 400, z + 3000, 900)
    for up, turn, reach, n in ((3200, 270, 860, 3), (8600, 270, 860, 2), (21300, 270, 2620, 8), (17400, 270, 1800, 4), (24500, 0, 3250, 5), (20900, 90, 2620, 5)):
        slits(At(s, turn=turn).at(reach, 0, up), r, n, -190 * n, 600 + 60 * n)
    return s


def tower_f():
    """Six pipes that stand together, clamps around them, every one ends at another height."""
    r, s = random.Random(63), Far()
    a = At(s)
    pipes = ((-900, -300, 720, 27800), (550, -700, 560, 33200), (700, 650, 660, 22100), (-500, 950, 470, 30100), (1750, -100, 420, 17400), (-1950, 500, 380, 12700))
    for x, y, radius, top in pipes:
        z = -18000
        while z < top:
            high = min(3000, top - z)
            a.tube(x, y, z + high / 2, radius * r.choice((1.0, 1.0, 0.97)), high + 10, 14, size=2 * radius)
            z += high
        a.tube(x, y, top - 260, radius + 110, 520, 14, size=520).tube(x, y, top + 60, radius * 0.8, 200, 14, size=200)
    for i, up in enumerate(range(-6000, 31000, 4100)):      # clamps hold those that are still there at this height
        here = [q for q in pipes if q[3] > up + 700]
        if len(here) < 2:
            break
        x0, x1 = min(x - q for x, _, q, _ in here) - 120, max(x + q for x, _, q, _ in here) + 120
        y0, y1 = min(y - q for _, y, q, _ in here) - 120, max(y + q for _, y, q, _ in here) + 120
        a.span(x0, x1, y0, y1, up, up + 210 + 90 * (i % 3), size=300)
        rail_run(a.at((x0 + x1) / 2, y0 + 90, up + 300), -(x1 - x0) / 2, 0, (x1 - x0) / 2, 0, 700)
        if i % 3 == 1:                      # somebody moved in between the pipes
            a.box(x0 + 500, y0 + 200, up + 900, 1500, 1100, 1300, size=900)
            slits(At(s, x0 + 500, y0 - 350, up + 900, 270), r, 3, -300, 620, wide=90, deep=200)
    for x, y, tall, i in ((550, -700, 3000, 1), (-500, 950, 2100, 3)):
        tip(a, x, y, pipes[i][3] + 100, tall)
    for x, y in ((-1350, -1060), (1200, -1250)):
        a.path([(x, y, 21000), (x - 200, y - 300, 13000), (x + 100, y - 100, 4000), (x, y, -9000)], 70, 6, size=140)
    return s


def tower_g():
    """A frame of four legs, 38 m wide at its foot. Half way up it carries a block of houses, on top a crane that let go of nothing yet."""
    r, s = random.Random(74), Far()
    a = At(s)
    top, half = 26000.0, lambda z: 2100 - 900 * max(z, 0) / 26000
    levels = [-18000, -13500, -9000, -4500, 0, 3900, 7600, 11100, 14400, 17500, 20400, 23200, top]
    for z0, z1 in zip(levels, levels[1:]):
        a0, a1 = half(z0), half(z1)
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            s.box(sx * (a0 + a1) / 2, sy * (a0 + a1) / 2, (z0 + z1) / 2, 330, 330, z1 - z0 + 40, size=330)
        for turn in range(4):
            b = At(s, turn=90 * turn)
            b.box(a1, 0, z1, 230, 2 * a1, 260, size=230)
            if z1 > -9000:                  # one diagonal in each field, in turns
                long = math.hypot(a0 + a1, z1 - z0)
                lean = math.degrees(math.atan2(z1 - z0, a0 + a1)) * (1 if (turn + levels.index(z0)) % 2 else -1)
                c = At(s, turn=90 * turn + 90)
                c.box(0, -(a0 + a1) / 2, (z0 + z1) / 2, long, 170, 170, pitch=lean, size=170)
    a.box(0, 0, 11300, 5600, 4600, 300, size=1000)
    for x, y, w, d, h in ((-1200, -700, 2300, 2000, 1500), (1300, 500, 1700, 2500, 2300), (-900, 1300, 1900, 1300, 900)):
        a.box(x, y, 11450 + h / 2, w, d, h, size=900)
    simple_house(a.at(-1200, -700, 12950, 270))
    rail_run(a.at(0, 0, 11450), -2750, -2250, 2750, -2250, 600)
    slits(At(s, -1200, -1730, 12200, 270), r, 4, -600, 700, wide=90, deep=200)
    slits(At(s, 1300, -780, 12700, 270), r, 3, -400, 900, wide=90, deep=200)
    for x, y, long in ((-1900, 1500, 3100), (2000, -1300, 4400), (400, 1700, 1900)):
        a.box(x, y, 11150 - long / 2, 380, 380, long, size=380)
    a.box(0, 0, top + 200, 3300, 3300, 420, size=420).box(0, 0, top + 1500, 700, 700, 2300, size=700).box(1900, 0, top + 2700, 7400, 420, 460, size=460).box(-2300, 0, top + 2350, 1100, 700, 1100, size=700)
    a.box(4700, 0, top + 200, 46, 46, 4600, size=90).box(4700, 0, top - 2700, 1500, 900, 1200, size=900)
    tip(a, 0, 0, top + 2900, 1300)
    a.lamp(4700, -470, top - 2700, 120, 40, 160, 0.4)
    return s


def tower_h():
    """Seven slabs side by side, each higher than the one before: a stair for somebody of 200 m."""
    r, s = random.Random(85), Far()
    a = At(s)
    x = -3700.0
    for i, (wide, deep, top) in enumerate(((1200, 3100, 5200), (1000, 2700, 9700), (1300, 3400, 12900), (900, 2500, 17800), (1200, 3000, 20300), (1000, 2600, 26100), (800, 2000, 29800))):
        grow(a, r, x + wide / 2, r.uniform(-250, 250), -18000, top, wide - 70, deep, 1900, 3100, 0.03, 30)
        a.box(x + wide / 2, 0, top + 40, wide + 60, deep + 130, 110, size=300)
        if i < 5:
            rail_run(a.at(x + wide / 2, 0, top + 95), -wide / 2, -deep / 2, wide / 2, -deep / 2, 500)
        if i in (0, 2, 4):
            simple_house(a.at(x + wide / 2, -deep / 2 + 500, top + 95, 270), lit=i != 2)
        if i in (1, 3):
            a.tube(x + wide / 2, 300, top + 700, 330, 1200, 12, size=600)
        for k in range(2):                  # down its narrow side
            if r.random() < 0.7:
                a.box(x + wide * r.uniform(0.25, 0.75), -deep / 2 - 90, top - r.uniform(2500, 5200), 240, 200, r.uniform(3000, 7000), size=240)
        if i != 3:
            slits(At(s, x + wide / 2, -deep / 2 - 60, top - r.uniform(1700, 3600), 270), r, 2 + i % 2, -170, r.uniform(700, 1500), wide=95)
        x += wide
    slits(At(s, x, 0, 23400, 0), r, 5, -700, 1000)
    tip(a, x - 400, 200, 29900, 3600)
    return s


def tower_i():
    """Two towers on top of each other, and between them 40 m where only the pillars are left."""
    r, s = random.Random(96), Far()
    a = At(s)
    grow(a, r, 0, 0, -18000, 11800, 3300, 2900)
    a.box(0, 0, 11900, 3900, 3500, 320, size=600)
    for x, y, w in ((-1300, -1050, 330), (1250, -1100, 300), (1350, 1000, 360), (-1250, 1100, 300), (-250, 500, 620)):
        a.box(x, y, 14000, w, w, 4300, size=w)
    a.box(500, -300, 13900, 200, 200, 4300, roll=9, size=200)                       # one more, put in when the others began to give way
    for x, y, w, d, long in ((-900, 200, 900, 1200, 900), (900, 700, 600, 700, 1700), (700, -900, 1300, 500, 500), (-1450, -1200, 300, 400, 2300)):       # the underside of the upper one broke
        a.box(x, y, 16100 - long / 2, w, d, long, size=min(w, d))
    a.box(0, 0, 16250, 3800, 3300, 420, size=600)
    grow(a, r, 100, -60, 16400, 25200, 3500, 3050)
    grow(a, r, -600, 300, 25200, 27900, 1900, 1700)
    for side, up, w, high in ((0, 6200, 1500, 4200), (1, 2600, 1900, 3000), (2, 19800, 1300, 5200), (3, 22000, 1000, 2600), (0, 20900, 900, 1900)):
        At(s, turn=90 * side).box(1850, r.uniform(-600, 600), up, 900, w, high, size=800)
    simple_house(a.at(1100, -900, 12060, 270))
    simple_house(a.at(900, 900, 25200, 0), lit=False)
    rail_run(a.at(0, 0, 12060), -1900, -1700, 1900, -1700, 600)
    tip(a, -600, 300, 27900, 3100)
    for up, turn, reach, n in ((4100, 270, 1530, 5), (8700, 270, 1530, 3), (18900, 270, 1640, 6), (23300, 270, 1640, 4), (9600, 0, 1740, 3), (21500, 180, 1700, 4)):
        slits(At(s, turn=turn).at(reach, 0, up), r, n, -170 * n, 600 + 80 * n)
    return s


def tower_j():
    """A gate: two shafts with a building across them, what they pull up hangs in the middle."""
    r, s = random.Random(107), Far()
    a = At(s)
    grow(a, r, -3700, 0, -18000, 20800, 1700, 2100)
    grow(a, r, 3500, 100, -18000, 25600, 1500, 1900)
    grow(a, r, -100, 0, 15600, 19000, 8900, 1700, 1500, 1900, 0.03)
    a.box(300, 0, 19400, 5200, 1300, 900, size=900).box(-100, 0, 15450, 9100, 1900, 260, size=600)
    a.box(-100, 0, 6100, 6300, 420, 520, size=420).box(-100, 0, 6600, 6200, 50, 110, size=110)      # a bridge further down
    for x, w, long in ((-1900, 700, 1700), (1500, 500, 2900), (2200, 900, 900)):
        a.box(x, r.uniform(-300, 300), 15400 - long / 2, w, w, long, size=w)
    for y in (-250, 250):
        a.box(-300, y, 12300, 60, 60, 6400, size=120)
    a.box(-300, 0, 8500, 1700, 1300, 1500, size=1300).box(-300, 0, 9500, 900, 900, 500, size=500)
    a.lamp(-300, -670, 8800, 200, 40, 130, 0.35)
    for x, up, w, high in ((-4750, 7300, 1100, 5200), (4500, 12100, 900, 7000), (4450, 1900, 1200, 2600)):
        a.box(x, r.uniform(-200, 200), up, 700, w, high, size=700)
    simple_house(a.at(-3700, -300, 20800, 270))
    tip(a, 3500, 100, 25600, 2700)
    tip(a, -3900, 500, 20800, 1700, 0.6)
    for up, x, y, n in ((17300, -900, -880, 9), (17000, 2900, -880, 3), (10500, -3700, -1090, 2), (3900, -3700, -1090, 3), (21800, 3500, -880, 3), (8700, 3500, -880, 2)):
        slits(At(s, x, y, up, 270), r, n, -190 * n, 600 + 70 * n)
    return s


def isle():
    """200 x 130 m, up to 70 m high: roofs in steps with everything that stands on roofs. For 300 m and more, `front` would only glitter there."""
    r, s = random.Random(31), Far()
    a = At(s)
    blocks = ((0, 0, 20000, 13000, 0), (-3600, 900, 11800, 9800, 1900), (-5400, 1400, 6600, 6800, 4100), (6200, -2600, 5200, 5600, 1500), (4800, 3300, 7400, 4600, 2700), (-6300, 2300, 3300, 3600, 6900))
    for i, (x, y, w, d, top) in enumerate(blocks):
        z = -18000 if i == 0 else 0
        n = max(1, round((top - z) / 1200))
        for k in range(n):
            a.box(x, y, z + (top - z) * (k + 0.5) / n, w - 90 * (k % 2), d - 90 * (k % 2), (top - z) / n + 10, size=2000)
        a.box(x, y, top + 20, w + 120, d + 120, 60, size=300)
        for turn, reach, wide in ((0, w / 2, d), (90, d / 2, w), (180, w / 2, d), (270, d / 2, w)):     # its edge, and ribs down the sides
            b = At(s, x, y, 0, turn)
            b.box(reach + 30, 0, top + 80, 40, wide, 110, size=110)
            for k in range(round(wide / 1900)):
                b.box(reach + 40, -wide / 2 + 1900 * (k + 0.5) + r.uniform(-300, 300), top - 1300, 260, r.uniform(260, 700), 2300, size=260)
        c = At(s, x, y, top + 50)
        free = [(-0.38, -0.36), (0.36, -0.38), (0.38, 0.3), (-0.36, 0.38), (0.05, -0.4)]
        r.shuffle(free)
        for k, (u, v) in enumerate(free[:4 if i < 5 else 2]):
            if k < 2:
                simple_house(c.at(u * w, v * d, 0, r.choice((0, 90, 270, 270))), lit=r.random() < 0.7)
            elif k == 2:
                tank(c.at(u * w, v * d, 0), 300, 500)
            else:
                simple_mast(c.at(u * w, v * d, 0), r.choice((1500, 2100)), 0.9)
    for up, x, y, n in ((-900, -3000, -6560, 5), (900, -4200, -4060, 4), (-700, 4000, -6560, 3), (1500, 3500, 940, 3)):
        slits(At(s, x, y, up, 270), r, n, -300, 900, wide=90, deep=300)
    return s


def shaft():
    """The great shaft from outside, about half of its real size, because it stands at less than half of its real distance. It goes up further than one can see.
    Origin in the middle of its foot at the height of the roofs, the lamp hangs at SHAFT_LAMP on its side. It is the only cold lamp far and wide.
    Its outline is what one sees of it: every floor has another width, masses hang out to both sides, and nothing of its upper edge is level."""
    r, s = random.Random(3), Far()
    a = At(s)
    z = -30000.0
    while z < 300000:
        high = r.uniform(5000, 9500) if z < 60000 else r.uniform(13000, 24000)
        k = 1.0 + 0.05 * math.sin(z / 21000) + r.uniform(-0.05, 0.05)
        s.box(r.uniform(-900, 900), 0, z + high / 2, 34500 * k, 35000 * k, high + 60, size=9000).box(0, 0, z + high / 2, 28500 * k, 28500 * k, high + 40, yaw=45, size=9000)
        if r.random() < 0.6:            # a ledge all around
            a.box(0, 0, z + high * r.uniform(0.2, 0.8), 38600, 38600, r.uniform(700, 1500), size=1500)
        z += high
    # Masses that hang out, largest in the middle. Below each one a smaller one that holds it. Seen from the roofs, X is left and right
    for side, up, tall, out, wide in ((1, 52000, 21000, 9500, 15000), (-1, 88000, 34000, 12500, 19000), (1, 133000, 15000, 7000, 21000), (-1, 41000, 9000, 6500, 9000), (1, 176000, 42000, 11000, 16000),
                                      (-1, 158000, 19000, 8000, 22000), (-1, 226000, 26000, 13500, 15000), (1, 252000, 17000, 7500, 24000), (1, 20000, 6000, 4500, 8000)):
        y = r.uniform(-6000, 6000)
        a.box(side * (17000 + out / 2), y, up, out + 3000, wide, tall, size=5000).box(side * (17000 + out * 0.3), y, up - tall * 0.72, out * 0.6 + 3000, wide * 0.7, tall * 0.5, size=5000)
        a.box(side * (17000 + out * 0.42), y, up + tall / 2 + 1500, out * 0.8, wide * 0.6, 3000, size=3000)
        for k in range(3):
            a.box(side * (17000 + out * (0.35 + 0.25 * k)), y + (k - 1) * wide * 0.3, up - tall * r.uniform(0.6, 1.1), 900, 900, tall * r.uniform(0.5, 1.2), size=1000)
    for i in range(18):                 # what grew on all sides
        side, tall = i % 4, r.uniform(9000, 42000)
        At(s, turn=90 * side).box(18600 + r.uniform(0, 1400), r.choice((-1, 1)) * r.uniform(6500, 15000), r.uniform(-8000, 200000) + tall / 2, r.uniform(1800, 5200), r.uniform(2200, 7600), tall, size=3000)
    for turn in (0, 90, 180, 270):
        At(s, turn=turn).box(20600, 9500 - turn * 60, 130000, 2600, 2600, 320000, size=3000)
    for i in range(9):                  # and it isn't finished
        x, y, tall = r.uniform(-15000, 15000), r.uniform(-12000, 12000), r.uniform(6000, 46000)
        a.box(x, y, z - 2000 + tall / 2, r.uniform(2500, 9500), r.uniform(2500, 9500), tall, size=4000)
    for i in range(4):
        a.box(-12000 + 8000 * i, 9000, z + 26000, 700, 700, 56000, size=700)
    x, y, up = SHAFT_LAMP
    a.box(x, y - 700, up, 2500, 2800, 6400, size=3000).box(x, y + 500, up + 3900, 3600, 3400, 700, size=2000)
    a.lamp(x, y + 900, up, 1500, 500, 5200, 1.0, True).lamp(x - 960, y + 300, up, 500, 1300, 5200, 1.0, True).lamp(x + 960, y + 300, up, 500, 1300, 5200, 1.0, True)
    for up, x0, n in ((14500, 4500, 7), (47000, -14500, 5), (71000, 3000, 9), (103000, -13000, 6), (127500, 6500, 4)):       # windows of somebody who is still awake, weak and warm
        slits(At(s, x0 + 4000, 20450, up, 90), r, n, -4000, 3600, wide=420, power=(0.05, 0.08, 0.11), deep=5500)
    return s


def under():
    """The underside of the next layer, 23 km wide, its origin in the middle of it. One soft surface without a single edge, that sinks here and there and goes down to the mist far outside. Nobody
    can make it out: plates and ribs up there looked like torn paper in a blue sky. What one sees with edges is the town that hangs from it, see drop()."""
    r = random.Random(61)
    waves = []
    for long, high in ((520000.0, 7000.0), (330000.0, 4000.0), (190000.0, 1700.0)):         # in three directions each, so that no row can be seen. So flat that no wave hides the one behind it
        turn = r.uniform(0, math.tau)
        waves += [(math.tau / long * math.cos(turn + k * 2.1), math.tau / long * math.sin(turn + k * 2.1), r.uniform(0, math.tau), high) for k in range(3)]

    def height(x, y):
        """Low where the player is, there it has to weigh on the town below it. Higher where the towers of the horizon reach into it"""
        out = math.hypot(x - 25000, y - 10000)
        far = max(0.0, out - 700000.0) / 450000.0
        return -14000.0 - 34000.0 * math.exp(-(out / 165000.0) ** 2) + sum(h * math.sin(u * x + v * y + p) for u, v, p, h in waves) - 170000.0 * far * far

    def shade(x, y):
        light = sum(math.exp(-1.3 * (((x - q[0]) / q[2]) ** 2 + ((y - q[1]) / q[3]) ** 2)) for q in BRIGHT)
        return min(1.0, max(0.0, 0.34 + 0.34 * math.sin(0.000031 * x + 1.7 * math.sin(0.000017 * y)) * math.sin(0.000037 * y + 1.3) + 0.7 * light))

    rings, sides = [0.0, 3500.0], 144
    while rings[-1] < 1150000.0:
        rings.append(rings[-1] * 1.075 + 1500.0)
    points = [(q * math.cos(math.tau * k / sides), q * math.sin(math.tau * k / sides)) for q in rings[1:] for k in range(sides)] + [(0.0, 0.0)]
    vertices, normals = [(x, y, height(x, y)) for x, y in points], []
    for x, y in points:
        dx, dy = (height(x + 2000, y) - height(x - 2000, y)) / 4000, (height(x, y + 2000) - height(x, y - 2000)) / 4000
        k = 1 / math.sqrt(dx * dx + dy * dy + 1)
        normals.append((dx * k, dy * k, -k))                                # it is seen from below
    triangles = [(len(points) - 1, k, (k + 1) % sides) for k in range(sides)]
    for i in range(len(rings) - 2):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            triangles += [(a, b, b + sides), (a, b + sides, a + sides)]
    return Far().surface(vertices, normals, triangles, [shade(x, y) for x, y in points])


def drop(seed, spots, detail=True):
    """A piece of the town that hangs from the next layer, houses with their roofs down. `spots`: x and y of every house in units of 60 m, how far its end is above the lowest one in m, how wide it
    is, 1 is 60 m. Origin at the lowest end. It goes up by DROP, far into the haze, and closes on its way, so nobody sees where it ends. The mist gets thicker upwards, so everything is stacked from
    pieces of 25 to 45 m, but only where a house steps back they differ: else it would look like the skin of a fir cone."""
    r, s = random.Random(seed), Far()
    a, ends = At(s), []
    for n, (x, y, low, wide) in enumerate(spots):
        x, y, low = 6000 * x + r.uniform(-500, 500), 6000 * y + r.uniform(-500, 500), 100.0 * low + 5000
        w, d = 6000 * wide * r.uniform(0.85, 1.15), 6000 * wide * r.uniform(0.7, 1.15)
        ends.append((x, y, low, w, d))
        z, grow, turn = low, r.uniform(0.34, 0.6), r.choice((0, 0, r.uniform(-5, 5)))
        while z < DROP:
            rise = (z - low) / 36000
            size = min(1.12, grow) + 0.5 * max(0.0, rise - 0.9)
            sx, sy, u, v = w * size * r.uniform(0.9, 1.1), d * size * r.uniform(0.9, 1.1), r.uniform(-0.12, 0.12) * w, r.uniform(-0.12, 0.12) * d
            floors, high = (r.randrange(1, 5), r.uniform(2500, 4400)) if rise < 1 else (2, r.uniform(6500, 8500))
            b = At(s, x + u, y + v, z, turn)
            for i in range(floors):                                         # one wall, in pieces for the mist
                k = 1.0 - 0.012 * (i % 2)
                b.box(0, 0, high * (i + 0.5), sx * k, sy * k, high + 40, size=3000)
            long = high * floors
            if rise < 1.1:
                if r.random() < 0.55:                                       # a terrace where it steps back, and what carries it
                    b.box(r.uniform(-0.1, 0.1) * sx, 0, r.uniform(-200, 300), sx * r.uniform(1.12, 1.5), sy * r.uniform(1.1, 1.4), r.uniform(260, 460), size=1800)
                for side in range(4):
                    c = b.at(0, 0, 0, 90 * side)
                    half, along = (0.5 * sx, sy) if side % 2 == 0 else (0.5 * sy, sx)
                    if r.random() < 0.42:                                   # a bay or the shaft of a lift. It goes on below its house or ends above
                        own, wide_, off = long * r.uniform(0.35, 1.0) + 1500, along * r.uniform(0.12, 0.4), r.uniform(-0.3, 0.3) * along
                        n_ = max(1, round(own / 4500))
                        for i in range(n_):
                            c.box(half + 0.02 * sx, off, r.uniform(-0.1, 0.0) * long + own * (i + 0.5) / n_, w * r.uniform(0.09, 0.1) + 700, wide_, own / n_ + 30, size=1400)
                    if detail and r.random() < 0.5:                         # pipes
                        for off in r.sample((-0.42, -0.34, -0.1, 0.05, 0.3, 0.38, 0.44), r.randrange(1, 4)):
                            m = (floors + 1) // 2
                            for i in range(m):
                                c.box(half + 60, off * along, long * (i + 0.5) / m, 330, 170, long / m + 30, size=300)
                    if detail and r.random() < 0.3:                         # a boom that lifts nothing any more, with its rope
                        out, up = r.uniform(2200, 6200), r.uniform(0.15, 0.85) * long
                        c.box(half + out / 2, 0.2 * along, up, out, 230, 300, size=330)
                        c.box(half + 0.5 * out, 0.2 * along, up + 0.21 * out, 1.05 * out, 90, 90, pitch=-23, size=200)
                        c.box(half + 0.94 * out, 0.2 * along, up - 0.5 * out, 70, 70, out, size=200)
            z, grow = z + long, grow + r.uniform(0.02, 0.24)
        kind = r.random()
        if kind < 0.45:                                                     # what hangs below a house: masts, thinner and thinner
            for _ in range(r.randrange(1, 3)):
                u, v, z, wide_ = r.uniform(-0.14, 0.14) * w, r.uniform(-0.14, 0.14) * d, low + 100, r.uniform(300, 700)
                for step in range(3):
                    long = r.uniform(900, 2100)
                    a.box(x + u, y + v, z - long / 2, wide_, wide_, long + 40, size=wide_)
                    z, wide_ = z - long, wide_ * 0.45
        elif kind < 0.8:                                                    # or a tank, or a cabin on legs
            a.box(x, y, low - 700, 0.2 * w, 0.24 * d, 1500, size=1500)
            for u, v in ((-0.07, 0.09), (0.08, -0.08)):
                a.box(x + u * w, y + v * d, low - 1900, 130, 130, 1200, size=200)
        if r.random() < 0.5:
            a.lamp(x + 0.05 * w, y, low - 260, 260, 260, 360, r.choice((0.35, 0.6, 1.0)), r.random() < 0.5)
    for _ in range(4 if detail else 2):                                     # somebody is awake up there too, but only a few
        x, y, low, w, d = r.choice(ends)
        side = r.randrange(4)
        slits(At(s, x, y, 0, 90 * side).at(0.62 * (w if side % 2 == 0 else d), 0, low + r.uniform(5000, 22000)), r, r.randrange(2, 5), -0.25 * w, 1200, wide=190, power=(0.05, 0.08, 0.12), deep=0.5 * w)
    near = [(p, q) for i, p in enumerate(ends) for q in ends[i + 1:] if math.dist(p[:2], q[:2]) < 15000]
    for p, q in r.sample(near, min(len(near), 9 if detail else 3)):         # ways and ropes from one to the next
        z0 = max(p[2], q[2]) + r.uniform(1500, 14000)
        turn, long = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), math.dist(p[:2], q[:2])
        if r.random() < 0.4 or not detail:
            At(s, *p[:2], z0, turn).box(long / 2, 0, 0, long, 520, 620, size=620)
        else:
            z1, sag = max(p[2], q[2]) + r.uniform(500, 12000), r.uniform(1500, 6000)
            for shift in (0, 420):
                a.path([(p[0] + (q[0] - p[0]) * i / 8 + shift, p[1] + (q[1] - p[1]) * i / 8 + shift, z0 + (z1 - z0) * i / 8 - (sag + shift) * (1 - (i / 4 - 1) ** 2)) for i in range(9)], 45, 4, size=170)
    return s


# x, y, how high its end is in m, how wide
DROPS = dict(
    A=((0, 0, 0, 1.25), (1.2, 0.35, 95, 0.9), (-1.15, 0.2, 60, 1.0), (0.2, 1.2, 150, 1.1), (-0.2, -1.2, 40, 0.75), (1.0, -1.0, 170, 1.0), (-1.3, -1.1, 210, 1.1), (-1.2, 1.4, 130, 0.7), (1.5, 1.5, 230, 0.9), (2.3, -0.2, 190, 0.8)),
    B=((0, 0, 60, 1.0), (1.1, 0.1, 0, 0.6), (2.1, 0.2, 90, 1.2), (3.3, -0.1, 30, 0.9), (-1.2, 0.15, 140, 1.3), (-2.4, 0.0, 85, 0.8), (-3.3, 0.3, 190, 1.0), (0.5, 1.1, 200, 1.2), (-0.9, -1.1, 170, 0.9), (2.4, -1.1, 210, 1.1), (4.4, 0.3, 200, 1.0)),
    C=((0, 0, 0, 1.6), (1.5, 0.3, 120, 1.0), (-1.4, -0.4, 90, 1.1), (0.3, 1.5, 200, 1.2), (-0.3, -1.4, 170, 0.8)),
    D=((0, 0, 40, 0.9), (1.2, 0.2, 130, 1.2), (2.4, -0.1, 0, 0.7), (-1.3, 0.1, 100, 1.4), (-2.7, 0.3, 20, 0.8), (3.5, 0.2, 170, 1.2), (0.3, 1.1, 180, 1.1)),
    E=((0, 0, 0, 0.8), (0.9, 0.5, 60, 0.9), (-0.7, 0.9, 210, 1.3), (-0.9, -0.6, 150, 1.0), (0.8, -1.0, 230, 1.2)),
)


def below():
    """The bottom of the canyon between the roofs, from 20 m down: ways across, roofs of houses that end in the mist, cables. The sea of mist begins 58 m down, so the lowest are only an
    outline. The two fronts are at x = +-1300 and reach from y = -2000 to 2100, origin in the middle between them at the height of the roof one stands on."""
    r, s = random.Random(131), Far()
    a = At(s)
    for y, z, wide, turn in ((1500, -2300, 420, 2), (-1200, -3600, 300, -7), (300, -4600, 640, 5)):        # ways across
        b = At(s, 0, y, z, turn)
        b.box(0, 0, -30, 2900, wide, 60, size=wide)
        for side in (-1, 1):
            b.box(0, side * wide * 0.4, -95, 2900, 26, 70, size=70)
            rail_run(b.at(0, 0, 0), -1400, side * (wide / 2 - 8), 1400, side * (wide / 2 - 8), 300)
        for x in (-1000, 1000):
            b.box(x, 0, -330, 60, wide * 0.8, 700, pitch=38 if x < 0 else -38, size=60)
    a.box(-400, 1490, -2190, 500, 300, 220, size=220).lamp(-140, 1490, -2200, 12, 60, 70, 0.7)
    a.lamp(700, -1300, -3560, 40, 40, 60, 0.8).lamp(-500, 300, -4400, 40, 40, 60, 0.8)
    for x, y, top, w, d in ((-350, 300, -5150, 1500, 2100), (560, -2500, -5650, 1400, 1900), (-250, -5300, -5400, 2000, 1700), (250, 3400, -5800, 1700, 1500), (900, 900, -6050, 1200, 2300), (-700, -2600, -6150, 1300, 1700)):
        for k in range(12):                 # pieces, for the mist
            a.box(x, y, top - 350 - 700 * k, w - 30 * (k % 2), d - 30 * (k % 2), 710, size=700)
        a.box(x, y, top + 22, w + 40, 60, 44, size=60).box(x + w / 2, y, top + 20, 40, d + 40, 40, size=60).box(x - w / 2, y, top + 20, 40, d + 40, 40, size=60)
        for _ in range(4):
            u, v, h = r.uniform(-0.38, 0.38) * w, r.uniform(-0.38, 0.38) * d, r.uniform(90, 330)
            a.box(x + u, y + v, top + h / 2, r.uniform(120, 420), r.uniform(120, 420), h, size=150)
        a.tube(x + 0.3 * w, y - 0.3 * d, top + 200, 60, 400, 10, size=120)
    simple_house(a.at(-420, 200, -5150, 270))
    simple_house(a.at(-300, -5200, -5400, 200))
    for y, z, drop, thick in ((800, -1500, 600, 9), (760, -1540, 700, 7), (-1700, -2900, 900, 11), (-1790, -2880, 760, 8), (1900, -3300, 500, 9)):        # cables from front to front
        a.path([(-1300 + 260 * i, y + 20 * math.sin(i), z - drop * (1 - ((i - 5) / 5) ** 2)) for i in range(11)], thick, 5, size=2 * thick + 6)
    for x, y in ((-1190, -600), (1180, -3900), (1190, 600)):      # and pipes that go down
        for k in range(5):
            a.tube(x, y, -2600 - 900 * k, 70, 910, 10, size=140)
    return s


def hatch():
    """In a roof, 170 x 150: a frame, two lids with ribs, grips and a lock. For M_Metal"""
    s = Shape()
    for y in (-78, 78):
        s.box(0, y, 5, 176, 12, 14, size=14, bevel=1)
    for x in (-83, 83):
        s.box(x, 0, 5, 12, 143, 14, size=14, bevel=1)
    for side in (-1, 1):
        s.box(side * 38.6, 0, 7, 75.5, 142, 3, size=70, bevel=0.6)
        for y in (-46, 0, 46):
            s.box(side * 38.6, y, 9.4, 64, 5, 3, size=6, bevel=0.5)
        for y in (-52, 52):
            s.tube(side * 76, y, 10, 2.6, 18, 10, roll=90, size=6)
        s.path([(side * 12, -14, 8.5), (side * 12, -13, 14), (side * 12, 13, 14), (side * 12, 14, 8.5)], 1.2, 8)
    return s.box(0, 24, 10.5, 16, 9, 5, size=8, bevel=0.6), Shape().box(0, 0, 5, 178, 168, 14)


def hanging():
    """A tower that hangs from the layer above instead of standing on something, 1180 m long. Origin where it begins, its houses and terraces are built from top to bottom."""
    r, s = random.Random(44), Far()
    a = At(s)
    z = 0.0
    while z < HANGING - 9000:
        high = r.uniform(3200, 6400)
        w = 13500 - 8600 * (z / HANGING) ** 0.8
        a.box(r.uniform(-0.05, 0.05) * w, r.uniform(-0.05, 0.05) * w, -z - high / 2 + 1500, w * r.uniform(0.88, 1.06), w * 0.84 * r.uniform(0.9, 1.08), high + 60, size=4000)
        if r.random() < 0.6:
            side = r.randrange(4)
            At(s, turn=90 * side).box(w * 0.5, r.uniform(-0.2, 0.2) * w, -z - high * 0.5, w * 0.34, w * r.uniform(0.24, 0.5), high * r.uniform(0.5, 1.5), size=2000)
        z += high
    for up, wide in ((41000, 17500), (72500, 14500), (97000, 10500)):                   # terraces, held from above
        a.box(0, 0, -up, wide, wide * 0.86, 620, size=1500).box(0, 0, -up + 420, wide - 500, 60, 200, size=200)
        for k in range(4):
            b = At(s, turn=90 * k)
            for side in (-1, 1):
                b.box(wide * 0.36, side * wide * 0.3, -up + 2600, 260, 260, 5200, size=260)
        for x, y in ((-0.34, 0.28), (0.3, -0.3)):
            a.box(x * wide, y * wide, -up - 900, wide * 0.2, wide * 0.16, 1500, size=1500)
    for x, y, long, wide in ((0, 0, 13500, 2300), (1700, 900, 8200, 1300), (-1500, -700, 10200, 1000), (300, -1700, 6000, 800)):         # its end
        for k in range(3):
            a.box(x, y, -HANGING + 11000 - long * (k + 0.5) / 3, wide * (1 - 0.24 * k), wide * (1 - 0.24 * k), long / 3 + 40, size=1000)
    a.box(0, 0, -HANGING - 3600, 260, 260, 3800, size=260).lamp(0, 0, -HANGING - 5700, 420, 420, 560, 1.0)
    for up, side, n in ((108500, 1, 4), (101000, 0, 3), (88500, 1, 5), (80500, 2, 3), (64000, 1, 4), (57000, 0, 5), (33000, 1, 6), (22000, 2, 4)):      # 1 looks at the roofs
        w = 13500 - 8600 * (up / HANGING) ** 0.8
        slits(At(s, turn=90 * side).at(w * (0.56 if side % 2 == 0 else 0.48), 0, -up), r, n, -0.2 * w, 1900, wide=230, deep=2400)
    return s


KITE_TOP, KITE_CROSS, KITE_LOW, KITE_WIDE = 66.0, 14.0, -66.0, 53.0         # its corners: heights, and half its width at the height of the cross stick
KITE_BOW = 7.0                                      # so far the ends of the cross stick are bent back


def kite_cloth(s, columns=26, rows=38):
    """Sewn out of four pieces and tied to two sticks in front of it. The wind has stretched it: between the sticks it bulges to the back, and folds run into its corners"""
    def point(u, v):
        t, z = 2 * u - 1, KITE_TOP - 0.4 + (KITE_LOW - KITE_TOP + 0.8) * v
        far = (KITE_TOP - z) / (KITE_TOP - KITE_CROSS) if z > KITE_CROSS else (z - KITE_LOW) / (KITE_CROSS - KITE_LOW)
        a = abs(t)
        y = t * far * KITE_WIDE * (1 - 0.05 * math.sin(math.pi * far))          # the cord in its hem pulls the edges in a little
        free = 1 - math.exp(-((z - KITE_CROSS) / 15) ** 2)
        belly = -7.5 * free * far ** 0.6 * math.sin(math.pi * min(a, 1.0) ** 0.85)
        folds = 1.1 * free * math.sin(4.5 * math.pi * a + 0.06 * z + (0.8 if t > 0 else 0)) * a * (1.2 - far) + 0.45 * math.sin(0.42 * z + 5 * a + 2 * t) * a * (1 - 0.6 * a)
        hem = 0.7 * a ** 7 * math.sin(0.36 * z + t)
        return -KITE_BOW * (y / KITE_WIDE) ** 2 + belly + folds + hem, y, z
    s.sheet(columns, rows, point, size=1000.0, thick=0.25, up=(1.0, 0.0, 0.0))
    for side in (0, 1):                             # the cord in the hem
        s.path([point(side, i / 24) for i in range(25)], 0.42, 6, size=30)


def kite_bow(s, x, y, z, turn, size=1.0):
    """A strip of cloth, tied into its tail"""
    with s.at(x, y, z, yaw=turn, scale=size):
        for side in (-1, 1):
            def wing(u, v, side=side):
                high = 0.9 + 3.6 * v ** 0.8
                return (1.3 * math.sin(2.2 * math.pi * (u - 0.5)) * (1 - 0.5 * v) + 1.6 * side * v * v, side * (0.6 + 9.4 * v - 0.7 * v * v * math.cos(math.pi * (u - 0.5))),
                        (2 * u - 1) * high - 2.4 * v * v + 0.4 * math.sin(5 * v + u))
            s.sheet(6, 6, wing, size=20, thick=0.2, up=(1.0, 0.0, 0.0))
        s.pad(0, 0, 0, 1.9, 2.2, 2.6, puff=0.8, columns=5, size=20)


KITE_TAIL = [(1, 0, -65), (4, 3, -77), (-3, -4, -91), (4, 2, -106), (0, 0, -120)]


def kite():
    """Caught in the opening above the stairs, a long way from any wind: the cloth with the bows of its tail. Origin in the middle of its cloth, it looks along +X"""
    s = Round()
    kite_cloth(s)
    for (x, y, z), turn in zip(KITE_TAIL[1:], (20, -34, 55, -8)):
        kite_bow(s, x, y, z, turn)
    return s


def kite_sticks():
    """Same origin as the cloth, for wood"""
    s = Round()
    s.path([(0.9, 0, KITE_LOW - 2.5), (1.1, 0, KITE_CROSS), (0.9, 0, KITE_TOP + 2.5)], 0.8, 8, size=20)
    s.path([(2.3 - KITE_BOW * (y / KITE_WIDE) ** 2, y, KITE_CROSS) for y in (-55, -42, -28, -14, 0, 14, 28, 42, 55)], 0.7, 8, size=20)
    return s


def kite_line():
    """Same origin as the cloth, for rope: what ties the sticks, the bridle, the line up to KITE above it and the cord of its tail"""
    s = Round()
    for turn in (-1, 1):                            # lashed crosswise where the sticks meet
        for k in range(3):
            o = 0.55 * (k - 1)
            s.path([(1.6 + 1.9 * math.cos(q), turn * 1.35 * math.sin(q) + o, KITE_CROSS + 1.35 * math.sin(q) - turn * o) for q in (math.tau * i / 10 for i in range(11))], 0.28, 5, size=10)
    ring = 13.0, 0.0, 60.0
    for z in (40.0, -18.0):
        s.path([(2.0, 0, z), (0.5 * (2 + ring[0]) - 0.4, 0, 0.5 * (z + ring[2]) - 0.8), ring], 0.3, 5, size=20)
        s.path([(1.0 + 1.3 * math.cos(q), 1.3 * math.sin(q), z) for q in (math.tau * i / 8 for i in range(9))], 0.35, 5, size=10)
    s.path([ring, (6, 1, 96), (0, 0, 150), (1.5, -1, 380), (0, 0, KITE)], 0.42, 5, size=20)
    s.path(KITE_TAIL, 0.4, 5, size=20)
    return s


# --- The way over the roofs ------------------------------------------------------------------------------------

# The bridge over the canyon is broken. A crane has held the last plate of the roof ever since, 128 cm too low and a little crooked. It turns around CRANE and lays it into the gap
PLATE = (7868.0, 560.0, -128.0, 9.0, 3.5)       # where it hangs: x, y, its top from the roof, yaw, pitch
GAP = (10600.0, -2200.0)                        # and where it is missing
CRANE_TURN = 81.0                               # so much the arm turns. The plate then lies exactly across the gap
ROOF = 3500.0                                   # height of the roof in the coordinates of the place, TOP in place_dawn.py
CRANE_HIGH = 3100.0                             # the arm, from the roof: free of the mast and its lamp
CRANE_PART = 640.0                              # one piece of its tower
YOKE = 430.0                                    # the beam that carries the plate, from the roof, while it still lies on its two trestles
HOOK = 640.0                                    # from there up to the hook


def crane_axis():
    """The one point around which PLATE gets to GAP with a turn of CRANE_TURN"""
    c, s = math.cos(math.radians(CRANE_TURN)), math.sin(math.radians(CRANE_TURN))
    x, y = GAP[0] - (PLATE[0] * c - PLATE[1] * s), GAP[1] - (PLATE[0] * s + PLATE[1] * c)
    d = 2 - 2 * c
    return ((1 - c) * x - s * y) / d, (s * x + (1 - c) * y) / d


CRANE = crane_axis()
CRANE_REACH = math.dist(CRANE, PLATE[:2])
CRANE_YAW = math.degrees(math.atan2(PLATE[1] - CRANE[1], PLATE[0] - CRANE[0]))


def crane_mast():
    """One piece of the tower, 2.2 m wide, from z = 0 up"""
    s, w, n = Shape(), 100, 4
    for sx in (-1, 1):
        for sy in (-1, 1):
            s.box(sx * w, sy * w, CRANE_PART / 2, 16, 16, CRANE_PART, size=40, bevel=1.5).box(sx * w, sy * w, 6, 26, 26, 12.4, size=20)
    step = CRANE_PART / n
    for k in range(4):
        a = At(s, turn=90 * k)
        for i in range(n):
            z = step * i + 9
            a.box(w + 0.3 * (k % 2), 0, z, 9, 2 * w - 14, 9, size=14)
            up = 1 if (i + k) % 2 else -1
            a.path([(w, -up * (w - 8), z + 5), (w, up * (w - 8), z + step - 6)], 3.6, 6, size=12)
    for i in range(20):                         # rungs inside, for whoever had to go up there
        s.box(-w + 22, 0, 16 + 32 * i, 3, 40, 3, size=4)
    return s.box(-w + 22, -20, CRANE_PART / 2, 4, 4, CRANE_PART, size=8).box(-w + 22, 20, CRANE_PART / 2, 4, 4.2, CRANE_PART, size=8)


def crane_arm():
    """What turns on top of the tower: the arm along +X, its counterweight, the cabin. Origin on the axis, at the lower edge of the arm"""
    s, long, back, bay = Shape(), 3500, -1240, 170
    s.tube(0, 0, -44, 128, 40, 20, size=90).tube(0, 0, -16, 112, 22, 20, size=60).box(0, 0, 24, 236, 236, 52, size=200, bevel=3)
    for sy in (-1, 1):
        s.box((back + 160) / 2 - 60, sy * 74, 21, 160 - back - 120, 15, 30, size=60).box(long / 2 + 50, sy * 62, 7, long - 100, 13, 14, size=30)
        s.path([(-52, sy * 52, 44), (-10, sy * 6, 640)], 9, 8, size=40).path([(66, sy * 52, 44), (10, sy * 6, 640)], 9, 8, size=40)
        for x in (-640, 0):
            s.box(x - 200, sy * 96, 92, 560, 4, 4, size=8).box(x - 200, sy * 96, 56, 560, 4, 4.2, size=8)
        for i in range(9):
            s.box(back + 140 + 130 * i, sy * 96, 66, 4, 4, 60, size=8)
    s.box((back + 100) / 2, 0, 38, 100 - back - 120, 180, 4, size=100)          # a floor of grates
    top = 150
    s.box(long / 2 + 40, 0, top, long - 190, 14, 14, size=30)
    n = int((long - 200) // bay)
    for i in range(n):
        x = 130 + bay * i
        s.box(x, 0, 6.6, 8, 122, 8, size=14)
        for sy in (-1, 1):
            s.path([(x, sy * 60, 12), (x + bay / 2, sy * 2, top - 5), (x + bay, sy * 60, 12)], 3.4, 5, size=12)
        s.path([(x, -58 if i % 2 else 58, 7), (x + bay, 58 if i % 2 else -58, 7)], 2.6, 5, size=9)
    s.box(0, 0, 640, 44, 34, 26, size=40)
    for x, y, z in ((1500, 0, top + 6), (long - 420, 0, top + 6), (back + 170, 60, 40), (back + 170, -60, 40)):                 # stays
        s.path([(12 if x > 0 else -12, 0.1 * y, 646), (x, y, z)], 3.2, 6, size=14)
    for i in range(4):                                                          # the weights, one is thinner
        s.box(back + 70 + 68 * i, 0, -54 - 6 * (i % 2), 60 if i != 2 else 34, 196 + 5 * (i % 2), 200 - 16 * (i % 3), size=120, bevel=3)
    s.box(-560, 10, 96, 190, 120, 112, size=110, bevel=3).tube(-400, 0, 92, 46, 150, 16, roll=90, size=70).box(-400, 0, 58, 40, 172, 40, size=40)         # winch and drum
    x, y = 210, -150                                                            # the cabin hangs beside the arm. Nobody sits in it
    s.box(x, y, -8, 170, 130, 8, size=80).box(x, y, -198, 176, 136, 10, size=80).box(x - 78, y, -103, 8, 126, 184, size=80)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        s.box(x + 82 * sx, y + 61 * sy, -103, 8, 8, 186, size=16)
    s.box(x + 82, y, -150, 6, 118, 5, size=10).box(x, y - 62, -150, 156, 5, 5.4, size=10).box(x + 8, y + 62, -103, 150, 5, 182, size=60)
    s.box(x - 20, y, -160, 40, 44, 60, size=40, bevel=3).box(x - 42, y, -108, 8, 44, 60, size=30, bevel=2).box(x + 58, y, -158, 22, 70, 60, size=30, bevel=2)
    for k in range(2):
        s.path([(x + 54, y - 16 + 32 * k, -130), (x + 40, y - 16 + 32 * k, -104)], 1.6, 6, size=4)
    a = CRANE_REACH                                                             # the trolley, the rope runs through it
    s.box(a, 0, -16, 120, 150, 14, size=60, bevel=2).box(a, 0, 6, 26, 112, 34, size=30)
    for sy in (-1, 1):
        s.box(a, sy * 71, -2, 104, 7, 40, size=30)
        s.tube(a - 34, sy * 12, -34, 22, 7, 14, roll=90, size=20).tube(a + 34, sy * 12, -34, 22, 7, 14, roll=90, size=20)
    return s.box(long - 40, 0, 60, 20, 130, 110, size=60)


def crane_load():
    """What hangs on the rope: hook, two stays, the clamp around the beam and four ropes down to the plate. The beam itself is SM_Truss. Origin in the middle of the beam above the plate"""
    s = Shape()
    s.box(0, 0, -16, 120, 100, 48, size=60, bevel=2).box(0, 0, 18, 46, 116, 26, size=40, bevel=2)
    for side in (-1, 1):
        s.box(side * 48, 0, 26, 12, 108, 126, size=40, bevel=1.5)
        s.path([(side * 560, 0, 70), (side * 9, 0, HOOK - 34)], 2.6, 6, size=8).box(side * 560, 0, 34, 22, 92, 96, size=40, bevel=1.5)
    s.box(0, 0, HOOK - 30, 34, 30, 60, size=40, bevel=3).tube(0, 0, HOOK + 20, 30, 16, 16, roll=90, size=40).box(0, 0, HOOK + 16, 70, 34, 74, size=50, bevel=4)
    x, y, top, yaw, pitch = PLATE
    t = math.radians(yaw)
    for dx, dy in ((-185, -190), (190, -190), (185, 190), (-190, 190)):
        a = dx * math.cos(t) - dy * math.sin(t), dx * math.sin(t) + dy * math.cos(t), top - 30 + dx * math.sin(math.radians(pitch)) - YOKE
        s.path([a, (0.12 * dx, 0.12 * dy, -36)], 1.9, 6, size=6)
    return s


def crane_rope():
    """Two ropes from the hook up. They are longer than the way to the arm, see ROPE_CODE. Origin at the hook"""
    s, long, n = Shape(), CRANE_HIGH - YOKE - HOOK + 60, 44
    for side in (-1, 1):
        s.path([(0, side * 12, 30 + long * i / n) for i in range(n + 1)], 2.2, 5, size=8)
    return s


ROPE_CODE = 'return float3(0.0, 0.0, min(0.0, Top - Place.z));'                 # whatever is above the arm lies on the drum


def rope_material(name, top):
    """M_Cable, but nothing of it is above `top`, a height in the map: so the rope gets shorter while the hook goes up"""
    mat = material(name, (0.045, 0.047, 0.050), 0.6, 0.3)

    def node(cls, x, y, **values):
        n = mel.create_material_expression(mat, cls, x, y)
        for key, value in values.items():
            n.set_editor_property(key, value)
        return n

    place = node(unreal.MaterialExpressionTruncateLWC, -1500, 2000)
    mel.connect_material_expressions(node(unreal.MaterialExpressionWorldPosition, -1700, 2000, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS), '', place, '')
    cut = custom(node, ROPE_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3, Place=(place, ''), Top=(node(unreal.MaterialExpressionConstant, -1500, 2200, r=top), ''))
    if not mel.connect_material_property(cut, '', unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
        raise RuntimeError(f'{name}: the cut was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


GREY_WOOD = '''
float3 broad = Texture2DSample(Clouds, CloudsSampler, UV * float2(0.35, 5.0)).rgb, fine = Texture2DSample(Clouds, CloudsSampler, UV * float2(1.1, 23.0) + 0.37).rgb;
return lerp(float3(0.052, 0.045, 0.038), float3(0.152, 0.136, 0.116), saturate(0.5 + 1.9 * (broad.r - 0.5) + 1.3 * (fine.g - 0.5))) * lerp(0.72, 1.1, Instance);
'''


def grey_wood(name):
    """Wood that stood in the wind for longer than anybody can remember. Its grain runs along the UVs like that of M_Wood"""
    mat, node = new_material(name, used_with_instanced_static_meshes=True)
    clouds = lib.load_asset('/Game/Stratum/Textures/T_Noise')
    if not clouds:
        raise RuntimeError('T_Noise is missing. Run build_textures.py first.')
    color = custom(node, GREY_WOOD, unreal.CustomMaterialOutputType.CMOT_FLOAT3, UV=(node(unreal.MaterialExpressionTextureCoordinate, -900, 150), ''),
                   Instance=(node(unreal.MaterialExpressionPerInstanceRandom, -900, 350), ''),
                   Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 450, texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
    if not (mel.connect_material_property(color, '', unreal.MaterialProperty.MP_BASE_COLOR)
            and mel.connect_material_property(node(unreal.MaterialExpressionConstant, -300, 300, r=0.88), '', unreal.MaterialProperty.MP_ROUGHNESS)):
        raise RuntimeError(f'{name}: something was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


CAGE = 155.0                                    # half its width


def cage():
    """Climbs up the tower of the crane, which stands at its +X side. One comes in from -Y and goes out to -X. Origin on its floor"""
    s, c, w = Shape(), Shape(), CAGE
    s.box(0, 0, -5, 2 * w, 2 * w, 10, size=150, bevel=1).box(0, -80, -15, 2 * w - 20, 12, 12, size=30).box(0, 80, -15, 2 * w - 20, 12, 12, size=30)
    c.box(0, 0, -6, 2 * w, 2 * w, 12)
    for sx in (-1, 1):
        for sy in (-1, 1):
            s.box(sx * (w - 5), sy * (w - 5), 124, 10, 10, 248, size=40, bevel=1)
            c.box(sx * (w - 5), sy * (w - 5), 124, 10, 10, 248)
    for sy in (-1, 1):
        s.box(0, sy * (w - 5), 252, 2 * w, 10.4, 10, size=30, bevel=1)
    for sx in (-1, 1):
        s.box(sx * (w - 5), 0, 252.6, 10.2, 2 * w - 20, 9, size=30, bevel=1)
    for k in range(9):                                                          # a roof of grating
        s.box(-w + 22 + 33 * k, 0, 259, 5, 2 * w - 8, 4, size=10)
    for k, z in enumerate((38, 74, 110)):
        s.box(0, w - 5, z, 2 * w - 20, 5, 5 + 0.2 * k, size=20).box(w - 5, 0, z, 5, 2 * w - 20, 5.1 + 0.2 * k, size=20)
    s.box(0, w - 5, 9, 2 * w - 20, 3, 18, size=18).box(w - 5, 0, 9, 3, 2 * w - 20, 18.4, size=18)
    c.box(0, w - 4, 55, 2 * w - 20, 8, 110).box(w - 4, 0, 55, 8, 2 * w - 20, 110)
    s.box(-60, w - 7, 122, 34, 5, 46, size=20, bevel=1).box(-60, w - 4, 60, 9, 4, 120, size=12)                                    # for the button
    s.box(w - 24, -84, 34, 38, 84, 58, size=50, bevel=3).tube(w - 24, -84, 74, 15, 30, 12, size=20).box(w + 6, -84, 40, 16, 50, 34, size=30)         # its engine
    for y in (-84, 84):
        for z in (30, 220):
            s.box(w + 4, y, z, 12, 30, 40, size=20, bevel=1)
    return s, c


def stub(torn=9):
    """What is left of the bridge on either side, along +X, 2.9 m. The plate comes to lie on its shelf"""
    r, s, c = random.Random(torn), Shape(), Shape()
    long, w = 288, 140
    s.box(long / 2, 0, -3, long, 2 * w, 6, size=100).box(long / 2, 0, -9, long - 6, 2 * w - 16, 6.4, size=60)
    for sy in (-1, 1):
        s.box(long / 2 - 3, sy * 118, -46, long - 8, 14, 84, size=60, bevel=1.5).box(long / 2 - 2, sy * (w - 3), 6, long - 4, 5, 12, size=12)
        for h in (38, 74, 110):
            s.box(long / 2 - 14, sy * (w - 3), h, long - 28, 5, 5, size=20)
        for x in (4, 132, 258):
            s.box(x, sy * (w - 3), 55, 5.4, 6, 109, size=12)
        s.path([(long - 28, sy * (w - 3), 110), (long - 10, sy * (w + 4), 108), (long + 2, sy * (w + 20), 92), (long + 4, sy * (w + 30), 70)], 2.4, 6, size=6)       # the rail bent outwards
        c.box(long / 2 - 14, sy * (w - 3), 55, long - 28, 8, 110)
        s.path([(-2, sy * 118, -190), (long - 40, sy * 118, -96)], 6, 8, size=20)                                                                              # what carries it
        s.box(long / 2 + 20, sy * 118, -106, long + 40, 22, 13, size=30)                                                                                       # and the shelf
    s.box(long + 16, 0, -106.4, 34, 300, 12.4, size=40)
    for x in (30, 150, 262):
        s.box(x, 0, -40, 9, 224, 60, size=24)
    for i in range(7):                                                          # its rods broke
        y = -110 + 36 * i + r.uniform(-8, 8)
        s.path([(long - 30, y, -13), (long - 4, y + r.uniform(-5, 5), -16), (long + 1, y + r.uniform(-9, 9), -26 - r.uniform(0, 30))], 1.1, 5, size=3)
    c.box(long / 2, 0, -8, long, 2 * w, 16).box(long + 16, 0, -106, 34, 300, 12)
    return s, c


def torn():
    """A piece of the bridge that broke out of it, 4.6 m along +X. Its first end still holds on"""
    r, s = random.Random(12), Shape()
    long, w = 460, 140
    for i in range(23):                         # its grating, piece by piece, some of it is gone
        if i not in (7, 15, 16, 21):
            s.box(12 + 20 * i, r.uniform(-3, 3), -3 + r.uniform(-1, 1), 13, 2 * w - (0 if i < 17 else r.uniform(20, 120)), 5, yaw=r.uniform(-2, 2), size=13)
    for sy in (-1, 1):
        s.box(long / 2, sy * 118, -30, long, 11, 50, size=40, bevel=1.5)
        s.path([(0, sy * (w - 4), 108), (150, sy * (w - 2), 104), (260, sy * (w + 16), 84), (400, sy * (w + 8), 30)], 2.5, 6, size=8)
        for x in (60, 190, 320):
            s.path([(x, sy * (w - 6), -2), (x + 4, sy * (w + 4), 60), (x + 10, sy * (w + 8 if x > 200 else w - 2), 108 - 0.12 * x)], 2.6, 5, size=6)
    for x in (40, 210, 390):
        s.box(x, 0, -28, 8, 224, 40, size=20)
    for i in range(8):
        y = r.uniform(-120, 120)
        s.path([(long - 10, y, -10), (long + r.uniform(20, 50), y + r.uniform(-16, 16), -14), (long + r.uniform(50, 90), y + r.uniform(-40, 40), -44)], 1.1, 5, size=3)
    return s


def house_front(seed, wide_street):
    """Fourteen floors of a house, 10 m wide, for the streets between the roofs. Faces +X, origin at the middle of its upper edge. Only the one for `wide_street` has balconies"""
    r, s, l, glass = random.Random(seed), Shape(), Far(), Shape()
    a, panes = At(s, lamps=l), At(glass)
    w, high, bays = 1000.0, 330.0, 4
    for i in range(14):
        z = -high * i
        a.box(-41, 0, z - high / 2, 12, w - 2, high + 1, size=600).box(-20, 0, z - 85, 40, w, 170, size=300)
        for k in range(bays + 1):
            y, thick = -w / 2 + w * k / bays, 124 if 0 < k < bays else 62
            a.box(-22, y - math.copysign(31, y) * (abs(y) > 499), z - 250, 38, thick, 162, size=200)
        for k in range(bays):
            y, q = -w / 2 + w * (k + 0.5) / bays, r.random()
            if q < 0.34:                        # shut, some of them badly
                a.box(-18, y + r.uniform(-3, 3), z - 250, 5, 122, 156, size=60)
                for h in (-50, 0, 50):
                    a.box(-14, y, z - 250 + h, 5, 116, 5, size=6)
            else:
                a.box(-30, y, z - 250, 5, 5, 160, size=8).box(-30, y, z - 224, 4.6, 124, 5, size=8)
                if q > 0.93:
                    a.lamp(-34.5, y + 31, z - 251, 1, 56, 150, r.uniform(0.020, 0.075))
                for side in (-1, 1) if q <= 0.93 else (-1,):        # without them the wall behind shows its plaster
                    panes.box(-33.4, y + side * 31, z - 250, 1.2, 60, 158, yaw=side * 0.25, size=30)
            if r.random() < 0.7:
                a.box(3, y, z - 328, 20, 138, 6, size=16)
            if wide_street and r.random() < 0.16 and i:
                a.box(48, y, z - 336, 96, 200, 11, size=90)
                for h in (30, 62, 94):
                    a.box(92, y, z - 336 + h, 4, 196, 4, size=10).box(48, y - 96, z - 336 + h, 92, 4, 4, size=10).box(48, y + 96, z - 336 + h, 92, 4, 4, size=10)
            elif r.random() < 0.13:
                a.box(16, y + r.choice((-22, 22)), z - 132, 34, 72, 46, size=46).box(34, y, z - 158, 4, 150, 4, size=8)
        if i % 2 == 0:
            for y in (-388, 262):
                a.tube(9, y + 6 * (i % 4), z - high, 6, 2 * high, 8, size=14)
    for y0, z0, y1, z1 in ((-388, -700, 262, -640), (-120, -1480, 262, -1700)):
        a.path([(4, y0 + (y1 - y0) * t / 6, z0 + (z1 - z0) * t / 6 - 40 * math.sin(math.pi * t / 6)) for t in range(7)], 2, 5, size=5)
    return s, l, glass


ATTIC = (1200.0, 460.0, 460.0)                  # length along +X, half its width, height of the ridge


def attic_slope(y):
    return ATTIC[2] - (ATTIC[2] - 92) * abs(y) / 480


def attic():
    """A loft one walks through, along +X: in at a door, out at a window without its casement. All of wood, SM_Dawn_Attic_Roof lies on it. Origin at the sill of the door"""
    r, s, c = random.Random(21), Shape(), Shape()
    long, w, ridge = ATTIC
    lean = math.degrees(math.atan2(ridge - 92, 480))
    along = 480 / math.cos(math.radians(lean))
    at, i = -w + 4, 0
    while at < w - 8:                           # the floor
        wide = min(r.uniform(24, 34), w - 4 - at)
        s.box(long / 2 + r.uniform(-1, 1), at + wide / 2, 1.2 + r.uniform(-0.5, 0.5), long - 4, wide - 0.9, 2.6, size=wide)
        at, i = at + wide, i + 1
    for side in (-1, 1):
        s.box(long / 2, side * (w - 5), 50, long, 9, 100, size=80)
        c.box(long / 2, side * (w - 5), 50, long, 10, 100)
        n = 11                                  # boards on the rafters. Two of them are missing: there one sees the layer above
        for k in range(n):
            d = along * (k + 0.5) / n + 6
            y, z = d * math.cos(math.radians(lean)), ridge - d * math.sin(math.radians(lean)) + 9
            for part, (x0, x1) in enumerate(((-24, 470), (474, 860), (864, long + 24))):
                if side == 1 and part == 1 and k in (4, 5):
                    x0 = 700
                s.box((x0 + x1) / 2, side * y, z + 0.8 * (part % 2), x1 - x0, along / n - 1.3, 2.4, roll=side * lean, size=along / n)
        c.box(long / 2, side * 240, (ridge + 92) / 2 + 10, long + 48, along, 5, roll=side * lean)
        for k in range(12):                     # rafters
            s.box(28 + 104 * k, side * 236, (ridge + 95) / 2 - 4, 9, along - 8, 15, roll=side * lean, size=15)
        s.box(long / 2, side * 262, attic_slope(262) - 22, long - 2, 12, 16, size=16)
        for k in (1, 6, 10):                    # posts below it, beside the way
            s.box(28 + 104 * k, side * 262, (attic_slope(262) - 30) / 2, 12.5, 12.5, attic_slope(262) - 30, size=13, bevel=1)
            c.box(28 + 104 * k, side * 262, 120, 13, 13, 240)
    for k in (1, 4, 6, 8, 10):                  # ties
        s.box(28 + 104 * k + 10, 0, 292 + 0.6 * k, 7, 470, 14, size=14)
    s.box(long / 2, 0, ridge - 12, long, 7, 20, size=20)
    for x, half, low, high in ((5, 72, 0, 234), (long - 5, 86, 25, 262)):       # the gables, board by board, with the door and the window
        out = -1 if x < 100 else 1
        for k in range(30):
            y = -w + 2 * w * (k + 0.5) / 30
            top, wide = attic_slope(abs(y) + 14) + 4, 2 * w / 30 - 0.8
            for z0, z1 in ((0, top),) if abs(y) > half + 10 else ((0, low), (high, top)):
                if z1 - z0 > 4:
                    s.box(x + r.uniform(-0.6, 0.6), y, (z0 + z1) / 2, 3, wide, z1 - z0, size=wide)
        for side in (-1, 1):
            s.box(x, side * (half + 6), (low + high) / 2, 14, 12, high - low, size=14, bevel=1)
            c.box(x, side * (half + w) / 2, (attic_slope((half + w) / 2)) / 2, 9, w - half, attic_slope((half + w) / 2))
        s.box(x, 0, high + 7, 14.6, 2 * half + 26, 14, size=14, bevel=1)
        c.box(x, 0, (high + ridge) / 2, 9, 2 * half, ridge - high)
        for h in (120, 300):
            s.box(x - out * 5, 0 if h > 250 else 0.55 * (half + w), h + (30 if low and h > 250 else 0), 6, (2 * w - 300) if h > 250 else w - half - 20, 11, size=11)
        if low:
            s.box(x, 0, low - 3, 30, 2 * half + 20, 6, size=20, bevel=1)
            c.box(x, 0, low / 2, 9, 2 * half, low)
    s.box(long + 46, -half - 4, 143, 84, 3.4, 226, size=40)              # one half of the window stands open, the other one is gone
    for h in (40, 143, 246):
        s.box(long + 46, -half - 7, h, 84, 4, 7, size=8)
    return s, c


def attic_roof():
    """Sheets of tin over SM_Dawn_Attic"""
    s = Shape()
    long, w, ridge = ATTIC
    lean = math.degrees(math.atan2(ridge - 92, 480))
    along = 480 / math.cos(math.radians(lean)) + 26
    for side in (-1, 1):
        y, z = along / 2 * math.cos(math.radians(lean)), ridge - along / 2 * math.sin(math.radians(lean)) + 14
        for k, (x0, x1) in enumerate(((-34, 470), (470, 862), (862, long + 34))):
            if side == 1 and k == 1:            # the hole
                a = along * 0.40
                s.box((x0 + x1) / 2, 0.5 * a * math.cos(math.radians(lean)), ridge - 0.5 * a * math.sin(math.radians(lean)) + 14.3, x1 - x0, a, 1.6, roll=lean, size=100)
                b = along * 0.36
                s.box((x0 + x1) / 2, (along - b / 2) * math.cos(math.radians(lean)), ridge - (along - b / 2) * math.sin(math.radians(lean)) + 14.3, x1 - x0, b, 1.6, roll=lean, size=100)
                x0 = 716
                s.box((x0 + x1) / 2, side * y, z + 0.9, x1 - x0, along * 0.4, 1.6, roll=lean, size=60)
                continue
            s.box((x0 + x1) / 2, side * y, z + 0.5 * k, x1 - x0, along, 1.6, roll=side * lean, size=200)
        for k in range(23):
            if not (side == 1 and 9 <= k <= 13):
                s.box(-34 + 57.6 * k, side * y, z + 2.6, 2.4, along - 4, 4, roll=side * lean, size=5)
        s.path([(-40, side * 508, 78), (long + 40, side * 508, 70)], 7, 8, size=14)
    s.box(long / 2, 0, ridge + 16, long + 72, 34, 5, size=30, bevel=1.5)
    return s.path([(long - 60, -508, 70), (long - 60, -508, 8), (long - 60, -530, 2)], 5, 8, size=10)


def planks():
    """Two planks over a gap of 3.4 m, along +X from the middle, their top at z = 0"""
    r, s = random.Random(3), Shape()
    for y, turn in ((-19.5, 0.5), (19, -0.7)):
        s.box(r.uniform(-4, 4), y, -2.5, 432, 36, 5, yaw=turn, size=36, bevel=0.6)
    for x in (-120, 6, 131):
        s.box(x, 0, -6.6, 9, 80, 3.4, yaw=r.uniform(-3, 3), size=9)
        for y in (-26, -12, 12, 26):
            s.tube(x, y, 0.2, 1.1, 0.6, 6, size=2)
    return s, Shape().box(0, 0, -4, 432, 76, 8)


def boards():
    """What people laid so that nobody has to walk on the sheets: 2.4 m of slats along +X"""
    r, s = random.Random(5), Shape()
    for y in (-28, 1, 29):
        s.box(0, y, 2, 238, 6, 4, size=8)
    for k in range(13):
        if k != 8:
            s.box(-112 + 18.6 * k + r.uniform(-1, 1), r.uniform(-2, 2), 5.1 + r.uniform(0, 0.5), 13, 78, 2.3, yaw=r.uniform(-1.6, 1.6), size=13)
    return s


def rain_tank():
    """For rain. Staves and a roof of wood here, hoops and legs in rain_tank_frame(). 4.4 m high"""
    s = Shape()
    n = 22
    for k in range(n):
        a = math.tau * k / n
        s.box(116 * math.cos(a), 116 * math.sin(a), 262 + 2 * (k % 2), 6, 33.4, 226, yaw=math.degrees(a), size=34)
    s.tube(0, 0, 156, 116, 8, 22, size=100).lathe(0, 0, 0, [(136, 370), (134, 377), (6, 448)], 22, size=100).box(0, 0, 452, 16, 16, 14, size=14)
    return s, Shape().tube(0, 0, 300, 122, 300, 12)


def rain_tank_frame():
    s = Shape()
    for z in (172, 224, 290, 352):
        s.lathe(0, 0, z, [(118, -4), (121.4, -4), (121.4, 4), (118, 4)], 22, size=8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            s.box(sx * 78, sy * 78, 72, 12, 12, 144, size=16, bevel=1).box(sx * 78, sy * 78, 2, 30, 30, 4.6, size=10)
    for k in range(4):
        a = At(s, turn=90 * k)
        a.box(78 + 0.4 * (k % 2), 0, 141, 14, 180, 14, size=16).path([(78, -74, 14), (78, 74, 134)], 2.4, 6, size=8).path([(81, 74, 14), (81, -74, 134)], 2.4, 6, size=8)
    s.path([(40, 30, 154), (40, 30, 60), (40, 96, 36), (40, 260, 30)], 5, 8, size=12).tube(40, 30, 104, 9, 14, 10, size=12).box(54, 30, 104, 16, 3, 3, size=4)
    for k in range(9):
        s.box(-126, 0, 30 + 40 * k, 3, 38, 3, size=4)
    return s.box(-126, -19, 190, 4, 4, 376, size=8).box(-126, 19, 190, 4, 4.2, 376, size=8)


def stack():
    """A chimney with three pots, 2.4 m"""
    s = Shape().box(0, 0, 92, 62, 134, 184, size=120, bevel=1).box(0, 0, 9, 74, 146, 18, size=20, bevel=1).box(0, 0, 178, 76, 148, 11, size=20, bevel=1.5).box(0, 0, 190, 70, 142, 12, size=20, bevel=1.5)
    for k, y in enumerate((-44, 0, 45)):
        s.lathe(0, y, 195, [(15, 0), (13, 8 + 4 * k), (12, 34 + 6 * k), (15, 38 + 6 * k), (15, 43 + 6 * k), (10, 43 + 6 * k), (10, 10)], 12, size=24)
    return s, Shape().box(0, 0, 98, 76, 148, 196)


def aerial():
    """Somebody listened. 3.9 m high"""
    r, s = random.Random(17), Shape()
    s.tube(0, 0, 190, 2.6, 380, 8, size=8).box(0, 0, 3, 40, 40, 6, size=12).box(0, 0, 9, 16, 16, 10, size=10)
    for z, turn, long, n in ((362, 20, 130, 7), (296, -48, 96, 5), (238, 74, 70, 4)):
        c, t = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        s.box(0, 0, z, long, 2.2, 2.2, yaw=turn, size=5)
        for k in range(n):
            u, half = long * (k / (n - 1) - 0.5), 30 - 2.6 * k
            s.box(u * c, u * t, z + 1.4, 1.1, 2 * half, 1.1, yaw=turn + (r.uniform(-14, 14) if k == n - 2 else 0), size=3)
    for k in range(3):
        a = math.tau * k / 3 + 0.4
        s.path([(0, 0, 210), (120 * math.cos(a), 120 * math.sin(a), 1)], 0.5, 4, size=2)
    return s.path([(0, 3, 360), (4, 5, 200), (3, 4, 20), (60, 20, 2), (150, 10, 2)], 0.9, 5, size=2)


def planter():
    """A box in which something grew. Origin on the floor, long along X"""
    r, s = random.Random(26), Shape()
    for y in (-18, 18):
        s.box(0, y, 17, 118, 2.6, 30, size=20)
    for x in (-58, 58):
        s.box(x, 0, 17, 2.6, 38, 30.6, size=20)
    s.box(0, 0, 24, 113, 34, 4, size=20)
    for x in (-44, 44):
        s.box(x, 0, 1.4, 8, 36, 2.8, size=8)
    for k in range(17):
        x, y, tall = r.uniform(-50, 50), r.uniform(-11, 11), r.uniform(18, 78)
        lean, way = r.uniform(0, 26), r.uniform(0, math.tau)
        s.path([(x, y, 24), (x + 0.3 * lean * math.cos(way), y + 0.3 * lean * math.sin(way), 24 + 0.6 * tall), (x + lean * math.cos(way), y + lean * math.sin(way), 24 + tall)], 0.55, 4, size=1.6)
    return s, Shape().box(0, 0, 16, 120, 40, 32)


def paving():
    """4 x 4 m of slabs, not quite level any more. Their tops are at z = 0"""
    r, s = random.Random(41), Shape()
    for i in range(4):
        for k in range(4):
            s.box(-150 + 100 * i, -150 + 100 * k, -3 + r.uniform(-0.8, 0.4), 98.6 - r.uniform(0, 1.4), 98.6 - r.uniform(0, 1.4), 6, pitch=r.uniform(-0.3, 0.3), roll=r.uniform(-0.3, 0.3), size=98, bevel=0.7)
    return s


def seams():
    """4 x 4 m of tin with standing seams along +X. Its top is at z = 0"""
    s = Shape()
    for i in range(2):
        s.box(-100 + 200 * i, 0, -1 - 0.7 * i, 202, 400, 2, size=200)
    for k in range(8):
        s.box(0, -175 + 50 * k, 1.4, 400, 1.8, 3.4, size=5)
    return s


def kite_frame():
    """One that never got its cloth"""
    s = Shape().box(0, 0, 0, 1.2, 1.4, 132, size=20).box(1.2, 0, 14, 1.2, 106, 1.4, size=20)
    points = [(0.6, 0, 66), (0.6, 53, 14), (0.6, 0, -66), (0.6, -53, 14), (0.6, 0, 66)]
    return s.path(points, 0.25, 4, size=6).tube(1.2, 0, 14, 1.8, 5, 6, pitch=90, size=3)


def kite_small():
    """A finished one, without a line"""
    s = Round()
    kite_cloth(s, 14, 20)
    s.path([(0.9, 0, KITE_LOW - 2.5), (1.1, 0, KITE_CROSS), (0.9, 0, KITE_TOP + 2.5)], 0.8, 6, size=20)
    s.path([(2.3 - KITE_BOW * (y / KITE_WIDE) ** 2, y, KITE_CROSS) for y in (-55, -37, -18, 0, 18, 37, 55)], 0.7, 6, size=20)
    tail = [(1, 0, -65), (3, 2, -78), (-2, -3, -96), (3, 1, -112), (0, 3, -131), (1, 0, -150)]
    s.path(tail, 0.4, 5, size=20)
    for (x, y, z), turn in zip(tail[1:], (10, -24, 40, -10, 15)):
        kite_bow(s, x, y, z, turn, 0.9)
    return s


def reel():
    """The drum of a kite, on two legs that stick in a heavy foot. Its axle along Y"""
    s = Shape().box(0, 0, 4, 52, 40, 8, size=20, bevel=1)
    for y in (-15, 15):
        s.box(0, y, 32, 6, 3, 50, size=8, bevel=0.5)
    s.tube(0, 0, 54, 1.8, 42, 8, roll=90, size=4)
    for y in (-10, 10):
        s.tube(0, y, 54, 17, 1.8, 16, roll=90, size=16)
    return s.box(7, 21, 60, 18, 2, 3, pitch=40, size=5).tube(14, 26, 66, 1.5, 9, 8, roll=90, size=4)


def reel_line():
    """What is left of its line: it runs over the edge of the roof"""
    s = Shape().tube(0, 0, 54, 11, 18, 14, roll=90, size=16)
    return s.path([(-10, 0, 58), (-60, 3, 47), (-130, -4, 46.6), (-168, 0, 46), (-176, 1, 20), (-178, 6, -80), (-176, 2, -230)], 0.3, 4, size=2)


# --- Build --------------------------------------------------------------------------------------------------

if __name__ != 'build_kit_dawn':          # place_dawn.py and place_mist.py only want the sizes
    concrete, metal, wood = (existing(n) for n in ('M_Concrete', 'M_Metal', 'M_Wood'))
    far = far_material('M_Dawn_Far')
    pale_material('M_Dawn_Pale', WELL_PALE)
    for i, share in enumerate(WELL_STEPS):
        pale_material(f'M_Dawn_Well_{i}', tuple(share * v for v in WELL_PALE))
    # The plates of the last roof, SM_Builders_Block after a long time in the mist. Those that nobody laid keep the pale raw concrete of the kit, so one sees that they never lay out there
    material('M_Dawn_Plate', (0.165, 0.166, 0.160), 0.64, texture='Plaster', tile=400.0, bump=0.4)
    above = far_material('M_Dawn_Under', UNDER_DARK, (0.0, 0.0, 0.0), UNDER_GLOW)
    meshes = {}

    def add(name, shape, material=far, lod_scale=1.0, **more):
        shape, hull = shape if isinstance(shape, tuple) else (shape, None)
        meshes[name] = static_mesh(name, shape, material, hull, lod_scale=lod_scale, **more)

    for name, (solid, lamps) in (('SM_Dawn_Roof_A', roof_a()), ('SM_Dawn_Roof_B', roof_b()), ('SM_Dawn_Face_A', face(71)), ('SM_Dawn_Face_B', face(72))):
        add(name, solid, concrete)
        add(f'{name}_Lamps', lamps, lods=False)
    add('SM_Dawn_Face_Low', face_low(), concrete)
    solid, lamps = house()
    add('SM_Dawn_House', solid, concrete)
    add('SM_Dawn_House_Lamps', lamps, lods=False)
    solid, lamps = mast()
    add('SM_Dawn_Mast', solid, metal, thin=6.0)
    add('SM_Dawn_Mast_Lamps', lamps, lods=False)
    add('SM_Dawn_Vent', vent(), metal, lod_scale=3.0)
    glass, legs = spyglass()
    add('SM_Dawn_Spyglass', glass, metal)
    add('SM_Dawn_Spyglass_Legs', legs, wood)
    town = existing('M_Horizon_Far')            # of build_kit_deep.py, it has the windows
    for letter, shape in far_city.TOWERS.items():
        add(f'SM_Dawn_Tower_{letter}', shape(), town)
    add('SM_Dawn_Isle', far_city.isle(), town)
    add('SM_Dawn_Below', below())
    add('SM_Dawn_Hatch', hatch(), metal)
    add('SM_Dawn_Shaft', shaft(), lods=False)
    add('SM_Dawn_Under', under(), above, lods=False)
    add('SM_Dawn_Hanging', far_city.hanging(77, HANGING / 100), town)
    # 100 wide along Y and 100 high, to be scaled. Origin at its foot
    add('SM_Dawn_Beam', Shape().sheet(2, 6, lambda u, v: (0.0, 100.0 * (u - 0.5), 100.0 * v)), beam_material('M_Dawn_Beam', (0.060, 0.056, 0.048)), lods=False)
    # The town that hangs from it: two for the first row, three simple ones for everything behind it
    for i, (letter, spots) in enumerate(DROPS.items()):
        add(f'SM_Dawn_Drop_{letter}', far_city.drop(301 + i, spots, DROP / 100, letter in 'AB'), town)
    add('SM_Dawn_Kite', kite(), kite_material('M_Dawn_Kite'), lods=False)
    add('SM_Dawn_Kite_Sticks', kite_sticks(), wood, lods=False)
    add('SM_Dawn_Kite_Line', kite_line(), existing('M_Rope'), lods=False)
    # The way over the roofs. The first four are for blocks too, place_dawn.py paints them
    material('M_Dawn_Wall', (0.150, 0.150, 0.146), 0.86, texture='Plaster', tile=340.0, bump=0.13, world=True)
    material('M_Dawn_Wall_Ochre', (0.178, 0.148, 0.112), 0.88, texture='Plaster', tile=300.0, bump=0.13, world=True)
    material('M_Dawn_Wall_Green', (0.112, 0.130, 0.118), 0.86, texture='Plaster', tile=320.0, bump=0.13, world=True)
    material('M_Dawn_Felt', (0.058, 0.060, 0.064), 0.84, texture='Plaster', tile=170.0, bump=0.35, world=True)
    tin = material('M_Dawn_Tin', (0.118, 0.126, 0.130), 0.50, 0.45, texture='Metal', tile=200.0, rust=True, world=True)
    primer, brick, line = existing('M_Builders_Primer'), material('M_Dawn_Brick', (0.150, 0.082, 0.060), 0.9, texture='Plaster', tile=90.0, bump=0.6), existing('M_Rope')
    slab = existing('M_Dawn_Plate')
    dark_pane = material('M_Dawn_Glass', (0.012, 0.015, 0.017), 0.10)              # like M_Mist_Glass, which is built after this kit
    grey = grey_wood('M_Dawn_Wood')
    for letter, seed, wide_street in (('C', 81, False), ('D', 82, True)):
        solid, lamps, panes = house_front(seed, wide_street)
        add(f'SM_Dawn_Front_{letter}', solid, existing('M_Dawn_Wall'))
        add(f'SM_Dawn_Front_{letter}_Lamps', lamps, lods=False)
        add(f'SM_Dawn_Front_{letter}_Panes', panes, dark_pane)
    add('SM_Dawn_Attic', attic(), grey)
    add('SM_Dawn_Attic_Roof', attic_roof(), tin)
    add('SM_Dawn_Planks', planks(), grey)
    add('SM_Dawn_Boards', boards(), grey)
    add('SM_Dawn_Tank', rain_tank(), grey)
    add('SM_Dawn_Tank_Frame', rain_tank_frame(), metal, lod_scale=2.0)
    add('SM_Dawn_Stack', stack(), brick)
    add('SM_Dawn_Aerial', aerial(), metal, thin=2.0, lod_scale=3.0)
    add('SM_Dawn_Planter', planter(), grey)
    add('SM_Dawn_Paving', paving(), slab)
    add('SM_Dawn_Seams', seams(), tin)
    add('SM_Dawn_Kite_Frame', kite_frame(), wood)
    add('SM_Dawn_Kite_Small', kite_small(), existing('M_Cloth'))
    add('SM_Dawn_Reel', reel(), wood)
    add('SM_Dawn_Reel_Line', reel_line(), line)
    add('SM_Dawn_Stub', stub(), existing('M_Deck'), thin=5.0)
    add('SM_Dawn_Torn', torn(), existing('M_Deck'))
    add('SM_Dawn_Crane_Mast', crane_mast(), metal, thin=7.0)
    add('SM_Dawn_Crane_Arm', crane_arm(), metal, thin=5.0)
    add('SM_Dawn_Crane_Load', crane_load(), metal, thin=3.8)
    add('SM_Dawn_Crane_Rope', crane_rope(), rope_material('M_Dawn_Rope', strata.to_map('dawn', 0, 0, ROOF + CRANE_HIGH - 36)[2]), thin=4.4)
    add('SM_Dawn_Cage', cage(), primer)
    RESULT = report(meshes)
