"""Builds the meshes of `builders` in /Game/Stratum/Greybox: the blocks that a crack gets filled with, and what carries them. Units are cm. Safe to run again.
Needs build_textures.py, build_kit.py, build_kit_growth.py and the textures of build_surfaces.py. place_builders.py places them and reads the sizes below.

Below "The player builds": the stones that the player sets with a crane, the crane (parts of AStratumBlockCrane), and the house that the site sets on top of them.

The block is the measure of everything: 4 x 6 x 1 m to stand on, the great one is as long as ten of them. What is new is pale and still shows the boards of its form and
where it is not dry yet, what is finished is dark, dull and streaked and closed to large pieces, what holds the new blocks until then is steel in red primer.

place_seam.py and place_builders.py also use paint() from here: it decides what the plain boxes of a place are made of.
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

BLOCK = (400.0, 600.0, 100.0)           # along X and Y, thickness. The top is at z = 0
CAGE = 330.0                            # height of the hook frame above the block, its trolley ends 118 higher
GREAT = (860.0, 6000.0, 2400.0)         # origin in the middle of the underside, its better side looks along +X
YOKE = 600.0                            # length of the ropes of the great block
NET = 1000.0
SWING = 255.0                           # from the beam to the seat
PANEL = 2000.0                          # wide and high

# What the player builds with. The stones lie in a row, each one on its seat, and the house fits on every one of them. place_builders.py takes all distances from here
STONE = (200.0, 300.0, 120.0)           # along the row, across it, thickness. The top is at z = 0
SEATS = ((40.0, 10.0), (245.0, 10.0), (450.0, 55.0), (655.0, 55.0), (860.0, 105.0))     # beginning of a stone, from the edge of the lower landing, and its top, above that landing
ROW, GOAL = 1110.0, 162.0               # where the upper landing begins, and how much higher it is
HOUSE = (10.0, 1100.0, 200.0, 1000.0)   # from, to, half its width, its top
TREADS = ((10.0, 22.0), (170.0, 45.0), (400.0, 70.0), (640.0, 95.0), (820.0, 120.0), (980.0, 141.0))       # the way through the house: beginning and height of its steps


# --- Materials ------------------------------------------------------------------------

PALE, DARK = (0.205, 0.206, 0.200), (0.040, 0.042, 0.047)
RAW = dict(color=PALE, roughness=0.95, texture='Cast', tile=400.0, bump=0.8)          # cast a moment ago: no cracks and nothing that comes off
# Rough, or every lamp near these walls would leave a white spot on them. The slabs are the forms of their time, 2 m wide
DONE = dict(color=DARK, roughness=0.88, texture='Concrete', tile=800.0, slabs=4, bump=0.9)
PRIMER = dict(color=(0.175, 0.044, 0.030), roughness=0.6, metallic=0.1, texture='Paint', tile=200.0, rust=True, bump=0.7)
IRON = dict(color=(0.075, 0.078, 0.082), roughness=0.55, metallic=0.5, texture='Metal', tile=200.0, rust=True)
# Changed lines of the surface in kit_lib.py: blocks beside each other look alike, new concrete has hardly any streaks, new paint hardly any rust
EVEN = ('float3 color = Tint * bc', 'float3 color = Tint * lerp(0.88, 1.0, Instance) / lerp(0.6, 1.0, Instance) * bc')
CLEAN = ('color *= 1.0 - 0.6 * m.b * wall;', 'color *= 1.0 - 0.15 * m.b * wall;')
FRESH = ('* bc, m.b * Rust);', '* bc, 0.4 * m.b * Rust);')
# Rust that is only a shade in the paint has no relief, or it looks like crumbs pressed into it. And the same spots don't come back on every part of a girder
SMOOTH = ('* scale * near * Bump + N * t.z', '* scale * near * Bump * (1.0 - 0.85 * smoothstep(0.10, 0.40, m.b)) + N * t.z')
SELDOM = ('fine.b *= lerp(0.65, 1.0, smoothstep(0.38, 0.52,', 'fine.b *= lerp(0.10, 1.0, smoothstep(0.45, 0.56,')
MIXED = ('p / 1600.0, dx / 1600.0, dy / 1600.0).b', 'p / 700.0, dx / 700.0, dy / 700.0).b')
PRIMED = EVEN, FRESH, SMOOTH, SELDOM, MIXED
# New concrete: joints of the forms, 1 x 2 m, with the holes of what tied them together, and it dries in patches with a pale rim of lime. Thin lines keep their share of a pixel far away
BOARDS = """BRANCH if (near > 0.0)
{
    const float2 at = wall == 0.0 ? Pos.yx : float2(face.x >= face.y ? Pos.y : Pos.x, Pos.z);
    const float2 form = at / float2(200.0, 100.0), size = max(fwidth(at), 0.4);
    const float2 aside = abs(frac(form) - 0.5) * float2(200.0, 100.0);          // 0 in the middle of a form, 100 and 50 at its edge
    const float2 line2 = saturate((aside - float2(99.2, 49.2)) / size + 0.5) * saturate(1.6 / size);
    const float hole = length(aside - float2(56.0, 28.0));
    const float tied = (1.0 - smoothstep(1.6, 1.6 + 1.5 * size.y, hole)) * saturate(5.0 / size.y - 0.4), stain = 1.0 - smoothstep(2.0, 9.0, hole);
    const float3 one = SurfaceRand(floor(form), seed, 5);
    color *= lerp(1.0, (1.0 - 0.42 * max(line2.x, line2.y)) * (1.0 - 0.40 * tied) * (1.0 - 0.10 * stain) * lerp(0.86, 1.09, one.x), near * MARKS);
    const float3 water = Texture2DSampleGrad(Clouds, CloudsSampler, p / 1300.0, ddx(p) / 1300.0, ddy(p) / 1300.0).rgb;
    const float dry = 0.6 * water.g + 0.4 * clouds.r + 0.02 * (one.y - 0.5);
    // Few of them are still damp, and each one somewhere else. In the bright light of this place spots on every block would look like dirt
    const float damp = (1.0 - smoothstep(0.430, 0.455, dry)) * smoothstep(0.45, 0.6, one.z), rim = 1.0 - smoothstep(0.455, 0.49, dry);
    color *= 1.0 + near * (0.05 * rim - 0.20 * damp);
    if (wall > 0.0)
    {
        // It was poured in layers, 2.4 m each, and between two of them stays a soft line that is never quite level. Grout ran out of some of the holes
        const float level = (at.y + 22.0 * (clouds.g - 0.5) + 7.0 * (water.g - 0.5)) / 240.0, seam = 240.0 * min(frac(level), 1.0 - frac(level));
        const float3 pour = SurfaceRand(float2(floor(level), 3.0), seed, 6);
        const float2 q = (frac(form) - 0.5) * float2(200.0, 100.0);
        const float drop = q.y > 28.0 ? 72.0 - q.y : q.y > -28.0 ? 28.0 - q.y : -28.0 - q.y;
        const float3 leak = SurfaceRand(2.0 * floor(form) + float2(q.x > 0.0 ? 1.0 : 0.0, q.y > 28.0 ? 2.0 : q.y > -28.0 ? 1.0 : 0.0), seed, 7);
        const float wide = 1.2 + 1.6 * leak.x;
        const float run = step(0.5, leak.y) * (1.0 - smoothstep(wide, wide + 1.5 + size.x, abs(aside.x - 56.0 + 0.9 * sin(0.13 * drop + 6.0 * leak.z)))) * saturate(1.0 - drop / (18.0 + 38.0 * leak.z))
                        * saturate(5.0 / size.x - 0.4);
        color *= lerp(1.0, lerp(0.88, 1.07, pour.x) * (1.0 - 0.20 * (1.0 - smoothstep(1.0, 5.0 + size.y, seam))) * (1.0 - 0.34 * run), near * MARKS);
    }
    Rough -= 0.16 * damp * near;
}
"""
# The finished walls are dark, and in front of them hangs mist: whatever is dark on them is lost in it. Lime that ran down is pale, that one sees. It comes in groups, and the layers
# in which the wall was poured have not quite the same tone
LIMED = ('return color;', """BRANCH if (near > 0.0 && wall > 0.0)
{
    const float layer = floor((Pos.z + 18.0 * (clouds.g - 0.5)) / 240.0);
    color *= lerp(1.0, lerp(0.80, 1.22, SurfaceRand(float2(layer, 5.0), seed, 6).x), near);
    const float2 narrow = 1.0 / float2(190.0, 3600.0), thin = 1.0 / float2(47.0, 2100.0);
    const float run = smoothstep(0.52, 0.76, Texture2DSampleGrad(Clouds, CloudsSampler, p * narrow, ddx(p) * narrow, ddy(p) * narrow).r);
    const float lines = lerp(0.45, 1.0, Texture2DSampleGrad(Clouds, CloudsSampler, p * thin + 0.37, ddx(p) * thin, ddy(p) * thin).g);
    const float lime = near * run * lines * smoothstep(0.42, 0.62, 0.5 * (clouds2.r + clouds.b));
    color = lerp(color, float3(0.175, 0.174, 0.165) * bc, 0.60 * lime);
    Rough = lerp(Rough, 0.96, lime);
}
return color;""")
FORMED = ('return color;', BOARDS.replace('MARKS', '1.0') + 'return color;')
# The top of a block whose long side lies along the way: dust, and in it the soles of who walked here before, 8 steps on every block, so they go on on the next one
TRACK = ('return color;', BOARDS.replace('MARKS', '0.35') + """if (wall == 0.0)
{
    const float aside = abs(Pos.x) + 60.0 * (clouds.g - 0.5) + 25.0 * (bc.g - 1.0);
    const float dusty = lerp(0.35, 0.85, smoothstep(30.0, 150.0, aside));
    float3 dust = float3(0.200, 0.197, 0.187) * lerp(0.9, 1.1, bc.g);
    BRANCH if (dist < 2200.0)
    {
        const float along = Pos.y / 75.0, pace = floor(along), side = frac(0.5 * pace) < 0.25 ? -1.0 : 1.0;
        const float3 how = SurfaceRand(float2(pace, 7.0), seed, 6);
        float2 f = float2(Pos.x + 9.0 * sin(6.2831853 * Pos.y / 600.0) - side * 12.0 - 5.0 * (how.x - 0.5), 75.0 * (along - pace - 0.5) - 14.0 * (how.y - 0.5));
        f.x += side * -0.12 * f.y;
        const float toe = length(float2(f.x, max(abs(f.y - 5.0) - 5.5, 0.0))) - 4.9 + 0.05 * f.y, heel = length(float2(f.x, max(abs(f.y + 11.0) - 1.6, 0.0))) - 3.7;
        const float edge = min(toe, heel), soft = max(0.8, 1.5 * length(float2(ddx(f.y), ddy(f.y)) + float2(ddx(f.x), ddy(f.x))));
        const float sole = (1.0 - smoothstep(-soft, soft, edge)) * saturate(4.0 / soft - 0.3) * smoothstep(0.12, 0.3, how.z);
        const float rib = lerp(0.65, 1.0, smoothstep(-0.2, 0.4, sin(2.1 * f.y)));
        dust *= 1.0 + 0.12 * (1.0 - smoothstep(0.0, 2.5, abs(edge - 1.2)));
        color = lerp(color, dust, dusty) * lerp(1.0, 0.42 * lerp(1.25, rib, saturate(2.0 - soft)), sole);
    }
    else color = lerp(color, dust, dusty);
    Rough = lerp(Rough, 0.98, dusty);
}
return color;""")


def own_material(name, changes, **look):
    """kit_lib.material() with some lines of its surface changed: (old, new). They are checked, because kit_lib.py belongs to everybody."""
    plain = kit_lib.SURFACE
    try:
        for old, new in changes:
            if kit_lib.SURFACE.count(old) != 1:
                raise RuntimeError(f'{name}: the surface in kit_lib.py has changed, "{old}" is not there once')
            kit_lib.SURFACE = kit_lib.SURFACE.replace(old, new)
        return kit_lib.material(name, **look)
    finally:
        kit_lib.SURFACE = plain


STOCKS = {'Stock': dict(Color=(0.420, 0.410, 0.385), Shade=(0.34,) * 3, Under=(0.3,) * 3), 'Stock_Dim': dict(Color=(0.260, 0.254, 0.238), Shade=(0.34,) * 3, Under=(0.3,) * 3),
          'Stock_Floor': dict(Color=(0.040, 0.039, 0.037), Shade=(0.5,) * 3, Under=(0.3,) * 3), 'Stock_Up': dict(Color=(0.120, 0.118, 0.110), Shade=(0.75,) * 3, Under=(2.0,) * 3)}

# How bright the light of a work lamp stands in the dusty air. The first centimeters are the lamps themselves. Its origin is the glass, it shines along +X
BEAM = """
const float dist = length(Parameters.WorldPosition_CamRelative);
const float3 N = normalize(Parameters.TangentToWorld[2]);
const float seen = abs(dot(N, Parameters.CameraVector));
if (Local.x < 4.0) return Glass * smoothstep(0.05, 0.35, seen) * saturate((dist - 20.0) / 60.0);
const float gone = saturate(Local.x / 1600.0);
const float2 drift = float2(atan2(Local.y, Local.z) * 0.32 + 0.004 * Time, Local.x / 900.0 - 0.006 * Time);
const float dust = Texture2DSampleLevel(Clouds, CloudsSampler, drift, 1.0).r;
return Color * pow(seen, 1.6) * (1.0 - gone) * (1.0 - gone) / (1.0 + 5.0 * gone) * lerp(0.55, 1.35, smoothstep(0.25, 0.75, dust)) * exp(-dist / 14000.0) * saturate((dist - 150.0) / 500.0);
"""
# The light of welding, on a ball around the point. It goes on and off softly and not more than once a second. What trembles while it burns is strong only far away, where it
# covers hardly any of the picture: fast changes close to the eyes are bad for some people. `Seed`: another rhythm for each
WELD = """
const float dist = length(Parameters.WorldPosition_CamRelative);
const float ahead = saturate(dot(normalize(Parameters.TangentToWorld[2]), Parameters.CameraVector));
const float on = smoothstep(-0.15, 0.35, sin(0.83 * Time + 17.0 * Seed) + 0.7 * sin(1.31 * Time + 5.0 * Seed));
const float tremble = 1.0 - lerp(0.05, 0.4, smoothstep(3500.0, 7000.0, dist)) * (0.5 + 0.5 * sin(41.0 * Time + Seed) * sin(27.0 * Time));
// The powers are high, so that it ends long before the rim of the ball: with 3.0 one saw a disc
return Color * (0.06 * pow(ahead, 9.0) + 0.22 * pow(ahead, 40.0) + 9.0 * smoothstep(0.9965, 0.999, ahead)) * on * tremble * exp(-dist / 16000.0) * saturate((dist - 100.0) / 400.0);
"""


def glowing(name, code, two_sided=False, **numbers):
    """Light that is added to what lies behind it."""
    mat, node = new_material(name, used_with_instanced_static_meshes=True, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=two_sided,
                             translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF, use_translucency_vertex_fog=False)
    passed = node(unreal.MaterialExpressionVertexInterpolator, -900, 0)
    if not mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1200, 0), '', passed, ''):
        raise RuntimeError(f'{name}: the position was not connected')
    clouds = lib.load_asset(f'{kit_lib.TEXTURES}/T_Noise')
    if not clouds:
        raise RuntimeError('T_Noise is missing. Run build_textures.py first.')
    inputs = dict(Local=(passed, ''), Time=(node(unreal.MaterialExpressionTime, -900, 150), ''),
                  Seed=(node(unreal.MaterialExpressionScalarParameter, -900, 300, parameter_name='Seed', use_custom_primitive_data=True, primitive_data_index=0), ''),
                  Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 450, texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
    text = ''.join(f'const float3 {k} = float3{v!r};\n' for k, v in numbers.items()) + code
    look = custom(node, text, unreal.CustomMaterialOutputType.CMOT_FLOAT3, **{k: v for k, v in inputs.items() if k in code})
    if not mel.connect_material_property(look, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f'{name}: the light was not connected')
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:900])
    return mat


# Blocks that wait far below or hang far away, where no real light reaches: they carry the light of the site in their color. White from below, because that is where the work
# lamps stand. `Color`: a face that looks into the light, `Shade`: how much of it the sides get, `Under`: the underside
STOCK = """
const float3 N = normalize(Parameters.TangentToWorld[2]);
const float2 to = 50.0 - abs(abs(N.z) > 0.5 ? Local.xy : float2(abs(N.x) > 0.5 ? Local.y : Local.x, Local.z));
const float corner = lerp(0.80, 1.0, smoothstep(0.0, 9.0, min(to.x, to.y)));
const float light = N.z > 0.5 ? 1.0 : N.z < -0.5 ? Under.x : Shade.x * lerp(0.72, 1.0, abs(N.y)) * lerp(1.15, 0.85, saturate(Local.z / 100.0 + 0.5));
return Color * light * corner * lerp(0.72, 1.08, Instance);
"""


def painted_light(name, code, **numbers):
    """A solid surface that needs no lamp."""
    mat, node = new_material(name, used_with_instanced_static_meshes=True, shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
    passed = node(unreal.MaterialExpressionVertexInterpolator, -900, 0)
    if not mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1200, 0), '', passed, ''):
        raise RuntimeError(f'{name}: the position was not connected')
    text = ''.join(f'const float3 {k} = float3{v!r};\n' for k, v in numbers.items()) + code
    look = custom(node, text, unreal.CustomMaterialOutputType.CMOT_FLOAT3, Local=(passed, ''), Instance=(node(unreal.MaterialExpressionPerInstanceRandom, -900, 200), ''))
    if not mel.connect_material_property(look, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f'{name}: the light was not connected')
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:900])
    return mat


def paint(p, table):
    """Gives the plain boxes of a place, SM_Block, their own materials after p.finish(). Without it all of them become the grown stone of the stratum, thin rails too.
    `table`: (beginning of the group, material or None for the stone of the stratum, mesh). The first line that fits counts. skin_map() in surface_lib.py leaves these alone."""
    folder = unreal.EditorAssetLibrary
    for a in p.actors.get_all_level_actors():
        if a.get_class().get_name() != 'StratumInstancedMesh' or not a.actor_has_tag(p.tag):
            continue
        label = str(a.get_actor_label())
        found = next((material for group, material, mesh in table if label.startswith(group.replace('/', '_')) and label.replace('_NC', '').endswith(f'_{mesh}')), None)
        part = a.get_editor_property('instances')
        now = part.get_material(0)
        if not found and not (now and now.get_name().startswith(('M_Builders_', 'M_Seam_'))):
            continue
        wanted = folder.load_asset(f'{kit_lib.FOLDER}/{found}') if found and folder.does_asset_exist(f'{kit_lib.FOLDER}/{found}') else None
        if found and not wanted:
            p.problems.append(f'material {found} is missing')
        a.modify(True)
        part.modify(True)
        part.set_material(0, wanted)        # None gives back the material of the mesh
    p.levels.save_current_level()
    folder.save_directory('/Game/Stratum/Maps', only_if_is_dirty=True)


# --- The block ------------------------------------------------------------------------

def block():
    """Cast in one piece: a flat top, a frame around deep fields below, eyes to lift it at the long sides, rods where it joins the next one."""
    r = random.Random(21)
    x, y, z = BLOCK
    s = Shape().box(0, 0, -26, x - 6, y - 6, 47, size=60)
    for i in range(3):                                      # the top, three plates with joints
        s.box(0, -199 + 199 * i, -9 - 0.4 * i, x, 196, 18, size=30, bevel=1.5)
    for i, side in enumerate((-1, 1)):
        s.box(side * (x / 2 - 22), 0, -z / 2 - 9, 43, y - 1 - i, z - 20, size=43, bevel=2)
        s.box(0, side * (y / 2 - 22), -z / 2 - 8.6, x - 2 - i, 43, z - 21, size=43, bevel=2)
    for i, at in enumerate((-100, 100)):                    # ribs between the fields
        s.box(0, at, -62 - i, x - 60, 26, 60, size=26)
    s.box(0, 0, -60, 26, y - 60, 58, size=26)
    for side in (-1, 1):
        for at in (-190, 190):                              # pockets for the hooks
            s.box(side * (x / 2 - 2), at, -58, 9, 70, 44, size=9, bevel=1.5).tube(side * (x / 2 - 1), at, -58, 4.5, 46, 8, roll=90, size=9)
        for k in range(7):
            s.tube(-150 + 50 * k, side * (y / 2 - 1), -52 - 22 * (k % 2), 2, 8 + r.uniform(-2, 2), 6, roll=90, size=4)
    return s, Shape().box(0, 0, -z / 2, x, y, z)


def cage():
    """The hook frame around who rides: four rods, a frame, a trolley above. Closed by railings at both ends (+-Y), open to +-X."""
    x, y = BLOCK[0] / 2 - 13, BLOCK[1] / 2 - 13
    s, c = Shape(), Shape()
    for sx in (-1, 1):
        for sy in (-1, 1):
            s.box(sx * x, sy * y, CAGE / 2 - 4, 13, 13, CAGE + 8, size=60, bevel=1.5)
            s.box(sx * x, sy * y, 3, 24, 24, 6, bevel=1)
            s.box(sx * x, sy * (y - 34), CAGE - 36, 6, 8, 98, roll=-sy * 45, size=20)            # from the post to the frame above it
            c.box(sx * x, sy * y, CAGE / 2, 13, 13, CAGE)
    for i, sy in enumerate((-1, 1)):
        s.box(0, sy * y, CAGE, 2 * x + 13, 14 + i * 0.6, 20, size=40, bevel=1.5)
        for k, z in enumerate((38, 74, 110)):
            s.box(0, sy * y, z, 2 * x - 12, 5, 5 + 0.2 * k, size=30)
        for at in (-90, 0, 90):
            s.box(at, sy * y, 55, 5, 5.6, 110, size=30)
        c.box(0, sy * y, 55, 2 * x, 9, 110)
        if sy > 0:                                          # a plate for the button, facing who rides. Only behind, ahead one wants to see the way
            s.box(0, sy * (y - 5), 122, 34, 5, 46, size=20, bevel=1).box(0, sy * y, 122, 9, 8, 40, size=20)
    for i, sx in enumerate((-1, 1)):
        s.box(sx * x, 0, CAGE + 1, 13 + i * 0.6, 2 * y - 12, 17, size=40, bevel=1.5)
    for i, turned in enumerate((-1, 1)):                    # four stays run together below the trolley
        for sy in (-1, 1):
            s.path([(turned * x, sy * y, CAGE + 6), (turned * 20, sy * 34, CAGE + 66)], 3.2, 6, size=20)
    s.box(0, 0, CAGE + 72, 62, 104, 22, bevel=2).box(0, 0, CAGE + 90, 20, 70, 40, size=20)
    for sy in (-34, 34):
        for sx in (-1, 1):
            s.tube(sx * 17, sy, CAGE + 104, 13, 7, 14, pitch=90)
    s.box(38, 0, CAGE + 76, 14, 40, 30, bevel=1.5)
    return s, c


def railed():
    """The block again, with the collision of its cage. What carries a player brings both at once, the cage itself is only drawn: carriers can't have a second solid part."""
    s, c = block()
    x, y = BLOCK[0] / 2 - 13, BLOCK[1] / 2 - 13
    for sy in (-1, 1):
        for sx in (-1, 1):
            c.box(sx * x, sy * y, CAGE / 2, 13, 13, CAGE)
        c.box(0, sy * y, 55, 2 * x, 9, 110)
    return s, c


