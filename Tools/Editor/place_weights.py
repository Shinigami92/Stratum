"""Stratum 2, the hall of counterweights: a trough 127 m high with one leaning wall, lit by one cold lamp far above. All of it is bare grey
steel, only what moves is red. In the middle hangs the thing that has been pounding since the
long lift: a load of 8 m that came loose in its frame. Three times it is pulled up a little, then it falls on the sole of the frame. Four counterweights are the way
up to the lever that holds it. Then it is quiet, and the frame is a lift again. Units are cm, own coordinates.

  0       entrance and first ledge, x 1600 to 3240, the lift comes down to a pier here
  -1000   down the stairs along the west wall, a bridge to weight 1                                    -200  ledge on the leaning wall, weight 2 slides up along it
  600     bridge right beside the load that strikes, into the rope gallery inside the west wall        1100  out of it again above the pit, weights 3 and 4
  2700    landing, stairs     3200  platform with the lever, the slot towards the wheel, the exit (2000, -6800) and the top of the lift
  5100    window in the east wall, y -6700 to -4900. One comes there from the next hall, along the outer wall (place_outside.py). Weights_Hoist then leads down to 3200

The beat: everything here runs on 8.4 s, one stroke. A weight always leaves with the bang, so what one hears says when to jump. A weight takes two strokes there and back.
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
import round_place as rp
import rope_lib
import works_look
importlib.reload(place_lib)
importlib.reload(rp)
importlib.reload(rope_lib)
importlib.reload(works_look)
from place_lib import ACT, CLIP, COLD, L

p = place_lib.Place('weights')
r = p.rng

# --- Numbers --------------------------------------------------------------------------------------------------------

BEAT = 8.4                                  # s from one strike to the next
PAUSE = 3.5                                 # s a weight waits at each end. The window to step on it is about 1.4 s longer, the longest wait 11.9 s, between weights 3 and 4 12.3 s
RAMP = 1.6                                  # s until it is at full speed
RISE = 800                                  # each of the four weights lifts the player by this much
LIFT, TILT = 450, 300                       # stroke of the load: TILT comes from one mover, the rest from a second one inside it, see below

WEST, NORTH, SOUTH, EAST = 1600, 500, -6700, 5800
BOTTOM, TOP = -6900, 5800
SLOPE = math.radians(25)                    # of the leaning wall, from upright
SIN, COS, TAN = math.sin(SLOPE), math.cos(SLOPE), math.tan(SLOPE)
KNEE, FOOT = 2000 - (6000 - EAST) / TAN, -2500          # heights between which it leans

LOW, DAM, BRIDGE, PIT, LAND, HIGH = -1000, -200, 600, 1100, 2700, 3200                  # floors
SILL, OUTER = 5100, 6700                    # floor of the window high in the east wall, and the opening above it. It belongs to `outside`, one gets there from the next hall
CX, CY = 3000, -3700                        # the frame with the load
SOLE = HIGH - 2400                          # height of the strike
# middle of the deck at its lower stop, and where it goes
W1 = (3960, -2400, LOW), (0, 0, RISE)
W2 = (4612, -3380, DAM), (RISE * TAN, 0, RISE)
W3 = (2360, -5360, PIT), (0, 0, RISE)
W4 = (3120, -5360, PIT + RISE), (0, 0, RISE)


def dam(z):
    """x of the leaning wall at this height."""
    return EAST if z >= KNEE else 6000 - (2000 - max(z, FOOT)) * TAN


def slope(z, out):
    """x and z of a point `out` in front of the leaning wall."""
    return dam(z) - out * COS, z + out * SIN


def heard(name, instead):
    """A sound that may not be there yet."""
    return name if place_lib.lib.does_asset_exist(f'/Game/Stratum/Sounds/S_{name}') else instead


def cable(group, a, b, thick=1.0):
    flat, n = math.dist(a[:2], b[:2]), max(1, math.ceil(math.dist(a, b) / 1500))        # short pieces, the mist is worked out per vertex
    for i in range(n):
        q = [a[k] + (b[k] - a[k]) * i / n for k in range(3)]
        p.add(group, 'SM_Cable', *q, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.atan2(b[2] - a[2], flat)), scale=(math.dist(a, b) / n / 1000, thick, thick))


def strut(group, a, b, wide, collide=False):
    """A beam between two points."""
    flat = math.dist(a[:2], b[:2])
    p.add(group, 'SM_Block', *((a[k] + b[k]) / 2 for k in range(3)), yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.atan2(b[2] - a[2], flat)),
          scale=(math.dist(a, b) / 100, wide / 100, wide / 100), collide=collide)


def stack(group, mesh, x, y, z0, z1, yaw=0.0):
    """Pieces of about 10 m on top of each other from z0 to z1."""
    n = max(1, round((z1 - z0) / 1000))
    for i in range(n):
        p.add(group, mesh, x, y, z0 + (z1 - z0) * i / n, yaw=yaw, scale=(1, 1, (z1 - z0) / n / 1000), collide=True)


def slab(group, x0, x1, y0, y1, z, thick=40, beams='x'):
    """A platform with two beams below it, so that it doesn't look like a plain box."""
    p.block(group, x0, x1, y0, y1, z - thick, z)
    if beams == 'x':
        for y in (y0 + 14, y1 - 52):
            p.block(group, x0 + 7, x1 - 7, y, y + 38, z - thick - 36, z - thick + 1, collide=False)
    else:
        for x in (x0 + 14, x1 - 52):
            p.block(group, x, x + 38, y0 + 7, y1 - 7, z - thick - 36, z - thick + 1, collide=False)


def edge(x, y, z, length, yaw=0.0):
    """A line of light on the side of a floor where one jumps."""
    p.add('Light', 'SM_LightStrip', x, y, z - 9, yaw=yaw, scale=(0.5, length / 400, 0.25))


# --- 1. In from the lift: a corridor, and a slit through which one sees the load fall ----------------------------------

p.block('Entry/Front', 0, 70, -210, 210, 290, 640)          # the door of `descent` slides up into it
for s in (-1, 1):
    p.block('Entry/Front', 0, 70, *sorted((s * 120, s * 210)), 0, 290)
p.block('Entry/Floor', 0, WEST - 100, -210, 540, -60, 0)
for s in (-1, 1):
    p.block('Entry/Walls', 70, 1060 if s > 0 else 1500, *sorted((s * 150, s * 210)), 0, 390 if s > 0 else 480)
p.block('Entry/Ceiling', 70, 1060, -150, 150, 330, 390)
p.block('Entry/Walls', 1000, 1060, 210, 540, 0, 480)
p.block('Entry/Walls', 1000, 1060, -150, 210, 390, 480)
p.block('Entry/Walls', 1060, 1500, 480, 540, 0, 480)
p.block('Entry/Ceiling', 1060, 1500, -150, 480, 420, 480)
for x in (330, 760):
    for s in (-1, 1):
        p.block('Entry/Ribs', x - 16, x + 16, *sorted((s * 150, s * 134)), 0, 330, collide=False)
        p.block('Entry/Ribs', x - 22, x + 22, *sorted((s * 150, s * 126)), 0, 26, collide=False)
    p.block('Entry/Ribs', x - 16, x + 16, -134, 134, 308, 330, collide=False)
for i, (y, z) in enumerate(((-134, 262), (-138, 284), (-118, 298))):        # pipes along the wall, into it at both ends
    for k in range(3):
        p.add('Entry/Pipes', 'SM_Cable', 60 + 480 * k, y, z, scale=(0.48, 1.5 - 0.3 * i, 1.5 - 0.3 * i))
p.block('Entry/Ribs', 1240, 1280, -150, 480, 392, 420, collide=False)
p.block('Entry/Ribs', 1486, 1500, 34, 60, 0, 420, collide=False)             # around the slit
p.block('Entry/Ribs', 1486, 1500, -60, -34, 0, 420, collide=False)

# --- 2. The hall: walls, the leaning wall, the pit ------------------------------------------------------------------------------

ROWS, HALL = 12, (TOP - BOTTOM) / 12
LEVEL = [BOTTOM + HALL * i for i in range(ROWS + 1)]        # -550 to 508 is row 6, 508 to 1567 row 7, 1567 to 2625 row 8, 2625 to 3683 row 9
OWN_WEST = {(0, 6), (4, 7), (5, 7), (6, 7)}                 # fields of the west wall with an opening
OWN_SOUTH = {(0, 8), (0, 9)}
# Fields that the player stands right in front of, (column, row): beside the stairs, the ledges and the platforms
NEAR = {'west': {(1, 6), (2, 6), (2, 5), (3, 5), (7, 7), (7, 9)}, 'north': {(0, 6), (1, 6)}, 'south': {(1, 9), (2, 9)}, 'dam': {(2, 2), (2, 3), (3, 2), (3, 3), (5, 3), (5, 4)}}
STAIRS_SOUTH = 'south', 1, 9                # the stairs up to the lever touch this one, so it is without a post


def near(wall, c, i):
    """The wall piece for a field in reach: no braces and no brackets, and its rivets are round. '' for all others"""
    return '' if (c, i) not in NEAR[wall] else 'SM_Wall_Iron_E' if (wall, c, i) == STAIRS_SOUTH else f'SM_Wall_Iron_{"GF"[(c + i) % 2]}'


def panel(k, i, x, y, z, yaw, wide, tall, pitch=0.0, there=True, own=''):
    """`k`, `i`: its column and row, they decide what it looks like, unless it has its `own` piece"""
    kind = own or rp.wall_name('iron', k, i)
    r.random()                              # so that everything after it stays as it was
    if there:
        p.add('Hall/Walls', kind, x, y, z, yaw=yaw, pitch=pitch, scale=(1, wide / 1000, tall / 1000), collide=True)


for row in range(ROWS):
    z = LEVEL[row]
    for c in range(8):
        if (c, row) not in OWN_WEST:
            panel(c + 1, row, WEST, NORTH - 450 - 900 * c, z, 0, 900, HALL, own=near('west', c, row))
    for c in range(4):
        x = WEST + 525 + 1050 * c
        if x - 525 > dam(z + HALL) + 60:
            continue                        # behind the leaning wall
        panel(c + 1, row, x, NORTH, z, -90, 1050, HALL, own=near('north', c, row))
        if (c, row) not in OWN_SOUTH:
            panel(c, row, x, SOUTH, z, 90, 1050, HALL, own=near('south', c, row))
for c in range(8):
    y = NORTH - 450 - 900 * c
    for i in range(4):
        panel(c + 1, i, EAST, y, KNEE + (TOP - KNEE) / 4 * i, 180, 900, (TOP - KNEE) / 4, there=i < 3 or c < 6)     # above the last platform is a window
        panel(c + 1, i, dam(FOOT), y, BOTTOM + (FOOT - BOTTOM) / 4 * i, 180, 900, (FOOT - BOTTOM) / 4)
    for i in range(5):
        z = FOOT + (KNEE - FOOT) / 5 * i
        panel(c + 1, i + 1, dam(z), y, z, 180, 900, (KNEE - FOOT) / 5 / COS, pitch=25, own=near('dam', c, i))
