"""What the lamps of L_Strata may cost in every view of the benchmark: Tools/run_scripts.sh lights_in_view   -> Saved/Build_lights_in_view.txt

For each view: lights with shadows whose reach is in the picture (0.4 to 0.75 ms each in stereo, also behind walls), how many lights in all,
and how often they cover the picture together (`cover`: 3 means that every pixel lies in the reach of three lights on average). Nothing is hidden by walls here, as on the GPU.
"""
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import strata

HALF = math.radians(50)         # of the picture of one eye, up and to the side

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'/Game/Stratum/Maps/{strata.MAP}')
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()

lights = []
for a in actors:
    for c in a.get_components_by_class(unreal.LocalLightComponent):
        at, reach = c.get_world_location(), c.get_editor_property('attenuation_radius')
        center, size = (at.x, at.y, at.z), reach
        if isinstance(c, unreal.SpotLightComponent):            # the smallest ball around a narrow cone
            half = math.radians(min(c.get_editor_property('outer_cone_angle'), 89))
            if half < math.radians(45):
                way, size = c.get_forward_vector(), reach / (2 * math.cos(half))
                center = (at.x + way.x * size, at.y + way.y * size, at.z + way.z * size)
        lights.append((a.get_actor_label(), center, size, c.get_editor_property('cast_shadows') and c.get_editor_property('cast_dynamic_shadows'), str(a.tags[0]) if a.tags else ''))

views = {}
for a in actors:
    if len(a.tags) < 2 or str(a.tags[0]) != 'Bench':
        continue
    eye, turn = a.get_actor_location(), a.get_actor_rotation()
    ahead, right, up = turn.get_forward_vector(), turn.get_right_vector(), turn.get_up_vector()
    shadows, cover, seen = [], 0.0, []
    for label, center, size, shadow, tag in lights:
        d = (center[0] - eye.x, center[1] - eye.y, center[2] - eye.z)
        x, y, z = (d[0] * v.x + d[1] * v.y + d[2] * v.z for v in (ahead, right, up))
        if math.dist(d, (0, 0, 0)) < size:
            part = 1.0
        elif x < -size or any(abs(v) * math.cos(HALF) - x * math.sin(HALF) > size for v in (y, z)):
            continue
        else:
            edge = size / math.sqrt(max(x * x + y * y + z * z - size * size, 1.0)) / math.tan(HALF)
            part = min(1.0, math.pi / 4 * edge * edge)
        cover += part
        seen.append((round(part, 2), label))
        if shadow:
            shadows.append(label)
    views[str(a.tags[1])] = {'shadows': shadows, 'lights': len(seen), 'cover': round(cover, 1), 'most': [n for _, n in sorted(seen, reverse=True)[:6]]}
RESULT = {k: views[k] for k in sorted(views)}
