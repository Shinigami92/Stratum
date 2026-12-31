"""Stratum 1, the long lift: 452 m down, fast past blank walls, slow at three openings. Units are cm.
Own coordinates: the lobby of the crane ends at x = 0, the lift stands at x = 320, the hall below begins at x = 660. +X is -X of the map, +Y is -Y of the map.

  -7200   to the shaft (-X): the hook of place_shaft.py in front of pale mist      -39000  to the hall of the wheel (-Y), 60 m away
  -20300  into the space without end (+X and -Y), 43 m long, place_deep.py         -45200  the hall below. On its side at -Y is Door_Foot: after stage 2 one comes back through it, from the foot of the shaft, and goes up with the lift

Every opening shows one huge thing, black in front of mist. So the mist stands behind it, at the height of the eyes, and nothing else there is bright.
At the second one a machine rolls out of the way, and behind it, 1 km away, a tower is being built. `board` has a window to the same space, 170 m deeper.
"""
import importlib
import math
import os
import random
import re
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import place_lib
import round_place as rp
importlib.reload(place_lib)
importlib.reload(rp)
from place_lib import ACT, CLIP, COLD, KIT, L, lib, quiet

p = place_lib.Place('descent')
r = p.rng
CX, DEEP, PIT, TOP = 320, -45200, -45560, 760
X0, X1, Y0, Y1 = -20, 660, -340, 340                    # inside of the lift shaft. The platform is 5 x 5 m
VIEWS = {'-x': (-7900, -6500), '+x': (-24600, -20300), '-y': (-39600, -38200)}          # the openings, from and to
ABOVE = 1420                                    # the last opening is the hall below: from so high above its floor one looks down into it
CORNER = 300                                    # the second one goes around the corner: from this x the wall at -Y is open too
WALL = 100

# --- The shaft of the lift ---------------------------------------------------------------------


def wall(side, z0, z1, u0=None, u1=None, group='Shaft/Walls'):
    """A piece of one wall, split so that mist has corners to work with."""
    a, b = (Y0, Y1) if side[1] == 'x' else (X0 - WALL, X1 + WALL)
    a, b = a if u0 is None else u0, b if u1 is None else u1
    n = max(1, round((z1 - z0) / 2400))
    for i in range(n):
        low, high = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        if side[1] == 'x':
            x = (X0 - WALL, X0) if side[0] == '-' else (X1, X1 + WALL)
            p.block(group, *x, a, b, low, high)
        else:
            y = (Y0 - WALL, Y0) if side[0] == '-' else (Y1, Y1 + WALL)
            p.block(group, a, b, *y, low, high)


HALF = 330                                      # half width of the openings
low, high = VIEWS['-x']
wall('-x', high, -60)
wall('-x', PIT, low)
wall('-x', 500, TOP)                              # the rope of the winch comes in just below
for a, b in ((Y0, -HALF), (HALF, Y1)):
    wall('-x', low, high, a, b)
low, high = VIEWS['+x']
wall('+x', high, TOP)
wall('+x', DEEP + ABOVE, low)
wall('+x', PIT, DEEP - 40)
low, high = VIEWS['-y']
wall('-y', VIEWS['+x'][1], TOP)
wall('-y', *VIEWS['+x'], X0 - WALL, CORNER)
wall('-y', high, VIEWS['+x'][0])
wall('-y', PIT, low)
for a, b in ((X0 - WALL, CX - HALF), (CX + HALF, X1 + WALL)):
    wall('-y', low, high, a, b)
wall('+y', PIT, TOP)
for a, b in ((Y0, -150), (150, Y1)):
    wall('+x', DEEP - 40, DEEP + 330, a, b)
for a, b in ((Y0, -HALF + 30), (HALF - 30, Y1)):
    wall('+x', DEEP + 330, DEEP + ABOVE, a, b)
p.block('Shaft/Walls', X1 + 4, X1 + WALL, -HALF + 30, HALF - 30, DEEP + 330, DEEP + 396)         # over the door
p.block('Shaft/Walls', X0 - WALL, X1 + WALL, Y0 - WALL, Y1 + WALL, TOP, TOP + 60)
p.block('Shaft/Walls', X0 - WALL, X1 + WALL, Y0 - WALL, Y1 + WALL, PIT - 60, PIT)
for a, b in ((Y0, -270), (270, Y1)):            # beside the opening to the lobby
    p.block('Shaft/Walls', X0 - WALL, X0, a, b, -60, 500)


def free(z0, z1, side):
    """No opening of this wall between these heights."""
    views = [VIEWS.get(side, (1, 0)), VIEWS['+x'] if side == '-y' else (1, 0), (-80, 520) if side == '-x' else (1, 0), (DEEP - 60, DEEP + ABOVE + 40) if side == '+x' else (1, 0)]
    return all(z1 < a or z0 > b for a, b in views if a < b)


def on(side, u0, u1, z0, z1, out, group, inside=0):
    """A block on a wall that comes out by `out`."""
    if not free(z0 - 20, z1 + 20, side):
        return
    if side[1] == 'x':
        x = (X0 - 5, X0 + out) if side[0] == '-' else (X1 - out, X1 + 5)
        p.block(group, *x, u0, u1, z0, z1, collide=False)
    else:
        y = (Y0 - 5, Y0 + out) if side[0] == '-' else (Y1 - out, Y1 + 5)
        p.block(group, u0, u1, *y, z0, z1, collide=False)


SIDES = ('-x', '+x', '-y', '+y')


def span(side):
    return (Y0, Y1) if side[1] == 'x' else (X0, X1)


# Where the lift stands one looks at these walls for longer: slabs and ribs as in the shaft outside, flat enough for what runs along them
for i, (x, y, yaw, wide, z, tall, deep) in enumerate(((CX, Y1, -90, Y1 - Y0, -280, 0.98, 0.5), (CX, Y0, 90, Y1 - Y0, -280, 0.98, 0.5), (X1, 0, 180, Y1 - Y0, -280, 0.98, 0.3),
                                                      (CX, Y1, -90, Y1 - Y0, DEEP - 60, 0.74, 0.5), (CX, Y0, 90, Y1 - Y0, DEEP - 60, 0.74, 0.5), (X0, 0, 0, Y1 - Y0, DEEP - 60, 0.74, 0.5))):
    p.add('Shaft/Skin', f'SM_Wall_Shaft_{"ABABAB"[i]}', x, y, z, yaw=yaw, scale=(deep, wide / 1000, tall))

# Four kinds of rock on the way. First plain plates, then an iron frame, then old bricks that stick out, then smooth rings
z = -300
while z > -9000:
    for side in SIDES:
        a, b = span(side)
        on(side, a, b, z - 22, z, 26, 'Shaft/Plates')
        if r.random() < 0.55:
            u = r.uniform(a + 60, b - 220)
            on(side, u, u + r.uniform(90, 160), z - r.uniform(180, 330), z - 40, 14, 'Shaft/Plates')
    z -= 420
while z > -21000:
    for side in SIDES:
        a, b = span(side)
        on(side, a, b, z - 30, z, 48, 'Shaft/Frame')
        for u in (a + 20, (a + b) / 2 - 14, b - 48):
            on(side, u, u + 28, z - 900, z - 30, 40, 'Shaft/Frame')
        if free(z - 900, z, side):
            for u, s in ((a + 40, 1), (b - 40, -1)):
                long, half = math.hypot(870, (b - a) / 2 - 60), ((b - a) / 2 - 60) / 2
                pitch = math.degrees(math.atan2(870, ((b - a) / 2 - 60)))
                if side[1] == 'x':
                    x = X0 + 14 if side[0] == '-' else X1 - 14
                    p.turned('Shaft/Braces', x, u + s * half, z - 465, long, 14, 14, 90 * s, pitch=pitch, collide=False)
                else:
                    y = Y0 + 14 if side[0] == '-' else Y1 - 14
                    p.turned('Shaft/Braces', u + s * half, y, z - 465, long, 14, 14, 0 if s > 0 else 180, pitch=pitch, collide=False)
    z -= 900
z -= 2400
while z > -36500:
    for side in SIDES:
        a, b = span(side)
        u = a
        while u < b - 30:
            wide = min(r.uniform(70, 210), b - u)
            if r.random() < 0.6:
                on(side, u + 4, u + wide - 4, z - r.uniform(110, 210), z, r.uniform(8, 60), 'Shaft/Bricks')
            u += wide
    z -= 330
while z > DEEP + 700:
    for side in SIDES:
        a, b = span(side)
        on(side, a, b, z - 90, z, 34, 'Shaft/Rings')
        on(side, a, b, z - 130, z - 90, 18, 'Shaft/Rings')
    z -= 760

# Rails, cables and pipes close to the platform. They pass faster than what lies behind
for side, u, out in (('+y', CX - 235, 78), ('+y', CX + 215, 78), ('-y', CX - 235, 78), ('-y', CX + 215, 78)):
    parts = [(PIT + 10, TOP + 5)] if side == '+y' else [(PIT + 10, VIEWS['-y'][0] - 30), (VIEWS['-y'][1] + 30, TOP + 5)]
    if side == '-y' and u > CORNER:
        parts[1:] = [(VIEWS['-y'][1] + 30, VIEWS['+x'][0] - 30), (VIEWS['+x'][1] + 30, TOP + 5)]
    for a, b in parts:
        n = max(1, round((b - a) / 2000))
        for i in range(n):
            y = (Y1 - out, Y1 + 5) if side == '+y' else (Y0 - 5, Y0 + out)
            p.block('Shaft/Guides', u, u + 20, *y, a + (b - a) * i / n, a + (b - a) * (i + 1) / n, collide=False)
for x, y, size, parts in ((X1 - 34, Y1 - 40, 0.42, 0), (X1 - 60, Y1 - 92, 0.2, 0), (X0 + 30, Y1 - 36, 0.3, 0),
                          (X1 - 30, Y0 + 34, 0.26, ((PIT, VIEWS['+x'][0] - 60), (VIEWS['+x'][1] + 60, TOP)))):          # this one would stand in the open corner
    for a, b in parts or ((PIT, TOP),):
        n = round((b - a) / 1930)
        for i in range(n):
            p.add('Shaft/Pipes', 'SM_Pipe', x, y, a + (b - a) * i / n, scale=(size, size, (b - a) / n / 1000))
    p.block('Shaft/Top', x - 78 * size - 9, x + 78 * size + 9, y - 78 * size - 9, y + 78 * size + 9, TOP - 11, TOP + 5, collide=False)      # where it goes through the ceiling
for y in (-26, 0, 26):                          # those of the counterweight. What the platform hangs on goes with it, see Descent_Rope below
    p.add('Shaft/Ropes', 'SM_Cable', X0 + 24, 210 + y, PIT + 10, pitch=90, scale=((TOP - PIT - 5) / 1000, 0.5, 0.5))
p.block('Shaft/Top', X0 + 24 - 16, X0 + 24 + 16, 210 - 46, 210 + 46, TOP - 11, TOP + 5, collide=False)
# The end of the shaft: two beams from wall to wall, and between them the iron through which the ropes go up to the winch
for y in (-72, 146):
    p.add('Shaft/Top', 'SM_Beam', X0 - 5, y, TOP - 22, scale=((X1 - X0 + 10) / 1000, 0.55, 0.9))
    for x in (X0 + 60, X1 - 60):
        p.block('Shaft/Top', x - 12, x + 12, y - 12, y + 12, TOP - 24, TOP + 5, collide=False)
