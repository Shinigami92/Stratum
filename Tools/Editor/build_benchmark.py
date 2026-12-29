"""L_Benchmark: four rooms that a player measures their PC with, see Source/Stratum/Core/StratumBenchmarkRun.h. Part of the packaged game. Units are cm.

    Tools/run_scripts.sh build_benchmark+build_reflections -PlaceMap=L_Benchmark -Maps=L_Benchmark
    Tools/run_game_benchmark.sh                 runs it the way a player does
    Tools/run_benchmark.ps1 -Map L_Benchmark    the same views, measured like those of L_Strata

It must not give anything away: nothing that can be used or that moves by itself like a machine, no light spheres, no lamp to find, and no room that looks like a place of the game.
Only walls, lamps, water, haze and what is in the air.

Every room has one kind of work that is heavy in the game, so the numbers say which one a PC has trouble with:

    Lamps       a hall with 44 lamps and three lights whose shadows fall through trusses and railings
    Water       clear water under 30 lamps, mist close above it, drops. The floor and the columns are wet and mirror
    View        600 m of wall panels to both sides, haze in layers, the largest shadows
    Corridor    four lamps between two walls close by. The easy one: what every picture costs, however little is in it

The heaviest one costs about 5 fps more than the hardest spot of the game, so whoever reaches their goal here has a little headroom (the user on 2026-12-29). The numbers and how they were compared:
docs/DESIGN.md. Compare again after a change here and before a release.

A camera goes along the views tagged Path=<room>, in the order of their names, in a headset as well. Spot=<room> is where one could stand. The player stands at the first one when it is over.
"""
import importlib
import os
import random
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import place_lib
import surface_lib
importlib.reload(place_lib)
importlib.reload(surface_lib)
import strata
from place_lib import COLD, L, WARM

NAME, EYE = 'L_Benchmark', 165

# One place that is always loaded: no data layer, nothing for the connections of L_Strata
strata.PLACES['benchmark'] = dict(stage=1, at=(0, 0, 0), yaw=0, box=(0, 600, -150, 2000, -150, 150), mood='inside')
place_lib.strata.PLACES['benchmark'] = strata.PLACES['benchmark']
place_lib.strata.MAP = NAME
place_lib.layer = lambda name, problems: (None, None)
place_lib.LINKS = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'Benchmark'


class Level(place_lib.Place):
    def areas(self):
        pass


p = Level('benchmark')
rng = random.Random(7)
p.backdrop(400000.0)
p.exposure(2.0)
p.put(p.spawn(unreal.StratumAtmosphere, 'Atmosphere', 'Benchmark/Light'), dust_mesh=p.mesh('SM_Air'))


def panels(group, side, plane, u0, u1, z0, z1, size=1000):
    """A wall of panels. `side`: the way out of the wall, '+x', '-x', '+y' or '-y'. `plane`: its x or y, `u0`, `u1`: from and to along it. Something solid lies behind them."""
    yaw = {'+x': 0, '-x': 180, '+y': 90, '-y': -90}[side]
    k = size / 1000
    for i in range(round((u1 - u0) / size)):
        for j in range(round((z1 - z0) / size)):
            u, z = u0 + size * (i + 0.5), z0 + size * j
            x, y = (plane, u) if side[1] == 'x' else (u, plane)
            p.add(group, 'SM_Wall_' + rng.choice('AABC'), x, y, z, yaw=yaw, scale=(1, k, k), collide=True)
    out = -1 if side[0] == '+' else 1
    a, b = sorted((plane + out * 60, plane + out * 260))
    p.block(f'{group}/Behind', *((a, b, u0 - 200, u1 + 200) if side[1] == 'x' else (u0 - 200, u1 + 200, a, b)), z0 - 100, z1 + 100)


