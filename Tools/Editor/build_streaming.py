"""Builds /Game/Stratum/Maps/L_Streaming: two places with a corridor between them that hides how one is loaded and the other unloaded.
Units are cm. Safe to run again. Needs the kit meshes (build_kit*.py) and the class StratumLoadLock.

  Place A   cold high hall, x -6000 to 0, open towards -X with a view
  Lock      corridor with two corners, x 0 to 4600, a door at each end. Always loaded, like everything that is seen from inside
  Place B   warm low room, x 4600 to 7500, y 400 to 2800

What belongs to a place is made between `m.place = 'A'` and the next change of `m.place`. World Partition loads it on its own then, and
its actors have the tag Place_A, which StratumLoadArea counts for the log. Tools/streaming_route.txt walks there and back.
"""
import importlib
import math
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import map_lib
importlib.reload(map_lib)       # an open editor would keep the old version
from map_lib import COLD

# --- Numbers to tune ---------------------------------------------------------

LOADING_RANGE = 2000            # what World Partition loads around the player. The places themselves are held by their StratumLoadArea
CELL_SIZE = 3200                # of World Partition. Instances are split into actors of the same size
AREAS = {'A': (-7500, 0, 9300), 'B': (6050, 1600, 2600)}        # x, y, radius
BETWEEN = (2350, 1680)          # a point in the lock where neither place is in range, so both can be unloaded
START = (-4000, 0)


class StreamingMap(map_lib.Map):
    """Like Map, but what is made while `place` is set gets loaded and unloaded by World Partition."""

    def __init__(self, name):
        super().__init__(name)
        self.place, self.place_of, self.sizes = None, {}, {}
        # The editor does not load these actors by itself. Without them a second run would create all of them again.
        library = unreal.WorldPartitionBlueprintLibrary
        library.load_actors([d.get_editor_property('guid') for d in library.get_actor_descs() or []])
        self.existing = {a.get_actor_label(): a for a in self.actors.get_all_level_actors() if a.actor_has_tag(self.tag) or a.actor_has_tag('Bench')}

    def grid(self, loading_range, cell_size):
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        streaming = unreal.get_world_subsystem(world, unreal.WorldPartitionSubsystem)
        partition = streaming.get_runtime_partition('MainPartition') if streaming else None
        if not partition:
            self.problems.append('the grid of World Partition was not found, so its defaults are used')
            return
        self.put(partition, loading_range=loading_range, cell_size=cell_size)
        found = partition.get_editor_property('loading_range'), partition.get_editor_property('cell_size')
        if found != (loading_range, cell_size):
            self.problems.append(f'loading range and cell size are {found}')

    def spawn(self, kind, label, folder, *args, **more):
        a = super().spawn(kind, label, folder, *args, **more)
        a.tags = [self.tag, f'Place_{self.place}'] if self.place else [self.tag]
        a.set_editor_property('is_spatially_loaded', bool(self.place))
        return a

    def add(self, group, name, x, y, z, *args, **more):
        # One actor per cell. A single one for the whole place would be loaded in one piece. Invisible walls are always there.
        place = self.place if group != map_lib.CLIP else None
        if place:
            group = f'{place}_{math.floor(x / CELL_SIZE)}_{math.floor(y / CELL_SIZE)}/{group}'
        self.place_of[group] = place
        super().add(group, name, x, y, z, *args, **more)

    def flush(self):
        every = self.batches
        for place in (None, *AREAS):
            self.place = place
            self.batches = {key: rows for key, rows in every.items() if self.place_of[key[0]] == place}
            self.sizes[place or 'always loaded'] = sum(map(len, self.batches.values()))
            super().flush()
        self.place, self.batches = None, every

    def check(self):
        """Finds what its area would not hold, and what would keep a place loaded although the player is far away."""
        def gap(x, y, box):
            return math.hypot(max(box[0] - x, 0, x - box[1]), max(box[2] - y, 0, y - box[3]))

        for a in self.actors.get_all_level_actors():
            place = next((p for p in AREAS if a.actor_has_tag(f'Place_{p}')), None)
            if not place or a.get_actor_label() not in self.used:
                continue
            light = a.get_component_by_class(unreal.LocalLightComponent)
            if light:           # counts with its whole reach
                at, reach = a.get_actor_location(), light.get_editor_property('attenuation_radius')
                box = at.x - reach, at.x + reach, at.y - reach, at.y + reach
            else:
                middle, half = a.get_actor_bounds(False)
                if half.length() < 1:       # a sound has no size
                    middle = a.get_actor_location()
                box = middle.x - half.x, middle.x + half.x, middle.y - half.y, middle.y + half.y
            for p, (x, y, radius) in AREAS.items():
                if (gap(x, y, box) < radius) != (p == place):
                    self.problems.append(f'{a.get_actor_label()} is {"not " if p == place else ""}held by area {p}: {[round(v) for v in box]}')
            for name, point, places in (('in the lock', BETWEEN, 'AB'), ('at the start', START, 'B')):
                if place in places and gap(*point, box) <= LOADING_RANGE:
                    self.problems.append(f'{a.get_actor_label()} stays loaded for a player {name}: {[round(v) for v in box]}')


