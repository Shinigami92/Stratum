"""Builds the additional meshes for L_Demo in /Game/Stratum/Greybox. Units are cm. Safe to run again. Run build_kit.py first."""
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


# --- Materials ---------------------------------------------------------------

def sphere_material(name):
    """Glass with light inside: hottest in the middle, dimmer towards the rim. Custom primitive data 0 is the light, 0 to 1."""
    mat, node = new_material(name)
    fresnel = node(unreal.MaterialExpressionFresnel, -800, 300, exponent=2.5, base_reflect_fraction=0.0)
    power = node(unreal.MaterialExpressionScalarParameter, -800, 100, parameter_name='Light', default_value=0.0,
                 use_custom_primitive_data=True, primitive_data_index=0)
    glow = custom(node, 'return float3(1.0, 0.74, 0.42) * lerp(0.1, 14.0, saturate(Light)) * lerp(1.0, 0.35, saturate(Rim));',
                  unreal.CustomMaterialOutputType.CMOT_FLOAT3, Light=(power, ''), Rim=(fresnel, ''))
    properties = unreal.MaterialProperty
    mel.connect_material_property(glow, '', properties.MP_EMISSIVE_COLOR)
    base = node(unreal.MaterialExpressionConstant3Vector, -400, 0, constant=unreal.LinearColor(0.035, 0.03, 0.025, 1))
    mel.connect_material_property(base, '', properties.MP_BASE_COLOR)
    mel.connect_material_property(node(unreal.MaterialExpressionConstant, -400, 500, r=0.12), '', properties.MP_ROUGHNESS)
    mel.connect_material_property(node(unreal.MaterialExpressionConstant, -400, 600, r=0.6), '', properties.MP_SPECULAR)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


# --- Climbing and controls ---------------------------------------------------

def ladder():
    """1 m of ladder, origin at the bottom center between the rungs, the climber stands at +X. Brackets reach 20 cm back."""
    s = Shape()
    for y in (-25, 25):
        s.box(0, y, 50, 3, 6, 100, size=6, bevel=0.6)
    for z in (12.5, 37.5, 62.5, 87.5):
        s.tube(0, 0, z, 1.6, 50, 8, roll=90, size=4)
    for y in (-25, 25):
        s.box(-10, y, 50, 20, 2, 5, size=3)
    return s


def lever_base():
    """Wall plate, origin at the wall. The handle turns around (8, 0, 0)."""
    s = Shape().box(2, 0, 0, 4, 30, 50, bevel=1.0)
    for y in (-6, 6):
        s.box(8, y, 0, 13, 3, 15, bevel=0.8)
    s.tube(8, 0, 0, 1.6, 17, 10, roll=90)
    for z in (-20, 20):                         # stops for the handle
        s.box(6, 0, z, 8, 12, 4, bevel=0.6)
        for y in (-12, 12):
            s.tube(4.5, y, z, 1.2, 1.6, 6, pitch=90)
    return s


def lever_handle():
    """Origin at the pivot, 40 cm along +X."""
    s = Shape().box(14, 0, 0, 28, 3, 4.5, bevel=0.6).tube(0, 0, 0, 4, 7.5, 14, roll=90)
    return s.tube(33, 0, 0, 2.2, 14, 12, pitch=90).tube(26.5, 0, 0, 3, 1.5, 12, pitch=90).tube(39.5, 0, 0, 2.8, 1.5, 12, pitch=90)


def sphere_socket():
    """Housing in the wall for a sphere of 50 cm at (45, 0, 120). Origin at the floor, back at x = 0."""
    s = Shape().box(6, 0, 90, 12, 100, 180, size=100)
    for y in (-44, 44):
        s.box(19, y, 90, 26, 12, 180, bevel=1.5)
    s.box(33, 0, 172, 54, 84, 10, bevel=1.5)                    # hood
    s.box(26, 0, 28, 48, 72, 56, bevel=2.0)                     # foot
    s.box(30, 0, 72, 34, 26, 34, bevel=1.5)                     # neck
    s.tube(16, 0, 120, 21, 8, 20, pitch=90).tube(13, 0, 120, 32, 5, 20, pitch=90)
    # The sphere rests in a ring on three arms
    s.path([(45 + 21 * math.cos(math.tau * i / 20), 21 * math.sin(math.tau * i / 20), 106) for i in range(21)], 2.0, 8)
    for angle in (0, 120, 240):
        c, d = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        s.path([(36 + 6 * c, 6 * d, 86), (42 + 16 * c, 16 * d, 92), (45 + 21 * c, 21 * d, 106)], 1.8, 6)
    for z in (20, 36):
        s.box(51, 0, z, 3, 50, 5)
    # Cables from the foot and the hood into the wall
    for side in (-1, 1):
        for i, (r, out) in enumerate(((4.5, 0), (3.5, 9))):
            s.path([(20 + 8 * i, side * 34, 18 + 14 * i), (24 + 8 * i, side * (48 + out), 26 + 14 * i), (24 + 5 * i, side * (58 + out), 48 + 14 * i),
                    (16, side * (62 + out), 74 + 14 * i), (4, side * (63 + out), 88 + 14 * i), (-15, side * (63 + out), 94 + 14 * i)], r, 10)
        s.path([(22, side * 22, 170), (24, side * 22, 190), (14, side * 24, 206), (-15, side * 25, 212)], 4.0, 10)
    return s, Shape().box(16, 0, 90, 32, 100, 180).box(25, 0, 44, 50, 72, 88)