# --- The great one ---------------------------------------------------------------------------

def great():
    """60 m long, 24 m high. Ten frames, and between them everything that will be inside the wall one day: fields, ducts, stairs that nobody will walk on."""
    r = random.Random(33)
    x, y, z = GREAT
    s = Shape().box(-20, 0, 447, x - 170, y - 130, 774, size=600).box(-20, 0, 1948, x - 170, y - 130, 784, size=600)
    s.box(-20, (45 - y / 2 + 65) / 2, 1195, x - 170, y / 2 - 20, 730, size=600).box(-20, (1137 + y / 2 - 65) / 2, 1195, x - 170, y / 2 - 65 - 1137, 730, size=600)
    s.box(-330, 591, 1195, 70, 1100, 730, size=600)
    for i in range(11):                                     # uprights
        at = -y / 2 + 45 + (y - 90) * i / 10
        for low, high in ((0.6, 840), (1550, z - 0.6)) if i == 6 else ((0.6 * (i % 3), z - 0.6 * (i % 3) - (i % 2)),):         # one is missing in front of the hall
            s.box(0, at, (low + high) / 2, x - 0.6 * (i % 2), 90, high - low, size=90)
    for i, up in enumerate((55, 800, 1590, z - 55)):        # and beams all around
        s.box(0, 0, up, x - 24 - 2 * i, y - 6 - i, (110, 84, 84, 110)[i], size=90)
    for i in range(10):
        at = -y / 2 + 45 + (y - 90) * (i + 0.5) / 10
        for j, (low, high) in enumerate(((112, 756), (844, 1546), (1634, z - 112))):
            kind = r.choice((0, 0, 1, 1, 2, 3))
            mid, tall = (low + high) / 2, high - low
            for side in (1, -1):
                out = side * (x / 2 - 60)
                if side == 1 and j == 1 and i in (5, 6):    # stays open, see hall()
                    continue
                if kind == 0:                               # a field of plates
                    n = r.choice((2, 3))
                    for k in range(n):
                        s.box(out + side * r.uniform(-14, 26), at, low + tall * (k + 0.5) / n, 50, 480 - 8 * k, tall / n - 14, size=26)
                elif kind == 1:                             # ribs
                    for k in range(5):
                        s.box(out + side * 8, at - 190 + 95 * k, mid, 46, 26, tall - 30, size=26)
                    s.box(out - side * 14, at, mid, 30, 486, tall - 8, size=26)
                elif kind == 2:                             # ducts
                    for k in range(3):
                        s.tube(out + side * 4, at - 150 + 150 * k, mid, 52, tall - 4, 12, size=60)
                    s.box(out + side * 12, at, low + tall * 0.3, 90, 470, 36, size=26)
                else:                                       # left open, a floor inside
                    s.box(out - side * 60, at, low + 40, 130, 488, 26, size=26).box(out - side * 40, at + r.uniform(-120, 120), mid, 60, 120, tall - 20, size=26)
                    s.box(out - side * 26, at, high - 60, 40, 486, 90, size=26)
    for end in (-1, 1):                                     # rods and teeth at both ends, for the next one
        for k in range(12):
            s.box(r.uniform(-330, 330), end * (y / 2 + 24), 140 + 180 * k + r.uniform(-30, 30), r.uniform(60, 190), 70, r.uniform(40, 90), size=40)
        for k in range(22):
            s.tube(-380 + 760 * r.random(), end * (y / 2 + 40), r.uniform(60, z - 60), 4.5, 130, 6, roll=90, size=9)
    for k in range(9):                                      # its underside
        s.box(r.uniform(-120, 120), -2600 + 650 * k, -14, 560, 120, 60, size=60)
    hall(s)
    return s, Shape().box(0, 0, z / 2, x, y, z)