def path(number, room, views, spot):
    """`views`: x, y, z, yaw, pitch. `spot`: x, y, floor, yaw."""
    for i, (x, y, z, yaw, pitch) in enumerate(views):
        cam = p.bench(f'{number}{i}_{room}', x, y, z, yaw, pitch)
        cam.tags = [*cam.tags, f'Path={room}']
    x, y, floor, yaw = spot
    cam = p.bench(f'{number}9_{room}_Spot', x, y, floor + EYE, yaw)
    cam.tags = [*cam.tags, f'Spot={room}']


# --- 1. Many lamps ----------------------------------------------------------------------------------------------------------

G, Y = 'Lamps', 0                              # x 0 to 9000, 40 m wide, 30 m high
p.block(G, -200, 9200, Y - 2200, Y + 2200, -100, 0)
p.block(G, -200, 9200, Y - 2200, Y + 2200, 3000, 3100)
panels(f'{G}/Walls', '+y', Y - 2000, 0, 9000, 0, 3000)
panels(f'{G}/Walls', '-y', Y + 2000, 0, 9000, 0, 3000)
panels(f'{G}/Walls', '+x', 0, Y - 2000, Y + 2000, 0, 3000)
panels(f'{G}/Walls', '-x', 9000, Y - 2000, Y + 2000, 0, 3000)
p.mood(G, -300, 9300, Y - 2300, Y + 2300, -200, 3200, like='inside', blend=0.1, fog_density=0.005)
for i in range(8):
    x = 700 + 1080 * i
    for side in (-1, 1):
        y = Y + side * 1050
        p.block(f'{G}/Columns', x - 65, x + 65, y - 65, y + 65, 0, 3000)
        p.block(f'{G}/Columns', x - 95, x + 95, y - 95, y + 95, 0, 90)
        p.block(f'{G}/Columns', x - 95, x + 95, y - 95, y + 95, 1360, 1400)
        # One lamp low on the column, one high, on opposite sides
        p.wall_lamp(f'{G}_Low_{i}_{side}', x - 75, y, 330, 180, length=110, intensity=16, radius=1900, color=WARM if (i + side) % 3 else COLD, glow=300 if i % 2 else 0)
        p.wall_lamp(f'{G}_High_{i}_{side}', x + 75, y, 1900, 0, length=110, intensity=22, radius=2400, color=COLD)
    p.block(f'{G}/Beams', x - 40, x + 40, Y - 2000, Y + 2000, 2480, 2580)
    if i < 7:
        for side in (-1, 1):
            p.add(f'{G}/Beams', 'SM_Truss', x + 40, Y + side * 1050, 2700, scale=(1.0, 0.7, 0.7))
for side in (-1, 1):                             # a gallery along both walls, its railing throws the finest shadows
    p.block(f'{G}/Gallery', 0, 9000, *sorted((Y + side * 1960, Y + side * 1560)), 1360, 1400)
    p.rail(f'{G}/Rail', 40, Y + side * 1570, 8960, Y + side * 1570, 1400)
for i in range(12):
    p.ceiling_lamp(f'{G}_Hung_{i}', 1240 + 1080 * (i % 6) * 1.2, Y + (-560 if i < 6 else 560), 2900, yaw=90, intensity=34, radius=3000, length=300, gap=900, color=COLD, glow=420 if i % 2 == 0 else 0)
p.spot(f'{G}_Sun_0', 900, Y - 1500, 2900, (4600, Y + 700, 0), 5200, 7200, 36, 12, True, COLD)
p.spot(f'{G}_Sun_1', 8300, Y + 1500, 2900, (4700, Y - 600, 0), 4200, 7200, 36, 12, True, WARM)
p.spot(f'{G}_Sun_2', 4600, Y - 1500, 2900, (6300, Y + 900, 0), 3000, 5200, 40, 12, True, COLD)
for i in range(9):
    p.haze(f'{G}_Low_{i}', 900 + 900 * i, Y + rng.uniform(-1100, 1100), rng.uniform(60, 500), rng.uniform(900, 1500), rng.uniform(700, 1100), rng.uniform(160, 420), (0.006, 0.0078, 0.0095), noise=0.6, size=5.0)
