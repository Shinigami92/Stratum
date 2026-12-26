"""Looks for mistakes in the places of L_Strata that nobody sees in a script. Changes nothing on disk. About a minute per place:

    Tools/run_scripts.sh check_place -Place=weights+wheel        without -Place: every place

1. Parts that touch nothing: what is neither connected with the ground nor with something large. By the boxes around the parts, so a round part may hide a gap.
2. Moving parts that touch something on their way: rays along their edges at many points of the way, against the real shapes.
3. Rays from every point of the route: how many leave the map. In a closed place that is a hole, in an open one a direction where one sees only the backdrop.
4. The route: floor below every point, and enough height to stand.
"""
import importlib
import json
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

NO_BODY = ('Steam', 'Dust', 'Sparks', 'Drops', 'Far_', 'Haze', 'Backdrop', 'Sphere', 'Splash', 'Wind', 'Mark_', 'Water_')     # meshes that are light, water or air
TOUCH = 2.0             # cm between two parts that still count as touching
LARGE = 1500.0          # a part this long in two directions is structure and may stand for itself
CELL = 600.0
RAYS = 220

line = unreal.SystemLibrary.get_command_line()
wanted = re.search(r'-Place=(\S+)', line)
wanted = wanted.group(1).split('+') if wanted else [p for p in strata.PLACES if os.path.exists(f'{HERE}/links/{p}.json')]
map_name = re.search(r'-PlaceMap=(\w+)', line)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'/Game/Stratum/Maps/{map_name.group(1) if map_name else strata.MAP}')
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()


def place_of(a):
    return next((str(t)[2:] for t in a.tags if str(t).startswith('P_')), None)


# --- Everything as boxes, and everything solid for rays --------------------------

class Part:
    __slots__ = ('at', 'axes', 'half', 'low', 'high', 'place', 'name', 'root', 'large', 'moves')


def part(mesh, t, place, name, moves):
    b = bounds.get(mesh)
    if b is None:
        box = mesh.get_bounding_box()
        b = bounds[mesh] = [(box.min.x + box.max.x) / 2, (box.min.y + box.max.y) / 2, (box.min.z + box.max.z) / 2], [(box.max.x - box.min.x) / 2, (box.max.y - box.min.y) / 2, (box.max.z - box.min.z) / 2]
    p = Part()
    q, s, o = t.rotation, t.scale3d, t.translation
    x, y, z, w = q.x, q.y, q.z, q.w
    p.axes = ((1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)), (2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)),
              (2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)))
    size = s.x, s.y, s.z
    p.half = [abs(b[1][i] * size[i]) for i in range(3)]
    p.at = [(o.x, o.y, o.z)[k] + sum(p.axes[i][k] * b[0][i] * size[i] for i in range(3)) for k in range(3)]
    reach = [sum(abs(p.axes[i][k]) * p.half[i] for i in range(3)) + TOUCH / 2 for k in range(3)]
    p.low, p.high = [p.at[k] - reach[k] for k in range(3)], [p.at[k] + reach[k] for k in range(3)]
    p.place, p.name, p.moves = place, name, moves
    p.large = sorted(p.half)[1] * 2 >= LARGE
    return p


bounds, parts, movers, solid = {}, [], [], 0
for a in actors:
    place, label = place_of(a), a.get_actor_label()
    if not place or isinstance(a, unreal.CameraActor):
        continue
    if isinstance(a, (unreal.StratumMover, unreal.StratumTurntable)):
        movers.append((place, a))
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        mesh = c.static_mesh
        if not mesh or label.startswith('Clip_') or 'Haze' in label or any(n in mesh.get_name() for n in NO_BODY):
            continue
        moves = isinstance(a, (unreal.StratumMover, unreal.StratumTurntable, unreal.StratumCarrierLine)) or bool(a.get_attach_parent_actor())
        if isinstance(c, unreal.InstancedStaticMeshComponent):
            parts += [part(mesh, c.get_instance_transform(i, True), place, f'{label} {i}', moves) for i in range(c.get_instance_count())]
        else:
            parts.append(part(mesh, c.get_world_transform(), place, label, moves))
        if c.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION or str(c.get_collision_profile_name()) == 'HandOnly':
            a.set_actor_enable_collision(True)
            c.set_collision_profile_name('NoCollision')         # instances keep the collision they were made with
            c.set_collision_profile_name('BlockAll')
            solid += 1