def hall(s):
    """The part of the great one that one looks into when it stands: two floors, a stair between them and a doorway, all of it cast already. 11 m wide, 6 m deep, y from 45 to 1137, z from 842 to 1548."""
    s.box(-40, 860, 1196, 350, 554, 26, size=26).box(96, 860, 1192, 78, 556, 60, size=60)                # the upper floor and its beam
    for k in range(15):                                     # the stair, solid below
        up = 844 + 24.4 * (k + 1)
        s.box(-60, 150 + 30 * k, (up + 842) / 2 - 1, 190 - 0.4 * (k % 2), 30, up - 842, size=24)
    for k in range(5):                                      # its wall towards the front, in steps
        s.box(46, 170 + 95 * k, 842 + (150 + 74 * k) / 2, 18, 94, 150 + 74 * k, size=26, bevel=1.5)
    for y0, y1, z0, z1 in ((45, 300, 1210, 1546), (460, 620, 1210, 1546), (300, 460, 1450, 1546), (620, 1137, 1209, 1546), (560, 800, 843, 1183), (930, 1137, 843, 1183), (800, 930, 1090, 1183)):   # its back wall: a doorway on each floor
        s.box(-207, (y0 + y1) / 2, (z0 + z1) / 2, 18, y1 - y0 - 1, z1 - z0, size=40, bevel=2)
    for y in (1064,):                                       # a column, a duct, and the row of rods that waits for a railing
        s.box(96, y, 1010, 56, 56, 338, size=56, bevel=3).box(96, y + 4, 1384, 50, 50, 326, size=50, bevel=3)
    s.tube(-120, 591, 1490, 34, 1088, 12, roll=90, size=60)
    for k in range(9):
        s.box(124, 610 + 60 * k, 1262, 4, 4, 90, size=20)


