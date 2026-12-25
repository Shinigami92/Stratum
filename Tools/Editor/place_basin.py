"""The water without end: where the lake of the cistern went. A flooded hall that goes on to all sides until the mist takes it. Units are cm, same coordinates as `cistern`.

It has no way and no zones. The ledge, the stairs and the landing stage from which one sees it belong to place_cistern.py (section 10a), so nobody can fall through a floor that is not loaded.
It is there while the player is in the sump of the cistern or on that ledge, and in the first meters of `spiral`. Nobody can get there before the plug is pulled.

      height  what
       -1800  the ceiling, 40 m above the water. It ends at the round wall of the lake
       -4200  the underside of the lake, carried by girders and thick pillars. The water comes down from its edge
       -4800  the ledge
       -5767  the landing stage
       -5840  the water

- Everything stands on its own reflection: below the water it is all there once more, upside down (`twin()`, and the meshes of build_kit_basin.py have both halves). The water is a dark film that lets
  more of it through the less steeply one looks at it. So nothing real may reach below the water, and what moves up and down needs a second one that moves the other way.
- The pillars stand where a grid of 60 m would have them, but never exactly: some are missing, broken, lean, or are still being built. One of them is being set by a gantry, under an opening.
- Lamps are where somebody could stand: on the ferry, in the tower far out, and on the posts of the lane that lead there (Row_Basin_Lane and Row_Basin_End, on after Chain_Basin).
- The haze, the shafts of light and the horizon lie around the level of the water, so they are their own reflection too. They come before the water (`shown`), like in place_cistern.py.
"""
import importlib
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import place_lib
importlib.reload(place_lib)
from place_lib import COLD

p = place_lib.Place('basin', seed=77)
r = p.rng

# --- Numbers. build_kit_basin.py knows the same ones -----------------------------------------------------------------------------

WATER, HIGH = -5840, 4040
TILE, FIRST = 12000, (7300, -6190)
HOLES = ((2, 0), (1, 2), (4, 1), (3, 3), (5, -1))
FALL, FALL_YAW, FALL_HALF = (11000, -2700), 240, 1150
MIDDLE = (10000, -5000)
STAGE = (11100, -5950)                      # from here one sees the most, and what is far away is turned to it
DRUM, HOLD, REACH = 480, 900, 1750
WINDOWS = [(-2130, y, z) for y, z in ((-1200, 900), (-700, 900), (300, 900), (900, 1420), (-1200, 1420), (-200, 1940), (300, 1940), (1300, 1940), (-700, 2460), (900, 2980))]

CX, CY = 7000, 0                            # the lake above
LAKE, ROUND = -4200, 6215                   # its underside, and the outside of its wall
WALL_X, WALL_Y = 7262, -6190                # the shore: walls in the west and in the south
CORNER = 14000                              # where the wall in the south ends
SLOTS = (-6190, -5250), (-6880, -4871)      # in the wall in the west there is an opening, the ledge lies in it

PACE = 62.0                                 # s for one piece of the pillar
FERRY = 230.0                               # cm per second


def at(angle, reach, x=CX, y=CY):
    return x + reach * math.cos(math.radians(angle)), y + reach * math.sin(math.radians(angle))