for c in range(1, 8):                       # ribs: the leaning wall is a row of buttresses
    y = NORTH - 900 * c
    for i in range(5):
        z = FOOT + (KNEE - FOOT) / 5 * i
        if y == -3100 and i or y == -2200 and i == 1:       # there the second weight slides, and here the first one comes down
            continue
        p.add('Hall/Ribs', 'SM_Works_Rib', dam(z), y, z, yaw=180, pitch=25, scale=(1.35, 1.3, (KNEE - FOOT) / 5 / COS / 1000),
              collide=(y, i) in ((-2200, 2), (-2200, 3), (-4000, 3), (-4000, 4)))           # those that stand on a platform. They are 2 m deep, nobody walks through that
    for i in range(4):
        p.add('Hall/Ribs', 'SM_Works_Rib', dam(FOOT), y, BOTTOM + (FOOT - BOTTOM) / 4 * i, yaw=180, scale=(1, 1, (FOOT - BOTTOM) / 4000))
        if i < 3 or c < 7:
            p.add('Hall/Ribs', 'SM_Works_Rib', EAST, y, KNEE + (TOP - KNEE) / 4 * i, yaw=180, scale=(1, 1, (TOP - KNEE) / 4000))
    for row in range(ROWS):
        if row < 5 or row > 7:
            p.add('Hall/Ribs', 'SM_Works_Rib', WEST, y, LEVEL[row], scale=(1, 1, HALL / 1000))
for c in range(1, 4):
    for row in range(ROWS):
        x = WEST + 1050 * c
        if row != 6 and x < dam(LEVEL[row]) - 60:
            p.add('Hall/Ribs', 'SM_Works_Rib', x, NORTH, LEVEL[row], yaw=-90, scale=(1, 1, HALL / 1000))
        if row not in (7, 8, 9) and x < dam(LEVEL[row]) - 60:
            p.add('Hall/Ribs', 'SM_Works_Rib', x, SOUTH, LEVEL[row], yaw=90, scale=(1, 1, HALL / 1000))
GAP = -3820, -2940                          # there the second weight goes up, its ropes need the room
for y0, y1 in ((SOUTH, GAP[0]), (GAP[1], NORTH)):           # where the wall changes its direction: ribs and plates of the leaning part end in a girder, not in the air
    p.block('Hall/Knee', EAST - 236, EAST + 40, y0, y1, KNEE - 34, KNEE + 112, collide=False)
    p.block('Hall/Knee', EAST - 262, EAST + 40, y0, y1, KNEE + 111, KNEE + 135, collide=False)
    p.block('Hall/Knee', EAST - 254, EAST - 200, y0, y1, KNEE - 56, KNEE - 32, collide=False)
    n = round((y1 - y0) / 450)
    for i in range(n + 1):
        y = y0 + 12 + (y1 - y0 - 24) * i / n
        p.block('Hall/Knee', EAST - 250, EAST - 200, y - 12, y + 12, KNEE - 33, KNEE + 112, collide=False)
p.block('Hall/Knee', EAST - 46, EAST + 40, GAP[0] - 1, GAP[1] + 1, KNEE - 70, KNEE + 60, collide=False)
p.block('Hall/Knee', dam(FOOT) - 60, dam(FOOT) + 60, SOUTH, NORTH, FOOT - 90, FOOT + 40, collide=False)
p.block('Hall/Window', EAST, EAST + 70, SOUTH, -4900, TOP - (TOP - KNEE) / 4 - 2, SILL - 39)              # below the window
p.block('Hall/Window', EAST - 46, EAST + 1, SOUTH, -4900, SILL - 58, SILL - 14, collide=False)
p.block('Hall/Window', EAST - 40, EAST + 1, SOUTH, -4900, SILL + 640, TOP, collide=False)
p.block('Hall/Floor', WEST - 95, dam(FOOT) + 100, SOUTH - 100, NORTH + 100, BOTTOM - 100, BOTTOM)
p.block('Hall/Ceiling', WEST - 95, EAST + 100, SOUTH - 100, NORTH + 100, TOP, TOP + 100)
for i, y in enumerate((40, -900, -1800, -3000, -4300, -6100)):
    p.block('Hall/Girders', WEST, EAST, y - 32, y + 32, TOP - 250 - 8 * (i % 2), TOP, collide=False)
    p.block('Hall/Girders', WEST, EAST, y - 66, y + 66, TOP - 282 - 8 * (i % 2), TOP - 246 - 8 * (i % 2), collide=False)
for i, (y, z) in enumerate(((-700, -3050), (-5000, -3250), (-2900, -4250), (-6000, -4400), (-1500, -5300), (-4300, -5450))):     # struts across the pit: black in front of
    p.block('Hall/Struts', WEST, dam(FOOT), y - 45, y + 45, z - 70, z + 70, collide=False)                                          # its light, so its depth can be read
    p.block('Hall/Struts', WEST, dam(FOOT), y - 80, y + 80, z + 60, z + 84, collide=False)

# Fields with openings
p.block('Hall/West', WEST - 100, WEST, -400, NORTH, LEVEL[6], LEVEL[7])
p.cut_block('Hall/West', (WEST - 50, 330, 100), 240, 100, 0, 290, along='y')
p.cut_block('Hall/West', (WEST - 50, 0, 100), 28, 100, 48, 236, along='y')
p.block('Hall/West', WEST - 100, WEST, -4000, -3100, LEVEL[7], LEVEL[8])
p.cut_block('Hall/West', (WEST - 50, -3550, BRIDGE + 150), 500, 100, BRIDGE + 92, BRIDGE + 232, along='y')
p.block('Hall/West', WEST - 100, WEST, -4900, -4000, LEVEL[7], LEVEL[8])
p.cut_block('Hall/West', (WEST - 50, -4500, BRIDGE + 150), 240, 100, BRIDGE, BRIDGE + 290, along='y')
p.block('Hall/West', WEST - 100, WEST, -5800, -4900, LEVEL[7], LEVEL[8])
p.cut_block('Hall/West', (WEST - 50, -5080, PIT + 150), 240, 100, PIT, PIT + 290, along='y')
for y, z in ((330, 0), (-4500, BRIDGE), (-5080, PIT)):
    p.add('Hall/West', 'SM_Portal', WEST, y, z, collide=True)
for y0, y1, z in ((-3830, -3270, BRIDGE + 70), (-3830, -3270, BRIDGE + 232)):        # a lip around the long window
    p.block('Hall/West_Frame', WEST - 4, WEST + 26, y0, y1, z, z + 22, collide=False)
for y in (-3830, -3292):
    p.block('Hall/West_Frame', WEST - 4, WEST + 24, y, y + 22, BRIDGE + 90, BRIDGE + 234, collide=False)
for y, z0, z1 in ((-3112, LEVEL[7], LEVEL[8]), (-4000, LEVEL[7], LEVEL[8]), (-4890, LEVEL[7], LEVEL[8])):
    p.block('Hall/West_Frame', WEST - 4, WEST + 30, y - 24, y + 24, z0, z1, collide=False)
for z in (LEVEL[7] + 12, LEVEL[8] - 14):
    p.block('Hall/West_Frame', WEST - 4, WEST + 20, -5800, -3100, z - 26, z + 26, collide=False)

p.block('Hall/South', WEST, 2210, SOUTH - 100, SOUTH, LEVEL[8], LEVEL[10])
p.block('Hall/South', 2210, 2650, SOUTH - 100, SOUTH, LEVEL[8], LEVEL[10])
p.cut_block('Hall/South', (2000, SOUTH - 50, HIGH + 100), 240, 100, HIGH, HIGH + 290)
p.cut_block('Hall/South', (2450, SOUTH - 50, HIGH - 400), 300, 100, 2300, 3300)
p.add('Hall/South', 'SM_Portal', 2000, SOUTH, HIGH, yaw=90, collide=True)
for x in (2272, 2600):                      # frame of the slot
    p.block('Hall/South_Frame', x, x + 28, SOUTH - 6, SOUTH + 34, 2270, 3330, collide=False)
for z in (2270, 3300):
    p.block('Hall/South_Frame', 2300, 2600, SOUTH - 6, SOUTH + 30, z, z + 30, collide=False)
for z in (LEVEL[8] + 16, LEVEL[10] - 18):
    p.block('Hall/South_Frame', WEST, 2650, SOUTH - 4, SOUTH + 22, z - 30, z + 30, collide=False)
for z in (LEVEL[9], LEVEL[10]):             # the post of the next field leaves out the stairs, it ends at a beam below and above them
    p.block('Hall/South_Frame', 2651, 3703, SOUTH - 4, SOUTH + 47, z - 27, z + 9, collide=False)

# --- 3. First ledge, stairs down, bridge to weight 1 --------------------------------------------------------------------------------

slab('Way/First', WEST - 40, 2300, -350, NORTH + 20, 0)
slab('Way/First', 2300, 3240, 60, NORTH + 20, 0)
for a in ((2291, -350, 2291, 60), (1965, -341, 2291, -341), (2300, 69, 2786, 69), (3214, 69, 3240, 69), (3231, 69, 3231, NORTH)):
    p.rail('Way/Rail', *a, 0)
for y in (-250, 420):
    p.add('Way/Brackets', 'SM_Works_Bracket', WEST, y, -75, scale=(1.5, 1.2, 1.1))
for x in (2480, 3080):
    p.add('Way/Brackets', 'SM_Works_Bracket', x, NORTH, -75, yaw=-90, scale=(1.05, 1.2, 1))
# Whoever missed the lamp in `power`, as the first guest did, finds one beside the first stairs of this hall
# The crates are open at the top. Whatever carries something stands upside down
p.rows('Way/Things', rp.thing('SM_Crate_Plastic', 2030, -292, 0, 8))
p.rows('Way/Things', rp.thing('SM_Crate_Plastic', 2030, -292, 56, -14, 180))
p.lamp_to_take('Lamp_Weights', 2028, -290, 56 + 9.2, yaw=200, spare=True)
# The first things of the world that can be taken and thrown, where one has time: over this rail it goes down a long way
p.rows('Way/Things', rp.thing('SM_Crate_Plastic', 2094, -292, 0, -5))
p.rows('Way/Things', rp.thing('SM_Crate_Plastic', 2094, -294, 56, 6, 180))
p.rows('Way/Things', rp.thing('SM_Crate_Plastic', 2160, -290, 28, 3, 180))
for name, x, y, up, turn in (('Mug', 2092, -278, 56, 150), ('Spanner', 2091, -308, 56, 12), ('Hammer', 2160, -292, 28, 78), ('Pipe', 2262, -176, 0, 84),
                             ('Stone_1', 2226, -300, 0, 20), ('Stone_2', 2246, -268, 0, 140), ('Stone_3', 2210, -316, 0, 250)):
    p.thing_to_take(f'Loose_Weights_{name}', f'SM_Loose_{name}', x, y, up, turn)
