"""Outside: the outer wall of stratum 2, between the hall of counterweights and the hall of the wheel, at the edge of the space without end (place_deep.py). Units are cm.
Same coordinates as `wheel` (place_wheel.py). The wall is the plane y = FACE, +Y looks out. Needs build_kit_outside.py.

    x 5010 .. 6700      balcony. One comes out of the hall of the wheel here, door at x 5500
    x 2000 .. 5010      nothing but a rail along the wall, and the cradle on it, with a crank: one winds oneself across
    x -100 .. 2000      landing, door back into the hall of the wheel at x 500, shut until Lever_Outside. A line of lamps along the edge shows it from the lever
    x -1900 .. -100     window into the hall of counterweights, 19 m above its last platform. Somebody lived in it, counted and built along. Sphere_Lookout, Lever_Outside

This place only has what is seen and the machines. It has no zones and no route of its own: those are in place_wheel.py, together with both doors and what goes through the wall.
The hoist down into the hall of counterweights is in place_weights.py. It is loaded with `weights`, `wheel` and `board` (`keep` in strata.py): from below the window is a pale hole high
above everything, and from the window of `board` one sees the landing and its lamps again.
"""
import importlib
import math
import os
import random
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import place_lib
import round_place as rp
importlib.reload(place_lib)
importlib.reload(rp)
from place_lib import ACT, CLIP, COLD, L, WARM

p = place_lib.Place('outside', seed=1900)
r = p.rng
spawn = p.spawn


def without_shadow(kind, *place, **more):
    """The big lamps with shadows down in both halls reach through the wall. What is out here would be drawn once more for each of them."""
    a = spawn(kind, *place, **more)
    if kind is unreal.StratumInstancedMesh:
        a.get_editor_property('instances').set_editor_property('cast_shadow', False)
    return a


p.spawn = without_shadow

# --- Numbers ----------------------------------------------------------------------------------------------------------

FACE, FLOOR = 4200, 1900                    # the wall, and what one walks on
BACK, EDGE = 5500, 500                      # x of the two doors: out of the hall, and back into it
OUT0, OUT1 = 5010, 6700                     # balcony
LAND0, LAND1 = -100, 2000                   # landing
WIN0, WIN1, PILLAR, INNER, HIGH = -1900, -100, -1000, 3800, 640       # window: from, to, the pillar in it, its edge towards the hall, how high
RIM = 4700                                  # outer edge of balcony and landing
CRADLE_X, CRADLE_Y, CRADLE_WAY = 4842, 4562, -2674          # its middle at the balcony, and how far it goes. RAIL and BOARD are those of build_kit_outside.py
RAIL, BOARD = 306, 84
LID = 13900                                 # underside of the cave of the long lift. Up to there the wall goes
SIDE0, SIDE1 = -8000, 7500                  # ends of the part of the wall that is made of panels
COLD_AIR = (0.036, 0.053, 0.070)


def cable(group, a, b, thick=1.0, longest=2000):
    flat, n = math.dist(a[:2], b[:2]), max(1, math.ceil(math.dist(a, b) / longest))
    for i in range(n):
        q = [a[k] + (b[k] - a[k]) * i / n for k in range(3)]
        p.add(group, 'SM_Cable', *q, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.atan2(b[2] - a[2], flat)), scale=(math.dist(a, b) / n / 1000, thick, thick))


def slab(group, x0, x1, y0, y1, z=FLOOR, thick=40):
    """A platform with two beams below its long edges."""
    p.block(group, x0, x1, y0, y1, z - thick, z)
    for y in (y0 + 24, y1 - 52):
        p.block(group, x0 + 7, x1 - 7, y, y + 38, z - thick - 36, z - thick + 1, collide=False)


# --- 1. The wall --------------------------------------------------------------------------------------------------------

def panel(x, z, wide, tall, deep=1.0, y=FACE):
    p.add('Wall/Panels', 'SM_Wall_Works_B' if r.random() < 0.35 else 'SM_Wall_Works_A', x, y, z, yaw=90, scale=(deep, wide / 1000, tall / 1000), collide=z == FLOOR)


for k in range(-3, 8):                      # large ones above and below, every row a little further in or out
    z = -4100 + 2000 * k + (1000 if k > 2 else -1000)
    shift = (0, 40, -30, 0, 0, 30, -40, 20)[k % 8]
    for i in range(8):
        x = SIDE0 + 1000 + 2000 * i
        if x < SIDE1 and z + 2000 < LID + 900:
            panel(min(x, SIDE1 - 1000), z, 2000, 2000, 1.6, FACE + shift)
for z in (900, FLOOR):                      # beside the way small ones
    for i in range(16):
        x = SIDE0 + 500 + 1000 * i
        if x > SIDE1 or z == FLOOR and (x - 500 < WIN1 and x + 500 > WIN0 or abs(x - EDGE) < 10 or abs(x - BACK) < 10):
            continue
        panel(x, z, 1000, 1000 if z == FLOOR else 994)
