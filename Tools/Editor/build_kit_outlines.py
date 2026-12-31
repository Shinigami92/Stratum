"""Builds the bright edge around things that can be used: M_Outline, and for every part one uses a copy of its shape, SM_Outline_<name>. Shown by UStratumOutlineComponent, see
Source/Stratum/Interaction/StratumOutlineComponent.h. Every mesh remembers its own outline (UStratumMeshOutline in its asset user data), so nothing has to be placed for it.
Safe to run again, takes about a minute. Has to run after everything that builds one of these meshes, so it is the last kit in Tools/build_kits.sh.

How it works: the copy is a little larger and lies a little behind the part, so all that can be seen of it is a thin edge around the outline. That costs one draw call for something small,
and needs no custom depth and no change to the renderer. The parts have hard edges, and pushed out along their normals they would fall apart. So here faces that touch share one normal.
"""
import importlib
import math
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import control_shapes
importlib.reload(control_shapes)
import kit_lib
importlib.reload(kit_lib)       # an open editor would keep the old version
import loose_lib
importlib.reload(loose_lib)
from kit_lib import FOLDER, append_buffers, cross, custom, dot, existing, lib, mel, new_material, report, sub, unit

KINDS = unreal.CustomMaterialOutputType
TOUCHED = 0.35                  # of a button only what hands touch, and not the plate on the wall. See control_cast.py, UV2
SMALL = 0.10                    # parts smaller than this share of the whole get no edge: screws and wires would only make it restless

FAMILIES = ['' if family == control_shapes.FAMILIES[0] else f'_{family}' for family in control_shapes.FAMILIES]
BUTTONS = [f'SM_Button{family}' for family in FAMILIES] + [f'SM_Button_Layer_{arrow}' for arrow in control_shapes.ARROWS]
USED = [f'SM_{kind}{family}' for kind in ('Lever_Handle', 'Crank_Wheel', 'Chain_Handle') for family in FAMILIES] + ['SM_Lamp', 'SM_Cell_Cord', 'SM_Cell_Chalk']
USED += [f'SM_Chain_Chime_{i}' for i in range(1, 7)]
USED += [name for thing, row in loose_lib.LOOSE.items() for name in (thing, *row['parts'])]
USED += list(loose_lib.BLOCKS)
# Only these have an edge (main session, 2026-12-31), it is taken away from all others. On wheels the spokes and the hub get lines of their own, and big round faces are filled
SHOWN = BUTTONS + [f'SM_Lever_Handle{family}' for family in FAMILIES]


# --- Material ------------------------------------------------------------------------------------------------------

# In the vertex shader. `From`: from the camera to the point. `Shape.x`: how much further a corner has to go, so that the edge is as wide there as everywhere. `Shape.y`: how far it goes back,
# as a multiple of the width. A face seen at an angle is covered by its copy if it goes back too little, and on something big and round that was a broad white area, see depth().
# The width is an angle, so it looks the same from near and far: 0.0034 is about 3 pixels on a screen with 1080 lines. What goes back goes along the view, so it stays in its place.
PUSH = '''
const float away = length(From);
const float wide = clamp(0.0034 * away, 0.12, 1.2);
return normalize(Normal) * wide * Shape.x + From / max(away, 1.0) * (Shape.y * wide + 0.1);
'''
# Bright beside the part and gone at the outer end, so it reads as light and not as a line that somebody has drawn
EDGE = '''
const float facing = saturate(abs(dot(normalize(Normal), View)));
return saturate(Strength) * smoothstep(0.0, 0.42, facing);
'''