p.add('Way/Stairs', 'SM_Stair', 1800, -1150, -500.5, yaw=90, collide=True)
slab('Way/Stairs', WEST - 40, 1960, -1450, -1150, -500)
p.rail('Way/Rail', 1951, -1450, 1951, -1150, -500)
p.add('Way/Stairs', 'SM_Stair', 1800, -2250, LOW - 0.5, yaw=90, collide=True)
slab('Way/Stairs', WEST - 40, 1960, -2660, -2250, LOW)
p.rail('Way/Rail', WEST + 5, -2651, 1955, -2651, LOW)
for y, z in ((-1300, -500), (-2330, LOW), (-2580, LOW)):
    p.add('Way/Brackets', 'SM_Works_Bracket', WEST, y, z - 75, scale=(0.85, 1, 0.9))
p.rows('Way/Bridge_1', rp.curve([(1955, -2400, LOW), (3650, -2400, LOW)], 'bridge', truss=False))
for i in range(2):                          # the last braces of a truss stick out by a tenth of its length, and the weight needs its room
    p.add('Way/Bridge_1', 'SM_Truss', 1955 + 760 * i, -2400, LOW - 215, scale=(0.76, 1, 1))
stack('Way/Masts', 'SM_Works_Lattice', 2750, -2400, BOTTOM, LOW - 370)
p.block('Way/Masts', 2660, 2840, -2560, -2240, LOW - 376, LOW - 340, collide=False)
edge(3653, -2400, LOW, 360)

# The pier that waits for the lift. A bar keeps it closed until there is one
for i in range(3):
    p.add('Way/Pier', 'SM_Walkway', CX, 62 - 1000 * i, -0.5, yaw=-90, collide=True)
    p.add('Way/Pier', 'SM_Truss', CX, 62 - 1000 * i, -215, yaw=-90)
p.block('Way/Pier', CX - 200, CX + 200, CY + 490, -2930, -44, -1)
for x in (CX - 192, CX + 192):
    p.rail('Way/Rail', x, CY + 494, x, -2945, 0)
stack('Way/Masts', 'SM_Works_Lattice', CX, -1450, BOTTOM, -400)
p.block('Way/Masts', CX - 170, CX + 170, -1530, -1370, -404, -376, collide=False)
for x in (CX - 214, CX + 200):
    p.block('Way/Gate', x, x + 14, 66, 84, 0, 118)
p.mover('Weights_Gate', 'SM_Block', CX, 75, 102, (0, 0, -122), 60, sounds='door', scale=(3.9, 0.1, 0.14), acceleration=60.0)
p.block('Way/Gate', 3165, 3191, -3070, -3010, -1, 160)
p.button('Button_Weight_Lift_Low', 3165, -3040, 125, 180, [(L('Weight_Lift'), ACT.MOVE_TO_END, 0)])

# --- 4. On the leaning wall ----------------------------------------------------------------------------------------------------------------

slab('Way/Dam_1', 4270, dam(DAM) + 60, -2850, -1950, DAM, beams='y')
p.rail('Way/Rail', 4275, -1959, 4960, -1959, DAM)
for y in (-2760, -2400, -2040):
    strut('Way/Struts', (4320, y, DAM - 50), (dam(-820) + 25, y, -820), 34)
    p.block('Way/Struts', 4290, 4960, y - 21, y + 21, DAM - 72, DAM - 39, collide=False)
edge(4267, -2400, DAM, 700)
edge(4612, -2853, DAM, 480, 90)
slab('Way/Dam_2', 4700, dam(BRIDGE) + 60, -4750, -3910, BRIDGE, beams='y')
p.rail('Way/Rail', 4705, -4741, 5330, -4741, BRIDGE)
for y in (-4660, -4000):
    strut('Way/Struts', (4752, y, BRIDGE - 50), (dam(60) + 25, y, 60), 34)
    p.block('Way/Struts', 4720, 5330, y - 21, y + 21, BRIDGE - 72, BRIDGE - 39, collide=False)
edge(4985, -3907, BRIDGE, 480, 90)

x, z = slope((KNEE - 1100) / 2, 50)         # smooth strip with the rails for weight 2
p.turned('Hall/Slipway', x, W2[0][1], z, (KNEE + 1100) / COS, 840, 60, 0, pitch=65)
for y in (W2[0][1] - 250, W2[0][1] + 250):
    for i in range(3):
        x, z = slope(-1080 + i * 880, 49)
        p.add('Hall/Slipway', 'SM_Works_Rail', x, y, z, yaw=180, pitch=25, scale=(1, 1, 880 / COS / 1000), collide=True)
UP = (EAST - W2[0][0] - 190) / TAN + DAM + 110              # where its ropes reach the upright part of the wall
p.block('Hall/Slipway', EAST - 90, EAST + 20, W2[0][1] - 90, W2[0][1] - 34, UP - 260, UP + 130, collide=False)
p.block('Hall/Slipway', EAST - 90, EAST + 20, W2[0][1] + 34, W2[0][1] + 90, UP - 260, UP + 130, collide=False)
p.block('Hall/Slipway', EAST - 96, EAST + 20, W2[0][1] - 110, W2[0][1] + 110, UP + 110, UP + 150, collide=False)
p.add('Hall/Slipway', 'SM_Crane_Sheave', EAST - 60, W2[0][1], UP + 10)

# --- 5. The bridge beside the load, and the gallery of the ropes behind the west wall -----------------------------------------------------------

p.rows('Way/Bridge_2', rp.curve([(4705, -4500, BRIDGE), (WEST - 20, -4500, BRIDGE)], 'bridge', rail=False))
p.rail('Way/Rail', 4700, -4309, WEST + 40, -4309, BRIDGE)
for i in range(11):                         # small lights along the open edge
    p.add('Light', 'SM_LightStrip', 4450 - 270 * i, -4701.5, BRIDGE - 7, yaw=90, scale=(0.4, 0.08, 0.25))
stack('Way/Masts', 'SM_Works_Lattice', 3950, -4500, -2750, BRIDGE - 370)
p.block('Way/Masts', 3870, 4030, -4660, -4340, BRIDGE - 376, BRIDGE - 340, collide=False)

GX0, GX1, GY0, GY1, GTOP = 300, 1460, -5500, -1500, 1900
p.room('Gallery/Walls', GX0, GX1, GY0, GY1, BRIDGE, GTOP, wall=60, sides='-x-y+y')
p.block('Gallery/East', GX1, GX1 + 40, GY0, GY1, BRIDGE - 30, GTOP)
p.cut_block('Gallery/East', (GX1 + 20, -4500, BRIDGE + 100), 240, 40, BRIDGE, BRIDGE + 290, along='y')
p.cut_block('Gallery/East', (GX1 + 20, -3550, BRIDGE + 150), 500, 40, BRIDGE + 92, BRIDGE + 232, along='y')
p.cut_block('Gallery/East', (GX1 + 20, -5080, PIT + 100), 240, 40, PIT, PIT + 290, along='y')
p.block('Gallery/Floor', GX1, WEST - 100, -4620, -4380, BRIDGE - 60, BRIDGE)
p.block('Gallery/Floor', GX1, WEST - 100, -5200, -4960, PIT - 60, PIT)
for y in (-1976, -2784, -3986, -4794):         # above the ropes, or those would hold on to an edge
    p.block('Gallery/Ribs', GX0, GX0 + 40, y - 30, y + 30, BRIDGE, GTOP)
    p.block('Gallery/Ribs', GX1 - 30, GX1, y - 30, y + 30, BRIDGE, GTOP)
    p.block('Gallery/Ribs', GX0, GX1, y - 34, y + 34, GTOP - 90, GTOP, collide=False)
for y in (-2380, -3400, -4390):             # rope wheels that no longer turn
    p.add('Gallery/Wheels', 'SM_Weight_Wheel', 880, y, BRIDGE + 500)
    for x in (760, 1000):
        p.block('Gallery/Wheels', x - 34, x + 34, y - 66, y + 66, BRIDGE + 1000, GTOP, collide=False)
        p.block('Gallery/Wheels', x - 22, x + 22, y - 40, y + 40, BRIDGE, BRIDGE + 460)
    p.block(CLIP, 834, 926, y - 350, y + 350, BRIDGE + 61, BRIDGE + 500)          # the wheel, for whoever climbs onto its foundation
    for s in (-1, 1):
        top = GTOP - (90 if (y, s) != (-3400, -1) else 0)          # all but one hang from a beam
        p.add('Gallery/Ropes', 'SM_Rope_End', 880, y + s * 404, top)
        for x in (870, 890) if (y, s) != (-3400, 1) else ():       # these two snapped
            cable('Gallery/Ropes', (x, y + s * 404, BRIDGE + 500), (x, y + s * 404, top - 34), 1.3)
p.block('Gallery/Foundation', 720, 1040, -4860, -1900, BRIDGE, BRIDGE + 60)        # foundation of the wheels
for i in range(2):
    cable('Gallery/Ropes', (870 + 20 * i, -2996, BRIDGE + 501), (868 + 24 * i, -2968 + 9 * i, BRIDGE + 62), 1.3)
# up to the ledge at the north end, back along the west side, over to the exit
p.add('Gallery/Stair', 'SM_Stair', 1300, -1660, BRIDGE - 0.5, yaw=180, collide=True)
p.block('Gallery/Ledge', GX0, 500, -1812, GY1, PIT - 40, PIT)
p.block('Gallery/Ledge', GX0, 620, -4938, -1810, PIT - 40, PIT)
p.block('Gallery/Ledge', GX0, GX1, GY0, -4936, PIT - 40, PIT)
for y in (-1830, -2600, -3400, -4200, -4960):
    p.block('Gallery/Posts', 580, 616, y - 18, y + 18, BRIDGE, PIT - 38)
    p.block('Gallery/Posts', GX0, 612, y - 24, y + 24, PIT - 70, PIT - 38, collide=False)
for x in (900, 1400):
    p.block('Gallery/Posts', x - 18, x + 18, -4972, -4940, BRIDGE, PIT - 38)
for a in ((611, -1960, 611, -3300), (611, -4180, 611, -4940), (620, -4945, 1060, -4945), (508, -1819, 600, -1819)):
    p.rail('Gallery/Rail', *a, PIT)
