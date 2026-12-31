"""Stratum 2, the hall of the leaning walls: 114 m long and 60 m high, and both walls lean to the same side by 30 degrees. Buttresses between them hold it, and they are
the stairs. One thing hangs straight: a plumb bob of 8 m, over a row of older marks. There is power for one thing only, for the bridge or for the lift.
Units are cm, own coordinates.

  0       entrance, ledge on the overhanging wall (+Y), first buttress down
  -850    ledge on the lower wall (-Y), jump     -1350  bridge across, ledge with a jump, second buttress
  -2200   past the round gate, bridge back across, ledge with a jump and a hanging piece, third buttress
  -3050   into the lower wall and down inside it
  -4050   deck with the switch plate, the bridge that slides out, the far side with the plumb bob and the second handle, the lift
  -410    station with the last lever. From there down two steps to -850 and the known way to the gate at -2200, now open. Exit (11800, -3000, -2200)
  -5050   floor of the hall, stairs from the deck, Door_Loop. The last lever opens it: behind it a tunnel leads to the foot of the shaft, see place_descent.py

The window: beside the ledge at -1350 two panels are missing in the leaning wall. A block of 135 x 75 m hangs right behind the hole. After the last lever it goes down on its
ropes while the player comes across the bridge, and behind it lies the space of place_deep.py, the one from the long lift, only 170 m deeper.

Power: "start" is how it is at the beginning, B is fed. Everything that shows a state is a mover, also light: it jumps far into the rock when it is off. So all of it is
saved, and nothing depends on a timer: what comes a little later waits out of sight in a slow part of its way.

Light: a dim green-grey is always there, enough to see that everything leans. Warm light is power, it is only in the cables, and each lever lights its own line. At the end of
the next buttress or bridge there is always a lamp, that is the way. The last lever brings the cold lamps.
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
import works_look
importlib.reload(place_lib)
importlib.reload(rp)
importlib.reload(works_look)
from place_lib import ACT, CLIP, COLD, WARM, L

p = place_lib.Place('board')
r = p.rng

# --- Numbers --------------------------------------------------------------------------------------------------------

LEAN = 30.0                                 # degrees from upright
C, S, T = math.cos(math.radians(LEAN)), math.sin(math.radians(LEAN)), math.tan(math.radians(LEAN))
WEST, EAST, FLOOR = 100, 11500, -5050
SPAN = 2600                                 # from wall to wall, level
ROW, ROWS = 998 * C, 7                      # height of a row of panels
TOP = FLOOR + ROW * ROWS                    # ceiling, 1000
COLUMN = 950.0
WIDE = 480                                  # of the ledges below the overhanging wall. It bends down over them, so half a meter of it is lost for the head
PROP = 130.0                                # height from the foot of a buttress to where one steps on it
BASE_END = 48.0                             # length of SM_Board_Base_End_L and _R

L1, L2, L3, L4, DECK, STATION = -850, -1350, -2200, -3050, -4050, -410
P1, P2, P3 = 3000, 9400, 4400               # x of the buttresses that are the way
CROSS1, CROSS2 = 7100, 8920                 # x of the bridges across

PLATE_X, PLATE_Y = 3300, 1100               # the switch plate faces -X
A_Y, B_Y, C_Y = PLATE_Y + 280, PLATE_Y, PLATE_Y - 280
UP, DOWN = 150, 100                         # height of a handle above the floor
FAR_X, FAR_Y = 6600, 1750                   # the second handle for B
WIRE = DECK + 388                           # height of the thick cables at the plate

WINDOW = 6750, 8650, L2 + 50, -729          # x0, x1, z0, z1 of the hole in the overhanging wall: two panels, but their lowest part stays as a parapet
LOAD_X, LOAD_Y, LOAD_Z = 7700, 5560, -3400  # the block behind it: middle, back, bottom. Its face hangs 120 cm in front of the edge of the floor, which reaches further out than the ledge
LOAD_HIGH = 7500                            # and how tall it is
LOAD_WAY, LOAD_SPEED = -16500, 250          # after 27 s its upper edge is below the parapet. One needs 9 s to get there, so it still fills the whole view then

LANE = 1530, 1870                           # y of the bridge
EDGE, SHORE = 3450, 5150                    # x of the gap
BRIDGE_Z, BRIDGE_WAY, BRIDGE_SPEED = DECK - 32, SHORE - EDGE, 200
LIFT_X, LIFT_OUT, LIFT_SPEED = 8300, 400, 170       # LIFT_OUT: from the wall to its middle
PLUMB = 5950, 1000, DECK + 140
GATE_X, GATE_Y = 10300, -600


def lower(z):
    """y of the wall at -Y. It leans back, one could slide down on it."""
    return -2000 - T * z


def upper(z):
    """y of the wall at +Y, which leans over the hall."""
    return lower(z) + SPAN


def heard(name, instead):
    """A sound that may not be there yet."""
    return name if place_lib.lib.does_asset_exist(f'/Game/Stratum/Sounds/S_{name}') else instead


def pieces(a, b, longest=1100):
    """Where the 10 m pieces of something straight between two points go: (x, y, z, yaw, pitch, scale along it)"""
    long = math.dist(a, b)
    n = max(1, math.ceil(long / longest))
    yaw, pitch = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), math.degrees(math.atan2(b[2] - a[2], math.dist(a[:2], b[:2])))
    return [(*(a[k] + (b[k] - a[k]) * i / n for k in range(3)), yaw, pitch, long / n / 1000) for i in range(n)]


def wire(group, a, b, thick=1.0):
    for x, y, z, yaw, pitch, long in pieces(a, b, 1500):
        p.add(group, 'SM_Cable', x, y, z, yaw=yaw, pitch=pitch, scale=(long, thick, thick))


RODS, SHELVES = [], []                      # they are hung up at the end, when it is known which ledge is above which


def rod(group, x, y, z, wide=8):
    """Hangs something at (x, y, z) from what is above it: a ledge, the overhanging wall or the ceiling."""
    RODS.append((group, x, y, z, wide))


def hang_rods():
    for group, x, y, z, wide in RODS:
        end = min((600 - y) / T, TOP)
        above = [s[4] for s in SHELVES if s[0] < x < s[1] and s[2] < y < s[3] and z + 100 < s[4] < end]
        if above:                           # not through it, one walks there
            end = min(above) - 40
            p.block(group, x - 17, x + 17, y - 17, y + 17, end - 7, end + 1, collide=False)
        elif end < TOP:
            p.add(group, 'SM_Block', x, y - 4 * C, end - 4 * S, yaw=-90, pitch=-LEAN, scale=(0.14, 0.44, 0.44))
        else:
            p.block(group, x - 24, x + 24, y - 24, y + 24, TOP - 14, TOP + 5, collide=False)
        p.block(group, x - wide / 2, x + wide / 2, y - wide / 2, y + wide / 2, z, end + (1 if above else 12))


def strut(group, x, y, z, wide=34, thick=30):
    """Carries something at (x, y, z), square to the lower wall like the buttresses."""
    long = (y - lower(z)) / (C + T * S) + 12
    p.turned(group, x, y - long * C / 2, z - long * S / 2, long, wide, thick, 90, LEAN, collide=False)
    p.add(group, 'SM_Block', x, y - (long - 16) * C + thick / 2 * S, z - (long - 16) * S - thick / 2 * C, yaw=90, pitch=LEAN, scale=(0.12, wide / 100 + 0.36, thick / 100 + 0.4))


def ledge(group, side, x0, x1, z, wide, rails=(), hold=None, every=460):
    """A ledge on one of the leaning walls. On the lower one it rests on short struts, on the other one it hangs. `hold`: where, else at even distances."""
    y0, y1 = (lower(z) - 24, lower(z) + wide) if side == 'low' else (upper(z) - wide, upper(z) + 24)
    p.block(group, x0, x1, y0, y1, z - 40, z)
    if side == 'high':
        SHELVES.append((x0, x1, y0, y1, z))
    out = 1 if side == 'low' else -1
    edge = y1 if out > 0 else y0
    p.block(group, x0 + 5, x1 - 5, *sorted((edge - out * 14, edge - out * 52)), z - 72, z - 39)
    n = max(1, round((x1 - x0 - 90) / every))
    for x in hold if hold is not None else [x0 + 45 + (x1 - x0 - 90) * i / n for i in range(n + 1)]:
        if side == 'low':
            strut(f'{group}/Hold', x, edge - 58, z - 41)
        else:
            rod(f'{group}/Hold', x, edge + 12, z - 60)
            p.block(f'{group}/Hold', x - 11, x + 11, y0 + 8, y1, z - 66, z - 39.5, collide=False)
    for a, b in rails:
        p.rail(f'{group}/Rail', a, edge - out * 9, b, edge - out * 9, z)


def base(side, x0, x1, z, skip=(), ends='LR'):
    """A low base along the foot of a leaning wall: courses, anchors and slabs of the panels are cut by the floor in the middle. `skip`: (from, to, ends) where something goes through.
    `ends`: L and R where it ends in the open, else it goes on into what stands there. Low enough to step on, so it is in nobody's way."""
    free, at, first = [], x0, 'L' in ends
    for a, b, open_ends in sorted(skip):
        free.append((at, a, first, open_ends))
        at, first = b, open_ends
    free.append((at, x1, first, 'R' in ends))
    foot, yaw = (lower(z), 0) if side == 'low' else (upper(z), 180)
    for a, b, left, right in free:
        for on, x, name in ((left, a + BASE_END, 'L' if yaw == 0 else 'R'), (right, b - BASE_END, 'R' if yaw == 0 else 'L')):
            if on:
                p.add('Walls/Base', f'SM_Board_Base_End_{name}', x, foot, z, yaw=yaw, collide=True)
        a, b = a + BASE_END * left, b - BASE_END * right
        n = max(1, round((b - a) / 340))
        for i in range(n):
            p.add('Walls/Base', 'SM_Board_Base', a + (b - a) * (i + 0.5) / n, foot, z, yaw=yaw, scale=((b - a) / n / 340, 1, 1), collide=True)


def broken(group, x, y0, y1, z, out):
    """Bent iron that sticks out of an edge where a piece is gone."""
    for i in range(int((y1 - y0) / 62)):
        long = r.uniform(18, 52)
        p.turned(group, x + out * (long / 2 - 6), y0 + 34 + 62 * i + r.uniform(-9, 9), z - r.uniform(12, 30), long, 2.4, 2.4, r.uniform(-14, 14), r.uniform(-24, 8), collide=False)


def cut(x0, x1, z0, z1, hx0, hx1, hz0, hz1):
    """Plain wall in the plane of the lower wall instead of panels, with a hole in it."""
    for a, b, c, d in ((x0, hx0, z0, z1), (hx1, x1, z0, z1), (hx0, hx1, z0, hz0), (hx0, hx1, hz1, z1)):
        if b - a > 1 and d - c > 1:
            m = (c + d) / 2
            p.add('Walls/Cut', 'SM_Block', (a + b) / 2, lower(m) - 50 * C, m - 50 * S, yaw=90, pitch=LEAN, scale=(1, (b - a) / 100, (d - c) / C / 100), collide=True)


def slab(x0, x1, z0, z1, thick=100, back=0.0, group='Window/Edge'):
    """Plain wall in the plane of the overhanging wall, or `back` cm behind it"""
    m, out = (z0 + z1) / 2, back + thick / 2
    p.add(group, 'SM_Block', (x0 + x1) / 2, upper(m) + out * C, m + out * S, yaw=-90, pitch=-LEAN, scale=(thick / 100, (x1 - x0) / 100, (z1 - z0) / C / 100), collide=True)


def buttress(x, foot, group='Props'):
    """`foot`: height where its walking line meets the lower wall. It ends 1126 higher at the other one."""
    p.add(group, 'SM_Board_Prop', x, lower(foot), foot, yaw=90, pitch=LEAN, collide=True)


# --- 1. The hall ------------------------------------------------------------------------------------------------------

