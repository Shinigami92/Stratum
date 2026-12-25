"""Does every far view of strata 3 to 6 show the same things in the same places? Changes nothing. About a minute: Tools/run_scripts.sh check_country
Takes what is really in the map, not what the scripts wanted: the towers of country.py have to stand in every view where they belong, nothing may stand there that no other view knows,
copies of the same mesh have to be in the same place, and in front of the great wall ends the world."""
import importlib
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import strata
import country
importlib.reload(strata)
importlib.reload(country)

NEAR = 1.0                                  # meters
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'/Game/Stratum/Maps/{strata.MAP}')

VIEWS = {'Far_Horizon': 'dawn', 'Far_Past': 'rise', 'Far_Ahead': 'chain'}
LOOKS = {'dawn': 'SM_Horizon_Far_', 'rise': 'SM_Rise_Far_', 'chain': 'SM_Chain_Far_', 'fans': 'SM_Fans_Far_'}
found = {}                                  # view -> mesh -> [(x, y, z) in meters, size]
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    tags = {str(t) for t in a.tags}
    view = next((v for t, v in VIEWS.items() if t in tags), None)
    if not view and 'P_fans' in tags and '/Far' in str(a.get_folder_path()):
        view = 'fans'
    if not view:
        continue
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        if not c.static_mesh:
            continue
        name, many = c.static_mesh.get_name(), isinstance(c, unreal.InstancedStaticMeshComponent)
        for i in range(c.get_instance_count() if many else 1):
            t = c.get_instance_transform(i, True) if many else c.get_world_transform()
            found.setdefault(view, {}).setdefault(name, []).append(((t.translation.x / 100, t.translation.y / 100, t.translation.z / 100), t.scale3d.x))

problems, counts = [], {v: sum(len(q) for q in m.values()) for v, m in found.items()}
BIG = ('Trunk', 'Mass', 'Roots', 'Frame', 'Bridge', 'Hoses')          # what one could recognize


def there(view, mesh, at, near=NEAR):
    return any(math.dist(at, p) < near for p, _ in found[view].get(mesh, ()))


far = [(r[0], tuple(r[1:4])) for r in country.load('dawn', 'far')]
roof = [(r[0], tuple(r[1:4])) for r in country.load('chain', 'roof')]
named = {n: [(r[0], tuple(r[1:4])) for r in country.shapes(n)[0]] for n in country.NAMES}
for view, names in (('dawn', ('gate', 'collar', 'lamps', 'lit', 'wall')), ('rise', ('gate', 'collar', 'lamps', 'lit'))):       # what has to be there
    for n in names:
        missing = [k for k, at in named[n] if at[0] < 10780 or view == 'dawn' if not there(view, LOOKS[view] + k, at)]
        if missing:
            problems.append(f'{view}: {len(missing)} of {len(named[n])} parts of `{n}` are missing or somewhere else')
known = far + [q for rows in named.values() for q in rows]
for view, more in (('dawn', []), ('rise', roof), ('fans', [])):                             # and nothing else
    strange = []
    for mesh, places in found[view].items():
        kind = mesh.removeprefix(LOOKS[view])
        if kind == mesh or not kind.startswith('Trunk'):
            continue
        strange += [(kind, tuple(round(v) for v in p)) for p, _ in places if not any(k == kind and math.dist(p, at) < NEAR for k, at in known + more)]
    if strange:
        problems.append(f'{view}: {len(strange)} towers that no other view has, for example {strange[:3]}')
for view in ('rise', 'fans'):                                                                # copies of the same mesh
    for mesh, places in found[view].items():
        if not mesh.startswith('SM_Dawn_') or mesh not in found['dawn']:
            continue
        for p, _ in places:
            if mesh.startswith('SM_Dawn_Shaft'):              # it is further away than anything can be drawn, only its direction counts
                continue
            if not there('dawn', mesh, p) and not any(math.dist(p[:2], [v / 100 for v in strata.to_map(o, x, y, 0)][:2]) < 5 for o, x, y in (('mist', 31800, 0), ('dawn', 7600, 200), ('blinds', 4600, 0))):
                problems.append(f'{view}: {mesh} at {tuple(round(v) for v in p)} stands somewhere else in the horizon')
eyes = {'rise': (10822.0, -645.0), 'fans': (9713.0, -50.0), 'dawn': (9905.0, -385.0)}
for view, eye in eyes.items():
    for p, _ in found[view].get('SM_Dawn_Shaft', ()):
        real, shown = country.bearing(eye, 'shaft')[0], math.degrees(math.atan2(p[1] - eye[1], p[0] - eye[0]))
        off = (shown - real + 180) % 360 - 180
        if abs(off) > 1.5:
            problems.append(f'{view}: the shaft is {off:.1f} degrees off')
for view in ('dawn', 'chain'):
    behind = [(m, tuple(round(v) for v in p)) for m, places in found[view].items() for p, _ in places if p[0] > country.WALL_X + 40 and p[1] > -5400 and 'Haze' not in m and m != 'Sphere']
    if behind:
        problems.append(f'{view}: {len(behind)} parts behind the great wall, for example {behind[:3]}')
RESULT = {'parts': counts, 'problems': problems}