def towards(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def twin(group, x0, x1, y0, y1, z0, z1):
    """A block between two heights, and its reflection. One that stands in the water becomes one block."""
    if z0 <= WATER:
        p.block(group, x0, x1, y0, y1, 2 * WATER - z1, z1, False)
        return
    p.block(group, x0, x1, y0, y1, z0, z1, False)
    p.block(group, x0, x1, y0, y1, 2 * WATER - z1, 2 * WATER - z0, False)


def twin_turned(group, x, y, z0, z1, long, wide, yaw):
    if z0 <= WATER:
        p.turned(group, x, y, z1, long, wide, 2 * (z1 - WATER), yaw, collide=False)
        return
    p.turned(group, x, y, z1, long, wide, z1 - z0, yaw, collide=False)
    p.turned(group, x, y, 2 * WATER - z0, long, wide, z1 - z0, yaw, collide=False)


def far(group, name, x, y, yaw=0.0, scale=(1, 1, 1)):
    p.add(f'Far/{group}', f'SM_Basin_Far_{name}', x, y, WATER, yaw=yaw, scale=scale)


def shown(a, order, part='static_mesh_component'):
    """`order`: the water has -5, what has less is seen through it."""
    a.get_editor_property(part).set_editor_property('translucency_sort_priority', order)
    return a


SURFACE, BELOW_IT = -5, -6

# --- 1. The shore ---------------------------------------------------------------------------------------------------------------------

(Y0, Y1), (LOW, UP) = SLOTS
twin('Shore/West', WALL_X - 72, WALL_X, Y0 - 60, Y1, WATER, UP)                         # below the ledge
for i in range(8):
    y0, y1 = Y1 + 1430 * i, Y1 + 1430 * (i + 1)
    twin('Shore/West', WALL_X - 72, WALL_X + 4 * (i % 2), y0, y1, WATER, LAKE + 40)
    twin('Shore/Ribs', WALL_X - 10, WALL_X + 95, y0 + 190, y0 + 330, WATER, LAKE + 20)
    if i % 3 != 1:
        twin('Shore/Ribs', WALL_X - 10, WALL_X + 150, y0 + 165, y0 + 355, WATER, WATER + 420 + 160 * (i % 4))
twin('Shore/Ribs', WALL_X - 10, WALL_X + 40, Y0, Y1, UP - 95, UP - 25)
for x0, x1, top in ((7215, 7800, LAKE + 30), (7800, 9400, WATER + HIGH + 60), (9400, 11520, WATER + HIGH + 64), (11520, 12700, WATER + HIGH + 60), (12700, CORNER, WATER + HIGH + 64)):
    twin('Shore/South', x0, x1, WALL_Y - 70, WALL_Y - (0 if x0 > 11000 else 6), WATER, top)          # as far as one can walk, the one of `cistern` lies in front of it
twin('Shore/South', 7215, 7820, WALL_Y - 8, WALL_Y + 130, LAKE - 4, LAKE + 70)               # closes the gap to the floor of the lake
for x in (11720, 12640, 13560):                                                         # beyond the stage, so nobody walks into them
    twin('Shore/Ribs', x, x + 150, WALL_Y - 10, WALL_Y + 100, WATER, WATER + HIGH + 20)
twin('Shore/Ribs', 7790, 11530, WALL_Y - 20, WALL_Y + 90, WATER + HIGH - 60, WATER + HIGH + 75)
twin('Shore/Ribs', 11560, CORNER, WALL_Y - 10, WALL_Y + 42, WATER + 1610, WATER + 1700)
twin('Shore/Ribs', 7900, CORNER, WALL_Y - 10, WALL_Y + 30, WATER + 2960, WATER + 3050)
far('Shore', 'Tower', CORNER + 1700, WALL_Y - 2300, 12)                                 # what stands at its corner
for i in range(25):                                                                     # in the north the wall in the west goes on beside the lake, as far as one can see
    far('Shore', 'Shore', WALL_X - 4 * (i % 2), 9190 + 6000 * i, 0)
for i in range(23):                                                                     # nothing one could see as a wall: behind the last pillars there has to be something the mist can lie on
    far('Shore', 'Shore', *at(-29 + 6 * i, 158000, *STAGE), -29 + 6 * i + 180, (1, 2.9, 1))

# --- 2. The lake from outside and from below -------------------------------------------------------------------------------------------

for k in range(18):                                                                     # its round wall. What is turned away from the ledge can't be seen
    a = -81 + 4 * k
    twin_turned('Lake/Wall', *at(a, ROUND + 30 + (k % 2)), LAKE - 90 - 4 * (k % 2), WATER + HIGH + 40 + 4 * (k % 2), 60, 2 * (ROUND + 62) * math.tan(math.radians(2)) + 6, a)
    if k % 2:
        twin_turned('Lake/Ribs', *at(a, ROUND + 95), LAKE - 150, WATER + HIGH + 30, 90, 130, a)
    for z in (-3750, -2850):
        twin_turned('Lake/Ribs', *at(a, ROUND + 70), z, z + 70, 60, 2 * (ROUND + 100) * math.tan(math.radians(2)) + 4 + k % 2, a)


def edge(u):
    """How far the lake reaches in one direction, `u` beside its middle."""
    return math.sqrt(max((ROUND - 90) ** 2 - u * u, 0))


for i, y in enumerate((-5350, -4300, -3130, -1950, -760, 420, 1600, 2780, 3950, 5100)):
    twin('Lake/Girders', WALL_X - 5, CX + edge(y), y - 75, y + 75, LAKE - 170 - 12 * (i % 2), LAKE + 6)
for i, x in enumerate((8420, 9640, 10880, 12050)):
    twin('Lake/Girders', x - 55, x + 55, -edge(x - CX), edge(x - CX), LAKE - 95 - 7 * (i % 2), LAKE + 5)
for i in range(6):                                                                      # the reflection of the slabs: the real ones are the floor of `cistern`
    x0 = WALL_X + 975 * i
    for y0 in (-6000, -4000, -2000, 0, 2000, 4000):
        reach = min(edge(x0 - CX), edge(x0 - CX + 975) + 700)
        a, b = max(y0, -reach), min(y0 + 2000, reach)
        if b - a > 50:
            p.block('Lake/Reflection', x0, x0 + 975, a, b, 2 * WATER - LAKE, 2 * WATER - LAKE + 60, False)
CARRY = [(8480, -3760), (9230, -1830), (12080, -1980), (8560, -930), (11880, -1290), (10250, 640), (8460, 1720), (12010, 1840), (9820, 3350), (8400, 4350), (11160, 3700)]
for i, (x, y) in enumerate(CARRY):
    wide, deep, yaw = r.uniform(210, 300), r.uniform(190, 260), r.choice((0, 0, 0, 45))
    twin_turned('Lake/Pillars', x, y, WATER, LAKE + 10, wide, deep, yaw)
    twin_turned('Lake/Pillars', x, y, WATER, WATER + r.uniform(60, 130), wide + 130, deep + 130, yaw)
    twin_turned('Lake/Pillars', x, y, LAKE - 260, LAKE - 90, wide + 90, deep + 90, yaw)
    twin_turned('Lake/Pillars', x, y, LAKE - 192, LAKE + 4, wide + 230, deep + 230, yaw)

# --- 3. The water that falls --------------------------------------------------------------------------------------------------------------

# A trough hangs below the edge of the lake, and it runs over
c, s = math.cos(math.radians(FALL_YAW)), math.sin(math.radians(FALL_YAW))
LIP = -4345


def fall_at(ahead, aside):
    return FALL[0] + ahead * c - aside * s, FALL[1] + ahead * s + aside * c


twin_turned('Fall/Trough', *fall_at(-420, 0), LIP - 190, LIP - 120, 520, 2 * FALL_HALF + 340, FALL_YAW)
twin_turned('Fall/Trough', *fall_at(-172, 0), LIP - 191, LIP, 36, 2 * FALL_HALF + 300, FALL_YAW)
for side in (-1, 0, 1):
    twin_turned('Fall/Trough', *fall_at(-400, side * (FALL_HALF + 110)), LIP - 230, LAKE + 8, 620, 90, FALL_YAW)
twin_turned('Fall/Trough', *fall_at(-690, 0), LIP - 192, LAKE + 7, 60, 2 * FALL_HALF + 320, FALL_YAW)

map_z = lambda z: p.to_map(0, 0, z)[2]
data = lambda seed: (map_z(LIP + 14), map_z(WATER - 150), 100, seed)
for i, (ahead, aside, wide) in enumerate(((0, 330, 7.4), (-26, 560, 4.6))):
    p.single(f'Basin_Fall_{i}', 'SM_Basin_Fall', *fall_at(ahead, aside), WATER, FALL_YAW, scale=(1, wide, 1), data=data(0.13 + 0.37 * i))
    shown(p.single(f'Basin_Fall_Twin_{i}', 'SM_Basin_Fall_Twin', *fall_at(ahead, aside), WATER, FALL_YAW, scale=(1, wide, 1), data=data(0.13 + 0.37 * i)), BELOW_IT)

# When the player comes to the edge (Trigger_Basin), the plate that still held the other half gives way. Its water waits 170 below the lake, where its material draws nothing, and comes up into its place
flap = p.mover('Basin_Flap', 'SM_Block', *fall_at(-140, -680), LAKE - 85, (0, 0, -1950), 1700, FALL_YAW, 'weight', scale=(0.24, 9.5, 1.75), acceleration=900.0, start_sound='Structure_Groan_1',
               stop_sound='Block_Set', loop_sound='None', sound_radius=14000.0, hide_at_end=True)
more = p.mover('Basin_Fall_More', 'SM_Basin_Fall', *fall_at(22, -330), WATER - 260, (0, 0, 260), 65, FALL_YAW, 'weight', scale=(1, 8.6, 1), acceleration=40.0, start_sound='Water_Gate',
               stop_sound='None', loop_sound='None', sound_radius=14000.0)
for i, value in enumerate(data(0.71)):
    more.get_editor_property('moving_mesh').set_default_custom_primitive_data_float(i, float(value))
under = p.single('Basin_Fall_Twin_More', 'SM_Basin_Fall_Twin', *fall_at(22, -330), WATER - 260, FALL_YAW, scale=(1, 8.6, 1), data=data(0.71))
p.attach(shown(under, BELOW_IT), more)

# --- 4. What stands in the water ---------------------------------------------------------------------------------------------------------------

LANE = [(12700, -5050), (14500, -4300), (16900, -3900), (19900, -3700), (23200, -3000), (26800, -1300), (30500, 1900), (34600, 6300), (39800, 10900), (45900, 14900), (52700, 18400)]
END = (62500, 24500)                        # the tower with the windows
hole_at = [(FIRST[0] + (i + 0.5) * TILE, FIRST[1] + (k + 0.5) * TILE) for i, k in HOLES]
GANTRY = hole_at[0][0] - 700, hole_at[0][1] + 300                                        # the pillar that is being set, in the light of the first opening
CROSSING = (35900, -15800), (22800, 33000)                                              # the way of the ferry
VIEW = [(STAGE, GANTRY, 700), (STAGE, END, 250)]                                        # nothing stands in the way of these


def beside(q, a, b):
    """How far a point is from a line between two others."""
    d = b[0] - a[0], b[1] - a[1]
    t = min(max(((q[0] - a[0]) * d[0] + (q[1] - a[1]) * d[1]) / (d[0] ** 2 + d[1] ** 2), 0), 1)
    return math.hypot(q[0] - a[0] - t * d[0], q[1] - a[1] - t * d[1])


def seen(x, y, slack=1.5):
    """Whether one can see a place from the ledge or from the stage."""
    if x < WALL_X + 500 or (y < WALL_Y + 500 and x < CORNER + 4200) or math.hypot(x - CX, y - CY) < ROUND + 900:
        return False
    return towards((CORNER, WALL_Y), (x, y)) > -26 if y < WALL_Y else True


stands = []
for kind, x, y, turn, wide in (('Broken', 18600, 1000, 130, 1.1), ('Lean', 23400, -7500, 78, 1.15), ('Stump', 15600, -1500, 20, 1.0), ('Lean', 29800, 9300, 118, 1.0), ('Broken', 24600, -9900, 40, 1.0)):
    stands.append((x, y))                                                               # the first ones one can make out
    far('Pillars', kind, x, y, turn, (wide, wide, 1))
KINDS = [('Pillar', 40), ('Bundle', 15), ('Broken', 17), ('Lean', 13), ('Stump', 8), ('New', 5)]
STEP = 6000
for i in range(27):
    for k in range(-7, 27):
        x, y = 9800 + STEP * i + r.uniform(-1900, 1900), -3600 + STEP * k + r.uniform(-1900, 1900)
        reach, kind, turn, wide = math.hypot(x - STAGE[0], y - STAGE[1]), r.choices(*zip(*KINDS))[0], 90 * r.randrange(4) + r.choice((0, 0, r.uniform(-7, 7), r.uniform(-30, 30))), r.uniform(0.85, 1.35)
        gone, rare = r.random() < 0.13, r.random()
        if gone or reach > 160000 or not seen(x, y) or (reach > 70000 and rare < 0.35):
            continue
        if y > WALL_Y and reach < 16000 and towards(STAGE, (x, y)) < 62 and (reach < 10500 or rare < 0.5):      # open water in front of the stage
            continue
        if any(beside((x, y), a, b) < 1100 for a, b in zip(LANE, [*LANE[1:], END])) or beside((x, y), *CROSSING) < 1750 or math.dist((x, y), GANTRY) < 4200 or math.dist((x, y), END) < 4200:
            continue
        if any(beside((x, y), a, b) < near and reach < math.dist(a, b) for a, b, near in VIEW) or any(math.dist((x, y), h) < 2300 for h in hole_at) or any(math.dist((x, y), q) < 2100 for q in stands):
            continue
        stands.append((x, y))
        far('Pillars', kind if reach < 90000 else r.choice(('Pillar', 'Pillar', 'Bundle')), x, y, turn, (wide, wide * r.uniform(0.85, 1.15), 1))
far('Pillars', 'Tower', *END, towards(STAGE, END))

# --- 5. The ceiling -----------------------------------------------------------------------------------------------------------------------------------


def covered(x0, x1, y0, y1):
    """0: nothing of this may be there, 2: all of it, 1: only a part of it."""
    near = math.hypot(max(x0 - CX, CX - x1, 0), max(y0 - CY, CY - y1, 0))
    away = max(math.hypot(x - CX, y - CY) for x in (x0, x1) for y in (y0, y1))
    south = y0 < WALL_Y - 1 and x0 < CORNER
    if away < ROUND + 40 or (south and x1 <= CORNER and y1 <= WALL_Y + 1):
        return 0
    return 1 if near < ROUND + 40 or south else 2


def cover(x0, y0, a, hole=False):
    how = covered(x0, x0 + a, y0, y0 + a)
    if how == 1 and a > 760:
        for i in (0, 1):
            for k in (0, 1):
                cover(x0 + i * a / 2, y0 + k * a / 2, a / 2)
    elif how == 2 and a > 2000:
        far('Ceiling', 'Ceiling_Hole' if hole else 'Ceiling', x0 + a / 2, y0 + a / 2, 0, (a / TILE, a / TILE, 1))
    elif how == 2 or (how and math.hypot(x0 + a / 2 - CX, y0 + a / 2 - CY) > ROUND + 40 and not (y0 + a / 2 < WALL_Y and x0 + a / 2 < CORNER)):
        twin('Ceiling/Small', x0, x0 + a, y0, y0 + a, WATER + HIGH + 2 * (round(x0 / a) % 2), WATER + HIGH + 200)


for i in range(13):
    for k in range(-3, 13):
        x, y = FIRST[0] + (i + 0.5) * TILE, FIRST[1] + (k + 0.5) * TILE
        if k < 0 and towards((CORNER, WALL_Y), (x + TILE / 2, y + TILE / 2)) < -30 or math.hypot(x - STAGE[0], y - STAGE[1]) > 168000:
            continue
        cover(x - TILE / 2, y - TILE / 2, TILE, (i, k) in HOLES)
for x, y in hole_at:
    far('Sky', 'Sky', x, y)
for k in range(18):                                                                     # where it meets the lake, over the ends of the small pieces
    a = -81 + 4 * k
    twin_turned('Ceiling/Ring', *at(a, ROUND + 520), WATER + HIGH - 150 - 5 * (k % 2), WATER + HIGH + 90 + 5 * (k % 2), 1060, 2 * (ROUND + 1050) * math.tan(math.radians(2)) + 6, a)

# --- 6. The machines ------------------------------------------------------------------------------------------------------------------------------------

# The gantry sets a pillar out of five pieces, takes it apart again and begins anew. Its reflection is a second one with everything turned around in z
aim = towards(STAGE, GANTRY) + 62                                                       # from the pillar to the mast, so one sees the arm from the side
mast = at(aim, REACH, *GANTRY)
rest = aim + 180 + 150                                                                  # RestYaw of StratumBuilder is 150
far('Gantry', 'Mast', *mast, rest)
far('Gantry', 'Hull', *mast, rest)
twin_turned('Gantry/Foot', *GANTRY, WATER, WATER + 500, 900, 780, aim)
crooked = [r.uniform(-14, 14) for _ in range(5)]
for name, side in (('Basin_Gantry', 1), ('Basin_Gantry_Twin', -1)):
    ending = '' if side > 0 else '_M'
    b = p.spawn(unreal.StratumBuilder, name, f'{p.tag}/Far', *GANTRY, WATER, aim)
    p.put(b, block_mesh=p.mesh('SM_Basin_Far_Drum'), climber_mesh=p.mesh(f'SM_Basin_Far_Climber{ending}'), arm_mesh=p.mesh(f'SM_Basin_Far_Arm{ending}'), lamp_mesh=p.mesh('SM_LightStrip'),
          lamp=unreal.Transform(location=[-520, 60, side * 500], rotation=unreal.Rotator(), scale=[3, 0.45, 2.6]),
          blocks=[unreal.Transform(location=[crooked[i], 0, side * (500 + DRUM * (i + 0.5))], rotation=unreal.Rotator(), scale=[1, 1, 1]) for i in range(5)],
          posts=[unreal.Vector(REACH, 0, 0)], cycle=PACE, placed_at_start=2, clearance=float(side * 210), rest_reach=float(HOLD), machine_scale=1.0)

(x0, y0), (x1, y1) = CROSSING
long = math.dist(*CROSSING)
for name, mesh in (('Basin_Ferry', 'SM_Basin_Far_Ferry'), ('Basin_Ferry_Lamps', 'SM_Basin_Ferry_Lamps')):
    p.drifter(name, mesh, x0, y0, WATER, towards(*CROSSING), travel=(long, 0, 0), speed=FERRY, phase=0.36)

# Paper boats that somebody let go on the lake above. They gather at the stage, and one is still on its way
for i, (x, y, yaw, go) in enumerate(((11560, -5840, 30, 26), (11610, -5905, 100, 18), (11520, -5760, 160, 30), (11640, -5770, 65, 22), (12450, -4900, 220, 900))):
    p.drifter(f'Basin_Boat_{i}', 'SM_Paper_Boat', x, y, WATER - 1.2, yaw, travel=(go, 0, 0), speed=9.0 if go > 100 else 2.4, phase=0.2 * i)

# --- 7. Lamps ------------------------------------------------------------------------------------------------------------------------------------------------


def light_row(label, lamps, interval, warm=True, **more):
    """Like the one of place_cistern.py: exactly at these places. `lamps`: (x, y, z, yaw, roll, scale)"""
    x0, y0, z0 = lamps[0][:3]
    a = p.spawn(unreal.StratumLightRow, label, f'{p.tag}/Light', x0, y0, z0)
    p.put(a, lamp_mesh=p.mesh('SM_LightStrip_Warm' if warm else 'SM_LightStrip'), interval=float(interval), max_lights=0, **more)
    p.put(a, lamps=[unreal.Transform(location=[x - x0, y - y0, z - z0], rotation=unreal.Rotator(yaw=yaw, roll=roll), scale=list(scale)) for x, y, z, yaw, roll, scale in lamps])
    return a


def upright(x, y, high, tall, wide):
    """A lamp and what the water makes of it: a strip that is much longer. SM_LightStrip is 400 long, 12 deep and 24 high."""
    yaw = towards((x, y), STAGE)
    return (x, y, WATER + high, yaw, 90, (wide / 12, tall / 400, wide / 24)), (x, y, WATER - 1.15 * high, yaw, 90, (wide / 14, min(3.4 * tall, 1.7 * high) / 400, wide / 28))


lane = []
for i, (x, y) in enumerate(LANE):
    size = 1 + math.dist((x, y), STAGE) / 21000                                         # or the last ones would be smaller than a pixel
    high = 330 + r.uniform(-25, 40) + 40 * (size - 1)
    twin_turned('Lane/Posts', x + 20, y, WATER, WATER + high + 60 * size, 24, 24, 30 * i)
    twin_turned('Lane/Posts', x + 20, y, WATER, WATER + 45, 70, 70, 30 * i)
    lane.append(upright(x, y, high, 62 * size, 11 * size))
light_row('Row_Basin_Lane', [a for a, _ in lane], 0.75)
light_row('Row_Basin_Lane_Twin', [b for _, b in lane], 0.75, thud=False)
turn = towards(STAGE, END)
windows = []
for x, y, z in WINDOWS:
    q = END[0] + x * math.cos(math.radians(turn)) - y * math.sin(math.radians(turn)), END[1] + x * math.sin(math.radians(turn)) + y * math.cos(math.radians(turn))
    windows.append(upright(*q, z, 260, 90))
light_row('Row_Basin_End', [a for a, _ in windows], 0.45, thud=False)
light_row('Row_Basin_End_Twin', [b for _, b in windows], 0.45, thud=False)
for x, y, high, tall in ((26300, -8800, 1300, 190), (52000, 1500, 2600, 330), (30500, 33000, 900, 300), (88000, 51000, 2100, 620), (21000, 46500, 2900, 360), (97000, 12500, 1500, 620)):      # cold ones, on their own
    for q in upright(x, y, high, tall, tall / 5):
        p.add('Light', 'SM_LightStrip', *q[:3], yaw=q[3], roll=q[4], scale=q[5])
    twin_turned('Lane/Posts', *at(towards(STAGE, (x, y)), tall / 5, x, y), WATER, WATER + high + tall, tall / 5, tall / 5, 0)

p.lamp('Basin_Light_Fall', *fall_at(430, 0), WATER + 820, 55, 3400, color=COLD, strip=0)              # what the white water gives to the pillars and the underside of the lake

# --- 8. Water and mist ------------------------------------------------------------------------------------------------------------------------------------------------------

shown(p.single('Basin_Water', 'SM_Basin_Water', *MIDDLE, WATER), SURFACE)
AIR = (0.0085, 0.0215, 0.0235)
shown(p.haze('Basin_Horizon', *at(25, 118000, *STAGE), WATER, 42000, 110000, 9000, tuple(8.5 * v for v in AIR), yaw=25), BELOW_IT)
for i, (x, y) in enumerate(hole_at):
    k = 1.0 if i else 1.25
    shown(p.haze(f'Basin_Shaft_{i}', x, y, WATER, 3300, 3300, 5600, tuple(k * 3.4 * v for v in AIR), noise=0.25), BELOW_IT)
p.haze('Basin_Spray', *fall_at(140, 120), WATER + 40, 900, 2100, 380, (0.017, 0.023, 0.025), noise=0.6, yaw=FALL_YAW)         # flat and wide, or from above it is an egg

# --- 9. Sound ----------------------------------------------------------------------------------------------------------------------------------------------------------------------

p.sound('Basin_Fall', 'Water_Drain_Loop', *FALL, WATER + 200, 0.95, 7500, 0.62)
p.sound('Basin_Air', 'Cavern_Loop', 13000, 2000, WATER + 900, 0.6, 14000, 0.7)
p.sound('Basin_Gantry', 'Works_Loop', *GANTRY, WATER + 900, 1.0, 36000, 0.6)

RESULT = p.finish()
