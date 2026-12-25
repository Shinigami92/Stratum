"""Do places of L_Strata stick into each other, although streaming never shows both? Changes nothing. About a minute: Tools/run_scripts.sh check_overlap
Takes every solid part of every place as a box and looks whether its middle lies more than 3 m inside the box of another place (`box` in strata.py)."""
import importlib
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import strata
importlib.reload(strata)

DEEP = 300.0
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'/Game/Stratum/Maps/{strata.MAP}')


def box(name):
    x0, x1, y0, y1, z0, z1 = (100 * v for v in strata.PLACES[name]['box'])
    corners = [strata.to_map(name, x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    return [(min(c[k] for c in corners) + DEEP, max(c[k] for c in corners) - DEEP) for k in range(3)]


boxes = {n: box(n) for n in strata.PLACES}
found, parts, no_place = {}, 0, 0
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    place = next((str(t)[2:] for t in a.tags if str(t).startswith('P_')), None)
    if place not in boxes:
        no_place += 1
        continue
    label = a.get_actor_label()
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        mesh = c.static_mesh
        if not mesh or any(n in mesh.get_name() + label for n in ('Haze', 'Steam', 'Dust', 'Drops', 'Backdrop')):
            continue
        b = mesh.get_bounding_box()
        middle = unreal.Vector((b.min.x + b.max.x) / 2, (b.min.y + b.max.y) / 2, (b.min.z + b.max.z) / 2)
        many = isinstance(c, unreal.InstancedStaticMeshComponent)
        for i in range(c.get_instance_count() if many else 1):
            t = c.get_instance_transform(i, True) if many else c.get_world_transform()
            v = t.transform_location(middle)
            parts += 1
            for other, limits in boxes.items():
                if other != place and strata.PLACES[other]['at'] != strata.PLACES[place]['at'] and all(l < q < h for q, (l, h) in zip((v.x, v.y, v.z), limits)):
                    row = found.setdefault(f'{place} in {other}', {})
                    row.setdefault(f'{label} {mesh.get_name()}', []).append([round(v.x / 100, 1), round(v.y / 100, 1), round(v.z / 100, 1)])
RESULT = {'parts': parts, 'actors of no place': no_place, 'pairs': {k: sum(len(v) for v in r.values()) for k, r in found.items()},
          'parts inside another place': {k: {n: (len(v), v[0]) for n, v in sorted(r.items(), key=lambda e: -len(e[1]))[:12]} for k, r in found.items()}}
