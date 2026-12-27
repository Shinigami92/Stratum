"""Looks for small things (cups, crates, chairs, books) that hover, stand on an edge or stand inside each other in L_Strata. Changes nothing on disk.

    Tools/run_scripts.sh check_things [-Place=mist+dawn]        without -Place: every place

Rays go down from the lowest points of every thing against the real shapes, so a cup above an open crate is found. What is tipped over on purpose is listed with its angle.
"""
import importlib
import math
import os
import re
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import strata
importlib.reload(strata)

THINGS = ('Stool', 'Armchair_Frame', 'Table_Folding_Legs', 'Chair_Wood', 'Chair_Wood_Tipped', 'Chair_Wood_Broken', 'Bucket', 'Bucket_Tall', 'Bucket_Dented', 'Jerrycan', 'Kettle', 'Plate', 'Thermos', 'Cup',
          'Blankets', 'Boots_Soles', 'Hose_Coil', 'Toolbox', 'Toolbox_Open', 'Cart', 'Crate_Wood', 'Crate_Plastic', 'Candle', 'Stones', 'Books', 'Radio', 'Paper_Boat', 'Mist_Suitcase', 'Mist_Umbrella',
          'Mist_Toy', 'Mist_Tarp', 'Mist_Drum', 'Mist_Bricks', 'Mist_Cabinet', 'Mist_Wagon', 'Cable_Basket', 'Cable_Signal', 'Rise_Plant', 'Dawn_Spyglass_Legs', 'Dawn_Planter', 'Cell_Stove', 'Cell_Mattress',
          'Cell_Tins', 'Stacks_Model', 'Bed_Pallets', 'Power_Insulator')
THINGS = {f'SM_{name}' for name in THINGS}
SOFT = {'SM_Blankets', 'SM_Hose_Coil', 'SM_Stones', 'SM_Cell_Mattress'}     # may lie a little deeper or higher
HOVERS, DEEP = 1.6, 2.5         # cm

line = unreal.SystemLibrary.get_command_line()
wanted = re.search(r'-Place=(\S+)', line)
wanted = wanted.group(1).split('+') if wanted else None
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'/Game/Stratum/Maps/{strata.MAP}')
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)


def place_of(a):
    return next((str(t)[2:] for t in a.tags if str(t).startswith('P_')), None)


low_points, boxes = {}, {}


def shape(mesh):
    """Its vertices, thinned out, and its box."""
    if mesh not in low_points:
        d = mesh.get_static_mesh_description(0)
        points = set()
        for i in range(d.get_vertex_count()):
            v = d.get_vertex_position(unreal.VertexID(i))
            points.add((round(v.x, 1), round(v.y, 1), round(v.z, 1)))
        low_points[mesh] = list(points)
        b = mesh.get_bounding_box()
        boxes[mesh] = (b.min.x, b.min.y, b.min.z), (b.max.x, b.max.y, b.max.z)
    return low_points[mesh]


things, seen = [], set()
for a in actors:
    place, label = place_of(a), str(a.get_actor_label())
    if not place or isinstance(a, unreal.CameraActor) or label == 'Wheel_Goods_Lift':       # its crates hang on a chain
        continue
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        mesh = c.static_mesh
        if not mesh or label.startswith('Clip_') or 'Haze' in label or any(n in mesh.get_name() for n in ('Steam', 'Dust', 'Sparks', 'Drops', 'Haze', 'Backdrop', 'Splash', 'Wind', 'Mark_', '_Glow', 'Puddle')):
            continue
        seen.add(mesh)
        if mesh.get_name() in THINGS and (not wanted or place in wanted):
            many = isinstance(c, unreal.InstancedStaticMeshComponent)
            for i in range(c.get_instance_count() if many else 1):
                things.append((place, label, mesh, c, i if many else -1, c.get_instance_transform(i, True) if many else c.get_world_transform()))
        if c.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION or str(c.get_collision_profile_name()) == 'HandOnly':
            a.set_actor_enable_collision(True)
            c.set_collision_profile_name('NoCollision')         # instances keep the collision they were made with
            c.set_collision_profile_name('BlockAll')
for m in seen:           # they have no collision until they are compiled, asking for their size waits for it
    meshes.get_number_verts(m, 0)


def below(x, y, z, c, item):
    """How far the next surface is below (negative: above) this point, and whose it is. The thing itself and its own parts at the same place don't count."""
    top, end = z + 6.0, z - 60.0
    for _ in range(12):
        hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, top), unreal.Vector(x, y, end), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        if not hit:
            return None
        h = hit.to_tuple()
        at, comp, index = h[4], h[10], h[13]
        part = comp and comp.static_mesh.get_name().startswith(name_of[0]) if isinstance(comp, unreal.StaticMeshComponent) else False
        if (comp == c and (item < 0 or index == item)) or (part and comp != c):
            top = at.z - 0.05
            continue
        return z - at.z, h[9].get_actor_label() if h[9] else '?'
    return None


