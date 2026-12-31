"""Where along the way could a light sphere hang? Changes nothing. In the editor: Tools/run_scripts.sh check_sphere_walls
For every spot below it follows Tools/strata_route.txt a few steps back and forth and looks for walls that are flat, still and wide enough for SM_SphereSocket, close enough to wake while one
passes and with a floor in front. Prints them in the coordinates of the place, ready for place_lib.sphere(x, y, z, yaw)."""
import importlib
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import strata
importlib.reload(strata)

SPOTS = {'Sphere_Gallery': ('spiral', (970852, 14840, -47541)), 'Sphere_Blade': ('fans', (970414, 11500, -48000)), 'Sphere_Hood': ('fans', (971855, 3810, -47596)),
         'Sphere_Garden': ('dawn', (991010, -40040, -35200)), 'Sphere_Corner': ('dawn', (988920, -40240, -35520)), 'Sphere_Ring_Low': ('cistern', (967891, 30637, -46900)),
         'Sphere_Cut': ('stacks', (1010700, -69600, -33800)), 'Sphere_Facade': ('stacks', (1018060, -70200, -32300)), 'Sphere_Balance': ('weights', (-15936, 1360, -48100)),
         'Sphere_Prop': ('board', (-16140, 19120, -45200))}
WIDE, REACH, AHEAD = 45.0, 420.0, 2600.0
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'/Game/Stratum/Maps/{strata.MAP}')
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def ray(a, b):
    """Distance, normal and component of the first solid thing."""
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(*a), unreal.Vector(*b), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple() if hit else None
    if not t or not t[0]:
        return None
    return math.dist(a, (t[4].x, t[4].y, t[4].z)), t[7], t[10]


def way():
    points = []
    for line in open(os.path.join(HERE, '..', 'strata_route.txt'), encoding='utf-8'):
        w = line.split()
        if len(w) > 3 and w[0] in ('walk', 'sprint', 'part', 'place'):
            points.append(tuple(map(float, w[1:4])))
    return points


points, RESULT = way(), {}
for name, (place, spot) in SPOTS.items():
    k = min(range(len(points)), key=lambda i: math.dist(points[i], spot))
    path = []
    for step in (-1, 1):
        i, gone = k, 0.0
        while 0 < i + step < len(points) and gone < AHEAD:
            a, b = points[i], points[i + step]
            d = math.dist(a, b)
            if d > 2500:
                break
            path += [tuple(a[c] + (b[c] - a[c]) * n * 100 / d for c in range(3)) + (step * (gone + n * 100),) for n in range(int(d // 100))]
            gone += d
            i += step
    a0 = strata.to_map(place, 0, 0, 0)
    ex = [(strata.to_map(place, 1000, 0, 0)[c] - a0[c]) / 1000 for c in range(3)]
    turn = math.degrees(math.atan2(ex[1], ex[0]))
    found = {}
    for x, y, z, along in path:
        floor = ray((x, y, z + 60), (x, y, z - 60))
        if not floor or floor[1].z < 0.99:
            continue
        for angle in range(0, 360, 15):
            c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            hits = [ray((x - s * side, y + c * side, z + up), (x - s * side + c * REACH, y + c * side + s * REACH, z + up)) for side in (-WIDE, 0, WIDE) for up in (25, 120, 200)]
            if any(h is None for h in hits):
                continue
            d, n, comp = hits[4]
            if abs(n.z) > 0.02 or -(n.x * c + n.y * s) < 0.985 or max(h[0] for h in hits) - min(h[0] for h in hits) > 6 or d < 130 or not comp or comp.mobility == unreal.ComponentMobility.MOVABLE:
                continue
            wx, wy = x + c * d, y + s * d
            stand = ray((wx - c * 150, wy - s * 150, z + 60), (wx - c * 150, wy - s * 150, z - 60))
            if not stand or stand[1].z < 0.99 or abs(stand[0] - floor[0]) > 3:
                continue
            e = [wx - a0[0], wy - a0[1], z + 60 - floor[0] - a0[2]]
            own = (round(e[0] * ex[0] + e[1] * ex[1]), round(-e[0] * ex[1] + e[1] * ex[0]), round(e[2]))
            entry = (abs(along), round(along), own, round((angle + 180 - turn + 180) % 360 - 180), round(d), comp.get_owner().get_actor_label())
            key = (round(wx / 150), round(wy / 150), angle)
            if key not in found or entry < found[key]:
                found[key] = entry
    best = [f'{e[1]} cm on: {e[2]} yaw {e[3]}, {e[4]} from the way, {e[5]}' for e in sorted(found.values())[:14]]
    unreal.log(f'REBUILD {name}: ' + (' | '.join(best) or 'nothing'))
    RESULT[name] = len(best)