def yoke():
    """Two of them would be one: trolleys, beams and ropes that carry the great block. Origin at the middle of its top."""
    s = Shape()
    for i, at in enumerate((-1900, 1900)):
        s.box(0, at, YOKE + 30, 520, 150, 60 - i, size=60, bevel=3).box(0, at, YOKE + 84, 180, 420, 52, size=50, bevel=2)
        for sx in (-1, 1):
            s.box(sx * 220, at, YOKE - 20, 60, 190, 46, size=46, bevel=2)
            s.box(sx * 220, at, 26, 90, 220, 56, size=46, bevel=2)
            for k in range(4):
                s.path([(sx * 220, at - 60 + 40 * k, 40 + (YOKE - 60) * q / 3) for q in range(4)], 5, 6, size=60)
        for k in range(4):
            for sx in (-1, 1):
                s.tube(sx * 62, at - 165 + 110 * k, YOKE + 122, 34, 22, 16, pitch=90, size=40)
    s.box(0, 0, YOKE + 86, 90, 3500, 40, size=40)
    return s


# --- Walls ----------------------------------------------------------------------------------------

def wall(pieces, slits):
    """20 x 20 m of the finished wall, faces +X, origin at the lower edge in the middle. `pieces`: from and to along Y, from and to along Z, and how far each one sticks out.
    Few and large, smooth, with thin joints. Between some of them a slit stays open, deep enough to be black, with what runs inside: `slits`: (y, z, length, along Z)."""
    s = Shape(relief=True).box(-190, 0, 1000, 20, 2000, 2000, size=400)
    for k, (y0, y1, z0, z1, front) in enumerate(pieces):
        y, z, wide, tall = (y0 + y1) / 2, (z0 + z1) / 2, y1 - y0 - 6, z1 - z0 - 6
        s.box(front - 88 - 0.5 * k, y, z, 176, wide, tall, size=100, bevel=8)
        for side in (-1, 1):                                # shallow edges, a second and thinner line beside every joint
            s.box(front + 0.5, y + side * (wide / 2 - 46), z, 5, 60, tall - 32, size=5, bevel=1.5)
        s.box(front + 0.2, y, z0 + 60, 5, wide - 160, 60, size=5, bevel=1.5)
        rows, columns = max(1, round((tall - 200) / 330)), max(1, round((wide - 180) / 330))
        for i in range(columns):                            # where the forms were tied together
            for j in range(rows):
                s.tube(front + 0.6, y + (i - (columns - 1) / 2) * 330, z + 40 + (j - (rows - 1) / 2) * 330, 9, 3.4, 10, pitch=90, size=5)
    for y, z, long, upright in slits:
        for k, (off, radius) in enumerate(((-14, 7), (6, 11), (20, 4))):
            s.tube(-96 - 8 * k, y + (off if upright else 0), z + (0 if upright else off), radius, long, 10, roll=0 if upright else 90, size=2 * radius)
        for k in range(round(long / 400)):
            at = -long / 2 + 200 + 400 * k
            s.box(-86, y + (0 if upright else at), z + (at if upright else 0), 12, 62 if upright else 10, 10 if upright else 62, size=10)
    return s, Shape().box(-90, 0, 1000, 180, 2000, 2000)


