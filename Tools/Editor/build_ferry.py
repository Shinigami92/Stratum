"""The giant platform at the upper station and the outpost in the mist, a part of L_World. build_world.py runs this at the end of build_maglev.py with
its map `m` and the place of the station `b`. Units are cm, seen from the train at that station.

The platform crosses 240 m of mist and comes back, whether anybody is there or not. It carries material and stops at the balcony of the station for a
moment. Nobody has to ride it. Whoever does finds an outpost with a lever that switches on a line of lamps, 1.7 km long: the first time the player
sees how far this hall goes on. A sphere at the station makes a fall cheap.
"""
import importlib
import math
import random

import unreal

import build_kit_ferry as kit
import map_lib
importlib.reload(kit)

X = 1550.0                              # middle of the line
DOCK, WAY, OUT = kit.DOCK, kit.WAY, kit.OUT
SPEED, PAUSE, RAMP = 600.0, 14.0, 5.0
MOVABLE = unreal.ComponentMobility.MOVABLE


def at(x, y, z=0.0):
    return b[0] + x, b[1] + y, b[2] + z


def comes_along(a):
    """Belongs to the scenery of the station: hidden in the tunnel, comes closer with it."""
    a.root_component.set_mobility(MOVABLE)
    m.scenery['B'].append(a)
    m.hide_far(a, 'B')
    return a


def part(name, mesh, x, y, solid=False, z=0.0, yaw=0.0):
    a = comes_along(m.single(f'B_{name}', mesh, *at(x, y, z), yaw, folder='Station B', only_seen=not solid))
    c = a.static_mesh_component
    c.set_mobility(MOVABLE)
    for key in ('cast_shadow', 'affect_distance_field_lighting', 'affect_dynamic_indirect_lighting'):
        c.set_editor_property(key, False)
    return a


part('Ferry_Track', 'SM_Ferry_Track', X, 0)
part('Outpost', 'SM_Ferry_Outpost', X, OUT, True)
part('Outpost_Metal', 'SM_Ferry_Outpost_Metal', X, OUT, True)
part('Outpost_Far', 'SM_Ferry_Outpost_Far', X, OUT)

ferry = comes_along(m.spawn(unreal.StratumMover, 'Ferry', 'Station B', *at(X, DOCK + kit.HALF_Y)))
deck = ferry.get_editor_property('moving_mesh')
deck.set_static_mesh(m.mesh('SM_Ferry'))
deck.set_editor_property('cast_shadow', False)
m.put(ferry, end_offset=unreal.Vector(0, WAY, 0), speed=SPEED, cycle_pause=PAUSE, cycle_ramp=RAMP, loop_sound='Weight_Loop', start_sound='Weight_Start', stop_sound='Weight_Stop',
      sound_radius=12000.0)


def on_the_ferry(a):
    a.tags = [*a.tags, 'Far_Mist']
    a.root_component.set_mobility(MOVABLE)
    a.root_component.attach_to(deck, '', unreal.AttachLocation.KEEP_WORLD_POSITION)


for i, (x, y) in enumerate(((0, -760), (0, 760))):
    px, py, pz = at(X + x, DOCK + kit.HALF_Y + y, 600)
    on_the_ferry(m.lamp(f'B_Ferry_Light_{i}', px, py, pz, 26, 1500, strip=0))
    on_the_ferry(m.single(f'B_Ferry_Strip_{i}', 'SM_LightStrip_Warm', px, py, pz + 32, yaw=90, scale=(1, 0.7, 0.8), folder='Station B'))

# The outpost: a lamp in the hut and one at the edge where the platform arrives
x0, x1, y0, y1, tall = kit.HUT
m.station_lamp('B', 'Outpost_Hut', X + (x0 + x1) / 2, OUT + (y0 + y1) / 2, tall - 45, 6.0, 900)
m.station_lamp('B', 'Outpost_Edge', X - 240, OUT + 60, 290, 16.0, 1300)
m.station_lamp('B', 'Outpost_Lever', X + 220, OUT + 1500, 230, 7.0, 900)
S = 'B_Station'
m.add(S, 'SM_LightStrip_Warm', X + (x0 + x1) / 2, OUT + (y0 + y1) / 2, tall - 8, yaw=90, scale=(1, 0.3, 0.7))
m.add(S, 'SM_LightStrip_Warm', X - 240, OUT + 60, 318, yaw=90, scale=(1, 0.3, 0.7))
m.block(S, X - 246, X - 234, OUT + 54, OUT + 66, 0, 322, collide=False)
m.add(S, 'SM_LightStrip_Warm', X + 250, OUT + 1600, 262, yaw=90, scale=(1, 0.25, 0.7))
m.block(S, X + 244, X + 256, OUT + 1594, OUT + 1606, 0, 258, collide=False)
m.add(S, 'SM_Chair', X + 700, OUT + 1100, 0, yaw=100)                       # looks through the window of the hut
m.add(S, 'SM_Cup', X + 770, OUT + 1190, 0, yaw=20)
m.add(S, 'SM_Blanket', X + 790, OUT + 760, 0, yaw=80)
m.add(S, 'SM_Bucket', X - 700, OUT + 300, 0, yaw=10)
m.add(S, 'SM_Rope', X - 640, OUT + 1450, 0, yaw=60)

