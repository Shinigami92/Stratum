"""Builds /Game/Stratum/Maps/L_Maglev: a ride with the maglev train from a closed hall through a tunnel to a balcony in an immense space.
Units are cm. Safe to run again. Needs the compiled class AStratumMaglev and, in this order, build_kit.py, build_kit_demo.py, build_kit_far.py
and build_kit_maglev.py.

The train stands at the origin all the time, see Source/Stratum/Mechanisms/StratumMaglev.h. Both stations share this place, but only one of them
shows at a time. In the editor station B stands 20 km beside the train (OFFSET), the game moves it over when it starts.
"""
import importlib
import math
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import build_kit_maglev as kit
import map_lib
importlib.reload(map_lib)       # an open editor would keep the old versions
importlib.reload(kit)

# --- Numbers to tune ---------------------------------------------------------

TUNNEL_PIECES = 8               # of 120 m. At 25 m/s the train needs 42 s for eight
SPEED = 2500.0                  # 90 km/h. Faster than that, the ribs and lights of the tunnel start to flash
ACCELERATION = 100.0            # cm/s², a tenth of gravity
SOFT_TIME = 4.0                 # in which the acceleration fades in and out
AMBIENT = 0.05
CABIN_LIGHT, PLATFORM_LIGHT = 2.6, 15.0     # candela
GLOW_A = (0.0060, 0.0095, 0.0145)           # hall A as a spot at the end of the tunnel
MOUTH_HAZE = 0.6                            # how strong the glow around the way out to station B is

WORLD = globals().get('WORLD')              # from build_world.py: the line is one part of L_World then, with both stations at their real places
OFFSET = {'A': (0.0, 0.0, 0.0), 'B': WORLD['to_b'] if WORLD else (0.0, 2000000.0, 0.0)}      # in a map of its own, B is only there in the editor
MOVABLE = unreal.ComponentMobility.MOVABLE


class LineMap(map_lib.Map):
    """A map that also knows what belongs to which station."""

    def __init__(self, *args):
        super().__init__(*args)
        self.placed = {}
        self.scenery, self.background, self.behind = {'A': [], 'B': []}, {'A': [], 'B': []}, {'A': [], 'B': []}
        self.train = None

    def spawn(self, kind, label, *args, **more):
        self.placed[label] = super().spawn(kind, label, *args, **more)
        return self.placed[label]

    def part(self, end, name, mesh, solid=False, background=False, at=(0.0, 0.0, 0.0), **more):
        """One mesh of a station, in the coordinates of the train standing there."""
        a = self.single(f'{end}_{name}', mesh, *(OFFSET[end][k] + at[k] for k in range(3)), folder=f'Station {end}', only_seen=not solid, **more)
        self.hide_far(a, end)
        c = a.static_mesh_component
        c.set_mobility(MOVABLE)
        for key in ('cast_shadow', 'affect_distance_field_lighting', 'affect_dynamic_indirect_lighting'):
            c.set_editor_property(key, False)
        (self.background if background else self.scenery)[end].append(a)
        return a

    def hide_far(self, a, end):
        if WORLD and end == 'B':
            a.tags = [*a.tags, 'Far_Mist']

    def station_lamp(self, end, name, x, y, z, intensity, radius, far=True):
        ox, oy, oz = OFFSET[end]
        a = self.lamp(f'{end}_{name}', x + ox, y + oy, z + oz, intensity, radius, strip=0)
        (self.scenery if far else self.behind)[end].append(a)
        if far:
            self.hide_far(a, end)

    def flush(self):
        super().flush()
        # Instances are placed around the station, and the whole actor stands where the station was built
        far = unreal.EditorAssetLibrary.load_asset(f'{map_lib.KIT}/M_Maglev_Far')
        for group, name, collide in self.batches:
            end = group[0]
            a = self.placed.get(f'{group}_{name}{"" if collide else "_NC"}')
            if not a or group[1:2] != '_':
                continue
            a.set_actor_location(unreal.Vector(*(self.offset[k] + OFFSET[end][k] for k in range(3))), False, True)
            c = a.get_editor_property('instances')
            if group != FAR:                # the ways of build_world.py stay where they are. Moving instances would also lose their collision
                c.set_mobility(unreal.ComponentMobility.STATIC)
                self.behind[end].append(a)
                continue
            c.set_mobility(MOVABLE)
            map_lib.quiet(c)
            c.set_material(0, far)
            self.hide_far(a, end)
            self.scenery[end].append(a)
        for end, mouth, glow in (('A', kit.MOUTH_A, GLOW_A), ('B', kit.MOUTH_B, kit.mist(1.0, 0.0, 0.0))):
            station = unreal.StratumMaglevStation()
            for key, value in (('scenery', self.scenery[end]), ('backdrop', self.background[end]), ('behind', self.behind[end]), ('placed', unreal.Vector(*OFFSET[end])),
                               ('tunnel_at', float(mouth)), ('glow', unreal.LinearColor(*glow, 1))):
                station.set_editor_property(key, value)
            self.put(self.train, **{f'station_{end.lower()}': station})


