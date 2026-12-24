"""Builds the rest of /Game/Stratum/Maps/L_World, the one continuous map of the game: everything after the lift. Units are cm.
Run it with Tools/world.sh, right after build_demo.py with -World, which builds the shaft and the lift down (world_down.py).

  Shaft            x, y -10000 to 10000        the demo, at the origin
  Counterweights   x -17400 to -11000, y -9200 to -3200, z -51000 to -41000     the power for the line, build_weights.py
  Lower station    x -11200, y 1300, z -45000  below the shaft, reached by the lift behind the first ledge
  Upper station    9 km further along +X       a balcony in the mist, at the end of the maglev line
  Control center   beside it, behind a lock    looks at the planet

Every place is where it really is. Only the train is special: it stands still while everything outside moves, and in the middle of the
tunnel it goes on from the cabin at one station to the one at the other (bRealPlaces in StratumMaglev.h).
A place that is not needed is hidden or unloaded by its StratumLoadArea. Doors in front of it wait until it is there again.

The places are built by the scripts of their own test maps, which read WORLD from here.
"""
import os
import random

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))

LINE = (-11200.0, 1300.0, -45000.0)             # the train at the lower station. Its corridor meets the one of world_down.py
TO_B = (910000.0, 0.0, 0.0)                     # from there to the upper station
GIANT = (4360.0, -2100.0, -240.0)               # origin of the control center, seen from the train at the upper station. Its entrance is 240 higher
WAY = (1310, 1510, -4300, -865)                 # corridor from the gate of the station: x0, x1, y0, y1
WEIGHTS = (-11380.0, -3200.0, -45000.0)         # entrance of the hall of counterweights, behind the small hall below the shaft
LEVEL_TALL = 260


def shifted(a, b):
    return tuple(a[k] + b[k] for k in range(3))


def way_to_the_center(m):
    """The corridor behind the gate, in the coordinates of the train at the upper station. Only shows while the train stands there (`Behind` in
    StratumMaglev.h), or it could be seen from the window before the station arrives."""
    x0, x1, y0, y1 = WAY
    W = 'B_Way'
    m.block(W, x0 - 60, x1 + 60, y0 - 60, y1, -60, 0)
    m.block(W, x0 - 60, x1 + 60, y0 - 60, y1, LEVEL_TALL, LEVEL_TALL + 60)
    m.block(W, x0 - 60, x0, y0 - 60, y1, 0, LEVEL_TALL)
    m.block(W, x1, x1 + 60, y0 + 200, y1, 0, LEVEL_TALL)
    m.block(W, x0, x1, y0 - 60, y0, 0, LEVEL_TALL)
    # from the wide gate to the narrow corridor
    m.block(W, 1240, x0 - 60, y1 - 60, y1, -60, 320)
    m.block(W, x1 + 60, 1580, y1 - 60, y1, -60, 320)
    # Around the corner to the control center
    m.block(W, x1 + 60, 1760, y0 - 60, y0 + 260, -60, 0)
    m.block(W, x1 + 60, 1760, y0 - 60, y0 + 260, 240, 300)
    m.block(W, x1, 1760, y0 - 60, y0, 0, 240)
    m.block(W, x1 + 60, 1760, y0 + 200, y0 + 260, 0, 240)
    m.block(W, x1, x1 + 60, y0, y0 + 200, 240, LEVEL_TALL)
    r = random.Random(77)
    for i, y in enumerate(range(-1150, y0 + 300, -520)):                    # ribs, and what was built in between later
        for a, b in ((x0, x0 + 12), (x1 - 12, x1)):
            m.block(W, a, b, y - 14, y + 14, 0, LEVEL_TALL, collide=False)
        m.block(W, x0 + 12, x1 - 12, y - 14, y + 14, LEVEL_TALL - 16, LEVEL_TALL, collide=False)
        side = -1 if i % 2 else 1
        wall = x0 if side < 0 else x1
        for _ in range(4):
            w, h, d = r.uniform(60, 190), r.uniform(30, 110), r.uniform(4, 14)
            yy, zz = y - r.uniform(130, 390), r.uniform(20 + h / 2, 230 - h / 2)
            m.block(W, *sorted((wall, wall - side * d)), yy - w / 2, yy + w / 2, zz - h / 2, zz + h / 2, collide=False)
    for i in range(4):
        m.add(W, 'SM_Cable', x0 + 22 + 13 * i, y0 + 10, LEVEL_TALL - 9, yaw=90, scale=((y1 - y0 - 20) / 1000, 0.9, 0.9))
    m.add(W, 'SM_Pipe', x1 - 30, y0 + 5, LEVEL_TALL - 34, roll=-90, scale=(0.3, 0.3, (y1 - y0 - 10) / 1000))
    # At the gate they go into the wall
    m.block(W, x0 + 9, x0 + 75, y1 - 36, y1 - 4, LEVEL_TALL - 23, LEVEL_TALL, collide=False)
    m.block(W, x1 - 54, x1 - 6, y1 - 36, y1 - 4, LEVEL_TALL - 60, LEVEL_TALL, collide=False)
    for i, y in enumerate((-1500, -2760, -3980)):
        m.add(W, 'SM_LightStrip_Warm' if i != 1 else 'SM_LightStrip', (x0 + x1) / 2, y, LEVEL_TALL - 10, scale=(1, 0.35, 0.7))
        m.station_lamp('B', f'Way_{i}', (x0 + x1) / 2, y, LEVEL_TALL - 50, (3.2, 5.0, 9.0)[i], 800, far=False)      # the last one is at the door
    # Somebody carried a chair this far
    m.add(W, 'SM_Chair', x1 - 60, -3420, 0, yaw=165)
    m.add(W, 'SM_Cup', x1 - 40, -3330, 0, yaw=20)
    m.add(W, 'SM_Bucket', x0 + 45, -1900, 0, yaw=70)