for i, (x, y) in enumerate(((2100, 300), (4300, -400), (6500, 250))):
    p.single(f'{G}_Steam_{i}', 'SM_Steam', x, Y + y, 4, folder='Air')
    p.single(f'{G}_Dust_{i}', 'SM_Dust', x + 300, Y - y, 260, folder='Air')
    p.block(f'{G}/Things', x - 90, x + 90, Y + y - 90, Y + y + 90, 0, 3, False)
for i in range(26):                              # something on the floor for the shadows to fall on
    x, y, w, h = rng.uniform(900, 8500), Y + rng.choice((-1, 1)) * rng.uniform(380, 860), rng.uniform(60, 160), rng.uniform(50, 190)
    p.turned(f'{G}/Things', x, y, h, w, w * rng.uniform(0.6, 1.0), h, rng.uniform(0, 90))
p.reflection(f'{G}_A', 2600, Y, 700, 3600)
p.reflection(f'{G}_B', 6600, Y, 700, 3600)
path(1, G, [(350, Y - 250, 210, 8, 2), (2600, Y - 420, 260, 14, 6), (4700, Y + 260, 620, -18, 4), (6500, Y + 420, 1250, -150, -8), (5200, Y, 1750, -178, -16)], (900, Y, 0, 0))

# --- 2. Water -----------------------------------------------------------------------------------------------------------------

G, Y = 'Water', 60000                          # x 0 to 8000, 60 m wide, 20 m high. The water lies at 0, the floor 2.4 m below
p.block(G, -200, 8200, Y - 3200, Y + 3200, -340, -240)
p.block(G, -200, 8200, Y - 3200, Y + 3200, 2000, 2100)
panels(f'{G}/Walls', '+y', Y - 3000, 0, 8000, -240, 1760)
panels(f'{G}/Walls', '-y', Y + 3000, 0, 8000, -240, 1760)
panels(f'{G}/Walls', '+x', 0, Y - 3000, Y + 3000, -240, 1760)
panels(f'{G}/Walls', '-x', 8000, Y - 3000, Y + 3000, -240, 1760)
for a, b, c, d in ((-200, 8200, Y - 3200, Y - 2950), (-200, 8200, Y + 2950, Y + 3200), (-200, 50, Y - 3200, Y + 3200), (7950, 8200, Y - 3200, Y + 3200)):
    p.block(f'{G}/Edge', a, b, c, d, 1700, 2000)
p.mood(G, -300, 8300, Y - 3300, Y + 3300, -400, 2200, like='inside', blend=0.1, fog_density=0.008, fog_glow=(0.02, 0.028, 0.034))
p.single(f'{G}_Surface', 'SM_Water_Disc', 4000, Y, 0, scale=(5.4, 5.4, 1), material='M_Water_Clear', folder='Water')
k = 0
for i in range(5):
    for j in range(4):
        x, y = 1100 + 1450 * i, Y - 2250 + 1500 * j
        p.block(f'{G}/Columns', x - 80, x + 80, y - 80, y + 80, -240, 2000)
        p.block(f'{G}/Columns', x - 110, x + 110, y - 110, y + 110, 1560, 1700)
        p.block(f'{G}/Columns', x - 130, x + 130, y - 130, y + 130, -240, -150)
        k += 1
        if (i + j) % 2 == 0:                     # close above the water, so that it mirrors them
            p.wall_lamp(f'{G}_{k}', x - 90, y, 230, 180, length=130, intensity=20, radius=2300, color=WARM if j % 3 else COLD, glow=320)
        p.wall_lamp(f'{G}_{k}_Back', x + 90, y, 420 + 160 * (k % 3), 0, length=130, intensity=15, radius=2300, color=COLD, glow=260 if k % 2 else 0)
    p.block(f'{G}/Beams', 1100 + 1450 * i - 45, 1100 + 1450 * i + 45, Y - 3000, Y + 3000, 1700, 1830)