# Lamps: along the girders into the mist, then up two towers behind them
row = comes_along(m.spawn(unreal.StratumLightRow, 'Row_Beacons', 'Station B', *at(X, OUT)))
row.set_editor_property('lamp_mesh', m.mesh('SM_Ferry_Beacon'))
row.set_editor_property('lamps', [unreal.Transform(location=[x, y, z], scale=[s, s, s]) for x, y, z, s in kit.BEACONS])
lamps_dead = random.Random(63)       # some don't work any more
row.set_editor_property('lamps', [t for i, t in enumerate(row.get_editor_property('lamps')) if i < 4 or lamps_dead.random() > 0.15])
m.put(row, interval=0.17, thud=True, max_lights=0, power_sound='Power_Up')
towers = comes_along(m.spawn(unreal.StratumLightRow, 'Row_Towers', 'Station B', *at(0, 0)))
towers.set_editor_property('lamp_mesh', m.mesh('SM_Ferry_Beacon_Cold'))
places = [(-9000 + 2500 * (i % 2), 137800, -24000 + 5200 * i + lamps_dead.uniform(-1700, 1700)) for i in range(18) if lamps_dead.random() > 0.2]
places += [(22000 - 3000 * (i % 2), 230800, -30000 + 7000 * i + lamps_dead.uniform(-2200, 2200)) for i in range(17) if lamps_dead.random() > 0.2]
towers.set_editor_property('lamps', [unreal.Transform(location=[x, y, z]) for x, y, z in places])
m.put(towers, interval=0.2, thud=True, max_lights=0)

# Behind the outpost a train of giant size stands in the mist without power. The lever starts it: it comes past the outpost, and from then on it goes
# from mist to mist for nobody. Between the towers of build_maglev.py
FREIGHT_Y, FREIGHT_Z, FREIGHT_WAY = 46000.0, 4500.0, 380000.0
FREIGHT_START = 80000.0                 # so far from the outpost it waits: 20 s of its way
FREIGHT_YAW = 15.0                      # into the depth instead of straight across the view. Misses all towers by 100 m
part('Freight_Line', 'SM_Ferry_Line', 0, FREIGHT_Y, z=FREIGHT_Z, yaw=FREIGHT_YAW)
along = math.cos(math.radians(FREIGHT_YAW)), math.sin(math.radians(FREIGHT_YAW))
freight = comes_along(m.spawn(unreal.StratumMover, 'Freight', 'Station B', *at(-FREIGHT_START * along[0], FREIGHT_Y - FREIGHT_START * along[1], FREIGHT_Z), FREIGHT_YAW))
body = freight.get_editor_property('moving_mesh')
body.set_static_mesh(m.mesh('SM_Ferry_Freight'))
map_lib.quiet(body)
body.set_editor_property('cast_shadow', False)
m.put(freight, end_offset=unreal.Vector(FREIGHT_START + FREIGHT_WAY, 0, 0), speed=6000.0, cycle_pause=2.0, cycle_ramp=10.0, cycle_shift=0.0, powered=False, loop_sound='Maglev_Loop', loop_volume=0.5,
      start_sound='None', stop_sound='None', sound_radius=110000.0)

lever = m.spawn(unreal.StratumLever, 'Lever_Beacons', 'Station B', *at(X, OUT + 1602, 104), -90)
lever.get_editor_property('mesh').set_static_mesh(m.mesh('SM_Lever_Base'))
lever.get_editor_property('handle').set_static_mesh(m.mesh('SM_Lever_Handle'))
effects = []
for target, delay in ((row, 0.6), (towers, 8.6), (freight, 5.0)):
    e = unreal.StratumControlEffect()
    for key, value in (('target', target), ('action', unreal.StratumControlAction.POWER_ON), ('delay', delay)):
        e.set_editor_property(key, value)
    effects.append(e)
m.put(lever, effects=effects)
m.behind['B'].append(lever)

# A place to come back to
m.add(S, 'SM_SphereSocket', 1000, -800, 0, yaw=90, collide=True)
s = m.spawn(unreal.StratumLightSphere, 'Sphere_Station', 'Station B', *at(1000, -755, 120), 90)
s.get_editor_property('sphere').set_material(0, unreal.EditorAssetLibrary.load_asset('/Game/Stratum/Greybox/M_Sphere'))
m.put(s, respawn_offset=unreal.Vector(80, 0, -120), respawn_yaw=0.0, touch_distance=300.0)
m.behind['B'].append(s)

m.zone('Giant platform', *(b[0] + v for v in (X - 760, X + 760)), *(b[1] + v for v in (DOCK, OUT)), -200, 900)
m.zone('Outpost', *(b[0] + v for v in (X - 950, X + 950)), *(b[1] + v for v in (OUT, OUT + 1800)), -200, 900)
m.sound('Outpost', 'Wind_Open_Loop', *at(X, OUT + 1700, 200), 0.5, 5000)
for name, x, y, z, yaw, pitch in (('205_Station', 1550, 500, 165, 90, 0), ('206_Outpost', X, OUT + 1200, 165, 90, 0), ('207_FromOutpost', X, OUT + 300, 165, 265, 0)):
    m.bench(name, *at(x, y, z), yaw, pitch)