if not hasattr(unreal, 'StratumMaglev'):
    raise RuntimeError('AStratumMaglev is missing. Compile the editor target first.')
m = LineMap('L_World', 'Maglev', None, WORLD['line']) if WORLD else LineMap('L_Maglev', 'Maglev')
FAR = 'B_Far'

# --- The train ---------------------------------------------------------------

# Static, because it never moves. The player's last safe place is always in here, the floors of the stations are movable and don't count.
# With real places there is one cabin at each station, exactly alike.
CABINS = {'Train': (0.0, 0.0, 0.0), **({'TrainB': OFFSET['B']} if WORLD else {})}
for train, (ox, oy, oz) in CABINS.items():
    for name in ('Deck', 'Cabin', 'Trim', 'Seats', 'Lights', 'Hull', 'Lights_Front'):
        a = m.single(f'{train}_{name}', f'SM_Maglev_{name}', ox, oy, oz, folder='Train', only_seen=name in ('Trim', 'Lights', 'Hull', 'Lights_Front'))
        a.static_mesh_component.set_editor_property('cast_shadow', False)
    for i, x in enumerate((-190, 190)):
        m.lamp(f'{train}_Light_{i}', ox + x, oy, oz + 205, CABIN_LIGHT, 620, strip=0, color=(236, 240, 255))

m.train = m.spawn(unreal.StratumMaglev, 'Maglev', 'Maglev/Mechanisms')
m.put(m.train, length=float(kit.MOUTH_A + TUNNEL_PIECES * kit.PIECE + kit.MOUTH_B), speed=SPEED, acceleration=ACCELERATION, soft_time=SOFT_TIME,
      tunnel_piece=float(kit.PIECE), tunnel_mesh=m.mesh('SM_Maglev_Tunnel'), mouth_mesh=m.mesh('SM_Maglev_Mouth'), door_mesh=m.mesh('SM_Maglev_Door'),
      ride_sound='Maglev_Loop', ride_volume=0.8, depart_sound='Maglev_Start', arrive_sound='Maglev_Stop', door_sound='Door_Loop', door_stop_sound='Door_Stop')

for train, (ox, oy, oz) in CABINS.items():
    lever = m.spawn(unreal.StratumLever, 'Lever_Maglev' if train == 'Train' else 'Lever_Maglev_B', 'Maglev/Mechanisms', ox + kit.CABIN_X, oy + 104, oz + 115, 180)
    lever.get_editor_property('mesh').set_static_mesh(m.mesh('SM_Lever_Base'))
    lever.get_editor_property('handle').set_static_mesh(m.mesh('SM_Lever_Handle'))
    effect = unreal.StratumControlEffect()
    for key, value in (('target', m.train), ('action', unreal.StratumControlAction.TOGGLE), ('delay', 0.0)):
        effect.set_editor_property(key, value)
    m.put(lever, effects=[effect], once=False)

# --- Station A: a closed hall --------------------------------------------------

m.part('A', 'Platform', 'SM_Maglev_PlatformA', solid=True)
m.part('A', 'Platform_Metal', 'SM_Maglev_PlatformA_Metal', solid=True)
if not WORLD:       # there, a corridor goes on here
    m.part('A', 'Platform_End', 'SM_Maglev_PlatformA_End', solid=True)
m.part('A', 'Platform_Lamps', 'SM_Maglev_PlatformA_Lamps')
m.part('A', 'Hall', 'SM_Maglev_HallA')
for i, x in enumerate((-400, 400)):
    m.station_lamp('A', f'Light_{i}', x, -480, 350, PLATFORM_LIGHT, 1150)
m.station_lamp('A', 'Light_Corridor', -600, -1500, 215, 2.5, 800)
if not WORLD:
    m.player_start(-600, -1400, 0, 90)
else:               # the platform is dark until the train has power, except for this one at the way in
    m.station_lamp('A', 'Light_Way', -600, -640, 250, 5.0, 1100)

# --- Station B: a balcony in the mist --------------------------------------------