WALL_A = ((-1000, 180, 0, 780, 26), (-1000, 180, 780, 2000, 0), (240, 1000, 0, 1180, 8), (240, 1000, 1180, 2000, 48)), ((210, 1000, 1990, True),)
WALL_B = ((-1000, 1000, 0, 560, 12), (-1000, -260, 614, 2000, 44), (-260, 1000, 614, 1300, 0), (-260, 1000, 1300, 2000, 24)), ((0, 587, 1990, False),)


# --- Steel -------------------------------------------------------------------------------------------

def frame():
    """A cell of what is not filled yet: 400 x 600, 400 high, origin in the middle of its underside."""
    x, y, z = 200, 300, 400
    s = Shape()
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        s.box(sx * (x - 11), sy * (y - 11), z / 2, 22, 22, z - i * 0.6, size=60, bevel=1.5)
        s.box(sx * (x - 11), sy * (y - 11), 14, 34, 34, 10, size=10)
    for k, up in enumerate((11, z - 11)):
        for side in (-1, 1):
            s.box(0, side * (y - 11), up, 2 * x - 40, 18, 20 - k * 0.4, size=30, bevel=1)
            s.box(side * (x - 11), 0, up, 18, 2 * y - 40, 20 - k * 0.4, size=30, bevel=1)
    s.box(x - 11, 0, z / 2, 7, 9, math.hypot(560, 360), roll=math.degrees(math.atan2(560, 360)), size=20)
    s.box(-x + 11, 0, z / 2, 7, 9, math.hypot(560, 360), roll=-math.degrees(math.atan2(560, 360)), size=20)
    return s, Shape().box(0, 0, z / 2, 2 * x, 2 * y, z)


