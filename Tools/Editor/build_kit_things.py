"""Builds things that people left behind, in /Game/Stratum/Greybox: furniture, vessels, tools, cloth. Units are cm. Safe to run again.
Needs build_textures.py, build_kit.py and build_kit_demo.py. thing() in round_place.py puts one down with all its parts, the table is there too.

They are rare in the world, one can stand right in front of them and pick out every edge. So they have more triangles than the kit, and chamfers.
Everything stands on z = 0 with its front towards +X. A mesh has one material, so a wooden grip is a mesh of its own at the same place.
No letters and no numbers anywhere.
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
import round_lib
importlib.reload(round_lib)
import rubble_shapes
importlib.reload(rubble_shapes)
import tube_lib
importlib.reload(tube_lib)
import loose_lib
importlib.reload(loose_lib)
from kit_lib import cross, custom, dot, existing, lib, material, mel, new_material, report, static_mesh, sub, unit
from round_lib import Faces, Hull, Line, Round, moved, rounded, smooth_path

ALWAYS = 5000.0             # `size` of parts that stay in every LOD


# --- Materials ------------------------------------------------------------------------

# Two tones out of clouds, and dust on everything that faces up. GRAIN: 1 for wood, whose UVs run along the boards (see grain in round_lib.py),
# 0 for clouds from three sides, which need neither UVs nor a main direction.
WORN = '''
float3 first, fine;
if (GRAIN)
{
    first = Texture2DSample(Clouds, CloudsSampler, UV * float2(0.35, 5.0)).rgb;
    fine = Texture2DSample(Clouds, CloudsSampler, UV * float2(1.1, 23.0) + 0.37).rgb;
}
else
{
    float3 q = Pos / TILE + 7.3 * Instance;
    first = (Texture2DSample(Clouds, CloudsSampler, q.xy).rgb + Texture2DSample(Clouds, CloudsSampler, q.yz + 0.37).rgb + Texture2DSample(Clouds, CloudsSampler, q.zx + 0.71).rgb) / 3.0;
    q *= 5.3;
    fine = (Texture2DSample(Clouds, CloudsSampler, q.xy).gbr + Texture2DSample(Clouds, CloudsSampler, q.yz + 0.13).gbr + Texture2DSample(Clouds, CloudsSampler, q.zx + 0.53).gbr) / 3.0;
}
float tone = saturate(0.5 + 1.9 * (first.r - 0.5) + 1.3 * (fine.g - 0.5));
float dust = DUST * saturate(normalize(Normal).z) * saturate(0.6 + 1.5 * (first.b - 0.5) + (fine.r - 0.5));
Rough = lerp(ROUGH + 0.25 * (fine.b - 0.5), 0.95, dust);
float3 color = lerp(DARK, LIGHT, tone) * lerp(0.75, 1.1, Instance);
MORE
return lerp(color, float3(0.10, 0.093, 0.08), dust);
'''

# Only for SM_Hammock: coarse threads over and under each other, which fade before they are finer than a pixel, faded stripes that run together where the cloth is
# gathered, and the seam of the hem. `wide` is that of cloth() in hammock()
WOVEN = '''
float wide = 9.0 + 37.0 * pow(saturate(1.0 - Pos.x * Pos.x / 10816.0), 0.55);
float across = abs(Pos.y) / wide;
float cord = step(104.6, abs(Pos.x));
float stripe = max(1.0 - smoothstep(0.075, 0.095, abs(across - 0.60)), 1.0 - smoothstep(0.018, 0.034, abs(across - 0.76)));
color *= lerp(1.0, float3(0.62, 0.33, 0.25), 0.85 * stripe * (1.0 - cord));
float2 thread = float2(Pos.x, 46.0 * Pos.y / wide) / 0.55;
float2 middle = 2.0 * frac(thread) - 1.0;
float bend = frac(0.5 * (floor(thread.x) + floor(thread.y))) > 0.25 ? middle.y : middle.x;
float2 pixel = fwidth(thread);
color *= lerp(0.88, lerp(1.08, 0.48, bend * bend), saturate(1.6 - 2.0 * max(pixel.x, pixel.y)) * (1.0 - cord));
color *= 1.0 - 0.45 * (1.0 - smoothstep(0.004, 0.012, abs(across - 0.93))) * step(0.35, frac(Pos.x / 1.6)) * (1.0 - cord);
'''


def worn(name, light, dark, rough, tile=60.0, dust=0.35, grain=False, more=''):
    mat, node = new_material(name, used_with_instanced_static_meshes=True)
    code = WORN.replace('MORE', more)
    for key, value in (('GRAIN', str(int(grain))), ('TILE', f'{tile:.1f}'), ('DUST', f'{dust:.3f}'), ('ROUGH', f'{rough:.3f}'),
                       ('DARK', f'float3({dark[0]:.4f}, {dark[1]:.4f}, {dark[2]:.4f})'), ('LIGHT', f'float3({light[0]:.4f}, {light[1]:.4f}, {light[2]:.4f})')):
        code = code.replace(key, value)
    clouds = lib.load_asset('/Game/Stratum/Textures/T_Noise')
    if not clouds:
        raise RuntimeError('T_Noise is missing. Run build_textures.py first.')
    position = node(unreal.MaterialExpressionVertexInterpolator, -900, 0)
    if not mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -1100, 0), '', position, ''):
        raise RuntimeError(f'{name}: local position was not connected')
    output = unreal.CustomOutput()
    output.set_editor_property('output_name', 'Rough')
    output.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    color = custom(node, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, [output],
                   Pos=(position, ''), UV=(node(unreal.MaterialExpressionTextureCoordinate, -900, 150), ''), Normal=(node(unreal.MaterialExpressionVertexNormalWS, -900, 250), ''),
                   Instance=(node(unreal.MaterialExpressionPerInstanceRandom, -900, 350), ''),
                   Clouds=(node(unreal.MaterialExpressionTextureObject, -900, 450, texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), ''))
    # Darker near other things, as in material() of kit_lib
    near = node(unreal.MaterialExpressionDistanceToNearestSurface, -900, 1200)
    mel.connect_material_expressions(node(unreal.MaterialExpressionWorldPosition, -1100, 1200), '', near, '')
    room = custom(node, kit_lib.OCCLUSION, unreal.CustomMaterialOutputType.CMOT_FLOAT1, Unused=(near, ''))
    shaded, shine = node(unreal.MaterialExpressionMultiply, -200, 0), node(unreal.MaterialExpressionMultiply, -200, 300, const_b=0.5)
    links = (mel.connect_material_expressions(color, '', shaded, 'A'), mel.connect_material_expressions(room, '', shaded, 'B'), mel.connect_material_expressions(room, '', shine, 'A'),
             mel.connect_material_property(shaded, '', unreal.MaterialProperty.MP_BASE_COLOR), mel.connect_material_property(shine, '', unreal.MaterialProperty.MP_SPECULAR),
             mel.connect_material_property(color, 'Rough', unreal.MaterialProperty.MP_ROUGHNESS))
    if not all(links):
        raise RuntimeError(f'{name}: something was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


# --- Shapes that only things need ---------------------------------------------------------

def polar(radius, angle, a=0.0, b=0.0):
    return a + radius * math.cos(math.radians(angle)), b + radius * math.sin(math.radians(angle))


class Thing(Round):
    """Ends of tubes stay closed, one sees them from close by."""

    def separate(self):
        """The kit moves faces that are closer than 3 mm apart, which would bend the small parts here out of shape. They are only seen from close by,
        where the depth buffer can tell half a millimeter apart. Nothing may lie in the very same plane though."""
        return []

    def tube(self, *place, closed=True, **more):
        return super().tube(*place, closed=closed, **more)

    def rod(self, p, q, r0, r1=None, sides=12, size=None):
        """A round stick from one point to another."""
        return self.path([p, q], (lambda t: r0 + ((r1 if r1 is not None else r0) - r0) * t), sides, size=size)

    def skin(self, rings, size=ALWAYS, first=True, last=True):
        """A closed soft surface through rings of points, for leather and cloth. Rings may turn back into the shape. `first`, `last`: lids there."""
        def build(out, error):
            around, along = (1, 1) if error < 0.25 else (2, 1) if error < 0.6 else (3, 2)
            used = rings[::along] + ([rings[-1]] if (len(rings) - 1) % along else [])
            used = [ring[::around] for ring in used]
            n, m = len(used[0]), len(used) - 1
            vertices, normals, triangles = [], [], []
            for i, ring in enumerate(used):
                for j, p in enumerate(ring):
                    side = sub(ring[(j + 1) % n], ring[j - 1])
                    normals.append(unit(cross(side, sub(used[min(i + 1, m)][j], used[max(i - 1, 0)][j]))))
                    vertices.append(p)
                    if i:
                        a, b = (i - 1) * n + j, (i - 1) * n + (j + 1) % n
                        triangles += [(a, b, b + n), (a, b + n, a + n)]
            volume = sum(dot(vertices[a], cross(vertices[b], vertices[c])) for a, b, c in triangles)
            if volume < 0:
                normals = [tuple(-v for v in d) for d in normals]
            out.add(vertices, normals, triangles)
            for lid, ring, other in ((first, used[0], used[1]), (last, used[-1], used[-2])):
                if lid:
                    middle, before = (tuple(sum(p[k] for p in points) / n for k in range(3)) for points in (ring, other))
                    n_lid = unit(cross(sub(ring[n // 3], ring[0]), sub(ring[2 * n // 3], ring[0])))
                    if dot(n_lid, sub(middle, before)) < 0:
                        n_lid = tuple(-v for v in n_lid)
                    out.add([middle, *ring], [n_lid] * (n + 1), [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)])
        return self.part(size, build)

    def plate(self, corners, thick, size=None):
        """A flat piece with straight edges, for paper and torn things. The corners go around it once, it has to be convex."""
        n = unit(cross(sub(corners[1], corners[0]), sub(corners[2], corners[0])))
        front, back = [moved(p, (n, thick / 2)) for p in corners], [moved(p, (n, -thick / 2)) for p in corners]
        middle = tuple(sum(p[k] for p in corners) / len(corners) for k in range(3))

        def build(out, error):
            out.face(front, [n] * len(front))
            out.face(back, [tuple(-v for v in n)] * len(back))
            for i in range(len(front)):
                j = (i + 1) % len(front)
                side = unit(cross(n, sub(corners[j], corners[i])))
                if dot(side, sub(corners[i], middle)) < 0:
                    side = tuple(-v for v in side)
                out.face([front[i], front[j], back[j], back[i]], [side] * 4)
        return self.part(size or ALWAYS, build)


def oval(center, u, v, a, b, sides=16, bump=None):
    """A ring for skin(). `bump(angle)` is a factor."""
    points = []
    for i in range(sides):
        t = math.tau * i / sides
        k = bump(t) if bump else 1.0
        points.append(moved(center, (u, a * math.cos(t) * k), (v, b * math.sin(t) * k)))
    return points


def lying(kind, build, *turns, **more):
    """Something that fell over. Turns it and lowers it until it touches the floor. The first turn is the outermost."""
    def turned(s, z):
        with s.at(z=z):
            places = [s.at(**turn) for turn in turns]
            for place in places:
                place.__enter__()
            build(s)
            for place in reversed(places):
                place.__exit__(None, None, None)
        return s
    probe, out = turned(Thing(), 0.0), Faces()
    for _, part in probe.parts:
        part(out, 0.0)
    return turned(kind(**more), -min(p[2] for p in out.vertices))


def wood():
    return Thing(grain=True)


# --- Furniture --------------------------------------------------------------------------------

def stool():
    s = wood()
    s.lathe(0, 0, 41.4, [(0, 0), (15.6, 0), (16.6, 0.8), (17, 1.8), (17, 2.6), (16.5, 3.4), (15.6, 3.7), (12, 3.2), (6, 2.7), (0, 2.6)], 36, size=ALWAYS)
    feet = []
    for i in range(4):
        (x0, y0), (x1, y1) = polar(11.5, 45 + 90 * i), polar(18.5, 45 + 90 * i)
        s.rod((x0, y0, 41.8), (x1, y1, 0.25), 2.0, 1.45, 12)
        feet.append(((x0, y0), (x1, y1)))
    for i in range(4):
        z = 13 if i % 2 else 18
        ends = []
        for (x0, y0), (x1, y1) in (feet[i], feet[(i + 1) % 4]):
            t = 1 - z / 41.8
            ends.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z))
        s.rod(*ends, 1.05, sides=10)
    c = Hull().tube(0, 0, 43, 17, 4)
    return s, c.span(-13, 13, -13, 13, 0, 41)


def torn_strip(s, corner, along, down, length, seed, curl=3.0, columns=14):
    """Cloth that hangs from an edge, with a torn border. `along`: the edge, `down`: out of the furniture."""
    r = random.Random(seed)
    lengths = [length * r.uniform(0.35, 1.0) for _ in range(columns + 1)]
    lengths[0] = lengths[-1] = 0.12 * length

    def point(u, v):
        i = min(int(u * columns), columns - 1)
        f = u * columns - i
        reach = (lengths[i] * (1 - f) + lengths[i + 1] * f) * v
        wave = 0.7 * math.sin(9 * u + seed) * v
        p = moved(corner, (along, u), (down, 0.5 + wave + curl * v * v))
        return p[0], p[1], p[2] - reach
    s.sheet(columns, 4, point, size=6, thick=0.35, up=down)


def armchair():
    """The cloth. Seat 43 high."""
    def folds(x, y, z):
        return 0.35 * math.sin(0.42 * x + 0.9 * math.sin(0.21 * y)) * math.cos(0.31 * y + 0.13 * z)

    s = Thing()
    s.pad(-2, 0, 24.5, 66, 60, 21, 0.10, 4, 10, size=ALWAYS)                                 # body
    s.pad(6, 0, 38.5, 58, 49, 13, 0.42, 12, 5, lambda x, y, z: folds(x, y, z) - (1.6 * math.exp(-(x * x + y * y) / 260) if z > 0 else 0), size=ALWAYS)
    with s.at(-27, 0, 34, pitch=12):
        s.pad(-1, 0, 24, 15, 66, 58, 0.25, 10, 6, folds, size=ALWAYS)
        s.pad(8.2, 0, 25, 9, 47, 38, 0.5, 9, 5, folds)
        for y, z in ((-11, 17), (11, 17), (-11, 32), (11, 32)):                              # buttons
            s.pad(12.4, y, z, 1.4, 3, 3, 0.9, 4, 2.4)
    for side in (-1, 1):
        s.pad(0, side * 34, 37, 68, 14, 44, 0.22, 8, 6, folds, size=ALWAYS)
        s.path([(34.2, side * 28.6, 20), (34.6, side * 28.8, 52), (33.2, side * 31, 57.6), (33.2, side * 37, 57.6), (34.6, side * 39.2, 52), (34.2, side * 39.4, 20)], 0.55, 6)      # piping
    torn_strip(s, (31.2, -19, 30.5), (0.0, 34.0, 0.0), (1.0, 0.0, 0.0), 19, 3)
    torn_strip(s, (-26, 41.0, 50), (31.0, 0.0, 0.0), (0.0, 1.0, 0.0), 24, 8, 2.0)
    torn_strip(s, (33.8, 28.8, 46), (0.0, 9.5, 0.0), (1.0, 0.0, 0.0), 14, 5, 2.0, 6)
    c = Hull().span(-34, 34, -40, 40, 0, 45)
    for side in (-1, 1):
        c.span(-33, 33, side * 27, side * 41, 45, 58)
    return s, c.loft(Line((0, -34, 0), (0, 34, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations(), [(-36, 44), (-14, 44), (-24, 92), (-46, 92)])


def armchair_frame():
    s = wood()
    for x in (-29, 26):
        for y in (-27, 27):
            s.rod((x, y, 15), (x + (3 if x > 0 else -3), y * 1.06, 0.2), 2.7, 1.7, 14)
            s.tube(x, y, 14.2, 3.1, 1.2, sides=14)
    for side in (-1, 1):
        s.box(-2, side * 27, 14.6, 58, 3.4, 5, bevel=0.4)
    for x in (-31, 28):
        s.box(x, 0, 14.4, 3.4, 52, 4.6, bevel=0.4)
    for side in (-1, 1):                    # wooden ends on the arm rests
        s.box(27, side * 34, 59.6, 15, 8.5, 2.4, bevel=0.7)
    return s


def folding_table():
    """The top. 104 along Y, 62 deep, 74 high."""
    s = wood()
    for i in range(6):
        s.box(-25.75 + 10.3 * i, 0, 72.9, 10, 104, 2.2, bevel=0.25)
    for y in (-41, 0, 41):
        s.box(0, y, 70.6, 58, 5, 2.5, bevel=0.25)
    c = Hull().span(-31, 31, -52, 52, 69, 74)
    for y in (-36, 36):
        c.span(-27, 27, y - 3, y + 3, 0, 69)
    return s, c


def folding_legs():
    s = Thing()
    for side in (-1, 1):
        s.bar((-25, side * 35, 69.2), (25, side * 35, 1.6), 1.6, 3.2, bevel=0.25).bar((25, side * 37.4, 69.2), (-25, side * 37.4, 1.6), 1.6, 3.2, bevel=0.25)
        s.tube(0, side * 36.2, 35.4, 1.3, 6.4, sides=10, roll=90)
        for x, y in ((-25, 37.4), (25, 35)):
            s.pad(x, side * y, 1.4, 5.4, 3.0, 2.8, 0.6, 5, 4)                                 # rubber feet
        s.tube(25, side * 35, 68.6, 1.0, 5.6, sides=8, roll=90)
        s.tube(-25, side * 37.4, 68.6, 1.0, 5.6, sides=8, roll=90)
    for x, y in ((-25, 37.4), (25, 35)):
        s.tube(x * 0.86, 0, 35.4 - 33.8 * 0.86, 0.9, 2 * y, sides=10, roll=90)
    s.tube(-23.4, 0, 67.0, 0.8, 70, sides=8, roll=90)
    return s


def wooden_chair(s, broken=False):
    """Seat 45 high, back 88. `broken`: a stump instead of the front leg on the left, one slat is gone and one is split."""
    def leg(x, y, points, wide=3.6):
        for p, q in zip(points, points[1:]):
            s.bar((x + p[0], y, p[1]), (x + q[0], y, q[1]), wide, wide, bevel=0.4)
    for y in (-18, 18):
        if broken and y < 0:
            s.bar((18, y, 43.5), (18, y, 11.5), 3.6, 3.6, bevel=0.4)
            for dx, dy, z in ((-0.9, -0.7, 7.5), (0.8, -0.9, 9), (0.3, 0.9, 8.2)):              # splinters
                s.path([(18 + dx, y + dy, 13), (18 + 1.2 * dx, y + 1.2 * dy, z)], lambda t: 0.95 - 0.85 * t, 5)
        else:
            leg(18, y, [(0, 43.5), (0, 0)])
        s.bar((-18, y, 0), (-18, y, 45), 3.6, 3.8, bevel=0.4).bar((-18, y, 44), (-26, y, 88), 3.4, 3.6, bevel=0.4)
        s.box(0, y, 39.5, 33, 2, 5, bevel=0.3)
        s.box(0, y, 17 if not (broken and y < 0) else 20, 33, 1.8, 2.6, bevel=0.3)
    s.box(18, 0, 39.5, 2, 33, 5, bevel=0.3).box(-18, 0, 39.5, 2, 33, 5, bevel=0.3).box(-18, 0, 13, 1.8, 33, 2.6, bevel=0.3)
    if not broken:
        s.box(18, 0, 24, 1.8, 33, 2.6, bevel=0.3)
    for i in range(4):                      # seat
        s.box(-13.6 + 9.9 * i, 0, 44.8, 9.6, 41 if i else 32.2, 2.2, bevel=0.35)
    for i, z in enumerate((58, 69, 81)):
        x = -18 - 8 * (z - 44) / 44
        if broken and i == 1:
            s.box(x, -11.5, z - 0.6, 1.6, 10.5, 5.5, pitch=10, bevel=0.3, roll=4)
            s.path([(x, -6.6, z - 1.8), (x + 0.3, -3.2, z - 2.6)], lambda t: 1.0 - 0.9 * t, 5).path([(x, -6.6, z + 0.6), (x, -1.2, z + 0.4)], lambda t: 1.1 - 1.0 * t, 5)
        else:
            s.box(x, 0, z, 1.8, 33.5, 5.5 if i < 2 else 7.5, pitch=10, bevel=0.35)
    return s


def chair():
    c = Hull().span(-20, 20, -20, 20, 0, 46)
    return wooden_chair(wood()), c.loft(Line((0, -20, 0), (0, 20, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations(), [(-20, 46), (-16, 46), (-24, 88), (-28, 88)])


def chair_tipped():
    """On its side."""
    s = lying(wood, wooden_chair, dict(yaw=24), dict(roll=90))
    c = Hull()
    with c.at(z=20, yaw=24):
        c.span(-22, 20, -46, 0, -20, 20).span(-28, -16, -88, -46, -20, 20)
    return s, c


def chair_broken():
    """Three legs and a stump. It tips over the two legs beside the stump."""
    turns = dict(yaw=-45), dict(pitch=-20), dict(yaw=45)
    s = lying(wood, lambda s: wooden_chair(s, True), *turns)
    with s.at(47, -30, 1.8, yaw=63):        # the rest of the leg
        s.box(0, 0, 0, 9.5, 3.4, 3.4, bevel=0.4).path([(-4, 0.4, 0), (-8.5, 0.8, 0.3)], lambda t: 1.3 - 1.2 * t, 5)
    with s.at(38, 14, 1.0, yaw=-28):        # and of the slat
        s.box(0, 0, 0, 1.8 * 3, 17, 1.7, bevel=0.35)
    return s, Hull().span(-24, 24, -24, 24, 0, 48).span(-38, -20, -8, 18, 40, 84)


# --- Vessels --------------------------------------------------------------------------------------

def ear(s, y, z):
    """Where the handle of a bucket hangs."""
    s.box(0, y, z, 4.2, 0.9, 4.2, bevel=0.3, size=0.9).tube(0, y * 1.03, z, 0.75, 2.2, sides=8, roll=90)


def bail(tilt, radius, z, steps=16):
    """Half a circle of wire between the ears, `tilt` degrees down from upright towards +X."""
    c, d = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    return [(radius * math.sin(math.pi * i / steps) * d, radius * math.cos(math.pi * i / steps), z + radius * math.sin(math.pi * i / steps) * c) for i in range(steps + 1)]


BUCKET = 15.7, 26.0, 62.0             # handle: radius, height of the ears, tilt


def bucket_tall():
    s = Thing()
    s.lathe(0, 0, 0, [(9.6, 0.9), (9.9, 0.9), (10.0, 0), (10.6, 0), (10.8, 1.4), (12.05, 10), (12.45, 10.3), (12.55, 11.1), (12.25, 11.5), (13.85, 23), (14.4, 28.6), (15.1, 28.7), (15.4, 29.2),
                      (15.2, 29.8), (14.6, 30), (14.0, 29.6), (13.4, 23), (10.3, 1.9), (0, 1.6)], 32, smooth=True, size=ALWAYS)
    s.lathe(0, 0, 0.9, [(9.6, 0), (0, 0)], 32, size=20)
    radius, z, tilt = BUCKET
    for y in (-14.6, 14.6):
        ear(s, y, z)
    return s.path(bail(tilt, radius, z), 0.28, 8, size=1.5), Hull().tube(0, 0, 15, 15.5, 30)


def bucket_grip():
    line = bail(BUCKET[2], BUCKET[0], BUCKET[1], 40)[16:25]
    return wood().path(line, lambda t: 1.05 + 0.35 * math.sin(math.pi * t), 12, size=ALWAYS)


def bucket_dented():
    """Low and wide, out of enamel. Somebody drove something against it."""
    def dent(angle, h):
        return -3.4 * math.exp(-((angle - 1.1) / 0.36) ** 2 - ((h - 13) / 6.5) ** 2) + 0.9 * math.exp(-((angle - 1.9) / 0.4) ** 2 - ((h - 15) / 6) ** 2) - 1.6 * math.exp(-((angle - 4.3) / 0.22) ** 2 - ((h - 19) / 4) ** 2)

    side = [(12.6 + 4.6 * (i / 9) ** 0.8, 1.2 + 18.4 * i / 9) for i in range(10)]
    s = Thing().lathe(0, 0, 0, [(11.4, 0.7), (11.7, 0), (12.3, 0), *side, (18.1, 19.8), (18.5, 20.3), (18.2, 20.9), (17.4, 21.0), (16.8, 20.4),
                                *((r - 0.45, h + 0.6) for r, h in reversed(side)), (11, 1.3), (0, 1.2)], 40, smooth=True, size=ALWAYS, dent=dent)
    s.lathe(0, 0, 0.7, [(11.4, 0), (0, 0)], 32, size=20)
    for y in (-1, 1):                       # handles
        s.path(rounded([(-4.6, y * 16.2, 15), (-4.6, y * 21, 15.8), (4.6, y * 21, 15.8), (4.6, y * 16.2, 15)], 2.6, 4), 0.55, 8, size=2)
    return s, Hull().tube(0, 0, 10.5, 18.5, 21)


def soft_rect(a, b, r, steps=4):
    """A rectangle around the middle with round corners."""
    return [polar(r, 90 * k + 90 * i / steps, x * (a - r), y * (b - r)) for k, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for i in range(steps + 1)]


def jerrycan():
    """34 wide along Y, 16 deep, 47 high."""
    s = Thing()
    shape = [(a, b + 21.5) for a, b in soft_rect(17, 21.5, 4.5, 5)]
    shape = [(a, b if a > -11 or b < 36 else b - 0.45 * (-a - 11)) for a, b in shape]           # the shoulder below the spout falls away
    s.loft(Line((-7.8, 0, 0), (7.8, 0, 0)).stations(), shape, 1.6, smooth=True, size=ALWAYS)
    s.loft(Line((-0.6, 0, 0), (0.6, 0, 0)).stations(), [(a * 1.045, (b - 21.5) * 1.035 + 21.6) for a, b in shape], 0.2, smooth=True, size=1.5)          # welded seam
    for side in (-1, 1):                    # pressed ribs
        x = side * 7.9
        for (y0, z0), (y1, z1) in (((-11.5, 7.5), (11.5, 33)), ((-11.5, 33), (-1.0, 21.4)), ((1.0, 19.1), (11.5, 7.5))):
            s.path([(x, y0, z0), (x, (y0 + y1) / 2, (z0 + z1) / 2), (x, y1, z1)], 0.95, 8, size=1.2)
        for y in (-13.6, 13.6):
            s.path([(x, y, 5.5), (x, y, 35)], 0.8, 8, size=1.1)
    for x in (-4.6, 0, 4.6):
        s.path(rounded([(x, -4.4, 42), (x, -4.4, 47), (x, 12.6, 47), (x, 12.6, 42)], 2.6, 4), 0.85, 10)
    with s.at(0, -11.6, 40.6, roll=-22):    # spout with its lid
        s.lathe(0, 0, 0, [(3.0, -1), (3.0, 2.6), (3.5, 2.8), (3.7, 3.2), (3.7, 5.0), (3.3, 5.5), (0, 5.7)], 20)
        s.box(0, 2.4, 6.0, 1.6, 6.4, 0.6, bevel=0.15).box(0, 5.0, 3.4, 2.2, 0.8, 5.2, bevel=0.2).tube(0, 5.2, 5.6, 0.5, 3.4, sides=8, pitch=90)
    return s, Hull().span(-8, 8, -17, 17, 0, 47)


KETTLE_GRIP = [(0, 9.6 * math.sin(math.radians(a)), 20.2 + 8.6 * math.cos(math.radians(a))) for a in range(-104, 105, 13)]


def kettle():
    """Spout towards +X."""
    s = Thing()
    s.lathe(0, 0, 0, [(0, 0.3), (9.2, 0.3), (9.4, 0), (10.0, 0), (10.9, 0.8), (11.3, 2.4), (11.2, 5), (10.6, 8.5), (9.4, 11.6), (7.6, 14.0), (6.9, 14.5), (6.9, 15.1), (6.3, 15.2), (6.2, 14.6)], 36, smooth=True, size=ALWAYS)
    s.lathe(0, 0, 14.6, [(6.6, 0), (6.6, 0.5), (6.1, 0.9), (4.2, 1.7), (1.6, 2.2), (0.8, 2.4), (0.7, 3.0), (1.3, 3.5), (1.6, 4.2), (1.2, 4.9), (0, 5.1)], 32, smooth=True)
    line = smooth_path([(8.6, 0, 5.0), (12.6, 0, 6.6), (15.0, 0, 10.4), (16.6, 0, 14.0), (18.8, 0, 15.6)], 4)
    s.path(line, lambda t: 2.5 - 1.25 * t ** 0.7, 14, size=4)
    s.path([(line[-1][0] - 0.8, 0, line[-1][2] - 0.55), line[-1], (line[-1][0] + 0.15, 0, line[-1][2] + 0.1)], 1.42, 12)
    for side in (-1, 1):
        s.box(0, side * 9.2, 14.2, 2.2, 0.8, 5.6, roll=side * 18, bevel=0.2)
    return s.path(KETTLE_GRIP, 0.33, 8, size=1.5)


def kettle_grip():
    return wood().path(KETTLE_GRIP[5:12], lambda t: 0.95 + 0.25 * math.sin(math.pi * t), 12, size=ALWAYS)


def plate():
    return Thing().lathe(0, 0, 0, [(0, 0.35), (6.6, 0.35), (6.7, 0), (7.3, 0), (7.6, 0.4), (8.4, 1.3), (11.4, 2.0), (11.8, 2.3), (11.7, 2.6), (11.3, 2.6), (8.3, 1.75), (7.3, 0.9), (0, 0.75)], 40,
                         smooth=True, size=ALWAYS, dent=lambda a, h: 0.18 * math.sin(2 * a + 0.6) * h / 2)


def spoon():
    """Leans in the plate."""
    s = Thing()
    with s.at(-1.5, 0.8, 1.75, yaw=38, pitch=6.5):
        rings = []
        for x, w, z, t in ((-3.0, 0.3, 0.35, 0.10), (-2.6, 1.15, 0.12, 0.11), (-1.6, 1.85, -0.25, 0.12), (0, 2.1, -0.45, 0.12), (1.6, 1.7, -0.25, 0.13), (2.7, 0.95, 0.15, 0.16),
                           (3.4, 0.45, 0.42, 0.2), (6, 0.38, 0.62, 0.17), (9, 0.5, 0.66, 0.14), (12, 0.78, 0.5, 0.13), (13.4, 0.8, 0.42, 0.13), (14.0, 0.45, 0.4, 0.12)):
            deep = 0.55 if -3 < x < 2.5 else 0.0
            ring = [(x, w * y, z + deep * (y * y - 0.5) + k * t) for k, ys in ((1, (-1, -0.6, -0.2, 0.2, 0.6, 1)), (-1, (1, 0.6, 0.2, -0.2, -0.6, -1))) for y in ys]
            rings.append(ring)
        s.skin(rings)
    return s


def thermos():
    s = Thing().lathe(0, 0, 0, [(0, 0.3), (3.9, 0.3), (4.0, 0), (4.4, 0), (4.6, 0.3), (4.6, 2.2), (4.45, 2.5), (4.45, 21), (4.6, 21.3), (4.6, 22.4), (4.2, 23.0), (3.5, 24.1), (3.3, 24.4), (3.3, 25.2), (0, 25.2)],
                              32, smooth=True, size=ALWAYS)
    return s.path(rounded([(4.2, 0, 19.2), (7.6, 0, 19.2), (7.6, 0, 8.2), (4.2, 0, 8.2)], 2.6, 5), 0.62, 10)


def thermos_cup():
    """The lid, upside down on top. And the steel rings."""
    s = Thing().lathe(0, 0, 24.5, [(3.7, 0), (4.0, 0), (4.05, 0.3), (3.75, 5.6), (3.4, 6.2), (2.9, 6.3), (2.7, 6.0), (0, 5.9)], 32, smooth=True, size=ALWAYS)
    for z in (2.3, 21.1):
        s.lathe(0, 0, z, [(4.4, 0), (4.72, 0), (4.72, 0.55), (4.4, 0.55)], 32, size=1.5)
    return s


# --- Cloth and leather --------------------------------------------------------------------------------

def blankets():
    """Four folded ones."""
    r = random.Random(12)
    s, z = Thing(), 0.0
    for i in range(4):
        wide, long, turn = r.uniform(34, 38), r.uniform(46, 51), r.uniform(-7, 7)
        with s.at(r.uniform(-1.5, 1.5), r.uniform(-2, 2), z, yaw=turn):
            for k in range(3):
                thick, phase = r.uniform(2.0, 2.4), r.uniform(0, 6)
                s.pad(r.uniform(-0.5, 0.5), r.uniform(-0.4, 0.4), 2.0 * k + 1.15, wide - 0.8 * (k == 1), long - 0.6 * k, thick, 0.75, 5, 9,
                      lambda x, y, z, phase=phase: 0.22 * math.sin(0.33 * x + phase) * math.cos(0.27 * y - phase), size=ALWAYS)
            z += 6.15
    with s.at(0, 0, z - 0.4, yaw=5):        # a corner that hangs down
        s.sheet(8, 10, lambda u, v: (19.6 + 1.1 * math.sin(math.pi * min(v * 1.6, 1) / 2) + 0.4 * math.sin(7 * u), -20 + 17 * u, 0.4 - 9 * max(v - 0.25, 0) * (0.35 + 0.65 * u) - 2.2 * v * v)
                if v > 0 else (17.5, -20 + 17 * u, 0.45), size=8, thick=0.35, up=(1.0, 0.0, 0.3))
    return s, Hull().span(-19, 19, -25, 25, 0, 24.6)


HAMMOCK = 150.0


def hammock():
    """Between two hooks at x = +-150, z = 0 is their height. The lowest point is 75 below. A cloth with a hem, cords from its gathered ends that are lashed together, and a rope to
    the hook on each side."""
    s, end = Thing(), 104.0

    def deep(x):
        return -75 * (1 - (x / HAMMOCK) ** 2)

    def cloth(u, v):
        x = end * (2 * u - 1)
        wide = 9 + 37 * max(1 - (x / end) ** 2, 0) ** 0.55
        y = wide * (2 * v - 1)
        rise = 15 * (y / 46) ** 2 + 5 * abs(y / 46) ** 6
        near = abs(x) / end
        fold = (0.8 + 1.9 * near ** 3) * math.sin(4.5 * math.pi * (2 * v - 1)) * (0.4 + 0.6 * near ** 2)
        fold += 0.9 * math.sin(math.tau * 2.3 * v + 1.1 + 2.6 * u) * (1 - 0.5 * near) - 2.6 * math.exp(-((x + 16) / 40) ** 2 - (y / 19) ** 2)             # and where somebody lay
        return x, y, deep(x) + rise + fold
    s.sheet(44, 40, cloth, size=ALWAYS, thick=0.3)
    for v in (0, 1):                        # hem at both sides
        s.path([cloth(i / 44, v) for i in range(45)], 0.62, 6, size=ALWAYS)
    for side in (-1, 1):
        u = 0.5 + side * 0.5
        s.path([moved(cloth(u, i / 28), ((0.0, 0.0, 1.0), -0.1)) for i in range(29)], 0.75, 8, size=2)                   # hem with a rope in it
        for i in range(11):
            p = cloth(u, (i + 0.5) / 11)
            s.path([p, (side * 118, p[1] * 0.46, deep(118) * 0.98 + 0.46 * (p[2] - deep(end))), (side * 130, p[1] * 0.10, -17.8 + 0.06 * (p[2] - deep(end)))], 0.36, 6, size=3)
        lash = [(side * (127.6 + 0.4 * i), 0.0, -20.2 + 0.36 * i) for i in range(21)]                               # five turns around the cords
        s.path(lash, lambda t: 1.75 + 0.3 * abs(math.sin(5 * math.pi * t)), 12, size=4)
        s.path([(side * 134, 0, -14.2), (side * 138, 0, -10.3), (side * 142, 0, -6.6), (side * 146, 0, -3.0)], 1.05, 10, size=4)
        s.tube(side * 144.6, 0, -4.3, 1.5, 3.0, sides=10, pitch=side * 42 + 90, size=3)
        s.path([moved((side * 148, 0, -1.2), ((side * 0.9, 0.0, 0.42), 2.3 * math.cos(math.tau * i / 14)), ((0.0, 1.0, 0.0), 1.6 * math.sin(math.tau * i / 14))) for i in range(15)], 0.55, 8, size=3)
    return s


def hammock_hook():
    """The loop lies at x = 6, so the walls are 312 apart."""
    s = Thing().box(0.6, 0, 1, 1.2, 8, 13, bevel=0.3).tube(1.8, 0, 1, 1.7, 1.4, sides=6, pitch=90)
    for z in (-3.6, 5.6):
        s.tube(1.5, 0, z, 1.1, 0.9, sides=6, pitch=90)
    points = [(1.5, 0, 1), (3.0, 0, 0.6), (4.0, 0, -0.7), (5.6, 0, -1.4), (7.4, 0, -1.0), (8.5, 0, 0.5), (8.6, 0, 2.4), (8.0, 0, 3.8)]
    return s.path(smooth_path(points, 3), lambda t: 0.75 - 0.2 * max(t - 0.7, 0) / 0.3, 10, size=2)


BOOTS = loose_lib.BOOTS                           # x, y, yaw


def boot(s):
    """A boot at the origin, toe towards +X."""
    spine = [((-6.4, 27.5), (1.0, 0.0), 6.4, 5.2), ((-6.3, 22), (1.0, 0.05), 5.8, 4.9), ((-5.9, 16.5), (1.0, 0.12), 5.5, 4.6), ((-5.0, 12), (0.95, 0.3), 5.9, 4.5), ((-2.8, 8.4), (0.75, 0.66), 7.3, 4.5),
             ((1.6, 6.6), (0.35, 0.94), 5.9, 4.6), ((6.5, 5.5), (0.12, 0.99), 4.4, 5.0), ((11.5, 4.9), (0.0, 1.0), 3.7, 5.2), ((15.5, 4.7), (-0.05, 1.0), 3.5, 4.8), ((18.6, 4.3), (-0.2, 0.98), 2.9, 3.7),
             ((20.4, 3.9), (-0.3, 0.95), 1.9, 2.2), ((21.0, 3.7), (-0.3, 0.95), 0.7, 0.8)]
    rings = []
    inner = [((-6.4, 14), (1.0, 0.0), 4.6, 3.9), ((-6.4, 22), (1.0, 0.0), 5.2, 4.4), ((-6.4, 27.2), (1.0, 0.0), 5.9, 4.7)]
    knots = [[*c, *d, a, b] for c, d, a, b in spine]
    for i, (x, z, dx, dz, a, b) in enumerate(knots):
        u = unit((dx, 0.0, dz))
        crease = 0.0 if not 3 <= i <= 6 else 0.05
        rings.append(oval((x, 0, z), u, (0.0, 1.0, 0.0), a, b, 20, lambda t, i=i, crease=crease: 1 + crease * math.sin(3 * t + 2.1 * i)))
    lip = oval((-6.4, 0, 28.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), 6.15, 4.95, 20)
    s.skin([*(oval((x, 0, z), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), a, b, 20) for (x, z), _, a, b in inner), lip, *rings])
    for i in range(6):                      # laces
        t = i / 5
        x, z, high = -0.3 + 5.6 * t ** 1.7, 22.5 - 10.6 * t, 2.3
        s.path([(x - 0.4, -high, z + 0.2), (x + 0.75, 0, z + 0.35), (x - 0.4, high, z + 0.2)], 0.24, 6, size=0.6)
    s.path([(0.6, 0.4, 22.8), (2.0, 2.2, 21.2), (1.7, 4.4, 18.2), (1.2, 5.6, 14.4)], 0.2, 5, size=0.6).path([(0.6, -0.4, 22.8), (2.3, -1.8, 21.0), (2.6, -3.4, 18.8), (1.9, -5.0, 16.5)], 0.2, 5, size=0.6)
    s.tube(-6.4, 0, 14.2, 4.6, 0.2, sides=16)


def boots(which=BOOTS):
    s = Thing()
    for x, y, yaw in which:
        with s.at(x, y, 0, yaw=yaw):
            boot(s)
    return s


def boots_soles(which=BOOTS):
    s = Thing()
    outline = [(-9.6, -1.6), (-8.6, -3.4), (-5, -4.4), (0, -4.2), (5, -4.7), (10, -5.5), (15, -5.2), (19, -3.8), (21.2, -1.5), (21.4, 1), (19.6, 3.6), (15, 5.1), (10, 5.5), (5, 4.5), (0, 4.0), (-5, 4.4), (-8.6, 3.4), (-9.6, 1.6)]
    for x, y, yaw in which:
        with s.at(x, y, 0, yaw=yaw):
            up = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
            s.loft(Line((0, 0, 1.3), (0, 0, 2.6), *up).stations(), outline, 0.25, smooth=True, size=ALWAYS)
            for low, high in ((-9.4, 0.5), (5.5, 20.4)):
                part = [(min(max(a, low), high), b * 0.96) for a, b in outline]
                part = [p for i, p in enumerate(part) if p != part[i - 1]]
                s.loft(Line((0, 0, 0), (0, 0, 1.4), *up).stations(), part, size=2)
    return s


def coat():
    """Hangs at a hook, 170 above the floor. Its hem is 62 above it."""
    s = Thing()
    n, r = 36, random.Random(4)
    phases = [r.uniform(0, 6) for _ in range(3)]
    rings = []
    # height, half width, half depth, distance from the wall, how deep the folds are
    for z, wide, deep, out, folds in ((1.5, 1.5, 1.2, 4.2, 0), (0.2, 4.2, 3.4, 5.4, 0), (-3, 6.5, 4.6, 6.4, 0.03), (-7, 11.5, 5.4, 7.0, 0.03), (-12, 18, 6.2, 7.6, 0.03), (-18, 21, 7.0, 8.2, 0.05),
                                      (-30, 21, 7.4, 8.6, 0.07), (-45, 20.5, 7.4, 8.8, 0.09), (-60, 21.5, 7.8, 9.2, 0.12), (-78, 23.5, 8.2, 9.8, 0.15), (-95, 25, 8.6, 10.4, 0.18), (-107, 26, 8.8, 10.8, 0.2),
                                      (-108, 25.2, 8.0, 10.8, 0.2), (-104, 24, 6.8, 10.8, 0.2)):
        def bump(t, folds=folds, z=z):
            front = max(math.sin(t + math.pi / 2), 0) ** 0.5            # the back lies flat at the wall
            return 1 + folds * front * (math.sin(5 * t + phases[0]) + 0.6 * math.sin(9 * t + phases[1] + 0.006 * z) + 0.4 * math.sin(14 * t + phases[2]))
        ring = oval((out, 0, z), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), deep, wide, n, bump)
        rings.append([(max(x, 0.7), y, c + (1.2 * math.sin(2 * y / 26 + 1) if z < -100 else 0)) for x, y, c in ring])
    s.skin(rings)
    for side in (-1, 1):                    # sleeves
        line = [(7.4, side * 15, -13.5), (8.0, side * 20.5, -20), (9.0, side * 23.8, -34), (10.0, side * 25.2, -48), (11.4, side * 26.0, -62), (12.2, side * 26.2, -71)]
        found = []
        for i, p in enumerate(line):
            d = unit(sub(line[min(i + 1, 5)], line[max(i - 1, 0)]))
            u = unit(cross((0.0, 1.0, 0.0), d))
            size = (5.4, 6.0, 5.6, 5.2, 4.9, 4.9)[i]
            found.append(oval(p, u, unit(cross(d, u)), size * 0.86, size, 16, lambda t, i=i: 1 + 0.05 * math.sin(3 * t + 2.4 * i)))
        end = moved(line[-1], ((0.0, 0.0, 1.0), 3.0))
        found.append(oval(end, (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), 3.5, 4.1, 16))
        s.skin(found, size=9)
        s.sheet(8, 3, lambda u, v, side=side: (12.4 + 1.8 * math.sin(math.pi * u) + 0.9 * v, side * (3.0 + 7.4 * u * (1 - 0.35 * v)), -4.2 - 15.5 * v - 3.2 * u * (1 - v)), size=5, thick=0.5, up=(1.0, 0.0, 0.0))     # lapels
        s.box(17.4, side * 13, -66, 1.0, 11, 1.6, bevel=0.3, yaw=side * 14, roll=side * 6)                                 # pockets
    s.path([(6.0 + 5.0 * math.cos(math.radians(a)), 6.6 * math.sin(math.radians(a)), -1.6 - 1.6 * math.cos(math.radians(a))) for a in range(-130, 131, 20)], 1.35, 10, size=3)     # collar
    for i, z in enumerate((-31, -45, -59)):
        s.tube(17.0 + 0.5 * i, 1.6, z, 1.0, 0.7, sides=12, pitch=90)
    return s.path([(3.4, -1.3, 0.6), (3.4, -0.9, 3.0), (3.4, 0.9, 3.0), (3.4, 1.3, 0.6)], 0.28, 6, size=1)


def coat_hook():
    s = Thing().box(0.45, 0, 3, 0.9, 3.2, 11, bevel=0.25)
    for z in (-0.6, 7.0):
        s.tube(1.0, 0, z, 0.65, 0.5, sides=8, pitch=90)
    s.path(smooth_path([(0.6, 0, 2.6), (2.0, 0, 1.7), (3.4, 0, 1.9), (4.6, 0, 3.2), (5.0, 0, 5.0)], 4), 0.42, 8, size=1).pad(5.05, 0, 5.4, 1.5, 1.5, 1.4, 1.0, 5, 2)
    return s.path(smooth_path([(0.6, 0, 6.0), (2.8, 0, 6.6), (5.2, 0, 8.4), (6.4, 0, 11.4)], 4), 0.42, 8, size=1).pad(6.5, 0, 11.9, 1.5, 1.5, 1.4, 1.0, 5, 2)


# --- Tools and transport ----------------------------------------------------------------------------------

def hose_line():
    """Coiled by hand: every loop lies on the one below it and is a little wider or narrower. Both ends come off the coil on its outside and lie on the floor."""
    r = random.Random(21)
    loops, per, up = 6, 20, 2.95
    sizes = [24.0, *(24.0 + (-1) ** i * r.uniform(0.6, 1.9) for i in range(loops - 1)), 24.0]
    drift = [(0.0, 0.0), *((r.uniform(-1.3, 1.3), r.uniform(-1.3, 1.3)) for _ in range(loops - 1)), (0.0, 0.0)]
    knots = [(66, -56, 2.0), (58, -45, 1.8), (47, -34, 1.6), (36.5, -21, 1.6), (28.5, -7, 1.6)]
    for i in range(loops * per + 1):
        k = min(i // per, loops - 1)
        f = i / per - k
        size = sizes[k] + (sizes[k + 1] - sizes[k]) * f
        dx, dy = (a + (b - a) * f for a, b in zip(drift[k], drift[k + 1]))
        knots.append((*polar(size, 360 * f + 10, dx, dy), 1.6 + up * i / per))
    for angle, size, z in ((32, 24.6, 20.1), (54, 26.6, 18.7), (74, 30.0, 14.6), (92, 34.6, 8.6), (107, 40.0, 3.6), (120, 46.5, 1.8), (131, 54.0, 1.7), (139, 62.5, 2.0)):
        knots.append((*polar(size, angle), z))
    return smooth_path(knots, 3)


HOSE = hose_line()


def hose_ends():
    s = Thing()
    for p, q in ((HOSE[0], HOSE[1]), (HOSE[-1], HOSE[-2])):
        d = unit(sub(p, q))
        with s.at(*p, yaw=math.degrees(math.atan2(d[1], d[0]))):
            s.tube(-1.2, 0, 0, 1.85, 4.2, sides=16, pitch=90, bevel=0.2).tube(2.0, 0, 0, 2.1, 2.4, sides=6, pitch=90, bevel=0.2).tube(4.3, 0, 0, 1.5, 2.6, sides=16, pitch=90, bevel=0.2)
            for x in (-2.6, -1.4):
                s.tube(x, 0, 0, 2.0, 0.5, sides=16, pitch=90)
    for angle in (172.0, 316.0):            # tied with wire at two places, so it stays a coil
        near = [math.hypot(x, y) for x, y, _ in HOSE if abs((math.degrees(math.atan2(y, x)) - angle + 180) % 360 - 180) < 9]
        low, high, top = min(near) - 1.8, max(r for r in near if r < 28) + 1.8, max(z for x, y, z in HOSE if abs((math.degrees(math.atan2(y, x)) - angle + 180) % 360 - 180) < 9 and math.hypot(x, y) < 28) + 1.8
        ring = [(low, 0.3), (high, 0.3), (high + 0.3, 3), (high + 0.3, top - 2), (high - 1.5, top + 0.2), (low + 1.5, top + 0.2), (low - 0.3, top - 2), (low - 0.3, 3), (low, 0.3)]
        s.path([(*polar(r, angle), z) for r, z in ring], 0.32, 6, size=2)
        s.path([(*polar(high + 0.4, angle + k), 0.55 * top + z) for k, z in ((0, -1.5), (1.6, 0.2), (0, 1.6), (-1.6, 0.4), (0, -1.3))], 0.3, 6, size=2)
    return s


def toolbox(opened):
    """45 along Y, 21 deep. Paint and rust. `opened`: the lid is folded back, one tray inside."""
    s = Thing()
    x, y = 10.5, 22.5
    along = Line((0, -y, 0), (0, y, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations()
    lid = [(-x, 0), (x, 0), (x, 1.6), (x - 3.6, 5.6), (-x + 3.6, 5.6), (-x, 1.6)]
    if opened:
        s.span(-x, x, -y, y, 0, 0.8, bevel=0.2, size=ALWAYS)
        for side in (-1, 1):
            s.span(side * x, side * (x - 0.5), -y, y, 0.7, 16, bevel=0.15, size=ALWAYS).span(-x + 0.5, x - 0.5, side * y, side * (y - 0.5), 0.7, 15.9, bevel=0.15, size=ALWAYS)
        shell = [(-x, 0), (-x, 1.6), (-x + 3.6, 5.6), (x - 3.6, 5.6), (x, 1.6), (x, 0), (x - 0.5, 0), (x - 0.5, 1.4), (x - 3.8, 5.1), (-x + 3.8, 5.1), (-x + 0.5, 1.4), (-x + 0.5, 0)]
        with s.at(-x - 0.6, 0, 16.2, pitch=112):
            with s.at(x, 0, 0):
                s.loft(along, shell, size=ALWAYS)
                for side in (-1, 1):
                    s.loft(Line((0, side * (y - 0.3), 0), (0, side * (y - 0.8), 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations(), [(a * 0.98, b * 0.98) for a, b in lid], size=ALWAYS)
                toolbox_handle(s, 5.6)
        # tray on a folding arm
        with s.at(5.4, 0, 17.0):
            s.span(-4.9, 5.9, -y + 1.3, y - 1.3, 0.06, 0.5, size=4)
            for side in (-1, 1):
                s.span(-5 if side < 0 else 5.6, -4.6 if side < 0 else 6, -y + 1.2, y - 1.2, 0, 4, size=4).span(-4.6, 5.6, side * (y - 1.2), side * (y - 1.6), 0.03, 3.9, size=4)
            for divider in (-7, 6):
                s.span(-4.6, 5.6, divider - 0.2, divider + 0.2, 0.4, 3.4, size=3)
        for side in (-1, 1):
            s.bar((-6, side * (y - 0.9), 13), (3, side * (y - 0.9), 18.6), 0.3, 1.6)
    else:
        s.span(-x, x, -y, y, 0, 15.9, bevel=0.5, size=ALWAYS)
        s.span(-x - 0.3, x + 0.3, -y - 0.3, y + 0.3, 14.6, 16.4, bevel=0.3)
        with s.at(z=16.35):
            s.loft(along, lid, 0.5, {0}, size=ALWAYS)
            toolbox_handle(s, 5.6)
    for at in (-13, 13):                    # latches
        s.box(x + 0.5, at, 12.4, 0.7, 4, 5, bevel=0.15).box(x + 0.95, at, 12.4, 0.6, 2.4, 3.2, bevel=0.15)
        if not opened:
            s.path([(x + 0.9, at - 1.3, 13.2), (x + 1.1, at - 1.3, 17.6), (x + 1.1, at + 1.3, 17.6), (x + 0.9, at + 1.3, 13.2)], 0.2, 6)
    for a in (-1, 1):                       # corners
        for b in (-1, 1):
            s.box(a * (x - 0.9), b * (y - 0.9), 1.3, 2.5, 2.5, 2.4, bevel=0.3)
    c = Hull().span(-x, x, -y, y, 0, 16 if opened else 21.5)
    return s, c


def toolbox_handle(s, z):
    for side in (-1, 1):
        s.box(0, side * 8, z + 0.3, 3, 3, 0.6, bevel=0.15).tube(0, side * 8, z + 1.2, 0.8, 1.6, sides=10, roll=90)
    s.path(rounded([(0, -7.6, z + 1.2), (0, -7.6, z + 4.2), (0, 7.6, z + 4.2), (0, 7.6, z + 1.2)], 1.8, 4), 0.55, 10, size=1.5)
    s.tube(0, 0, z + 4.2, 1.0, 9, sides=12, roll=90, bevel=0.25)


def toolbox_tools():
    """A hammer, a spanner, a screwdriver and what else lies in the open box. All steel, dull with age."""
    s = Thing()
    with s.at(-4.4, 1, 3.6, yaw=86, pitch=9):       # hammer
        s.path([(-15, 0, 0), (-4, 0, 0.1), (9, 0, 0)], lambda t: 1.15 - 0.3 * t, 10)
        s.box(10.6, 0, 0, 3, 7.5, 2.6, bevel=0.35).box(10.6, 5.2, 0, 2.6, 3, 2.2, bevel=0.35)
    with s.at(4.2, -5, 1.7, yaw=78):                # spanner
        s.box(0, 0, 0, 17, 1.9, 0.6, bevel=0.15)
        s.lathe(9.6, 0, -0.5, [(1.3, 0), (2.3, 0), (2.4, 0.1), (2.4, 0.9), (2.3, 1.0), (1.3, 1.0), (1.3, 0)], 18)
        for side in (-1, 1):
            s.box(-9.4, side * 1.45, 0, 3.6, 1.1, 0.9, yaw=side * 14, bevel=0.15)
    with s.at(6.4, 13, 18.6, yaw=-82):              # screwdriver, in the tray
        s.tube(-3.2, 0, 0, 1.2, 6.2, sides=10, pitch=90, bevel=0.35).tube(4.4, 0, 0, 0.32, 9.4, sides=8, pitch=90)
        s.box(9.3, 0, 0, 1.0, 0.9, 0.25)
    r = random.Random(9)
    for i in range(9):                              # nuts and bolts
        a, b = r.uniform(1.6, 9.6), r.uniform(-19, -9)
        if i % 3:
            s.lathe(a, b, 17.52, [(0.35, 0), (0.75, 0), (0.75, 0.6), (0.35, 0.6), (0.35, 0)], 6)
        else:
            s.tube(a, b, 17.95, 0.28, 2.6, sides=6, pitch=90, yaw=r.uniform(0, 180))
    return s


CART = 22.0, 30.0             # radius of the wheels, height of the platform


def cart():
    """A platform with low sides on two wheels, the shafts towards +X, resting on a leg. 160 long, 76 wide with the wheels."""
    s = wood()
    z = CART[1]
    for i in range(6):
        s.box(-13, -23.75 + 9.5 * i, z + 1.2, 100, 9.2, 2.2, bevel=0.3)
    for y in (-20, 20):                     # beams, they go on as the shafts
        s.box(7, y, z - 2.6, 140, 5, 5.2, bevel=0.5)
        s.path(smooth_path([(76, y, z - 2.6), (84, y * 0.98, z - 1.4), (94, y * 0.9, z + 0.6), (101, y * 0.86, z + 1.6)], 3), 2.0, 12)
    for x in (-55, -13, 33):
        s.box(x, 0, z - 7.0, 6, 56, 3.4, bevel=0.4)
    for side in (-1, 1):
        for x in (-59, -13, 33):
            s.box(x, side * 30.2, z + 9, 4, 2.4, 22, bevel=0.3)
        for k in range(2):
            s.box(-13, side * 27.8, z + 7.4 + 8.6 * k, 100, 2, 7.6, bevel=0.3)
    for k in range(2):
        s.box(-61.5, 0, z + 7.4 + 8.6 * k, 2, 53, 7.6, bevel=0.3)
    s.tube(98.5, 0, z + 1.4, 1.7, 40, sides=12, roll=90, bevel=0.3)
    s.bar((44, 0, z - 4), (52, 0, 0.6), 5, 4, bevel=0.4).box(44, 0, z - 2.6, 6, 36, 4, bevel=0.4)
    c = Hull().span(-63, 37, -29, 29, z - 8, z + 21).span(37, 100, -22, 22, z - 5, z + 4).span(42, 54, -4, 4, 0, z - 5)
    for side in (-1, 1):
        c.span(-31, 5, side * 32, side * 37, 2, 2 * CART[0] - 2)
    return s, c


def cart_wheels():
    s, big, x = Thing(), CART[0], -13.0
    s.tube(x, 0, big, 1.5, 76, sides=12, roll=90, bevel=0.3)
    s.box(x, 0, big + 1.0, 4, 50, 1.6, bevel=0.2)
    for side in (-1, 1):
        with s.at(x, side * 34.5, big, roll=90):
            s.lathe(0, 0, 0, [(big - 2.6, -1.9), (big - 0.3, -2.2), (big, -1.9), (big, 1.9), (big - 0.3, 2.2), (big - 2.6, 1.9), (big - 2.6, -1.9)], 40, size=ALWAYS)
            s.lathe(0, 0, 0, [(1.4, -3.4), (2.8, -3.4), (3.1, -3.1), (3.1, 3.1), (2.8, 3.4), (1.4, 3.4)], 18)
            for i in range(10):
                s.rod((*polar(2.6, 36 * i), 1.4 if i % 2 else -1.4), (*polar(big - 2.2, 36 * i), 0.0), 0.62, sides=6, size=2)
        s.path([(x - 1.2, side * 37.6, big - 3), (x + 1.2, side * 37.6, big + 3)], 0.3, 6)                       # split pin
    for y in (-20, 20):                      # iron at the ends of the beams
        s.box(-63.2, y, CART[1] - 2.6, 1.2, 6.2, 6.4, bevel=0.3)
    return s


BROOM = (38.0, 0.0, 0.0), (1.6, 0.0, 143.0)        # where its stick would touch the floor, and the wall


def broom_place(t):
    return tuple(a + (b - a) * t for a, b in zip(*BROOM))


BROOM_HEAD = 0.092
BROOM_PITCH = math.degrees(math.atan2(143.0, -36.4))


def broom():
    s = wood().rod(broom_place(0.065), broom_place(1.0), 1.3, 1.15, 14, size=ALWAYS)
    with s.at(*broom_place(BROOM_HEAD), pitch=BROOM_PITCH):
        s.pad(0, 0, 0, 5.5, 30, 7, 0.35, 10, 6).tube(4.4, 0, 0, 2.0, 5, sides=14, pitch=90, end=1.6)
    return s


def broom_bristles():
    """Bent to one side, from years behind a door."""
    s, r = Thing(), random.Random(2)
    with s.at(*broom_place(BROOM_HEAD), pitch=BROOM_PITCH):
        s.box(-7.2, 0, 0.2, 9.4, 26.5, 4.2, size=ALWAYS)        # so nobody looks through, and all that is left in the distance
        for i in range(13):
            for k in range(4):
                y, z = -13 + 26 * i / 12 + r.uniform(-0.5, 0.5), -2.2 + 1.45 * k
                bend, long = r.uniform(0.5, 2.2) - 0.8 * k * 0.3, r.uniform(12.2, 14.2) - 1.0 * k
                s.path([(-2.2, y, z), (-7.5, y * 1.06, z + 0.25 * bend), (-long, y * 1.16 + r.uniform(-1, 1), z + bend)], lambda t: 0.95 + 0.1 * t, 5, size=0.6)
    return s


def open_box(x, y, high, floor, wall=2.0):
    """What a crate is for the physics: a floor and four walls, so that what one puts into it lies in it and not on its rim."""
    c = Hull().span(-x, x, -y, y, 0, floor)
    for side in (-1, 1):
        c.span(*sorted((side * x, side * (x - wall))), -y, y, floor, high).span(-x + wall, x - wall, *sorted((side * y, side * (y - wall))), floor, high)
    return c


def crate_wood():
    """60 along Y, 42 deep, 38 high, open at the top. Upside down (z + 38, pitch 180) its bottom is a seat or a table."""
    s, r = wood(), random.Random(6)
    x, y, high = 21.0, 30.0, 38.0
    for a in (-1, 1):
        for b in (-1, 1):
            s.box(a * (x - 3.4), b * (y - 3.4), high / 2 + 0.8, 3.4, 3.4, high - 1.6, bevel=0.35)
    for k in range(4):
        z = 4.2 + 9.4 * k
        for a in (-1, 1):
            off = r.uniform(-0.25, 0.25)
            s.box(a * (x - 0.85), off, z, 1.6, 2 * y - r.uniform(0, 0.8), 8.4, bevel=0.3)
            if not (a > 0 and k == 2):
                s.box(off, a * (y - 2.6), z + 0.1, 2 * x - 3.7, 1.6, 8.4, bevel=0.3)
    s.box(0, y - 2.4, 23.6, 2 * x - 3.7, 1.6, 8.0, pitch=7, bevel=0.3)      # came loose
    for k in range(4):
        s.box(0, -19.8 + 13.2 * k, 0.9, 2 * x - 4.0, 12.6, 1.5, bevel=0.3)
    return s, open_box(x, y, high, 1.7)


def crate_bands():
    s = Thing()
    for y in (-19, 19):
        for a in (-1, 1):
            s.box(a * 21.15, y, 19.2, 0.3, 3, 37, bevel=0.08, size=4)
            for z in (5, 14.4, 23.6, 33):
                s.tube(a * 21.4, y, z, 0.6, 0.4, sides=8, pitch=90)
        s.box(0, y, 0.02, 42, 3, 0.3, bevel=0.08, size=4)
    for a in (-1, 1):
        for b in (-1, 1):
            s.box(a * 21.3, b * 28.5, 36.2, 0.35, 3.4, 3.4, bevel=0.1).box(a * 19.4, b * 30.2, 36.2, 3.4, 0.35, 3.4, bevel=0.1)
    return s


def crate_hung():
    """The plastic crate with a clamp at each end, for a lift with two ropes, 28.5 beside its middle"""
    s, hull = crate_plastic()
    for b in (-1, 1):
        s.span(-8, 8, *sorted((b * 25.6, b * 27.2)), 12, 27.5, bevel=0.3, size=8).box(0, b * 28.5, 20, 6, 6, 13, bevel=0.6, size=8)
    return s, hull


def crate_plastic():
    """52 along Y, 36 deep, 28 high. Ribs, slots and a grip at both ends."""
    s = Thing()
    x, y, high = 18.0, 26.0, 28.0
    s.span(-x + 1, x - 1, -y + 1, y - 1, 0, 1.2, bevel=0.3, size=ALWAYS)
    for a in (-1, 1):
        for z0, z1 in ((1.1, 7), (9.5, 14.5), (17, high - 2)):
            s.span(a * (x - 0.6), a * (x - 1.6), -y + 0.7, y - 0.7, z0, z1, bevel=0.2, size=4)
        for z0, z1 in ((1.1, 7), (9.5, 14.5)):
            s.span(-x + 1.6, x - 1.6, a * (y - 0.6), a * (y - 1.6), z0, z1, bevel=0.2, size=4)
        for b in (-1, 1):                   # beside the grip
            s.span(b * 6.5, b * (x - 1.6), a * (y - 0.6), a * (y - 1.6), 17, high - 2, bevel=0.2, size=4)
        s.span(-6.8, 6.8, a * (y - 0.4), a * (y - 1.9), high - 5.4, high - 1.8, bevel=0.5, size=4)
        for i in range(9):
            s.box(a * (x - 0.75), -y + 3.4 + (2 * y - 6.8) * i / 8, 13.6, 1.5, 1.2, 25.4, bevel=0.2)
        for i in range(6):
            if i not in (2, 3):
                s.box(-x + 3.4 + (2 * x - 6.8) * i / 5, a * (y - 0.75), 13.6, 1.2, 1.5, 25.4, bevel=0.2)
        s.span(a * x, a * (x - 2.2), -y, y, high - 2.2, high, bevel=0.4, size=ALWAYS).span(-x + 2.2, x - 2.2, a * y, a * (y - 2.2), high - 2.15, high - 0.05, bevel=0.4, size=ALWAYS)
        for b in (-1, 1):
            s.tube(a * (x - 1.75), b * (y - 1.75), 13.4, 1.7, 26, sides=12)
    return s, open_box(x, y, high, 1.2)


# --- Small things that say somebody was here -----------------------------------------------------------------

def candle():
    """A stub in its own wax."""
    def drip(angle, h):
        return 0.0 if h > 5 else 0.28 * math.sin(3 * angle + 0.5) * (1 - h / 5.2) + 0.12 * math.sin(7 * angle)
    s = Thing().lathe(0, 0, 0.9, [(0, 0), (4.4, 0), (4.5, 0.25), (3.9, 0.55), (2.7, 0.9), (2.2, 1.8), (1.95, 3.2), (1.85, 4.6), (1.75, 5.2), (1.5, 5.4), (1.1, 5.1), (0.5, 4.7), (0, 4.65)], 28, smooth=True, size=ALWAYS, dent=drip)
    for a, z0, z1 in ((20, 5.8, 2.6), (150, 5.6, 3.8), (255, 5.7, 1.9)):
        s.path([(*polar(1.72, a), z0), (*polar(1.98, a + 2), (z0 + z1) / 2), (*polar(2.14, a), z1)], lambda t: 0.16 + 0.17 * t, 8, size=1)
        s.pad(*polar(2.16, a), z1 - 0.1, 0.72, 0.72, 0.95, 1.0, 5, 2, size=1)
    return s.path([(0.05, 0, 5.4), (0.0, 0.05, 6.1), (0.3, 0.1, 6.7)], 0.09, 5, size=1)


def candle_plate():
    s = Thing().lathe(0, 0, 0, [(0, 0.25), (5.0, 0.25), (5.2, 0), (5.7, 0), (6.6, 0.9), (7.0, 1.5), (6.9, 1.75), (6.5, 1.6), (5.6, 0.65), (0, 0.6)], 32, smooth=True, size=ALWAYS)
    return s.path([(7.9 + 1.7 * math.cos(math.radians(a)), 1.7 * math.sin(math.radians(a)), 1.3) for a in range(-150, 151, 25)], 0.26, 8, size=1.5)


def stones():
    """What fell from a ceiling, spread flat: pieces of a slab and crumbs, 90 cm across, up to 20 high. One steps over it."""
    r = random.Random(33)
    s = rubble_shapes.heap(Thing(), r, 34, (38, 33, 35, 29, 30, 27, 24, 21, 19, 17, 15, 13, 11), 40, (8.0, 12.0))
    return s, Hull().prism([polar(22, 60 * i) for i in range(6)], 0, 9)


# x, y, yaw, width along X, length along Y, thickness
BOOKS = loose_lib.BOOKS


def books(pages, pile=BOOKS):
    """`pages`: the paper, otherwise the covers. The backs show towards -X, blank."""
    s, z = Thing(), 0.0
    for x, y, yaw, wide, long, thick in pile:
        with s.at(x, y, z, yaw=yaw):
            if pages:
                s.span(-wide / 2 + 0.7, wide / 2 - 0.55, -long / 2 + 0.45, long / 2 - 0.45, 0.24, thick - 0.24, skip=('-z', '+z'), size=ALWAYS)
                n = max(3, int(thick / 0.55))
                for i in range(1, n):       # single sheets stick out a bit
                    h, out = 0.24 + (thick - 0.48) * i / n, 0.07 + 0.08 * (1 + (3 * i) % 4)
                    s.box(out, 0, h, wide - 1.25, long - 0.8 + 0.5 * out, 0.05, size=0.2)
            else:
                for h in (0.15, thick - 0.15):
                    s.box(0.25, 0, h, wide - 0.5, long, 0.3, bevel=0.08, size=ALWAYS)
                back = [(-wide / 2 + 0.55 - 0.75 * math.sin(math.pi * i / 6), thick / 2 - thick / 2 * math.cos(math.pi * i / 6)) for i in range(7)]
                inner = [(a + 0.28, b * (1 - 0.6 / thick) + 0.3) for a, b in reversed(back)]
                s.loft(Line((0, -long / 2 + 0.02, 0), (0, long / 2 - 0.02, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations(), back + inner, smooth=range(1, 6), size=ALWAYS)
                for t in (0.2, 0.8):        # raised bands
                    if thick > 3:
                        s.box(-wide / 2 - 0.12, long * (t - 0.5), thick / 2, 0.3, 0.7, 0.62 * thick, bevel=0.1, size=0.4)
        z += thick + 0.02
    return s


def radio():
    """30 along Y, 11 deep, 19 high. A box that once could speak."""
    s = Thing()
    s.span(-5.5, 5.0, -15, 15, 0.8, 19, bevel=0.9, size=ALWAYS)
    s.span(4.6, 5.5, -15.05, 15.05, 0.75, 2.4, bevel=0.25).span(4.6, 5.5, -15.05, 15.05, 17.5, 19.05, bevel=0.25)
    for side in (-1, 1):
        s.span(4.6, 5.5, side * 15.05, side * 13.6, 2.3, 17.6, bevel=0.25)
        for x in (-4, 3.4):
            s.tube(x, side * 12.5, 0.45, 1.1, 0.9, sides=12)
    s.path(rounded([(-0.3, -11, 18.6), (-0.3, -11, 22.4), (-0.3, 11, 22.4), (-0.3, 11, 18.6)], 2, 4), 0.6, 10, size=1.5)
    for i in range(6):                      # slits at the back
        s.box(-5.6, 0, 5 + 1.9 * i, 0.4, 20, 0.7, bevel=0.1)
    return s, Hull().span(-5.5, 5.5, -15, 15, 0, 19)


def radio_front():
    s = Thing()
    for i in range(13):                     # grille
        s.box(5.25, -11.9 + 1.15 * i, 9.8, 0.5, 0.55, 12.6, bevel=0.12, size=0.6)
    for z in (6.4, 13.2):
        s.box(5.1, -5, z, 0.35, 14.8, 0.6, size=0.6)
    s.span(4.95, 5.45, 3.6, 12.8, 11.6, 16.2, bevel=0.15).span(5.4, 5.6, 4.2, 12.2, 13.3, 14.5, bevel=0.05).box(5.95, 7.1, 13.9, 0.3, 0.18, 1.0)     # dial without numbers
    for y, big in ((5.4, 1.5), (10.6, 1.9)):
        s.tube(5.5, y, 6.8, big, 1.8, sides=24, pitch=90, bevel=0.3).tube(5.1, y, 6.8, big + 0.5, 0.5, sides=24, pitch=90)
        s.box(6.5, y, 6.8 + big * 0.55, 0.25, 0.25, big * 0.8)
    return s.rod((-4.2, 13.2, 18.4), (-8.5, 22, 49), 0.28, 0.14, 8, size=3).tube(-4.2, 13.2, 19, 0.7, 1.4, sides=10).pad(-8.6, 22.2, 49.4, 0.8, 0.8, 0.8, 1.0, 5, 2)


FISHING_LINE = 4000.0
POLE = smooth_path([(-118, 0, 9), (-60, 0, 25), (0, 0, 42.5), (70, 0, 61), (130, 0, 71.5), (172, 0, 73.0)], 5)
POLE_TIP = 171.6, 0.0, 72.4


def fishing_pole():
    """Lies in a fork at the edge of a floor, its end under two bricks' worth of scrap wood. The edge is at x = 0."""
    s = wood().path(POLE, lambda t: 1.7 - 1.25 * t, 12, size=ALWAYS)
    for t in (4, 9, 12):                    # wound with something for the grip
        s.path(POLE[t // 4:t // 4 + 2], 1.95 - 0.03 * t, 12)
    for side in (-1, 1):                    # fork
        s.path([(-9.5, 0, 21), (-9.5, side * 2.2, 33), (-9.5, side * 4.6, 45)], 1.2, 10)
    s.path([(-9.5, 0, 1.6), (-9.5, 0, 22)], lambda t: 1.9 - 0.4 * t, 10)
    s.box(-9.5, 0, 1.5, 7, 34, 3, bevel=0.4).box(-22, 0, 1.4, 34, 7, 2.6, bevel=0.4)
    s.bar((-26, 0, 2.2), (-10.5, 0, 17), 3, 3, bevel=0.3)
    s.box(-106, 0, 1.9, 24, 30, 3.6, yaw=8, bevel=0.5).box(-107, 0, 16.6, 13, 27, 5, yaw=-6, bevel=0.5)
    for side in (-1, 1):
        s.box(-107, side * 9.5, 8.8, 11, 5, 10.4, yaw=side * 4, bevel=0.4)
    return s


def fishing_line():
    """Straight down for 40 m. Rings along the pole, and a few turns around its grip."""
    s = Thing().path([POLE_TIP, (POLE_TIP[0], 0, POLE_TIP[2] - 6), (POLE_TIP[0] + 0.4, 0, POLE_TIP[2] - FISHING_LINE)], 0.12, 4, size=ALWAYS)
    rings = [POLE[i] for i in (7, 13, 19, 23)]
    line = [(-52, 0, 30.6)]
    for x, y, z in rings:
        line.append((x, 0, z - 2.3))
        s.path([(x, 1.0 * math.sin(math.tau * i / 10), z - 2.2 + 1.0 * math.cos(math.tau * i / 10)) for i in range(11)], 0.14, 5, size=2)
    s.path([*line, POLE_TIP], 0.1, 4, size=6)
    with s.at(-54, 0, 27.0, pitch=16):      # what the line is wound on
        s.tube(0, 0, 3.6, 2.1, 5.4, sides=16, roll=90, bevel=0.2)
        for y in (-3, 3):
            s.tube(0, y, 3.6, 3.1, 0.5, sides=20, roll=90)
        s.path([(0, 3, 3.6), (0, 5.2, 3.6), (2.6, 5.2, 4.6), (2.6, 7.2, 4.6)], 0.35, 8)
    return s


def paper_boat():
    """19 long, folded from one sheet."""
    s = Thing()
    t = 0.07
    for side in (-1, 1):
        up = side * 3.7
        for end in (-1, 1):                 # the hull: two flat fields per side, folded in the middle
            s.plate([(0, side * 1.1, 0.06), (end * 5.8, side * 0.12, 0.06), (end * 9.5, side * 0.1, 6.4)], t)
            s.plate([(0, side * 1.1, 0.06), (end * 9.5, side * 0.1, 6.4), (0, up, 4.6)], t)
            s.plate([(0, up + side * 0.12, 4.75), (end * 9.5, side * 0.24, 6.5), (end * 7.2, side * 0.62, 4.3), (0, up * 0.76 + side * 0.32, 3.1)], t)       # turned up brim
            s.plate([(0, side * 1.0, 0.3), (end * 4.4, 0, 0.7), (0, 0, 8.8)], t)               # the sail in the middle
    return s.plate([(0, 1.1, 0.06), (5.8, 0.0, 0.05), (0, -1.1, 0.06), (-5.8, 0.0, 0.05)], t)


def notches():
    """Somebody cut a row of them into the plaster. A thin plate with grooves, it sits on a wall."""
    r = random.Random(14)
    wide, high, thick = 31.0, 6.0, 0.9
    s = Thing()
    cuts, y = [], -26.5
    while y < 26:
        cuts.append((y, r.uniform(-0.35, 0.35), -r.uniform(2.6, 4.2), r.uniform(2.8, 4.3), r.uniform(0.35, 0.6), r.uniform(0.45, 0.72)))
        y += r.uniform(3.1, 4.6)

    def build(out, error):
        def quad(corners, toward=(1.0, 0.0, 0.0)):
            n = unit(cross(sub(corners[1], corners[0]), sub(corners[2], corners[0])))
            out.face(corners, [n if dot(n, toward) > 0 else tuple(-v for v in n)] * len(corners))

        def flat(corners):
            quad([(thick, *c) for c in corners])
        if error > 0.4:
            flat([(-wide + 1, -high + 1), (wide - 1, -high + 1), (wide - 1, high - 1), (-wide + 1, high - 1)])
        else:
            # fields between the cuts reach to the middle between two of them
            borders = [-wide + 1] + [(a[0] + b[0]) / 2 for a, b in zip(cuts, cuts[1:])] + [wide - 1]
            for (y, lean, low, top, half, deep), y0, y1 in zip(cuts, borders, borders[1:]):
                a, b = (y - lean, low), (y + lean, top)
                left, right = [(p[0] - half * k, p[1]) for p, k in ((a, 1), (b, 0.8))], [(p[0] + half * k, p[1]) for p, k in ((a, 1), (b, 0.8))]
                bottom, upper = (a[0], low - 0.7), (b[0], top + 0.5)
                flat([bottom, (y0, -high + 1), (y1, -high + 1), right[0]])
                flat([(y0, -high + 1), bottom, left[0]])
                flat([(y1, -high + 1), (y1, high - 1), right[1], right[0]])
                flat([upper, right[1], (y1, high - 1), (y0, high - 1)])
                flat([(y0, high - 1), left[1], upper])
                flat([(y0, high - 1), (y0, -high + 1), left[0], left[1]])
                p, q = (thick - deep, a[0] + 0.1, low + 0.3), (thick - deep, b[0] - 0.05, top - 0.3)
                corners = {k: (thick, *v) for k, v in dict(l0=left[0], l1=left[1], r0=right[0], r1=right[1], b=bottom, t=upper).items()}
                quad([corners['l0'], corners['l1'], q, p])
                quad([corners['r0'], corners['r1'], q, p])
                for one, two, end in (('l0', 'b', p), ('b', 'r0', p), ('l1', 't', q), ('t', 'r1', q)):
                    quad([corners[one], corners[two], end])
        for side in (-1, 1):                # slanted border down to the wall
            quad([(thick, -wide + 1, side * (high - 1)), (thick, wide - 1, side * (high - 1)), (0, wide, side * high), (0, -wide, side * high)])
            quad([(thick, side * (wide - 1), -high + 1), (thick, side * (wide - 1), high - 1), (0, side * wide, high), (0, side * wide, -high)])
    return s.part(ALWAYS, build)


# --- A bed somebody made out of what was there. Three meshes at the same place, along X with the head at +X, 212 x 100 -------------------

BED_LOW, BED_HIGH = 13.8, 28.6              # under and upper side of the mattress

# For SM_Bed: ticking with stripes along it, threads as in WOVEN, and stains with a darker edge. Over the side the cloth goes on downwards
TICKING = '''
float2 q = float2(Pos.x, Pos.y - Pos.z * sign(Pos.y));
float2 pixel = fwidth(q);
float at = abs(frac(q.y / 7.0) - 0.5) * 7.0;
float stripe = max(1.0 - smoothstep(0.55, 0.70 + pixel.y, at), 0.8 * (1.0 - smoothstep(0.10, 0.22 + pixel.y, abs(at - 1.25))));
color *= lerp(1.0, float3(0.40, 0.45, 0.56), 0.80 * stripe);
float stain = first.g + 0.25 * (fine.r - 0.5);
color *= lerp(1.0, float3(0.62, 0.48, 0.34), 0.8 * smoothstep(0.515, 0.56, stain));
color *= lerp(1.0, float3(0.60, 0.48, 0.36), 0.7 * smoothstep(0.505, 0.522, stain) * (1.0 - smoothstep(0.525, 0.55, stain)));
float2 thread = q / 0.42;
float2 middle = 2.0 * frac(thread) - 1.0;
float bend = frac(0.5 * (floor(thread.x) + floor(thread.y))) > 0.25 ? middle.y : middle.x;
color *= lerp(0.88, lerp(1.08, 0.52, bend * bend), saturate(1.6 - 2.0 * max(pixel.x, pixel.y) / 0.42));
'''
# For SM_Bed_Blanket: coarse wool, two bands across it at the feet, worn thin in places
WOOLLEN = '''
float2 q = float2(Pos.x, Pos.y - Pos.z * sign(Pos.y));
float2 pixel = fwidth(q);
float band = max(1.0 - smoothstep(3.6, 3.8 + pixel.x, abs(q.x + 78.0)), 1.0 - smoothstep(1.2, 1.4 + pixel.x, abs(q.x + 68.5)));
color *= lerp(1.0, float3(0.50, 0.30, 0.22), 0.8 * band);
color *= lerp(1.0, float3(0.58, 0.52, 0.44), 0.7 * smoothstep(0.52, 0.57, first.b));
float2 thread = q / 0.62;
float2 middle = 2.0 * frac(thread) - 1.0;
float bend = frac(0.25 * (floor(thread.x) + floor(thread.y))) > 0.4 ? middle.y : middle.x;
color *= lerp(0.84, lerp(1.10, 0.42, bend * bend), saturate(1.6 - 2.0 * max(pixel.x, pixel.y) / 0.62));
'''


def bed_pallets():
    """Two pallets, one board is gone and one is broken."""
    r, s = random.Random(17), Thing()
    for k, x0 in enumerate((-106.0, 1.0)):
        for y in (-44, 0, 44):
            s.span(x0 + 0.5, x0 + 104.5, y - 5, y + 5, 9.2, 11.2, size=30, bevel=0.3)
            for x in (6, 52, 98):
                s.span(x0 + x - 5.6, x0 + x + 5.6, y - 4.6, y + 4.6, 2.0, 9.0, size=40, bevel=0.4)
        for y in (-44, 44):
            s.span(x0 + 0.2, x0 + 104.8, y - 4.8, y + 4.8, 0, 1.8, size=30, bevel=0.3)
        for i in range(8):
            if (k, i) == (0, 1):
                continue
            x, long = x0 + 6 + 13.3 * i, 58 if (k, i) == (1, 6) else 100
            s.box(x, -(100 - long) / 2 + r.uniform(-0.8, 0.8), 12.4, 10.6, long, 2.0, yaw=r.uniform(-0.7, 0.7), size=30, bevel=0.3)
            for y in (-44, 0, 44):
                if y < long - 52:
                    for d in (-2.4, 2.4):
                        s.tube(x + d, y + d * 0.6, 13.5, 0.42, 0.3, 6, size=1.0)
    return s, Hull().span(-106, 106, -50, 50, 0, 13.4)


def bed():
    """A mattress with buttons that pull it in, a seam along its edges, and a pillow that somebody's head has pressed flat."""
    s, z = Thing(), (BED_LOW + BED_HIGH) / 2
    wide, high = 92.0, BED_HIGH - BED_LOW
    buttons = [(-80 + 32 * i, -23 + 46 * j) for i in range(6) for j in range(2)]

    def soft(x, y, z):
        if z < 0:
            return 0.0
        pull = sum(2.6 * math.exp(-((x - a) ** 2 + (y - b) ** 2) / 34) + 1.0 * math.exp(-((x - a) ** 2 + (y - b) ** 2) / 220) for a, b in buttons)
        lain = 1.5 * math.exp(-((x - 8) / 62) ** 2 - (y / 24) ** 2)
        return -(pull + lain) * min(1.0, z / 4) + 0.35 * math.sin(0.31 * x + 0.17 * y) * math.sin(0.23 * y - 0.11 * x + 1)

    s.pad(0, 0, z, 204, wide, high, 0.25, 26, 9, soft, size=ALWAYS)
    for h in (-1, 1):                       # its seams
        ring = rounded([(0, 45.2, 0), (99.8, 45.2, 0), (99.8, -45.2, 0), (-99.8, -45.2, 0), (-99.8, 45.2, 0), (0.0, 45.2, 0)], 5.0)
        s.path([(x, y, z + h * (high / 2 - 0.5)) for x, y, _ in ring], 0.75, 6, size=ALWAYS, closed=False)
    for a, b in buttons:
        s.tube(a, b, BED_HIGH - 3.6, 1.3, 0.7, 10, size=2.6, bevel=0.2)
    with s.at(77, -3, BED_HIGH + 4.6, pitch=3, yaw=8):
        s.pad(0, 0, 0, 42, 66, 12.5, 0.85, 16, 2.7,
              lambda x, y, z: (-3.4 * math.exp(-((x + 2) / 11) ** 2 - ((y - 4) / 15) ** 2) if z > 0 else 0.0) + 0.45 * math.sin(0.20 * y + 0.24 * x) * math.sin(0.27 * x - 0.08 * y + 2), size=ALWAYS)
    return s, Hull().span(-102, 102, -46, 46, BED_LOW, BED_HIGH - 0.4).span(56, 98, -36, 30, BED_HIGH - 0.4, BED_HIGH + 9)


def bed_blanket():
    """Over the lower part of the mattress and down on both sides, in folds. The upper end is turned back."""
    start, turn, back = -99.0, 34.0, 22.0       # where it begins, where it turns back, and how far
    long = turn - start + math.pi * 2.0 + back

    def cloth(u, v):
        along, t = long * u, 134 * (v - 0.5) + 3 * math.sin(5 * u + 0.6)
        x, up, inner = start + along, 0.0, 0.0
        if along > turn - start:
            a = min((along - (turn - start)) / 2.0, math.pi)
            x, up = turn + 2.0 * math.sin(a), 2.0 - 2.0 * math.cos(a)
            inner = max(0.0, along - (turn - start) - math.pi * 2.0)
            x -= inner
        side, t, flat, r = (1 if t > 0 else -1), abs(t), 44.0, 5.5 + up             # clear of the seam of the mattress
        a = min(max(t - flat, 0.0) / r, math.pi / 2)
        y, z = min(t, flat) + r * math.sin(a), -(r - r * math.cos(a)) + up
        down = max(0.0, t - flat - r * math.pi / 2)
        z -= down
        fold = 0.5 + 0.5 * math.sin(0.19 * x + 0.045 * side * t + 1.3 * side + 0.8 * math.sin(0.07 * x))
        y += 0.05 * down + min(1.0, down / 9) * (1.9 + 2.2 * fold)          # outside of the pallets, they are 2 wider
        lie = max(0.0, 1.0 - max(t - flat + 6, 0.0) / 8)
        z += lie * (1.1 * (0.5 + 0.5 * math.sin(0.12 * x + 0.10 * side * t + 0.7)) + 1.5 * max(0.0, math.sin(0.055 * x - 0.075 * side * t + 0.4)) ** 6
                    + 0.35 * (0.5 + 0.5 * math.sin(0.43 * x - 0.21 * side * t)))
        return x + 1.2 * math.sin(0.09 * side * t + 1), side * y, BED_HIGH + 1.0 + z

    return Thing().sheet(64, 46, cloth, size=ALWAYS, thick=0.7), Hull().span(-98, 34, -51, 51, 10, BED_HIGH + 1.4)


# --- Bodies for the physics --------------------------------------------------------------------------------------------
# For what can be taken, see TWINS in loose_lib.py. Two pieces with six sides each, one of them turned: that is round enough to roll

def rounds(*pieces):
    """(z0, z1, radius below, radius above)"""
    c = Hull()
    for turn in (0, 30):
        with c.at(yaw=turn):
            for z0, z1, below, above in pieces:
                c.tube(0, 0, (z0 + z1) / 2, below, z1 - z0, end=above)
    return c


def thermos_hull():
    return rounds((0, 24.5, 4.7, 4.7), (24.5, 30.8, 4.1, 3.6)).span(4.2, 8.2, -0.6, 0.6, 18.5, 19.8).span(4.2, 8.2, -0.6, 0.6, 7.6, 8.9).span(6.9, 8.2, -0.6, 0.6, 8.9, 18.5)


def boot_hull():
    return Hull().span(-12.4, -0.4, -5.0, 5.0, 0, 28).span(-9.6, 21.2, -5.0, 5.0, 0, 7.6)


def broom_hull():
    c = Hull().bar(broom_place(0.09), broom_place(1.0), 2.5, 2.5)
    with c.at(*broom_place(BROOM_HEAD), pitch=BROOM_PITCH):
        c.span(-11.9, 2.75, -14.6, 14.6, -2.6, 2.6)
    return c


def boat_hull():
    floor, brim = (5.6, 1.0), (9.4, 3.7)
    c = Hull().loft(Line((0, 0, 0), (0, 0, 6.4), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)).stations(),
                    lambda t: [(sx * (floor[0] + (brim[0] - floor[0]) * t), sy * (floor[1] + (brim[1] - floor[1]) * t)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return c.span(-2.0, 2.0, -0.6, 0.6, 6.0, 8.8)


# --- Build --------------------------------------------------------------------------------------------------------

metal, paint, enamel, black, straw, concrete = (existing(n) for n in ('M_Metal', 'M_Door', 'M_Enamel', 'M_Cable', 'M_Rope', 'M_Concrete'))
olive = material('M_Paint_Olive', (0.07, 0.08, 0.05), 0.5, 0.4, texture='Paint', tile=200.0, rust=True)
planks = worn('M_Wood', (0.20, 0.135, 0.08), (0.075, 0.048, 0.028), 0.75, grain=True)
cloth = worn('M_Cloth_Worn', (0.15, 0.085, 0.06), (0.07, 0.05, 0.042), 0.95, 45.0, 0.3)
wool = worn('M_Blanket', (0.17, 0.165, 0.14), (0.085, 0.09, 0.082), 0.95, 70.0, 0.25)
canvas = worn('M_Hammock', (0.27, 0.233, 0.17), (0.16, 0.134, 0.093), 0.95, 50.0, 0.25, more=WOVEN)
leather = worn('M_Leather', (0.115, 0.075, 0.048), (0.04, 0.028, 0.02), 0.62, 25.0, 0.4)
plastic = worn('M_Plastic', (0.27, 0.10, 0.065), (0.17, 0.055, 0.035), 0.5, 80.0, 0.45)
paper = worn('M_Paper', (0.46, 0.42, 0.33), (0.30, 0.25, 0.175), 0.9, 20.0, 0.15)
stone = worn('M_Stone', (0.17, 0.165, 0.155), (0.075, 0.074, 0.072), 0.88, 30.0, 0.35)
ticking = worn('M_Bed_Ticking', (0.31, 0.285, 0.235), (0.19, 0.165, 0.125), 0.95, 48.0, 0.25, more=TICKING)
woollen = worn('M_Bed_Wool', (0.105, 0.120, 0.100), (0.052, 0.062, 0.055), 0.95, 62.0, 0.25, more=WOOLLEN)
wax = worn('M_Wax', (0.50, 0.44, 0.32), (0.38, 0.32, 0.215), 0.42, 12.0, 0.2)

meshes = {}


def add(name, shape, mat, **options):
    """They are placed one by one, so the LODs are made for that."""
    shape, hull = shape if isinstance(shape, tuple) else (shape, None)
    meshes[name] = static_mesh(name, shape, mat, hull, lod_scale=1.0, **options)


add('SM_Stool', stool(), planks)
add('SM_Armchair', armchair(), cloth)
add('SM_Armchair_Frame', armchair_frame(), planks)
add('SM_Table_Folding', folding_table(), planks)
add('SM_Table_Folding_Legs', folding_legs(), metal)
add('SM_Chair_Wood', chair(), planks)
add('SM_Chair_Wood_Tipped', chair_tipped(), planks)
add('SM_Chair_Wood_Broken', chair_broken(), planks)

add('SM_Bucket_Tall', bucket_tall(), metal)
add('SM_Bucket_Tall_Grip', bucket_grip(), planks)
add('SM_Bucket_Dented', bucket_dented(), enamel)
add('SM_Jerrycan', jerrycan(), olive)
add('SM_Kettle', kettle(), enamel)
add('SM_Kettle_Grip', kettle_grip(), planks)
add('SM_Plate', (plate(), rounds((0, 2.6, 7.3, 11.8))), enamel)
add('SM_Plate_Spoon', spoon(), metal)
add('SM_Thermos', (thermos(), thermos_hull()), olive)
add('SM_Thermos_Cup', thermos_cup(), metal)

add('SM_Blankets', blankets(), wool)
add('SM_Hammock', hammock(), canvas, thin=0.4)
add('SM_Hammock_Hook', hammock_hook(), metal)
add('SM_Bed', bed(), ticking)
add('SM_Bed_Blanket', bed_blanket(), woollen)
add('SM_Bed_Pallets', bed_pallets(), planks)
add('SM_Boots', boots(), leather)
add('SM_Boots_Soles', boots_soles(), black)
add('SM_Boot', (boots([(0, 0, 0)]), boot_hull()), leather)                 # one of them, to take
add('SM_Boot_Sole', boots_soles([(0, 0, 0)]), black)
# build_kit_fine.py makes SM_Coat, coat() is its first version
add('SM_Coat_Hook', coat_hook(), metal)

# A band of cloth winds around it below the rubber
add('SM_Hose_Coil', tube_lib.Tubes([tube_lib.laid(HOSE, 1.45)], 14), tube_lib.rubber('M_Hose_Rubber', 1.45, lobes=1, turn=3.1, step=0.5, sharp=0.72, groove=0.7, threads=9, weave=0.30))
tube_lib.exact(meshes['SM_Hose_Coil'])
add('SM_Hose_Coil_Ends', hose_ends(), metal)
add('SM_Toolbox', toolbox(False), paint)
add('SM_Toolbox_Open', toolbox(True), paint)
add('SM_Toolbox_Open_Tools', toolbox_tools(), metal)
add('SM_Cart', cart(), planks)
add('SM_Cart_Wheels', cart_wheels(), metal)
add('SM_Broom', (broom(), broom_hull()), planks)
add('SM_Broom_Bristles', broom_bristles(), straw)
add('SM_Crate_Wood', crate_wood(), planks)
add('SM_Crate_Wood_Bands', crate_bands(), metal)
add('SM_Crate_Plastic', crate_plastic(), plastic)

add('SM_Candle', (candle(), rounds((0, 1.7, 5.6, 7.0), (1.7, 6.3, 2.2, 1.8))), wax)
add('SM_Candle_Plate', candle_plate(), metal)
add('SM_Stones', stones(), stone)
add('SM_Books', books(False), leather)
add('SM_Books_Pages', books(True), paper)
for number, (*_, wide, long, thick) in enumerate(BOOKS, 1):              # each of them alone, to take
    one = [(0, 0, 0, wide, long, thick)]
    add(f'SM_Book_{number}', (books(False, one), Hull().span(-wide / 2, wide / 2, -long / 2, long / 2, 0, thick)), leather)
    add(f'SM_Book_{number}_Pages', books(True, one), paper)
add('SM_Radio', radio(), olive)
add('SM_Radio_Front', radio_front(), metal)
add('SM_Fishing_Pole', fishing_pole(), planks)
add('SM_Crate_Hung', crate_hung(), plastic)
add('SM_Fishing_Line', fishing_line(), black, lods=False)
add('SM_Paper_Boat', (paper_boat(), boat_hull()), paper)
add('SM_Notches', notches(), concrete)

RESULT = report(meshes)