# somebody slept here, as far from the window as possible
for x, yaw in ((744, 0), (1056, 180)):
    p.block('Gallery/Things', *sorted((x, x - 26 if yaw == 0 else x + 26)), -5433, -5407, PIT, GTOP)
    p.add('Gallery/Things', 'SM_Hammock_Hook', x, -5420, PIT + 138, yaw=yaw)
p.rows('Gallery/Things', rp.thing('SM_Hammock', 900, -5420, PIT + 138))
p.block(CLIP, 757, 1043, -5464, -5376, PIT + 60, PIT + 92)         # the body stops at it, too. Hands feel the cloth itself
p.rows('Gallery/Things', rp.thing('SM_Crate_Plastic', 1118, -5430, PIT + 28, 12, 180))
p.rows('Gallery/Things', rp.thing('SM_Radio', 1116, -5428, PIT + 28, 100))

# --- 6. Above the pit, and up to the lever ----------------------------------------------------------------------------------------------------------

slab('Way/Pit', WEST - 40, 1960, -6000, -4880, PIT, beams='y')
for a in ((WEST, -5991, 1955, -5991), (WEST, -4889, 1955, -4889), (1951, -5991, 1951, -5800), (1951, -4920, 1951, -4889)):
    p.rail('Way/Rail', *a, PIT)
for y in (-5900, -5400, -4980):
    p.add('Way/Brackets', 'SM_Works_Bracket', WEST, y, PIT - 75, scale=(0.85, 1, 1))
edge(1963, -5360, PIT, 700)
p.sphere('Sphere_Pit', WEST, -5400, PIT, 0, view=0, later=[(L('Lever_Weights'), 55)])

slab('Way/Land', 3520, 3920, -6390, -4990, LAND, beams='y')
slab('Way/Land', 3919, 4640, -6390, -6040, LAND)
slab('Way/Land', 4250, 4640, SOUTH - 40, -6389, LAND, beams='y')
for a in ((3525, -4999, 3911, -4999), (3911, -4999, 3911, -6040), (3911, -6049, 4631, -6049), (4631, -6049, 4631, SOUTH + 6), (3529, -5900, 3529, -6381), (3529, -6381, 4245, -6381)):
    p.rail('Way/Rail', *a, LAND)
for x, y in ((3536, -5010), (3904, -5010), (3536, -5880), (3904, -5880)):       # it hangs from the ceiling
    for i in range(3):
        p.turned('Way/Rods', x, y, LAND + (TOP - LAND) * (i + 1) / 3, 8, 8, (TOP - LAND) / 3, 0, collide=False)
    p.block('Way/Rods', x - 15, x + 15, y - 15, y + 15, LAND - 90, LAND - 38, collide=False)
for x in (4350, 4560):
    p.add('Way/Brackets', 'SM_Works_Bracket', x, SOUTH, LAND - 75, yaw=90, scale=(1.5, 1.2, 1.3))
edge(3517, -5360, LAND, 700)


def flight(group, x, y, z, yaw, rails, strings, below=()):
    """As in place_crane.py: SM_Stair, whose railings are part of its mesh, with railings and stringers only where there is room for them. They are at these distances from its
    middle, + is to the right when going up. What one feels and hears is still SM_Stair, which nobody sees, so no side is open."""
    a, pitch, long = math.radians(yaw), 32.005, 943.4

    def put(mesh, u, v, up, size, tilt=0.0, where=group, collide=False):
        p.add(where, mesh, x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a), z + up, yaw=yaw, pitch=tilt, scale=[k / 100 for k in size], collide=collide)

    p.add(CLIP, 'SM_Stair', x, y, z, yaw=yaw, collide=True)
    for i in range(25):
        put('SM_Bar', 32 * (i + 0.5), 0, 20 * (i + 1) - 4, (35, 290, 8))
    for v in strings:
        put('SM_Bar', 400, v, 235, (long, 10, 40), pitch)
    for v in below:
        put('SM_Bar', 400, v, 228, (long, 12, 30), pitch)
    for v in rails:
        for h in (55, 110):
            put('SM_Bar', 400, v, 250 + h, (long, 5, 5), pitch)
        for u in range(50, 800, 100):
            put('SM_Bar', u, v, u * 0.625 + 55, (4.6, 4.6, 110))
        put('SM_Block', 400, v, 300, (long, 10, 110), pitch, CLIP, True)


flight('Way/Stairs', 4250, -6545, LAND - 0.5, 180, rails=(-131,), strings=(-131,), below=(118,))      # on the other side the steps end at the wall and lie on a beam

HOLE = 2250, 2650, SOUTH, -6350             # in front of the slot, so that one can look down through it
slab('Way/Top', WEST - 40, HOLE[0], SOUTH - 40, -6010, HIGH)
slab('Way/Top', HOLE[0], HOLE[1], HOLE[3], -6010, HIGH)
slab('Way/Top', HOLE[1], 3450, SOUTH - 40, -6010, HIGH)
for a in ((HOLE[0] - 9, SOUTH + 5, HOLE[0] - 9, HOLE[3] + 9), (HOLE[1] + 9, SOUTH + 5, HOLE[1] + 9, HOLE[3] + 9), (HOLE[0] - 9, HOLE[3] + 9, HOLE[1] + 9, HOLE[3] + 9),
          (WEST + 5, -6019, 2608, -6019), (2872, -6019, 3412, -6019)):
    p.rail('Way/Rail', *a, HIGH)
for x in (1720, 2180, 2720, 3340):
    p.add('Way/Brackets', 'SM_Works_Bracket', x, SOUTH, HIGH - 75, yaw=90, scale=(1.65, 1.5, 1.5))
for i in range(2):                          # to the top of the lift, exactly above the jump between weights 3 and 4
    p.add('Way/Top_Pier', 'SM_Walkway', 2740, -6010 + 910 * i, HIGH - 0.5, yaw=90, scale=(0.91, 0.65, 1), collide=True)
    p.add('Way/Top_Pier', 'SM_Truss', 2740, -6010 + 810 * i, HIGH - 176, yaw=90, scale=(0.81, 0.7, 0.75))
p.block('Way/Top_Pier', 2895, 2921, -6090, -6030, HIGH, HIGH + 160)
p.button('Button_Weight_Lift_Top', 2895, -6060, HIGH + 125, 180, [(L('Weight_Lift'), ACT.MOVE_TO_START, 0)])

# The hoist from the window down to here. Dead and closed until Lever_Outside, up there. It runs down on a rope, and its platform stays level
HOIST0, HOIST1 = (5580, -6205, SILL + 0.5), (3625, -6205, HIGH + 0.5)
rise = (HOIST1[2] - HOIST0[2]) / (HOIST1[0] - HOIST0[0])
steep = math.hypot(1, rise)
ROPE = 419 + 17 * steep                     # the wheel of the car runs below it, two rollers hold it from above


def on_rope(x):
    return x, HOIST0[1], HOIST0[2] + ROPE + 4 + (x - HOIST0[0]) * rise


cable('Way/Hoist', on_rope(3426), on_rope(EAST + 10), 1.0)
p.block('Way/Hoist', EAST - 8, EAST + 40, HOIST0[1] - 70, HOIST0[1] + 70, on_rope(EAST)[2] - 60, TOP, collide=False)
for s in (-1, 1):                           # the frame at the lower end
    y0, y1 = sorted((HOIST1[1] + s * 176, HOIST1[1] + s * 200))
    p.block('Way/Hoist', 3410, 3444, y0, y1, HIGH - 30, HIGH + 278)
p.block('Way/Hoist', 3408, 3446, HOIST1[1] - 206, HOIST1[1] + 206, on_rope(3426)[2] - 20, on_rope(3426)[2] + 22, collide=False)
p.block('Way/Hoist', EAST - 45, EAST + 1, HOIST0[1] - 176, HOIST0[1] + 176, SILL - 40, SILL)              # and where it docks above
hoist = p.mover('Weights_Hoist', 'SM_Spiral_Platform', *HOIST0, tuple(b - a for a, b in zip(HOIST0, HOIST1)), 190, sounds='weight', powered=False, acceleration=65.0, loop_volume=0.6, sound_radius=3500.0)
for i, s in enumerate((-1, 1)):
    p.attach(p.single(f'Weights_Hoist_Car_{i}', 'SM_Block', HOIST0[0], HOIST0[1] + s * 27, HOIST0[2] + ROPE - 8, scale=(0.7, 0.05, 0.5)), hoist)
    p.attach(p.single(f'Weights_Hoist_Roller_{i}', 'SM_Block', HOIST0[0] + s * 20, HOIST0[1], HOIST0[2] + ROPE + 16 + s * 20 * rise, pitch=math.degrees(math.atan(rise)), scale=(0.22, 0.5, 0.12)), hoist)
p.attach(p.single('Weights_Hoist_Plate', 'SM_LightStrip_Dead', HOIST0[0] + 60, HOIST0[1] - 156, HOIST0[2] + 121, yaw=90, scale=(1.25, 0.1, 2.4)), hoist)
p.attach(p.button('Button_Weights_Hoist', HOIST0[0] + 60, HOIST0[1] - 148, HOIST0[2] + 125, 90, [(L('Weights_Hoist'), ACT.TOGGLE, 0)]), hoist)
# What lets it down: a thinner rope above the one it runs on. It moves with the car, over a wheel below the ceiling into the wall, and M_Hoist_Rope is not drawn above the height it gets as data
HAUL, tilt = 30, math.atan(rise)
p.attach(p.single('Weights_Hoist_Clamp', 'SM_Bar', HOIST0[0], HOIST0[1], HOIST0[2] + ROPE + 22, scale=(0.1, 0.59, 0.44)), hoist)
long = (EAST + 40 - HOIST1[0]) * steep
for i in range(3):
    x, y, z = on_rope(HOIST0[0] + long / steep * i / 3)
    p.attach(p.single(f'Weights_Hoist_Haul_{i}', 'SM_Cable', x, y, z + HAUL, pitch=math.degrees(tilt), scale=(long / 3000, 0.5, 0.5), data=(p.to_map(0, 0, on_rope(EAST + 16)[2] + HAUL)[2],), material='M_Hoist_Rope'), hoist)
x, y, z = on_rope(EAST - 62)
x, z = x - 36.6 * math.sin(tilt), z + HAUL + 36.6 * math.cos(tilt)
p.add('Way/Hoist', 'SM_Crane_Sheave', x, y, z, scale=(0.4, 0.4, 0.4))
for s in (-1, 1):
    p.block('Way/Hoist', x - 5, x + 5, *sorted((y + s * 9, y + s * 13)), z - 6, TOP + 4, collide=False)
