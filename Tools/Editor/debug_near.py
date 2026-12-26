"""What lies near a point of a map? Prints every actor and every instance within -Radius=<cm> of -Near=<x,y,z>, closest first. -Only=<part of the name of a mesh>. -DebugMap=<name>, L_Strata without it."""
import re
import unreal

line = unreal.SystemLibrary.get_command_line()


def given(name, other):
    found = re.search(rf'-{name}=(\S+)', line)
    return found.group(1) if found else other


unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f"/Game/Stratum/Maps/{given('DebugMap', 'L_Strata')}")
at, radius = unreal.Vector(*(float(v) for v in given('Near', '0,0,0').split(','))), float(given('Radius', '100'))
found, only = [], given("Only", "")
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if isinstance(a, unreal.StratumInstancedMesh):
        c = a.get_editor_property('instances')
        for i in range(c.get_instance_count()):
            t = c.get_instance_transform(i, True)
            far = t.translation.distance(at)
            if far < radius:
                found.append((far, a.get_actor_label(), c.static_mesh.get_name(), t))
    else:
        far = a.get_actor_location().distance(at)
        if far < radius:
            found.append((far, a.get_actor_label(), type(a).__name__, a.get_actor_transform()))
RESULT = [f"{far:.0f} cm {label} {kind} at {[round(v, 1) for v in t.translation.to_tuple()]} scale {[round(v, 2) for v in t.scale3d.to_tuple()]}" for far, label, kind, t in sorted(found, key=lambda f: f[0]) if only in kind][:40]
