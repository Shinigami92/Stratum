"""Builds the materials of `weights` and `board` in /Game/Stratum/Greybox. Which mesh gets which one is in works_look.py. Safe to run again.
Needs the textures of build_surfaces.py, so run that one first. Nothing of the stratum is changed.

  M_Works_Steel, _Block     bare steel plates with rivets: pale grey, worn to shiny edges, dirt instead of rust
  M_Works_Iron, M_Works_Deck        masts, beams and rails in the same grey, darker, and gratings
  M_Works_Load, _Block      red lead, and what is left of it: the loads of `weights`, and whatever else its lever moves
  M_Works_Green, _Block     large smooth sheets in a dull green-grey: `board`
  M_Works_Light             strips of light in `board` that have hardly any power left, dull green
"""
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import works_look
from kit_lib import material

DIRT, GREY_DUST = (0.066, 0.060, 0.056), (0.150, 0.155, 0.160)
IRON = dict(Tint=(0.118, 0.121, 0.127), Dull=0.48, Metallic=0.40, StainColor=DIRT, StainFar=0.05, StainLeast=0.5, Whole=1.0, Chips=0.9, ChipColor=(0.30, 0.305, 0.31),
            Runs=0.6, RunTone=0.55, Dust=0.35, DustColor=GREY_DUST)
LOOKS = {
    'M_Works_Steel': dict(textures='Plate', detail='Detail_Smooth', Tint=(0.200, 0.204, 0.210), Dull=0.50, Metallic=0.35, Tile=400.0, Slabs=2.0, StainColor=DIRT, StainFar=0.06, StainLeast=0.42,
                          Whole=1.0, Chips=0.9, ChipColor=(0.36, 0.365, 0.37), Runs=0.8, RunTone=0.50, Dust=0.4, DustColor=GREY_DUST),
    'M_Works_Iron': dict(textures='Metal', detail='Detail_Smooth', **IRON),
    'M_Works_Deck': dict(textures='Metal', detail='Detail_Smooth', slats=True, **IRON),
    'M_Works_Load': dict(textures='Plate', detail='Detail_Smooth', Tint=(0.300, 0.072, 0.034), Dull=0.56, Metallic=0.10, Tile=400.0, Slabs=2.0, StainColor=(0.105, 0.046, 0.026), StainFar=0.07,
                         StainLeast=0.45, Chips=1.0, ChipColor=(0.26, 0.255, 0.25), ChipRough=0.38, ChipMetal=0.7, Runs=0.7, RunTone=0.55, Dust=0.3, DustColor=GREY_DUST),
    'M_Works_Green': dict(textures='Panel', detail='Detail_Smooth', Tint=(0.128, 0.147, 0.133), Dull=0.44, Metallic=0.10, Tile=400.0, Slabs=2.0, StainColor=(0.060, 0.066, 0.054), StainFar=0.10,
                          StainLeast=0.45, Chips=0.8, ChipColor=(0.20, 0.205, 0.20), Runs=0.8, RunTone=0.45, Dust=0.35, DustColor=(0.120, 0.130, 0.118)),
}
WITH_BLOCKS = ('M_Works_Steel', 'M_Works_Load', 'M_Works_Green')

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
    look = {'Rust': 1.0, 'Grain': 0.7, 'GritTone': 0.09, 'GritRough': 0.10, 'ChipRough': 0.34, 'ChipMetal': 0.8, 'Tile': 200.0, 'Slabs': 0.0, 'Cause': 0.8, **look}
    costs[name] = surfaces['attempt'](name, surfaces['skin_material'], name, **look)
    if name in WITH_BLOCKS:
        costs[f'{name}_Block'] = surfaces['attempt'](f'{name}_Block', surfaces['skin_material'], f'{name}_Block', blocks=True, **look)
costs['M_Works_Light'] = surfaces['attempt']('M_Works_Light', material, 'M_Works_Light', (0.0, 0.0, 0.0), 1.0, emissive=(1.25, 1.95, 1.45)) is not None
problems += [f'works_look.py wants {name}, nobody builds it' for name in sorted(works_look.OURS - set(costs))]
RESULT = {'problems': problems, 'cost': costs}