p.spot(f'{G}_Sun_0', 7200, Y + 1600, 1900, (3400, Y - 700, 0), 4200, 7000, 34, 10, True, COLD)
p.spot(f'{G}_Sun_1', 900, Y + 2300, 1900, (4300, Y + 300, 0), 3600, 6500, 34, 10, True, COLD)
p.spot(f'{G}_Sun_2', 3300, Y - 2400, 1900, (5900, Y + 200, 0), 2600, 5600, 38, 12, True, WARM)
for i in range(12):
    x, y = rng.uniform(1500, 7000), Y + rng.uniform(-2300, 2300)
    p.haze(f'{G}_{i}', x, y, 60, rng.uniform(1100, 1900), rng.uniform(900, 1500), rng.uniform(130, 300), (0.008, 0.011, 0.0135), noise=0.6, size=5.0)
for i in range(10):
    p.single(f'{G}_Drops_{i}', 'SM_Drops', rng.uniform(1200, 6500), Y + rng.uniform(-900, 900), 1900, scale=(0.8, 0.8, 0.32), folder='Air')
for i in range(30):                              # seen through the water
    x, y, w, h = rng.uniform(500, 7500), Y + rng.uniform(-2700, 2700), rng.uniform(80, 260), rng.uniform(30, 150)
    p.turned(f'{G}/Below', x, y, -240 + h, w, w * rng.uniform(0.4, 1.0), h, rng.uniform(0, 90))
p.block(f'{G}/Pier', 0, 1500, Y - 1650, Y - 1350, -240, 45)
p.rail(f'{G}/Rail', 40, Y - 1355, 1480, Y - 1355, 45)
p.reflection(f'{G}_A', 2200, Y, 420, 3300)
p.reflection(f'{G}_B', 5800, Y, 420, 3300)
path(2, G, [(300, Y - 1500, 210, 16, -7), (2000, Y - 250, 480, 20, -20), (3900, Y + 260, 780, 4, -27), (5900, Y + 480, 900, -70, -28), (6900, Y - 100, 940, -160, -25)], (1250, Y - 1500, 45, 18))

# --- 3. Wide view -------------------------------------------------------------------------------------------------------------

G, Y = 'View', 130000                          # x 0 to 60000, 200 m wide, 240 m high
LOW, HIGH, HALF, LONG = -13000, 11000, 10000, 60000
AIR = (0.0085, 0.0118, 0.0165)
panels(f'{G}/Walls', '+y', Y - HALF, 0, LONG, LOW, HIGH)
panels(f'{G}/Walls', '-y', Y + HALF, 0, LONG, LOW, HIGH)
panels(f'{G}/Walls', '-x', LONG, Y - HALF, Y + HALF, LOW, HIGH, 2000)
panels(f'{G}/Walls', '+x', 0, Y - HALF, Y + HALF, LOW, HIGH, 2000)
for z in (LOW - 200, HIGH):
    p.block(G, -300, LONG + 300, Y - HALF - 300, Y + HALF + 300, z, z + 200)
p.mood(G, -500, LONG + 500, Y - HALF - 500, Y + HALF + 500, LOW - 500, HIGH + 500, like='shaft', blend=0.1, second_fog_density=0.05, second_fog_height_falloff=0.25, second_fog_height_offset=-9000.0)
for i in range(9):                               # what stands and hangs in between, never in front of the first view
    x, side = 6500 + 6000 * i, -1 if i % 2 else 1
    y, w, d = Y + side * rng.uniform(5200, 7600), rng.uniform(1100, 1900), rng.uniform(1100, 1900)
    top = HIGH if i % 3 == 0 else rng.uniform(1500, 7500)
    p.block(f'{G}/Towers', x - w / 2, x + w / 2, y - d / 2, y + d / 2, LOW, top)
    for z in range(LOW + 1500, int(top) - 400, 1500):
        p.block(f'{G}/Towers', x - w / 2 - 70, x + w / 2 + 70, y - d / 2 - 70, y + d / 2 + 70, z, z + 110)
        for a in (-0.3, 0.05, 0.32):
            if rng.random() < 0.55:
                p.add(f'{G}/Windows', 'SM_LightStrip_Warm' if rng.random() < 0.6 else 'SM_LightStrip', x - w / 2 - 8, y + a * d, z + 520, scale=(1, rng.uniform(0.3, 0.8), 3))