p.block('Shaft/Top', CX - 48, CX + 48, -62, 62, TOP - 44, TOP + 5, collide=False)
p.block('Shaft/Top', CX - 34, CX + 34, -34, 34, TOP - 58, TOP - 43, collide=False)

# The rope of the winch: it comes in over the door, passes above the cabin, around its last wheel and up through the ceiling, where the drum of the lift is. It and the wheel belong to
# place_crane.py, see winch() in rope_lib.py
E = 375, 60, 551
for y in (E[1] - 52, E[1] + 52):
    p.add('Shaft/Top', 'SM_Rope_Arm_Long', E[0], y, TOP, pitch=-90)
for x0, x1, y0, y1 in ((-46, -24, -46, 46), (24, 46, -46, 46), (-25, 25, -46, -24), (-25, 25, 24, 46)):
    p.add('Shaft/Top', 'SM_Bar', E[0] + 95 + (x0 + x1) / 2, E[1] + (y0 + y1) / 2, TOP - 5, scale=((x1 - x0) / 100, (y1 - y0) / 100, 0.12))

# Small lamps: one every 15 m, some of them dead, a few warm
for i, z in enumerate(range(-1300, DEEP + 900, -1500)):
    side = ('+y', '-y')[i % 2]
    if not free(z - 60, z + 60, side):
        side = '+y'
    y, out = (Y1 - 8, -90) if side == '+y' else (Y0 + 8, 90)
    mesh = 'SM_LightStrip_Dead' if r.random() < 0.2 else 'SM_LightStrip_Warm' if i % 7 == 3 else 'SM_LightStrip'
    p.add('Shaft/Lamps', mesh, CX, y, z, yaw=out, scale=(1, 0.24, 0.9))
    p.block('Shaft/Lamps', CX - 62, CX + 62, *sorted((y + (12 if out < 0 else -12), y + (2 if out < 0 else -2))), z - 18, z + 18, collide=False)

# Doors that nobody opens any more, each below one of the lamps: people stopped here on the way. One of them is a floor of its own, with light behind the leaf
for i in (1, 4, 9, 11, 17, 20, 23, 28):
    z = -1300 - 1500 * i - 330
    side = ('+y', '-y')[i % 2]
    if not free(z - 60, z + 420, side):
        side = '+y'
    y, out = (Y1 + 2, -90) if side == '+y' else (Y0 - 2, 90)
    p.add('Shaft/Doors', 'SM_Descent_Hatch', CX, y, z, yaw=out)

# --- First opening: back to the shaft, from below --------------------------------------------------------

low, high = VIEWS['-x']
FAR = -1200                                     # the wall of the shaft in own coordinates
RISE = -5300                                    # so high is its ceiling at the shaft: one looks up to the lamps on the pillar
p.block('View_1/Tunnel', FAR, X0 - WALL, -900, 900, low - 60, low)
SLOPE = math.degrees(math.atan2(RISE - high, X0 - WALL - FAR - 100))
p.turned('View_1/Tunnel', (FAR + 100 + X0 - WALL) / 2, 0, (RISE + high) / 2 + 78, math.hypot(RISE - high, X0 - WALL - FAR - 100) + 160, 1800, 60, 180, pitch=SLOPE)
for s in (-1, 1):
    p.turned('View_1/Tunnel', (FAR + X0 - WALL) / 2, s * 640, RISE + 100, 1240, 60, RISE + 100 - low + 60, -s * 26)
for x in range(FAR + 90, X0 - WALL, 240):
    p.block('View_1/Ribs', x - 14, x + 14, -900, 900, low, low + 18, collide=False)
# What is left of the panel of the shaft wall there
for a, b, z0, z1 in ((-1005, -900, -8205, -5195), (900, 1005, -8205, -5195), (-900, 900, RISE + 60, -5195), (-900, 900, -8205, low - 60)):
    p.block('View_1/Front', FAR, FAR + 100, a, b, z0, z1)

# --- Second opening: something moves in front of a space without end -----------------------------------------------
# The cave is only the frame, open at its end. What one sees there belongs to `deep`, 90 m further than the lift. The lift shaft stands in its corner

low, high = VIEWS['+x']
B0, B1, LEFT, RIGHT, C0, C1 = X1 + WALL, 9000, -11000, 9800, -28000, -16500
LIP = -900                                      # so far the floor and the ceiling of the opening reach out at -Y
for z0, z1 in ((low - 60, low), (high, high + 60)):
    p.block('View_2/Lip', X1, B0 + 260, LIP, Y1 + WALL, z0, z1)
    p.block('View_2/Lip', CORNER - 100, X1, LIP, Y0, z0, z1)
p.block('View_2/Lip', X1, B0 + 200, Y1, Y1 + WALL, low, high)
p.block('View_2/Lip', CORNER - 110, CORNER - 10, LIP, Y0 - 5, low, high)
for a, b, z0, z1 in ((Y1 + WALL, RIGHT, C0, C1), (Y0 - WALL, Y1 + WALL, C0, low - 60), (Y0 - WALL, Y1 + WALL, high + 60, C1)):
    p.block('View_2/Cave', B0 + 100, B0 + 200, a, b, z0, z1)
p.block('View_2/Cave', CORNER - 120, CORNER - 20, LEFT, Y0 - WALL + 8, C0, C1)
p.block('View_2/Cave', B0 + 200, B1, RIGHT, RIGHT + 100, C0, C1)
p.block('View_2/Cave', CORNER - 120, 5200, LEFT - 100, LEFT, C0, C1)                    # this side ends earlier, so one sees more to the left
for z0, z1 in ((C0 - 100, C0), (C1, C1 + 100)):
    p.block('View_2/Cave', B0 + 100, B1, Y0 - WALL, RIGHT + 100, z0, z1)
    p.block('View_2/Cave', CORNER - 120, B1, LEFT - 100, Y0 - WALL, z0, z1)
for x, y, z, yaw, s in ((B1 + 90, 7400, -20700, 180, 1.0), (B1 + 90, 7000, -28700, 180, 0.72), (B1 + 90, 1700, -32350, 180, 0.85),
                           (7000, LEFT + 40, C0 - 2300, -90, 0.7)):                                   # the last one is for `board`: from its window one sees this corner from outside
    p.add('View_2/Masses', 'SM_Mega_A' if s < 1 else 'SM_Mega_B', x, y, z, yaw=yaw, scale=(0.4, s, s))         # its ends are torn: they stick in the walls and reach into the picture
# Its floor ends 90 m away at the space without end. Somebody worked there: a track leads to a small crane at the edge, with the house of whoever watched over it. Dark against the mist, so one
# sees how large everything behind it is
EDGE, FLOOR_2 = B1 - 90, C0
for y0, y1 in ((-7200, -3700), (-3700, -300), (-300, 640), (1130, 3400), (3400, 6200)):          # in the gap something went over the edge
    p.block('View_2/Edge', EDGE - 60, EDGE + 60, y0, y1, FLOOR_2, FLOOR_2 + 46, collide=False)
    for h in (92, 140):
        p.block('View_2/Edge', EDGE - 5, EDGE + 5, y0, y1, FLOOR_2 + h - 8, FLOOR_2 + h, collide=False)
    n = max(2, round((y1 - y0) / 260))
    for i in range(n + 1):
        y = y0 + 6 + (y1 - y0 - 12) * i / n
        p.block('View_2/Edge', EDGE - 6, EDGE + 6, y - 6, y + 6, FLOOR_2 + 40, FLOOR_2 + 146, collide=False)
for h, pitch in ((104, -22), (74, -31)):        # its bars still hang there, bent outwards
    p.turned('View_2/Edge', EDGE + 60, 760, FLOOR_2 + h, 250, 9, 8, 62, pitch=pitch, collide=False)
for y in (-1175, -1025):                        # the track
    p.block('View_2/Edge', 1300, EDGE - 420, y - 7, y + 7, FLOOR_2, FLOOR_2 + 16, collide=False)
for x in range(1400, EDGE - 420, 420):
    p.block('View_2/Edge', x - 14, x + 14, -1230, -970, FLOOR_2, FLOOR_2 + 7, collide=False)
p.block('View_2/Edge', EDGE - 440, EDGE - 400, -1240, -960, FLOOR_2, FLOOR_2 + 120, collide=False)        # a buffer
JX, JY, K = EDGE - 420, -1700, 1.5              # the crane: a mast with its machine, a boom that reaches out, a tie and a hook on a long rope. K: how large
YAW_J = 28                                      # it is turned a little to the side, so the boom is seen in its full length
bx, by = math.cos(math.radians(YAW_J)), math.sin(math.radians(YAW_J))


def jib(x0, x1, y0, y1, z0, z1):
    p.block('View_2/Edge', JX + x0 * K, JX + x1 * K, JY + y0 * K, JY + y1 * K, FLOOR_2 + z0 * K, FLOOR_2 + z1 * K, collide=False)


def jib_bar(along, aside, z, long, wide, thick, yaw=0.0, pitch=0.0):       # the middle of its upper face: `along` the boom, `aside` of it, at the height `z`
    p.turned('View_2/Edge', JX + (along * bx - aside * by) * K, JY + (along * by + aside * bx) * K, FLOOR_2 + z * K, long * K, wide * K, thick * K, YAW_J + yaw, pitch=pitch, collide=False)


def rope_2(a, b, thick):
    flat = math.dist(a[:2], b[:2])
    p.add('View_2/Edge_Ropes', 'SM_Cable', *a, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.atan2(b[2] - a[2], flat)), scale=(math.dist(a, b) / 1000, thick, thick))


jib(-150, 150, -150, 150, 0, 50)
for dx, dy in ((-48, -48), (48, -48), (-48, 48), (48, 48)):
    jib(dx - 9, dx + 9, dy - 9, dy + 9, 45, 1010)
for k in range(9):
    side = 1 if k % 2 else -1
    p.turned('View_2/Edge', JX, JY - 48 * K, FLOOR_2 + (170 + 100 * k) * K, 138 * K, 7 * K, 9 * K, 0, pitch=46 * side, collide=False)
    p.turned('View_2/Edge', JX - 48 * K, JY, FLOOR_2 + (170 + 100 * k) * K, 138 * K, 7 * K, 9 * K, 90, pitch=46 * side, collide=False)
jib(-60, 60, -60, 60, 1000, 1024)
jib(-175, 40, -80, 80, 560, 760)
rise = math.degrees(math.atan2(570, 1250))
for s in (-1, 1):
    jib_bar(625, s * 22, 1085, math.hypot(1250, 570), 13, 18, yaw=-s * 1.1, pitch=rise)
for k in range(1, 12):
    jib_bar(1250 * k / 12, 0, 802 + 570 * k / 12, 72 - 46 * k / 12, 8, 12, yaw=90)
jib_bar(-210, 0, 868, 430, 40, 26, pitch=-8)
jib_bar(-420, 0, 910, 110, 120, 130)            # its weight
for s in (-1, 1):
    jib_bar(s * 15, 0, 1140, 250, 12, 12, pitch=-s * 83)
