"""Stratum 1, the round pillar: seven jumps around it over what is left of a walkway, the station inside, the lever that lights the shaft,
then down through the floor and out again through a dark, narrow passage. Units are cm, coordinates of the shaft, the pillar stands at 0/0.

  -2400  arrival from +Y, first ledge at angle 165        -3060  station, lever on the platform towards the ring (+X)
  -2400 to -3060  seven jumps with growing angle          -4000  bottom of the well, passage once around it, bridge to the crane (-Y)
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
importlib.reload(place_lib)
import strata
importlib.reload(strata)
importlib.reload(rp)
import power_way
importlib.reload(power_way)
import shaft_look as look
importlib.reload(look)
from place_lib import ACT, CLIP, COLD, L

p = place_lib.Place('power')
r = p.rng
LOW, HIGH = -5000, -1000                    # this part of the pillar is thicker than the rest, place_shaft.py leaves it out
IN, K, WALL = 12, 1310 / 1200, 1310
F = -3060                                   # floor of the station
DEEP = -4000                                # bottom of the well
MID = 1486                                  # radius on which one walks outside
W = 10000


def d(angle, reach=1.0):
    return reach * math.cos(math.radians(angle)), reach * math.sin(math.radians(angle))


def sized(rows, k):
    """Pieces made for another radius."""
    return [(n, x * k, y * k, z, yaw, pitch, (s[0] * k, s[1] * k, s[2]), c) for n, x, y, z, yaw, pitch, s, c in rows]


def cable(group, a, b, thick=1.0, mesh='SM_Cable'):
    flat = math.dist(a[:2], b[:2])
    p.add(group, mesh, *a, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.atan2(b[2] - a[2], flat)), scale=(math.dist(a, b) / 1000, thick, thick))


# --- 1. The last part of the pier from the wall ------------------------------------------------------

Z0 = -2400
PIER_END = 428                              # as in build_kit_power.py. The last piece is cut to fit the ledge around the pillar
long = (5200 - PIER_END) / 5
for i in range(5):
    p.add('Pier', 'SM_Walkway', -1500, 5200 - long * i, Z0 - 0.5, yaw=-90, scale=(long / 1000, 1, 1), collide=True)
    if i < 3:
        p.add('Pier', 'SM_Truss', -1500, 5200 - long * i, Z0 - 221, yaw=-90, scale=(long / 1000, 1, 1))
p.add('Pier', 'SM_Power_Pier_End', -1500, PIER_END, Z0 - 0.5, yaw=-90, collide=True)


def to_pillar(group, x, y, z, size=78):
    """A beam from the pillar to what hangs at x, y: without it the rods of a bridge end in the air. `z`: its middle."""
    away = math.hypot(x, y)
    p.turned(group, x * (1 + 1150 / away) / 2, y * (1 + 1150 / away) / 2, z, away - 1150 + size, size * 0.8, size, math.degrees(math.atan2(y, x)), collide=False)


for y in (4300, 2500):                      # it hangs from above
    for x in (-1715, -1285):
        p.turned('Pier/Rods', x, y, 1600, 7, 7, 4180, 0, collide=False)
    p.block('Pier/Rods', -1740, -1260, y - 22, y + 22, Z0 - 196, Z0 - 166, collide=False)
    p.block('Pier/Rods', -1800, -1200, y - 40, y + 40, 1590, 1660, collide=False)
    to_pillar('Pier/Rods', -1500, y, 1698)
for x in (-1640, -1360):                    # and rests on the pillar. Flat enough that one can walk below it later
    p.turned('Pier/Struts', (x - 1130) / 2, 900, Z0 - 132, 760, 34, 34, 125, pitch=14.5, collide=False)

# --- 2. The pillar --------------------------------------------------------------------------------------

into, frame_in = rp.door(IN, 190, x=0, y=0, base=F)
out, frame_out = rp.door(IN, 0, x=0, y=0, base=F)
views = [(-52.5, -37.5, 130, 420), (37.5, 52.5, 130, 384), (102.5, 107.5, 130, 384)]         # two end behind the side of a ledge, otherwise there is a slit over its floor



def above(hole):
    """The wall over a door begins a little higher, inside its frame. Otherwise its lower side lies in one plane with that of the frame."""
    return hole[0], hole[1], hole[2], hole[3] + 8


p.rows('Station/Walls', rp.round_room(IN, 1000, [above(into), above(out), *views], 0, 0, F, roof='dome', seed=11, style='shaft'))
p.rows('Station/Frames', frame_in + frame_out)
EXIT = power_way.EXIT
leave = EXIT - 7.5, EXIT + 7.5              # not rp.door(): its opening would lie 1.25 degrees beside the passage, and one saw a gap between wall and frame
SLITS = (0, 180)                            # narrow windows of the passage
up = F - LOW
# The windows are 3 cm larger outside: the edges of both walls must not lie in one plane
openings = [(a, b, z0 + up, z1 + up) for a, b, z0, z1 in [above(into), above(out), *((a, b, z0 - 3, z1 + 3) for a, b, z0, z1 in views)]] + [(leave[0], leave[1], DEEP - LOW, DEEP - LOW + 298)]
openings += [(a - 1.25, a + 1.25, DEEP - LOW + 60, DEEP - LOW + 225) for a in SLITS]
SUNK = 20                                   # below the way out the wall ends inside the floor and not level with it


def below_exit(row):
    name, x, y, z, yaw, pitch, s, c = row
    if abs(rp.wrapped(math.degrees(math.atan2(y, x)) - EXIT)) > rp.ARC:
        return row
    if z == LOW and name.startswith('SM_Wall_Out_12') and not name.endswith('_Plain'):
        return name, x, y, z, yaw, pitch, (s[0], s[1], s[2] * (DEEP - SUNK - LOW) / (DEEP - LOW)), c
    if z == DEEP:
        return name, x, y, z - SUNK, yaw, pitch, (s[0], s[1], s[2] + SUNK / 100), c
    return row


outside = sized(rp.round_room(IN, HIGH - LOW, openings, z=LOW, side='Out', seed=5, style='shaft'), K)
p.rows('Pillar/Walls', [below_exit(row) for row in outside])
p.rows('Pillar/Frames', sized([rp.on_wall('SM_Portal', IN, EXIT, z=DEEP, side='Out', scale=(1 / K, 1 / K, 1.0), out=2)], K))
# Around an opening the wall is made of plain pieces. The last fluted one beside them ends in half a rib that is open on that side: the other half closes it
ribbed = {(round(row[3]), round((math.degrees(math.atan2(row[2], row[1])) % 360 - 7.5) / rp.ARC) % 24) for row in outside if not row[0].endswith('_Plain')}
for z, i in sorted(ribbed):
    for k, side in ((i - 1, 1), (i + 1, -1)):
        if (z, k % 24) not in ribbed:
            edge = rp.ARC * (i if side > 0 else i + 1)
            p.turned('Pillar/Halves', *d(edge - side * math.degrees(11.5 / 1322), 1319.7), z + 999, 46, 23, 998, edge - side * 0.5, collide=False)
for a, b, *_ in (into, out):
    # The frame outside has the same opening as the one inside, 238 wide. Both are open at the back, so one lining of steel covers the joint, and one sill the edges of the floors
    a = (a + b) / 2
    # Lower at 0 degrees: a ledge runs 3.6 m above that floor, and the top of the frame would come out of it
    squat = 0.91 if abs(rp.wrapped(a)) < 5 else 1.0
    p.rows('Pillar/Frames', sized([rp.on_wall('SM_Portal', IN, a, z=F, side='Out', scale=(1 / K, 1 / K, squat), out=10)], K))
    for r0, r1, u0, u1, low, high in ((1225, 1296, -150, -116.5, -3, 301), (1225, 1296, 116.5, 150, -3, 301), (1228, 1293, -130, 130, 286 - 290 * (1 - squat), 304), (1151, 1366, -122, 122, -3.5, 2)):
        x, y = (v + w for v, w in zip(d(a, (r0 + r1) / 2), d(a + 90, (u0 + u1) / 2)))
        p.turned('Pillar/Frames', x, y, F + high, r1 - r0, u1 - u0, high - low, a, collide=False)
for z in (HIGH, LOW + 60):                      # rims where it gets thicker
    p.ring_of_blocks('Pillar/Rims', 0, 0, z, 1271, 202, 70, 24)
for z in (-1300, -1750, -4350, -4700):
    p.ring_of_blocks('Pillar/Hoops', 0, 0, z, 1350, 30, 44, 36)
p.block('Pillar/Core', -700, 700, -700, 700, F + 1520, HIGH)

# --- 3. Seven jumps ------------------------------------------------------------------------------------------

PARTS = [(165, 45, Z0), (218, 30, Z0), (257.5, 30, -2460), (343, 30, -2700), (381.5, 45, -2660), (437, 45, -2840), (492, 75, F)]     # from angle, degrees, height
for i, (a, long, z) in enumerate(PARTS):
    b = a + long
    gaps = {0: [(a - 1, a + 14)], 6: [(b - 5, b + 1)]}.get(i, [(b - 5, b + 1)] if i % 2 else [(a - 1, a + 5)])
    rows = sized(rp.ring_ledge(IN, z, a, b, gaps, side='Out'), K)
    if i == 3:                                  # one of its pieces lies right above the door to the platform, and its bracket would hang into the view
        rows = [('SM_Power_Ledge_Plain', *row[1:]) if row[0] == 'SM_Ledge_Out_12' and row[2] > 0 else row for row in rows]
    p.rows('Ring/Ledges', rows)
    p.rows(CLIP, sized(rp.ring_ledge_clip(IN, z, a, b, gaps, side='Out'), K))
    for end, way in ((a, -1), (b, 1)):          # iron that sticks out of the broken ends
        if (i, way) in ((0, -1), (6, 1)):
            continue
        for _ in range(5):
            t = r.uniform(1360, 1610)
            long_ = r.uniform(30, 75)
            x, y = d(end + way * math.degrees(long_ / 2 / t), t)
            p.turned('Ring/Iron', x, y, z - r.uniform(12, 30), long_, 2.4, 2.4, end + 90 + r.uniform(-18, 18), r.uniform(-22, 14), collide=False)
# Two windows of the station look at the side of a ledge that lies against the wall everywhere else, so it has none there
for a, b, *_ in views:
    for start, long, z in PARTS:
        if (a - start) % 360 < long and F + 130 < z < F + 420 + rp.THICK:
            n = math.ceil((b - a + 2) / 3)
            for i in range(n):
                mid = a - 1 + (b - a + 2) * (i + 0.5) / n
                p.turned('Ring/Backs', *d(mid, 1301), z - 0.7, 5, 2 * 1304 * math.tan(math.radians((b - a + 2) / n / 2)) + 0.5, rp.THICK - 1, mid, collide=False)
last = PARTS[-1][0] + PARTS[-1][1]
x, y = d(last - 0.6, 1480)
p.turned('Ring/End', x, y, F + 112, 300, 8, 112, last)

# In the third gap the ledge is gone, but a pipe runs there
PX, PY = d(313, 1500)
PIPE, HEAD, HALF = -2640, 43, 650
hx, hy = d(HEAD)
# As thick as one is tall, and a walkway of steel plate rides on it: one aims at that. Its ends lie in cast boxes, where it turns down into the mist
BORE, AXIS = 84, PIPE - 91                      # as in build_kit_power.py
p.add('Ring/Pipe', 'SM_Pipe', PX - hx * HALF, PY - hy * HALF, AXIS, yaw=HEAD, pitch=-90, scale=(BORE / 60, BORE / 60, 2 * HALF / 1000), collide=True)
TREADS, FREE = 7, HALF - 76
for i in range(TREADS):
    t = -FREE + 2 * FREE * (i + 0.5) / TREADS
    p.add('Ring/Pipe', 'SM_Power_Tread', PX + hx * t, PY + hy * t, PIPE, yaw=HEAD, scale=((2 * FREE / TREADS - 2) / 160, 1, 1), collide=True)
for t in (-HALF, HALF):
    x, y = PX + hx * t, PY + hy * t
    p.add('Ring/Pipe', 'SM_Power_Chest', x, y, PIPE + 13, yaw=HEAD if t < 0 else HEAD + 180, collide=True)
    p.add('Ring/Pipe', 'SM_Pipe', x, y, PIPE - 1185, scale=(1.0, 1.0, 1.0), collide=True)
    p.add('Ring/Pipe', 'SM_Pipe', x, y, PIPE - 2185, scale=(1.0, 1.0, 1.0), collide=True)
for t in (-330, 0, 330):                        # it lies on brackets on the wall
    x, y = PX + hx * t, PY + hy * t
    reach = math.hypot(x, y)
    a = math.degrees(math.atan2(y, x))
    low = AXIS - BORE
    p.turned('Ring/Pipe', x, y, low + 9, 46, 96, 22, HEAD, collide=False)
    p.turned('Ring/Pipe', *d(a, (WALL + reach + 60) / 2), low - 12, reach - WALL + 60, 34, 30, a, collide=False)
    p.turned('Ring/Pipe', *d(a, WALL + 100), low - 128, 250, 24, 24, a, pitch=46, collide=False)        # a strut below it
    p.turned('Ring/Pipe', *d(a, WALL + 34), low + 24, 16, 74, 300, a, collide=False)

for a, size, z0, z1 in ((214, 0.34, LOW, HIGH), (216, 0.2, LOW, HIGH), (252.7, 0.4, LOW, HIGH), (300, 0.3, LOW, HIGH), (322, 0.5, LOW, HIGH), (377, 0.34, LOW, HIGH),
                        (379, 0.2, LOW, HIGH), (431.5, 0.45, LOW, HIGH), (487, 0.3, LOW, HIGH)):        # what runs up the pillar
    n = 4
    for i in range(n):
        p.add('Pillar/Pipes', 'SM_Pipe', *d(a, WALL + 36 + 60 * size), z0 + (z1 - z0) * i / n, yaw=a, scale=(size, size, (z1 - z0) / n / 1000), collide=True)

# What this pillar is for: two bars of copper on insulators run up around it above the ledges, dead until the lever. Then every insulator glows a little (GLOWS)
BUS, GLOWS = 112, []                             # distance of the bars from the wall
for i, (a, long, z) in enumerate(PARTS):
    n = max(round(long / 9), 1)
    for k in range(n):
        for up in (430, 468):
            m = a + long * (k + 0.5) / n
            wide = 2 * (WALL + BUS) * math.tan(math.radians(long / n / 2)) + 4
            p.turned('Ring/Bus', *d(m, WALL + BUS), z + up, 2.4, wide, 13, m, collide=False)
    for k in range(0, n + 1, 2):
        m = a + 1.2 + (long - 2.4) * k / n
        p.turned('Ring/Arms', *d(m, WALL + BUS / 2 + 10), z + 314, BUS + 34, 9, 11, m, collide=False)
        p.add('Ring/Insulators', 'SM_Power_Insulator', *d(m, WALL + BUS), z + 313, yaw=m)
        GLOWS.append((*d(m, WALL + BUS), z + 313, m, 1.0))
    if i:                                        # where the next part lies lower, the bars go down
        _, _, above = PARTS[i - 1]
        if above != z:
            for side in (-7, 7):
                p.turned('Ring/Bus', *d(a + side / 25, WALL + BUS - 3), max(above, z) + 470, 2.4, 9, abs(above - z) + 54, a, collide=False)

p.turned('Ring/Plate', *d(187.5, WALL + 14), Z0 + 215, 48, 130, 215, 187.5)
p.sphere('Sphere_Power', *d(187.5, WALL + 37), Z0, 187.5, view=-68)

# --- 4. The station ----------------------------------------------------------------------------------------------

p.add('Station/Floor', 'SM_Power_Floor', 0, 0, F, collide=True)
for k in range(24):
    a = 15 * k
    if min(abs(rp.wrapped(a - v)) for v in (190, 0)) > 12 and min(abs(rp.wrapped(a - v)) for v in (-45, 45, 105)) > 9:
        p.turned('Station/Ribs', *d(a, 1172), F + 990, 36, 30, 990, a)
p.ring_of_blocks('Station/Ring', 0, 0, F + 1012, 1166, 44, 30, 24)
for i, a in enumerate((67.5, 82.5, 127.5, 142.5, 232.5, 247.5, 262.5, 277.5, 292.5)):
    p.add('Station/Boards', 'SM_Power_Board_A' if i % 3 else 'SM_Power_Board_B', *d(a, 1140), F, yaw=a + 180, collide=True)
# Cables run from the boards up into the dome, all to one thick bundle in the middle that goes down into the well
for i, a in enumerate((62, 75, 90, 133, 148, 228, 240, 255, 270, 285, 298)):
    cable('Station/Cables', (*d(a, 1090), F + 860 + 37 * (i % 4)), (*d(a + 6, 95), F + 1290 - 20 * (i % 3)), 0.55 + 0.1 * (i % 3))
n = 3
for i in range(n):                              # wound cables, the pieces fit on top of each other
    p.add('Station/Bundle', 'SM_Power_Bundle', 0, 0, DEEP + (F + 1440 - DEEP) * i / n, scale=(1, 1, (F + 1440 - DEEP) / n / 1000), collide=True)
# And a channel with a grating on the bright side, a lamp down in it
for mesh in ('SM_Mist_Trench', 'SM_Mist_Trench_Pit', 'SM_Mist_Trench_Glow'):
    p.add('Station/Ducts', mesh, *d(4, 818), F + 0.6, yaw=4)
# Covered ducts in the floor lead from the boards and racks to the bundle. Of one the cover is gone
for i, (a, wide) in enumerate(((26, 60), (75, 64), (135, 72), (247.5, 64), (285, 64), (334, 60))):
    if i == 2:
        for u in (-18, -6, 6, 18):
            cable('Station/Cables', (*d(a + u / 18, 1090), F + 2.5), (*d(a + u / 11, 566), F + 2.5), 0.75)
        for u in (-1, 1):
            p.turned('Station/Ducts', *(v + w for v, w in zip(d(a, 830), d(a + 90, 33 * u))), F + 4.5, 520, 7, 6, a, collide=False)
        p.turned('Station/Ducts', *d(a - 8, 790), F + 5, 168, 68, 5, a + 27, collide=False)          # it lies beside it
        continue
    for k in range(3):
        p.turned('Station/Ducts', *d(a, 570 + 173 * (k + 0.5)), F + 3.6 + 0.3 * (k % 2), 170, wide, 5, a, collide=False)
        for u in (-1, 1):
            p.turned('Station/Ducts', *(v + w for v, w in zip(d(a, 570 + 173 * (k + 0.5)), d(a + 90, 16 * u))), F + 5.4, 128, 6, 4, a, collide=False)
# Racks with glass bulbs that turn the current. After the lever an arc burns in each of them: from then on something lives here
ARCS = []
for a in (26, 214, 334):
    x, y = d(a, 1118)
    for mesh in ('SM_Power_Rack', 'SM_Power_Bulbs'):
        p.add('Station/Racks', mesh, x, y, F, yaw=a + 180, collide=mesh == 'SM_Power_Rack')
    for u in (-105, -35, 35, 105):
        bx, by = d(a + 180, 34)
        cx, cy = d(a + 270, u)
        ARCS.append((x + bx + cx, y + by + cy, F + 92, a + 180 + 40 * u, 1.0))
    for t in (-90, 90):
        ex, ey = d(a + 90, t)
        cable('Station/Cables', (x + ex, y + ey, F + 262), (*d(a + t / 20, 1160), F + 860), 0.45)
lid = {}
for i, yaw in enumerate((0, 180)):
    p.mover(f'Lid_Power_{i}', 'SM_Power_Lid', 0, 0, F, (*d(yaw, 500), 0), 62, yaw, 'weight', acceleration=30.0)
    p.turned('Station/Slot', *d(yaw + 90, 545), F - 45, 2100, 46, 22, yaw, collide=False)
n = 24
for i in range(n):                              # railing, open where one can go down
    a, b = 360 / n * i, 360 / n * (i + 1)
    if not 202 < (a + b) / 2 < 248:
        p.rail('Station/Rail', *d(a, 545), *d(b, 545), F)
        p.add('Station/Rim', 'SM_Power_Rim', 0, 0, F, yaw=(a + b) / 2)

# Somebody worked here. The lamp is what they left
tx, ty = d(158, 985)
p.rows('Station/Things', rp.thing('SM_Table_Folding', tx, ty, F, 158 + 180))
p.lamp_to_take('Lamp_Power', tx + 12, ty - 8, F + 74 + 9.2, yaw=-35, spare=False)
p.rows('Station/Things', rp.thing('SM_Stool', *d(149, 905), F, 40))
p.rows('Station/Things', rp.thing('SM_Thermos', tx - 22, ty + 22, F + 74, 60))
p.rows('Station/Things', rp.thing('SM_Coat', *d(176, 1166), F + 170, 356))
p.rows('Station/Things', rp.thing('SM_Toolbox_Open', *d(153.5, 930), F, 100))       # somebody wanted to repair it: tools, spare insulators in a crate, a plan of cables on the floor
p.rows('Station/Things', rp.thing('SM_Crate_Wood', *d(147.4, 1012), F, 62))
# Along the wall beside it: what was brought to repair the boards, and never used up
for a, reach, z, yaw in ((172.0, 1100, 0, 81), (176.0, 1104, 0, 77), (173.9, 1102, 1, 84)):
    h = p.mesh('SM_Crate_Wood').get_bounding_box().max.z
    p.rows('Station/Things', rp.thing('SM_Crate_Wood', *d(a, reach), F + z * h, yaw))
for mesh in ('SM_Mist_Drum', 'SM_Mist_Drum_Cable'):                                 # new cable for the bundle. Its end lies on the floor
    p.add('Station/Things', mesh, *d(166.5, 1030), F, yaw=166.5 + 150, collide=mesh == 'SM_Mist_Drum')
for a, reach, z, yaw in ((171.84, 1100, 0, 30), (173.9, 1102, 1, 0)):               # they stand on the bottom of the crates, one beside the crate that lies on top
    p.add('Station/Things', 'SM_Power_Insulator', *d(a, reach), F + z * p.mesh('SM_Crate_Wood').get_bounding_box().max.z + 1.8, yaw=yaw)
for x, y, yaw, pitch in ((*d(143.5, 1000), -126, 94.1), (*d(144.5, 936), -118, 94.1), (*d(143.0, 1060), 0, 0)):          # they get thinner, so one that lies touches the floor with its first and its last disc
    p.add('Station/Things', 'SM_Power_Insulator', x, y, F + (15.9 if pitch else 0), yaw=yaw, pitch=pitch, collide=True)

# --- 5. The platform towards the ring, with the lever ------------------------------------------------------------------

p.add('Platform', 'SM_Walkway', 1309, 0, F - 0.5, scale=(1.453, 0.7, 1), collide=True)
X0, X1, Y = 2740, 3440, 360
p.block('Platform', X0, X1, -Y, Y, F - 34, F)
for x in (X0 + 40, X1 - 40):
    p.block('Platform', x - 14, x + 14, -Y - 20, Y + 20, F - 78, F - 33, collide=False)
for y in (-Y + 60, Y - 60):
    p.block('Platform', 1290, X1, y - 13, y + 13, F - 110, F - 77, collide=False)
for u in ((X0 + 9, -Y, X0 + 9, -146), (X0 + 9, 146, X0 + 9, Y), (X0, -Y + 9, X1, -Y + 9), (X0, Y - 9, X1, Y - 9), (X1 - 9, -Y, X1 - 9, Y)):
    p.rail('Platform/Rail', *u, F)
for y in (-Y - 4, Y + 4):
    cable('Platform/Stays', (X1 - 40, y, F - 50), (1300, y * 0.9, F + 1450), 0.8)
    cable('Platform/Stays', (X0 + 40, y, F - 50), (1300, y * 0.88, F + 1000), 0.6)
# Whoever pulls the lever looks past it at the ring. So it stands on a thin post in this direction, and everything else on the other side
RING_YAW = math.degrees(math.atan2(strata.RING[1] - 80, strata.RING[0] - 3260))
LX, LY = X1 - 78, 112
hx, hy = d(RING_YAW)
p.add('Platform/Post', 'SM_Post_Pipes', LX, LY, F, yaw=RING_YAW + 180, collide=True)
# Its conduit runs along the edge and the railing to the insulators where the power comes in: one sees what the lever is for
EDGE_X, FEED_Y, KNEE = X1 - 27, -Y + 25, F + 62
fx, fy = LX + hx * 21, LY + hy * 21
p.add('Platform/Feed', 'SM_Conduit', fx, fy, F + 4, scale=((EDGE_X - fx + 3) / 100, 1.3, 1.3))
p.add('Platform/Feed', 'SM_Conduit', EDGE_X, fy, F + 2, pitch=90, scale=(0.62, 1.3, 1.3))
p.add('Platform/Feed', 'SM_Conduit', EDGE_X, FEED_Y - 3, KNEE, yaw=90, scale=((fy - FEED_Y + 6) / 100, 1.3, 1.3))
p.add('Platform/Feed', 'SM_Conduit', X1 - 176, FEED_Y, KNEE, scale=((EDGE_X - X1 + 179) / 100, 1.3, 1.3))
p.add('Platform/Feed', 'SM_Conduit', X1 - 176, FEED_Y, F - 6, pitch=90, scale=(0.71, 1.3, 1.3))
p.block('Platform/Feed', X1 - 192, X1 - 160, FEED_Y - 11, FEED_Y + 11, KNEE - 20, KNEE + 22, collide=False)
for y in range(int(FEED_Y) + 70, int(LY), 120):
    p.block('Platform/Feed', EDGE_X - 4, X1 - 8, y - 4, y + 4, KNEE - 6, KNEE + 6, collide=False)
p.block('Platform/Feed', X1 - 260, X1 - 90, -Y - 116, -Y + 2, F - 33, F - 8, collide=False)
FEED_A, FEED_X = -19.2, 1340                     # there it arrives on a bracket and goes up along the wall to the bars, in a pipe that stands beside the ledge
p.block('Platform/Feed', 1225, FEED_X + 52, -Y - 122, -Y - 18, F - 33, F - 8, collide=False)
p.turned('Platform/Feed', *d(FEED_A, WALL + 42), F + 92, 70, 84, 74, FEED_A, collide=False)             # the box where the cables go in
for u in (-22, 22):
    fx_, fy_ = FEED_X + 26, -Y - 70 + u
    cable('Platform/Feed', (fx_, fy_, F + 84), (*d(FEED_A + u / 60, WALL + 62), F + 66), 0.6)
p.add('Platform/Feed', 'SM_Pipe', *d(FEED_A, WALL + 44), F + 86, yaw=FEED_A + 180, scale=(0.2, 0.2, 0.7))
p.turned('Platform/Feed', *d(FEED_A, WALL + 58), F + 852, 96, 40, 82, FEED_A, collide=False)
for up in (430, 468):                           # and out of it to the first bar
    p.turned('Ring/Bus', *d(FEED_A + 1.6, WALL + BUS), PARTS[3][2] + up, 2.4, 56, 13, FEED_A + 1.6, collide=False)
for x in (X1 - 220, X1 - 130):
    p.add('Platform/Insulators', 'SM_Power_Insulator', x, -Y - 70, F - 9)
    GLOWS.append((x, -Y - 70, F - 9, 0, 1.0))
    # Level to the pillar, or it would hang across the jump off the pipe
    end = FEED_X + 26, -Y - 70 + (x - X1 + 175) * 0.5
    p.add('Platform/Insulators', 'SM_Power_Insulator', *end, F - 9)
    GLOWS.append((*end, F - 9, 0, 1.0))
    cable('Platform/Feed', (x, -Y - 70, F + 84), (*end, F + 84), 0.7)
    cable('Platform/Feed', (x, -Y - 70, F + 84), (W, -4200 - (x - X1) * 4, F + 1500), 0.8)          # over to the wall of the ring
p.rows('Platform/Things', rp.thing('SM_Bucket_Dented', X0 + 70, 290, F, 120))

ACTS = []                                       # what the lever does, with the seconds after which it happens
AFTER = []                                      # and what happens after the ring went dark again, counted from its last lamp


def big_row(label, lamps, start, interval, power_sound='None', wide=1.0, glow=1.0, acts=ACTS, **more):
    """Lamps of 11 m, seen from 100 to 200 m. lamps: (x, y, z, yaw, roll), the wall is OUT behind them. A second row with the same rhythm lays their light on the wall."""
    both = {k: more[k] for k in ('hold_for', 'dark_look_angle', 'dark_patience') if k in more}
    x0, y0, z0 = X1, 0, F                       # the sound at the beginning comes from here, and it has to be heard at the lever
    for name, mesh, out, rest in ((label, 'SM_Shaft_Lamp', 0, more), (f'{label}_Glow', 'SM_Shaft_Glow', -120, {})):
        a = p.spawn(unreal.StratumLightRow, name, f'{p.tag}/Light', x0, y0, z0)
        placed = []
        for x, y, z, yaw, roll in lamps:
            gx, gy = d(yaw, out)
            placed.append(unreal.Transform(location=[x + gx - x0, y + gy - y0, z - z0], rotation=unreal.Rotator(roll=roll, pitch=0, yaw=yaw), scale=[1, wide, glow if out else 1]))
        p.put(a, lamp_mesh=p.mesh(mesh), lamps=placed, interval=interval, thud=not out, power_sound=power_sound if not out else 'None', **{**both, **rest})
        acts.append((L(name), ACT.POWER_ON, start))
    for x, y, z, yaw, roll in lamps:
        p.add('Rows/Cases', 'SM_Shaft_Lamp_Case', x, y, z, yaw=yaw, roll=roll, scale=(1, wide, 1))


# The big moment. One column of lamps climbs the wall in front of the player from the depth to the ring, faster and faster, then a wreath of light runs around the ring.
# It holds for a breath and goes out again, because the line up there is dead: the ring stays black until Lever_Ring. It waits for the player to look there, or nobody would see why.
# Everything else, the three rows on the other walls first, only comes after that: lamps that light up somewhere else draw the eyes away from it.
# The lids in the station wait for the player to come back inside, see Hall_Power_Open. Nobody would find a hole that opened behind their back
OUT = 255                                       # their distance from the wall, in front of its pipes
RING_Y, RING_Z = strata.RING[1:]
CLIMB = [(W - OUT, RING_Y, z, 180, 0) for z in range(-6850, 7400, 950)]
big_row('Row_Power_Ring', CLIMB, 0.6, 0.38, 'Power_Up', max_lights=5, light_intensity=420.0, light_radius=2600.0)
for u in (-300, 300):
    p.block('Rows/Rails', W - 150, W - 110, RING_Y + u - 20, RING_Y + u + 20, -7300, 7500, collide=False)
p.thread('Power', 'Row_Thread_Power', interval=1.0)         # up there the line is dead, that is why the lamps stop below the ring. Lever_Ring makes it live
WREATH = []
for k in range(12):                             # on the front of its lip, clockwise from its foot
    a = 270 - 360 / 12 * (k + 0.5)
    c, s = d(a, 2440)
    WREATH.append((W - 1285, RING_Y + c, RING_Z + s, 180, math.degrees(math.atan2(-c, s))))
big_row('Row_Power_Crown', WREATH, 0.6 + 0.38 * len(CLIMB) + 0.5, 0.14, 'Structure_Groan_2', wide=0.72, glow=0.32, max_lights=3, light_intensity=420.0, light_radius=2600.0, hold_for=2.4,
        dark_look_angle=35.0, dark_patience=10.0)
# u and z of the lamps along the walls: groups at different heights, gaps where one is broken
LINES = (('Row_Power_A', 'x', -W, 0.4, ((7300, -1500), (5700, -1500), (4100, -1500), (900, -2150), (-700, -2150), (-3900, -900), (-5500, -900), (-7100, -900))),
         ('Row_Power_B', 'x', W, 1.1, ((7200, 1250), (5600, 1250), (4000, 1900), (2400, 1900), (-800, 1900), (-2400, 2700), (-4000, 2700), (-7200, 3300))),
         ('Row_Power_C', 'y', -W, 1.8, ((6900, 3500), (5300, 3500), (2100, 4400), (500, 4400), (-1100, 4400), (-4300, 3800), (-5900, 3800))))
for label, axis, wall, start, spots in LINES:
    inside = 1 if wall < 0 else -1
    yaw = (90 if inside > 0 else -90) if axis == 'x' else (0 if inside > 0 else 180)
    at = wall + inside * OUT
    big_row(label, [((u, at) if axis == 'x' else (at, u)) + (z, yaw, 0) for u, z in spots], start, 0.2, acts=AFTER)
    near, far = sorted((wall + inside * 60, wall + inside * 100))
    for i, ((u, z), (v, h)) in enumerate(zip(spots, spots[1:])):         # the rail that feeds them, up or down where they change their height
        a, b = sorted((u, v))
        p.block('Rows/Rails', *((a - 20, b + 20, near, far) if axis == 'x' else (near, far, a - 20, b + 20)), z - 62, z - 26, collide=False)
        if h != z:
            p.block('Rows/Rails', *((v - 24, v + 24, near - 2, far + 2) if axis == 'x' else (near - 2, far + 2, v - 24, v + 24)), min(z, h) - 64, max(z, h) - 24, collide=False)
p.light_row('Row_Station', [(*d(a, 1150), F + 760, a + 180) for a in range(15, 360, 30) if min(abs(rp.wrapped(a - v)) for v in (45, 105, -45)) > 1],
            length=170, high=0.9, thud=False, interval=0.12, light_intensity=16, light_radius=1500.0, max_lights=2)


def alive(label, mesh, spots, start, interval, sound='None', acts=None, **more):
    """Something that is only there while the pillar has power: arcs in the bulbs, light around the insulators, steam. spots: (x, y, z, yaw, scale)
    `start` counts from the ring going dark, with acts=ACTS from the lever."""
    x0, y0, z0 = spots[0][:3]
    a = p.spawn(unreal.StratumLightRow, label, f'{p.tag}/Light', x0, y0, z0)
    p.put(a, lamp_mesh=p.mesh(mesh), lamps=[unreal.Transform(location=[x - x0, y - y0, z - z0], rotation=unreal.Rotator(roll=0, pitch=0, yaw=yaw), scale=[k, k, k]) for x, y, z, yaw, k in spots],
          interval=interval, thud=False, power_sound=sound, **more)
    (ALIVE if acts is None else acts).append((L(label), ACT.POWER_ON, start))
    return a


# The current comes in at the platform, runs around the pillar and into the station. A few of the insulators on the ring leak and steam
ALIVE = []
alive('Row_Power_Glow', 'SM_Power_Glow', GLOWS[::-1], 0.8, 0.09)
alive('Row_Power_Arcs', 'SM_Power_Arc', ARCS, 3.1, 0.16, 'Power_Up', max_lights=3, light_intensity=7.0, light_radius=620.0, light_color=unreal.Color(r=150, g=160, b=255, a=255))
# Small lamps on the rim of the well. They shine flat over the floor, so one sees where it ends, and the floor its joints and its wear
alive('Row_Power_Rim', 'SM_LightStrip_Warm', [(*d(v, 529), F + 9.5, v, 0.16) for v in (7.5, 52.5, 97.5, 142.5, 187.5, 262.5, 307.5)], 3.4, 0.12, max_lights=2, light_intensity=5.0, light_radius=430.0)
alive('Row_Power_Steam', 'SM_Steam', [(*d(a, WALL + 62), z, a, k) for a, z, k in ((172, Z0 + 6, 0.8), (228, Z0 + 4, 0.7), (394, -2660 + 4, 0.9), (452, -2840 + 4, 0.8), (541, F + 4, 0.9))]
      + [(*d(a, 1080), F + 6, a, 0.55) for a in (75, 285)], 2.0, 0.5, acts=ACTS)              # the first answer to the lever

# --- 6. The well: four drops of 2.4 m --------------------------------------------------------------------------------------

k6 = 512 / 600
DOOR_A = 270                                    # where the passage begins
HOLE = (195, 225)                               # from and to this angle the wall is broken, and one sees what the pillar was built around
door6, _ = rp.door(6, DOOR_A)
fine = rp.ARC / rp.PLAIN[6]
for i in range(round(360 / fine)):
    a = (i + 0.5) * fine
    low = DEEP + (262 if abs(rp.wrapped(a - DOOR_A)) < (door6[1] - door6[0]) / 2 else 0)
    if HOLE[0] < a < HOLE[1]:                   # here the wall broke out: SM_Power_Break, 330 high
        low = DEEP + 330
    p.rows('Well/Wall', sized([rp.on_wall('SM_Wall_In_6_Plain', 6, a, z=low, scale=(1, 1, (F - 64 - low) / 100))], k6))
for i in range(12):
    a = 30 * i + 15
    if abs(rp.wrapped(a - DOOR_A)) > 20:
        p.turned('Well/Ribs', *d(a, 503), F - 66, 18, 22, F - 66 - DEEP, a, collide=False)
p.block('Well/Bottom', -511, 511, -508, 511, DEEP - 60, DEEP)                    # the floor of the passage begins at -508
# Behind the hole: the shaft is much older than this pillar. Two posts and a wheel of a machine stand black in front of a small lamp on the last wall
mid = sum(HOLE) / 2
ox, oy = d(mid)


def behind(group, reach, side, top, long, wide, thick, turn=0.0, collide=False):
    p.turned(group, *(v + w for v, w in zip(d(mid, reach), d(mid + 90, side))), top, long, wide, thick, mid + turn, collide=collide)


NICHE = 724                                     # its last wall. The passage begins right behind it
behind('Well/Old', 620, 0, DEEP - 0.5, 250, 420, 40, collide=True)
behind('Well/Old', NICHE + 12, 0, DEEP + 330, 24, 420, 370, collide=True)
behind('Well/Old', 643, 0, DEEP + 330, 210, 420, 30)           # behind the wall, or its edge hangs over the hole like a lit beam
for u in (-1, 1):
    behind('Well/Old', 632, 178 * u, DEEP + 310, 200, 30, 350, collide=True)
    behind('Well/Old', 596 + 34 * (u > 0), 74 * u - 12, DEEP + 304, 26, 26, 304)
for u, wide in ((-128, 30), (-52, 44), (30, 36), (118, 40)):                    # ribs of that wall, and pipes in front of it
    behind('Well/Old', NICHE - 6, u, DEEP + 300, 16, wide, 300)
behind('Well/Old', 640, 0, DEEP + 262, 20, 330, 26)
for u, k in ((92, 0.13), (108, 0.09), (-96, 0.16)):
    p.add('Well/Old', 'SM_Pipe', *(v + w for v, w in zip(d(mid, NICHE - 26), d(mid + 90, u))), DEEP, yaw=mid, scale=(k, k, 0.3))
wx, wy = (v + w for v, w in zip(d(mid, 668), d(mid + 90, -20)))
p.add('Well/Old', 'SM_Hoist_Wheel', wx, wy, DEEP + 150, yaw=mid, pitch=90, scale=(0.24, 0.24, 0.2))
for mesh in ('SM_Power_Break', 'SM_Power_Break_Core', 'SM_Power_Break_Iron'):
    p.add('Well/Break', mesh, 0, 0, DEEP, yaw=mid, collide=mesh == 'SM_Power_Break')
for kind, a, reach, yaw in (('C', 206, 430, 15), ('A', 216.5, 418, 130), ('B', 212, 372, 250), ('B', 199.5, 408, 80), ('A', 221, 455, 300)):          # what fell out of it
    p.add('Well/Break', f'SM_Power_Chunk_{kind}', *d(a, reach), DEEP - 1.5, yaw=yaw, collide=True)
for mesh, a, reach, yaw, k in (('SM_Rubble', 201, 468, 20, 0.62), ('SM_Rubble', 219, 560, 140, 0.8), ('SM_Rebar', 207.5, 486, 110, 0.8), ('SM_Rebar', 222, 492, 60, 0.6)):
    p.add('Well/Rubble', mesh, *d(a, reach), DEEP, yaw=yaw, scale=(k, k, k))

LEDGES = ((180, F - 240), (270, F - 470), (0, F - 700))
for a, z in LEDGES:
    p.add('Well/Ledges', 'SM_Slab_Corner_Round', 0, 0, z, yaw=a, scale=(1.7, 1.7, 1), collide=True)
    for u in (22, 68):
        p.turned('Well/Beams', *d(a + u, 300), z - 41, 400, 20, 24, a + u, collide=False)
# Out of the bundle a few cables hang over to the door and lead through the whole passage, as thick as an arm (STRANDS below). Two go into the hole, whoever broke the wall wanted them
for i, (a, z, k) in enumerate(((mid - 3, 236, 0.8), (mid + 4, 222, 1.0))):
    points = [(*d(mid + 6 - 14 * i, 52), DEEP + 455 + 40 * i), (*d(mid + 3 - 8 * i, 200), DEEP + 318 + 26 * i), (*d(a, 380), DEEP + 258), (*d(a, 640), DEEP + z)]
    for u, v in zip(points, points[1:]):
        cable('Well/Cables', u, v, k)
p.turned('Well/Plate', *d(140, 500), DEEP + 215, 40, 130, 215, 140)
p.sphere('Sphere_Dark', *d(140, 480), DEEP, 320, view=-90, stand=140)
cx, cy = d(168, 432)
p.rows('Well/Things', rp.thing('SM_Crate_Wood', cx, cy, DEEP + 38, 20, 180))
b = p.mesh('SM_Crate_Wood')
p.lamp_to_take('Lamp_Dark', cx, cy, DEEP + (b.get_bounding_box().max.z if b else 45) + 9.2, yaw=60, spare=True)

# --- 7. The passage around the well, only for the own lamp --------------------------------------------------------------------

way = [(x, y, DEEP) for x, y in power_way.corners()]
p.rows('Passage/Walls', rp.curve(way, 'corridor', ribs=230))
for i, side in ((3, 1), (9, -1)):                # slits to the outside in the two parts that run along Y
    (x, y0, _), (_, y1, _) = way[i], way[i + 1]
    m = (y0 + y1) / 2 * (1 if side > 0 else 0)
    p.cut_block('Passage/Walls', (x + side * 140, m, DEEP + 130), 22, 110, DEEP + 90, DEEP + 200, along='y')
    a, b = sorted((x + side * 158, side * 1312))
    for y, z0, z1, wide in ((m - 23, DEEP + 60, DEEP + 230, 24), (m + 23, DEEP + 60, DEEP + 230, 24)):
        p.block('Passage/Slits', a, b, y - wide / 2, y + wide / 2, z0, z1, collide=False)
    p.block('Passage/Slits', a, b, m - 35, m + 35, DEEP + 200, DEEP + 230, collide=False)
    p.block('Passage/Slits', a, b, m - 35, m + 35, DEEP + 60, DEEP + 90, collide=False)
line = rp.curve_points(way, 'corridor', step=120)
# Pipes that cross below the ceiling, only in the straight parts and between two ribs: there the walls are flat and nothing else runs along them. They hang from the ceiling, and a plate
# with bolts lies around each of them where it goes into the wall
straight = [leg for leg in power_way.LEGS if not leg[3] and leg[2] > 250]
WIDE = rp.CORRIDOR[''][0]
DRIPS = []
for i, part, k in ((0, 0.24, 0.14), (1, 0.76, 0.15), (2, 0.5, 0.11), (3, 0.22, 0.15), (5, 0.76, 0.12), (6, 0.74, 0.14), (7, 0.27, 0.15)):
    (x0, y0), h, long, _ = straight[i]
    z = DEEP + 260 - 108 * k                    # its holders reach the ceiling
    x, y = x0 + d(h, long * part)[0], y0 + d(h, long * part)[1]
    DRIPS.append((x, y))
    p.add('Passage/Pipes', 'SM_Pipe', *(v - w for v, w in zip((x, y), d(h + 90, WIDE / 2 + 0.5))), z, yaw=h + 90, pitch=-90, scale=(k, k, (WIDE + 1) / 1000))
    for side in (-1, 1):
        wx_, wy_ = (v + w for v, w in zip((x, y), d(h + 90, side * (WIDE / 2 - 1))))
        p.turned('Passage/Pipes', wx_, wy_, min(z + 85 * k + 6, DEEP + 259), 170 * k + 12, 3, min(z + 85 * k + 6, DEEP + 259) - (z - 85 * k - 6), h, collide=False)
for i in (9, 21):                               # rubble at the side
    if i < len(line):
        x, y, _ = line[i]
        a = math.degrees(math.atan2(y, x))
        p.rows('Passage/Things', rp.thing('SM_Stones', *d(a, math.hypot(x, y) - 85), DEEP, r.uniform(0, 360)))
        p.add('Passage/Things', 'SM_Rebar', *d(a + 1.2, math.hypot(x, y) - 78), DEEP, yaw=a + 80, scale=(0.7, 0.7, 0.7))

for x, y, yaw in ((1000, -128, 180), (-1017, 232, 0)):                              # ways into what lies behind the wall, shut
    p.add('Passage/Hatches', 'SM_Power_Hatch', x, y, DEEP, yaw=yaw, collide=True)
    p.add('Passage/Hatches', 'SM_Power_Hatch_Frame', x, y, DEEP, yaw=yaw, collide=True)
for i, (n, off, long, wide, yaw) in enumerate(((1, 14, 96, 40, 97), (3, -18, 70, 34, 150), (5, -12, 84, 36, 88))):          # it drips from the pipes. Half of their sizes
    x, y = DRIPS[n][0] + off, DRIPS[n][1] + off / 2
    p.single(f'Power_Puddle_{i + 1}', 'SM_Mist_Puddle', x, y, DEEP + 1.4 + 0.07 * i, yaw, scale=((long + 34) / 100, (wide + 26) / 100, 1), data=(long + 34, wide + 26, 0.37 * i + 0.6, 0.0), folder='Passage/Water')

# The strands from the bundle: through the opening below its upper edge, down the wall and along the inner side, on clamps, into the wall in front of the exit (power_way.py).
# Small lamps on the clamps come on with the lever, so one sees where the current goes
for i in range(len(power_way.STRANDS)):
    p.add('Passage/Cables', f'SM_Power_Strand_{i}', 0, 0, DEEP)
PILOTS = []
for x, y, h in power_way.brackets():
    p.add('Passage/Brackets', 'SM_Power_Clamp', x, y, DEEP, yaw=h - 90)
    qx, qy = d(h - 90, 6)
    PILOTS.append((x + qx, y + qy, DEEP + 85, h - 90, 0.05))
y = -532                                        # a hanger in the opening, and a plate where they leave
p.block('Passage/Brackets', 40, 90, y - 3, y + 3, DEEP + power_way.UNDER - 9, DEEP + power_way.UNDER - 5.6, collide=False)
for x in (42, 88):
    p.block('Passage/Brackets', x - 2, x + 2, y - 3, y + 3, DEEP + power_way.UNDER - 9, DEEP + 262, collide=False)
x, y, h = power_way.at(power_way.LONG - power_way.INTO + 27, 117)
p.turned('Passage/Brackets', x, y, DEEP + 88, 42, 9, 58, h, collide=False)

alive('Row_Power_Pilots', 'SM_LightStrip_Warm', PILOTS[1::3], 3.6, 0.05)         # without real lights, the passage stays the place for the own lamp

p.lever('Lever_Power', LX, LY, F + 125, RING_YAW + 180, ACTS)
AFTER += ALIVE + [(L('Row_Station'), ACT.POWER_ON, 2.8)]
# The floor in the middle only opens once the player is back in the station and looks that way, at the latest after 3 s inside. From the door one sees it right ahead
p.trigger('Hall_Power_Open', -1060, 1060, -1060, 1060, F - 60, F + 400, [(L(f'Lid_Power_{i}'), ACT.MOVE_TO_END, 0.3) for i in (0, 1)], after=['Lever_Power'],
          look_at='Lid_Power_0', look_angle=35.0, look_patience=3.0)
p.link('Row_Power_Crown', dark_effects=place_lib.effects(AFTER))

MARKS = []                                      # where it is, and where one stands 2.5 m in front of it
straight = [(q[1], q[2], q[3]) for q in rp.layout(way, 'corridor', None)[0] if q[0] == 'go']
for i, side, sign in ((2, 1, 'Dots'), (4, 1, 'Rays'), (6, -1, 'Bands'), (8, 1, 'Dots'), (10, -1, 'Arrow')):       # old paint that only answers the own lamp. Nobody needs it here
    if i < len(straight):
        a, b, h = straight[i]
        n = max(round(math.dist(a, b) / 230), 1)
        at = (n // 2 + 0.5) / n                         # between two ribs
        off = side * rp.CORRIDOR[''][0] / 2
        x, y = (a[k] + (b[k] - a[k]) * at + d(h + 90, off - side * 3)[k] for k in (0, 1))
        MARKS.append((x, y, *(a[k] + (b[k] - a[k]) * at - d(h, 210)[k] for k in (0, 1))))
        p.add('Passage/Marks', f'SM_Mark_{sign}', x, y, DEEP + 142, yaw=h - 90 * side, scale=(0.8, 0.8, 0.8), collide=False)

# --- 8. Out to the crane ----------------------------------------------------------------------------------------------------------

sx, sy = d(EXIT, math.hypot(*way[-1][:2]))
long = (-1000 - sx) / d(-120)[0]
bridge = rp.way((sx, sy, DEEP), -120, (long, 30), 3000 + sy + d(-120, long)[1])
p.rows('Bridge', rp.curve(bridge, 'floor_wide'))
p.rows(CLIP, rp.curve_clip(bridge, 'floor_wide'))
for y in (-2300, -2850):
    p.block('Bridge/Beams', -1230, -770, y - 20, y + 20, DEEP - 90, DEEP - 38, collide=False)
    for x in (-1225, -775):
        p.turned('Bridge/Rods', x, y, DEEP + 2600, 6, 6, 2690, 0, collide=False)
    p.block('Bridge/Rods', -1260, -740, y - 18, y + 18, DEEP + 2580, DEEP + 2620, collide=False)
    to_pillar('Bridge/Rods', -1000, y, DEEP + 2640, 44)
# Two struts from the foot of the pillar to a beam below the bridge
p.block('Bridge/Beams', -1230, -770, -1990, -1950, DEEP - 90, DEEP - 38, collide=False)
for x, a in ((-1130, 235.5), (-870, 250.5)):
    low, high = (*d(a, WALL + 6), DEEP - 560), (x, -1970, DEEP - 88)
    flat, dx, dy = math.dist(low[:2], high[:2]), high[0] - low[0], high[1] - low[1]
    yaw, tilt = math.degrees(math.atan2(dy, dx)), math.atan2(high[2] - low[2], flat)
    up_ = unreal.Rotator(pitch=math.degrees(tilt), yaw=yaw).get_up_vector() * 15
    p.turned('Bridge/Struts', (low[0] + high[0]) / 2 + up_.x, (low[1] + high[1]) / 2 + up_.y, (low[2] + high[2]) / 2 + up_.z, math.dist(low, high), 30, 30, yaw, pitch=math.degrees(tilt), collide=False)
    p.turned('Bridge/Struts', *d(a, WALL + 20), DEEP - 500, 60, 84, 120, a, collide=False)
    p.block('Bridge/Struts', x - 26, x + 26, -1996, -1944, DEEP - 112, DEEP - 88, collide=False)

# --- Light -------------------------------------------------------------------------------------------------------------------------

# White: where the bridge arrives. From the first ledge of the shaft and from the bridge this is all one sees of the way here
p.wall_lamp('Ring_1', *d(176, WALL + 40), Z0 + 330, 176, 11.4, 1650, 170, color=COLD)
# The others come on when the player is near, see on_trail(). 11 m: before every jump the lamp behind the gap already burns
AIR = (174, 110)                                # must not touch the wall: where a ball of mist is cut off, one sees its edge as a circle
for label, a, z, i in (('Ring_2', 236, Z0 + 320, 18), ('Ring_3', 283, -2460 + 320, 18), ('Ring_4', 362, -2700 + 320, 20), ('Ring_5', 407, -2660 + 320, 18),
                       ('Ring_6', 462, -2840 + 320, 18), ('Ring_7', 520, F + 330, 20)):
    p.wall_lamp(label, *d(a, WALL + 40), z, a, i * 1.15, 1650, 170, trail=True, reach=1100, air=AIR)         # not farther: they have no shadows, so they also shine through the wall onto the floor of the station
for i, y in enumerate((4700, 2350)):           # along the walkway, where it was dark between the wall and the pillar
    p.post_lamp(f'Pier_{i + 2}', -1500 + 186, y, Z0, 0, 18, 2100, 260, trail=True, reach=1000, air=(240, 0))
p.trail_zones['Inside'] = ['Here_power_0', 'Here_power_1', 'Here_power_2']
p.wall_lamp('Station_Door', *d(203, 1150), F + 330, 23, 3.6, 1300, 120, color=COLD)             # the one on the table has the shadows here
p.wall_lamp('Station_Goal', *d(0, 1150), F + 455, 180, 5.9, 1500, 150, color=COLD)          # above the way out to the platform. The first thing to see from the entrance
rows_, at = rp.bracket_lamp(*d(158, 1170), F + 232, 158 + 180, 150)          # over the table, so that it stands in a pool of light
p.rows('Station/Lamp', rows_)
p.light_area(p.lamp('Power_Table', *at, 13, 900, shadows=True, strip=0), ['Here_power_0', 'Here_power_1', 'Here_power_2'])        # not from the first view of the shaft
p.wall_lamp('Platform', *d(22, WALL + 40), F + 280, 22, 16, 1400, 150, trail=True, reach=900, air=AIR)
p.wall_lamp('Well', *d(202, 480), F - 150, 22, 6, 900, 80, high=0.7, trail='Inside')
p.lamp('Power_Well_Old', *(v + w for v, w in zip(d(mid, NICHE - 62), d(mid + 90, -70))), DEEP + 46, 16, 560, strip=0)     # low behind the posts, short: it shines through the hole onto the floor of the well
p.add('Well/Lamps', 'SM_LightStrip_Warm', *(v + w for v, w in zip(d(mid, NICHE - 20), d(mid + 90, -70))), DEEP + 40, yaw=mid + 180, scale=(0.42, 0.3, 0.6))
p.wall_lamp('Well_Bottom', *d(118, 480), DEEP + 260, 300, 3, 650, 60, color=COLD, high=0.6)
p.wall_lamp('Exit', *d(EXIT + 22, WALL + 40), DEEP + 330, EXIT + 15, 20, 1200, 160, trail=True, reach=950, air=AIR)
p.post_lamp('Bridge', -1000 + 200, -2500, DEEP, 0, 14, 1700, 250, trail=True, reach=1350, air=(320, 0))     # already seen from the door: that is where the way goes on

# --- Sound, zones ---------------------------------------------------------------------------------------------------------------------

p.sound('Power_Wind', 'Wind_Open_Loop', 0, 1700, Z0, 0.5, 5000, 0.95)
p.sound('Power_Station', 'Hum_Loop', 0, 0, F + 700, 0.3, 1500, 0.7)
p.sound('Power_Boards', 'Hum_Loop', *d(262, 1080), F + 200, 0.25, 900, 1.2)
p.sound('Power_Well', 'Cavern_Loop', 0, 0, DEEP + 150, 0.4, 1200, 0.8)
p.sound('Power_Slit_0', 'Wind_Loop', 1050, way[3][1] / 2 + way[4][1] / 2, DEEP + 140, 0.5, 700, 1.1)
p.sound('Power_Slit_1', 'Wind_Loop', -1080, 0, DEEP + 140, 0.5, 700, 0.95)
p.here(-2300, 2300, -2300, 5400, -6500, -900, 'power ring')
p.here(2300, 4200, -1200, 1200, -6500, -1500, 'power platform')
p.here(-1700, 200, -3300, -2300, -6500, -2500, 'power bridge')
p.mood('Station', -1190, 1190, -1190, 1190, F - 60, F + 1500, 'inside', priority=1, blend=2.0)
p.mood('Dark', -1190, 1190, -1230, 1190, DEEP - 60, F - 62, 'layer', priority=2, blend=2.5)
bx, by = d(386, MID)
p.fall_zone('Fall_Power_Second', -1100, 2200, 500, 2300, -6400, -3300, (bx, by, -2660), 386 + 90)
p.fall_zone('Fall_Power_Platform', 1720, 4200, -1200, 1200, -6400, -3300, (900, 0, F), 0)

# --- Route ------------------------------------------------------------------------------------------------------------------------------

p.go('walk', -1500, 4200, Z0)
p.go('shot', '01_Pillar', -70, 4)
p.go('walk', -1500, 700, Z0)
p.go('walk', *d(174, MID), Z0)
p.go('walk', *d(180, MID), Z0)
p.go('expect', 'Sphere_Power')
p.go('shot', '02_Ring', -72, 0)


def along_ledge(first, last, z):
    for x, y, _ in rp.arc_points(MID, first, last, step=260):
        p.go('walk', x, y, z)


def jump(a, b, z):
    p.go('jump', *d(a - 1.6, MID), *d(b + 3.4, MID), z)


along_ledge(180, 205, Z0)
jump(210, 218, Z0)
along_ledge(225, 243, Z0)
jump(248, 257.5, -2460)
along_ledge(264, 283, -2460)
p.go('shot', '03_Pipe', 20, -22)
hx, hy = d(HEAD)
p.go('jump', *d(286, MID), PX - hx * 217, PY - hy * 217, PIPE)          # down to it a jump carries 490 cm
p.go('walk', PX + hx * 500, PY + hy * 500, PIPE)
p.go('jump', PX + hx * 680, PY + hy * 680, *d(350, MID), -2700)
along_ledge(352, 368, -2700)
p.go('shot', '04_RingWall', 30, 45)
jump(373, 381.5, -2660)
along_ledge(388, 420, -2660)
jump(426.5, 437, -2840)
p.go('shot', '05_FarSide', 165, -5)
along_ledge(444, 476, -2840)
jump(482, 492, F)
along_ledge(500, 548, F)
p.go('walk', *d(190, MID), F)
p.go('walk', *d(190, 1080), F)
p.go('shot', '06_Station', 15, 8)
for a in (178, 165):
    p.go('walk', *d(a, 860), F)
p.go('walk', *d(160, 895), F)            # to the table, hands don't reach further than 1.6 m
p.go('use', 'Lamp_Power')
p.go('walk', *d(166, 800), F)
p.go('shot', '07_Table', 150, -25)
for x, y, _ in rp.arc_points(800, 165, 0, step=300):
    p.go('walk', x, y, F)
p.go('walk', 1500, 0, F)
p.go('walk', 2900, 0, F)
p.go('shot', '08_Platform', RING_YAW, 36)
p.go('walk', X1 - 180, 30, F)
p.go('shot', '09_AtTheLever', RING_YAW, 12)
p.go('use', 'Lever_Power')
p.go('sleep', 4.5)
p.go('shot', '10_LampsUp', RING_YAW, 26)
p.go('sleep', 4.0)
p.go('shot', '11_LampsRing', RING_YAW, 44)
p.go('sleep', 7.5)
p.go('shot', '12_AllLamps', 78, 10)
p.go('walk', 2900, 0, F)
p.go('walk', 900, 0, F)
p.go('shot', '12b_LidOpens', 180, -22)
p.go('wait', 'Lid_Power_1', 1)
p.go('shot', '13_LidOpen', 180, -22)
for x, y, _ in rp.arc_points(800, 0, -135, step=300):
    p.go('walk', x, y, F)
p.go('jump', *d(225, 530), *d(225, 330), F - 240)
p.go('jump', *d(262, 330), *d(290, 330), F - 470)
p.go('walk', *d(330, 330), F - 470)
p.go('jump', *d(352, 330), *d(20, 330), F - 700)
p.go('walk', *d(60, 330), F - 700)
p.go('jump', *d(82, 330), *d(112, 330), DEEP)
p.go('walk', *d(140, 330), DEEP)
p.go('expect', 'Sphere_Dark')
p.go('shot', '14_WellBottom', 238, 0)
p.go('walk', *d(215, 260), DEEP)
p.go('walk', *d(270, 300), DEEP)
SEEN = min(range(len(line)), key=lambda i: math.dist(line[i][:2], MARKS[1][2:]))
for i, (x, y, z) in enumerate(line):
    p.go('walk', x, y, z)
    if i == SEEN:
        mx, my, sx, sy = MARKS[1]
        p.go('walk', sx, sy, DEEP)
        p.go('shot', '16_Mark', math.degrees(math.atan2(my - sy, mx - sx)), -4)
    if i == len(line) // 3:
        p.go('shot', '15_Passage', math.degrees(math.atan2(line[i + 2][1] - y, line[i + 2][0] - x)), 0)
for x, y, z in rp.curve_points(bridge, 'floor_wide')[1:-1]:
    p.go('walk', x, y, z)
p.go('walk', -1000, -2600, DEEP)
p.go('shot', '17_ToTheCrane', -90, 0)
p.go('shot', '18_BackUp', 60, 40)

p.reflection('Power_Station', 0, 0, F + 300, 1350)
p.reflection('Power_Well', 0, 0, DEEP + 200, 700)
p.bench('408_Pillar', -1500, 4200, Z0 + 165, -70, 4)
p.bench('409_Ring', *d(192, MID), Z0 + 165, -65, 0)
p.bench('410_Station', *d(195, 1050), F + 165, 10, 6)
p.bench('411_Platform', X1 - 200, 0, F + 165, 0, 40)
# What is behind walls doesn't have to shine while one looks at the pillar from outside
look.only_from(p, 'Inside', ('Power_Well_Bottom', 'Power_Well_Old', 'Power_Station_Door', 'Power_Station_Goal'), ('Here_power_0', 'Here_power_1', 'Here_power_2'))
RESULT = p.finish()
RESULT['look'] = look.dress(p, look.POWER)
