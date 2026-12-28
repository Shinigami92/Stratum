"""Builds the greybox materials and meshes in /Game/Stratum/Greybox. Units are cm. Safe to run again."""
import importlib
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)   # an open editor would keep the old version
from kit_lib import Shape, haze_material, material, report, static_mesh


def wall_panel(seed):
    """10 x 10 m, faces +X, origin at the bottom center. Ribs, rings and pipes end just before the border, each at its own distance.
    Otherwise their ends would lie in one plane with each other, a floor or the panel around the corner."""
    r = random.Random(seed)
    s = Shape(relief=True).box(-50, 0, 500, 100, 1000, 1000)
    for y in (-478, -160, 160, 478):
        s.box(15, y, 500, 30, 40, 998, size=30, bevel=2.5)
    for z in (20, 340, 660, 980):
        s.box(10, 0, z, 20, 990, 36, size=20, bevel=2.5)
    for _ in range(110):
        w, h, d = r.choice([20, 40, 60, 120, 200]), r.choice([15, 30, 60, 110]), r.uniform(4, 45)
        s.box(d / 2, r.uniform(-500 + w / 2, 500 - w / 2), r.uniform(h / 2, 1000 - h / 2), d, w, h, size=d, bevel=1.5)
    for _ in range(9):
        s.tube(r.uniform(18, 45), r.uniform(-450, 450), 500, r.choice([5, 9, 14]), 999, 14)
    for _ in range(4):
        s.tube(r.uniform(20, 50), 0, r.uniform(60, 940), r.choice([6, 12]), 999, 14, roll=90)
    return s


def mega_sides(s, floors):
    """The other two sides of both blocks: the courses go around, three piers, one bay of slabs from floor to floor and one of flutes."""
    for side in (-1, 1):
        def part(d, x0, x1, z0, z1, size=None):
            s.box((x0 + x1) / 2, side * (2500 + d / 2), (z0 + z1) / 2, x1 - x0, d, z1 - z0, size=size)
        for i, x in enumerate((74, 1010, 1722)):
            part(78 + 3 * i, x - 66, x + 66, 6 + i, 4994 - i, 100)
        for i, z in enumerate(floors):
            part(98 + 4 * (i % 3), 5, 1792, max(z - 32, 0), min(z + 30, 5000), 110)
        slabs, flutes = ((150, 934), (1086, 1646)) if side < 0 else ((1086, 1646), (150, 934))
        for low, high in zip(floors, floors[1:]):
            part(34, *slabs, low + 46, high - 48, 34)
        count = round((flutes[1] - flutes[0]) / 140)
        step = (flutes[1] - flutes[0]) / count
        for k in range(count):
            part(40, flutes[0] + step * (k + 0.24), flutes[0] + step * (k + 0.76), 10, 4990, 40)


def mega_block(seed):
    """50 x 50 m, 20 m deep, faces +X, origin at the bottom center of the back. Cast, not put together from parts: four piers, a course on every floor, slabs as large as a house, and one bay of
    flutes from top to bottom with the pipes beside it. One field was never closed."""
    r = random.Random(seed)
    s = Shape().box(900, 0, 2500, 1800, 5000, 5000)
    piers, floors = (-2415, -880, 560, 2415), (34, 1240, 2470, 3700, 4966)
    for i, y in enumerate(piers):
        s.box(1800 + 74 + 2 * i, y, 2500, 148 + 4 * i, 170, 4990 - 2 * i, size=140)
    for i, z in enumerate(floors):
        d = 172 + 8 * (i % 3)
        s.box(1800 + d / 2, 0, z, d, 4992 - 2 * i, 66, size=160).box(1800 + d / 2 - 28, 0, z + (54 if i == 0 else -54), d - 56, 4976 - 2 * i, 44, size=100)
    y0, y1 = piers[1] + 85, piers[2] - 85               # flutes, and in the free strip beside them the pipes
    step = (y1 - 300 - y0) / 6
    for k in range(6):
        s.box(1800 + 34, y0 + step * (k + 0.5), 2500, 68, 0.52 * step, 4980, size=60)
    for k, radius in enumerate((44, 30, 30)):
        s.tube(1800 + 110 - 0.4 * radius, y1 - 232 + 92 * k, 2500, radius, 4984 - 4 * k, 12, size=2 * radius)
    for bay, (a, b) in enumerate(((piers[0] + 85, piers[1] - 85), (piers[2] + 85, piers[3] - 85))):
        for row, (z0, z1) in enumerate(zip(floors, floors[1:])):
            low, high = z0 + (76 if row == 0 else 33), z1 - 76
            if (bay, row) == (1, 1):                    # never closed: the ribs one would have poured the slab against
                for k in range(1, 5):
                    s.box(1800 + 22, a + (b - a) * k / 5, (low + high) / 2, 44, 34, high - low, size=40)
                for k in (0.3, 0.7):
                    s.box(1800 + 34, (a + b) / 2, low + (high - low) * k, 68, b - a, 30, size=40)
                continue
            half = (a + b) / 2 + r.choice((-150, 0, 150))
            lift = low + (high - low) * 0.38
            for u0, u1 in ((a + 20, half - 12), (half + 12, b - 20)):
                for q, (v0, v1) in enumerate(((low + 18, lift - 9), (lift + 9, high - 18))):
                    s.box(1800 + 25 + 2 * q, (u0 + u1) / 2, (v0 + v1) / 2, 50 + 4 * q, u1 - u0, v1 - v0, size=50)
    mega_sides(s, floors)
    return s