HEAD, TIP, BACK = ((JX + along * bx * K, JY + along * by * K, FLOOR_2 + z * K) for along, z in ((0, 1255), (1250, 1366), (-420, 905)))
rope_2(HEAD, TIP, 1.3)
rope_2(HEAD, BACK, 1.3)
rope_2(TIP, (TIP[0], TIP[1], FLOOR_2 - 900), 1.0)
p.add('View_2/Edge_Lamps', 'SM_LightStrip', TIP[0], TIP[1], TIP[2] + 14, yaw=90, scale=(1.0, 0.16, 1.4))
for k in range(2):                              # the corner that `board` sees from outside has a face on this side as well
    p.add('View_2/Left_Skin', f'SM_Wall_Shaft_{"CB"[k]}', 6088 + 1824 * k, LEFT + 46, C0, yaw=90, scale=(1.4, 1.824, 1.17))
p.block('View_2/Edge', 5170, 8830, LEFT + 20, LEFT + 90, C0 + 1170, C0 + 1215, collide=False)
for x0, x1 in ((5200, 8800),):
    for h in (55, 108):
        p.block('View_2/Edge', x0, x1, LEFT + 70, LEFT + 78, C0 + 1215 + h - 8, C0 + 1215 + h, collide=False)
    for i in range(16):
        p.block('View_2/Edge', x0 + 240 * i - 5, x0 + 240 * i + 5, LEFT + 69, LEFT + 79, C0 + 1210, C0 + 1320, collide=False)
p.add('View_2/Left_Lamps', 'SM_LightStrip', 6900, LEFT + 72, C0 + 900, yaw=90, scale=(1.4, 0.5, 1.3))
HOUSE = EDGE - 700, 1850                        # the house: one lamp above its door, one window
p.block('View_2/Edge', HOUSE[0] - 210, HOUSE[0] + 210, HOUSE[1] - 260, HOUSE[1] + 260, FLOOR_2, FLOOR_2 + 300, collide=False)
p.block('View_2/Edge', HOUSE[0] - 250, HOUSE[0] + 240, HOUSE[1] - 290, HOUSE[1] + 290, FLOOR_2 + 300, FLOOR_2 + 322, collide=False)
p.block('View_2/Edge', HOUSE[0] - 40, HOUSE[0] + 20, HOUSE[1] + 120, HOUSE[1] + 180, FLOOR_2 + 320, FLOOR_2 + 470, collide=False)
p.add('View_2/Edge_House', 'SM_Door_Blind', HOUSE[0] - 212, HOUSE[1] - 110, FLOOR_2, yaw=180, scale=(0.4, 0.42, 0.5))
p.add('View_2/Edge_Lamps', 'SM_LightStrip', HOUSE[0] - 222, HOUSE[1] - 110, FLOOR_2 + 262, yaw=180, scale=(1.2, 0.3, 1.0))
p.add('View_2/Edge_Lamps', 'SM_LightStrip', HOUSE[0] - 213, HOUSE[1] + 120, FLOOR_2 + 165, yaw=180, scale=(0.3, 0.26, 2.6))
masts = (EDGE - 130, -3300), (EDGE - 130, 3000), (EDGE - 130, 5200)       # masts with a lamp each, and a line from one to the next
for k, (x, y) in enumerate(masts):
    p.block('View_2/Edge', x - 9, x + 9, y - 9, y + 9, FLOOR_2, FLOOR_2 + 760, collide=False)
    p.block('View_2/Edge', x - 130, x + 9, y - 6, y + 6, FLOOR_2 + 700, FLOOR_2 + 714, collide=False)
    p.add('View_2/Edge_Lamps', 'SM_LightStrip_Dead' if k == 2 else 'SM_LightStrip', x - 90, y, FLOOR_2 + 694, yaw=90, scale=(1.2, 0.3, 1.0))
for a, b in ((masts[0], (JX, JY)), ((JX, JY), masts[1]), masts[1:]):
    a, b = (a[0], a[1], FLOOR_2 + 752), (b[0], b[1], FLOOR_2 + 752)
    m = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, FLOOR_2 + 752 - math.dist(a, b) * 0.04
    rope_2(a, m, 0.7)
    rope_2(m, b, 0.7)

# The wall to the left of the opening goes past at arm's length and then far into the picture. Slabs and ribs as in the shaft, and a gallery along it, with lamps that somebody still changes
SKIN, own_r = CORNER - 20, random.Random(71)
for k in range(10):
    for i in range(8):
        p.add('View_2/Skin', 'SM_Wall_Shaft_' + own_r.choice('ABC'), SKIN, LIP - 510 - 1000 * k, -26400 + 1000 * i)
# It ends at a wall that looks at the lift from 110 m away. A house for machines grew out of it, with galleries around it, so one sees how far away it is: a door on them is as high as a finger is wide
ACROSS = ((180, 1880), (1880, 3560), (3560, 5200))
for (x0, x1), names in zip(ACROSS, ('ABCABC', 'BCABCA', 'CABCAB')):
    for k, name in enumerate(names):
        p.add('View_2/Left_Skin', f'SM_Wall_Shaft_{name}', (x0 + x1) / 2, LEFT, C0 + (C1 - C0) * k / 6, yaw=90, scale=(1.8, (x1 - x0) / 1000, (C1 - C0) / 6000))


def grown(x0, x1, deep, z0, z1):
    """A house on that wall: a block, and the panels of the shaft on the three sides one sees."""
    p.block('View_2/Left', x0 + 6, x1 - 6, LEFT - 20, LEFT + deep - 6, z0, z1, collide=False)
    n = max(1, round((z1 - z0) / 1300))
    for k in range(n):
        z, tall = z0 + (z1 - z0) * k / n, (z1 - z0) / n / 1000
        p.add('View_2/Left_Skin', f'SM_Wall_Shaft_{"BCA"[(k + int(x0)) % 3]}', (x0 + x1) / 2, LEFT + deep, z, yaw=90, scale=(1.0, (x1 - x0) / 1000, tall))
        for x, yaw in ((x0, 180), (x1, 0)):
            p.add('View_2/Left_Skin', f'SM_Wall_Shaft_{"CAB"[k % 3]}', x, LEFT + deep / 2, z, yaw=yaw, scale=(1.0, deep / 1000, tall))
    p.block('View_2/Left', x0 - 40, x1 + 40, LEFT - 20, LEFT + deep + 40, z1 - 10, z1 + 60, collide=False)          # its roof, and the edge it stands on
    p.block('View_2/Left', x0 - 40, x1 + 40, LEFT - 20, LEFT + deep + 40, z0 - 60, z0 + 10, collide=False)
    for x in (x0 + 120, (x0 + x1) / 2, x1 - 120):         # raked beams carry it
        long = math.hypot(deep - 60, deep)
        p.turned('View_2/Left', x, LEFT + deep / 2 - 20, z0 - 60 - deep / 2 + 40, long, 70, 80, 90, pitch=math.degrees(math.atan2(deep, deep - 60)), collide=False)


def gallery(x0, x1, y, z, out=170):
    """A walkway along a wall that looks to +Y: slab, brackets, railing."""
    p.block('View_2/Left_Gallery', x0, x1, y - 10, y + out, z - 26, z, collide=False)
    for h in (55, 108):
        p.block('View_2/Left_Gallery', x0, x1, y + out - 9, y + out - 1, z + h - 8, z + h, collide=False)
    n = round((x1 - x0) / 230)
    for i in range(n + 1):
        x = x0 + 5 + (x1 - x0 - 10) * i / n
        p.block('View_2/Left_Gallery', x - 5, x + 5, y + out - 10, y + out, z, z + 104, collide=False)
        if i % 2:
            p.turned('View_2/Left_Gallery', x, y + out / 2, z - 74, out + 40, 14, 20, 90, pitch=40, collide=False)


grown(2050, 3450, 900, -24150, -20300)
grown(700, 1500, 480, -26900, -24900)
grown(3900, 4900, 620, -20900, -18300)
for q in ((330, 2050, LEFT + 40, -23650), (2000, 3500, LEFT + 900, -23650), (2000, 3500, LEFT + 900, -21650), (3450, 5150, LEFT + 40, -22700), (330, 2050, LEFT + 40, -21000)):
    gallery(*q)
for x, y, z in ((1180, LEFT + 60, -23650), (2420, LEFT + 912, -23650), (3080, LEFT + 912, -21650), (4300, LEFT + 60, -22700), (900, LEFT + 60, -21000)):
    p.add('View_2/Left_Gallery', 'SM_Door_Blind', x, y, z, yaw=90, scale=(0.4, 0.42, 0.5))
for x, y, z, long in ((1180, LEFT + 60, -23360, 0.5), (640, LEFT + 60, -23360, 0.35), (2420, LEFT + 925, -23350, 0.5), (3260, LEFT + 925, -23350, 0.35), (3080, LEFT + 925, -21350, 0.5), (4300, LEFT + 60, -22400, 0.5), (900, LEFT + 60, -20700, 0.4)):
    p.add('View_2/Left_Lamps', 'SM_LightStrip', x, y, z, yaw=90, scale=(1.4, long, 1.3))
for x, y, k in ((1700, LEFT + 130, 1.5), (1890, LEFT + 80, 0.8), (3640, LEFT + 150, 1.9), (3820, LEFT + 80, 0.7), (450, LEFT + 80, 0.9)):
    for i in range(6):
        p.add('View_2/Left_Pipes', 'SM_Pipe', x, y, C0 + (C1 - C0) * i / 6, yaw=90, scale=(k, k, (C1 - C0) / 6000))
p.lamp('Descent_View_2', 2150, LEFT + 2300, -25300, 70, 4600, strip=0, color=COLD)           # from below and from the side, so everything that stands out throws its edge up
for z in (-23500, -21300):
    for k in range(6):
        y = LIP - 60 - 1000 * k
        p.block('View_2/Gallery', SKIN + 20, SKIN + 210, y - 1000, y, z - 26, z, collide=False)
        for u in (y - 250, y - 750):
            p.turned('View_2/Gallery', SKIN + 120, u, z - 78, 230, 16, 22, 0, pitch=36, collide=False)
        for h in (55, 108):
            p.block('View_2/Gallery', SKIN + 200, SKIN + 206, y - 1000, y, z + h - 6, z + h, collide=False)
        for u in range(5):
            p.block('View_2/Gallery', SKIN + 200, SKIN + 206, y - 200 * u - 103, y - 200 * u - 97, z, z + 104, collide=False)
        if (k + (z > -22000)) % 2:
            p.add('View_2/Gallery', 'SM_LightStrip', SKIN + 54, y - 500, z + 270, scale=(1, 0.5, 1.2))
for y, size in ((-1500, 0.7), (-1640, 0.4), (-4300, 1.0)):
    for z in range(-26400, -18400, 2000):
        p.add('View_2/Skin', 'SM_Pipe', SKIN + 50 + 60 * size, y, z, scale=(size, size, 2))

# A machine that hangs from the ceiling, 78 m tall. It stands right in front of the opening. When the lift comes, it rolls away to the right, and what it has hidden is there
MX, MZ, GOES = 5300, -18700, 8000
for x in (MX - 500, MX + 500):
    p.block('View_2/Rails', x - 60, x + 60, LEFT, RIGHT, MZ - 90, MZ - 40, collide=False)
    p.block('View_2/Rails', x - 25, x + 25, LEFT, RIGHT, MZ - 160, MZ - 90, collide=False)
    for y in range(-10400, 9800, 1300):
        p.block('View_2/Rails', x - 40, x + 40, y - 40, y + 40, MZ - 40, C1, collide=False)
