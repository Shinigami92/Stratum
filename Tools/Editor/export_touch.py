"""Writes the triangles of all meshes of the kit and where they stand in L_Strata to Saved/Touch, for Tools/find_floating.mjs. Changes nothing.

    Tools/run_scripts.sh export_touch [-Place=rim+rise]        without -Place: every place
"""
import array
import importlib
import json
import os
import re
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import strata
importlib.reload(strata)

OUT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'Touch'
os.makedirs(OUT, exist_ok=True)
wanted = re.search(r'-Place=(\S+)', unreal.SystemLibrary.get_command_line())
wanted = set(wanted.group(1).split('+')) if wanted else None
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'/Game/Stratum/Maps/{strata.MAP}')
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()

meshes, rows = {}, []
for a in actors:
    label, tags = str(a.get_actor_label()), [str(t) for t in a.tags]
    place = next((t[2:] for t in tags if t.startswith('P_')), None)
    if not place or wanted and place not in wanted or label.startswith('Clip'):
        continue
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        mesh = c.static_mesh
        if not mesh or not c.get_editor_property('visible') or c.get_editor_property('hidden_in_game'):
            continue
        n = meshes.setdefault(mesh, len(meshes))
        many = isinstance(c, unreal.InstancedStaticMeshComponent)
        found = []
        for i in range(c.get_instance_count() if many else 1):
            t = c.get_instance_transform(i, True) if many else c.get_world_transform()
            m = t.to_matrix()
            found.append([round(v, 5) for row in (m.x_plane, m.y_plane, m.z_plane, m.w_plane) for v in (row.x, row.y, row.z)])
        rows.append([place, label, type(a).__name__, n, found])

lists, queries = unreal.GeometryScript_List, unreal.GeometryScript_MeshQueries


def only(found, kind):
    """These functions also return the mesh itself."""
    return next(f for f in (found if isinstance(found, tuple) else (found,)) if isinstance(f, kind))


names = []
with open(f'{OUT}/meshes.bin', 'wb') as f:
    for mesh in meshes:
        m = unreal.new_object(unreal.DynamicMesh)
        lod = unreal.GeometryScriptMeshReadLOD()
        lod.set_editor_property('lod_type', unreal.GeometryScriptLODType.RENDER_DATA)
        unreal.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(mesh, m, unreal.GeometryScriptCopyMeshFromAssetOptions(), lod)
        points = lists.convert_vector_list_to_array(only(queries.get_all_vertex_positions(m, False), unreal.GeometryScriptVectorList))
        corners = lists.convert_triangle_list_to_array(only(queries.get_all_triangle_indices(m, False), unreal.GeometryScriptTriangleList))
        array.array('f', [v for p in points for v in (p.x, p.y, p.z)]).tofile(f)
        array.array('i', [v for t in corners for v in (t.x, t.y, t.z)]).tofile(f)
        names.append([str(mesh.get_name()), len(points), len(corners)])
with open(f'{OUT}/level.json', 'w') as f:
    json.dump({'meshes': names, 'actors': rows}, f)
RESULT = {'meshes': len(names), 'actors': len(rows), 'instances': sum(len(r[4]) for r in rows), 'triangles': sum(n[2] for n in names)}