# --- Ways ---------------------------------------------------------------------

def deck_slab(length):
    """Concrete, 4 m wide, origin at the center of the top. The recess below draws a shadow line."""
    s = Shape().box(0, 0, -16, length, 400, 32, bevel=2.5).box(0, 0, -41, length - 30, 370, 18, bevel=2.0)
    return s, Shape().box(0, 0, -25, length, 400, 50)


def walkway_left_rail():
    """SM_Walkway with a railing only on the left (-Y), 10 m along +X."""
    s, c = Shape().box(500, 0, -6, 1000, 400, 12), Shape().box(500, 0, -20, 1000, 400, 40)
    for y in (-185, 185):
        s.box(500, y, -35, 1000, 20, 46, bevel=1.5)
    for x in range(50, 1000, 100):
        s.box(x, 0, -25, 14, 370, 26)
        s.box(x, -194, 55, 5, 5, 110)
    for z in (38, 74, 110):
        s.tube(500, -194, z, 2.6, 1000, 10, pitch=90)
    c.box(500, -194, 55, 1000, 10, 110)
    return s, c


def deck_broken():
    """The end of a torn walkway, 5 m along +X, whole at x = 0. The edge to jump from is at x = 500, 2.2 m wide."""
    r = random.Random(77)
    s = Shape().box(203.75, 0, -6, 407.5, 400, 12)
    for y in (-185, 185):
        s.box(200, y, -35, 400, 20, 46, bevel=1.5)
    s.box(435, -187, -53, 86, 18, 42, pitch=-26).box(425, 189, -44, 56, 18, 42, pitch=-14, yaw=9)
    for x in (50, 150, 250, 350):
        s.box(x, 0, -25, 14, 370, 26)
    for y in (-92, 92):         # carries the last slats
        s.box(440, y, -20, 130, 10, 16)
    s.box(450, 20, -26, 12, 250, 22, yaw=2)
    # Single slats where the grooves of M_Deck would be, torn off at different lengths, some bent
    for i, x in enumerate((420, 440, 460, 480, 498)):
        left, right = -r.uniform(116, 198 - 12 * i), r.uniform(116, 198 - 12 * i)
        s.box(x, (left + right) / 2, -5, 15, right - left, 8)
        for side, end in ((-1, left), (1, right)):
            if r.random() < 0.75:
                length, roll = r.uniform(18, 46), r.uniform(22, 65)
                c, d = math.cos(math.radians(roll)), math.sin(math.radians(roll))
                s.box(x, end + side * c * length / 2, -5 - d * length / 2, 14, length, 5, roll=side * roll, yaw=r.uniform(-7, 7))
    for y in (-70, 12, 58):     # strips hanging from the edge
        length = r.uniform(35, 80)
        s.box(506 + r.uniform(-2, 5), y, -6 - length / 2, 3, r.uniform(8, 15), length, pitch=r.uniform(-14, 10), roll=r.uniform(-8, 8))
    c = Shape().box(203.75, 0, -20, 407.5, 400, 40).box(453, 0, -10, 94, 220, 20)
    return s, c


def beam():
    """Steel beam, 10 m along +X, 60 cm wide, top at z = 0."""
    s = Shape().box(500, 0, -3, 1000, 60, 6, size=60, bevel=1.0).box(500, 0, -37, 1000, 60, 6, size=60, bevel=1.0)
    for y in (-14, 14):
        s.box(500, y, -20, 1000, 4, 28, size=28)
    for x in range(50, 1000, 100):
        for y in (-22, 22):
            s.box(x, y, -20, 3, 13, 28)
    return s, Shape().box(500, 0, -20, 1000, 60, 40)


# --- Traces of people --------------------------------------------------------

