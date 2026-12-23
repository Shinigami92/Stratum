"""Finds edges of the demo route that a player can walk over by mistake: no railing, and a fall deeper than the safe drop.

Run with Tools/run_scripts.sh check_edges. Open edges that belong to the route (jumps, drops, lifts) are listed as well, so read the list.
"""
import math

import unreal

MAP = '/Game/Stratum/Maps/L_Demo'
SAFE_DROP, STEP = 250, 50

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def trace(a, b):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(*a), unreal.Vector(*b), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [],
                                                 unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple() if hit else None      # [0] blocking, [4] location


def by_profile(a, b):
    """The invisible walls block players, not the view."""
    hit = unreal.SystemLibrary.line_trace_single_by_profile(world, unreal.Vector(*a), unreal.Vector(*b), 'Pawn', False, [], unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple() if hit else None


tops = []
for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    for part in actor.get_components_by_class(unreal.InstancedStaticMeshComponent):
        folder = str(actor.get_folder_path())
        if part.static_mesh and part.static_mesh.get_name() == 'SM_Block' and 'Route' in f'{folder}/{actor.get_actor_label()}':
            for i in range(part.get_instance_count()):
                tops.append((actor.get_actor_label(), part.get_instance_transform(i, True)))

found, tested = {}, 0
for label, t in tops:
    size, yaw = t.scale3d, math.radians(t.rotation.rotator().yaw)
    if size.x < 0.9 or size.y < 0.9:
        continue            # posts, bars and invisible walls
    c, s = math.cos(yaw), math.sin(yaw)
    x0, y0, z = t.translation.x, t.translation.y, t.translation.z + 50 * size.z
    for nx, ny, half, along in ((1, 0, 50 * size.x, 50 * size.y), (-1, 0, 50 * size.x, 50 * size.y), (0, 1, 50 * size.y, 50 * size.x), (0, -1, 50 * size.y, 50 * size.x)):
        n = max(1, int(2 * along / STEP))
        for i in range(n + 1):
            u = -along + 2 * along * i / n
            u = max(min(u, along - 5), 5 - along)

            def at(out, up):
                lx, ly = nx * (half + out) - ny * u, ny * (half + out) + nx * u
                return x0 + lx * c - ly * s, y0 + lx * s + ly * c, z + up

            tested += 1
            floor = by_profile(at(-25, 60), at(-25, -20))
            if not floor or not floor[0] or abs(floor[4].z - z) > 6 or by_profile(at(-25, 90), at(-25, 170)):
                continue    # covered by something, nobody stands here
            if by_profile(at(-25, 60), at(45, 60)):
                continue    # railing or wall
            down = by_profile(at(45, 60), at(45, -SAFE_DROP))
            if not down:
                found.setdefault((label, round(z), nx, ny, round(yaw, 2), round(x0), round(y0)), []).append(at(0, 0))

lines = []
for (label, z, *_), points in sorted(found.items(), key=lambda f: (f[0][0], -f[0][1])):
    runs, last = [], None
    for p in points:
        if last and math.dist(p, last) < 2.5 * STEP:
            runs[-1][1] = p
        else:
            runs.append([p, p])
        last = p
    for a, b in runs:
        if math.dist(a, b) >= 40:
            lines.append(f'{label}: z {z}, ({a[0]:.0f}, {a[1]:.0f}) to ({b[0]:.0f}, {b[1]:.0f}), {math.dist(a, b) / 100:.1f} m')
unreal.log(f'REBUILD check_edges: {len(tops)} blocks, {tested} points, {len(lines)} open edges')
for line in lines:
    unreal.log('REBUILD open edge ' + line)
