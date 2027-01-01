"""Checks that Tools/build_kits.sh would work in an empty project: runs all of its kits in their order, without the engine, in about 20 seconds.

    python Tools/kit_order.py            what is wrong, exit code 1 if there is anything
    python Tools/kit_order.py needs      also which kits every kit needs, and for what

A stand-in for the `unreal` module knows only which assets are there: none at first, then those that the kits have made so far. So it finds a kit that comes too
early, one that is not in the list, a mesh in a place that nobody makes, and plain mistakes like a missing import. It knows nothing about shaders, properties
of the engine and what a mesh looks like. Nothing is written.
"""
import ast
import builtins
import importlib
import pathlib
import re
import sys
import traceback
import types

TOOLS = pathlib.Path(__file__).resolve().parent
EDITOR = TOOLS / 'Editor'
# Kits that L_Strata does not need
OTHERS = {'build_kit_ferry': 'only L_World', 'build_glow': 'part of build_kit and build_kit_demo', 'build_haze': 'part of build_kit',
          'build_wall_lights': 'part of build_kit_shaft2 and build_kit_ring'}
# Functions that only work out triangles, for minutes
SLOW = {'build_kit_giant': ('planet', 'scenery'), 'build_kit_planet': ('planet_mesh', 'parts')}
# Functions that need files or meshes that are really there, and what is done instead
INSTEAD = {('build_kit_planet', 'field_texture'): 'return unreal.A()', ('build_kit_outlines', 'outline'): 'return existing(name)'}

made, asked, kit = {}, {}, ''       # asset: kit that made it. {kit: {asset: was it there?}}


# --- The engine that is not there ------------------------------------------------------------------

class Any:
    """Everything of the engine: can be called, has every attribute, counts as the number 1."""
    def __init__(self, *_, name='', **__): self.asset = name
    def __call__(self, *_, **__): return Any()
    def __iter__(self): return iter(())
    def __getitem__(self, _): return Any()
    def __float__(self): return 1.0
    def __index__(self): return 1
    def __lt__(self, _): return False
    def number(self, *_): return 1.0
    def get_name(self): return self.asset
    def get_vector_parameter_names(self): return ['LampPosition', 'LampDirection']      # of MPC_Stratum
    def __getattr__(self, name):
        if name.startswith('__'):
            raise AttributeError(name)
        return Any()
    __gt__ = __le__ = __ge__ = __lt__
    __add__ = __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = __truediv__ = __rtruediv__ = __neg__ = number


class AnyClass(type):
    __getattr__ = Any.__getattr__


class Engine(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith('__'):
            raise AttributeError(name)
        setattr(self, name, AnyClass(name, (Any,), {}))
        return getattr(self, name)


def make(name, *_, **__):
    name = name.split('/')[-1]
    if not name.startswith('M_Temp_'):
        made.setdefault(name, kit)
    return Any(name=name)


def there(path):
    name = path.split('/')[-1]
    if path.startswith('/Engine/'):
        return True
    asked.setdefault(kit, {}).setdefault(name, name in made)
    return name in made


class Library(Any):
    def does_asset_exist(self, path): return there(path)
    def load_asset(self, path): return Any(name=path.split('/')[-1]) if there(path) else None
    def rename_asset(self, _, path): return make(path)


class Quiet(Any):
    """An empty command line, and paths that lead nowhere."""
    def __getattr__(self, name): return lambda *_: ''


def static_mesh(name, shape, mat, *_, **__):
    return make(name)


def read_only(file, mode='r', *more, real=open, **others):
    if set(mode) & set('wax+'):
        raise RuntimeError(f'would write {file}')
    return real(file, mode, *more, **others)


def start():
    unreal = sys.modules['unreal'] = Engine('unreal')
    unreal.EditorAssetLibrary = Library()
    unreal.SystemLibrary = unreal.Paths = Quiet()
    unreal.log = unreal.log_warning = unreal.log_error = lambda *_: None
    tools = Any()
    tools.create_asset = make
    unreal.AssetToolsHelpers = types.SimpleNamespace(get_asset_tools=lambda: tools)
    builtins.open = read_only
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(EDITOR))
    importlib.reload = lambda module: module        # would bring back the real static_mesh()
    import kit_lib
    kit_lib.static_mesh = static_mesh
    kit_lib.report = lambda meshes: dict.fromkeys(meshes)