HOLES = {(1, 2), (2, 2), (2, 3), (0, 2), (3, 10), (3, 11)}      # (row, column) of the lower wall that are cut below
OPEN = {(4, 7), (4, 8)}                                         # and of the overhanging one, for the window
for k in range(ROWS):
    for i in range(12):
        x, z = WEST + COLUMN * (i + 0.5), FLOOR + ROW * k
        if (k, i) not in HOLES:
            p.add('Walls/Low', r.choice(('SM_Board_Panel', 'SM_Board_Panel', 'SM_Wall_Works_A')), x, lower(z), z, yaw=90, pitch=LEAN, scale=(1, COLUMN / 1000, 0.998), collide=True)
        kind = r.choice(('SM_Board_Panel', 'SM_Wall_Works_B', 'SM_Wall_Works_A'))        # also where there is none, or everything after it would change
        if (k, i) not in OPEN:
            p.add('Walls/High', kind, x, upper(z), z, yaw=-90, pitch=-LEAN, scale=(1, COLUMN / 1000, 0.998), collide=True)
row = [FLOOR + ROW * k for k in range(ROWS + 1)]
cut(2000, 3900, row[2], row[3], 2740, 3060, L4 - 6, L4 + 315)
cut(2000, 2950, row[1], row[2], 2640, 2960, DECK - 6, DECK + 315)
cut(2000, 2950, row[0], row[1], 2020, 2380, row[0], FLOOR + 330)
cut(9600, 11500, row[3], row[4], 9950, 10640, L3 - 6, L3 + 515)

# The window. The wall leans over the ledge, so the hole reaches over the player's head. Its edge is plain and straight:
# what moves behind it needs something quiet to pass by
x0, x1, z0, z1 = WINDOW
slab(x0, x1, FLOOR + ROW * 4, z0)
slab(x0 - 4, x1 + 4, z1 - 44, z1 + 3, 118, -26)                                     # a lintel and two jambs, with a steel plate around the hole
slab(x0 + 60, x1 - 60, z1 - 51, z1 - 43, 140, -34, 'Window/Iron')
for side, edge in ((1, x0), (-1, x1)):
    slab(*sorted((edge - side * 3, edge + side * 62)), z0, z1 - 40, 110, -20)
    slab(*sorted((edge + side * 61, edge + side * 69)), z0, z1 - 46, 134, -30, 'Window/Iron')
y, top = upper(z0) + 46, z0 + 26            # two bars on the parapet, and nobody climbs over it
for h in (13, 40):
    p.turned('Window/Rail', (x0 + x1) / 2, y, top + h, x1 - x0 + 10, 5, 5, 0, collide=False)
for i in range(11):
    x = x0 + 45 + (x1 - x0 - 90) * i / 10
    p.turned('Window/Rail', x, y, top + 41, 5, 5, 68, 0, collide=False)
    p.turned('Window/Rail', x, y, top + 3, 22, 18, 4, 90, LEAN, collide=False)                 # a foot on the sloping edge, or it seems to end in the air
    for side in (-6, 6):
        p.turned('Window/Rail', x + side, y - 7 * C, top + 5 - 7 * S, 3.4, 3.4, 3, 90, LEAN, collide=False)
p.block(CLIP, x0 - 10, x1 + 10, upper(z0) + 4, upper(z0) + 18, z0 - 15, L2 + 210)

for k in range(6):                          # the walls at both ends
    z = FLOOR + 1000 * k
    y0, y1 = lower(z + 1000), upper(z)
    for x, yaw in ((WEST, 0), (EAST, 180)):
        if k == 5 and x == WEST:
            for y, wide in ((-1524, 1024), (-2548, 1024)):
                p.add('Walls/Ends', 'SM_Wall_Works_A', x, y + 512, z, yaw=yaw, scale=(1, wide / 1000, 1), collide=True)
            p.block('Walls/Ends', x - 100, x, 500, 640, z, z + 1000)
            for box in ((-500, -120, z, z + 1000), (120, 500, z, z + 1000), (-120, 120, z, 0), (-120, 120, 260, z + 1000)):
                p.block('Walls/Ends', x - 100, x, *box)
            continue
        wide, low = (y1 - y0) / 4, 0
        if k == 3 and x == EAST:            # below its corner the corridor behind the gate goes through
            low = 195
            p.block('Walls/Ends', x, x + 100, lower(z + low) - 10, y1, z, z + low)
        for i in range(4):
            p.add('Walls/Ends', r.choice(('SM_Wall_Works_A', 'SM_Wall_Works_B')), x, y0 + wide * (i + 0.5), z + low, yaw=yaw, scale=(1, wide / 1000, 1 - low / 1000), collide=True)
for x in (0, EAST):
    p.block('Walls/Ends', x, x + 100, -2640, 80, FLOOR + 6000, TOP + 90)
for i in range(16):                         # small enough for the mist, which is worked out per vertex
    x0, x1 = 725 * i, 725 * (i + 1)
    for j in range(4):
        p.block('Floor', x0, x1, 800 + 710 * j, 800 + 710 * (j + 1), FLOOR - 100, FLOOR - (0 if (i * 5 + j * 3) % 7 else 3))
        p.block('Ceiling', x0, x1, -2700 + 710 * j, -2700 + 710 * (j + 1), TOP, TOP + 100, collide=False)
for y, z0, z1, x in ((-150, 0, 276, 110), (150, 0, 276, 110)):              # the frame of the entrance
    p.block('Walls/Frame', 90, x + 22, y - 30, y + 30, z0, z1 + 24)
p.block('Walls/Frame', 90, 128, -180, 180, 276, 330)

# The buttresses. Those that are the way first, the others keep clear of everything
for x, z in ((P1, L1), (P2, L3), (P3, L4)):
    buttress(x, z - PROP)
OTHERS = [(1500, -1500), (1640, -330), (2300, -2500), (4720, -300), (5560, -180), (7600, -180), (8940, -330), (10500, -330), (10800, -1200), (1000, -3500), (5300, -4900), (7500, -4870), (9600, -3300),
          (10700, -3300), (9600, -4500), (10700, -4500), (4350, -4900), (5650, -1750), (1000, -2350), (7110, -2650)]
for x, z in OTHERS:
    buttress(x, z)

# --- 2. The way along the walls, from the entrance down to the deck --------------------------------------------------------

p.block('Way/Entry', WEST - 5, 900, -260, 624, -40, 0)
for y in (-190, 60, 330):
    p.add('Way/Entry', 'SM_Works_Bracket', WEST, y, -40)
p.block('Way/Entry', 886, 899, -255, 150, -66, -39)
for x in (480, 860):
    rod('Way/Entry/Hold', x, -246, -20)
p.rail('Way/Entry/Rail', WEST + 30, -251, 892, -251, 0)
p.rail('Way/Entry/Rail', 891, -251, 891, 152, 0)
ledge('Way/Ledge0', 'high', 895, 2830, 0, 440, rails=((900, 1560), (2060, 2420)), hold=(1090, 1520, 1950, 2380, 2785))       # none where one comes around the corner
ledge('Way/Ledge0', 'high', 2835, 3330, 0, 337, hold=(3190, 3310))         # none where one steps onto the buttress

ledge('Way/Ledge1', 'low', 2700, 4000, L1, 360, rails=((3240, 3640),))
broken('Way/Ledge1', 4000, lower(L1), lower(L1) + 350, L1, 1)
ledge('Way/Ledge1', 'low', 4280, 4560, L1, 360)
broken('Way/Ledge1', 4280, lower(L1), lower(L1) + 350, L1, -1)
ledge('Way/Ledge1', 'low', 4555, 5302, L1, -lower(L1) - 660)
p.block('Way/Ledge1', 4620, 5250, lower(L1) - 60, -1250, L1 - 2, L1 + 220)       # the step below the station
p.block('Way/Ledge1', 4612, 5256, lower(L1) - 50, -1242, L1 + 186, L1 + 212, collide=False)
p.add('Way/Stairs', 'SM_Stair', 6100, -1015, L2 - 0.5, yaw=180, collide=True)
strut('Way/Stairs', 5700, -900, L2 + 215)

ledge('Way/Ledge2', 'low', 6085, 7420, L2, 361, rails=((6120, 6640),))
for x, z, a in ((CROSS1, L2, 361), (CROSS2, L3, 360)):
    long = (SPAN - a - WIDE + 4) / 2
    for i in range(2):
        p.add('Way/Cross', 'SM_Walkway', x, lower(z) + a - 2 + long * i, z, yaw=90, scale=(long / 1000, 1, 1), collide=True)
for x, y, z in ((CROSS1, 520, L2), (CROSS1, -300, L2), (CROSS2, 1010, L3), (CROSS2, -330, L3)):
    p.block('Way/Cross', x - 222, x + 222, y - 12, y + 12, z - 84, z - 58, collide=False)
    for side in (-212, 212):
        rod('Way/Cross', x + side, y, z - 80)
ledge('Way/Ledge3', 'high', 6880, 8100, L2, WIDE, rails=((7320, 7780),), hold=(7560, 8060))             # the frame at the end of the bridge hangs, too
broken('Way/Ledge3', 8100, upper(L2) - WIDE + 10, upper(L2), L2, 1)
ledge('Way/Ledge3', 'high', 8370, 9230, L2, WIDE, rails=((8620, 8980),))
broken('Way/Ledge3', 8370, upper(L2) - WIDE + 10, upper(L2), L2, -1)
ledge('Way/Ledge3', 'high', 9235, 9580, L2, 337, hold=(9558,))

ledge('Way/Ledge4', 'low', 8700, 9600, L3, 360, hold=(8740, 9190))
ledge('Way/Ledge4', 'low', 9595, 11010, L3, 550, rails=((10700, 11000),))
ledge('Way/Ledge5', 'high', 7600, 9150, L3, WIDE, rails=((7960, 8420),), hold=(7640, 8250))
broken('Way/Ledge5', 7600, upper(L3) - WIDE + 10, upper(L3), L3, -1)
ledge('Way/Ledge5', 'high', 6900, 7320, L3, WIDE)
broken('Way/Ledge5', 7320, upper(L3) - WIDE + 10, upper(L3), L3, 1)
ledge('Way/Ledge5', 'high', 6600, 6905, L3, 740, hold=(6640, 6890))
p.turned('Way/Hanging', 5598, 1330, L3 - 40, 4, 4, 2, 0, collide=False)
p.add('Way/Hanging', 'SM_Walkway_Open', 5615, 1330, L3 - 26, pitch=-1.0, scale=(0.97, 1, 1), collide=True)          # what is left between them hangs a little lower
for x in (5680, 6520):
    for y in (1146, 1514):
        rod('Way/Hanging', x, y, L3 - 70)
    p.block('Way/Hanging', x - 9, x + 9, 1136, 1524, L3 - 100, L3 - 82, collide=False)
broken('Way/Hanging', 6600, 1140, 1840, L3, -1)
broken('Way/Hanging', 5600, 1140, 1840, L3, 1)
ledge('Way/Ledge5', 'high', 5295, 5600, L3, 740, hold=(5310, 5560))
ledge('Way/Ledge5', 'high', 4580, 5300, L3, WIDE, rails=((4880, 5200),))
ledge('Way/Ledge5', 'high', 4225, 4585, L3, 337, hold=(4242,))
ledge('Way/Ledge6', 'low', 2590, 4600, L4, 360, rails=((3300, 3960),))

def passes(x):
    """The foot of a buttress on the ledge below the upper wall: the base goes on right up to it. On the lower wall it stands more than half a meter below the floor."""
    return x - 131, x + 131, False


base('high', 150, 3326, 0, [passes(P1)], 'R')
base('low', 2704, 3996, L1)
base('low', 4284, 4612, L1, ends='L')       # then comes the step below the station
base('low', 6108, 7416, L2)
base('high', 8730, 9576, L2, [passes(P2)])
base('low', 8704, 9604, L3, ends='L')       # then the front of the gate
base('high', 7604, 9146, L3)
base('high', 6604, 7316, L3)
base('high', 4229, 5596, L3, [passes(P3)])
base('low', 2594, 4596, L4, [(2700, 3100, True)])

# --- 3. Inside the lower wall: tight and steep, and out onto the deck --------------------------------------------------------------

