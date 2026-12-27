"""Builds the materials of `rim`, `power` and `crane` in /Game/Stratum/Greybox, and the posts that carry their controls. Which mesh gets which material is in shaft_look.py.
Units are cm. Safe to run again. Needs the textures of build_surfaces.py, so run that one first, and run this before build_kit_rim.py, build_kit_power.py and build_kit_crane.py.

  M_Rim_Stone, _Block       the oldest concrete of the shaft: brown, and water ran down everywhere
  M_Rim_Tank, _Block        the same inside of the tank, with the line up to which it was once full
  M_Rim_Iron, _Block        more rust than steel, M_Rim_Deck the same for decks         M_Rim_Patch   plates that somebody bolted over the holes
  M_Power_Stone, _Block     cool grey                    M_Power_Copper, _Block   bars that turned green       M_Power_Ceramic   glazed insulators
  M_Power_Glass, M_Power_Arc        the bulbs that turn the current, and what burns in them
  M_Crane_Wall, _Block      old ochre paint on the walls of the halls         M_Crane_Oil, _Block   floors that are black and smooth where oil fell
  M_Crane_Red               the machines

  SM_Post_Pipes     a control on two pipes. Origin on the floor, in the plane of the plate it sits on (125 up), +X towards the player. A conduit leaves it through the floor
  SM_Post_Wall      the same plate on two arms, for walls: the wall is at x = -40, origin 125 below the control. Its conduit goes up as far as 214, at x = -8
  SM_Conduit        100 of a thin pipe along +X, scale it in X. SM_Conduit_Bend: 90 degrees around 12, from the origin along +X and then up
  SM_Conduit_Clip   holds it: origin on its axis, the wall is at z = -7
"""
import importlib
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import kit_lib
importlib.reload(kit_lib)
import shaft_look
importlib.reload(shaft_look)
from kit_lib import Shape, existing, material, report, static_mesh

STEEL = dict(textures='Metal', detail='Detail_Smooth', Whole=1.0, Tile=200.0, Slabs=0.0, Rust=1.0, Grain=0.7, GritTone=0.09, GritRough=0.10, ChipRough=0.34, ChipMetal=0.8, Cause=0.8)
STONE = dict(textures='Concrete', detail='Detail_Rough')
OLD = dict(STONE, Tint=(0.182, 0.138, 0.094), Dull=0.82, Broad=0.42, StainTone=0.32, StainRough=-0.24, StainFar=0.09, Calm=0.45, Chips=1.0, ChipColor=(0.27, 0.23, 0.18),
           Runs=1.0, RunTone=0.26, RunRough=-0.30, Dust=0.45, DustColor=(0.125, 0.100, 0.070))
RUST = dict(STEEL, Cause=0.45, Tint=(0.098, 0.076, 0.056), Dull=0.62, Metallic=0.40, StainColor=(0.122, 0.049, 0.019), StainFar=0.24, StainLeast=0.92, Chips=0.5, ChipColor=(0.21, 0.19, 0.17),
            Runs=0.9, RunTone=0.42, Dust=0.4, DustColor=(0.105, 0.078, 0.052))
LOOKS = {
    'M_Rim_Stone': OLD,
    'M_Rim_Tank': dict(OLD, Tint=(0.262, 0.200, 0.138), StainTone=0.42, Water=1.0),         # brighter: what stood below the water is less than half as bright
    'M_Rim_Iron': RUST,
    'M_Rim_Deck': dict(RUST, slats=True),
    'M_Rim_Patch': dict(RUST, textures='Plate', Tile=400.0, Slabs=2.0, Tint=(0.128, 0.104, 0.080), StainLeast=0.75, Chips=0.9),
    'M_Power_Stone': dict(STONE, Tint=(0.132, 0.150, 0.148), Broad=0.28, RunTone=0.45, ChipColor=(0.235, 0.25, 0.245), Dust=0.4, DustColor=(0.100, 0.108, 0.105)),
    'M_Power_Copper': dict(STEEL, Tint=(0.330, 0.142, 0.066), Dull=0.36, Metallic=0.85, StainColor=(0.078, 0.165, 0.132), StainFar=0.38, StainLeast=0.5, Chips=1.0, ChipColor=(0.52, 0.25, 0.12),
                           ChipMetal=1.0, Runs=0.5, Dust=0.25),
    'M_Power_Ceramic': dict(textures='Panel', detail='Detail_Smooth', Tint=(0.300, 0.255, 0.205), Dull=0.20, Tile=400.0, Slabs=0.0, Broad=0.12, StainTone=0.55, StainRough=0.15, StainFar=0.04, Calm=0.8,
                            Bump=0.3, Grain=0.1, GritTone=0.03, GritRough=0.02, Chips=0.4, ChipColor=(0.42, 0.41, 0.38), Runs=0.6, RunTone=0.45, Dust=0.3),
    'M_Crane_Wall': dict(textures='Plaster', detail='Detail_Rough', Tint=(0.238, 0.192, 0.116), Dull=0.62, Tile=400.0, Slabs=0.0, Broad=0.24, StainTone=0.45, StainRough=-0.10, StainFar=0.12, Calm=0.6,
                         Grain=0.5, Chips=1.0, ChipColor=(0.150, 0.150, 0.148), Runs=0.9, RunTone=0.34, RunRough=-0.18, Dust=0.4, DustColor=(0.110, 0.095, 0.070)),
    'M_Crane_Oil': dict(STONE, Tint=(0.118, 0.108, 0.094), Dull=0.74, Broad=0.40, StainTone=0.24, StainRough=-0.52, StainFloor=1.0, StainFar=0.22, Calm=0.12, FloorBump=0.55, Runs=0.8, RunTone=0.35,
                        Dust=0.18, DustColor=(0.075, 0.066, 0.055), Trod=1.0),
    'M_Crane_Red': dict(STEEL, textures='Paint', Tint=(0.300, 0.074, 0.034), Dull=0.44, Metallic=0.20, StainColor=(0.070, 0.036, 0.022), StainFar=0.14, StainLeast=0.5, Chips=0.9,
                        ChipColor=(0.21, 0.20, 0.19), Runs=0.7, RunTone=0.45, Dust=0.3, DustColor=(0.090, 0.066, 0.048)),
}
WITH_BLOCKS = ('M_Rim_Stone', 'M_Rim_Tank', 'M_Rim_Iron', 'M_Power_Stone', 'M_Power_Copper', 'M_Crane_Wall', 'M_Crane_Oil')