def arm():
    """A machine that works on a wall: shoe on a rail at x = 0, two parts of an arm, a torch at (612, 0, -86)."""
    s = Shape().box(16, 0, 0, 32, 120, 150, size=60, bevel=3).box(48, 0, 20, 44, 84, 96, bevel=2)
    s.tube(66, 0, 40, 34, 104, 16, roll=90, size=50)

    def part(x0, z0, x1, z1, wide, tall):
        long = math.hypot(x1 - x0, z1 - z0)
        up = math.degrees(math.atan2(z1 - z0, x1 - x0))
        for side in (-1, 1):
            s.box((x0 + x1) / 2, side * wide / 2, (z0 + z1) / 2, long, 9, tall, pitch=up, size=30, bevel=1)
        s.box((x0 + x1) / 2, 0, (z0 + z1) / 2, long * 0.86, wide - 6, tall * 0.4, pitch=up, size=20)

    part(66, 40, 330, 190, 74, 40)
    part(330, 190, 590, 20, 52, 28)
    s.tube(330, 0, 190, 28, 92, 16, roll=90, size=40).tube(590, 0, 20, 19, 66, 14, roll=90, size=30)
    s.path([(80, 30, 70), (190, 34, 160), (330, 34, 226), (470, 28, 140), (580, 16, 40), (606, 4, -20)], 4, 7, size=12)
    s.box(596, 0, -14, 26, 34, 54, bevel=2).tube(606, 0, -58, 7, 56, 10, pitch=12, size=12)
    s.box(-6, 0, 190, 60, 46, 60, size=40, bevel=2)
    return s


def rail():
    """What the trolleys run on, 10 m along +X. They run at z = 0, below hangs nothing, above it a beam and the plates that hold it."""
    s = Shape().box(500, 0, 34, 1000, 13, 68, size=60).box(500, 0, 4, 999, 54, 10, size=60).box(500, 0, 72, 998, 76, 12, size=60)
    for i in range(5):
        s.box(100 + 200 * i, 0, 38, 9, 60, 58, size=20)
    for x in (250, 750):
        s.box(x, 0, 96, 60, 90, 38, size=38, bevel=2)
    return s


def net():
    """10 x 10 m between its own ropes. Sags by 60 cm in the middle. A thin plate is its collision."""
    s = Shape()
    half, n = NET / 2, 16

    def low(u, v):
        return -60.0 * math.cos(math.pi * u / NET) * math.cos(math.pi * v / NET)

    for i in range(n + 1):
        u = -half + NET * i / n
        thick = 3.4 if i in (0, n) else 1.5
        for along in (True, False):
            points = [(u, -half + NET * k / 6, low(u, -half + NET * k / 6)) if along else (-half + NET * k / 6, u, low(-half + NET * k / 6, u) + 1.5) for k in range(7)]
            s.path(points, thick, 5, size=20 if i % 4 == 0 else 6)
    return s, Shape().box(0, 0, -34, NET, NET, 20)


LAMP = (104.0, 62.0)                    # the glass of a work lamp


def lamp():
    """The head of a work lamp. Origin at the middle of its glass, it shines along +X. Six lamps in a housing with flaps, a frame to hang it up or to put it on a pole."""
    y, z = LAMP
    s = Shape().box(-21, 0, 0, 38, y + 12, z + 12, size=60, bevel=3)
    for k in range(7):                                      # what cools it
        s.box(-46, -45 + 15 * k, 0, 16, 3, z - 4, size=16)
    for side in (-1, 1):
        s.box(6, side * (y / 2 + 9), 0, 3, 22, z + 14, yaw=-side * 58, size=22).box(6, 0, side * (z / 2 + 9), 3, y + 16, 22, pitch=side * 58, size=22)
        s.box(-22, side * (y / 2 + 16), 0, 11, 5, z + 40, size=30).tube(-22, side * (y / 2 + 12), 0, 9, 14, 12, roll=90, size=16)
        s.box(-22, 0, side * (z / 2 + 21), 11, y + 37, 5, size=30)
        s.box(-1, 0, side * 0.1 + side * z / 6, 4, y, 2.4, size=16)
    for at in (-52, -17.3, 17.3, 52):
        s.box(-1, at, 0, 4.4, 2.4, z, size=16)
    return s


def beam():
    """Its glass and its light in the air, 16 m long."""
    y, z = LAMP
    s = Shape()
    for j in (-1, 0, 1):
        for k in (-1, 0, 1):
            s.box(1.4 + 0.01 * (j + 2 * k), 34.7 * j, 20.4 * k, 1.2, 30, 16)
    points, normals, triangles, n = [], [], [], 28
    for i, along in enumerate((6, 160, 400, 800, 1600)):
        for k in range(n):
            c, q = math.cos(math.tau * k / n), math.sin(math.tau * k / n)
            points.append((along, (46 + 0.40 * along) * c, (27 + 0.40 * along) * q))
            normals.append(kit_lib.unit((-0.40, c, q)))
            if i:
                a, b = (i - 1) * n + k, (i - 1) * n + (k + 1) % n
                triangles += [(a, b, b + n), (a, b + n, a + n)]
    s.parts.append((5000.0, lambda m, error: kit_lib.append_buffers(m, points, normals, triangles)))
    return s


def weld():
    """A ball of 1 m."""
    points, normals, triangles, n, rows = [], [], [], 24, 12
    for i in range(rows + 1):
        up, out = math.cos(math.pi * i / rows), math.sin(math.pi * i / rows)
        for k in range(n):
            v = (out * math.cos(math.tau * k / n), out * math.sin(math.tau * k / n), up)
            points.append(tuple(100 * q for q in v))
            normals.append(v)
            if i:
                a, b = (i - 1) * n + k, (i - 1) * n + (k + 1) % n
                triangles += [(a, a + n, b + n), (a, b + n, b)]
    s = Shape()
    s.parts.append((5000.0, lambda m, error: kit_lib.append_buffers(m, points, normals, triangles)))
    return s


def rods():
    """Iron that sticks out of a block where the next one will join it: along +X, 380 wide along Y, the origin is the upper edge of the block. Nothing of it reaches higher than 30 below that."""
    r, s = random.Random(47), Shape()
    for row, z in enumerate((-40, -76)):
        for k in range(10):
            y, long = -180 + 40 * k + r.uniform(-4, 4), r.uniform(38, 78)
            if r.random() < 0.3:                            # bent out of the way
                side = r.choice((-1, 1))
                s.path([(-3, y, z), (long * 0.45, y, z), (long * 0.62, y + 8 * side, z - 3), (long * 0.7, y + 26 * side, z - 7)], 1.5, 6, size=8)
            else:
                s.path([(-3, y, z), (long, y + r.uniform(-3, 3), z + r.uniform(-4, 3))], 1.5, 6, size=8)
    for k, x in enumerate((14, 31)):                        # tied together across
        s.path([(x, -188, -43.5 + k), (x + 2, 0, -44.5 + k), (x, 186, -43 + k)], 1.0, 5, size=8)
    return s


