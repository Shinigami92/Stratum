"""Only the light of the large lamps in the shaft on the walls behind them (kit_lib.wall_light_material), for tuning it without building whole kits.

    Tools/run_scripts.sh build_wall_lights
"""
import ast
import importlib
import os
import sys

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)

FOLDER = os.path.dirname(os.path.abspath(__file__))


def constant(script, name):
    """A constant of a kit script, without running it."""
    for line in open(f'{FOLDER}/{script}.py', encoding='utf-8'):
        if line.startswith(f'{name} = '):
            return ast.literal_eval(line.split('=', 1)[1].split('#')[0].strip())
    raise RuntimeError(f'{script}.py has no {name}')


colors = {'M_Shaft_Glow': constant('build_kit_shaft2', 'GLOW'), **{f'M_Ring_Glow_{k}': v for k, v in constant('build_kit_ring', 'GLOWS').items()}}
RESULT = {name: bool(kit_lib.wall_light_material(name, color)) for name, color in colors.items()}
