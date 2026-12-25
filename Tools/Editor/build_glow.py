"""Only the two materials that glow: handles and buttons (M_Control), and the light spheres (M_Sphere). For tuning them without building whole kits.
They come from the same functions as in build_kit.py and build_kit_demo.py."""
import ast
import importlib
import os

import unreal

import kit_lib
importlib.reload(kit_lib)

HERE = os.path.dirname(os.path.abspath(__file__))


def piece(script, wanted, names):
    """Runs only the wanted statement of a kit script, a function or an assignment."""
    tree = ast.parse(open(os.path.join(HERE, script), encoding='utf-8').read())
    for part in tree.body:
        if getattr(part, 'name', None) == wanted or (isinstance(part, ast.Assign) and part.targets[0].__dict__.get('id') == wanted):
            exec(compile(ast.Module([part], []), script, 'exec'), names)
            return names[wanted]
    raise KeyError(wanted)


names = {**vars(kit_lib), 'unreal': unreal, 'mel': unreal.MaterialEditingLibrary, 'lib': unreal.EditorAssetLibrary}
piece('build_kit.py', 'control', names)
piece('build_kit_demo.py', 'sphere_material', names)('M_Sphere')
RESULT = {'problems': []}