for x in (EDGE, BACK):                      # with a door
    p.block('Wall/Door', x - 500, x - 120, FACE - 100, FACE, FLOOR - 1, FLOOR + 1000)
    p.block('Wall/Door', x + 120, x + 500, FACE - 100, FACE, FLOOR - 1, FLOOR + 1000)
    p.block('Wall/Door', x - 121, x + 121, FACE - 99.5, FACE - 0.5, FLOOR + 262, FLOOR + 999)
    for s in (-1, 1):                       # frame, and a rib on both sides
        p.block('Wall/Frames', *sorted((x + s * 120, x + s * 156)), FACE - 2, FACE + 34, FLOOR, FLOOR + 262)
        p.add('Wall/Ribs', 'SM_Works_Rib', x + s * 330, FACE, FLOOR + 1, yaw=90, scale=(0.36, 0.9, 1.0), collide=True)
    p.block('Wall/Frames', x - 170, x + 170, FACE - 2, FACE + 42, FLOOR + 262, FLOOR + 300)
for x in (WIN1 + 50, -1950):                # what is left of the panels beside the window
    p.block('Wall/Window', x - 50, x + 50, INNER, FACE, FLOOR - 40, FLOOR + 1000)
p.block('Wall/Window', WIN0, WIN1, INNER + 1, FACE, FLOOR + HIGH, FLOOR + 1000)
for x in range(SIDE0 + 1000, SIDE1, 2000):  # long ribs from below up to the overhang, none in front of the window and the way
    for z0, z1 in ((-11100, 900), (3100, LID)):
        n = round((z1 - z0) / 2000)
        for i in range(n):
            p.add('Wall/Ribs', 'SM_Works_Rib', x, FACE - 10, z0 + (z1 - z0) * i / n, yaw=90, scale=(1.5 if i % 2 else 1.2, 1.6, (z1 - z0) / n / 1000))
# It is no even wall: boxes, galleries and masses that grew on it
for name, x, z, sx, sy, sz in (('A', 5800, 3600, 0.34, 0.42, 0.62), ('B', 1300, 4300, 0.24, 0.62, 0.40), ('A', -4900, 3300, 0.42, 0.62, 0.92), ('B', -1500, 7900, 0.4, 0.9, 0.55),
                               ('A', 4100, 8300, 0.38, 0.8, 0.8), ('B', 6200, -2900, 0.3, 0.6, 0.7), ('A', 2600, -4600, 0.36, 0.9, 0.9), ('B', -1700, -2500, 0.26, 0.7, 0.55),
                               ('A', -5600, -3900, 0.4, 0.8, 0.8)):
    p.add('Wall/Masses', f'SM_Mega_{name}', x, FACE - 30, z, yaw=90, scale=(sx, sy, sz))
for name, x, z, sx, sy, sz in (('A', 3000, 3000, 0.7, 0.62, 0.46), ('C', -2700, 1500, 0.9, 0.36, 0.5), ('D', 7000, 600, 0.9, 0.3, 0.4), ('B', 1000, -2800, 1.0, 0.8, 0.8), ('A', -5000, -700, 1.0, 0.7, 0.8),
                               ('C', 4900, -3600, 1.2, 0.8, 0.8)):
    p.add('Wall/Masses', f'SM_Layer_{name}', x, FACE - 5, z, yaw=90, scale=(sx, sy, sz))
for x, z0, z1, size in ((7180, -5000, LID, 1.1), (7330, -5000, LID, 0.6), (2840, 2960, LID, 0.9), (2660, 2960, 9000, 0.5), (-2350, -5000, LID, 1.2), (-2560, -5000, LID, 0.7), (3900, -5000, 700, 1.0), (4080, -5000, 700, 0.6)):
    n = round((z1 - z0) / 1500)
    for i in range(n):
        p.add('Wall/Pipes', 'SM_Pipe', x, FACE + 40 + 45 * size, z0 + (z1 - z0) * i / n, yaw=0, scale=(size, size, (z1 - z0) / n / 1000))
    for z in (z0 - 130, z1 - 12) if z1 < LID else (z0 - 130,):      # it comes out of a box on the wall, and goes into another one
        p.block('Wall/Pipes', x - 85 * size, x + 85 * size, FACE - 5, FACE + 48 + 120 * size, z, z + 142, collide=False)
    for z in range(int(z0) + 300, int(z1), 1100):
        p.block('Wall/Pipes', x - 60 * size, x + 60 * size, FACE - 5, FACE + 40 + 100 * size, z - 14, z + 14, collide=False)