p.block('Way/Hoist', x - 3, x + 3, y - 12, y + 12, z - 3, z + 3, collide=False)
# Dark until Lever_Wheel_Gate gives power: in the first playthrough the lit lift was taken for the way on
p.attach(p.single('Weights_Glow_Hoist', 'SM_LightStrip_Dead', HOIST0[0], HOIST0[1], HOIST0[2] + 338, scale=(0.8, 0.2, 0.5)), hoist)
p.attach(p.light_row('Row_Weights_Hoist', [(HOIST0[0] - 8, HOIST0[1], HOIST0[2] + 338, 0)], fix=None, length=80, high=0.5, dead=False, cold=True, max_lights=1,
    light_intensity=7, light_radius=1000.0, light_color=unreal.Color(r=COLD[0], g=COLD[1], b=COLD[2], a=255)), hoist)
p.button('Button_Weights_Hoist_End', 3407.5, HOIST1[1] + 188, HIGH + 125, 180, [(L('Weights_Hoist'), ACT.MOVE_TO_END, 0)])
p.block('Way/Hoist', EAST + 24, EAST + 50, HOIST0[1] - 216, HOIST0[1] - 184, SILL, SILL + 160)
p.button('Button_Weights_Hoist_Start', EAST + 50, HOIST0[1] - 200, SILL + 125, 0, [(L('Weights_Hoist'), ACT.MOVE_TO_START, 0)])
# A hood over each of its buttons until Lever_Wheel_Gate gives power: the first guest pressed two of them for nothing. They come up to it once more, for a save from before there were any
for i, (x, y, z, yaw, on) in enumerate(((HOIST0[0] + 60, HOIST0[1] - 148, HOIST0[2] + 125, 90, hoist), (EAST + 50, HOIST0[1] - 200, SILL + 125, 0, None), (3407.5, HOIST1[1] + 188, HIGH + 125, 180, None))):
    hood = p.mover(f'Weights_Hoist_Cover_{i}', 'SM_Works_Cover', x, y, z, (0, 0, -48), 40, yaw, sounds=None, acceleration=70.0, start_sound='Bolt_Stop', stop_sound='Crank_Latch', sound_radius=1500.0)
    rails = p.single(f'Weights_Hoist_Cover_Rails_{i}', 'SM_Works_Cover_Rails', x, y, z, yaw=yaw, folder='Mechanisms')
    if on:
        p.attach(hood, on)
        p.attach(rails, on)
p.controls = [row for row in p.controls if not row[1].startswith('Button_Weights_Hoist')]        # they sit where they are, or fit_controls() takes the hood for a wall and puts them in front of it
for name, box in (('High', (EAST - 520, EAST + 420, HOIST0[1] - 420, HOIST0[1] + 420, SILL - 60, SILL + 330)), ('Low', (3000, 3900, HOIST1[1] - 420, HOIST1[1] + 420, HIGH - 60, HIGH + 330))):
    p.trigger(f'Weights_Hoist_Covers_{name}', *box, [(L(f'Weights_Hoist_Cover_{i}'), ACT.MOVE_TO_END, 0) for i in range(3)], once=False, after=['Lever_Wheel_Gate'])
p.mover('Weights_Hoist_Gate', 'SM_Block', 3427, HOIST1[1], HIGH + 102, (0, 0, -122), 60, sounds='door', scale=(0.1, 3.52, 0.14), acceleration=60.0)

# --- 7. Four weights ------------------------------------------------------------------------------------------------------------------------------------

def ropes(name, mover, x, y, z, length, pitch=0.0):
    n = math.ceil(length / 1500)
    for i in range(n):
        d = length * i / n
        t = math.radians(-pitch)
        p.attach(p.single(f'Weights_Ropes_{name}_{i}', 'SM_Works_Ropes', x + d * math.sin(t), y, z + d * math.cos(t), pitch=pitch, scale=(1, 1, length / n / 1000)), mover)


def weight(n, mesh, way, shift):
    """Begins its cycle so that it leaves its lower stop together with a strike: the first one for shift 0, the second one for 0.5."""
    (x, y, z), offset = way
    a = p.mover(f'Weight_{n}', mesh, x, y, z, offset, math.hypot(*offset) / (BEAT - PAUSE - RAMP), sounds='weight', loop_volume=0.5, sound_radius=1500.0,
                cycle_pause=PAUSE, cycle_ramp=RAMP, cycle_shift=(PAUSE / (2 * BEAT) + shift) % 1)
    slanted = mesh.endswith('Slant')
    for i, s in enumerate((-1, 1)):         # lines of light at the two edges one jumps to and from
        at = (x, y + s * 403.5, z - 10, 90) if slanted else (x + s * 253.5, y, z - 10, 0)
        p.attach(p.single(f'Weights_Edge_{n}_{i}', 'SM_LightStrip_Warm', *at, scale=(0.45, (480 if slanted else 780) / 400, 0.25)), a)
    lamp = (x + 116, y, z + 62) if slanted else (x, y, z + 322)
    p.attach(p.single(f'Weights_Glow_{n}', 'SM_LightStrip_Warm', *lamp, scale=(0.8, 0.45, 0.5)), a)
    p.attach(p.lamp(f'Weights_Lamp_{n}', x - 20 if slanted else x, y, z + (130 if slanted else 285), 11, 950, strip=0), a)
    return a


for n, way in ((1, W1), (3, W3), (4, W4)):
    (x, y, z), _ = way
    a = weight(n, 'SM_Works_Weight', way, {1: 0.0, 3: 0.0, 4: 0.5}[n])
    ropes(n, a, x, y, z + 400, TOP + 30 - z - 400)                                              # they always end above the ceiling
    p.add('Hall/Sheaves', 'SM_Works_Sheave', x, y, TOP)
    low = z - 700
    for s in (-1, 1):
        stack('Hall/Rails', 'SM_Works_Rail', x, y + s * 500, low, low + 2200, yaw=-90 * s)
        if n == 1:                                                                              # these two stand on the leaning wall
            stack('Hall/Masts', 'SM_Works_Lattice', x, y + s * 570, -2750, 1300)
            strut('Hall/Masts', (x + 60, y + s * 570, 1250), (dam(1250) + 20, y + s * 570, 1250), 60)
        else:
            stack('Hall/Masts', 'SM_Works_Lattice', x, y + s * 570, BOTTOM, TOP)
    if n == 1:
        for s in (-1, 1):
            p.block('Hall/Masts', *sorted((x + s * 68, x + s * 98)), y - 640, y + 640, 1290, 1350, collide=False)
for s in (-1, 1):                           # the masts of 3 and 4 hold each other
    for z in (-2200, -300, 2100, 4400):
        p.block('Hall/Masts', W3[0][0], W4[0][0], W3[0][1] + s * 570 - 22, W3[0][1] + s * 570 + 22, z - 30, z + 30, collide=False)
a = weight(2, 'SM_Works_Weight_Slant', W2, 0.5)
ropes(2, a, W2[0][0] + 190, W2[0][1], DAM + 110, (EAST + 40 - W2[0][0] - 190) / SIN, pitch=-25)

# --- 8. The load that strikes, in the frame that will be a lift ----------------------------------------------------------------------------------------

lift = p.mover('Weight_Lift', 'SM_Works_Cage', CX, CY, HIGH, (0, 0, -HIGH), 300, sounds='weight', powered=False, acceleration=70.0, sound_radius=4000.0, slow_parts=[(0, 230, 95), (2650, 2870, 95), (HIGH - 230, HIGH, 95)])
ropes('Lift', lift, CX, CY, HIGH + 500, TOP + 30 - 500)
p.attach(p.button('Button_Weight_Lift', CX - 432, CY, HIGH + 125, 0, [(L('Weight_Lift'), ACT.TOGGLE, 0)]), lift)
p.attach(p.single('Weights_Glow_Lift', 'SM_LightStrip', CX, CY, HIGH + 411, yaw=90, scale=(0.9, 0.9, 0.5)), lift)
p.attach(p.lamp('Weights_Lamp_Lift', CX, CY, HIGH + 370, 10, 1300, color=COLD, strip=0), lift)
# The masts pass 70 cm beside the deck, and that makes some people dizzy: a sheet of steel stands on both of these sides up to above the eyes. The other two are open towards the hall
for i, s in enumerate((-1, 1)):
    p.attach(p.single(f'Weight_Lift_Side_{i}', 'SM_Bar', CX + s * 478, CY, HIGH + 118.5, scale=(0.036, 9.5, 2.35)), lift)
    p.attach(p.single(f'Weight_Lift_Side_Edge_{i}', 'SM_Bar', CX + s * 476, CY, HIGH + 238, scale=(0.06, 9.5, 0.05)), lift)
p.add('Hall/Sheaves', 'SM_Works_Sheave', CX, CY, TOP, scale=(1.3, 1.3, 1.5))
for s in (-1, 1):
    stack('Hall/Masts', 'SM_Works_Lattice', CX + s * 660, CY, BOTTOM, TOP)
    stack('Hall/Rails', 'SM_Works_Rail', CX + s * 590, CY, -2600, 3400, yaw=180 if s > 0 else 0)
for z in (-1500, 2400, 4200):               # the western mast is braced against the wall, the eastern one against the leaning wall
    p.block('Hall/Masts', WEST, CX - 720, CY - 28, CY + 28, z - 40, z + 40, collide=False)
    p.block('Hall/Masts', CX + 720, dam(z) + 60, CY - 28, CY + 28, z - 40, z + 40, collide=False)


def hidden(label, x, y, z, offset, seconds, pause, inside=None, first=0.0, half=BEAT, size=0.2, **more):
    """A small block inside something solid that moves by `offset` within `seconds`, once every `half`. `first`: s after a strike in which it begins.
    What hangs on it moves along, and movements add up when one hangs on the other."""
    ramp = min(0.1, seconds * 0.45)
    a = p.mover(label, 'SM_Block', x, y, z, offset, math.hypot(*offset) / (seconds - ramp), sounds=None, scale=(size, size, size),
                cycle_pause=pause, cycle_ramp=ramp, cycle_shift=((pause - first) / (2 * half)) % 1, **more)
    return p.attach(a, inside) if inside else a


# A cycle is the same up and down, but this load should be pulled up slowly and fall at once. So there are two: one goes up and down once per beat, the other one,
# twice as fast, always goes down while the first one moves. Together: up 150, up 150, up 150, down 450. The last second of each beat is the fall, it ends with it.
FALL = 1.0
step = hidden('Weights_Load_Step', CX, CY, SOLE + 475, (0, 0, TILT), FALL, BEAT / 2 - FALL, lift, first=BEAT / 2 - FALL, half=BEAT / 2, size=0.4)
load = p.mover('Weights_Load', 'SM_Works_Load', CX, CY, SOLE, (0, 0, LIFT - TILT), (LIFT - TILT) / (FALL - 0.1), sounds='weight', stop_sound='None', loop_volume=0.6, sound_radius=2600.0,
               cycle_pause=BEAT / 4 - FALL, cycle_ramp=0.1, cycle_shift=0.0)