G = 'Inside'
for box in ((2600, 3100, -1130, lower(L4) + 4, L4 - 40, L4), (2600, 3100, -1130, -205, L4 + 260, L4 + 340), (2700, 2780, -712, -209, L4 - 4, L4 + 262), (3020, 3100, -1130, -209, L4 - 4, L4 + 262),
            (2600, 3022, -1130, -1050, L4 - 4, L4 + 262),                                                                               # the upper corridor
            (1320, 1400, -1130, -330, DECK - 80, DECK + 500), (1290, 1320, -1130, -330, DECK + 400, L4 + 340), (1320, 2602, -1130, -1050, DECK - 80, L4 + 340), (1320, 2602, -410, -330, DECK - 80, L4 + 340),
            (1320, 2602, -1130, -330, L4 + 260, L4 + 340), (2600, 2680, -1130, -710, DECK - 80, L4 - 2), (2600, 2680, -712, -330, DECK + 260, L4 + 260),  # the shaft with the stairs
            (1800, 2782, -750, -710, DECK - 2, L4 + 262), (1400, 1800, -1050, -410, DECK - 2, DECK + 500), (1800, 2600, -1050, -750, DECK - 2, DECK + 497),
            (1320, 3000, -790, lower(DECK), DECK - 80, DECK), (2600, 3000, -790, lower(DECK) + 34, DECK + 260, DECK + 340), (2600, 2680, -412, lower(DECK) + 30, DECK - 2, DECK + 262),
            (2920, 3000, -790, lower(DECK) + 30, DECK - 2, DECK + 262), (2680, 2922, -790, -710, DECK - 2, DECK + 262)):                                 # the lower corridor
    p.block(G, *box)
p.add(G, 'SM_Stair', 1800, -900, DECK + 499.5, collide=True)
p.add(G, 'SM_Stair', 2600, -560, DECK - 0.5, yaw=180, collide=True)
# The wall at the end of the first stairs is torn from top to bottom, with light behind it. Somebody put plates over it and counted: the hall is still leaning over
steps = 16
high = (L4 + 262 - DECK - 499) / steps
torn = []
for k in range(steps):
    middle, gap = -820 + 26 * math.sin(1.9 * k) + 15 * math.sin(0.7 * k + 1) + r.uniform(-7, 7), 4 + 1.4 * k
    torn.append((middle, gap))
    z = DECK + 499 + high * k
    p.block('Inside/Torn', 1366, 1400, -1130, middle - gap / 2, z, z + high)
    p.block('Inside/Torn', 1370, 1405, middle + gap / 2, -330, z, z + high)
for y0, y1 in ((-1130, -900), (-740, -330)):
    p.block('Inside/Torn', 1318, 1368, y0, y1, DECK + 499, L4 + 262)
p.add('Light', 'SM_LightStrip_Warm', 1325.5, -820, DECK + 499 + high * steps / 2, roll=90, scale=(1, 1.75, 3.7))
for i, k in enumerate((14, 11, 8, 5, 2)):   # the oldest one is at the top. Only the last one still holds
    middle, gap = torn[k]
    z = DECK + 499 + high * (k + 0.5)
    for side in (-1, 1):
        p.add('Inside/Torn', 'SM_Block', 1401 if side < 0 else 1406, middle + side * (gap / 2 + 9.5), z + side * (4 - i) * 0.7, roll=side * (4 - i) * 2.2, scale=(0.026, 0.19, 0.13))
    if i == 4:
        p.block('Inside/Torn', 1399, 1408.5, middle - 16, middle + 16, z - 6, z + 6, collide=False)
    for n in range(i + 1):
        p.block('Inside/Torn', 1398, 1401, middle - 46 - 6 * n, middle - 43.5 - 6 * n, z - 8, z + 8, collide=False)
for k in range(3):                          # pipes under the ceiling
    wire('Inside/Pipes', (2688 + 9 * k, -712, DECK + 255.5), (2688 + 9 * k, lower(DECK) + 20, DECK + 255.5), 0.7)
    wire('Inside/Pipes', (3010 - 9 * k, -1052, L4 + 255.5), (3010 - 9 * k, -215, L4 + 255.5), 0.7)
for x, y, z in ((2697, lower(DECK) + 18, DECK), (3001, -219, L4)):       # they end in a box where the corridor ends
    p.block('Inside/Pipes', x - 19, x + 19, y - 9, y + 9, z + 244, z + 261, collide=False)
p.rows('Inside/Things', rp.thing('SM_Notches', 2680, -40, DECK + 134))

# --- 4. The deck with the switch plate ---------------------------------------------------------------------------------------

WALL = lower(DECK)
G = 'Deck'
p.block(G, 1200, EDGE, WALL - 24, LANE[0], DECK - 40, DECK)
p.block(G, 1200, EDGE, LANE[0] - 1, LANE[1] + 1, DECK - 25, DECK)           # thin, the bridge slides below it
p.block(G, 1200, EDGE, LANE[1], 1902, DECK - 40, DECK)
for x in (1212, 2300, EDGE - 12):                                           # beams below the bridge carry the thin part
    p.block(G, x - 11, x + 11, 1404, 1902, DECK - 136, DECK - 104)
    p.block(G, x - 11, x + 11, 1886, 1902, DECK - 106, DECK - 38)
    p.block(G, x - 11, x + 11, 1484, 1500, DECK - 106, DECK - 38)
    rod(G + '/Hold', x, 1894, DECK - 130, 12)
for x in (1260, 1900, 2620, 3380):
    strut(G + '/Hold', x, 1440, DECK - 137, 46, 40)
    p.block(G, x - 20, x + 20, 420, 1470, DECK - 138, DECK - 39, collide=False)
p.block(G, 1210, EDGE - 10, 1380, 1420, DECK - 100, DECK - 39.5, collide=False)
for a in ((1209, 345, 1209, 742), (1209, 1058, 1209, 1893), (1209, 1893, 3290, 1893), (EDGE - 9, 345, EDGE - 9, 1522)):
    p.rail(G + '/Rail', *a, DECK)
p.block(G + '/Post', 2510, 2550, 575, 705, DECK - 5, DECK + 215)
p.sphere('Sphere_Leaning', WEST, 335, 0, 0, view=0, touch=560)          # the furthest way through the door passes it at 430. Right behind the entrance, before the first narrow way over the depth. The way on is the same before and after the lever
p.sphere('Sphere_Board', 2550, 640, DECK, 0, view=42, later=[(L('Lever_Supply'), 60)])

p.add('Plate', 'SM_Board_Plate', PLATE_X, PLATE_Y, DECK, yaw=180, collide=True)
for y in (C_Y, B_Y, A_Y):                                                    # the thick cables leave its back, the thin ones come in at the top
    p.add('Plate', 'SM_Board_Insulator', PLATE_X + 4, y, DECK + 430, collide=True)
p.block(CLIP, PLATE_X - 30, PLATE_X + 60, C_Y - 110, A_Y + 110, DECK + 430, DECK + 590)     # who jumps onto it from above would be stuck between them

# --- 5. What the power does ----------------------------------------------------------------------------------------------------------

SLIDE = dict(sounds=None, start_sound='Chain_Tighten', stop_sound='Crank_Latch', sound_radius=1600.0, acceleration=160.0)
COVER = dict(sounds=None, start_sound='Weight_Start', stop_sound='Weight_Stop', sound_radius=2500.0, acceleration=120.0)


def handle(label, y, x, fed, rows):
    """A lever on a carriage. It is down while its line is fed. Pulling one pulls the other one up, the chain between them runs over a wheel in the box above."""
    z = DECK + (DOWN if fed else UP)
    slide = p.mover(f'Board_Slide_{label[6:]}', 'SM_Board_Slide', x, y, z, (0, 0, UP - DOWN if fed else DOWN - UP), 70, 180, **SLIDE)
    p.attach(p.lever(label, x, y, z, 180, rows, once=False), slide)
    top = 300 if x == PLATE_X else 260
    for i in range(2):
        long = (top - DOWN - 54) / 200
        p.attach(p.single(f'{slide.get_actor_label()}_Chain_{i}', 'SM_Chain', x + 4, y, z + 54 + 100 * long * i, scale=(1, 1, long), folder='Mechanisms'), slide)
    return slide


def switch(label, x, y, z, away, on, wait=0.0, **more):
    """Light that can be turned off: what is attached to it jumps `away` into the rock, in one frame. `on`: at the beginning. `wait`: s before it comes on, which it spends on
    a slow part of its way out there. `more`: a sound where it comes on."""
    off = [-v for v in away]
    a = p.spawn(unreal.StratumMover, label, f'{p.tag}/Mechanisms', *((x, y, z) if on else (x + away[0], y + away[1], z + away[2])))
    p.put(a, end_offset=unreal.Vector(*(away if on else off)), speed=1.0e6, acceleration=1.0e8, loop_sound='None', start_sound='None', stop_sound='None')
    p.put(a, **more)
    if wait:
        long = math.dist(away, (0, 0, 0))
        slow = unreal.StratumSlowPart()
        for key, value in (('from', long - 100 * wait if on else 0.0), ('to', long if on else 100 * wait), ('speed', 100.0)):
            slow.set_editor_property(key, float(value))
        p.put(a, slow_parts=[slow])
    return a, ((0, 0, 0) if on else away)


def hang(made, thing):
    """`made` as switch() returns it. `thing(dx, dy, dz)` makes the actor, which has to be made where its light begins."""
    return p.attach(thing(*made[1]), made[0])


def glow(made, a, b, thick=1.0):
    """The light in a cable from a to b."""
    for i, (x, y, z, yaw, pitch, long) in enumerate(pieces(a, b)):
        hang(made, lambda dx, dy, dz: p.single(f'{made[0].get_actor_label()}_{round(a[0])}_{round(a[1])}_{i}', 'SM_Board_Glow', x + dx, y + dy, z + dz, yaw, pitch, (long, thick, thick), folder='Mechanisms'))


def real(made, name, x, y, z, intensity, radius):
    hang(made, lambda dx, dy, dz: p.lamp(p.name_of(name), x + dx, y + dy, z + dz, intensity, radius, strip=0))


def cable(a, b, thick=1.0, group='Cables'):
    for x, y, z, yaw, pitch, long in pieces(a, b):
        p.add(group, 'SM_Board_Cable', x, y, z, yaw=yaw, pitch=pitch, scale=(long, thick, thick))


def drum(x, y, z, up=True, shift=0):
    p.add('Cables', 'SM_Board_Clamp', x, y, z)
    if up:
        rod('Cables/Hold', x + shift, y, z + 100, 12)


# The three cables from the plate: to the winch of the bridge, over the second handle to the lift, and up to the gate
WINCH, LIFT_BOX = (5300, 2050, WIRE), (7700, 1080, WIRE)
WAY_A = [(PLATE_X + 64, A_Y, WIRE), (3700, 2050, WIRE), WINCH]
WAY_B = [(PLATE_X + 64, B_Y, WIRE), (FAR_X, FAR_Y, WIRE), LIFT_BOX]
WAY_C = [(PLATE_X + 64, C_Y, WIRE), (6700, 420, -1950), (8300, 230, -1780), (9400, -250, -1730), (9800, GATE_Y, -1680)]
for way in (WAY_A, WAY_B, WAY_C):
    for a, b in zip(way, way[1:]):
        cable(a, b)
    for q in way[1:-1]:
        drum(*q, shift=20 if q[0] == FAR_X else 0)                               # that one hangs from the end of a ledge
for way, t in ((WAY_B, 0.4), (WAY_C, 0.5)):                                 # and one in the middle of the longest piece
    drum(*(way[0][k] + (way[1][k] - way[0][k]) * t for k in range(3)))
DEEP, IN = (0, 0, -4000), (0, -3000, 0)
glow_a = [switch('Board_Glow_A0', *WAY_A[0], DEEP, False), switch('Board_Glow_A1', *WINCH, DEEP, False, 0.5, stop_sound='Power_Up', sound_radius=2500.0)]
glow_b = [switch('Board_Glow_B0', *WAY_B[0], DEEP, True), switch('Board_Glow_B1', *LIFT_BOX, DEEP, True, 0.5, stop_sound='Power_Up', sound_radius=2500.0)]
glow_c = [switch(f'Board_Glow_C{i}', *WAY_C[i + 1], IN if i < 2 else (0, -2300, 0), False, 0.6 + 0.5 * i, **({'stop_sound': 'Power_Up', 'sound_radius': 2000.0} if i == 3 else {})) for i in range(4)]
for group, way in ((glow_a, WAY_A), (glow_b, WAY_B), (glow_c, WAY_C)):
    for made, a, b in zip(group, way, way[1:]):
        glow(made, a, b)
real(glow_a[1], 'Light_A', 4350, 1960, WIRE - 90, 16, 1400)
real(glow_b[1], 'Light_B', 6100, 1500, WIRE - 90, 14, 1300)
real(glow_c[2], 'Light_C', 9300, -380, -1840, 14, 1300)