def mega_built(seed):
    """The same size, but one sees that it was built: storeys with ledges, posts between them, plates that keep to both, slots with ribs, a gate with a balcony and the pipes that go into it.
    Random plates alone looked like a cube with stickers. Nothing stands out further than 200, as in mega_block()."""
    r = random.Random(seed)
    s = Shape().box(900, 0, 2500, 1800, 5000, 5000)
    posts, floors = (-2440, -1330, -180, 1010, 2440), (30, 790, 1610, 2300, 3240, 4120, 4965)
    for i, y in enumerate(posts):
        s.box(1800 + 62 + 2 * i, y, 2500, 124 + 4 * i, 118, 4990, size=120)
    for i, z in enumerate(floors):
        d = 150 + 9 * (i % 3)
        s.box(1800 + d / 2, 0, z, d, 4994 - 2 * i, 58, size=150).box(1800 + d / 2 - 24, 0, z - 46, d - 48, 4980 - 2 * i, 36, size=90)
    gate = (2, 2)                                   # its cell: between posts 2 and 3, on floor 2
    for column, (y0, y1) in enumerate(zip(posts, posts[1:])):
        for row, (z0, z1) in enumerate(zip(floors, floors[1:])):
            y0c, y1c, z0c, z1c = y0 + 75, y1 - 75, z0 + 42, z1 - 78
            if (column, row) == gate:
                continue
            kind = r.random()
            if kind < 0.26:                         # slots: ribs beside each other, with a sill
                n = int((y1c - y0c) / 92)
                for k in range(n + 1):
                    s.box(1800 + 34, y0c + (y1c - y0c) * k / n, (z0c + z1c) / 2, 68, 26, (z1c - z0c) * 0.72, size=26)
                s.box(1800 + 44, (y0c + y1c) / 2, (z0c + z1c) / 2 - (z1c - z0c) * 0.37, 88, y1c - y0c, 24, size=24)
            elif kind < 0.82:                       # plates, side by side and with a joint between two of them
                y = y0c
                while y < y1c - 90:
                    wide = min(r.uniform(190, 520), y1c - y)
                    z = z0c
                    while z < z1c - 70:
                        tall = min(r.uniform(150, 560), z1c - z)
                        if r.random() < 0.8:
                            d = r.uniform(18, 74)
                            s.box(1800 + d / 2, y + wide / 2, z + tall / 2, d, wide - 14, tall - 14, size=max(d, 40))
                        z += tall
                    y += wide
            else:                                   # one machine room that sticks out
                d = r.uniform(128, 190)
                s.box(1800 + d / 2, (y0c + y1c) / 2, (z0c + z1c) / 2 - 30, d, (y1c - y0c) * 0.74, (z1c - z0c) * 0.62, size=200)
                s.box(1800 + d / 2 + 5, (y0c + y1c) / 2, (z0c + z1c) / 2 - 30 + (z1c - z0c) * 0.33, d + 10, (y1c - y0c) * 0.80, 30, size=60)
    y0, y1, z0, z1 = posts[2] + 75, posts[3] - 75, floors[2] + 29, floors[3] - 78          # the gate
    y, wide, tall = (y0 + y1) / 2 - 90, 420, (z1 - z0) * 0.80
    for side in (-1, 1):
        s.box(1880, y + side * (wide / 2 + 34), z0 + tall / 2, 160, 68, tall, size=100)
    s.box(1888, y, z0 + tall + 32, 176, wide + 170, 64, size=100)
    for k in range(4):                              # leaves of steel, each one behind the last
        s.box(1816 + 7 * k, y - wide / 2 + wide * (k + 0.5) / 4, z0 + tall / 2, 32, wide / 4 - 6, tall - 8, size=60)
    s.box(1900, y, z0 + 6, 196, wide + 260, 22, size=60)
    for h in (48, 100):
        s.box(1992, y, z0 + 17 + h, 7, wide + 256, 7, size=8)
    for k in range(6):
        s.box(1992, y - wide / 2 - 124 + (wide + 248) * k / 5, z0 + 67, 7, 7, 106, size=8)
    for k, (at, radius) in enumerate(((1840, 46), (1980, 30), (2070, 30), (2160, 22))):     # pipes from top to bottom, held at every ledge
        s.tube(1800 + 168 - 0.4 * radius, at, 2500, radius * 0.7, 4980 - 4 * k, 12, size=2 * radius)
        for z in floors[1:-1]:
            s.box(1800 + 90, at, z + 60, 176, 1.9 * radius, 26, size=30)
    mega_sides(s, floors)
    return s