def outline_material():
    mat, node = new_material('M_Outline', shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, use_translucency_vertex_fog=False,
                             tangent_space_normal=False, output_translucent_velocity=True)
    normal = node(unreal.MaterialExpressionVertexNormalWS, -1000, 0)
    place = node(unreal.MaterialExpressionWorldPosition, -1200, 200, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    way = node(unreal.MaterialExpressionSubtract, -1000, 200)
    mel.connect_material_expressions(place, '', way, 'A')
    mel.connect_material_expressions(node(unreal.MaterialExpressionCameraPositionWS, -1200, 300), '', way, 'B')
    shape = node(unreal.MaterialExpressionTextureCoordinate, -1200, 400)
    push = custom(node, PUSH, KINDS.CMOT_FLOAT3, From=(way, ''), Normal=(normal, ''), Shape=(shape, ''))
    strength = node(unreal.MaterialExpressionScalarParameter, -1000, 600, parameter_name='Strength', default_value=0.0, use_custom_primitive_data=True, primitive_data_index=0)
    alpha = custom(node, EDGE, KINDS.CMOT_FLOAT1, Normal=(normal, ''), View=(node(unreal.MaterialExpressionCameraVectorWS, -1000, 700), ''), Strength=(strength, ''))
    # As bright on the screen in a dark hall as in the light, because it belongs to the player and not to the place
    light = node(unreal.MaterialExpressionEyeAdaptationInverse, -300, 800)
    mel.connect_material_expressions(node(unreal.MaterialExpressionConstant3Vector, -600, 800, constant=unreal.LinearColor(1.30, 0.98, 0.62, 1)), '', light, 'LightValue')
    mel.connect_material_expressions(node(unreal.MaterialExpressionConstant, -600, 950, r=1.0), '', light, 'Alpha')
    for source, target in ((push, 'WORLD_POSITION_OFFSET'), (alpha, 'OPACITY'), (light, 'EMISSIVE_COLOR')):
        if not mel.connect_material_property(source, '', getattr(unreal.MaterialProperty, f'MP_{target}')):
            raise RuntimeError(f'M_Outline: {target} was not connected')
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError('M_Outline: ' + ' | '.join(errors)[:1500])
    return mat


# --- Shapes -------------------------------------------------------------------------------------------------------

def of_kind(result, kind):
    """A function of a mesh gives back the mesh itself, what was asked for, and whether there are gaps."""
    return next(r for r in result if isinstance(r, kind))


def read(mesh, touched):
    """Points, triangles and, for `touched`, how much hands touch each point."""
    source = unreal.new_object(unreal.DynamicMesh)
    unreal.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(mesh, source, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    points = of_kind(source.get_all_vertex_positions(skip_gaps=False), unreal.GeometryScriptVectorList)
    triangles = of_kind(source.get_all_triangle_indices(skip_gaps=True), unreal.GeometryScriptTriangleList)
    points = [(v.x, v.y, v.z) for v in unreal.GeometryScript_List.convert_vector_list_to_array(points)]
    triangles = [(t.x, t.y, t.z) for t in unreal.GeometryScript_List.convert_triangle_list_to_array(triangles)]
    touch = []
    if touched:
        touch = [uv.x for uv in unreal.GeometryScript_List.convert_uv_list_to_array(of_kind(source.get_mesh_per_vertex_u_vs(2), unreal.GeometryScriptUVList))]
    return points, triangles, touch


def welded(points, triangles, touch):
    """The same triangles with one point for all that lie at the same place."""
    index, where, hands = {}, [], []
    new = []
    for i, p in enumerate(points):
        key = tuple(round(v * 100) for v in p)
        if key not in index:
            index[key] = len(where)
            where.append(p)
            hands.append(0.0)
        new.append(index[key])
        if touch:
            hands[new[-1]] = max(hands[new[-1]], touch[i])
    return where, [t for t in (tuple(new[i] for i in t) for t in triangles) if len(set(t)) == 3], hands


def parts(points, triangles):
    """Which triangles hang together."""
    parent = list(range(len(points)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b, c in triangles:
        parent[root(a)] = root(b)
        parent[root(b)] = root(c)
    found = {}
    for t in triangles:
        found.setdefault(root(t[0]), []).append(t)
    return list(found.values())


def size(points):
    return math.dist([min(p[k] for p in points) for k in range(3)], [max(p[k] for p in points) for k in range(3)]) if points else 0.0


def depth(points):
    """How far the copy of a part goes back, as a multiple of its width. Of something round everything steeper than one in this many stays covered at the sides. That may be 1.5 mm there,
    no matter how big it is. Flat and thin things need little, and with more of it their edge would sink into the table they lie on."""
    radius = min(max(p[k] for p in points) - min(p[k] for p in points) for k in range(3)) / 2
    inside = max(0.0, 1.0 - 0.15 / max(radius, 0.15))
    return max(2.0, min(1.0 / math.sqrt(max(1.0 - inside * inside, 1e-4)), 8.0))


def outline(name, mat, touched=False):
    mesh = existing(name)
    if name not in SHOWN:
        mesh.set_editor_property('asset_user_data', [])
        lib.save_loaded_asset(mesh)
        return mesh
    points, triangles, hands = welded(*read(mesh, touched))
    whole = size(points)
    kept, back = [], {}
    pieces = [(part, {i for t in part for i in t}) for part in parts(points, triangles)]
    pieces = [(part, corners) for part, corners in pieces if not touched or max(hands[i] for i in corners) >= TOUCHED]
    least = max([SMALL * whole] + [0.6 * size([points[i] for i in corners]) for _, corners in pieces if touched])           # of a button the cap, without loose small parts on it. The ring in the cap of SM_Button_Works stays
    for part, corners in pieces:
        if size([points[i] for i in corners]) >= least:
            kept += part
            back.update(dict.fromkeys(corners, depth([points[i] for i in corners])))
    if triangles and not kept:
        raise RuntimeError(f'{name}: nothing is left for the outline')

    faces = {}
    for t in kept:
        a, b, c = (points[i] for i in t)
        for i, p, q, r in ((t[0], a, b, c), (t[1], b, c, a), (t[2], c, a, b)):
            u, v = unit(sub(q, p)), unit(sub(r, p))
            normal = unit(cross(sub(c, a), sub(b, a)))         # Unreal is left-handed, see append_buffers
            faces.setdefault(i, []).append((normal, math.acos(max(-1.0, min(1.0, dot(u, v))))))
    index, vertices, normals, miters = {}, [], [], []
    for i, around in faces.items():
        total = tuple(sum(n[k] * w for n, w in around) for k in range(3))
        normal = unit(total) if dot(total, total) > 1e-4 else around[0][0]
        lean = sum(max(dot(normal, n), 0.0) * w for n, w in around) / sum(w for _, w in around)
        index[i] = len(vertices)
        vertices.append(points[i]), normals.append(normal), miters.append((min(1.0 / max(lean, 0.4), 1.7), back[i]))
    made = unreal.new_object(unreal.DynamicMesh)
    append_buffers(made, vertices, normals, [tuple(index[i] for i in t) for t in kept], miters)

    path = f'{FOLDER}/{name.replace("SM_", "SM_Outline_", 1)}'
    if lib.does_asset_exist(path):
        edge = lib.load_asset(path)
        kit_lib.write_lod(edge, made, 0)
    else:
        options = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        options.set_editor_property('enable_nanite', False)
        options.set_editor_property('enable_collision', False)
        result = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(made, path, options)
        edge = result[0] if isinstance(result, tuple) else result
    edge.set_material(0, mat)
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    settings = sms.get_lod_build_settings(edge, 0)
    for key, value in (('recompute_normals', False), ('distance_field_resolution_scale', 0.0), ('bGenerateLightmapUVs', False), ('use_full_precision_u_vs', True)):
        settings.set_editor_property(key, value)
    sms.set_lod_build_settings(edge, 0, settings)
    lib.save_loaded_asset(edge)

    data = unreal.new_object(unreal.StratumMeshOutline, mesh)
    data.set_editor_property('outline', edge)
    mesh.set_editor_property('asset_user_data', [data])
    lib.save_loaded_asset(mesh)
    return edge


material = outline_material()
meshes = {name: outline(name, material, name in BUTTONS) for name in BUTTONS + USED}
RESULT = report(meshes)