# Where they end
p.block('Winch', WINCH[0] - 120, WINCH[0] + 120, 1902, 2170, DECK - 6, WIRE + 80)
p.block('Winch', WINCH[0] - 132, WINCH[0] + 132, 1910, 2182, WIRE + 60, WIRE + 92, collide=False)
p.block('Winch', WINCH[0] - 150, WINCH[0] + 150, 1880, 2200, DECK - 60, DECK - 5)
p.add('Winch', 'SM_Works_Sheave', WINCH[0] - 60, 1760, DECK + 374, scale=(0.5, 0.5, 0.5))
p.block('Winch', WINCH[0] - 85, WINCH[0] - 35, 1735, 1904, DECK + 372, DECK + 396, collide=False)
p.block('LiftBox', LIFT_BOX[0] - 60, LIFT_BOX[0] + 60, LIFT_BOX[1] - 60, LIFT_BOX[1] + 60, DECK - 200, WIRE + 90)
p.block('LiftBox', LIFT_BOX[0] - 68, LIFT_BOX[0] + 68, LIFT_BOX[1] - 68, LIFT_BOX[1] + 68, WIRE + 70, WIRE + 100, collide=False)
p.block('LiftBox', LIFT_BOX[0] - 25, LIFT_BOX[0] + 25, 940, LIFT_BOX[1], DECK - 150, DECK - 110, collide=False)
for y in (LIFT_BOX[1] - 30, LIFT_BOX[1] + 30):
    wire('LiftBox', (LIFT_BOX[0] + 50, y, DECK - 170), (LIFT_X - 150, lower(DECK - 170) + 60 + (y - LIFT_BOX[1]), DECK - 170), 2.0)

# What gives the power: three thin lines come down from the station. Only one of them carries any
FEED_UP, FEED_HUB = (6500, -1640, STATION + 310), (4300, -300, 200)
feeds = [switch('Board_Glow_F0', *FEED_HUB, (0, 0, 1900), False, 0.3), switch('Board_Glow_F1', PLATE_X, C_Y, DECK + 590, (0, -2600, 0), False, 0.8)]
for i, y in enumerate((C_Y, B_Y, A_Y)):
    a, b, c = (FEED_UP[0] + 150 * (i - 1), FEED_UP[1], FEED_UP[2]), (FEED_HUB[0] + 60 * (i - 1), FEED_HUB[1], FEED_HUB[2]), (PLATE_X + 4, y, DECK + 588)
    cable(a, b, 0.35, 'Feeds')
    cable(b, c, 0.35, 'Feeds')
    if i == 1:
        for q in (*pieces(a, b), *pieces(b, c)):
            p.add('Feeds', 'SM_Board_Glow', *q[:3], yaw=q[3], pitch=q[4], scale=(q[5], 0.35, 0.35))
    else:
        glow(feeds[0], a, b, 0.35)
        glow(feeds[1], b, c, 0.35)
    p.add('Feeds', 'SM_Board_Insulator', b[0], b[1], b[2] + 165, roll=180)
    p.add('Feeds', 'SM_Board_Insulator', a[0], a[1], a[2] - 160, collide=True)
    p.block('Feeds', a[0] - 32, a[0] + 32, a[1] - 34, a[1] + 34, STATION - 5, a[2] - 158)
p.block('Feeds', FEED_HUB[0] - 130, FEED_HUB[0] + 130, FEED_HUB[1] - 14, FEED_HUB[1] + 14, FEED_HUB[2] + 164, FEED_HUB[2] + 196, collide=False)
for side in (-110, 110):
    rod('Feeds', FEED_HUB[0] + side, FEED_HUB[1], FEED_HUB[2] + 180)

# They begin at the line, in a box on it. Only its middle bulb glows as long as there is power for one thing
p.thread('Board', 'Row_Thread_Board', lit=(2,), start=(6540, -1980, 130), interval=0.5)
LINE_Y = lower(130) + 92
p.block('Thread/Box', FEED_UP[0] - 230, FEED_UP[0] + 230, LINE_Y - 42, LINE_Y + 42, 88, 170, collide=False)
for x in (FEED_UP[0] - 236, FEED_UP[0] + 236):
    p.block('Thread/Box', x - 12, x + 12, LINE_Y - 50, LINE_Y + 50, 80, 178, collide=False)
for i in range(3):
    x = FEED_UP[0] + 150 * (i - 1)
    p.block('Thread/Box', x - 22, x + 22, LINE_Y + 41, LINE_Y + 62, 96, 140, collide=False)
    cable((x, LINE_Y + 60, 118), (x, FEED_UP[1], FEED_UP[2]), 0.35, 'Feeds')

# The bridge
bridge = p.mover('Board_Bridge', 'SM_Board_Bridge', EDGE - 10, sum(LANE) / 2, BRIDGE_Z, (BRIDGE_WAY, 0, 0), BRIDGE_SPEED, sounds='weight', acceleration=80.0)
# It runs on rollers, and a rope beside it goes across the gap to the winch. A clamp at its tip holds on to that one
for x in (2300, EDGE - 12, SHORE - 30):
    for y in (sum(LANE) / 2 - 128, sum(LANE) / 2 + 128):
        p.add('Deck/Rollers', 'SM_Cable', x, y - 20, DECK - 99.5, yaw=90, scale=(0.04, 0.72, 0.72))
wire('Winch/Rope', (1218, LANE[1] - 2, DECK - 70), (SHORE + 6, LANE[1] - 2, DECK - 70), 0.45)
p.block('Winch/Rope', 1205, 1231, LANE[1] - 14, 1900, DECK - 84, DECK - 38, collide=False)
p.attach(p.single('Board_Bridge_Clamp', 'SM_Bar', EDGE - 50, LANE[1] - 12, DECK - 70, scale=(0.3, 0.32, 0.12), folder='Mechanisms'), bridge)

# The lift goes up on rails that lie on the lower wall
LIFT_Y = lower(DECK) + LIFT_OUT
LIFT_WAY = math.hypot(lower(STATION) - lower(DECK), STATION - DECK)
lift = p.mover('Board_Lift', 'SM_Lift', LIFT_X, LIFT_Y, DECK, (0, lower(STATION) - lower(DECK), STATION - DECK), LIFT_SPEED, sounds='lift', acceleration=60.0, slow_parts=[(LIFT_WAY - 270, LIFT_WAY, 95)])
p.attach(p.button('Button_Board_Lift', LIFT_X, LIFT_Y + 222, DECK + 125, -90, [(L('Board_Lift'), ACT.TOGGLE, 0)]), lift)
# The steel plate behind it hangs on the upper bar of the railing, which is 232 to 238 from the middle
for name, y, z, size in (('Plate', 227, 122, (0.78, 0.1, 2.4)), ('Plate_Hook', 236, 114.7, (0.83, 0.065, 0.17)), ('Plate_Lip', 239.8, 106.9, (0.25, 0.065, 0.82))):
    p.attach(p.single(f'Board_Lift_{name}', 'SM_LightStrip_Dead', LIFT_X, LIFT_Y + y, DECK + z, -90, scale=size, folder='Mechanisms'), lift)
for x in (LIFT_X - 150, LIFT_X + 150):
    for i in range(5):
        z = -4420 + 4240 / 5 * i
        p.add('Lift/Rails', 'SM_Works_Rail', x, lower(z) + 44 * C, z + 44 * S, yaw=90, pitch=LEAN, scale=(1, 1, 4240 / 5 / C / 1000))
        for k in range(3):                  # sleepers, they lie on the wall
            h = z + 140 + 280 * k
            p.add('Lift/Rails', 'SM_Block', x, lower(h) + 22 * C, h + 22 * S, yaw=90, pitch=LEAN, scale=(0.44, 1.5, 0.24))
    for name, y, z, size in (('Shoe', LIFT_Y - 222, DECK - 62, (0.36, 0.5, 0.5)), ('Arm', LIFT_Y - 150, DECK - 50, (0.3, 2.2, 0.36))):
        p.attach(p.single(f'Board_Lift_{name}_{x}', 'SM_Block', x, y, z, scale=size, folder='Mechanisms'), lift)
# Six ropes pull it. They run up along the wall between the rails to two wheels below the ceiling. They move with the lift, so they are longer than their way: M_Hoist_Rope is not drawn above
# the height it gets as data
ROPE_Y, ROPE_Z, HEAD = LIFT_Y - 235, DECK + 312, TOP - 90
p.attach(p.single('Board_Lift_Yoke', 'SM_Bar', LIFT_X, ROPE_Y, ROPE_Z, 90, LEAN, (1.3, 0.9, 0.2), folder='Mechanisms'), lift)
long = (HEAD - ROPE_Z) / C + 60
for i in range(4):
    d = long * i / 4
    p.attach(p.single(f'Board_Lift_Ropes_{i}', 'SM_Works_Ropes', LIFT_X, ROPE_Y - d * S, ROPE_Z + d * C, 90, LEAN, (0.75, 0.75, long / 4000), data=(p.to_map(0, 0, HEAD - 25)[2],),
                      material='M_Hoist_Rope', folder='Mechanisms'), lift)
y = ROPE_Y - (HEAD - ROPE_Z) * T
p.add('Lift/Head', 'SM_Works_Sheave', LIFT_X, y, HEAD, yaw=90, pitch=LEAN, scale=(0.75, 0.75, 0.75))
for x in (LIFT_X - 62, LIFT_X + 62):        # it hangs from the ceiling and is held off the wall
    p.block('Lift/Head', x - 9, x + 9, y - 9, y + 9, HEAD - 12, TOP + 5, collide=False)
    p.block('Lift/Head', x - 8, x + 8, lower(HEAD) - 10, y, HEAD - 9, HEAD + 9, collide=False)
# The wall passes close by behind its railing, and that makes some people dizzy: a sheet of steel in front of it up to above the eyes. The other three sides look into the hall
p.attach(p.single('Board_Lift_Back', 'SM_Bar', LIFT_X, LIFT_Y - 240, DECK + 118, scale=(4.5, 0.03, 2.32), folder='Mechanisms'), lift)
p.attach(p.single('Board_Lift_Back_Edge', 'SM_Bar', LIFT_X, LIFT_Y - 239, DECK + 236, scale=(4.5, 0.06, 0.05), folder='Mechanisms'), lift)
p.attach(p.single('Board_Lift_Strip', 'SM_LightStrip_Dead', LIFT_X, LIFT_Y + 220, DECK + 268, -90, scale=(1, 0.4, 0.7), folder='Mechanisms'), lift)
glow_lift = switch('Board_Glow_Lift', LIFT_X, LIFT_Y, DECK + 270, DEEP, True, 0.9)
hang(glow_lift, lambda dx, dy, dz: p.single('Board_Glow_Lift_Strip', 'SM_LightStrip_Warm', LIFT_X + dx, LIFT_Y + 220 + dy, DECK + 268 + dz, -90, scale=(1.12, 0.41, 0.76), folder='Mechanisms'))
real(glow_lift, 'Light_Lift', LIFT_X, LIFT_Y + 120, DECK + 235, 10, 900)
p.attach(glow_lift[0], lift)
p.block('Lift/Call', 7984, 8014, 372, 432, DECK, DECK + 165)
p.button('Button_Board_Lift_Start', 7984, 402, DECK + 125, 180, [(L('Board_Lift'), ACT.MOVE_TO_START, 0)])
p.block('Lift/Call', 7990, 8020, -1745, -1685, STATION, STATION + 165)
p.button('Button_Board_Lift_End', 7990, -1715, STATION + 125, 180, [(L('Board_Lift'), ACT.MOVE_TO_END, 0)])
# Whoever steps off on the way and falls is down here again, and the lift went on without them: it comes back by itself, also when one starts again in front of the bridge. The first guest
# lost track there. The box covers the whole floor from wall to edge, but not the lift, so riding never calls it. Below it is no floor, nobody can stand there
p.trigger('Board_Lift_Return', 1000, LIFT_X - 262, WALL - 30, 1930, DECK - 40, DECK + 330, [(L('Board_Lift'), ACT.MOVE_TO_START, 0.6)], once=False)