machine = p.mover('Descent_Machine', 'SM_Shaft_Carrier', MX, 0, MZ, (0, GOES, 0), 450, sounds='weight', acceleration=90.0, loop_volume=1.8, sound_radius=12000.0)
hx, hy, hz = MX - 900, 640, MZ - 3060           # its wheel, on an axle that comes out of the body
wheel = p.attach(p.drifter('Descent_Machine_Wheel', 'SM_Shaft_Gear', hx, hy, hz, turn=14.0, rotation=unreal.Rotator(roll=0, pitch=90, yaw=0)), machine)
p.attach(p.single('Descent_Machine_Axle', 'SM_Block', hx + 90, hy, hz, scale=(3.6, 0.9, 0.9), material='M_Shaft_Iron'), machine)
for i, (out, wide) in enumerate(((112, 330), (150, 190), (180, 90))):          # the hub: three discs with twelve corners each, one in front of the other
    for k in range(3):
        a = p.spawn(unreal.StaticMeshActor, f'Descent_Machine_Hub_{i}_{k}', f'{p.tag}/Mechanisms', hx, hy, hz, rotation=unreal.Rotator(roll=30 * k + 15 * i, pitch=0, yaw=0),
                    scale=(2 * (out - k) / 100, wide / 100, wide / 100))
        a.static_mesh_component.set_static_mesh(p.mesh('SM_Block'))
        a.static_mesh_component.set_material(0, lib.load_asset(f'{KIT}/M_Shaft_Iron'))
        quiet(a.static_mesh_component)
        p.attach(a, wheel, 'mesh')
for i, (y, z, long, warm) in enumerate(((-1330, -3420, 0.5, 1), (-1330, -3560, 0.5, 1), (-500, -2420, 0.35, 0), (1010, -2300, 0.35, 0), (420, -5450, 0.8, 0), (1180, -3390, 0.3, 1))):
    p.attach(p.single(f'Descent_Machine_Lamp_{i}', 'SM_LightStrip_Warm' if warm else 'SM_LightStrip', MX - 830, y, MZ + z, yaw=180, scale=(3, long, 1.8)), machine)
p.trigger('Trigger_Descent_Machine', X0, X1, Y0, Y1, low - 900, high + 5800, [(L('Descent_Machine'), ACT.MOVE_TO_END, 0)])

# --- Third opening: a stepped funnel to the hall of the wheel --------------------------------------------------------
# It grows towards the hall, or one would see only a strip of a wheel that is 46 m high. place_wheel.py has the opening in its wall at the other end

low, high = VIEWS['-y']
AIM = -73.7                                     # towards the middle of that hall, which is 109 m away. The wheel is 12 degrees to both sides of it
WAY = (math.cos(math.radians(AIM)), math.sin(math.radians(AIM)))
FROM, UNTIL, STEPS = 700, 7850, 8               # distances from the middle of the lift
p.block('View_3/Collar', CX - HALF - 60, CX - HALF, -800, Y0 - WALL, low - 60, high + 60)
p.block('View_3/Collar', X1 + WALL, X1 + WALL + 440, -500, Y0, low - 60, high + 60)       # wide open on the side of the wheel, or it hides half of it
for z0, z1 in ((low - 60, low), (high, high + 60)):
    p.block('View_3/Collar', CX - HALF, X1 + WALL + 440, -800, Y0 - WALL, z0, z1)


def step(i):
    """Half width, lower and upper edge of a step."""
    t = i / (STEPS - 1)
    return 400 + 1100 * t, low + 40 - 1940 * t, high - 40 + 240 * t


def across(group, d0, d1, u0, u1, z0, z1, collide=True):
    """A block of the funnel: along it, across it, height."""
    d, u = (d0 + d1) / 2, (u0 + u1) / 2
    p.turned(group, CX + WAY[0] * d - WAY[1] * u, WAY[1] * d + WAY[0] * u, z1, d1 - d0, u1 - u0, z1 - z0, AIM, collide=collide)


# Two openings in its wall at -half, where one looks from the hall into a round shaft and into somebody's room, see behind_the_hole() and behind_the_window() in place_wheel.py. For every step: distance
# and height of the middle, and rows from below: half width, from, to. The round one is cut as a cross, the ring around it covers the corners
HOLES = {6: (6512.4, 2230 - 42000, ((172, -264, -198), (264, -198, 198), (172, 198, 264))), 7: (7382.4, 2120 - 42000, ((266, -156, 156),))}


def around_hole(d0, d1, z0, z1, d, z, rows):
    """The parts of a wall that are left around a hole: from, to, low, high."""
    wide = max(half for half, _, _ in rows)
    yield d0, d - wide, z0, z1
    yield d + wide, d1, z0, z1
    yield d - wide, d + wide, z0, z + rows[0][1]
    yield d - wide, d + wide, z + rows[-1][2], z1
    for half, low, high in rows:
        if half < wide:
            yield d - wide, d - half, z + low, z + high
            yield d + half, d + wide, z + low, z + high


for i in range(STEPS):
    half, z0, z1 = step(i)
    d0, d1 = FROM + (UNTIL - FROM) * i / STEPS, FROM + (UNTIL - FROM) * (i + 1) / STEPS
    for a, b in ((-half - 80, -half), (half, half + 80)):
        for q0, q1, low_z, high_z in around_hole(d0, d1, z0 - 80, z1 + 80, *HOLES[i]) if a < 0 and i in HOLES else ((d0, d1, z0 - 80, z1 + 80),):
            across('View_3/Steps', q0, q1, a, b, low_z, high_z)
    across('View_3/Steps', d0, d1, -half, half, z0 - 80, z0)
    across('View_3/Steps', d0, d1, -half, half, z1, z1 + 80)
    h0, a0, a1 = step(i - 1) if i else (HALF + 20, low, high)       # the face between two steps
    beside = half + (80 if i else 240)          # the first one also closes the gap beside the collar, which is not turned
    for a, b, c, e in ((-beside, -h0, z0 - 80, z1 + 80), (h0, beside, z0 - 80, z1 + 80), (-h0, h0, z0 - 80, a0), (-h0, h0, a1, z1 + 80)):
        if e - c > 4:
            across('View_3/Faces', d0 - 60, d0 + 1, a, b, c, e)
    for k in range(-2, 3):                      # beams in its ceiling and floor
        across('View_3/Beams', d0 + 60, d1 - 60, k * half / 2.6 - 22, k * half / 2.6 + 22, z1 - 34, z1 + 1, collide=False)
        across('View_3/Beams', d0 + 60, d1 - 60, k * half / 2.6 - 22, k * half / 2.6 + 22, z0 - 1, z0 + 26, collide=False)
    if i in (2, 5):                             # small, they only show how deep it is
        for s in (-1, 1):
            across('View_3/Lamps', d0 + 400, d0 + 520, s * half - 8, s * half + 8, (z0 + z1) / 2 - 120, (z0 + z1) / 2 + 120, collide=False)
            p.add('View_3/Lamps', 'SM_LightStrip_Warm', CX + WAY[0] * (d0 + 460) - WAY[1] * s * (half - 11), WAY[1] * (d0 + 460) + WAY[0] * s * (half - 11), (z0 + z1) / 2,
                  yaw=AIM - 90 * s, scale=(1, 0.12, 3))
# A drive shaft as thick as a man is wide comes out of the hall of the wheel, through the whole funnel, on bearings that get taller with every step. It turns, slowly, and nothing is on its end any
# more than two gears that turn each other. It lies to the left and low, so the wheel stays free, and its lines lead there
AXLE_D, AXLE_U, AXLE_Z = 800, -222, low + 505                # its near end: along, across, height
AXLE, FIRST, APART, BEARINGS = 7000, 560, 1300, 5            # as in build_kit_descent.py


def funnel(d, u):
    return CX + WAY[0] * d - WAY[1] * u, WAY[1] * d + WAY[0] * u


GEAR = 0.215                                                # its teeth reach to 148
for i, (d, down, turn) in enumerate(((AXLE_D - 30, 0, 11.0), (AXLE_D - 30, 2 * 656 * GEAR, -11.0))):
    a = p.drifter(f'Descent_Gear_{i}', 'SM_Shaft_Gear', *funnel(d, AXLE_U), AXLE_Z - down, turn=turn, rotation=unreal.Rotator(pitch=-90, yaw=AIM, roll=0), scale=(GEAR, GEAR, 0.42))
    if i:
        a.add_actor_local_rotation(unreal.Rotator(yaw=7.5), False, False)       # a gap where the other one has a tooth
p.drifter('Descent_Axle', 'SM_Descent_Axle', *funnel(AXLE_D, AXLE_U), AXLE_Z, turn=11.0, rotation=unreal.Rotator(pitch=-90, yaw=AIM, roll=0))
across('View_3/Axle', AXLE_D - 60, AXLE_D + 210, AXLE_U - 60, AXLE_U + 60, low + 38, AXLE_Z - 2 * 656 * GEAR - 60, collide=False)              # the second gear sits on a block
across('View_3/Axle', AXLE_D + 20, AXLE_D + 200, AXLE_U - 44, AXLE_U + 44, low + 38, AXLE_Z - 2 * 656 * GEAR + 40, collide=False)
for i in range(BEARINGS):
    d = AXLE_D + FIRST + APART * i
    x, y = funnel(d, AXLE_U)
    p.add('View_3/Axle', 'SM_Descent_Bearing', x, y, AXLE_Z, yaw=AIM)
    floor, head = step(min(int((d - FROM) / ((UNTIL - FROM) / STEPS)), STEPS - 1))[1] - 4, AXLE_Z - 118
    across('View_3/Axle', d - 70, d + 70, AXLE_U - 150, AXLE_U + 150, head - 44, head, collide=False)
    tall = head - 40 - floor
    lean = min(0.16 * tall, 190)
    for s in (-1, 1):                                       # two legs that stand apart, and what holds them together
        long = math.hypot(tall, lean)
        p.turned('View_3/Axle', *funnel(d, AXLE_U + s * (112 + lean / 2)), (floor + head - 40) / 2 + 26 * math.sin(math.atan2(lean, tall)), long, 60, 52, AIM + 90, pitch=-s * math.degrees(math.atan2(tall, lean)), collide=False)
        across('View_3/Axle', d - 60, d + 60, AXLE_U + s * (112 + lean) - 60, AXLE_U + s * (112 + lean) + 60, floor - 2, floor + 34, collide=False)
    n = round(tall / 420)
    for k in range(1, n):
        z = head - 40 - tall * k / n
        half_ = 112 + lean * k / n
        across('View_3/Axle', d - 18, d + 18, AXLE_U - half_, AXLE_U + half_, z - 34, z, collide=False)