p.attach(load, step)
# The blow itself: a little block in the sole, whose movement ends with every strike. It is heard in the long lift from the second opening on, louder and louder
hidden('Weights_Strike', CX, CY, SOLE - 130, (0, 0, -1), 0.1, BEAT - 0.1, lift, first=BEAT - 0.1, start_sound='None', stop_sound=heard('Weight_Strike', 'Weight_Stop'), sound_radius=56000.0)

# What answers: the ring around the frame, whose chains rattle. Four short jolts after each other, that come to nothing in the end
RING = SOLE + 440
last = None
for i, (dz, first) in enumerate(((3.5, 0.0), (-6.0, 0.08), (4.0, 0.18))):
    last = hidden(f'Weights_Jolt_{i}', CX, CY - 545, RING, (0.6 * (i - 1), 0, dz), 0.07, BEAT - 0.07, last, first=first)
ring = p.mover('Weights_Ring', 'SM_Works_Ring', CX, CY, RING, (0, 0.8, -1.5), 1.7 / 0.05, sounds=None, cycle_pause=BEAT - 0.09, cycle_ramp=0.04, cycle_shift=(BEAT - 0.09 - 0.3) / (2 * BEAT))
p.attach(ring, last)
for sx in (-1, 1):                          # it hangs on four rods from arms at the masts
    p.block('Hall/Ring', *sorted((CX + sx * 722, CX + sx * 782)), CY - 585, CY + 585, RING + 520, RING + 570, collide=False)
    for sy in (-1, 1):
        p.turned('Hall/Ring', CX + sx * 752, CY + sy * 545, RING + 530, 6, 6, 424, 0, collide=False)
        # each end hangs from the mast, and is pushed away from it by a strut
        cable('Hall/Ring_Ropes', (CX + sx * 752, CY + sy * 566, RING + 572), (CX + sx * 736, CY + sy * 62, RING + 1330), 2.2)
        p.block('Hall/Ring', CX + sx * 752 - 34, CX + sx * 752 + 34, *sorted((CY + sy * 540, CY + sy * 592)), RING + 514, RING + 592, collide=False)
        strut('Hall/Ring', (CX + sx * 744, CY + sy * 470, RING + 524), (CX + sx * 744, CY + sy * 58, RING + 220), 22)
    p.block('Hall/Ring', *sorted((CX + sx * 700, CX + sx * 770)), CY - 82, CY + 82, RING + 1290, RING + 1350, collide=False)
    p.block('Hall/Ring', *sorted((CX + sx * 700, CX + sx * 770)), CY - 78, CY + 78, RING + 190, RING + 244, collide=False)
for s in (-1, 1):                           # a fixed frame below it, the dust comes out of it
    p.block('Hall/Ring', CX - 825, CX + 825, *sorted((CY + s * 505, CY + s * 585)), SOLE - 350, SOLE - 180, collide=False)
    p.block('Hall/Ring', *sorted((CX + s * 745, CX + s * 823)), CY - 506, CY + 506, SOLE - 348, SOLE - 182, collide=False)
    p.block('Hall/Ring', *sorted((CX + s * 700, CX + s * 760)), CY - 60, CY + 60, SOLE - 330, SOLE - 200, collide=False)
# Dust shoots up from the lower frame into the ring with one strike, and trickles down again with the next
away = p.mover('Weights_Dust_Away', 'SM_Block', CX, CY - 545, SOLE - 265, (0, 0, -4), 40, sounds=None, scale=(0.2, 0.2, 0.2), hide_at_end=True)
dust = hidden('Weights_Dust', CX, CY - 545, SOLE - 265, (0, 0, RING - SOLE + 265), 0.9, BEAT - 0.9, away, size=0.02)
for i, (dx, s, wide) in enumerate(((-60, -1, 430), (240, -1, 260), (60, 1, 420))):
    p.attach(p.haze(f'Weights_Dust_{i}', CX + dx, CY + s * 545, SOLE - 265, wide, 34, 72, (0.20, 0.135, 0.080), noise=0.7, size=5.0), dust)
push = hidden('Weights_Push', CX + 100, CY - 545, SOLE - 265, (34, 16, 40), 0.35, BEAT - 0.35)      # motes in the air: a jerk with every strike, then they drift back
back = hidden('Weights_Push_Back', CX + 100, CY - 545, SOLE - 265, (-34, -16, -40), BEAT - 0.5, 0.5, push, first=0.4)
for i, (x, y, z) in enumerate(((CX - 150, CY - 760, SOLE + 120), (CX + 1050, CY - 350, SOLE + 220), (CX - 1050, CY + 100, SOLE + 260))):
    p.attach(p.single(f'Weights_Motes_{i}', 'SM_Dust', x, y, z), back)

# Four jaws in the frame close around the load
claws = []
for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
    a = p.mover(f'Weights_Claw_{i}', 'SM_Works_Claw', CX + sx * 250, CY + sy * 377, HIGH - 1682, (0, -sy * 23, 0), 70, yaw=-sy * 90, sounds=None, scale=(0.54, 1, 1),
                **({'stop_sound': 'Weight_Stop', 'sound_radius': 7000.0} if i < 1 else {}))
    p.attach(a, lift)
for side in (-1, 1):                        # and the pressure that held them open goes off to the sides, towards whoever stands above
    p.attach(p.jet(f'Weights_Jet_{side}', CX, CY + side * 430, HIGH - 1640, side * 90, 38, reach=700, burst=2.0, radius=9000, gain=1.2), lift)

# --- 9. The rope through the slot, the lever, the exit ------------------------------------------------------------------------------------------------------

RX, RY = 2360, -6500                        # it comes down here, behind the lever for whoever stands at it, a little to the right
cable('Rope', (CX - 60, CY - 90, TOP - 330), (RX + 30, RY + 200, TOP - 330), 3.4)           # below the girders, from box to box
p.add('Hall/Sheaves', 'SM_Works_Sheave', RX, RY + 90, TOP, yaw=90, scale=(1, 1, 1.5))
# Around the wheel in the slot and up. It runs with the lever, and the wheel turns with it. `wheel` goes on from the wall to the clamp. See weights() in rope_lib.py
_, wy, wz = rope_lib.PULLEY
rope = p.single('Weights_Rope_Run', 'SM_Rope_Weights', *rope_lib.weights(SOUTH - 100, TOP - 170).parts[0][0][0], folder='Mechanisms')
pulley = p.single('Weights_Rope_Wheel', 'SM_Rope_Wheel', RX, wy, wz, yaw=90, scale=(rope_lib.SMALL, 1, rope_lib.SMALL), folder='Mechanisms')
rope_lib.run(p, 'Follow_Weights_Rope', 'Weights_Rope', [rope], [(pulley, -rope_lib.GROOVE * rope_lib.SMALL - rope_lib.THICK)])
for x in (RX - 72, RX + 50):
    p.block('Rope/Pulley', x, x + 22, SOUTH - 30, wy + 40, wz - 24, wz + 24, collide=False)
p.block('Rope/Pulley', 2290, 2610, SOUTH - 52, SOUTH - 16, wz - 32, wz + 32, collide=False)          # a beam across the slot holds it
knot = p.mover('Weights_Rope', 'SM_Block', RX, RY, HIGH + 100, (0, 0, 250), 140, sounds=None, scale=(0.42, 0.34, 0.9), acceleration=120.0, start_sound=heard('Chain_Tighten', 'Creak_2'), sound_radius=3000.0)
p.attach(p.single('Weights_Rope_Mark', 'SM_LightStrip_Warm', RX, RY + 18, HIGH + 100, yaw=90, scale=(0.3, 0.07, 1.6)), knot)

# What holds the rope until then: a brake on a beam across the hole. The lever stands at the railing right beside it, and a red rod goes from the one to the other
p.block('Rope/Brake', HOLE[0] - 20, HOLE[1] + 20, RY + 34, RY + 78, HIGH - 78, HIGH - 38, collide=False)
for x in (HOLE[0] - 6, HOLE[1] + 6):
    p.block('Rope/Brake', x - 14, x + 14, RY + 22, RY + 90, HIGH - 90, HIGH - 26, collide=False)
p.block('Rope/Brake', RX - 40, RX + 40, RY + 36, RY + 76, HIGH - 39, HIGH + 26, collide=False)
p.block('Rope/Brake', RX - 9, RX + 9, RY + 76, RY + 88, HIGH - 30, HIGH + 18, collide=False)
for side in (-1, 1):                        # its two jaws, they let go of the rope
    p.mover(f'Weights_Rope_Jaw_{side}', 'SM_Block', RX + side * 33, RY + 14, HIGH - 6, (side * 16, 0, 0), 24, sounds=None, scale=(0.24, 0.72, 0.5))
    for z in (-24, 12):                     # the bolts they slide on
        p.add('Rope/Brake', 'SM_Bar', RX + side * 58, RY + 50, HIGH + z, scale=(0.5, 0.05, 0.05))

# It faces whoever comes from the stairs. From where one stands, at (2655, -6185), the rope and the clamp in the next hall are seen through the slot: only the strip north of the
# hole has this view
LX, LY, LYAW = 2640, -6288, 60
c, s = math.cos(math.radians(LYAW)), math.sin(math.radians(LYAW))
p.turned('Lever/Post', LX - 13 * c, LY - 13 * s, HIGH + 172, 26, 62, 172, LYAW)
p.turned('Lever/Post', LX - 13 * c, LY - 13 * s, HIGH + 12, 60, 84, 12, LYAW, collide=False)


def behind(out, aside):
    """x and y of a point behind the post"""
    return LX - (26 + out) * c - aside * s, LY - (26 + out) * s + aside * c


p.turned('Lever/Back', *behind(1.2, 0), HIGH + 160, 2.6, 50, 132, LYAW, collide=False)              # its back is seen on the way out: a lid, a box, and the cables down into the floor
p.turned('Lever/Back', *behind(8, -6), HIGH + 138, 14, 28, 38, LYAW, collide=False)
for k, aside in enumerate((-13, -5, 3)):
    p.turned('Lever/Back', *behind(6.4, aside), HIGH + 101, 3.4 - 0.5 * k, 3.4 - 0.5 * k, 104, LYAW, collide=False)
