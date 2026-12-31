"""The far megastructure of build_kit_far.py once more, for the places of L_Strata: the same shapes and the same shader, but with the light where it is needed.
Safe to run again. Needs nothing but kit_lib.py, build_kit_far.py (only read, it builds nothing here), far_shapes.py and the line of the place in strata.py.

What it makes for every row of LOOKS below, here for 'Deep':
    M_Deep_Far                                                              the material: unlit, black, with one soft light above and one below
    SM_Deep_Far_Trunk_A, _B, _C     towers, 400 m per segment               SM_Deep_Far_Ceiling_A, _B     pieces of a layer, 1.2 km, ragged side down
    SM_Deep_Far_Mass_A, _B          what grew on them                       SM_Deep_Far_Ground_A, _B      the same for below, placed with roll 180
    SM_Deep_Far_Hanging, _Roots     hangs from a layer                      SM_Deep_Far_Bridge, _Hoses    1000 m along +X
    SM_Deep_Far_Frame, _Block       a gate of 220 m, a plain 1 m cube       SM_Deep_Far_Brick, _Climber, _Arm     block, machine and crane arm of AStratumBuilder

For the other far views (packages P4 `fans`, `drain` and P5 `dawn` in docs/spoilers/WORLD_LOOPS.md):
- The light belongs to fixed points in the map. Within about 1 km of `deep` SM_Deep_Far_* can be used as they are, further away they are black.
- So add a row to LOOKS, for example 'Fans', and run this script again. It gives M_Fans_Far and SM_Fans_Far_*. `meshes` limits it to what is needed.
- Keep the middle of the upper light BEHIND the things, as seen by the player. Then the sides turned to him stay dark, and everything stands as a shape in front of the mist.
- `fine` takes the detailed shapes of far_shapes.py instead of the plain ones: lattices, torn edges, cranes. About twice the triangles, so measure before turning it on for a look.
- All shapes come from the mist and the haze behind, not from this light: see the mood `deep` in strata.py and the hazes at the end of place_deep.py.
"""
import ast
import importlib
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import kit_lib
importlib.reload(kit_lib)       # an open editor would keep the old version
import far_shapes
importlib.reload(far_shapes)
import far_gothic
importlib.reload(far_gothic)
import far_city
importlib.reload(far_city)
import strata
importlib.reload(strata)
from kit_lib import report, static_mesh


def at(place, x, y, z):
    """A point in meters, in the coordinates of a place, as cm in the map."""
    return strata.to_map(place, 100 * x, 100 * y, 100 * z)


# `above`: the light that falls through the upper layer, `below`: the glow under the lower one. Middle, distance in cm at which a third is left, linear color.
# `more`: shapes that only this look has, or has instead of the ones with the same name. `bay`: what one window of a facade gets, width and height in m. `line`: color of lines of light.
# `into`: the soft ceiling that its towers grow out of, middle and color, see INTO in build_kit_far.py. `fill`: weak light on the sides turned to the player and where it comes from, a direction in the map of length 1. Only with `fine`.
# The colors are those of the old map. `deep` is half as large as that one, so its light reaches half as far.
LOOKS = {
    'Deep': dict(fine=True, more=far_gothic.SHAPES, above=(at('deep', 1450, 200, 720), 82000, (0.115, 0.16, 0.21)), below=(at('deep', 1150, 20, -720), 45000, (0.075, 0.105, 0.135)),
                 fill=((0.017, 0.022, 0.030), (0.42, -0.74, 0.52))),
    # For two views that are 700 m apart: the upper light stands behind the wall that grows (V5, `fans`), the lower one below the crack in the pipe (V4, `drain`)
    'Fans': dict(fine=True, more=far_gothic.SHAPES, above=(at('fans', 260, -1750, 480), 90000, (0.075, 0.170, 0.165)), below=(at('drain', 87, 0, -640), 26000, (0.045, 0.120, 0.090))),
    # Over the sea of mist above stage 5 (V7, `rise`): a cool light far behind everything, and from below, right under the window, the gold that falls in through the open blinds
    'Rise': dict(fine=True, banks=(at('rise', 0, 0, 0)[:2], 90000, 260000, ((17000, 6000, 0.50, (0.100, 0.076, 0.082)), (47000, 10000, 0.60, (0.084, 0.067, 0.080)), (98000, 12000, 0.26, (0.056, 0.047, 0.062)))), more={**far_gothic.SHAPES, **far_city.SHAPES}, bay=(5.6, 4.6), line=(0.40, 0.42, 0.62), above=(at('rise', -5200, 300, 900), 300000, (0.120, 0.105, 0.135)), below=(at('rise', -160, 30, -160), 42000, (0.300, 0.165, 0.055))),
    # The horizon of stage 5 (V6, `dawn` to `chain`): morning light behind the farthest towers, as seen from all four places, and the pale sea of mist below them.
    # Not 'Dawn': M_Dawn_Far already is the material of build_kit_dawn.py
    'Horizon': dict(fine=True, more=far_city.SHAPES, into=(at('dawn', 250, 100, 35 + 1360), (0.0145, 0.0180, 0.0220)), fill=((0.082, 0.079, 0.073), (0.10, -0.90, 0.42)), bay=(5.6, 4.6), line=(0.55, 0.80, 1.05), above=(at('dawn', 900, -11500, 900), 900000, (0.240, 0.210, 0.172)), below=(at('dawn', 1500, -2300, -500), 170000, (0.050, 0.060, 0.070)),
                    meshes=('Trunk_A', 'Trunk_B', 'Trunk_C', 'Mass_A', 'Mass_B', 'Hanging', 'Roots', 'Ceiling_A', 'Ceiling_B', 'Bridge', 'Hoses', 'Frame', 'Block', 'Brick', 'Climber', 'Arm')),
    # What the cable cars of `chain` go towards (4b in place_chain.py). Its light comes from below: something burns in the mouth under the second ride, and what stands around it is black
    # down to where it gets a dirty yellow edge. Above there is only a little cold light, from a hole in the layer 2 km ahead and to the left
    'Chain': dict(fine=True, more=far_gothic.SHAPES, above=(at('chain', 2350, -760, 820), 175000, (0.060, 0.066, 0.072)), below=(at('chain', 420, 0, -420), 52000, (0.150, 0.118, 0.036)),
                  meshes=('Trunk_A', 'Trunk_B', 'Trunk_C', 'Mass_A', 'Mass_B', 'Hanging', 'Roots', 'Ceiling_A', 'Ceiling_B', 'Bridge', 'Hoses', 'Frame', 'Block', 'Brick', 'Climber', 'Arm')),
}