for i, x in enumerate((-6900, -3600, 700, 3500, 5900)):         # hangs from the overhang in front of the wall
    p.add('Wall/Hanging', f'SM_Hanging_{"ABC"[i % 3]}', x, 5000 + 130 * (i % 2), LID + 20, yaw=90 * i + 7, scale=(0.5, 0.5, (0.42, 0.7, 0.5, 0.62, 0.36)[i]))
p.add('Far/Lid', 'SM_Deep_Far_Ceiling_A', -5500, 2900, LID - 640, yaw=2, scale=(0.18, 0.045, 0.014))      # the plain underside of the cave gets a relief. Its top stays inside the floor of the cave

# Beside the panels the wall goes on, up to where the mist swallows it. A layer of `deep`, put upright: its ragged side looks out
UPRIGHT = dict(roll=-90.0)
for name, x, y, z, yaw, s, deep in (('A', -26500, 3500, -4700, 0, 0.32, 0.055), ('B', -36300, 3000, 32000, 180, 0.32, 0.07), ('B', -61000, 3500, 4000, 0, 0.6, 0.10),     # to the left, towards the start
                                    ('B', 1500, 2600, -34600, 180, 0.40, 0.06),                                                                                  # far below
                                    ('A', 41500, 3300, 6000, 0, 0.30, 0.07), ('B', 74000, 3000, 9000, 180, 0.6, 0.10)):                                          # to the right, behind the load
    p.add('Far/Wall', f'SM_Deep_Far_Ceiling_{name}', x, y, z, yaw=yaw, scale=(s, s, deep), **(UPRIGHT if yaw == 0 else dict(roll=90.0)))
# The slot in which the load of `board` hangs: corner on this side, and its far side, 165 m from the balcony
for i in range(5):
    p.add('Far/Slot', 'SM_Mega_A' if i % 2 else 'SM_Mega_B', 24000, 1500, -12000 + 5000 * i, yaw=180, scale=(0.5, 0.8, 1.0))
    p.add('Far/Slot', 'SM_Mega_B' if i % 2 else 'SM_Mega_A', SIDE1 - 110, 2300, LID - 25000 + 5000 * i, yaw=0, scale=(0.05, 0.72, 1.0))

# --- 2. Balcony and landing ------------------------------------------------------------------------------------------------

slab('Way/Balcony', OUT0, OUT1, FACE - 100, RIM)
slab('Way/Landing', LAND0, LAND1, FACE - 100, RIM)
slab('Way/Window', WIN0 - 60, WIN1 + 1, INNER, RIM - 60)
for x in (5200, 5900, 6500, LAND0 + 60, 760, 1300, 1860, -500, -1000, -1500):
    p.add('Way/Brackets', 'SM_Works_Bracket', x, FACE, FLOOR - 75, yaw=90, scale=(1.18, 1.2, 1.15))
for a in ((5420, RIM - 9, 5880, RIM - 9), (6260, RIM - 9, OUT1 - 9, RIM - 9), (OUT1 - 9, RIM - 9, OUT1 - 9, FACE + 40),            # between them, and beside the cradle, the edge is open
          (LAND0 + 40, RIM - 9, 830, RIM - 9), (1290, RIM - 9, 1700, RIM - 9),
          (WIN0 - 51, RIM - 69, WIN0 - 51, FACE + 20), (WIN0 - 51, RIM - 69, -1420, RIM - 69), (-620, RIM - 69, WIN1 - 60, RIM - 69),
          (WIN0, INNER + 9, -1560, INNER + 9), (-1240, INNER + 9, PILLAR - 32, INNER + 9), (PILLAR + 32, INNER + 9, -776, INNER + 9), (-414, INNER + 9, WIN1, INNER + 9)):
    p.rail('Way/Rail', *a, FLOOR)


def bent(x, y, side, points, wide, thick):
    """A bar that somebody pulled out of line: it goes on from a post at (x, y) through `points` (along the edge, out over it, height of its middle). Solid, a hand holds on to it."""
    points = [(x + side * a, y + b, FLOOR + z) for a, b, z in points]
    for a, b in zip(points, points[1:]):
        long, flat = math.dist(a, b), math.dist(a[:2], b[:2])
        p.add('Way/Bent', 'SM_Block', *((a[k] + b[k]) / 2 for k in range(3)), yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])),
              pitch=math.degrees(math.atan2(b[2] - a[2], flat)), scale=((long + 0.4 * thick) / 100, wide / 100, thick / 100), collide=True)