m = StreamingMap('L_Streaming')
m.grid(LOADING_RANGE, CELL_SIZE)
rng = random.Random(23)

# --- Place A: hall -----------------------------------------------------------

m.place = 'A'
H = 'Hall'
m.block(H, -6000, 0, -1600, 1600, -100, -52)
for i in range(15):
    for k in range(8):
        m.add(H, 'SM_Deck_Slab', -5800 + 400 * i, -1312.5 + 375 * k, 0, scale=(1, 0.9375, 1), collide=True)
for i in range(6):
    for y0, y1 in ((-1600, -500), (-500, 500), (500, 1600)):
        m.block(H, -6000 + 1000 * i, -5000 + 1000 * i, y0, y1, 2000, 2100, collide=False)

for side, yaw in ((1, -90), (-1, 90)):
    for i in range(6):
        x = -6000 + 1000 * i
        for z in (0, 1000):
            m.add(H, f'SM_Wall_{rng.choice("ABC")}', x + 500, 1500 * side, z, yaw=yaw, collide=True)
        m.add(H, 'SM_Beam', x, 1420 * side, 640)
        m.add('Light', rng.choice(('SM_LightStrip', 'SM_LightStrip', 'SM_LightStrip_Dead')), x + 500, 1384 * side, 620, yaw=90)
        for z in (900, 985):
            m.add(H, 'SM_Pipe', x, 1425 * side, z, pitch=-90, scale=(0.45, 0.45, 1))
    for i in range(3):
        m.add('Growth', f'SM_Garland_{rng.choice("AB")}', -6000 + 2000 * i + (0 if side > 0 else 2000), 1500 * side, 1500, yaw=yaw)
    for i in range(5):                                      # pillars
        x, y = -5000 + 1000 * i, 1000 * side
        for half, z0, z1, collide in ((60, 0, 1650, True), (95, 0, 70, True), (76, 480, 525, False), (76, 1010, 1055, False), (100, 1560, 1640, False)):
            m.block(H, x - half, x + half, y - half, y + half, z0, z1, collide)
    for n in range(36):                                     # crates along the walls
        length, width, high = rng.uniform(50, 140), rng.uniform(45, 110), rng.uniform(35, 130)
        m.turned('Crates', rng.uniform(-5700, -300), side * rng.uniform(1190, 1330), high, length, width, high, rng.uniform(-12, 12))
for i in range(5):
    for k in range(3):
        m.add(H, 'SM_Truss', -5000 + 1000 * i, -1500 + 1000 * k, 1800, yaw=90)

for y, z in ((-1000, 0), (1000, 0), (-1000, 1000), (0, 1000), (1000, 1000)):
    m.add(H, f'SM_Wall_{rng.choice("ABC")}', 0, y, z, yaw=180, collide=True)
m.block(H, 0, 100, -500, -160, 0, 1000)                     # around the door, which belongs to the lock
m.block(H, 0, 100, 160, 500, 0, 1000)
m.block(H, 0, 100, -160, 160, 290, 1000)
m.rail(H, -5950, -1500, -5950, 1500, 0)

