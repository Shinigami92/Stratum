"""Looks for things in L_Strata that a player can walk through although they look solid: pipes, boxes, hoses without collision beside the way. Changes nothing on disk.

    Tools/run_scripts.sh check_ghosts [-Place=mist+dawn]        without -Place: every place

Spots where one can stand, up to 2 m beside the walked route, are found with the real collision. Then everything gets a collision, and rays go from spot to spot at the height of
shin, hip, chest and eyes. What stops them now is something one walks through. Mechanisms are where they are at the start.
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

BODY = 26.0, 82.0                  # radius and half the height, a little slimmer than the player
STEP, LANES = 50.0, 4               # cm between two spots, and how many of them on each side of the route
HEIGHTS = (28.0, 85.0, 125.0, 160.0)
THIN = 5.0                          # cm. What is thinner than this in two directions may be walked through: cables, wires, chalk
SOFT = ('Haze', 'Steam', 'Dust', 'Sparks', 'Drops', 'Splash', 'Wind', 'Mark_', 'Glow', 'Puddle', 'Water', 'Cloth', 'Curtain', 'Shirt', 'Trousers', 'Coat', 'Paper', 'Cell_Days', 'Chalk', 'Stroke', 'Backdrop',
        'Drawings', 'Rings', 'Lake', 'Stream', 'Fall', 'Foam', 'Flag', 'Tarp_Ropes', 'Hopscotch', 'Kite', '_Far_', 'Past_', 'Horizon_', 'Ahead_')

line = unreal.SystemLibrary.get_command_line()
wanted = re.search(r'-Place=(\S+)', line)
wanted = wanted.group(1).split('+') if wanted else None
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'/Game/Stratum/Maps/{strata.MAP}')
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
VISIBLE = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1


def stands(x, y, floor):
    """Is there room for a body? Ribs close to a wall are no problem, nobody gets that near."""
    up = floor + 8 + BODY[1]
    return not unreal.SystemLibrary.capsule_trace_single(world, unreal.Vector(x, y, up), unreal.Vector(x, y, up + 1), *BODY, VISIBLE, False, [], unreal.DrawDebugTrace.NONE, True)


def ray(a, b, full=False):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(*a), unreal.Vector(*b), VISIBLE, full, [], unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple() if hit else None


# --- The way, as pieces that are walked -----------------------------------------------------------------

ways, place, last = {}, None, None
with open(os.path.join(HERE, '..', 'strata_route.txt'), encoding='utf-8') as f:
    for row in f:
        w = row.split()
        if row.startswith('# place'):
            place, last = w[2], None
        elif w and w[0] in ('part', 'place', 'jump', 'climb', 'ride', 'carrier', 'fall'):
            last = tuple(float(v) for v in w[1:4]) if w[0] in ('part', 'place') else None
        elif w and w[0] in ('walk', 'sprint') and len(w) >= 4:
            at = tuple(float(v) for v in w[1:4])
            if last and place and (not wanted or place in wanted):
                ways.setdefault(place, []).append((last, at))
            last = at

# --- Spots where one can stand ----------------------------------------------------------------------------

steps = {}                          # place: pairs of spots, each (x, y, floor)
for place, legs in ways.items():
    pairs, known = steps.setdefault(place, []), {}
    for a, b in legs:
        long = math.dist(a[:2], b[:2])
        if long < 20:
            continue
        ux, uy = (b[0] - a[0]) / long, (b[1] - a[1]) / long
        before = {}
        for i in range(int(long // STEP) + 1):
            t = i * STEP / long
            mid = [a[k] + (b[k] - a[k]) * t for k in range(3)]
            row = {}
            for side in (1, -1):
                inner = None
                for lane in range(0, LANES + 1):
                    k = lane * side
                    if k == 0 and side < 0:
                        inner = row.get(0)
                        if not inner:
                            break
                        continue
                    x, y, z = mid[0] - uy * k * STEP, mid[1] + ux * k * STEP, (inner or mid)[2]
                    key = round(x / 25), round(y / 25), round(z / 100)
                    floor = ray((x, y, z + 55), (x, y, z - 60))
                    if not floor or floor[7].z < 0.6 or not stands(x, y, floor[4].z):
                        break
                    spot = (x, y, floor[4].z)
                    if inner:
                        if any(ray((*inner[:2], inner[2] + h), (x, y, spot[2] + h)) for h in HEIGHTS):
                            break
                        if key not in known:
                            pairs.append((inner, spot))
                    known[key] = True
                    row[k] = inner = spot
            for k, spot in row.items():
                if k in before and not any(ray((*before[k][:2], before[k][2] + h), (*spot[:2], spot[2] + h)) for h in HEIGHTS):
                    pairs.append((before[k], spot))
            before = row

# --- Now everything stops a ray -----------------------------------------------------------------------------

ghosts, sizes = set(), {}
for a in actors:
    if isinstance(a, unreal.CameraActor):
        continue
    label = str(a.get_actor_label())
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        mesh = c.static_mesh
        off = c.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION or str(c.get_collision_profile_name()) == 'HandOnly'
        if not mesh or not off or label.startswith('Clip_') or any(n in mesh.get_name() or n in label for n in SOFT):
            continue
        meshes.get_number_verts(mesh, 0)            # waits until it is compiled, it has no collision before
        a.set_actor_enable_collision(True)
        c.set_collision_profile_name('NoCollision')
        c.set_collision_profile_name('BlockAll')
        ghosts.add(c)


def large(c, item):
    """The two larger sizes of this one in cm."""
    if (c, item) not in sizes:
        box = c.static_mesh.get_bounding_box()
        many = isinstance(c, unreal.InstancedStaticMeshComponent) and item >= 0
        s = (c.get_instance_transform(item, True) if many else c.get_world_transform()).scale3d
        sizes[c, item] = sorted((abs(getattr(box.max, k) - getattr(box.min, k)) * abs(getattr(s, k)) for k in 'xyz'), reverse=True)
    return sizes[c, item]


result, rays = {}, 0
for place, pairs in steps.items():
    found = {}
    for a, b in pairs:
        for h in HEIGHTS:
            rays += 1
            hit = ray((*a[:2], a[2] + h), (*b[:2], b[2] + h), True)
            if not hit or hit[10] not in ghosts:
                continue
            c, item = hit[10], hit[13]
            if large(c, item)[1] < THIN:
                continue
            entry = found.setdefault((str(hit[9].get_actor_label()), c.static_mesh.get_name(), item), [0, set(), hit[4], large(c, item)])
            entry[0] += 1
            entry[1].add(round(h))
    rows = sorted(found.items(), key=lambda e: -e[1][0])
    result[place] = [f'{n:3} rays at {"/".join(map(str, sorted(high)))}: {mesh} {item} of {label} at {[round(v) for v in (at.x, at.y, at.z)]}, {size[0]:.0f} x {size[1]:.0f} x {size[2]:.0f}'
                     for (label, mesh, item), (n, high, at, size) in rows]

RESULT = {'rays': rays, 'found': sum(len(v) for v in result.values()), **{k: v for k, v in result.items() if v}}
