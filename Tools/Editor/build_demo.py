"""Builds the 10-minute demo in /Game/Stratum/Maps/L_Demo. Units are cm. Safe to run again: actors are found by label and updated,
so their names and files stay the same. The route is described in docs/spoilers/DEMO_ROUTE.md.

Also writes Tools/demo_route.txt, the waypoints for the automatic test (Source/Stratum/Dev/StratumRouteTest.h).
With -DemoSimple on the command line, planks and ramps replace gaps and ladder.

With -World it builds the same place as the beginning of L_World, the one map of the game: with a way on (world_down.py) and
Tools/world_route.txt instead. Tools/world.sh runs it together with build_world.py, which adds everything after the lift.
"""
import importlib
import math
import random
import sys

import unreal

sys.path.insert(0, unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Tools/Editor')
import coplanar
import growth_shapes
import keep_out
import map_lib
importlib.reload(coplanar)
importlib.reload(growth_shapes)
importlib.reload(keep_out)
importlib.reload(map_lib)

WORLD = '-World' in unreal.SystemLibrary.get_command_line().split()
MAP = '/Game/Stratum/Maps/' + ('L_World' if WORLD else 'L_Demo')
KIT = '/Game/Stratum/Greybox'
TAG = 'Demo'
HALF = 10000        # half the shaft width
Z_MIN, Z_MAX = -30000, 40000
SIMPLE = '-DemoSimple' in unreal.SystemLibrary.get_command_line()

START = 150         # floor of the corridor and the south ledge
RING = -2500        # ring around the pillar
GALLERY = -1400     # gallery, jumping part and power station
LOBBY = -4500       # bottom of the lift
TOP = 10500         # top of the lift, edge and far platform
LIFT_X, LIFT_Y = 9650, -7500
HOUSING = 3000      # here the lift enters the closed shaft
SKY = 9300          # here the closed shaft opens into the big space
DOCK = 650
GATE = 3500         # middle of the gate. Further west the pillar would hide it from the start door

lib = unreal.EditorAssetLibrary
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rng = random.Random(2027)
mesh_cache = {}
batches = {}
counts = {}
problems = []


# --- Map ---------------------------------------------------------------------

if lib.does_asset_exist(MAP):
    levels.load_level(MAP)
else:
    levels.new_level(MAP, True)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
world.get_world_settings().set_editor_property('default_game_mode', unreal.StratumGameMode)
existing = {a.get_actor_label(): a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG) or (a.actor_has_tag('Bench') and not WORLD)}
used = set()


# --- Helpers -----------------------------------------------------------------

def mesh(name):
    if name not in mesh_cache:
        mesh_cache[name] = lib.load_asset(f'{KIT}/{name}') if lib.does_asset_exist(f'{KIT}/{name}') else None
        if not mesh_cache[name]:
            problems.append(f'mesh {name} is missing')
    return mesh_cache[name]


def cls(name):
    """A class that may not be compiled yet."""
    found = getattr(unreal, name, None)
    if not found and f'class {name} is missing' not in problems:
        problems.append(f'class {name} is missing')
    return found


def put(obj, **values):
    for key, value in values.items():
        try:
            obj.set_editor_property(key, value)
        except Exception as error:
            problems.append(f'{obj.get_name()}.{key}: {str(error)[:120]}')


def spawn(kind, label, folder, x=0.0, y=0.0, z=0.0, yaw=0.0, pitch=0.0, scale=None):
    location, rotation = unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw)
    if label in used:
        raise RuntimeError(f'{label} is used twice')
    used.add(label)
    a = existing.get(label)
    if a and a.get_class() == kind.static_class():
        a.modify(True)      # otherwise the change is not saved
        a.set_actor_location_and_rotation(location, rotation, False, True)
    else:
        if a:
            actors.destroy_actor(a)
        a = actors.spawn_actor_from_class(kind, location, rotation)
        a.set_actor_label(label)
        a.set_folder_path(folder)
        a.set_editor_property('is_spatially_loaded', False)
    # In L_World, whatever is only looked at is hidden while the player is far away, see StratumLoadArea
    far = WORLD and map_lib.is_scenery(kind) and not label.startswith('World_')
    a.tags = [TAG, *map_lib.label_tag(kind, label), *(['Far_Shaft_Fog' if kind == unreal.ExponentialHeightFog else 'Far_Shaft'] if far else [])]
    if scale:
        a.set_actor_scale3d(unreal.Vector(*scale))
    return a


def add(group, name, x, y, z, yaw=0.0, pitch=0.0, scale=(1, 1, 1), collide=False, roll=0.0):
    """Queues one instance. Instances with the same group and mesh end up in one actor."""
    batches.setdefault((group, name, collide), []).append([x, y, z, yaw, pitch, roll, list(scale)])