# Ribs and trays on both sides of the funnel. From the lift one sees its walls flat, so they need something that stands out
for i in range(STEPS):
    half, z0, z1 = step(i)
    d0, d1 = FROM + (UNTIL - FROM) * i / STEPS, FROM + (UNTIL - FROM) * (i + 1) / STEPS
    for s in (-1, 1):
        for part in (0.3, 0.72):
            if s > 0 or i not in HOLES or part < 0.5 and i == 6:
                d = d0 + (d1 - d0) * part
                across('View_3/Relief', d - 34, d + 34, *sorted((s * (half + 4), s * (half - 34))), z0, z1, collide=False)
        for h, out in ((0.30, 58), (0.74, 40)):
            if s > 0 or i not in HOLES:
                z = z0 + (z1 - z0) * h
                across('View_3/Relief', d0, d1, *sorted((s * (half + 4), s * (half - out))), z - 30, z, collide=False)
for i, at in ((0, 1.5), (1, 4.45), (3, 0.35)):             # on its left side, or that half of the picture is black. The light grazes the steps, so one sees that it gets wider
    d, (half, z0, z1) = FROM + (UNTIL - FROM) * at / STEPS, step(int(at))
    p.wall_lamp(f'View_3_{i}', CX + WAY[0] * d + WAY[1] * (half - 60), WAY[1] * d - WAY[0] * (half - 60), (low + high) / 2 + 250, AIM + 90, *{0: (9, 1500), 1: (17, 2100), 3: (7, 1200)}[i], 200, slope=90, color=COLD)
p.wall_lamp('View_3_2', CX - HALF + 60, -520, (low + high) / 2 + 60, 0, 0.9, 1000, 150, slope=90, color=COLD)          # and on the collar, which is a third of the picture
p.lamp('Descent_View_3', CX + WAY[0] * 3200, WAY[1] * 3200, high - 160, 4, 1700, strip=0)

# Nobody can step out of the moving lift
p.block(CLIP, 56, 66, -340, 340, DEEP - 300, -20)
p.block(CLIP, CX + 254, CX + 264, -340, 340, DEEP + 330, 700)
p.block(CLIP, CORNER - 100, CX + 264, -272, -262, VIEWS['+x'][0] - 400, VIEWS['+x'][1] + 400)

# --- The lift, with a light that sinks along a plate beside the button -----------------------------------------------------

slow = [(-high - 350.0, -low + 60.0, pace) for (low, high), pace in zip((VIEWS['-x'], VIEWS['+x'], VIEWS['-y']), (290.0, 230.0, 260.0))]
lift = p.lift('Lift_Descent', CX, 0, 0, DEEP, speed=950, plate=False, inside=(0, 218, 0), calls=[(X0 - WALL, 360, 180, 'start'), (X1 + WALL + 24, 260, 0, 'end')], acceleration=150.0, slow_parts=slow, powered=False)


def carried(label, mesh, x, y, z, yaw, scale):
    return p.attach(p.single(label, mesh, x, y, z, yaw, scale=scale), lift)


carried('Descent_Plate', 'SM_LightStrip_Dead', CX, 226.5, 122, 90, (1.25, 0.1, 2.4))         # behind the button, which looks at the middle of the platform
carried('Descent_Post', 'SM_LightStrip_Dead', CX, 229, 47, 90, (0.7, 0.05, 3.9))
GX, G0, TALL = CX + 140, 92, 132.0


def on_gauge(z):
    return G0 + TALL * (z - DEEP) / -DEEP


carried('Descent_Gauge', 'SM_LightStrip_Dead', GX, 229, G0 + TALL / 2, 90, (0.25, 0.075, (TALL + 16) / 24))
# One bar per opening, and each points to the side it is on: to the left or right for the two sides, short and in the middle for the one behind whoever reads it. The second opening goes
# around a corner. All of them lie flat on the plate, the pointer passes in front of them
for i, (sides, (low, high)) in enumerate(zip(('-x', '+x-y', '-y'), VIEWS.values())):
    mesh, z = 'SM_LightStrip' if i < 2 else 'SM_LightStrip_Warm', on_gauge((low + high) / 2)
    for side in (sides[k:k + 2] for k in range(0, len(sides), 2)):
        if side[1] == 'x':
            carried(f'Descent_Gauge_{i}_{"Left" if side[0] == "+" else "Right"}', mesh, GX + (13 if side[0] == '+' else -13), 227.6, z, 90, (0.12, 0.045, 0.17))
        else:
            carried(f'Descent_Gauge_{i}_Behind', mesh, GX, 227.6, z, 90, (0.12, 0.02, 0.17))
gauge = p.spawn(unreal.StratumGauge, 'Gauge_Descent', f'{p.tag}/Mechanisms', GX, 226.8, on_gauge(0), 90)
pointer = gauge.get_editor_property('pointer')
pointer.set_static_mesh(p.mesh('SM_LightStrip_Warm'))
pointer.set_relative_scale3d(unreal.Vector(0.12, 0.034, 0.09))
p.put(gauge, travel=unreal.Vector(0, 0, -TALL))
p.link(gauge, mover=L('Lift_Descent'))
p.attach(gauge, lift)
# Two bars across the top of the frame carry the lamp in its trough, and where they cross the lift hangs on four ropes. They go up through the ceiling and move with it. A shoe on every corner
# runs along the rails in the walls
carried('Descent_Lamp', 'SM_LightStrip_Dead', CX, 0, 284, 0, (0.9, 0.5, 0.6))
# It only shines once the lift has power. With light in it the lift looked ready to go, and the first guest pressed its buttons 20 times instead of looking for what is missing
row = p.spawn(unreal.StratumLightRow, 'Row_Descent_Lift', f'{p.tag}/Light', CX, 0, 284)
row.set_editor_property('lamp_mesh', p.mesh('SM_LightStrip_Warm'))
row.set_editor_property('lamps', [unreal.Transform(location=[0, 0, 0], scale=[0.96, 0.51, 0.66])])
p.put(row, interval=0.1, max_lights=1, light_intensity=11.0, light_radius=620.0)
p.attach(row, lift)
for name, x, y, z, long, wide, high in (('Bar_Across', 0, 0, 306, 14, 470, 14), ('Bar_Along', 0, 0, 307.2, 470, 12, 14.5), ('Yoke', 0, 0, 320, 62, 62, 10), ('Sockets', 0, 0, 331, 44, 44, 12),
                                        ('Trough', 0, 0, 295.6, 20, 214, 7), ('Trough_Left', -9, 0, 288, 2, 213, 12), ('Trough_Right', 9, 0, 288, 2, 213, 12),
                                        ('Trough_End_0', 0, -105.5, 286.5, 19, 3, 13), ('Trough_End_1', 0, 105.5, 286.5, 19, 3, 13),
                                        *((f'Shoe_{k}', u + 10, s * 258, 283, 36, 36, 34) for k, (u, s) in enumerate(((-235, -1), (-235, 1), (215, -1), (215, 1))))):
    carried(f'Descent_{name}', 'SM_Bar', CX + x, y, z, 0, (long / 100, wide / 100, high / 100))
for k, (x, y) in enumerate(((-15, -15), (-15, 15), (15, -15), (15, 15))):           # long enough for the whole way: above the shaft is only rock
    p.attach(p.single(f'Descent_Rope_{k}', 'SM_Cable', CX + x, y, 334, pitch=90, scale=((TOP - 334 - DEEP + 20) / 1000, 0.42, 0.42)), lift)

# --- The hall below --------------------------------------------------------------------------------------------------------------

HX0, HX1, HY, CEIL = X1 + WALL, 1340, 430, DEEP + ABOVE + 60
UNDER = 70                                      # just in front of the door
p.room('Hall/Walls', HX0, HX1, -HY, HY, DEEP, CEIL, [('+x', -120, 120, 290), ('-y', 970, 1210, 260)], wall=60, sides='+x-y+y')
p.block('Hall/Floor', CX + 254, HX0, -150, 150, DEEP - 60, DEEP)
for y0, y1, z0, z1 in ((-HY, -150, DEEP, DEEP + 330), (150, HY, DEEP, DEEP + 330), (-HY, HY, DEEP + 330, DEEP + 396), (-HY, -HALF + 30, DEEP + 396, CEIL), (HALF - 30, HY, DEEP + 396, CEIL), (-HALF + 30, HALF - 30, DEEP + ABOVE, CEIL)):
    p.block('Hall/Walls', HX0 - 1, HX0 + 24, y0, y1, z0, z1)
for x in (HX0 + 150, HX0 + 330, HX0 + 510):
    for s in (-1, 1):
        if s > 0 or x != 1090:                  # Door_Foot is there
            p.block('Hall/Ribs', x - 13, x + 13, *sorted((s * HY, s * (HY - 34))), DEEP, CEIL)
    p.block('Hall/Ribs', x - 13, x + 13, -HY + 34, HY - 34, CEIL - 40, CEIL, collide=False)
# High above the way out hangs another gear like those of the drive, in reserve. One comes down past it and walks below it. It hangs a little askew, and a lamp that is behind it from the lift draws its teeth
SPARE, ASKEW = (HX0 + 375, -20, DEEP + 930), 32.0
p.single('Descent_Spare_Gear', 'SM_Shaft_Gear', *SPARE, ASKEW, 90, scale=(0.5, 0.5, 0.62))
for s in (-1, 1):
    x, y = SPARE[0] - s * 130 * math.sin(math.radians(ASKEW)), SPARE[1] + s * 130 * math.cos(math.radians(ASKEW))
    p.block('Hall/Hoist', HX0 + 24, HX1, y - 14, y + 14, CEIL - 96, CEIL - 38, collide=False)
    p.add('Hall/Hoist', 'SM_Chain', x, y, SPARE[2] + 270, yaw=ASKEW + 90 * (s > 0), scale=(1.6, 1.6, (CEIL - 96 - SPARE[2] - 270) / 100))
    p.block('Hall/Hoist', x - 30, x + 30, y - 26, y + 26, CEIL - 120, CEIL - 95, collide=False)
p.add('Hall/Upper_Skin', 'SM_Wall_Shaft_B', HX1, 0, DEEP + 396, yaw=180, scale=(0.4, 2 * HY / 1000, (CEIL - DEEP - 396) / 1000))
p.wall_lamp('Hoist', HX1 - 62, HY - 5, DEEP + 1130, -90, 5, 900, 90, color=COLD)
for s in (-1, 1):                               # what carries its weight from below, folded up at the walls, and what runs down there
    p.block('Hall/Hoist', HX0 + 24, HX1, *sorted((s * HY, s * (HY - 60))), DEEP + 452, DEEP + 492, collide=False)
    for x, k in ((HX0 + 66, 0.5), (HX0 + 120, 0.3), (HX0 + 455, 0.4)):
        for i in range(2):
            p.add('Hall/Pipes', 'SM_Pipe', x, s * (HY - 12 - 60 * k), DEEP + 492 + (CEIL - DEEP - 492) * i / 2, scale=(k, k, (CEIL - DEEP - 492) / 2000))
p.add('Hall/Frame', 'SM_Portal', HX1, 0, DEEP, yaw=180, collide=True)
door = p.door('Door_Works', HX1 + 85, 0, DEEP, 0, areas=['descent', 'weights'], stays=True, height=290, reach=1250)       # goes up while the lift arrives: the light of the works is the way on
p.light_row('Row_Deep', [(HX0 + 240, -HY + 5, DEEP + 300, 90), (HX0 + 240, HY - 5, DEEP + 300, -90), (HX0 + 420, -HY + 5, DEEP + 300, 90), (HX0 + 420, HY - 5, DEEP + 300, -90)], length=110, interval=0.5,
            max_lights=2, light_intensity=14, light_radius=1300.0)