def tower_segment(seed):
    """200 x 200 x 100 m, origin at the bottom center."""
    r = random.Random(seed)
    s = Shape().box(0, 0, 5000, 17000, 17000, 10000)
    for z in range(500, 10000, 1000):
        s.box(0, 0, z, 18000, 18000, 180)
    for yaw in (0, 90, 180, 270):
        c, n = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[yaw]
        for _ in range(70):
            w, h, d = r.uniform(400, 3000), r.uniform(300, 4000), r.uniform(200, 1500)
            u, z = r.uniform(-8500 + w / 2, 8500 - w / 2), r.uniform(h / 2, 10000 - h / 2)
            out = 8500 + d / 2
            s.box(c * out - n * u, n * out + c * u, z, d, w, h, yaw=yaw, size=d)
    return s


def walkway(rails):
    """10 m long along +X, 4 m wide, walking surface at z = 0."""
    s = Shape().box(500, 0, -6, 1000, 400, 12)
    for y in (-185, 185):
        s.box(500, y, -35, 1000, 20, 46, bevel=1.5)
    for x in range(50, 1000, 100):
        s.box(x, 0, -25, 14, 370, 26)
    c = Shape().box(500, 0, -20, 1000, 400, 40)
    if rails:
        for y in (-194, 194):
            for z in (38, 74, 110):
                s.tube(500, y, z, 2.6, 1000, 10, pitch=90)
            for x in range(50, 1000, 100):
                s.box(x, y, 55, 5, 5, 110)
            c.box(500, y, 55, 1000, 10, 110)
    return s, c


def stair():
    """Rises 5 m over 8 m along +X, 3 m wide. Collision is a ramp, so the VR camera does not bob."""
    s, c = Shape(), Shape()
    steps, rise, run = 25, 20.0, 32.0
    for i in range(steps):
        s.box(run * (i + 0.5), 0, rise * (i + 1) - 4, run + 3, 290, 8, bevel=1.0)
    angle = 32.005
    length = 943.4
    for y in (-150, 150):
        s.box(400, y, 235, length, 10, 40, pitch=angle, bevel=1.5)
        for h in (55, 110):
            s.tube(400, y, 250 + h, 2.6, length - 3, 10, pitch=angle + 90)
        for x, z in ((0, 0), (800, 500)):           # both bars end in one upright piece, or one looks at their cut ends
            s.tube(x, y, z + 82.5, 3.1, 61, 10)
        for x in range(50, 800, 100):
            s.box(x, y, x * 0.625 + 55, 5, 5, 110)
        c.box(400, y, 300, length, 10, 110, pitch=angle)
    c.box(400 + 10 * 0.53, 0, 250 - 10 * 0.848, length, 300, 20, pitch=angle)
    return s, c


def lift():
    """5 x 5 m platform, open towards -X and +X. The frame gives VR players a fixed reference."""
    s = Shape().box(0, 0, -15, 490, 490, 30, bevel=2.0).box(0, 0, -45, 300, 300, 30)
    c = Shape().box(0, 0, -15, 490, 490, 30)
    for x in range(-230, 240, 20):
        s.box(x, 0, 0.5, 5, 480, 1)
    for x in (-235, 235):
        for y in (-235, 235):
            s.box(x, y, 150, 19, 19, 312, bevel=1.5)     # hides the ends of all beams
            c.box(x, y, 150, 16, 16, 300)
    for y in (-235, 235):
        s.box(0, y, 296, 480, 16, 16, bevel=1.5)
        for z in (30, 70, 110):
            s.box(0, y, z, 480, 5, 5)
        c.box(0, y, 55, 480, 10, 110)
    for x in (-235, 235):
        s.box(x, 0, 296, 16, 480, 16, bevel=1.5)
    return s, c


def truss():
    """10 m along +X, 3 x 3 m."""
    s = Shape()
    for y in (-150, 150):
        for z in (-150, 150):
            s.box(500, y, z, 1000, 24, 24, size=60)    # always kept, or a distant truss becomes a single line
    for i in range(5):
        x = i * 200 + 100
        for side in (-150, 150):
            s.box(x, side, 0, 14, 14, 300)
            s.box(x, 0, side, 14, 300, 14)
            s.box(x + 100, side, 0, 361, 10, 10, pitch=56.3 * (1 if i % 2 else -1))
    return s