m.lamp('A_Light_Hall', -3000, 0, 1600, 200, 3000, color=COLD, offset=38)
m.lamp('A_Light_Door', -500, -420, 235, 9, 650, post=235)
m.sound('A_Wind', 'Wind_Open_Loop', -5500, 0, 300, 0.45, 2500, 0.9)

# --- Place A: what is outside the open end -----------------------------------

F = 'Far'
for z in (-4000, -2000, 0, 2000):
    for i in range(6):
        m.add(F, f'SM_Wall_{rng.choice("ABC")}', -15000, -5000 + 2000 * i, z, scale=(2, 2, 2))
    for i in range(5):
        for side, yaw in ((1, -90), (-1, 90)):
            m.add(F, f'SM_Wall_{rng.choice("ABC")}', -14000 + 2000 * i, 6000 * side, z, yaw=yaw, scale=(2, 2, 2))
for z in (-4400, -2200, 0, 2200):                           # the wall that the hall opens out of
    for y in (-4900, -2700, 2700, 4900):
        m.add(F, f'SM_Wall_{rng.choice("ABC")}', -6000, y, z, yaw=180, scale=(2.2, 2.2, 2.2))
for z, high in ((-3300, 1.6), (-1700, 1.6), (2100, 1.9)):
    for y in (-800, 800):
        m.add(F, f'SM_Wall_{rng.choice("ABC")}', -6000, y, z, yaw=180, scale=(1.6, 1.6, high))
for i in range(3):
    for k in range(4):
        m.block(F, -15100 + 3070 * i, -12030 + 3070 * i, -6100 + 3050 * k, -3050 + 3050 * k, 4000, 4600, collide=False)
for i in range(12):
    m.add(F, 'SM_Walkway', -10000, -6000 + 1000 * i, -600, yaw=90)
    m.add(F, 'SM_Truss', -10000, -6000 + 1000 * i, -815, yaw=90)
    m.add(F, 'SM_Walkway', -12600, -6000 + 1000 * i, 900, yaw=90)
for y in (-5400, -5100, -2000, -1700, 1900, 5300):
    for i in range(8):
        m.add(F, 'SM_Pipe', -11800, y, -4000 + 1000 * i, scale=(1.6, 1.6, 1))
m.add('Growth', 'SM_Mega_A', -14990, -3200, -3500, scale=(0.8, 0.8, 0.8))
m.add('Growth', 'SM_Mega_B', -14990, 2800, -1200, scale=(0.7, 0.7, 0.7))
m.add('Growth', 'SM_Overgrown_A', -14990, -300, 800, scale=(0.6, 0.6, 0.6))
m.add('Growth', 'SM_Hanging_A', -9500, -4300, 4020, scale=(0.7, 0.7, 0.7))
m.add('Growth', 'SM_Hanging_B', -12500, 3600, 4020, yaw=90, scale=(0.5, 0.5, 0.5))
m.add('Growth', 'SM_Hanging_A', -8200, 4300, 4020, yaw=180, scale=(0.7, 0.7, 0.7))
for n in range(24):
    m.add('Light', 'SM_LightStrip', -14890, rng.uniform(-5500, 5500), rng.uniform(-3500, 3500), scale=(3, 1.5, 3))

m.spot('A_Light_View', -10500, -1500, 3400, (-3000, 200, 0), 6000, 10500, 26, 16)
m.spot('A_Light_Outside', -10800, 1500, 3700, (-14500, -2500, -800), 4500, 9500, 45, 25, shadows=False)
m.haze('A_Below', -11000, 0, -4200, 3900, 5600, 1300, (0.017, 0.025, 0.035), noise=0.8)
m.haze('A_Far', -13500, 0, 300, 1300, 4800, 2800, (0.006, 0.009, 0.013), noise=0.6)

# --- Lock --------------------------------------------------------------------

