"""Finds holes in closed rooms of L_World through which one could look out of the map: rays go in all directions from every place where somebody can stand,
and each one has to hit something. Run with Tools/run_scripts.sh check_leaks (about a minute). Doors are closed in the editor, so each room is checked on its own.
"""
import math

import unreal

A, B, G = (-11200, 1300, -45000), (898800, 1300, -45000), (903160, -800, -45240)       # train at both stations, control center: see build_world.py


def window(x, y, z, d):
    """Through the window of the control center, rays may leave."""
    far = (-20 - x) / d[0] if d[0] > 0 else -1
    return far > 0 and abs(y + far * d[1]) < 700 and 0 < z + far * d[2] < 770


def platform(x, y, z, d):
    """The platform behind the gate only gets its collision in the game."""
    return d[2] < 0 and y - z / d[2] * d[1] > -866


# name, origin, area of the floor, heights of the floor, where rays may leave. Rooms with an open side are left out
ROOMS = [
    ('Lift at the top', (0, 0, 0), (-10590, -10150, -1720, -1280), (150,), None),
    ('Deep hall', (0, 0, -45000), (-11490, -10760, -1910, -1090), (0,), None),
    ('Way to the line, corner', (0, 0, -45000), (-11910, -11520, -1640, -1360), (0,), None),
    ('Way to the line', (0, 0, -45000), (-11910, -11690, -1640, -740), (0,), None),
    ('Corridor of the weights', (-11380, -3200, -45000), (-110, 110, 400, 1260), (0,), None),
    ('Gate and way to the center', B, (1320, 1500, -4290, -960), (0,), platform),
    ('Behind the door of the center', B, (1520, 1850, -4290, -4110), (0,), None),
    ('Corridor of the center', G, (-2490, -1800, -2190, -2010), (240,), None),
    ('Corridor of the center, second part', G, (-1980, -1800, -2190, -1100), (240,), window),
    ('Control center, back', G, (-1990, -1500, -1070, 1070), (240, 160), window),
    ('Control center, front', G, (-1200, -120, -1070, 1070), (80, 0), window),
]
STEP, RAYS, FAR = 90, 260, 500000

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Stratum/Maps/L_World')
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def trace(a, b, complex_too=True):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(*a), unreal.Vector(*b), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, complex_too, [], unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple() if hit else None      # [0] blocking, [4] location


golden = math.pi * (3 - math.sqrt(5))
sky = []
for i in range(RAYS):
    z = 1 - 2 * (i + 0.5) / RAYS
    r = math.sqrt(1 - z * z)
    sky.append((r * math.cos(golden * i), r * math.sin(golden * i), z))

lines, tested = [], 0
for name, o, (x0, x1, y0, y1), floors, may_leave in ROOMS:
    places, leaks = 0, {}
    nx, ny = max(1, round((x1 - x0) / STEP)), max(1, round((y1 - y0) / STEP))
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = o[0] + x0 + (x1 - x0) * i / nx, o[1] + y0 + (y1 - y0) * j / ny
            for floor in floors:
                z = o[2] + floor
                down = trace((x, y, z + 60), (x, y, z - 30))
                if not down or not down[0] or abs(down[4].z - z) > 8:
                    continue
                places += 1
                for up in (100, 170):
                    turn = (i * 7 + j * 3 + up) % 11 / 11           # not the same directions everywhere
                    for dx, dy, dz in sky:
                        c, s = math.cos(turn), math.sin(turn)
                        d = dx * c - dy * s, dx * s + dy * c, dz
                        tested += 1
                        if may_leave and may_leave(x - o[0], y - o[1], floor + up, d):
                            continue
                        if not trace((x, y, z + up), (x + d[0] * FAR, y + d[1] * FAR, z + up + d[2] * FAR)):
                            leaks.setdefault((round(math.degrees(math.atan2(d[1], d[0])) / 30) * 30, round(math.degrees(math.asin(d[2])) / 30) * 30), []).append((x - o[0], y - o[1], up, *d))
                break
    lines.append(f'{name}: {places} places, {sum(map(len, leaks.values()))} rays leave the map')
    for (yaw, pitch), at in sorted(leaks.items(), key=lambda v: -len(v[1]))[:6]:
        lines.append(f'    {len(at)} rays, yaw about {yaw}, pitch about {pitch}, for example from {at[0][0]:.0f} {at[0][1]:.0f}, {at[0][2]} above the floor to {at[0][3]:.3f} {at[0][4]:.3f} {at[0][5]:.3f}')
unreal.log(f'REBUILD check_leaks: {tested} rays')
for line in lines:
    unreal.log('REBUILD leaks: ' + line)
RESULT = lines