# What is left of the rail in between hangs on the last posts, bent out over the edge. The gaps stay open. Same bars as in place_lib.py, form 'heavy'
for x, y, side, k in ((5880, RIM - 9, 1, 1.0), (6260, RIM - 9, -1, 0.55), (830, RIM - 9, 1, 1.2), (1290, RIM - 9, -1, 0.5), (-1420, RIM - 69, 1, 0.9), (-620, RIM - 69, -1, 0.65)):
    bent(x, y, side, [(-2, 0, 106.5), (26 * k, 1, 106), (52 * k, 17 * k, 93), (68 * k, 45 * k, 58), (72 * k, 62 * k, 22)], 8, 7)
    bent(x, y, side, [(-2, 0, 61), (24 * k, 4, 59), (40 * k, 26 * k, 42)], 4, 10)
    bent(x, y, side, [(-2, 0, 8.6), (15 * k, 3, 8.8), (30 * k, 17 * k, 7)], 1.6, 15)
for x, turn in ((6085, 1), (1065, -1)):     # and one post is left in each of the two wide gaps, with its foot on the floor
    p.block('Way/Bent', x - 11, x + 11, RIM - 20, RIM - 1, FLOOR - 1, FLOOR + 2.4, collide=False)
    for dx in (-8, 8):
        for y in (RIM - 17, RIM - 4):
            p.block('Way/Bent', x + dx - 1.6, x + dx + 1.6, y - 1.6, y + 1.6, FLOOR + 2, FLOOR + 4.4, collide=False)
    bent(x, RIM - 9, turn, [(0, 0, 0), (2, 2, 25), (10, 21, 50), (24, 52, 63)], 7, 6)
for x0, x1 in ((OUT0, 5400), (1720, LAND1)):                                                                  # where one steps over
    p.add('Light', 'SM_LightStrip_Warm', (x0 + x1) / 2, RIM + 2, FLOOR - 16, yaw=90, scale=(0.4, (x1 - x0) / 400, 0.2))
for x in (OUT0 - 2, LAND1 + 2):
    p.add('Light', 'SM_LightStrip_Warm', x, CRADLE_Y - 20, FLOOR - 16, yaw=0 if x > 3500 else 180, scale=(0.4, 0.42, 0.2))
p.block('Wall/Window', PILLAR - 30, PILLAR + 30, INNER + 60, FACE - 140, FLOOR, FLOOR + HIGH + 2)        # the pillar in the window
for y in (INNER + 60, FACE - 140):
    p.block('Wall/Window', PILLAR - 44, PILLAR + 44, y - 14, y + 14, FLOOR + 1, FLOOR + HIGH + 1, collide=False)

# --- 3. The cradle ----------------------------------------------------------------------------------------------------------

p.block('Cradle/Rail', LAND1 - 90, OUT0 + 90, CRADLE_Y - 12, CRADLE_Y + 12, FLOOR + RAIL - 1, FLOOR + RAIL + 6, collide=False)
p.block('Cradle/Rail', LAND1 - 89, OUT0 + 89, CRADLE_Y - 3, CRADLE_Y + 3, FLOOR + RAIL + 5, FLOOR + RAIL + 49, collide=False)
for x in (LAND1 - 91, OUT0 + 91):           # stops at its ends
    p.block('Cradle/Rail', x - 3, x + 3, CRADLE_Y - 17, CRADLE_Y + 17, FLOOR + RAIL - 5, FLOOR + RAIL + 58, collide=False)
p.block('Cradle/Rail', LAND1 - 90, OUT0 + 90, CRADLE_Y - 14, CRADLE_Y + 14, FLOOR + RAIL + 48, FLOOR + RAIL + 56, collide=False)
for x in (LAND1 - 60, 2620, 3230, 3840, 4450, OUT0 + 60):
    p.add('Cradle/Brackets', 'SM_Works_Bracket', x, FACE, FLOOR + RAIL + 57, yaw=90, roll=180, scale=(0.94, 1, 0.8))          # upside down: its strut must not be in the way
    # The rail hangs on a plate under the arm: bolts beside its upper flange, and stays that hold the lower one
    p.block('Cradle/Joints', x - 27, x + 27, CRADLE_Y - 24, CRADLE_Y + 21, FLOOR + RAIL + 55.4, FLOOR + RAIL + 61, collide=False)
    for dx in (-22, 22):
        for y in (CRADLE_Y - 18.5, CRADLE_Y + 17.5):
            p.block('Cradle/Joints', x + dx - 2.4, x + dx + 2.4, y - 2.4, y + 2.4, FLOOR + RAIL + 51, FLOOR + RAIL + 64, collide=False)
    for dx in (-13, 13):
        p.block('Cradle/Joints', x + dx - 1.2, x + dx + 1.2, CRADLE_Y - 8.5, CRADLE_Y + 8.5, FLOOR + RAIL + 5.5, FLOOR + RAIL + 48.5, collide=False)
cradle = p.mover('Outside_Cradle', 'SM_Outside_Cradle', CRADLE_X, CRADLE_Y, FLOOR, (CRADLE_WAY, 0, 0), 175, sounds='weight', acceleration=70.0, loop_volume=0.5, sound_radius=2500.0,
                 powered=False, finish_first=True)         # a crank needs no power, the two buttons do