AT = HX0 + 240                                  # in the middle between two ribs, 154 are free there. It needs 151, with its hoses
p.sphere('Sphere_Deep', AT, HY, DEEP, -90, view=0, lamps=['Row_Deep'], touch=300)
for x0, x1, z0, z1 in ((-34, 34, 200, 219), (55, 76, 80, 118), (-76, -55, 80, 118)):         # plates where its pipes and hoses go into the wall
    p.block('Hall/Flanges', AT + x0, AT + x1, HY - 2.4, HY + 5, DEEP + z0, DEEP + z1, collide=False)
# Before the row wakes up, all light comes from the works: under the door, until it goes up
p.attach(p.single('Descent_Under_Door', 'SM_LightStrip_Warm', HX1 + UNDER, 0, DEEP + 9, 180, scale=(1, 0.59, 0.3)), door)
p.lamp('Descent_Door', HX1 - 30, 0, DEEP + 42, 4, 900, strip=0)
p.haze('Descent_Door', HX1 - 60, 0, DEEP + 30, 150, 210, 90, (0.060, 0.034, 0.014), noise=-1.2)
p.rows('Hall/Things', rp.thing('SM_Chair_Wood_Tipped', HX1 - 110, -330, DEEP, 140))
p.ending('Ending_1', HX0 + 40, HX1, -HY, HY, DEEP, CEIL, 'The works below still stand still.')

# --- The foot of the shaft: the short way back to the beginning -----------------------------------------------------------------------
# L4 and V3 of docs/spoilers/WORLD_LOOPS.md. After the last lever of `board` a tunnel leads from Door_Loop to the corner of the shaft, 485 m below the first door. A ledge goes along the wall
# of that door, past the end of the fishing line, down to the hall of this lift. The lamps that climb from here end where those of `power` begin.
# All numbers of this part are cm of the MAP, as in place_shaft.py: -X is the wall with the first door, +X the one with the ring

OPEN_ABOVE = True                               # False: torn floors 25 m above the ledge hide most of the shaft, and the ledges and the crane up there are not loaded. The cheap version
FOOT_AWAY = ('cell', 'wheel', 'deep', 'weights') if OPEN_ABOVE else ('cell', 'wheel', 'deep', 'weights', 'rim', 'crane')
W, F0, F1 = 10000, -64000, -40000               # half width, lower end, where place_shaft.py begins
LEVEL = (-48550.0, -49033.5, -49516.5, -50000.0)        # the ledge comes down in three stairs, from the corner to the hall
STAIRS = (6000, 2900, -1000)                    # y of their middle
GAP = 4330, 4600                                # the only jump
IN_Y, SIDE_X = -2500, -12290                    # the tunnel to the hall: its y, then its x
LAMPS_Y = 5200                                  # the column of lamps below the ring, see place_power.py
q = random.Random(62)


def own(x, y):
    return -11200 - x, -4000 - y


def fadd(group, name, x, y, z, yaw=0.0, **more):
    p.add(f'Foot/{group}', name, *own(x, y), z + 4800, yaw=yaw - 180, **more)


def fblock(group, x0, x1, y0, y1, z0, z1, collide=True):
    p.block(f'Foot/{group}', -11200 - x1, -11200 - x0, -4000 - y1, -4000 - y0, z0 + 4800, z1 + 4800, collide)


def frows(group, rows):
    for name, x, y, z, yaw, pitch, scale, collide in rows:
        fadd(group, name, x, y, z, yaw, pitch=pitch, scale=scale, collide=collide)


def corner(d, u=0.0):
    """A point seen from the corner of the shaft at -X +Y: `d` towards the pillar, `u` to the right of it."""
    c = math.sqrt(0.5)
    return -W + c * (d + u), W - c * (d - u)


def fcorner(group, d0, d1, u0, u1, z0, z1, collide=True):
    p.turned(f'Foot/{group}', *own(*corner((d0 + d1) / 2, (u0 + u1) / 2)), z1 + 4800, d1 - d0, u1 - u0, z1 - z0, 135, collide=collide)