for m in bounds:       # they have no collision until they are compiled, asking for their size waits for it
    unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).get_number_verts(m, 0)


def trace(a, b, ignore=()):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(*a), unreal.Vector(*b), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, list(ignore), unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple() if hit else None          # [3] distance, [4] location, [9] actor


# --- 1. Parts that touch nothing ---------------------------------------------------

def touch(p, q):
    """Separating axes of two turned boxes, TOUCH apart at most."""
    d = [q.at[k] - p.at[k] for k in range(3)]
    axes = [*p.axes, *q.axes]
    for i in range(3):
        for j in range(3):
            a, b = p.axes[i], q.axes[j]
            c = a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]
            n = math.sqrt(c[0] * c[0] + c[1] * c[1] + c[2] * c[2])
            if n > 0.01:
                axes.append((c[0] / n, c[1] / n, c[2] / n))
    for n in axes:
        reach = TOUCH
        for box in (p, q):
            for i in range(3):
                a = box.axes[i]
                reach += abs(a[0] * n[0] + a[1] * n[1] + a[2] * n[2]) * box.half[i]
        if abs(d[0] * n[0] + d[1] * n[1] + d[2] * n[2]) > reach:
            return False
    return True


def root(p):
    while p.root is not p:
        p.root = p.root.root
        p = p.root
    return p


cells, big = {}, []
for p in parts:
    p.root = p
    span = [range(math.floor(p.low[k] / CELL), math.floor(p.high[k] / CELL) + 1) for k in range(3)]
    if len(span[0]) * len(span[1]) * len(span[2]) > 400:
        big.append(p)
        continue
    for i in span[0]:
        for j in span[1]:
            for k in span[2]:
                cells.setdefault((i, j, k), []).append(p)


def join(p, q):
    if root(p) is root(q) or any(p.high[k] < q.low[k] or q.high[k] < p.low[k] for k in range(3)):
        return
    if touch(p, q):
        root(q).root = root(p)


for group in cells.values():
    for i, p in enumerate(group):
        for q in group[i + 1:]:
            join(p, q)
for p in big:
    for q in parts:
        if p is not q:
            join(p, q)

groups = {}
for p in parts:
    groups.setdefault(id(root(p)), []).append(p)
biggest = max(groups.values(), key=len)
floating = {}
for group in groups.values():
    if group is biggest or any(p.large or p.moves for p in group):
        continue
    p = group[0]
    floating.setdefault(p.place, []).append((len(group), p.name, [round(v) for v in p.at]))

# --- 2. Moving parts on their way ----------------------------------------------------

def edges(box, shrink=3.0):
    """Lines along the edges and across the sides of a box, a little inside it."""
    h = [max(v - shrink, v * 0.5) for v in box.half]
    corner = {(x, y, z): [box.at[k] + box.axes[0][k] * h[0] * x + box.axes[1][k] * h[1] * y + box.axes[2][k] * h[2] * z for k in range(3)]
              for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)}
    keys = list(corner)
    return [(corner[a], corner[b]) for i, a in enumerate(keys) for b in keys[i + 1:] if a != (0, 0, 0) and b != (0, 0, 0)
            and sum(abs(u - v) for u, v in zip(a, b)) == 2 and sum(u != v for u, v in zip(a, b)) == 1]