def pipe():
    """10 m along +Z."""
    s = Shape().tube(0, 0, 500, 60, 1000, 28)
    for z in (15, 500, 985):
        s.tube(0, 0, z, 78, 30, 28)
    for i in range(3):
        s.box(-70, 0, 170 + i * 330, 80, 30, 40)
    return s


CONCRETE = {'color': (0.16, 0.165, 0.17), 'roughness': 0.85, 'texture': 'Concrete', 'tile': 800.0, 'slabs': 4}
METAL = {'color': (0.10, 0.105, 0.11), 'roughness': 0.45, 'metallic': 0.6, 'texture': 'Metal', 'tile': 200.0, 'rust': True}
concrete = material('M_Concrete', **CONCRETE)
concrete_block = material('M_Concrete_Block', **CONCRETE, world=True)
metal = material('M_Metal', **METAL)
deck = material('M_Deck', **METAL, slats=True)
door_metal = material('M_Door', (0.22, 0.14, 0.09), 0.5, 0.4, texture='Paint', tile=200.0, rust=True)
# Forward rendering applies fog to surfaces only, so the open background needs one. Black, colored by the fog.
# AStratumAtmosphere adds a tint through custom primitive data 0 to 2, without it it stays black.
backdrop, backdrop_node = kit_lib.new_material('M_Backdrop', shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
kit_lib.mel.connect_material_property(backdrop_node(unreal.MaterialExpressionVectorParameter, -300, 0, parameter_name='Tint', default_value=unreal.LinearColor(0, 0, 0, 1),
                                                    use_custom_primitive_data=True, primitive_data_index=0), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
kit_lib.mel.recompile_material(backdrop)
kit_lib.lib.save_loaded_asset(backdrop)
light = material('M_Light', (0.0, 0.0, 0.0), 1.0, emissive=(9.0, 11.0, 13.0))
light_warm = material('M_Light_Warm', (0.0, 0.0, 0.0), 1.0, emissive=(13.0, 7.4, 3.2))
haze_material('M_Haze')
# Only for the beam of the menu in VR, controls have their own kit. The menu loads it with the engine, and emptying it then ends the editor: to change it, delete the file first
if not unreal.EditorAssetLibrary.does_asset_exist('/Game/Stratum/Greybox/M_Control'):
    material('M_Control', (0.05, 0.05, 0.05), 0.4, highlight=(1.0, 0.45, 0.12))

meshes = {}
# Reaches out to the relief, so nobody gets their eyes into it.
wall_hull = Shape().box(-27.5, 0, 500, 145, 1000, 1000)
for i in range(3):
    meshes[f'SM_Wall_{"ABC"[i]}'] = static_mesh(f'SM_Wall_{"ABC"[i]}', wall_panel(10 + i), concrete, wall_hull)
meshes['SM_Mega_A'] = static_mesh('SM_Mega_A', mega_block(31), concrete, Shape().box(900, 0, 2500, 1800, 5000, 5000))
meshes['SM_Mega_B'] = static_mesh('SM_Mega_B', mega_built(32), concrete, Shape().box(900, 0, 2500, 1800, 5000, 5000))
meshes['SM_Tower'] = static_mesh('SM_Tower', tower_segment(41), concrete, Shape().box(0, 0, 5000, 17000, 17000, 10000))
for name, rails in (('SM_Walkway', True), ('SM_Walkway_Open', False)):
    shape, hull = walkway(rails)
    meshes[name] = static_mesh(name, shape, deck, hull, thin=5.0, meters=True)
shape, hull = stair()
meshes['SM_Stair'] = static_mesh('SM_Stair', shape, metal, hull, thin=5.0)
shape, hull = lift()
meshes['SM_Lift'] = static_mesh('SM_Lift', shape, metal, hull, lods=False)
meshes['SM_Truss'] = static_mesh('SM_Truss', truss(), metal, Shape().box(500, 0, 0, 1000, 324, 324), thin=10.0)
# build_kit_fine.py makes SM_Pipe, pipe() is its first version
block = Shape().box(0, 0, 0, 100, 100, 100)
meshes['SM_Block'] = static_mesh('SM_Block', block, concrete_block, block, lods=False)
strip = Shape().box(0, 0, 0, 12, 400, 24)
meshes['SM_LightStrip'] = static_mesh('SM_LightStrip', strip, light, strip, lods=False)
meshes['SM_LightStrip_Warm'] = static_mesh('SM_LightStrip_Warm', strip, light_warm, strip, lods=False)
door = Shape().box(0, 0, 175, 24, 300, 350, bevel=2.0)
for z in range(40, 350, 45):
    door.box(0, 0, z, 34, 280, 12, bevel=1.5)
meshes['SM_Door'] = static_mesh('SM_Door', door, door_metal, Shape().box(0, 0, 175, 30, 300, 350), lods=False)

RESULT = report(meshes)