for name, x, side in (('Out', OUT0 + 10, 1), ('Back', LAND1 - 10, -1)):       # posts at both edges. Their buttons are dead until somebody has wound the cradle across
    p.block('Cradle/Posts', *sorted((x, x + side * 26)), CRADLE_Y + 104, RIM - 2, FLOOR, FLOOR + 160)
    p.button(f'Button_Cradle_{name}', x + side * 13, CRADLE_Y + 104, FLOOR + 125, -90, [(L('Outside_Cradle'), ACT.TOGGLE, 0)])
p.attach(p.crank('Crank_Outside', CRADLE_X, CRADLE_Y + BOARD, FLOOR + 110, -90, driven=L('Outside_Cradle'), turns=8, rows=[
    (L('Outside_Cradle'), ACT.POWER_ON, 0), (L('Outside_Latch'), ACT.MOVE_TO_END, 0.1)]), cradle)
p.attach(p.single('Outside_Cradle_Glow', 'SM_LightStrip_Warm', CRADLE_X - 118, CRADLE_Y - 12, FLOOR + 227, scale=(0.7, 0.2, 0.5)), cradle)
p.attach(p.lamp('Outside_Cradle_Lamp', CRADLE_X - 100, CRADLE_Y - 20, FLOOR + 206, 8, 900, strip=0), cradle)
p.mover('Outside_Latch', 'SM_Block', LAND1 - 40, CRADLE_Y - 40, FLOOR + RAIL + 26, (0, 0, -30), 160, sounds='door', scale=(0.1, 0.1, 0.4))      # drops behind the wheels when it arrives
x, y, z = LAND1 - 40, CRADLE_Y - 40, FLOOR + RAIL           # it runs in a guide that hangs on the rail
for dx in (-8, 8):
    p.block('Cradle/Joints', x + dx - 1.6, x + dx + 1.6, y - 8, CRADLE_Y - 13, z + 16, z + 57, collide=False)
p.block('Cradle/Joints', x - 9.6, x + 9.6, y - 10, y - 6.5, z + 12, z + 57, collide=False)
p.block('Cradle/Joints', x - 13, x + 13, y - 13, CRADLE_Y - 8, z + 56.5, z + 60, collide=False)
# Whoever falls off on the way finds it at the balcony again: the fall itself calls it back
p.trigger('Trigger_Cradle_Back', LAND1 + 20, OUT0 - 20, FACE - 100, 12000, -5800, FLOOR - 420, [
    (L('Outside_Cradle'), ACT.POWER_ON, 0), (L('Outside_Cradle'), ACT.MOVE_TO_START, 0.05)], once=False)

# --- 4. Heavy weights that go up and down in front of the wall. Two belong to the hall of counterweights and never stop, two are driven by the wheel --------------------------------------------

for i, (x, y, low, high, phase, speed) in enumerate(((-420, 5620, -5200, 11200, 0.36, 128), (-2050, 5760, -5200, 11200, 1.05, 119), (2850, 6050, -5200, 11200, 0.20, 124), (4400, 6180, -5200, 11200, 1.42, 116))):
    a = p.drifter(f'Outside_Weight_{i}', 'SM_Works_Weight', x, y, low, yaw=90, travel=(0, 0, high - low), speed=speed, phase=phase, scale=(1.35, 1.0, 1.5))
    if a in p.scenery:                      # Crank_Wheel starts the last two
        p.scenery.remove(a)
    p.put(a, powered=i < 2, start_time=9.0, start_sound='Structure_Groan_2' if i == 1 else 'None')
    for s in (-1, 1):                       # its ropes, from somewhere below into the overhang
        cable('Loads/Ropes', (x + s * 330, y, -14000), (x + s * 330, y, LID + 40), 2.4, 6000)
    p.block('Loads/Heads', x - 420, x + 420, FACE - 40, y + 90, LID - 190, LID + 10, collide=False)
    p.block('Loads/Heads', x - 250, x + 250, y - 160, y + 160, LID - 330, LID - 188, collide=False)

# --- 5. Another wall grows in front of this one ---------------------------------------------------------------------------------------

LX, LY, WIDE, DEEP, TALL, COLUMNS = -9600, 8600, 1000, 1500, 750, 10         # its middle, and the size of one block
own = random.Random(77)


def brick(i, k):
    """Block `k` of column `i`: place from the middle of the wall at height 0, and scale. SM_Deep_Far_Brick is 80 x 80 x 50 m."""
    return (WIDE * (i - (COLUMNS - 1) / 2) + own.uniform(-14, 14), own.uniform(-60, 60), TALL * k, WIDE * own.uniform(0.93, 0.985) / 8000, DEEP * own.uniform(0.86, 1.06) / 8000, TALL * 0.985 / 5000)


