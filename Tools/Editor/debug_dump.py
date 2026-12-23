"""Prints the instances of the actors whose label starts with -Dump=<text>, for looking into problems with L_Demo."""
import re
import unreal
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Stratum/Maps/L_Demo')
want = re.search(r'-Dump=(\S+)', unreal.SystemLibrary.get_command_line()).group(1)
RESULT = []
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if a.get_actor_label().startswith(want):
        t = a.get_actor_transform()
        RESULT.append(f'{a.get_actor_label()} at {t.translation.to_tuple()} scale {t.scale3d.to_tuple()}')
        if isinstance(a, unreal.StratumInstancedMesh):
            c = a.get_editor_property('instances')
            RESULT.append(f'visible {c.is_visible()} collision {c.get_collision_profile_name()}')
            for i in range(min(c.get_instance_count(), 40)):
                t = c.get_instance_transform(i, True)
                RESULT.append([round(v) for v in t.translation.to_tuple()] + [round(v, 2) for v in t.scale3d.to_tuple()])