m.part('B', 'Platform', 'SM_Maglev_PlatformB', solid=True)
m.part('B', 'Platform_Metal', 'SM_Maglev_PlatformB_Metal', solid=True)
if not WORLD:       # there, it is a door
    m.part('B', 'Platform_Gate', 'SM_Maglev_PlatformB_Gate', solid=True)
    for i, z in enumerate((38, 74, 110)):       # there, the giant platform docks in this gap of the railing
        m.part('B', f'Dock_Rail_{i}', 'SM_Block', solid=True, at=(1550.0, 890.0, float(z)), scale=(4.1, 0.05, 0.05))
m.part('B', 'Platform_Lamps', 'SM_Maglev_PlatformB_Lamps')
m.part('B', 'Gate_Lamp', 'SM_Maglev_PlatformB_GateLamp')
m.part('B', 'Viaduct', 'SM_Maglev_Viaduct')
m.part('B', 'Cliff', 'SM_Maglev_Cliff')
m.part('B', 'Crag', 'SM_Maglev_Crag')
m.part('B', 'TowerFoot', 'SM_Maglev_TowerFoot')
# Pale mist in the last 100 m of the tunnel: a soft glow around the way out. It ends right behind the mouth, so from the balcony the hole is only a bit less black.
m.part('B', 'Mouth_Glow', '/Engine/BasicShapes/Sphere', at=(-kit.MOUTH_B - 5600.0, 0.0, 90.0), scale=(120, 13, 12), material='M_Haze',
       data=(*(MOUTH_HAZE * v for v in kit.mist(1.0, 0.0, 0.0)), 0.0, 0.0, 4.0))
for i, x in enumerate((-400, 400)):
    m.station_lamp('B', f'Light_{i}', x, -520, 370, PLATFORM_LIGHT, 1150)
m.station_lamp('B', 'Light_Front', 930, -310, 370, PLATFORM_LIGHT * 0.6, 950)       # without it the front of the train is black, seen from the balcony
# The brightest one of the station, because that is the way on. Further away from the wall than its strip, or it would burn out the concrete above the gate
m.station_lamp('B', 'Light_Gate', 1420, -640, 318, PLATFORM_LIGHT * 2.2, 1300)
# The sphere behind everything only depends on the direction of the view, so it may stay where it is
m.part('B', 'Mist', '/Engine/BasicShapes/Sphere', background=True, scale=(16000, 16000, 16000), material='M_Maglev_Mist')

rng = random.Random(71)
# Towers as (x, y, kind, turn, shift in height). They are about 250 m wide and 2 km tall. The gap in the direction (0.34, 0.94) stays open, there the
# mist is brightest. The first one carries the station.
TOWERS = [
    (900, -17000, 'C', 0, 0), (-26000, 66000, 'A', 90, 0), (-38000, 128000, 'B', 40, 9000), (-9000, 152000, 'C', 0, -7000), (64000, 86000, 'B', 10, 4000),
    (118000, 172000, 'C', 30, 12000), (22000, 245000, 'A', 0, -11000), (152000, 335000, 'A', 90, 5000), (-52000, 300000, 'C', 70, 0),
    (98000, 21000, 'A', 0, 8000), (215000, 62000, 'B', 0, 0), (225000, 190000, 'C', 15, -5000),
    (-25000, -62000, 'B', 0, 0), (32000, -95000, 'C', 90, 6000), (-8000, -160000, 'A', 0, 0), (120000, -70000, 'A', 90, 0),
]
for x, y, kind, turn, shift in TOWERS:
    for i in range(5):
        # Every segment is turned by a quarter, so the same mesh doesn't show the same side twice in a row
        m.add(FAR, f'SM_Far_Trunk_{kind}', x, y, -100000 + 40000 * i + shift, yaw=turn + 90 * ((i * 3 + len(kind)) % 4))
for x, y, z, kind, size in ((-24000, 64000, 21000, 'A', 1.0), (66000, 84000, -14000, 'B', 1.1), (-6000, 150000, 34000, 'B', 1.3), (120000, 170000, 6000, 'A', 1.3),
                            (24000, 243000, -9000, 'A', 1.6), (99000, 23000, 27000, 'B', 0.9), (-24000, -61000, -8000, 'A', 1.0), (153000, 334000, 30000, 'B', 1.8)):
    m.add(FAR, f'SM_Far_Mass_{kind}', x, y, z, yaw=rng.choice((0, 90, 180, 270)), scale=(size, size, size))