START = [3, 3, 2, 2, 1, 1, 0, 0, -1, -2]                    # what is there at the beginning, lowest beside the window
for i in range(COLUMNS):
    for k in range(-18, START[i] - 1):
        x, y, z, sx, sy, sz = brick(i, k)
        p.add('Far/Leaf', 'SM_Deep_Far_Brick', LX + x, LY + y, z, scale=(sx, sy, sz))
order = []                                                  # the highest of the lowest steps comes next, so that it always looks like stairs
top = [v - 1 for v in START]
while len(order) < 110:
    i = min(range(COLUMNS), key=lambda c: top[c] + 0.35 * c + own.uniform(0, 1.2))
    order.append(brick(i, top[i]))
    top[i] += 1
POSTS = [(-3300, 2300), (1500, 2300), (6100, 300)]
DEPOT = -5200
b = p.spawn(unreal.StratumBuilder, 'Outside_Leaf', f'{p.tag}/Far', LX, LY, 0)
p.put(b, block_mesh=p.mesh('SM_Deep_Far_Brick'), climber_mesh=p.mesh('SM_Deep_Far_Climber'), arm_mesh=p.mesh('SM_Deep_Far_Arm'), lamp_mesh=p.mesh('SM_LightStrip'),
      lamp=unreal.Transform(location=[-6700, 300, 12700], rotation=unreal.Rotator(), scale=[14, 5, 26]),
      blocks=[unreal.Transform(location=list(q[:3]), rotation=unreal.Rotator(), scale=list(q[3:])) for q in order], posts=[unreal.Vector(x, y, DEPOT) for x, y in POSTS],
      cycle=66.0, placed_at_start=14, clearance=900.0, rest_reach=1900.0, machine_scale=0.075)
for x, y in POSTS:
    p.add('Far/Leaf', 'SM_Deep_Far_Block', LX + x, LY + y, 500, scale=(1.5, 1.5, 260))
    for k in range(3):                                      # where the blocks come from
        p.add('Far/Leaf', 'SM_Deep_Far_Brick', LX + x + own.uniform(-1500, 1500), LY + y + own.uniform(-900, 900), DEPOT - 1500 - 400 * k, yaw=own.uniform(-8, 8), scale=(0.4, 0.3, 0.2))
for x, k0 in ((-4200, 12), (-900, 9), (2600, 6)):           # frames that stand ahead of the blocks
    p.add('Far/Leaf', 'SM_Deep_Far_Frame', LX + x, LY, TALL * (k0 - 14), scale=(0.055, 0.075, 0.36))

# --- 6. Somebody lived here --------------------------------------------------------------------------------------------------------------
# From the chair one looks over a small tower of blocks at the one that grows out there. It has the same steps, and it is behind: nobody goes on with it

TX, TY = PILLAR + 40, 4490
p.block('Camp/Table', TX - 58, TX + 58, TY - 44, TY + 44, FLOOR + 38, FLOOR + 44)
for sx in (-1, 1):
    for sy in (-1, 1):
        p.block('Camp/Table', TX + sx * 50 - 4, TX + sx * 50 + 4, TY + sy * 36 - 4, TY + sy * 36 + 4, FLOOR, FLOOR + 38, collide=False)
model, base = random.Random(5), FLOOR + 44
STEP = 10.5                                                 # 1:480
for k in range(6):
    up, wide, deep = base + STEP * k, model.uniform(7.5, 13), model.uniform(7.5, 12)
    for cx, cy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (0, 0)):
        if model.random() < 0.88 and (k < 5 or cx < 0):
            s = model.uniform(2.4, 4.6)
            p.turned('Camp/Model', TX + cx * wide, TY + cy * deep, up + STEP - 1.6, s, model.uniform(2.6, 3.4), STEP - 1.6, model.uniform(-4, 4), collide=False)
    if k < 5:
        p.turned('Camp/Model', TX + model.uniform(-4, 4), TY + model.uniform(-3, 3), up + STEP, model.uniform(22, 36), model.uniform(18, 28), 1.6, model.uniform(-5, 5), collide=False)