m.place = None
K = 'Lock'
# It stands out 20 cm into both places, as a frame around the doors. Its floor does not, or it would lie on theirs.
for x0, x1, y0, y1 in ((-20, 2040, -160, 160), (1720, 2040, 160, 1840), (2040, 4620, 1520, 1840)):
    m.block(K, max(x0, 0), min(x1, 4600), y0, y1, -40, 0)
    m.block(K, x0, x1, y0, y1, 250, 290)
for x0, x1, y0, y1 in ((-20, 2040, -160, -120), (-20, 1760, 120, 160), (2000, 2040, -120, 1560), (1720, 1760, 160, 1840),
                       (1760, 4620, 1800, 1840), (2040, 4620, 1520, 1560)):
    m.block(K, x0, x1, y0, y1, 0, 250)


def rib(along, x, y):
    """A frame around the corridor, which runs along x or y. Only to see: the corridor is narrow enough."""
    for a0, a1, z0, z1 in ((-120, -110, 0, 250), (110, 120, 0, 250), (-110, 110, 240, 250)):
        if along == 'x':
            m.block(K, x - 10, x + 10, y + a0, y + a1, z0, z1, collide=False)
        else:
            m.block(K, x + a0, x + a1, y - 10, y + 10, z0, z1, collide=False)


for x in (300, 700, 1300, 1600):
    rib('x', x, 0)
for y in (300, 1100, 1400):
    rib('y', 1880, y)
for x in (2700, 3100, 3500, 4000, 4300):
    rib('x', x, 1680)
for i in range(3):                                          # cables below the ceiling
    m.add(K, 'SM_Cable', 80, -104 + 15 * i, 236, scale=(1.9, 0.7, 0.7))
    m.add(K, 'SM_Cable', 2010, 1576 + 15 * i, 236, scale=(2.5, 0.7, 0.7))
m.lamp('Lock_Light_1', 1000, 0, 217, 4, 950, color=COLD, strip=140, offset=20)
m.lamp('Lock_Light_2', 1880, 700, 217, 4, 750, color=COLD, strip=140, offset=20, yaw=90)
m.lamp('Lock_Light_3', 2300, 1680, 217, 7, 650, strip=140, offset=20)
m.lamp('Lock_Light_4', 3750, 1680, 217, 8, 850, strip=140, offset=20)

# --- Place B: low room -------------------------------------------------------

m.place = 'B'
R = 'Room'
m.block(R, 4600, 7600, 300, 2900, -100, 0)
m.room(R, 4600, 7500, 400, 2800, 0, 280, [('-x', 1520, 1840, 290)], floor=False)
for i in range(9):
    m.block(R, 4790 + 300 * i, 4810 + 300 * i, 400, 2800, 262, 280, collide=False)
for x in (5200, 5900, 6600, 7200):
    for y in (800, 1250, 2050, 2450):
        m.block(R, x - 20, x + 20, y - 20, y + 20, 0, 280)
        m.block(R, x - 32, x + 32, y - 32, y + 32, 0, 12, collide=False)
        m.block(R, x - 32, x + 32, y - 32, y + 32, 246, 260, collide=False)
for n in range(10):
    y = 520 + 230 * n + rng.uniform(-40, 40)
    m.add(R, 'SM_Cable', 4620, y, 248, scale=(1.43, 1, 1))
    m.add(R, 'SM_Cable', 6060, y, 248, scale=(1.43, 1, 1))
for i in range(26):
    m.add(R, 'SM_Giant_Cabinet', 4900 + 95 * i, 458, 0, yaw=-90, collide=True)

for i in range(9):                                          # shelves with boxes along the other wall
    x = 4700 + 300 * i
    m.block('Shelves', x - 4, x, 2728, 2796, 0, 215)
    for z in (30, 82, 134, 186):
        m.block('Shelves', x, x + 296, 2730, 2795, z - 4, z)
        for k in range(3):
            w, d, h = rng.uniform(35, 88), rng.uniform(30, 55), rng.uniform(14, 42)
            m.turned('Shelves', x + 50 + 98 * k, 2763, z + h, w, d, h, rng.uniform(-6, 6), collide=False)