def block(group, x0, x1, y0, y1, z0, z1, collide=True):
    """A plain box between two corners."""
    add(group, 'SM_Block', (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2,
        scale=((x1 - x0) / 100, (y1 - y0) / 100, (z1 - z0) / 100), collide=collide)


def turned(group, x, y, top, length, width, thick, yaw, pitch=0.0, collide=True):
    """A box turned by any angle, given by the middle of its top."""
    down = unreal.Rotator(pitch=pitch, yaw=yaw).get_up_vector() * (-thick / 2)
    add(group, 'SM_Block', x + down.x, y + down.y, top + down.z, yaw=yaw, pitch=pitch,
        scale=(length / 100, width / 100, thick / 100), collide=collide)


def room(group, x0, x1, y0, y1, z0, z1, doors=(), wall=100, sides='-x+x-y+y'):
    """Walls, floor and ceiling around an inner box. `doors`: (side, from, to, height), height 0 is up to the ceiling."""
    block(group, x0 - wall, x1 + wall, y0 - wall, y1 + wall, z0 - wall, z0)
    block(group, x0 - wall, x1 + wall, y0 - wall, y1 + wall, z1, z1 + wall)
    for side in ('-x', '+x', '-y', '+y'):
        if side not in sides:
            continue
        along_y = side[1] == 'x'
        a0, a1 = (y0, y1) if along_y else (x0, x1)
        fixed = {'-x': (x0 - wall, x0), '+x': (x1, x1 + wall), '-y': (y0 - wall, y0), '+y': (y1, y1 + wall)}[side]

        def piece(u0, u1, low, high):
            if u1 - u0 < 1 or high - low < 1:
                return
            if along_y:
                block(group, *fixed, u0, u1, low, high)
            else:
                block(group, u0, u1, *fixed, low, high)

        at = a0
        for _, d0, d1, h in sorted(d for d in doors if d[0] == side):
            piece(at, d0, z0, z1)
            if h:
                piece(d0, d1, z0 + h, z1)
            at = d1
        piece(at, a1, z0, z1)


def rail(group, x0, y0, x1, y1, z):
    """A railing on the edge of a ledge: thin bars to see, and an invisible wall of the same height to lean on."""
    length = math.hypot(x1 - x0, y1 - y0)
    yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
    for h in (38, 74, 110):
        turned(group, (x0 + x1) / 2, (y0 + y1) / 2, z + h, length, 5, 5, yaw, collide=False)
    n = max(1, round(length / 200))
    for i in range(n + 1):
        turned(group, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, z + 108, 4, 4, 108, yaw, collide=False)
    turned('Route/Clip', (x0 + x1) / 2, (y0 + y1) / 2, z + 110, length, 10, 110, yaw)


def beside(start, end, t, side):
    """A point next to the railing of a bridge, and the direction of the bridge."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    flat = math.hypot(dx, dy)
    return (start[0] + dx * t - dy / flat * side, start[1] + dy * t + dx / flat * side, start[2] + (end[2] - start[2]) * t), math.degrees(math.atan2(dy, dx))


def bridge_rail(start, end, side, x):
    """Where the railing on one side of a bridge (1 left, -1 right) crosses the edge of a platform."""
    a, b = beside(start, end, 0, 194 * side)[0], beside(start, end, 1, 194 * side)[0]
    return x, a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])


def bridge(group, start, end, name='SM_Walkway', truss=True, caps=True):
    """Walkways from one point to another at any angle and slope. Flat caps make a clean joint with the platforms."""
    dx, dy, dz = (end[i] - start[i] for i in range(3))
    flat = math.hypot(dx, dy)
    length = math.sqrt(flat * flat + dz * dz)
    yaw, pitch = math.degrees(math.atan2(dy, dx)), math.degrees(math.atan2(dz, flat))
    n = max(1, round(length / 1000))
    for i in range(n):
        x, y, z = (start[k] + (end[k] - start[k]) * i / n for k in range(3))
        add(group, name, x, y, z, yaw=yaw, pitch=pitch, scale=(length / n / 1000, 1, 1), collide=True)
        if truss:
            add(group, 'SM_Truss', x, y, z - 220, yaw=yaw, pitch=pitch, scale=(length / n / 1000, 1, 1))
    if caps:
        ux, uy = dx / flat, dy / flat
        turned(group, start[0] - ux * 198, start[1] - uy * 198, start[2] - 1, 400, 400, 40, yaw)
        turned(group, end[0] + ux * 198, end[1] + uy * 198, end[2] - 1, 400, 400, 40, yaw)
    return yaw


# The large flat parts of each mesh, relative to its origin
FLAT_PARTS = {
    'SM_Block': [((-50, -50, -50), (50, 50, 50))],
    'SM_Walkway': [((0, -200, -12), (1000, 200, 0))], 'SM_Walkway_Open': [((0, -200, -12), (1000, 200, 0))],
    'SM_Deck_Slab': [((-200, -200, -50), (200, 200, 0))], 'SM_Beam': [((0, -30, -40), (1000, 30, 0))],
    'SM_Wall_A': [((-100, -500, 0), (0, 500, 1000))], 'SM_Wall_B': [((-100, -500, 0), (0, 500, 1000))], 'SM_Wall_C': [((-100, -500, 0), (0, 500, 1000))],
    'SM_LightStrip': [((-6, -200, -12), (6, 200, 12))], 'SM_LightStrip_Warm': [((-6, -200, -12), (6, 200, 12))],
}


def prevent_flicker():
    """Moves faces apart that would lie in exactly one plane, see coplanar.py."""
    boxes = []
    for (group, name, collide), rows in batches.items():
        if group == 'Route/Clip' or group.startswith('Far') or name not in FLAT_PARTS:
            continue
        for row in rows:
            x, y, z, yaw, pitch, roll, scale = row
            if roll:
                continue
            for low, high in FLAT_PARTS[name]:
                boxes.append(coplanar.Box((x, y, z), yaw, pitch, [low[k] * scale[k] for k in range(3)], [high[k] * scale[k] for k in range(3)],
                                          name != 'SM_Block', f'{group} {name}', row if name == 'SM_Block' else None))
    count, rest = coplanar.separate(boxes)
    for box in boxes:
        if box.source:
            middle = [(box.low[i] + box.high[i]) / 2 for i in range(3)]
            for k in range(3):
                box.source[k] = box.origin[k] + sum(box.axes[i][k] * middle[i] for i in range(3))
            box.source[6] = [(box.high[i] - box.low[i]) / 100 for i in range(3)]
    return count, rest


def flush():
    for (group, name, collide), rows in batches.items():
        transforms = [unreal.Transform(location=[x, y, z], rotation=unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), scale=scale)
                      for x, y, z, yaw, pitch, roll, scale in rows]
        if not mesh(name):
            continue
        a = spawn(unreal.StratumInstancedMesh, f'{group}_{name}{"" if collide else "_NC"}'.replace('/', '_'), f'Demo/{group}')
        c = a.get_editor_property('instances')
        c.clear_instances()
        c.set_static_mesh(mesh(name))
        c.set_editor_property('instance_lod_distance_scale', map_lib.lod_distance(name))
        c.set_collision_profile_name('BlockAll' if collide else 'NoCollision')
        c.set_visibility(group != 'Route/Clip')
        c.add_instances(transforms, False, True)
        counts[name] = counts.get(name, 0) + len(transforms)


ROUTE = []


def go(command, *values):
    ROUTE.append(' '.join([command] + [str(round(v, 2) if abs(v) < 10 else round(v)) if isinstance(v, float) else str(v) for v in values]))


# --- Shaft walls -------------------------------------------------------------

COLUMNS = {'door': 500, 'shortcut': 4500, 'dock': 6500, 'exit': 4500, 'power': 5500}


DOWN_U = -1500                                      # L_World: here the lift down runs behind the wall
DOWN_VIEWS = ((-11000, -8000), (-26000, -20000))    # and here it passes openings


def wall_missing(side, u, z):
    """Cells of 10 x 10 m that are built by hand or left open."""
    if side == 'South':
        if WORLD and u == DOWN_U and (z == 0 or any(low <= z < high for low, high in DOWN_VIEWS)):     # the lift down, see world_down.py
            return True
        return z == 0 and u in (COLUMNS['door'], COLUMNS['shortcut'], COLUMNS['dock'])
    if side == 'North':
        if z == -2000 and u in (COLUMNS['exit'], COLUMNS['power']):
            return True
        if abs(u - LIFT_Y) <= 1000 and 9000 <= z < 13000:           # where the lift comes out
            return True
        if u == LIFT_Y and z in (7000, 8000):                       # slits
            return True
        return abs(u - GATE) < 1500 and 10000 <= z < 14000              # the gate
    return False


SIDES = {  # position along the wall and yaw that faces inwards
    'South': (lambda u: (-HALF, u), 0),
    'North': (lambda u: (HALF, u), 180),
    'West': (lambda u: (u, -HALF), 90),
    'East': (lambda u: (u, HALF), -90),
}
PIPES = (-8200, -7900, -4600, 3100, 3400, 7700)

for side, (at, yaw) in SIDES.items():
    inward = unreal.Rotator(yaw=yaw).get_forward_vector()
    for z in range(Z_MIN, Z_MAX, 1000):
        band = f'Walls/{side}_{(z - Z_MIN) // 10000}'
        for i in range(20):
            u = -HALF + 500 + i * 1000
            choice = rng.choice(['SM_Wall_A', 'SM_Wall_B', 'SM_Wall_C'])
            if not wall_missing(side, u, z):
                x, y = at(u)
                add(band, choice, x, y, z, yaw=yaw, collide=True)
        for u in PIPES:
            cell = math.floor(u / 1000) * 1000 + 500
            on_route = (side == 'North' and -5000 <= z < -1000) or (side == 'South' and -1000 <= z < 2000)
            if not wall_missing(side, cell, z) and not on_route:
                x, y = at(u)
                add(band, 'SM_Pipe', x + inward.x * 160, y + inward.y * 160, z, yaw=yaw)
    # Big volumes sticking out of the walls, away from the route
    for _ in range(26):
        z, u, s = rng.uniform(Z_MIN, Z_MAX - 5000), rng.uniform(-7000, 7000), rng.uniform(0.5, 1.3)
        kind = rng.choice(['SM_Mega_A', 'SM_Mega_B'])
        near = -9500 < z < 15000
        if side in ('South', 'North') and near:
            continue
        if side in ('East', 'West') and near:
            u, s = u * 0.55, min(s, 0.9)
        if WORLD and side == 'South' and abs(u - DOWN_U) < 2500 * s + 560 and any(z < high and z + 5000 * s > low for low, high in DOWN_VIEWS):
            continue
        x, y = at(u)
        add(f'Mega/{side}', kind, x, y, z, yaw=yaw, scale=(s, s, s))

for cx in (-HALF, HALF):    # the wall planes leave a crack in the corners
    for cy in (-HALF, HALF):
        for z in range(Z_MIN, Z_MAX, 10000):
            block('Walls/Corners', cx - 120, cx + 120, cy - 120, cy + 120, z, z + 10000, collide=False)

for z in range(Z_MIN, Z_MAX, 1000):
    band = f'Pillar/{(z - Z_MIN) // 10000}'
    for u in (-500, 500):
        for yaw, (x, y) in {0: (1002, u), 180: (-1002, u), 90: (u, 1002), -90: (u, -1002)}.items():   # 2 cm out, or their ends would lie in the plane of the next side
            add(band, rng.choice(['SM_Wall_A', 'SM_Wall_B', 'SM_Wall_C']), x, y, z, yaw=yaw, collide=True)
block('Route/Pillar', -950, 950, -950, 950, -7000, 13000)

# Bridges that only exist to be seen
for n in range(30):
    z = rng.uniform(Z_MIN + 2000, Z_MAX - 2000)
    offset = rng.choice([-1, 1]) * rng.uniform(1800, 8500)
    along_x = rng.random() < 0.5
    if -8000 < z < 14500:
        continue
    for i in range(20):
        u = -HALF + i * 1000
        x, y, yaw = (u, offset, 0) if along_x else (offset, u, 90)
        add(f'Bridges/{int(z - Z_MIN) // 20000}', 'SM_Walkway', x, y, z, yaw=yaw)
        add(f'Bridges/{int(z - Z_MIN) // 20000}', 'SM_Truss', x, y, z - 220, yaw=yaw)
# From the lift down three of them are seen at once, in parallel. So one is broken, and one has sunk at one end
for name, dz in (('SM_Walkway', 0), ('SM_Truss', -220)):
    rows = batches[('Bridges/0', name, False)]
    rows[:] = [r for r in rows if not (abs(r[2] - dz + 18994) < 2 and r[1] in (-3000, -2000))]
    for r in rows:
        if abs(r[2] - dz + 23351) < 2:
            r[2], r[4] = r[2] + 0.08 * r[1], math.degrees(math.atan(0.08))
for y, yaw, bend in ((-3000, 90, -24), (-1000, -90, -9)):
    add('Bridges/0', 'SM_Deck_Broken', -5931, y, -18994, yaw=yaw)
    add('Bridges/0', 'SM_Truss', -5931, y, -19214, yaw=yaw, pitch=bend, scale=(0.4, 1, 1))
for z, y in ((5200, -8700), (8600, 8800)):      # two that frame the ride up
    for i in range(20):
        add('Bridges/Near', 'SM_Walkway', -HALF + i * 1000, y, z)
        add('Bridges/Near', 'SM_Truss', -HALF + i * 1000, y, z - 220)

# --- Mechanism helpers -------------------------------------------------------

ACT = unreal.StratumControlAction


def mover(label, name, x, y, z, offset, speed, yaw=0.0, powered=True, sounds=None):
    m = spawn(unreal.StratumMover, label, 'Demo/Mechanisms', x, y, z, yaw)
    m.get_editor_property('moving_mesh').set_static_mesh(mesh(name))
    m.set_editor_property('end_offset', unreal.Vector(*offset))
    m.set_editor_property('speed', speed)
    m.set_editor_property('powered', powered)
    if sounds:
        put(m, loop_sound=sounds[0], start_sound=sounds[1], stop_sound=sounds[2])
    return m


def effects(control, targets):
    """targets: (actor, action, delay)"""
    kind = cls('StratumControlEffect')
    if not kind:
        return
    entries = []
    for target, action, delay in targets:
        if target:
            e = kind()
            put(e, target=target, action=action, delay=delay)
            entries.append(e)
    control.set_editor_property('effects', entries)


def button(label, target, action, x, y, z, yaw, attach=None, once=False):
    b = spawn(unreal.StratumControl, label, 'Demo/Mechanisms', x, y, z, yaw)
    b.get_editor_property('mesh').set_static_mesh(mesh('SM_Button'))
    b.set_editor_property('target', target)
    b.set_editor_property('action', action)
    if once:
        put(b, once=True)
    if attach:
        b.root_component.attach_to(attach.get_editor_property('moving_mesh'), '', unreal.AttachLocation.KEEP_WORLD_POSITION)
    return b


def light_row(label, lamps, interval=0.35, thud=False, max_lights=0, intensity=30.0, radius=2500.0):
    """Lamps that are dark until something switches them on. lamps: (x, y, z, yaw, scale)"""
    for x, y, z, yaw, scale in lamps:
        add('Light/Dead', 'SM_LightStrip_Dead', x, y, z, yaw=yaw, scale=(scale[0] * 0.9, scale[1] * 1.02, scale[2] * 0.9))
    kind = cls('StratumLightRow')
    if not kind:
        return None
    x0, y0, z0 = lamps[0][:3]
    r = spawn(kind, label, 'Demo/Light', x0, y0, z0)
    r.set_editor_property('lamp_mesh', mesh('SM_LightStrip_Warm'))
    r.set_editor_property('lamps', [unreal.Transform(location=[x - x0, y - y0, z - z0], rotation=unreal.Rotator(yaw=yaw), scale=scale)
                                    for x, y, z, yaw, scale in lamps])
    put(r, interval=interval, thud=thud, max_lights=max_lights, light_intensity=intensity, light_radius=radius)
    return r


def sphere(label, x, y, z, yaw, rows, touch=300):
    """`touch`: how close the player has to come. Wide enough that nobody walks past without waking it."""
    add('Route/Sockets', 'SM_SphereSocket', x, y, z, yaw=yaw, collide=True)
    kind = cls('StratumLightSphere')
    if not kind:
        return None
    forward = unreal.Rotator(yaw=yaw).get_forward_vector()
    s = spawn(kind, label, 'Demo/Mechanisms', x + forward.x * 45, y + forward.y * 45, z + 120, yaw)
    if mesh('SM_SphereSocket'):
        s.get_editor_property('sphere').set_material(0, lib.load_asset(f'{KIT}/M_Sphere'))
    s.set_editor_property('respawn_offset', unreal.Vector(130, 0, -120))
    s.set_editor_property('respawn_yaw', 0.0)
    s.set_editor_property('touch_distance', float(touch))
    s.set_editor_property('lights', [r for r in rows if r])
    return s


# --- 0: corridor -------------------------------------------------------------

R = 'Route/Start'
room(R, -13800, -12000, -900, -600, START, START + 260, [('+y', -12300, -12000, 0)])
room(R, -12300, -12000, -600, 650, START, START + 260, [('+x', 350, 650, 0)], sides='-x+x+y')
room(R, -12000, -11000, 350, 650, START, START + 260, sides='-y+y')
room(R, -11000, -10100, 200, 800, START, START + 400, [('-x', 350, 650, 260)], sides='-x-y+y')


def door_wall(group, x0, x1, y, z_cell, floor, height=350, width=300):
    """Fills one wall cell of 10 x 10 m around a doorway."""
    block(group, x0, x1, y - 500, y + 500, z_cell, floor)
    block(group, x0, x1, y - 500, y - width / 2, floor, z_cell + 1000)
    block(group, x0, x1, y + width / 2, y + 500, floor, z_cell + 1000)
    block(group, x0, x1, y - width / 2, y + width / 2, floor + height, z_cell + 1000)


DOOR_SOUNDS = ('Door_Loop', 'None', 'Door_Stop')
LIFT_SOUNDS = ('Lift_Loop', 'Lift_Start', 'Lift_Stop')
door_wall(R, -10100, -10000, 500, 0, START)
door = mover('Door_Start', 'SM_Door', -10050, 500, START, (0, 0, 345), 110, sounds=DOOR_SOUNDS)
button('Button_Door_Start', door, ACT.TOGGLE, -10250, 800, START + 125, -90)
spawn(unreal.PlayerStart, 'PlayerStart', 'Demo/Mechanisms', -13600, -750, START + 95)

go('part', -13600, -750, START)
go('walk', -12150, -750, START)
go('walk', -12150, 500, START)
go('walk', -11300, 500, START)
go('shot', '01_Corridor', 0, 0)
go('walk', -10300, 620, START)
go('use', 'Button_Door_Start')
go('wait', 'Door_Start', 1)
go('walk', -10300, 500, START)
go('shot', '02_Door', 0, 5)

# --- 1: south ledge ----------------------------------------------------------

R = 'Route/South'
WALL_S = -9950      # in front of the wall relief
block(R, -10000, -9000, -500, 1500, START - 60, START)
block(R, -10000, -9500, -2500, -500, START - 60, START)
block(R, -10000, -9500, 1500, 2400, START - 60, START)
block(R, -10000, -9500, 2600, 5300, START - 60, START)
# Practice gap: 2 m wide, 80 cm deep, with a step out on both sides
block(R, -10000, -9500, 2350, 2650, START - 140, START - 80)
block(R, -10000, -9800, 2400, 2600, START - 80, START - 40)
if SIMPLE:
    block(R, -9900, -9600, 2390, 2610, START - 20, START)
# First drops: 0.5 m, then 1 m
block(R, -10000, -9500, 5300, 6100, START - 250, START - 50)
block(R, -10000, -8900, 6100, 7700, -200, 0)
# Closed except at the quiet end and beside the first bridge. Tools/run_scripts.sh check_edges lists the open edges
rail(R, -9000, -500, -9000, 1500, START)
rail(R, -9500, -500, -9000, -500, START)
rail(R, -9000, 1500, -9500, 1500, START)
rail(R, -9500, -1900, -9500, -500, START)
rail(R, -9500, 1500, -9500, 2400, START)
rail(R, -9500, 2400, -9500, 2600, START - 80)
rail(R, -9500, 2600, -9500, 5300, START)
rail(R, -9500, 5300, -9500, 6100, START - 50)
rail(R, -10000, 7700, -8900, 7700, 0)
B1 = (-8880, 6950, 0), (-1640, 1330, RING)       # first and second bridge
B2 = (1640, -1330, RING), (7380, -6750, LOBBY)
rail(R, -8900, 6100, *bridge_rail(*B1, -1, -8900), 0)       # the other side of the bridge is open
rail(R, -9500, 6100, -8900, 6100, 0)

row_south = light_row('Row_South', [(-9945, y, START + 330 - (150 if y > 6100 else 0), 0, (1, 0.6, 1)) for y in range(-2250, 7600, 700)
                                    if abs(y - 500) > 300 and abs(y - 4500) > 300], 0.3, max_lights=4, intensity=14, radius=1800)
sphere('Sphere_1', -9950, 1250, START, 0, [row_south])

go('walk', -9750, 500, START)
go('shot', '03_FirstView', 0, 12)
go('shot', '04_FirstView_Gate', 9, 27)
go('walk', -9080, 700, START)
go('shot', '05_FirstView_Down', 20, -45)
go('walk', -9760, -2000, START)
go('shot', '06_Nook', 30, 5)
go('walk', -9750, 1250, START)
go('expect', 'Sphere_1')
go('shot', '07_Sphere_1', 180, -8)
go('jump', -9700, 2350, -9700, 2760, START)
go('walk', -9650, 4500, START)
go('shot', '08_ShortcutDoor', 180, 0)
go('walk', -9750, 5700, START - 50)
go('walk', -9500, 6900, 0)
go('shot', '09_Dock', 140, 35)
go('shot', '10_FirstBridge', -37, -10)

# --- 2: first bridge, ring, second bridge ------------------------------------

R = 'Route/Middle'
bridge(R, *B1)
block(R, -1600, -1000, -1600, 1600, RING - 60, RING)
block(R, 1000, 1600, -1600, 1600, RING - 60, RING)
block(R, -1000, 1000, 1000, 1600, RING - 60, RING)
block(R, -1000, 1000, -1600, -1000, RING - 60, RING)
# The two corners where the bridges arrive are open
rail(R, -1600, -1600, -1600, 950, RING)
rail(R, -1150, 1600, 1600, 1600, RING)
rail(R, -1600, -1600, 1050, -1600, RING)
rail(R, 1600, -900, 1600, 1600, RING)
bridge(R, *B2)

go('walk', -8880, 6950, 0)
go('walk', -5260, 4140)
go('shot', '11_OnFirstBridge', -37, 5)
go('shot', '12_BridgeBack', 143, 20)
go('walk', -1450, 1190, RING)
go('walk', -1300, -1300, RING)
go('walk', 1450, -1150, RING)
go('shot', '13_SecondBridge', -43, -8)
go('walk', 1640, -1330, RING)
go('walk', 7600, -6950, LOBBY)
go('shot', '14_Lobby', 0, 5)
go('walk', 9100, -7500, LOBBY)
go('walk', 9600, -7420, LOBBY)
go('use', 'Button_Lift_Inside')
go('still', 'Lift')
go('walk', 9100, -7500, LOBBY)
go('walk', 7600, -6950, LOBBY)
go('walk', 1640, -1330, RING)
go('walk', 1300, -1300, RING)

# --- 3: gallery --------------------------------------------------------------

R = 'Route/Gallery'
add(R, 'SM_Stair', -800, 1300, RING - 0.5, collide=True)
block(R, 0, 700, 1000, 1600, -2040, -2000)
rail(R, 0, 1600, 700, 1600, -2000)
block(R, 700, 760, 1000, 1600, -2000, GALLERY - 60)
block(R, 700, 1700, 1000, 1700, GALLERY - 60, GALLERY)
rail(R, 760, 1700, 1700, 1700, GALLERY)
if SIMPLE:
    turned(R, 350, 1300, -1690, 930, 200, 10, 0, 40.6)
elif cls('StratumLadder'):
    ladder = spawn(unreal.StratumLadder, 'Ladder_Gallery', 'Demo/Mechanisms', 685, 1300, -2000, 180)
    ladder.set_editor_property('segment_mesh', mesh('SM_Ladder'))
    ladder.set_editor_property('height', 600.0)
row_pillar = light_row('Row_Pillar', [(x, y, GALLERY + 420, yaw, (1, 0.6, 1)) for yaw, spots in {
    90: [(-700, 1055), (0, 1055), (700, 1055)], 180: [(-1055, 700), (-1055, 0), (-1055, -700)], -90: [(-700, -1055), (0, -1055), (700, -1055)],
    0: [(1055, -700), (1055, 0), (1055, 700)]}.items() for x, y in spots], 0.25, max_lights=4, intensity=18, radius=2200)
sphere('Sphere_2', 1150, 1045, GALLERY, 90, [row_pillar], 330)

go('walk', 1300, 1500, RING)
go('walk', 800, 1520, RING)
go('walk', -950, 1520, RING)
go('walk', -950, 1300, RING)
go('walk', 200, 1300, -2000)
go('shot', '15_Ladder', 0, 20)
if SIMPLE:
    go('walk', 900, 1300, GALLERY)
else:
    go('climb', 685, 1300, -2000, GALLERY, 180)
go('walk', 1250, 1350, GALLERY)
go('expect', 'Sphere_2')
go('shot', '16_JumpPart', 30, -8)

# --- 4: jumping part ---------------------------------------------------------

R = 'Route/Jumps'
J0, J1 = (1700, 1400), (8900, 5500)
J_LEN = math.hypot(J1[0] - J0[0], J1[1] - J0[1])
J_YAW = math.degrees(math.atan2(J1[1] - J0[1], J1[0] - J0[0]))


def on_jumps(s, side=0.0):
    c, n = math.cos(math.radians(J_YAW)), math.sin(math.radians(J_YAW))
    return J0[0] + c * s - n * side, J0[1] + n * s + c * side


def jump_piece(s0, s1, name, dz=0.0, width=1.0, native=1000.0, center=False, truss=True):
    x, y = on_jumps((s0 + s1) / 2 if center else s0)
    add(R, name, x, y, GALLERY + dz, yaw=J_YAW, scale=((s1 - s0) / native, width, 1), collide=True)
    if truss:
        x, y = on_jumps(s0)
        add(R, 'SM_Truss', x, y, GALLERY + dz - 260, yaw=J_YAW, scale=((s1 - s0) / 1000, 0.8, 0.8))


has = lambda name: lib.does_asset_exist(f'{KIT}/{name}')
SLAB = ('SM_Deck_Slab', 400.0, True) if has('SM_Deck_Slab') else ('SM_Walkway_Open', 1000.0, False)
BROKEN = ('SM_Deck_Broken', 500.0, False) if has('SM_Deck_Broken') else ('SM_Walkway_Open', 1000.0, False)
turned(R, *on_jumps(-190), GALLERY - 1, 400, 400, 40, J_YAW)
jump_piece(0, 1000, 'SM_Walkway')
jump_piece(1150, 1550, SLAB[0], native=SLAB[1], center=SLAB[2])
jump_piece(1750, 2250, BROKEN[0], native=BROKEN[1], center=BROKEN[2])
jump_piece(2450, 2850, SLAB[0], native=SLAB[1], center=SLAB[2])
if has('SM_Beam'):
    jump_piece(2850, 3850, 'SM_Beam', truss=False)
else:
    turned(R, *on_jumps(3350), GALLERY, 1000, 60, 40, J_YAW)
jump_piece(3850, 4250, SLAB[0], native=SLAB[1], center=SLAB[2])
jump_piece(4470, 4870, SLAB[0], dz=40, native=SLAB[1], center=SLAB[2])
jump_piece(5110, 5610, BROKEN[0], dz=-20, native=BROKEN[1], center=BROKEN[2])
jump_piece(5810, 6310, SLAB[0], native=SLAB[1], center=SLAB[2])
half = (J_LEN - 6310) / 2
jump_piece(6310, 6310 + half, 'SM_Walkway')
jump_piece(6310 + half, J_LEN, 'SM_Walkway')
turned(R, *on_jumps(J_LEN + 190), GALLERY - 1, 400, 400, 40, J_YAW)
JUMPS = [(1000, 1150, 0), (1550, 1750, 0), (2250, 2450, 0), (4250, 4470, 40), (4870, 5110, -20), (5610, 5810, 0)]
if SIMPLE:
    for s0, s1, _ in JUMPS:
        turned(R, *on_jumps((s0 + s1) / 2), GALLERY + 5, s1 - s0 + 60, 200, 10, J_YAW)

go('walk', *on_jumps(-100), GALLERY)
for n, (s0, s1, dz) in enumerate(JUMPS):
    if n == 3:
        go('walk', *on_jumps(2700), GALLERY)
        go('shot', '17_Beam', J_YAW, -15)
        go('walk', *on_jumps(2850), GALLERY)
        go('walk', *on_jumps(3900), GALLERY)
    go('walk' if SIMPLE else 'jump', *on_jumps(s0 - (40 if SIMPLE else 45)), *(() if SIMPLE else on_jumps(s1 + 110)), GALLERY + (dz if not SIMPLE else JUMPS[n - 1][2] if n else 0))
go('walk', *on_jumps(6100), GALLERY)
go('shot', '18_JumpPartBack', J_YAW + 180, -5)

# --- 5: power station and the point of no return -----------------------------

R = 'Route/Power'
block(R, 8900, 10000, 5050, 6300, GALLERY - 60, GALLERY)
rail(R, 8900, 5750, 8900, 6300, GALLERY)
rail(R, 8900, 6300, 9950, 6300, GALLERY)
block(R, 8800, 10000, 4950, 5050, GALLERY - 200, GALLERY + 500)      # keeps the exit apart
room(R, 10100, 11000, 4000, 6300, GALLERY, GALLERY + 390, sides='+x-y+y')
door_wall(R, 10000, 10100, COLUMNS['power'], -2000, GALLERY)
door_wall(R, 10000, 10100, COLUMNS['exit'], -2000, GALLERY)
block(R, 10000, 10100, 6000, 6300, GALLERY - 60, GALLERY + 400)
exit_door = mover('Door_Exit', 'SM_Door', 10050, COLUMNS['exit'], GALLERY, (0, 0, 345), 110, sounds=DOOR_SOUNDS)

N0 = 9400           # outer edge of the ledge along the north wall
S3 = -2000
block(R, N0, 10000, 4000, 4950, GALLERY - 200, GALLERY)
block(R, N0, 10000, 3500, 4000, GALLERY - 400, GALLERY - 200)
block(R, N0, 10000, 3000, 3500, GALLERY - 600, GALLERY - 400)
block(R, N0, 10000, 2200, 3000, S3 - 200, S3)
for y0, y1, z in ((4000, 4950, GALLERY), (3500, 4000, GALLERY - 200), (3000, 3500, GALLERY - 400), (2200, 3000, S3)):
    rail(R, N0, y0, N0, y1, z)

R = 'Route/North'
STAIRS = [(1400, -2500), (400, -3000), (-2500, -3500), (-3500, -4000), (-4500, LOBBY)]      # bottom of each flight
LANDINGS = [(1200, 1400, -2500), (100, 400, -3000), (-1700, -1400, -3000), (-2700, -2500, -3500), (-3700, -3500, -4000), (-4900, -4500, LOBBY)]
for y, z in STAIRS:
    add(R, 'SM_Stair', 9700, y, z - 0.5, yaw=90, collide=True)
for y0, y1, z in LANDINGS:
    block(R, N0, 10000, y0, y1, z - 60, z)
    rail(R, N0, y0, N0, y1, z)
# The tight passage between two volumes
block(R, N0 - 200, 10000, -1400, 100, -3400, -3000)
block(R, N0 - 200, 9645, -1400, 100, -3000, -1900)
block(R, 9755, 10000, -1400, 100, -3000, -1900)
block(R, 9645, 9755, -1400, 100, -2780, -1900)
row_north = light_row('Row_North', [(9945, y, z + 300, 180, (1, 0.6, 1)) for y, z in (
    (2600, S3), (1800, -2200), (1300, -2500), (800, -2700), (250, -3000), (-1550, -3000), (-2100, -3200), (-2600, -3500), (-3100, -3700), (-3600, -4000),
    (-4100, -4200), (-4700, LOBBY))], 0.4, max_lights=5, intensity=14, radius=1800)
sphere('Sphere_3', 9950, 2600, S3, 180, [row_north])

# A bridge that rises from below
lift_bridge = mover('Bridge_Lobby', 'SM_Walkway', 9700, -4900, LOBBY - 1400, (0, 0, 1398), 200, yaw=-90, sounds=LIFT_SOUNDS)
block(R, 9960, 9990, -4860, -4780, LOBBY, LOBBY + 150)
button('Button_Bridge', lift_bridge, ACT.MOVE_TO_END, 9958, -4820, LOBBY + 125, 180, once=True)
rail(R, N0, -4900, 9500, -4900, LOBBY)

# --- 6: lift -----------------------------------------------------------------

R = 'Route/Lift'
LY0, LY1 = LIFT_Y - 250, LIFT_Y + 250
block(R, 7400, 9400, -8400, -5900, LOBBY - 60, LOBBY)
block(R, 9400, 10000, LY1, -5900, LOBBY - 60, LOBBY)
block(R, 9400, 10000, -8400, LY0, LOBBY - 60, LOBBY)
rail(R, 7400, -8400, 7400, -7100, LOBBY)
rail(R, 7400, -8400, 10000, -8400, LOBBY)
rail(R, 7700, -5900, 9500, -5900, LOBBY)
# Closed shaft
block(R, 9280, 9400, LY0 - 100, LY1 + 100, HOUSING, SKY)
block(R, 9400, 10000, LY0 - 100, LY0, HOUSING, SKY)
block(R, 9400, 10000, LY1, LY1 + 100, HOUSING, SKY)
for z in range(7000, 9000, 250):        # slits: light and wind from the other side
    block(R, 10000, 10100, LIFT_Y - 500, LIFT_Y + 500, z, z + 215)
block(R, 10000, 10100, LIFT_Y - 1500, LIFT_Y + 1500, 9000, SKY)
# Behind the opening, the first shaft stays hidden
block(R, 9280, 9400, LIFT_Y - 1500, LIFT_Y + 1500, SKY, 13000)
block(R, 9400, 10100, LIFT_Y - 1600, LIFT_Y - 1500, SKY, 13000)
block(R, 9400, 10100, LIFT_Y + 1500, LIFT_Y + 1600, SKY, 13000)
block(R, 9280, 10100, LIFT_Y - 1600, LIFT_Y + 1600, 13000, 13200)
block(R, 9400, 10000, LIFT_Y - 1500, LY0 - 100, SKY - 60, SKY)
block(R, 9400, 10000, LY1 + 100, LIFT_Y + 1500, SKY - 60, SKY)

lift = mover('Lift', 'SM_Lift', LIFT_X, LIFT_Y, LOBBY, (0, 0, TOP - LOBBY), 300, powered=False, sounds=LIFT_SOUNDS)
button('Button_Lift_Inside', lift, ACT.TOGGLE, LIFT_X, LIFT_Y + 222, LOBBY + 125, -90, attach=lift)
if cls('StratumFallZone'):       # a fall into the open pit leads back to the lobby. Wider than the pit, a jump carries the body sideways
    pit = spawn(unreal.StratumFallZone, 'Fall_LiftPit', 'Demo/Mechanisms', LIFT_X + 50, LIFT_Y, LOBBY - 700)
    put(pit, extent=unreal.Vector(700, 900, 600), return_location=unreal.Vector(9100, LIFT_Y, LOBBY), return_yaw=0.0)
block(R, 9170, 9190, -7130, -7070, LOBBY, LOBBY + 150)
button('Button_Lift_Bottom', lift, ACT.MOVE_TO_START, 9168, -7100, LOBBY + 125, 180)

R = 'Route/Edge'
block(R, 9900, 11500, -9000, -6000, TOP - 200, TOP)
block(R, 9400, 9900, -9000, LY0, TOP - 60, TOP)
block(R, 9400, 9900, LY1, -6000, TOP - 60, TOP)
block(R, 10160, 10180, -7130, -7070, TOP, TOP + 150)
button('Button_Lift_Top', lift, ACT.MOVE_TO_END, 10182, -7100, TOP + 125, 0)
rail(R, 11500, -9000, 11500, -6500, TOP)
rail(R, 9900, -9000, 11500, -9000, TOP)
rail(R, 10100, -6000, 10900, -6000, TOP)

go('part', 7001, 4419, GALLERY)      # nothing before has to have happened for this
go('walk', 9500, 5500, GALLERY)
go('shot', '19_PowerStation', 0, 0)
go('walk', 10050, 5500, GALLERY)
go('walk', 10850, 5500, GALLERY)
go('use', 'Lever_Power')
go('sleep', 3)
go('wait', 'Door_Exit', 1)
go('walk', 10500, 4500, GALLERY)
go('walk', 10830, 4430, GALLERY)
go('use', 'Lamp_Found')
go('lamp', 0)
go('lamp', 1)
go('walk', 10500, 4500, GALLERY)
go('shot', '20_Exit', 180, 0)
go('walk', 9700, 4500, GALLERY)
go('shot', '21_PowerLights', -135, 5)
go('shot', '22_Drops', -90, -25)
go('walk', 9700, 3700, GALLERY - 200)
go('walk', 9700, 3200, GALLERY - 400)
go('walk', 9720, 2600, S3)
go('expect', 'Sphere_3')
go('shot', '23_BelowDrops', 90, 15)
go('walk', 9700, 2250, S3)
go('walk', 9700, 1300, -2500)
go('walk', 9700, 250, -3000)
go('shot', '24_Tight', -90, 0)
go('walk', 9700, -1550, -3000)
go('walk', 9700, -2600, -3500)
go('shot', '25_NorthStairs', -100, -10)
go('walk', 9700, -3600, -4000)
go('walk', 9700, -4780, LOBBY)
go('use', 'Button_Bridge')
go('wait', 'Bridge_Lobby', 1)
go('shot', '26_RisenBridge', -90, -10)
go('walk', 9700, -6100, LOBBY)
go('walk', 9100, -7000, LOBBY)
go('walk', 9100, -7500, LOBBY)
go('walk', 9600, -7420, LOBBY)
go('use', 'Button_Lift_Inside')
go('ride', 'Lift', 0.25, '27_LiftOpen', 180, -20)
go('ride', 'Lift', 0.65, '28_LiftClosed', 0, 10)
go('ride', 'Lift', 0.86, '29_LiftSlits', 0, 0)
go('ride', 'Lift', 0.94, '30_LiftReveal', 0, 5)
go('wait', 'Lift', 1)
go('walk', 10600, -7500, TOP)
go('shot', '31_Reveal', 0, 3)
go('shot', '32_RevealSide', 60, 0)

# --- 7: edge, piers and far platform -----------------------------------------

PIERS = ((13500, -3050, 25), (12600, 150, -20))
bridge(R, (11380, -6150, TOP), (13230, -3480, TOP))
bridge(R, (13330, -2580, TOP), (12780, -330, TOP))
bridge(R, (12430, 620, TOP), (12150, 1960, TOP))
for x, y, yaw in PIERS:
    turned(R, x, y, TOP, 900, 900, 120, yaw)
    block('Route/Pier', x - 160, x + 160, y - 160, y + 160, TOP - 16000, TOP - 120)
for x, y, x1, y1 in ((14071, -3258, 13708, -2479), (12963, -110, 13151, 407), (12121, 90, 12270, 500)):
    rail(R, x, y, x1, y1, TOP)

R = 'Route/Platform'
G0, G1 = GATE - 1500, GATE + 1500
block(R, 8950, 13000, G0, G1, TOP - 500, TOP)
rail(R, 13000, G0, 13000, G1, TOP)
rail(R, 10450, G1, 13000, G1, TOP)
rail(R, 10450, G0, 11850, G0, TOP)
rail(R, 12450, G0, 13000, G0, TOP)
rail(R, 8950, G0, 8950, 3930, TOP)
rail(R, 8950, 4470, 8950, G1, TOP)
rail(R, 8950, G0, 9700, G0, TOP)
rail(R, 8950, G1, 9700, G1, TOP)
# The frame of the gate, seen from the start
for y0, y1 in ((G0 - 150, G0), (G1, G1 + 150)):
    block(R, 9700, 10400, y0, y1, TOP - 700, 14200)
block(R, 9700, 10400, G0 - 150, G1 + 150, 14000, 14300)

row_gate = light_row('Row_Gate', [(9690, y, z, 0, (1, 0.3, 14)) for z in range(TOP + 300, 14000, 500) for y in (G0 - 75, G1 + 75)], 0.2,
                     max_lights=2, intensity=60, radius=3500)
block(R, 10395, 10425, 2900, 3120, TOP, TOP + 230)
# Its back is what one sees on the way back from the view: supports, a cabinet and pipes instead of a bare slab
for x1, y0, y1, z0, z1 in ((10452, 2912, 2930, 0, 218), (10452, 3090, 3108, 0, 218), (10446, 2895, 3125, 196, 214), (10466, 2956, 3040, 22, 128), (10471, 2964, 3032, 74, 79),
                           (10438, 3052, 3060, 0, 196), (10438, 3066, 3072, 0, 196), (10434, 2938, 3084, 150, 157), (10480, 2904, 3116, 0, 14)):
    block('Route/Sphere_Back', 10420, x1, y0, y1, TOP + z0, TOP + z1, collide=False)
sphere('Sphere_4', 10395, 3010, TOP, 180, [row_gate], 450)

gondola = mover('Gondola', 'SM_Lift', 8700, 4200, TOP, (-18400, 2300, DOCK - TOP), 600, sounds=LIFT_SOUNDS)
button('Button_Gondola_Inside', gondola, ACT.TOGGLE, 8700, 4200 + 222, TOP + 125, -90, attach=gondola)
block(R, 9000, 9020, 4520, 4580, TOP, TOP + 150)
button('Button_Gondola_Top', gondola, ACT.MOVE_TO_START, 9022, 4550, TOP + 125, 0)

go('walk', 11380, -6150, TOP)
go('walk', 13230, -3480, TOP)
go('shot', '33_Pier', 10, 0)
go('shot', '34_PierToPlatform', 110, 0)
go('walk', 13330, -2580, TOP)
go('walk', 12780, -330, TOP)
go('walk', 12430, 620, TOP)
go('walk', 12150, 2100, TOP)
go('walk', 11600, 3010, TOP)
go('shot', '35_FarPlatform', 180, 5)
go('shot', '36_PlatformView', 0, 3)
go('walk', 10900, 3600, TOP)
go('walk', 9700, 3600, TOP)
go('walk', 9950, 3010, TOP)
go('expect', 'Sphere_4')
go('walk', 9040, 3010, TOP)
go('shot', '37_BackToStart', 188, -28)
go('walk', 9300, 4200, TOP)
go('shot', '38_Gondola', 180, 0)
go('walk', 8700, 4280, TOP)
go('use', 'Button_Gondola_Inside')
go('ride', 'Gondola', 0.3, '39_GondolaRide', 173, -15)
go('ride', 'Gondola', 0.8, '40_GondolaEnd', 173, -20)
go('wait', 'Gondola', 1)

# --- 8: shortcut -------------------------------------------------------------

R = 'Route/Shortcut'
room(R, -11200, -10100, 4000, 5200, START, START + 400, [('+y', -10860, -10540, 0)], sides='-x-y+y')
room(R, -10860, -10540, 5200, 6000, START, DOCK + 350, sides='-x+x')
room(R, -11200, -10100, 6000, 7000, DOCK, DOCK + 350, [('-y', -10860, -10540, 0)], sides='-x-y+y')
add(R, 'SM_Stair', -10700, 5200, START - 0.5, yaw=90, collide=True)
block(R, -10100, -10000, 6000, 7000, 0, DOCK - 100)
block(R, -10100, -9950, 6000, 7000, DOCK - 100, DOCK)
door_wall(R, -10100, -10000, COLUMNS['shortcut'], 0, START)
shortcut = mover('Door_Shortcut', 'SM_Door', -10050, COLUMNS['shortcut'], START + 6, (0, 0, 339), 110, sounds=DOOR_SOUNDS)
add('Light', 'SM_LightStrip_Warm', -10043, COLUMNS['shortcut'], START + 2.5, scale=(0.3, 0.72, 0.14))      # light under the gap
shortcut_button = button('Button_Shortcut', shortcut, ACT.MOVE_TO_END, -10350, 4000, START + 125, 90, once=True)
button('Button_Gondola_Bottom', gondola, ACT.MOVE_TO_END, -10250, 7000, DOCK + 125, -90)

go('walk', -10300, 6500, DOCK)
go('shot', '41_Dock', 0, 10)
go('walk', -10700, 6300, DOCK)
go('walk', -10700, 5050, START)
go('walk', -10380, 4180, START)
go('use', 'Button_Shortcut')
go('wait', 'Door_Shortcut', 1)
go('walk', -10300, 4500, START)
go('shot', '42_ShortcutOpen', 0, 5)
go('walk', -9700, 4500, START)
if cls('StratumEnding') and not WORLD:    # outside the door, over the whole ledge
    ending = spawn(unreal.StratumEnding, 'Ending', 'Demo/Mechanisms', -9500, 3300, START + 150)
    put(ending, door=shortcut, extent=unreal.Vector(500, 2400, 220))
    go('card', '42_Ending')
go('jump', -9700, 2650, -9700, 2240, START)
go('walk', -9750, 1250, START)
go('shot', '43_BackAtStart', 0, 10)
if not WORLD:       # there, world_down.py goes on
    go('done')

# --- Power: one lever, many effects ------------------------------------------

power_rows = []
for i, (side, z, u0, u1) in enumerate([('East', -900, 7500, -9000), ('West', -3200, 6500, -9000), ('East', 3600, 7500, -9000), ('West', 6400, 8500, -9000)]):
    at, yaw = SIDES[side]
    inward = unreal.Rotator(yaw=yaw).get_forward_vector() * 60
    step = -900 if u1 < u0 else 900
    # Some lamps are missing, and all of them hang on a rail with arms into the wall and feeds from above, or they seem to float
    gone = random.Random(310 + i)
    places = [u for u in range(u0, u1, step) if gone.random() > 0.18]
    power_rows.append(light_row(f'Row_Power_{i}', [(at(u)[0] + inward.x, at(u)[1] + inward.y, z, yaw, (1.5, 0.9, 1.8)) for u in places], 0.28, thud=True))
    low, high = min(u0, u1) - 200, max(u0, u1) + 200
    wall = HALF if side == 'East' else -HALF
    sign = -1 if side == 'East' else 1
    ys = sorted((wall + sign * 62, wall + sign * 84))
    block('Light/Rails', low, high, *ys, z - 58, z - 30, collide=False)
    for u in range(u0, u1, step):
        block('Light/Rails', u - 12, u + 12, *sorted((wall - sign * 20, wall + sign * 74)), z - 52, z - 34, collide=False)
    for u in gone.sample(places, 4):
        block('Light/Rails', u + 140, u + 156, *sorted((wall + sign * 60, wall + sign * 76)), z - 40, z + gone.randint(900, 2200), collide=False)
row_lobby = light_row('Row_Lobby', [(9945, y, LOBBY + 330, 180, (1, 0.8, 1)) for y in (-6300, -6900, -8150)]
                      + [(9270, LIFT_Y, z, 0, (1, 0.8, 1.2)) for z in range(HOUSING + 200, SKY, 800)], 0.3, max_lights=2, intensity=30, radius=2600)

if cls('StratumLever'):
    add('Route/Power', 'SM_Cable', 10990, 5530, GALLERY + 130, pitch=90, scale=(0.26, 1, 1))
    lever = spawn(unreal.StratumLever, 'Lever_Power', 'Demo/Mechanisms', 11000, 5500, GALLERY + 125, 180)
    lever.get_editor_property('mesh').set_static_mesh(mesh('SM_Lever_Base'))
    lever.get_editor_property('handle').set_static_mesh(mesh('SM_Lever_Handle'))
else:
    lever = button('Lever_Power', exit_door, ACT.MOVE_TO_END, 11000, 5500, GALLERY + 125, 180)
    lift.set_editor_property('powered', True)
effects(lever, [(lift, ACT.POWER_ON, 0.0), (row_lobby, ACT.POWER_ON, 0.4), (exit_door, ACT.MOVE_TO_END, 1.2)]
        + [(r, ACT.POWER_ON, 0.6 + i * 1.5) for i, r in enumerate(power_rows)] if hasattr(ACT, 'POWER_ON') else [])

# Cables from the lift up to the power station: they show where the power comes from
C = 'Route/Cables'
for i in range(3):
    o = i * 16
    block(C, 9935, 9945, -7050 + o, -7040 + o, LOBBY, GALLERY + 365 + o, collide=False)
    block(C, 9935, 9945, -7050 + o, 6000, GALLERY + 365 + o, GALLERY + 375 + o, collide=False)       # above both doors

# --- Outside: the shaft's own wall, seen from the edge ------------------------

for _ in range(642):    # numbers the far space used to take. Without this, every wall below would change
    rng.random()
# The outside of the shaft, close to the edge
for z in range(6000, 17000, 1000):
    for i in range(20):
        u = -HALF + 500 + i * 1000
        if not (wall_missing('North', u, z) or (abs(u - LIFT_Y) <= 1000 and 9000 <= z < 14000)):
            add('Walls/Outside', rng.choice(['SM_Wall_A', 'SM_Wall_B', 'SM_Wall_C']), HALF + 103, u + 3, z + 3, yaw=0, collide=True)   # not in one plane with the inner panels
for z, y, s in ((-20000, -22000, 4), (-14000, 21000, 5), (17000, 9000, 3), (20000, -16000, 3.5)):
    add('Walls/Outside', 'SM_Mega_A', HALF + 200, y, z, yaw=0, scale=(s, s, s))

# --- Light -------------------------------------------------------------------
# Cold light belongs to the structure and comes from above. Warm lamps mark where a person can stand.

COLD, WARM = (205, 225, 255), (255, 204, 150)


def quiet(c):
    c.set_collision_profile_name('NoCollision')
    for key in ('cast_shadow', 'affect_distance_field_lighting', 'affect_dynamic_indirect_lighting', 'visible_in_ray_tracing'):
        c.set_editor_property(key, False)


def haze(label, x, y, z, rx, ry, rz, color, top=0.0, noise=0.0, size=4.0, pitch=0.0, yaw=0.0):
    """A soft glowing ellipsoid with the given radii. Fades out when the camera comes close, so keep big ones off the route."""
    a = spawn(unreal.StaticMeshActor, f'Haze_{label}', 'Demo/Haze', x, y, z, yaw, pitch, scale=(rx / 50, ry / 50, rz / 50))
    c = a.static_mesh_component
    c.set_static_mesh(lib.load_asset('/Engine/BasicShapes/Sphere'))
    c.set_material(0, lib.load_asset(f'{KIT}/M_Haze'))
    quiet(c)
    for i, value in enumerate((*color, top, noise, size)):
        c.set_default_custom_primitive_data_float(i, value)


def lamp(label, x, y, z, intensity, radius, shadows=False, yaw=0.0, color=WARM, glow=430, strip=True, post=0):
    """`post`: height of the pole it stands on. Without one it needs a wall or ceiling behind it."""
    p = spawn(unreal.PointLight, label, 'Demo/Light', x, y, z)
    c = p.point_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
    c.set_editor_property('intensity', intensity * (0.45 if color == WARM else 1.0))
    c.set_editor_property('attenuation_radius', radius)
    c.set_editor_property('light_color', unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
    c.set_editor_property('cast_shadows', shadows)
    if strip:
        add('Light', 'SM_LightStrip_Warm' if color == WARM else 'SM_LightStrip', x, y, z + 25, yaw=yaw, scale=(1, 0.35 if post else 1, 0.6 if post else 1))
    if post:
        turned('Light/Posts', x, y, z + 40, 9, 9, post + 40, yaw, collide=False)
        turned('Light/Posts', x, y, z + 40, 16, 150, 8, yaw, collide=False)
    if glow:
        haze(label, x, y, z, glow, glow, glow, [0.055 * (v / 255) ** 2.2 for v in color], noise=-4.0 if glow <= 500 else 0.0)


def bridge_lamp(label, start, end, t, side=188, intensity=45, radius=3200):
    (x, y, z), yaw = beside(start, end, t, side)
    lamp(label, x, y, z + 300, intensity, radius, yaw=yaw, post=300)


lamp('Light_Corridor', -11500, 500, START + 225, 9, 1300, True, 90, glow=0)
lamp('Light_Door', -9935, 1000, START + 420, 40, 3000)
lamp('Light_South', -9930, 6900, 420, 40, 3200)
bridge_lamp('Light_Bridge_1', (-8880, 6950, 0), (-1640, 1330, RING), 0.35)
bridge_lamp('Light_Bridge_2', (-8880, 6950, 0), (-1640, 1330, RING), 0.75, -188)
bridge_lamp('Light_Bridge_3', (1640, -1330, RING), (7380, -6750, LOBBY), 0.3)
bridge_lamp('Light_Bridge_4', (1640, -1330, RING), (7380, -6750, LOBBY), 0.75, -188, 30)
lamp('Light_Ring_S', -1550, -1550, RING + 330, 55, 3600, post=330)
lamp('Light_Ring_E', -950, 1550, RING + 330, 50, 3300, yaw=90, post=330)
lamp('Light_Ring_N', 1550, -850, RING + 330, 45, 3300, post=330)
lamp('Light_Ladder', 60, 1540, -2000 + 330, 26, 1900, yaw=90, post=330)
lamp('Light_Gallery', 1650, 1050, GALLERY + 330, 50, 3300, post=330)
lamp('Light_Jumps_1', *on_jumps(1950, 215), GALLERY + 330, 45, 3000, yaw=J_YAW, post=400)
lamp('Light_Jumps_2', *on_jumps(4050, -215), GALLERY + 330, 45, 3000, yaw=J_YAW, post=400)
lamp('Light_Jumps_3', *on_jumps(6060, 215), GALLERY + 330, 45, 3000, yaw=J_YAW, post=400)
lamp('Light_Station', 10600, 5500, GALLERY + 350, 14, 1500, True, 0, glow=0)
lamp('Light_Entry', 9930, 5900, GALLERY + 330, 30, 2400)
lamp('Light_Exit', 9930, 4790, GALLERY + 420, 30, 2200, glow=0)
lamp('Light_Drops', 9930, 3750, GALLERY + 200, 40, 2600)
lamp('Light_Tight', 9700, -500, -2805, 3, 900, yaw=90, glow=0, strip=False)
lamp('Light_Gap', -9960, COLUMNS['shortcut'], START + 25, 1.6, 300, glow=0, strip=False)
lamp('Light_Lobby', 7500, -8300, LOBBY + 330, 50, 3400, post=330)
lamp('Light_Lobby_Lift', 9150, -6300, LOBBY + 330, 26, 2400, post=330)
lamp('Light_Edge', 11400, -6100, TOP + 330, 35, 2800, yaw=90, post=330)
lamp('Light_Pier_1', 13930, -2700, TOP + 330, 35, 2600, yaw=25, post=330)
lamp('Light_Pier_2', 12960, 510, TOP + 330, 35, 2600, yaw=-20, post=330)
lamp('Light_Gate', 9600, GATE, 13900, 260, 7000, yaw=90, glow=1500)
lamp('Light_Platform', 12900, G1 - 100, TOP + 330, 45, 3200, post=330)
lamp('Light_Platform_Gondola', 9060, 3800, TOP + 330, 45, 2800, post=330)
lamp('Light_Platform_Sphere', 10900, 2100, TOP + 330, 40, 2600, yaw=90, post=330)
lamp('Light_Dock', -10250, 6250, DOCK + 310, 20, 2000, yaw=90, glow=0)
lamp('Light_Shortcut', -10500, 4600, START + 340, 20, 1700, True, 90, glow=0)
for i, (x, y, z) in enumerate([(-9700, -6000, -8000), (9700, 5200, -12000), (4000, 9700, 13500), (-3500, -9700, 19000), (-6000, 9700, 3000)]):
    lamp(f'Light_Wall_{i}', x, y, z, 1500, 14000, False, color=COLD, glow=3400)
for _ in range(110):    # glow only, no light source
    side = rng.choice(list(SIDES))
    at, yaw = SIDES[side]
    u, z = rng.uniform(-9000, 9000), rng.uniform(Z_MIN, Z_MAX)
    if wall_missing(side, math.floor(u / 1000) * 1000 + 500, math.floor(z / 1000) * 1000):
        continue
    x, y = at(u)
    inward = unreal.Rotator(yaw=yaw).get_forward_vector() * 70
    add('Light', 'SM_LightStrip', x + inward.x, y + inward.y, z, yaw=yaw)
for _ in range(40):     # rows of small warm lights
    side = rng.choice(list(SIDES))
    at, yaw = SIDES[side]
    u0, z0 = rng.uniform(-9000, 7000), rng.uniform(Z_MIN, Z_MAX - 2000)
    if -6000 < z0 < 13000:      # the lever lights up this part
        continue
    inward = unreal.Rotator(yaw=yaw).get_forward_vector() * 60
    for _ in range(rng.randint(3, 11)):
        u, z = u0 + rng.randrange(0, 9) * 240, z0 + rng.randrange(0, 5) * 380
        x, y = at(u)
        add('Light', 'SM_LightStrip_Warm', x + inward.x, y + inward.y, z, yaw=yaw, scale=(1, rng.choice([0.15, 0.3, 0.3, 0.6]), 1.8))

# Light falling down the shaft, and in through the gate from the big space
haze('Shaft', -4500, 4600, 26000, 4000, 4000, 21000, (0.12, 0.175, 0.25), top=1.0)
haze('Shaft_Thin', 4200, -5200, 28000, 1900, 1900, 17000, (0.085, 0.125, 0.18), top=1.0, pitch=6)
haze('Gate', 8600, GATE, 12600, 2600, 2300, 2600, (0.10, 0.145, 0.21), noise=0.3, size=2.5)
for i, (x, y, z, r, flat) in enumerate([
        (-4000, -4500, -9500, 6000, 1300), (4500, 3500, -12500, 7000, 1700), (-1500, -4500, -17000, 8000, 2400),
        (3000, 4500, -23000, 8500, 3000), (5000, 5000, 17500, 5200, 1100), (-5500, -5000, 20500, 4800, 1200)]):
    # Below: even and deep, or it looks like light on a floor
    haze(f'Mist_{i}', x, y, z, r, r, flat * (1.7 if z < 0 else 1.0), (0.050, 0.070, 0.097), noise=0.35 if z < 0 else 1.0, size=4.0 + i * 0.7)

sun = spawn(unreal.DirectionalLight, 'Light_Above', 'Demo/Light', 0, 0, 30000, yaw=25, pitch=-68)
c = sun.light_component
c.set_mobility(unreal.ComponentMobility.MOVABLE)
# No shadows: in stereo UE renders them for the left eye's view only, and they cost about 2 ms in VR.
c.set_editor_property('cast_shadows', False)
c.set_editor_property('intensity', 0.2)
c.set_editor_property('light_color', unreal.Color(r=185, g=205, b=255, a=255))

sky = spawn(unreal.SkyLight, 'Light_Ambient', 'Demo/Light', 0, 0, 5000)
c = sky.light_component
c.set_mobility(unreal.ComponentMobility.MOVABLE)
c.set_editor_property('source_type', unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
c.set_editor_property('cubemap', lib.load_asset('/Engine/EngineResources/GrayTextureCube'))
c.set_editor_property('intensity', 0.08)
c.set_editor_property('light_color', unreal.Color(r=150, g=175, b=215, a=255))

fog = spawn(unreal.ExponentialHeightFog, 'Fog', 'Demo/Light', 0, 0, 0)
c = fog.component
c.set_editor_property('fog_density', 0.008)
c.set_editor_property('fog_height_falloff', 0.01)
second = unreal.ExponentialHeightFogData()
for key, value in {'fog_density': 0.04, 'fog_height_falloff': 0.3, 'fog_height_offset': -20000}.items():
    second.set_editor_property(key, value)
c.set_editor_property('second_fog_data', second)
c.set_editor_property('fog_max_opacity', 0.98)
c.set_editor_property('fog_inscattering_luminance', unreal.LinearColor(0.017, 0.025, 0.036, 1))
c.set_editor_property('directional_inscattering_luminance', unreal.LinearColor(0.07, 0.105, 0.155, 1))
c.set_editor_property('directional_inscattering_exponent', 5.0)
c.set_editor_property('directional_inscattering_start_distance', 3000.0)

backdrop = spawn(unreal.StaticMeshActor, 'Backdrop', 'Demo/Light', scale=(16000, 16000, 16000))      # 8 km radius
c = backdrop.static_mesh_component
c.set_static_mesh(lib.load_asset('/Engine/BasicShapes/Sphere'))
c.set_material(0, lib.load_asset(f'{KIT}/M_Backdrop'))
quiet(c)

volume = spawn(unreal.PostProcessVolume, 'Exposure', 'Demo/Light')
volume.set_editor_property('unbound', True)
s = volume.get_editor_property('settings')
for key, value in {
    'auto_exposure_method': unreal.AutoExposureMethod.AEM_MANUAL,
    'auto_exposure_apply_physical_camera_exposure': False,
    'auto_exposure_bias': 2.0,
    'motion_blur_amount': 0.0,
}.items():
    s.set_editor_property('override_' + key, True)
    s.set_editor_property(key, value)
volume.set_editor_property('settings', s)

# --- Zones for the playtest tracking -----------------------------------------

if cls('StratumZone'):
    for name, x0, x1, y0, y1, z0, z1 in [
        ('Corridor', -13900, -10100, -1000, 900, START - 100, START + 600),
        ('Ledge', -10100, -8900, -2600, 5300, START - 200, START + 600),
        ('Drops', -10100, -8850, 5300, 7800, -200, DOCK - 160),
        ('First bridge', -8850, -1650, 1000, 8000, RING - 100, 400),
        ('Ring', -1650, 1650, -1650, 1750, RING - 100, -2050),
        ('Second bridge', 1650, 7400, -7400, -1000, LOBBY - 100, RING + 300),
        ('Gallery', -900, 1750, 1000, 1800, -2050, GALLERY + 500),
        ('Jumping part', 1750, 8900, 1000, 6500, GALLERY - 1000, GALLERY + 600),
        ('Power station', 8900, 11100, 4950, 6400, GALLERY - 100, GALLERY + 500),
        ('Point of no return', 9300, 11100, 2200, 4950, S3 - 100, GALLERY + 500),
        ('North ledge', 9200, 10100, -5900, 2200, LOBBY - 100, S3 + 500),
        ('Lift lobby', 7400, 10100, -8500, -5900, LOBBY - 100, LOBBY + 600),
        ('Lift', 9400, 9900, LY0, LY1, LOBBY + 600, TOP - 100),
        ('Edge', 9400, 14300, -9100, G0, TOP - 100, TOP + 600),
        ('Far platform', 8950, 13100, G0, G1, TOP - 100, TOP + 600),
        ('Gondola', -9950, 8950, 3000, 7000, DOCK - 50, TOP + 400),
        ('Shortcut', -11300, -10000, 3900, 7100, START - 50, DOCK + 400),
    ]:
        zone = spawn(unreal.StratumZone, 'Zone_' + name.replace(' ', '_'), 'Demo/Zones', (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        zone.set_editor_property('zone_name', name)
        zone.set_editor_property('extent', unreal.Vector((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2))

# --- Parts in their own files, which use the helpers and names from here -------

RIDES = [((LIFT_X, LIFT_Y, LOBBY), (LIFT_X, LIFT_Y, TOP)), ((8700, 4200, TOP), (-9700, 6500, DOCK))]
if WORLD:
    RIDES.append(((-10370, DOWN_U, START), (-9900, DOWN_U, Z_MIN)))
SIGHTS = [      # nothing may stand in these views: name, from, to, radius
    ('gate from the start', (-9700, 500, START + 165), (9400, GATE, TOP + 1200), 1500),
    ('start from the gate', (9040, 3010, TOP + 165), (-9900, 500, START + 200), 500),
    ('start from the lift', (9400, LIFT_Y, 2500), (-9900, 500, START + 200), 400),
]
keep = keep_out.KeepOut(ROUTE, RIDES, SIGHTS)


def part(name):
    """Runs Tools/Editor/<name>.py as if it stood here. -DemoSkip=<name>+<name> leaves parts out."""
    if name in unreal.SystemLibrary.get_command_line().partition('-DemoSkip=')[2].split(' ')[0].split('+'):
        return
    path = f'{unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())}Tools/Editor/{name}.py'
    if unreal.Paths.file_exists(path):
        exec(compile(open(path, encoding='utf-8').read(), path, 'exec'), globals())
    else:
        problems.append(f'{name}.py is missing')


part('demo_details')        # sound, particles, traces of people, reflections
part('demo_growth')         # everything in the shaft that grew without a plan
part('demo_far')            # the big space behind the gate
if WORLD:
    part('world_down')      # the lift from the ledge down to the maglev line

if '-DemoRay=' in unreal.SystemLibrary.get_command_line():
    part('debug_ray')

# -DemoKeepCoplanar leaves them as they are and adds a clear case of z-fighting, to see whether Tools/find_flicker.py finds it
if '-DemoKeepCoplanar' in unreal.SystemLibrary.get_command_line():
    flicker = (0, [])
    add('Route/Control', 'SM_LightStrip', -11000, 500, START - 12, yaw=17, scale=(8, 0.6, 1))     # its top fights with the floor, see Tools/flicker_control.txt
else:
    flicker = prevent_flicker()
flush()

# --- Benchmark views (see Source/Stratum/Dev/StratumBenchmark.h) --------------

for name, x, y, z, yaw, pitch in [
    ('01_Corridor', -11900, 500, START + 165, 0, 0),
    ('02_FirstView', -9300, 500, START + 165, 5, 14),
    ('03_LedgeDown', -9550, 5000, START + 165, -35, -30),
    ('04_FirstBridge', -5260, 4140, -1100, -37, 10),
    ('05_Lobby', 7600, -6950, LOBBY + 165, 60, 25),
    ('06_JumpPart', 1250, 1350, GALLERY + 165, 30, -5),
    ('07_NorthLedge', 9500, 4500, GALLERY + 165, -135, 0),
    ('08_LiftOpen', LIFT_X, LIFT_Y, 2500, 135, -15),
    ('09_Reveal', 10600, -7500, TOP + 165, 0, 3),
    ('10_Pier', 13500, -3050, TOP + 165, 60, 0),
    ('11_GateBack', 9100, 3010, TOP + 165, 188, -28),
    ('12_Gondola', 0, 5300, 5900, 173, -10),
]:
    cam = spawn(unreal.CameraActor, f'Bench_{name}', 'Demo/Benchmark', x, y, z, yaw, pitch)
    cam.tags = ['Bench', name, *([TAG] if WORLD else [])]
    cam.camera_component.set_editor_property('field_of_view', 90.0)
    cam.camera_component.set_editor_property('constrain_aspect_ratio', False)

# Actors from an older version of this script
stale = [a for label, a in existing.items() if label not in used]
if stale:
    actors.destroy_actors(stale)

# Reflections show what the finished map looks like, so they come last
if not WORLD and '-DemoNoReflections' not in unreal.SystemLibrary.get_command_line() and hasattr(unreal, 'StratumEditorTools'):
    levels.save_current_level()
    if not unreal.StratumEditorTools.build_reflections():
        problems.append('reflections could not be built')
levels.save_current_level()
lib.save_directory('/Game/Stratum/Maps', only_if_is_dirty=True)
with open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + ('Tools/world_route.txt' if WORLD else 'Tools/demo_route.txt'), 'w', newline='\n') as f:
    f.write('# Written by Tools/Editor/build_demo.py. Commands: see Source/Stratum/Dev/StratumRouteTest.h\n' + '\n'.join(ROUTE) + '\n')
RESULT = {
    'problems': problems,
    'coplanar_faces_moved': flicker[0],
    'coplanar_faces_left': flicker[1][:20],
    'stale': len(stale),
    'actors': len(used),
    'triangles_lod0': sum(mesh(n).get_num_triangles(0) * k for n, k in counts.items()),
    'instances': counts,
    'growth_left_out': globals().get('growth_left_out'),
    'panels_removed': globals().get('panels_removed'),
}