for i in range(46):                                         # blocks that were cut and never used, in rows
    p.turned('Camp/Model', TX - 48 + 7.2 * (i // 8) + model.uniform(-0.8, 0.8), TY - 36 + 8.2 * (i % 8) if i // 8 < 2 else TY - 38 + 5.4 * (i % 8) - (0 if i % 8 < 3 else 0),
             base + 3.2 if i // 8 < 2 else FLOOR + 3.2, 4.4, 3.2, 3.2, model.uniform(-9, 9), collide=False)
p.rows('Camp', rp.thing('SM_Chair_Wood', TX - 6, 4290, FLOOR, 90))
p.rows('Camp', rp.thing('SM_Blankets', -1134, 3930, FLOOR, 90))
p.rows('Camp', rp.thing('SM_Books', -1196, 4052, FLOOR, 40))
p.rows('Camp', rp.thing('SM_Candle', TX + 52, TY - 36, base, 20))
p.rows('Camp', rp.thing('SM_Crate_Wood', -1072, 4070, FLOOR, 8))
p.rows('Camp', rp.thing('SM_Coat', PILLAR - 31, 4000, FLOOR + 178, 180))
p.rows('Camp', rp.thing('SM_Stones', -800, 4560, FLOOR, 60))
p.thing_to_take('Loose_Outside_Kettle', 'SM_Loose_Kettle', -1140, 4100, FLOOR, 40)
p.thing_to_take('Loose_Outside_Mug', 'SM_Loose_Mug', -1172, 4128, FLOOR, 200)
p.thing_to_take('Loose_Outside_Hammer', 'SM_Loose_Hammer', TX - 104, 4425, FLOOR, 130)

p.sphere('Sphere_Lookout', WIN1, 4010, FLOOR, 180, view=180, later=[(L('Lever_Outside'), 45)])
p.lever('Lever_Outside', WIN0, 4000, FLOOR + 125, 0, [
    (L('Row_Outside'), ACT.POWER_ON, 0.1), (L('Row_Outside_Door'), ACT.POWER_ON, 2.5), (L('Door_Outside'), ACT.MOVE_TO_END, 2.7),
    (L('Outside_Door_Weight'), ACT.MOVE_TO_END, 2.7)])         # the hoist waits for Lever_Wheel_Gate, or one takes it for the way on
for z in (FLOOR + 60, FLOOR + 74):          # its line along the edge of the floor to the door
    cable('Camp/Line', (WIN0 + 6, 4000, z), (WIN0 + 6, FACE + 12, z), 0.6)
    cable('Camp/Line', (WIN0 + 6, FACE + 12, z), (WIN0 + 6, FACE + 12, z + 212), 0.6)

# From the lever one does not see Door_Outside: it lies in the wall, around the corner of the window. In the first playthrough it was missed, and the lift was taken for the way on.
# So the line of the lever goes along the outer edge, where one sees all of it from in here: lamps on posts, and the last one hangs on an arm that reaches out over the door


def sagging(a, b, sag, parts=6):
    at = [tuple(a[k] + (b[k] - a[k]) * i / parts - (4 * sag * i / parts * (1 - i / parts) if k == 2 else 0) for k in range(3)) for i in range(parts + 1)]
    for i in range(parts):
        cable('Camp/Line', at[i], at[i + 1], 0.8)


TIP = EDGE, 4545, FLOOR + 398               # end of the arm over the door
line, row = [(WIN0 + 6, FACE + 12, FLOOR + 279)], [(WIN0, 4000, FLOOR + 300, 0)]
for x, y, yaw in ((-1432, RIM - 53, -122), (-608, RIM - 53, -153), (-22, RIM + 7, -160), (238, RIM + 7, -162)):         # they stand outside on the edge and look at the lever
    p.block('Camp/Posts', x - 4, x + 4, y - 4, y + 4, FLOOR - 66, FLOOR + 276, collide=True)
    for z in (-30, -12):
        p.block('Camp/Posts', x - 9, x + 9, y - 8, y + 5.5, FLOOR + z - 3, FLOOR + z + 3, collide=False)
    a = math.radians(yaw)
    row.append((x + 5.6 * math.cos(a), y + 5.6 * math.sin(a), FLOOR + 252, yaw))
    line.append((x, y, FLOOR + 275))
row.insert(3, (WIN1, 4115, FLOOR + 270, 180))                       # on the end of the window that hides the door
for a, b in zip(line, line[1:] + [TIP]):
    for aside in (0, 5):
        sagging((a[0], a[1], a[2] - aside), (b[0], b[1], b[2] - aside), 0.035 * math.dist(a, b) + aside)
p.block('Wall/Door', EDGE - 6, EDGE + 6, FACE - 5, TIP[1], FLOOR + 392, FLOOR + 406, collide=False)                 # the arm, its stay, and the lamp under it with a face to both sides
p.turned('Wall/Door', EDGE, (FACE + TIP[1]) / 2 - 10, FLOOR + 478, math.hypot(TIP[1] - FACE - 20, 150), 6, 6, 90, -math.degrees(math.atan2(150, TIP[1] - FACE - 20)), collide=False)
p.block('Wall/Door', EDGE - 22, EDGE + 22, FACE - 5, FACE + 8, FLOOR + 380, FLOOR + 572, collide=False)
p.block('Wall/Door', EDGE - 7, EDGE + 7, 4335, 4541, FLOOR + 352, FLOOR + 393, collide=False)
# What pulls the door up: a weight beside it, in front of the wall, so that something heavy moves out there when the lever is pulled
WX, WY = EDGE - 252, 4305
for z0, z1 in ((280, 298), (704, 724)):
    p.block('Wall/Door', WX - 46, WX + 46, FACE - 5, WY + 26, FLOOR + z0, FLOOR + z1, collide=False)
for dx in (-34, 34):                        # its two guides
    p.block('Wall/Door', WX + dx - 2.5, WX + dx + 2.5, WY - 2.5, WY + 2.5, FLOOR + 297, FLOOR + 705, collide=False)
cable('Wall/Door', (WX, WY, FLOOR + 728), (EDGE - 70, FACE + 20, FLOOR + 728), 1.2)
cable('Wall/Door', (EDGE - 70, FACE + 20, FLOOR + 728), (EDGE - 70, FACE + 20, FLOOR + 298), 1.2)
p.block('Wall/Door', EDGE - 84, EDGE - 56, FACE - 5, FACE + 32, FLOOR + 716, FLOOR + 740, collide=False)
p.mover('Outside_Door_Weight', 'SM_Block', WX, WY, FLOOR + 628, (0, 0, -258), 60, sounds='weight', scale=(0.62, 0.4, 1.36), acceleration=60.0, loop_volume=0.7, sound_radius=4500.0)

# --- Light ---------------------------------------------------------------------------------------------------------------------------------

p.light_row('Row_Outside', row, fix=None, length=110, high=0.7, interval=0.38, thud=True, max_lights=2, light_intensity=18, light_radius=1100.0)            # real light has the second and the fifth
# Over the door to both sides, then right behind it: this light falls out over the ledge as soon as the door is open
p.light_row('Row_Outside_Door', [(EDGE - 7, 4438, FLOOR + 372, 180), (EDGE + 7, 4438, FLOOR + 372, 0), (EDGE + 120, 4032, FLOOR + 196, 180), (EDGE - 120, 4032, FLOOR + 196, 0)], fix=None, length=120, high=0.9,
            interval=0.3, thud=True, max_lights=2, light_intensity=34, light_radius=1500.0)
p.wall_lamp('Door', EDGE, FACE + 60, FLOOR + 332, 90, 3, 460, 60, color=COLD, high=0.5)        # a small one that is always on, so that one notices a shut door here on the way to the window
p.post_lamp('Balcony', 6420, 4300, FLOOR, 90, 15, 1500, 240)
p.post_lamp('Landing', 1130, 4290, FLOOR, 90, 14, 1500, 240)
p.wall_lamp('Window', PILLAR - 30, 3920, FLOOR + 230, 180, 9, 1000, 90)
p.wall_lamp('Rail', 3530, FACE, FLOOR + 470, 90, 7, 1200, 110)
for x, z in ((6900, 5200), (3300, 7100), (-3300, 6000), (-6400, 3900), (6500, -900), (1900, -1500), (-3900, -1300), (900, 11200)):       # small cold ones show how large the wall is
    p.wall_lamp('', x, FACE + 200, z, 90, color=COLD, light=False, length=130, high=0.7)
p.haze('Outside_Window', 300, 10500, 9800, 7500, 2600, 4600, COLD_AIR, noise=0.3)              # what one sees through the window from down in the hall
p.haze('Outside_Opening', PILLAR, 3985, FLOOR + 325, 860, 280, 295, (0.013, 0.019, 0.025), noise=0.6, size=4.0)       # from the balcony one sees its end, so it is weak. It ends below the ceiling and before the walls, or they cut a hard edge into it
p.haze('Outside_Canyon', -9500, 6100, -1500, 5200, 1500, 2600, (0.035, 0.052, 0.070), noise=0.35)      # between both walls

# --- Sound ---------------------------------------------------------------------------------------------------------------------------------

p.sound('Outside_Wind', 'Wind_Open_Loop', 2600, 6500, FLOOR + 300, 0.75, 9000, 0.75)
p.sound('Outside_Deep', 'Cavern_Loop', -3000, 9000, FLOOR, 0.5, 14000, 0.6)
p.sound('Outside_Pound', 'Pound_Loop', -5200, 8300, 1000, 0.7, 9000, 0.7)                       # what builds the other wall
p.reflection('Outside_Window', -1000, 4100, FLOOR + 260, 1300)
p.reflection('Outside_Balcony', 5700, 4900, FLOOR + 300, 1800)

p.bench('447_Outside', 5560, 4430, FLOOR + 165, 90, 4)
p.bench('448_OutsideLeft', 5300, 4480, FLOOR + 165, 158, 2)
p.bench('449_OutsideLoad', 5300, 4480, FLOOR + 165, 20, 4)
p.bench('468_OutsideWindow', -960, 4240, FLOOR + 130, 92, -4)
RESULT = p.finish()