def door(m, label, x, y, yaw, width, height, far=False):
    d = m.spawn(unreal.StratumMover, label, f'{m.tag}/Mechanisms', x, y, 0, yaw)
    leaf = d.get_editor_property('moving_mesh')
    leaf.set_static_mesh(m.mesh('SM_Door'))
    leaf.set_relative_scale3d(unreal.Vector(1, (width + 8) / 300, (height + 6) / 350))
    m.put(d, end_offset=unreal.Vector(0, 0, height - 4), speed=170.0, loop_sound='Door_Loop', start_sound='None', stop_sound='Door_Stop', sound_radius=1500.0)
    return d


def in_line(m):
    """Runs at the end of build_maglev.py."""
    b = TO_B
    way_to_the_center(m)
    gate = door(m, 'Door_Gate', b[0] + 1410, b[1] - 830, 90, 296, 300)
    gate.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    m.scenery['B'].append(gate)                 # comes with the station, like the wall it is in
    center = door(m, 'Door_Center', b[0] + 1690, b[1] - 4200, 0, 200, 240)
    center.tags = [*center.tags, 'Far_Giant']   # it stands where the station has not arrived yet, so it only shows from the corridor

    with open(f'{HERE}/build_ferry.py', encoding='utf-8') as f:
        exec(compile(f.read(), f'{HERE}/build_ferry.py', 'exec'), {'m': m, 'b': b, 'WORLD': WORLD})

    # Not the LoadArea of the station itself: the train would hold it as long as it stands there, also while the player is in the control center
    areas = {}
    for name, at, far in (('Mist', b, 'Far_Mist'), ('Giant', shifted(b, GIANT), 'Far_Giant')):
        areas[name] = m.spawn(unreal.StratumLoadArea, f'LoadArea_{name}', f'{m.tag}/Mechanisms', *at)
        m.put(areas[name], radius=20000.0, far_tag=far)

    def zone(name, x0, x1, y0, y1, z0, z1):
        return m.zone(name, b[0] + x0, b[0] + x1, b[1] + y0, b[1] + y1, z0, z1)

    ends = []
    for leaf, area, approach, home in (
            (gate, 'Mist', zone('Gate of the station', 1000, 1850, -1900, 200, -100, 400), zone('Upper station', -1400, 3200, -860, 30500, -1000, 2000)),
            (center, 'Giant', zone('Door of the center', 1290, 2500, -4400, -3650, -100, 400), zone('Control center and balcony', 1730, 4900, -4500, -900, -500, 800))):
        end = unreal.StratumLoadLockEnd()
        for key, value in {'door': leaf, 'area': areas[area], 'approach': approach, 'home': home}.items():
            end.set_editor_property(key, value)
        ends.append(end)
    lock = m.spawn(unreal.StratumLoadLock, 'Lock_Center', f'{m.tag}/Mechanisms', b[0] + 1410, b[1] - 2500, 0)
    m.put(lock, ends=ends, reach=60000.0, inside=zone('Way to the center', 1240, 1690, -4400, -850, -100, 400))
    m.zone('Train at the lower station', -400, 400, -160, 160, -50, 260)
    m.reflection('Way', b[0] + 1410, b[1] - 2500, 140, 1900)
    m.sound('Way', 'Hum_Loop', b[0] + 1410, b[1] - 2760, 200, 0.25, 1400, 0.92)


