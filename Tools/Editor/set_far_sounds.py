"""Gives what moves far away in L_Strata the sounds of strata.FAR_SOUNDS, without building the places again. For tuning, and safe to run again:

    Tools/run_scripts.sh set_far_sounds

Prints for each how close the route comes to it, in m: that times three is a good radius.
"""
import importlib
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import strata
importlib.reload(strata)

way = []
for line in open(f'{HERE}/../strata_route.txt', encoding='utf-8'):
    words = line.split()
    if words and words[0] == 'walk':
        way.append(unreal.Vector(*(float(v) for v in words[1:4])))

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'/Game/Stratum/Maps/{strata.MAP}')
near, silent, changed = {}, {}, 0
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if not isinstance(a, unreal.StratumDrifter):
        continue
    label = a.get_actor_label()
    turn, travel, at = a.get_actor_rotation(), a.get_editor_property('travel'), a.get_actor_location()
    along = turn.transform_vector(travel) if hasattr(turn, 'transform_vector') else unreal.MathLibrary.greater_greater_vector_rotator(travel, turn)
    closest = round(min((at + along * (k / 4)).distance(q) for k in range(5) for q in way) / 100)
    if label not in strata.FAR_SOUNDS:
        if a.get_editor_property('loop_sound') in ('None', '') and closest > 30:
            silent[label] = closest
        continue
    near[label] = closest
    loop, volume, radius = strata.FAR_SOUNDS[label]
    values = dict(loop_sound=loop, loop_volume=float(volume), loop_radius=radius * 100.0)
    if any(str(a.get_editor_property(k)) != str(v) and not (isinstance(v, float) and abs(a.get_editor_property(k) - v) < 1e-3) for k, v in values.items()):
        a.modify(True)
        for k, v in values.items():
            a.set_editor_property(k, v)
        changed += 1
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.EditorAssetLibrary.save_directory('/Game/Stratum/Maps', only_if_is_dirty=True)
RESULT = {'problems': [f'{k}: not in the map' for k in strata.FAR_SOUNDS if k not in near], 'near': near, 'silent': silent, 'changed': changed}