# The walls go on. Panels of twice the size where nobody comes near them
FACES = {'South': (lambda u: (-W, u), 0), 'North': (lambda u: (W, u), 180), 'West': (lambda u: (u, -W), 90), 'East': (lambda u: (u, W), -90)}
FINE = {'South': (-4000, W), 'East': (-W, -4000)}
PANELS = ('SM_Wall_Shaft_A', 'SM_Wall_Shaft_B', 'SM_Wall_Shaft_C')
for side, (at, yaw) in FACES.items():
    f0, f1 = FINE.get(side, (0, 0))
    for z in range(F0, F1, 2000):
        for u in range(-9000, W, 2000):
            if not (f0 < u < f1 and -52000 <= z < -46000):
                fadd(f'Walls_{side}_{(z - F0) // 8000}', q.choice(PANELS), *at(u), z, yaw, scale=(2, 2, 2))
                continue
            for k in range(4):
                a, b = u - 500 + 1000 * (k % 2), z + 1000 * (k // 2)
                if b == -49000 and abs(a) > 9000 or side == 'South' and b == LEVEL[3] and a == IN_Y:
                    continue                    # the tunnel behind the corner, and the one to the hall
                fadd(f'Walls_{side}_near', q.choice(PANELS), *at(a), b, yaw, collide=True)
    x, y = at(1)
    fx, fy = round(math.cos(math.radians(yaw))), round(math.sin(math.radians(yaw)))
    for u in (-8200, -7900, -5400, 4300, 4600, 8300):               # pipes that come down from above. Those over the ledge go back into the wall
        x, y = at(u)
        low = -46000 if side == 'South' and u > 0 else F0 if q.random() < 0.7 else -58000 + 2000 * q.randint(0, 3)
        for z in range(low, F1, 2000):
            fadd(f'Pipes_{side}', 'SM_Pipe', x + fx * 160, y + fy * 160, z, yaw, scale=(1, 1, 2))
        if low > F0:
            fadd('Elbows', 'SM_Shaft_Elbow', x + fx * 160, y + fy * 160, low, yaw, roll=180)
for cx in (-W, W):
    for cy in (-W, W):
        for z0, z1 in ((F0, -49000), (-48000, F1)) if (cx, cy) == (-W, W) else ((F0, F1),):
            fblock('Corners', cx - 120, cx + 120, cy - 120, cy + 120, z0, z1, False)
for z in range(F0, F1, 1000):                   # only the side of the pillar that one can see from the ledge
    frows(f'Pillar_{(z - F0) // 8000}', rp.round_room(12, 1000, z=z, side='Out', seed=q.random(), sectors=range(3, 20)))
fblock('Core', -760, 760, -760, 760, F0, F1, False)

# What grew here, as further up. It keeps away from the ledge, the corner and the column of lamps
for side, (at, yaw) in FACES.items():
    for z in (-62500, -58200, -54600, -50500, -47200, -43600):
        for u in (-7400, -2600, 2400, 7200):
            u, h, name = u + q.uniform(-900, 900), z + q.uniform(-700, 700), q.choice(('SM_Layer_A', 'SM_Layer_B', 'SM_Layer_C', 'SM_Layer_D'))
            gone = q.random() < (0.45 if h > -52000 else 0.25)
            low, high = h - 1100, h + 5200
            on_way = low < -45300 and high > -51200 and (side == 'South' and u > -6600 or side == 'East' and u < -4600)
            if not gone and not on_way and not (side == 'North' and abs(u - LAMPS_Y) < 3700):
                fadd(f'Layers_{side}', name, *at(u), h, yaw)
for side, u, z, s in (('West', -3500, -57500, 1.2), ('West', 5200, -50500, 0.8), ('North', -3800, -53500, 1.3), ('North', -7000, -45500, 0.7), ('East', 2500, -56500, 1.2), ('East', 6200, -47800, 0.8), ('South', 3000, -58500, 1.1),
                      ('South', -7600, -52500, 0.8)):
    fadd('Masses', q.choice(('SM_Mega_A', 'SM_Mega_B')), *FACES[side][0](u), z, FACES[side][1], scale=(s, s, s))

# The corner: the end of the tunnel in a slab across it, and what is left of a floor. The missing piece of the bridge (z 480, place_rim.py) lies here, bent and stuck in the concrete
Z = LEVEL[0]
fcorner('Corner', 650, 750, -770, -120, Z - 750, Z + 1250)
fcorner('Corner', 650, 750, 120, 770, Z - 750, Z + 1250)
fcorner('Corner', 650, 750, -120, 120, Z + 260, Z + 1250)
fcorner('Corner', 650, 750, -120, 120, Z - 750, Z)
for u in (-430, 430):
    fcorner('Corner', 749, 830, u - 45, u + 45, Z - 80, Z + 1180, False)
fcorner('Corner', 749, 860, -480, 480, Z + 560, Z + 640, False)
fcorner('Corner', 749, 800, -200, -120, Z - 5, Z + 330, False)
fcorner('Corner', 749, 800, 120, 200, Z - 5, Z + 330, False)
fcorner('Corner', 749, 802, -201, 201, Z + 260, Z + 331, False)
fcorner('Corner', 560, 770, -820, 820, Z + 1200, Z + 1330, False)
fcorner('Floor', 745, 1500, -800, 800, Z - 70, Z + 1.5)
fcorner('Floor', 500, 1420, -640, 640, Z - 420, Z - 69, False)
for u, d, yaw in ((-590, 1420, 3), (640, 1350, 1)):
    fadd('Floor', 'SM_Deck_Broken', *corner(d, u), Z - 4, -45 + yaw, collide=True)
fcorner('Pier', 300, 1230, -420, 420, Z - 3000, Z - 419, False)
fcorner('Pier', 300, 2150, -290, 330, Z - 3400, Z - 541, False)               # the piece lies on its edge
fcorner('Pier', 300, 1700, -760, 760, Z - 6200, Z - 2700, False)
fadd('Masses', 'SM_Mega_A', *corner(-300), -58300, -45, scale=(1.3, 0.62, 1.05))
PIECE = corner(1440, 0)                         # it ends 14 m further out. One can walk down on it, there is nothing at its end
PITCH = -13.0
fadd('Bridge', 'SM_Walkway_Curve_80', *PIECE, Z + 5, -45, pitch=PITCH, collide=True)
frows('Bridge', [*rp.thing('SM_Stones', *corner(1395, -300), Z + 1, 20), *rp.thing('SM_Stones', *corner(1330, 330), Z + 1, 140, scale=(1.3, 1.3, 1.2))])
down = unreal.Rotator(pitch=PITCH, yaw=0).get_up_vector() * -rp.TRUSS_DOWN
fadd('Bridge', 'SM_Truss_Curve_80', *corner(1440 + down.x), Z + 5 + down.z, -45, pitch=PITCH)

# The ledge, below the first door
RUNS = ((STAIRS[0] + 380, 9300, 0), (GAP[1], STAIRS[0] - 380, 1), (STAIRS[1] + 380, GAP[0], 1), (STAIRS[2] + 380, STAIRS[1] - 380, 2), (-3400, STAIRS[2] - 380, 3))
RAILS = ((7300, 8500),), (), ((3600, 4100),), ((1300, 2300), (-300, 200)), ((-3350, -2700),)
for (y0, y1, k), rails in zip(RUNS, RAILS):
    p.ledge('Foot/Ledge', '-x', -1200, -4000 - y1, -4000 - y0, LEVEL[k] + 4800, rails=[(-4000 - b, -4000 - a) for a, b in rails])
for y, z in zip(STAIRS, LEVEL[1:]):
    fadd('Ledge', 'SM_Stair', -W + 212, y - 400, z - 0.5, 90, scale=(1, 1, 0.967), collide=True)
fblock('Door', -W - 100, -W + 20, IN_Y - 500, IN_Y - 120, LEVEL[3] - 2, LEVEL[2] + 520)
fblock('Door', -W - 100, -W + 20, IN_Y + 120, IN_Y + 500, LEVEL[3] - 2, LEVEL[2] + 520)
fblock('Door', -W - 100, -W + 20, IN_Y - 120, IN_Y + 120, LEVEL[3] + 260, LEVEL[2] + 520)
for s in (-1, 1):
    fblock('Door', -W + 19, -W + 60, *sorted((IN_Y + s * 121, IN_Y + s * 190)), LEVEL[3] - 2, LEVEL[3] + 330, False)
fblock('Door', -W + 19, -W + 61, IN_Y - 191, IN_Y + 191, LEVEL[3] + 261, LEVEL[3] + 331, False)

# The fishing line from the first door ends here. Somebody has bound a lamp to it, and somebody has waited beside it
LINE = -W + 524, 700
fadd('Line', 'SM_Cable', *LINE, LEVEL[2] + 168, pitch=90, scale=(9, 0.22, 0.22))
frows('Line', [(name, *LINE, LEVEL[2] + 168, 20, -90.0, (1, 1, 1), False) for name in ('SM_Lamp_Cage', 'SM_Lamp_Cage_Glow')])
frows('Things', [*rp.thing('SM_Stool', -W + 118, 790, LEVEL[2], 30), *rp.thing('SM_Thermos', -W + 96, 850, LEVEL[2], 80), *rp.thing('SM_Cup', -W + 115, 792, LEVEL[2] + 45, 140),
                 *rp.thing('SM_Bucket_Tall', -W + 120, 460, LEVEL[2], 10)])
p.lamp('Foot_Line', *own(LINE[0], LINE[1]), LEVEL[2] + 4800 + 130, 9, 1100, strip=0)

# To the hall of the lift
TUNNEL = rp.way((-W - 100, IN_Y, LEVEL[3]), 180, (-W - 100 - SIDE_X, 90), IN_Y + 3510)
frows('Tunnel', rp.curve(TUNNEL, 'corridor', ribs=400))
p.door('Door_Foot', 1090, -HY - 30, DEEP, yaw=90, areas=['descent', 'shaft', 'power'], needs=L('Lever_Supply'), stays=True)
p.door('Door_Foot_Corner', *own(*corner(700)), Z + 4800, yaw=135, areas=['board', 'descent', 'shaft', 'power', *(('rim', 'crane') if OPEN_ABOVE else ())])

if not OPEN_ABOVE:
    for x, y, z, yaw, s in ((-5200, 1200, -45700, 20, 0.95), (-4700, -5600, -46300, 100, 0.95), (2600, -3800, -45900, 200, 1.0), (3400, 1500, -46600, 290, 0.6)):
        fadd('Roof', 'SM_Broken_Floor', x, y, z, yaw, scale=(s, s, 1))

# The column of lamps: from the mist below up to the lowest one of `power`. When the player comes out, it lights up, and one looks up along it to the ring
LX = W - 255
CLIMB = [-8750 - 1900 * k for k in range(26)][::-1]
for name, mesh, out, first, step, tall in (('Row_Foot', 'SM_Shaft_Lamp', 0, 0, 1, 1.0), ('Row_Foot_Glow', 'SM_Shaft_Glow', 120, 1, 2, 1.35)):
    x0, y0, z0 = *own(LX, LAMPS_Y), LEVEL[0] + 4800
    row = p.spawn(unreal.StratumLightRow, name, f'{p.tag}/Light', x0, y0, z0)
    p.put(row, lamp_mesh=p.mesh(mesh), interval=0.24 * step, thud=not out, power_sound='None' if out else 'Power_Up',
          lamps=[unreal.Transform(location=[-out, 0, z + 4800 - z0], rotation=unreal.Rotator(), scale=[1, 1, tall]) for z in CLIMB[first::step]])
for z in CLIMB:
    fadd('Cases', 'SM_Shaft_Lamp_Case', LX, LAMPS_Y, z, 180)
for u in (-300, 300):
    for z0, z1 in ((-57200, -40000), (-40000, -24000), (-24000, -7300)):
        fblock('Rails', W - 150, W - 110, LAMPS_Y + u - 20, LAMPS_Y + u + 20, z0, z1, False)
CLIMB_ON = [(L('Row_Foot'), ACT.POWER_ON, 1.0), (L('Row_Foot_Glow'), ACT.POWER_ON, 1.24)]
for name, x0, x1, y0, y1 in (('Corner', -9560, -7500, 7500, 9560), ('Ledge', -9950, -8000, -3400, 7500)):
    a, b = own(x1, y1), own(x0, y0)
    p.trigger(f'Trigger_Foot_{name}', a[0], b[0], a[1], b[1], LEVEL[3] + 4750, LEVEL[0] + 5200, CLIMB_ON, look_at='Row_Foot', look_angle=48, look_patience=6)

# Light only where somebody could stand
p.wall_lamp('Foot_Corner', *own(*corner(900)), Z + 4800 + 440, 135, 14, 1500, 260, trail=True, reach=1000)
for name, y, k in (('Stair_1', 6750, 0), ('Stair_2', 3150, 1)):
    p.wall_lamp(f'Foot_{name}', *own(-W + 160, y), LEVEL[k] + 4800 + 250, 180, 12, 1200, 200, trail=True, reach=900)
p.wall_lamp('Foot_Hall', *own(-W + 160, IN_Y), LEVEL[3] + 4800 + 400, 180, 14, 1400, 220, trail=True, reach=1000)
p.ceiling_lamp('Foot_Tunnel', *own(-11300, IN_Y), LEVEL[3] + 4800 + 150, 0, 8, 1200, trail=True, reach=800)
for x, y, z, yaw in ((-1800, W, -47600, -90), (W, -2100, -50300, 180), (2300, -W, -46700, 90), (W, 8300, -53200, 180)):          # far away, only to see how large it is
    fadd('Far_Balcony', 'SM_Balcony', x + 60 * round(math.cos(math.radians(yaw))), y + 60 * round(math.sin(math.radians(yaw))), z, yaw)
    fadd('Far_Balcony', 'SM_LightStrip_Warm', x + 66 * round(math.cos(math.radians(yaw))), y + 66 * round(math.sin(math.radians(yaw))), z + 260, yaw, scale=(2, 0.6, 1.4))

# Pale behind the pillar, so that it stands in front of it as a black shape. Two volumes with wisps: without them they are round spots
for i, (x, y, z, rx, ry, rz, k) in enumerate(((5200, -3000, -50200, 4400, 8200, 6600, 0.42), (1200, -6300, -52600, 8600, 3300, 6400, 0.36), (0, 0, -59500, 9000, 9000, 3600, 0.33))):
    p.haze(f'Foot_{i}', *own(x, y), z + 4800, rx, ry, rz, (0.075 * k, 0.108 * k, 0.150 * k), noise=0.35 if i == 2 else 0.8, size=4.6 if i == 2 else 2.6 + i)

# --- Sound, zones, route --------------------------------------------------------------------------------------------------------------

p.sound('Descent_Shaft', 'Wind_Loop', X0 - 200, 0, -7200, 0.6, 2600, 0.9)
# The two lower openings can be heard before one sees them, and through the lift
p.sound('Descent_Cave', 'Cavern_Loop', 3000, 0, -22100, 1.0, 9000, 0.8)
p.sound('Descent_Space', 'Wind_Open_Loop', 2400, 0, -22300, 0.8, 9000, 0.7)
p.sound('Descent_Wheel', 'Rumble_Loop', CX, -3000, -38900, 1.0, 9000, 0.7)
p.link(p.sound('Descent_Below', 'Rumble_Loop', 1200, 0, DEEP - 800, 0.7, 6000, 0.55, open_at_start=True, closed_volume=0.0), door=L('Weights_Claw_0'))       # the air of the next hall trembles, until its load is held. The pounding itself is Weights_Strike
p.here(-1300, HX1 + 200, -1100, 1100, PIT, TOP, 'descent')
p.mood('Lift', X0 - 20, X1 + 20, Y0 - 20, Y1 + 20, PIT, TOP, 'inside', priority=2, blend=2.0, fog_density=0.0035)
p.mood('Hall', HX0 - 20, HX1, -HY, HY, DEEP - 60, CEIL, 'inside', priority=3, blend=2.0)
# It begins before the second opening comes into view, while there is only wall. fog_z is at -430 m of the map, as in place_board.py, so it is the same mist
low, high = VIEWS['+x']
p.mood('Deep', X0 - 20, X1 + 20, Y0 - 20, Y1 + 20, low - 450, high + 1000, 'deep', priority=4, blend=2.0, fog_z=-38200)

# The foot of the shaft, again in cm of the map. First the open part with the tunnel to the hall, then the last 30 m of the tunnel of `board`, so that all is there when the corner door comes


def fbox(kind, label, x0, x1, y0, y1, z0, z1, *more, **values):
    return kind(*label, *sorted((-11200 - x0, -11200 - x1)), *sorted((-4000 - y0, -4000 - y1)), z0 + 4800, z1 + 4800, *more, **values)


fbox(p.here, (), -12500, -6000, -4000, 10600, F0, -46900, 'foot', without=FOOT_AWAY)
fbox(p.here, (), -11900, -10500, 9500, 11500, Z - 100, Z + 400, 'foot', without=FOOT_AWAY)
fbox(p.mood, ('Foot',), -W - 90, W, -W, W, F0, F1, 'shaft', blend=2.5, fog_z=4800, second_fog_density=0.1, second_fog_height_falloff=0.4, second_fog_height_offset=-54000.0)
fbox(p.mood, ('FootTunnel',), -12500, -W - 60, -3575, -2300, LEVEL[3] - 60, LEVEL[3] + 340, 'inside', priority=2, blend=2.0)
for name, y0, y1, back, yaw in (('Corner', 7000, 10500, (*corner(980), 0), -45), ('Gap', 4465, 7000, (-W + 200, 5050, 1), -90), ('Down', 1200, 4465, (-W + 200, 3900, 1), -90), ('Door', -4000, 1200, (-W + 200, 1500, 2), -90)):
    fbox(p.fall_zone, (f'Fall_Foot_{name}',), -W, -5500, y0, y1, F0, Z - 60, (*own(*back[:2]), LEVEL[back[2]] + 4800), yaw - 180)
p.sound('Foot_Wind', 'Wind_Open_Loop', *own(-6500, 6500), -48000 + 4800, 0.6, 9000, 0.75)
p.sound('Foot_Below', 'Rumble_Loop', *own(-2000, 3000), -55000 + 4800, 0.6, 12000, 0.5)
p.sound('Foot_Drip', 'Drips_Loop', *own(-W + 300, 700), LEVEL[2] + 4800 + 300, 0.9, 3500)

p.go('power', 'Relay_Winch')                 # both levers of the winch come after the sphere where this part of the test begins
p.go('sleep', 3.0)
p.go('walk', X0 - WALL - 160, 330, 0)
p.go('use', 'Button_Lift_Descent_Start')     # calls it back for somebody who sent it down empty
p.go('walk', X0 - WALL - 160, 60, 0)
p.go('walk', CX, 0, 0)
p.go('shot', '01_Lift', 90, -10)
p.go('use', 'Button_Lift_Descent')
p.go('ride', 'Lift_Descent', 0.0685, '01b_Hatch', -90, -4)
p.go('ride', 'Lift_Descent', 0.166, '02_Shaft', 180, 10)
p.go('ride', 'Lift_Descent', 0.462, '03_Machine', 10, -4)
p.go('ride', 'Lift_Descent', 0.494, '03_Space', 0, -4)
p.go('ride', 'Lift_Descent', 0.506, '03_SpaceLeft', -46, -6)
p.go('ride', 'Lift_Descent', 0.525, '03_SpaceBelow', -8, -18)
p.go('ride', 'Lift_Descent', 0.861, '04_Wheel', AIM, -8)
p.go('ride', 'Lift_Descent', round(1 - 760 / -DEEP, 4), '05_HallFromAbove', 0, -14)
p.go('wait', 'Lift_Descent', 1)
p.go('shot', '05_Arrival', 0, -3)
p.go('walk', HX0 + 80, 0, DEEP)
p.go('walk', HX0 + 200, 200, DEEP)
p.go('expect', 'Sphere_Deep')
p.go('walk', HX0 + 200, 0, DEEP)
p.go('shot', '06_Hall', 0, 0)



def write_loop(name, sphere, lines):
    """Puts these lines into Tools/strata_loops.txt as the block `# loop <name>`. All others stay as they are, see place_spiral.py."""
    path = os.path.join(HERE, '..', 'strata_loops.txt')
    text = '# Loops beside the way. Every block is written by its place script:  Tools/run_strata.sh <label> loops [L1+L3]\n'
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            text = f.read()
    blocks = [b.strip('\n') for b in re.split(r'(?m)^(?=# loop )', text)]
    new = '\n'.join([f'# loop {name}', f'# from {sphere}', *lines])
    at = next((i for i, b in enumerate(blocks) if b.split()[:3] == ['#', 'loop', name]), None)
    blocks[at if at is not None else len(blocks):(at + 1) if at is not None else len(blocks)] = [new]
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n\n'.join(b for b in blocks if b) + '\n')


def fgo(command, x, y, z=None):
    p.go(command, *own(x, y), *(() if z is None else (z + 4800,)))


def fshot(name, yaw, pitch):
    p.go('shot', name, yaw - 180, pitch)


main_route, p.route = p.route, []
X = -W + 210                                    # the middle of the ledge
WAY_IN = rp.curve_points(rp.way((-13860, 11640, Z), -90, (400, 90), (2620, -45), 2403.6), 'corridor')      # the tunnel in place_board.py


def ledge_way(back=False):
    """The ledge from the corner to the tunnel, or up again, from below the second stair."""
    stops = [(*corner(980), 0), (X, 8500, 0), (X, STAIRS[0] + 420, 0), (X, STAIRS[0] - 420, 1), (X, GAP[1] + 130, 1), 'jump', (X, GAP[0] - 260, 1), (X, STAIRS[1] + 420, 1), (X, STAIRS[1] - 420, 2), (X, 1250, 2),
             (X, STAIRS[2] + 420, 2), (X, STAIRS[2] - 420, 3), (X, IN_Y, 3)]
    if back:
        stops = stops[:9][::-1]
    for i, stop in enumerate(stops):
        if stop == 'jump':
            a, b = (GAP[1] + 50, GAP[0] - 100) if not back else (GAP[0] - 50, GAP[1] + 100)
            p.go('jump', *own(X, a), *own(X, b), LEVEL[1] + 4800)
        else:
            fgo('walk', *stop[:2], LEVEL[stop[2]])
        if not back and i == 8:
            fshot('L4_7_WhereTheLineEnds', -62, 14)


fgo('part', -13100, 17550, -43410)              # the station of `board`, in front of its last lever
for name in ('Relay_Winch', 'Row_Power_Ring', 'Row_Power_Ring_Glow'):       # used long ago, if one has played up to here
    p.go('power', name)
fgo('walk', -13100, 16800)
p.go('use', 'Lever_Supply')
p.go('sleep', 0.5)
p.go('send', 'Board_Lift')                      # where it is after one came up with it
p.go('wait', 'Board_Lift', 1)
p.go('wait', 'Board_Bridge', 1)
fgo('walk', -13236.7, 18100, -43410)
fgo('walk', -13236.7, 18500, -43410)
p.go('use', 'Button_Board_Lift')
p.go('wait', 'Board_Lift', 0)
for x, y, z in ((-15338, 18500, -47050), (-15338, 18100, -47050), (-15320, 17100, -47050), (-15500, 16680, -47050), (-16240, 15760, -47050), (-16300, 15430, -47050), (-16300, 14500, -47082), (-16290, 13320, -47050),
                (-15500, 12700, -47050), (-15500, 11500, -47050), (-15500, 10480, -47550), (-15840, 10460, -47550), (-15840, 10660, -47550), (-15840, 11500, -48050), (-16000, 12400, -48050)):
    fgo('walk', x, y, z)
p.go('wait', 'Door_Loop', 1)
fshot('L4_1_DoorInTheFloor', 0, 2)
for x, y, z in ((-15480, 12400, -48050), (-14800, 12400, -48050), (-13980, 12400, -48550), (-13860, 12390, -48550), *WAY_IN[:-1]):
    fgo('walk', x, y, z)
fgo('walk', *corner(330), Z)
p.go('wait', 'Door_Foot_Corner', 1)
fgo('walk', *corner(900), Z)
fshot('L4_2_ThePillar', -45, 4)
p.go('sleep', 1.0)
fshot('L4_3_LightGoesUp', -14, 30)
p.go('sleep', 7.0)
fshot('L4_4_FirstView', -36, 16)
fshot('L4_5_StraightUp', -20, 62)
fgo('walk', *corner(1400), Z)
fgo('walk', *corner(1900, 20), Z - 101)
fgo('walk', *corner(2500, 90), Z - 240)
fshot('L4_6_TheMissingPiece', -14, 58)
fshot('L4_6_LookingBack', 135, 12)
fgo('walk', *corner(1900, 20), Z - 101)
fgo('walk', *corner(1400), Z)
ledge_way()
fshot('L4_8_UpFromTheEnd', 14, 56)
for x, y, z in rp.curve_points(TUNNEL, 'corridor')[:-1]:
    fgo('walk', x, y, z)
fgo('walk', SIDE_X, -3240, LEVEL[3])            # the door opens when one is 4.5 m away
p.go('wait', 'Door_Foot', 1)
fgo('walk', SIDE_X, -4000, LEVEL[3])
p.go('walk', HX0 + 120, 0, DEEP)
p.go('shot', 'L4_9_KnownHall', 180, 4)
p.go('walk', HX0 + 60, 240, DEEP)
p.go('use', 'Button_Lift_Descent_End')
p.go('wait', 'Lift_Descent', 1)
p.go('walk', HX0 + 110, 0, DEEP)
p.go('walk', CX, 0, DEEP)
p.go('use', 'Button_Lift_Descent')
p.go('ride', 'Lift_Descent', 0.16, 'L4_10_WhatOneHasSeenBefore', 180, 10)
p.go('wait', 'Lift_Descent', 0)
for x, y, z in ((-11000, -4000, -4800), (-10500, -4000, -4800), (-10410, -3300, -4800), (-10370, -2900, -4800), (-10370, -1500, -4800)):
    fgo('walk', x, y, z)
p.go('use', 'Button_Lift_Short_Start')
p.go('wait', 'Lift_Short', 0)
fgo('walk', -10800, -1430, -4800)
p.go('use', 'Button_Lift_Short')
p.go('wait', 'Lift_Short', 1)
fgo('walk', -10230, -1500, 0)
p.go('send', 'Door_Short')
p.go('wait', 'Door_Short', 1)
fgo('walk', -9820, -1500, 0)
fshot('L4_11_FirstLedge', 40, -52)
p.go('done')
write_loop('L4', 'Sphere_Supply', p.route)
# The other way: from the hall up to the corner and out through Door_Loop
p.route = []
p.go('part', HX0 + 60, 200, DEEP)               # Lever_Supply has been used long before, see the sphere below
p.go('sleep', 8.0)                              # the walk through the hall that is left out here. Game time runs twice as fast in tests, loading doesn't
fgo('walk', SIDE_X, -3860, LEVEL[3])
p.go('wait', 'Door_Foot', 1)
for x, y, z in rp.curve_points(TUNNEL, 'corridor')[:-1][::-1]:
    fgo('walk', x, y, z)
fgo('walk', X, IN_Y, LEVEL[3])
p.go('sleep', 7.0)
fshot('L4_Back_1_Ledge', 45, 24)
for x, y, z in ((X, STAIRS[2] - 420, LEVEL[3]), (X, STAIRS[2] + 420, LEVEL[2]), (X, 500, LEVEL[2])):
    fgo('walk', x, y, z)
fgo('fall', -9250, 500)
p.route[-1] += ' Fall_Foot_Door'
fgo('walk', X, 1300, LEVEL[2])
fgo('walk', X, STAIRS[1] - 420, LEVEL[2])
ledge_way(back=True)
fgo('walk', *corner(1400), Z)
fgo('walk', *corner(1900, 20), Z - 101)
fgo('walk', *corner(2500, 90), Z - 240)
fgo('fall', *corner(3100, 150))
p.route[-1] += ' Fall_Foot_Corner'
fgo('walk', *corner(980), Z)
p.go('wait', 'Door_Foot_Corner', 1)
fgo('walk', *corner(330), Z)
for x, y, z in (*WAY_IN[:-1][::-1], (-13860, 12390, -48550), (-13980, 12400, -48550), (-14800, 12400, -48050), (-15480, 12400, -48050)):
    fgo('walk', x, y, z)
p.go('done')
write_loop('L4_Back', 'Sphere_Line', p.route)
p.route = main_route

p.reflection('Foot_Corner', *own(*corner(1500)), Z + 4800 + 300, 1500)
p.reflection('Foot_Ledge', *own(-9000, 1200), LEVEL[2] + 4800 + 300, 3500)
p.reflection('Descent_Hall', HX0 + 330, 0, DEEP + 200, 800)
p.bench('416_Lift', CX, 0, 165, 180, 0)
p.bench('417_Cave', CX, 0, -22100, 0, 0)
p.bench('418_CaveBelow', CX, 0, -22900, -8, -14)
for name, (x, y), z, yaw, pitch in (('428_FootCorner', corner(900), Z, -36, 16), ('429_FootUp', corner(900), Z, -20, 62), ('437_FootPiece', corner(2500, 90), Z - 240, -14, 58), ('438_FootLine', (X, 1250), LEVEL[2], -20, 50),
                                    ('439_FootLedge', (X, IN_Y), LEVEL[3], 45, 24)):
    p.bench(name, *own(x, y), z + 4800 + 165, yaw - 180, pitch)
RESULT = p.finish()