def run(name):
    """Like run.py. Returns the problems the kit itself reports, or raises what it raises."""
    global kit
    kit = name
    for module in [m for m in sys.modules if m.startswith('build_')]:
        del sys.modules[module]
    path = EDITOR / f'{name}.py'
    tree = ast.parse(path.read_text(encoding='utf-8'))
    for part in tree.body:
        if getattr(part, 'name', None) in SLOW.get(name, ()):
            part.body = ast.parse('def f(): return unreal.A(), unreal.B()').body[0].body
        if (name, getattr(part, 'name', None)) in INSTEAD:
            part.body = ast.parse(f'def f(): {INSTEAD[name, part.name]}').body[0].body
    names = {'__name__': '<run_path>', '__file__': str(path)}
    exec(compile(tree, str(path), 'exec'), names)       # only ever our own scripts
    result = names['RESULT']
    return result.get('problems', []) if isinstance(result, dict) else []


# --- The checks ------------------------------------------------------------------------------------

def names_in_places():
    """{asset: script} for every whole name of a mesh or material that is written in a script of a place. Names put together from parts are not found."""
    found = {}
    for path in [*sorted(EDITOR.glob('place_*.py')), *(EDITOR / f'{n}.py' for n in ('map_lib', 'round_place', 'surface_lib', 'shaft_look', 'works_look'))]:
        for part in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(part, ast.Constant) and isinstance(part.value, str) and re.fullmatch(r'(SM|M)_\w*[^\W_]', part.value):
                found.setdefault(part.value, path.stem)
    return found


def main():
    # build_sounds.py needs files and no assets, so its place does not matter
    kits = re.findall(r'\bbuild_(?!sounds)\w+', ' '.join(re.findall(r'^\t(build_[\w+]+)$', (TOOLS / 'build_kits.sh').read_text(encoding='utf-8'), re.M)))
    start()
    wrong, notes, failed = [], [], {}
    for name in kits:
        try:
            notes += [f'{name}: {text}' for text in run(name)]
        except Exception:
            failed[name] = ''
    first = {name: dict(rows) for name, rows in asked.items()}
    while failed:                       # those that came too early get another turn, so that everything that can be made is there
        before = len(failed)
        for name in list(failed):
            try:
                run(name)
                del failed[name]
            except Exception:
                failed[name] = traceback.format_exc().strip().splitlines()[-1]
        if len(failed) == before:
            break
    for name, error in failed.items():
        wrong.append(f'{name} fails even when everything is there: {error}')
    for name in kits:
        late = {}
        for asset, was_there in first.get(name, {}).items():
            if not was_there and made.get(asset, name) != name:
                late.setdefault(made[asset], []).append(asset)
        wrong += [f'{name} comes before {other}, which makes {", ".join(assets)}' for other, assets in late.items()]
    listed = {*kits, *OTHERS}
    wrong += [f'{p.stem} is not in build_kits.sh' for p in sorted(EDITOR.glob('build_kit*.py')) if p.stem not in listed]
    wrong += [f'{script} wants {asset}, no kit makes it' for asset, script in names_in_places().items()
              if asset not in made and not any(name.startswith(f'{asset}_') for name in made)]

    if 'needs' in sys.argv:
        for name in kits:
            needs = {}
            for asset in asked.get(name, ()):
                if made.get(asset, name) != name:
                    needs.setdefault(made[asset], []).append(asset)
            print(name, *(f'\n    {other}: {", ".join(assets)}' for other, assets in needs.items()), sep='')
    print(*(f'note: {text}' for text in notes), *wrong, f'{len(kits)} kits, {len(made)} assets, {len(wrong)} mistakes', sep='\n')
    sys.exit(bool(wrong))


if __name__ == '__main__':
    main()