# The shader is the one of build_surfaces.py. Only the part of that file is run that explains how, not the one that builds
path = os.path.join(HERE, 'build_surfaces.py')
with open(path, encoding='utf-8') as f:
    source = f.read()
END = "\nattempt('textures', paint_all)"
if source.count(END) != 1:
    raise RuntimeError('build_surfaces.py builds from another line now, look for paint_all there')
surfaces = {'__name__': 'surfaces', '__file__': path}
exec(compile(source.split(END)[0], path, 'exec'), surfaces)

costs, problems = {}, surfaces['problems']
for name, look in LOOKS.items():
    costs[name] = surfaces['attempt'](name, surfaces['skin_material'], name, **look)
    if name in WITH_BLOCKS:
        costs[f'{name}_Block'] = surfaces['attempt'](f'{name}_Block', surfaces['skin_material'], f'{name}_Block', blocks=True, **look)
costs['M_Power_Glass'] = surfaces['attempt']('M_Power_Glass', material, 'M_Power_Glass', (0.010, 0.013, 0.016), 0.07) is not None
costs['M_Power_Arc'] = surfaces['attempt']('M_Power_Arc', material, 'M_Power_Arc', (0.0, 0.0, 0.0), 1.0, emissive=(0.9, 1.3, 5.0)) is not None        # like a glow in thin air: violet blue
problems += [f'shaft_look.py wants {name}, nobody builds it' for name in sorted(shaft_look.OURS - set(costs))]

# --- What carries a control ---------------------------------------------------------------------------------

PLATE = (40, 58, 124)                       # width, height, and how high its middle lies. The controls sit at 125 and are up to 38 high
meshes = {}


def plate(s):
    """The plate and the box behind it. The face is at x = 0."""
    wide, high, z = PLATE
    s.box(-1.5, 0, z, 3, wide, high, bevel=0.6, size=40)
    for y in (-1, 1):
        for q in (-1, 1):
            s.tube(0.4, y * (wide / 2 - 3.5), z + q * (high / 2 - 3.5), 1.5, 1.6, 6, pitch=90, size=3)
    s.box(-10.5, 0, z - 4, 15, 23, 32, bevel=1.0, size=20)


def post():
    """Two pipes from the floor, clamps, and the conduit between them that goes into the floor."""
    s = Shape()
    plate(s)
    for y in (-14, 14):
        s.tube(-7.5, y, 83, 3.6, 166, 10, size=12)
        s.tube(-7.5, y, 167, 4.4, 3, 10, size=8)
        s.box(-7.5, y, 1.2, 17, 17, 2.4, bevel=0.5, size=10)
        s.tube(-7.5, y, 5, 5.2, 7, 10, size=8)
    for z in (34, 88, 160):
        s.box(-7.5, 0, z, 9.5 if z != 160 else 5, 37 if z != 160 else 28, 5, bevel=0.7, size=9)
    s.path([(-10, 0, 106), (-10, 0, 40), (-11, 0, 22), (-15, 1, 10), (-20, 2, 2), (-22, 2, -8)], 2.4, 8, size=8)
    s.tube(-10, 0, 102, 3.6, 7, 8, size=8)
    return s, Shape().box(-9, 0, 83, 18, 40, 166)


def wall_post():
    """The plate on two arms. The conduit goes up."""
    s = Shape()
    plate(s)
    for z in (104, 146):
        s.box(-24, 0, z, 44, 6, 7, bevel=0.8, size=20)
        s.box(-39, 0, z, 3, 22, 16, bevel=0.5, size=12)
    s.tube(-8, 0, 175, 2.6, 78, 8, size=8).tube(-8, 0, 142, 3.8, 7, 8, size=8)
    return s, Shape().box(-20, 0, PLATE[2], 40, PLATE[0], PLATE[1])


def add(name, shape, mat, collision=None, **more):
    meshes[name] = static_mesh(name, shape, mat, collision, **more)


metal = existing('M_Metal')
shape, hull = post()
add('SM_Post_Pipes', shape, metal, hull, thin=3.0)
shape, hull = wall_post()
add('SM_Post_Wall', shape, metal, hull, thin=3.0)
add('SM_Conduit', Shape().tube(50, 0, 0, 2.6, 100, 8, pitch=90, size=8), metal)
add('SM_Conduit_Bend', Shape().path([(12 * math.sin(a), 0, 12 - 12 * math.cos(a)) for a in (math.pi / 2 * i / 5 for i in range(6))], 2.6, 8, size=8), metal)
add('SM_Conduit_Clip', Shape().box(0, 0, -5.6, 5, 15, 2.8, bevel=0.4, size=6).box(0, 0, -0.4, 4, 7.4, 7.4, bevel=0.8, size=6), metal)
RESULT = {'problems': problems, 'cost': costs, 'meshes': report(meshes)}