p.turned('Lever/Back', *behind(5, -5), HIGH + 46, 6.4, 26, 4, LYAW, collide=False)
a, b = (*behind(4, 14), HIGH + 52), (RX + 36, RY + 66, HIGH + 6)          # the rod to the brake, between the bars of the railing
long, flat = math.dist(a, b), math.dist(a[:2], b[:2])
yaw, lean = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), math.degrees(math.atan2(b[2] - a[2], flat))
p.single('Weights_Lever_Rod', 'SM_Bar', *((u + v) / 2 for u, v in zip(a, b)), yaw=yaw, pitch=lean, scale=(long / 100, 0.055, 0.055), folder='Lever')
for q, k in enumerate((0.0, 1.0)):          # a fork at both ends
    p.single(f'Weights_Lever_Fork_{q}', 'SM_Bar', *(u + (v - u) * k for u, v in zip(a, b)), yaw=yaw, pitch=lean, scale=(0.2, 0.11, 0.11), folder='Lever')
p.lever('Lever_Weights', LX, LY, HIGH + 125, LYAW, [
    (L('Weights_Jet_-1'), ACT.POWER_ON, 0.25), (L('Weights_Jet_1'), ACT.POWER_ON, 0.45),
    *((L(f'Weights_Claw_{i}'), ACT.MOVE_TO_END, 0.1) for i in range(4)),                       # caught, wherever it is
    *((L(n), ACT.POWER_OFF, 0.4) for n in ('Weights_Load', 'Weights_Load_Step', 'Weights_Strike', 'Weights_Jolt_0', 'Weights_Jolt_1', 'Weights_Jolt_2', 'Weights_Ring', 'Weights_Dust',
                                           'Weights_Push', 'Weights_Push_Back')),
    (L('Weights_Dust_Away'), ACT.MOVE_TO_END, 0.5),
    (L('Weights_Rope_Jaw_-1'), ACT.MOVE_TO_END, 1.0), (L('Weights_Rope_Jaw_1'), ACT.MOVE_TO_END, 1.0), (L('Weights_Rope'), ACT.MOVE_TO_END, 1.4),
    (L('Clamp_Wheel'), ACT.MOVE_TO_END, 2.0),                                                   # in the next hall, seen through the slot
    (L('Weights_Bolt'), ACT.MOVE_TO_END, 3.4),
    (L('Weight_Lift'), ACT.POWER_ON, 14.0), (L('Weights_Gate'), ACT.MOVE_TO_END, 14.0)])          # later than the door, which is the way on

p.door('Weights_Door', 2000, SOUTH - 80, HIGH, -90, areas=['weights', 'wheel'], needs=L('Lever_Weights'), stays=True, height=290)
p.mover('Weights_Bolt', 'SM_Block', 2000, SOUTH + 56, HIGH + 118, (-300, 0, 0), 110, sounds='door', scale=(3.3, 0.14, 0.22), acceleration=90.0)
for x in (1846, 2154):                      # what the bolt slides through
    p.block('Lever/Bolt', x - 14, x + 14, SOUTH, SOUTH + 74, HIGH + 90, HIGH + 101, collide=False)
    p.block('Lever/Bolt', x - 14, x + 14, SOUTH, SOUTH + 74, HIGH + 135, HIGH + 146, collide=False)
    p.block('Lever/Bolt', x - 14, x + 14, SOUTH + 68, SOUTH + 80, HIGH + 88, HIGH + 148, collide=False)

first = p.sphere('Sphere_Weights', WEST, -215, 0, 0, view=-68, later=[(L('Lever_Weights'), 10)])        # later the lift is the way on
first.get_component_by_class(unreal.PointLightComponent).set_editor_property('attenuation_radius', 1250.0)          # it throws no shadows and shone through the wall onto the stairs of the gallery
pier = p.sphere('Sphere_Balance', 4545, SOUTH, LAND, 90, view=180)          # the first floor that stays where it is after the moving weights
pier.get_component_by_class(unreal.PointLightComponent).set_editor_property('attenuation_radius', 1250.0)          # behind this wall is the hall of the wheel

# --- Light --------------------------------------------------------------------------------------------------------------------------------------------------------

# One big lamp up at the northern end shines down through the whole hall, so all that moves throws its shadow onto the far wall and into the pit. A second one is
# next to the high window. What the player needs beside the way is as cold, only the loads carry warm lamps.
PALE = 222, 234, 250                         # colder than white, but not blue
LANTERN = 4900, -430, TOP - 296
lantern = p.spot('Weights_High', *LANTERN[:2], LANTERN[2] - 40, (3050, -3900, 500), 7500, 15500, 43, 16, True, PALE)
p.light_area(lantern, ['Here_weights_0', 'Here_weights_1', 'Here_weights_2', 'Here_wheel_0', 'Here_wheel_7'])      # all of `weights`, the entry of `wheel` and the window of the lookout
p.spot('Weights_Above', 4900, -5200, LANTERN[2] - 40, (2900, -4400, 1200), 2600, 8500, 44, 12, False, PALE)       # the other lantern that still works. It shines past the window, whoever stands there isn't lit by it
for i, (x, y) in enumerate((LANTERN[:2], (4900, -1350), (2500, -430), (2500, -1350), (4900, -5200), (2500, -5200))):      # rows of tubes below the girders, most of them dead
    p.block('Light/Lantern', x - 330, x + 330, y - 190, y + 190, LANTERN[2] + 1, LANTERN[2] + 45, collide=False)
    for s in (-1, 1):
        p.block('Light/Lantern', *sorted((x + s * 330, x + s * 342)), y - 202, y + 202, LANTERN[2] - 40, LANTERN[2] + 60, collide=False)
        p.block('Light/Lantern', x - 341, x + 341, *sorted((y + s * 190, y + s * 202)), LANTERN[2] - 39, LANTERN[2] + 59, collide=False)
        p.block('Light/Lantern', x + s * 200 - 8, x + s * 200 + 8, y - 8, y + 8, LANTERN[2] + 44, TOP, collide=False)
    for k in range(5):
        on = (i < 1, i in (1, 4) and k in (1, 2))
        p.add('Light', 'SM_LightStrip' if any(on) else 'SM_LightStrip_Dead', x, y - 140 + 70 * k, LANTERN[2] - 5, yaw=90, scale=(3.4, 1.55, 0.5))
p.haze('Weights_Beam', 4330, -1460, 3650, 900, 900, 2450, (0.0170, 0.0225, 0.0290), pitch=-37, yaw=61)       # its light in the dust
p.haze('Weights_Pit', 2750, -3100, BOTTOM + 300, 1500, 4600, 1500, (0.0135, 0.0175, 0.0225))
for y, z in ((-850, -2200), (-850, -3300), (-850, -4400), (-4450, -2200), (-4450, -3300), (-4450, -4400)):      # they get smaller and duller on the way down
    p.wall_lamp('', WEST + 60, y, z, 0, light=False, length=150, high=0.8, gap=40, color=PALE)

p.ceiling_lamp('Corridor', 545, 0, 300, 90, 8.9, 1000, 130, trail=True)
p.wall_lamp('Ante', 1390, 470, 270, -90, 11.1, 1000, 100, high=0.7, trail=True)
p.post_lamp('First', 2245, 20, 0, 0, 28.9, 2300, 260, trail=True, reach=1000)
p.post_lamp('Stairs', 1912, -2612, LOW, 0, 22.2, 1700, 250, trail=True, reach=1100)
p.post_lamp('Bridge_1', 3560, -2235, LOW, 90, 28.9, 1700, 240, trail=True, reach=1400)
p.post_lamp('Dam_1', 4840, -2030, DAM, 90, 28.9, 2000, 250, trail=True, reach=1500)
p.post_lamp('Dam_2', 4900, -4690, BRIDGE, 90, 28.9, 1400, 250, trail=True, reach=1500)
p.post_lamp('Bridge_Load', 3470, -4668, BRIDGE, 90, 24, 2400, 260, color=PALE)       # behind whoever watches the load come down
p.wall_lamp('Bridge_2', WEST + 5, -4830, BRIDGE + 250, 0, light=False, length=130, color=PALE)
p.wall_lamp('Gallery_0', GX0 + 5, -2430, PIT + 260, 0, 17.8, 1600, 150, trail=True, reach=1000)
p.wall_lamp('Gallery_1', GX0 + 5, -4380, PIT + 260, 0, 17.8, 1600, 150, trail=True, reach=1000)
p.wall_lamp('Gallery_Foot', GX1 - 5, -1790, BRIDGE + 255, 180, light=False, length=130, trail=True, reach=900)          # at the foot of the stairs
p.wall_lamp('Gallery_2', GX1 - 5, -2430, BRIDGE + 250, 180, light=False, length=130, trail=True, reach=900)
p.wall_lamp('Window', WEST + 5, -3550, BRIDGE + 520, 0, 42, 2300, 300, high=1.4, gap=50, color=PALE)       # above the long window, onto the load and the sole it strikes
p.wall_lamp('Pit', WEST + 5, -5640, PIT + 280, 0, 11, 1900, 130, color=PALE)
p.post_lamp('Land', 3870, -5060, LAND, 0, 28.9, 2000, 250, trail=True, reach=1600)
p.post_lamp('Stairs_Top', 4585, -6095, LAND, 0, 20, 1500, 250, trail=True, reach=1500)
p.wall_lamp('Exit', 2000, SOUTH + 5, HIGH + 402, 90, 10, 1500, 150, color=PALE)
p.wall_lamp('Slot', 2450, SOUTH + 5, HIGH + 402, 90, 20, 1400, 260, high=1.2, gap=60, color=PALE)       # onto the rope and the pulley, that is what the lever moves
p.wall_lamp('Stairs_Wall', 3860, SOUTH + 60, LAND + 500, 90, 17.8, 900, 100, high=0.7, trail=True, reach=1000)          # onto the steps
p.post_lamp('Top', 3395, -6070, HIGH, 0, 24.4, 1900, 250, trail=True, reach=1100)

# --- Sound --------------------------------------------------------------------------------------------------------------------------------------------------------------

CLAW = L('Weights_Claw_0')                  # its way takes 0.3 s. What is linked with open_at_start falls silent with it, and the rest was always there but can only be heard then
p.link(p.sound('Weights_Works', heard('Works_Loop', 'Rumble_Loop'), CX, CY, SOLE, 0.8, 9000, 0.85, open_at_start=True, closed_volume=0.0), door=CLAW)
p.link(p.sound('Weights_Chains', heard('Chains_Loop', 'Weight_Loop'), CX, CY - 545, RING, 0.45, 2600, 0.9, open_at_start=True, closed_volume=0.0), door=CLAW)
p.link(p.sound('Weights_Slot', 'Wind_Loop', 2450, SOUTH + 20, 2850, 0.5, 3200, 0.75, closed_volume=0.04), door=CLAW)
p.link(p.sound('Weights_Deep', 'Cavern_Loop', 2700, -3400, -1500, 0.55, 9000, 0.7, closed_volume=0.2), door=CLAW)
p.sound('Weights_Gallery', 'Hum_Loop', 880, -3300, BRIDGE + 700, 0.3, 2600, 0.7)

# --- Zones ------------------------------------------------------------------------------------------------------------------------------------------------------------------