# Both ways round. Nothing here has a delay, so that one save holds all of it
LAMPS_B = [m[0].get_actor_label() for m in glow_b] + ['Board_Glow_Lift']
LAMPS_A = [m[0].get_actor_label() for m in glow_a]
LAMPS_C = [m[0].get_actor_label() for m in glow_c + feeds]
SLIDES = ['Board_Slide_A', 'Board_Slide_B', 'Board_Slide_B2']
FEED_A = [(L(n), ACT.MOVE_TO_END, 0) for n in ('Board_Bridge', *SLIDES, *LAMPS_A, *LAMPS_B)] + [(L('Board_Lift'), ACT.POWER_OFF, 0)]
FEED_B = [(L(n), ACT.MOVE_TO_START, 0) for n in ('Board_Bridge', *SLIDES, *LAMPS_A, *LAMPS_B)] + [(L('Board_Lift'), ACT.POWER_ON, 0)]
handle('Lever_A', A_Y, PLATE_X, False, FEED_A)
handle('Lever_B', B_Y, PLATE_X, True, FEED_B)
handle('Lever_B2', FAR_Y, FAR_X, True, FEED_B)
p.block('FarPost', FAR_X + 24, FAR_X + 68, FAR_Y - 50, FAR_Y + 50, DECK - 5, DECK + 272)
for side in (-39, 39):
    p.block('FarPost', FAR_X + 6, FAR_X + 25, FAR_Y + side - 5, FAR_Y + side + 5, DECK + 30, DECK + 246)
# Its cover waits beside it, because the cable is above it: on a shelf, and it hangs from a rail that goes on over the railing
p.block('FarPost', FAR_X + 24.6, FAR_X + 67, FAR_Y + 49, FAR_Y + 138, DECK - 5, DECK + 190)
p.block('FarPost', FAR_X + 2, FAR_X + 12, FAR_Y + 47, FAR_Y + 218, DECK + DOWN + 51, DECK + DOWN + 64)
p.block('FarPost', FAR_X, FAR_X + 14, FAR_Y + 216, FAR_Y + 221, DECK + DOWN + 47, DECK + DOWN + 68, collide=False)
p.block('FarPost', FAR_X - 40, FAR_X + 25, FAR_Y + 50, FAR_Y + 137, DECK + DOWN - 56, DECK + DOWN - 50)
for y in (62, 125):
    p.block('FarPost', FAR_X + 10, FAR_X + 25.5, FAR_Y + y - 6, FAR_Y + y + 6, DECK + DOWN + 53, DECK + DOWN + 62, collide=False)
    p.turned('FarPost', FAR_X - 3, FAR_Y + y, DECK + DOWN - 71, 62, 8, 7, 0, -38, collide=False)

# With the last lever both lines are fed. A cover comes down over each handle, so nothing can be taken away again
COVER_AT = {'Board_Cover_A': p.mover('Board_Cover_A', 'SM_Board_Bar', PLATE_X - 1, A_Y, DECK + 272, (0, 0, DOWN - 272), 60, 180, **COVER),
            'Board_Cover_B': p.mover('Board_Cover_B', 'SM_Board_Bar', PLATE_X - 1, B_Y, DECK + 272, (0, 0, DOWN - 272), 60, 180, **COVER),
            'Board_Cover_B2': p.mover('Board_Cover_B2', 'SM_Board_Bar', FAR_X - 1, FAR_Y + 96, DECK + DOWN, (0, -96, 0), 60, 180, **COVER)}
COVERS = ['Board_Cover_A', 'Board_Cover_B', 'Board_Cover_B2']
for label, y in (('Board_Cover_A', A_Y), ('Board_Cover_B', B_Y)):           # two rods from the box above carry them, and shoes run on the outside of the tracks
    p.attach(p.single(f'{label}_Rods', 'SM_Board_Cover_Rods', PLATE_X - 1, y, DECK + 272, 180, folder='Mechanisms'), COVER_AT[label])
p.attach(p.single('Board_Cover_B2_Arm', 'SM_Board_Cover_Arm', FAR_X - 1, FAR_Y + 96, DECK + DOWN, 180, folder='Mechanisms'), COVER_AT['Board_Cover_B2'])

# --- 6. The far side: the plumb bob, the second handle, the lift ---------------------------------------------------------------------------

G = 'Far'
p.block(G, SHORE, 6702, WALL - 24, 1902, DECK - 40, DECK)
p.block(G, 6700, LIFT_X - 255, WALL - 24, 1000, DECK - 40, DECK)
p.block(G, 5088, SHORE + 2, LANE[0] + 10, LANE[1] - 10, DECK - 170, DECK - 104)                 # the bridge comes to rest above it
p.block(G, SHORE, SHORE + 40, 1300, 1900, DECK - 172, DECK - 39)
for x in (5190, 5900, 6660):
    p.block(G, x - 20, x + 20, 420, 1890, DECK - 120, DECK - 39, collide=False)
    strut(G + '/Hold', x, 1380, DECK - 119, 46, 40)
for x in (5470, 6120, 6690):
    rod(G + '/Hold', x, 1894, DECK - 110, 12)
    p.block(G, x - 11, x + 11, 1700, 1902, DECK - 112, DECK - 39, collide=False)
for x in (7200, 7960):
    p.block(G, x - 20, x + 20, 420, 990, DECK - 120, DECK - 39, collide=False)
    strut(G + '/Hold', x, 800, DECK - 119, 46, 40)
for a in ((SHORE + 9, 345, SHORE + 9, 1518), (5440, 1893, 6690, 1893), (6692, 1008, 6692, 1893), (6700, 991, 7600, 991)):
    p.rail(G + '/Rail', *a, DECK)

px, py, tip = PLUMB
p.single('Board_Bob', 'SM_Board_Bob', px, py, tip, folder='Plumb', only_seen=False)
hook = (600 - py) / T                       # there the wall hangs right above it
wire('Plumb', (px, py, tip + 800), (px, py, hook + 6), 1.3)
p.add('Plumb', 'SM_Block', px, py - 26 * C, hook - 26 * S, yaw=-90, pitch=-LEAN, scale=(0.6, 1.5, 1.5))
# Somebody measures how far the hall has leaned over: the bob always hangs straight, so its tip wanders over the floor. A steel scale is set into the floor along its way,
# with a pin and strokes for every time they looked (MARKS in build_kit_board.py). The distances grow, and the scale goes on where the tip has not been yet
p.ring_of_blocks('Plumb', px, py, DECK + 2.6, 200, 14, 8, 24)
p.ring_of_blocks('Plumb', px, py, DECK + 2.6, 60, 6, 6, 16)
for name in ('Scale', 'Marks', 'Marks_Old', 'Pot_Paint', 'Pot', 'Rule'):
    p.add('Plumb/Scale', f'SM_Board_{name}', px, py, DECK)
p.add('Plumb/Gauge', 'SM_Board_Gauge', px, py, DECK, collide=True)
rows, spot = rp.bracket_lamp(px - 165, py + 169.5, DECK + 190, 90, 46)       # on a post of the frame, over the last marks
p.rows('Plumb/Gauge', [('SM_Lamp_Cage_Cold', *row[1:]) if row[0] == 'SM_Lamp_Cage_Glow' else row for row in rows])
p.lamp(p.name_of('Plumb_Work'), *spot, 3.2, 620, color=(204, 224, 208), strip=0)
wire('Plumb/Gauge', (px - 170.5, py + 165, DECK + 186), (px - 170.5, py + 165, DECK + 1), 0.25)
wire('Plumb/Gauge', (px - 170.5, py + 165, DECK + 1.5), (px - 170.5, lower(DECK) + 10, DECK + 1.5), 0.25)
p.rows('Plumb/Things', rp.thing('SM_Stool', px - 330, 1300, DECK, -40))
p.thing_to_take('Loose_Board_Mug', 'SM_Loose_Mug', px - 328, 1302, DECK + 44.1, 35)
p.thing_to_take('Loose_Board_Bolt', 'SM_Loose_Bolt', WINCH[0] + 96, 1836, DECK, 25)
p.thing_to_take('Loose_Board_Spanner', 'SM_Loose_Spanner', WINCH[0] + 118, 1862, DECK, 70)
p.rows('Plumb/Things', rp.thing('SM_Books', px - 372, 1216, DECK, 25))
p.rows('Plumb/Things', rp.thing('SM_Candle', px - 300, 1214, DECK))
p.rows('Plumb/Things', rp.thing('SM_Broom', WINCH[0] + 78, 1902, DECK, -90))

# --- 7. The station, and two steps down to the known way ----------------------------------------------------------------------------------------

G = 'Station'
ledge(G, 'low', 5260, 7660, STATION, 420, rails=((5700, 6380), (6820, 7500)))
ledge(G, 'low', 7655, LIFT_X - 255, STATION, 645, hold=(7700, 7990))
p.block(G, 7285, 7415, lower(STATION) - 90, -1700, STATION - 5, STATION + 215)
p.sphere('Sphere_Supply', 7350, -1700, STATION, 90, view=172, later=[(L('Lever_Supply'), 180)])
p.block('Way/Ledge5', 8535, 8665, 1738, 1880, L3 - 5, L3 + 215)
p.sphere('Sphere_Prop', 8600, 1738, L3, -90, view=180, reach=1250)          # behind the second bridge, before the ledge that is broken
p.block(G, 6570, 6630, -1366, -1334, STATION - 5, STATION + 172)
p.block(G, 6588, 6612, -1640, -1350, STATION - 3, STATION + 2.2, collide=False)    # a cover over its wire

SUPPLY = [(L(n), ACT.MOVE_TO_END, 0) for n in ('Board_Bridge', 'Board_Slide_A', *LAMPS_A, *LAMPS_C, *COVERS, 'Board_Gate_L', 'Board_Gate_R')]
SUPPLY += [(L(n), ACT.MOVE_TO_START, 0) for n in ('Board_Slide_B', 'Board_Slide_B2', *LAMPS_B)]
SUPPLY += [(L('Board_Lift'), ACT.POWER_ON, 0), (L('Row_Board'), ACT.POWER_ON, 0), (L('Row_Thread_Board'), ACT.POWER_ON, 0)]
SUPPLY += [(L('Row_Loop'), ACT.POWER_ON, 2.5), (L('Door_Loop'), ACT.MOVE_TO_END, 3.6)]                     # the door in the floor of the hall, far below the lever
SUPPLY += [(L(n), ACT.POWER_OFF, 0) for n in ('Board_Bridge', *SLIDES, *LAMPS_A, *LAMPS_B, *COVERS)]       # they finish their way and then stay for good
p.lever('Lever_Supply', 6600, -1366, STATION + 125, -90, SUPPLY)

# The block behind the window. The trigger is on the bridge, so it is on its way when one comes to the hole. All of it is always loaded, like every mover
# What makes one feel that the hall moves and not the block: it fills the whole view, right behind the hole, and moves slowly and evenly, while frame and railing stand still.
# So nothing comes to a stop in front of it and nothing goes the other way. Ribs, windows and rungs show the speed, three lamps on it pass by and wander over the ledge
FACE = LOAD_Y - 0.9 * 1800                  # its plane, its parts stick out up to 270
load = p.mover('Board_Load', 'SM_Mega_A', LOAD_X, LOAD_Y, LOAD_Z, (0, 0, LOAD_WAY), LOAD_SPEED, -90, 'weight', (0.9, 2.7, LOAD_HIGH / 5000), acceleration=40.0, start_sound='Chain_Tighten',
               sound_radius=7000.0)


def on_load(name, mesh, x, y, z, yaw=-90, pitch=0.0, scale=(1, 1, 1)):
    return p.attach(p.single(f'Board_Load_{name}', mesh, x, y, z, yaw, pitch, scale, folder='Mechanisms'), load)


for i, (dx, dy) in enumerate(((-4100, -450), (3900, -500), (-2700, -1350), (3100, -1300))):             # up into the mist, further than one can see, also when it is down
    on_load(f'Rope_{i}', 'SM_Cable', LOAD_X + dx, LOAD_Y + dy, LOAD_Z + LOAD_HIGH - 30, 0, 90, (64, 3, 3))
on_load('Iron', 'SM_Board_Load_Iron', LOAD_X, LOAD_Y, LOAD_Z)
on_load('Lit', 'SM_Board_Load_Lit', LOAD_X, LOAD_Y, LOAD_Z)
for i, (x, high) in enumerate(((950, 2450), (-400, 4480), (350, 7000))):    # LOAD_LAMPS in build_kit_board.py. The first one hangs behind the hole from the beginning
    p.attach(p.lamp('Board_Load_Light' if i == 0 else f'Board_Load_Light_{i}', LOAD_X + x, FACE - 370, LOAD_Z + high, 40, 2200, strip=0), load)