def swing():
    """Somebody found the time for this: a board on two ropes, 255 below the beam that it hangs from. The origin is the lower side of the beam, which runs along Y."""
    s = Shape().box(0, 0, -SWING, 25, 66, 3.4, size=30, bevel=0.6)
    for side in (-1, 1):
        y = side * 27
        s.path([(0, y, 0), (1.2, y + side * 0.8, -SWING * 0.35), (-0.8, y - side * 0.5, -SWING * 0.7), (0, y, -SWING - 3)], 1.3, 7, size=30)
        s.path([(0, y, 1), (12, y, 3), (13, y, 23), (0, y, 25), (-13, y, 23), (-12, y, 3), (0, y, 1)], 1.3, 7, size=12)       # around the beam
        s.box(0, y, -SWING - 4.5, 5, 5, 5, yaw=30, size=6, bevel=1).box(0, y, -5, 4.4, 5, 6, yaw=20, size=6, bevel=1)           # knots
        s.path([(0, y, -SWING - 6), (2, y + 1, -SWING - 14), (1, y + 3, -SWING - 21)], 0.9, 5, size=6)
    return s


# --- The player builds ---------------------------------------------------------------------------------------

def stone():
    """A small block. The crane takes it at its ends (+-Y)."""
    x, y, z = STONE
    s = Shape().box(0, 0, -29, x - 6, y - 6, 52, size=60)
    for i in range(2):
        s.box(0, -74.6 + 149.2 * i, -8 - 0.4 * i, x, 146, 16, size=30, bevel=1.5)
    for i, side in enumerate((-1, 1)):
        s.box(side * (x / 2 - 17), 0, -z / 2 - 8, 33, y - 1 - i, z - 17, size=33, bevel=2)
        s.box(0, side * (y / 2 - 17), -z / 2 - 7.6, x - 2 - i, 33, z - 18, size=33, bevel=2)
        s.box(0, side * (y / 2 - 1), -34, 92, 7, 26, size=20, bevel=1.5)            # a ledge for the claws
    s.box(0, 0, -72, x - 50, 24, 80, size=24).box(0, 0, -71, 24, y - 50, 78, size=24)
    return s, Shape().box(0, 0, -z / 2, x, y, z)


def ride_lamp():
    """Two warm tubes below the upper frame of a cage: whoever waits sees from afar that a block comes, and where it stands."""
    s = Shape()
    for side in (-1, 1):
        s.box(side * (BLOCK[0] / 2 - 13), 0, CAGE - 11.5, 5, 330, 6, size=60)
    return s


BRIDGE = (-880.0, 1260.0)               # where the bridge of the crane rests on its two runways, along the row


def bridge():
    """What the trolley of the player's crane runs on. Along +X, its lower side is z = 0. At both ends wheels, they run on a runway whose top is at z = 0 too."""
    x0, x1 = BRIDGE
    s = Shape()
    for i, side in enumerate((-1, 1)):
        s.box((x0 + x1) / 2, side * 62, 62 - 0.3 * i, x1 - x0 - 60, 26, 104, size=100, bevel=2)
        s.box((x0 + x1) / 2, side * 62, 5 - 0.3 * i, x1 - x0 - 62, 48, 9, size=100).box((x0 + x1) / 2, side * 62, 118 - 0.3 * i, x1 - x0 - 62, 46, 9, size=100)
        for k in range(10):
            at = x0 + 130 + (x1 - x0 - 260) * k / 9
            s.box(at, side * 62, 62, 7, 42, 104, size=30)
        s.box((x0 + x1) / 2, side * 96, 142, x1 - x0 - 160, 4, 4, size=30)            # railing of its gangway
        for k in range(8):
            s.box(x0 + 90 + (x1 - x0 - 180) * k / 7, side * 96, 122, 4, 5, 44, size=30)
    for i, x in enumerate((x0, x1)):
        s.box(x, 0, 66 - i * 0.4, 44, 330, 62, size=60, bevel=3)
        for y in (-130, 130):
            s.tube(x, y, 25, 25, 15, 18, pitch=90, size=50).box(x, y, 44, 40, 62, 26, size=30)
            s.box(x, y + math.copysign(40, y), 48, 30, 26, 34, size=26)               # buffers
    s.box(x0 + 120, 0, 96, 130, 96, 70, size=70, bevel=3)                             # its motor
    return s


def trolley():
    """Runs between the two beams of the bridge, z = 0 is their lower side. Below it hang the ropes."""
    s = Shape()
    for x in (-52, 52):
        for y in (-34, 34):
            s.tube(x, y, 22, 15, 9, 14, roll=90, size=30)
    s.box(0, 0, 26, 150, 58, 26, size=50, bevel=2).tube(0, 0, 62, 26, 54, 16, roll=90, size=50)
    s.box(0, 0, -17, 116, 176, 22, size=50, bevel=2)
    for side in (-1, 1):
        s.box(side * 44, 0, 5, 12, 50, 44, size=20).tube(side * 30, 0, -36, 17, 9, 14, roll=90, size=30)
        s.box(0, side * 106, -20, 30, 44, 10, size=20)                                # what holds its lamps
    return s


def hoist_rope():
    """1 m of what hangs from the trolley. It gets stretched."""
    s = Shape()
    for x in (-30, 30):
        for y in (-13, 13):
            s.box(x, y, -50, 2.6, 2.6, 100, size=30)
    return s


def grab():
    """Holds a stone at both ends. z = 0 is its upper side."""
    y = STONE[1] / 2
    s = Shape().box(0, 0, 30, 60, 2 * y - 30, 26, size=40, bevel=2).box(0, 0, 62, 92, 52, 40, size=40, bevel=3)
    for x in (-30, 30):
        s.tube(x, 0, 84, 15, 34, 14, roll=90, size=30)
    for i, side in enumerate((-1, 1)):
        s.box(0, side * (y + 8), -2, 74, 9, 92 - 0.4 * i, size=20, bevel=1.5)
        s.box(0, side * (y + 5), -45, 60, 11, 7, size=11)                             # the claw
        s.box(0, side * (y - 8), 44, 40, 34, 18, size=20, bevel=1.5)
        s.box(0, side * (y - 60), 8, 30, 26, 16, size=20)                             # rests on the stone
    return s