for i, y in enumerate((800, 990, 1180, 1370, 2050, 2240)):
    m.add(R, 'SM_Giant_Console', 7375, y, 0, collide=True)
    m.add(R, 'SM_Giant_Monitor', 7425, y + 20, 121)
    m.single(f'B_Screen_{i}', 'SM_Giant_Screen' if i % 3 else 'SM_Giant_Screen_Dead', 7424, y + 20, 121, data=(i % 2,) if i % 3 else (), folder='Room')
    m.add(R, 'SM_Cup', 7395, y - 50, 77.1, yaw=rng.uniform(0, 360))
    if i % 2:
        m.add(R, 'SM_Chair', 7300, y, 0, yaw=rng.uniform(-25, 25), collide=True)
for n in range(40):                                         # small boxes on the floor, away from the way through
    w, d, h = rng.uniform(25, 60), rng.uniform(25, 60), rng.uniform(15, 50)
    m.turned('Crates', rng.uniform(4900, 7100), rng.choice((rng.uniform(560, 720), rng.uniform(2540, 2660))), h, w, d, h, rng.uniform(0, 90))
for x, y in ((5080, 860), (5990, 2100), (6690, 1190)):
    m.add(R, 'SM_Bucket', x, y, 0, yaw=rng.uniform(0, 360))

# None of them reaches the corridor. Without shadows it would get brighter there when the room is loaded.
m.lamp('B_Light_1', 5550, 1250, 235, 15, 950, True, offset=32)
m.lamp('B_Light_2', 6950, 2250, 235, 17, 1200, offset=32)
m.lamp('B_Light_3', 5250, 1480, 235, 7, 640, strip=200, offset=32)
m.sound('B_Hum', 'Hum_Loop', 6050, 1600, 200, 0.3, 1500)

# --- What moves and decides, always loaded -----------------------------------

m.place = None


def door(label, x, y):
    """Slides up. The leaf is a bit larger than the corridor, so its edges run inside walls and ceiling."""
    d = m.spawn(unreal.StratumMover, label, f'{m.tag}/Mechanisms', x, y, 0)
    leaf = d.get_editor_property('moving_mesh')
    leaf.set_static_mesh(m.mesh('SM_Door'))
    leaf.set_relative_scale3d(unreal.Vector(1, 0.82, 0.726))
    m.put(d, end_offset=unreal.Vector(0, 0, 246), speed=170.0, loop_sound='Door_Loop', start_sound='None', stop_sound='Door_Stop', sound_radius=1500.0)
    return d


doors = {'A': door('Door_A', 50, 0), 'B': door('Door_B', 4550, 1680)}
zones = {'A': m.zone('Door A', -1000, 1000, -400, 400, -100, 400), 'B': m.zone('Door B', 3500, 5400, 1280, 2080, -100, 400)}
inside = m.zone('Lock', 100, 4500, -200, 1900, -100, 400)
if m.cls('StratumLoadArea') and m.cls('StratumLoadLock'):
    ends = []
    for place, (x, y, radius) in AREAS.items():
        area = m.spawn(unreal.StratumLoadArea, f'LoadArea_{place}', f'{m.tag}/Mechanisms', x, y, 0)
        m.put(area, radius=float(radius), place_tag=f'Place_{place}')
        end = unreal.StratumLoadLockEnd()
        for key, value in {'door': doors[place], 'area': area, 'approach': zones[place]}.items():
            end.set_editor_property(key, value)
        ends.append(end)
    lock = m.spawn(unreal.StratumLoadLock, 'LoadLock', f'{m.tag}/Mechanisms', 1880, 840, 0)
    m.put(lock, ends=ends, inside=inside)

m.player_start(*START, 0, 180)
m.ambient(0.06)
m.fog()
m.backdrop()
m.exposure()

m.bench('01_HallView', -5200, -300, 165, 180)
m.bench('02_HallBack', -5700, 900, 165, -20)
m.bench('03_Lock', 2300, 1680, 165, 0)
m.bench('04_Room', 5000, 1680, 165, 8)

RESULT = m.finish()
m.check()
RESULT['instances_per_place'] = m.sizes
