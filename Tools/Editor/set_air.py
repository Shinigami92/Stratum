"""Gives all moods of L_Strata the dust that strata.AIR has for them, without building the places again. For tuning, and safe to run again:

    Tools/run_scripts.sh set_air            writes only the moods whose dust has changed, and the one atmosphere

Which entry of strata.AIR a mood gets is read from its line in place_<name>.py: `like`, else the mood of the place. Single values (dust_amount=...) in that line win.
"""
import ast
import glob
import importlib
import os
import re
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import strata
importlib.reload(strata)

lib = unreal.EditorAssetLibrary
problems, wanted = [], {}


def is_mood(f):
    return isinstance(f, ast.Attribute) and f.attr == 'mood' and getattr(f.value, 'id', '') == 'p'


for path in sorted(glob.glob(f'{HERE}/place_*.py')):
    place = re.search(r'place_(\w+)\.py$', path.replace('\\', '/')).group(1)
    if place not in strata.PLACES:
        continue
    for call in ast.walk(ast.parse(open(path, encoding='utf-8').read())):
        if not isinstance(call, ast.Call):
            continue
        given = call.args
        if not is_mood(call.func):
            if not (len(given) > 1 and is_mood(given[0]) and isinstance(given[1], ast.Tuple)):
                continue
            given = [*given[1].elts, *given[2:]]            # fbox(p.mood, ('Foot',), ...) of place_descent.py
        like = next((k.value.value for k in call.keywords if k.arg == 'like'), given[7].value if len(given) > 7 else None) or strata.PLACES[place]['mood']
        own = {k.arg: ast.literal_eval(k.value) for k in call.keywords if k.arg and k.arg.startswith('dust_')}
        label = given[0]
        # A label that is put together or comes from a loop stands for all moods of the place that no other line names
        exact = f'Mood_{place}_{label.value}' if isinstance(label, ast.Constant) else (f'Mood_{place}_{label.values[0].value}*' if isinstance(label, ast.JoinedStr) else f'Mood_{place}_*')
        wanted[exact] = {**strata.AIR[like], **own}

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'/Game/Stratum/Maps/{strata.MAP}')
changed, moods, used = 0, 0, set()
mesh = lib.load_asset('/Game/Stratum/Greybox/SM_Air')
if not mesh:
    problems.append('SM_Air is missing, run build_effects.py')
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if isinstance(a, unreal.StratumAtmosphere):
        if a.get_editor_property('dust_mesh') != mesh:
            a.modify(True)
            a.set_editor_property('dust_mesh', mesh)
            changed += 1
        continue
    if not isinstance(a, unreal.StratumMood):
        continue
    moods += 1
    label = a.get_actor_label()
    found = label if label in wanted else next((k for k in sorted(wanted, key=len, reverse=True) if k.endswith('*') and label.startswith(k[:-1])), None)
    if not found:
        problems.append(f'{label}: no line for it')
        continue
    used.add(found)
    v = wanted[found]
    values = dict(dust_amount=float(v['dust_amount']), dust_size=float(v['dust_size']), dust_sway=float(v['dust_sway']),
                  dust_color=unreal.LinearColor(*v['dust_color'], 1), dust_drift=unreal.Vector(*(float(d) for d in v['dust_drift'])))

    def differs(name, value):
        now = a.get_editor_property(name)
        return abs(now - value) > 1e-4 if isinstance(value, float) else any(abs(p - q) > 1e-4 for p, q in zip(now.to_tuple(), value.to_tuple()))

    if any(differs(name, value) for name, value in values.items()):
        a.modify(True)
        for name, value in values.items():
            a.set_editor_property(name, value)
        changed += 1
problems += [f'{k}: not in the map' for k in wanted if k not in used]
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()          # with all actors that changed
lib.save_directory('/Game/Stratum/Maps', only_if_is_dirty=True)
RESULT = {'problems': problems, 'moods': moods, 'changed': changed, 'lines': len(wanted)}