def in_giant(m):
    """Runs at the end of build_giant_room.py."""
    x, y, z = -2210, -2200, 240
    m.add('Corridor', 'SM_SphereSocket', x, y, z, yaw=90, collide=True)
    row = m.spawn(unreal.StratumLightRow, 'Row_Center', f'{m.tag}/Light', -2350, -2012, z + 200)
    row.set_editor_property('lamp_mesh', m.mesh('SM_LightStrip_Warm'))
    row.set_editor_property('lamps', [unreal.Transform(location=[dx, 0, 0], rotation=unreal.Rotator(yaw=90), scale=[1, 0.35, 0.8]) for dx in (0, 270)])
    m.put(row, interval=0.6, max_lights=1, light_intensity=5.0, light_radius=900.0)
    s = m.spawn(unreal.StratumLightSphere, 'Sphere_Center', f'{m.tag}/Mechanisms', x, y + 45, z + 120, 90)
    s.get_editor_property('sphere').set_material(0, unreal.EditorAssetLibrary.load_asset('/Game/Stratum/Greybox/M_Sphere'))
    m.put(s, respawn_offset=unreal.Vector(80, 0, -120), respawn_yaw=0.0, touch_distance=260.0, lights=[row])
    ending = m.spawn(unreal.StratumEnding, 'Ending', f'{m.tag}/Mechanisms', 130, 0, 100)
    m.put(ending, extent=unreal.Vector(120, 690, 160), delay=36.0, long_delay=90.0, control=m.last_lever,
          note='This was a planet. What it was made of is all around you.')


def shifted_route(name, by, skip=()):
    """The route of a test map at its place in this map. Lines that contain one of `skip` are left out."""
    lines = []
    with open(f'{HERE}/../{name}') as f:
        for line in f.read().splitlines():
            if not line or line.startswith('#') or any(s in line for s in skip):
                continue
            words = line.split()
            many = {'walk': (3,), 'sprint': (3,), 'blocked': (2,), 'place': (3,), 'at': (3,), 'jump': (2, 5)}.get(words[0])
            if words[0] == 'jump':
                v = [float(w) for w in words[1:6]]
                words[1:6] = [f'{n:g}' for n in (v[0] + by[0], v[1] + by[1], v[2] + by[0], v[3] + by[1], v[4] + by[2])]
            elif many:
                for k in range(many[0]):
                    if k + 1 < len(words):
                        words[k + 1] = f'{float(words[k + 1]) + by[k]:.10g}'
            lines.append(' '.join(words))
    return lines