for i, (x, z) in enumerate(((9000, -2600), (16500, 2900), (27000, -900), (39000, 4200))):       # across
    p.block(f'{G}/Bridges', x - 260, x + 260, Y - HALF, Y + HALF, z - 90, z)
    for k in range(20):
        p.add(f'{G}/Bridges', 'SM_Truss', x - 200, Y - HALF + 1000 * k, z - 260, yaw=90)
        if k % 2:
            p.add(f'{G}/Windows', 'SM_LightStrip', x - 268, Y - HALF + 1000 * k, z - 45, scale=(1, 0.6, 1))
for i in range(260):                             # lamps far away, only the glass
    x, z, side = rng.uniform(2500, LONG - 1500), rng.uniform(LOW + 1500, HIGH - 800), rng.choice((-1, 1))
    p.add(f'{G}/Windows', 'SM_LightStrip_Warm' if rng.random() < 0.5 else 'SM_LightStrip', x, Y + side * (HALF - 62), z, yaw=90, scale=(1, rng.uniform(0.5, 1.4), rng.uniform(1, 3)))
for i, (x, y, z, rx, ry, rz, k) in enumerate(((14000, 0, -6500, 9000, 8000, 3200, 1.0), (30000, -2000, -4000, 13000, 9000, 4200, 1.0), (47000, 0, 1000, 11000, 10000, 9000, 1.3),
        (9500, 5200, 1800, 3600, 2600, 2100, 0.7), (21000, -4800, 4300, 5200, 3600, 2300, 0.8), (57000, 0, 2500, 5000, 9000, 9000, 2.2), (35000, 4200, 6500, 6500, 4200, 2300, 0.8))):
    p.haze(f'{G}_{i}', x, Y + y, z, rx, ry, rz, [v * k for v in AIR], noise=0.5, size=5.0)
p.spot(f'{G}_Sun_0', 21000, Y - 7000, 10600, (9500, Y + 4500, -3500), 90000, 26000, 30, 10, True, COLD)
p.spot(f'{G}_Sun_1', 2500, Y + 8500, 9800, (15500, Y - 7000, -1000), 70000, 26000, 30, 10, True, COLD)
p.spot(f'{G}_Sun_2', 33000, Y + 7500, 10000, (22000, Y - 6500, 500), 90000, 26000, 32, 10, True, WARM)
for i in range(10):                              # banks one behind the other
    x = 5500 + 4600 * i
    p.haze(f'{G}_Bank_{i}', x, Y + rng.uniform(-4500, 4500), rng.uniform(-5000, 3800), rng.uniform(2600, 5200), rng.uniform(3500, 6500), rng.uniform(900, 1900), [v * 0.45 for v in AIR], noise=0.6, size=5.0)
p.block(f'{G}/Ledge', 0, 900, Y - 3000, Y + 3000, -60, 0)
p.rail(f'{G}/Rail', 885, Y - 2990, 885, Y + 2990, 0)
for i in range(7):
    p.block(f'{G}/Ledge', 0, 760, Y - 2700 + 900 * i - 30, Y - 2700 + 900 * i + 30, -170, -60)
for i in range(4):
    p.wall_lamp(f'{G}_{i}', 80, Y - 2250 + 1500 * i, 320, 0, intensity=14, radius=1400, color=WARM)
p.reflection(f'{G}_Ledge', 500, Y, 300, 3400)
p.reflection(f'{G}_All', 15000, Y, 500, 40000)
path(3, G, [(420, Y - 2100, 180, 24, -5), (640, Y - 700, 200, 6, -4), (2600, Y + 300, 700, -8, -12), (6200, Y + 100, 1500, -20, -9), (9000, Y - 900, 2300, 10, -7)], (500, Y, 0, 0))