# Two more blocks on the same ropes, further away. They sink as fast, but it looks slower the further they are: they come out over the edge of the first one and follow it
for i, (x, y, z, wide, tall) in enumerate(((4200, 9800, -300, 1.1, 1.3), (14300, 14100, 1000, 1.4, 1.3))):
    on_load(f'Far_{i}', 'SM_Mega_B', x, y, z, scale=(0.9, wide, tall))
    for name in ('Iron', 'Lit'):
        on_load(f'Far_{i}_{name}', f'SM_Board_Load_{name}', x, y, z, scale=(1, wide / 2.7, tall / 1.5))
    for k in (-1, 1):
        on_load(f'Far_{i}_Rope_{k}', 'SM_Cable', x + k * 1500 * wide, y - 700, z + 5000 * tall - 30, 0, 90, (64, 3, 3))
# What its lamps throw through the hole. No shadows, so it goes out below the parapet, where it could not get in any more
for i, (x, high) in enumerate(((-400, 4480), (350, 7000))):
    start, end = LOAD_Z + high, L2 - 80
    shine = p.spawn(unreal.StratumMover, f'Board_Load_Shine_{i}', f'{p.tag}/Mechanisms', LOAD_X + x, FACE - 440, start)
    p.put(shine, end_offset=unreal.Vector(0, 0, end - start), speed=float(LOAD_SPEED), acceleration=40.0, loop_sound='None', start_sound='None', stop_sound='None', hide_at_end=True)
    p.attach(p.spot(f'Board_Load_Shine_{i}_Light', LOAD_X + x, FACE - 440, start, (LOAD_X + x, FACE - 1440, start - 420), 1800, 3400, 62, 25, False, WARM), shine)
# With the edge of the block the pale light of the space outside comes down to the ledge, and as long as it does one hears how heavy all of it is
RISE = LOAD_HIGH - 1300
daylight = p.spawn(unreal.StratumMover, 'Board_Window_Light', f'{p.tag}/Mechanisms', LOAD_X, 1800, -850 + RISE)
p.put(daylight, end_offset=unreal.Vector(0, 0, -RISE), speed=float(LOAD_SPEED), acceleration=40.0, loop_sound='Far_Load_Loop', loop_volume=0.8, sound_radius=9000.0, start_sound='None', stop_sound='None')
p.attach(p.lamp('Board_Window_Glow', LOAD_X, 1800, -850 + RISE, 80, 1900, color=COLD, strip=0), daylight)
# Dust falls from the lintel, and the wall creaks. Until then it waits inside the wall
DUST = []
for i, (x, wait, sound) in enumerate(((7250, 7.0, 'Dust_Fall'), (8150, 11.5, 'Creak'), (7600, 16.0, 'Dust_Fall'), (7050, 21.5, 'Creak'))):
    p.mover(f'Board_Window_Dust_{i}', 'SM_Dust', x, 1000, -400, (0, 0, L2 - 150 + 400), 230, sounds=None, scale=(1.0, 0.3, 0.45), acceleration=300.0, hide_at_end=True, start_sound=sound, sound_radius=4000.0)
    DUST.append((L(f'Board_Window_Dust_{i}'), ACT.MOVE_TO_END, wait))
p.trigger('Trigger_Board_Window', CROSS1 - 400, CROSS1 + 400, -1100, -300, L2 - 40, L2 + 320, 
          [*((L(n), ACT.MOVE_TO_END, 0) for n in ('Board_Load', 'Board_Window_Light', 'Board_Load_Shine_0', 'Board_Load_Shine_1')), *DUST], after=['Lever_Supply'])

# --- 8. The round gate and the way on -----------------------------------------------------------------------------------------------------

G = 'Gate'
x0, x1, face, roof = 9600, 11000, GATE_Y + 25, L3 + 720
p.add(G, 'SM_Gate_Round', GATE_X, GATE_Y, L3, yaw=90, scale=(0.5, 0.5, 0.5), collide=True)
hole, middle = 340, L3 + 240
p.block(G, x0, GATE_X - hole, face - 80, face, L3 - 4, roof)
p.block(G, GATE_X + hole, x1, face - 80, face, L3 - 4, roof)
for i in range(16):                         # the corners between the square and the ring, which hides their steps
    a, b = GATE_X - hole + hole / 8 * i, GATE_X - hole + hole / 8 * (i + 1)
    near = min(abs(a - GATE_X), abs(b - GATE_X))
    high = math.sqrt(hole ** 2 - near ** 2)
    p.block(G, a, b, face - 79, face - 1, middle + high, roof)
    if middle - high > L3 + 2:
        p.block(G, a, b, face - 79, face - 1, L3 - 4, middle - high)
p.block(G, x0, x1, lower(roof) - 60, face + 14, roof - 2, roof + 60)
for a, b in ((x0, x0 + 55), (x1 - 55, x1)):
    p.block(G, a, b, lower(roof) - 60, face - 40, L3 - 4, roof)
for a, b, c in ((x0 + 50, 10000, L3 - 4), (10600, x1 - 50, L3 - 4), (9999, 10601, L3 + 460)):
    p.block(G, a, b, GATE_Y - 180, GATE_Y - 120, c, roof)
GATE = dict(sounds=None, loop_sound='Door_Loop', start_sound='Weight_Start', stop_sound='Door_Stop', sound_radius=5000.0, acceleration=40.0)
p.mover('Board_Gate_R', 'SM_Board_Gate', GATE_X, GATE_Y - 91, middle, (315, 0, 0), 70, 0, **GATE)
p.mover('Board_Gate_L', 'SM_Board_Gate', GATE_X, GATE_Y - 91, middle, (-315, 0, 0), 70, 180, **GATE)
OUT = lower(L3) - 20
for box in ((9920, 10680, -1600, OUT, L3 - 60, L3), (9920, 10680, -1600, GATE_Y - 130, L3 + 460, L3 + 540), (9920, 10000, -1600, GATE_Y - 130, L3 - 2, L3 + 462), (10600, 10680, -1280, GATE_Y - 130, L3 - 2, L3 + 462),
            (10600, 10680, -1522, -1278, L3 + 260, L3 + 462), (9920, 10680, -1600, -1520, L3 - 2, L3 + 462),                             # the round gate's lobby
            (10678, 12000, -1600, -1200, L3 - 60, L3), (11600, 12000, -3000, -1598, L3 - 60, L3), (10678, 12000, -1600, -1200, L3 + 260, L3 + 340), (11600, 12000, -3000, -1598, L3 + 260, L3 + 340),
            (10678, 12000, -1280, -1200, L3 - 2, L3 + 262), (10678, 11680, -1600, -1520, L3 - 2, L3 + 262), (11600, 11680, -2902, -1598, L3 - 2, L3 + 262), (11920, 12000, -2902, -1278, L3 - 2, L3 + 262),
            (11600, 11680, -3000, -2900, L3 - 2, L3 + 640), (11920, 12000, -3000, -2900, L3 - 2, L3 + 640), (11678, 11922, -3000, -2900, L3 + 260, L3 + 640)):      # the corridor to the next place
    p.block('GateHall', *box)
p.door('Board_Door', 11800, -2950, L3, yaw=-90, areas=['board', 'line'], stays=True)
for y in (-1290, -1510):
    wire('GateHall/Pipes', (10660, y, L3 + 252.5), (11670, y, L3 + 252.5), 1.2)
wire('GateHall/Pipes', (10570, -740, L3 + 448), (10570, -1515, L3 + 448), 2.0)
inner = [(10085, -722, L3 + 385), (10085, -1590, L3 + 385)]                 # the third cable goes on in here, towards the next place
cable(*inner)
drum(inner[0][0], -1330, inner[0][2], up=False)
p.block('Cables/Hold', inner[0][0] - 14, inner[0][0] + 14, -1344, -1316, L3 + 440, L3 + 462, collide=False)
glow_c.append(switch('Board_Glow_C4', *inner[1], (0, 0, -2500), False, 2.6))
glow(glow_c[4], *inner)

# --- 9. The floor of the hall and the door to the long lift ---------------------------------------------------------------------------------------

G = 'Loop'
p.add(G, 'SM_Stair', 400, 900, DECK - 500.5, collide=True)
p.block(G, WEST - 4, 402, lower(DECK - 500) - 24, 1392, DECK - 540, DECK - 500)
p.block(G, WEST - 4, 402, 1340, 1378, DECK - 572, DECK - 539)
for x in (150, 360):
    strut(G + '/Hold', x, 1330, DECK - 541)
p.rail(G + '/Rail', WEST + 40, 1383, 392, 1383, DECK - 500)
p.add(G, 'SM_Stair', 1200, 1240, FLOOR - 0.5, yaw=180, collide=True)
for box in ((1960, 2080, 180, 930, FLOOR - 4, FLOOR + 262), (2320, 2440, 180, 930, FLOOR - 4, FLOOR + 262), (1960, 2440, 380, 930, FLOOR + 260, FLOOR + 560), (1950, 2450, 420, 944, FLOOR + 540, FLOOR + 580),
            (1970, 2430, 178, 802, FLOOR - 60, FLOOR), (1970, 2430, -980, 402, FLOOR + 260, FLOOR + 340),
            (2350, 2430, -980, 200, FLOOR - 580, FLOOR + 262), (1970, 2050, -622, 200, FLOOR - 580, FLOOR + 262), (1970, 2050, -980, -858, FLOOR - 580, FLOOR + 262), (1970, 2050, -860, -620, FLOOR - 240, FLOOR + 262),
            (1970, 2430, -980, -900, FLOOR - 580, FLOOR + 262), (1440, 2430, -980, -598, FLOOR - 580, FLOOR - 500),
            (1440, 1972, -980, -860, FLOOR - 502, FLOOR - 160), (1440, 1972, -620, -540, FLOOR - 580, FLOOR - 160), (1440, 1972, -862, -618, FLOOR - 240, FLOOR - 160), (2048, 2352, 180, 201, FLOOR - 580, FLOOR - 2)):
    p.block(G, *box)
p.add(G, 'SM_Stair', 2200, -600, FLOOR - 500.5, yaw=90, collide=True)
p.door('Door_Loop', 2200, 880, FLOOR, yaw=-90, opens='control')
# On to the corner of the shaft, where Door_Foot_Corner of place_descent.py stands in a slab. These 54 m belong to this place, so both doors only have to wait for what is behind them
TUNNEL = rp.way((1440, -740, FLOOR - 500), 180, (400, 90), (2620, -45), 2403.6)
p.rows('Loop/Tunnel', rp.curve(TUNNEL, 'corridor', ribs=400))
for d, side, name, up, turn in ((1660, 1, 'SM_Coat', 172, 180), (1620, 1, 'SM_Boots', 0, 205), (420, -1, 'SM_Broom', 0, 0)):          # `d` along the last part, `side`: its right or left wall
    a = math.sqrt(0.5)
    p.rows('Loop/Things', rp.thing(name, 1040 - a * d + side * a * (119 if name == 'SM_Coat' else 92), -3360 - a * d - side * a * (119 if name == 'SM_Coat' else 92), FLOOR - 500 + up, 225 + 90 * side + turn))

# --- 10. Light, mist and sound -------------------------------------------------------------------------------------------------------------------

def leaning(side, x, z):
    """A lamp for light_row() that touches the wall at (x, z): it is looked for from 60 in front of it."""
    out = 1 if side == 'low' else -1
    return x, (lower(z) if side == 'low' else upper(z)) + out * 60 * C, z + out * 60 * S, out * 90, 0, out * LEAN


def on_wall(label, side, x, z, *more, **values):
    """A lamp on a leaning wall, square to it"""
    x, y, z, out, _, lean = leaning(side, x, z)
    p.wall_lamp(label, x, y, z, out, *more, lean=lean, **values)