def write_route():
    """Tools/world_route.txt: what build_demo.py wrote, then the train, the control center and the way back."""
    path = f'{HERE}/../world_route.txt'
    with open(path) as f:
        text = f.read().split('# --- Written by build_world.py ---')[0].rstrip()
    line, b = LINE, shifted(LINE, TO_B)
    out = ['', '# --- Written by build_world.py ---']

    def go(command, at, *values, more=''):
        v = [values[k] + at[k] for k in range(len(values))]
        out.append(' '.join([command, *(f'{n:.10g}' for n in v)]) + more)

    def shot(name, yaw, pitch):
        out.append(f'shot {name} {yaw} {pitch}')

    out += WORLD['weights_route']
    go('walk', line, -180, -3100, 0)
    go('walk', line, 60, -2800, 0)
    shot('69e_PowerToTheTrain', 182, 0)
    go('walk', line, -600, -2800, 0)
    shot('69f_Way', 90, 0)
    go('walk', line, -600, -2250, 0)
    out.append('wait Door_Line 1')
    go('part', line, -600, -700, 0)
    shot('70a_StationWithoutPower', 40, 0)      # with power already if the player comes from the lever
    out.append('power Maglev')
    shot('70_LowerStation', 40, 0)
    go('walk', line, 0, -500, 0)
    out.append('train Maglev 0')
    go('walk', line, 0, 0, 0)
    go('walk', line, 290, 40, 0)
    out.append('use Lever_Maglev')
    go('walk', line, 40, 55, 0)
    for part, name, yaw in ((0.02, '71_HallPasses', 60), (0.3, '72_Tunnel', 90), (0.36, '73_BeforeTheMiddle', 35)):
        out.append(f'train Maglev {part}')
        shot(name, yaw, 0)
    out.append('train Maglev 0.385')
    shot('74_AfterTheMiddle', 35, 0)
    go('walk', b, 300, 0, 0)
    out.append('train Maglev 0.6')
    shot('75_LightAhead', 0, 0)
    go('walk', b, 40, 55, 0)
    for part, name, yaw in ((0.73, '76_Mist', 90), (0.85, '77_Mist', 60), (0.97, '78_Arriving', 90)):
        out.append(f'train Maglev {part}')
        shot(name, yaw, 0)
    out.append('train Maglev 1')
    go('walk', b, 0, 0, 0)
    go('walk', b, 0, -500, 0)
    go('walk', b, 1100, -500, 0)
    go('walk', b, 1550, 500, 0)
    shot('79_Balcony', 70, 0)
    shot('80_BalconyBack', 215, 0)
    # A detour that nobody has to take: over to the outpost and back
    out.append('expect Sphere_Station')
    go('walk', b, 1550, 700, 0)
    out.append('arrive Ferry 0')
    shot('80a_Ferry', 90, 0)
    go('walk', b, 1550, 1900, 0)
    shot('80b_OnTheFerry', 250, 0)
    out.append('sleep 24')
    shot('80c_Crossing', 90, 0)
    shot('80d_CrossingBack', 262, 2)
    out.append('arrive Ferry 1')
    go('walk', b, 1550, 27900, 0)
    shot('80e_Outpost', 60, 5)
    go('walk', b, 1550, 28750, 0)
    out.append('use Lever_Beacons')
    out.append('sleep 5')
    shot('80f_Beacons', 90, 0)
    out.append('sleep 14')
    shot('80g_AllBeacons', 80, 4)
    out.append('sleep 5')
    shot('80g_Freight', 100, 10)
    out.append('sleep 3')
    shot('80g_FreightPasses', 90, 10)
    go('walk', b, 1550, 27700, 0)
    shot('80h_BackAcross', 266, 0)
    out.append('arrive Ferry 1')
    go('walk', b, 1550, 26300, 0)
    out.append('arrive Ferry 0')
    go('walk', b, 1550, 500, 0)
    go('walk', b, 1410, -600, 0)
    shot('81_Gate', -90, 0)
    out.append('wait Door_Gate 1')
    go('walk', b, 1410, -1300, 0)
    shot('82_Way', -90, 0)
    go('walk', b, 1410, -2900, 0)
    shot('83_WayBack', 90, 0)
    go('walk', b, 1410, -4200, 0)
    out.append('wait Door_Center 1')
    go('walk', b, 2470, -4200, 0)
    out.append('expect Sphere_Center')
    center = shifted(b, GIANT)
    for text_line in shifted_route('giant_room_views.txt', center, skip=('place', 'shot 01', 'done')):
        out.append(text_line)
        if text_line.startswith('shot 06e'):
            out += ['sleep 6', 'card 88_Ending']
    # The whole way back
    go('walk', center, -1890, -1000, 240)
    go('walk', center, -1890, -2100, 240)
    go('walk', center, -2400, -2100, 240)
    go('walk', b, 1410, -4200, 0)
    go('walk', b, 1410, -1500, 0)
    out.append('wait Door_Gate 1')
    shot('84_GateBack', 90, 0)
    go('walk', b, 1410, -600, 0)
    go('walk', b, 0, -500, 0)
    go('walk', b, 0, 0, 0)
    go('walk', b, 290, 40, 0)
    out.append('use Lever_Maglev_B')
    go('walk', b, 40, 55, 0)
    out.append('train Maglev 0.45')
    shot('85_TunnelBack', 90, 0)
    out.append('train Maglev 0.3')
    go('walk', line, 40, 55, 0)
    out.append('train Maglev 0')
    go('walk', line, 0, 0, 0)
    go('walk', line, 0, -500, 0)
    go('walk', line, -600, -700, 0)
    go('walk', line, -600, -1450, 0)
    out.append('wait Door_Line 1')
    go('walk', line, -600, -2800, 0)
    out.append('wait Door_Deep 1')
    go('walk', line, 200, -2800, 0)
    go('walk', line, 370, -2540, 0)
    out += ['power Lift_Down', 'use Button_Down_Bottom', 'wait Lift_Down 1']       # it is at the top if the test began at the station
    go('walk', line, 830, -2740, 0)
    out += ['use Button_Down_Inside', 'ride Lift_Down 0.5 86_UpAgain 0 20', 'wait Lift_Down 0', 'walk -9750 -1500 150', 'walk -9750 500 150', 'shot 87_LedgeAgain 0 12', 'done']
    with open(path, 'w', newline='\n') as f:
        f.write(text + '\n'.join(out) + '\n')


WORLD = {'line': LINE, 'weights': WEIGHTS, 'to_b': TO_B, 'giant': shifted(shifted(LINE, TO_B), GIANT), 'in_line': in_line, 'in_giant': in_giant}


def run(name):
    path = f'{HERE}/{name}.py'
    names = {'__name__': 'part_of_world', '__file__': path, 'WORLD': WORLD}
    exec(compile(open(path, encoding='utf-8').read(), path, 'exec'), names)
    return names


line_part = run('build_maglev')
weights_part = run('build_weights')
giant_part = run('build_giant_room')

m = giant_part['m']
m.levels.save_current_level()
if '-NoReflections' not in unreal.SystemLibrary.get_command_line() and not unreal.StratumEditorTools.build_reflections():
    m.problems.append('reflections could not be built')
m.levels.save_current_level()
unreal.EditorAssetLibrary.save_directory('/Game/Stratum/Maps', only_if_is_dirty=True)
write_route()
RESULT = {'line': line_part['RESULT'], 'weights': weights_part['RESULT'], 'giant': giant_part['RESULT']}