def chair():
    """Metal chair, seat at 45 cm, faces +X."""
    s = Shape().box(0, 0, 44, 42, 42, 2, bevel=0.5).box(0, 0, 41.5, 38, 38, 3)
    for y in (-18, 18):
        s.tube(19, y, 21, 1.3, 43, 8, pitch=-4)
        s.tube(-20, y, 21, 1.3, 43, 8, pitch=5)
        s.tube(-22.5, y, 66, 1.3, 46, 8, pitch=8)
        s.tube(-1, y, 16, 0.9, 40, 6, pitch=90)
    s.box(-23.5, 0, 78, 1.6, 38, 16, pitch=8, bevel=0.4)
    s.tube(-21, 0, 56, 0.9, 36, 6, roll=90).tube(19.5, 0, 30, 0.9, 36, 6, roll=90)
    return s, Shape().box(0, 0, 22.5, 44, 42, 45).box(-23, 0, 66, 6, 42, 42)


def rope():
    """Tied around something at the origin that runs along Y, then hanging 6 m down."""
    coil = [(5 * math.cos(a), -3.5 + 7 * a / (math.tau * 2.25), 5 * math.sin(a)) for a in (math.tau * i / 12 for i in range(28))]
    s = Shape().path(coil, 1.7, 7, size=6)
    s.lathe(4.5, 1.5, -5, [(0, -3.8), (2.6, -2.8), (3.8, 0), (2.6, 2.8), (0, 3.8)], 8, smooth=True)
    hang = []
    for i in range(25):
        t = i / 24
        hang.append((4.5 + 9 * math.sin(2.6 * t) * t, 1.5 + 5 * math.sin(4.4 * t) * t, -6 - 588 * t))
    s.path(hang, 1.7, 7, size=6)
    x, y, z = hang[-1]
    return s.lathe(x, y, z + 3, [(0, -4.4), (2.4, -3), (3.4, 0), (2.4, 3), (0, 4.4)], 8, smooth=True)


def bucket():
    """30 cm wide and 28 cm tall, open at the top, the handle lies to the side."""
    s = Shape().lathe(0, 0, 0, [(0, 0.8), (10.6, 0.8), (10.8, 0), (11.4, 0), (14.4, 26.4), (15.2, 27), (15.2, 28), (14.2, 28), (13.8, 26.4),
                                (10.7, 1.8), (0, 1.8)], 20)
    s.path([(14.8 * math.cos(a), 14.8 * math.sin(a) * 0.96 - 0.4, 26 + 1.8 * math.sin(a)) for a in (math.pi * i / 10 for i in range(11))], 0.5, 6)
    return s, Shape().box(0, 0, 14, 28, 28, 28)


def blanket():
    """Cloth folded to about 180 x 60 cm, pressed flat where somebody slept."""
    def point(u, v):
        x, y = (u - 0.5) * 180, (v - 0.5) * 60
        y += 2.5 * math.sin(6.0 * u + 1.0) * (0.4 + v) + 1.2 * math.sin(17.0 * u)
        x += 2.0 * math.sin(5.0 * v + 2.0)
        edge = min(1.0, 14 * min(u, 1 - u)) * min(1.0, 6.5 * min(v, 1 - v))
        top = 4.2 if u > 0.16 else 7.5             # the end is folded over once more
        folds = 0.9 * math.sin(23 * u + 5 * v) * math.sin(3 * v + 1) + 0.6 * math.sin(41 * u - 11 * v + 0.7)
        body = 1.1 * math.exp(-((u - 0.55) / 0.22) ** 2 - ((v - 0.5) / 0.3) ** 2)
        return x, y, max(0.0, edge ** 0.5 * (top + folds - 1.6 * body))
    return Shape().sheet(48, 16, point)


def cup():
    """Enamel cup, 9 cm tall."""
    s = Shape().lathe(0, 0, 0, [(0, 0.3), (3.3, 0.3), (3.5, 0), (3.9, 0.3), (4.1, 8.6), (4.4, 9), (3.9, 9), (3.7, 8.6), (3.5, 0.9), (0, 0.9)], 18)
    return s.path([(3.9, 0, 7.4), (6.0, 0, 7.4), (6.9, 0, 6.0), (6.7, 0, 3.8), (5.6, 0, 2.5), (3.9, 0, 2.2)], 0.45, 6)