DIM = 204, 224, 208                         # the light that is always there. Its strips glow in a dull green, see works_look.py
high = p.spot('Board_High', 8700, -1300, TOP - 70, (3200, 1500, -4300), 4200, 13500, 50, 16, True, DIM)          # through a gap in the ceiling, past all buttresses and down to the deck. The only one with shadows
p.light_area(high, ['Here_board_0', 'Here_wheel_3'])
p.spot('Board_End', 7600, -1250, TOP - 70, (EAST, 700, -2300), 1700, 9000, 40, 10, False, DIM)            # the end of the hall: a leaning opening behind all that crosses it
for x, turn in ((8700, 0), (7600, 90)):     # where the two come from: frames in the ceiling, with a few tubes that still work
    for side in (-1, 1):
        p.block('Light/Frame', *sorted((x + side * 330, x + side * 352)), -1500, -1100, TOP - 60, TOP + 8, collide=False)
        p.block('Light/Frame', x - 351, x + 351, *sorted((-1300 + side * 200, -1300 + side * 222)), TOP - 59, TOP + 7, collide=False)
    for k in range(5):
        p.add('Light', 'SM_LightStrip' if k in (1, 2, 4) else 'SM_LightStrip_Dead', x, -1440 + 70 * k, TOP - 22, yaw=90, scale=(2.4, 1.6, 0.5))


def way_on(label, x, z, intensity=10, radius=1700):
    """The end of a buttress, on the wall right above where one steps off: a wide lamp between two upright ones, so that it is the brightest thing over there."""
    on_wall(label, 'low', x, z + 330, intensity, radius, 300, high=1.3, color=DIM)
    for shift in (-196, 196):               # these lean like the wall
        y = lower(z + 215)
        p.add('Light', 'SM_LightStrip', x + shift, y + 74 * C, z + 215 + 74 * S, yaw=90, pitch=LEAN, roll=90, scale=(1, 0.5, 0.6))
        for h in (-70, 70):
            p.add('Light/Frame', 'SM_Block', x + shift, y + 34 * C - h * S, z + 215 + 34 * S + h * C, yaw=90, pitch=LEAN, scale=(0.72, 0.12, 0.08))


def lit_frame(label, x, y, z, out, intensity=13, radius=1500):
    """The end of a bridge: a frame to walk through, lit towards the bridge. `out`: 1 if one comes from -Y."""
    for side in (-1, 1):
        p.block('Way/Frames', *sorted((x + side * 212, x + side * 230)), y - 10, y + 10, z - 30, z + 300)
        p.block('Way/Frames', *sorted((x + side * 206, x + side * 236)), y - 16, y + 16, z - 34, z - 12, collide=False)
        p.add('Light', 'SM_LightStrip', x + side * 221, y - out * 12, z + 170, yaw=-90 * out, roll=90, scale=(1, 0.5, 0.5))
        rod('Way/Frames', x + side * 221, y, z + 318)                # it holds the ledge as well
    p.block('Way/Frames', x - 236, x + 236, y - 11, y + 11, z + 296, z + 322, collide=False)
    p.add('Light', 'SM_LightStrip', x, y - out * 13, z + 308, yaw=-90 * out, scale=(1, 0.85, 0.8))
    p.lamp(p.name_of(label), x, y - out * 70, z + 270, intensity, radius, color=DIM, strip=0)


p.wall_lamp('', 150, 0, 420, 0, light=False, length=200, color=DIM)
on_wall('Ledge0', 'high', 1000, 250, 26.7, 1900, 200, trail=True, reach=1100)
way_on('Prop1', P1, L1)
on_wall('Landing', 'low', 4950, L1 + 420, 7, 1400, 200, color=DIM)
on_wall('Ledge2', 'low', 6480, L2 + 240, light=False, length=200, trail=True, reach=1000)
lit_frame('Cross1', CROSS1, upper(L2) - WIDE + 14, L2, 1)
on_wall('Ledge3a', 'high', 6600, L2 + 240, light=False, length=200, trail=True, reach=1000)      # beside the window
on_wall('Ledge3b', 'high', 9080, L2 + 240, 15.6, 1300, 200, trail=True, reach=1100)
way_on('Prop2', P2 - 60, L3)
p.wall_lamp('Gate', GATE_X, face + 60, L3 + 672, 90, 9, 1500, 260, color=DIM)
lit_frame('Cross2', CROSS2, upper(L3) - WIDE + 14, L3, 1)
on_wall('Ledge5a', 'high', 7930, L3 + 240, light=False, length=200, trail=True, reach=1000)
on_wall('Ledge5b', 'high', 5080, L3 + 240, 15.6, 1300, 200, trail=True, reach=1100)
way_on('Prop3', P3, L4)
on_wall('Ledge6', 'low', 3620, L4 + 240, light=False, length=200, trail=True, reach=1000)
p.wall_lamp('Inside', 1620, -1010, DECK + 760, 90, 11.1, 1100, 120, trail=True, reach=900)
p.post_lamp('Deck', 2050, 420, DECK, 90, 26.7, 1500, trail=True, reach=1000)
on_wall('Plate', 'low', 3240, DECK + 300, 17, 1600, 240, color=DIM)
on_wall('Plumb', 'low', 5950, DECK + 260, 11, 1600, 260, color=DIM)
on_wall('Station', 'low', 6900, STATION + 245, 9, 1500, 240, color=DIM)
p.ceiling_lamp('Lobby', 10300, -1150, L3 + 300, 0, 11.1, 1000, trail=True, reach=800)
p.ceiling_lamp('Corridor', 11800, -1800, L3 + 160, 0, 11.1, 1500, trail=True, reach=800)
on_wall('', 'low', 7000, FLOOR + 130, light=False, length=380, color=DIM)
# Only to see how large and how crooked it is: strips without a light of their own
for side, x, z in (('low', 5600, FLOOR + 110), ('low', 8400, FLOOR + 120), ('low', 9900, FLOOR + 115), ('low', 3900, FLOOR + 120), ('low', 11050, FLOOR + 118), ('high', 4600, FLOOR + 140), ('high', 6700, FLOOR + 130),
                   ('high', 8000, FLOOR + 150), ('high', 9300, FLOOR + 135), ('high', 10600, FLOOR + 140),
                   ('low', 10900, L2 + 120), ('low', 10080, L1 + 300), ('high', 10900, L4 + 200), ('high', 10200, L1 + 100), ('high', 5200, L1 + 120), ('low', 1600, L1 - 200), ('low', 1300, L4 + 400),
                   ('high', 1900, L4 + 100), ('high', 11000, L2 - 300), ('low', 8000, L4 - 300), ('low', 5400, L4 + 120), ('high', 3500, L2 - 100)):
    on_wall('', side, x, z, length=r.choice((180, 260, 360)), dead=r.random() < 0.2, color=DIM)
p.ceiling_lamp('Inside_2', 2900, -480, L4 + 160, 0, length=110, light=False, trail=True)
p.ceiling_lamp('Inside_3', 2800, -160, DECK + 160, 0, length=110, light=False, trail=True)
p.ceiling_lamp('Corridor_2', 11800, -2560, L3 + 160, 90, length=120, light=False, trail=True)

p.light_row('Row_Board', [leaning('low', 5480, STATION + 235), leaning('low', 5080, L1 + 480), leaning('low', 6900, L2 + 240), leaning('high', 7165, -600),
                          leaning('high', 8860, -900), (9880, face + 60, L3 + 560, 90), (10720, face + 60, L3 + 560, 90)],
            length=200, interval=0.45, thud=True, max_lights=0, cold=True)               # cold means power. One of them hangs above the window

# To the long lift: over the door, down the stairs, along the tunnel. Dark until the last lever
p.light_row('Row_Loop', [(2200, 1000, FLOOR + 330, 90), (2300, 60, FLOOR + 150, 180), (2200, -850, FLOOR - 270, 90), (1500, -800, FLOOR - 285, 90), (1100, -1700, FLOOR - 285, 180), (1100, -2900, FLOOR - 285, 180),
                         (260, -4225, FLOOR - 285, 135)],
            length=150, interval=0.5, thud=True, max_lights=3, light_intensity=9, light_radius=1100.0, cold=True)

p.haze('Board_Below_1', 7000, 1900, FLOOR + 150, 3300, 1000, 420, (0.029, 0.037, 0.031), noise=-0.5)
p.haze('Board_Below_2', 10100, 1900, FLOOR + 500, 1500, 1100, 900, (0.018, 0.023, 0.019), noise=-0.5)
p.haze('Board_Plate', 4300, 700, DECK - 420, 700, 420, 260, (0.016, 0.0205, 0.017), noise=-0.3)

# The end of the hall, right of the round gate: what the third cable feeds besides it. Four cabinets on a shelf, a cable from each of them goes up along the lean
G = 'End'
p.block(G, 11130, EAST + 4, 40, 1100, -2700, -2640, collide=False)
p.block(G, 11124, 11146, 34, 1106, -2706, -2622, collide=False)
for i in range(4):
    y = 180 + 260 * i
    tall = (330, 330, 250, 330)[i]
    p.block(G, 11210, 11470, y - 102, y + 102, -2641, -2640 + tall, collide=False)
    p.block(G, 11196, 11212, y - 84, y + 84, -2616, -2664 + tall, collide=False)             # door
    p.block(G, 11190, 11197, y + 58, y + 66, -2520, -2470, collide=False)                    # its handle
    for z in (-2612, -2580, -2548):
        p.block(G, 11192, 11197, y - 66, y + 40, z, z + 10, collide=False)                   # vents
    p.add(G, 'SM_Board_Insulator', 11340, y, -2640 + tall)
    if i != 2:                              # somebody took this one apart
        foot = (11340, y, -2640 + tall + 150)
        cable(foot, (11340, y - T * (TOP - foot[2]), TOP + 10), 0.5, G)
    else:
        for side in (-30, 25):
            p.turned(G, 11340 + side, y + side, -2640 + tall + 190, 110, 5, 5, 40 * side, 62, collide=False)
    p.turned(G, 11330, y, -2700, 420, 26, 26, 0, 45, collide=False)
p.block(G, 11300, 11380, 90, 1050, -2700 - 30, -2699, collide=False)
p.add('Light', 'SM_LightStrip', 11200, 570, -2280, yaw=180, scale=(1, 0.7, 0.8))
p.block(G, 11200, EAST, 565, 575, -2284, -2274, collide=False)
# and the cable that comes through the wall at the gate goes on to them, out of a box on the leaning wall
wire(G, (11240, 180, -2690), (11240, -752, -2189), 2.4)
wire(G, (11290, 180, -2690), (11290, -815, -2072), 2.4)
p.add(G, 'SM_Block', 11265, lower(-2140) + 14 * C, -2140 + 14 * S, yaw=90, pitch=LEAN, scale=(0.72, 1.5, 2.6))
for z in (-2245, -2035):
    p.add(G, 'SM_Block', 11265, lower(z) + 18 * C, z + 18 * S, yaw=90, pitch=LEAN, scale=(0.76, 1.62, 0.12))

# Far behind the window, on its left, the space of place_deep.py would end: more of its ceiling, and two paler pillars. Meters, meshes of build_kit_deep.py.
# (x, y) in the coordinates of that place. Seen from the ledge they are 1.1 and 1.7 km away
def deep(name, x, y, z, yaw=0.0, scale=(1, 1, 1)):
    p.add('Far/Left', f'SM_Deep_Far_{name}', -4200 - y * 100, 5600 + x * 100, z * 100 + 10000, yaw=yaw, scale=scale)


own = random.Random(77)
for y in (-1750, -2250, -2750):
    for x in (60, 560, 1060):
        deep(own.choice(('Ceiling_A', 'Ceiling_B')), x + 250, y + own.uniform(-8, 8), 420 + own.uniform(-9, 9), 90 * own.randrange(4) + own.uniform(-1, 1), (0.52, 0.52, 0.5 * own.uniform(0.92, 1.08)))
for x, y, size in ((372, -1190, 0.42), (440, -1750, 0.46)):
    for k in range(3):                      # three pieces on top of each other, never quite in line
        deep(('Trunk_A', 'Trunk_C', 'Trunk_B')[k], x + own.uniform(-5, 5), y + own.uniform(-5, 5), -640 + 360 * k, 90 * own.randrange(4) + own.uniform(-4, 4),
             (size * own.uniform(0.86, 1.1), size * own.uniform(0.86, 1.1), 0.92))
    for k in range(4):
        a = own.uniform(0, math.tau)
        deep(own.choice(('Mass_A', 'Mass_B')), x + 90 * size * math.cos(a), y + 90 * size * math.sin(a), -400 + 230 * k, own.uniform(0, 360), (size * 0.8, size * 0.8, size))