def house():
    """What the site sets on top of the player's stones: a gate with steps in it, so the way stays open. Origin in the middle of the row, at the height of the lower landing, +X leads
    up. Its underside follows the stones, whichever of them are there."""
    r = random.Random(77)
    u0, u1, half, top = HOUSE
    middle = ROW / 2
    s, c = Shape(), Shape()

    def solid(a, b, y0, y1, z0, z1, **more):
        s.box((a + b) / 2 - middle, (y0 + y1) / 2, (z0 + z1) / 2, b - a, y1 - y0, z1 - z0, **more)
        c.box((a + b) / 2 - middle, (y0 + y1) / 2, (z0 + z1) / 2, b - a, y1 - y0, z1 - z0)

    cuts = [u0] + [(a[0] + STONE[0] + b[0]) / 2 for a, b in zip(SEATS, SEATS[1:])] + [u1]
    low = lambda u: SEATS[max(i for i in range(5) if cuts[i] <= u)][1] + 0.5
    steps = [*TREADS, (u1, None)]
    for (a, z), (b, _) in zip(steps, steps[1:]):                                      # the steps, thick enough to rest on the stones
        parts = [a, *(q for q in cuts[1:-1] if a < q < b), b]
        for q, w in zip(parts, parts[1:]):
            solid(q, w, -half + 48, half - 48, low(q), z, size=60)
    ceiling = 432.0
    pillars = ((u0, 95.0), (330.0, 415.0), (690.0, 775.0), (1015.0, u1))
    for i, side in enumerate((-1, 1)):
        y0, y1 = sorted((side * (half - 50 - 0.4 * i), side * half))
        for a, b in zip(cuts, cuts[1:]):                                              # the foot of its walls, high enough to lean on
            floor = max(z for q, z in TREADS if q < b)
            solid(a, b, y0, y1, low(a), floor + 112, size=60, bevel=1.5)
        for a, b in pillars:
            solid(a, b, *sorted((side * (half - 56), side * (half - 1.5 - i))), 60, ceiling + 10, size=60, bevel=2)
        for (_, a), (b, _) in zip(pillars, pillars[1:]):                              # a rib below the ceiling
            s.box((a + b) / 2 - middle, side * (half - 27), ceiling - 24, b - a + 8, 40, 60, size=40)
    solid(u0, u1, -half + 3, half - 3, ceiling, ceiling + 90, size=90, bevel=3)
    solid(u0 + 40, u1 - 40, -half + 62, half - 62, ceiling + 85, top - 40, size=200)
    for k in range(5):                                                                # above, fields between frames like the great one
        x = u0 + 45 + (u1 - u0 - 90) * k / 4 - middle
        s.box(x, 0, (ceiling + 85 + top) / 2, 78 - k * 0.5, 2 * half - 0.8 * k, top - ceiling - 86, size=78, bevel=2)
    for i, z in enumerate((ceiling + 285, top - 38)):
        s.box(0, 0, z, u1 - u0 - 6 - 3 * i, 2 * half - 10 - 4 * i, 74, size=74, bevel=2)
    for side in (-1, 1):
        for k in range(4):
            x = u0 + 45 + (u1 - u0 - 90) * (k + 0.5) / 4 - middle
            for z0, z1 in ((ceiling + 92, ceiling + 246), (ceiling + 324, top - 78)):
                kind, mid, tall = r.choice((0, 0, 1, 2)), (z0 + z1) / 2, z1 - z0
                if kind == 0:
                    s.box(x, side * (half - 52), mid, 176, 40, tall - 12, size=40, bevel=2)
                elif kind == 1:
                    for q in range(4):
                        s.box(x - 66 + 44 * q, side * (half - 46), mid, 16, 40, tall - 8, size=16)
                else:
                    for q in range(3):
                        s.tube(x - 56 + 56 * q, side * (half - 48), mid, 21, tall - 2, 10, size=40)
    for k, x in enumerate((-430, -140, 140, 430)):                                    # eyes for the ropes
        for y in (-100, 100):
            s.box(x, y, top + 4, 60, 34, 34, size=30, bevel=2).tube(x, y, top + 30, 13, 20, 12, roll=90, size=20)
    c.box(0, 0, (ceiling + top) / 2, u1 - u0, 2 * half, top - ceiling)
    return s, c


# --- Build --------------------------------------------------------------------------------------------------

if __name__ != 'build_kit_builders':      # place_builders.py only wants the sizes
    metal, rope = existing('M_Metal'), existing('M_Cable')
    raw = own_material('M_Builders_Raw', (EVEN, CLEAN, FORMED), **RAW)
    done = own_material('M_Builders_Done', (EVEN, LIMED), **DONE)
    primer = own_material('M_Builders_Primer', PRIMED, **PRIMER)
    own_material('M_Builders_Track', (EVEN, CLEAN, TRACK), **RAW)
    for name, changes, look in (('Raw', (EVEN, CLEAN, FORMED), RAW), ('Done', (EVEN, LIMED), DONE), ('Primer', PRIMED, PRIMER), ('Iron', (EVEN,), IRON)):      # for SM_Block, which is scaled
        own_material(f'M_Builders_{name}_Box', changes, **look, world=True)
    light = glowing('M_Builders_Beam', BEAM, two_sided=True, Color=(0.115, 0.125, 0.132), Glass=(9.0, 9.8, 10.4))
    arc = glowing('M_Builders_Weld', WELD, Color=(0.62, 0.80, 1.0))
    for name, look in STOCKS.items():
        painted_light(f'M_Builders_{name}', STOCK, **look)
    meshes = {}

    def add(name, shape, material=metal, **more):
        shape, hull = shape if isinstance(shape, tuple) else (shape, None)
        meshes[name] = static_mesh(name, shape, material, hull, **more)

    add('SM_Builders_Block', block(), raw)
    add('SM_Builders_Block_Railed', railed(), raw)
    add('SM_Builders_Cage', cage(), primer, thin=5.0)
    add('SM_Builders_Great', great(), raw, lod_scale=1.0)
    add('SM_Builders_Yoke', yoke(), lod_scale=1.0)
    add('SM_Builders_Wall_A', wall(*WALL_A), done)
    add('SM_Builders_Wall_B', wall(*WALL_B), done)
    add('SM_Builders_Frame', frame(), primer, thin=9.0)
    add('SM_Builders_Arm', arm(), lod_scale=1.5)
    add('SM_Builders_Rail', rail(), thin=20.0)
    add('SM_Builders_Net', net(), rope)
    add('SM_Builders_Lamp', lamp(), primer)
    # Rays of place_lib.py that look for walls pass through everything that is called Dust or Sparks
    add('SM_Builders_Dust', beam(), light, lods=False)
    add('SM_Builders_Sparks', weld(), arc, lods=False)
    add('SM_Builders_Ride_Cage', cage()[0], primer, thin=5.0)        # only to look at, what is solid belongs to SM_Builders_Block_Railed
    add('SM_Builders_Ride_Lamp', ride_lamp(), existing('M_Light_Warm'), lods=False)
    add('SM_Builders_Stone', stone(), raw)
    add('SM_Builders_Bridge', bridge(), primer, lod_scale=1.0)
    add('SM_Builders_Trolley', trolley(), lod_scale=1.0)
    add('SM_Builders_Hoist_Rope', hoist_rope(), rope, lods=False)
    add('SM_Builders_Grab', grab(), lod_scale=1.0)
    add('SM_Builders_House', house(), raw, lod_scale=1.0)
    add('SM_Builders_Rods', rods(), thin=3.0)
    add('SM_Builders_Swing', swing(), existing('M_Rope'), lod_scale=1.0)
    RESULT = report(meshes)