hits = {}
for place, a in movers:
    if place not in wanted:
        continue
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    if not c or not c.static_mesh or any(n in c.static_mesh.get_name() for n in NO_BODY):
        continue
    own = [a, *a.get_attached_actors(True, True)]
    pieces = [part(c.static_mesh, c.get_world_transform(), place, '', True)]
    for other in own[1:]:
        for oc in other.get_components_by_class(unreal.StaticMeshComponent):
            if oc.static_mesh and not isinstance(oc, unreal.InstancedStaticMeshComponent):
                pieces.append(part(oc.static_mesh, oc.get_world_transform(), place, '', True))
    base = a.get_actor_transform()
    if isinstance(a, unreal.StratumMover):
        way = a.get_editor_property('end_offset')
        way = unreal.MathLibrary.transform_direction(base, way) * 1.0
        length = way.length()
        steps = max(3, min(24, round(length / 150)))
        moves = [(i / steps, (way.x * i / steps, way.y * i / steps, way.z * i / steps)) for i in range(steps + 1)]
    else:
        continue            # blades turn around their axle, rays along a box say nothing about them
    # A door disappears into its wall, that is what the wall is for
    door = a.get_editor_property('moving_mesh').static_mesh.get_name().startswith('SM_Door') if a.get_editor_property('moving_mesh').static_mesh else False
    for t, d in moves:
        if door and t > 0.05:
            break
        for box in pieces:
            for p, q in edges(box):
                h = trace([p[k] + d[k] for k in range(3)], [q[k] + d[k] for k in range(3)], own)
                if h:
                    other = h[9]
                    name = other.get_actor_label() if other else '?'
                    if name.startswith('Clip_') or door:
                        continue
                    hits.setdefault((place, a.get_actor_label(), name), (round(t, 2), [round(v) for v in (h[4].x, h[4].y, h[4].z)]))

# --- 3. and 4. Along the route ---------------------------------------------------------

golden = math.pi * (3 - math.sqrt(5))
sky = []
for i in range(RAYS):
    z = 1 - 2 * (i + 0.5) / RAYS
    r = math.sqrt(1 - z * z)
    sky.append((r * math.cos(golden * i), r * math.sin(golden * i), z))
open_views, no_floor, low = {}, {}, {}
moving = [a for _, a in movers]
for place in wanted:
    try:
        with open(f'{HERE}/links/{place}.json', encoding='utf-8') as f:
            route = json.load(f)['route']
    except OSError:
        continue
    count = 0
    for text in route:
        words = text.split()
        if words[0] not in ('walk', 'sprint') or len(words) < 4:
            continue
        x, y, z = (float(v) for v in words[1:4])
        down = trace((x, y, z + 60), (x, y, z - 60))
        if not down or abs(down[4].z - z) > 45:
            no_floor.setdefault(place, []).append(f'{x:.0f} {y:.0f} {z:.0f}' + (f': {down[9].get_actor_label()} is in the way' if down and down[9] else ''))
        up = trace((x, y, z + 60), (x, y, z + 215))
        if up:
            low.setdefault(place, []).append(f'{x:.0f} {y:.0f} {z:.0f}: {60 + up[3]:.0f} cm, {up[9].get_actor_label() if up[9] else None}')
        count += 1
        away = [d for d in sky if not trace((x, y, z + 165), (x + d[0] * 4e6, y + d[1] * 4e6, z + 165 + d[2] * 4e6))]
        if away:
            sides = {}
            for d in away:
                key = f'yaw {round(math.degrees(math.atan2(d[1], d[0])) / 45) * 45}, {"up" if d[2] > 0.5 else "down" if d[2] < -0.5 else "level"}'
                sides[key] = sides.get(key, 0) + 1
            open_views.setdefault(place, []).append((round(100 * len(away) / RAYS), f'{x:.0f} {y:.0f} {z:.0f}', sorted(sides.items(), key=lambda s: -s[1])[:3]))

RESULT = {'parts': len(parts), 'made solid for the rays': solid}
for place in wanted:
    f = sorted(floating.get(place, []), key=lambda g: g[2])
    o = open_views.get(place, [])
    RESULT[place] = {
        'groups that touch nothing': len(f), 'touch nothing': f[:40],
        'on their way': [f'{k[1]} hits {k[2]} at {v[0]} of its way, {v[1]}' for k, v in hits.items() if k[0] == place][:30],
        'route without floor': no_floor.get(place, []), 'low ceiling': low.get(place, []),
        'points with open directions': f'{len(o)}, on average {sum(v[0] for v in o) / max(1, len(o)):.0f} % of the rays', 'most open': sorted(o, key=lambda v: -v[0])[:6],
    }