def hand_lamp():
    """Heavy hand lamp, 24 cm long. The origin is 9 cm above its feet, in line with the glass, which is its own mesh in front along +X."""
    s = Shape().box(-3, 0, -0.5, 15, 10, 11, bevel=1.2)
    s.tube(6.5, 0, 0, 6.2, 6, 16, pitch=90).tube(9.2, 0, 0, 7.0, 1.6, 16, pitch=90)
    for x in (-8, 2):
        s.box(x, 0, -7.4, 3, 11, 3.2, bevel=0.5)
    s.path([(-9, 0, 4), (-8.6, 0, 9.5), (-6, 0, 11.4), (1.5, 0, 11.4), (4, 0, 9.5), (4.4, 0, 5)], 1.1, 8)
    s.box(-11, 0, 0, 1.5, 5, 5, bevel=0.4)
    return s, Shape().box(-1, 0, 1, 22, 14, 20)


# --- Far away -----------------------------------------------------------------

def tower_ring():
    """A ring of 400 m that turns around the Z axis. Parts are missing, so the slow turning can be seen."""
    s = Shape()
    slots, missing = 24, {4, 5, 13, 20}
    side = 2 * math.pi * 18800 / slots
    for i in range(slots):
        yaw = 360 / slots * i
        c, d = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        s.box(17300 * c, 17300 * d, 0, 700, side * 0.96, 900, yaw=yaw)              # never broken
        if i in missing:
            continue
        s.box(18800 * c, 18800 * d, 0, 2000, side * 0.94, 3000, yaw=yaw)
        s.box(19700 * c, 19700 * d, 0, 900, side * 1.0, 700, yaw=yaw)
        if i % 3 == 0:                                                              # hanging blocks
            s.box(18600 * c, 18600 * d, -3200, 1400, side * 0.4, 3600 + 900 * (i % 2), yaw=yaw)
    for i, reach in enumerate((1.0, 1.0, 0.42, 1.0, 1.0)):                          # one spoke broke off
        yaw = 72 * i + 10
        c, d = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        length = 15000 * reach
        s.box((2400 + length / 2) * c, (2400 + length / 2) * d, 0, length, 800, 1300, yaw=yaw)
    return s.tube(0, 0, 0, 3000, 6000, 12).tube(0, 0, -2000, 1700, 16000, 10)


# --- Build --------------------------------------------------------------------

concrete, metal, deck, control = (existing(n) for n in ('M_Concrete', 'M_Metal', 'M_Deck', 'M_Control'))
sphere_material('M_Sphere')
cloth = material('M_Cloth', (0.085, 0.07, 0.055), 0.95)
hemp = material('M_Rope', (0.16, 0.125, 0.08), 0.9)
enamel = material('M_Enamel', (0.32, 0.33, 0.31), 0.35)
cable = material('M_Cable', (0.022, 0.022, 0.024), 0.55)
dead = material('M_Lamp_Dead', (0.03, 0.031, 0.033), 0.35, 0.4)

meshes = {}


def add(name, shape, mat, **options):
    shape, hull = shape if isinstance(shape, tuple) else (shape, None)
    options.setdefault('lod_scale', 1.0)
    meshes[name] = static_mesh(name, shape, mat, options.pop('collision', hull), **options)


add('SM_Ladder', ladder(), metal, thin=3.0)
add('SM_Lever_Base', lever_base(), metal, collision=Shape().box(7, 0, 0, 14, 30, 50), lods=False)
add('SM_Lever_Handle', lever_handle(), control, collision=Shape().box(20, 0, 0, 40, 8, 8), lods=False)
add('SM_SphereSocket', sphere_socket(), metal)
add('SM_Deck_Slab', deck_slab(400), concrete, lods=False)
add('SM_Deck_Slab_8', deck_slab(800), concrete, lods=False)
add('SM_Deck_Broken', deck_broken(), deck, meters=True, lod_scale=kit_lib.LOD_SCALE)
add('SM_Beam', beam(), metal, lod_scale=kit_lib.LOD_SCALE)
add('SM_Walkway_Fold', walkway_left_rail(), deck, thin=5.0, meters=True, lod_scale=kit_lib.LOD_SCALE)
add('SM_Chair', chair(), metal, thin=1.5)
add('SM_Rope', rope(), hemp, thin=3.0)
add('SM_Bucket', bucket(), metal)
add('SM_Blanket', blanket(), cloth)
add('SM_Cup', cup(), enamel)
add('SM_Lamp', hand_lamp(), metal)
add('SM_Lamp_Glass', Shape().tube(9.4, 0, 0, 5.4, 1.6, 16, pitch=90), existing('M_Sphere'), lods=False)
add('SM_Tower_Ring', tower_ring(), concrete, lods=False)
add('SM_Cable', Shape().tube(500, 0, 0, 6, 1000, 8, pitch=90), cable, lods=False)
strip = Shape().box(0, 0, 0, 12, 400, 24)
add('SM_LightStrip_Dead', strip, dead, collision=strip, lods=False)

RESULT = report(meshes)