p.here(-20, WEST - 60, -230, 560, -100, 700, 'weights entry', without=('deep',))
p.here(GX0 - 80, WEST - 60, GY0 - 80, GY1 + 80, BRIDGE - 100, GTOP + 100, 'weights gallery', without=('deep',))
p.here(WEST - 60, EAST + 100, SOUTH - 500, NORTH + 60, BOTTOM - 100, TOP, 'weights hall', without=('deep',))
p.here(HOIST1[0] - 300, EAST + 100, -6750, -4850, HIGH + 250, TOP, 'weights hoist')             # from the hoist one looks out of the window, and far out there stands `deep`
AIR = dict(fog_density=0.006, fog_color=(0.0100, 0.0130, 0.0165), fog_glow=(0.030, 0.042, 0.056), ambient_intensity=0.07, ambient_color=(180, 205, 240), sun_intensity=0.06, sun_color=(205, 225, 255))
p.mood('Hall', WEST - 40, EAST + 60, SOUTH - 60, NORTH + 40, BOTTOM - 60, TOP, **AIR, second_fog_density=1.0, second_fog_height_falloff=1.0, second_fog_height_offset=-6000.0)
p.mood('Entry', 0, WEST - 100, -210, 540, -60, 480, priority=1, blend=2.0, **{**AIR, 'fog_density': 0.004})
p.mood('Gallery', GX0 - 60, GX1 + 60, GY0 - 60, GY1 + 60, BRIDGE - 60, GTOP, priority=1, blend=2.0, **{**AIR, 'fog_density': 0.005})
# Where a fall leads: always to the last floor before it, never across a gap that was missed. Around weights 3 and 4 there is no zone, there it is Sphere_Pit
p.fall_zone('Fall_Weights_1', WEST, EAST, -3100, NORTH, BOTTOM, -1250, (1820, -2420, LOW), 0)
p.fall_zone('Fall_Weights_1_Up', 3500, 4279, -2850, -1700, -1249, -250, (1820, -2420, LOW), 0)           # from weight 1 to the leaning wall
p.fall_zone('Fall_Weights_2', 3500, EAST, -4150, -2851, -1249, -250, (4640, -2300, DAM), -90)
p.fall_zone('Fall_Weights_2_Side', 4280, EAST, -2850, -1700, -1249, -250, (4640, -2300, DAM), -90)
p.fall_zone('Fall_Weights_Bridge', WEST, EAST, -4860, -4151, -1300, 0, (5000, -4400, BRIDGE), 180)
p.fall_zone('Fall_Weights_Land', 3700, 4800, SOUTH, -4870, 1500, 2650, (3720, -6000, LAND), -90)
p.fall_zone('Fall_Weights_Window', 3700, EAST + 60, SOUTH, -4700, 2651, SILL - 100, (EAST + 160, -6080, SILL), 185)           # from the window or the hoist
p.fall_zone('Fall_Weights_Top', WEST, 3399, SOUTH, -5900, 1900, 3150, (3100, -6300, HIGH), 180)
p.fall_zone('Fall_Weights_Pier', 2300, 3399, -5899, -4160, 2150, 3150, (3100, -6300, HIGH), 180)
p.fall_zone('Fall_Weights_Shaft', 2100, 3900, -4159, -3101, 2201, 3150, (3100, -6300, HIGH), 180)        # the upper pier while the lift is below
p.fall_zone('Fall_Weights_Lift', 2100, 3499, -4150, -3101, -3100, 2200, (CX, 260, 0), -90)

# --- Route ----------------------------------------------------------------------------------------------------------------------------------------------------------------------

p.go('walk', 300, 0, 0)
p.go('walk', 1240, 0, 0)
p.go('shot', '01_Slit', 0, 0)
p.go('walk', 1260, 330, 0)
p.go('walk', 1720, 330, 0)
p.go('shot', '02_FirstView', -62, 4)
p.go('walk', 1800, -120, 0)
p.go('expect', 'Sphere_Weights')
p.go('walk', 2200, -170, 0)
p.go('arrive', 'Weights_Load_Step', 1)
p.go('shot', '03_LoadUp', -72, 12)
p.go('walk', 2092, -205, 0)
p.go('carry', 'Loose_Weights_Spanner', 2080, -246, 118)
p.go('walk', 2226, -215, 0)
p.go('throw', 'Loose_Weights_Stone_1', -90, 6, 3)
p.go('walk', 1800, -320, 0)
p.go('walk', 1800, -1190, -500)
p.go('walk', 1800, -1420, -500)
p.go('walk', 1800, -2290, LOW)
p.go('walk', 1830, -2400, LOW)
p.go('walk', 2550, -2400, LOW)
p.go('shot', '04_Weight1', -4, 14)
p.go('walk', 3500, -2400, LOW)
p.go('arrive', 'Weight_1', 0)
p.go('jump', 3618, -2400, 3880, -2400, LOW)
p.go('walk', 4140, -2400)
p.go('arrive', 'Weight_1', 1)
p.go('jump', 4176, -2400, 4440, -2400, DAM)
p.go('walk', 4640, -2600, DAM)
p.go('shot', '05_Slanted', -78, 8)
p.go('walk', 4640, -2760, DAM)
p.go('arrive', 'Weight_2', 0)
p.go('jump', 4640, -2816, 4640, -3120, DAM)
p.go('walk', 4640, -3300)
p.go('ride', 'Weight_2', 0.6, '06_OnTheWall', 200, 0)
p.go('arrive', 'Weight_2', 1)
p.go('jump', 4990, -3744, 4990, -4060, BRIDGE)
p.go('walk', 4990, -4400, BRIDGE)
p.go('walk', 4600, -4500, BRIDGE)
p.go('walk', 3050, -4500, BRIDGE)
p.go('arrive', 'Weights_Load_Step', 0)
p.go('shot', '07_Strike', 92, 8)
p.go('walk', 1640, -4500, BRIDGE)
p.go('walk', 1290, -4480, BRIDGE)
p.go('walk', 1290, -3550, BRIDGE)
p.go('shot', '08_Window', 0, 0)
p.go('walk', 1290, -2050, BRIDGE)
p.go('walk', 1385, -1880, BRIDGE)
p.go('walk', 1390, -1660, BRIDGE)
p.go('walk', 440, -1660, PIT)
p.go('walk', 460, -1950, PIT)
p.go('walk', 460, -2300, PIT)
p.go('shot', '09_Gallery', -78, -6)
p.go('walk', 460, -4980, PIT)
p.go('walk', 620, -5180, PIT)
p.go('walk', 1350, -5080, PIT)
p.go('walk', 1810, -5060, PIT)
p.go('shot', '10_Pit', 38, -24)
p.go('walk', 1800, -5360, PIT)
p.go('expect', 'Sphere_Pit')
p.go('arrive', 'Weight_3', 0)
p.go('jump', 1926, -5360, 2250, -5360, PIT)
p.go('walk', 2540, -5360)
p.go('arrive', 'Weight_3', 1)
p.go('jump', 2582, -5360, 2990, -5360, PIT + RISE)
p.go('walk', 3270, -5360)
p.go('ride', 'Weight_4', 0.5, '11_AboveThePit', 28, -36)
p.go('arrive', 'Weight_4', 1)
p.go('jump', 3336, -5360, 3660, -5360, LAND)
p.go('walk', 3720, -5700, LAND)
p.go('walk', 3720, -6215, LAND)
p.go('walk', 4445, -6215, LAND)
p.go('walk', 4445, -6545, LAND)
p.go('expect', 'Sphere_Balance')
p.go('walk', 3390, -6545, HIGH)
p.go('walk', 3200, -6250, HIGH)
p.go('walk', 2655, -6180, HIGH)
p.go('shot', '12_Slot', -112, -18)
p.go('use', 'Lever_Weights')
p.go('sleep', 4.5)
p.go('walk', 3100, -6190, HIGH)
p.go('walk', 3290, -6085, HIGH)
p.go('arrive', 'Weight_4', 0)           # out of the way
p.go('shot', '13_Quiet', 97, -33)
p.go('walk', 3100, -6190, HIGH)
p.go('walk', 2740, -6170, HIGH)
p.go('walk', 2740, -5960, HIGH)
p.go('walk', 2740, -4240, HIGH)
p.go('shot', '14_LookingBack', -98, -20)
p.go('walk', 2740, -3950, HIGH)
p.go('walk', 2668, -3700, HIGH)
p.go('use', 'Button_Weight_Lift')
p.go('walk', 2820, -3700)               # towards the middle while it goes down
p.go('ride', 'Weight_Lift', 0.55, '15_Down', -58, 2)
p.go('wait', 'Weight_Lift', 1)
p.go('walk', 2900, -3300, 0)
p.go('walk', CX, -3000, 0)
p.go('walk', CX, 250, 0)
p.go('shot', '16_FromTheLedge', -90, 6)
p.go('walk', CX, -3000, 0)
p.go('walk', 2900, -3300, 0)
p.go('walk', 2668, -3700, 0)
p.go('use', 'Button_Weight_Lift')
p.go('wait', 'Weight_Lift', 0)
p.go('walk', 2740, -3950, HIGH)
p.go('walk', 2740, -6100, HIGH)
p.go('walk', 2000, -6130, HIGH)
p.go('walk', 2000, -6560, HIGH)

p.reflection('Weights_Entry', 1280, 160, 220, 700)
p.reflection('Weights_Hall', 2700, -1500, 300, 4200)
p.reflection('Weights_Top', 2700, -5600, HIGH + 250, 2600)
p.reflection('Weights_Gallery', 880, -3500, PIT + 220, 2300)
p.bench('418_Weights', 1720, 200, 165, -62, 4)
p.bench('419_Load', 3050, -4500, BRIDGE + 165, 92, 6)
p.bench('420_Gallery', 460, -2100, PIT + 165, -78, -6)
p.bench('421_Pit', 1840, -5360, PIT + 165, 12, -12)
p.bench('466_WindowBelow', 3050, -4500, BRIDGE + 165, -18, 52)
p.bench('422_Top', 2700, -5000, HIGH + 165, 60, -30)
RESULT = p.finish()
# Red is what moves: the loads, and everything that the lever sets going
RESULT['look'] = works_look.dress(p, works_look.WEIGHTS, {**{name: works_look.LOAD for name in ('Weight_1', 'Weight_2', 'Weight_3', 'Weight_4', 'Weights_Load')},
                                                          **{name: works_look.LOAD_BLOCK for name in ('Weights_Rope', 'Weights_Bolt', 'Weights_Gate', 'Weights_Rope_Jaw_-1', 'Weights_Rope_Jaw_1', 'Weights_Lever_Rod', 'Weights_Lever_Fork_0', 'Weights_Lever_Fork_1')}})
