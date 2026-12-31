"""Last step of L_Strata: connects the places that are there with each other. Runs in about half a minute, always after a place was built.

- Everything written as L('label') in any place, also when the other place was built later
- Which place is loaded where: strata.needed_in()
- What a sphere takes for granted when the game starts at it (-StratumStart): every control used before it on the route, and the lamps along the way (StratumTrail) that came on
- The end card at the last finished stage
"""
import glob
import importlib
import json
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import place_lib
importlib.reload(place_lib)
import strata
importlib.reload(strata)
import strata_route
importlib.reload(strata_route)
import surface_lib
importlib.reload(surface_lib)

problems = []
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
levels.load_level(f'/Game/Stratum/Maps/{strata.MAP}')
subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = {}
for a in subsystem.get_all_level_actors():
    name = a.get_actor_label()
    if name in actors and a.get_class().get_name().startswith('Stratum') and a.get_class().get_name() != 'StratumInstancedMesh':
        problems.append(f'{name} is there twice')
    actors[name] = a

data = {}
for path in glob.glob(f'{place_lib.LINKS}/*.json'):
    name = os.path.basename(path)[:-5]
    if name in strata.PLACES and f'Area_{name}' in actors:
        with open(path, encoding='utf-8') as f:
            data[name] = json.load(f)

missing = {}
for name, d in data.items():
    links = [link for link in d['links'] if link[0] != f'Area_{name}']
    for label in place_lib.connect(actors, links, problems):
        missing.setdefault(label, []).append(name)

for name in data:
    zones = [place_lib.L(zone) for other in data for zone in data[other]['zones'] if name in strata.needed_in(other) and name not in data[other].get('without', {}).get(zone, ())]
    place_lib.connect(actors, [[f'Area_{name}', 'zones', place_lib.encode(zones)]], problems)

done = [n for n in strata.ORDER if n in data]
route = strata_route.write(done, problems)
used = [label for label in ('Cell_Dark', 'Shaft_Dark') if label in actors]           # in the order of use, twice when used twice. These two happen by themselves at the beginning
trail = strata_route.Trail(a for a in actors.values() if isinstance(a, unreal.StratumTrail))
for line in route:
    word, *rest = line.split()
    trail.follow(word, rest)
    if word in ('use', 'crank') and rest and isinstance(actors.get(rest[0]), (unreal.StratumControl, unreal.StratumLampPickup)):
        used.append(rest[0])
    elif word == 'expect' and rest and rest[0] in actors:
        sphere = actors[rest[0]]
        sphere.modify(True)
        sphere.set_editor_property('before', [unreal.Name(label) for label in used])
        sphere.set_editor_property('trail_before', [unreal.Name(name) for name in trail.on])
        used.append(rest[0])
if trail.left:
    unreal.log(f'Lamps along the way that the route does not pass: {", ".join(sorted(trail.left))}')

ends = {}
for label, a in actors.items():
    if isinstance(a, unreal.StratumEnding):
        ends[label] = label == f'Ending_{strata.FINISHED}'
        a.modify(True)
        a.set_editor_property('enabled', ends[label])
if not any(ends.values()):
    problems.append(f'Ending_{strata.FINISHED} is missing, so nothing ends the way')

skins = surface_lib.skin_map(problems, water={n: v['water'] for n, v in strata.PLACES.items() if 'water' in v})
if not unreal.StratumEditorTools.build_reflections():
    problems.append('reflections could not be built')
# The halls with light that bounces, collected by Tools/bake_bounce.sh
found = unreal.EditorAssetLibrary.list_assets('/Game/Stratum/Bounce') if unreal.EditorAssetLibrary.does_directory_exist('/Game/Stratum/Bounce') else []
volumes = {v.get_name()[len('DA_Bounce_'):]: v for v in map(unreal.EditorAssetLibrary.load_asset, sorted(found)) if isinstance(v, unreal.StratumBounceVolume)} if strata.MAP == 'L_Strata' else {}
halls = []
for name, volume in volumes.items():
    if name.endswith('_After'):         # belongs to the one before it. The place has a fader called Bounce_<hall>, which goes from one to the other
        continue
    hall = unreal.StratumBounceHall()
    hall.set_editor_property('volume', volume)
    after, change = volumes.get(f'{name}_After'), actors.get(f'Bounce_{name}')
    if after and change:
        if any(after.get_editor_property(key) != volume.get_editor_property(key) for key in ('min', 'step', 'size')):
            problems.append(f'DA_Bounce_{name} and DA_Bounce_{name}_After have different points')
            continue
        hall.set_editor_property('after', after)
        hall.set_editor_property('change', change)
    elif after or change:
        problems.append(f'The hall {name} needs both, DA_Bounce_{name}_After and the fader Bounce_{name}')
    halls.append(hall)
actors['Atmosphere'].set_editor_property('bounces', halls)

levels.save_current_level()
unreal.EditorAssetLibrary.save_directory('/Game/Stratum/Maps', only_if_is_dirty=True)
RESULT = {'problems': problems, 'places': done, 'labels not there yet': missing, 'spheres': [k for k, a in actors.items() if isinstance(a, unreal.StratumLightSphere)],
          'meters': strata_route.meters(route), 'lamps along the way': len(trail.on), 'of them not passed': sorted(trail.left), 'skins': skins, 'loaded_together': {n: strata.needed_in(n) for n in done}}