for x, y, size in ((24000, 118000, 0.8), (74000, 210000, 1.1), (-46000, 190000, 1.0), (140000, 110000, 0.9)):
    m.add(FAR, 'SM_Far_Hanging', x, y, 92000, yaw=rng.uniform(0, 360), scale=(size, size, size))


def between(name, x0, y0, z0, x1, y1, z1):
    """One of the 1000 m long meshes from one tower to another one. Only their length is scaled."""
    way = math.dist((x0, y0, z0), (x1, y1, z1))
    m.add(FAR, name, x0, y0, z0, yaw=math.degrees(math.atan2(y1 - y0, x1 - x0)), pitch=math.degrees(math.asin((z1 - z0) / way)), scale=(way / 100000, 1, 1))


between('SM_Far_Bridge', -26000, 66000, 11000, -9000, 152000, 11000)
between('SM_Far_Bridge', 64000, 86000, -9000, 118000, 172000, -9000)
between('SM_Far_Bridge', 98000, 21000, 16000, 64000, 86000, 19000)
between('SM_Far_Hoses', -26000, 66000, 38000, 64000, 86000, 44000)
between('SM_Far_Hoses', -9000, 152000, 52000, 118000, 172000, 47000)

# Layers above and below, with holes. They are nearly gone in the mist, but they close the space.
for i in range(4):
    for j in range(5):
        x, y = -90000 + 96000 * i, -75000 + 96000 * j
        if (i, j) not in ((1, 1), (1, 3), (2, 2)):
            m.add(FAR, f'SM_Far_Ceiling_{rng.choice("AB")}', x, y, 92000 + rng.uniform(-5000, 5000), yaw=rng.choice((0, 90, 180, 270)))
        if (i, j) not in ((1, 1), (2, 3)):
            m.add(FAR, f'SM_Far_Ground_{rng.choice("AB")}', x, y, -88000 + rng.uniform(-5000, 5000), yaw=rng.choice((0, 90, 180, 270)), roll=180)
# The wall from which the train comes goes on to both sides. Its ragged side points to the station. SM_Maglev_Crag is the piece that passes the big windows.
for y, z, kind in ((66000, -82000, 'B'), (159000, -30000, 'B'), (-63000, -8000, 'B'), (-66000, 86000, 'A'), (161000, 64000, 'A')):
    m.add(FAR, f'SM_Far_Ceiling_{kind}', -kit.MOUTH_B - 2500, y, z, pitch=90)

# A few lights, so that the size of it all can be read. On the side of the towers that points to the line.
for x, y, z, warm in ((-29500, 53000, 4200, True), (-24500, 53400, -7600, True), (60500, 73200, 9300, True), (-12000, 139000, -4300, True), (115000, 159000, 15500, True),
                      (93500, 8200, 6100, True), (18000, 232000, 2500, True), (-21500, 53500, 15000, False), (68500, 73000, -11500, False),
                      (-4500, 139200, 20500, False), (122500, 158800, -8000, False), (101500, 8000, -9000, False), (148000, 322000, 9000, False)):
    m.add(FAR, f'SM_Maglev_FarLight_{"Warm" if warm else "Cold"}', x, y, z)

# --- Light, sound, tests -----------------------------------------------------------

if not WORLD:
    m.ambient(AMBIENT)
    m.exposure()
for train, (ox, oy, oz) in CABINS.items():
    end = '' if train == 'Train' else '_B'
    m.reflection('Cabin' + end, ox, oy, oz + 150, 420)
    m.reflection('Platform' + end, ox, oy - 480, oz + 200, 1300)
    m.sound('Cabin' + end, 'Hum_Loop', ox, oy, oz + 225, 0.16, 700, 0.9)

# From inside the cabin. The place of the train comes from the command stratum.MaglevShow, see Tools/maglev_views.txt
if not WORLD:       # in L_World the train can only be measured on the way
    m.bench('01_Window', 0, 40, 165, 90, 0)
    m.bench('02_Ahead', 230, 0, 165, 0, -2)
    m.bench('03_Back', -60, 60, 165, 140, 0)
    m.bench('04_Door', 0, 50, 165, -90, 0)
else:
    lamps = [a for a in m.actors.get_all_level_actors() if a.get_actor_label().startswith(('Train_Light', 'TrainB_Light', 'A_Light_0', 'A_Light_1', 'A_Platform_Lamps'))]
    m.put(m.train, real_places=True, powered=False, only_with_power=lamps)      # the lever is in build_weights.py
    WORLD['in_line'](m)

RESULT = m.finish(reflections=not WORLD and '-NoReflections' not in unreal.SystemLibrary.get_command_line())
