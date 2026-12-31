"""`dawn`, place 16 of L_Strata: up out of the layer, and for the first time there is no wall. See docs/spoilers/WORLD_PLAN.md.
Needs build_kit_dawn.py, build_kit_builders.py, build_kit_drain.py (rings on the water), build_kit_mist.py (puddles, channels and covers in the floor, steel plates, doors, cloth, glass), build_kit_deep.py (its row 'Horizon'), build_kit_pipes.py (and the shared kits). The door behind the player is `Builders_Door`, it stands in the wall of `builders`.

The way (cm, own coordinates, +X leads in, -Y is where the horizon is):
  First flight    10 m up through the dark mass, one lamp
  Drip room       the mist above is wet, it comes through a slit in the ceiling, together with the first pale light. A dam leads through the pool
  Second flight   10 m up along five slits, each one wider than the last
  Last roof       the hall below the roof that nobody closed: eight fields are open, the plates for them are still stacked here, one hangs in its ropes
  Third flight    15 m up along two walls. It ends in the open fields and turns to -Y on the way, so that the horizon is what one walks up to
  The roof        a house with light, a mast, a railing, somebody's spyglass. The shaft stands on the horizon, a dark column with one cold light
  The bridge      over a canyon between two roofs to the edge where `mist` begins. It is broken: one plate is missing
  The houses      so one goes down a stair and over the roofs in front of the block, through the attic of somebody who built kites, over a duct to the light (Sphere_Roofs) and back
  The canyon      Lever_Plate: a crane takes the plate that hangs in the hall and lays it into the bridge. A cage goes up its tower, back to the roof
  The plate       over it to the edge
  The ropeway     loop L7: beside the way out hangs a car on a rope that goes off to the mountain, and its button is dead. Later one comes back with it, see place_mist.py

The horizon (roofs, towers, the shaft) belongs to no place: `mist`, `stacks` and `chain` see it too. Its actors carry the tag Far_Horizon, are always loaded and are only
shown while the player is in one of the zones of Area_horizon. It is always the same, so it goes along with the player from place to place.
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
import country
import place_lib
import strata
import round_place as rp
import build_kit_builders as builders
import build_kit_dawn as kit
import build_kit_cable as ropeway
importlib.reload(country)
importlib.reload(place_lib)
importlib.reload(rp)
importlib.reload(builders)
importlib.reload(kit)
importlib.reload(ropeway)
from place_lib import ACT, CLIP, COLD, L, WARM, quiet

p = place_lib.Place('dawn')
r = p.rng

# --- To tune ------------------------------------------------------------------------------------

A, B, TOP = 1000.0, 2000.0, 3500.0      # floors of the two rooms, and the roof
PALE = (232, 236, 240)                  # light that came through the mist
STAIR, RISE = 800.0, 500.0

DRIP = (2600.0, 4500.0, -900.0, 900.0, 1700.0)          # inner size of the first room, ceiling
POOL = (3000.0, 4100.0, -480.0, 480.0)
DAM = -160.0                            # middle of the way through the pool, 160 wide
SLIT = (3080.0, 4020.0, 120.0, 250.0)
UP_2 = -600.0                           # y of the second flight
HALL = (6500.0, 9000.0, -1300.0, 1300.0, 3390.0)        # the second room. Above its ceiling lie the plates of the roof
WALL_Y, TURN_X = 1130.0, 8820.0         # middle of the third flight, along +X and then along -Y
OPEN = (7350.0, 8950.0, 0.0, 1200.0)    # the fields nobody closed, 4 x 2 plates
EDGE = -2800.0                          # of the roof, where the railing stands
CANYON = (10000.0, 11200.0)
BRIDGE = -2200.0
END = 12000.0                           # here begins `mist`
HOUSE = (7650.0, -1350.0)               # turned by 90: its door looks at whoever comes up, its window to +X
CABIN = (8380.0, -330.0)                # carries Sphere_Dawn
GLASS = (8650.0, -2690.0)

# The shaft is 10 km away, further than one can see in any mist. This one stands closer and is smaller by the same share, in the true direction as seen from here
SHAFT = (-7900.0, -260000.0)
SHAFT_SCALE = 0.58
TOWARDS_SHAFT = math.degrees(math.atan2(SHAFT[1] - GLASS[1], SHAFT[0] - GLASS[0]))

# Mist and light of the first horizon. docs/spoilers/WORLD_PLAN.md: clear layers, near things dark and sharp, far ones pale. The second fog is the sea of mist below the roofs.
# The light stands low, a little to the right of the shaft, so the glow of the mist lies right above the horizon and everything in front of it is a silhouette
# The mist gets thicker upwards, twice as thick every 290 m: the falloff is below 0. That takes the layer above out of sight without a single surface in front of it, and at the height of the
# roofs all is as clear as before. The second layer is the sea of mist below, as ever
OPEN_AIR = dict(fog_density=0.0050, fog_height_falloff=-0.0350, fog_color=(0.055, 0.067, 0.081), fog_glow=(0.212, 0.161, 0.110),
                second_fog_density=0.060, second_fog_height_falloff=0.50, second_fog_height_offset=-5800.0,
                ambient_intensity=0.20, ambient_color=(196, 212, 230), sun_intensity=0.9, sun_color=(255, 240, 220), sun_pitch=-kit.GLOW_PITCH, sun_yaw=kit.GLOW_YAW + 180,
                exposure=1.6, fog_z=TOP)


def wall(group, x0, x1, y0, y1, z0, z1, collide=True):
    p.block(group, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), z0, z1, collide)


# --- Flights ------------------------------------------------------------------------------------

def flight(group, x, y, z, last=False):
    """8 m of stairs along +X in a shaft of its own: mass below them, walls beside them, a ceiling that goes up in steps."""
    p.add('Way/Stairs', 'SM_Stair', x, y, z - 0.5, collide=True)
    for i in range(4):
        x0, x1 = x + 200 * i, x + 200 * (i + 1)
        wall(group, x0, x1, y - 300, y + 300, z - 400, z + 125 * i - 44)
        wall(group, x0, x1, y - 300, y + 300, z + 125 * (i + 1) + 270 + 6 * (i % 2), z + 125 * (i + 1) + 520)
    for i in range(3):                      # ribs of the mass, and what runs along it
        for side in (-1, 1):
            at = x + 130 + 270 * i + 60 * (side > 0)
            wall(f'{group}/Ribs', at, at + 46, y + side * 172, y + side * 190, z + (at - x) * 0.625 - 60, z + (at - x) * 0.625 + 420, False)
    for k, (side, up, thick) in enumerate(((1, 262, 0.14), (1, 238, 0.09), (-1, 256, 0.11))):
        p.add(f'{group}/Pipes', 'SM_Pipe', x, y + side * (166 - 14 * thick), z + up, pitch=-58, scale=(thick, thick, 0.945))


def shaft_walls(group, x0, x1, y, z0, z1, sides=(-1, 1)):
    for side in sides:
        for i in range(max(1, round((x1 - x0) / 420))):        # in pieces, each a little further in or out
            n = max(1, round((x1 - x0) / 420))
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            wall(group, a, b, y + side * (180 + r.choice((0, 0, 5, 9))), y + side * 300, z0, z1)


G = 'First'
for box in ((0, 600, -280, 280, -100, 0), (0, 600, -280, 280, 300, 400), (0, 600, -280, -180, 0, 300), (0, 600, 180, 280, 0, 300)):        # not a cm into `builders`
    wall(G, *box)
flight(G, 600, 0, 0)
wall(G, 1400, 1700, -300, 300, 100, 500)
# Above the landing something fell through long ago. Pale light comes down there, and in it hangs a kite: the first sign that there is wind and open air further up
WELL = (1440.0, 1680.0, -60.0, 180.0)           # the opening
wx0, wx1, wy0, wy1 = WELL
for box in ((1400, wx0, -300, 300, 800, 1020), (wx1, 1700, -300, 300, 800, 1020), (wx0, wx1, -300, wy0, 800, 1020), (wx0, wx1, wy1, 300, 800, 1020)):
    wall(G, *box)
for i in range(3):                              # its walls, in floors that don't quite lie above each other
    z0, z1, o = 1020 + 190 * i, 1020 + 190 * (i + 1), (0, 9, -6)[i]
    for box in ((wx0 - 100, wx0 - o, wy0 - 100, wy1 + 100), (wx1 + o, wx1 + 100, wy0 - 100, wy1 + 100), (wx0 - o, wx1 + o, wy0 - 100, wy0 - o), (wx0 - o, wx1 + o, wy1 + o, wy1 + 100)):
        wall(f'{G}/Well', *box, z0, z1, False)
# It goes on up through more floors than one can count, each one paler than the one below it: there is mist in it, and a long way up it is bright
UP_THERE = ((14, -6, 10, -22), (-20, -40, 4, 6), (34, 8, -16, -44), (6, -62, 38, 0), (52, -20, 22, -58), (24, -52, 60, -30))         # by how much each floor sticks out into it: west, east, south, north
STOREY = 290.0
for i, (a, b, c, d) in enumerate(UP_THERE):
    z0, z1 = 1590 + STOREY * i, 1592 + STOREY * (i + 1)
    ax0, ax1, ay0, ay1 = wx0 + a, wx1 + b, wy0 + c, wy1 + d
    for box in ((wx0 - 100, ax0, wy0 - 100, wy1 + 100), (ax1, wx1 + 100, wy0 - 100, wy1 + 100), (ax0, ax1, wy0 - 100, ay0), (ax0, ax1, ay1, wy1 + 100)):
        wall(f'{G}/Up_{i}', *box, z0, z1, False)
    dark = f'{G}/Up_{max(i - 1, 0)}'                # what crosses it stands in front of the mist of its floor
    for k in range(2 + i % 2):
        u, turned = (0.28 + 0.5 * k + 0.13 * (i % 3)) % 1.0, 90 * ((i + k) % 2)
        x, y = (ax0 + (ax1 - ax0) * u, (ay0 + ay1) / 2) if turned else ((ax0 + ax1) / 2, ay0 + (ay1 - ay0) * u)
        p.turned(dark, x, y, z0 + 60 + 95 * k, 330, (16, 7, 24)[(i + k) % 3], (12, 7, 9)[(i + 2 * k) % 3], turned + (4, -7, 2, 9)[(i + k) % 4], (0, 3, -2)[k % 3], collide=False)
    if i in (1, 3, 4):                              # a landing with its railing, seen from below
        wall(dark, ax0 - 5, ax0 + 58, ay0 - 5, ay1 + 5, z0 + 196, z0 + 206, False)
        for h in (250, 290):
            wall(dark, ax0 + 52, ax0 + 56, ay0 - 5, ay1 + 5, z0 + h, z0 + h + 4, False)
p.single('Dawn_Pale_First', 'SM_Block', (wx0 + wx1) / 2, (wy0 + wy1) / 2, 1602 + STOREY * len(UP_THERE), scale=((wx1 - wx0 + 60) / 100, (wy1 - wy0 + 60) / 100, 0.2), material='M_Dawn_Pale', folder='First')
for x, y, top, long, yaw, pitch in ((1492, 40, 1066, 210, 84, 7), (1640, 92, 1212, 190, 97, -9), (1560, 150, 1392, 250, 4, 5)):        # bars that still stick out of its edge
    p.turned(f'{G}/Well', x, y, top, long, 5, 5, yaw, pitch, collide=False)
for x, y, z, a, b, c, yaw in ((1470, -140, 500, 62, 48, 40, 24), (1436, -96, 500, 36, 30, 22, 61), (1500, -166, 500, 40, 26, 58, -12)):                                       # what fell, swept to the side
    p.turned(f'{G}/Well', x, y, z + c - 3, a, b, c, yaw, r.uniform(-9, 9), collide=False)
KITE = (1572.0, 84.0, 838.0)
hung = p.drifter('Dawn_Kite', 'SM_Dawn_Kite', *KITE, yaw=20, turn=6)
for part_of in ('Sticks', 'Line'):
    p.attach(p.single(f'Dawn_Kite_{part_of}', f'SM_Dawn_Kite_{part_of}', *KITE, 20, folder='First'), hung, 'mesh')
p.turned(f'{G}/Well', KITE[0], KITE[1], KITE[2] + kit.KITE + 5, 330, 6, 6, 97, 1.5, collide=False)          # the bar its line has caught on
flight(G, 1700, 0, 500)
shaft_walls(G, 600, 2500, 0, -400, 1520)
for x0, x1, up in ((60, 150, 30), (330, 380, 0), (505, 560, 12)):           # the passage is part of the old mass: it never was a corridor
    for side in (-1, 1):
        wall(f'{G}/Ribs', x0 + 22 * side, x1 + 22 * side, side * 158, side * 184, 0, 300, False)
    wall(f'{G}/Ribs', x0, x1, -180, 180, 276 - up / 2, 304, False)

# --- The drip room --------------------------------------------------------------------------------

G = 'Drip'
x0, x1, y0, y1, high = DRIP
p.room(G, x0, x1, y0, y1, A, high, doors=[('-x', -180, 180, 290), ('+x', UP_2 - 180, UP_2 + 180, 290)], floor=False, ceiling=False)
px0, px1, py0, py1 = POOL
for box in ((x0 - 100, px0, y0 - 100, y1 + 100), (px1, x1 + 100, y0 - 100, y1 + 100), (px0, px1, y0 - 100, py0), (px0, px1, py1, y1 + 100)):
    wall(f'{G}/Floor', *box, A - 200, A)
wall(f'{G}/Floor', px0 - 20, px1 + 20, py0 - 20, py1 + 20, A - 160, A - 36)     # shallow, one can wade through it
for i in range(7):                              # the dam, plates that never lay quite even
    a = px0 + (px1 - px0) * i / 7
    p.turned(f'{G}/Dam', a + (px1 - px0) / 14, DAM + r.uniform(-7, 7), A + 5 + r.choice((-3, 0, 2)), (px1 - px0) / 7 - 5, 170, 60, r.uniform(-1.4, 1.4))
for a, b, c, d in ((px0 - 24, px0, py0 - 24, py1 + 24), (px1, px1 + 24, py0 - 24, py1 + 24), (px0, px1, py0 - 24, py0), (px0, px1, py1, py1 + 24)):      # its rim
    wall(f'{G}/Rim', a, b, c, d, A - 10, A + 7)
p.mover('Dawn_Pool', 'SM_Water_Disc', (px0 + px1) / 2, 0, A - 11, (0, 0, 0.05), 10, scale=(0.78, 0.78, 1), sounds=None, cycle_pause=1.0, cycle_ramp=0.05,       # see place_drain.py
        loop_sound='None', start_sound='None', stop_sound='None')
for i in range(6):                              # what the light falls on: a broken floor in the middle of the pool. On the water itself it would only be a teal patch
    a = px0 + (px1 - px0) * i / 6
    p.turned(f'{G}/Island', a + (px1 - px0) / 12, 186 + r.uniform(-14, 14), A + r.choice((-5, 1, 6, 3)), (px1 - px0) / 6 - r.uniform(5, 26), (190, 224, 150, 212, 176, 120)[i], 70, r.uniform(-3, 3), r.uniform(-1.5, 1.5))
sx0, sx1, sy0, sy1 = SLIT
for a, b, c, d in ((x0 - 100, sx0, y0 - 100, y1 + 100), (sx1, x1 + 100, y0 - 100, y1 + 100), (sx0, sx1, y0 - 100, sy0), (sx0, sx1, sy1, y1 + 100)):
    wall(f'{G}/Ceiling', a, b, c, d, high, high + 100)
for a, b, c, d in ((sx0 - 60, sx0, sy0 - 60, sy1 + 60), (sx1, sx1 + 60, sy0 - 60, sy1 + 60), (sx0, sx1, sy0 - 60, sy0), (sx0, sx1, sy1, sy1 + 60)):       # the slit goes up a long way
    wall(f'{G}/Slit', a, b, c, d, high - 34, high + 900)
p.single('Dawn_Pale_Drip', 'SM_Block', (sx0 + sx1) / 2, (sy0 + sy1) / 2, high + 880, scale=((sx1 - sx0 + 60) / 100, (sy1 - sy0 + 60) / 100, 0.2), material='M_Dawn_Pale', folder='Drip')
for i, (a, c) in enumerate(((2850, 660), (4290, 640), (2860, -690), (3560, -700))):     # posts with collars
    wall(f'{G}/Posts', a - 70, a + 70, c - 70, c + 70, A, high)
    wall(f'{G}/Posts', a - 92, a + 92, c - 92, c + 92, A, A + 46 + 8 * i)
    wall(f'{G}/Posts', a - 100, a + 100, c - 100, c + 100, high - 90, high, False)
    wall(f'{G}/Posts', a - 84, a + 84, c - 84, c + 84, high - 210 - 10 * i, high - 170, False)
for c in (-690, 650):                           # beams between them
    wall(f'{G}/Beams', x0, x1, c - 38, c + 38, high - 72, high + 5, False)
for a in (2850, 4290):
    wall(f'{G}/Beams', a - 34, a + 34, y0, y1, high - 60, high + 5, False)
for i in range(9):                              # fields on the walls
    a = x0 + 105 + 211 * i
    if i % 3 != 1:
        wall(f'{G}/Fields', a - 88, a + 88, y1 - 14 - 5 * (i % 2), y1 + 10, A + 60 + 130 * (i % 2), high - 130 - 90 * (i % 3), False)
    if i % 4 != 2:
        wall(f'{G}/Fields', a - 88, a + 88, y0 - 10, y0 + 12 + 6 * (i % 2), A + 40 + 150 * ((i + 1) % 2), high - 100 - 120 * (i % 2), False)
for k, (c, z, thick) in enumerate(((y1 - 52, high - 250, 0.42), (y1 - 40, high - 330, 0.24), (y1 - 118, high - 236, 0.18))):    # pipes, one ends broken over the floor
    for i in range(2 if k != 1 else 1):
        p.add(f'{G}/Pipes', 'SM_Pipe', x0 - 20 + 970 * i, c, z, pitch=-90, scale=(thick, thick, 0.98))
for a, c in ((3300, 185), (3560, 178), (3860, 190)):
    p.add('Water/Drops', 'SM_Drops', a, c, high - 30, scale=(0.42, 0.14, 1))
for i, (a, c) in enumerate(((3260, 5), (3710, -12), (3950, 395))):              # and some fall into the water
    p.add('Water/Drops', 'SM_Drops', a, c, high - 40, scale=(0.05, 0.05, 1))
    p.add('Water/Rings', 'SM_Drain_Rings', a, c, A - 9.6 + 0.2 * i, yaw=70 * i, scale=(0.26, 0.26, 1))
p.reflection('Dawn_Drip', 3550, 0, A + 260, 1500, 0.9)

# --- The second flight -----------------------------------------------------------------------------

G = 'Second'
flight(G, 4600, UP_2, A)
wall(G, 5400, 5600, UP_2 - 300, UP_2 + 300, A + 100, A + 500)
wall(G, 5400, 5600, UP_2 - 300, UP_2 + 300, A + 800, A + 1020)
flight(G, 5600, UP_2, A + 500)
shaft_walls(G, 4600, 6400, UP_2, A - 400, B + 520, (1,))
SLITS = []                                      # x, width, height of the floor
for i, wide in enumerate((22, 34, 48, 66, 90)):
    a = 4860 + 345 * i
    SLITS.append((a, wide, A + (a - 4600) * 0.625 if a < 5400 else A + 500 if a < 5600 else A + 500 + (a - 5600) * 0.625))
at = 4600.0
for a, wide, z in SLITS + [(6400, 0, B)]:       # the wall between them
    wall(G, at, a - wide / 2, UP_2 - 300, UP_2 - 180, A - 400, B + 520)
    if wide:
        wall(G, a - wide / 2, a + wide / 2, UP_2 - 300, UP_2 - 180, A - 400, z + 62)
        wall(G, a - wide / 2, a + wide / 2, UP_2 - 300, UP_2 - 180, z + 262, B + 520)
        for side in (-1, 1):                    # it is a deep one
            wall(f'{G}/Slits', a + side * wide / 2, a + side * (wide / 2 + 30), UP_2 - 340, UP_2 - 290, z + 30, z + 300, False)
        p.single(f'Dawn_Pale_{len(SLITS)}_{round(a)}', 'SM_Block', a, UP_2 - 226 - wide * 0.5, z + 162, scale=(wide / 100 + 0.3, 0.1, 2.5), material='M_Dawn_Pale', folder='Second')
    at = a + wide / 2

# --- The last roof ----------------------------------------------------------------------------------

G = 'Hall'
x0, x1, y0, y1, high = HALL
p.room(G, x0, x1, y0, y1, B, high, doors=[('-x', UP_2 - 180, UP_2 + 180, 290)], ceiling=False)
ox0, ox1, oy0, oy1 = OPEN
STAIRS = ((6800, WALL_Y, B, 0), (7850, WALL_Y, B + RISE, 0), (TURN_X, 800, B + 2 * RISE, -90))
for a, c, z, yaw in STAIRS:
    p.add('Way/Stairs', 'SM_Stair', a, c, z - 0.5, yaw=yaw, collide=True)
LANDINGS = ((7600, 7850, 960, y1, B + RISE), (8650, x1, 800, y1, B + 2 * RISE))
for i, (a, b, c, d, z) in enumerate(LANDINGS):
    wall('Way/Landings', a, b, c, d, z - 40, z)
    wall('Way/Landings', a + 8, b - 8, c + 8, c + 40, z - 78, z - 39, False)
for a, b, c, d, z in ((7600, 7840, 969, 969, B + RISE), (8659, 8659, 809, 966, B + 2 * RISE)):
    p.rail('Way/Rail', a, c, b, d, z)
for a, c, z in ((7660, 1010, B + RISE - 40), (8710, 860, B + 2 * RISE - 40), (8250, 1000, B + 700), (8640, 420, B + 1180)):         # what carries all that
    wall('Way/Posts', a - 14, a + 14, c - 14, c + 14, B, z)
    wall('Way/Posts', a - 34, a + 34, c - 34, c + 34, B, B + 12)
for a, c, z, yaw in ((8250, WALL_Y, B + 700, 90), (TURN_X, 420, B + 1200, 0), (7200, WALL_Y, B + 200, 90)):
    p.turned('Way/Posts', a, c, z - 8, 320, 26, 22, yaw, collide=False)
WIDE, LONG = builders.BLOCK[0], builders.BLOCK[1]
CLOSED = []
for i in range(-4, 8):                          # the plates of the roof. From below one sees their fields, from above their joints
    for j in range(-4, 4):
        a, c = OPEN[0] + (i - 2) * WIDE + WIDE / 2, OPEN[2] + j * LONG + LONG / 2
        if i >= 2 and i < 6 and j in (0, 1):
            continue
        if c - LONG / 2 < EDGE + 380 or a + WIDE / 2 > CANYON[0] - 230:
            continue
        CLOSED.append((a, c))
        p.add('Roof/Plates', 'SM_Builders_Block', a, c, TOP - r.choice((0.0, 0.5, 1.2, 0.8)), yaw=r.choice((0, 180)), collide=True)
for c in (-600, 0, 600):                        # beams below them, those of the open fields wait for their plates
    wall(f'{G}/Beams', x0, x1 if c <= 0 else ox0, c - 32, c + 32, high - 90, TOP - 98, c > 0)
for a in (6950, ox0, 8150):
    wall(f'{G}/Beams', a - 26, a + 26, y0, y1 if a <= ox0 else -30, high - 60, TOP - 98.6, False)
wall(f'{G}/Beams', 8150 - 26, 8150 + 26, -30, oy1 + 40, high - 40, TOP - 101, False)
wall(f'{G}/Beams', ox1 + 4, x1 + 100, y0, y1 + 100, high, TOP - 5)      # around the plates, low enough that none of it comes through them, and behind their edge
wall(f'{G}/Beams', x0 - 100, x1 + 100, oy1, y1 + 100, high, TOP - 5.4)
wall(f'{G}/Beams', ox0, ox1 + 10, oy1 - 14, oy1, high - 30, TOP - 40, False)
for i in range(5):                              # and beams along the walls that the plates lie on
    a = x0 + 250 + 500 * i
    for side, d in ((-1, y0), (1, y1)):
        wall(f'{G}/Walls', a - 45, a + 45, d - side * 34, d + side * 5, B, high + 5, side < 0)
        # They run into the uprights: a gap of 25 cm between them is a dotted line of light from the other side of the hall
        wall(f'{G}/Walls', a + 40, a + 460, d - side * (10 + 6 * (i % 2)), d + side * 5, B + 80 + 160 * (i % 2), B + 640 + 90 * (i % 3), False)
        wall(f'{G}/Walls', a + 41, a + 459, d - side * (12 + 5 * (i % 3)), d + side * 5, B + 800, high - 90 - 70 * (i % 2), False)
for i in range(4):
    c = y0 + 320 + 610 * i
    wall(f'{G}/Walls', x1 - 26, x1 + 5, c - 50, c + 50, B, high + 5, False)
    if i != 1:
        wall(f'{G}/Walls', x0 - 5, x0 + 26, c - 50, c + 50, B, high + 5, False)
# The plates have deep fields below, and where one reaches over the wall the mist outside shone in through it. So the walls go on up into the fields
for a, b, c, d in ((x0 - 60, x1 + 60, y0 - 52, y0 - 12), (x0 - 52, x0 - 12, y0 - 12, oy1), (x1 + 12, x1 + 52, y0 - 12, 0)):
    wall(f'{G}/Walls', a, b, c, d, high - 20, TOP - 47, False)
for a, c, n, turn in ((7050, -880, 4, 2), (8330, -800, 9, 91), (8300, -180, 3, 88), (7050, 330, 2, -3)):       # what is left of them, ready for the next lift
    for i in range(n):
        p.add(f'{G}/Stacks', 'SM_Builders_Block', a + r.uniform(-10, 10), c + r.uniform(-10, 10), B + 112 + 118 * i, yaw=turn + r.uniform(-2.5, 2.5), collide=True)
        for side in (-1, 1):
            t = math.radians(turn)
            p.turned(f'{G}/Stacks', a - side * 210 * math.sin(t), c + side * 210 * math.cos(t), B + 13 + 118 * i, 330, 14, 13, turn, collide=False)
# The last plate hangs above its field, on a crane that somebody left standing in the canyon. The beam that carries it still lies on two trestles on the roof. Lever_Plate sends it
# to the place where one is missing: into the gap of the bridge. See "The crane" further down
HANGS = (*kit.PLATE[:2], TOP + kit.PLATE[2])
GANTRY = TOP + kit.YOKE
for a in (7080, 9210):
    for side in (-1, 1):
        p.turned('Hoist', a, 560 + side * 14, TOP + 424, 26, 26, 450, 90, side * 23, collide=False)
    wall('Hoist', a - 24, a + 24, 520, 600, GANTRY - 48, GANTRY - 2, False)
    wall('Hoist', a - 15, a + 15, 380, 740, TOP - 2, TOP + 16)
    wall(CLIP, a - 40, a + 40, 420, 700, TOP, TOP + 220)

# --- The roof -----------------------------------------------------------------------------------------

G = 'Roof'
Y0, Y1 = EDGE - 100, 2900.0
west, east, south, north = OPEN[0] - 6 * WIDE, OPEN[0] + 6 * WIDE, OPEN[2] - 4 * LONG, OPEN[2] + 4 * LONG       # the plates lie between these, and nothing else does
for box in ((0, west, Y0, Y1), (west, east, Y0, south), (west, east, north, Y1), (east, CANYON[0], Y0, Y1)):
    n, m = max(1, round((box[1] - box[0]) / 1100)), max(1, round((box[3] - box[2]) / 1200))
    for i in range(n):
        for j in range(m):
            a, b = box[0] + (box[1] - box[0]) * i / n, box[0] + (box[1] - box[0]) * (i + 1) / n
            c, d = box[2] + (box[3] - box[2]) * j / m, box[2] + (box[3] - box[2]) * (j + 1) / m
            wall(f'{G}/Deck', a, b, c, d, TOP - 100, TOP - r.choice((0.0, 0.6, 1.1)))
for i in range(12):                             # a flat steel over the joint to the old roof
    a, c = west + WIDE * i, south + LONG * 8 * i / 12
    for d in (south, north):
        wall(f'{G}/Joint', a + 1, a + WIDE - 1, d - 7, d + 7, TOP - 3, TOP + 1.1 + 0.1 * (i % 2), False)
    for d in (west, east):
        wall(f'{G}/Joint', d - 7, d + 7, c + 8, c + LONG * 8 / 12 - 1, TOP - 3, TOP + 1.3 + 0.1 * (i % 2), False)
for i in range(2):
    wall('Quay/Deck', CANYON[1] + 400 * i, CANYON[1] + 400 * (i + 1), Y0, Y1, TOP - 100, TOP - 0.7 * i)
# The edge: a beam to stand at, and a railing that has lost a piece
for a in range(12):
    wall(f'{G}/Edge', 833 * a, 833 * (a + 1) - 5 * (a % 2), Y0 - 6, Y0 + 62, TOP - 130, TOP + 17 + 2 * (a % 2))
for a, b in ((4600, 6350), (6960, CANYON[0] - 12)):
    p.rail(f'{G}/Rail', a, EDGE, b, EDGE, TOP)
for a, b in ((EDGE, -2566), (-2408, BRIDGE - 140), (BRIDGE + 140, 300), (1500, 2890)):       # beside the bridge the stair goes down
    p.rail(f'{G}/Rail', CANYON[0] - 12, a, CANYON[0] - 12, b, TOP)
for a, b in ((EDGE, BRIDGE - 140), (BRIDGE + 140, 300), (1500, 2890)):
    p.rail('Quay/Rail', CANYON[1] + 12, a, CANYON[1] + 12, b, TOP)
p.rail('Quay/Rail', CANYON[1] + 12, EDGE, END - 12, EDGE, TOP)
for a, b in ((EDGE, -320), (320, 2866)):         # up to the pier of the ropeway
    p.rail('Quay/Rail', END - 12, a, END - 12, b, TOP)
for a, b, c, d in ((ox0 - 12, ox0 - 12, 0, oy1), (ox0 - 12, x1 - 30, oy1 + 12, oy1 + 12), (x1 - 30, x1 - 30, -10, oy1), (ox0 - 12, TURN_X - 172, -12, -12)):          # around the open fields
    p.rail(f'{G}/Rail', a, c, b, d, TOP)
# The bridge broke in the middle. What is left of it carries a shelf on either side, 6 m apart: as long as one plate of the roof
GAP = kit.GAP
p.add('Bridge', 'SM_Dawn_Stub', CANYON[0] - 5, BRIDGE, TOP, collide=True)
p.add('Bridge', 'SM_Dawn_Stub', CANYON[1] + 5, BRIDGE, TOP, yaw=180, collide=True)
p.add('Bridge', 'SM_Dawn_Torn', CANYON[0] + 290, BRIDGE + 6, TOP - 130, yaw=2, pitch=-79)      # one piece still hangs, below where the plate comes to lie
for a, yaw in ((CANYON[0], 0), (CANYON[1], 180)):
    for side in (-1, 1):
        p.add('Bridge', 'SM_Works_Bracket', a, BRIDGE + side * 105, TOP - 140, yaw=yaw, scale=(0.72, 1, 1))
# Fronts: what one sees of this block from the edge, from the bridge and from `mist`. The house is hollow behind them
FRONTS = [(1500 + 3000 * i, Y0 + 60, -90, 1.0) for i in range(3)] + [(9490, Y0 + 60, -90, 0.34)] + [(1500 + 3000 * i, Y1 - 60, 90, 1.0) for i in range(4)] \
    + [(CANYON[0] - 60, c, 0, 0.967) for c in (-1450, 1450)] + [(CANYON[1] + 60, c, 180, 0.967) for c in (-1450, 1450)] \
    + [(END - 135, c, 0, 0.967) for c in (-1450, 1450)] + [(11600, Y0 + 60, -90, 0.266), (11600, Y1 - 60, 90, 0.266)]
for i, (a, c, yaw, wide) in enumerate(FRONTS):
    for name in ('A', 'A_Lamps', 'Low') if i % 2 == 0 else ('B', 'B_Lamps', 'Low'):
        p.add('Fronts', f'SM_Dawn_Face_{name}', a, c, TOP - 101, yaw=yaw, scale=(1, wide, 1))
p.block('Fronts', 100, CANYON[0] - 160, Y0 + 160, Y1 - 160, -6100, -300, False)        # so that nobody looks through from below
p.block('Fronts', CANYON[1] + 160, END - 240, Y0 + 160, Y1 - 160, -6100, 3300, False)

# What stands on it
def on_roof(name, x, y, yaw=0.0, collide=True, lamps=True):
    p.single(p.name_of(name), f'SM_Dawn_{name.split("_")[0]}', x, y, TOP, yaw, only_seen=not collide, folder='Things')
    if lamps:
        p.single(p.name_of(f'{name}_Lamps'), f'SM_Dawn_{name.split("_")[0]}_Lamps', x, y, TOP, yaw, folder='Things')


on_roof('House', *HOUSE, 90)
on_roof('Mast', 9720, -1000, 200)
for a, c, k in ((9480, -420, 1.0), (9610, -300, 0.8), (6900, -2050, 1.0), (6760, -2230, 1.2), (6640, -2010, 0.75), (5600, -900, 1.1), (5700, 600, 1.0), (11300, 2300, 1.0), (11390, 2460, 0.8)):
    p.add('Things', 'SM_Dawn_Vent', a, c, TOP, yaw=r.uniform(0, 360), scale=(k, k, k), collide=True)
cx, cy = CABIN                                  # the box with the sphere: where cables come up
wall('Things/Cabin', cx - 90, cx, cy - 130, cy + 130, TOP, TOP + 262)
wall('Things/Cabin', cx - 104, cx + 26, cy - 146, cy + 146, TOP + 262, TOP + 280)
wall('Things/Cabin', cx - 98, cx + 8, cy - 138, cy + 138, TOP, TOP + 20)
p.sphere('Sphere_Dawn', cx, cy, TOP, 0, -72, touch=620)               # wakes while one comes up the last steps
LINE = TOP + 34                                 # ducts and pipes, on feet
wall('Things/Ducts', cx - 460, cx - 90, cy - 60, cy + 40, TOP + 26, TOP + 116)
wall('Things/Ducts', 5000, 7420, -1190, -1080, LINE, LINE + 90)
wall('Things/Ducts', 7300, 7420, -1080, cy + 40, LINE + 0.6, LINE + 90.6)
wall('Things/Ducts', 7300, cx - 440, cy - 60, cy + 40, LINE - 7.4, LINE + 82.6)
for i in range(7):
    wall('Things/Ducts', 5060 + 380 * i, 5080 + 380 * i, -1206, -1064, TOP, LINE + 100, False)
for i in range(3):
    p.add('Things/Ducts', 'SM_Pipe', 3400, -2520 + 36 * i, TOP + 34 + 6 * i, pitch=-90, scale=(0.16, 0.16, 3.05))
for i, a in enumerate((8296, 8336)):             # two pipes from the cabin to the edge and down, low enough to step over. They lead the eye to the shaft
    p.add('Things/Ducts', 'SM_Pipe', a, cy - 100, TOP + 18, pitch=-90, yaw=-90, scale=(0.13, 0.13, 2.34 - 0.03 * i))
    p.add('Things/Ducts', 'SM_Pipe', a, EDGE - 78 + 30 * i, TOP + 24, pitch=180, scale=(0.13, 0.13, 3))
for i in range(6):
    wall('Things/Ducts', 8272, 8360, -700 - 400 * i, -686 - 400 * i, TOP, TOP + 9, False)
for a, b, c, d, z in ((2300, 4300, -2100, -300, 460), (2700, 3900, -1700, -700, 760), (4700, 5500, 1300, 2500, 330), (9400, 9900, 1500, 2600, 280), (6100, 6500, 1700, 2500, 420)):      # upper floors that begin here
    wall('Things/Blocks', a, b, c, d, TOP - 10, TOP + z)
    wall('Things/Blocks', a - 24, b + 24, c - 24, d + 24, TOP + z - 30, TOP + z - 8 + 0.1 * (z % 7))
p.add('Things/Blocks', 'SM_Dawn_House', 3300, -1150, TOP + 760, yaw=0)
p.add('Things/Blocks', 'SM_Dawn_House_Lamps', 3300, -1150, TOP + 760, yaw=0)

# A roof that somebody took care of: a hatch, two holes with steel plates over them, and rain in the hollows. It mirrors the horizon, see place_mist.py for the mover
p.add('Things', 'SM_Dawn_Hatch', 9290, -1560, TOP, yaw=90, collide=True)
for a, c, yaw in ((8560, -1010, 93), (9105, -1890, 4)):
    p.add('Things', 'SM_Mist_Patch', a, c, TOP, yaw=yaw)
breath = p.mover('Dawn_Breath', 'SM_Water_Disc', 9300, -2000, TOP + 60, (0, 0, 0.05), 10, sounds=None, cycle_pause=1.0, cycle_ramp=0.05, loop_sound='None', start_sound='None', stop_sound='None')
breath.get_editor_property('moving_mesh').set_static_mesh(None)
p.reflection('Dawn_Roof', 8850, -1500, TOP + 330, 2600)
p.reflection('Dawn_Roofs', 4900, -4650, TOP - 440, 2400)
for i, (a, c, long, wide, yaw, *streak) in enumerate(((9070, -790, 170, 80, 78), (8893, -1760, 280, 26, 90, True), (9290, -2190, 105, 64, -35), (8130, -2050, 210, 85, 84), (9560, -560, 85, 48, 60), (9180, -1290, 190, 22, 0, True),
                                                      (11488, -1450, 330, 28, 90, True), (11740, -350, 190, 100, 60), (11650, -2480, 85, 50, 0), (11800, 640, 130, 66, 100))):       # half of their sizes
    q = p.single(f'Dawn_Puddle_{i + 1}', 'SM_Mist_Puddle', a, c, TOP + 1.4 + 0.07 * i, yaw, scale=((long + 34) / 100, (wide + 26) / 100, 1), data=(long + 34, wide + 26, 0.37 * i + 0.2, bool(streak)), folder='Water')
    p.attach(q, breath)
# What breaks the largest floors up, here and on the quay on the other side of the canyon: channels with gratings, covers, and plates that were laid anew. All of it lies flat
laid = random.Random('floors')
for x, y, n, lids, lit in ((11420, -2720, 7, (2, 5), (1, 4)),):
    for i in range(n):
        for mesh in (*(('SM_Mist_Trench_Lids',) if i in lids else ('SM_Mist_Trench', 'SM_Mist_Trench_Pit')), *(('SM_Mist_Trench_Glow',) if i in lit else ())):
            p.add('Things/Floor', mesh, x, y + 500 * i + 250, TOP, yaw=90)
p.duct('Things/Floor', 8840, -2440, 8840, -900, TOP)
for x, y, yaw in ((8420, -1500, 90), (11720, -1960, 0), (11690, 1130, 90)):
    p.add('Things/Floor', 'SM_Mist_Covers', x, y, TOP, yaw=yaw)
for x, y, across, deep, left_out in ((9640, -1700, 2, 3, ((0, 0),)), (11770, -1080, 2, 4, ((1, 0), (0, 3)))):
    for i in range(across):
        for k in range(deep):
            if (i, k) not in left_out:
                p.add('Things/Floor', 'SM_Mist_Slab', x + 235 * (i - (across - 1) / 2), y + 155 * (k - (deep - 1) / 2), TOP + laid.uniform(0.7, 1.6), yaw=laid.uniform(-0.3, 0.3))
p.reflection('Dawn_Quay', 11600, -1300, TOP + 330, 2000)

# Somebody stood here, looked at the light of the shaft and left the spyglass as it was
p.single('Dawn_Spyglass', 'SM_Dawn_Spyglass', *GLASS, TOP, TOWARDS_SHAFT, only_seen=False, folder='Things')
p.single('Dawn_Spyglass_Legs', 'SM_Dawn_Spyglass_Legs', *GLASS, TOP, TOWARDS_SHAFT, folder='Things')

# --- The way over the roofs ---------------------------------------------------------------------------------

# The bridge is broken, so one goes down to the houses in front of the block, along them to the west, back to the east on the other side of a street 6 m wide, and into the canyon from
# below. All heights are measured from the roof. Every edge has more than one place to go on: gaps of 2.5 to 2.6 m, steps, a plank, a duct. Nothing here drops more than 1.6 m on the way
#
#      attic (H3)  <-  H2  <-  H1  <- stair from the roof
#  H4   plank                  K1 -> K2, the canyon: lever, crane, cage up to the roof
#   duct                       ^
#  H5 (sphere) ->  H6  ->  H7  ->  H8
OUT, STREET, IN = -4350.0, -4950.0, -2950.0     # front of the first row, of the second row, and the wall of the block
STEPS = (-3860.0, -3610.0)                      # where one can walk down and up again between H1 and H2


def part(name, kind, x0, x1, y0, y1, low, high, solid=True):
    wall(f'Roofs/{name}/{kind}', x0, x1, y0, y1, TOP + low, TOP + high, solid)


def roof(name, x0, x1, y0, y1, top):
    n, m = max(1, round((x1 - x0) / 480)), max(1, round((y1 - y0) / 480))
    for i in range(n):
        for j in range(m):
            part(name, 'Deck', x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * j / m, y0 + (y1 - y0) * (j + 1) / m, top - 60, top - 0.7 * ((i + j) % 2))
    wall(CLIP, x0, x1, y0, y1, TOP + top - 1500, TOP + top - 61)


def fronts(name, sides, x0, x1, y0, y1, top, lamps=True):
    """What one sees of a house from the edges: windows for 46 m, and something plain for what the mist still leaves of the rest. `sides`: '-y' and so on, 'D' behind it for one with balconies"""
    top = TOP + top - 60
    for side in sides:
        across, plane, a, b, yaw = {'-x': (0, x0, y0, y1, 180), '+x': (0, x1, y0, y1, 0), '-y': (1, y0, x0, x1, -90), '+y': (1, y1, x0, x1, 90)}[side[:2]]
        n = max(1, round((b - a) / 1000))
        for i in range(n):
            c = a + (b - a) * (i + 0.5) / n
            x, y = (c, plane) if across else (plane, c)
            for more in ('', '_Panes', '_Lamps') if lamps else ('', '_Panes'):
                p.add(f'Roofs/{name}/Fronts', f'SM_Dawn_Front_{"D" if side.endswith("D") else "C"}{more}', x, y, top, yaw=yaw, scale=(1, (b - a) / n / 1000, 1))
    for i in range(3):
        wall(f'Roofs/{name}/Body', x0 + 44, x1 - 44, y0 + 44, y1 - 44, top - 5600 - 1000 * i, top - 4600 - 1000 * i, False)


def parapet(name, x0, y0, x1, y1, top, gaps=(), high=38.0):
    """45 cm high, one can step onto it with a jump. `gaps`: from, to along it, there it goes on"""
    along = abs(x1 - x0) > abs(y1 - y0)
    at, end = (x0, x1) if along else (y0, y1)
    for a, b in [*sorted(gaps), (end, end)]:
        n = max(1, round((a - at) / 420))
        for i in range(n if a - at > 20 else 0):
            c, d = at + (a - at) * i / n, at + (a - at) * (i + 1) / n
            for kind, half, low, up in (('Wall', 12, -20, high), ('Cap', 16, high, high + 7 - 0.6 * (i % 2))):
                part(name, kind, *((c, d, y0 - half, y0 + half) if along else (x0 - half, x0 + half, c, d)), top + low, top + up)
        at = b


def housing(name, x0, x1, y0, y1, top, high, louvers=''):
    """A box with a lid and louvers. `louvers`: the sides that have some"""
    part(name, 'Wall', x0, x1, y0, y1, top - 20, top + high)
    part(name, 'Tin', x0 - 10, x1 + 10, y0 - 10, y1 + 10, top + high, top + high + 8)
    part(name, 'Cap', x0 - 6, x1 + 6, y0 - 6, y1 + 6, top - 20, top + 9, False)
    for k in range(0, len(louvers), 2):
        side = louvers[k:k + 2]
        x, y, yaw, long = {'-x': (x0, (y0 + y1) / 2, 180, y1 - y0), '+x': (x1, (y0 + y1) / 2, 0, y1 - y0), '-y': ((x0 + x1) / 2, y0, -90, x1 - x0), '+y': ((x0 + x1) / 2, y1, 90, x1 - x0)}[side]
        p.add(f'Roofs/{name}/Things', 'SM_Mist_Louver', x, y, TOP + top + 0.55 * high, yaw=yaw, scale=(1, min(1.0, (long - 40) / 200), min(1.0, (high - 50) / 100)))


def skylight(name, x, y, top, yaw=0, lit=False, high=34.0):
    a, b = (143, 268) if yaw % 180 == 0 else (268, 143)
    part(name, 'Wall', x - a - 9, x + a + 9, y - b - 9, y + b + 9, top - 10, top + high - 3)
    part(name, 'Pane' if lit else 'Glass', x - a, x + a, y - b, y + b, top + high - 6, top + high - 0.6, False)
    p.add(f'Roofs/{name}/Things', 'SM_Mist_Skylight', x, y, TOP + top + high, yaw=yaw)
    wall(CLIP, x - a - 12, x + a + 12, y - b - 12, y + b + 12, TOP + top + high - 4, TOP + top + high + 8)


def thing(name, mesh, x, y, top, yaw=0.0, solid=False, k=1.0, pitch=0.0):
    p.add(f'Roofs/{name}/Things', mesh, x, y, TOP + top, yaw=yaw, pitch=pitch, scale=(k, k, k), collide=solid)


def have(name, what, x, y, top, yaw=0.0):
    """One of the things of everybody, with all its parts"""
    p.rows(f'Roofs/{name}/Things', rp.thing(what, x, y, TOP + top, yaw))


def boards(name, top, *rows):
    """The way people took: slats, so that nobody has to walk on the sheets"""
    for x, y, yaw in rows:
        p.add(f'Roofs/{name}/Boards', 'SM_Dawn_Boards', x, y, TOP + top - 0.5, yaw=yaw + r.uniform(-3, 3))


def wet(k, x, y, top, long, wide, yaw):
    q = p.single(f'Dawn_Puddle_{k}', 'SM_Mist_Puddle', x, y, TOP + top + 1.6, yaw, scale=((long + 34) / 100, (wide + 26) / 100, 1), data=(long + 34, wide + 26, 0.37 * k, 0), folder='Water')
    p.attach(q, breath)


# Down from the roof
p.add('Way/Stairs', 'SM_Stair', 10240, -3360, TOP - 500.5, yaw=90, collide=True)
wall('Way/Landings', CANYON[0] - 10, 10420, -2562, -2412, TOP - 40, TOP - 0.4)
wall('Way/Landings', CANYON[0], 10412, -2554, -2516, TOP - 78, TOP - 39, False)
p.add('Way/Landings', 'SM_Works_Bracket', CANYON[0], -2476, TOP - 42, scale=(1.0, 1, 0.7))
for a, b, c, d in ((CANYON[0] - 10, -2418, 10414, -2418), (10414, -2556, 10414, -2418), (CANYON[0] - 10, -2556, 10078, -2556)):
    p.rail('Way/Rail', a, b, c, d, TOP)
for side in (-1, 1):
    wall('Way/Posts', 10240 + side * 124 - 11, 10240 + side * 124 + 11, -3081, -3059, TOP - 500, TOP - 344)

# H1, the first one. From here one sees where it goes: every roof of both rows, and the crane over the canyon
roof('H1', 9350, 10700, OUT, IN, -500)
fronts('H1', ('-yD',), 9350, 10700, OUT, IN, -500)
parapet('H1', 9350, OUT + 12, 10700, OUT + 12, -500, [(9790, 10040)])
LANES_1 = [(-4170.0, -3910.0), STEPS, (-3540.0, -3250.0)]
parapet('H1', 9362, OUT + 24, 9362, IN, -500, LANES_1)
p.rail('Roofs/H1/Rail', 10688, OUT + 30, 10688, IN - 20, TOP - 500)
part('H1', 'Wall', 10652, 10699, OUT + 6, IN, -900, -562, False)                               # its side above K1, and what runs along it
for i in range(7):
    part('H1', 'Wall', 10690, 10708 + 5 * (i % 2), OUT + 90 + 190 * i, OUT + 142 + 190 * i, -900, -590 + 18 * (i % 3), False)
p.add('Roofs/H1/Things', 'SM_Dawn_Tank', 10480, -4080, TOP - 500, yaw=24, collide=True)
p.add('Roofs/H1/Things', 'SM_Dawn_Tank_Frame', 10480, -4080, TOP - 500, yaw=24)
wall(CLIP, 10390, 10570, -4170, -3990, TOP - 500, TOP - 340)
thing('H1', 'SM_Dawn_Stack', 9590, -3040, -500, 90, True)
thing('H1', 'SM_Dawn_Aerial', 9900, -3080, -500, 12)
thing('H1', 'SM_Dawn_Vent', 10580, -3230, -500, 40, True, 0.8)
housing('H1', 9940, 10180, -4010, -3830, -500, 96, '-x+y')
part('H1', 'Wall', 10540, 10640, -3500, -3300, -520, -238)                                    # a piece of wall for a sphere, as on H5
part('H1', 'Cap', 10526, 10654, -3514, -3286, -238, -220)
part('H1', 'Cap', 10532, 10648, -3508, -3292, -520, -480)
p.sphere('Sphere_Garden', 10540, -3400, TOP - 500, 180, view=180, touch=360, reach=1250)      # beside the foot of the stair
for a in (9440, 9440 + 760):                    # washing, right in front of the depth
    p.turned('Roofs/H1/Wood', a, -4210, TOP - 500 + 214, 9, 9, 214, 3)
thing('H1', 'SM_Mist_Washing_Line', 9440, -4210, -294)
for name, at in (('Bed_Sheet', 80), ('Shirt', 330), ('Trousers', 420), ('Shirt_Small', 505)):
    middle = at + (91 if name == 'Bed_Sheet' else 0)
    p.single(f'Dawn_{name}', f'SM_Mist_{name}', 9440 + at, -4210, TOP - 294 - 104 * (middle / 760) * (1 - middle / 760) - 1, material='M_Mist_Cloth_Blue', folder='Things')     # no white ones, they would shine through the railing at the spyglass
boards('H1', -500, (10170, -3480, 205), (9945, -3520, 176), (9700, -3440, 158), (9500, -3400, 176))

# L1, between them, 1.6 m lower: the first gap has a floor. On both sides steps for whoever would rather walk
roof('L1', 9100, 9350, OUT + 20, IN, -660)
for i in range(4):
    part('L1', 'Wall', 9100, 9350, OUT + 26 + 5 * (i % 2), OUT + 70, -1600 - 900 * i, -720 - 900 * i if i else -720, False)
parapet('L1', 9100, OUT + 34, 9350, OUT + 34, -660)
for i, up in enumerate((-627, -594)):
    part('L1', 'Step', 9184 - 42 * (i + 1), 9184 - 42 * i, STEPS[0] + 14, STEPS[1] - 14, -670, up)
for i, up in enumerate((-620, -580, -540)):
    part('L1', 'Step', 9224 + 42 * i, 9224 + 42 * (i + 1), STEPS[0] + 14, STEPS[1] - 14, -670, up)
thing('L1', 'SM_Mist_Pipes', 9225, -3080, -660, 90)

# H2: what the house breathes with. From here on the gaps are open to the depth
roof('H2', 7800, 9100, OUT, IN, -560)
fronts('H2', ('-y', '-x'), 7800, 9100, OUT, IN, -560)
parapet('H2', 7800, OUT + 12, 9100, OUT + 12, -560, [(8420, 8690)])
parapet('H2', 9088, OUT + 24, 9088, IN, -560, LANES_1)
LANES_2 = [(-4180.0, -3920.0), (-3560.0, -3270.0)]
parapet('H2', 7812, OUT + 24, 7812, IN, -560, LANES_2)
housing('H2', 8330, 8710, -3890, -3610, -560, 176, '-y')
part('H2', 'Tin', 7960, 8330, -3800, -3690, -530, -452)
for i in range(3):
    part('H2', 'Tin', 8000 + 130 * i, 8014 + 130 * i, -3812, -3678, -560, -444, False)
part('H2', 'Tin', 7950, 8060, -3806, -3684, -536, -400)
skylight('H2', 8250, -3110, -560, 90, True)
skylight('H2', 8880, -3110, -560, 90)
thing('H2', 'SM_Dawn_Vent', 8960, -4240, -560, 10, True, 0.7)
thing('H2', 'SM_Dawn_Vent', 8040, -4230, -560, 70, True, 0.85)
thing('H2', 'SM_Mist_Drain', 8800, -3500, -560)
boards('H2', -560, (8960, -3400, 176), (8705, -3420, 186), (8440, -3430, 178), (8190, -3425, 181), (7950, -3420, 178), (8920, -4060, 190), (8560, -4120, 180), (8010, -4060, 176))

# H3: the terrace, and the attic of somebody who built kites. One of them hangs in a shaft further down. One can go through it, or around it along the eave
roof('H3', 5850, 7540, OUT, IN, -720)
fronts('H3', ('-y', '+x', '-x'), 5850, 7540, OUT, IN, -720)
parapet('H3', 7066, OUT + 12, 7540, OUT + 12, -720)
parapet('H3', 7528, -3880, 7528, -3610, -720)
parapet('H3', 7528, -3190, 7528, IN, -720)
ATTIC = (7050.0, -3690.0, TOP - 720)            # sill of its door
p.add('Roofs/H3/Attic', 'SM_Dawn_Attic', *ATTIC, yaw=180, collide=True)
p.add('Roofs/H3/Attic', 'SM_Dawn_Attic_Roof', *ATTIC, yaw=180)
for a, c in ((7420, -3140), (7270, -3120), (7330, -4304)):
    thing('H3', 'SM_Dawn_Planter', a, c, -720, r.uniform(-4, 4), True)
have('H3', 'SM_Table_Folding', 7116, -3930, -720, 0)
have('H3', 'SM_Cup', 7122, -3914, -646, 200)
have('H3', 'SM_Kettle', 7110, -3958, -646, 140)
have('H3', 'SM_Chair_Wood', 7196, -3926, -720, 174)
have('H3', 'SM_Broom', 7056, -3500, -720, 0)
have('H3', 'SM_Bucket_Tall', 7100, -3290, -720, 30)
boards('H3', -720, (7410, -3420, 200), (7220, -3560, 226), (7400, -4070, 188), (7200, -4170, 214))


def loft(u, v):
    """From the way through the attic, `v` to the right of it, to the coordinates of the place"""
    return ATTIC[0] - u, ATTIC[1] - v


LOFT = -717.4                                   # its boards
have('H3', 'SM_Table_Folding', *loft(560, -196), LOFT, 90)
have('H3', 'SM_Stool', *loft(548, -128), LOFT, 20)
thing('H3', 'SM_Dawn_Kite_Frame', *loft(552, -196), LOFT + 76, 4, pitch=90, k=0.7)             # the next one, still without its cloth
have('H3', 'SM_Toolbox_Open', *loft(420, -236), LOFT, 78)
have('H3', 'SM_Cup', *loft(606, -178), LOFT + 74, 60)
thing('H3', 'SM_Cell_Mattress', *loft(900, 236), LOFT, 4)
thing('H3', 'SM_Cell_Blanket', *loft(905, 232), LOFT + 24, 184)
have('H3', 'SM_Books', *loft(760, 206), LOFT, 30)
thing('H3', 'SM_Mist_Suitcase', *loft(1130, 300), LOFT, 70)
have('H3', 'SM_Crate_Wood', *loft(250, -290), LOFT, 12)
have('H3', 'SM_Crate_Wood', *loft(300, 250), LOFT, 80)
for i, (u, v, up, turn, cloth) in enumerate(((215, 176, 205, 8, 'Red'), (330, -178, 212, -12, 'Pale'), (450, 170, 196, 4, 'Blue'), (740, -172, 206, 14, 'Red'), (1010, -180, 200, -6, 'Pale'))):
    p.single(f'Dawn_Kite_{i + 1}', 'SM_Dawn_Kite_Small', *loft(u, v), TOP + LOFT + up, 180 + turn, scale=(1, 0.86, 0.86), material=f'M_Mist_Cloth_{cloth}', folder='Things')
for u, v, up, turn in ((640, 178, 214, 6), (840, -186, 210, -10)):
    thing('H3', 'SM_Dawn_Kite_Frame', *loft(u, v), LOFT + up, 180 + turn, k=0.85)
p.single('Dawn_Planks', 'SM_Dawn_Planks', 5680, ATTIC[1], TOP - 718.6, 0, 9.7, only_seen=False, folder='Things')      # out of the window to the next house

# H4: their garden, and the place where the kites went up. One line is cut, the chair still looks at the shaft
roof('H4', 4150, 5510, OUT, IN, -760)
fronts('H4', ('-y', '+x', '-x'), 4150, 5510, OUT, IN, -760)
part('H4', 'Step', 5510, 5590, OUT + 6, -4050, -782, -760.4)                                      # a balcony, for whoever comes along the eave
part('H4', 'Wall', 5506, 5580, OUT + 40, OUT + 66, -860, -781, False)
part('H4', 'Wall', 5506, 5580, -4110, -4084, -860, -781, False)
parapet('H4', 5498, -4030, 5498, IN, -760, [(-3800, -3580)])
DUCT = 4700.0
parapet('H4', 4150, OUT + 12, 5510, OUT + 12, -760, [(DUCT - 90, DUCT + 90)])
parapet('H4', 4162, OUT + 24, 4162, IN, -760)
thing('H4', 'SM_Dawn_Reel', 5010, OUT + 172, -760, 90)
p.add('Roofs/H4/Things', 'SM_Dawn_Reel_Line', 5010, OUT + 172, TOP - 760, yaw=90)
have('H4', 'SM_Chair_Wood', 5110, -4090, -760, -96)
have('H4', 'SM_Cup', 5160, -4150, -760, 0)
for i in range(4):
    for k in range(2):
        thing('H4', 'SM_Dawn_Planter', 4400 + 152 * i + r.uniform(-6, 6), -3190 + 130 * k, -760, 180 * (i % 2) + r.uniform(-4, 4), True)
thing('H4', 'SM_Dawn_Planter', 5410, -3260, -760, 90, True)
p.add('Roofs/H4/Things', 'SM_Dawn_Tank', 4370, -3560, TOP - 760, yaw=0, collide=True)
p.add('Roofs/H4/Things', 'SM_Dawn_Tank_Frame', 4370, -3560, TOP - 760)
wall(CLIP, 4280, 4460, -3650, -3470, TOP - 760, TOP - 600)
thing('H4', 'SM_Dawn_Stack', 5260, -3040, -760, 90, True)
have('H4', 'SM_Bucket_Tall', 4650, -3300, -760, 50)
boards('H4', -760, (5330, -3700, 190), (5100, -3790, 208), (4900, -3930, 224), (4745, -4120, 262))
for i in range(4):                              # the duct over the street, as wide as a table
    c, d = STREET - 6 + 156 * i, STREET - 6 + 156 * (i + 1)
    part('Street', 'Tin', DUCT - 65, DUCT + 65, c, d - 2, -850, -745 - 0.4 * (i % 2))
    part('Street', 'Tin', DUCT - 70, DUCT + 70, d - 9, d + 7, -855, -742.4, False)

# H5: the light
roof('H5', 4000, 5500, -6000, STREET, -780)
fronts('H5', ('+y', '+x', '-y', '-x'), 4000, 5500, -6000, STREET, -780)
parapet('H5', 4000, STREET - 12, 5500, STREET - 12, -780, [(DUCT - 110, DUCT + 110)])
LANES_5 = [(-5900.0, -5640.0), (-5440.0, -5160.0)]
parapet('H5', 5488, -6000, 5488, STREET - 24, -780, LANES_5)
parapet('H5', 4000, -5988, 5500, -5988, -780)
parapet('H5', 4012, -5976, 4012, STREET - 24, -780)
part('H5', 'Wall', 4170, 4350, -5560, -5240, -800, -518)
part('H5', 'Cap', 4156, 4376, -5576, -5224, -518, -500)
part('H5', 'Cap', 4162, 4358, -5568, -5232, -800, -760)
p.sphere('Sphere_Roofs', 4350, -5400, TOP - 780, 0, 24, touch=560)                             # one looks along the roofs, with the crane over them
part('H5', 'Tin', 4040, 4170, -5440, -5350, -746, -660)
thing('H5', 'SM_Dawn_Vent', 5080, -5840, -780, 30, True)
thing('H5', 'SM_Dawn_Vent', 4900, -5870, -780, 80, True, 0.7)
skylight('H5', 5180, -5560, -780, 90)
boards('H5', -780, (4720, -5100, 268), (4800, -5270, 330), (5040, -5310, 356), (5290, -5290, 4))

# H6: up over the plant, or past it
roof('H6', 5760, 7200, -6000, STREET, -800)
fronts('H6', ('+yD', '+x', '-y', '-x'), 5760, 7200, -6000, STREET, -800)
UPPER = -5400.0
part('H6', 'Wall', 6500, 7199, -5999, UPPER, -820, -646)
part('H6', 'Deck', 6494, 7200, -6000, UPPER + 6, -646, -641)
for i, up in enumerate((-761, -721, -681)):
    part('H6', 'Step', 6374 + 42 * i, 6374 + 42 * (i + 1), -5830, -5560, -810, up)
parapet('H6', 5772, -6000, 5772, STREET, -800, LANES_5)
parapet('H6', 5784, STREET - 12, 7200, STREET - 12, -800, [(6060, 6300)])
parapet('H6', 5784, -5988, 6494, -5988, -800)
parapet('H6', 6510, -5988, 7200, -5988, -640)
LANES_6, LOW_6 = [(-5870.0, -5580.0)], [(-5390.0, -5160.0)]
parapet('H6', 7188, -5976, 7188, UPPER, -640, LANES_6)
parapet('H6', 7188, UPPER + 10, 7188, STREET - 24, -800, LOW_6)
for a in (6640, 6990):
    p.add('Roofs/H6/Things', 'SM_Mist_Louver', a, UPPER, TOP - 716, yaw=90, scale=(1, 0.95, 0.9))
housing('H6', 6080, 6260, -5560, -5400, -800, 110, '+y-x')
thing('H6', 'SM_Dawn_Vent', 6050, -5850, -800, 0, True, 0.8)
thing('H6', 'SM_Mist_Pipes', 6860, -5930, -640, 0, True)
thing('H6', 'SM_Dawn_Vent', 6640, -5500, -640, 0, True, 0.55)
boards('H6', -800, (5930, -5760, 4), (6180, -5710, 2), (5920, -5290, 0), (6400, -5270, 2), (6900, -5272, 0))
boards('H6', -640, (6720, -5715, 0), (7000, -5722, 1))

# H7: low things only, or one would see them from the spyglass
roof('H7', 7460, 8900, -6000, STREET, -830)
fronts('H7', ('+y', '+x', '-yD', '-x'), 7460, 8900, -6000, STREET, -830)
part('H7', 'Wall', 7461, 8899, -5999, -5350, -850, -706)
part('H7', 'Wall', 8200, 8898, -5350, STREET - 1, -850, -706.4)
for a, b, c, d in ((7460, 8180, -6000, -5344), (8180, 8900, -6000, -5344), (8194, 8900, -5344, STREET)):
    part('H7', 'Deck', a, b, c, d, -707, -700 - 0.7 * (a > 8000))
for i, up in enumerate((-797, -765, -732)):
    part('H7', 'Step', 8074 + 42 * i, 8074 + 42 * (i + 1), -5290, -5030, -840, up)
parapet('H7', 7472, -6000, 7472, -5350, -700, LANES_6)
parapet('H7', 7472, -5340, 7472, STREET, -830, LOW_6)
parapet('H7', 7484, STREET - 12, 8194, STREET - 12, -830)
parapet('H7', 8206, STREET - 12, 8900, STREET - 12, -700)
parapet('H7', 7484, -5988, 8900, -5988, -700)
LANES_7 = [(-5880.0, -5600.0), (-5400.0, -5160.0)]
parapet('H7', 8888, -5976, 8888, STREET - 24, -700, LANES_7)
skylight('H7', 8160, -5530, -700, 90, True, 26)
# A sheet lies over the edge on which one lands. It holds until one is off it
p.loose('Dawn_Sheet', 7460 + 22, -5722, TOP - 700 + 6, 180, 22, width=160, askew=7, lean=0.6, tremble=0.6)
thing('H7', 'SM_Dawn_Vent', 7700, -5460, -700, 0, True, 0.55)
thing('H7', 'SM_Mist_Patch', 8560, -5700, -700, 12)
boards('H7', -700, (7640, -5730, 356), (7900, -5790, 354), (8420, -5740, 8), (8700, -5735, 0), (8640, -5280, 2))
boards('H7', -830, (7640, -5270, 0), (7890, -5230, 5))

# H8: the last one of the row. The jump leads around the corner, towards the canyon
roof('H8', 9160, 11060, -6000, STREET, -820)
fronts('H8', ('+yD', '+x', '-y', '-x'), 9160, 11060, -6000, STREET, -820)
parapet('H8', 9172, -6000, 9172, STREET, -820, LANES_7)
parapet('H8', 9184, STREET - 12, 11060, STREET - 12, -820, [(10744, 11030)])
parapet('H8', 9184, -5988, 11060, -5988, -820)
parapet('H8', 11048, -5976, 11048, STREET - 24, -820, [(-5700, -5440)])
housing('H8', 9560, 9800, -5520, -5330, -820, 120, '-x+x')
part('H8', 'Tin', 9800, 10150, -5470, -5380, -790, -716)
part('H8', 'Tin', 10060, 10150, -5464, -5386, -820, -700)
part('H8', 'Wall', 10340, 10540, -5062, -4976, -840, -538)
part('H8', 'Cap', 10326, 10554, -5076, -4970, -538, -520)
part('H8', 'Cap', 10332, 10548, -5070, -4973, -840, -780)
p.sphere('Sphere_Corner', 10440, -5062, TOP - 820, -90, view=15, touch=460, reach=1250)       # before the jump around the corner
skylight('H8', 10420, -5760, -820, 90)
thing('H8', 'SM_Dawn_Vent', 10830, -5820, -820, 0, True)
thing('H8', 'SM_Dawn_Vent', 10640, -5870, -820, 0, True, 0.7)
boards('H8', -820, (9330, -5740, 6), (9620, -5690, 10), (10050, -5620, 12), (10440, -5480, 26), (10700, -5300, 44), (10860, -5090, 90), (9340, -5280, 4), (10060, -5230, 2), (10420, -5210, 358))

# K1: along the side of the first house, 3.6 m below it. To the right there is nothing
roof('K1', 10700, 11080, -4690, -2620, -860)
fronts('K1', ('+x',), 10700, 11080, -4690, -2620, -860)
for y, d in ((-4690, 30), (-2620, -30)):
    for i in range(4):
        part('K1', 'Wall', 10704, 11076, min(y, y + d), max(y, y + d), -1700 - 900 * i, -920 - 900 * i + 120 * (i > 0), False)
part('K1', 'Wall', 10704, 10740, -4690, OUT, -1700, -920, False)
parapet('K1', 11068, -4560, 11068, -2700, -860, [(-3940, -3560)])
for k, thick in enumerate((0.22, 0.15)):
    p.add('Roofs/K1/Things', 'SM_Pipe', 10728 + 8 * k, -4300, TOP - 690 + 46 * k, pitch=-90, yaw=90, scale=(thick, thick, 1.34))
thing('K1', 'SM_Dawn_Vent', 10800, -4230, -860, 0, True, 0.6)
thing('K1', 'SM_Mist_Drain', 10960, -3200, -860)

# K2: a house in the canyon itself, right below the bridge. The crane stands on it
roof('K2', CANYON[0] + 10, CANYON[1] - 10, -2360, 1300, -880)
fronts('K2', ('-y', '+y'), CANYON[0] + 10, CANYON[1] - 10, -2360, 1300, -880)
parapet('K2', CANYON[0] + 10, -2348, CANYON[1] - 10, -2348, -880, [(10740, 11060)])
parapet('K2', CANYON[0] + 10, 1288, CANYON[1] - 10, 1288, -880)
p.add('Roofs/K2/Things', 'SM_Dawn_Torn', 10330, -2080, TOP - 826, yaw=52, pitch=3)             # and here lies the other piece
wall(CLIP, 10330, 10560, -2120, -1800, TOP - 880, TOP - 760)
for a, c, long, wide, thick, turn, tilt in ((10720, -2120, 90, 40, 18, 30, 6), (10640, -1890, 60, 44, 22, -50, -8), (10790, -2230, 44, 30, 16, 12, 10), (10560, -1700, 130, 9, 9, 64, 3), (10880, -1990, 36, 30, 14, 80, 4)):
    p.turned('Roofs/K2/Rubble', a, c, TOP - 880 + thick - 2, long, wide, thick, turn, tilt, collide=False)
housing('K2', 10150, 10420, -1390, -1050, -880, 160, '+x-y')
part('K2', 'Tin', 10240, 10330, -1050, -420, -850, -760)
part('K2', 'Tin', 10230, 10340, -500, -400, -880, -745)
skylight('K2', 10980, -1240, -880, 0, True)
skylight('K2', 10980, -560, -880, 0)
boards('K2', -880, (10880, -2180, 88), (10800, -1930, 100), (10740, -1650, 92), (10720, -1360, 90), (10700, -1050, 92), (10660, -740, 97), (10610, -450, 98), (10560, -180, 96))

for k, row in enumerate(((8890, -3760, -560, 110, 54, 70), (4830, -3560, -760, 130, 64, 20), (5290, -4150, -760, 100, 56, -30), (5060, -5480, -780, 140, 66, 64))):
    wet(k + 11, *row)

# --- The crane ------------------------------------------------------------------------------------------------

# What answers in this place. One pull at Lever_Plate and the arm above the canyon lifts the plate out of the hall, carries it over the roof and over the player and lays it into the
# bridge. It turns around one point by one angle and the plate fits, see crane_axis() in build_kit_dawn.py. What hangs on what:
#   Dawn_Crane (turns) > Dawn_Set (the 128 cm by which it hung too low) > Dawn_Hook (up over everything, later down again; hook, beam and ropes) > Dawn_Level (3.5 degrees) > Dawn_Plate
# All of it is saved by its goals. Loaded in between, the plate already lies there, and pulling the lever once more only lifts it and lays it down again
CX, CY = kit.CRANE
FOOT_Z, ARM_Z = TOP - 800, TOP + kit.CRANE_HIGH
HOOK_UP = 1650.0                                # the beam passes over the mast on the roof, 18.7 m
LANDS = 24.1                                    # seconds after the lever, worked out from the speeds below. The hook starts down while the arm still brakes, and only the last 170 cm are slow
crane_parts = []


def of_crane(a, mover=None, still=False):
    """Hangs it on the crane. All of it is always loaded, but only shown from where its tower is loaded too, see Area_Dawn_Crane"""
    if mover:
        p.attach(a, mover)
    a.tags = [*a.tags, 'Dawn_Crane_Far']
    crane_parts.append(a)
    return a


def bare(a):
    """A mechanism that only carries others"""
    a.get_editor_property('moving_mesh').set_static_mesh(None)
    return a


wall('Crane/Foot', CX - 118, CX + 132, CY - 130, CY + 130, TOP - 884, FOOT_Z)
wall('Crane/Foot', CX - 118, CX + 150, CY - 146, CY + 146, TOP - 884, TOP - 862)
wall(CLIP, CX - 112, CX + 112, CY - 112, CY + 112, FOOT_Z, FOOT_Z + 400)
for i in range(6):
    p.add('Crane/Mast', 'SM_Dawn_Crane_Mast', CX, CY, FOOT_Z + kit.CRANE_PART * i, yaw=90 * (i % 2))
QUIET = dict(sounds=None, loop_sound='None', start_sound='None', stop_sound='None')
crane = of_crane(p.turntable('Dawn_Crane', 'SM_Dawn_Crane_Arm', CX, CY, ARM_Z, (0, kit.CRANE_TURN), kit.CRANE_YAW, 6.6, ramp_time=3.2, start_sound='Structure_Groan_1', stop_sound='Structure_Groan_3',
                             sound_radius=12000.0))
onto = of_crane(bare(p.mover('Dawn_Set', 'SM_Block', *HANGS[:2], GANTRY, (0, 0, -kit.PLATE[2]), 45, acceleration=25.0, **QUIET)), crane)
hook = of_crane(p.mover('Dawn_Hook', 'SM_Dawn_Crane_Load', *HANGS[:2], GANTRY, (0, 0, HOOK_UP), 400, sounds='weight', loop_volume=0.6, acceleration=130.0, slow_parts=[(0, 170, 75)],
                       sound_radius=9000.0), onto)
for i in range(2):
    of_crane(p.single(f'Dawn_Beam_{i}', 'SM_Truss', 7040 + 1110 * i, HANGS[1], GANTRY + 30, scale=(1.1, 0.24, 0.24), folder='Mechanisms'), hook)
of_crane(p.single('Dawn_Rope', 'SM_Dawn_Crane_Rope', *HANGS[:2], GANTRY + kit.HOOK, folder='Mechanisms'), hook)
level = p.spawn(unreal.StratumTurntable, 'Dawn_Level', f'{p.tag}/Mechanisms', *HANGS, rotation=unreal.Rotator(roll=90, pitch=0, yaw=kit.PLATE[3]))      # its axis lies flat
p.put(level, stops=[0.0, kit.PLATE[4]], speed=1.8, ramp_time=1.0, loop_sound='None', start_sound='Chain_Tighten', stop_sound='None', sound_radius=5000.0)
of_crane(bare(level), hook)
of_crane(p.single('Dawn_Plate', 'SM_Builders_Block', *HANGS, kit.PLATE[3], kit.PLATE[4], only_seen=False, folder='Mechanisms'), level)
# Dust out of both shelves when it comes to lie. Before that it waits inside the two blocks
DUST = dict(sounds=None, acceleration=70.0, hide_at_end=True, loop_sound='None', stop_sound='None', sound_radius=9000.0)
p.mover('Dawn_Dust_West', 'SM_Dust', CANYON[0] - 330, BRIDGE, TOP - 330, (620, 0, -330), 190, scale=(0.42, 0.62, 0.42), start_sound='Block_Set', **DUST)
p.mover('Dawn_Dust_East', 'SM_Dust', CANYON[1] + 330, BRIDGE, TOP - 330, (-620, 0, -380), 170, scale=(0.42, 0.62, 0.42), start_sound='Dust_Fall', **DUST)

# A cage climbs up its tower to the edge of the roof, straight up. It has no power before the lever, or one could go by without seeing any of it
CAGE_X, CAGE_LOW = CX - 113 - 12 - 169, TOP - 858
cage = p.mover('Dawn_Cage', 'SM_Dawn_Cage', CAGE_X, CY, CAGE_LOW, (0, 0, TOP - CAGE_LOW), 140, powered=False, acceleration=60.0, slow_parts=[(TOP - CAGE_LOW - 230, TOP - CAGE_LOW, 95)])
plate = p.attach(p.single('Dawn_Cage_Panel', 'SM_LightStrip_Dead', CAGE_X - 60, CY + kit.CAGE - 14, CAGE_LOW + 122, yaw=90, scale=(1.0, 0.075, 1.8), folder='Mechanisms'), cage)
p.attach(p.button('Button_Dawn_Cage', CAGE_X - 60, CY + kit.CAGE - 21, CAGE_LOW + 125, -90, [(L('Dawn_Cage'), ACT.TOGGLE, 0)]), cage)
p.stand('Crane/Panel', CX - 70, CY - 204, TOP - 880, -90, cable=(180, 52))
p.button('Button_Dawn_Cage_Start', CX - 70, CY - 204, TOP - 880 + 125, -90, [(L('Dawn_Cage'), ACT.MOVE_TO_START, 0)])
WAY_X = CAGE_X - kit.CAGE - 8                   # from the roof to the cage
wall('Crane/Way', CANYON[0] - 5, WAY_X, CY - 76, CY + 76, TOP - 14, TOP - 0.3)
for side in (-1, 1):
    wall('Crane/Way', CANYON[0] - 5, WAY_X, CY + side * 66 - 7, CY + side * 66 + 7, TOP - 34, TOP - 13.6, False)
    p.rail('Crane/Way', CANYON[0] - 5, CY + side * 72, WAY_X - 4, CY + side * 72, TOP)
    p.add('Crane/Way', 'SM_Works_Bracket', CANYON[0], CY + side * 52, TOP - 33, scale=(0.94, 1, 0.8))
# There is no room for a stand beside the railing, so it is a plate of steel on two posts
p.add('Crane/Panel', 'SM_Bar', WAY_X - 104, CY + 63.5, TOP + 121, scale=(0.42, 0.03, 0.66), collide=True)
for side in (-1, 1):
    p.add('Crane/Panel', 'SM_Bar', WAY_X - 104 + 15 * side, CY + 67, TOP + 74, scale=(0.04, 0.04, 1.49))
p.button('Button_Dawn_Cage_End', WAY_X - 104, CY + 62, TOP + 125, -90, [(L('Dawn_Cage'), ACT.MOVE_TO_END, 0)])
part('K2', 'Tin', CAGE_X - 190, CAGE_X + 160, CY - 300, CY - kit.CAGE - 6, -880, -875, False)

# Whoever pulls it looks right at the crane, 15 m away: its tower in front, its arm above, and the plate that comes over the edge of the roof. The cable on the floor goes there too
LEVER_X, LEVER_Y = 10520.0, -700.0
LEVER_AWAY = math.dist((LEVER_X, LEVER_Y), (CX, CY))
LEVER_OUT = (LEVER_X - CX) / LEVER_AWAY, (LEVER_Y - CY) / LEVER_AWAY                             # from the crane to whoever stands there
LEVER_YAW = math.degrees(math.atan2(LEVER_OUT[1], LEVER_OUT[0]))
p.stand('Crane/Desk', LEVER_X, LEVER_Y, TOP - 880, LEVER_YAW, cable=(180, LEVER_AWAY * (CY - 146 - LEVER_Y) / (CY - LEVER_Y) - 6))
p.lever('Lever_Plate', LEVER_X, LEVER_Y, TOP - 880 + 125, LEVER_YAW, [
    (L('Dawn_Cage'), ACT.POWER_ON, 0), (L('Dawn_Level'), ACT.MOVE_TO_END, 0.5), (L('Dawn_Set'), ACT.MOVE_TO_END, 0.9), (L('Dawn_Hook'), ACT.MOVE_TO_END, 0.9), (L('Dawn_Crane'), ACT.MOVE_TO_END, 4.6),
    (L('Dawn_Hook'), ACT.MOVE_TO_START, 15.4), (L('Dawn_Dust_West'), ACT.MOVE_TO_END, LANDS), (L('Dawn_Dust_East'), ACT.MOVE_TO_END, LANDS + 0.15)])
have('K2', 'SM_Crate_Wood', 10330, 330, -880, 14)
have('K2', 'SM_Crate_Wood', 10322, 402, -880, 40)
have('K2', 'SM_Bucket_Tall', 10350, 268, -880, 40)
thing('K2', 'SM_Mist_Tarp', 11010, 180, -880, 80, True)

# --- The lower station of the ropeway, loop L7 --------------------------------------------------------------------------

# Whoever comes by for the first time sees where the ropes go, and a car with a basket that never left. Lever_Cable in `stacks` gives power, lights the lamps here and opens the hut.
# The cars and ropes are in place_mist.py, where everything goes in build_kit_cable.py
station = ropeway.Station(p)
x, y, z, yaw = station.build('Quay/Cable')
p.button('Button_Cable', x, y, z, yaw, [(L(name), ACT.TOGGLE, ropeway.LEAVES) for name in ropeway.LINES])
row = p.light_row('Dawn_Row_Cable', [station.lens()], fix=None, length=396, high=0.94, dead=False)
p.put(row, lamp_mesh=p.mesh('SM_Cable_Signal_Glow'), thud=False, power_sound='None', max_lights=0)
p.light_row('Dawn_Row_Pier', [station.strip()], fix=None, length=100, thud=True, power_sound='None', max_lights=1, light_intensity=10.0, light_radius=1000.0)

# The hut of whoever filled the baskets, shut until then. Over its hatch one gets up to where they sat, and from there one sees the plate in the bridge
HUT = (11250.0, 11630.0, 1560.0, 2060.0, 236, 250)      # its walls, below and above its roof
hx0, hx1, hy0, hy1, hc, ht = HUT
HATCH = (11280.0, 11390.0, 1600.0, 1742.0)
part('Hut', 'Wall', hx0, hx0 + 20, hy0, hy1, 0, hc)
for a, b, low, high in ((hy0, 1700, 0, hc), (1820, hy1, 0, hc), (1700, 1820, 212, hc)):
    part('Hut', 'Wall', hx1 - 20, hx1, a, b, low, high)
for c, d, a, b in ((hy0, hy0 + 20, 11430, 11580), (hy1 - 20, hy1, 11310, 11560)):          # one window looks at the crane, the other one at the mountain
    part('Hut', 'Wall', hx0 + 20, a, c, d, 0, hc)
    part('Hut', 'Wall', b, hx1 - 20, c, d, 0, hc)
    part('Hut', 'Wall', a, b, c, d, 0, 92)
    part('Hut', 'Wall', a, b, c, d, 202, hc)
    part('Hut', 'Wood', a - 3, b + 3, c - 5, d + 5, 91, 96, False)
    for e in (a + 3, (a + b) / 2, b - 3):
        part('Hut', 'Wood', e - 3, e + 3, c + 5, d - 5, 95, 203, False)
part('Hut', 'Wood', hx0 + 20, hx1 - 20, hy0 + 20, hy1 - 20, -1, 2)
for a, b, c, d in ((hx0 - 14, HATCH[0], hy0 - 14, hy1 + 14), (HATCH[1], hx1 + 14, hy0 - 14, hy1 + 14), (HATCH[0], HATCH[1], hy0 - 14, HATCH[2]), (HATCH[0], HATCH[1], HATCH[3], hy1 + 14)):
    part('Hut', 'Deck', a, b, c, d, hc, ht)
part('Hut', 'Tin', hx1, hx1 + 14, 1690, 1972, 215, 222, False)                             # its door hangs on this rail
p.mover('Dawn_Hut_Door', 'SM_Door', hx1 + 7, 1760, TOP + 1, (0, 134, 0), 45, sounds='door', scale=(0.24, 134 / 300, 214 / 350), acceleration=40.0)
p.ladder('Dawn_Hut_Ladder', (HATCH[0] + HATCH[1]) / 2, HATCH[3] - 22, TOP + 2, -90, ht - 2)
p.rail('Roofs/Hut/Rail', hx0 - 8, hy0 - 8, hx0 - 8, hy1 + 8, TOP + ht)
p.rail('Roofs/Hut/Rail', hx0 - 8, hy0 - 8, hx1 + 8, hy0 - 8, TOP + ht)
for what, x, y, top, yaw in (('SM_Table_Folding', 11470, 1994, 2, 90), ('SM_Cup', 11440, 1986, 76, 130), ('SM_Stool', 11478, 1926, 2, 12), ('SM_Stool', 11500, 1628, ht, 40), ('SM_Cup', 11536, 1604, ht, 210)):
    have('Hut', what, x, y, top, yaw)
for x, y, top, yaw in ((11302, 1996, 2, 10), (11304, 1994, 15, 55), (11560, 1622, 2, 80)):
    thing('Hut', 'SM_Cable_Basket', x, y, top, yaw, True)
for x, y, top, yaw in ((11345, 2086, 0, 2), (11430, 2089, 0, -5), (11594, 1604, ht, 88)):                                # what came down in the cars, long ago
    thing('Hut', 'SM_Cable_Box', x, y, top, yaw, True)
    thing('Hut', 'SM_Cable_Dry', x, y, top, yaw)
p.light_row('Dawn_Row_Hut', [(11440, 1830, TOP + 130, 90)], fix='ceiling', length=110, thud=False, power_sound='None', max_lights=1, light_intensity=7.0, light_radius=700.0)

area = p.spawn(unreal.StratumLoadArea, 'Area_Dawn_Crane', f'{p.tag}/Mechanisms')               # `stacks` and `chain` see the place of the tower without the tower
p.put(area, far_tag='Dawn_Crane_Far')
p.link(area, zones=[L(f'Here_{name}') for name in ('dawn_0', 'mist_0', 'mist_1', 'mist_2', 'stacks_0', 'stacks_1')])

# --- The horizon ----------------------------------------------------------------------------------------

FAR = 'Far_Horizon'
YAW = strata.PLACES['dawn']['yaw']
SEEN = {}
NEAR = []                                   # rows for the other places that see this, see country.py


def far(name, mesh, x, y, z, yaw=0.0, shade=1.0, scale=1.0, pitch=0.0, lamps=False, material=None):
    """Something of the horizon, in meters. z: its height over the roof one stands on. `shade`: how light it is, for unlit ones."""
    label = f'Horizon_{name}'
    for part in ('', '_Lamps') if lamps else ('',):
        a = p.single(label + part, mesh + part, 100 * x, 100 * y, 100 * z + TOP, yaw, pitch, (scale, scale, scale), (shade,), material, 'Horizon')
        a.tags = [*a.tags, FAR]
        p.scenery.remove(a)                 # always loaded, it is shown and hidden by Area_horizon
    SEEN[name] = (mesh, x, y, z)
    for part in ('', '_Lamps') if lamps else ('',):
        NEAR.append((mesh + part, *(v / 100 for v in strata.to_map('dawn', x * 100, y * 100, z * 100 + TOP)), yaw + YAW, scale))


def glow(name, x, y, z, size, color, radii=(1, 1, 1)):
    a = p.haze(f'Horizon_{name}', 100 * x, 100 * y, 100 * z + TOP, *(size * v for v in radii), color, noise=-1.5)
    a.tags = [*a.tags, FAR]
    p.scenery.remove(a)


far('Shaft', 'SM_Dawn_Shaft', SHAFT[0] / 100, SHAFT[1] / 100, 0, shade=0.4, scale=SHAFT_SCALE)
glow('Shaft_Glow', SHAFT[0] / 100, (SHAFT[1] + kit.SHAFT_LAMP[1] * SHAFT_SCALE) / 100 + 8, kit.SHAFT_LAMP[2] * SHAFT_SCALE / 100, 8500, [0.05, 0.065, 0.085])
# The neighbors, 60 to 300 m: concrete like the roof one stands on. Rows get higher to both sides and stay low where the shaft is
for name, kind, x, y, z, yaw in (
        ('Near_1', 'A', 62, -98, -9, 0), ('Near_2', 'B', 168, -122, -15, 90), ('Near_3', 'B', 38, -196, -3, 0), ('Near_4', 'A', 138, -224, -12, 90), ('Near_5', 'A', 236, -214, 7, 180),
        ('Near_6', 'B', 224, -112, -26, 180), ('Near_7', 'A', 60, 92, -8, 180), ('Near_8', 'B', 38, 178, 5, 90), ('Near_9', 'A', 108, 214, -14, 90),
        # the last step of the layer, it stands around the outside of the crack
        ('Step_1', 'A', -27, 78, 59, 90), ('Step_2', 'A', -26, -10, 57, 270), ('Step_3', 'A', -27, -99, 50, 90), ('Step_4', 'A', -26, -188, 57.5, 90),
        ('Step_5', 'B', 12, -150, 24, 180), ('Step_6', 'B', 9, 44, 28, 0), ('Step_7', 'A', 3, -62, 19, 270)):
    far(name, f'SM_Dawn_Roof_{kind}', x, y, z, yaw, lamps=True)
# One piece of that step is lower. There the crack of `builders` is open, where one was a few minutes ago: white dust rises out of it into the light, and black machines stand over it and let a
# block down. All of it is above the lid of that place (54 m), which is still loaded when one stands on the roof
CRACK = []                                  # for the window of `rise`


def crack(name, x, y, z, sx, sy, sz):
    CRACK.append(('Block', *(v / 100 for v in strata.to_map('dawn', x * 100, y * 100, z * 100 + TOP)), YAW, 0.0, 0.0, (sx, sy, sz)))
    a = p.single(f'Horizon_Crack_{name}', 'SM_Horizon_Far_Block', 100 * x, 100 * y, 100 * z + TOP, scale=(sx, sy, sz), folder='Horizon')
    a.tags = [*a.tags, FAR]
    p.scenery.remove(a)


for i, (y, z) in enumerate(((-126, 67), (-98, 76), (-72, 70))):                # gantries across it, each on four legs
    crack(f'Beam_{i}', -22, y, z, 40, 1.8, 2.6)
    crack(f'Beam_{i}_Low', -22, y, z - 4.4, 40, 0.8, 0.8)
    for k in range(9):
        crack(f'Beam_{i}_{k}', -40 + 4.5 * k, y, z - 2.6, 0.5, 0.6, 4.2)
    for k, x in enumerate((-40, -4)):
        for m in (-1, 1):
            crack(f'Leg_{i}_{k}_{m}', x, y + 4 * m, (z + 50) / 2, 0.9, 0.9, z - 50)
        crack(f'Foot_{i}_{k}', x, y, 55.6, 1.4, 11, 1.4)
crack('Rope', -20, -98, 60, 0.3, 0.3, 32)
a = p.haze('Horizon_Crack', -2600, -9900, 5600 + TOP, 1700, 4600, 2600, [0.340, 0.343, 0.348], noise=0.3)
a.tags = [*a.tags, FAR]
p.scenery.remove(a)
for label, mesh, x, y, z, travel, speed, scale in (
        ('Block', 'SM_Horizon_Far_Brick', -20, -98, 44, (0, 0, 2100), 130, (0.09, 0.075, 0.08)), ('Lamp', 'SM_LightStrip', -6, -72, 64.6, (-3000, 0, 0), 260, (4, 1.6, 3.4)),
        ('Lamp_2', 'SM_LightStrip', -36, -126, 61.6, (3000, 0, 0), 210, (4, 1.6, 3.4))):
    a = p.drifter(f'Horizon_Crack_{label}', mesh, 100 * x, 100 * y, 100 * z + TOP, travel=travel, speed=speed, scale=scale)
    a.tags = [*a.tags, FAR]
    p.scenery.remove(a)
far('Below', 'SM_Dawn_Below', 120, -108, 0)         # between Near_1 and Near_2: what one sees down there from the bridge
# The islands, 350 to 1500 m, and the towers between them
for name, kind, x, y, z, yaw, shade in (
        ('Isle_1', 'Isle', 330, -420, -30, 0, 1.0), ('Isle_2', 'Isle', -60, -520, -34, 90, 1.0), ('Isle_3', 'Isle', 190, -640, -42, 180, 0.9), ('Isle_4', 'Isle', 700, -580, -24, 0, 1.0),
        ('Isle_5', 'Isle', -420, -760, -20, 180, 1.0), ('Isle_6', 'Isle', 420, -1050, -34, 90, 1.0), ('Isle_7', 'Isle', -160, -1240, -48, 0, 0.9), ('Isle_8', 'Isle', 900, -900, -10, 270, 1.0),
        ('Isle_9', 'Isle', 700, -210, -36, 90, 1.0), ('Isle_10', 'Isle', 160, 420, -30, 0, 1.0), ('Isle_11', 'Isle', 760, 160, -22, 180, 1.0),
        ('Tower_1', 'Tower_E', -96, -400, -8, 0, 0.9), ('Tower_2', 'Tower_B', 348, -560, -20, 0, 1.0), ('Tower_3', 'Tower_C', 258, -760, -20, 0, 1.0), ('Tower_4', 'Tower_D', 640, -690, -10, 90, 1.1),
        ('Tower_5', 'Tower_J', -330, -1010, -10, 90, 1.0), ('Tower_6', 'Tower_F', 610, -1330, 20, 40, 1.0), ('Tower_7', 'Tower_I', 330, -1420, 10, 180, 1.0), ('Tower_8', 'Tower_H', 1300, -900, 10, 0, 1.0),
        ('Tower_9', 'Tower_A', 860, -330, -20, 270, 1.0), ('Tower_10', 'Tower_G', 1240, -640, 0, 0, 1.0), ('Tower_11', 'Tower_F', 560, 330, -20, 0, 1.0), ('Tower_12', 'Tower_J', 60, 560, -10, 90, 0.7)):
    far(name, f'SM_Dawn_{kind}', x, y, z, yaw, shade)

# --- What is larger than a town --------------------------------------------------------------------------

# From 1.5 to 9 km (view V6 of docs/spoilers/WORLD_LOOPS.md, meshes from build_kit_deep.py): towers that carry the next layer, a layer in between that is not closed yet, and two places where
# machines work. One tower grows, one hangs and grows down. Behind the farthest thing there is always one more, and nothing of it can be reached.
# All of it in meters, z from the roof one stands on. It has to look right from `dawn`, and from 130 to 1100 m further on, from `mist` to `chain`
M = 100.0
FOOT, NEXT = -330, kit.UNDER / M            # nothing deeper can be seen through the mist, not even from the top of `chain`, and the underside of the next layer
GROWS = (1650, -2500, 640)                  # the tower that is still being built, and how high it was before the machines came
DOWN, DOWN_K = (340, -2390, 1010), 0.6      # the one that hangs, how far down it was before, and its size. The train of `mist` leaves below it
LOAD = (2037, -2313)                        # beside the first one. From Lever_Beacons in `mist` one looks right between the two
LOAD_FROM, LOAD_WAY = 850, 400
HALF, HALF_K = 545, 0.3                     # the layer in between, its underside
TRUNKS, MASSES, CEILINGS = ('Trunk_A', 'Trunk_B', 'Trunk_C'), ('Mass_A', 'Mass_B'), ('Ceiling_A', 'Ceiling_B')
dice = random.Random('horizon')             # an own one, or every change out here would move things on the roof
PARTS = {}


def big(kind, x, y, z, yaw=0.0, pitch=0.0, roll=0.0, scale=1.0):
    """One copy of a mesh. All copies of the same one become a single actor, see many()."""
    PARTS.setdefault(kind, []).append(unreal.Transform(location=[x * M, y * M, z * M + TOP], rotation=unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), scale=scale if isinstance(scale, tuple) else (scale,) * 3))


def many(name, mesh, rows):
    """Like far(): it stays when the place goes, and Area_horizon shows and hides it."""
    a = p.spawn(unreal.StratumInstancedMesh, f'Horizon_{name}', f'{p.tag}/Horizon')
    c = a.get_editor_property('instances')
    c.clear_instances()
    c.set_static_mesh(p.mesh(mesh))
    quiet(c)
    c.add_instances(rows, False, False)
    a.tags = [*a.tags, FAR]
    p.scenery.remove(a)
    p.counts[mesh] = p.counts.get(mesh, 0) + len(rows)


def trunk(x, y, z0, z1, w, kinds=(0, 1, 2), masses=3):
    """Pieces on top of each other, never quite in line, with what grew on them. `w` 1 is about 240 m wide."""
    n = max(1, round((z1 - z0) / (400 * w)))
    parts, z = [dice.uniform(0.85, 1.15) for _ in range(n)], z0
    for part in parts:
        tall, wide = (z1 - z0) * part / sum(parts), w * dice.uniform(0.86, 1.12)
        big(TRUNKS[dice.choice(kinds)], x + 9 * w * dice.uniform(-1, 1), y + 9 * w * dice.uniform(-1, 1), z, yaw=90 * dice.randrange(4) + dice.uniform(-4, 4), scale=(wide, wide, tall / 400))
        z += tall
    for i in range(masses):
        a, m = dice.uniform(0, math.tau), w * dice.uniform(0.55, 1.0)
        big(dice.choice(MASSES), x + 90 * w * math.cos(a), y + 90 * w * math.sin(a), z0 + (z1 - z0) * (i + dice.random()) / masses, yaw=dice.uniform(0, 360), scale=(m, m, m * dice.uniform(0.8, 1.6)))


def carrier(x, y, w, kinds=(0, 1, 2), masses=4):
    """A trunk that reaches the next layer and spreads into it."""
    trunk(x, y, FOOT, NEXT + 60, w, kinds, masses)
    big('Roots', x, y, NEXT + 10, yaw=dice.uniform(0, 360), scale=(w, w, w * dice.uniform(0.7, 1.0)))
    for i in range(2):
        a, m = dice.uniform(0, math.tau), w * dice.uniform(0.7, 1.1)
        big(dice.choice(MASSES), x + 95 * w * math.cos(a), y + 95 * w * math.sin(a), NEXT - 30, yaw=dice.uniform(0, 360), scale=m)


def line(kind, a, b, wide, high):
    """A mesh of 1000 m from one point to another."""
    d = [b[k] - a[k] for k in range(3)]
    big(kind, *a, yaw=math.degrees(math.atan2(d[1], d[0])), pitch=math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), scale=(math.dist(a, b) / 1000, wide, high))


def inside(shape, x, y):
    found = False
    for (x0, y0), (x1, y1) in zip(shape, shape[1:] + shape[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
            found = not found
    return found


MACHINES = {}


def machines(label, x, y, z, k, rotation, radius, angles, below, steps, timing, machine, clearance, reach):
    """AStratumBuilder. `steps`: blocks from bottom to top as (x, y, z, sizes) in the meters of the actor, before `k`. `below`: where the blocks come from, out of sight. Returns its posts."""
    posts = [(radius * k * math.cos(math.radians(a)), radius * k * math.sin(math.radians(a)), below) for a in angles]
    order = []
    for step in steps:                      # inside a step, every machine takes what is closest to it
        rest = [tuple(v * k for v in q) for q in step]
        while rest:
            q = posts[len(order) % len(posts)]
            order.append(min(rest, key=lambda b: math.dist(b[:2], q[:2])))
            rest.remove(order[-1])
    MACHINES[label] = dict(at=[(*(v / M for v in strata.to_map('dawn', x * M, y * M, z * M + TOP)), rotation.yaw + YAW, rotation.roll)], blocks=[tuple(map(float, q)) for q in order], posts=posts,
                           numbers=[(float(timing[0]), timing[1], clearance * k * M, reach * k * M, machine * k)])
    b = p.spawn(unreal.StratumBuilder, f'Horizon_{label}', f'{p.tag}/Horizon', x * M, y * M, z * M + TOP, rotation=rotation)
    b.tags = [*b.tags, FAR]
    p.scenery.remove(b)
    p.put(b, **{f'{part}_mesh': p.mesh(f'SM_Horizon_Far_{kind}') for part, kind in (('block', 'Brick'), ('climber', 'Climber'), ('arm', 'Arm'))}, lamp_mesh=p.mesh('SM_LightStrip'),
          lamp=unreal.Transform(location=[-6700, 300, 12700], rotation=unreal.Rotator(), scale=[40, 5, 40]),
          blocks=[unreal.Transform(location=[v * M for v in q[:3]], rotation=unreal.Rotator(), scale=[q[3] / 80, q[4] / 80, q[5] / 50]) for q in order],
          posts=[unreal.Vector(*(v * M for v in q)) for q in posts], cycle=timing[0], placed_at_start=timing[1], clearance=clearance * k * M, rest_reach=reach * k * M, machine_scale=machine * k)
    return posts


def post(x, y, z0, z1, wide):
    """In pieces: the mist is worked out per vertex, so one long box would be as pale at its top as at its foot."""
    n = max(1, round((z1 - z0) / 110))
    for i in range(n):
        big('Block', x, y, z0 + (z1 - z0) * (i + 0.5) / n, scale=(wide * (1 + 0.06 * (i % 2)), wide * (1 + 0.06 * (i % 2)), (z1 - z0) / n))


# The tower that grows, full size: columns, something between them, a plate on top, 100 m each. From here 60 s for a block would be 70 m/s on the way up, that still looks like a toy
u, steps = dice.uniform, []
for i in range(5):
    up, wide, deep = 100 * i, u(75, 125), u(75, 115)
    columns = [(-wide, -deep), (wide, -deep), (wide, deep), (-wide, deep), (u(-30, 30), u(-30, 30))]
    steps.append([(*q, up, u(22, 42), 26, 100.5) for q in columns if dice.random() < 0.85])
    steps.append([(u(-60, 60), u(-60, 60), up + 0.5, *dice.choice(((95, 70, 76), (150, 20, 90), (22, 135, 93), (120, 90, 40)))) for _ in range(dice.choice((1, 1, 2)))])
    steps.append([(u(-65, 65), u(-50, 50), up + 100, u(170, 300), u(170, 260), u(15, 34))])
x, y, z = GROWS
trunk(x, y, FOOT, z - 3, 1.0, (0, 2), 3)
for px, py, _ in machines('Tower', x, y, z, 1.0, unreal.Rotator(), 290, (110, 200, 290), -160 - z, steps, (80.0, 12), 1.2, 90, 230):       # no post where the load comes down
    post(x + px, y + py, FOOT, NEXT + 60, 20)
# The one that hangs gets thinner on its way down, its blocks come through the layer
steps = []
for i in range(9):
    on, w = 100 * i, 170 * (1.0 - 0.05 * i)
    steps.append([(u(-30, 30), u(-30, 30), on, w * u(0.7, 1.3), w * u(0.7, 1.3), 100.5)])
    steps.append([(cx * w * 0.8, cy * w * 0.8, on + u(0, 25), w * u(0.3, 0.7), w * u(0.3, 0.7), u(60, 190)) for cx, cy in ((-1, 0), (0, 1), (1, 0), (0, -1)) if dice.random() < 0.7])
x, y, z = DOWN
trunk(x, y, z + 3, NEXT + 60, 0.6, (1, 2), 3)
for px, py, _ in machines('Tower_Down', x, y, z, DOWN_K, unreal.Rotator(roll=180), 390, (70, 190, 310), z - NEXT - 110, steps, (90.0, 14), 1.5, 150, 270):
    post(x + px, y - py, z - 760, NEXT + 60, 13)            # it stands on its head, so its y is turned around
    big('Climber', x + px, y - py, z - 770, yaw=90 * dice.randrange(4), scale=0.35)

# What Lever_Beacons sets free: a piece for the next tower, on two ropes. It goes down as far as it is tall and stays there, on what stands ready for it
x, y = LOAD
trunk(x, y, FOOT, LOAD_FROM - LOAD_WAY - 95, 0.75, (2,), 1)
load = p.mover('Horizon_Load', 'SM_Horizon_Far_Mass_A', x * M, y * M, LOAD_FROM * M + TOP, (0, 0, -LOAD_WAY * M), 800, yaw=30, sounds=None, scale=(0.95, 0.95, 1.1), acceleration=60.0,
               loop_sound='None', start_sound='Structure_Groan_2', stop_sound='Mass_Set', sound_radius=1200000.0)          # heard from 3 km away, and louder than the wind there
load.tags = [*load.tags, FAR]
quiet(load.get_editor_property('moving_mesh'))
for i, side in enumerate((-1, 1)):
    t = math.atan2(y - 0, x - 444) + math.pi / 2            # beside each other as seen from there
    rope = p.single(f'Horizon_Rope_{i}', 'SM_Horizon_Far_Block', (x + 48 * side * math.cos(t)) * M, (y + 48 * side * math.sin(t)) * M, (LOAD_FROM + 60 + 540) * M + TOP, math.degrees(t), scale=(9, 9, 1080), folder='Horizon')
    rope.tags = [*rope.tags, FAR]
    p.attach(rope, load)
big('Mass_B', x, y, NEXT + 20, scale=(1.0, 1.0, 0.5))

# The towers that carry the next layer. In the first row they stand apart, so that one sees the ones behind
for x, y, w, kinds in ((1440, -3700, 1.0, (1, 0)), (3050, -2050, 1.1, (0, 1)), (-1500, -2300, 0.9, (2, 0)), (2300, 900, 0.9, (2, 1)), (4300, -500, 1.2, (0, 2)), (-450, 2650, 1.0, (1, 0)), (3500, 2500, 1.2, (2, 0)),
                       (600, -6300, 1.5, (0, 2)), (2500, -6400, 1.7, (1, 0)), (4700, -5000, 1.6, (2, 0)), (6600, -2500, 1.8, (0, 1)), (7000, 1400, 1.8, (1, 2)), (-2600, -5400, 1.6, (0, 2)), (1500, -8800, 2.4, (0, 2)),
                       (4300, -8300, 2.6, (1, 0))):
    carrier(x, y, w, kinds, 4 if w < 1.5 else 2)
for x, y, top, w in ((760, -3150, 160, 0.5), (2350, -3300, 330, 0.7), (-300, -3300, 90, 0.6), (3900, -3300, 260, 0.8), (2900, -900, 120, 0.6), (1700, 1900, 200, 0.7)):      # never got that high
    trunk(x, y, FOOT, top, w, masses=1)
big('Frame', -300, -1900, -60, yaw=15)
big('Frame', 2350, -3300, 322, yaw=40, scale=0.7)

# The layer in between: pieces of 600 m, smaller ones where it is not closed yet
EDGE_OF = [(2560, -4300), (2700, -3500), (2580, -2950), (2760, -2500), (2700, -1800), (3050, -1250), (3700, -1050), (4300, -1300), (5000, -1200), (5200, -2600), (5000, -4400), (3900, -4700)]
HOLES = [[(3300, -3500), (3900, -3700), (4150, -3100), (3700, -2750), (3350, -2950)], [(3350, -1900), (3800, -2050), (3900, -1550), (3500, -1400)]]


def layer(x, y, a):
    hits = [inside(EDGE_OF, x + a * i / 4, y + a * k / 4) and not any(inside(h, x + a * i / 4, y + a * k / 4) for h in HOLES) for i in range(5) for k in range(5)]
    if not any(hits):
        return
    if not all(hits) and a > 200:
        for i in (0, 1):
            for k in (0, 1):
                layer(x + i * a / 2, y + k * a / 2, a / 2)
        return
    if sum(hits) < 13:
        return
    loose = 0.0 if all(hits) else 0.07 * a                  # at the edge every piece ends at another place and height
    s = a / 1000 * dice.uniform(1.0, 1.06)
    big(dice.choice(CEILINGS), x + a / 2 + dice.uniform(-loose, loose), y + a / 2 + dice.uniform(-loose, loose), HALF + (dice.uniform(-26, 34) if loose else dice.uniform(-9, 9)),
        yaw=90 * dice.randrange(4) + dice.uniform(-1, 1) * (5 if loose else 1), scale=(s, s, HALF_K * (dice.choice((0.35, 0.5, 0.8, 1.2)) if loose else dice.uniform(0.9, 1.1))))


for i in range(5):
    for k in range(7):
        layer(2500 + 600 * i, -4900 + 600 * k, 600)
for x, y, top, w in ((2780, -2350, 860, 0.35), (2850, -3350, 1010, 0.45), (3150, -1330, 800, 0.3)):                 # a town begins on it
    trunk(x, y, HALF + 60, top, w, masses=1)
for x, y, w in ((2750, -2700, 0.35), (3150, -1500, 0.3), (4400, -1500, 0.5), (2800, -3900, 0.5)):                   # and one below it
    big('Hanging', x, y, HALF + 10, yaw=dice.uniform(0, 360), scale=(w, w, w * 0.7))

# What hangs from the next layer, far away
for x, y, long, w in ((1240, -640, 1000, 0.42), (-900, -2300, 600, 1.1), (1900, -1700, 520, 0.8), (3450, -1900, 700, 1.1), (-2250, -1300, 740, 1.0), (1500, 620, 520, 0.9), (-700, 920, 660, 0.75), (340, 2260, 720, 1.1),
                      (2380, 1960, 800, 1.0), (-2620, 1780, 540, 1.2), (3300, -600, 640, 1.0)):
    big('Hanging', x, y, NEXT + 20, yaw=dice.uniform(0, 360), scale=(w, w, long / 780))

# And above the roofs, `mist`, the ropeway and `stacks` a town, its houses upside down, in three rows, each one paler than the one before it. The mist takes them from half their height on, so all
# of them hang from something that nobody can make out. (x, y) of the ways of the player, in meters from the origin of `dawn`: over the roofs, along `mist`, up the ropeway, roof of `stacks`
WAYS = [(0, 0), (120, -40), (320, -20), (520, 0), (330, 130), (380, 260), (380, 392)]
town = random.Random('town')
hung = []


def away(x, y):
    """How far beside the closest way"""
    best = 1e9
    for (x0, y0), (x1, y1) in zip(WAYS, WAYS[1:]):
        dx, dy = x1 - x0, y1 - y0
        k = min(1.0, max(0.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x - x0 - k * dx, y - y0 - k * dy))
    return best


def shown(x, y, row):
    """The two rows in the back leave the light of the horizon free, and what moves out there, as seen from Lever_Beacons in `mist`"""
    turn = math.degrees(math.atan2(y + 11, x - 444))
    return row < 2 or all(abs(turn - at) > half for at, half in ((kit.GLOW_YAW + 90, 11), *((math.degrees(math.atan2(q[1] + 11, q[0] - 444)), 5) for q in (LOAD, GROWS, DOWN))))


KEEP = [(DOWN[0], DOWN[1], 420), (*GROWS[:2], 420), (*LOAD, 380), (-214, -1213, 300), (1240, -640, 260)]           # what else goes up there, and how much air it needs
for row, (count, near, wide, low, high, gap, kinds, k0, k1) in enumerate((
        (4, 0, 170, 560, 680, 300, 'AB', 0.75, 1.0), (13, 330, 760, 370, 560, 330, 'AB', 0.8, 1.15), (22, 900, 1650, 330, 620, 370, 'CDE', 0.9, 1.5), (30, 1800, 3300, 330, 720, 470, 'CDE', 1.2, 2.2))):
    found = 0
    for _ in range(4000):
        x, y = town.uniform(200 - wide, 200 + wide), town.uniform(120 - wide, 120 + wide)
        if not near <= away(x, y) <= wide or not shown(x, y, row) or any(math.dist((x, y), q[:2]) < max(gap, q[2]) for q in hung) or any(math.dist((x, y), q[:2]) < q[2] for q in KEEP):
            continue
        size = town.uniform(k0, k1)
        big(f'Drop_{kinds[found % len(kinds)]}', x, y, town.uniform(low, high), yaw=town.uniform(0, 360), scale=(size, size, size * town.uniform(0.85, 1.15)))
        hung.append((x, y, gap))
        found += 1
        if found == count:
            break

# It is silent up there. Only now and then, minutes apart, the ropes of one of the two closest houses give by a hand's width. A mover without a mesh that goes there and back sounds at both ends
for i, ((x, y), half) in enumerate(((hung[0][:2], 143.0), (hung[2][:2], 227.0))):
    creak = p.mover(f'Dawn_Town_Creak_{i}', 'SM_Block', x * M, y * M, TOP + 260 * M, (0, 0, 10), 10, sounds=None, cycle_pause=half - 1.5, cycle_ramp=0.5, cycle_shift=0.42 + 0.31 * i,
                    loop_sound='None', start_sound='Town_Creak', stop_sound='None', sound_radius=70000.0)
    creak.get_editor_property('moving_mesh').set_static_mesh(None)

# Ways and hoses between them
for kind, a, b, wide, high in (('Bridge', (1650, -2500, 175), (1440, -3700, 195), 1.1, 1.1), ('Bridge', (1440, -3700, 470), (2700, -3500, 540), 1.0, 1.0), ('Bridge', (3050, -2050, 250), (4300, -500, 225), 1.2, 1.2),
                               ('Hoses', (1440, -3700, 900), (600, -6300, 980), 2.0, 1.6), ('Hoses', (3050, -2050, 1150), (4300, -500, 1100), 1.6, 1.4), ('Hoses', (1650, -2500, 420), (2700, -2450, 560), 1.3, 1.0)):
    line(kind, a, b, wide, high)
# Lamps show how large all of it is. Rows of small cold ones: the first of the row, out of which side of the tower it shines, how many beside and above each other, height of one, distance.
# They were set on flat parts of their walls, so they belong to everything above this line: whoever changes that has to look at them again
COLD_ROWS = ((1575, -2377, 587, 86, 3, 1, 5.1, 25.4), (1587, -2379, 217, 86, 5, 2, 4.8, 22.4), (1577, -2408, 444, 89, 3, 3, 4.8, 21.7), (1385, -3592, 849, 90, 3, 2, 6.7, 28.3), (1394, -3597, 505, 86, 4, 2, 6.9, 31.0),
             (2959, -1961, 776, 140, 3, 1, 5.8, 23.5), (2218, 884, 649, 188, 3, 2, 4.0, 16.1), (2205, 870, 288, 179, 4, 2, 4.0, 17.1), (2192, 909, 1041, 137, 2, 2, 4.0, 25.7), (4228, -476, 770, 194, 2, 2, 6.8, 29.9),
             (4219, -481, 398, 181, 3, 3, 6.8, 28.2), (331, -2311, 1243, 87, 4, 2, 4.2, 17.3), (294, -2309, 1237, 87, 3, 3, 4.2, 17.1), (-1462, -2187, 748, 90, 3, 3, 5.6, 28.0), (-1532, -2199, 345, 84, 6, 2, 4.9, 22.9),
             (-364, 2552, 766, 268, 5, 2, 4.0, 17.4), (-379, 2553, 284, 270, 4, 2, 4.0, 17.3))
rows = []
for x, y, z, yaw, n, high, size, gap in COLD_ROWS:
    s, c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    for i in range(n):
        for k in range(high):
            if dice.random() < 0.72:
                rows.append(unreal.Transform(location=[(x + s * gap * i) * M, (y - c * gap * i) * M, (z + 3.4 * size * k) * M + TOP], rotation=unreal.Rotator(yaw=yaw),
                                             scale=(30, 0.25 * size * dice.choice((1.8, 2.2, 3.2)), size / 0.24)))
cold = rows
# A few warm ones, only where somebody could stand: on the bridges
rows = []
for a, b, at in (((1650, -2500, 175), (1440, -3700, 195), (0.16, 0.43)), ((3050, -2050, 250), (4300, -500, 225), (0.12, 0.31, 0.72)), ((1440, -3700, 470), (2700, -3500, 540), (0.38,))):
    for t in at:
        x, y, z = (a[k] + (b[k] - a[k]) * t for k in range(3))
        size = math.dist((x, y), (300, 0)) / 560
        rows.append(unreal.Transform(location=[x * M, y * M, (z + 17 + size / 2) * M + TOP], rotation=unreal.Rotator(yaw=math.degrees(math.atan2(y, x - 300))), scale=(size / 0.12, size / 4, size / 0.24)))
many('Lamps_Warm', 'SM_LightStrip_Warm', rows)
# All of this for the other places that see it, in meters of the map. Then what belongs to nobody comes in: the towers one can recognize, and the great wall in front of the planet.
# Behind the wall nothing can stand, that is the room of the planet
back = strata.PLACES['dawn']


def in_map(t):
    x, y, z = (v / M for v in strata.to_map('dawn', t.translation.x, t.translation.y, t.translation.z))
    turn = t.rotation.rotator()
    return x, y, z, turn.yaw + YAW, turn.pitch, turn.roll, (t.scale3d.x, t.scale3d.y, t.scale3d.z)


def here(x, y, z):
    """From meters of the map into meters of this place, z from the roof one stands on, as big() wants it."""
    return back['at'][1] - y, x - back['at'][0], z - back['at'][2] - TOP / M


def behind_the_wall(t):
    x, y = in_map(t)[:2]
    return x > country.WALL_X - 40 and y > -5400


for kind in PARTS:
    PARTS[kind] = [t for t in PARTS[kind] if not behind_the_wall(t)]
cold = [t for t in cold if not behind_the_wall(t)]
# The walls of the city (far_city.py) stand further back than the old ones. So many meters each lamp goes back until it sits on one, None: there is no wall behind it.
# Measured from the rows without this step, so it belongs to COLD_ROWS and to the towers as they stand now
ON_WALL = (41.2, 100.6, 100.6, 34.9, 35.4, 13.8, 27.9, 27.7, 27.7, 46.9, 71.5, 52.1, 52.1, 5.7, 6.0, 6.6, 31.5, 53.4, 12.1, 43.6, 26.7, 62.2,
           13.2, 6.3, 25.8, 62.4, 0.8, -23.8, -60.3, -9.6, 4.5, -23.8, 15.1, -3.3, 21.8, 16.9, 25.6, 56.9, 37.1, 64.3, 49.3, 25.3, 51.3, 25.8,
           12.2, 40.5, 22.4, 8.8, 16.6, 64.3, 64.3, 103.2, 103.2, 103.2, None, None, None, 67.0, 42.4, 42.4, 15.2, 22.8, 50.8, 34.8, 74.3, 74.3)
assert len(ON_WALL) == len(cold), len(cold)
for t, gap in zip(cold, ON_WALL):
    if gap is not None:
        a = math.radians(t.rotation.rotator().yaw)
        t.translation = unreal.Vector(t.translation.x - (gap - 0.6) * M * math.cos(a), t.translation.y - (gap - 0.6) * M * math.sin(a), t.translation.z)
cold = [t for t, gap in zip(cold, ON_WALL) if gap is not None]
country.save('dawn', dict(near=NEAR, crack=CRACK, far=[(kind, *in_map(t)) for kind, rows in PARTS.items() if not kind.startswith('Drop') for t in rows], cold=[in_map(t) for t in cold],
                          **{f'{label}_{name}': rows for label, parts in MACHINES.items() for name, rows in parts.items()}))
found, lights = country.shapes()
for kind, x, y, z, yaw, pitch, roll, scale in found:
    big(kind, *here(x, y, z), yaw - YAW, pitch, roll, scale)
warm = []
for x, y, z, yaw, wide, high, is_warm in lights:
    at = here(x, y, z)
    (warm if is_warm else cold).append(unreal.Transform(location=[at[0] * M, at[1] * M, at[2] * M + TOP], rotation=unreal.Rotator(yaw=yaw - YAW), scale=(20, wide / 4, high / 0.24)))
for name, at, yaw, travel, speed, scale, is_warm in country.moving():
    x, y, z = here(*at)
    a = p.drifter(f'Horizon_{name}', 'SM_LightStrip_Warm' if is_warm else 'SM_LightStrip', x * M, y * M, z * M + TOP, yaw - YAW, travel=tuple(v * M for v in travel), speed=speed, scale=scale)
    a.tags = [*a.tags, FAR]
    p.scenery.remove(a)
many('Lamps', 'SM_LightStrip', cold)
many('Lamps_Land', 'SM_LightStrip_Warm', warm)
for kind, rows in PARTS.items():
    many(f'Far_{kind}', f'SM_{"Dawn" if kind.startswith("Drop") else "Horizon_Far"}_{kind}', rows)

# The next layer: there is no sky here either. One soft surface behind the mist, paler where light comes through it, and a tower that hangs from it. All of its light is painted, nothing of it casts a shadow
far('Under', 'SM_Dawn_Under', 0, 0, kit.UNDER / 100, shade=1.0)
far('Hanging', 'SM_Dawn_Hanging', -214, -1213, kit.UNDER / 100, yaw=90, shade=0.9)
glow('Under_Light', kit.HOLE[0] / 100, kit.HOLE[1] / 100, 760, 1.0, [0.040, 0.043, 0.046], (46000, 46000, 96000))
# Light falls through it down onto the town, everywhere from the same direction: (x, y, width, height of its foot and of its head, all in meters, brightness, a number that makes it different).
# They stand still, only the streaks in them drift. The first one comes out of the largest opening, the second one stands straight ahead of whoever comes up the stairs
for i, (x, y, wide, foot, head, power, seed) in enumerate((
        (2450, -3050, 1150, -260, 1560, 1.0, 0.13), (-260, -2350, 460, -240, 1500, 1.0, 0.57), (760, -1480, 210, -160, 1120, 0.8, 0.31), (-1450, -2200, 760, -260, 1530, 0.8, 0.79),
        (1280, 3150, 900, -260, 1560, 0.9, 0.44), (3100, 380, 560, -260, 1500, 0.8, 0.92))):
    a = p.single(f'Horizon_Beam_{i}', 'SM_Dawn_Beam', 100 * x, 100 * y, 100 * foot + TOP, math.degrees(math.atan2(-150 - y, 200 - x)), 0, (1, wide, head - foot), (2.4 * power, seed), folder='Horizon')
    turn = a.get_actor_rotation()
    a.set_actor_rotation(unreal.Rotator(roll=9.0 if math.sin(math.radians(turn.yaw - 45)) > 0 else -9.0, pitch=0.0, yaw=turn.yaw), False)
    a.tags = [*a.tags, FAR]
    p.scenery.remove(a)

p.zone_box(unreal.StratumZone, 'Zone_Horizon', 'Zones', 5620, END + 200, -9000, 9000, A + 480, 15000).set_editor_property('zone_name', 'dawn')
p.zone_box(unreal.StratumZone, 'Zone_Horizon_2', 'Zones', END, 52500, -9000, 82200, -6500, 17500).set_editor_property('zone_name', 'mist')         # `mist`, `stacks` and `chain`
# On the roof west of the shaft of the stairs, and on the roofs of the houses in front of it. Below both the player is inside of the block
p.zone_box(unreal.StratumZone, 'Zone_Horizon_West', 'Zones', -2000, 5620, -9000, 9000, TOP - 400, 15000).set_editor_property('zone_name', 'dawn')
p.zone_box(unreal.StratumZone, 'Zone_Horizon_Roofs', 'Zones', 2500, 5620, -9000, -2950, A + 480, TOP - 400).set_editor_property('zone_name', 'dawn')
area = p.spawn(unreal.StratumLoadArea, 'Area_horizon', f'{p.tag}/Mechanisms')
p.put(area, far_tag=FAR)
p.link(area, zones=[L(f'Zone_Horizon{n}') for n in ('', '_2', '_West', '_Roofs')])

# --- Light ------------------------------------------------------------------------------------------------

p.wall_lamp('First', 720, 150, 290, -90, 15, 1100, 110, trail=True, reach=900)          # beside the first steps, low enough to shine back into the passage. In there it only lit the passage
p.wall_lamp('First_2', 1540, 150, 735, -90, length=120, light=False, trail=True, reach=900)
p.wall_lamp('Landing', 2240, -150, 1060, 90, 5, 900, 110, trail=True, reach=900)
p.spot('Dawn_Well', 1560, 60, 1540, (1552, 34, 500), 700, 1500, 14, 3, False, PALE)
p.lamp('Dawn_Well_Light', 1545, 20, 590, 2.4, 620, color=PALE, strip=0)                       # what the landing throws back
p.haze('Well', 1560, 58, 960, 130, 118, 620, [0.042, 0.046, 0.050], top=0.5, noise=-1.5)
p.spot('Dawn_Blade', (SLIT[0] + SLIT[1]) / 2, (SLIT[2] + SLIT[3]) / 2, DRIP[4] + 850, ((SLIT[0] + SLIT[1]) / 2, (SLIT[2] + SLIT[3]) / 2 - 20, A), 950, 2600, 40, 5, True, PALE)
p.haze('Blade', (SLIT[0] + SLIT[1]) / 2, (SLIT[2] + SLIT[3]) / 2, 1500, 560, 150, 760, [0.020, 0.022, 0.024], top=0.4, noise=-1.5)
p.lamp('Dawn_Pool_Light', 3550, 185, A + 60, 3.0, 1100, color=PALE, strip=0)                  # what the wet stone throws back
p.haze('Blade_Mirror', 3550, -10, A - 9, 470, 46, 7, [0.050, 0.056, 0.062], noise=-0.6)      # the blade once more, upside down in the black water
p.wall_lamp('Way_2', 4720, UP_2 + 150, A + 290, -90, 8, 900, 90, trail=True, reach=900)          # behind the door, on the steps
for i in range(1, 5):
    a, wide, z = SLITS[i]
    p.lamp(p.name_of(f'Slit_{i}'), a, UP_2 - 150, z + 175, 1.5 + 1.6 * i, 700, color=PALE, strip=0)
p.spot('Dawn_Open_Sky', 8350, 400, TOP - 40, (8250, 180, B), 300, 2600, 70, 20, False, PALE)
p.haze('Open', 8150, 600, 2720, 780, 600, 760, [0.018, 0.020, 0.022], top=0.5)
p.post_lamp('Hall', 6640, 930, B, -45, 11, 1300, 240, trail=True, reach=1100)
cos = HOUSE[0] + 70, HOUSE[1] + 330              # below the lamp of the house
p.lamp('Dawn_House_Light', *cos, TOP + 225, 13, 900, color=WARM, strip=0)
p.post_lamp('Bridge', CANYON[0] - 70, BRIDGE + 230, TOP, 0, 16, 1300, 240, trail=True, reach=1300)
# On the roofs: at the foot of the stair and beside every place where it is not clear how to go on. Behind some of the panes somebody has left the light on, they need none of their own
p.post_lamp('Roofs_1', 10480, -3650, TOP - 500, 180, 12, 1200, 230, trail=True, reach=1200)
p.wall_lamp('Roofs_2', 8520, -3610, TOP - 420, 90, 9, 950, 120, trail=True, reach=1100)
p.wall_lamp('Roofs_3', 7060, -3690, TOP - 445, 0, 10, 1000, 110, trail=True, reach=1100)
bulb = loft(560, -182)
p.add('Roofs/H3/Things', 'SM_Mist_Pendant', *bulb, TOP + LOFT + 312, scale=(0.75, 0.75, 0.75))
p.add('Roofs/H3/Things', 'SM_Mist_Pendant_Glow', *bulb, TOP + LOFT + 312, scale=(0.75, 0.75, 0.75))
p.lamp('Dawn_Attic_Light', *bulb, TOP + LOFT + 128, 7, 800, color=WARM, strip=0)
p.post_lamp('Garden', 4860, -4030, TOP - 760, 225, 11, 1200, 230, trail=True, reach=1200)
p.wall_lamp('Roofs_5', 4262, -5240, TOP - 560, 90, 10, 1100, 120, trail=True, reach=1100)
p.wall_lamp('Roofs_6', 6815, UPPER, TOP - 690, 90, 8, 900, 120, trail=True, reach=1100)
p.post_lamp('Roofs_8', 10680, -5080, TOP - 820, 225, 12, 1200, 230, trail=True, reach=1200)
p.wall_lamp('Roofs_9', 10706, -3560, TOP - 640, 0, 10, 1100, 120, trail=True, reach=1100)
p.post_lamp('Lever', LEVER_X - 140, LEVER_Y - 180, TOP - 880, 0, 6.3, 1100, 240, color=COLD)               # behind whoever stands there, so it shines on the lever
p.post_lamp('Crane_Foot', 10330, 480, TOP - 880, 0, 12, 1200, 240, trail=True, reach=1200)
p.post_lamp('Quay', END - 90, 400, TOP, 180, 16, 1400, 240, trail=True, reach=1400)

# --- Sound ------------------------------------------------------------------------------------------------------

for label, name, x, y, z, volume, radius, pitch in (('Mass', 'Layer_Loop', 700, 0, 300, 0.5, 1800, 0.9), ('Drip', 'Drips_Loop', 3550, 0, A + 200, 0.7, 1900, 1.1),
                                                    ('Breath', 'Wind_Loop', 8150, 600, TOP - 100, 0.55, 2400, 0.9), ('Open_1', 'Wind_Open_Loop', 8700, -2900, TOP + 300, 0.75, 6500, 1.0),
                                                    ('Open_2', 'Wind_Open_Loop', 10600, 600, TOP - 500, 0.5, 4500, 0.8), ('Sea', 'Mist_Loop', 8000, -7000, TOP - 2500, 0.7, 11000, 0.9),
                                                    ('Mast', 'Wind_Strong_Loop', 9720, -1000, TOP + 1500, 0.35, 2600, 1.3),
                                                    ('Street', 'Wind_Loop', 7000, -4650, TOP - 900, 0.55, 3600, 0.75), ('Loft', 'Wind_Loop', 6400, -3690, TOP - 500, 0.35, 1300, 1.2),
                                                    ('Canyon', 'Wind_Loop', 10600, -1300, TOP - 1100, 0.6, 3400, 0.65), ('Crane', 'Wind_Strong_Loop', CX, CY, TOP + 900, 0.4, 3200, 0.8)):
    p.sound(p.name_of(label), name, x, y, z, volume, radius, pitch)

# --- Zones ------------------------------------------------------------------------------------------------------------

p.here(-40, 12600, -9000, 9000, -9000, 6500)
p.mood('First', 0, 2500, -400, 400, -100, 1600, blend=2.0, priority=1, ambient_intensity=0.075, fog_density=0.004, fog_color=(0.009, 0.010, 0.012))
p.mood('Drip', 2500, 4600, -1100, 1100, 700, 2700, blend=2.5, priority=1, fog_density=0.006, fog_color=(0.020, 0.025, 0.030), ambient_intensity=0.10, ambient_color=(180, 200, 220))
p.mood('Second', 4600, 6400, -1100, 0, 700, 2700, blend=2.5, priority=1, fog_density=0.010, fog_color=(0.040, 0.047, 0.055), ambient_intensity=0.11, ambient_color=(196, 210, 226), exposure=1.9)
p.mood('Hall', 6400, 9100, -1400, 1400, 1800, TOP - 60, blend=2.5, priority=2, **{**OPEN_AIR, 'ambient_intensity': 0.13, 'sun_intensity': 0.35,
                                                                             'fog_glow': tuple(v * 0.9 / 0.35 for v in OPEN_AIR['fog_glow']), 'exposure': 1.75})
p.mood('Attic', 5890, 7030, -4140, -3240, TOP - 760, TOP - 250, blend=1.5, priority=2, **{**OPEN_AIR, 'ambient_intensity': 0.12, 'sun_intensity': 0.35,
                                                                             'fog_glow': tuple(v * 0.9 / 0.35 for v in OPEN_AIR['fog_glow']), 'exposure': 1.8})
p.mood('Open', -2000, END, -9000, 9000, -9000, 12000, like='mist', blend=3.0, **OPEN_AIR)
p.fall_zone('Fall_Dawn_Hall', 6400, 9100, -1400, 1400, 1900, 3300, (6700, 600, B), 40)
# Whoever falls from the big roof is above DEEP when it fades out, whoever falls from one of the houses in front of it is below. They come back to the side they came from
DEEP = TOP - 1150
p.fall_zone('Fall_Dawn_Edge', -2000, CANYON[0], -9000, Y0, DEEP, TOP - 100, (TURN_X, -900, TOP), -70)
p.fall_zone('Fall_Dawn_Canyon', CANYON[0], CANYON[1], -3400, Y1, DEEP, TOP - 100, (9700, BRIDGE, TOP), 0)
p.fall_zone('Fall_Dawn_Quay', CANYON[1], END, -9000, Y0, DEEP, TOP - 100, (11600, -1900, TOP), 60)
MID, SOUTH = -4650.0, -5140.0                   # who falls into the other half of the street comes back to the last sphere: that never is further on than they were
for name, x0, x1, y0, y1, back, yaw in (
        ('H1', 9225, 10700, MID, Y0, (9900, -3500, TOP - 500), 180), ('H2', 7540, 9225, MID, Y0, (8080, -3420, TOP - 560), 180), ('Terrace', 5850, 7540, MID, Y0, (7300, -3600, TOP - 720), 190),
        ('Plank', 5510, 5850, MID, Y0, (6150, -3690, TOP + LOFT), 180), ('Garden', -2000, 5510, OUT, Y0, (5200, -3760, TOP - 760), 225), ('Duct', -2000, 5510, STREET, OUT, (4700, -4180, TOP - 760), -90),
        ('H5', -2000, 5760, -9000, SOUTH, (5200, -5310, TOP - 780), 0), ('H6', 5760, 7460, -9000, SOUTH, (6860, -5720, TOP - 640), 0), ('H7', 7460, 9160, -9000, SOUTH, (8600, -5740, TOP - 700), 0),
        ('H8', 9160, 10700, -9000, SOUTH, (9400, -5740, TOP - 820), 0), ('Corner', 10700, END, -9000, OUT, (10870, -5260, TOP - 820), 90), ('K1', 10700, END, OUT, Y0, (10900, -4260, TOP - 860), 90),
        ('K1_End', CANYON[0], CANYON[1], Y0, -2360, (10890, -2860, TOP - 860), 90), ('K2', CANYON[0], CANYON[1], -2360, Y1, (10560, -200, TOP - 880), 90)):
    p.fall_zone(f'Fall_Dawn_{name}', x0, x1, y0, y1, -9000, DEEP, back, yaw)
p.fall_zone('Fall_Dawn_Back', -2000, CANYON[1], Y1, 9000, -9000, TOP - 100, (9500, 0, TOP), -40)
p.fall_zone('Fall_Dawn_Cable', CANYON[1], END - 200, Y1, 9000, -9000, TOP - 100, (11810, 1500, TOP), 95)         # beside the pier of the ropeway, the rest of it is Fall_Mist_Cable
p.ending('Ending_4', 6500, CANYON[0] - 300, EDGE, -700, TOP - 20, TOP + 400, 'Far out in the mist, something still keeps to its timetable.', delay=14.0)

# --- Route and views ------------------------------------------------------------------------------------------------------

go = p.go
go('walk', 300, 0, 0)
go('walk', 540, 0, 0)
go('shot', '01_FirstFlight', 0, 16)
go('walk', 1550, 0, 500)
go('walk', 2560, 0, A)
go('walk', 2760, -60, A)
go('shot', '02_DripRoom', 6, 3)
go('walk', 2920, DAM, A)
go('walk', 4180, DAM, A + 5)
go('shot', '03_DripBack', 168, 4)
go('walk', 4330, UP_2 + 60, A)
go('walk', 4570, UP_2, A)
go('shot', '04_SecondFlight', -6, 14)
go('walk', 5500, UP_2, A + 500)
go('walk', 6420, UP_2, B)
go('walk', 6720, -480, B)
go('shot', '05_LastRoof', 42, 18)
go('walk', 6680, 300, B)
go('walk', 6700, WALL_Y, B)
go('walk', 7720, WALL_Y, B + RISE)
go('shot', '06_ThePlateNobodyLaid', -48, 10)
go('walk', 8740, WALL_Y, B + 2 * RISE)
go('walk', TURN_X, 900, B + 2 * RISE)
go('shot', '07_LastFlight', -90, 22)
go('walk', TURN_X, 240, TOP - 150)
go('shot', '08_Rising', -90, 6)
go('walk', TURN_X, -60, TOP)
go('expect', 'Sphere_Dawn')
go('shot', '09_FirstHorizon', -90, 2)
go('walk', TURN_X, -1500, TOP)
go('walk', 8600, -2480, TOP)
go('shot', '10_Spyglass', -88, -3)
go('shot', '11_LookingBack', 97, 6)
go('walk', 9200, -2560, TOP)
go('shot', '12_AlongTheRoofs', -38, -2)
go('walk', 9860, BRIDGE, TOP)
go('walk', 10180, BRIDGE, TOP)
go('shot', '13_Canyon', 6, -24)
go('walk', 9900, BRIDGE, TOP)
go('walk', 9930, -2486, TOP)
go('walk', 10240, -2490, TOP)
go('shot', '14_OverTheRoofs', -118, -12)
go('walk', 10240, -2600, TOP - 30)
go('walk', 10240, -3390, TOP - 500)
go('walk', 10220, -3500, TOP - 500)
go('expect', 'Sphere_Garden')
go('shot', '15_FirstHouse', 192, -5)
go('walk', 9480, -3400, TOP - 500)
go('jump', 9386, -3400, 9040, -3400, TOP - 560)
go('walk', 8440, -3430, TOP - 560)
go('walk', 7960, -3420, TOP - 560)
go('shot', '16_TheAttic', 192, -7)
go('fall', 7670, -3420, more=' Fall_Dawn_H2')      # and back to the sphere on the first one
go('walk', 9480, -3400, TOP - 500)
go('jump', 9386, -3400, 9040, -3400, TOP - 560)
go('walk', 8440, -3430, TOP - 560)
go('walk', 7960, -3420, TOP - 560)
go('jump', 7832, -3415, 7480, -3415, TOP - 720)
go('walk', 7260, -3560, TOP - 720)
go('walk', 7120, -3690, TOP - 720)
go('walk', 6950, -3690, TOP + LOFT)
go('shot', '17_Kites', 178, 1)
go('walk', 6200, -3690, TOP + LOFT)
go('walk', 5960, -3690, TOP + LOFT)
go('walk', 5680, -3690, TOP - 718)
go('walk', 5400, -3690, TOP - 760)
go('shot', '18_Garden', 214, -5)
go('walk', 5200, -3920, TOP - 760)
go('shot', '19_CutLine', -104, -7)
go('walk', 4760, -4120, TOP - 760)
go('walk', DUCT, -4300, TOP - 760)
go('walk', DUCT, -4400, TOP - 745)
go('walk', DUCT, -4920, TOP - 745)
go('shot', '20_TheOtherSide', 44, 12)
go('walk', DUCT, -5060, TOP - 780)
go('walk', 4660, -5380, TOP - 780)
go('expect', 'Sphere_Roofs')
go('walk', 5000, -5300, TOP - 780)
go('jump', 5462, -5300, 5830, -5300, TOP - 800)
go('walk', 5960, -5420, TOP - 800)
go('walk', 6000, -5695, TOP - 800)
go('walk', 6340, -5695, TOP - 800)
go('walk', 6560, -5695, TOP - 640)
go('walk', 6980, -5720, TOP - 640)
go('shot', '21_SecondRow', 6, -5)
go('jump', 7166, -5720, 7520, -5720, TOP - 700)
go('walk', 7900, -5725, TOP - 700)
go('gone', 'Dawn_Sheet')
go('walk', 8420, -5740, TOP - 700)
go('jump', 8866, -5740, 9230, -5740, TOP - 820)
go('walk', 9620, -5690, TOP - 820)
go('walk', 10440, -5480, TOP - 820)
go('expect', 'Sphere_Corner')
go('walk', 10840, -5180, TOP - 820)
go('shot', '22_AroundTheCorner', 88, 4)
go('jump', 10880, -4982, 10880, -4630, TOP - 860)
go('walk', 10900, -3700, TOP - 860)
go('walk', 10900, -2860, TOP - 860)
go('shot', '23_BelowTheBridge', 98, 14)
go('jump', 10900, -2652, 10900, -2290, TOP - 880)
go('walk', 10870, -1900, TOP - 880)
go('walk', 10720, -1500, TOP - 880)
go('walk', 10610, -1120, TOP - 880)
go('walk', LEVER_X + 240 * LEVER_OUT[0], LEVER_Y + 240 * LEVER_OUT[1], TOP - 880)
go('shot', '24_TheLever', LEVER_YAW + 180, 12)
go('walk', LEVER_X + 88 * LEVER_OUT[0], LEVER_Y + 88 * LEVER_OUT[1], TOP - 880)
go('use', 'Lever_Plate')
go('walk', 10650, -770, TOP - 880)
go('walk', 10640, -500, TOP - 880)
go('walk', 10620, 150, TOP - 880)
go('walk', 10620, 400, TOP - 880)
go('walk', CAGE_X, CY - 220, TOP - 880)
go('walk', CAGE_X, CY + 10, CAGE_LOW)
go('use', 'Button_Dawn_Cage')
go('wait', 'Dawn_Cage', 1)
go('walk', WAY_X - 60, CY, TOP)
go('walk', 9860, CY, TOP)
go('shot', '25_ItTurns', -132, 34)
go('walk', 9330, 150, TOP)
go('walk', 9250, -1200, TOP)
go('walk', 9600, -1650, TOP)
go('turn', 'Dawn_Crane', 1)
go('shot', '26_ItComesDown', -36, 31)
go('wait', 'Dawn_Hook', 0)
go('wait', 'Dawn_Dust_West', 1)
go('walk', 9860, BRIDGE, TOP)
go('walk', 10180, BRIDGE, TOP)
go('walk', 10600, BRIDGE, TOP)
go('shot', '27_ThePlate', 78, 12)
go('walk', 11600, BRIDGE, TOP)
go('walk', 11600, 0, TOP)
go('shot', '28_WayOn', 0, 2)
go('walk', END - 20, 0, TOP)

p.bench('510_DawnHorizon', TURN_X, -60, TOP + 165, -90, 2)
p.bench('511_DawnEdge', 9200, -2560, TOP + 165, -50, -4)
p.bench('512_DawnBack', 8620, -2560, TOP + 165, 97, 6)
p.bench('513_DawnHall', 6720, -480, B + 165, 42, 18)
p.bench('514_DawnFar', TURN_X, -60, TOP + 165, -62, 12)             # both places where machines work, and the layer in between
p.bench('515_DawnRoofs', 10240, -2490, TOP + 165, -118, -12)
p.bench('516_DawnGarden', 5200, -3920, TOP - 595, -84, -5)
p.bench('517_DawnLight', DUCT, -4920, TOP - 580, 44, 12)
p.bench('518_DawnCorner', 10840, -5180, TOP - 655, 88, 4)
p.bench('519_DawnLever', LEVER_X + 240 * LEVER_OUT[0], LEVER_Y + 240 * LEVER_OUT[1], TOP - 715, LEVER_YAW + 180, 12)
p.bench('528_DawnRopeway', 11820, 1500, TOP + 165, 92, 5)
# --- A stream of air, only to look at ---------------------------------------------------------------------

p.stream('Dawn_Stream', 6, ((11400, -15000, 5000), (15000, -21000, 6800), (20000, -27500, 7000), (27000, -34000, 6000)), power=5.0, color=(0.034, 0.036, 0.038))

RESULT = p.finish()
TINTS = {'Hut': '_Ochre', 'H1': '', 'H2': '_Ochre', 'H3': '_Green', 'H4': '', 'H5': '_Ochre', 'H6': '_Green', 'H7': '', 'H8': '_Ochre', 'K1': '_Green', 'K2': '', 'L1': ''}      # of the walls, every house has its own
KINDS = (('Deck', 'M_Dawn_Felt'), ('Tin', 'M_Dawn_Tin'), ('Cap', 'M_Dawn_Tin'), ('Step', 'M_Dawn_Plate'), ('Pane', 'M_Mist_Pane'), ('Glass', 'M_Mist_Glass'), ('Wood', 'M_Wood'))
builders.paint(p, [('Roof/Plates', 'M_Dawn_Plate', 'SM_Builders_Block'),        # weathered. The plates in the hall stay as pale as new
                   *((f'First/Up_{i}', f'M_Dawn_Well_{i}', mesh) for i in range(len(UP_THERE)) for mesh in ('SM_Block', 'SM_Bar')),
                   *((f'Roofs/{name}/{kind}', material, mesh) for name in [*TINTS, 'Street'] for kind, material in KINDS for mesh in ('SM_Block', 'SM_Bar')),
                   *((f'Roofs/{name}/{kind}', f'M_Dawn_Wall{tint}', mesh) for name, tint in TINTS.items() for kind, mesh in (
                       ('Wall', 'SM_Block'), ('Wall', 'SM_Bar'), ('Body', 'SM_Block'), ('Fronts', 'SM_Dawn_Front_C'), ('Fronts', 'SM_Dawn_Front_D')))])