name_of = ['']
result = {}
for place, label, mesh, c, item, t in things:
    name_of[0] = re.sub('_(Soles|Legs|Frame)$', '', mesh.get_name())          # the other parts of the same thing
    points = [unreal.MathLibrary.transform_location(t, unreal.Vector(*p)) for p in shape(mesh)]
    low = min(p.z for p in points)
    feet = [p for p in points if p.z < low + 0.7]
    feet = feet[::max(1, len(feet) // 24)]
    up = unreal.MathLibrary.transform_direction(t, unreal.Vector(0, 0, 1)).z
    found = [(p, below(p.x, p.y, p.z, c, item)) for p in feet]
    held = [(p, d) for p, d in found if d and d[0] < HOVERS]
    text = f'{mesh.get_name()} {item} of {label} at {[round(v) for v in (t.translation.x, t.translation.y, t.translation.z)]}' + ('' if abs(up) > 0.97 else f', tipped {math.degrees(math.acos(max(-1, min(1, up)))):.0f}')
    soft = 2.5 if mesh.get_name() in SOFT else 1.0
    if not held:
        gaps = [d[0] for _, d in found if d]
        what = f'hovers {min(gaps):.1f} above {next(d[1] for _, d in found if d and d[0] == min(gaps))}' if gaps else 'nothing within 60 cm below'
        if not gaps or min(gaps) > HOVERS * soft:
            result.setdefault(place, []).append(f'{text}: {what}')
        continue
    deep = min(d[0] for _, d in held)
    if deep < -DEEP * soft and abs(up) > 0.97:
        result.setdefault(place, []).append(f'{text}: {-deep:.1f} deep in {next(d[1] for _, d in held if d[0] == deep)}')
        continue
    # Does what holds it reach around its middle?
    cx, cy = sum(p.x for p in points) / len(points), sum(p.y for p in points) / len(points)
    angles = sorted(math.atan2(p.y - cy, p.x - cx) for p, _ in held)
    gap = max((b - a for a, b in zip(angles, [*angles[1:], angles[0] + 2 * math.pi])), default=7)
    if gap > math.radians(200) and abs(up) > 0.97:
        result.setdefault(place, []).append(f'{text}: only held on one side by {held[0][1][1]}, {len(held)} of {len(feet)} points, the others {sorted({(d[1], round(d[0])) if d else None for _, d in found if not d or d[0] >= HOVERS}, key=str)[:3]}')

# Two things inside each other: their boxes, a little smaller
def box(mesh, t):
    lo, hi = boxes[mesh]
    r, s, o = t.rotation, t.scale3d, t.translation
    x, y, z, w = r.x, r.y, r.z, r.w
    axes = ((1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)), (2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)), (2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)))
    size = s.x, s.y, s.z
    half = [abs(hi[i] - lo[i]) / 2 * abs(size[i]) for i in range(3)]
    mid = [(hi[i] + lo[i]) / 2 * size[i] for i in range(3)]
    return [(o.x, o.y, o.z)[k] + sum(axes[i][k] * mid[i] for i in range(3)) for k in range(3)], axes, half


def depth(p, q):
    """How far two boxes are inside each other, 0 or less when they are apart."""
    d = [q[0][k] - p[0][k] for k in range(3)]
    best = 1e9
    for n in (*p[1], *q[1]):
        reach = sum(abs(sum(b[1][i][k] * n[k] for k in range(3))) * b[2][i] for b in (p, q) for i in range(3))
        best = min(best, reach - abs(sum(d[k] * n[k] for k in range(3))))
    return best


HOLLOW = {'SM_Crate_Wood', 'SM_Crate_Plastic', 'SM_Table_Folding_Legs', 'SM_Cart', 'SM_Mist_Wagon', 'SM_Bucket_Tall', 'SM_Armchair_Frame', 'SM_Cell_Stove', 'SM_Boots', 'SM_Bucket'}
packed = [(place, label, mesh, i, box(mesh, t)) for place, label, mesh, c, i, t in things]
for n, a in enumerate(packed):
    for b in packed[n + 1:]:
        if a[0] != b[0] or any(abs(a[4][0][k] - b[4][0][k]) > 260 for k in range(3)):
            continue
        same = a[2] == b[2]
        if not same and (a[2].get_name() in HOLLOW or b[2].get_name() in HOLLOW):
            continue                # something in a crate or under a table
        deep = depth(a[4], b[4])
        if deep > 2.0:
            result.setdefault(a[0], []).append(f'{a[2].get_name()} {a[3]} of {a[1]} and {b[2].get_name()} {b[3]} of {b[1]} are {deep:.1f} inside each other at {[round(v) for v in a[4][0]]}')

RESULT = {'things': len(things), 'found': sum(len(v) for v in result.values()), **{k: sorted(v) for k, v in result.items()}}