def far_kit():
    """Everything that build_kit_far.py defines, and its list of (name, shape), without building anything.
    exec and eval as in build_glow.py: they only ever run our own script beside this one, never anything from outside."""
    path = f'{HERE}/build_kit_far.py'
    names = {'__name__': 'far_kit', '__file__': path}
    with open(path, encoding='utf-8') as f:
        tree = ast.parse(f.read())
    for part in tree.body:
        if isinstance(part, ast.For):           # the loop that builds them
            return names, eval(compile(ast.Expression(part.iter), path, 'eval'), names)
        if isinstance(part, ast.Assign) and getattr(part.targets[0], 'id', None) in ('far', 'meshes'):
            continue                            # would write M_Far again
        exec(compile(ast.Module([part], []), path, 'exec'), names)
    raise RuntimeError('build_kit_far.py has no loop over its meshes any more')


far, shapes = far_kit()
meshes = {}
# All of them take 25 minutes. A mesh that is newer than the scripts of its shape stays as it is, only the materials are made every time.
# After a change of LOOKS that changes meshes, or of kit_lib.py: ALL = True for one run
ALL = False
HERE = os.path.dirname(os.path.abspath(__file__))
CHANGED = max(os.path.getmtime(os.path.join(HERE, f'{name}.py')) for name in ('far_shapes', 'far_gothic', 'far_city'))


def built(name):
    path = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), 'Stratum', 'Greybox', f'{name}.uasset')
    return not ALL and os.path.exists(path) and os.path.getmtime(path) > CHANGED


for look, row in LOOKS.items():
    for name, (middle, reach, color) in (('HOLE', row['above']), ('DEEP', row['below'])):
        far.update({f'FAR_{name}': middle, f'FAR_{name}_REACH': reach, f'FAR_{name}_COLOR': color})
    far['FAR_COURSES'] = look != 'Deep'          # that one has beams and lattices enough
    far['FAR_FINE'] = bool(row.get('fine'))
    far['FAR_FILL'], far['FAR_FILL_FROM'] = row.get('fill', ((0.0, 0.0, 0.0), (0.0, 0.0, 1.0)))
    far['FAR_BAY'], far['FAR_LINE'] = row.get('bay', (6.4, 8.6)), row.get('line', (1.3, 1.9, 2.5))
    far['FAR_INTO'], far['FAR_BANKS'] = row.get('into'), row.get('banks')
    material = far['far_material'](f'M_{look}_Far')
    for name, shape in shapes:
        short = name.removeprefix('SM_Far_')
        if short in row.get('meshes', (short,)) and short not in row.get('more', {}):
            copy = f'SM_{look}_Far_{short}'
            if built(copy):
                continue
            meshes[copy] = static_mesh(copy, (far_shapes.fine(short) or far_shapes.plain(shape)) if row.get('fine') else shape, material, lods=False)
    for short, (build, *values) in row.get('more', {}).items():
        if not built(f'SM_{look}_Far_{short}'):
            meshes[f'SM_{look}_Far_{short}'] = static_mesh(f'SM_{look}_Far_{short}', build(*values), material)

RESULT = report(meshes)
