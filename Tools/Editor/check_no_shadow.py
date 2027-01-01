"""Lists every mesh of L_Strata that throws no shadow: Saved/no_shadow.txt (place, label, mesh, class, collision, mobility, size in cm). About a minute.

What is in the level already is used again when a place is built, and keeps every property that its script does not write. So look here after a change to cast_shadow.
"""
import unreal, strata, collections, pathlib
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'/Game/Stratum/Maps/{strata.MAP}')
rows, off, total = [], 0, 0
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        m = c.get_editor_property('static_mesh')
        if not m:
            continue
        total += 1
        if c.get_editor_property('cast_shadow'):
            continue
        off += 1
        size = a.get_actor_bounds(False)[1]
        rows.append((str(a.get_folder_path()).split('/')[0], a.get_actor_label(), m.get_name(), type(a).__name__, str(c.get_collision_profile_name()), str(c.get_editor_property('mobility')).split('.')[-1].split(':')[0], round(max(size.x, size.y, size.z) * 2)))
rows.sort()
pathlib.Path(unreal.Paths.project_saved_dir(), 'no_shadow.txt').write_text('\n'.join('\t'.join(map(str, r)) for r in rows), encoding='utf-8')
RESULT = f'{off} of {total} meshes throw no shadow, see Saved/no_shadow.txt'