# --- 4. Narrow corridor --------------------------------------------------------------------------------------------------------

G, Y = 'Corridor', 190000                      # x 0 to 3200, 3.2 m wide, 2.9 m high
p.room(G, 0, 3200, Y - 160, Y + 160, 0, 290)
p.mood(G, -100, 3300, Y - 260, Y + 260, -100, 390, like='inside', blend=0.1)
for i in range(8):
    x = 200 + 400 * i
    p.block(f'{G}/Ribs', x - 14, x + 14, Y - 160, Y - 138, 0, 290, False)
    p.block(f'{G}/Ribs', x - 14, x + 14, Y + 138, Y + 160, 0, 290, False)
    p.block(f'{G}/Ribs', x - 14, x + 14, Y - 160, Y + 160, 266, 290, False)
for y, z, w in ((-128, 236, 13), (-128, 214, 9), (126, 244, 17)):
    p.block(f'{G}/Lines', 0, 3200, Y + y - w / 2, Y + y + w / 2, z - w / 2, z + w / 2, False)
for i in range(4):
    p.ceiling_lamp(f'{G}_{i}', 400 + 800 * i, Y, 270, yaw=90, intensity=8, radius=900, color=WARM if i % 2 else COLD)
p.single(f'{G}_Dust', 'SM_Dust', 1300, Y, 150, scale=(1, 0.45, 0.6), folder='Air')
p.reflection(f'{G}_A', 800, Y, 150, 900)
p.reflection(f'{G}_B', 2400, Y, 150, 900)
path(4, G, [(150, Y, 165, 0, 0), (1100, Y + 30, 165, 6, -3), (2000, Y - 30, 165, -8, 0), (2900, Y, 165, -4, 2)], (300, Y, 0, 0))
p.player_start(300, Y, 0)

# Only the room that one is in is there, like the places of the game. With ray tracing the other three cost 1.1 ms, although nobody sees them.
ROOMS = {'Lamps': (-2600, 2600), 'Water': (56400, 63600), 'View': (119000, 141000), 'Corridor': (189000, 191000)}      # y from and to
for room, (y0, y1) in ROOMS.items():
    p.zone_box(unreal.StratumZone, f'Zone_{room}', 'Zones', -3000, 63000, y0 - 2000, y1 + 2000, -14000, 12000).set_editor_property('zone_name', room)
    area = p.spawn(unreal.StratumLoadArea, f'Area_{room}', f'{p.tag}/Mechanisms')
    p.put(area, far_tag=f'Room_{room}')
    p.link(area, zones=[L(f'Zone_{room}')])

RESULT = p.finish()
RESULT['rooms'] = {}
for a in p.actors.get_all_level_actors():
    if not a.actor_has_tag(p.tag) or a.get_class().get_name() not in ('StratumInstancedMesh', 'StaticMeshActor', 'PointLight', 'SpotLight') or a.get_actor_label() == 'Backdrop':
        continue
    middle, half = a.get_actor_bounds(False)
    y0, y1 = (a.get_actor_location().y,) * 2 if 'Light' in a.get_class().get_name() else (middle.y - half.y, middle.y + half.y)
    for room, (low, high) in ROOMS.items():
        if low <= y0 and y1 <= high:
            a.tags = [*a.tags, f'Room_{room}']
            RESULT['rooms'][room] = RESULT['rooms'].get(room, 0) + 1
            break
    else:
        RESULT['rooms'].setdefault('all of them', []).append(a.get_actor_label())
# The room with the water is wet. That mirrors, and with ray tracing that is what the hardest place of the game spends most of its time on.
mine = [a for a in p.actors.get_all_level_actors() if a.actor_has_tag(p.tag)]
smooth = [a for a in mine if a.actor_has_tag('Room_Water')]
RESULT['skin'] = surface_lib.skin([a for a in mine if a not in smooth], 'shaft', problems=p.problems)
RESULT['smooth'] = surface_lib.skin(smooth, 'wet', problems=p.problems)
surface_lib.save()