p.sound('Board_Hum', 'Hum_Loop', PLATE_X, PLATE_Y, DECK + 380, 0.4, 1800, 0.8)
p.sound('Board_Works', heard('Works_Loop', 'Rumble_Loop'), 7000, 1900, FLOOR + 200, 0.5, 8000, 0.7)
p.sound('Board_Wind', 'Wind_Loop', 5800, -400, -900, 0.35, 7000, 0.7)
p.sound('Board_Window', 'Wind_Open_Loop', LOAD_X, 1700, -1000, 0.5, 2600, 0.8)
p.sound('Board_Inside', 'Cavern_Loop', 2000, -700, DECK + 700, 0.4, 1500, 0.8)
p.sound('Board_Bob', 'Chains_Loop', px, py, hook - 60, 0.25, 2600, 0.5)

# --- 11. Loading, moods, falls --------------------------------------------------------------------------------------------------------------------------

p.here(-60, 12100, -3400, 3900, FLOOR - 700, TOP + 100, 'board')
p.here(-659, 1500, -5059, -3300, FLOOR - 700, FLOOR - 100, 'board')         # the tunnel behind Door_Loop, up to the corner of the shaft
AIR = dict(fog_density=0.006, fog_color=(0.0092, 0.0115, 0.0098), fog_glow=(0.029, 0.037, 0.031), ambient_intensity=0.08, ambient_color=(192, 210, 196), sun_intensity=0.04,
           sun_color=(200, 230, 210))
p.mood('Hall', -20, EAST + 60, -2700, 3700, FLOOR - 60, TOP + 60, fog_z=FLOOR + 200, **AIR)
p.mood('Inside', 1300, 3110, -1140, -240, DECK - 90, L4 + 350, like='inside', priority=1, blend=1.5)
p.mood('GateHall', 9910, 12000, -3300, -740, L3 - 70, L3 + 650, like='inside', priority=1, blend=1.5)
p.mood('Loop', 1430, 2450, -990, 860, FLOOR - 590, FLOOR + 350, like='inside', priority=1, blend=1.5)
p.mood('Tunnel', -659, 1430, -5059, -600, FLOOR - 560, FLOOR - 180, like='inside', priority=1, blend=1.5)
# From the middle of the bridge to the ledge behind the window: the mist of the space outside. fog_z is at -430 m of the map, as in place_descent.py
# It is the third look at the tower that is being built there, so its light has changed: the lamps behind the haze burn low and warm now
p.mood('Window', 6560, 8900, -500, 1500, L2 - 30, L2 + 420, like='deep', priority=1, blend=3.5, fog_z=0,
       fog_color=(0.026, 0.020, 0.038), fog_glow=(0.215, 0.112, 0.052), ambient_color=(195, 165, 185), sun_color=(255, 200, 145), sun_intensity=0.2)


def fall(name, x0, x1, y0, y1, z0, z1, back, yaw):
    return p.fall_zone(f'Fall_Board_{name}', x0, x1, y0, y1, z0, z1, back, yaw)


# Before the first sphere a fall leads back to the last safe spot of the way. The deck, the bridge, the far side and the lift have none: there the spheres count
fall('Entry', 60, 2600, -2600, 1500, -1900, 500, (1900, 380, 0), 0)
fall('Prop1', 2601, 3400, -2600, 1500, L1 + 60, 500, (2560, 390, 0), 0)
fall('Ledge1', 2601, 6060, -2600, 700, -1800, L1 + 59, (3420, -1330, L1), 0)
fall('Ledge2', 6061, 7950, -2600, 300, -2150, L2 + 400, (6700, -1040, L2), 0)
fall('Ledge3', 6600, 9700, 301, 2400, -2110, L2 + 400, (7250, 1090, L2), 0)
back = fall('Prop2', 8620, 11500, -1200, 300, -3100, L2 + 100, (9080, -560, L3), 180)
p.link(back, later_views=[{'struct': 'StratumLaterView', 'after': L('Lever_Supply'), 'yaw': p.yaw}])      # then the way on is the gate
fall('Ledge5', 7300, 9700, 600, 2700, -3100, -2111, (7950, 1590, L3), 180)
fall('Hanging', 4600, 7299, 600, 2700, -3100, -2111, (6760, 1500, L3), 180)
fall('Prop3', 4000, 4599, 301, 2700, -3900, -1950, (4820, 1600, L3), 180)
fall('Ledge6', 2300, 4700, -400, 300, -3950, -2400, (3760, -70, L4), 180)

p.reflection('Board_Hall', 5800, -100, -1700, 7000)
p.reflection('Board_Deck', 2700, 1000, DECK + 200, 1500)
p.reflection('Board_Far', 6300, 1100, DECK + 220, 1800)
p.reflection('Board_Station', 6900, -1450, STATION + 200, 1500)
p.reflection('Board_GateHall', 10300, -1150, L3 + 220, 900)

# --- 12. The way, for the automatic player ------------------------------------------------------------------------------------------------------------------

def down(y, z0, edge):
    """Height of a buttress at y, which begins at height z0 where y is `edge`."""
    return z0 - (edge - y) * T


p.go('walk', 420, 0, 0)
p.go('shot', '01_Entrance', 4, -10)
p.go('expect', 'Sphere_Leaning')
p.go('walk', 780, 60, 0)
p.go('walk', 960, 380, 0)
p.go('walk', 2600, 380, 0)
p.go('walk', 2900, 330, 0)
p.go('walk', 2970, 190, down(190, 0, 263))
p.go('walk', P1, -500, down(-500, 0, 263))
p.go('shot', '02_FirstProp', 25, -22)
p.go('walk', P1, -1270, L1)
p.go('walk', 3100, -1330, L1)
p.go('walk', 3800, -1330, L1)


def on_from_ledge1(second):
    """Walked twice: down to the gate for the first time, and again from the station."""
    p.go('walk', 5250, -1015, L1)
    p.go('walk', 6170, -1015, L2)
    p.go('walk', 6800, -1040, L2)
    p.go('walk', CROSS1, -1000, L2)
    p.go('walk', CROSS1, 100, L2)
    p.go('shot', '18_LookingBack' if second else '03_FirstBridge', 180 if second else 0, -12)
    p.go('walk', CROSS1, 1080, L2)
    if not second:
        p.go('shot', '03_WindowClosed', 68, 14)
    p.go('walk', 7280, 1100, L2)
    if second:                              # the block is still on its way when one gets here
        p.go('walk', 7560, 1200, L2)
        p.go('shot', '18_WindowOpening', 90, 14)
        p.go('wait', 'Board_Load', 0.5)
        p.go('shot', '18_Window', 92, 4)
        p.go('shot', '18_WindowLeft', 48, 2)
        p.go('shot', '18_WindowUp', 100, 36)
    p.go('walk', 7900, 1090, L2)
    p.go('jump', 8070, 1090, 8430, 1090, L2)
    p.go('walk', 9100, 1100, L2)
    p.go('walk', 9285, 1110, L2)
    p.go('walk', 9330, 980, down(980, L2, 1042))
    p.go('walk', P2, 700, down(700, L2, 1042))
    p.go('walk', P2, -490, L3)


p.go('jump', 3970, -1330, 4330, -1330, L1)
p.go('walk', 4500, -1200, L1)
p.go('walk', 4780, -1010, L1)
on_from_ledge1(False)
p.go('shot', '04_ClosedGate', -8, 6)
p.go('walk', 9080, -560, L3)
p.go('walk', CROSS2, -300, L3)
p.go('walk', CROSS2, 1540, L3)
p.go('walk', 8760, 1590, L3)
p.go('walk', 7800, 1590, L3)
p.go('expect', 'Sphere_Prop')
p.go('jump', 7630, 1590, 7270, 1590, L3)
p.go('walk', 6800, 1560, L3)
p.go('walk', 6680, 1330, L3)
p.go('walk', 6100, 1330, L3 - 34)
p.go('walk', 5500, 1330, L3)
p.go('walk', 5200, 1600, L3)
p.go('walk', 4640, 1610, L3)
p.go('walk', 4510, 1600, L3)
p.go('walk', 4470, 1470, down(1470, L3, 1533))
p.go('walk', 4490, 1200, down(1200, L3, 1533))
p.go('shot', '05_PlumbLine', -10, -36)
p.go('walk', P3, 900, down(900, L3, 1533))
p.go('walk', P3, 10, L4)
p.go('walk', 4250, -60, L4)
p.go('walk', 3120, -60, L4)
p.go('walk', 2900, -150, L4)
p.go('walk', 2900, -900, L4)
p.go('walk', 2630, -900, L4)
p.go('walk', 1980, -870, DECK + 612)
p.go('shot', '06_Inside', 180, -2)
p.go('walk', 1700, -900, DECK + 500)
p.go('walk', 1640, -560, DECK + 500)
p.go('walk', 2650, -560, DECK)
p.go('walk', 2800, -520, DECK)
p.go('walk', 2800, 420, DECK)
p.go('walk', 2760, 640, DECK)
p.go('expect', 'Sphere_Board')
p.go('shot', '07_SwitchPlate', 42, 2)
p.go('walk', 3110, A_Y, DECK)
p.go('use', 'Lever_A')
p.go('sleep', 1.5)
p.go('shot', '08_PowerForTheBridge', 20, -4)
p.go('wait', 'Board_Bridge', 1)
p.go('wait', 'Board_Slide_B', 1)
p.go('walk', 3120, 1690, DECK)
p.go('walk', 4300, 1700, BRIDGE_Z)
p.go('walk', 5230, 1700, DECK)
p.go('walk', 5560, 1640, DECK)
p.go('shot', '09_PlumbBob', -52, 6)
p.go('walk', 6000, 1780, DECK)
p.go('walk', 6400, FAR_Y, DECK)
p.go('use', 'Lever_B2')
p.go('sleep', 1.5)
p.go('shot', '10_PowerForTheLift', -36, 4)
p.go('wait', 'Board_Bridge', 0)
p.go('walk', 6480, 900, DECK)
p.go('walk', 6900, 720, DECK)
p.go('walk', 7900, LIFT_Y, DECK)
p.go('walk', LIFT_X, LIFT_Y, DECK)
p.go('use', 'Button_Board_Lift')
p.go('ride', 'Board_Lift', 0.55, '11_LeaningLift', 120, -18)
p.go('wait', 'Board_Lift', 1)
p.go('walk', 7900, lower(STATION) + LIFT_OUT, STATION)
p.go('walk', 7350, -1500, STATION)
p.go('expect', 'Sphere_Supply')
p.go('walk', 6600, -1500, STATION)
p.go('shot', '12_LastLever', 110, -10)
p.go('use', 'Lever_Supply')
p.go('walk', 6440, -1440, STATION)
p.go('wait', 'Board_Gate_R', 1)
p.go('wait', 'Board_Bridge', 1)             # it comes out for the last time and stays
p.go('shot', '13_AllThree', 100, -42)
p.go('walk', 5500, -1420, STATION)
p.go('jump', 5290, -1400, 5080, -1400, L1 + 220)
p.go('jump', 4975, -1290, 4975, -1080, L1)
on_from_ledge1(True)
p.go('walk', 9560, -450, L3)
p.go('walk', GATE_X, -400, L3)
p.go('shot', '19_OpenGate', -90, 2)
p.go('walk', GATE_X, -900, L3)
p.go('walk', GATE_X, -1400, L3)
p.go('walk', 11500, -1400, L3)
p.go('walk', 11800, -1420, L3)
p.go('walk', 11800, -2700, L3)
p.go('wait', 'Board_Door', 1)
p.go('walk', 11800, -2990, L3)

p.bench('430_BoardEntrance', 300, 0, 165, 4, -10)
p.bench('431_BoardBridge', CROSS1, 100, L2 + 165, 180, -12)
p.bench('432_BoardPlate', 2760, 640, DECK + 165, 42, 2)
p.bench('433_BoardPlumb', 5560, 1640, DECK + 165, -52, 6)
p.bench('434_BoardStation', 6440, -1440, STATION + 165, 100, -42)
p.bench('435_BoardWindow', 7560, 1200, L2 + 165, 92, 4)                     # the block hangs in front of it. As after the last lever: -StratumBenchHide=Board_Load
p.bench('436_BoardWindowUp', 7560, 1200, L2 + 165, 110, 30)
hang_rods()
RESULT = p.finish()
RESULT['look'] = works_look.dress(p, works_look.BOARD, {'Row_Board': 'M_Light', 'Row_Loop': 'M_Light'})        # these two are power, they stay white
